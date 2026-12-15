"""Cross-platform regressions for file-handle cleanup and UTF-8 reading."""
import json
import logging
import tempfile
import unittest
from pathlib import Path

from nova.config import ROOT, read_json
from nova.core import Assistant


class WindowsCompatibilityTests(unittest.TestCase):
    def test_close_releases_log_file(self):
        with tempfile.TemporaryDirectory() as directory:
            assistant = Assistant(lambda _: None, directory=directory)
            handler = next(h for h in assistant.log.handlers if isinstance(h, logging.FileHandler))
            stream = handler.stream
            try:
                assistant.close()
                self.assertTrue(stream.closed)
                self.assertIsNone(handler.stream)
                self.assertNotIn(handler, assistant.log.handlers)
                self.assertFalse(assistant.reminders.thread.is_alive())
                (Path(directory) / 'nova.log').unlink()
            finally:
                assistant.close()

    def test_exit_then_close_releases_log(self):
        with tempfile.TemporaryDirectory() as directory:
            assistant = Assistant(lambda _: None, directory=directory)
            handler = next(h for h in assistant.log.handlers if isinstance(h, logging.FileHandler))
            try:
                assistant.handle('exit')
                self.assertTrue(assistant.closed)
                assistant.close()
                self.assertIsNone(handler.stream)
                assistant.close()
                self.assertIsNone(handler.stream)
            finally:
                assistant.close()

    def test_independent_assistants_do_not_close_each_others_log(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            a = Assistant(lambda _: None, directory=first)
            b = Assistant(lambda _: None, directory=second)
            try:
                ah = next(h for h in a.log.handlers if isinstance(h, logging.FileHandler))
                bh = next(h for h in b.log.handlers if isinstance(h, logging.FileHandler))
                self.assertIsNotNone(ah.stream)
                a.close()
                self.assertIsNone(ah.stream)
                self.assertIsNotNone(bh.stream)
                b.log.info('Independent logger remains active')
                self.assertIn('Independent logger remains active', (Path(second) / 'nova.log').read_text(encoding='utf-8'))
            finally:
                a.close()
                b.close()

    def test_knowledge_json_unicode_roundtrip(self):
        data = read_json(ROOT / 'data/knowledge_base.json', {})
        self.assertIn('Bras\u00edlia', data['what is the capital of brazil'])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'unicode.json'
            expected = {'city': 'Bras\u00edlia', 'greeting': '\u0633\u0644\u0627\u0645'}
            path.write_text(json.dumps(expected, ensure_ascii=False), encoding='utf-8')
            self.assertEqual(read_json(path, {}), expected)
