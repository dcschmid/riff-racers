#!/usr/bin/env python3
"""S4-17: listening files for the drift loop, before and after, from the real series of a lap.

`tests/audio_slide.lua` writes, with `SLIDE_DUMP=<file>`, one row per frame of a real AI lap on Iron Chorus (the real emitters on the real voice service): the kart's drift button, speed, slide and tier, the
level and pitch the OLD emitter set for the drift loop (its own formula: a switch on the button, 0.4 + 0.1 per tier, cut at the end), the level and pitch the NEW emitter set, and the level and pitch of the
tyre squeal (tyres.lua, which this package did not change). This tool plays the registered loops (`drift_loop`, `tyre_skid`) through those curves:

    drift-old.wav   the old emitter's drift loop + the squeal
    drift-new.wav   the new emitter's drift loop + the squeal

A MODEL, not a game recording: the Defold mixer, the engine, the other sounds and the group levels are missing, and a level is held per frame (60 Hz) with a linear ramp between frames. The sound gain of
each loop is the registry's (`sounds.json`); both files are brought up by the SAME amount (so that the louder one peaks at -3 dBFS), which keeps the difference between them. Also printed: the peaks and the biggest change of a level between two frames.

    drift_reference.py build/audio-evidence-s417/iron_chorus_lap.csv build/audio-evidence-s417 [--from 5 --to 45]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
RATE = 44100


def load(path):
    with open(path, newline='') as handle:
        rows = list(csv.DictReader(handle))
    return {key: np.array([float(r[key]) for r in rows]) for key in rows[0]}


def loop_through(sample, rate_curve, gain_curve):
    """Play a looped sample at a time-varying rate and level (both already at the audio rate)."""
    position = np.concatenate(([0.0], np.cumsum(rate_curve[:-1]))) % len(sample)
    i = position.astype(int)
    frac = position - i
    out = sample[i] * (1 - frac) + sample[(i + 1) % len(sample)] * frac
    return out * gain_curve


def render(series, lo, hi, which, sounds):
    t = series['t']
    n = int((hi - lo) * RATE)
    axis = np.linspace(lo, hi, n, endpoint=False)
    def curve(key):
        return np.interp(axis, t, series[key])
    drift = sf.read(ROOT / sounds['drift_loop']['asset'].lstrip('/'))[0]
    skid = sf.read(ROOT / sounds['tyre_skid']['asset'].lstrip('/'))[0]
    gain = 1.0                                              # the game level: main() brings both files up by one common amount
    drift_part = loop_through(drift, curve('%s_pitch' % which), curve('%s_gain' % which)) * sounds['drift_loop']['gain'] * gain
    skid_part = loop_through(skid, curve('skid_pitch'), np.where(curve('skid_gain') > .012, curve('skid_gain'), 0)) * sounds['tyre_skid']['gain'] * gain
    return drift_part + skid_part, drift_part, skid_part


def steps(series, key, lo, hi):
    t = series['t']
    sel = (t >= lo) & (t <= hi)
    d = np.abs(np.diff(series[key][sel]))
    return float(d.max()) if len(d) else 0.0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('series')
    parser.add_argument('out')
    parser.add_argument('--from', dest='lo', type=float, default=5.0)
    parser.add_argument('--to', dest='hi', type=float, default=45.0)
    args = parser.parse_args(argv)
    series = load(args.series)
    sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    renders = {which: render(series, args.lo, args.hi, which, sounds) for which in ('old', 'new')}
    loudest = max(float(np.abs(r[0]).max()) for r in renders.values())
    scale = 10 ** (-3 / 20) / loudest
    report['common_gain_over_game_level_db'] = round(20 * np.log10(scale), 1)
    for which, (mix, drift, skid) in renders.items():
        mix = mix * scale
        sf.write(out / ('drift-%s.wav' % which), mix, RATE, subtype='PCM_16')
        report[which] = {'peak_dbfs': round(20 * np.log10(float(np.abs(mix).max())), 1), 'drift_loop_peak_dbfs': round(20 * np.log10(max(1e-9, float(np.abs(drift * scale).max()))), 1),
                         'biggest_level_step_between_frames': round(steps(series, '%s_gain' % which, args.lo, args.hi), 3), 'seconds': args.hi - args.lo}
    drifting = series['drifting'] > 0
    sel = (series['t'] >= args.lo) & (series['t'] <= args.hi)
    report['drift_seconds_in_window'] = round(float(drifting[sel].sum() / 60.0), 1)
    print(json.dumps(report, indent=1))
    (out / 'drift-reference.json').write_text(json.dumps(report, indent=1) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
