#!/usr/bin/env python3
"""Inject keyboard events into a private Xvfb display and verify gameplay markers."""
import sys as _s,os as _o; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)))
import ctypes, ctypes.util, os, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; os.chdir(ROOT)
output=ROOT/'build/evidence'; output.mkdir(parents=True,exist_ok=True)
log=output/'input.log'
xlib=ctypes.CDLL(ctypes.util.find_library('X11'))
xtest=ctypes.CDLL(ctypes.util.find_library('Xtst'))
xlib.XOpenDisplay.argtypes=[ctypes.c_char_p]; xlib.XOpenDisplay.restype=ctypes.c_void_p
xlib.XStringToKeysym.argtypes=[ctypes.c_char_p]; xlib.XStringToKeysym.restype=ctypes.c_ulong
xlib.XKeysymToKeycode.argtypes=[ctypes.c_void_p,ctypes.c_ulong]; xlib.XKeysymToKeycode.restype=ctypes.c_uint
xlib.XFlush.argtypes=[ctypes.c_void_p]
xtest.XTestFakeKeyEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
display=xlib.XOpenDisplay(None)
if not display: raise RuntimeError('Run input probe under Xvfb')
def key(name,down):
    code=xlib.XKeysymToKeycode(display,xlib.XStringToKeysym(name.encode()))
    xtest.XTestFakeKeyEvent(display,code,down,0); xlib.XFlush(display)
def wait(marker,timeout=15):
    deadline=time.monotonic()+timeout
    while marker not in log.read_text():
        if process.poll() is not None or time.monotonic()>deadline:raise RuntimeError("Input acknowledgement timeout: "+marker)
        time.sleep(.025)
def tap(name,marker=None):
    key(name,True)
    try:
        if marker:wait(marker)
        else:time.sleep(.5)
    finally:key(name,False)
    time.sleep(.4)
with log.open('w') as stream:
    process=subprocess.Popen([sys.argv[1],'--config=racing.boot_mode=race','--config=racing.input_probe=1','--config=racing.input_probe_node='+os.environ.get('RIFF_INPUT_NODE','1'),'--config=physics.max_fixed_timesteps=8','--config=engine.max_time_step=0.2','--config=engine.webserver_port=8098',*__import__('engine_args').track_config(),__import__('engine_args').project_file()],stdout=stream,stderr=subprocess.STDOUT,
        env={**os.environ,'LP_NUM_THREADS':os.environ.get('LP_NUM_THREADS','2')})
    try:
        deadline=time.monotonic()+45
        while 'INPUT_PROBE_READY' not in log.read_text():
            if process.poll() is not None or time.monotonic()>deadline: raise RuntimeError('Engine startup timeout')
            time.sleep(.1)
        time.sleep(.4); tap('Return','INPUT_PROBE_STARTED'); key('w',True)
        deadline=time.monotonic()+90
        while 'INPUT_PROBE_ACCELERATED' not in log.read_text():
            if time.monotonic()>deadline: raise RuntimeError('Acceleration marker timeout')
            time.sleep(.05)
        key('a',True); key('space',True)
        deadline=time.monotonic()+15
        while 'INPUT_PROBE_DRIFT_STARTED' not in log.read_text():
            if time.monotonic()>deadline: raise RuntimeError('Drift start marker timeout')
            time.sleep(.05)
        # Full keyboard steering throughout charge can hit the pit barrier between
        # rendered frames on a software host. Initiate drift, then hold its line.
        key('a',False)
        deadline=time.monotonic()+15
        while 'INPUT_PROBE_DRIFT_CHARGED' not in log.read_text():
            if time.monotonic()>deadline: raise RuntimeError('Drift charge marker timeout')
            time.sleep(.05)
        key('space',False); key('a',False)
        wait('INPUT_PROBE_DRIFT_BOOST');tap('Return','INPUT_PROBE_PAUSED');wait('INPUT_PROBE_WORLD_PAUSE')
        tap('Return','INPUT_PROBE_RESUMED')
        tap('BackSpace','INPUT_PROBE_RECOVERED');key('w',False)
        tap('r','INPUT_PROBE_RESTARTED')
        target='root'
        if os.environ.get('RIFF_INPUT_WINDOW')=='1':
            from graphics_window import find_window
            target=find_window(os.getpgid(process.pid))
            if not target:raise RuntimeError('Owned input-test game window unavailable')
        subprocess.run(['import','-window',target,str(output/'restart.png')],check=True,timeout=10)
    finally:
        process.terminate()
        try: process.wait(timeout=5)
        except subprocess.TimeoutExpired: process.kill(); process.wait()
content=log.read_text()
markers=['STARTED','ACCELERATED','DRIFT_CHARGED','DRIFT_BOOST','PAUSED','WORLD_PAUSE','RESUMED','RECOVERED','RESTARTED']
missing=[x for x in markers if 'INPUT_PROBE_'+x not in content]
if missing or 'ERROR:SCRIPT:' in content:
    print('INPUT FAIL:',missing,'inspect',log); sys.exit(1)
print('INPUT PASS: actual keyboard start, acceleration, charged drift/release boost, pause/resume with frozen native scenery, recovery, restart')
