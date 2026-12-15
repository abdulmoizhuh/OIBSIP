"""Voice I/O with a single speech worker and bounded microphone captures."""
import json
import queue
import threading
import time
from .config import env, integer, vosk_path

class Speaker:
    def __init__(self, silent=False, status=lambda s:None):
        self.silent=silent; self.status=status; self.jobs=queue.Queue(); self.busy=threading.Event(); self.stop_request=threading.Event(); self.closed=False; self.playing=threading.Event(); self.generation=0; self.voices=[]; self.voice=env('TTS_VOICE'); self.rate=integer('TTS_RATE',175,80,300); self.volume=integer('TTS_VOLUME',90,0,100)/100; self.worker=threading.Thread(target=self.loop,daemon=True); self.worker.start()
    def say(self,text,wait=False):
        if self.closed or self.silent:return
        done=threading.Event(); self.generation+=1; self.busy.set(); self.jobs.put((str(text),done))
        if wait:done.wait(90)
    def interrupt(self):
        if self.playing.is_set(): self.stop_request.set()
        while True:
            try:
                item=self.jobs.get_nowait()
                if item:item[1].set()
            except queue.Empty:break
        if not self.playing.is_set(): self.busy.clear()
    def loop(self):
        engine=None
        if not self.silent:
            try:
                import pyttsx3
                engine=pyttsx3.init(); self.voices=[(v.id,v.name) for v in engine.getProperty('voices')]
            except Exception:self.status('Speech unavailable; text fallback')
        while True:
            job=self.jobs.get()
            if job is None:break
            text,done=job; self.playing.set(); self.status('Speaking')
            try:
                if engine and not self.stop_request.is_set():
                    engine.setProperty('rate',self.rate); engine.setProperty('volume',self.volume)
                    if self.voice:engine.setProperty('voice',self.voice)
                    # Short chunks bound interruption latency on drivers with blocking runAndWait.
                    import re
                    for chunk in re.split(r'(?<=[.!?])\s+|\n+',text):
                        if self.stop_request.is_set():break
                        if chunk.strip():engine.say(chunk); engine.runAndWait()
            except Exception:self.status('Speech failed; text fallback')
            finally:
                self.stop_request.clear(); self.playing.clear(); done.set()
                if self.jobs.empty():self.busy.clear(); self.status('Ready')
    def close(self):
        self.closed=True; self.interrupt(); self.jobs.put(None); self.worker.join(timeout=2)

class Listener:
    def __init__(self,speaker,language=None,mic=None,energy=None,status=lambda s:None):
        self.speaker=speaker; self.language=language or env('LANGUAGE','en-IN'); self.mic=mic; self.energy=energy; self.status=status; self.rec=None; self.sr=None; self.model=None; self.last_error=0; self.calibrated=False; self.lock=threading.Lock()
    def init(self):
        import speech_recognition as sr
        self.sr=sr; self.rec=sr.Recognizer(); self.rec.operation_timeout=12; self.rec.pause_threshold=1.2; self.rec.dynamic_energy_threshold=self.energy is None
        if self.energy is not None:self.rec.energy_threshold=self.energy
    def recognize_offline(self, audio, wake_phrases=None):
        """Decode a microphone capture or WAV sample locally, without fallback."""
        from vosk import Model, KaldiRecognizer
        if self.model is None:
            path = vosk_path()
            if path is None:
                raise ValueError('Set VOSK_MODEL in .env.')
            self.model = Model(str(path))
        if wake_phrases:
            grammar = json.dumps([*wake_phrases, '[unk]'])
            decoder = KaldiRecognizer(self.model, 16000, grammar)
        else:
            decoder = KaldiRecognizer(self.model, 16000)
        decoder.AcceptWaveform(audio.get_raw_data(convert_rate=16000, convert_width=2))
        text = json.loads(decoder.FinalResult()).get('text', '').strip()
        return '' if wake_phrases and text not in wake_phrases else text

    def listen(self, wake_phrases=None):
        with self.lock:
            try:
                if self.rec is None:self.init()
                while self.speaker.busy.is_set():time.sleep(.05)
                with self.sr.Microphone(device_index=self.mic) as source:
                    if not self.calibrated and self.energy is None:
                        self.status('Calibrating — stay quiet'); self.rec.adjust_for_ambient_noise(source,duration=1.2); self.calibrated=True
                    generation=self.speaker.generation; self.status('Listening'); audio=self.rec.listen(source,timeout=3,phrase_time_limit=12)
                # A reminder might have started speaking during recording. Discard the capture.
                if self.speaker.busy.is_set() or generation!=self.speaker.generation:return ''
                if env('VOSK_MODEL'):
                    try:
                        text = self.recognize_offline(audio, wake_phrases)
                        if wake_phrases or text:
                            return text
                    except Exception:
                        if wake_phrases:self.status('Dedicated offline wake detector unavailable; using phrase gate')
                        else:self.status('Offline engine unavailable; trying online')
                if env('SPEECH_ONLINE','true').lower() in ('0','false','no'):return ''
                # Auto is a best-effort comparison of Google alternatives, not true bilingual ASR.
                if self.language=='auto':
                    candidates=[]
                    for lang in ('en-IN','ur-PK'):
                        try:
                            d=self.rec.recognize_google(audio,language=lang,show_all=True)
                            for a in d.get('alternative',[]) if isinstance(d,dict) else []:
                                if 'confidence' in a:candidates.append((a['confidence'],a['transcript']))
                                elif a.get('transcript'):candidates.append((0,a['transcript']))
                        except self.sr.UnknownValueError:pass
                    if candidates:return max(candidates,key=lambda x:x[0])[1]
                    raise self.sr.UnknownValueError()
                return self.rec.recognize_google(audio,language=self.language)
            except Exception as e:
                name=type(e).__name__
                if name=='WaitTimeoutError':return ''
                if name=='UnknownValueError':
                    if time.monotonic()-self.last_error>20:self.last_error=time.monotonic(); self.status('Unclear audio — please repeat'); self.speaker.say('Sorry, please repeat.')
                    return ''
                self.calibrated=False; self.status('Microphone or recognition service unavailable; use text input'); return None
            finally:self.status('Ready')

class WakeGate:
    """Phrase-level activation gate; optional offline recognition via Listener Vosk."""
    def __init__(self,enabled=False,phrases=None):self.enabled=enabled; self.phrases=phrases or ['hey nova','hello nova','ok nova']; self.active=not enabled
    def accept(self,text):
        if not self.enabled:return text
        t=text.strip(); lower=t.lower()
        for phrase in self.phrases:
            if lower==phrase or lower.startswith(phrase+' '):self.active=True; return t[len(phrase):].strip(' ,.!')
        return t if self.active else None
    def standby(self):self.active=not self.enabled
