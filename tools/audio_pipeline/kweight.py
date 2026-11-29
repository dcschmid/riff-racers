#!/usr/bin/env python3
"""ITU-R BS.1770 K-weighting for the level measures of the final-lap plan (S4-29 follow-up): a high shelf (+4 dB above ~1.7 kHz, the head) and a high pass (38 Hz) in front of the mean square, so that a level is
what the ear weighs and not the plain RMS of the samples. The two filters are the BS.1770 ones for any sample rate (the bilinear form), the level is `-0.691 + 10 log10(mean square of all channels summed)`.
Not gated (the plan measures windows of 0.1 to 2 s of music, the gating of integrated loudness is ffmpeg's job in music_measure.py)."""
import numpy as np
from scipy.signal import lfilter

OFFSET_DB = -0.691


def coefficients(rate):
    """((b, a) of the shelf, (b, a) of the high pass) for `rate`."""
    g, q, fc = 3.999843853973347, 0.7071752369554196, 1681.974450955533
    k = np.tan(np.pi * fc / rate)
    vh = 10 ** (g / 20.0)
    vb = vh ** 0.499666774155
    a0 = 1.0 + k / q + k * k
    shelf_b = np.array([(vh + vb * k / q + k * k) / a0, 2.0 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0])
    shelf_a = np.array([1.0, 2.0 * (k * k - 1.0) / a0, (1.0 - k / q + k * k) / a0])
    q2, fc2 = 0.5003270373238773, 38.13547087602444
    k2 = np.tan(np.pi * fc2 / rate)
    a02 = 1.0 + k2 / q2 + k2 * k2
    high_b = np.array([1.0, -2.0, 1.0])
    high_a = np.array([1.0, 2.0 * (k2 * k2 - 1.0) / a02, (1.0 - k2 / q2 + k2 * k2) / a02])
    return (shelf_b, shelf_a), (high_b, high_a)


def power(x, rate):
    """The K-weighted instantaneous power of every sample, all channels summed (mono or [n, channels])."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    (sb, sa), (hb, ha) = coefficients(rate)
    y = lfilter(hb, ha, lfilter(sb, sa, x, axis=0), axis=0)
    return (y * y).sum(axis=1)


def lufs(p):
    """The loudness (LUFS, ungated) of a slice of K-weighted power."""
    return OFFSET_DB + 10.0 * np.log10(float(np.mean(p)) + 1e-12)
