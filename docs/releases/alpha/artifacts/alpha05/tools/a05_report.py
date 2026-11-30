import json,glob,os,statistics,csv,sys
root='/home/danielschmid/dev/github/riff-racers/build/alpha05/'
TR={'AB-01':'Iron Chorus','AB-02':'Razorline Riot','AB-03':'Cathedral Circuit','AB-04':'Thunderforge','AB-05':'Frostfire Run'}
PROF={'r1_1080p_high':('1920x1080','HIGH'),'r2_720p_low':('1280x720','LOW'),'r3_1080p_auto':('1920x1080','AUTO')}
def load(d):
    rows=[]
    for p in sorted(glob.glob(f'{root}{d}/raw/*/rejected-attempt1.json')+glob.glob(f'{root}{d}/raw/*/run.json')):
        j=json.load(open(p)); b=j.get('render_benchmark') or {}; w=j.get('window') or {}
        if not b: continue
        c=j['checks']; failed=[k for k,v in c.items() if not v]
        rows.append(dict(dir=d,run=os.path.basename(os.path.dirname(p)),sid=j['scenario'],track=TR[j['scenario']],res=f"{b['width']}x{b['height']}",quality=b['quality'],tier=b['tier'],auto_changes=b['auto_changes'],
          fps=round(b['fps'],2),median_ms=round(b['median_ms'],2),p95_ms=round(b['p95_ms'],2),p99_ms=round(b['p99_ms'],2),p999_ms=round(b['p999_ms'],2),max_ms=round(b['max_ms'],2),
          low1_fps=round(1000/b['p99_ms'],1),frames=b['frames'],over_25=b['over_25_ms'],over_33=b['over_33_ms'],
          gpu_busy_pct=w.get('gpu_gfx_busy_pct'),vram_mib=w.get('gpu_vram_mib'),rss_max_mib=w.get('rss_mib_max'),main_cores=(w.get('cpu_by_thread') or {}).get('Main'),
          load_to_race_s=(j.get('load_s') or {}).get('to_racing'),other_cpu_pct=w.get('other_cpu_pct'),script_errors=j.get('script_errors'),failed_checks=';'.join(failed),
          counted=(not [k for k in failed if k!='gpu_proof'])))
    return rows
cur=[];sup=[]
for d in sorted(os.listdir(root)):
    if not os.path.isdir(root+d) or d=='raw': continue
    (sup if d.startswith('loaded_') else cur).extend(load(d))
for r in cur:
    r['profile']=r['dir'][:2]; 
for r in sup: r['profile']=r['dir'].replace('loaded_','')[:2]
def med(x):
    x=[v for v in x if v is not None]; return round(statistics.median(x),1) if x else None
def table(rows,only_counted=True):
    out=['| Strecke | n | fps (Median) | fps min–max | Frametime P95 | P99 | P99,9 | 1 %-Low | größtes Bild | Bilder >33 ms | GPU % | VRAM MiB | RAM max MiB | Haupt-Thread (Kerne) | Laden bis Rennen s |','|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for sid,t in TR.items():
        r=[x for x in rows if x['sid']==sid and (x['counted'] or not only_counted)]
        if not r: out.append(f'| {t} | 0 | – | | | | | | | | | | | | |'); continue
        o33=sum(x['over_33'] for x in r); fr=sum(x['frames'] for x in r)
        out.append(f"| {t} | {len(r)} | {med([x['fps'] for x in r])} | {min(x['fps'] for x in r):.0f}–{max(x['fps'] for x in r):.0f} | {med([x['p95_ms'] for x in r])} | {med([x['p99_ms'] for x in r])} | {med([x['p999_ms'] for x in r])} | {med([x['low1_fps'] for x in r])} | {max(x['max_ms'] for x in r):.1f} | {o33} / {fr} ({100*o33/fr:.2f} %) | {med([x['gpu_busy_pct'] for x in r])} | {med([x['vram_mib'] for x in r])} | {med([x['rss_max_mib'] for x in r])} | {statistics.median([x['main_cores'] for x in r]):.2f} | {med([x['load_to_race_s'] for x in r])} |")
    return '\n'.join(out)
md={}
for p,(res,q) in PROF.items():
    pk=p[:2]
    md[p]=table([r for r in cur if r['profile']==pk])
md_sup={}
for p in PROF:
    pk=p[:2]; rows=[r for r in sup if r['profile']==pk]
    md_sup[p]=table(rows,only_counted=False) if rows else ''
json.dump(dict(tables=md,superseded=md_sup),open(root+'tables.json','w'),indent=1,ensure_ascii=False)
for f,rows in (('runs.csv',cur),('runs-superseded.csv',sup)):
    with open(root+f,'w',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(len(cur),'current runs,',len(sup),'superseded runs')
for p in PROF: print('##',p); print(md[p]); print()
print('## superseded'); 
for p in PROF: print(p); print(md_sup[p]);print()
