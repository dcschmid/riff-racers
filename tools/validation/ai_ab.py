#!/usr/bin/env python3
"""Sprint 5 O-20: compare AIRACE lines of two trees, paired by (track, seed).

Input: two directories (new, base) of `<track>_<seed>.log` written by
  python3 tools/validation/run_lua.py tests/ai_race.lua <track> headliner <seed> 3
Output: per metric the base and new mean, the mean paired difference with its standard error (in standard errors: |z|), and the
number of races up/down. Races that did not finish are counted and left out. Development evidence, not part of validate.
"""
import json
import math
import statistics
import sys
from pathlib import Path

METRICS = ['mean_lap', 'passes', 'defenses', 'kart_contacts', 'incidents', 'mistakes', 'lead_changes', 'grudges', 'wall_contacts', 'p1p2_avg', 'squeezes', 'resets', 'recoveries']


def read(directory):
    out, bad = {}, []
    for path in sorted(Path(directory).glob('*.log')):
        line = next((l for l in path.read_text(errors='replace').splitlines() if l.startswith('AIRACE ')), None)
        if line is None:
            bad.append(path.name)
            continue
        data = json.loads(line[7:])
        if not data.get('finished'):
            bad.append(path.name + ' (not finished)')
            continue
        out[path.stem] = data['metrics']
    return out, bad


def main(new_dir, base_dir):
    new, new_bad = read(new_dir)
    base, base_bad = read(base_dir)
    keys = sorted(set(new) & set(base))
    print(f'races compared: {len(keys)} (unusable: new {new_bad}, base {base_bad})')
    print(f'{"metric":14s} {"base":>9s} {"new":>9s} {"diff":>8s} {"diff%":>7s} {"+-se":>7s} {"|z|":>5s} up/down')
    for metric in METRICS:
        pairs = [(base[k][metric], new[k][metric]) for k in keys if metric in base[k] and metric in new[k]]
        if not pairs:
            continue
        deltas = [b - a for a, b in pairs]
        a = statistics.fmean(x for x, _ in pairs)
        b = statistics.fmean(y for _, y in pairs)
        se = statistics.stdev(deltas) / math.sqrt(len(deltas)) if len(deltas) > 1 else 0.0
        z = abs(statistics.fmean(deltas)) / se if se else 0.0
        pct = 100 * (b - a) / a if a else 0.0
        print(f'{metric:14s} {a:9.3f} {b:9.3f} {b - a:+8.3f} {pct:+6.1f}% {se:7.3f} {z:5.1f} {sum(d > 0 for d in deltas)}/{sum(d < 0 for d in deltas)}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
