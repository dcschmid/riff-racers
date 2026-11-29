"""S4-09: the controlled export of an owner-approved cut. Deterministic, never writes a source file.

A recipe with `"synth": "approved"` is rendered here instead of by dsp.render. The owner listened to plain cuts (trim, fades, gain: S4-07 `recorded_sources.py`), so the export does
exactly that and nothing else: no band-pass, no RMS target, no saturation (dsp.render does all three to every layer it is given).

  layers[0]   source (a registered audio source), optional `member` (a zip member), `start` and `duration` in seconds
  fade_in_ms, fade_out_ms   raised-cosine fades, the same as in the cut the owner heard
  peak_db     the sample peak of the export (gain only; default -12 dBFS like the rest of the project's sounds)

Format: mono 44.1 kHz PCM16 (the format of every other processed sound effect; ffmpeg decodes and resamples, the downmix is the mean of the channels).
"""
import numpy as np
import soundfile as sf

from . import dsp

RATE = dsp.RATE


def fade(n, rising):
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, max(2, n)))
    return ramp if rising else ramp[::-1]


def render(recipe, root):
    layers = recipe['layers']
    if len(layers) != 1:
        raise ValueError('an approved export has exactly one source layer: ' + recipe['output'])
    layer = layers[0]
    x = dsp.decode(root / layer['source'], layer.get('member'))
    a = int(round(layer.get('start', 0.0) * RATE))
    n = int(round(recipe['duration'] * RATE))
    x = x[a:a + n]
    if len(x) < int(0.98 * n):
        raise ValueError('the source is shorter than the approved cut: ' + recipe['output'])
    fi, fo = int(recipe.get('fade_in_ms', 1) / 1000 * RATE), int(recipe.get('fade_out_ms', 30) / 1000 * RATE)
    x = x.copy()
    x[:fi] *= fade(fi, True)
    x[-fo:] *= fade(fo, False)
    peak = float(np.max(np.abs(x)))
    if peak < 1e-6:
        raise ValueError('the approved cut is silent: ' + recipe['output'])
    x *= 10 ** (recipe.get('peak_db', -12.0) / 20) / peak
    target = root / recipe['output']
    target.parent.mkdir(parents=True, exist_ok=True)
    sf.write(target, x, RATE, subtype='PCM_16')
    return dict(duration=len(x) / RATE, peak_db=20 * np.log10(max(1e-12, float(np.max(np.abs(x))))), rms_db=20 * np.log10(max(1e-12, float(np.sqrt(np.mean(x * x))))))
