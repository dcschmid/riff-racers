#!/usr/bin/env python3
"""Fast chase-camera art review capture; run under Xvfb after ./tools/defold build.

Unlike the full smoke test this stops after the last requested view, so a visual
iteration costs about one lap section instead of three complete laps.

  xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/render_audit/capture.py \
      --label benchmark [--showcase] [--config racing.surface_detail=0]
"""
import argparse, json, os, subprocess, sys, time
# QA runs never reach the speakers: OpenAL Soft is forced onto its null backend.
os.environ.setdefault('ALSOFT_DRIVERS','null')
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser()
p.add_argument('--label',required=True)
p.add_argument('--engine',default=str(next((e for e in (ROOT/'.cache/defold/dmengine',ROOT/'build/engines/debug/combined/x86_64-linux/dmengine') if e.exists()),ROOT/'build/engines/debug/combined/x86_64-linux/dmengine')))
p.add_argument('--project-file',default='build/default/game.projectc',help='Optional isolated build archive for before/after reviews')
p.add_argument('--config',action='append',default=[])
p.add_argument('--driver',help='Development-only player driver id, e.g. daniel_stormforge')
p.add_argument('--kart',help='Development-only player kart id, e.g. iron_valkyrie')
p.add_argument('--views',default='grid,racing,furnace,jump,stage,final_riff')
p.add_argument('--node',action='append',default=[],help='NAME=NODE[:SPEED[:LANE[:DELAY]]] opt-in review start (racing.review_node) captured after DELAY s')
p.add_argument('--route',action='append',default=[],help='NAME=ROUTE:METRES[:SPEED[:DELAY]] opt-in review start on a shortcut deck (racing.review_route) captured after DELAY s')
p.add_argument('--showcase',default='',help='comma list of opt-in close views: 1 front, 2 rear, 3 side, 4 portrait')
p.add_argument('--timeout',type=int,default=420)
p.add_argument('--real',action='store_true',help='run on the real desktop (GPU) and capture only the game window instead of the Xvfb root')
p.add_argument('--track',default='iron_chorus',help='registry track id (racing.track)')
a=p.parse_args()
if a.driver:a.config.append('racing.review_driver='+a.driver)
if a.kart:a.config.append('racing.review_kart='+a.kart)
out=ROOT/'build/evidence/art-benchmark'/a.label; out.mkdir(parents=True,exist_ok=True)
wanted=[v for v in a.views.split(',') if v and v!='none']
sys.path.insert(0,str(ROOT/'tools/asset_import'))
import track_paths
TRACK=json.loads((ROOT/track_paths.for_id(a.track).track_json).read_text())
GATES={}
for zone in TRACK['art_zones']:
    gate=next((g for g in TRACK['checkpoints'] if zone['nodes'][0]<=g['node']<=zone['nodes'][1]),None)
    if gate and zone['id'] not in ('pit','wall'): GATES[zone['id']]=gate['order']
TIMED={'grid':2.5,'racing':9,'showcase':1.2}

CURRENT={'proc':None}
def shot(name):
    target='root'
    if a.real:
        sys.path.insert(0,str(ROOT/'tools/validation'))
        from graphics_window import find_window
        target=find_window(os.getpgid(CURRENT['proc'].pid))
        if not target: raise RuntimeError('game window not found')
    for attempt in range(4):            # a busy compositor can stall one grab; the window itself is fine
        try:
            subprocess.run(['import','-window',target,str(out/(name+'.png'))],check=True,timeout=25)
            break
        except subprocess.TimeoutExpired:
            if attempt==3: raise
            time.sleep(1)
    print('CAPTURED',out/(name+'.png'),flush=True)

def run(extra,names):
    log=out/('engine-'+('-'.join(extra).replace('racing.','').replace('=','') if extra else 'race')+'.log')
    # Defold takes the first repeated CLI key; merge overrides before constructing argv.
    configs=dict(c.split('=',1) for c in ['display.fullscreen=0','racing.display_sync=0','racing.preferences=render_capture','racing.boot_mode=race','racing.autoplay=1','racing.smoke=1',
        'physics.max_fixed_timesteps=8','engine.max_time_step=0.2',
        'engine.run_while_iconified=1','sound.device=null','racing.track='+a.track,*a.config,*extra])
    command=[a.engine,*['--config='+key+'='+value for key,value in configs.items()],a.project_file]
    with log.open('w') as stream:
        proc=subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,start_new_session=a.real,
            env={**os.environ,'DM_SERVICE_PORT':os.environ.get('DM_SERVICE_PORT','dynamic'),
                 'LP_NUM_THREADS':os.environ.get('LP_NUM_THREADS','4')})
        CURRENT['proc']=proc
        started=time.monotonic(); ready=None; racing=None; done=set()
        try:
            while proc.poll() is None and len(done)<len(names):
                text=log.read_text()
                if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                    raise RuntimeError('engine error; inspect '+str(log))
                if ready is None and ('RUNTIME_SMOKE_READY' in text or 'SHELL_RACE_PHASE countdown' in text): ready=time.monotonic()
                if racing is None and 'SHELL_RACE_PHASE racing' in text: racing=time.monotonic()
                for name in names:
                    if name in done or ready is None: continue
                    if name=='racing' and configs.get('racing.smoke')=='0' and configs.get('racing.menu_probe')=='1':
                        if racing is None or time.monotonic()-racing<2.5: continue
                    if name in TIMED and time.monotonic()-ready>=TIMED[name]: shot(name); done.add(name)
                    elif name in GATES and 'RUNTIME_SMOKE_GATE_%d\n'%GATES[name] in text:
                        time.sleep(.15); shot(name); done.add(name)
                if time.monotonic()-started>a.timeout: raise RuntimeError('capture timeout')
                time.sleep(.1)
            if len(done)<len(names): raise RuntimeError('engine exited early; inspect '+str(log))
        finally:
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=5)
                except subprocess.TimeoutExpired: proc.kill(); proc.wait()

try:
    for view in [v for v in a.showcase.split(',') if v]:
        run(['racing.showcase='+view],['showcase'])
        (out/'showcase.png').replace(out/('showcase-'+view+'.png'))
    for spec in a.node:
        name,rest=spec.split('=',1); parts=rest.split(':')
        node,speed,lane,delay=(parts+['','','',''])[:4]
        TIMED[name]=float(delay or 1.6)
        run(['racing.review_node='+node,'racing.review_speed='+(speed or '20'),'racing.review_lane='+(lane or '0')],[name])
    for spec in a.route:
        name,rest=spec.split('=',1); parts=rest.split(':')
        route,metres,speed,delay=(parts+['','','',''])[:4]
        TIMED[name]=float(delay or 1.6)
        run(['racing.review_route='+route+':'+metres,'racing.review_speed='+(speed or '20')],[name])
    if wanted: run([],wanted)
except Exception as error:
    print('CAPTURE FAIL:',error); sys.exit(1)
print('CAPTURE PASS',out)
