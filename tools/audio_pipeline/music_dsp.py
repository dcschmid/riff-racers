"""Stereo-only, static-gain music edits. No SFX DSP, EQ, dynamics or pitch changes."""
import hashlib, json, math, subprocess, tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_output(root, relative):
    path = (root / relative).resolve()
    base = (root / 'assets/audio/processed/music').resolve()
    if not path.is_relative_to(base) or path.suffix != '.ogg':
        raise ValueError('unsafe music output: '+relative)
    return path


def edit(samples, rate, cue):
    start, end = cue['region']
    a, b = round(start*rate), round(end*rate)
    if not 0 <= a < b <= len(samples):
        raise ValueError('invalid music region')
    result = samples[a:b].copy()
    overlap = round(cue.get('overlap', 0)*rate)
    if overlap:
        if not cue['loop'] or overlap*2 >= len(result) or b+overlap > len(samples):
            raise ValueError('loop requires a valid post-boundary sustain handle')
        # Preserve phrase period: the tail continues beyond end into the first overlap.
        # Unlike shortening overlap-add, N output samples remain N source-region samples.
        phase = np.linspace(0, 1, overlap)[:, None]
        incoming = .5-.5*np.cos(np.pi*phase)
        result[:overlap] = samples[b:b+overlap]*(1-incoming) + result[:overlap]*incoming
    if not cue['loop'] and cue.get('fade', 0):
        n = min(round(cue['fade']*rate), len(result)//2)
        envelope = .5-.5*np.cos(np.linspace(0, np.pi, n))
        result[:n] *= envelope[:, None]
        result[-n:] *= envelope[::-1, None]
    return result


def render(root, master, cue, encoding):
    source = root / master['source']
    if digest(source) != master['sha256']:
        raise ValueError('music SOURCE ASSET MODIFIED: '+master['source'])
    # Only complete masters may be converted before musical region review.
    full = cue['region'] == [0, master['duration']]
    if not full and master['review_status'] != 'reviewed':
        raise ValueError('music region needs listening review: '+master['title'])
    samples, rate = sf.read(source, dtype='float32', always_2d=True)
    if rate != encoding['sample_rate'] or samples.shape[1] != 2:
        raise ValueError('expected stereo master at configured sample rate')
    samples = edit(samples, rate, cue)
    gain_db = master['processing']['gain_db']
    samples *= 10**(gain_db/20)
    peak = float(np.max(np.abs(resample_poly(samples, 4, 1, axis=0))))
    ceiling = 10**(encoding['true_peak_ceiling_db']/20)
    if not np.isfinite(samples).all() or peak > ceiling:
        raise ValueError('music needs more static headroom; no limiter will be applied')
    destination = safe_output(root, cue['asset'].lstrip('/'))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        encoded = Path(folder)/'render.ogg'
        command = ['ffmpeg','-nostdin','-v','error','-f','f32le','-ar',str(rate),'-ac','2','-i','pipe:0',
            '-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact',
            '-c:a',encoding['codec'],'-q:a',str(encoding['quality']),str(encoded)]
        subprocess.run(command, input=samples.astype('<f4').tobytes(), check=True)
        decoded, decoded_rate = sf.read(encoded, dtype='float32', always_2d=True)
        decoded_peak = float(np.max(np.abs(resample_poly(decoded, 4, 1, axis=0))))
        if decoded_peak > ceiling or decoded_rate != rate or decoded.shape[1] != 2:
            raise ValueError('decoded Vorbis exceeds headroom or format policy')
        data = encoded.read_bytes()
    destination.write_bytes(data)
    if digest(source) != master['sha256']:
        raise ValueError('master changed during processing')
    return dict(sha256=digest(destination), duration=len(decoded)/rate, bytes=len(data),
        source=master['source'], source_sha256=master['sha256'], region=cue['region'],
        overlap=cue.get('overlap',0), gain_db=gain_db,
        true_peak_db=20*math.log10(max(1e-12,decoded_peak)), stereo=True,
        encoding=encoding, processor_sha256=digest(Path(__file__)),
        recipe_sha256=hashlib.sha256(json.dumps(dict(cue=cue,master=master,encoding=encoding),sort_keys=True).encode()).hexdigest())
