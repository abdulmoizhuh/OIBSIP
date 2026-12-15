"""Explicit live checks. Only the confirmed email check sends a message."""
import argparse

from nova.config import status, env, flag, vosk_path
from nova.services import AI, Weather, Wikipedia, Mail, ServiceError, valid_email
from nova.speech import Speaker, Listener


def check_offline(filename):
    if not vosk_path() or not vosk_path().is_dir():
        raise ServiceError('Set VOSK_MODEL to the extracted model folder in .env.')
    try:
        import speech_recognition as sr
        with sr.AudioFile(filename) as source:
            audio = sr.Recognizer().record(source, duration=12)
        text = Listener(None).recognize_offline(audio)
    except ImportError:
        raise ServiceError('Install requirements-voice.txt first.') from None
    except Exception:
        raise ServiceError('Could not decode audio. Check the Vosk model and PCM WAV file.') from None
    if not text:
        raise ServiceError('Vosk could not recognize speech in this sample.')
    return 'Offline transcript: ' + text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('service', choices=[
        'status', 'weather', 'forecast', 'ai', 'wiki', 'smtp', 'email', 'offline', 'audio'
    ])
    parser.add_argument('--wav', help='PCM WAV for offline transcription only (first 12 seconds)')
    args = parser.parse_args()
    if args.service == 'offline' and not args.wav:
        parser.error('offline requires --wav PATH')
    if args.wav and args.service != 'offline':
        parser.error('--wav is only available with offline')
    print('Configuration:', status())
    try:
        if args.service in ('weather', 'forecast'):
            print(Weather().fetch(env('DEFAULT_CITY', 'Bahawalpur'), forecast=args.service == 'forecast'))
        elif args.service == 'ai':
            print(AI().answer('Explain a Python for loop in one sentence.'))
        elif args.service == 'wiki':
            if not flag('WIKIPEDIA_ENABLED', True):
                raise ServiceError('Wikipedia is disabled in .env.')
            print(Wikipedia().answer('What is a prime number?'))
        elif args.service == 'smtp':
            print(Mail().check_login())
        elif args.service == 'email':
            recipient = env('TEST_RECIPIENT')
            if not valid_email(recipient):
                raise ServiceError('Set TEST_RECIPIENT to a controlled inbox in .env.')
            print('Test recipient:', recipient)
            if input('Type SEND TEST to send one test email to this controlled inbox: ') == 'SEND TEST':
                print(Mail().send(recipient, 'NOVA test', 'Authorized NOVA verification message.', True))
            else:
                print('Cancelled.')
        elif args.service == 'offline':
            print(check_offline(args.wav))
        elif args.service == 'audio':
            speaker = Speaker()
            try:
                speaker.say('NOVA audio test. Please say hello after this message.', True)
                print('Installed voices:', speaker.voices)
                text = Listener(speaker, status=print).listen()
                if not text:
                    raise ServiceError('No speech recognized. Check microphone and recognition settings.')
                print('Recognition:', text)
            finally:
                speaker.close()
    except ServiceError as error:
        print('Verification failed:', error)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
