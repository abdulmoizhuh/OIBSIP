"""Regression tests based on the user's transcript and simulated microphone/API failures."""
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
from threading import Lock
import os
import beginner as b
import advanced as a


class TestConversation(unittest.TestCase):
    def test_transcript_both_tiers(self):
        cases = {'hello how are you':'doing well', 'how are you':'doing well',
                 'kya hal hai':'doing well', 'kya haal hai':'doing well',
                 'how you can help me':'I can tell', 'hello':'Hello!',
                 'how':'did not understand', 'کیا حال ہے':'doing well',
                 'Hey Nova, how are you doing today?':'doing well',
                 'thanks':'welcome', 'I am fine':'Glad to hear',
                 'what is your name':'My name is NOVA', 'help':'I can tell',
                 'what time is it':'The time is', 'what day is it today':'Today is',
                 'time kya hai':'The time is', 'آج کی تاریخ کیا ہے':'Today is'}
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                say=Mock(); b.handle(phrase, say)
                self.assertIn(expected, say.call_args.args[0])
                io=Mock(); assistant=a.Assistant(io)
                try:
                    assistant.handle(phrase)
                    self.assertIn(expected, io.say.call_args.args[0])
                finally: assistant.close()

    def test_silence_both(self):
        say=Mock(); self.assertTrue(b.handle('',say)); say.assert_not_called()
        io=Mock(); assistant=a.Assistant(io)
        self.assertTrue(assistant.handle(' ')); io.say.assert_not_called(); assistant.close()

    def test_intent_priority(self):
        for phrase, expected in [('search for the current weather','search'),('search for date formats','search'),('what is time complexity','qa'),('how','qa'),('do not send an email','unknown'),('what is an email','qa'),('could you send a test email','email'),('set a timer for five seconds','reminder'),('what is the weather in Lahore','weather'),('Lahore ka mausam kaisa hai','weather')]:
            with self.subTest(phrase=phrase): self.assertEqual(a.intent(phrase),expected)

    @patch('beginner.webbrowser.open',return_value=True)
    def test_search_punctuation(self, browser):
        b.handle('Could you search for C++ tutorials?', Mock())
        self.assertEqual(browser.call_args.args[0], 'https://www.google.com/search?q=C%2B%2B+tutorials')

    @patch('beginner.webbrowser.open',return_value=True)
    def test_search_followup(self, browser):
        b.respond_common('search',Mock(),lambda:'Python programming')
        browser.assert_called_once()

    @patch('beginner.webbrowser.open')
    def test_search_cancel(self, browser):
        b.respond_common('search',Mock(),lambda:'cancel'); browser.assert_not_called()

    @patch('advanced.search_web')
    def test_qa_unknown_confirm(self, search):
        io=Mock(); io.listen.return_value='yes'; assistant=a.Assistant(io)
        assistant.handle('What is the capital of Japan?'); search.assert_called_once(); assistant.close()

    @patch('advanced.search_web')
    def test_qa_unknown_decline(self, search):
        io=Mock(); io.listen.return_value='no'; assistant=a.Assistant(io)
        assistant.handle('What is the capital of Japan?'); search.assert_not_called(); assistant.close()

    @patch('advanced.weather',return_value='Weather result')
    def test_weather_city_and_followup(self, weather):
        io=Mock(); assistant=a.Assistant(io)
        assistant.handle('what is the weather in Bahawalpur'); weather.assert_called_with('bahawalpur')
        io.listen.return_value='Karachi'; assistant.handle('weather'); weather.assert_called_with('Karachi'); assistant.close()

    @patch('advanced.send_test_email')
    @patch.dict(os.environ,{'SMTP_EMAIL':'a@example.com','SMTP_PASSWORD':'dummy','TEST_RECIPIENT':'b@example.com'})
    def test_email_cancel_subject(self, send):
        io=Mock(); io.listen.return_value='cancel'; assistant=a.Assistant(io)
        assistant.handle('send an email'); send.assert_not_called(); self.assertEqual(io.listen.call_count,1); assistant.close()

    def test_duration_edge_cases(self):
        for phrase, expected in [('twenty five seconds',25),('1.5 minutes',90),('24 hours',86400),('-5 seconds',None),('25 hours',None)]:
            self.assertEqual(a.duration(phrase),expected)

    def test_knowledge_no_false_match(self):
        self.assertIsNone(a.knowledge_answer('what is the capital of Japan'))
        self.assertIsNone(a.knowledge_answer('what is the capital of Pakistan in 1900'))


class WaitTimeoutError(Exception): pass
class UnknownValueError(Exception): pass
class RequestError(Exception): pass

class TestVoiceSimulation(unittest.TestCase):
    def make_io(self):
        io=b.VoiceIO.__new__(b.VoiceIO)
        io.text=False; io.language='en-IN'; io.audio_lock=Lock(); io.misses=0; io.next_prompt=0
        io.sr=SimpleNamespace(WaitTimeoutError=WaitTimeoutError,UnknownValueError=UnknownValueError,RequestError=RequestError)
        io.microphone=Mock(); io.microphone.__enter__=Mock(return_value=Mock()); io.microphone.__exit__=Mock(return_value=False)
        io.recognizer=Mock(); io.say=Mock(); return io

    def test_timeout_silent(self):
        io=self.make_io(); io.recognizer.listen.side_effect=WaitTimeoutError
        self.assertEqual(io.listen(),''); io.say.assert_not_called()

    def test_unclear_cooldown(self):
        io=self.make_io(); io.recognizer.recognize_google.side_effect=UnknownValueError
        with patch('beginner.time.monotonic',side_effect=[100,101,102,125]):
            for _ in range(4): self.assertEqual(io.listen(),'')
        self.assertEqual(io.say.call_count,2)

    def test_network_failure_keyboard(self):
        io=self.make_io(); io.recognizer.recognize_google.side_effect=RequestError
        self.assertEqual(io.listen(),''); self.assertTrue(io.text)
        with patch('builtins.input',return_value='hello'): self.assertEqual(io.listen(),'hello')

    def test_mic_failure_keyboard(self):
        io=self.make_io(); io.recognizer.listen.side_effect=OSError
        self.assertEqual(io.listen(),''); self.assertTrue(io.text)

    def test_recognition_config(self):
        io=self.make_io(); io.language='ur-PK'; io.recognizer.recognize_google.return_value='کیا حال ہے'
        self.assertEqual(io.listen(),'کیا حال ہے')
        self.assertEqual(io.recognizer.listen.call_args.kwargs,{'timeout':5,'phrase_time_limit':15})
        self.assertEqual(io.recognizer.recognize_google.call_args.kwargs,{'language':'ur-PK'})

    def test_speech_worker_silent(self):
        io=b.VoiceIO(text=True,silent=True)
        try: io.say('first'); io.say('second')
        finally: io.close()
        self.assertFalse(io.worker.is_alive())

if __name__=='__main__': unittest.main()
