"""Regression checks with no real account, microphone, or network access."""
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

import verify
from nova.config import ROOT, status, vosk_path
from nova.core import Assistant
from nova.services import AI, Mail, ServiceError


class ConfigurationTests(unittest.TestCase):
    @patch.dict(os.environ, {'AI_PROVIDER': 'gemini', 'GEMINI_API_KEY': 'dummy', 'AI_MODEL': ' '})
    def test_key_alone_is_incomplete(self):
        self.assertFalse(status()['AI (gemini)'])
        with self.assertRaisesRegex(ServiceError, 'AI_MODEL'):
            AI().answer('test')

    @patch.dict(os.environ, {'AI_PROVIDER': 'openai', 'OPENAI_API_KEY': '', 'AI_MODEL': 'test'})
    def test_provider_specific_missing_key(self):
        self.assertFalse(status()['AI (openai)'])
        with self.assertRaisesRegex(ServiceError, 'OPENAI_API_KEY'):
            AI().answer('test')

    @patch.dict(os.environ, {'AI_PROVIDER': 'gemini', 'GEMINI_API_KEY': 'dummy', 'AI_MODEL': 'test'})
    def test_ai_ready(self):
        self.assertTrue(status()['AI (gemini)'])

    @patch.dict(os.environ, {'VOSK_MODEL': 'models/example'})
    def test_relative_model_path(self):
        self.assertEqual(vosk_path(), ROOT / 'models' / 'example')

    @patch.dict(os.environ, {'VOSK_MODEL': ''})
    def test_wav_requires_offline_model(self):
        with self.assertRaisesRegex(ServiceError, 'VOSK_MODEL'):
            verify.check_offline('sample.wav')


@patch.dict(os.environ, {'SMTP_EMAIL': 'sender@example.com', 'SMTP_PASSWORD': 'dummy',
                         'TEST_RECIPIENT': 'test@example.com', 'SMTP_HOST': 'smtp.example.com',
                         'SMTP_PORT': '465'})
class MailTests(unittest.TestCase):
    @patch('nova.services.smtplib.SMTP_SSL')
    def test_check_login_never_sends(self, smtp):
        server = smtp.return_value.__enter__.return_value
        self.assertIn('login succeeded', Mail().check_login())
        server.login.assert_called_once_with('sender@example.com', 'dummy')
        server.send_message.assert_not_called()

    @patch('nova.services.smtplib.SMTP_SSL')
    def test_cli_decline_never_connects(self, smtp):
        with patch.object(sys, 'argv', ['verify.py', 'email']), patch('builtins.print'), patch('builtins.input', return_value='no'):
            verify.main()
        smtp.assert_not_called()

    @patch('nova.services.smtplib.SMTP_SSL')
    def test_assistant_preview_then_send(self, smtp):
        server = smtp.return_value.__enter__.return_value
        server.send_message.return_value = {}
        with tempfile.TemporaryDirectory() as directory:
            assistant = Assistant(lambda _: None, directory=directory)
            try:
                for text in ('send email', 'test recipient', 'Subject', 'Message'):
                    result = assistant.handle(text)
                self.assertIn('Email preview', result)
                smtp.assert_not_called()
                self.assertIn('accepted', assistant.handle('confirm send'))
                server.send_message.assert_called_once()
                self.assertEqual(server.send_message.call_args.args[0]['To'], 'test@example.com')
            finally:
                assistant.close()


class CommandTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.assistant = Assistant(lambda _: None, directory=directory.name)
        self.addCleanup(self.assistant.close)

    @patch.dict(os.environ, {'WIKIPEDIA_ENABLED': 'true'})
    def test_wikipedia_bypasses_ai(self):
        with patch.object(self.assistant.ai, 'answer') as ai, patch.object(self.assistant.wiki, 'answer', return_value='article') as wiki:
            self.assertEqual(self.assistant.handle('Wikipedia prime number'), 'article')
            wiki.assert_called_once_with('prime number')
            ai.assert_not_called()

    @patch.dict(os.environ, {'WIKIPEDIA_ENABLED': 'false'})
    def test_wikipedia_disabled(self):
        with patch.object(self.assistant.wiki, 'answer') as wiki:
            self.assertIn('disabled', self.assistant.handle('Wikipedia prime number'))
            wiki.assert_not_called()

    @patch.dict(os.environ, {'OPENWEATHER_API_KEY': 'dummy'})
    @patch('nova.services.get_json')
    def test_weather_command_through_geocoding_and_cache(self, request):
        request.side_effect = [
            [{'name': 'Bahawalpur', 'country': 'PK', 'lat': 29.4, 'lon': 71.7}],
            {'main': {'temp': 23, 'feels_like': 24, 'humidity': 50, 'pressure': 1000},
             'wind': {'speed': 3}, 'weather': [{'description': 'clear'}]},
        ]
        command = 'weather in Bahawalpur, Pakistan'
        self.assertIn('23.0 degrees C', self.assistant.handle(command))
        self.assertIn('cached', self.assistant.handle(command))
        self.assertEqual(request.call_count, 2)
        self.assertEqual(request.call_args_list[0].args[1]['q'], 'Bahawalpur,PK')
