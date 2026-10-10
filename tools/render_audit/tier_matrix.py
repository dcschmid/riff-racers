#!/usr/bin/env python3
"""Run benchmark.py once per quality tier (and track) on the real display and print a comparison table.

  python3 tools/render_audit/tier_matrix.py --engine build/engines/debug/combined/x86_64-linux/dmengine \
      --tiers PERFORMANCE,LOW,MEDIUM,HIGH,ULTRA --tracks iron_chorus,razorline_riot --resolution 1920x1080 --label r2

V-Sync and the frame cap are disabled by the benchmark, so the numbers are uncapped wall-clock frame times of
the real GPU (the table is only written when the driver confirms a hardware device). One window appears per run.
"""
import argparse, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser()
p.add_argument('--engine',required=True);p.add_argument('--label',default='matrix')
p.add_argument('--tiers',default='PERFORMANCE,LOW,MEDIUM,HIGH,ULTRA');p.add_argument('--tracks',default='iron_chorus')
p.add_argument('--resolution',default='1920x1080');p.add_argument('--dynamic',default='OFF')
p.add_argument('--project',default=str(ROOT));p.add_argument('--config',action='append',default=[])
a=p.parse_args()
rows=[]
for track in a.tracks.split(','):
    for tier in a.tiers.split(','):
        label='%s-%s-%s-%s'%(a.label,track,tier.lower(),a.resolution)
        command=[sys.executable,str(Path(a.project)/'tools/render_audit/benchmark.py'),'--project',a.project,'--engine',a.engine,'--label',label,
            '--quality',tier,'--dynamic',a.dynamic,'--resolution',a.resolution,'--config','racing.track='+track,*sum((['--config',c] for c in a.config),[])]
        result=subprocess.run(command,capture_output=True,text=True,cwd=a.project)
        line=[l for l in result.stdout.splitlines() if l.startswith('{')]
        if result.returncode or not line:
            print('FAIL',track,tier,(result.stdout+result.stderr)[-400:]);continue
        d=json.loads(line[-1]);rows.append((track,tier,d))
print('| track | tier | scale | backend | fps | median ms | p95 ms | max ms | render |')
print('|---|---|---:|---|---:|---:|---:|---:|---|')
for track,tier,d in rows:
    print('| %s | %s | %.2f | %s | %.1f | %.2f | %.2f | %.2f | %dx%d |'%(track,tier,d.get('render_scale',1),d['backend'],d['fps'],d['median_ms'],d['p95_ms'],d['max_ms'],d.get('render_width',d['width']),d.get('render_height',d['height'])))
