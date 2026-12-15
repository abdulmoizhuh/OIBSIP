"""External service adapters. No credentials or payloads are logged."""
import re
import time
import ssl
import smtplib
from contextlib import contextmanager
from email.message import EmailMessage
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
import requests
from .config import AI_KEYS, ai_config_error, env

class ServiceError(Exception): pass

def get_json(url, params=None, headers=None):
    try:
        r=requests.get(url,params=params,headers=headers,timeout=10); r.raise_for_status(); return r.json()
    except requests.HTTPError as e:
        code=e.response.status_code if e.response is not None else 0
        raise ServiceError({401:'Invalid or inactive API credentials.',403:'Service access denied.',429:'Service rate limit reached.',404:'Service resource not found.'}.get(code,f'Service HTTP error {code}.')) from None
    except (requests.RequestException, ValueError): raise ServiceError('Network or response error; check connection.') from None

class Weather:
    def __init__(self): self.cache={}
    def fetch(self, city, forecast=False, units='metric'):
        key=env('OPENWEATHER_API_KEY')
        if not key: raise ServiceError('Set OPENWEATHER_API_KEY in .env first.')
        if not city or len(city)>120: raise ServiceError('Provide a valid city.')
        if units not in ('metric','imperial'): raise ServiceError('Choose Celsius or Fahrenheit.')
        query=re.sub(r',\s*(pakistan|united kingdom|united states|india|japan|canada|australia|germany|france)$',lambda m:','+{'pakistan':'PK','united kingdom':'GB','united states':'US','india':'IN','japan':'JP','canada':'CA','australia':'AU','germany':'DE','france':'FR'}[m[1].lower()],city,flags=re.I)
        ck=(query.casefold(),forecast,units); now=time.time(); cached=self.cache.get(ck)
        if cached and now-cached[0]<300: return cached[1]+' (cached, retrieved '+datetime.fromtimestamp(cached[0],timezone.utc).strftime('%H:%M UTC')+')'
        try:
            locations=get_json('https://api.openweathermap.org/geo/1.0/direct',{'q':query,'limit':5,'appid':key})
            if not locations: raise ServiceError('City not found. Include a country code.')
            loc=locations[0]; name=f"{loc['name']}, {loc['country']}"; params={'lat':loc['lat'],'lon':loc['lon'],'appid':key,'units':units}; degree='F' if units=='imperial' else 'C'; speed='mph' if units=='imperial' else 'm/s'
            d=get_json('https://api.openweathermap.org/data/2.5/'+('forecast' if forecast else 'weather'),params)
            if forecast:
                tz=timezone(timedelta(seconds=d['city']['timezone'])); target=(datetime.now(tz)+timedelta(days=1)).date(); entries=[e for e in d['list'] if datetime.fromtimestamp(e['dt'],tz).date()==target]
                if not entries: raise ServiceError('Tomorrow forecast unavailable.')
                temps=[e['main']['temp'] for e in entries]; rain=max(e.get('pop',0) for e in entries); description=entries[len(entries)//2]['weather'][0]['description']; result=f'Tomorrow forecast for {name}: {min(temps):.1f} to {max(temps):.1f} degrees {degree}, {description}, maximum precipitation probability {rain:.0%}.'
            else:
                m=d['main']; result=f"Current weather in {name}: {d['weather'][0]['description']}, {m['temp']:.1f} degrees {degree}, feels like {m['feels_like']:.1f}, humidity {m['humidity']}%, pressure {m['pressure']} hPa, wind {d['wind']['speed']} {speed}."; result+=f" Local min/max {m['temp_min']:.1f}/{m['temp_max']:.1f}." if 'temp_min' in m and 'temp_max' in m else ''
            self.cache[ck]=(now,result); return result
        except (KeyError,TypeError,IndexError,ValueError): raise ServiceError('Unexpected weather data format.') from None

class Wikipedia:
    def answer(self, question):
        query=re.sub(r'^(?:what is|who is|who was|define|explain|tell me about)\s+','',question,flags=re.I).strip(' ?.!')
        d=get_json('https://en.wikipedia.org/w/api.php',{'action':'query','generator':'search','gsrsearch':query,'gsrlimit':4,'prop':'extracts|info|pageprops','exintro':1,'explaintext':1,'inprop':'url','format':'json','formatversion':2}, {'User-Agent':'NOVA-Voice-Assistant/3.0 (educational desktop application)'})
        pages=sorted(d.get('query',{}).get('pages',[]),key=lambda x:x.get('index',999))
        for p in pages:
            if 'disambiguation' in p.get('pageprops',{}) or not p.get('extract'): continue
            excerpt=p['extract'].strip(); sentences=re.split(r'(?<=[.!?])\s+',excerpt); text=' '.join(sentences[:2])[:700]; return f"Wikipedia ({p['title']}): {text}\nSource: {p.get('fullurl','https://en.wikipedia.org/?curid='+str(p['pageid']))}"
        raise ServiceError('No unambiguous Wikipedia article found. Try a more specific topic.')

class AI:
    def answer(self, question, history=()):
        error = ai_config_error()
        if error:
            raise ServiceError(error)
        provider = env('AI_PROVIDER', 'gemini').lower()
        model = env('AI_MODEL')
        key = env(AI_KEYS[provider])
        system='You are NOVA, an educational voice assistant. Reply concisely in the language of the question (English, Urdu or Roman Urdu). Explain uncertainty. You cannot take actions, send emails, execute code or access local files.'
        messages=[{'role':r,'content':v} for r,v in history]+[{'role':'user','content':question}]
        for attempt in range(3):
            try:
                if provider=='gemini':
                    from google import genai
                    from google.genai import types
                    with genai.Client(api_key=key,http_options=types.HttpOptions(timeout=15000)) as client:
                        contents=[types.Content(role='model' if m['role']=='assistant' else 'user',parts=[types.Part(text=m['content'])]) for m in messages]
                        response=client.models.generate_content(model=model,contents=contents,config=types.GenerateContentConfig(system_instruction=system,max_output_tokens=700)); answer=response.text
                else:
                    from openai import OpenAI
                    with OpenAI(api_key=key,timeout=15,max_retries=0) as client: answer=client.responses.create(model=model,instructions=system,input=messages,max_output_tokens=700,store=False).output_text
                if not answer: raise ServiceError('AI returned no usable answer.')
                return 'AI-generated: '+answer
            except ImportError: raise ServiceError('Install the optional AI SDK.') from None
            except ServiceError: raise
            except Exception as e:
                code=getattr(e,'status_code',getattr(e,'code',None)); name=type(e).__name__.lower()
                if code in (401,403): raise ServiceError('AI credentials or permissions invalid.') from None
                if code in (400,404): raise ServiceError('AI model or request invalid. Check model configuration.') from None
                transient=code in (429,500,502,503,504) or 'timeout' in name or 'connection' in name
                if not transient or attempt==2: raise ServiceError('AI rate limit or connection failure.' if transient else 'AI request failed.') from None
                time.sleep(2**attempt)

EMAIL_RE=re.compile(r'^[A-Za-z0-9.!#$%&\'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$')
def valid_email(value): return len(value)<=254 and bool(EMAIL_RE.fullmatch(value))

class Mail:
    @contextmanager
    def _session(self):
        sender=env('SMTP_EMAIL'); password=env('SMTP_PASSWORD'); host=env('SMTP_HOST','smtp.gmail.com')
        if not valid_email(sender) or not password:
            raise ServiceError('Set SMTP_EMAIL and SMTP_PASSWORD in .env for a test account.')
        try:
            with smtplib.SMTP_SSL(host,int(env('SMTP_PORT','465')),context=ssl.create_default_context(),timeout=15) as server:
                server.login(sender,password)
                yield server, sender
        except smtplib.SMTPAuthenticationError: raise ServiceError('SMTP authentication failed; check app password.') from None
        except smtplib.SMTPRecipientsRefused: raise ServiceError('SMTP refused recipient.') from None
        except (OSError,smtplib.SMTPException,ValueError): raise ServiceError('Email connection or configuration error.') from None

    def check_login(self):
        with self._session():
            return 'SMTP login succeeded. No email sent.'

    def send(self,recipient,subject,body,confirmed=False):
        if not confirmed: raise ServiceError('Email requires explicit confirmation.')
        if not valid_email(recipient) or not subject or '\n' in subject or '\r' in subject or not body: raise ServiceError('Invalid email recipient, subject or body.')
        with self._session() as (server, sender):
            msg=EmailMessage(); msg['From']=sender; msg['To']=recipient; msg['Subject']=subject; msg.set_content(body)
            if server.send_message(msg):
                raise ServiceError('SMTP refused recipient.')
        return 'Email accepted by SMTP server (inbox delivery not independently verified).'

class Home:
    def __init__(self): self.sim={'light.desk':'off','switch.demo':'off'}
    def request(self,path,payload=None):
        base=env('HA_URL').rstrip('/'); token=env('HA_TOKEN')
        if not base.startswith('https://') or not token: raise ServiceError('Configure HTTPS Home Assistant URL and token.')
        try:
            r=requests.request('POST' if payload else 'GET',base+'/api/'+path,headers={'Authorization':'Bearer '+token},json=payload,timeout=10,allow_redirects=False); r.raise_for_status(); return r.json()
        except (requests.RequestException,ValueError): raise ServiceError('Home Assistant authentication or connection failed.') from None
    def devices(self,simulation=False):
        if simulation: return dict(self.sim)
        return {s['entity_id']:s['state'] for s in self.request('states') if s['entity_id'].startswith(('light.','switch.'))}
    def control(self,entity,on,confirmed=False,simulation=False):
        if not confirmed or not re.fullmatch(r'(light|switch)\.[a-z0-9_]+',entity): raise ServiceError('Approved device and confirmation required.')
        if simulation:
            if entity not in self.sim: raise ServiceError('Unknown simulated device.')
            self.sim[entity]='on' if on else 'off'; return 'SIMULATION ONLY: '+entity+' '+self.sim[entity]
        if entity not in [x.strip() for x in env('HA_ALLOWED_ENTITIES').split(',')]: raise ServiceError('Device not on allowlist.')
        self.request('services/'+entity.split('.')[0]+'/turn_'+('on' if on else 'off'),{'entity_id':entity}); return 'Home Assistant accepted request; check device state.'
