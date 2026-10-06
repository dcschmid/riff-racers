#!/usr/bin/env python3
"""Bounded actual engine Solo/Amplify evidence; opt-in fixture, no normal-play cheats."""
import sys as _s,os as _o; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)))
import os, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; os.chdir(ROOT)
output=ROOT/'build/evidence'; output.mkdir(parents=True,exist_ok=True)
log=output/'polish.log'
with log.open('w') as stream:
    process=subprocess.Popen([sys.argv[1],'--config=racing.boot_mode=race','--config=racing.polish_probe=1','--config=physics.max_fixed_timesteps=8','--config=engine.max_time_step=0.2',
        '--config=sound.device=null','--config=engine.webserver_port=8097',*__import__('engine_args').track_config(),__import__('engine_args').project_file()],stdout=stream,stderr=subprocess.STDOUT,
        env={**os.environ,'LP_NUM_THREADS':os.environ.get('LP_NUM_THREADS','2')})
    started=time.monotonic(); shots=set()
    try:
        while process.poll() is None:
            elapsed=time.monotonic()-started
            content=log.read_text()
            for marker,name in [('POLISH_PROBE_ROUTE_ACTIVE','solo'),('POLISH_PROBE_AMPLIFY_ACTIVE','amplify')]:
                if marker in content and name not in shots:
                    time.sleep(.2)  # Capture after the event's HUD/lighting update.
                    subprocess.run(['import','-window','root',str(output/(name+'.png'))],check=True,timeout=10)
                    shots.add(name)
            if 'ERROR:SCRIPT:' in content or 'ERROR:RESOURCE:' in content:
                raise RuntimeError('Engine script/resource error')
            if elapsed>90: raise RuntimeError('Integration fixture timed out')
            time.sleep(.1)
        if process.returncode!=0 or 'POLISH_PROBE_PASS' not in log.read_text():
            raise RuntimeError('Solo/Amplify fixture failed')
    except Exception as error:
        process.terminate()
        try: process.wait(timeout=5)
        except subprocess.TimeoutExpired: process.kill(); process.wait()
        print('POLISH FAIL:',error,'inspect',log); sys.exit(1)
print('POLISH PASS: real Bullet Solo traversal and paid Amplify; evidence in build/evidence')
