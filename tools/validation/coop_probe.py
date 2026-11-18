#!/usr/bin/env python3
"""Native local co-op journey: real Linux input, Bullet world, cameras, UI and save.
Finishes are opt-in checkpoint fixtures, not claims of human-driven timed laps.
"""
import ctypes,os,re,time
from pathlib import Path
import menu_probe as fixture
from virtual_gamepad import Gamepad
run=None
pads=[]
profiles=[]
def button(pad,code=304,binding='pad_confirm'):
    start=run.log.stat().st_size
    pad.event(1,code,1)
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        if any('SHELL_INPUT' in line and '['+binding+']' in line for line in run.log.read_text()[start:].splitlines()):break
        time.sleep(.02)
    else:raise RuntimeError('No controller acknowledgement '+binding)
    pad.event(1,code,0)
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        if any('SHELL_RELEASE' in line and '['+binding+']' in line for line in run.log.read_text()[start:].splitlines()):break
        time.sleep(.02)
    else:raise RuntimeError('No controller release acknowledgement '+binding)
    time.sleep(.25)
def tap(name):fixture.run=run;fixture.tap(name)
def pause_row(pad,target):
    # Slow software-rendered frames can repeat a held D-pad before its release.
    # Confirm only after checking the engine's actual focus, including overshoot.
    for _ in range(12):
        focus=int(re.findall(r'SHELL_FOCUS PAUSE (\d+)',run.log.read_text())[-1])
        if focus==target:return
        value=1 if focus<target else -1
        binding='menu_down' if value==1 else 'menu_up'
        start=run.log.stat().st_size;pad.event(3,17,value)
        deadline=time.monotonic()+8
        try:
            while time.monotonic()<deadline:
                if '['+binding+']' in run.log.read_text()[start:]:break
                time.sleep(.02)
            else:raise RuntimeError('No D-pad acknowledgement '+binding)
        finally:pad.event(3,17,0)
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            if any('SHELL_RELEASE' in line and '['+binding+']' in line for line in run.log.read_text()[start:].splitlines()):break
            time.sleep(.02)
        else:raise RuntimeError('No D-pad release acknowledgement '+binding)
        time.sleep(.3)
    raise RuntimeError('Owner pause row was not reached: '+str(target))
def key(name):
    binding={'F7':'probe_resize','F8':'probe_finish','F9':'probe_first_finish'}[name]
    # Resize can clear Xvfb keyboard focus before the key-up reaches GLFW.
    # Preserve this isolated display's focused game window through that change.
    focused=ctypes.c_ulong();revert=ctypes.c_int()
    fixture.x.XGetInputFocus.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong),ctypes.POINTER(ctypes.c_int)]
    fixture.x.XGetInputFocus(fixture.display,ctypes.byref(focused),ctypes.byref(revert))
    start=run.log.stat().st_size;fixture.key(name,1);deadline=time.monotonic()+8
    try:
        while time.monotonic()<deadline:
            if any('SHELL_INPUT' in line and '['+binding+']' in line for line in run.log.read_text()[start:].splitlines()):break
            time.sleep(.02)
        else:raise RuntimeError('No fixture key acknowledgement '+name)
    finally:
        if name=='F7' and focused.value>1:
            fixture.x.XSetInputFocus.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
            fixture.x.XSetInputFocus(fixture.display,focused.value,1,0);fixture.x.XFlush(fixture.display)
        fixture.key(name,0)
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        if any('SHELL_RELEASE' in line and '['+binding+']' in line for line in run.log.read_text()[start:].splitlines()):break
        time.sleep(.02)
    else:raise RuntimeError('No fixture key release acknowledgement '+name)
    time.sleep(.3)
def trace(ready=None):
    start=run.log.stat().st_size;deadline=time.monotonic()+20
    latest=None
    while time.monotonic()<deadline:
        text=run.log.read_text()
        assert 'ERROR:SCRIPT:' not in text,text[-2200:]
        lines=[line for line in text[start:].splitlines() if 'COOP_TRACE' in line]
        if lines:
            latest=dict(re.findall(r'(\w+)=([^ ]+)',lines[-1]))
            if ready is None or ready(latest):return latest
        time.sleep(.05)
    raise RuntimeError('No matching fresh telemetry: '+str(latest))
def boot(label,profile,extra=()):
    global run
    run=fixture.Run(label,profile,('--config=racing.coop_probe=1','--config=racing.input_debug=1',*extra));fixture.run=run
    run.wait('SHELL_STATE INTRO' if not extra else 'SHELL_PROFILE fans=')
    if 'SHELL_STATE INTRO' in run.log.read_text():tap('Return');run.wait('SHELL_STATE TITLE')
    else:run.wait('SHELL_STATE TITLE')
    tap('Return');run.wait('SHELL_STATE MAIN_MENU')
def lobby():
    fixture.main_focus(run,'coop_lobby',tap);tap('Return');run.wait('SHELL_STATE COOP_LOBBY')
def select(tour=False):
    run.wait('SHELL_STATE COOP_SELECT');time.sleep(.6)      # package 02: a Confirm <0.4 s after the CONTINUE that opened this screen is a double tap
    if tour:tap('Down')
    tap('Return')
    if not tour:
        run.wait('SHELL_STATE TRACK_SELECT');time.sleep(.6);tap('Return');tap('Return')      # package 02: a Confirm <0.4 s after the previous one on a fresh screen is a double tap
    run.wait('SHELL_STATE DIFFICULTY')
    tap('Down')
    tap('Return');run.wait('SHELL_STATE RACE_INTRO');tap('Return');run.wait('SHELL_STATE RACE');run.wait('SHELL_RACE_PHASE racing',30)
def finish():
    key('F8');run.wait('COOP_FIXTURE_ALL_FINISHED');run.wait('SHELL_RESULTS_FINAL',30)
    # After the finish the Riff Rewind offer comes before the results: Esc is its SKIP (same as menu_finish_probe.py).
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        text=run.log.read_text();cut=text.rfind('COOP_FIXTURE_ALL_FINISHED')
        if text.find('SHELL_RESULT_PAGE standings',cut)>=0:break
        if text.find('SHELL_STATE REWIND_OFFER',cut)>=0:time.sleep(.6);tap('Escape');break
        time.sleep(.1)
    run.wait('SHELL_RESULT_PAGE standings')
    fixture.shot('coop-standings')
    fixture.continue_result('performance');fixture.shot('coop-performance')
    fixture.continue_result('rewards');time.sleep(2);fixture.shot('coop-rewards')
    fixture.continue_result('actions')
def close():
    if run and run.process.poll() is None:run.close()
try:
    profile='coop-keyboard-'+str(os.getpid());profiles.append(profile)
    boot('coop-keyboard',profile);lobby();tap('Return');tap('Return')
    pad=Gamepad();pads.append(pad);time.sleep(1);button(pad)
    fixture.shot('coop-lobby')
    pad.close();run.wait('SHELL_DISCONNECTED COOP_LOBBY')
    pad=Gamepad();pads.append(pad);time.sleep(1);button(pad);tap('Return')
    select(tour=True)
    first=trace();assert first['mode']=='coop' and first['p1']=='keyboard'
    # The first sampled input frame can precede acceleration; wait for actual movement, not wall time.
    fixture.key('w',1)
    try:a=trace(lambda t:float(t['speed1'])>2)
    finally:fixture.key('w',0)
    assert float(a['throttle1'])==1 and float(a['throttle2'])==0 and float(a['speed1'])>2,a
    pad.event(3,5,0)
    try:a=trace(lambda t:float(t['speed2'])>2)
    finally:pad.event(3,5,-32768)
    assert float(a['throttle1'])==0 and .2<float(a['throttle2'])<.8 and float(a['speed2'])>2,a
    pad.event(3,0,16384);a=trace();pad.event(3,0,0)
    assert -.8<float(a['steer2'])<-.2 and float(a['steer1'])==0,a
    pad.event(3,0,1000);a=trace();pad.event(3,0,0);assert float(a['steer2'])==0,'native deadzone failed'
    fixture.shot('coop-split-hud')
    button(pad,315,'pad_start');run.wait('SHELL_STATE PAUSE')
    before=trace();tap('Down');after=trace()
    assert before['time']==after['time'],'Global race timer continued paused'
    assert 'SHELL_FOCUS PAUSE 2' not in run.log.read_text(),'Other player navigated owned pause menu'
    # The owner opens Settings from Pause (D-pad down x4, A); the non-owner keyboard cannot move inside it either.
    pause_row(pad,2)
    button(pad);run.wait('SHELL_PAUSE SETTINGS paused=true return=PAUSE')
    tap('Down');time.sleep(.3)
    assert 'SHELL_FOCUS SETTINGS 2' not in run.log.read_text(),'Other player navigated the owned settings screen'
    button(pad,305,'pad_back');run.wait('SHELL_PAUSE PAUSE paused=true')
    button(pad,315,'pad_start');run.wait('SHELL_STATE RACE')
    old=trace();pad.close();run.wait('SHELL_STATE RECONNECT');before=trace();after=trace()
    assert before['time']==after['time'] and before['p1']==old['p1'],'disconnect changed progress or other ownership'
    fixture.shot('coop-reconnect')
    tap('Escape');run.wait('SHELL_RECONNECT_DIALOG true');fixture.shot('coop-reconnect-keep-default')
    held=trace();tap('Return');run.wait('SHELL_RECONNECT_DIALOG false');kept=trace()
    assert kept['time']==held['time'] and kept['p1']==old['p1'], 'Default reconnect exit confirmation did not keep the race'
    tap('Escape');run.wait('SHELL_RECONNECT_DIALOG true');tap('Right');tap('Escape');run.wait('SHELL_RECONNECT_DIALOG false')
    pad=Gamepad();pads.append(pad);time.sleep(1);button(pad);button(pad);run.wait('SHELL_STATE RACE')
    resumed=trace();assert resumed['p1']==old['p1'] and float(resumed['time'])>float(after['time'])
    key('F7');run.wait('viewport=0,325,980,325');fixture.shot('coop-resized')
    key('F7');run.wait('viewport=0,360,1280,360')
    key('F9');run.wait('COOP_FIXTURE_FIRST_FINISHED');time.sleep(21)
    assert 'SHELL_RESULTS_FINAL' not in run.log.read_text(),'First finisher forced co-op completion'
    finish();fixture.shot('coop-tour-actions');tap('Down');tap('Return');run.wait('SHELL_STATE MAIN_MENU');close()
    # Restart keeps progression and leg boundary; physical assignments must be rejoined.
    boot('coop-resume',profile,('--config=display.fullscreen=1',));lobby()
    tap('Return');tap('Return');button(pad);button(pad);tap('Return');run.wait('SHELL_STATE COOP_SELECT')
    tap('Down');tap('Down');tap('Return');run.wait('SHELL_STATE RACE_INTRO');tap('Return');run.wait('SHELL_RACE_PHASE racing',30)
    for leg in range(2,6):
        finish();fixture.shot('coop-tour-'+str(leg))
        if leg<5:
            tap('Return');run.wait('SHELL_STATE RACE_INTRO');tap('Return');run.wait('SHELL_RACE_PHASE racing',30)
    tap('Return');run.wait('SHELL_STATE MAIN_MENU');close();pad.close()
    # Two controllers connected before startup; join in reverse physical order.
    a=Gamepad();b=Gamepad();pads.extend([a,b])
    profile2='coop-pads-'+str(os.getpid());profiles.append(profile2)
    boot('coop-two-pads',profile2);lobby();button(b);button(b);button(a);button(a);button(b)
    select()
    baseline=trace();assert baseline['p1']!=baseline['p2'] and baseline['p1']!='keyboard'
    b.event(3,5,0);a.event(3,0,-16384);t=trace();b.event(3,5,-32768);a.event(3,0,0)
    assert .2<float(t['throttle1'])<.8 and float(t['throttle2'])==0 and .2<float(t['steer2'])<.8,t
    button(a,315,'pad_start');run.wait('SHELL_STATE PAUSE');button(a,315,'pad_start');run.wait('SHELL_STATE RACE')
    finish();tap('Down');tap('Down');tap('Return');run.wait('SHELL_STATE MAIN_MENU');time.sleep(.6)      # package 02: a Confirm <0.4 s after the one that entered the menu is a double tap
    # Solo after co-op uses one assigned controller and the direct Track entry. The menu focuses CO-OP again (the row left from), so QUICK RACE is focused first.
    fixture.main_focus(run,'play',tap)
    button(b);run.wait('SHELL_STATE TRACK_SELECT');time.sleep(.6);button(b);run.wait('SHELL_STATE DIFFICULTY')
    tap('Down')
    solo_start=run.log.stat().st_size
    button(b);run.wait('SHELL_STATE RACE_INTRO');button(b);run.wait('SHELL_RACE_PHASE racing',30)
    t=trace();assert t['mode']=='solo' and t['p2']=='nil',t
    b.event(3,5,0)
    try:t=trace(lambda t:float(t['speed1'])>2)
    finally:b.event(3,5,-32768)
    assert float(t['throttle1'])>.2 and float(t['speed1'])>2,t
    solo_render=run.log.read_text()[solo_start:]
    assert 'RIFF_RENDER mode=SOLO camera=1' in solo_render and 'camera=2' not in solo_render,'Solo rendered two views'
    # Leaving a live race after a lost input requires a deliberate YES, including in Solo.
    b.close();run.wait('SHELL_STATE RECONNECT');tap('Escape');run.wait('SHELL_RECONNECT_DIALOG true')
    fixture.shot('reconnect-deliberate-exit');tap('Right');tap('Return');run.wait('SHELL_STATE MAIN_MENU')
    print('CO-OP NATIVE PASS: keyboard+pad, two pads, reverse joins, analog/deadzone, hot-plug, pause ownership, reconnect, resize, fullscreen startup, five-track tour, restart/progression, results and Solo controller regression')
finally:
    close()
    for pad in pads:pad.close()
    for profile in profiles:
        # Only isolated fixture save paths created by this probe.
        for log in fixture.OUT.glob('coop-*.log'):
            for line in log.read_text().splitlines():
                if 'SHELL_SAVE_PATH ' in line:
                    p=Path(line.split('SHELL_SAVE_PATH ',1)[1])
                    if p.name==profile:p.unlink(missing_ok=True);Path(str(p)+'.backup').unlink(missing_ok=True)
