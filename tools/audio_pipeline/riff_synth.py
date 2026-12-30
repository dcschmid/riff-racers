"""SOUND-01: instruments and natural sounds computed from physical models: electric guitar, drums, metal bodies, wind, water, fire. No samples, no generator model.

Every function is deterministic (each part has its own seed), so a recipe always gives the same bytes. The sounds themselves are put together in riff_voices.py.
"""
import numpy as np
from scipy.signal import lfilter, butter, sosfilt, resample_poly, iirpeak, fftconvolve
SR = 44100
def rng(s): return np.random.default_rng(s)
def bp(x, lo, hi, o=2, sr=SR): return sosfilt(butter(o, [lo, hi], 'band', fs=sr, output='sos'), x)
def lp(x, f, o=2, sr=SR): return sosfilt(butter(o, f, 'low', fs=sr, output='sos'), x)
def hp(x, f, o=2, sr=SR): return sosfilt(butter(o, f, 'high', fs=sr, output='sos'), x)
def peak(x, f, q, db, sr=SR):                                       # RBJ peaking filter
    a = 10 ** (db / 40); w = 2 * np.pi * f / sr; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * a, -2 * c, 1 - al * a]); d = np.array([1 + al / a, -2 * c, 1 - al / a]); return lfilter(b / d[0], d / d[0], x)
def env(n, a, d, sr=SR): t = np.arange(n) / sr; return np.minimum(1, t / max(a, 1e-5)) * np.exp(-np.maximum(0, t - a) / d)
def string(f, dur, r, sustain=.9985, bright=.5, pick=.17, mute=0.0, bend=None):
    """Karplus-Strong string: a pick displacement (noise shaped by the pick position) runs through a damped delay line. mute > 0: palm of the hand on the bridge."""
    n = int(dur * SR); per = SR / f; N = int(per - .5); frac = per - .5 - N
    burst = r.uniform(-1, 1, N); burst = lfilter([1 - .55 * bright, 0], [1, -.55 * bright], burst) if bright < 1 else burst
    x = np.zeros(n); x[:N] = burst; k = max(1, int(pick * N)); x[k:] -= .9 * x[:-k].copy() if k < n else 0
    s = .5 - .45 * bright + .25 * mute; g = sustain - .035 * mute
    a = np.zeros(N + 3); a[0] = 1; c = np.convolve([1 - s, s], [1 - frac, frac]); a[N:N + 3] -= g * c
    return lfilter([1], a, x)
def amp(x, gain=38, bass=9, mid=0, treble=-3, dark=1.0):
    """High gain amplifier: tight low end before the distortion, two clipping stages at four times the rate, tone controls, and a 4x12 cabinet."""
    x = x / (np.max(np.abs(x)) + 1e-9); x = hp(x, 60, 1); x = peak(x, 160, .8, 7); x = peak(x, 800, .8, 2)
    y = resample_poly(x, 4, 1); y = np.tanh(gain * .22 * y + .12) - np.tanh(.12); y = hp(y, 70, 1, SR * 4); y = np.tanh(3.2 * y); y = resample_poly(y, 1, 4)[:len(x)]
    y = peak(y, 125, .7, bass); y = peak(y, 260, .8, .45 * bass); y = peak(y, 480, .9, mid); y = peak(y, 1900, .7, treble)
    y = lp(y, 4600 * dark, 4); y = hp(y, 65, 2); return y
def guitar(notes, dur, seed, mute=0.0, gain=38, strum=.007, sustain=.9988, vib=0, **k):
    """Two players: the same chord twice with their own timing and tuning (double tracking), summed."""
    out = np.zeros(int(dur * SR))
    for p in range(2):
        r = rng(seed * 10 + p); s = np.zeros(int(dur * SR))
        for i, f in enumerate(notes):
            at = int((strum * i + r.uniform(0, .004)) * SR); q = string(f * 2 ** (r.uniform(-4, 4) / 1200), dur - at / SR, r, sustain=sustain, bright=.62 - .22 * mute, mute=mute); s[at:at + len(q)] += q[:len(s) - at] * (1 - .08 * i)
        if vib: t = np.arange(len(s)) / SR; pos = np.arange(len(s)) + vib * np.sin(2 * np.pi * 5.6 * t) * np.minimum(1, t / .25); s = np.interp(pos, np.arange(len(s)), s)
        out += amp(s, gain * (1 + .08 * p), dark=1 - .06 * p, **k)
    # what the player does with the string: it rings out, or the palm stops it; and never a hard end
    n = len(out); t = np.arange(n) / SR; ring = .055 + 1.6 * (1 - mute) ** 2.2; e = np.exp(-np.maximum(0, t - .02) / ring); m = min(n, int((.05 + .1 * (1 - mute)) * SR)); e[-m:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, m))
    return out / 2 * e
def power(f): return [f, f * 1.4983, f * 2]
# drums
def kick(seed, dur=.35, f=52): 
    n = int(dur * SR); t = np.arange(n) / SR; r = rng(seed); ph = 2 * np.pi * np.cumsum(f + 130 * np.exp(-t / .018)) / SR
    return np.tanh(1.8 * np.sin(ph) * np.exp(-t / .11)) + .35 * bp(r.normal(0, 1, n), 2500, 6500) * np.exp(-t / .006)
def snare(seed, dur=.4):
    n = int(dur * SR); t = np.arange(n) / SR; r = rng(seed); shell = sum(a * np.sin(2 * np.pi * f * t * (1 + .02 * np.exp(-t / .02))) * np.exp(-t / d) for f, a, d in ((186, 1, .07), (331, .6, .05), (540, .25, .03)))
    wires = hp(bp(r.normal(0, 1, n), 1400, 9500), 1200) * (np.exp(-t / .085) * .9 + .5 * np.exp(-t / .012)); return np.tanh(1.3 * (shell * .8 + wires))
def cymbal(seed, dur=2.2, d=.75, kind='crash'):
    """Hundreds of inharmonic modes of a metal plate, the high ones die first, plus the stick."""
    n = int(dur * SR); t = np.arange(n) / SR; r = rng(seed); out = np.zeros(n); m = 260 if kind == 'crash' else 150; lo, hi = (330, 13500) if kind == 'crash' else (2400, 15000)
    for f in np.sort(lo * (hi / lo) ** (r.uniform(0, 1, m) ** .75)): out += r.uniform(.3, 1) * (f / lo) ** -.12 * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t / (d * (2200 / (f + 900)) ** .55)) * (1 - np.exp(-t / (.004 + .02 * r.uniform(0, 1))))
    out /= np.sqrt(m) * .5; return out + .5 * hp(r.normal(0, 1, n), 5000) * np.exp(-t / .012)
def stick(seed, f=1650, dur=.16):
    """Two drum sticks struck together: short wooden modes."""
    n = int(dur * SR); t = np.arange(n) / SR; r = rng(seed)
    return sum(a * np.sin(2 * np.pi * f * q * t + r.uniform(0, 1)) * np.exp(-t / d) for q, a, d in ((1, 1, .018), (1.52, .7, .013), (2.31, .45, .009), (3.6, .3, .005))) + .5 * bp(r.normal(0, 1, n), 1800, 7000) * np.exp(-t / .003)
def tom(seed, f=98, dur=.5):
    n = int(dur * SR); t = np.arange(n) / SR; r = rng(seed); ph = 2 * np.pi * np.cumsum(f * (1 + .5 * np.exp(-t / .03))) / SR
    return np.sin(ph) * np.exp(-t / .16) + .3 * np.sin(1.59 * ph) * np.exp(-t / .07) + .3 * bp(r.normal(0, 1, n), 900, 4000) * np.exp(-t / .007)
def room(x, seed=5, d=.22, wet=.16, tail=.5):                       # a small hall so that dry parts sit in one place
    n = int(tail * SR); r = rng(seed); ir = lp(r.normal(0, 1, n), 5200) * np.exp(-np.arange(n) / SR / d); ir /= np.sqrt((ir ** 2).sum()); y = np.concatenate([x, np.zeros(n)]); w = fftconvolve(x, ir); y[:len(w)] += wet * w; return y
def mix(dur, *parts):
    out = np.zeros(int(dur * SR))
    for at, g, x in parts:
        i = int(at * SR); m = min(len(x), len(out) - i); y = x[:m] / (np.max(np.abs(x)) + 1e-9); k = min(m, int(.03 * SR)); y = y.copy(); y[-k:] *= np.linspace(1, 0, k); out[i:i + m] += g * y
    return out
def finish(x, dur=None, fade=.08, pk=-3):
    if dur: x = x[:int(dur * SR)]
    n = min(len(x), int(fade * SR)); x = x.copy(); x[-n:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, n)); x[:32] *= np.linspace(0, 1, 32); return x / (np.max(np.abs(x)) + 1e-9) * 10 ** (pk / 20)

# ---- machine and nature sounds
def smooth(r, n, hz, sr=SR):                                          # slow random curve between 0 and 1 (about `hz` changes per second)
    k = max(4, int(n / sr * hz) + 4); return np.clip(np.interp(np.arange(n) / sr * hz, np.arange(k), lp3(r.uniform(0, 1, k))), 0, 1)
def lp3(v): return np.convolve(np.pad(v, 1, 'edge'), [.25, .5, .25], 'valid')
def loop(x, cross=.35):                                              # seamless loop: the end is faded into the beginning (equal power)
    c = int(cross * SR); a = x[:len(x) - c].copy(); w = np.linspace(0, np.pi / 2, c); a[:c] = a[:c] * np.sin(w) + x[-c:] * np.cos(w); return a
def moving(x, f, q, sr=SR, block=256):                               # band filter whose centre moves (f: array per sample)
    y = np.zeros(len(x)); z = np.zeros(2)
    for i in range(0, len(x), block):
        w = 2 * np.pi * f[i] / sr; al = np.sin(w) / (2 * q); b = np.array([al, 0, -al]) / (1 + al); a = np.array([1, -2 * np.cos(w) / (1 + al), (1 - al) / (1 + al)]); y[i:i + block], z = lfilter(b, a, x[i:i + block], zi=z)
    return y
def modes(x, r, lo, hi, m, q):                                       # a metal body: many fixed resonances excited by x
    out = np.zeros(len(x))
    for f in lo * (hi / lo) ** np.sort(r.uniform(0, 1, m)): b, a = iirpeak(f, q * r.uniform(.6, 1.4), fs=SR); out += r.uniform(.4, 1) * lfilter(b, a, x)
    return out
def bubbles(n, r, count, lo=500, hi=3200, spread=.25):               # water: air bubbles ring with a rising tone (Minnaert)
    out = np.zeros(n)
    for _ in range(count):
        at = int(min(.9, r.exponential(spread)) * n); d = r.uniform(.003, .015); m = min(n - at, int(d * 6 * SR)); t = np.arange(m) / SR; f = lo * (hi / lo) ** r.uniform(0, 1); out[at:at + m] += r.uniform(.2, 1) * np.sin(2 * np.pi * f * t * (1 + t / d * .025)) * np.exp(-t / d) * np.minimum(1, t / .001)
    return out
def drops(n, r, rate, lo, hi, d=.004):                               # rain: single drops on a hard road, each a short click with its own colour
    out = np.zeros(n + 2000); m = int(rate * n / SR); at = r.integers(0, n, m); g = r.pareto(2.2, m) + .15; size = 400; t = np.arange(size) / SR
    for c in range(24):
        f = lo * (hi / lo) ** (c / 23); click = np.sin(2 * np.pi * f * t) * np.exp(-t / (d * r.uniform(.5, 1.5))); imp = np.zeros(n + 2000); s = np.arange(c, m, 24); np.add.at(imp, at[s], np.minimum(g[s], 6)); out += fftconvolve(imp, click)[:len(out)]
    return out[:n]


def noise(seconds, seed): return rng(seed).normal(0, 1, int(seconds * SR))
def unit(x): return x / (np.std(x) + 1e-9)
def brown(seconds, seed): return hp(lfilter([1], [1, -.995], noise(seconds, seed)), 30)
