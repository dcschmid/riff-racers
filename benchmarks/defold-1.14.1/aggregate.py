#!/usr/bin/env python3
"""Aggregate benchmark runs -> baseline.csv / candidate.csv / comparison.csv.

Usage: aggregate.py <results_dir>
Reads *_run{1..3}.json (or *.json) produced by run-benchmark.py on each side.
Level 1 rule: rows are only comparable when backend/resolution/tier/render_scale
match; mismatches are emitted with verdict NOT COMPARABLE.
"""
import csv,json,statistics,sys
from pathlib import Path

KEYS=("fps","median_ms","p95_ms","p99_ms","max_ms","frames","rss_peak_kb","render_width","render_height","tier","render_scale")

def load(d,label):
    rows=[]
    for p in sorted(Path(d).glob(f"{label}*.json")):
        try: rows.append(json.loads(p.read_text()))
        except Exception: pass
    return rows

def med(rows,k):
    v=[r[k] for r in rows if isinstance(r.get(k),(int,float))]
    return statistics.median(v) if v else None

def summarize(rows):
    if not rows: return {}
    out={"runs":len(rows)}
    for k in KEYS:
        if k in ("tier","render_scale","render_width","render_height"):
            vals=sorted({str(r.get(k)) for r in rows if r.get(k) is not None})
            out[k]="+".join(vals) if vals else None
        else: out[k]=med(rows,k)
    return out

def main():
    d=Path(sys.argv[1]); 
    base=summarize(load(d,"baseline")); cand=summarize(load(d,"candidate"))
    def csvof(name,s):
        with open(d/name,"w",newline="") as f:
            w=csv.writer(f); w.writerow(["metric","value"]); [w.writerow([k,s.get(k)]) for k in sorted(s)]
    csvof("baseline.csv",base); csvof("candidate.csv",cand)
    with open(d/"comparison.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["metric","baseline_1140","candidate_1141","delta_pct","verdict"])
        cmp_ok=all(str(base.get(k))==str(cand.get(k)) for k in ("backend","render_width","render_height","tier","render_scale") if base.get(k) is not None) if base and cand else False
        for k in ("fps","median_ms","p95_ms","p99_ms","max_ms","rss_peak_kb"):
            b,c=base.get(k),cand.get(k)
            if b is None or c is None: w.writerow([k,b,c,"","NOT MEASURED"]); continue
            dlt=(c-b)/b*100 if b else 0
            if not cmp_ok: v="NOT COMPARABLE"
            elif k=="fps": v="PASS" if dlt>=-5 else ("WARN" if dlt>=-10 else "REGRESSION")
            elif k=="rss_peak_kb": v="PASS" if dlt<=10 else "REGRESSION"
            else: v="PASS" if dlt<=5 else ("WARN" if dlt<=10 else "REGRESSION")
            w.writerow([k,round(b,3),round(c,3),round(dlt,2),v])
    print(json.dumps({"baseline":base,"candidate":cand,"comparable":cmp_ok},indent=2,default=str))

if __name__=="__main__": main()
