#!/usr/bin/env python3
"""S4-33: how loud is each bus in a REAL race, against the others and against the soundtrack.

One deterministic race (Iron Chorus, twelve AI drivers from the standing start, seed 731, 130 s: the baseline's `field` benchmark through `world_mix.py capture --mode field`) is recorded by OpenAL Soft's
own `wave` backend (the exact device mix, nothing reaches the speakers) once with everything audible and once per bus with `racing.audio_solo=<bus>`: every other voice runs as ever with a gain of 0
(game/core/audio/service.lua), so the recording of that run is that bus alone, at the level the mixer gives it, and the soundtrack is silent unless the bus is `music`.

    bus_levels.py run     --out DIR [--buses engines,tires,...]   waits for an unlocked, quiet machine (baseline.wait_ready), then records the full mix and every bus (a finished run is kept)
    bus_levels.py analyze --out DIR [--fixture FILE]              the table (and the fixture tests/fixtures/audio_bus_levels_engine_1_14_1.json)

The window of every run is the same stretch of the race: the last 125 s of the recording minus the last 3 s (the process ends at the benchmark's end, so the end of the file is the same race time in every run).
Measures (BS.1770 K-weighting, `kweight.py`, NOT gated: a bus that is silent half the time says so): the mean loudness of the window (LUFS, the energy average), the loudest 3 s (short-term), the loudest 0.4 s
(momentary), the sample peak, and the share of the energy of the summed buses.
"""
import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import buses as bus_table  # noqa: E402
import kweight  # noqa: E402

RACE_BUSES = ('music', 'engines', 'tires', 'collision', 'kart', 'cues', 'crowd', 'environment')
WINDOW_S, TAIL_S = 125.0, 3.0


def window(path):
    x, rate = sf.read(str(path), always_2d=True)
    end = len(x) - int(TAIL_S * rate)
    start = max(0, end - int(WINDOW_S * rate))
    return x[start:end], rate


def measure(path):
    x, rate = window(path)
    p = kweight.power(x, rate)
    mean_power = float(p.mean())
    block = lambda seconds: int(seconds * rate)

    def sliding(seconds, hop=.1):
        n, h = block(seconds), block(hop)
        csum = np.concatenate([[0.0], np.cumsum(p)])
        values = [(csum[i + n] - csum[i]) / n for i in range(0, len(p) - n, h)]
        return np.array(values)

    def lufs(v):
        return kweight.OFFSET_DB + 10 * math.log10(float(v) + 1e-12)

    short, momentary = sliding(3.0), sliding(.4)
    peak = float(np.abs(x).max())
    return {'seconds': round(len(x) / rate, 1), 'mean_lufs': round(lufs(mean_power), 1), 'short_term_max_lufs': round(lufs(short.max()), 1), 'short_term_median_lufs': round(lufs(np.median(short)), 1),
            'momentary_max_lufs': round(lufs(momentary.max()), 1), 'sample_peak_dbfs': round(20 * math.log10(max(peak, 1e-9)), 1), 'mean_power': mean_power}


def run_series(out, only):
    import baseline
    note = print
    waited = baseline.wait_ready(4 * 3600, note=note)
    note('machine ready: %s' % waited)
    for name in ('full',) + tuple(only):
        folder = Path(out) / ('lv_' + name)
        info = folder / 'capture.json'
        if info.is_file() and json.loads(info.read_text()).get('finished'):
            note('skip %s (finished)' % name)
            continue
        command = [sys.executable, str(ROOT / 'tools/audio_pipeline/world_mix.py'), 'capture', '--track', 'iron_chorus', '--mode', 'field', '--out', str(folder)]
        if name != 'full':
            command += ['--set', 'racing.audio_solo=' + name]
        # a run that was refused (locked screen) or that failed is repeated once the machine is ready again
        for attempt in range(3):
            baseline.wait_ready(4 * 3600, note=note)
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            note('%s: %s' % (name, (result.stdout.strip().splitlines() or ['(no output)'])[-1]))
            if info.is_file() and json.loads(info.read_text()).get('finished'):
                break
            time.sleep(10)


def cmd_analyze(args):
    out = Path(args.out)
    runs = {}
    for folder in sorted(out.glob('lv_*')):
        name = folder.name[3:]
        info = folder / 'capture.json'
        wav = folder / 'output.wav'
        if not (info.is_file() and json.loads(info.read_text()).get('finished') and wav.is_file()):
            continue
        runs[name] = measure(wav)
    if 'full' not in runs:
        print('NOT MEASURED: no finished full-mix run in', out)
        return 2
    solos = {b: r for b, r in runs.items() if b != 'full'}
    total = sum(r['mean_power'] for r in solos.values())
    for b, r in solos.items():
        r['energy_share_pct'] = round(100 * r['mean_power'] / total, 1) if total else None
        r['vs_full_db'] = round(r['mean_lufs'] - runs['full']['mean_lufs'], 1)
        if 'music' in solos:
            r['vs_music_db'] = round(r['mean_lufs'] - solos['music']['mean_lufs'], 1)
    summed = 10 * math.log10(total) + kweight.OFFSET_DB if total else None
    doc = {'schema': 'rr-audio-bus-levels/1', 'engine': 'Defold 1.14.1 (debug)', 'scenario': 'iron_chorus, field benchmark (12 AI drivers, seed 731), last %.0f s minus %.0f s of the recording' % (WINDOW_S, TAIL_S),
           'full': {k: v for k, v in runs['full'].items() if k != 'mean_power'}, 'buses': {b: {k: v for k, v in r.items() if k != 'mean_power'} for b, r in solos.items()},
           'sum_of_buses_mean_lufs': round(summed, 1) if summed is not None else None}
    print(json.dumps(doc, indent=1))
    if args.fixture:
        Path(args.fixture).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--out', required=True)
    r.add_argument('--buses', default=','.join(RACE_BUSES))
    a = sub.add_parser('analyze')
    a.add_argument('--out', required=True)
    a.add_argument('--fixture')
    args = ap.parse_args(argv)
    if args.cmd == 'run':
        bad = [b for b in args.buses.split(',') if b not in bus_table.SOUND_BUSES]
        if bad:
            ap.error('unknown bus: ' + ','.join(bad))
        run_series(args.out, args.buses.split(','))
        return 0
    return cmd_analyze(args)


if __name__ == '__main__':
    sys.exit(main())
