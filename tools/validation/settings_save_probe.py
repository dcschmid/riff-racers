#!/usr/bin/env python3
"""Real-engine check of old, damaged and partial saves and of the restart (UI sprint 2, package 16).
Run under Xvfb: python3 tools/validation/settings_save_probe.py <engine> <WxH> [hostile,old,partial].
For each case the development fixture (game/app/settings_probe.lua, racing.settings_save=<case>) writes the save BEFORE the profile is loaded, so the engine
runs its real migration and validation. The first SHELL_PREFERENCES line is compared against an oracle written here (not read from the game), then one
option is changed in Settings, the engine is closed and started again on the same profile: the restart must show the sanitised profile plus the change.
Uses an isolated save that is removed afterwards.
"""
import json,os,re,sys,time
from menu_probe import Run,ROOT
from hud_shots_probe import press
from settings_probe import enter,switch,change,check,shot,OUT

DEFAULTS={
    'audio':{'menu_music':True,'dynamic_music':True,'mute_unfocused':False,'reduced_dynamics':'OFF','stereo_width':'FULL','engine_level':'100%'},
    'controls':{'steering_deadzone':.2,'throttle_deadzone':0,'brake_deadzone':0,'sensitivity':1,'response':'LINEAR'},
    'graphics':{'quality':'AUTO','display_mode':'FULLSCREEN','dynamic_resolution':'AUTO','vsync':True,'frame_limit':60,'render_scale':0,'renderer':'AUTO','auto_level':'MEDIUM'},
    'gameplay':{'race_intro':'ALWAYS SHOW','speed_effects':'FULL','update_check':True,'character_reactions':'FULL'},
    'accessibility':{'hud_scale':100,'high_contrast':False,'reduced_flashing':False,'reduced_brightness':False,'reduced_fog':False,'reduced_motion':False,'hud_detail':'FULL'},
}
KEYBOARD={'throttle':['key_w','key_up'],'brake':['key_s','key_down'],'left':['key_a','key_left'],'right':['key_d','key_right'],'drift':['key_space'],'remix':['key_q'],'recover':['key_backspace'],'pit':['key_t']}
PAD={'drift':['pad_drift','pad_back'],'remix':['pad_remix','pad_confirm'],'recover':['pad_recover'],'pit':['pad_west']}
MIXER=('master','music','sfx','ambience','ui')

def expected(case):
    tree={k:dict(v) for k,v in DEFAULTS.items()}
    mixer={k:1 for k in MIXER};fans=0;intro=False
    if case=='hostile':
        # A number outside a slider's range is pressed to its edge (the mixer 7 -> 1, -3 -> 0; steering deadzone 99 -> 40 %, which keeps steering usable);
        # text, NaN, infinity, a wrong type and a value outside a selector's list fall back to the default.
        tree['controls']['steering_deadzone']=.4
        mixer.update(master=1,music=0,sfx=1,ambience=1,ui=1);fans=1234;intro=True
    elif case=='old':
        mixer.update(master=.42,music=.5,sfx=.25,ambience=.9,ui=.1);intro=True
    elif case=='partial':
        tree['graphics'].update(quality='HIGH',render_scale=75);tree['accessibility']['reduced_motion']=True;tree['audio'].update(menu_music=False,reduced_dynamics='STRONG',stereo_width='NARROW',engine_level='60%');fans=77
    return tree,mixer,fans,intro

def preferences_line(run,index):
    # The marker shows up before the engine has written the whole (buffered) line: wait until the wanted line parses (S4-35: this was a race, JSONDecodeError at column 84).
    deadline=time.monotonic()+10
    while True:
        lines=re.findall(r'SHELL_PREFERENCES (.+)',run.log.read_text())
        if lines:
            try: return json.loads(lines[index])
            except ValueError: pass
        assert time.monotonic()<deadline,'the SHELL_PREFERENCES line never completed'
        time.sleep(.05)

def first_prefs(run):
    run.wait('SHELL_PREFERENCES ',40)
    return preferences_line(run,0)

def compare(got,case):
    tree,mixer,fans,intro=expected(case)
    prefs=got['preferences']
    assert prefs['version']==1,('preference schema version',prefs['version'])
    for category,values in tree.items():
        assert set(prefs[category])-set(values)<={'bindings'},(case,category,'unexpected keys',sorted(set(prefs[category])-set(values)))
        for key,value in values.items(): assert prefs[category][key]==value,(case,category,key,prefs[category][key],'expected',value)
    assert prefs['controls']['bindings']['keyboard']==KEYBOARD and prefs['controls']['bindings']['gamepad']==PAD,(case,'bindings',prefs['controls']['bindings'])
    for key in MIXER: assert abs(got[key]-mixer[key])<1e-9,(case,key,got[key],'expected',mixer[key])
    assert got['fans']==fans and got['intro_seen']==intro,(case,'progress',got['fans'],got['intro_seen'])

def clean_save(run):
    for line in run.log.read_text().splitlines():
        if 'SHELL_SAVE_PATH ' in line:
            from pathlib import Path
            save=Path(line.split('SHELL_SAVE_PATH ',1)[1])
            for suffix in ('','.backup','.migration-backup','.staging'): Path(str(save)+suffix).unlink(missing_ok=True)

def one(case,size):
    profile='settings-save-%s-%s-%d'%(case,size,os.getpid());runs=[];result={}
    extra=('--config=racing.boot_mode=track_select','--config=racing.menu_window='+size,'--config=racing.settings_probe=1','--config=racing.settings_save='+case)
    try:
        run=Run('settings-save-%s-%s'%(case,size),profile,extra);runs.append(run)
        got=first_prefs(run);compare(got,case)
        assert 'SHELL_SETTINGS_SEED '+case in run.log.read_text(),'the fixture did not write the '+case+' save'
        result['first']=got['preferences']['accessibility']['hud_scale']
        enter(run);shot('save-%s-audio'%case)
        # One real change on the accessibility page (HUD SCALE, first row), then back to the menu: the profile is written clean.
        for category in ('controls','graphics','gameplay','accessibility'):
            switch(run,category)
            if category=='gameplay': shot('save-%s-gameplay'%case)
        shot('save-%s-accessibility'%case)
        change(run,'Right')
        saved=preferences_line(run,-1)
        assert saved['preferences']['accessibility']['hud_scale']==110,('the change did not apply',saved['preferences']['accessibility'])
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');check(run);run.close()
        # Restart on the same profile: the fixture writes nothing (a save exists), so everything shown now was loaded from the file the first run saved.
        run=Run('settings-save-%s-%s-restart'%(case,size),profile,extra);runs.append(run)
        again=first_prefs(run)
        assert 'SHELL_SETTINGS_SEED' not in run.log.read_text(),'the restart wrote the fixture again'
        assert again['preferences']==saved['preferences'],'Restart changed the saved preferences'
        for key in MIXER: assert abs(again[key]-saved[key])<1e-9,(key,again[key],saved[key])
        assert again['fans']==saved['fans'] and again['intro_seen']==saved['intro_seen']
        run.close()
        print('SETTINGS SAVE PASS',case,size,flush=True)
    finally:
        for r in runs:
            if r.process.poll() is None: r.close()
        if runs: clean_save(runs[0])

if __name__=='__main__':
    size=sys.argv[2];cases=(sys.argv[3] if len(sys.argv)>3 else 'hostile,old,partial').split(',')
    for case in cases: one(case,size)
    print('SETTINGS SAVE ALL PASS',size,','.join(cases),flush=True)
