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
    current,commands,focus=focus_state();target=commands.index(command)+1
    if current=='CHAMPIONSHIP_SETUP' and 'champ_start' in commands:
        def group(index):
            value=commands[index-1]
            return 'driver' if value.startswith('champ_driver:') else 'tier' if value.startswith('champ_difficulty:') else 'actions'
        wanted=group(target)
        for _ in range(4):
            if group(focus)==wanted:break
            press('Page_Down');_,commands,focus=focus_state()
        assert group(focus)==wanted,'Section shortcut did not reach '+wanted
        if wanted=='driver':
            while (focus-1)//4<(target-1)//4:press('Down');_,_,focus=focus_state()
            while (focus-1)//4>(target-1)//4:press('Up');_,_,focus=focus_state()
            while (focus-1)%4!=(target-1)%4:press('Right');_,_,focus=focus_state()
        elif wanted=='tier':
            for _ in range((target-focus)%5):press('Right')
        else:
            actions=len(commands)-17
            for _ in range((target-focus)%actions):press('Right')
    else:
        for _ in range((target-focus)%len(commands)):press('Right')
    press('Return')

try:
    if MODE=='gamepad':
        from virtual_gamepad import Gamepad
        pad=Gamepad()
    run=fixture.Run('champ-ui-'+MODE+'-'+SIZE,'championship-probe-ui-'+str(os.getpid()),('--config=racing.menu_window='+SIZE,))
    fixture.run=run
    run.wait('SHELL_STATE INTRO');press('Escape');run.wait('SHELL_STATE TITLE');press('Return');run.wait('SHELL_STATE MAIN_MENU');shot('main')
    fixture.main_focus(run,'championship',press);press('Return');run.wait('SHELL_CHAMP_ACTIONS');shot('worlds')
    assert 'champ_world:metal' not in focus_state()[1], 'Single installed world added an unnecessary screen'
    run.wait('champ_driver:mika_blaze');shot('drivers')
    choose('champ_driver:kira_pulse');run.wait('champ_difficulty:warm_up');shot('difficulty')
    for tier in ('warm_up','opening_act','headliner','encore','legendary_set'):
        choose('champ_difficulty:'+tier)
        assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text(),'Difficulty selection started a race'
    # Start is always visible. Keyboard/pad reaches it directly; mouse clicks its real box at any aspect ratio.
    if MODE=='keyboard':
        w,h=map(int,SIZE.split('x'));scale=min(w/1280,h/720)
        px,py=int(w/2+(230-640)*scale),int(h/2+(360-89)*scale)
        fixture.xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
        fixture.xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
        fixture.xt.XTestFakeMotionEvent(fixture.display,-1,px,py,0);fixture.xt.XTestFakeButtonEvent(fixture.display,1,1,0);fixture.x.XFlush(fixture.display)
        time.sleep(.1);fixture.xt.XTestFakeButtonEvent(fixture.display,1,0,0);fixture.x.XFlush(fixture.display)
    else:choose('champ_start')
    run.wait('SHELL_STATE RACE\n');time.sleep(2);press('Pause');run.wait('SHELL_STATE PAUSE')
    pause_focus(run,'track_select',press);press('Return');run.wait('SHELL_CONFIRM track_select');press('Right');press('Return');run.wait('SHELL_VIEW TRACK_SELECT track')
    press('Return');run.wait('SHELL_STATE DIFFICULTY');press('Return')
    run.wait('SHELL_RACE_CONTEXT mode=solo championship=false');run.wait('SHELL_STATE RACE\n');time.sleep(2)
    press('Pause');run.wait('SHELL_STATE PAUSE')
    pause_focus(run,'main_menu',press);press('Return');run.wait('SHELL_CONFIRM main_menu');press('Right');press('Return');run.wait('SHELL_STATE MAIN_MENU');shot('continue-main')
    # Active run adds a visible second menu button. Resume must bypass setup/difficulty.
    fixture.main_focus(run,'champ_resume:metal',press);press('Return');run.wait('SHELL_STATE RACE_LOADING');run.wait('SHELL_STATE RACE\n');time.sleep(2)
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
    fixture.main_focus(run,'championship',press);press('Return');run.wait('SHELL_CHAMP_ACTIONS');choose('champ_driver:tex_rivers');choose('champ_start')
    run.wait('champ_cancel|champ_restart');shot('restart-confirm');press('Escape');run.wait('champ_difficulty:warm_up')
    print('CHAMPIONSHIP UI PASS',MODE,SIZE,'world/driver/five difficulties, visible start, independent Quick Race, resume, career/trophies/filter/back and restart cancellation')
finally:
    if pad:pad.close()
    if run:run.close()
