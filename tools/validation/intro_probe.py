#!/usr/bin/env python3
"""Native race-intro journey using ordinary shell input and an isolated profile under Xvfb.
Usage: xvfb-run -a -s '-screen 0 1280x800x24' python3 tools/validation/intro_probe.py <engine> [full|fly|grid|rev]
"""
import os,sys,time,json,re,shlex,subprocess,signal
from pathlib import Path
from menu_probe import Run,key,ROOT
from hud_shots_probe import press,capture,clean,to_race
mode=sys.argv[2] if len(sys.argv)>2 else 'full'
track=os.environ.get('RIFF_TRACK','iron_chorus')
case=os.environ.get('RIFF_INTRO_CASE',mode)
out=ROOT/'build/evidence/race-intro'/track/case;out.mkdir(parents=True,exist_ok=True)
pad=__import__('virtual_gamepad').Gamepad() if mode=='pad' else None
run=Run('race-intro-'+track+'-'+mode+'-'+str(os.getpid()),'race-intro-%s-%d'%(mode,os.getpid()),
    ('--config=racing.menu_window=1280x800','--config=racing.boot_mode=track_select','--config=racing.intro_probe=1','--config=racing.unlock_all=1',*shlex.split(os.environ.get('RIFF_INTRO_EXTRA',''))))
recorder=None
try:
    run.wait('SHELL_STATE TRACK_SELECT')
    press(run,'Return');run.wait('SHELL_VIEW TRACK_SELECT track')
    tracks=['iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run']
    for _ in range(tracks.index(track)):press(run,'Right')
    press(run,'Return');run.wait('SHELL_STATE DIFFICULTY');press(run,'Down');press(run,'Return');run.wait('SHELL_STATE RACE_LOADING')
    run.wait('RACE_INTRO phase=fly');run.wait('SHELL_STATE RACE_INTRO')
    if os.environ.get('RIFF_INTRO_VIDEO')=='1':
        recorder=subprocess.Popen(['ffmpeg','-nostdin','-y','-loglevel','error','-f','x11grab','-video_size','1280x800','-framerate','30',
            '-i',os.environ['DISPLAY'],'-c:v','mpeg4','-q:v','3','-pix_fmt','yuv420p',str(out/'intro.mp4')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    started=time.monotonic();time.sleep(.5);capture(out,'fly')
    if mode in ('fly','pad'):
        if pad:
            pad.event(1,304,1);time.sleep(.3);pad.event(1,304,0)
        else:
            for _ in range(4):press(run,'Return')
    else:
        run.wait('RACE_INTRO phase=grid');time.sleep(.3);capture(out,'grid')
        if mode=='grid':press(run,'Return')
        else:
            run.wait('RACE_INTRO phase=rev');time.sleep(.5);capture(out,'rev')
            if mode=='rev':press(run,'Return')
    run.wait('SHELL_RACE_PHASE countdown');capture(out,'countdown')
    run.wait('SHELL_RACE_PHASE racing');time.sleep(.2);capture(out,'go')
    text=run.log.read_text()
    assert text.count('RACE_INTRO phase=countdown')==1,'Duplicate countdown'
    assert text.count('RACE_INTRO phase=racing')==1,'Duplicate GO'
    assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text
    assert ('seen=true' in text)==(mode=='full')
    assert 'count=12' in text
    assert 'track='+track in text, 'Race selection differs from requested track'
    report=dict(track=track,mode=mode,wall_seconds=round(time.monotonic()-started,2),transitions=[l for l in text.splitlines() if 'RACE_INTRO phase=' in l])
    (out/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)
    (out/'engine.log').write_text(text)
finally:
    if recorder and recorder.poll() is None:
        recorder.send_signal(signal.SIGINT)
        try:recorder.wait(timeout=10)
        except subprocess.TimeoutExpired:recorder.kill();recorder.wait()
    run.close();clean(run)
    if pad:pad.close()
