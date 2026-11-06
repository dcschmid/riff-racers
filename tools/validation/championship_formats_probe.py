#!/usr/bin/env python3
"""Native format and save-capacity assertions, using only an isolated probe profile."""
import os,socket,subprocess,sys,time
from pathlib import Path
import engine_args
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/evidence/championship';OUT.mkdir(parents=True,exist_ok=True)
engine=ROOT/'build/engines/debug/combined/x86_64-linux/dmengine'
with socket.socket() as service, socket.socket() as profiler:
    service.bind(('127.0.0.1',0));profiler.bind(('127.0.0.1',0))
    ports=(service.getsockname()[1],profiler.getsockname()[1])
command=[str(engine),'--config=racing.championship_format_probe=1','--config=racing.menu_probe=1',
    '--config=racing.preferences=championship-probe-formats-'+str(os.getpid()),
    '--config=display.width=640','--config=display.height=360','--config=engine.webserver_port='+str(ports[0]),
    '--config=profiler.remotery_port='+str(ports[1]),*engine_args.track_config(),engine_args.project_file()]
with (OUT/'formats.log').open('w') as stream:
    process=subprocess.Popen(command,cwd=ROOT,env={**os.environ,'LP_NUM_THREADS':'2'},stdout=stream,stderr=subprocess.STDOUT)
    start=time.monotonic()
    try:
        while process.poll() is None:
            text=(OUT/'formats.log').read_text()
            if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:raise RuntimeError(text[-3000:])
            if time.monotonic()-start>180:raise RuntimeError('Native format timeout')
            time.sleep(.1)
    finally:
        if process.poll() is None:process.terminate();process.wait(timeout=10)
text=(OUT/'formats.log').read_text()
assert process.returncode==0 and 'CHAMP_FORMAT_PASS ' in text and 'CHAMP_SAVE_CAPACITY ' in text,text[-3000:]
assert 'ERROR:SCRIPT:' not in text and text.count('CHAMP_FORMAT difficulty=')==5
print('CHAMPIONSHIP FORMATS PASS: five native difficulty/grid/driver launches and ten-world save capacity')
