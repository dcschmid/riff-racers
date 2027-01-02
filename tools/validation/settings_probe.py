#!/usr/bin/env python3
"""Actual-engine Settings review: real input, every category, presets, capture, persistence.
Run under Xvfb: python3 tools/validation/settings_probe.py <engine> <WxH> [full|shots|pad].
Uses an isolated save, removed after verification. No settings are injected into the game.
"""
import json,os,re,sys,time
from pathlib import Path
from menu_probe import Run,key,ROOT,main_focus
from hud_shots_probe import press,capture,clean
OUT=ROOT/'build/evidence/settings'/sys.argv[2];OUT.mkdir(parents=True,exist_ok=True)
def prefs(run):
    lines=re.findall(r'SHELL_PREFERENCES (.+)',run.log.read_text())
    assert lines,'Missing actual preference evidence'
    return json.loads(lines[-1])
def change(run,name):
    before=len(re.findall('SHELL_PREFERENCES ',run.log.read_text()))
    press(run,name)
    deadline=time.monotonic()+5
    while len(re.findall('SHELL_PREFERENCES ',run.log.read_text()))<=before:
        assert run.process.poll() is None
        if time.monotonic()>deadline:raise RuntimeError('Preference did not apply: '+name)
        time.sleep(.02)
def switch(run,name):
    press(run,'Tab');run.wait('SHELL_SETTINGS '+name);time.sleep(.3)
def enter(run):
    run.wait('SHELL_STATE TRACK_SELECT');run.wait('SHELL_SCENE showcase');time.sleep(.7)
    press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
    main_focus(run,'settings',lambda name:press(run,name))
    press(run,'Return');run.wait('SHELL_STATE SETTINGS');time.sleep(.5)
LAST={}
def shot(name,wait=.35,tries=4):
    """A capture that differs from the previous one. The `import` shim of the nested display often hands back the PREVIOUS frame (byte-identical), which made
    different pages look alike (package 16: accessibility == gameplay, capture == list, ...). A retry that is identical again is accepted after `tries`."""
    import hashlib
    time.sleep(wait)
    for _ in range(tries):
        capture(OUT,name);digest=hashlib.md5((OUT/(name+'.png')).read_bytes()).hexdigest()
        if digest!=LAST.get('md5'):break
        time.sleep(.5)
    LAST['md5']=digest
def check(run):
    text=run.log.read_text()
    # Xvfb lacks DRI3: a physical-device rejection followed by llvmpipe selection is expected.
    errors=[l for l in text.splitlines() if re.search('ERROR:(SCRIPT|RESOURCE|GRAPHICS)',l)]
    errors=[l for l in errors if not ('Device selection failed for device' in l and 'Vulkan device selected:' in text)]
    assert not errors,'Engine errors: '+repr(errors)
    nodes=[int(n) for n in re.findall(r'SHELL_NODES SETTINGS (\d+)',text)]
    assert nodes and max(nodes)<=380,('Settings node budget',nodes)
    assert all(int(n)<=7 for n in re.findall(r'SHELL_SETTINGS_TEXT_LINES (\d+)',text)), 'Focused description exceeds its measured panel'
    assert all(int(n)<=6 for n in re.findall(r'SHELL_SETTINGS_DIALOG \w+ default=dialog_no lines=(\d+)',text)), 'Dialog copy exceeds its measured panel'
    return max(nodes)
def keyboard(size,full):
    profile='settings-qa-'+size+'-'+str(os.getpid());runs=[]
    extra=('--config=racing.boot_mode=track_select','--config=racing.menu_window='+size,'--config=racing.settings_probe=1')
    run=Run('settings-'+size,profile,extra);runs.append(run)
    try:
        enter(run);shot('audio')
        change(run,'Left');assert prefs(run)['master']==.95
        for category in ('music','sfx','ambience','ui'):
            press(run,'Down');change(run,'Left');assert prefs(run)[category]==.95
        for _ in range(4):press(run,'Up')
        for _ in range(7):press(run,'Down')
        shot('audio-scrolled');change(run,'Return');assert prefs(run)['preferences']['audio']['mute_unfocused']
        switch(run,'controls');shot('controls-general');change(run,'Right')
        assert prefs(run)['preferences']['controls']['steering_deadzone']==.25
        press(run,'Up');press(run,'Right');press(run,'Return');run.wait('SHELL_SETTINGS controls tab=2');shot('controller-bindings')
        press(run,'Up');press(run,'Right');press(run,'Return');run.wait('SHELL_SETTINGS controls tab=3');shot('keyboard-bindings')
        if full:
            press(run,'Return');time.sleep(.2);shot('binding-capture');press(run,'s');time.sleep(.3);shot('binding-conflict')
            assert prefs(run)['preferences']['controls']['bindings']['keyboard']['throttle'][0]=='key_w'
            press(run,'Left');change(run,'Return');assert prefs(run)['preferences']['controls']['bindings']['keyboard']['throttle']==['key_s']
            shot('binding-swapped')
            # Capture can be cancelled without a mutation.
            press(run,'Return');press(run,'Escape');time.sleep(.25)
            assert prefs(run)['preferences']['controls']['bindings']['keyboard']['throttle']==['key_s']
            binding_rows=int(re.findall(r'SHELL_SETTINGS controls tab=3 rows=(\d+)',run.log.read_text())[-1])
            for _ in range(binding_rows-1):press(run,'Down')
            shot('keyboard-scrolled');press(run,'Return');press(run,'Left');change(run,'Return')
            assert prefs(run)['preferences']['controls']['bindings']['keyboard']['throttle'][0]=='key_w'
        switch(run,'graphics');shot('graphics-auto')
        if full:
            g=lambda:prefs(run)['preferences']['graphics']
            assert g()['quality']=='AUTO' and g()['dynamic_resolution']=='AUTO' and g()['display_mode']=='FULLSCREEN'
            change(run,'Right');assert g()['quality']=='PERFORMANCE';shot('graphics-performance')
            change(run,'Right');change(run,'Right');change(run,'Right');change(run,'Right');assert g()['quality']=='ULTRA';shot('graphics-ultra')
            change(run,'Right');assert g()['quality']=='AUTO'
            # The probe engine runs windowed: choosing WINDOWED matches it (no restart prompt) and is remembered.
            press(run,'Down');change(run,'Right');assert g()['display_mode']=='WINDOWED'
            press(run,'Down');change(run,'Right');assert g()['dynamic_resolution']=='OFF'
            press(run,'Down');change(run,'Return');assert not g()['vsync']
            press(run,'Down');change(run,'Right');assert g()['frame_limit']==90
            press(run,'Down');change(run,'Left');change(run,'Left');assert g()['render_scale']==90
            shot('graphics-scaled')
            # Reset category asks, defaults to KEEP, then deliberate confirmation restores the defaults.
            press(run,'Down')                                   # RENDERER is the last row; its value needs a restart, see tests/renderer_choice.lua
            press(run,'Down');press(run,'Return');shot('reset-confirm');press(run,'Left');change(run,'Return')
            assert g()['render_scale']==0 and g()['quality']=='AUTO' and g()['display_mode']=='FULLSCREEN' and g()['dynamic_resolution']=='AUTO'
        switch(run,'gameplay');shot('gameplay')
        press(run,'Return');run.wait('SHELL_STATE ASSISTS');press(run,'Escape');run.wait('SHELL_STATE SETTINGS');time.sleep(.3)
        gameplay_keys=re.findall(r'add\("gameplay","([^"]+)"',(ROOT/'game/core/preferences/schema.lua').read_text())
        for _ in range(1+gameplay_keys.index('speed_effects')):press(run,'Down')
        change(run,'Left');assert prefs(run)['preferences']['gameplay']['speed_effects']=='LOW'
        switch(run,'accessibility');shot('accessibility')
        if full:
            change(run,'Right');assert prefs(run)['preferences']['accessibility']['hud_scale']==110
            press(run,'Down');change(run,'Return');press(run,'Down');change(run,'Return');press(run,'Down');change(run,'Return')
            press(run,'Down');change(run,'Return');assert prefs(run)['preferences']['accessibility']['reduced_fog']
            press(run,'Down');change(run,'Return');assert prefs(run)['preferences']['accessibility']['reduced_motion']
            # HUD DETAIL (selector, last row of the page): FULL -> COMPACT, kept across the restart below.
            assert prefs(run)['preferences']['accessibility']['hud_detail']=='FULL'
            press(run,'Down');change(run,'Right');assert prefs(run)['preferences']['accessibility']['hud_detail']=='COMPACT'
            shot('accessibility-reduced')
        switch(run,'credits');shot('credits-action')
        press(run,'Return');run.wait('SHELL_STATE CREDITS');press(run,'Escape');run.wait('SHELL_STATE SETTINGS');time.sleep(.3)
        saved=prefs(run);press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');run.close()
        if full:
            # Restart the actual process with its actual profile, and compare all preferences.
            run=Run('settings-persistence-'+size,profile,extra);runs.append(run);enter(run)
            assert prefs(run)==saved,'Restart changed saved preferences'
            shot('after-restart')
            # Fresh focus is audio; all-settings reset is reached without a mouse.
            for _ in range(5):switch(run,['controls','graphics','gameplay','accessibility','credits'][_])
            press(run,'Down');press(run,'Return');shot('reset-all-default-keep');press(run,'Return');time.sleep(.2)
            assert prefs(run)==saved,'Default confirmation must keep settings'
            press(run,'Return');press(run,'Left');change(run,'Return')
            final=prefs(run)
            assert all(final[key]==1 for key in ('master','music','sfx','ambience','ui')) and final['preferences']['controls']['steering_deadzone']==.2
            assert final['preferences']['graphics']['render_scale']==0 and final['preferences']['accessibility']['hud_scale']==100
            assert not final['preferences']['accessibility']['reduced_fog'] and not final['preferences']['accessibility']['reduced_motion']
            assert final['preferences']['accessibility']['hud_detail']=='FULL'
            assert final['fans']==saved['fans'] and final['progress']==saved['progress'] and final['intro_seen']==saved['intro_seen']
        print('SETTINGS PASS',size,'full' if full else 'shots','nodes',max(check(r) for r in runs),flush=True)
    finally:
        for r in runs:
            if r.process.poll() is None:r.close()
            clean(r)
if __name__=='__main__':keyboard(sys.argv[2],len(sys.argv)<4 or sys.argv[3]=='full')
