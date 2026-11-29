#!/usr/bin/env python3
"""S4-12: measurements for the player's engine curves. Everything runs on the offline model of tools/audio_pipeline/engine_reference.py: the REAL game/core/audio/engine.lua (any
version, --engine) gives gain and pitch per 60 Hz frame, the two loop assets are rendered with exactly those controls. It is a model of the mix, not a recording of the game, and it
measures what the curves do, never whether it sounds good: that is the owner's ear.

Measurements
  steady   a grid of steady states (speed x throttle), A-weighted level of the engine alone and the slow modulation of its envelope (beating/pumping inside a steady state)
  lap      a recorded real-engine lap (tools default: the full 262 s AI lap): how the level moves while the kart drives: flutter events (a level dip that comes back), the largest level
           step per 50 ms, how much of the time the pitch sits at its cap
  source   the loop assets themselves: energy above 12 kHz (what a pitch rise of x1.8 folds back at 44.1 kHz) and the correlation of the two layers

usage: engine_tuning.py steady|lap|source [--engine PATH] [--csv FILE] [--json]
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_reference as ref  # noqa: E402

COLUMNS = 't,x,y,z,yaw,vx,vy,vz,speed,throttle,brake,grounded,airtime,surface,drifting,drift_tier,charge,boost_time,boost_strength,groove,phase'
MAXIMUM = 25.0                  # the kart's top speed the model assumes (the recorded lap's cruise cap is exactly 25.0 m/s)
SETTLE = 2.5                    # seconds a steady state is held before it is measured
WINDOW = 3.0                    # seconds measured


def a_weighting(rate):
    """IEC 61672 A-weighting as a digital filter (bilinear transform of the analogue poles/zeros)."""
    f1, f2, f3, f4 = 20.598997, 107.65265, 737.86223, 12194.217
    a1000 = 1.9997
    nums = [(2 * np.pi * f4) ** 2 * (10 ** (a1000 / 20)), 0, 0, 0, 0]
    dens = np.polymul([1, 4 * np.pi * f4, (2 * np.pi * f4) ** 2], [1, 4 * np.pi * f1, (2 * np.pi * f1) ** 2])
    dens = np.polymul(np.polymul(dens, [1, 2 * np.pi * f3]), [1, 2 * np.pi * f2])
    b, a = signal.bilinear(nums, dens, rate)
    return b, a


def level_db(audio, rate=ref.SAMPLE_RATE):
    b, a = a_weighting(rate)
    weighted = signal.lfilter(b, a, audio)
    return 20 * np.log10(max(float(np.sqrt((weighted ** 2).mean())), 1e-12))


def short_levels(audio, hop=.05, rate=ref.SAMPLE_RATE):
    """A-weighted level (dB) of consecutive windows of `hop` seconds."""
    b, a = a_weighting(rate)
    weighted = signal.lfilter(b, a, audio)
    n = int(hop * rate)
    count = len(weighted) // n
    blocks = weighted[:count * n].reshape(count, n)
    return 20 * np.log10(np.maximum(np.sqrt((blocks ** 2).mean(axis=1)), 1e-12))


def write_steady_csv(path, states):
    """Rows at 20 Hz: every state is held for SETTLE + WINDOW seconds."""
    with open(path, 'w') as out:
        out.write(COLUMNS + '\n')
        t = 0.0
        for speed_norm, throttle in states:
            for _ in range(int((SETTLE + WINDOW) * 20)):
                speed = speed_norm * MAXIMUM
                out.write(f'{t:.3f},0,.28,0,0,0,0,{speed:.4f},{speed:.4f},{throttle:.3f},0,1,0,road,0,0,0,0,0,0,racing\n')
                t += .05


def steady(engine_file, profile='standard', speeds=None, throttles=None):
    speeds = speeds or [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0, 1.1, 1.2]
    throttles = throttles or [0.0, .5, 1.0]
    states = [(s, t) for t in throttles for s in speeds]
    with tempfile.TemporaryDirectory() as tmp:
        csv = Path(tmp) / 'steady.csv'
        write_steady_csv(csv, states)
        curves = ref.control_curves(Path(engine_file), csv, 0, profile)
    audio = ref.render(curves)
    per = int((SETTLE + WINDOW) * ref.STEP)
    rows = []
    for index, (speed, throttle) in enumerate(states):
        first = index * per + int(SETTLE * ref.STEP)
        block = curves[first:first + int(WINDOW * ref.STEP)]
        samples = audio[int(first / ref.STEP * ref.SAMPLE_RATE):int((first + WINDOW * ref.STEP) / ref.STEP * ref.SAMPLE_RATE)]
        envelope = short_levels(samples, .02)
        # slow modulation of the envelope inside a steady state (beating between layers, loop-length modulation): standard deviation of the 20 ms level
        rows.append({'speed': speed, 'throttle': throttle, 'level_dba': round(level_db(samples), 2), 'modulation_db': round(float(envelope.std()), 2),
                     'low': round(float(block[:, 1].mean()), 3), 'high': round(float(block[:, 2].mean()), 3), 'pitch': round(float(block[:, 3].mean()), 3)})
    return rows


def lap(engine_file, csv, profile='standard'):
    curves = ref.control_curves(Path(engine_file), Path(csv), 0, profile)
    audio = ref.render(curves)
    levels = short_levels(audio, .05)
    steps = np.abs(np.diff(levels))
    seconds = len(curves) / ref.STEP
    # flutter: the level falls by more than 3 dB and is back within 0.6 s (a dip that is not a real change of the driving state)
    flutter = 0
    index = 0
    window = int(.6 / .05)
    while index < len(levels) - window:
        floor = levels[index:index + window].min()
        if levels[index] - floor > 3 and levels[min(index + window, len(levels) - 1)] - floor > 3:
            flutter += 1
            index += window
        else:
            index += 1
    pitch = curves[:, 3]
    return {'seconds': round(seconds, 1), 'level_dba_mean': round(float(levels.mean()), 2), 'level_dba_p5': round(float(np.percentile(levels, 5)), 2), 'level_dba_p95': round(float(np.percentile(levels, 95)), 2),
            'level_step_db_per_50ms_p95': round(float(np.percentile(steps, 95)), 2), 'level_step_db_per_50ms_max': round(float(steps.max()), 2),
            'flutter_events': int(flutter), 'flutter_per_minute': round(flutter / (seconds / 60), 2),
            'pitch_min': round(float(pitch.min()), 3), 'pitch_max': round(float(pitch.max()), 3), 'pitch_p50': round(float(np.percentile(pitch, 50)), 3),
            'share_at_pitch_cap_pct': round(100 * float((pitch >= pitch.max() - .02).mean()), 1),
            'pitch_step_max': round(float(np.abs(np.diff(pitch)).max()), 4), 'peak_dbfs': round(20 * np.log10(max(float(np.abs(audio).max()), 1e-12)), 2)}


def source():
    out = {}
    loops = {}
    for name, (path, _) in ref.LOOPS.items():
        loop, rate = sf.read(ROOT / path)
        loop = loop.mean(axis=1) if loop.ndim > 1 else loop
        spectrum = np.abs(np.fft.rfft(loop)) ** 2
        freq = np.fft.rfftfreq(len(loop), 1 / rate)
        total = spectrum.sum()
        out[name] = {'energy_above_12khz_db': round(10 * np.log10(max(spectrum[freq > 12000].sum() / total, 1e-15)), 1),
                     'energy_above_8khz_db': round(10 * np.log10(max(spectrum[freq > 8000].sum() / total, 1e-15)), 1)}
        loops[name] = loop
    low, high = loops['low'], loops['high']
    out['layer_correlation_zero_lag'] = round(float(np.corrcoef(low, high)[0, 1]), 3)
    # circular cross-correlation over every lag at once (the loops are the same length): the strongest the two layers ever line up
    a, b = low - low.mean(), high - high.mean()
    cross = np.fft.irfft(np.fft.rfft(a) * np.conj(np.fft.rfft(b)), len(a))
    out['layer_correlation_best_lag'] = round(float(np.abs(cross).max() / (np.linalg.norm(a) * np.linalg.norm(b))), 3)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('what', choices=['steady', 'lap', 'source'])
    parser.add_argument('--engine', default=str(ROOT / 'game/core/audio/engine.lua'))
    parser.add_argument('--profile', default='standard')
    parser.add_argument('--csv', default=str(ROOT / 'tests/fixtures/audio_drive_state_engine_iron_chorus.csv'))
    args = parser.parse_args(argv)
    result = steady(args.engine, args.profile) if args.what == 'steady' else lap(args.engine, args.csv, args.profile) if args.what == 'lap' else source()
    print(json.dumps(result))
    return result


if __name__ == '__main__':
    main()
