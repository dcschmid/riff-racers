#!/usr/bin/env python3
"""Native setup regression: engine path, WxH, keyboard|gamepad|layout, under Xvfb.

Checks the complete menu/setup/race journey, held confirmation, all five commits,
assist persistence, controller/keyboard adjustment and pointer preview navigation.
Layout mode captures the four screens without loading a race. Profiles are isolated.
"""
import ctypes, os, re, socket, sys, time
from pathlib import Path
import menu_probe as fixture
from select_shots_probe import capture, press

SIZE = sys.argv[2] if len(sys.argv) > 2 else '1280x720'
MODE = sys.argv[3] if len(sys.argv) > 3 else 'keyboard'
OUT = fixture.ROOT / 'build/evidence/pre-race' / SIZE / MODE
OUT.mkdir(parents=True, exist_ok=True)
PROFILE = 'pre-race-%s-%s-%d' % (SIZE, MODE, os.getpid())
TIERS = ['warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set']
pad = None
runs = []

def wait(marker):
    run.wait(marker); time.sleep(.15)

def shot(name):
    time.sleep(1.1); capture(OUT, name)

def emit(name, down):
    if pad:
        kind, code, value = {'Return': (1,304,1), 'Escape': (1,305,1),
            'Up': (3,17,-1), 'Down': (3,17,1), 'Left': (3,16,-1), 'Right': (3,16,1),
            'w': (3,1,-32767), 's': (3,1,32767), 'a': (3,0,-32767), 'd': (3,0,32767)}[name]
        pad.event(kind, code, value if down else 0)
    else:
        fixture.key(name, down)

def edge(prefix, start):
    deadline = time.monotonic()+30
    while prefix not in run.log.read_text()[start:]:
        if run.process.poll() is not None or time.monotonic() > deadline:
            raise RuntimeError('Missing input edge: '+prefix)
        time.sleep(.01)

def key(name):
    if not pad:
        press(run, name); return
    start = run.log.stat().st_size; emit(name, True)
    try: edge('SHELL_INPUT', start)
    finally: emit(name, False)
    edge('SHELL_RELEASE', start); time.sleep(.22)

def boot(reload=False):
    with socket.socket() as port:
        port.bind(('127.0.0.1',0)); profiler = port.getsockname()[1]
    args = ['--config=racing.menu_window='+SIZE, '--config=profiler.remotery_port='+str(profiler),
            '--config=racing.scoring_debug=1']
    if reload: args += ['--config=racing.boot_mode=track_select']
    else: args += ['--config=racing.menu_campaign=iron_chorus:1']
    value = fixture.Run('pre-race-%s-%s-%s' % (SIZE,MODE,'reload' if reload else 'journey'), PROFILE, args)
    runs.append(value); fixture.run = value
    return value

def pointer(x, y):
    width, height = (int(v) for v in SIZE.split('x'))
    scale = min(width/1280, height/720)
    px, py = int(width/2+(x-640)*scale), int(height/2+(360-y)*scale)
    fixture.xt.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    fixture.xt.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    fixture.xt.XTestFakeMotionEvent(fixture.display,-1,px,py,0)
    start = run.log.stat().st_size
    fixture.xt.XTestFakeButtonEvent(fixture.display,1,1,0); fixture.x.XFlush(fixture.display)
    try: edge('SHELL_INPUT',start)
    finally:
        fixture.xt.XTestFakeButtonEvent(fixture.display,1,0,0); fixture.x.XFlush(fixture.display)
    edge('SHELL_RELEASE',start); time.sleep(.25)

try:
    if MODE == 'gamepad':
        from virtual_gamepad import Gamepad
        pad = Gamepad()
    run = boot(); wait('SHELL_STATE INTRO'); key('Escape'); wait('SHELL_STATE TITLE')
    key('Return'); wait('SHELL_STATE MAIN_MENU'); key('Return'); wait('SHELL_STATE TRACK_SELECT')
    assert 'SHELL_SCENE showcase' in run.log.read_text(), 'menu scene did not load'
    wait('SHELL_VIEW TRACK_SELECT track');shot('01-track')
    # A held Confirm opens setup exactly once; it cannot also start the race.
    start=run.log.stat().st_size;emit('Return',True)
    try:
        edge('SHELL_INPUT',start);wait('SHELL_STATE DIFFICULTY');time.sleep(.65)
        assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text()[start:],'held confirm also started a race'
    finally:emit('Return',False)
    edge('SHELL_RELEASE',start);time.sleep(.22)
    key('a');wait('SHELL_DIFFICULTY opening_act')
    key('Left');wait('SHELL_DIFFICULTY warm_up')
    for tier in TIERS[1:]:
        key('d');wait('SHELL_DIFFICULTY '+tier)
    if MODE=='keyboard':
        pointer(640,484);wait('SHELL_DIFFICULTY headliner')
        start=run.log.stat().st_size;pointer(640,550)
        assert 'SHELL_STATE RACE_LOADING' not in run.log.read_text()[start:],'blank pointer click launched the race'
        pointer(1116,484);wait('SHELL_DIFFICULTY legendary_set')
    shot('03-difficulty');key('Down');wait('SHELL_FOCUS DIFFICULTY 6')
    key('Left');wait('SHELL_FOCUS DIFFICULTY 7')
    key('Return'); wait('SHELL_STATE ASSISTS'); shot('04-assists-on')
    key('Return'); wait('SHELL_ASSIST auto_recovery=false'); shot('04-assists-off')
    if MODE == 'keyboard':
        pointer(698,376); wait('SHELL_ASSIST auto_recovery=true')
        pointer(698,376); wait('SHELL_ASSIST auto_recovery=false')
    key('s'); key('d'); wait('SHELL_ASSIST track_guidance=false')
    key('a'); wait('SHELL_ASSIST track_guidance=true')
    key('Down'); wait('SHELL_FOCUS ASSISTS 3')
    start = run.log.stat().st_size; key('a'); key('d')
    assert 'SHELL_STATE ' not in run.log.read_text()[start:], 'adjustment activated Back'
    key('Escape'); wait('SHELL_STATE DIFFICULTY'); wait('SHELL_FOCUS DIFFICULTY 7'); wait('SHELL_VIEW DIFFICULTY'); shot('03-after-assists')
    if MODE != 'layout':
        key('Escape');wait('SHELL_VIEW TRACK_SELECT track')
        key('Escape');wait('SHELL_STATE MAIN_MENU')
        key('Return');wait('SHELL_VIEW TRACK_SELECT track')
        # World selection remains an explicit optional action.
        key('Down');key('Return');wait('SHELL_VIEW TRACK_SELECT world')
        key('Return');wait('SHELL_VIEW TRACK_SELECT track')
        key('Return');wait('SHELL_STATE DIFFICULTY');time.sleep(.6)      # a Confirm <0.4 s after the previous one on a fresh screen is a double tap (UI sprint 2, package 02)
        key('Return');wait('RIFF_GRID selected=12 requested=12 difficulty=legendary_set')
        wait('SHELL_RACE_PHASE racing')
    run.close()
    run = boot(True)
    wait('difficulty=legendary_set version=5')
    wait('SHELL_ASSISTS auto_recovery=false track_guidance=true')
    wait('SHELL_STATE TRACK_SELECT'); key('Return'); wait('SHELL_VIEW TRACK_SELECT track')
    key('Return'); wait('SHELL_STATE DIFFICULTY')
    wait('SHELL_FOCUS DIFFICULTY 5'); wait('SHELL_VIEW DIFFICULTY')
    for value in runs:
        text = value.log.read_text()
        assert not re.search(r'ERROR:(SCRIPT|RESOURCE):',text), 'engine error'
        nodes = [int(v) for v in re.findall(r'SHELL_NODES (?:TRACK_SELECT|DIFFICULTY|ASSISTS) (\d+)',text)]
        assert nodes and max(nodes)<=1000, 'setup node budget: '+str(nodes)
    print('PRE-RACE PASS',SIZE,MODE,': all tiers, held confirm, adjustments, return flow and persistence')
finally:
    if pad: pad.close()
    for value in runs:
        if value.process.poll() is None: value.close()
        for line in value.log.read_text().splitlines():
            if 'SHELL_SAVE_PATH ' in line:
                save = Path(line.split('SHELL_SAVE_PATH ',1)[1])
                save.unlink(missing_ok=True); Path(str(save)+'.backup').unlink(missing_ok=True)
