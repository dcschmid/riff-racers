#!/usr/bin/env python3
"""Drive a RELEASE bundle (no dev flags) with real key presses (XTest) and take a screenshot after each step.
usage: release_play.py <bundle-dir> <out-dir> <home> 'step;step;...'   step = key[:wait_s] | sleep:N | shot:name | wait_log:text:timeout
"""
import ctypes,ctypes.util,os,subprocess,sys,time,signal,json
from pathlib import Path
bundle,out,home,plan=sys.argv[1],Path(sys.argv[2]),sys.argv[3],sys.argv[4]
out.mkdir(parents=True,exist_ok=True)
x=ctypes.CDLL(ctypes.util.find_library('X11'));xt=ctypes.CDLL(ctypes.util.find_library('Xtst'))
x.XOpenDisplay.argtypes=[ctypes.c_char_p];x.XOpenDisplay.restype=ctypes.c_void_p
x.XStringToKeysym.argtypes=[ctypes.c_char_p];x.XStringToKeysym.restype=ctypes.c_ulong
x.XKeysymToKeycode.argtypes=[ctypes.c_void_p,ctypes.c_ulong];x.XKeysymToKeycode.restype=ctypes.c_uint
x.XFlush.argtypes=[ctypes.c_void_p];xt.XTestFakeKeyEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
d=x.XOpenDisplay(None)
if not d: raise SystemExit('no display')
def key(n,down): xt.XTestFakeKeyEvent(d,x.XKeysymToKeycode(d,x.XStringToKeysym(n.encode())),down,0);x.XFlush(d)
def tap(n,hold=.08): key(n,1);time.sleep(hold);key(n,0)
env=dict(os.environ,HOME=home);env.pop('WAYLAND_DISPLAY',None)
import shlex
cmd=shlex.split(os.environ['RIFF_CMD']) if os.environ.get('RIFF_CMD') else [str(Path(bundle)/'riff-racers'),*os.environ.get('RIFF_ARGS','').split()]
proc=subprocess.Popen(cmd,cwd=bundle if os.environ.get('RIFF_CMD') else None,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
log=out/'stdout.log';fh=open(log,'w')
import threading
threading.Thread(target=lambda:[ (fh.write(l),fh.flush()) for l in proc.stdout],daemon=True).start()
def shot(name):
    if os.environ.get('GAMESCOPE_WAYLAND_DISPLAY') and os.environ.get('RIFF_SHOT','gamescope')=='gamescope':
        subprocess.run(['gamescopectl','screenshot',str(out/(name+'.png'))],env=dict(os.environ,WAYLAND_DISPLAY=os.environ['GAMESCOPE_WAYLAND_DISPLAY']),check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    else:
        subprocess.run(['import','-window','root',str(out/(name+'.png'))],check=False)
t0=time.monotonic();wall0=time.time()
samples=[]
def sampler():
    import glob
    while proc.poll() is None:
        try:
            pid=int(subprocess.check_output(['pgrep','-n','-f','RIFFRACERS.x86_64'],text=True).split()[0])
            rss=int([l for l in open(f'/proc/{pid}/status') if l.startswith('VmRSS')][0].split()[1])
            per={}
            for t in glob.glob(f'/proc/{pid}/task/*/'):
                name=open(t+'comm').read().strip();f=open(t+'stat').read().rsplit(')',1)[1].split();per[name]=per.get(name,0)+int(f[11])+int(f[12])
            main=json.dumps(per).replace(',',';')
            samples.append((time.time(),rss,main))
        except Exception: pass
        time.sleep(1)
if os.environ.get('RIFF_SAMPLE')=='1': threading.Thread(target=sampler,daemon=True).start()
for step in plan.split(';'):
    step=step.strip()
    if not step: continue
    if proc.poll() is not None: print('ENGINE EXITED rc',proc.returncode,'before',step);break
    if step.startswith('sleep:'): time.sleep(float(step[6:]))
    elif step.startswith('shot:'): shot(step[5:])
    elif step.startswith('hold:'):
        _,k,sec=step.split(':');key(k,1);time.sleep(float(sec));key(k,0)
    else:
        k,_,w=step.partition(':');tap(k);time.sleep(float(w or 1.0))
    print('%6.1f s  %s'%(time.monotonic()-t0,step),flush=True)
alive=proc.poll() is None
print('engine alive at end:',alive)
if alive: proc.send_signal(signal.SIGTERM);time.sleep(3)
if proc.poll() is None: proc.kill()
print('exit',proc.returncode)
print('WALL0',wall0)
if samples: (out/'samples.csv').write_text('t,rss_kib,main_ticks\n'+''.join('%.2f,%d,%s\n'%x for x in samples))
