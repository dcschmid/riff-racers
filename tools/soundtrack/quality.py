"""Decoded runtime measurements; intentionally makes no musical approval claim."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from production import ROOT, PROFILE, read, write, sha
from prepare import loudness


def measure():
    config=read(ROOT/'game/content/audio/music.json')
    sources=read(ROOT/'docs/audio-production/prepared.json')
    report={}
    for id,p in sources.items():
        relative=('assets/audio/processed/gaf/' if id.startswith('ambient_') else 'assets/audio/processed/music/gaf/')+id+'.ogg'
        path=ROOT/relative
        x,rate=sf.read(path,always_2d=True,dtype='float32')
        if not np.isfinite(x).all() or not len(x):raise ValueError('invalid decoded data '+id)
        peak=float(np.max(np.abs(x)))
        if peak>=.999:raise ValueError('decoded runtime clipped '+id)
        level=loudness(path)
        steps=np.abs(np.diff(x,axis=0))
        jump=float(np.max(np.abs(x[0]-x[-1])))
        normal=float(np.quantile(steps,.999))
        block=round(rate*.1)
        blocks=np.array([np.sqrt(np.mean(x[i:i+block]**2)) for i in range(0,len(x),block)])
        longest=current=0
        for value in blocks:
            current=current+1 if value<.0001 else 0
            longest=max(longest,current)
        report[id]=dict(path=relative,sha256=sha(path),bytes=path.stat().st_size,
            seconds=len(x)/rate,sample_rate=rate,channels=x.shape[1],
            integrated_lufs=float(level['input_i']),true_peak_db=float(level['input_tp']),
            clipped_samples=int(np.sum(np.abs(x)>=.999)),seam_sample_jump=jump,
            ordinary_step_p999=normal,seam_ratio=jump/max(normal,1e-9),
            longest_below_minus80db_seconds=longest*.1,selection=p['selected_take'],
            status='provisional',human_review=['vocal leakage','subgenre and riff identity','phrasing and drums at seam','HF fatigue','masking under game SFX'])
        if report[id]['true_peak_db'] > -2:raise ValueError('insufficient headroom '+id)
    write(ROOT/'build/audio-production/decoded-qa.json',report)
    write(ROOT/'docs/audio-production/decoded-qa.json',report)
    return report

if __name__=='__main__':
    values=measure()
    print('DECODED AUDIO QA PASS',len(values),'assets;',sum(x['bytes'] for x in values.values()),'bytes')
