"""SQLite persistent reminder scheduler and local JSON stores."""
import sqlite3
from contextlib import contextmanager
import threading
import time
import re
from pathlib import Path
from datetime import datetime, timedelta
from .config import ROOT, read_json, write_json, timezone
from .nlp import norm

class Reminders:
    def __init__(self,path,notify,autostart=True):
        self.path=str(path); self.notify=notify; self.stop=threading.Event(); self.lock=threading.RLock()
        with self.db() as c: c.execute('CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, due REAL NOT NULL, message TEXT NOT NULL, repeat_seconds REAL NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1)')
        self.thread=threading.Thread(target=self.loop,daemon=True)
        if autostart: self.thread.start()
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=5)
        try:
            with c: yield c
        finally: c.close()
    def add(self,due,message,repeat=0):
        if not message.strip() or repeat<0: raise ValueError('Invalid reminder.')
        with self.lock,self.db() as c: return c.execute('INSERT INTO reminders(due,message,repeat_seconds) VALUES(?,?,?)',(due,message,repeat)).lastrowid
    def list(self):
        with self.lock,self.db() as c: return c.execute('SELECT id,due,message,repeat_seconds,active FROM reminders WHERE active=1 ORDER BY due').fetchall()
    def cancel(self,id):
        with self.lock,self.db() as c: return bool(c.execute('UPDATE reminders SET active=0 WHERE id=? AND active=1',(id,)).rowcount)
    def edit(self,id,due,message=None):
        with self.lock,self.db() as c: return bool(c.execute('UPDATE reminders SET due=?,message=COALESCE(?,message),active=1 WHERE id=?',(due,message,id)).rowcount)
    def snooze(self,id,seconds): return self.edit(id,time.time()+seconds)
    def tick(self,now=None):
        now=time.time() if now is None else now
        with self.lock,self.db() as c:
            rows=c.execute('SELECT id,due,message,repeat_seconds FROM reminders WHERE active=1 AND due<=?',(now,)).fetchall()
            for id,due,msg,repeat in rows:
                if repeat: c.execute('UPDATE reminders SET due=? WHERE id=?',(due+(int((now-due)//repeat)+1)*repeat,id))
                else: c.execute('UPDATE reminders SET active=0 WHERE id=?',(id,))
        for id,due,msg,repeat in rows:
            try: self.notify(id,msg,now-due>60)
            except Exception: pass
        return len(rows)
    def loop(self):
        while not self.stop.is_set():
            try: self.tick()
            except sqlite3.Error: pass
            self.stop.wait(.25)
    def close(self):
        self.stop.set()
        if self.thread.is_alive(): self.thread.join(timeout=2)

def exact_due(text,now=None):
    now=now or datetime.now(timezone()); m=re.search(r'\b(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})\b',text)
    if m:
        try: return datetime.fromisoformat(m[1]+' '+m[2].zfill(5)).replace(tzinfo=now.tzinfo).timestamp()
        except ValueError: return None
    m=re.search(r'\b(today|tomorrow)?\s*(?:at )?(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b',text,re.I)
    if m:
        h=int(m[2]); minute=int(m[3] or 0)
        if not 1<=h<=12 or minute>59:return None
        due=now.replace(hour=h%12+(12 if m[4].lower()=='pm' else 0),minute=minute,second=0,microsecond=0)
        if (m[1] or '').lower()=='tomorrow' or (not m[1] and due<=now): due+=timedelta(days=1)
        return due.timestamp()
    return None

class Custom:
    RESERVED={'exit','quit','confirm send','cancel','help','clear memory','stop speech'}
    def __init__(self,path):
        self.path=Path(path); self.lock=threading.RLock(); self.data={}
        raw=read_json(self.path,None)
        if raw is None and not self.path.exists(): raw=read_json(ROOT/'data/custom_commands.json',{})
        if not isinstance(raw,dict) or any(not isinstance(k,str) or not isinstance(v,str) or not norm(k) for k,v in raw.items()): raise ValueError('Custom commands must be a JSON object of nonempty text triggers and text responses.')
        for k,v in raw.items():
            if norm(k) in self.data: raise ValueError('Duplicate normalized custom trigger.')
            if norm(k) in self.RESERVED: raise ValueError('Reserved custom trigger.')
            self.data[norm(k)]=v
    def answer(self,text):
        with self.lock: return self.data.get(norm(text))
    def set(self,triggers,response,override=False):
        keys=[norm(t) for t in triggers];
        if not keys or any(not k or k in self.RESERVED for k in keys) or len(keys)!=len(set(keys)) or not response.strip(): raise ValueError('Invalid, duplicate or reserved trigger.')
        with self.lock:
            if not override and any(k in self.data for k in keys): raise ValueError('Command already exists; confirmation required.')
            new={**self.data,**dict.fromkeys(keys,response)}; write_json(self.path,new); self.data=new
    def delete(self,trigger):
        with self.lock:
            new=dict(self.data); removed=new.pop(norm(trigger),None); write_json(self.path,new); self.data=new; return removed is not None

class Memory:
    def __init__(self,path,enabled=True,persist=False,limit=12):
        self.path=Path(path); self.enabled=enabled; self.persist=persist; self.limit=max(2,min(100,limit)); self.messages=[]
        if enabled and persist:
            raw=read_json(path,[]); self.messages=[tuple(x) for x in raw if isinstance(x,list) and len(x)==2 and x[0] in ('user','assistant') and isinstance(x[1],str)][-self.limit:] if isinstance(raw,list) else []
    def add(self,q,a):
        if not self.enabled:return
        if re.search(r'\b(password|api key|token|secret|credential)\b',q+' '+a,re.I):return
        self.messages=(self.messages+[('user',q),('assistant',a)])[-self.limit:]
        if self.persist:write_json(self.path,self.messages)
    def clear(self):
        self.messages=[]; self.path.unlink(missing_ok=True)
