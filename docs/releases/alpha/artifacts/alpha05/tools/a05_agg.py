import json,glob,os,statistics,sys
root='/home/danielschmid/dev/github/riff-racers/build/alpha05/'
TR={'AB-01':'Iron Chorus','AB-02':'Razorline Riot','AB-03':'Cathedral Circuit','AB-04':'Thunderforge','AB-05':'Frostfire Run'}
out=[]
def dirs(prof):
    x=[prof]
    for L in 'bc':
        b=prof[:2]+L+prof[2:]
        if os.path.isdir(root+b): x.append(b)
    return x
for prof in sorted(d for d in os.listdir(root) if d.startswith('r') and d[2] not in 'bc'):
    for sid in TR:
        runs=[]
        for p in sorted([q for d in dirs(prof) for q in glob.glob(f'{root}{d}/raw/{sid}_after_r*/rejected-attempt1.json')+glob.glob(f'{root}{d}/raw/{sid}_after_r*/run.json')]):
            j=json.load(open(p)); b=j.get('render_benchmark') or {}; w=j.get('window') or {}
            ok=all(v for k,v in j['checks'].items() if k!='gpu_proof'); gp=j['checks'].get('gpu_proof')
            if not b: continue
            runs.append(dict(run=os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(p))))+'/'+os.path.basename(os.path.dirname(p)),valid=ok,gp=gp,fps=b['fps'],median=b['median_ms'],p95=b['p95_ms'],p99=b['p99_ms'],p999=b['p999_ms'],maxms=b['max_ms'],frames=b['frames'],o20=b['over_20_ms'],o25=b['over_25_ms'],o33=b['over_33_ms'],quality=b.get('quality'),tier=b.get('tier'),auto=b.get('auto_changes'),w=b.get('width'),h=b.get('height'),rs=b.get('render_scale'),gpu=w.get('gpu_gfx_busy_pct'),vram=w.get('gpu_vram_mib'),gtt=w.get('gpu_gtt_mib'),rss_end=w.get('rss_mib_end'),rss_max=w.get('rss_mib_max'),main=(w.get('cpu_by_thread') or {}).get('Main'),to_cd=(j.get('load_s') or {}).get('to_countdown'),to_race=(j.get('load_s') or {}).get('to_racing'),other_cpu=w.get('other_cpu_pct')))
        out.append(dict(profile=prof,track=TR[sid],sid=sid,runs=runs))
json.dump(out,open(root+'summary.json','w'),indent=1)
def med(x):
    x=[v for v in x if v is not None]
    return round(statistics.median(x),2) if x else None
for o in out:
    r=[x for x in o['runs'] if x['valid']]
    if not r: print(o['profile'],o['track'],'no valid runs',len(o['runs'])); continue
    print(f"{o['profile']:18} {o['track']:18} n={len(r)} fps={med([x['fps'] for x in r])} med={med([x['median'] for x in r])} p95={med([x['p95'] for x in r])} p99={med([x['p99'] for x in r])} p99.9={med([x['p999'] for x in r])} 1%low={med([1000/x['p99'] for x in r])} max={med([x['maxms'] for x in r])} gpu%={med([x['gpu'] for x in r if x['gpu'] is not None])} vram={med([x['vram'] for x in r])} rss={med([x['rss_max'] for x in r])} main={med([x['main'] for x in r])} load={med([x['to_race'] for x in r])} fps_range={min(x['fps'] for x in r):.1f}-{max(x['fps'] for x in r):.1f}")
