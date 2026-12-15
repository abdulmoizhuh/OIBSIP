"""Allowlisted local application and browser launching. No shell execution."""
import platform
import shutil
import subprocess
import webbrowser
from urllib.parse import urlencode
SITES={'google':'https://www.google.com','youtube':'https://www.youtube.com','gmail':'https://mail.google.com','github':'https://github.com','wikipedia':'https://en.wikipedia.org','facebook':'https://www.facebook.com','linkedin':'https://www.linkedin.com','google maps':'https://maps.google.com'}
APPS={
'Windows':{'calculator':['calc.exe'],'notepad':['notepad.exe'],'file explorer':['explorer.exe'],'visual studio code':['code.cmd'],'terminal':['wt.exe'],'microsoft word':['winword.exe']},
'Linux':{'calculator':['gnome-calculator'],'notepad':['gedit'],'file explorer':['xdg-open','.'],'visual studio code':['code'],'terminal':['x-terminal-emulator'],'microsoft word':['libreoffice','--writer']},
'Darwin':{'calculator':['open','-a','Calculator'],'notepad':['open','-a','TextEdit'],'file explorer':['open','-a','Finder'],'visual studio code':['open','-a','Visual Studio Code'],'terminal':['open','-a','Terminal'],'microsoft word':['open','-a','Pages']}}
def search(query):
    if not query.strip():return 'Please provide a search topic.'
    return 'Opening Google search.' if webbrowser.open('https://www.google.com/search?'+urlencode({'q':query})) else 'Browser did not open; check your default browser.'
def launch(target):
    target=target.lower().strip(); target={'vs code':'visual studio code','explorer':'file explorer','word':'microsoft word','browser':'web browser','text editor':'notepad'}.get(target,target)
    if target in SITES or target=='web browser':return 'Browser launch requested.' if webbrowser.open(SITES.get(target,'https://www.google.com')) else 'Could not open browser.'
    # Reject unknown targets before platform.system() can spawn Windows "ver".
    if not any(target in apps for apps in APPS.values()):
        return 'Application is not on the approved list.'
    args=APPS.get(platform.system(),{}).get(target)
    if not args:return 'Application is not on the approved list.'
    if not shutil.which(args[0]):return 'Approved application is not installed or not on PATH.'
    try:subprocess.Popen(args,shell=False); return 'Application launch requested.'
    except OSError:return 'Application could not be launched.'
