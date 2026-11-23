"""S4-07 follow-up: procedural crowd swells (original work: no model, no recording, no third-party source).

Why this exists: the generative model (Stable Audio 3 small-sfx) cannot make a crowd; the owner heard four settings of it and none "sounded like a crowd" (sfx-candidates/README §0.3).
A crowd is many voices. This tool builds it from its parts, deterministically:

  voices  `voices` separate throats, each a pulse train (glottal source) with its own pitch (men / women / children), a wandering pitch track and one or two vowels
          (formant filters, morphing between them), speaking in short bursts. Many voices at once turn into babble; nobody says a word.
  bed     diffuse roar: noise shaped to the same vowel formants, riding on the swell curve (what is left of a crowd at a distance).
  claps   applause: short bandpassed noise clicks at a rate that grows with the swell (only where a piece asks for it).
  room    one synthetic stadium tail (exponentially decaying filtered noise) and a distance low-pass.

A piece is a recipe (length, swell curve, number of voices, excitement, claps); a take is a recipe plus a seed plus a distance. The same inputs give the same file.
Output: 48 kHz mono PCM16 WAV in the candidate store (outside the game repository), `<id>.synth.json` next to it, and one entry per take in
docs/engineering/audio-sprint-4/crowd-synth/manifest.json (no audio in the repository). Candidates only: not heard by the author, not approved, nothing is wired into the game.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import scipy
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gaf_jobs  # noqa: E402
import gaf_preflight  # noqa: E402
import sfx_candidates  # noqa: E402

RATE = 48000
SPRINT = ROOT / 'docs/engineering/audio-sprint-4'
OUT_DIR = SPRINT / 'crowd-synth'
MANIFEST = OUT_DIR / 'manifest.json'
PEAK = 0.5                                               # -6 dBFS: S4-09 sets the runtime level; this only keeps the file clean

# classic adult vowel formants (Hz, bandwidth Hz, gain dB), rounded from the Peterson & Barney averages
VOWELS = {
    'a': ((730, 90, 0), (1090, 110, -6), (2440, 160, -12)),
    'o': ((570, 80, 0), (840, 100, -8), (2410, 150, -18)),
    'u': ((300, 70, 0), (870, 100, -14), (2240, 150, -24)),
    'e': ((530, 80, 0), (1840, 120, -8), (2480, 150, -14)),
    'ae': ((660, 90, 0), (1720, 120, -8), (2410, 150, -14)),
}
OPEN = ('a', 'o', 'ae', 'e')                             # shouts and cheers are open vowels ("yeah", "hey", "woo")

# swell curves are (seconds, level 0..1) breakpoints; claps = peak applause rate (per second); excite 0..1 raises pitch and brightness
PIECES = {
    'crowd-start': dict(seconds=3.2, curve=[(0, 0), (0.05, 0.1), (0.35, 1.0), (0.8, 0.9), (1.7, 0.45), (3.2, 0)], voices=110, excite=0.6, claps=0, gap_id='GM-AMB-06',
                        subject='a crowd erupting in one roar as the race starts, a fast swell that fades out'),
    'crowd-last-lap': dict(seconds=3.6, curve=[(0, 0.05), (1.5, 1.0), (2.0, 0.95), (3.6, 0)], voices=120, excite=0.9, claps=25, gap_id='GM-AMB-06',
                           subject='a crowd rising into excited cheering as the final lap begins, a swell that builds and fades'),
    'crowd-finish': dict(seconds=4.0, curve=[(0, 0), (0.5, 1.0), (1.9, 0.95), (4.0, 0)], voices=130, excite=1.0, claps=110, gap_id='GM-AMB-06',
                         subject='a big crowd cheering and applauding as the winner crosses the line, a long swell that fades out'),
}
# take 1 = the tribune is close enough to hear single voices, take 2 = a far stadium wash; same piece, different character for the listening
TAKES = {
    1: dict(character='tribune: single voices audible', distance=0.35, voice_share=0.3, gain=dict(voices=1.0, bed=0.35, claps=0.45)),
    2: dict(character='stadium wash: far, diffuse', distance=0.75, voice_share=0.75, gain=dict(voices=0.55, bed=1.0, claps=0.5)),
}


def seed_for(piece, take):
    return int(hashlib.sha256(('crowd-synth|%s|%d' % (piece, take)).encode()).hexdigest()[:8], 16) % 2_000_000_000


def smooth_noise(rng, n, hz):
    """Unit-variance low-passed noise: a slowly wandering value."""
    sos = signal.butter(2, hz, fs=RATE, output='sos')
    x = signal.sosfilt(sos, rng.standard_normal(n + 2000))[2000:]
    return x / (np.std(x) + 1e-12)


def swell_curve(recipe, n):
    t = np.arange(n) / RATE
    xs, ys = zip(*recipe['curve'])
    level = np.interp(t, xs, ys)
    k = int(0.06 * RATE) | 1
    return np.convolve(level, np.hanning(k) / np.hanning(k).sum(), mode='same')


def formant_bank(x, vowel, scale):
    out = np.zeros_like(x)
    for f, bw, g in VOWELS[vowel]:
        f = min(f * scale, 0.45 * RATE)
        sos = signal.butter(2, [max(40.0, f - bw * scale / 2), f + bw * scale / 2], btype='bandpass', fs=RATE, output='sos')
        out += signal.sosfilt(sos, x) * 10 ** (g / 20)
    return out


def glottal(phase):
    """Differentiated Rosenberg pulse: the source of a voiced sound, harmonics falling about 12 dB per octave."""
    p = phase % 1.0
    open_part = 0.5 * (1 - np.cos(np.pi * p / 0.5))
    close_part = np.cos(0.5 * np.pi * (p - 0.5) / 0.2)
    pulse = np.where(p < 0.5, open_part, np.where(p < 0.7, close_part, 0.0))
    return np.diff(pulse, prepend=0.0) * 40


def bursts(rng, n, level, rate):
    """Amplitude of one speaker: short bursts of speech-like length, more often where the swell is high."""
    env = np.zeros(n)
    t = -0.3
    seconds = n / RATE
    while t < seconds:
        t += rng.exponential(1.0 / rate)
        i = int(t * RATE)
        if i < 0 or i >= n or rng.random() > level[i] ** 1.2:
            continue
        length = int(np.clip(rng.lognormal(np.log(0.45), 0.45), 0.15, 1.4) * RATE)
        attack, release = int(rng.uniform(0.03, 0.07) * RATE), int(rng.uniform(0.12, 0.25) * RATE)
        shape = np.ones(length)
        a, r = min(attack, length // 2), min(release, length // 2)
        shape[:a] = np.linspace(0, 1, a)
        shape[-r:] = np.linspace(1, 0, r)
        j = min(n, i + length)
        env[i:j] = np.maximum(env[i:j], shape[:j - i] * level[i] * rng.uniform(0.5, 1.0))
    return env


def voice(rng, n, level, excite):
    kind = rng.random()
    if kind < 0.5:
        f0, scale = rng.normal(125, 18), 1.0           # men
    elif kind < 0.9:
        f0, scale = rng.normal(215, 25), 1.17          # women (shorter vocal tract: formants higher)
    else:
        f0, scale = rng.normal(300, 30), 1.3           # children
    f0 *= 1 + 0.3 * excite * rng.uniform(0.3, 1.0)     # shouting raises the pitch
    track = f0 * (1 + 0.07 * smooth_noise(rng, n, 2.0) + 0.025 * np.sin(2 * np.pi * rng.uniform(4.5, 6.5) * np.arange(n) / RATE))
    source = glottal(np.cumsum(track) / RATE) + 0.06 * rng.standard_normal(n)
    v1, v2 = rng.choice(OPEN, 2, replace=False)
    morph = 1 / (1 + np.exp(-1.5 * smooth_noise(rng, n, 1.5)))
    body = formant_bank(source, v1, scale) * (1 - morph) + formant_bank(source, v2, scale) * morph
    body += 0.9 * signal.sosfilt(signal.butter(2, 900, fs=RATE, output='sos'), source)        # chest: the low voicing below the first formant
    return body * bursts(rng, n, level, rate=1.2) * rng.uniform(0.5, 1.0)


def applause(rng, n, level, peak_rate):
    out = np.zeros(n)
    shapes = []
    for centre in (1200, 1800, 2400, 3000):
        sos = signal.butter(2, [centre * 0.7, centre * 1.3], btype='bandpass', fs=RATE, output='sos')
        burst = signal.sosfilt(sos, rng.standard_normal(int(0.02 * RATE))) * np.exp(-np.arange(int(0.02 * RATE)) / (0.004 * RATE))
        shapes.append(burst / np.max(np.abs(burst)))
    rate = peak_rate * level ** 2
    for i in np.nonzero(rng.random(n) < rate / RATE)[0]:
        s = shapes[rng.integers(len(shapes))] * rng.uniform(0.2, 1.0)
        j = min(n, i + len(s))
        out[i:j] += s[:j - i]
    return out


def room(rng, length_s=1.6):
    n = int(length_s * RATE)
    ir = signal.sosfilt(signal.butter(1, 3000, fs=RATE, output='sos'), rng.standard_normal(n)) * np.exp(-np.arange(n) / (0.28 * RATE))
    return ir / np.sqrt(np.sum(ir * ir))


def rms(x):
    return float(np.sqrt(np.mean(x * x))) + 1e-12


def render(piece, take):
    recipe, character = PIECES[piece], TAKES[take]
    rng = np.random.default_rng(seed_for(piece, take))
    n = int(recipe['seconds'] * RATE)
    level = swell_curve(recipe, n)
    count = max(8, round(recipe['voices'] * character['voice_share']))
    voices = sum(voice(rng, n, level, recipe['excite']) for _ in range(count)) / np.sqrt(count)
    surge = np.clip(1 + 0.25 * smooth_noise(rng, n, 2.5), 0.3, None)
    bed = np.zeros(n)
    for f, _bw, g in VOWELS["a"]:
        sos = signal.butter(2, [f * 0.6, f * 1.5], btype='bandpass', fs=RATE, output='sos')
        bed += signal.sosfilt(sos, rng.standard_normal(n)) * 10 ** (g / 20)
    bed += 0.7 * signal.sosfilt(signal.butter(2, [150, 500], btype='bandpass', fs=RATE, output='sos'), rng.standard_normal(n))
    bed *= np.sqrt(level) * surge
    g = character['gain']                                 # parts are balanced by RMS, so the mix does not depend on how loud a filter happens to be
    dry = g['voices'] * voices / rms(voices) + g['bed'] * bed / rms(bed)
    if recipe['claps']:
        claps = applause(rng, n, level, recipe['claps'])
        dry = dry + g['claps'] * claps / rms(claps)
    wet = signal.fftconvolve(dry, room(rng))[:n]
    mix = dry + (0.2 + 0.4 * character['distance']) * wet
    cutoff = 9000 - 6000 * character['distance']
    mix = signal.sosfilt(signal.butter(1, cutoff, fs=RATE, output='sos'), mix)
    mix = signal.sosfilt(signal.butter(2, 120, btype='highpass', fs=RATE, output='sos'), mix)
    fade = int(0.12 * RATE)
    mix[-fade:] *= np.linspace(1, 0, fade)
    return mix * (PEAK / np.max(np.abs(mix)))


def analyse(path):
    """Objective numbers that say something about voices, not just level. NOT a hearing: they cannot say it sounds like a crowd."""
    x, rate = sf.read(path)
    if x.ndim > 1:
        x = x.mean(axis=1)
    frame, hop = int(0.04 * rate), int(0.02 * rate)
    lo, hi = int(rate / 400), int(rate / 80)
    ridge = []
    for i in range(0, len(x) - frame, hop):
        w = x[i:i + frame] - x[i:i + frame].mean()
        if np.sqrt(np.mean(w * w)) < 0.2 * np.sqrt(np.mean(x * x)):
            continue
        ac = np.correlate(w, w, 'full')[frame - 1:]
        ridge.append(ac[lo:hi].max() / (ac[0] + 1e-12))
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    freqs = np.fft.rfftfreq(len(x), 1 / rate)
    return {'tonal_ridge': round(float(np.mean(ridge)), 3) if ridge else None,         # 0 = noise, 1 = a single steady voice or tone
            'centroid_hz': round(float((freqs * spec).sum() / spec.sum())),
            'bright_share': round(float(spec[freqs > 4000].sum() / spec.sum()), 3)}


def store_root():
    return gaf_jobs.default_root(gaf_jobs.GAF_DEFAULT.expanduser())


def run(root):
    entries = []
    script_sha = gaf_preflight.sha256(Path(__file__))
    for piece, recipe in PIECES.items():
        for take, character in TAKES.items():
            cid = '%s-t%d' % (piece, take)
            folder = Path(root) / 'candidates/crowd-synth' / cid
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / (cid + '.wav')
            sf.write(path, render(piece, take), RATE, subtype='PCM_16')
            measured = gaf_jobs.gaf_smoke.measure_wav(path)
            metrics, flags = sfx_candidates.screen(path, recipe['seconds'], 'one_shot', swell=True, max_length_s=4.0)
            entry = {'candidate_id': cid, 'piece': piece, 'take': take, 'gap_id': recipe['gap_id'], 'subject': recipe['subject'], 'character': character['character'],
                     'generator': 'procedural (crowd_synth.py, no model, no recording)', 'seed': seed_for(piece, take), 'voices': max(8, round(recipe['voices'] * character['voice_share'])), 'excite': recipe['excite'],
                     'claps_per_s': recipe['claps'], 'distance': character['distance'], 'file': 'candidates/crowd-synth/%s/%s.wav' % (cid, cid),
                     'sha256': gaf_preflight.sha256(path), 'format': '48000 Hz mono PCM16', 'duration_s': measured.get('duration_s', metrics['duration_s']),
                     'integrated_lufs': measured.get('integrated_lufs'), 'true_peak_dbtp': measured.get('true_peak_dbtp'),
                     'screen': metrics, 'screen_flags': flags, 'voice_analysis': analyse(path),
                     'script_sha256': script_sha, 'numpy': np.__version__, 'scipy': scipy.__version__,
                     'listening': 'pending', 'approved': False, 'license_stage': 'ORIGINAL (own synthesis, no third-party source); the CC0 dedication follows the project convention for dsp.py/skid.py outputs and is recorded at adoption'}
            (folder / (cid + '.synth.json')).write_text(json.dumps(entry, indent=1, sort_keys=True) + '\n')
            entries.append(entry)
    return entries


def write_manifest(entries):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps({'schema': 'rr-crowd-synth/1', 'note': 'Procedural crowd candidates. No audio in this repository; files live in the candidate store. Not heard by the author, not approved.', 'takes': entries}, indent=1, sort_keys=True) + '\n')


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--root', default=None, help='candidate store (default: <gaf>/output/riff-racers-s4, or $RR_GAF_ROOT)')
    ap.add_argument('--no-manifest', action='store_true')
    args = ap.parse_args(argv)
    entries = run(Path(args.root) if args.root else store_root())
    if not args.no_manifest:
        write_manifest(entries)
    for e in entries:
        print('%-18s %5.2fs %6s LUFS  ridge %-5s centroid %5s Hz  flags: %s' % (e['candidate_id'], e['duration_s'], e['integrated_lufs'], e['voice_analysis']['tonal_ridge'], e['voice_analysis']['centroid_hz'], '; '.join(e['screen_flags']) or '-'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
