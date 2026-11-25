#!/usr/bin/env python3
"""S4-24: a hall tail rendered ahead of time (the game has no runtime reverb: see docs/engineering/audio-sprint-4/08-metal-world-soundscapes.md, section 13).

Defold 1.14.1's `sound` module has no effect, filter or reverb (the dev line AUDIO_API prints the module's functions in the real engine; `.sound` components have gain, pan and speed only). A hall can
therefore only be part of a FILE. This tool renders it offline, deterministically, from a project sound that already exists (CC0, approved) and a synthetic impulse response of its own:

  impulse response   a pre-delay, eight early reflections and a late tail of seeded Gaussian noise in four octave-ish bands, every band decaying with its own reverberation time (the low bands longest, the
                     high bands shortest: a stone hall swallows highs first). Nothing in it is sampled from a recording.
  render             y = dry + wet * (x * ir); the dry sound is kept in full (the onset stays what it was) and the tail is added under it at `wet` (a gentle one: the tail starts 12 dB under the sound)
  candidate          trimmed to the length of an accent, a raised-cosine fade at the end, a static gain to the project's accent level; mono 48 kHz PCM16 in the candidate store, outside the repository

  hall_render.py build   [--store DIR]    render the candidates, measure them (LUFS, peak, the time the tail needs to fall 30 dB under the peak), write docs/engineering/audio-sprint-4/cathedral-hall/manifest.json
  hall_render.py verify  [--store DIR]    re-render and compare the SHA-256 of every candidate with the manifest

Candidates only: `listening` stays `pending`, `approved` false, nothing here touches the game.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gaf_jobs  # noqa: E402

RATE = 48000
OUT_DIR = ROOT / 'docs/engineering/audio-sprint-4/cathedral-hall'
MANIFEST = OUT_DIR / 'manifest.json'
# (name, project sound the dry part comes from, reverberation time of the 500 Hz band in s, wet level in dB re the dry sound, length of the candidate in s, fade-out in s, why)
VARIANTS = [
    dict(id='hall-clank-r1', source='assets/audio/processed/worlds/iron_chorus/metal_clank.wav', source_sound='metal_clank / mw_metal_clank', rt60=1.6, wet_db=-12.0, length=1.6, fade_out=0.45,
         note='the existing metal clank (0.5 s) in a small stone hall: a tail of about a second and a half'),
    dict(id='hall-clank-r2', source='assets/audio/processed/worlds/iron_chorus/metal_clank.wav', source_sound='metal_clank / mw_metal_clank', rt60=3.0, wet_db=-12.0, length=2.4, fade_out=0.7,
         note='the same clank in a cathedral: a tail of about three seconds, cut at 2.4 s'),
    dict(id='hall-clank-r3', source='assets/audio/processed/worlds/iron_chorus/metal_clank.wav', source_sound='metal_clank / mw_metal_clank', rt60=3.0, wet_db=-18.0, length=2.4, fade_out=0.7,
         note='the same cathedral tail, 6 dB lower under the clank: the room is there, the clank stays a clank'),
]
BAND_FACTORS = ((125, 1.35), (500, 1.0), (2000, 0.65), (6000, 0.35))                # reverberation time of a band as a multiple of the 500 Hz one
PREDELAY_S = 0.025
SEED = 24


def impulse_response(rt60, rate=RATE):
    """A synthetic hall: pre-delay, early reflections, a late tail in four bands with their own decay. Unit energy."""
    rng = np.random.default_rng(SEED)
    n = int(rate * (PREDELAY_S + 1.3 * rt60))
    ir = np.zeros(n)
    t = np.arange(n) / rate
    # early reflections: eight taps in the first 60 ms
    for k, ms in enumerate((8, 13, 19, 27, 34, 43, 51, 60)):
        i = int(rate * (PREDELAY_S + ms / 1000.0))
        if i < n:
            ir[i] += (-1) ** k * 0.6 * math.exp(-ms / 40.0)
    late = np.zeros(n)
    for centre, factor in BAND_FACTORS:
        noise = rng.standard_normal(n)
        lo, hi = centre / math.sqrt(2), min(centre * math.sqrt(2), rate / 2 * 0.95)
        sos = signal.butter(2, [lo / (rate / 2), hi / (rate / 2)], 'band', output='sos')
        band = signal.sosfilt(sos, noise)
        band /= np.sqrt(np.mean(band ** 2)) + 1e-12
        env = np.exp(-6.9078 * np.maximum(0.0, t - PREDELAY_S) / (rt60 * factor))                 # -60 dB at the band's own reverberation time
        late += band * env
    late[t < PREDELAY_S + 0.020] *= np.clip((t[t < PREDELAY_S + 0.020] - PREDELAY_S) / 0.020, 0, 1)    # the tail builds up over 20 ms after the first reflections
    ir += 0.35 * late / np.sqrt(len(BAND_FACTORS))
    return ir / np.sqrt(np.sum(ir ** 2))


def render(variant, root=ROOT):
    x, rate = sf.read(str(Path(root) / variant['source']))
    x = x if x.ndim == 1 else x.mean(axis=1)
    if rate != RATE:
        x = signal.resample_poly(x, RATE, rate)
    ir = impulse_response(variant['rt60'])
    wet = signal.fftconvolve(x, ir)[:int(RATE * variant['length'])]
    dry = np.zeros_like(wet)
    dry[:len(x)] = x[:len(wet)]
    # wet level: the loudest short stretch of the wet part sits wet_db under the loudest of the dry part
    block = int(0.02 * RATE)

    def peak_rms(v):
        return max(float(np.sqrt(np.mean(v[i:i + block] ** 2))) for i in range(0, len(v) - block, block // 2))
    gain = 10 ** (variant['wet_db'] / 20) * peak_rms(dry) / (peak_rms(wet) + 1e-12)
    y = dry + gain * wet
    fade = int(RATE * variant['fade_out'])
    y[-fade:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade))
    y *= 10 ** (-12.0 / 20) / float(np.max(np.abs(y)))                                 # the project's processed effects peak at -12 dBFS
    return y


def tail_time(y, rate=RATE, fall_db=30.0):
    """Seconds from the peak of a 20 ms RMS envelope until it has fallen `fall_db` under it for good (the last time it was above)."""
    block = int(0.02 * rate)
    env = np.array([20 * np.log10(np.sqrt(np.mean(y[i:i + block] ** 2)) + 1e-9) for i in range(0, len(y) - block, block)])
    peak = int(env.argmax())
    above = [i for i in range(peak, len(env)) if env[i] > env[peak] - fall_db]
    return round((above[-1] - peak + 1) * block / rate, 2)


def lufs(path):
    import re
    err = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(path), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', err)
    return float(i[-1]) if i else None


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def store_root():
    return gaf_jobs.default_root(gaf_jobs.GAF_DEFAULT.expanduser())


def build(root):
    out_dir = Path(root) / 'candidates/cathedral-hall'
    out_dir.mkdir(parents=True, exist_ok=True)
    source_cache = {}
    entries = []
    for v in VARIANTS:
        y = render(v)
        path = out_dir / (v['id'] + '.wav')
        sf.write(str(path), y, RATE, subtype='PCM_16')
        dry, _ = sf.read(str(ROOT / v['source']))
        entries.append({**v, 'file': 'candidates/cathedral-hall/%s.wav' % v['id'], 'sha256': sha256(path), 'format': '48000 Hz 1 ch PCM16', 'duration_s': round(len(y) / RATE, 2),
                        'integrated_lufs': lufs(path), 'sample_peak_db': round(20 * math.log10(float(np.max(np.abs(y)))), 1), 'tail_30db_s': tail_time(y),
                        'source_tail_30db_s': tail_time(dry if dry.ndim == 1 else dry.mean(axis=1), 44100) if v['source'] not in source_cache else source_cache[v['source']],
                        'source_sha256': sha256(ROOT / v['source']), 'ir_seed': SEED, 'ir_bands_hz_and_rt_factor': [list(b) for b in BAND_FACTORS], 'predelay_s': PREDELAY_S,
                        'owner_heard': None, 'listening': 'pending', 'approved': False, 'license': 'derived from a CC0 project sound (L36 / Kenney L32 as the clank has it) and an impulse response of our own: no recording'})
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps({'schema': 'rr-cathedral-hall/1', 'rate': RATE, 'candidates': entries}, indent=1, sort_keys=True) + '\n')
    return entries


def verify(root):
    errors = []
    doc = json.loads(MANIFEST.read_text())
    for e in doc['candidates']:
        v = next(x for x in VARIANTS if x['id'] == e['id'])
        if sha256(ROOT / v['source']) != e['source_sha256']:
            errors.append('%s: the source sound changed' % e['id'])
        if e.get('approved') is not False or e.get('owner_heard') is not None:
            errors.append('%s: only the quality gate may approve a candidate' % e['id'])
        path = Path(root) / e['file']
        if path.exists():
            import tempfile
            with tempfile.TemporaryDirectory() as tmp:
                again = Path(tmp) / 'again.wav'
                sf.write(str(again), render(v), RATE, subtype='PCM_16')
                if sha256(again) != e['sha256']:
                    errors.append('%s: renders to a different file than the manifest says' % e['id'])
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('command', choices=['build', 'verify'])
    ap.add_argument('--store', default=None)
    args = ap.parse_args(argv)
    root = Path(args.store) if args.store else store_root()
    if args.command == 'build':
        for e in build(root):
            print('%-14s %.2fs %6.1f LUFS peak %.1f dBFS tail(-30 dB) %.2fs (the clank alone %.2fs)' % (e['id'], e['duration_s'], e['integrated_lufs'] or 0, e['sample_peak_db'], e['tail_30db_s'], e['source_tail_30db_s']))
        return 0
    errors = verify(root)
    for e in errors:
        print('ERROR:', e, file=sys.stderr)
    print('hall verify: %s' % ('PASS' if not errors else 'FAIL'))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
