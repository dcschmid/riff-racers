#!/usr/bin/env python3
"""Capture a HUD-free static preview using the existing native race/review camera.

  menu_preview.py <dmengine> [--track iron_chorus] [--node 111] [--lane 0] [--out assets/processed/ui/iron-chorus.png] [--delay 3]

Under xvfb: xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/validation/menu_preview.py .cache/defold/dmengine --track razorline_riot ...
"""
import argparse,os,subprocess,sys,time
# QA runs never reach the speakers: OpenAL Soft is forced onto its null backend.
os.environ.setdefault('ALSOFT_DRIVERS','null')
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.chdir(ROOT)
p=argparse.ArgumentParser()
p.add_argument('engine')
p.add_argument('--track',default='iron_chorus')
p.add_argument('--node',type=int,default=111)
p.add_argument('--lane',type=float,default=0)
p.add_argument('--out',default='')
p.add_argument('--delay',type=float,default=3)
p.add_argument('--engine-arg',action='append',default=[],help='one extra engine argument, e.g. --engine-arg=--config=racing.photo=... (repeatable)')
a=p.parse_args()
out=Path(a.out) if a.out else ROOT/('assets/processed/ui/'+a.track.replace('_','-')+'.png')
log=ROOT/'build/evidence/shell/preview.log';log.parent.mkdir(parents=True,exist_ok=True)
with log.open('w') as stream:
    process=subprocess.Popen([a.engine,'--config=racing.boot_mode=race','--config=racing.preview_capture=1','--config=racing.track='+a.track,
        '--config=racing.review_node='+str(a.node),'--config=racing.review_lane='+str(a.lane),'--config=racing.review_speed=0','--config=racing.menu_probe=1','--config=racing.preferences=preview-probe',
        '--config=engine.webserver_port=0','--config=sound.device=null',*a.engine_arg,'build/default/game.projectc'],
        stdout=stream,stderr=subprocess.STDOUT,env={**os.environ,'LP_NUM_THREADS':'2'})
    try:
        deadline=time.monotonic()+50
        while 'SHELL_STATE RACE\n' not in log.read_text():
            if 'ERROR:SCRIPT:' in log.read_text() or time.monotonic()>deadline:raise RuntimeError(log.read_text()[-1800:])
            time.sleep(.1)
        time.sleep(a.delay)
        subprocess.run(['import','-window','root',str(out)],check=True,timeout=15)
        print('PREVIEW PASS actual-engine HUD-free review shot of',a.track,'->',out)
    finally:
        if process.poll() is None:process.terminate()
        try:process.wait(timeout=5)
        except subprocess.TimeoutExpired:process.kill();process.wait()
