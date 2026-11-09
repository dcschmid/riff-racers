"""Non-destructive Vorbis runtime derivatives of the existing processed WAVs."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

MANIFEST='assets/audio/processed/vorbis-manifest.json'
LEGACY=('assets/processed/ui/menu-pulse.wav','assets/processed/ui/menu-cue.wav','assets/processed/iron-chorus.wav')


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def runtime_path(path):return str(Path(path).with_suffix('.ogg')) if path.endswith('.wav') else path


def sources(root):
    sounds=json.loads((root/'game/content/audio/sounds.json').read_text())
    return sorted(set(LEGACY)|{a.lstrip('/') for s in sounds.values() for a in s.get('variants',[s['asset']]) if a.endswith('.wav')})


def process(root):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    previous=json.loads((root/MANIFEST).read_text()) if (root/MANIFEST).exists() else {}
    result={}
    for relative in sources(root):
        source=root/relative;target=root/runtime_path(relative);old=previous.get(relative,{})
        base=root/('assets/processed' if relative in LEGACY else 'assets/audio/processed')
        if ('..' in Path(relative).parts or not source.resolve().is_relative_to(base.resolve()) or
            not target.resolve().is_relative_to(base.resolve())):
            raise ValueError('unsafe Vorbis derivative path '+relative)
        if old.get('source_sha256')==digest(source) and target.exists() and old.get('sha256')==digest(target):
            result[relative]=old;continue
        if target.exists() and relative not in previous:
            raise ValueError('refuse to overwrite existing Vorbis '+str(target))
        with tempfile.TemporaryDirectory(dir=target.parent) as folder:
            temp=Path(folder)/'audio.ogg'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(source),'-map_metadata','-1',
                '-fflags','+bitexact','-flags:a','+bitexact','-ar','44100','-c:a','libvorbis','-q:a','6',str(temp)],check=True)
            x,rate=sf.read(temp,dtype='float32',always_2d=True)
            peak=float(np.max(np.abs(resample_poly(x,4,1,axis=0))))
            if not np.isfinite(x).all() or peak>=.8913:raise ValueError('Vorbis derivative lacks 1dB headroom '+relative)
            target.write_bytes(temp.read_bytes())
        result[relative]=dict(output=runtime_path(relative),source_sha256=digest(source),sha256=digest(target),
            duration=len(x)/rate,sample_rate=rate,channels=x.shape[1],bytes=target.stat().st_size,
            true_peak_db=float(20*np.log10(max(1e-12,peak))),quality=6)
    (root/MANIFEST).write_text(json.dumps(result,indent=2)+'\n')
    return result


def check(root):
    if not (root/MANIFEST).exists():return ['missing Vorbis derivative manifest']
    manifest=json.loads((root/MANIFEST).read_text());errors=[]
    if set(manifest)!=set(sources(root)):errors.append('stale Vorbis source index')
    for relative,info in manifest.items():
        if info.get('output')!=runtime_path(relative):
            errors.append('invalid Vorbis output path: '+relative);continue
        source=root/relative;target=root/info['output']
        if not source.exists() or digest(source)!=info['source_sha256']:errors.append('stale Vorbis source: '+relative)
        if not target.exists() or digest(target)!=info['sha256']:errors.append('stale Vorbis output: '+info['output'])
    return errors
