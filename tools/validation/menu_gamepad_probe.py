#!/usr/bin/env python3
"""Real engine controller journey via a temporary Linux Xbox-compatible device."""
import os,re,time
from pathlib import Path
from virtual_gamepad import Gamepad
from menu_probe import Run,shot

pad=Gamepad();run=None
def press(kind,code,value,binding):
    start=run.log.stat().st_size;pad.event(kind,code,value)
    def ack(prefix):
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            if any(prefix in line and '[%s]'%binding in line for line in run.log.read_text()[start:].splitlines()):return
            time.sleep(.01)
        raise RuntimeError('Controller acknowledgement missing: '+prefix+' '+binding)
    try:ack('SHELL_INPUT')
    finally:pad.event(kind,code,0)
    ack('SHELL_RELEASE');time.sleep(.25)
def button(code,binding):press(1,code,1,binding)
def down():press(3,17,1,'menu_down')
try:
    run=Run('gamepad','gamepad-probe-'+str(os.getpid()))
    # B (pad_back) skips the intro; the title then accepts any controller button (A here).
    run.wait('SHELL_STATE INTRO');button(305,'pad_back');run.wait('SHELL_STATE TITLE')
    button(304,'pad_confirm');run.wait('SHELL_STATE MAIN_MENU')
    down();run.wait('SHELL_FOCUS MAIN_MENU 2')
    press(3,1,32767,'pad_down');run.wait('SHELL_FOCUS MAIN_MENU 3')
    press(3,17,-1,'menu_up');run.wait('SHELL_FOCUS MAIN_MENU 2')
    press(3,1,-32768,'pad_up');run.wait('SHELL_FOCUS MAIN_MENU 1')
    button(304,'pad_confirm');run.wait('SHELL_STATE TRACK_SELECT')
    press(3,16,1,'menu_right');press(3,16,-1,'menu_left')
    button(304,'pad_confirm');run.wait('SHELL_VIEW TRACK_SELECT track')
    # A fresh profile has only the first track open: D-pad right lands on a locked one, A is refused, left returns.
    press(3,16,1,'menu_right');run.wait('SHELL_VIEW TRACK_SELECT track')
    button(304,'pad_confirm');run.wait('SHELL_LOCKED razorline_riot');time.sleep(.6);shot('gamepad-track-locked')
    press(3,16,-1,'menu_left');run.wait('SHELL_VIEW TRACK_SELECT track')
    button(305,'pad_back');run.wait('SHELL_VIEW TRACK_SELECT world')
    button(304,'pad_confirm');button(304,'pad_confirm');run.wait('SHELL_STATE DIFFICULTY')
    for _ in range(3):down()
    button(304,'pad_confirm');run.wait('SHELL_STATE RACE_INTRO')
    button(304,'pad_confirm');run.wait('SHELL_STATE RACE')
    run.wait('SHELL_RACE_PHASE racing',30)
    button(315,'pad_start');run.wait('SHELL_STATE PAUSE');time.sleep(.5);shot('gamepad-pause')
    button(305,'pad_back');run.wait('SHELL_STATE RACE')
    button(315,'pad_start');run.wait('SHELL_STATE PAUSE')
    # Start resumes through the Pause screen's short fade, exactly like B.
    button(315,'pad_start');run.wait('SHELL_STATE RACE');button(315,'pad_start');run.wait('SHELL_STATE PAUSE')
    # Controls and Settings are nested screens: B goes back to the row that opened them and never resumes.
    for _ in range(3):down()
    button(304,'pad_confirm');run.wait('SHELL_STATE HELP');time.sleep(1.3);shot('gamepad-controls');button(305,'pad_back');run.wait('SHELL_FOCUS PAUSE 4')
    down();button(304,'pad_confirm');run.wait('SHELL_PAUSE SETTINGS paused=true return=PAUSE');time.sleep(.4);shot('gamepad-settings-paused')
    press(3,16,-1,'menu_left');run.wait('SHELL_VOLUME master 0.95');press(3,16,1,'menu_right');run.wait('SHELL_VOLUME master 1.00')
    button(305,'pad_back');run.wait('SHELL_PAUSE PAUSE paused=true');run.wait('SHELL_FOCUS PAUSE 5')
    # RETRY asks first: B cancels. MAIN MENU is confirmed with D-pad right then A (NO is the default).
    for _ in range(3):press(3,17,-1,'menu_up')
    button(304,'pad_confirm');run.wait('SHELL_CONFIRM retry');time.sleep(.4);shot('gamepad-pause-confirm')
    button(305,'pad_back');run.wait('SHELL_CONFIRM none')
    for _ in range(4):down()
    button(304,'pad_confirm');run.wait('SHELL_CONFIRM main_menu')
    press(3,16,1,'menu_right');button(304,'pad_confirm');run.wait('SHELL_STATE MAIN_MENU');run.wait('SHELL_SCENE showcase')
    # Credits: bumpers switch sections, D-pad/stick browse and scroll, B follows the hierarchy.
    for _ in range(4):down()
    button(304,'pad_confirm');run.wait('SHELL_STATE CREDITS');run.wait('SHELL_CREDITS 1/')
    button(311,'pad_drift');run.wait('SHELL_CREDITS 2/');button(310,'pad_remix');run.wait('SHELL_CREDITS 1/')
    for _ in range(4):button(311,'pad_drift')
    run.wait('SHELL_CREDITS 5/6');button(304,'pad_confirm');run.wait('SHELL_CREDITS_MODE list')
    down();run.wait('SHELL_CREDITS_MODE list item=2 ')
    press(3,1,-32768,'pad_up');run.wait('SHELL_CREDITS_MODE list item=1 ')
    button(304,'pad_confirm');run.wait('SHELL_CREDITS_MODE detail item=1 ')
    button(304,'pad_confirm');run.wait('SHELL_CREDITS_MODE license item=1 ')
    down();run.wait('SHELL_CREDITS_SCROLL 2')
    press(3,1,32767,'pad_down');run.wait('SHELL_CREDITS_SCROLL 3')
    time.sleep(.4);shot('gamepad-credits-license')
    for mode in ('detail','list','sections'):
        button(305,'pad_back');run.wait('SHELL_CREDITS_MODE '+mode)
    button(305,'pad_back');run.wait('SHELL_STATE MAIN_MENU')
    # Garage uses the actual Linux joystick driver: bumpers, stick, Y, A/B.
    for _ in range(2):down()
    button(304,'pad_confirm');run.wait('SHELL_STATE GARAGE');run.wait('SHELL_GARAGE tab=kart')
    for category in ('driver','accessories','effects','kart'):
        button(311,'pad_drift');run.wait('SHELL_GARAGE tab='+category)
    button(310,'pad_remix');run.wait('SHELL_GARAGE tab=effects')
    button(311,'pad_drift');run.wait('SHELL_GARAGE tab=kart')
    button(308,'pad_recover');run.wait('SHELL_GARAGE_KART groove_machine')
    down();run.wait('SHELL_GARAGE tab=kart row=kart_color:iron_chorus_orange state=locked')
    press(3,16,1,'menu_right');run.wait('SHELL_FOCUS GARAGE 11');time.sleep(1.4);shot('gamepad-garage-equip-focus')
    press(3,16,-1,'menu_left');run.wait('SHELL_FOCUS GARAGE 6')
    button(304,'pad_confirm');time.sleep(.4)
    assert 'SHELL_GARAGE_EQUIP' not in run.log.read_text(),'a locked reward must not equip from the controller'
    button(311,'pad_drift');run.wait('SHELL_GARAGE tab=driver')
    press(3,1,32767,'pad_down');run.wait('SHELL_GARAGE tab=driver row=driver:kira_pulse state=unlocked')
    button(304,'pad_confirm');run.wait('SHELL_GARAGE_EQUIP driver:kira_pulse')
    button(305,'pad_back');run.wait('SHELL_STATE MAIN_MENU')
    # Disconnect during a held stick: focus must stop repeating.
    pad.event(3,1,32767);run.wait('SHELL_FOCUS MAIN_MENU 2');pad.close()
    run.wait('SHELL_DISCONNECTED MAIN_MENU')
    time.sleep(.6)
    text=run.log.read_text()[run.cursor:]
    focus=re.findall(r'SHELL_FOCUS MAIN_MENU (\d+)',text)
    assert all(value=='2' for value in focus),'Navigation changed focus after gamepad disconnected'
    print('GAMEPAD MENU PASS: real Linux driver, A/B/Start, D-pad, stick axes, world/track, race pause/return, confirmations, nested Controls/Settings, credits bumpers, Garage tabs/focus/refused equip and disconnect')
finally:
    pad.close()
    if run:
        run.close()
        for line in run.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save=Path(line.split('SHELL_SAVE_PATH ',1)[1]);save.unlink(missing_ok=True);Path(str(save)+'.backup').unlink(missing_ok=True)
