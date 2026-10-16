#!/usr/bin/env python3
"""Actual-engine difficulty/grid matrix. Isolated profile; fixed deterministic seed."""
import argparse,json,os,re,socket,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/validation'))
import engine_args
OUT=Path(os.environ.get('RIFF_FOUNDATION_EVIDENCE',str(engine_args.evidence_dir(ROOT)/'foundation')))
OUT.mkdir(parents=True,exist_ok=True)
def run(engine,difficulty,laps=None,*,seed=731,track=None,profile=False,trace=None,trace_start=0,trace_interval=.25,config=(),label=''):
    case=(track+'-' if track else '')+difficulty+('-'+str(seed) if track or seed!=731 else '')+(('-'+label) if label else '')
    log=OUT/(case+'.log')
    # Parallel track probes need independent debug endpoints; otherwise Remotery
    # reports a bind error even though the gameplay simulation is valid.
    with socket.socket() as http,socket.socket() as profiler:
        http.bind(('127.0.0.1',0));profiler.bind(('127.0.0.1',0))
        ports=(http.getsockname()[1],profiler.getsockname()[1])
    command=[engine,'--config=racing.boot_mode=race','--config=racing.autoplay=1',
        '--graphics-adapter='+os.environ.get('RIFF_GRAPHICS_ADAPTER','opengl'),'--config=racing.race_seed='+str(seed),'--config=racing.foundation_probe=1','--config=racing.difficulty='+difficulty,
        '--config=racing.preferences=foundation-probe','--config=sound.device=null',
        '--config=profiler.remotery_port='+str(ports[1]),'--config=physics.max_fixed_timesteps=8',
        '--config=engine.max_time_step=0.2','--config=display.width=320','--config=display.height=180',
        *engine_args.track_config(),engine_args.project_file()]
    if laps is not None: command.insert(-1,'--config=racing.foundation_laps='+str(laps))
    for item in config: command.insert(-1,'--config='+item)        # e.g. racing.weather_seed=483927 (weather probes, tools/validation/weather_probe.py)
    if track: command.insert(-1,'--config=racing.track='+track)
    if trace is not None:
        assert 1<=trace<=12 and trace_start>=0 and trace_interval>=.25
        command[-1:-1]=['--config=racing.foundation_trace='+str(trace),
            '--config=racing.foundation_trace_start='+str(trace_start),
            '--config=racing.foundation_trace_interval='+str(trace_interval)]
    if os.environ.get('RIFF_GRAPHICS_ADAPTER')=='null':
        # Null graphics has no presentation wait. Cap render work while retaining
        # the project's unchanged 60 Hz fixed gameplay and Bullet simulation.
        command[-1:-1]=['--config=racing.vsync=0','--config=racing.frame_limit=30','--config=racing.headless_probe=1']
    # Defold's dump chooses the sound thread otherwise; this diagnostic setting
    # exposes the main-thread scopes without changing production audio settings.
    if profile: command[-1:-1]=['--config=racing.profile_dump=1','--config=racing.profile_full_race=1','--config=sound.use_thread=0']
    start=time.monotonic()
    with log.open('w') as stream:
        process=subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,env={**os.environ,'DM_SERVICE_PORT':str(ports[0]),'LP_NUM_THREADS':'2'})
        try:
            while process.poll() is None:
                text=log.read_text()
                if any(marker in text for marker in ('ERROR:SCRIPT:','ERROR:RESOURCE:','FOUNDATION_FAIL')):raise RuntimeError(text[-3000:])
                if time.monotonic()-start>1600:raise RuntimeError('Field probe wall timeout: '+difficulty)
                time.sleep(.25)
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=10)
    text=log.read_text();assert process.returncode==0 and 'FOUNDATION_PASS ' in text,'Engine exit '+str(process.returncode)+'; '+text[-3000:]
    if os.environ.get('RIFF_GRAPHICS_ADAPTER')=='null':
        assert 'ADAPTER_FAMILY_NULL' in text,'The selected engine did not provide the requested null graphics adapter'
    drivers=[dict(re.findall(r'(\w+)=([^\s]+)',line)) for line in text.splitlines() if 'FOUNDATION_DRIVER ' in line]
    result={'track':track or engine_args.track_id(),'seed':seed,'difficulty':difficulty,'grid':len(drivers),'drivers':drivers,'bounded_laps':laps,'wall_seconds':round(time.monotonic()-start,1),'log':str(log)}
    print('FIELD PASS',result['track'],difficulty,seed,len(drivers),'racers',result['wall_seconds'],'wall seconds',flush=True)
    return result
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine');parser.add_argument('difficulties',nargs='*')
    parser.add_argument('--laps',type=int,help='Bounded development race; omit for the full difficulty distance')
    args=parser.parse_args()
    if args.laps is not None and args.laps<1: parser.error('--laps must be positive')
    engine=args.engine;modes=args.difficulties or ['warm_up','opening_act','headliner','encore','legendary_set']
    path=OUT/'matrix.json'
    previous=json.loads(path.read_text()) if path.exists() else []
    results={r['difficulty']:r for r in previous}
    for mode in modes:
        results[mode]=run(engine,mode,args.laps)
        path.write_text(json.dumps(list(results.values()),indent=2)+'\n')
if __name__=='__main__':main()
