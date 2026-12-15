"""Distinct input cases and isolated integrations; no live calls or real email."""
import os
import time
import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock
from nova.nlp import classify, duration, city
from nova.storage import Reminders, Custom, Memory, exact_due
from nova.services import Weather, Wikipedia, AI, Mail, Home, ServiceError, valid_email
from nova.core import Assistant
from nova.speech import Speaker, WakeGate
from nova import actions

class IntentTests(unittest.TestCase): pass
INTENTS={
 'time':['What time is it?','Could you please tell me what time it is?','I would like to know the current time.','Can you tell me the time?','Abhi kitne baj rahe hain?','NOVA time batao','Mujhe current time bata do','Would you mind telling me the time now?','What is the local time right now?','Please tell me the time'],
 'date':['What is the date today?','Tell me the date','Aaj kya din hai','What day is today?','Date batao','Please tell me today’s date'],
 'weather':['What is the weather in Bahawalpur?','Tell me the weather in Lahore, Pakistan.','How is the weather in Karachi today?','Bahawalpur ka weather batao','Will it rain tomorrow in Islamabad?','What is the temperature in London?','Forecast tomorrow in Paris','Could you check the weather for Berlin?'],
 'email':['I want to send an email','Could you compose an email for me?','Send a test email','Email bhejo','Please write an email'],
 'reminder':['I need you to remind me in five minutes','Set an alarm for tomorrow at 8 AM','Please set a reminder in two hours','Start a timer for ten seconds','Remind me to study in 30 minutes','Yaad dilao'],
 'wellbeing':['Hello how are you','Kya hal hai','How are you doing','کیا حال ہے'],
 'greeting':['Hello','Hi','Assalam o Alaikum','Salaam' if False else 'Salam'],
 'qa':['What is Python?','What is time complexity?','Explain Python loops','How do I learn programming?','Write a basic Python program','What causes rain?','Explain weather patterns','What is a time machine?','Who invented Python?','What is the capital of Japan?'],
 'unknown':['Do not send an email','Never search for this','Don’t remind me'],
 'search':['Search for Python programming','Could you search for cats?','Google machine learning'],
 'thanks':['Thank you','Shukriya']}

def intent_case(text,label):
    def test(self): self.assertEqual(classify(text)[0],label,text)
    return test
for label, phrases in INTENTS.items():
    for i,phrase in enumerate(phrases):setattr(IntentTests,f'test_{label}_{i:02}',intent_case(phrase,label))

class DurationTests(unittest.TestCase): pass
DURATIONS=[('1 hour 30 minutes',5400),('1 minute 30 seconds',90),('2 hours 15 minutes 30 seconds',8130),('five minutes',300),('twenty five minutes',1500),('forty-two seconds',42),('a minute',60),('an hour',3600),('one day',86400),('0 seconds',None),('-5 minutes',None),('0.5 minutes',30),('367 days',None),('no time',None),('two hours and five minutes',7500),('one hour twenty minutes and thirty seconds',4830),('ek minute',60),('do minutes',120),('paanch seconds',5),('10 min',600),('5 secs',5),('one ghanta',3600),('90 seconds',90),('0.1 hours',360),('24 hours',86400),('10 seconds 2 minutes',130),('seven minutes',420),('thirty minutes',1800),('sixty seconds',60),('1.25 hours',4500),('1 day 2 hours',93600),('one second',1),('two days',172800),('ninety minutes',5400),('nineteen seconds',19),('twenty-one hours',75600),('1 minute and 1 second',61),('three hours 3 minutes',10980),('0.25 hours',900),('6 hours 45 minutes',24300)]
for i,(text,expected) in enumerate(DURATIONS):
    def test(self,text=text,expected=expected):self.assertEqual(duration(text),expected)
    setattr(DurationTests,f'test_duration_{i:02}',test)

class EntityTests(unittest.TestCase):pass
CITIES=[('weather in Lahore, Pakistan','Lahore, Pakistan'),('weather in Bahawalpur','Bahawalpur'),('How is the weather in Karachi today?','Karachi'),('Bahawalpur ka weather batao','Bahawalpur'),('Will it rain tomorrow in Islamabad?','Islamabad'),('temperature in London','London'),('weather for New York, US','New York, US'),('weather in New Delhi please','New Delhi'),('weather in Abu Dhabi now','Abu Dhabi'),('weather',''),('weather in Paris, France','Paris, France'),('forecast for San Francisco','San Francisco')]
for i,(text,expected) in enumerate(CITIES):
    def test(self,text=text,expected=expected):self.assertEqual(city(text),expected)
    setattr(EntityTests,f'test_city_{i:02}',test)

class KnowledgeTests(unittest.TestCase):pass
for i,(q,expected) in enumerate([('what is the capital of Japan','Tokyo'),('what is the capital of Australia','Canberra'),('what is the capital of Canada','Ottawa'),('what is the capital of Brazil','Brasília'),('what is the capital of Turkey','Ankara'),('what is the capital of Germany','Berlin'),('what is the capital of New Zealand','Wellington'),('what is the capital of UAE',''),('what is the capital of Egypt','Cairo'),('what is the capital of France','Paris'),('what is the capital of Morocco','Rabat'),('what is the capital of Nepal','Kathmandu'),('what is the capital of China','Beijing'),('what is the capital of South Korea','Seoul'),('what is the capital of Kenya','Nairobi'),('what is the capital of Poland','Warsaw'),('what is the capital of Chile','Santiago'),('what is the capital of Greece','Athens'),('what is the capital of Qatar','Doha'),('what is the capital of Argentina','Buenos Aires'),('what is the capital of Vietnam','Hanoi'),('what is the capital of Malaysia','Kuala Lumpur'),('what is the capital of Mexico','Mexico City'),('what is the capital of Ireland','Dublin')]):
    if not expected:continue
    def test(self,q=q,expected=expected):
        kb=json.loads(Path('data/knowledge_base.json').read_text(encoding='utf-8'));self.assertIn(expected,kb[q.lower()])
    setattr(KnowledgeTests,f'test_fact_{i:02}',test)

class StoreTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_reminder_restore(self):
        r=Reminders(self.p/'db',lambda *a:None,False);i=r.add(100,'study');r.close();r=Reminders(self.p/'db',lambda *a:None,False);self.assertEqual(r.list()[0][:3],(i,100,'study'));r.close()
    def test_reminder_due_once(self):
        alerts=[];r=Reminders(self.p/'db',lambda *a:alerts.append(a),False);r.add(10,'a');self.assertEqual(r.tick(11),1);self.assertEqual(r.tick(12),0);self.assertEqual(len(alerts),1);r.close()
    def test_recurrence(self):
        r=Reminders(self.p/'db',lambda *a:None,False);r.add(10,'a',10);r.tick(35);self.assertEqual(r.list()[0][1],40);r.close()
    def test_cancel(self):
        r=Reminders(self.p/'db',lambda *a:None,False);i=r.add(10,'a');self.assertTrue(r.cancel(i));self.assertFalse(r.list());r.close()
    def test_edit(self):
        r=Reminders(self.p/'db',lambda *a:None,False);i=r.add(10,'a');self.assertTrue(r.edit(i,20,'b'));self.assertEqual(r.list()[0][1:3],(20,'b'));r.close()
    def test_multiple(self):
        r=Reminders(self.p/'db',lambda *a:None,False);r.add(10,'a');r.add(11,'b');self.assertEqual(r.tick(20),2);r.close()
    def test_missed(self):
        out=[];r=Reminders(self.p/'db',lambda *a:out.append(a),False);r.add(1,'a');r.tick(100);self.assertTrue(out[0][2]);r.close()
    def test_exact_tomorrow(self):
        now=datetime(2026,1,1,12,tzinfo=timezone.utc);self.assertEqual(exact_due('tomorrow at 8 AM',now),datetime(2026,1,2,8,tzinfo=timezone.utc).timestamp())
    def test_exact_iso(self):self.assertEqual(exact_due('2027-02-03 13:30',datetime(2026,1,1,tzinfo=timezone.utc)),datetime(2027,2,3,13,30,tzinfo=timezone.utc).timestamp())
    def test_invalid_date(self):self.assertIsNone(exact_due('2027-02-30 12:30'))
    def test_custom_override(self):
        c=Custom(self.p/'c.json');self.assertRaises(ValueError,c.set,['good night'],'new');c.set(['good night'],'new',True);self.assertEqual(c.answer('Good Night!'),'new')
    def test_custom_persistence(self):
        c=Custom(self.p/'c.json');c.set(['example one','example two'],'hi');self.assertEqual(Custom(self.p/'c.json').answer('example two'),'hi')
    def test_custom_delete(self):
        c=Custom(self.p/'c.json');self.assertTrue(c.delete('motivate me'));self.assertIsNone(c.answer('motivate me'))
    def test_custom_reserved(self):self.assertRaises(ValueError,Custom(self.p/'c.json').set,['exit'],'bad')
    def test_custom_duplicate(self):self.assertRaises(ValueError,Custom(self.p/'c.json').set,['Hi','hi!'],'x')
    def test_custom_bad_json(self):
        (self.p/'c.json').write_text('not json');self.assertRaises(ValueError,Custom,self.p/'c.json')
    def test_memory_bound(self):
        m=Memory(self.p/'m',limit=2);m.add('a','b');m.add('c','d');self.assertEqual(m.messages,[('user','c'),('assistant','d')])
    def test_memory_sensitive(self):
        m=Memory(self.p/'m',persist=True);m.add('my password is x','ok');self.assertFalse(m.messages);self.assertFalse(m.path.exists())
    def test_memory_disabled(self):
        m=Memory(self.p/'m',enabled=False);m.add('a','b');self.assertFalse(m.messages)
    def test_memory_restore_clear(self):
        m=Memory(self.p/'m',persist=True);m.add('a','b');n=Memory(self.p/'m',persist=True);self.assertEqual(n.messages,m.messages);n.clear();self.assertFalse(n.path.exists())

class IntegrationTests(unittest.TestCase):
    @patch.dict(os.environ,{'OPENWEATHER_API_KEY':''})
    def test_weather_missing(self):self.assertRaisesRegex(ServiceError,'Set OPENWEATHER',Weather().fetch,'Lahore')
    @patch.dict(os.environ,{'OPENWEATHER_API_KEY':'dummy'})
    @patch('nova.services.get_json')
    def test_weather_city_country_cache(self,get):
        get.side_effect=[[{'name':'Lahore','country':'PK','lat':1,'lon':2}],{'main':{'temp':20,'feels_like':19,'humidity':30,'pressure':1000,'temp_min':18,'temp_max':21},'weather':[{'description':'clear'}],'wind':{'speed':2}}];w=Weather();self.assertIn('Lahore, PK',w.fetch('Lahore, Pakistan'));self.assertEqual(get.call_args_list[0].args[1]['q'],'Lahore,PK');self.assertIn('cached',w.fetch('Lahore, Pakistan'));self.assertEqual(get.call_count,2)
    @patch.dict(os.environ,{'OPENWEATHER_API_KEY':'dummy'})
    @patch('nova.services.get_json',return_value=[])
    def test_weather_invalid_city(self,get):self.assertRaisesRegex(ServiceError,'City not found',Weather().fetch,'XYZ')
    @patch.dict(os.environ,{'OPENWEATHER_API_KEY':'dummy'})
    @patch('nova.services.get_json')
    def test_forecast(self,get):
        dt=(datetime.now(timezone.utc)+timedelta(days=1)).replace(hour=12).timestamp();get.side_effect=[[{'name':'Islamabad','country':'PK','lat':1,'lon':2}],{'city':{'timezone':0},'list':[{'dt':dt,'main':{'temp':20},'weather':[{'description':'rain'}],'pop':.6}]}];self.assertIn('60%',Weather().fetch('Islamabad',True))
    @patch('nova.services.requests.get')
    def test_http_rate_limit(self,get):
        from requests import HTTPError
        response=MagicMock(status_code=429);get.return_value.raise_for_status.side_effect=HTTPError(response=response)
        from nova.services import get_json
        self.assertRaisesRegex(ServiceError,'rate limit',get_json,'https://example.org')
    @patch('nova.services.get_json')
    def test_wikipedia_disambiguation(self,get):
        get.return_value={'query':{'pages':[{'index':1,'pageprops':{'disambiguation':''}},{'index':2,'title':'Python','extract':'Python is a language. It is used widely. More.', 'pageid':1,'fullurl':'https://en.wikipedia.org/wiki/Python'}]}};self.assertIn('Source:',Wikipedia().answer('What is Python?'))
    @patch('nova.services.get_json',return_value={})
    def test_wikipedia_empty(self,get):self.assertRaises(ServiceError,Wikipedia().answer,'x')
    @patch.dict(os.environ,{'AI_PROVIDER':'gemini','GEMINI_API_KEY':'','AI_MODEL':'test'})
    def test_ai_missing(self):self.assertRaises(ServiceError,AI().answer,'hello')
    @patch.dict(os.environ,{'AI_PROVIDER':'openai','OPENAI_API_KEY':'dummy','AI_MODEL':'test'})
    def test_ai_openai_mock(self):
        import sys,types
        mod=types.ModuleType('openai');mod.OpenAI=MagicMock();client=mod.OpenAI.return_value.__enter__.return_value;client.responses.create.return_value.output_text='mock answer'
        with patch.dict(sys.modules,{'openai':mod}):self.assertEqual(AI().answer('hello'),'AI-generated: mock answer')
        self.assertFalse(client.responses.create.call_args.kwargs['store'])
    @patch.dict(os.environ,{'SMTP_EMAIL':'test@example.com','SMTP_PASSWORD':'dummy'})
    @patch('nova.services.smtplib.SMTP_SSL')
    def test_smtp_confirm(self,smtp):
        server=smtp.return_value.__enter__.return_value;server.send_message.return_value={};self.assertIn('accepted',Mail().send('a@example.com','hi','body',True));server.send_message.assert_called_once()
    @patch('nova.services.smtplib.SMTP_SSL')
    def test_smtp_no_confirmation(self,smtp):self.assertRaises(ServiceError,Mail().send,'a@example.com','hi','body');smtp.assert_not_called()
    def test_smtp_header_injection(self):self.assertRaises(ServiceError,Mail().send,'a@example.com','hi\nBcc: x','body',True)
    def test_bad_email(self):self.assertFalse(valid_email('a@example.com\nBcc: x'))
    def test_good_email(self):self.assertTrue(valid_email('test+demo@example.com'))
    def test_home_simulation(self):
        h=Home();self.assertIn('SIMULATION ONLY',h.control('light.desk',True,True,True));self.assertEqual(h.devices(True)['light.desk'],'on')
    def test_home_no_confirmation(self):self.assertRaises(ServiceError,Home().control,'light.desk',True)
    @patch('nova.actions.subprocess.Popen')
    def test_no_arbitrary_launch(self,popen):self.assertIn('not on',actions.launch('cmd /c whoami'));popen.assert_not_called()
    @patch('nova.actions.webbrowser.open',return_value=True)
    def test_search_encoding(self,open):actions.search('C++ & Python');self.assertIn('C%2B%2B+%26+Python',open.call_args.args[0])
    def test_wake_gate(self):
        g=WakeGate(True);self.assertIsNone(g.accept('what time'));self.assertEqual(g.accept('hey nova what time'),'what time');g.standby();self.assertIsNone(g.accept('hello'))
    def test_silent_speaker(self):s=Speaker(True);s.say('test');s.interrupt();s.close();self.assertFalse(s.worker.is_alive())

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=patch.dict(os.environ,{'WIKIPEDIA_ENABLED':'false','MEMORY_ENABLED':'true','MEMORY_PERSIST':'false','TEST_RECIPIENT':'test@example.com','AI_PROVIDER':'gemini','GEMINI_API_KEY':''});self.p.start();self.a=Assistant(lambda s:None,directory=self.tmp.name)
    def tearDown(self):self.a.close();self.p.stop();self.tmp.cleanup()
    def test_conversation(self):self.assertIn('doing well',self.a.handle('hello how are you'))
    def test_followup(self):self.a.handle('what is python');self.assertIn('Guido',self.a.handle('who created it'))
    def test_custom_priority(self):self.assertEqual(self.a.handle('introduce yourself'),'I am NOVA, a Python-based voice assistant.')
    def test_good_night(self):self.assertEqual(self.a.handle('Good night NOVA'),'Good night! Sleep well.')
    def test_custom_voice_create(self):self.a.handle('Whenever I say test phrase, respond with Hello!');self.assertEqual(self.a.handle('test phrase'),'Hello!')
    def test_custom_voice_override(self):self.a.handle('Whenever I say good night, respond with Rest well.');self.a.handle('confirm override');self.assertEqual(self.a.handle('good night'),'Rest well.')
    def test_reminder_combined(self):self.a.handle('remind me in 1 hour 30 minutes');self.assertAlmostEqual(self.a.reminders.list()[0][1]-time.time(),5400,delta=1)
    def test_reminder_message(self):self.a.handle('remind me to study in five minutes');self.assertEqual(self.a.reminders.list()[0][2],'study')
    def test_reminder_followup(self):self.a.handle('remind me to study');self.a.handle('five minutes');self.assertEqual(self.a.reminders.list()[0][2],'study')
    def test_email_cancel(self):
        with patch.object(self.a.mail,'send') as send:
            for t in ['I want to send an email','test recipient','subject','body','cancel']:self.a.handle(t)
            send.assert_not_called()
    def test_email_edit_confirm(self):
        with patch.object(self.a.mail,'send',return_value='mock accepted') as send:
            for t in ['send email','test recipient','subject','body','edit subject','new subject','confirm send']:self.a.handle(t)
            send.assert_called_once_with(recipient='test@example.com',subject='new subject',body='body',confirmed=True)
    def test_email_invalid_recipient(self):self.a.handle('send email');self.assertIn('Invalid recipient',self.a.handle('bad'))
    def test_weather_route(self):
        with patch.object(self.a.weather,'fetch',return_value='mock') as fetch:self.a.handle('Tell me the weather in Lahore, Pakistan');fetch.assert_called_once_with('Lahore, Pakistan',False,'metric')
    def test_weather_forecast_route(self):
        with patch.object(self.a.weather,'fetch',return_value='mock') as fetch:self.a.handle('Will it rain tomorrow in Islamabad?');fetch.assert_called_once_with('Islamabad',True,'metric')
    def test_clear_memory(self):self.a.handle('what is python');self.a.handle('clear memory');self.assertFalse(self.a.memory.messages)
    def test_offline_unknown(self):self.assertIn('no local answer',self.a.handle('Explain quantum teleportation'))
    def test_exit(self):self.a.handle('exit');self.assertTrue(self.a.closed)
    def test_beginner_unknown(self):self.a.beginner=True;self.assertIn('repeat',self.a.handle('unrecognized nonsense'))
    def test_time(self):self.assertIn('The time is',self.a.handle('I would like to know the current time'))
    def test_date(self):self.assertIn('Today is',self.a.handle('Aaj kya din hai'))
    def test_knowledge_weather_definition(self):self.assertIn('Short-term',self.a.handle('what is weather'))
