"""A synthesized church bell (original, CC0): inharmonic partials with their own decay times, a slight beating pair on the prime and a short strike transient.

A recipe with `"synth": "bell"` is rendered here instead of by dsp.render (the recorded sources need no layers): `base` is the prime in Hz, `partials` a list of
[ratio to the prime, gain, decay seconds]. Deterministic (a seeded generator for the strike), 44.1 kHz mono PCM16, like every other output of the pipeline.
"""
import numpy as np
import soundfile as sf
from scipy import signal

RATE = 44100


def render(recipe, root):
    n = int(recipe['duration'] * RATE)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    base = recipe['base']
    for ratio, gain, decay in recipe['partials']:
        hz = base * ratio
        envelope = (1 - np.exp(-t * 900)) * np.exp(-t / decay)
        wave = np.sin(2 * np.pi * hz * t)
        if ratio == 1.0:                                  # the prime beats a little against a detuned twin, like a cast bell
            wave = .6 * wave + .4 * np.sin(2 * np.pi * (hz + .9) * t)
        out += gain * envelope * wave
    strike = np.random.default_rng(recipe.get('seed', 7)).normal(0, 1, n) * np.exp(-t * 90)
    strike = signal.sosfilt(signal.butter(2, [recipe.get('strike_low', 600), recipe.get('strike_high', 4200)], btype='bandpass', fs=RATE, output='sos'), strike)
    out += strike * recipe.get('strike', .25)
    out = np.tanh(out * .9) / .9
    b = min(int(.35 * RATE), n // 4)
    out[-b:] *= np.linspace(1, 0, b)
    peak = np.max(np.abs(out))
    ceiling = 10 ** (recipe.get('peak_db', -10) / 20)
    if peak > ceiling:
        out *= ceiling / peak
    target = root / recipe['output']
    target.parent.mkdir(parents=True, exist_ok=True)
    sf.write(target, out, RATE, subtype='PCM_16')
    return dict(duration=len(out) / RATE, peak_db=20 * np.log10(max(1e-12, np.max(np.abs(out)))), rms_db=20 * np.log10(max(1e-12, np.sqrt(np.mean(out * out)))))
