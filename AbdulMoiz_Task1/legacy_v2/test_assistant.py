"""Run: python -m unittest -v test_assistant"""
import unittest
from unittest.mock import Mock, patch
from threading import Event
import os
import beginner
import advanced


class TestNOVA(unittest.TestCase):
    def test_greeting(self):
        say = Mock()
        self.assertTrue(beginner.handle('Hello', say))
        self.assertIn('Hello', say.call_args.args[0])

    def test_time_date(self):
        say = Mock()
        beginner.handle('What is the time and date?', say)
        self.assertIn('The time is', say.call_args_list[0].args[0])
        self.assertIn('Today is', say.call_args_list[1].args[0])

    @patch('beginner.webbrowser.open', return_value=True)
    def test_search(self, browser):
        beginner.handle('Search for Python programming', Mock())
        browser.assert_called_once_with('https://www.google.com/search?q=Python+programming')

    def test_unknown_and_exit(self):
        say = Mock()
        self.assertTrue(beginner.handle('xyz', say))
        self.assertIn('repeat', say.call_args.args[0])
        self.assertFalse(beginner.handle('exit', say))

    def test_nlp(self):
        self.assertEqual(advanced.intent('Could you let me know the current time please?'), 'time')
        self.assertEqual(advanced.intent('What day is it today?'), 'date')
        self.assertEqual(advanced.intent('Could you search for Python tutorials?'), 'search')
        self.assertEqual(advanced.search_topic('Could you search for Python tutorials?'), 'Python tutorials')

    def test_duration(self):
        self.assertEqual(advanced.duration('remind me in five seconds'), 5)
        self.assertEqual(advanced.duration('set an alarm for 2 minutes'), 120)
        self.assertIsNone(advanced.duration('0 seconds'))
        self.assertIsNone(advanced.duration('48 hours'))

    def test_reminder(self):
        io = Mock()
        alerted = Event()
        io.say.side_effect = lambda msg: alerted.set() if msg.startswith('Reminder!') else None
        a = advanced.Assistant(io)
        try:
            a.remind(0.05, 'Study')
            self.assertTrue(alerted.wait(2))
            io.say.assert_called_with('Reminder! Study')
        finally:
            a.close()

    def test_knowledge(self):
        self.assertIn('Islamabad', advanced.knowledge_answer('Can you tell me what is the capital of Pakistan?'))
        self.assertIsNone(advanced.knowledge_answer('What is the capital of Japan?'))

    def test_custom(self):
        io = Mock()
        a = advanced.Assistant(io)
        a.handle('motivate me')
        self.assertIn('Keep learning', io.say.call_args.args[0])
        a.close()

    @patch.dict(os.environ, {'OPENWEATHER_API_KEY': 'dummy'})
    @patch('advanced.requests.get')
    def test_weather_mock(self, get):
        geo, current = Mock(), Mock()
        geo.json.return_value = [{'lat': 31.5, 'lon': 74.3, 'name': 'Lahore', 'country': 'PK'}]
        current.json.return_value = {'weather': [{'description': 'clear sky'}], 'main': {'temp': 20, 'humidity': 50}}
        get.side_effect = [geo, current]
        self.assertIn('20 degrees Celsius', advanced.weather('Lahore'))
        self.assertEqual(get.call_count, 2)

    @patch.dict(os.environ, {'OPENWEATHER_API_KEY': ''})
    def test_weather_missing_key(self):
        self.assertIn('OPENWEATHER_API_KEY', advanced.weather('Lahore'))

    @patch.dict(os.environ, {'SMTP_EMAIL': 'sender@example.com', 'SMTP_PASSWORD': 'dummy', 'TEST_RECIPIENT': 'receiver@example.com'})
    @patch('advanced.smtplib.SMTP_SSL')
    def test_email_mock(self, smtp):
        self.assertIn('successfully', advanced.send_test_email('Test', 'Hello'))
        server = smtp.return_value.__enter__.return_value
        msg = server.send_message.call_args.args[0]
        self.assertEqual(msg['To'], 'receiver@example.com')
        self.assertEqual(msg['Subject'], 'Test')

    @patch.dict(os.environ, {'SMTP_EMAIL': 'sender@example.com', 'SMTP_PASSWORD': 'dummy', 'TEST_RECIPIENT': 'receiver@example.com'})
    @patch('advanced.send_test_email')
    def test_email_cancel(self, send):
        io = Mock()
        io.listen.side_effect = ['Test', 'Hello', 'no']
        a = advanced.Assistant(io)
        a.handle('send an email')
        send.assert_not_called()
        a.close()

    @patch.dict(os.environ, {'SMTP_EMAIL': 'sender@example.com', 'SMTP_PASSWORD': 'dummy', 'TEST_RECIPIENT': 'receiver@example.com'})
    @patch('advanced.send_test_email', return_value='Test email sent successfully.')
    def test_email_confirm(self, send):
        io = Mock()
        io.listen.side_effect = ['Test', 'Hello', 'confirm send']
        a = advanced.Assistant(io)
        a.handle('send an email')
        send.assert_called_once_with('Test', 'Hello')
        a.close()


if __name__ == '__main__':
    unittest.main()
