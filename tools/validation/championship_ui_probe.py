#!/usr/bin/env python3
"""Actual native championship navigation, focus, mouse, keyboard and optional virtual gamepad; isolated save."""
import ctypes,os,re,sys,time
from pathlib import Path
import menu_probe as fixture
from pause_probe import focus as pause_focus
MODE=sys.argv[2] if len(sys.argv)>2 else 'keyboard'
SIZE=sys.argv[3] if len(sys.argv)>3 else '1280x720'
pad=None;run=None
OUT=Path(os.environ.get('RIFF_CHAMP_EVIDENCE',str(fixture.ROOT/'build/evidence/championship')))/SIZE/MODE;OUT.mkdir(parents=True,exist_ok=True)
def press(name):
    if pad:
        kind,code,value={'Return':(1,304,1),'Escape':(1,305,1),'Pause':(1,315,1),'Page_Down':(1,311,1),'Page_Up':(1,310,1),'Up':(3,17,-1),'Down':(3,17,1),'Left':(3,16,-1),'Right':(3,16,1)}[name]
        start=run.log.stat().st_size;pad.event(kind,code,value)
        deadline=time.monotonic()+8
        while 'SHELL_INPUT' not in run.log.read_text()[start:]:
            if time.monotonic()>deadline:raise RuntimeError('Controller input missing')
            time.sleep(.01)
        pad.event(kind,code,0);time.sleep(.25)
    else:fixture.tap('Escape' if name=='Pause' else name)
def shot(name):
    import subprocess
    time.sleep(.25);subprocess.run(['import','-window','root',str(OUT/(name+'.png'))],check=True,timeout=15)
def focus_state():
    text=run.log.read_text();commands=text.rsplit('SHELL_CHAMP_ACTIONS ',1)[1].splitlines()[0].split('|')
    current=re.findall(r'SHELL_STATE (\w+)',text)[-1]
    focus=int(re.findall(r'SHELL_FOCUS '+current+r' (\d+)',text)[-1])
    return current,commands,focus

def choose(command):
    """Career/trophy screens: step Right through the commands (wrapping) to the wanted one and confirm."""
    _,commands,focus=focus_state();target=commands.index(command)+1
    for _ in range((target-focus)%len(commands)):press('Right')
    press('Return')

try:
    if MODE=='gamepad':
        from virtual_gamepad import Gamepad
        pad=Gamepad()
    run=fixture.Run('champ-ui-'+MODE+'-'+SIZE,'championship-probe-ui-'+str(os.getpid()),('--config=racing.menu_window='+SIZE,))
    fixture.run=run
    run.wait('SHELL_STATE INTRO');press('Escape');run.wait('SHELL_STATE TITLE');press('Return');run.wait('SHELL_STATE MAIN_MENU');shot('main')
    fixture.main_focus(run,'championship',press);press('Return');run.wait('SHELL_HUB');shot('hub')
    _,commands,focus=focus_state()
    assert 'champ_world:metal' not in commands,'Single installed world added an unnecessary screen'
    assert commands[0]=='champ_driver_select' and commands[focus-1]=='champ_start','Hub must open on Start with driver and difficulty already chosen'
    # Driver: A on the driver card opens the 12-card select; moving the focus switches the 3D driver at once; A returns to the hub.
    press('Up');press('Up');_,commands,focus=focus_state();assert commands[focus-1]=='champ_driver_select'
    press('Return');run.wait('champ_driver:mika_blaze');shot('drivers')
    press('Right');run.wait('SHOW_DRIVER daniel_stormforge');shot('driver-daniel')
    press('Return');run.wait('SHELL_HUB');shot('hub-daniel')
    # Difficulty is one control: Left/Right cycles through all five tiers without leaving the hub or starting a race.
    press('Up');seen=set()
    for _ in range(5):
        press('Right');time.sleep(.2)
        seen.update(re.findall(r'SHELL_CHAMP_TIER (\w+)',run.log.read_text()))
        assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text(),'Difficulty selection started a race'
    assert len(seen)==5,('Not every tier was reached',seen)
    shot('difficulty')
    # Start is one action. Keyboard clicks the real primary button at any aspect ratio; the pad confirms it.
    if MODE=='keyboard':
        w,h=map(int,SIZE.split('x'));scale=min(w/1280,h/720)
        px,py=int(w/2+(340-640)*scale),int(h/2+(360-296)*scale)
        fixture.xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
        fixture.xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
        fixture.xt.XTestFakeMotionEvent(fixture.display,-1,px,py,0);fixture.xt.XTestFakeButtonEvent(fixture.display,1,1,0);fixture.x.XFlush(fixture.display)
        time.sleep(.1);fixture.xt.XTestFakeButtonEvent(fixture.display,1,0,0);fixture.x.XFlush(fixture.display)
    else:press('Down');press('Return')
    run.wait('SHELL_STATE RACE\n');run.wait('SHELL_RACE_PHASE racing');time.sleep(.5);press('Pause');run.wait('SHELL_STATE PAUSE')
    pause_focus(run,'track_select',press);press('Return');run.wait('SHELL_CONFIRM track_select');press('Right');press('Return');run.wait('SHELL_VIEW TRACK_SELECT track');time.sleep(.6)
    press('Return');run.wait('SHELL_STATE DIFFICULTY');time.sleep(.6);press('Return')      # sleeps: a Confirm <0.4 s after the previous one on a fresh screen is a double tap (package 02)
    run.wait('SHELL_RACE_CONTEXT mode=solo championship=false');run.wait('SHELL_STATE RACE\n');run.wait('SHELL_RACE_PHASE racing');time.sleep(.5)
    press('Pause');run.wait('SHELL_STATE PAUSE')
    pause_focus(run,'main_menu',press);press('Return');run.wait('SHELL_CONFIRM main_menu');press('Right');press('Return');run.wait('SHELL_STATE MAIN_MENU');shot('continue-main')
    # Active run adds a visible second menu button. Resume must bypass setup/difficulty.
    fixture.main_focus(run,'champ_resume:metal',press);press('Return');run.wait('SHELL_STATE RACE_LOADING');run.wait('SHELL_STATE RACE\n');run.wait('SHELL_RACE_PHASE racing');time.sleep(.5)
    press('Pause');run.wait('SHELL_STATE PAUSE');pause_focus(run,'main_menu',press);press('Return');run.wait('SHELL_CONFIRM main_menu');press('Right');press('Return');run.wait('SHELL_STATE MAIN_MENU')
    # Quick / Continue / World Championship / Career on an active profile.
    fixture.main_focus(run,'career',press)
    press('Return');run.wait('SHELL_STATE CAREER');run.wait('SHELL_CHAMP_ACTIONS');shot('career')
    _,commands,focus=focus_state()
    assert commands[focus-1]=='career_world:metal','Career should focus its world record for immediate entry'
    press('Up');_,commands,focus=focus_state();assert commands[focus-1]=='career_filter:all'
    press('Down');_,commands,focus=focus_state();assert commands[focus-1]=='career_world:metal'
    choose('career_world:metal');shot('records')
    choose('career_filter:legendary_set');shot('legendary')
    press('Escape');run.wait('SHELL_CHAMP_ACTIONS');press('Escape');run.wait('SHELL_STATE MAIN_MENU')
    # New attempt asks before replacing the current world run. Back keeps it.
    fixture.main_focus(run,'championship',press);press('Return');run.wait('SHELL_HUB');shot('hub-active')
    _,commands,focus=focus_state();assert commands[:2]==['champ_resume:metal','champ_table'] or commands[0]=='champ_resume:metal','Active series: Continue first'
    assert 'champ_driver_select' not in commands,'A running series locks the driver'
    press('Down');press('Return');run.wait('SHELL_STATE CHAMPIONSHIP_STANDINGS');shot('standings');press('Escape');run.wait('SHELL_HUB')
    # Replacing a running series asks first; Back keeps it.
    press('Down');press('Right');press('Return');run.wait('champ_cancel|champ_restart');shot('restart-confirm');press('Escape');run.wait('SHELL_HUB')
    print('CHAMPIONSHIP UI PASS',MODE,SIZE,'hub, driver select, five difficulties, one-press start, independent Quick Race, resume, standings, career/trophies/filter/back and restart cancellation')
finally:
    if pad:pad.close()
    if run:run.close()
