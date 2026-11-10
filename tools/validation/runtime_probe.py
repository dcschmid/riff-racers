#!/usr/bin/env python3
"""Bounded graphical engine smoke. Reject Lua errors even if engine exits zero."""
import json, os, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'tools/validation')); sys.path.insert(0,str(ROOT/'tools/asset_import')); sys.path.insert(0,str(ROOT/'tools'))
import engine_args, track_paths
OUTPUT=Path(os.environ.get('RIFF_SMOKE_EVIDENCE',str(engine_args.evidence_dir(ROOT))))
OUTPUT.mkdir(parents=True,exist_ok=True)
def capture(name):
    target='root'
    if os.environ.get('RIFF_SMOKE_WINDOW')=='1':
        from graphics_window import find_window
        target=find_window(os.getpgid(process.pid))
        if not target:raise RuntimeError('Owned smoke-test game window unavailable')
    # Keep the portable import arguments used by the other real-window captures.
    subprocess.run(['import','-window',target,str(OUTPUT/(name+'.png'))],check=True,timeout=30)
# A three-lap race on the 1.9 km Iron Chorus needs about 225 s of race clock; software rendering runs it at roughly half real time.
TIMEOUT=int(os.environ.get('DEFOLD_PROBE_TIMEOUT','600'))
# First-lap evidence: one screenshot per named section, taken as the player crosses its first gate.
TRACK=json.loads((ROOT/track_paths.for_id(engine_args.track_id()).track_json).read_text())
SECTION_SHOTS=[]
for zone in TRACK['art_zones']:
    if zone['id'] in ('pit','wall'): continue
    gate=next((g for g in TRACK['checkpoints'] if zone['nodes'][0]<=g['node']<=zone['nodes'][1]),None)
    if gate: SECTION_SHOTS.append((gate['order'],zone['id']))
log=OUTPUT/'runtime.log'
command=[sys.argv[1],'--config=racing.boot_mode=race','--config=racing.autoplay=1','--config=racing.smoke=1',
    '--config=physics.max_fixed_timesteps=8','--config=engine.max_time_step=0.2',
    '--config=racing.smoke_limit='+os.environ.get('DEFOLD_SMOKE_LIMIT','420'),
    '--config=engine.run_while_iconified=1',
    '--config=sound.device=null','--config=engine.webserver_port=8099',*engine_args.track_config(),engine_args.project_file()]
with log.open('w') as stream:
    process=subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT,
        env={**os.environ,'LP_NUM_THREADS':os.environ.get('LP_NUM_THREADS','2')})
    started=time.monotonic(); shots=set(); ready=None
    try:
        while process.poll() is None:
            elapsed=time.monotonic()-started
            output=log.read_text()
            if ready is None and 'RUNTIME_SMOKE_READY' in output: ready=time.monotonic()
            for seconds,name in [(2,'grid'),(9,'racing'),(12,'concert')]:
                if ready is not None and time.monotonic()-ready>=seconds and name not in shots:
                    capture(name)
                    shots.add(name)
            # First-lap evidence follows validated course progress, even on slow hosts.
            for gate,name in SECTION_SHOTS:
                if 'RUNTIME_SMOKE_GATE_'+str(gate)+'\n' in output and name not in shots:
                    time.sleep(.1)
                    capture(name)
                    shots.add(name)
            if 'RUNTIME_SMOKE_PLAYER_FINISH' in output and 'finish' not in shots:
                time.sleep(.2)
                capture('finish')
                shots.add('finish')
            output=log.read_text()
            if 'ERROR:SCRIPT:' in output or 'ERROR:RESOURCE:' in output or 'buffer is full' in output:
                from riff_capacity.gate import explain_log      # maps "buffer is full" style messages to the game.project limit
                raise RuntimeError('Engine resource/script error; inspect '+str(log)+''.join('\n  '+line for line in explain_log(output)))
            if elapsed>TIMEOUT: raise RuntimeError('Engine smoke exceeded '+str(TIMEOUT)+' seconds')
            time.sleep(.2)
        if process.returncode!=0 or 'RUNTIME_SMOKE_PASS' not in log.read_text():
            raise RuntimeError('Race did not complete; inspect '+str(log))
    except Exception as error:
        print('RUNTIME FAIL:',error)
        process.terminate()
        try: process.wait(timeout=5)
        except subprocess.TimeoutExpired: process.kill(); process.wait()
        sys.exit(1)
print('RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps; evidence in '+str(OUTPUT))
