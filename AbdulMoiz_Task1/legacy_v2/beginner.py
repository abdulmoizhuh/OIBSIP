"""NOVA V2: shared speech interface and beginner command handling."""
import argparse
from datetime import datetime
from queue import Queue
from threading import Event, Thread, Lock
from urllib.parse import urlencode
import webbrowser
import re
import time
import unicodedata


def normalize(text):
    text = unicodedata.normalize('NFKC', text).casefold().replace('’', "'")
    text = re.sub(r'[^\w\s\'-]', ' ', text)
    return ' '.join(text.split())


def clean_command(text):
    text = normalize(text)
    text = re.sub(r'^(?:hey|hi|hello|okay|ok) nova\s+|^nova\s+', '', text)
    return re.sub(r'^(?:please|kindly)\s+|\s+(?:please|kindly|nova)$', '', text).strip()


def common_intent(command):
    t = clean_command(command)
    if not t:
        return 'empty'
    if t in {'exit', 'quit', 'stop', 'goodbye', 'bye', 'stop assistant', 'exit nova', 'close assistant', 'bye bye', 'band ho jao', 'خدا حافظ', 'الوداع'}:
        return 'exit'
    # Do not mistake the topic of a search for a time, date or greeting request.
    if re.match(r'^(?:(?:can|could|would) you\s+)?(?:please\s+)?(?:search(?: the web| online| on google)?(?: for)?|google|look up|find (?:information )?(?:online )?about|web search|سرچ کرو|تلاش کرو)(?:\s|$)', t) or re.search(r'\b(?:search karo|google karo)$', t):
        return 'search'
    if re.fullmatch(r'(?:(?:hello|hi|hey)(?: nova)? )?(?:how are you(?: doing(?: today)?| today)?|how do you do|how is it going|how s it going|how\'s it going|kya (?:haal|hal) (?:hai|hain)|kia (?:haal|hal) hai|kaise ho|kesay ho|aap kaise hain|آپ کیسے ہیں|کیا حال ہے|کیسے ہو)(?: nova)?', t):
        return 'wellbeing'
    if re.fullmatch(r'(?:what can you do|how (?:can you|you can) help(?: me)?|how can you help me today|what can you help me with|what are you able to do|help(?: me)?|show (?:me )?(?:your )?commands|what are your features|commands|tum kya kar sakte ho|آپ کیا کر سکتے ہیں)', t):
        return 'help'
    if re.fullmatch(r'(?:what is your name|tell me your name|what s your name|what\'s your name|who are you|introduce yourself|tumhara naam kya hai|آپ کا نام کیا ہے)', t):
        return 'identity'
    if re.fullmatch(r'(?:thank you(?: so much)?|thanks(?: a lot)?|shukriya|شکریہ)', t):
        return 'thanks'
    if re.fullmatch(r'(?:i am (?:fine|good|great|okay|well)|i m (?:fine|good|great|okay|well)|i\'m (?:fine|good|great|okay|well)|main theek hoon|میں ٹھیک ہوں)(?: thanks)?', t):
        return 'fine'
    if re.fullmatch(r'(?:hello|hi|hey)(?: nova| there| assistant)?|good (?:morning|afternoon|evening)|assalam(?: o| u| u l)? alaikum|assalamu alaikum|salam|السلام علیکم|سلام|ہیلو', t):
        return 'greeting'
    if re.fullmatch(r'(?:(?:what is|what s|what\'s|tell me|can you tell me|could you tell me|show me) )?(?:the )?(?:current )?(?:time and (?:the )?date|date and (?:the )?time)(?: today| now)?', t):
        return 'both'
    if re.fullmatch(r'(?:(?:what is|what s|what\'s|tell me|can you tell me|could you tell me|could you let me know|can you let me know|do you know|show me) )?(?:the )?(?:current )?time(?: is it| right now| now| today)?|what time is it(?: now)?|time kya hua hai|time batao|time kya hai|kitne baj rahe hain|waqt kya hai|وقت کیا ہوا ہے|وقت کیا ہے|کتنے بجے ہیں', t):
        return 'time'
    if re.fullmatch(r'(?:(?:what is|what s|what\'s|tell me|can you tell me|could you tell me|show me) )?(?:the )?(?:current |today\'s |todays )?(?:date|day)(?: is it today| is it| today| of the week| right now)?|which day is it|what day is it(?: today)?|what day of the week is it|aaj kya din hai|aaj kon sa din hai|aaj ki date kya hai|aaj ki tareekh kya hai|آج کیا دن ہے|آج کی تاریخ کیا ہے', t):
        return 'date'
    return 'unknown'


def search_topic(command):
    text = clean_command(command)
    match = re.match(r'^(?:(?:can|could|would) you\s+)?(?:please\s+)?(?:search(?: the web| online| on google)?(?: for)?|google|look up|find (?:information )?(?:online )?about|web search|سرچ کرو|تلاش کرو)(?:\s+(.+))?$', text)
    if match:
        # Keep spelling, punctuation and case in the actual search query.
        raw = command.strip()
        raw = re.sub(r"^(?:(?:hey|hi|hello|okay|ok) nova\s+|nova\s+|please\s+|kindly\s+)+", "", raw, flags=re.I)
        original = re.match(r"^(?:(?:can|could|would) you\s+)?(?:please\s+)?(?:search(?: the web| online| on google)?(?: for)?|google|look up|find (?:information )?(?:online )?about|web search|سرچ کرو|تلاش کرو)(?:\s+(.+))?$", raw, re.I)
        return re.sub(r"\s+(?:please|kindly|nova)[.?!]*$", "", original[1], flags=re.I).rstrip("?!.") if original and original[1] else (match[1] or "")
    return re.sub(r'\s+(?:search karo|google karo)$', '', text) if re.search(r'\b(?:search karo|google karo)$', text) else ''


def search_web(topic, say):
    if not topic.strip():
        say('Please tell me a topic to search for.')
        return
    try:
        opened = webbrowser.open('https://www.google.com/search?' + urlencode({'q': topic}))
        say(f'Opening a search for {topic}.' if opened else 'No web browser could be opened.')
    except (OSError, webbrowser.Error):
        say('Sorry, I could not open the browser.')


def respond_common(command, say, listen=None, advanced=False):
    label = common_intent(command)
    if label == 'empty':
        return True
    if label == 'exit':
        say('Goodbye! Have a nice day.')
        return False
    if label == 'greeting':
        say('Wa Alaikum Assalam! How can I help you?' if re.search(r'\b(?:assalam|salam)|السلام', normalize(command)) else 'Hello! I am NOVA. How can I help you?')
    elif label == 'wellbeing':
        say('I am doing well, thank you for asking! How are you?')
    elif label == 'fine':
        say('Glad to hear that! How can I help you today?')
    elif label == 'thanks':
        say('You are welcome!')
    elif label == 'identity':
        say('My name is NOVA. I am your Python voice assistant.')
    elif label == 'help':
        say('I can tell the time and date, search Google, and respond to greetings.' + (' I can also check weather, set reminders, send test emails, and answer questions from my knowledge base.' if advanced else ''))
    elif label in {'time', 'date', 'both'}:
        now = datetime.now()
        if label in {'time', 'both'}:
            say(now.strftime('The time is %I:%M %p.'))
        if label in {'date', 'both'}:
            say(now.strftime('Today is %A, %d %B %Y.'))
    elif label == 'search':
        topic = search_topic(command)
        if not topic and listen:
            say('What would you like to search for?')
            topic = listen()
        if normalize(topic) in {'cancel', 'never mind', 'exit', 'stop', 'bye'}:
            say('Search cancelled.')
        else:
            search_web(topic, say)
    else:
        return None
    return True


class VoiceIO:
    def __init__(self, text=False, silent=False, language='en-IN', mic=None, energy=None):
        self.text, self.language, self.energy = text, language, energy
        self.audio_lock = Lock()
        self.queue = Queue()
        self.misses = 0
        self.next_prompt = 0.0
        self.worker = Thread(target=self._speaker, args=(silent,), daemon=True)
        self.worker.start()
        if not text:
            try:
                import speech_recognition as sr
                self.sr = sr
                self.recognizer = sr.Recognizer()
                self.recognizer.operation_timeout = 12
                self.recognizer.pause_threshold = 1.15
                self.recognizer.phrase_threshold = 0.25
                self.recognizer.non_speaking_duration = 0.5
                self.microphone = sr.Microphone(device_index=mic)
                print(f'Calibrating microphone ({language}). Stay quiet for 1.2 seconds...', flush=True)
                with self.microphone as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=1.2)
                if energy is not None:
                    self.recognizer.energy_threshold = energy
                    self.recognizer.dynamic_energy_threshold = False
                print(f'Microphone ready. Energy threshold: {self.recognizer.energy_threshold:.0f}')
            except (ImportError, OSError, AttributeError, RuntimeError, ValueError, AssertionError) as exc:
                print(f'Microphone setup: {exc}')
                self.text = True
                self.say('Microphone unavailable. Switching to keyboard input.')

    def _speaker(self, silent):
        engine = None
        if not silent:
            try:
                import pyttsx3
                engine = pyttsx3.init()
                engine.setProperty('rate', 165)
            except Exception:
                print('Audio output unavailable; displaying text instead.')
        while True:
            message, done = self.queue.get()
            try:
                if message is None:
                    return
                print('NOVA:', message, flush=True)
                if engine is not None:
                    engine.say(message)
                    engine.runAndWait()
                    time.sleep(0.35)  # let speaker echo decay before opening microphone
            except Exception:
                print('Speech output failed; see the printed response.')
                engine = None
            finally:
                done.set()

    def say(self, message):
        # A timer must not talk into an active microphone capture.
        with self.audio_lock:
            done = Event()
            self.queue.put((message, done))
            done.wait()

    def listen(self):
        if self.text:
            return input('You: ').strip()
        sr = self.sr
        try:
            with self.audio_lock:
                print('Listening... (speak now)', flush=True)
                with self.microphone as source:
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=15)
            command = self.recognizer.recognize_google(audio, language=self.language)
            if not command.strip():
                return ''
            self.misses = 0
            self.next_prompt = 0.0
            print('You:', command, flush=True)
            return command.strip()
        except sr.WaitTimeoutError:
            # Silence is not a failed command. Do not speak over the user.
            return ''
        except sr.UnknownValueError:
            self.misses += 1
            print('[Unclear audio detected]', flush=True)
            now = time.monotonic()
            if now >= self.next_prompt:
                self.next_prompt = now + 20
                self.say('I could not hear that clearly. Please repeat.')
            if self.misses >= 3:
                print('Tip: move closer to the microphone or try another --language / --mic.', flush=True)
                self.misses = 0
        except sr.RequestError:
            self.say('Online speech recognition is unavailable. Switching to keyboard input.')
            self.text = True
        except (OSError, RuntimeError):
            self.say('Microphone error. Switching to keyboard input.')
            self.text = True
        return ''

    def close(self):
        done = Event()
        self.queue.put((None, done))
        done.wait()
        self.worker.join()


def handle(command, say):
    result = respond_common(command, say)
    if result is None:
        say('I did not understand that command. Please repeat or say help to hear what I can do.')
        return True
    return result


def parse_args(title):
    parser = argparse.ArgumentParser(description=f'NOVA V2 - {title}')
    parser.add_argument('--text', action='store_true', help='Keyboard input')
    parser.add_argument('--silent', action='store_true', help='Disable speech output')
    parser.add_argument('--language', default='en-IN', help='Recognition locale: en-IN, en-US, en-GB or ur-PK')
    parser.add_argument('--mic', type=int, help='Microphone device index')
    parser.add_argument('--energy', type=int, help='Fixed microphone energy threshold; higher rejects more noise')
    parser.add_argument('--list-mics', action='store_true', help='List microphone devices and exit')
    args = parser.parse_args()
    if args.energy is not None and args.energy <= 0:
        parser.error('--energy must be positive')
    if args.list_mics:
        try:
            import speech_recognition as sr
            for index, name in enumerate(sr.Microphone.list_microphone_names()):
                print(f'{index}: {name}')
        except (ImportError, OSError, AttributeError) as exc:
            print(f'Unable to list microphones: {exc}')
        return None
    return args


def run():
    args = parse_args('Beginner')
    if args is None:
        return
    io = VoiceIO(args.text, args.silent, args.language, args.mic, args.energy)
    try:
        io.say('Hello! NOVA Beginner V2 is ready. Say help to hear my commands.')
        while True:
            result = respond_common(io.listen(), io.say, io.listen)
            if result is False:
                break
            if result is None:
                io.say('I did not understand that command. Please repeat or say help to hear what I can do.')
    except (KeyboardInterrupt, EOFError):
        io.say('Goodbye!')
    finally:
        io.close()


if __name__ == '__main__':
    run()
