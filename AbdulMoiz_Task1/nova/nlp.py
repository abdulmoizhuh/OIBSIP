"""Conservative hybrid intent routing: stemmed feature classifier plus safety gates."""
import re
import json
import unicodedata
from difflib import SequenceMatcher
from nltk.stem import PorterStemmer
from nltk.classify import NaiveBayesClassifier
from .config import ROOT

STEM=PorterStemmer()

def norm(text):
    text=unicodedata.normalize('NFKC',text).casefold().replace('’',"'")
    return ' '.join(re.findall(r'[^\W_]+',text, re.UNICODE))

def words(text): return [STEM.stem(w) for w in norm(text).split()]

def features(text):
    w=words(text); return {**{'w:'+x:True for x in w}, **{'b:'+a+' '+b:True for a,b in zip(w,w[1:])}}

DATA=json.loads((ROOT/'data/intents.json').read_text(encoding='utf-8'))
MODEL=NaiveBayesClassifier.train([(features(s),k) for k,phrases in DATA.items() for s in phrases])

def classify(text):
    t=norm(text); w=set(t.split())
    if not t: return 'unknown',0.0
    if re.search(r'\b(don t|do not|never|stop) (send|search|remind|open|set)\b',t): return 'unknown',1.0
    if t in ('exit','quit','goodbye','bye','band karo','خدا حافظ'): return 'exit',1.0
    if t in ('help','what can you do','how you can help me','how can you help me','what can you help me with'): return 'help',1.0
    if re.search(r'\b(how are you|kya hal hai|kya haal hai|kaise ho|how do you feel)\b|کیا حال ہے|کیسے ہو',t): return 'wellbeing',1.0
    if t in ('hello','hi','hey','salam','assalam o alaikum','السلام علیکم','hello nova','hi nova'): return 'greeting',1.0
    if t in ('i am fine','i m fine','i am good','main theek hun','i am doing well'): return 'fine',1.0
    if t in ('thank you','thanks','shukriya','شکریہ'): return 'thanks',1.0
    if re.search(r'\b(search(?: for)?|google)\b',t) and (t.startswith(('search','google','please search','can you search','could you search'))): return 'search',1.0
    if re.search(r'\b(weather|temperature|mausam|mosam|forecast|rain tomorrow)\b|موسم',t) and not re.search(r'\b(explain|define|meaning|what causes)\b',t): return 'weather',.98
    if re.search(r'\b(remind me|set (?:a |an )?(?:reminder|alarm|timer)|start (?:a )?timer|yaad dilao)\b',t): return 'reminder',.98
    if re.search(r'\b(send|compose|write|bhejo)\b',t) and ('email' in w or 'mail' in w): return 'email',.98
    if re.search(r'\b(time|kitne baj|kitna baj)\b|کتنے بجے|وقت بت',t) and not re.search(r'\b(zone|travel|complexity|history|difference|machine|reminder|meaning|definition|in python)\b',t) and (w & {'what','current','tell','know','batao','bata','kitne','time'}): return 'time',.98
    if re.search(r'\b(date|day|tareekh|aaj kya din)\b|تاریخ|آج کون سا دن',t) and not re.search(r'\b(format|python|history|dating|difference|of birth)\b',t): return 'date',.98
    if re.search(r'\b(what is your name|who are you)\b',t): return 'name',1.0
    # Fuzzy matching only for harmless conversational/local intents, never external side effects.
    safe={'greeting','wellbeing','time','date','help','thanks','fine','name'}
    scores=[(SequenceMatcher(None,t,norm(p)).ratio(),k) for k in safe for p in DATA.get(k,[])]
    score,label=max(scores,default=(0,'unknown'))
    if score>=.88 and len(t)>=4: return label,score
    dist=MODEL.prob_classify(features(t)); label=dist.max(); confidence=dist.prob(label)
    if label in safe and confidence>=.85 and len(w & set(' '.join(DATA[label]).lower().split()))>=2: return label,confidence
    return 'qa',confidence

NUM=dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(),range(21)))
NUM.update(thirty=30,forty=40,fifty=50,sixty=60,ninety=90,seventy=70,eighty=80,a=1,an=1,ek=1,do=2,teen=3,char=4,paanch=5,das=10)
UNIT={'second':1,'minute':60,'hour':3600,'day':86400,'sec':1,'min':60,'ghanta':3600,'ghante':3600}

def duration(text):
    t=text.lower(); total=0; found=False
    pat=r'(?<![\w.-])(\d+(?:\.\d+)?|(?:'+ '|'.join(NUM)+r')(?:[ -](?:one|two|three|four|five|six|seven|eight|nine))?)\s*('+ '|'.join(UNIT)+r')s?\b'
    for m in re.finditer(pat,t):
        raw=m[1]; value=float(raw) if raw[0].isdigit() else sum(NUM[x] for x in raw.replace('-',' ').split()); total+=value*UNIT[m[2]]; found=True
    return total if found and 1<=total<=365*86400 else None

def city(text):
    t=text.strip(' ?!.'); m=re.search(r'\b(?:in|for|at|of)\s+(.+)',t,re.I)
    if not m: m=re.match(r'(.+?)\s+(?:ka |kaise |کا |میں )?(?:weather|mausam|mosam|موسم)\b',t,re.I)
    if not m: m=re.match(r'(?:weather|temperature)\s+(.+)',t,re.I)
    if not m: return ''
    value=re.sub(r'\b(?:today|tomorrow|right now|now|please|batao)\b','',m[1],flags=re.I).strip(' ,')
    return ' '.join(value.split())

def search_topic(text):
    m=re.search(r'\b(?:search(?: for)?|google)\s+(.+)',text,re.I); return m[1].strip(' ?') if m else ''
