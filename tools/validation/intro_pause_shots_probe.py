#!/usr/bin/env python3
"""Screenshots of the race opening, the start countdown and Pause on the real engine (UI sprint 2, package 11).

Usage: xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/validation/intro_pause_shots_probe.py <engine> <WxH> <keyboard|pad>
Writes build/evidence/intro-pause/<RIFF_LABEL>/<size>-<device>/shots/*.png. The route, the input and the log markers are the matrix probe's
(intro_pause_probe.py); frames come straight from the X display (ffmpeg x11grab), the engine runs nothing but the ordinary shell.
"""
import json,os,re,sys,time
import intro_pause_probe as ip
from hud_shots_probe import clean,capture_fast
shots=ip.OUT/'shots';shots.mkdir(exist_ok=True)
def shot(name):
    started=time.monotonic();capture_fast(shots,name,ip.SIZE)
    print('SHOT',name,round(time.monotonic()-started,2),flush=True)
def after(pattern,since,limit=30,delay=0.0):
    t=ip.wait(pattern,since,limit)
    assert t,'marker missing: '+pattern
    if delay:time.sleep(delay)
    return t
try:
    ip.wait_display();ip.start_run();ip.route();s=ip.mark()
    time.sleep(.5);shot('intro-fly')
    after(r'RACE_INTRO phase=grid',s,20,.4);shot('intro-grid')
    after(r'RACE_INTRO phase=rev',s,20,.5);shot('intro-rev')
    after(r'HUD_DIGIT 3',s,20);shot('countdown-3')
    after(r'HUD_DIGIT 2',s,6);shot('countdown-2')
    after(r'HUD_DIGIT 1',s,6);shot('countdown-1')
    after(r'HUD_GO',s,6);shot('go')
    time.sleep(1.2);p=ip.mark();ip.tap('start' if ip.pad else 'back');after(r'SHELL_STATE PAUSE\s',p,5,1.2);shot('pause')
    ip.pause_focus(ip.run,'retry',lambda name:ip.tap(name.lower()));ip.tap('confirm');after(r'SHELL_CONFIRM retry',p,5,1.0);shot('pause-confirm')
    ip.tap('back');after(r'SHELL_CONFIRM none',p,5);ip.tap('back' if not ip.pad else 'start');after(r'SHELL_STATE RACE\s',p,6)
    # pause inside the countdown: a fresh opening through Pause -> RETRY -> YES, skipped at once
    s=ip.fresh();ip.tap('confirm');after(r'RACE_INTRO phase=countdown',s,6,.6)
    p=ip.mark();ip.tap('start' if ip.pad else 'back')
    opened=ip.wait(r'SHELL_STATE PAUSE\s',p,2)
    if opened:time.sleep(1.1);shot('pause-in-countdown')
    else:print('NOTE pause key did nothing in the countdown',flush=True);shot('countdown-no-pause')
    (ip.OUT/'shots.json').write_text(json.dumps({'pause_in_countdown':bool(opened)})+'\n')
    body=ip.run.log.read_text();print('ENGINE ERRORS',body.count('ERROR:SCRIPT:'),body.count('ERROR:RESOURCE:'),flush=True)
finally:
    if ip.run:
        ip.run.close();clean(ip.run)
    if ip.pad:ip.pad.close()
