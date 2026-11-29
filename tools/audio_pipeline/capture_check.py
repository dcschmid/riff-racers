#!/usr/bin/env python3
"""S4-38: the technical half of the audio smoke test - what a recording that went through the REAL route (OpenAL Soft -> PipeWire/Pulse -> the isolated sink `s438_test`, tools/audio_pipeline/route.py) shows,
and how it stands against the twin recording of the same scenario from OpenAL's own `wave` file driver (the project's reference path since S4-03).

    capture_check.py route DIR [--out FILE]              one route capture: signal route facts (capture.json), not silent, holes, level, balance, mono, bands
    capture_check.py twin ROUTE_DIR WAVE_DIR [--out FILE]  the two recordings of one scenario side by side: level, peaks, bands, jumps, per-30-s loudness

What is measured, and what is NOT claimed (a meter hears nothing; the listening is the owner's: audio-captures/listening-protocol.md):
  * ROUTE     the stream the game really opened (application, rate, format, resampler), the links, the isolated sink's state, the guard (default sink unchanged, owner's streams unmoved, sink removed)
  * SILENCE   the recording is not digital silence; a HOLE is an exact-zero run of 20 ms or more that sits between two stretches of continuous sound (the second either side, 80 % of it above -60 dBFS): a buffer under-run of the
              route would look like this. The wave driver cannot have one (it writes in lock step); the route can.
  * LEVEL     K-weighted loudness (ungated, BS.1770 weighting of kweight.py), sample and 4x true peak, clipped samples, loudness per 30 s block
  * BALANCE   mean channel level difference L - R (a protocol that pans left must show it) and the mono fold-down loss (L+R)/2 in LU
  * BANDS     the share of the K-weighted-free (plain) energy under 150 Hz, 150 Hz - 5 kHz and above 5 kHz. A PROXY for what a small laptop speaker can reproduce, not a measurement of a speaker.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kweight  # noqa: E402

HOLE_MIN_S = 0.020
NEIGHBOUR_S = 1.0
SOUND_DB = -60.0
BANDS = ((0, 150), (150, 5000), (5000, 24000))


def db(x):
    return -200.0 if x <= 1e-10 else float(20 * math.log10(x))


def load(path):
    x, rate = sf.read(str(path), dtype='float64', always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    return x[:, :2], rate


def sustained(x, rate, a, b, share=0.8, frame_s=0.02):
    """True if the slice x[a:b] is SOUND for at least `share` of its 20 ms frames (above SOUND_DB)."""
    n = int(frame_s * rate)
    seg = np.abs(x[a:b]).max(axis=1)
    frames = len(seg) // n
    if frames == 0:
        return False
    peaks = seg[:frames * n].reshape(frames, n).max(axis=1)
    return float((peaks > 10 ** (SOUND_DB / 20)).mean()) >= share


def holes(x, rate):
    """Exact-zero runs of HOLE_MIN_S or more inside CONTINUOUS sound: [(start_s, length_ms), ...]. Continuous = the second before and the second after the run are sound in at least 80 % of their 20 ms frames.
    A run at the start (the engine booting: a short burst at device open, then seconds of nothing) or end, in a quiet stretch or between single one-shots is not a hole."""
    silent = (np.abs(x).max(axis=1) == 0.0)
    out = []
    if not silent.any():
        return out
    edges = np.flatnonzero(np.diff(np.concatenate(([0], silent.view(np.int8), [0]))))
    n = int(NEIGHBOUR_S * rate)
    for a, b in zip(edges[0::2], edges[1::2]):
        if (b - a) / rate < HOLE_MIN_S or a < n or b + n > len(x):
            continue
        if sustained(x, rate, max(0, a - n), a) and sustained(x, rate, b, min(len(x), b + n)):
            out.append((round(a / rate, 3), round((b - a) / rate * 1000, 1)))
    return out


def true_peak(x):
    from scipy.signal import resample_poly
    return float(np.abs(resample_poly(x, 4, 1, axis=0)).max())


def band_shares(x, rate):
    """Plain energy shares (not K-weighted) of the mono fold-down per band, from one FFT of the whole file in blocks (a 2-minute file in 0.4 s blocks)."""
    mono = x.mean(axis=1)
    n = int(.4 * rate)
    window = np.hanning(n)
    total = np.zeros(n // 2 + 1)
    for i in range(0, len(mono) - n, n):
        total += np.abs(np.fft.rfft(mono[i:i + n] * window)) ** 2
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    energy = total.sum() or 1.0
    return [round(float(total[(freqs >= lo) & (freqs < hi)].sum() / energy * 100), 1) for lo, hi in BANDS]


def measure(x, rate):
    """The numbers of one recording (no route facts)."""
    seconds = len(x) / rate
    power = kweight.power(x, rate)
    block = int(30 * rate)
    blocks = [round(kweight.lufs(power[i:i + block]), 1) for i in range(0, len(power) - block // 2, block)]
    sound = np.abs(x).max(axis=1) > 10 ** (SOUND_DB / 20)
    left, right = x[:, 0], x[:, 1]
    mono_power = kweight.power(x.mean(axis=1), rate)
    loss = kweight.lufs(mono_power) - (kweight.lufs(power) - 10 * math.log10(2))
    peak = float(np.abs(x).max())
    h = holes(x, rate)
    return {'seconds': round(seconds, 1), 'rate': rate, 'sound_seconds': round(float(sound.sum()) / rate, 1), 'silent': bool(not sound.any()),
            'loudness_lufs': round(kweight.lufs(power), 1), 'sample_peak_dbfs': round(db(peak), 2), 'true_peak_dbtp': round(db(true_peak(x)), 2), 'clipped_samples': int((np.abs(x) >= .999).sum()),
            'blocks_30s_lufs': blocks, 'balance_l_minus_r_db': round(db(math.sqrt(float((left ** 2).mean()))) - db(math.sqrt(float((right ** 2).mean()))), 2),
            'mono_fold_down_loss_lu': round(float(loss), 2), 'band_share_pct': dict(zip(('below_150_hz', '150_hz_to_5_khz', 'above_5_khz'), band_shares(x, rate))),
            'holes': {'count': len(h), 'longest_ms': float(max([m for _, m in h], default=0.0)), 'first': [[float(a), float(b)] for a, b in h[:5]]}}


def tri(value):
    """'no' -> True (not muted), 'yes' -> False, anything else -> None (not recorded)."""
    value = (value or '').lower()
    return True if value == 'no' else False if value == 'yes' else None


def route_facts(directory):
    meta = json.loads((Path(directory) / 'capture.json').read_text())
    route = meta.get('route')
    return {'mode': meta.get('mode'), 'track': meta.get('track'), 'exit': meta.get('exit'), 'finished': meta.get('finished'), 'route': route}


def check_route(directory):
    directory = Path(directory)
    x, rate = load(directory / 'output.wav')
    facts = route_facts(directory)
    result = {'directory': directory.name, **facts, 'recording': measure(x, rate)}
    route = facts['route'] or {}
    stream = route.get('stream') or {}
    guard = route.get('guard') or {}
    result['checks'] = {
        'stream_seen': bool(stream),
        'stream_not_muted': tri(stream.get('mute')),
        'sink_not_muted': tri((stream.get('sink') or {}).get('mute')),
        'recording_not_silent': not result['recording']['silent'],
        'no_holes': result['recording']['holes']['count'] == 0,
        'no_clipping': result['recording']['clipped_samples'] == 0,
        'guard_ok': bool(guard.get('ok')),
        'default_sink_unchanged': bool(guard.get('default_unchanged')),
        'owner_streams_unmoved': bool(guard.get('streams_unmoved')),
        'sink_removed': bool(guard.get('sink_removed')),
        'engine_exit_ok': facts['exit'] == 0 or (facts['exit'] is None and facts['mode'] in ('music', 'musicfield')), 'scenario_finished': bool(facts['finished'])}
    # None = the capture did not record it (a capture made before the mute fields existed): listed, not counted as a failure; a recording that is not silent proves the sound arrived
    result['not_recorded'] = sorted(k for k, v in result['checks'].items() if v is None)
    result['verdict'] = 'PASS' if all(v for v in result['checks'].values() if v is not None) else 'FAIL'
    return result


def compare_twin(route_dir, wave_dir):
    route_dir, wave_dir = Path(route_dir), Path(wave_dir)
    a, ra = load(route_dir / 'output.wav')
    b, rb = load(wave_dir / 'output.wav')
    ma, mb = measure(a, ra), measure(b, rb)
    # the recordings start at different moments (the route recorder runs before the engine, the wave driver starts with the device): only long-run numbers are compared, never samples
    pairs = list(zip(ma['blocks_30s_lufs'], mb['blocks_30s_lufs']))
    block_deltas = [round(p - q, 1) for p, q in pairs if p > -70 and q > -70]
    bands = {k: round(ma['band_share_pct'][k] - mb['band_share_pct'][k], 1) for k in ma['band_share_pct']}
    result = {'route': route_dir.name, 'wave': wave_dir.name, 'route_measure': ma, 'wave_measure': mb,
              'delta': {'loudness_lu': round(ma['loudness_lufs'] - mb['loudness_lufs'], 2), 'true_peak_db': round(ma['true_peak_dbtp'] - mb['true_peak_dbtp'], 2),
                        'mono_loss_lu': round(ma['mono_fold_down_loss_lu'] - mb['mono_fold_down_loss_lu'], 2), 'balance_db': round(ma['balance_l_minus_r_db'] - mb['balance_l_minus_r_db'], 2),
                        'band_share_pct_points': bands, 'block_loudness_deltas_lu': block_deltas, 'max_block_delta_lu': max([abs(d) for d in block_deltas], default=None)}}
    # tolerances: the two recordings are two RUNS (a seeded field, but the engine timing differs a little): the long-run loudness must agree within 1 LU, the true peak within 3 dB, the bands within 5 points
    d = result['delta']
    result['checks'] = {'loudness_within_1_lu': bool(abs(d['loudness_lu']) <= 1.0), 'true_peak_within_3_db': bool(abs(d['true_peak_db']) <= 3.0),
                        'bands_within_5_points': bool(all(abs(v) <= 5.0 for v in bands.values())), 'mono_loss_within_1_lu': bool(abs(d['mono_loss_lu']) <= 1.0)}
    result['verdict'] = 'PASS' if all(result['checks'].values()) else 'FAIL'
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[1])
    sub = parser.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('route')
    r.add_argument('dir')
    r.add_argument('--out')
    t = sub.add_parser('twin')
    t.add_argument('route_dir')
    t.add_argument('wave_dir')
    t.add_argument('--out')
    args = parser.parse_args(argv)
    result = check_route(args.dir) if args.cmd == 'route' else compare_twin(args.route_dir, args.wave_dir)
    text = json.dumps(result, indent=1)
    if args.out:
        Path(args.out).write_text(text)
    print(re.sub(r'\n\s+', ' ', text)[:3000] if len(text) < 100000 else text[:3000])
    return 0 if result['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
