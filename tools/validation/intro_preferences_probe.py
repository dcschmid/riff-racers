#!/usr/bin/env python3
"""Native preference editing, completed-intro persistence, and auto-skip after process restart.
Usage under Xvfb: python3 ... <engine> 1280x800
"""
import os,time,json
from menu_probe import Run,main_focus
from hud_shots_probe import press,to_race,clean
from settings_probe import enter,prefs,change,switch
profile='intro-prefs-'+str(os.getpid())
extra=('--config=racing.menu_window=1280x800','--config=racing.boot_mode=track_select','--config=racing.settings_probe=1','--config=racing.intro_probe=1')
runs=[]
def new(label):
    r=Run(label+'-'+str(os.getpid()),profile,extra);runs.append(r);return r
try:
    r=new('intro-first-view');enter(r)
    for category in ('controls','graphics','gameplay'):switch(r,category)
    press(r,'Down');change(r,'Right')
    assert prefs(r)['preferences']['gameplay']['race_intro']=='FIRST TIME PER TRACK'
    press(r,'Escape');r.wait('SHELL_STATE MAIN_MENU');main_focus(r,'play',lambda key:press(r,key));press(r,'Return')
    to_race(r);r.wait('SHELL_STATE RACE_INTRO');r.wait('RACE_INTRO phase=countdown')
    assert 'seen=true' in r.log.read_text();r.close()
    r=new('intro-saved-skip');enter(r)
    saved=prefs(r);assert saved['seen_intros'].get('iron_chorus') is True
    assert saved['preferences']['gameplay']['race_intro']=='FIRST TIME PER TRACK'
    press(r,'Escape');r.wait('SHELL_STATE MAIN_MENU');main_focus(r,'play',lambda key:press(r,key));press(r,'Return')
    to_race(r);r.wait('SHELL_RACE_PHASE countdown');r.wait('SHELL_RACE_PHASE racing')
    assert 'RACE_INTRO phase=fly' not in r.log.read_text();r.close()
    r=new('intro-always-skip');enter(r)
    for category in ('controls','graphics','gameplay'):switch(r,category)
    press(r,'Down');change(r,'Right')
    assert prefs(r)['preferences']['gameplay']['race_intro']=='ALWAYS SKIP'
    press(r,'Escape');r.wait('SHELL_STATE MAIN_MENU');main_focus(r,'play',lambda key:press(r,key));press(r,'Return')
    to_race(r);r.wait('SHELL_RACE_PHASE countdown');r.wait('SHELL_RACE_PHASE racing')
    assert 'RACE_INTRO phase=fly' not in r.log.read_text()
    print('INTRO PREFERENCES PASS: real Settings edits, viewed history saved, process reload, First Time auto-skip, Always Skip, countdown retained',flush=True)
finally:
    for r in runs:
        if r.process.poll() is None:r.close()
        clean(r)
