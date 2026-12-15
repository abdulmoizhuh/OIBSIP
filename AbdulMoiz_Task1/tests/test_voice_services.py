"""Additional mocked audio and AI adapter verification."""
import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch
from nova.speech import Listener
from nova.services import AI, ServiceError

class AudioTests(unittest.TestCase):
    def listener(self):
        speaker=MagicMock();speaker.busy.is_set.return_value=False;speaker.generation=0
        l=Listener(speaker,language='en-IN');l.sr=MagicMock();l.rec=MagicMock()
        l.sr.UnknownValueError=type('UnknownValueError',(Exception,),{});l.sr.WaitTimeoutError=type('WaitTimeoutError',(Exception,),{})
        return l
    @patch.dict(os.environ,{'VOSK_MODEL':'','SPEECH_ONLINE':'true'})
    def test_online_transcript(self):
        l=self.listener();l.rec.recognize_google.return_value='hello';self.assertEqual(l.listen(),'hello');l.rec.adjust_for_ambient_noise.assert_called_once()
    @patch.dict(os.environ,{'VOSK_MODEL':'','SPEECH_ONLINE':'true'})
    def test_microphone_disconnected(self):
        l=self.listener();l.sr.Microphone.side_effect=OSError('disconnected');self.assertIsNone(l.listen())
    @patch.dict(os.environ,{'VOSK_MODEL':'','SPEECH_ONLINE':'true'})
    def test_timeout(self):
        l=self.listener();l.rec.listen.side_effect=l.sr.WaitTimeoutError;self.assertEqual(l.listen(),'');l.speaker.say.assert_not_called()
    @patch.dict(os.environ,{'VOSK_MODEL':'','SPEECH_ONLINE':'true'})
    def test_online_disabled(self):
        l=self.listener()
        with patch.dict(os.environ,{'SPEECH_ONLINE':'false'}):self.assertEqual(l.listen(),'');l.rec.recognize_google.assert_not_called()
    @patch.dict(os.environ,{'VOSK_MODEL':'dummy','SPEECH_ONLINE':'false'})
    def test_offline_wake_grammar(self):
        l=self.listener();mod=types.ModuleType('vosk');mod.Model=MagicMock();mod.KaldiRecognizer=MagicMock();mod.KaldiRecognizer.return_value.FinalResult.return_value='{"text":"hey nova"}'
        with patch.dict(sys.modules,{'vosk':mod}):self.assertEqual(l.listen(['hey nova','ok nova']),'hey nova')
        self.assertIn('[unk]',mod.KaldiRecognizer.call_args.args[2]);l.rec.recognize_google.assert_not_called()
    @patch.dict(os.environ,{'VOSK_MODEL':'dummy','SPEECH_ONLINE':'false'})
    def test_offline_unknown_wake(self):
        l=self.listener();mod=types.ModuleType('vosk');mod.Model=MagicMock();mod.KaldiRecognizer=MagicMock();mod.KaldiRecognizer.return_value.FinalResult.return_value='{"text":"[unk]"}'
        with patch.dict(sys.modules,{'vosk':mod}):self.assertEqual(l.listen(['hey nova']),'')
    @patch.dict(os.environ,{'VOSK_MODEL':'','SPEECH_ONLINE':'true'})
    def test_discard_self_voice(self):
        l=self.listener();l.speaker.busy.is_set.side_effect=[False,True];self.assertEqual(l.listen(),'');l.rec.recognize_google.assert_not_called()

class AITests(unittest.TestCase):
    @patch.dict(os.environ,{'AI_PROVIDER':'gemini','GEMINI_API_KEY':'dummy','AI_MODEL':'test-model'})
    def test_gemini_adapter(self):
        google=types.ModuleType('google');genai=types.ModuleType('google.genai');google.genai=genai;genai.types=MagicMock();genai.Client=MagicMock();client=genai.Client.return_value.__enter__.return_value;client.models.generate_content.return_value.text='mock answer'
        with patch.dict(sys.modules,{'google':google,'google.genai':genai}):self.assertEqual(AI().answer('hello',[('user','prior'),('assistant','answer')]),'AI-generated: mock answer')
        self.assertEqual(client.models.generate_content.call_args.kwargs['model'],'test-model');self.assertEqual(len(client.models.generate_content.call_args.kwargs['contents']),3)
    @patch.dict(os.environ,{'AI_PROVIDER':'openai','OPENAI_API_KEY':'dummy','AI_MODEL':'test-model'})
    def test_ai_auth_failure(self):
        mod=types.ModuleType('openai');mod.OpenAI=MagicMock();client=mod.OpenAI.return_value.__enter__.return_value;err=RuntimeError('secret response');err.status_code=401;client.responses.create.side_effect=err
        with patch.dict(sys.modules,{'openai':mod}):self.assertRaisesRegex(ServiceError,'credentials',AI().answer,'hello')
    @patch.dict(os.environ,{'AI_PROVIDER':'openai','OPENAI_API_KEY':'dummy','AI_MODEL':'test-model'})
    @patch('nova.services.time.sleep')
    def test_ai_rate_limit_retry(self,sleep):
        mod=types.ModuleType('openai');mod.OpenAI=MagicMock();client=mod.OpenAI.return_value.__enter__.return_value;err=RuntimeError('rate limit');err.status_code=429;client.responses.create.side_effect=[err,err,types.SimpleNamespace(output_text='ok')]
        with patch.dict(sys.modules,{'openai':mod}):self.assertEqual(AI().answer('hello'),'AI-generated: ok')
        self.assertEqual(client.responses.create.call_count,3);self.assertEqual(sleep.call_count,2)
