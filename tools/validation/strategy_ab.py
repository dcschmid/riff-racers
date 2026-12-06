#!/usr/bin/env python3
"""Sprint 5 S5-06 follow-up (O-26): compare the STRATEGY_RACE lines of two trees over several seeds.

Input: two directories (new, base) holding `<seed>_<scenario>.log` written by
  STRATEGY_SEED=<seed> python3 tools/validation/run_luajit.py tests/strategy_races.lua <scenario>
Output: per scenario and in total, per seed pairs (base -> new) of lane visits, damage events and time loss, the mean difference with its
standard error, a sign count, and the rule check (every log must end with `exit 0`: the test asserts the rules of the strategy races).
Not part of validate; development evidence only.
"""
import math
import re
import statistics
import sys
from pathlib import Path

SCENARIOS = ['dry_warmup', 'changeable', 'headliner', 'encore', 'legendary', 'frost', 'damage']
FIELDS = [('visits', r'visits=(\d+)'), ('damage_events', r'damage_events=(\d+)'), ('fitted', r'fitted=(\d+)'), ('max_in_lane', r'max_in_lane=(\d+)'), ('loss', r'loss=([\d.]+)')]


def read(directory):
    out, failed = {}, []
    for path in sorted(Path(directory).glob('*.log')):
        seed, scenario = path.stem.split('_', 1)
        text = path.read_text(errors='replace')
        if not text.rstrip().endswith('exit 0'):
            failed.append(path.name)
            continue
        line = next((l for l in text.splitlines() if l.startswith('STRATEGY_RACE')), '')
        row = {}
        for key, rx in FIELDS:
            found = re.search(rx, line)
            if found:
                row[key] = float(found.group(1))
        out[(int(seed), scenario)] = row
    return out, failed


def summary(deltas):
    n = len(deltas)
    mean = statistics.fmean(deltas) if n else 0.0
    se = statistics.stdev(deltas) / math.sqrt(n) if n > 1 else 0.0
    return mean, se, sum(1 for d in deltas if d > 0), sum(1 for d in deltas if d < 0)


def main(new_dir, base_dir):
    new, new_failed = read(new_dir)
    base, base_failed = read(base_dir)
    print(f'rule failures (non-zero exit): new {len(new_failed)} {new_failed}, base {len(base_failed)} {base_failed}')
    seeds = sorted({s for s, _ in new} & {s for s, _ in base})
    print(f'seeds compared: {len(seeds)} {seeds}')
    for field, _ in FIELDS:
        print(f'\n== {field}: base -> new (mean difference new-base +- standard error; seeds up/down)')
        total_pairs = []
        for sc in SCENARIOS:
            pairs = [(base[(s, sc)][field], new[(s, sc)][field]) for s in seeds if (s, sc) in new and (s, sc) in base and field in new[(s, sc)] and field in base[(s, sc)]]
            if not pairs:
                continue
            deltas = [b - a for a, b in pairs]
            total_pairs.append(pairs)
            m, se, up, down = summary(deltas)
            print(f'  {sc:11s} base mean {statistics.fmean(a for a, _ in pairs):7.2f}  new mean {statistics.fmean(b for _, b in pairs):7.2f}  diff {m:+7.2f} +- {se:5.2f}  up {up} down {down}  (n={len(pairs)})')
        # per seed totals over the scenarios (the seeds are the independent units)
        per_seed = []
        for s in seeds:
            a = sum(base[(s, sc)][field] for sc in SCENARIOS if (s, sc) in base and (s, sc) in new and field in base[(s, sc)] and field in new[(s, sc)])
            b = sum(new[(s, sc)][field] for sc in SCENARIOS if (s, sc) in base and (s, sc) in new and field in base[(s, sc)] and field in new[(s, sc)])
            per_seed.append((a, b))
        deltas = [b - a for a, b in per_seed]
        m, se, up, down = summary(deltas)
        print(f'  ALL (sum per seed) base mean {statistics.fmean(a for a, _ in per_seed):7.2f}  new mean {statistics.fmean(b for _, b in per_seed):7.2f}  diff {m:+7.2f} +- {se:5.2f}  up {up} down {down}  (n={len(per_seed)} seeds)')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
