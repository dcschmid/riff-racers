"""Synthesized tyre and brake sounds (original, CC0): the squeal of a locked tyre, the sizzle of a hot brake disc and the chirp at the moment a wheel locks.

A recipe with `"synth": "skid"` is rendered here instead of by dsp.render (no recorded source is needed, `layers` stays empty); `kind` picks the sound:

  squeal   a loop: a howling tone (a base pitch that wanders and wobbles, with harmonics) in stick-slip amplitude modulation over bandpassed rubber noise.
           `base` the pitch in Hz, `wobble` the share of the pitch that wanders, `slip` the stick-slip rate in Hz, `noise` / `noise_low` / `noise_high` the scrub.
  sizzle   a loop: a quiet high hiss with sparse crackle ticks, like a glowing disc cooling in the airstream. `ticks` per second, `hiss` the level.
  chirp    a short one-shot: a falling squeak with a rubbery burst, played when a wheel locks. `base` the start pitch, `fall` the ratio it falls to.

Deterministic (seeded generators), 44.1 kHz mono PCM16 like every other output of the pipeline. Loops are exactly periodic in their tonal part and crossfade the noise
over `crossfade` seconds, so they repeat without a seam.
"""
import numpy as np
import soundfile as sf
from scipy import signal

RATE = 44100


def band(x, low, high):
    return signal.sosfilt(signal.butter(2, [low, high], btype='bandpass', fs=RATE, output='sos'), x)


def seam(x, n):
    """Overlap the tail into the head inside a raised-cosine crossfade of n samples."""
    ramp = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
    return np.concatenate((x[-n:] * (1 - ramp) + x[:n] * ramp, x[n:-n]))


def periodic_phase(freq):
    """Phase of a frequency curve that is periodic over its length: scaled so the phase gains a whole number of turns."""
    cycles = np.sum(freq) / RATE
    freq = freq * (max(1, round(cycles)) / cycles)
    return 2 * np.pi * np.cumsum(freq) / RATE


def squeal(recipe):
    n = int(recipe['duration'] * RATE)
    m = int(recipe.get('crossfade', .08) * RATE)
    rng = np.random.default_rng(recipe.get('seed', 11))
    t = np.arange(n) / RATE
    d = recipe['duration']
    wander = recipe.get('wobble', .05)
    freq = recipe['base'] * (1 + wander * np.sin(2 * np.pi * 2 * t / d + 1.1) + .5 * wander * np.sin(2 * np.pi * 5 * t / d + 2.3) + .25 * wander * np.sin(2 * np.pi * 11 * t / d))
    phase = periodic_phase(freq)
    tone = np.sin(phase) + .55 * np.sin(2 * phase + .7) + .30 * np.sin(3 * phase + 1.9) + .13 * np.sin(5 * phase + .4)
    slip_hz = round(recipe.get('slip', 31) * d) / d                                  # a whole number of stick-slip cycles per loop
    stick = 1 + .38 * np.sin(2 * np.pi * slip_hz * t) + .12 * np.sin(2 * np.pi * 2 * slip_hz * t + .9)
    swell = 1 + .25 * np.sin(2 * np.pi * 3 * t / d + .5)
    tone = np.tile(tone * stick * swell, 2)[:n + m]
    scrub = band(rng.normal(0, 1, n + m), recipe.get('noise_low', 1100), recipe.get('noise_high', 6500))
    scrub *= 1 + .3 * np.sin(2 * np.pi * np.arange(n + m) / RATE * 17)
    out = tone / np.max(np.abs(tone)) * .55 + scrub / np.max(np.abs(scrub)) * recipe.get('noise', .5)
    out = np.tanh(out * 1.7)
    return seam(out, m)


def sizzle(recipe):
    n = int(recipe['duration'] * RATE)
    m = int(recipe.get('crossfade', .1) * RATE)
    rng = np.random.default_rng(recipe.get('seed', 13))
    total = n + m
    hiss = band(rng.normal(0, 1, total), 3800, 11000)
    hiss = hiss / np.max(np.abs(hiss)) * recipe.get('hiss', .25)
    hiss *= 1 + .35 * np.sin(2 * np.pi * np.arange(total) / RATE * 6.3 + .4)
    ticks = np.zeros(total)
    count = int(recipe.get('ticks', 38) * total / RATE)
    at = rng.integers(0, total, count)
    ticks[at] = rng.exponential(1.0, count) ** 1.4
    click = np.exp(-np.arange(int(.004 * RATE)) / (.0009 * RATE)) * np.sin(2 * np.pi * 4200 * np.arange(int(.004 * RATE)) / RATE)
    ticks = band(signal.fftconvolve(ticks, click)[:total], 2600, 9000)
    ticks = ticks / max(np.max(np.abs(ticks)), 1e-6) * recipe.get('tick_level', .6)
    low = band(rng.normal(0, 1, total), 300, 900)                                        # a faint metallic body under the hiss
    out = hiss + ticks + low / max(np.max(np.abs(low)), 1e-6) * .06
    out = np.tanh(out * 1.4)
    return seam(out, m)


def chirp(recipe):
    n = int(recipe['duration'] * RATE)
    t = np.arange(n) / RATE
    d = recipe['duration']
    rng = np.random.default_rng(recipe.get('seed', 17))
    fall = recipe.get('fall', .62)
    freq = recipe['base'] * (fall + (1 - fall) * np.exp(-t / (d * .35)))
    phase = 2 * np.pi * np.cumsum(freq) / RATE
    tone = np.sin(phase) + .5 * np.sin(2 * phase + .6) + .22 * np.sin(3 * phase + 1.4)
    envelope = (1 - np.exp(-t * 700)) * np.exp(-t / (d * .32))
    burst = band(rng.normal(0, 1, n), 1500, 6500) * np.exp(-t / .05)
    out = tone * envelope * .6 + burst / max(np.max(np.abs(burst)), 1e-6) * .45 * (1 - np.exp(-t * 900))
    return np.tanh(out * 1.5)


KINDS = {'squeal': squeal, 'sizzle': sizzle, 'chirp': chirp}


def render(recipe, root):
    out = KINDS[recipe['kind']](recipe)
    if recipe['kind'] == 'chirp':
        b = min(int(.07 * RATE), len(out) // 4)
        out[-b:] *= np.linspace(1, 0, b)
    peak = np.max(np.abs(out))
    ceiling = 10 ** (recipe.get('peak_db', -12) / 20)
    if peak > ceiling:
        out *= ceiling / peak
    target = root / recipe['output']
    target.parent.mkdir(parents=True, exist_ok=True)
    sf.write(target, out, RATE, subtype='PCM_16')
    return dict(duration=len(out) / RATE, peak_db=20 * np.log10(max(1e-12, np.max(np.abs(out)))), rms_db=20 * np.log10(max(1e-12, np.sqrt(np.mean(out * out)))))
