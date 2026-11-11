#!/usr/bin/env python3
"""Benchmark runner for the 1.14.1 migration: runs the existing
tools/render_audit/benchmark.py and samples VmRSS of the engine next to it.

Usage: run-benchmark.py <engine> <projectc> <label> <outdir>
Writes <outdir>/<label>.json (harness result + rss_peak_kb / samples).
Reproducible: identical flags per side; only the engine differs.
"""
import json,os,subprocess,sys,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def rss_of(pid):
    try:
        for l in open(f'/proc/{pid}/status'):
            if l.startswith('VmRSS'): return int(l.split()[1])
    except OSError: pass
    return None

def main():
    engine,project,label,outdir=sys.argv[1:5]
    out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    cmd=[sys.executable,str(ROOT/'tools/render_audit/benchmark.py'),'--engine',engine,'--project-file',project,
         '--backend','vulkan','--resolution','1280x720','--label',label,'--output',str(out)]
    env={**os.environ,'ALSOFT_DRIVERS':'null','PATH':'/tmp/benchbin:'+os.environ['PATH']}
    proc=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,env=env,cwd=str(ROOT))
    samples=[];stop=threading.Event()
    def watch():
        while not stop.wait(0.25):
            for e in Path('/proc').iterdir():
                if not e.name.isdigit(): continue
                try: comm=open(f'/proc/{e.name}/comm').read().strip()
                except OSError: continue
                if comm=='dmengine':
                    v=rss_of(e.name)
                    if v: samples.append(v)
    t=threading.Thread(target=watch,daemon=True);t.start()
    done=proc.wait();stop.set();t.join(timeout=2)
    jsonpath=out/f'{label}.json'
    result=json.loads(jsonpath.read_text()) if jsonpath.exists() else {}
    result.update(runner_exit=done,engine='1.14.0' if 'migration/1.14.0' in engine or 'engines/debug' in engine else '1.14.1')
    if samples:
        result.update(rss_peak_kb=max(samples),rss_samples=len(samples))
    (jsonpath).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    sys.exit(done)

if __name__=='__main__': main()
