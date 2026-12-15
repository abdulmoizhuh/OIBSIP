"""Responsive Tk desktop UI; UI updates are marshalled via queues."""
import queue
import threading
import tkinter as tk
from tkinter import ttk
from datetime import datetime
from .core import Assistant
from .config import status, env, timezone, ROOT
from .speech import Speaker, Listener, WakeGate

class Dashboard:
    def __init__(self,root):
        self.root=root;root.title('NOVA V3.0 | Voice Assistant');root.geometry('1000x680');root.minsize(780,500);self.events=queue.Queue();self.commands=queue.Queue();self.stopping=threading.Event();self.mic_on=threading.Event();self.dark=False
        self.speaker=Speaker(False,lambda s:self.events.put(('status',s)));self.engine=Assistant(self.emit,self.alert);self.listener=Listener(self.speaker,status=lambda s:self.events.put(('status',s)));self.gate=WakeGate(False)
        self.style=ttk.Style();self.style.theme_use('clam');self.build();self.theme();self.refresh();self.root.after(100,self.poll);threading.Thread(target=self.worker,daemon=True).start();threading.Thread(target=self.voice_loop,daemon=True).start();root.protocol('WM_DELETE_WINDOW',self.close);self.emit('Hello! NOVA V3.0 is ready. Type a command or enable the microphone.')
    def build(self):
        head=ttk.Frame(self.root,padding=16);head.pack(fill='x');ttk.Label(head,text='N O V A   /   3.0',font=('Arial',21,'bold')).pack(side='left');self.status=tk.StringVar(value='Ready');ttk.Label(head,textvariable=self.status).pack(side='right');self.tabs=ttk.Notebook(self.root);self.tabs.pack(fill='both',expand=True,padx=16,pady=(0,16));self.pages={}
        for name in ('Assistant','Weather','Reminders','Email','Custom commands','Settings','Activity'):
            f=ttk.Frame(self.tabs,padding=15);self.tabs.add(f,text=name);self.pages[name]=f
        f=self.pages['Assistant'];self.chat=tk.Text(f,wrap='word',state='disabled',font=('Arial',12));self.chat.pack(fill='both',expand=True);row=ttk.Frame(f);row.pack(fill='x',pady=10);self.input=ttk.Entry(row);self.input.pack(side='left',fill='x',expand=True);self.input.bind('<Return>',lambda e:self.submit());ttk.Button(row,text='Send',command=self.submit).pack(side='left',padx=5);self.mic_button=ttk.Button(row,text='Mic off',command=self.toggle_mic);self.mic_button.pack(side='left');ttk.Button(row,text='Stop speech',command=self.speaker.interrupt).pack(side='left');self.wake=tk.BooleanVar();ttk.Checkbutton(f,text='Wake phrase mode (Hey NOVA)',variable=self.wake,command=self.toggle_wake).pack(anchor='w');ttk.Button(f,text='Standby',command=self.gate.standby).pack(anchor='w')
        f=self.pages['Weather'];self.city=ttk.Entry(f);self.city.insert(0,env('DEFAULT_CITY','Bahawalpur'));self.city.pack(fill='x');self.units=tk.StringVar(value='Celsius');ttk.Combobox(f,textvariable=self.units,values=['Celsius','Fahrenheit'],state='readonly').pack(anchor='w',pady=5);ttk.Button(f,text='Current weather',command=lambda:self.enqueue(f'weather in {self.city.get()} {self.units.get()}')).pack(anchor='w');ttk.Button(f,text='Tomorrow forecast',command=lambda:self.enqueue(f'forecast tomorrow in {self.city.get()} {self.units.get()}')).pack(anchor='w');self.weather=tk.StringVar(value='No weather requested.');ttk.Label(f,textvariable=self.weather,wraplength=700).pack(fill='x',pady=20)
        f=self.pages['Reminders'];self.reminders=tk.Listbox(f,height=12);self.reminders.pack(fill='both',expand=True);self.remcmd=ttk.Entry(f);self.remcmd.pack(fill='x');self.remcmd.insert(0,'Remind me to study in five minutes');ttk.Button(f,text='Run reminder command',command=lambda:self.enqueue(self.remcmd.get())).pack(anchor='w');ttk.Button(f,text='Refresh',command=self.refresh).pack(anchor='w')
        f=self.pages['Email'];ttk.Label(f,text='Compose through NOVA: recipient, subject, message, preview and confirmation.',wraplength=680).pack(anchor='w');ttk.Button(f,text='Start email',command=lambda:self.jump('send an email')).pack(anchor='w');ttk.Button(f,text='Cancel draft',command=lambda:self.jump('cancel')).pack(anchor='w');ttk.Label(f,text='Use the Assistant tab to enter each field.').pack(anchor='w')
        f=self.pages['Custom commands'];self.custom=tk.Listbox(f,height=10);self.custom.pack(fill='both',expand=True);self.trigger=ttk.Entry(f);self.trigger.pack(fill='x');self.trigger.insert(0,'Trigger phrase');self.response=ttk.Entry(f);self.response.pack(fill='x');self.response.insert(0,'Response');ttk.Button(f,text='Save / edit',command=lambda:self.jump('Whenever I say '+self.trigger.get()+', respond with '+self.response.get())).pack(anchor='w');ttk.Button(f,text='Delete trigger',command=lambda:self.jump('delete custom command '+self.trigger.get())).pack(anchor='w')
        f=self.pages['Settings'];self.lang=tk.StringVar(value=env('LANGUAGE','en-IN'));ttk.Label(f,text='Recognition language').pack(anchor='w');ttk.Combobox(f,textvariable=self.lang,values=['en-IN','en-US','ur-PK','auto'],state='readonly').pack(anchor='w');self.lang.trace_add('write',lambda *_:setattr(self.listener,'language',self.lang.get()));ttk.Label(f,text='Speech rate').pack(anchor='w');ttk.Scale(f,from_=80,to=300,value=self.speaker.rate,command=lambda v:setattr(self.speaker,'rate',int(float(v)))).pack(fill='x');ttk.Label(f,text='Volume').pack(anchor='w');ttk.Scale(f,from_=0,to=100,value=self.speaker.volume*100,command=lambda v:setattr(self.speaker,'volume',float(v)/100)).pack(fill='x');self.voice=ttk.Combobox(f,state='readonly');self.voice.pack(fill='x');self.voice.bind('<<ComboboxSelected>>',lambda e:setattr(self.speaker,'voice',self.speaker.voices[self.voice.current()][0]));ttk.Button(f,text='Toggle dark/light',command=self.theme).pack(anchor='w');ttk.Button(f,text='Clear memory',command=lambda:self.enqueue('clear memory')).pack(anchor='w');ttk.Button(f,text='Disable memory',command=lambda:self.enqueue('disable memory')).pack(anchor='w');ttk.Button(f,text='Enable memory',command=lambda:self.enqueue('enable memory')).pack(anchor='w');self.integrations=tk.StringVar();ttk.Label(f,textvariable=self.integrations,wraplength=700).pack(anchor='w');ttk.Label(f,text='AI provider/model and secrets: configure .env then restart.').pack(anchor='w')
        f=self.pages['Activity'];self.logs=tk.Text(f,state='disabled',wrap='word');self.logs.pack(fill='both',expand=True);ttk.Button(f,text='Refresh logs',command=self.refresh).pack(anchor='w');ttk.Button(f,text='Clear displayed activity',command=lambda:self.set_text(self.logs,'')).pack(anchor='w')
    def theme(self):
        self.dark=not self.dark;bg='#101827' if self.dark else '#f0f4f8';fg='#e2e8f0' if self.dark else '#17283c';panel='#19283c' if self.dark else '#ffffff';self.root.configure(bg=bg);self.style.configure('.',background=bg,foreground=fg,fieldbackground=panel);self.style.configure('TButton',padding=7);self.style.configure('TNotebook.Tab',padding=9);self.style.map('TNotebook.Tab',background=[('selected',panel)]);self.style.map('TButton',background=[('active',panel)])
        for widget in (self.chat,self.logs,self.reminders,self.custom):widget.configure(bg=panel,fg=fg,insertbackground=fg) if isinstance(widget,tk.Text) else widget.configure(bg=panel,fg=fg)
    def set_text(self,w,text,append=False):
        w.configure(state='normal');
        if not append:w.delete('1.0','end')
        w.insert('end',text);w.see('end');w.configure(state='disabled')
    def emit(self,text):self.events.put(('reply',text));self.speaker.say(text)
    def alert(self,text):self.events.put(('alert',text));self.speaker.say(text)
    def enqueue(self,text):
        if text.strip():self.events.put(('user',text));self.commands.put(text)
    def jump(self,text):self.tabs.select(self.pages['Assistant']);self.enqueue(text)
    def submit(self):text=self.input.get();self.input.delete(0,'end');self.enqueue(text)
    def toggle_mic(self):
        if self.mic_on.is_set():self.mic_on.clear();self.mic_button.configure(text='Mic off')
        else:self.mic_on.set();self.mic_button.configure(text='Mic on')
    def toggle_wake(self):self.gate.enabled=self.wake.get();self.gate.standby()
    def worker(self):
        while not self.stopping.is_set():
            try:text=self.commands.get(timeout=.2)
            except queue.Empty:continue
            self.events.put(('status','Processing'));self.engine.handle(text);self.events.put(('status','Ready'));self.events.put(('refresh',''))
    def voice_loop(self):
        while not self.stopping.is_set():
            if not self.mic_on.wait(.2):continue
            text=self.listener.listen(self.gate.phrases if self.gate.enabled and not self.gate.active and env('VOSK_MODEL') else None)
            if text is None:self.mic_on.clear();self.events.put(('mic_off',''));continue
            if not self.mic_on.is_set() or not text:continue
            text=self.gate.accept(text)
            if text is None:continue
            if not text:self.emit('I am listening.');continue
            self.enqueue(text)
    def refresh(self):
        self.reminders.delete(0,'end')
        for i,d,m,r,a in self.engine.reminders.list():self.reminders.insert('end',f'#{i}  {datetime.fromtimestamp(d,timezone()):%Y-%m-%d %H:%M}  {m}')
        self.custom.delete(0,'end')
        for k,v in list(self.engine.custom.data.items()):self.custom.insert('end',f'{k} → {v}')
        self.integrations.set('Configured only (not verified): '+', '.join(f'{k}: {"yes" if v else "no"}' for k,v in status().items()));self.voice['values']=[v[1] for v in self.speaker.voices]
        try:self.set_text(self.logs,(self.engine.directory/'nova.log').read_text(encoding='utf-8')[-10000:])
        except OSError:pass
    def poll(self):
        try:
            while True:
                kind,value=self.events.get_nowait()
                if kind=='status':self.status.set(value)
                elif kind=='mic_off':self.mic_button.configure(text='Mic off')
                elif kind=='refresh':self.refresh()
                elif kind in ('reply','user','alert'):
                    self.set_text(self.chat,('You: ' if kind=='user' else 'NOVA: ')+value+'\n\n',True)
                    if kind=='alert':self.root.bell();self.refresh()
                    if kind=='reply' and value.startswith(('Current weather','Tomorrow forecast')):self.weather.set(value)
        except queue.Empty:pass
        if self.engine.closed:self.close();return
        self.root.after(100,self.poll)
    def close(self):self.stopping.set();self.mic_on.clear();self.engine.close();self.speaker.close();self.root.destroy()

def main():
    try:root=tk.Tk()
    except tk.TclError:print('Desktop GUI unavailable. Run python advanced.py --text --silent.');return
    Dashboard(root);root.mainloop()
