#!/usr/bin/env python3
"""Actual Garage close-up captures; development-only camera, isolated profile."""
import os,sys,time,argparse
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from garage_shots_probe import to_garage,check_log
from hud_shots_probe import clean,capture
parser=argparse.ArgumentParser();parser.add_argument('engine')
parser.add_argument('--output',type=Path,default=ROOT/'build/evidence/golden-sample-round-2/close-garage')
parser.add_argument('--views',default='assembly,face,wheel,body,rear,side')
args=parser.parse_args();sys.argv=[sys.argv[0],args.engine]
out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
for view in args.views.split(','):
 assert view in ('assembly','face','wheel','body','rear','side'),view
 run=Run('golden-'+view,'golden-'+view+'-'+str(os.getpid()),[
  '--config=racing.boot_mode=track_select','--config=racing.menu_window=1920x1080',
  '--config=racing.golden_review='+view])
 menu_probe.run=run
 try:
  to_garage(run);run.wait('SHELL_GARAGE_SETTLED');time.sleep(1.5)
  capture(out,view);check_log(run,view)
 finally:run.close();clean(run)
print('GOLDEN_GARAGE_SHOTS_PASS',out)
