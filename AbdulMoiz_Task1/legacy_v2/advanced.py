"""NOVA advanced: NLTK intent recognition, weather, email, reminders and local QA."""
import json
import os
from pathlib import Path
import re
import smtplib
import ssl
from email.message import EmailMessage
from threading import Timer, Lock

import nltk
from nltk.stem import PorterStemmer
import requests
from dotenv import load_dotenv
from beginner import VoiceIO, search_web, common_intent, respond_common, clean_command, normalize, parse_args, search_topic

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
STEMMER = PorterStemmer()
# NLTK stemming is used to normalize knowledge-base queries. Intent routing is
# deliberately conservative: a short or incomplete utterance must not become an action.
def tokens(text):
    return tuple(STEMMER.stem(w.lower()) for w in nltk.tokenize.RegexpTokenizer(r"[A-Za-z0-9]+").tokenize(text))


def intent(text):
    common = common_intent(text)
    if common != 'unknown':
        return common
    t = clean_command(text)
    t = re.sub(r'^(?:can|could|would) you (?:please )?', '', t)
    if re.match(r'^(?:send|compose|write) (?:me )?(?:a |an |the |test )?(?:test )?(?:email|e-mail)\b|^email(?: my friend)?$|^email bhejo$|^ای میل بھیجو$', t):
        return 'email'
    if re.match(r'^(?:remind me|set (?:a |an )?(?:reminder|timer|alarm)|start (?:a )?timer|reminder|timer)(?: |$)', t):
        return 'reminder'
    if re.match(r"^(?:what(?: is| s|'s)? (?:the )?|how (?:is| s|'s) (?:the )?|tell me (?:the |about the )?|check (?:the )?|show me (?:the )?)?(?:current )?(?:weather|temperature)(?: |$)", t) or re.search(r'\b(?:weather|mausam|mosam) (?:kaisa hai|kesa hai|batao)$', t) or re.match(r'^.+? (?:کا|میں) موسم(?: کیسا ہے| بتائیں)?$', t) or t == 'موسم':
        return 'weather'
    if re.match(r'^(?:what|who|where|when|why|how|which|define|explain|tell me about)\b', t):
        return 'qa'
    return 'unknown'


NUMBERS = dict(zip('one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty'.split(), list(range(1, 21)) + [30, 40, 50, 60]))


def duration(text):
    # Accept digits, single number words, or a tens-and-units phrase.
    number_words = '|'.join(NUMBERS)
    units = 'one|two|three|four|five|six|seven|eight|nine'
    m = re.search(r'(?<![\w.-])(\d+(?:\.\d+)?|(?:twenty|thirty|forty|fifty|sixty)[ -](?:' + units + r')|' + number_words + r')\s*(seconds?|minutes?|hours?)\b', text.lower())
    if not m:
        return None
    word = m[1].replace('-', ' ')
    if ' ' in word:
        value = sum(NUMBERS[part] for part in word.split())
    else:
        value = float(NUMBERS[word]) if word in NUMBERS else float(word)
    seconds = value * {'second': 1, 'minute': 60, 'hour': 3600}[m[2].rstrip('s')]
    return seconds if 1 <= seconds <= 86400 else None


def weather_city(text):
    t = clean_command(text)
    match = re.search(r'\b(?:in|for|at|of)\s+(.+)', t)
    if not match:
        match = re.match(r'(.+?) (?:ka )?(?:weather|mausam|mosam)(?: kaisa hai| kesa hai| batao)?$', t)
    if not match:
        match = re.match(r'(.+?) (?:کا|میں) موسم(?: کیسا ہے| بتائیں)?$', t)
    if not match:
        match = re.match(r'^(?:weather|temperature) (?!today$|now$|right now$)(.+)', t)
    return re.sub(r'\s+(?:today|right now|now|please)$', '', match[1]).strip() if match else ''


def weather(city):
    key = os.getenv('OPENWEATHER_API_KEY', '').strip()
    if not key:
        return 'Set OPENWEATHER_API_KEY in your .env file first.'
    try:
        response = requests.get('https://api.openweathermap.org/geo/1.0/direct', params={'q': city, 'limit': 1, 'appid': key}, timeout=8)
        response.raise_for_status()
        locations = response.json()
        if not locations:
            return 'City not found. Please try a city and country code.'
        loc = locations[0]
        response = requests.get('https://api.openweathermap.org/data/2.5/weather', params={'lat': loc['lat'], 'lon': loc['lon'], 'appid': key, 'units': 'metric'}, timeout=8)
        response.raise_for_status()
        data = response.json()
        return f"Current weather in {loc['name']}, {loc['country']}: {data['weather'][0]['description']}, {data['main']['temp']:.0f} degrees Celsius, humidity {data['main']['humidity']} percent."
    except (requests.RequestException, KeyError, ValueError, TypeError, IndexError):
        return 'Weather is unavailable. Check your internet, API key and city name.'


def load_mapping(filename):
    try:
        data = json.loads((ROOT / filename).read_text(encoding='utf-8'))
        return {k.lower().strip(' .?!'): v for k, v in data.items() if isinstance(v, str) and k.strip()} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def knowledge_answer(text):
    mapping = load_mapping('knowledge_base.json')
    clean = re.sub(r'^(?:can you tell me|could you tell me|please tell me|tell me)\s+', '', clean_command(text))
    if clean in mapping:
        return mapping[clean]
    query = tokens(clean)
    # Exact stem equivalence accepts inflections without guessing another fact.
    matches = {answer for k, answer in mapping.items() if query and query == tokens(k)}
    return next(iter(matches)) if len(matches) == 1 else None


def send_test_email(subject, body):
    # Only a preconfigured test recipient; never accept arbitrary spoken addresses.
    sender = os.getenv('SMTP_EMAIL', '').strip()
    recipient = os.getenv('TEST_RECIPIENT', '').strip()
    password = os.getenv('SMTP_PASSWORD', '')
    if not all((sender, recipient, password)):
        return 'Configure your test email credentials and recipient in .env first.'
    try:
        msg = EmailMessage()
        msg['From'], msg['To'], msg['Subject'] = sender, recipient, subject
        msg.set_content(body)
        with smtplib.SMTP_SSL(os.getenv('SMTP_HOST', 'smtp.gmail.com'), int(os.getenv('SMTP_PORT', '465')), context=ssl.create_default_context(), timeout=15) as server:
            server.login(sender, password)
            server.send_message(msg)
        return 'Test email sent successfully.'
    except (OSError, smtplib.SMTPException, ValueError):
        return 'Email could not be sent. Check your test account settings and connection.'


class Assistant:
    def __init__(self, io):
        self.io = io
        self.timers = []
        self.lock = Lock()
        self.closed = False

    def close(self):
        with self.lock:
            self.closed = True
            for timer in self.timers:
                timer.cancel()
        for timer in self.timers:
            timer.join()

    def remind(self, seconds, message):
        def alert():
            with self.lock:
                if self.closed:
                    return
            self.io.say('Reminder! ' + message)
        timer = Timer(seconds, alert)
        timer.daemon = True
        self.timers.append(timer)
        timer.start()

    def handle(self, command):
        if not command.strip():
            return True
        say = self.io.say
        text = clean_command(command)
        result = respond_common(command, say, self.io.listen, advanced=True)
        if result is not None:
            return result
        label = intent(command)
        if label not in {'email', 'reminder', 'weather'}:
            custom = load_mapping('custom_commands.json')
            if text in custom:
                say(custom[text])
                return True
            answer = knowledge_answer(command)
            if answer:
                say(answer)
                return True
        if label == 'weather':
            city = weather_city(command)
            if not city:
                say('Which city would you like the current weather for?')
                city = self.io.listen()
            if normalize(city) in {'cancel', 'exit', 'stop', 'never mind', 'bye'}:
                say('Weather request cancelled.')
            else:
                say(weather(city) if city else 'No city provided. Try saying weather in Lahore.')
        elif label == 'reminder':
            seconds = duration(command)
            if seconds is None:
                say('How long? For example, five minutes or ten seconds.')
                seconds = duration(self.io.listen())
            if seconds is None:
                say('Reminder cancelled. Please use a duration from one second to 24 hours.')
            else:
                task = re.search(r'\bremind me to (.+?)(?:\s+in\s+.+?\s+(?:seconds?|minutes?|hours?)\b|$)', command, re.I)
                message = task[1].strip(' .?!') if task else 'Your timer has finished.'
                say(f'Reminder set for {seconds:g} seconds.')
                self.remind(seconds, message)
        elif label == 'email':
            if not all(os.getenv(k) for k in ('SMTP_EMAIL', 'SMTP_PASSWORD', 'TEST_RECIPIENT')):
                say('Set up your dummy email account in .env first.')
                return True
            say('What is the email subject?')
            subject = self.io.listen()
            if not subject or normalize(subject) in {'cancel', 'exit', 'stop', 'never mind', 'bye'}:
                say('Email cancelled.')
                return True
            say('What is the email message?')
            body = self.io.listen()
            if not body or normalize(body) in {'cancel', 'exit', 'stop', 'never mind', 'bye'}:
                say('Email cancelled.')
                return True
            print('Recipient:', os.getenv('TEST_RECIPIENT'))
            say(f'Subject: {subject}. Message: {body}. Say confirm send to send the test email, or anything else to cancel.')
            if normalize(self.io.listen()) == 'confirm send':
                say(send_test_email(subject, body))
            else:
                say('Email cancelled.')
        elif label == 'qa' and len(tokens(command)) >= 3:
            say('I do not have a verified answer in my knowledge base. Would you like me to search Google? Say yes or no.')
            if normalize(self.io.listen()) in {'yes', 'yes please', 'sure', 'search', 'search it', 'haan', 'ہاں'}:
                search_web(command, say)
            else:
                say('Okay, no search opened.')
        else:
            say('I did not understand that command. Please repeat or say help to hear what I can do.')
        return True


def main():
    args = parse_args('Advanced')
    if args is None:
        return
    io = VoiceIO(args.text, args.silent, args.language, args.mic, args.energy)
    assistant = Assistant(io)
    try:
        io.say('Hello! NOVA Advanced V2 is ready. Say help to hear my commands.')
        while assistant.handle(io.listen()):
            pass
    except (KeyboardInterrupt, EOFError):
        io.say('Goodbye!')
    finally:
        assistant.close()
        io.close()


if __name__ == '__main__':
    main()
