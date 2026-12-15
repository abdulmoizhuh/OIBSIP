"""Command line and voice-mode entry point."""
import argparse
from .config import env, flag, status
from .core import Assistant
from .speech import Speaker, Listener, WakeGate

def main(beginner=False):
    p=argparse.ArgumentParser(description='NOVA V3.0'); p.add_argument('--text',action='store_true');p.add_argument('--silent',action='store_true');p.add_argument('--language',default=env('LANGUAGE','en-IN'));p.add_argument('--mic',type=int);p.add_argument('--energy',type=float);p.add_argument('--list-mics',action='store_true');p.add_argument('--wake',action='store_true');p.add_argument('--diagnostics',action='store_true');args=p.parse_args()
    if args.diagnostics:
        print('Configured (not live verified):',status());return
    if args.list_mics:
        try:
            import speech_recognition as sr
            for i,name in enumerate(sr.Microphone.list_microphone_names()):print(i,name)
        except Exception:print('Microphone enumeration unavailable.')
        return
    speaker=Speaker(args.silent,lambda s:print('[NOVA]',s) if s not in ('Ready','Speaking') else None)
    def emit(text):print('NOVA:',text,flush=True);speaker.say(text,wait=True)
    def alert(text):print('\nNOVA:',text,flush=True);speaker.say(text)
    engine=Assistant(emit,alert,beginner=beginner); listener=Listener(speaker,args.language,args.mic,args.energy,lambda s:print('[NOVA]',s) if s!='Ready' else None);gate=WakeGate(args.wake or flag('WAKE_ENABLED'),env('WAKE_PHRASES','hey nova,hello nova,ok nova').split(',')); text_mode=args.text
    print('NOVA V3.0 — configured integrations:',status());emit('Hello! NOVA is ready. Say help for commands.')
    try:
        while not engine.closed:
            if text_mode:command=input('You: ')
            else:
                command=listener.listen(gate.phrases if gate.enabled and not gate.active and env('VOSK_MODEL') else None)
                if command is None:text_mode=True;print('Switched to keyboard input.');continue
                if not command:continue
                print('You:',command)
                command=gate.accept(command)
                if command is None:continue
                if not command:emit('I am listening.');continue
                if command.lower() in ('standby','go to sleep'):gate.standby();emit('Standby mode.');continue
            if command.lower()=='stop speech':speaker.interrupt();continue
            engine.handle(command)
    except (KeyboardInterrupt,EOFError):print('\nGoodbye!')
    finally:engine.close();speaker.close()
