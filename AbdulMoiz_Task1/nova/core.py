"""Stateful assistant engine shared by CLI and GUI; external actions are explicit."""
import re
import time
import threading
from pathlib import Path
from datetime import datetime
from .config import ROOT, env, flag, integer, timezone, read_json, setup_logging, close_logging
from .nlp import norm, classify, duration, city, search_topic, words
from .storage import Reminders, Custom, Memory, exact_due
from .services import Weather, Wikipedia, AI, Mail, Home, ServiceError, valid_email
from . import actions

class Assistant:
    def __init__(self, emit=print, alert=None, directory=None, beginner=False):
        self.emit=emit; self.alert=alert or emit; self.directory=Path(directory or ROOT/'runtime'); self.directory.mkdir(parents=True,exist_ok=True); self.log=setup_logging(self.directory/'nova.log'); self.beginner=beginner; self.lock=threading.RLock(); self.pending=None; self.closed=False; self._resources_closed=False; self._close_lock=threading.Lock(); self.weather=Weather(); self.wiki=Wikipedia(); self.ai=AI(); self.mail=Mail(); self.home=Home(); self.last_topic=''; self.custom=self.load_custom(); self.memory=Memory(self.directory/'history.json',flag('MEMORY_ENABLED',True),flag('MEMORY_PERSIST'),integer('MEMORY_LIMIT',12,2,100)); self.kb=read_json(ROOT/'data/knowledge_base.json',{}); self.reminders=Reminders(self.directory/'reminders.db',self.notify); self.log.info('Assistant started')
    def load_custom(self):
        path=self.directory/'custom_commands.json'
        try: return Custom(path)
        except ValueError:
            backup=path.with_suffix('.invalid.json')
            if path.exists():path.replace(backup)
            self.log.warning('Invalid custom configuration quarantined; defaults loaded')
            return Custom(path)
    def reply(self,msg):self.emit(msg); return msg
    def notify(self,id,msg,missed):
        self.log.info('Reminder triggered'); self.alert(f'{"Missed reminder" if missed else "Reminder"} #{id}: {msg}')
    def close(self):
        """Stop the scheduler and release the log even after an exit command."""
        with self._close_lock:
            if self._resources_closed:
                return
            self.closed = True
            try:
                self.reminders.close()
                self.log.info('Assistant stopped')
            finally:
                close_logging(self.log)
                self._resources_closed = True
    def qa(self,text):
        t=norm(text)
        if t in ('who created it','who invented it','who made it') and self.last_topic=='python':t='who invented python'
        if t in ('what is python','define python','explain python'):self.last_topic='python' if self.memory.enabled else ''
        lookup={norm(k):v for k,v in self.kb.items()}; answer=lookup.get(t)
        if not answer:
            matches={v for k,v in lookup.items() if words(k)==words(t)}; answer=next(iter(matches)) if len(matches)==1 else None
        if answer:result='Local knowledge: '+answer
        else:
            try:result=self.ai.answer(text,self.memory.messages if self.memory.enabled else [])
            except ServiceError as e:
                self.log.warning('AI unavailable')
                if flag('WIKIPEDIA_ENABLED',True) and re.match(r'^(what|who|where|when|define|explain|tell me about)\b',t):
                    try:result=self.wiki.answer(text)
                    except ServiceError:result=f'{e} No local or Wikipedia answer found. Try a more specific question or say search for your topic.'
                else:result=f'{e} I have no local answer. Say search for your topic.'
        self.memory.add(text,result);return result
    def weather_reply(self,location,forecast=False,units='metric'):
        try:r=self.weather.fetch(location,forecast,units); self.log.info('Weather request succeeded'); return r
        except ServiceError as e:self.log.warning('Weather request failed');return str(e)
    def reminder_add(self,text):
        seconds=duration(text); due=exact_due(text) if seconds is None else time.time()+seconds
        if not due or due<=time.time():self.pending=('reminder',{'original':text});return 'When should I remind you? Say five minutes or tomorrow at 8 AM.'
        repeat=86400 if re.search(r'\b(every day|daily)\b',text,re.I) else 604800 if re.search(r'\b(every week|weekly)\b',text,re.I) else 0
        m=re.search(r'remind me to (.+?)(?:\s+(?:in|at|on|tomorrow|today|every)\b|$)',text,re.I); message=m[1].strip(' .') if m else 'Your timer has finished.'
        id=self.reminders.add(due,message,repeat);return f'Reminder #{id} set for {datetime.fromtimestamp(due,timezone()):%Y-%m-%d %I:%M:%S %p %Z}.'
    def resolve_recipient(self,text):
        contacts=read_json(self.directory/'contacts.json',read_json(ROOT/'data/contacts.json',{})); t=norm(text)
        if t in ('test','default','test recipient'):return env('TEST_RECIPIENT')
        return (contacts if isinstance(contacts,dict) else {}).get(t,text.strip().replace(' at ','@').replace(' dot ','.').replace(' ','')) or ''
    def follow(self,text):
        state,data=self.pending; t=norm(text)
        if t in ('cancel','never mind','stop','exit','no'):self.pending=None;return 'Cancelled.'
        if state=='weather':self.pending=None;return self.weather_reply(text,**data)
        if state=='search':self.pending=None;return actions.search(text)
        if state=='reminder':self.pending=None;return self.reminder_add(data.get('original','')+' in '+text)
        if state=='recipient':
            r=self.resolve_recipient(text)
            if not isinstance(r,str) or not valid_email(r):return 'Invalid recipient. Say a configured contact, test recipient, or type an email address.'
            data['recipient']=r; self.pending=('subject',data);return 'What is the subject?'
        if state=='subject':data['subject']=text;self.pending=('body',data);return 'What is the message?'
        if state=='body':data['body']=text;self.pending=('confirm_email',data);return self.preview(data)
        if state=='confirm_email':
            if t=='confirm send':
                self.pending=None
                try:r=self.mail.send(**data,confirmed=True);self.log.info('SMTP accepted message');return r
                except ServiceError as e:self.log.warning('SMTP request failed');return str(e)
            if t=='edit subject':self.pending=('edit_subject',data);return 'Enter replacement subject.'
            if t=='edit message' or t=='edit body':self.pending=('body',data);return 'Enter replacement message.'
            if t=='edit recipient':self.pending=('edit_recipient',data);return 'Enter replacement recipient.'
            return 'Say confirm send, edit subject, edit message, edit recipient, or cancel.'
        if state=='edit_subject':data['subject']=text;self.pending=('confirm_email',data);return self.preview(data)
        if state=='edit_recipient':
            r=self.resolve_recipient(text)
            if not isinstance(r,str) or not valid_email(r):return 'Invalid recipient; try again.'
            data['recipient']=r;self.pending=('confirm_email',data);return self.preview(data)
        if state=='custom_override':
            self.pending=None
            if t=='confirm override':self.custom.set(data['triggers'],data['response'],True);return 'Custom command updated.'
            return 'Override cancelled.'
        if state=='home':
            self.pending=None
            return self.home.control(**data,confirmed=t=='confirm device')
        self.pending=None;return 'Cancelled.'
    @staticmethod
    def preview(d):return f"Email preview — To: {d['recipient']} | Subject: {d['subject']} | Message: {d['body']}. Say confirm send, edit subject, edit message, edit recipient, or cancel."
    def handle(self,text):
        with self.lock:
            if not text or not text.strip():return ''
            try:return self.reply(self.dispatch(text.strip()))
            except (ServiceError,ValueError,OSError) as e:
                self.log.warning('Command failed: %s',type(e).__name__);return self.reply(str(e) if isinstance(e,(ServiceError,ValueError)) else 'Local operation failed.')
    def dispatch(self,text):
        t=norm(text)
        if self.pending:return self.follow(text)
        if t in ('exit','quit','goodbye','bye','band karo'):self.closed=True;return 'Goodbye! Have a nice day.'
        if t in ('clear memory','reset conversation'):self.memory.clear();self.last_topic='';return 'Conversation memory cleared.'
        if t in ('disable memory','enable memory'):self.memory.enabled=t=='enable memory';self.last_topic='';self.memory.clear();return 'Memory '+('enabled.' if self.memory.enabled else 'disabled and cleared.')
        if t=='previous message':return next((v for r,v in reversed(self.memory.messages) if r=='user'),'No previous message.')
        if not self.beginner:
            m=re.match(r'whenever i say (.+?),?\s+respond with (.+)',text,re.I)
            if m:
                triggers=[p.strip(' ,') for p in m[1].split('|')]; data={'triggers':triggers,'response':m[2]}
                try:self.custom.set(**data);return 'Custom command saved.'
                except ValueError:
                    if any(self.custom.answer(x) is not None for x in triggers):self.pending=('custom_override',data);return 'Trigger exists. Say confirm override or cancel.'
                    raise
            if t.startswith('delete custom command '):return 'Custom command deleted.' if self.custom.delete(text[len('delete custom command '):]) else 'Command not found.'
            if t=='list custom commands':return 'Custom commands: '+', '.join(self.custom.data)
            if t in ('list reminders','show reminders'):return '\n'.join(f'#{i}: {m} at {datetime.fromtimestamp(d,timezone()):%Y-%m-%d %H:%M %Z}'+(' recurring' if r else '') for i,d,m,r,a in self.reminders.list()) or 'No pending reminders.'
            m=re.match(r'(cancel|snooze|edit) reminder\s+#?(\d+)(.*)',text,re.I)
            if m:
                id=int(m[2]); op=m[1].lower()
                if op=='cancel':ok=self.reminders.cancel(id)
                else:
                    sec=duration(m[3]); due=time.time()+sec if sec else exact_due(m[3]);
                    if not due or due<=time.time():return 'Provide a future duration or exact date and time.'
                    ok=self.reminders.edit(id,due)
                return 'Reminder updated.' if ok else 'Reminder not found.'
            if t in ('smart home devices','simulated devices'):
                return ('SIMULATION ONLY: ' if t.startswith('simulated') else 'Devices: ')+str(self.home.devices(t.startswith('simulated')))
            m=re.fullmatch(r'(simulate |)turn (on|off) ((?:light|switch)\.[a-z0-9_]+)',text,re.I)
            if m:self.pending=('home',{'entity':m[3].lower(),'on':m[2].lower()=='on','simulation':bool(m[1])});return 'Say confirm device or cancel.'
            m=re.match(r'(?:please )?open (.+)',text,re.I)
            if m:return actions.launch(m[1])
            # User custom exact trigger intentionally takes priority over conversational built-ins.
            answer=self.custom.answer(text)
            if answer is not None:return answer
            wiki = re.fullmatch(r'wikipedia(?:\s+(.+))?', text, re.I)
            if wiki:
                if not flag('WIKIPEDIA_ENABLED', True):
                    return 'Wikipedia is disabled in .env.'
                if not wiki[1]:
                    return 'Say Wikipedia followed by a topic.'
                return self.wiki.answer(wiki[1])
        if not self.beginner and any(norm(k)==t for k in self.kb):return self.qa(text)
        label,confidence=classify(text); self.log.info('Intent %s',label)
        responses={'greeting':'Wa Alaikum Assalam! How can I help?' if 'salam' in t or 'السلام' in t else 'Hello! I am NOVA. How can I help you?', 'wellbeing':'I am doing well, thank you for asking! How are you?', 'fine':'Glad to hear that!', 'thanks':'You are welcome!', 'name':'My name is NOVA.', 'help':'I can tell time and date, search Google'+('.' if self.beginner else ', answer questions, check weather, manage reminders, send confirmed emails and open approved apps.')}
        if label in responses:return responses[label]
        if label=='time':return datetime.now(timezone()).strftime('The time is %I:%M %p %Z.')
        if label=='date':return datetime.now(timezone()).strftime('Today is %A, %d %B %Y.')
        if label=='search':
            topic=search_topic(text)
            if not topic:self.pending=('search',{});return 'What should I search for?'
            return actions.search(topic)
        if label=='unknown' or self.beginner:return 'Sorry, I did not understand that command. Please repeat.'
        if label=='weather':
            location=city(text) or env('DEFAULT_CITY'); forecast=bool(re.search(r'\b(tomorrow|forecast)\b',t)); units='imperial' if 'fahrenheit' in t else 'metric';location=re.sub(r'\s+(?:in )?(?:fahrenheit|celsius)$','',location,flags=re.I)
            if not location:self.pending=('weather',{'forecast':forecast,'units':units});return 'Which city?'
            return self.weather_reply(location,forecast,units)
        if label=='reminder':return self.reminder_add(text)
        if label=='email':self.pending=('recipient',{});return 'Who is the recipient? Say test recipient or a configured contact.'
        return self.qa(text)
