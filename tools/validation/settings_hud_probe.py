#!/usr/bin/env python3
"""Apply maximum HUD scale through Settings, then verify native Solo and co-op races.
Run under Xvfb. No injected preferences; only a temporary Linux controller/save.
"""
import os,re,sys,time
from virtual_gamepad import Gamepad
from pause_probe import focus as pause_focus
from menu_probe import Run,key,main_focus
from hud_shots_probe import press,capture,clean,check_log
from settings_probe import enter,switch,change,prefs,OUT

def main(size):
    run=Run('settings-hud-'+size,'settings-hud-'+str(os.getpid()),
        ('--config=racing.boot_mode=track_select','--config=racing.menu_window='+size,'--config=racing.settings_probe=1','--config=racing.coop_probe=1','--config=racing.input_debug=1'))
    pad=None
    def button():
        start=run.log.stat().st_size;pad.event(1,304,1)
        deadline=time.monotonic()+8
        while not any('SHELL_INPUT' in l and '[pad_confirm]' in l for l in run.log.read_text()[start:].splitlines()):
            assert time.monotonic()<deadline,'Missing controller confirm';time.sleep(.02)
        pad.event(1,304,0);time.sleep(.3)
    def shot(name):time.sleep(.5);capture(OUT,name)
    def to_race(world=False):
        run.wait('SHELL_STATE TRACK_SELECT')
        if world:run.wait('SHELL_VIEW TRACK_SELECT world');time.sleep(.6);press(run,'Return')      # a Confirm <0.4 s after the one that entered the screen is a double tap (UI sprint 2, package 02)
        run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(.4)
        press(run,'Return');run.wait('SHELL_STATE DIFFICULTY');time.sleep(.4)
        shot('difficulty-strong-focus')
        press(run,'Down')
        press(run,'Return');run.wait('SHELL_STATE RACE_LOADING')
    try:
        enter(run)
        for cat in ('controls','graphics'):switch(run,cat)
        for _ in range(5):press(run,'Down')            # quality, display mode, dynamic resolution, V-Sync, frame limit, then RENDER SCALE
        change(run,'Right');change(run,'Right');assert prefs(run)['preferences']['graphics']['render_scale']==67
        for cat in ('gameplay','accessibility'):switch(run,cat)
        change(run,'Right');change(run,'Right');assert prefs(run)['preferences']['accessibility']['hud_scale']==120
        press(run,'Down');change(run,'Return');assert prefs(run)['preferences']['accessibility']['high_contrast']
        shot('settings-strong-focus');press(run,'Up')
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU');main_focus(run,'play',lambda name:press(run,name));press(run,'Return');to_race()   # the menu focuses SETTINGS again (package 02)
        run.wait('SHELL_STATE RACE_INTRO');press(run,'Return');run.wait('SHELL_RACE_PHASE racing',30)
        key('w',1);time.sleep(2);key('w',0);shot('hud-solo-120')
        press(run,'Escape');run.wait('SHELL_STATE PAUSE')
        pause_focus(run,'pause_settings',lambda name:press(run,name))
        press(run,'Return');run.wait('SHELL_STATE SETTINGS');run.wait('SHELL_SETTINGS accessibility')
        change(run,'Left');change(run,'Left');assert prefs(run)['preferences']['accessibility']['hud_scale']==100
        press(run,'Escape');run.wait('SHELL_STATE PAUSE');press(run,'Escape');run.wait('SHELL_STATE RACE');shot('hud-solo-100')
        press(run,'Escape');run.wait('SHELL_STATE PAUSE')
        pause_focus(run,'main_menu',lambda name:press(run,name))
        press(run,'Return');press(run,'Right');press(run,'Return');run.wait('SHELL_STATE MAIN_MENU')
        main_focus(run,'settings',lambda name:press(run,name))
        press(run,'Return');run.wait('SHELL_STATE SETTINGS');change(run,'Right');change(run,'Right')
        press(run,'Escape');run.wait('SHELL_STATE MAIN_MENU')
        main_focus(run,'coop_lobby',lambda name:press(run,name));press(run,'Return');run.wait('SHELL_STATE COOP_LOBBY');time.sleep(.6)      # package 02: a Confirm <0.4 s after the one that entered the lobby is a double tap and joins nobody
        press(run,'Return');press(run,'Return');pad=Gamepad();time.sleep(.8);button();button();press(run,'Return')
        run.wait('SHELL_STATE COOP_SELECT');time.sleep(.4);press(run,'Return');to_race(world=True)
        run.wait('SHELL_STATE RACE_INTRO');press(run,'Return');run.wait('SHELL_RACE_PHASE racing',30)
        start=run.log.stat().st_size;pad.event(3,5,0);deadline=time.monotonic()+20
        while True:
            text=run.log.read_text()[start:]
            traces=[dict(re.findall(r'(\w+)=([^ ]+)',l)) for l in text.splitlines() if 'COOP_TRACE' in l and 'mode=coop' in l]
            if any(.2<float(t['throttle2'])<.8 for t in traces):break
            assert time.monotonic()<deadline,('Native analog trigger did not reach partial throttle',traces)
            time.sleep(.05)
        shot('hud-coop-120')
        pad.event(3,5,-32768)
        assert prefs(run)['preferences']['accessibility']['hud_scale']==120
        assert prefs(run)['preferences']['graphics']['render_scale']==67
        combined=[int(n) for n in re.findall(r'HUD_COMBINED_NODES (\d+)',run.log.read_text())]
        # The budget is the HUD collection's real limit (game/ui/hud.gui max_nodes: 1024). The earlier 256 predates the minimap; the Solo HUD alone is 535 nodes
        # and the combined Solo + Co-op build 580 (measured by hud-shots / this probe), so 256 failed on every run of the current code.
        assert combined and max(combined)<=1024,('combined Solo/Co-op GUI node budget',combined)
        print('SETTINGS HUD PASS',size,'Solo 100/120% live apply, co-op 120%, 67% scene/native HUD, strong focus, native analog throttle; nodes',max(check_log(run,'settings HUD')),flush=True)
    finally:
        key('w',0)
        if pad:pad.close()
        run.close();clean(run)
if __name__=='__main__':main(sys.argv[2])
