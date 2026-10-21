#!/usr/bin/env python3
"""Weather distribution test: many race seeds per track profile, played through the real weather manager (pure Lua, no engine).

For every track profile it draws N race seeds (the game's own path: race seed -> weather seed -> scenario -> timeline -> manager steps), records
track, seed, scenario, starting weather, peak weather, event count, precipitation duration and the final surface wetness / snow, and compares the
frequency of every scenario and every scenario group with the configured weights (a z-test per scenario, 3.5 sigma) and the track's declared
targets. It touches no gameplay random stream (the Lua side asserts math.random is untouched) and repeats the first seeds to prove they are exact.

  python3 tools/validation/weather_distribution.py [--seeds 400] [--track iron_chorus ...] [--csv docs/reports/weather-distribution.csv] [--md docs/reports/weather-distribution.md]

Exit status 1 when a scenario or a group strays from its weight by more than the sampling noise allows.
"""
import argparse, csv, json, math, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GROUPS = ('dry', 'light', 'front', 'intense')


def run(seeds, tracks):
    command = [sys.executable, str(ROOT / 'tools/validation/run_lua.py'), 'tests/weather_distribution.lua', str(seeds), *tracks]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit('weather distribution sample failed:\n' + done.stdout + done.stderr)
    header, rows = None, []
    for line in done.stdout.splitlines():
        if line.startswith('WXHEADER,'):
            header = line.split(',')[1:]
        elif line.startswith('WXROW,'):
            rows.append(dict(zip(header, line.split(',')[1:])))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seeds', type=int, default=400, help='race seeds per track profile (at least 50)')
    ap.add_argument('--track', action='append', default=[])
    ap.add_argument('--csv', default='')
    ap.add_argument('--md', default='')
    args = ap.parse_args()
    if args.seeds < 50:
        ap.error('at least 50 seeds per profile')
    data = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())
    tracks = args.track or sorted(data['profiles'])
    rows = run(args.seeds, tracks)
    failures, lines = [], []
    by_track = defaultdict(list)
    for r in rows:
        by_track[r['track']].append(r)
    for track in tracks:
        profile = data['profiles'][track]
        weights = profile['scenarios']
        total = sum(weights.values())
        own = by_track[track]
        n = len(own)
        counts = Counter(r['scenario'] for r in own)
        lines.append('### %s (%d seeds, %s ladder)\n' % (track, n, profile['ladder']))
        lines.append('| Scenario | Group | Weight | Drawn | Share | z |')
        lines.append('|---|---|---:|---:|---:|---:|')
        for name in sorted(weights, key=lambda s: (GROUPS.index(data['scenarios'][s]['group']), -weights[s])):
            p = weights[name] / total
            z = (counts[name] - n * p) / math.sqrt(max(n * p * (1 - p), 1e-9))
            if abs(z) > 3.5:
                failures.append('%s: %s drawn %d of %d, expected %.1f (z %.1f)' % (track, name, counts[name], n, n * p, z))
            lines.append('| %s | %s | %.1f %% | %d | %.1f %% | %+.1f |' % (name, data['scenarios'][name]['group'], 100 * p, counts[name], 100 * counts[name] / n, z))
        shares = Counter()
        for name, c in counts.items():
            shares[data['scenarios'][name]['group']] += c
        lines.append('')
        lines.append('| Group | Target | Drawn |')
        lines.append('|---|---:|---:|')
        for g in GROUPS:
            target = profile['targets'][g]
            p = target
            z = (shares[g] - n * p) / math.sqrt(max(n * p * (1 - p), 1e-9)) if 0 < p < 1 else 0
            if abs(z) > 3.5:
                failures.append('%s: group %s drawn %d of %d, expected %.1f (z %.1f)' % (track, g, shares[g], n, n * p, z))
            lines.append('| %s | %.0f %% | %.1f %% |' % (g, 100 * target, 100 * shares[g] / n))
        wet = [r for r in own if float(r['peak_precipitation']) > 0.05]
        surface = [r for r in own if max(float(r['final_wetness']), float(r['final_snow'])) > 0.25]
        peaks = Counter(r['peak_weather'] for r in own)
        lines.append('')
        lines.append('Any precipitation: **%.1f %%** of the races; a wet or white road at the finish: **%.1f %%**; mean precipitation time in a wet race: **%.0f s**; weather events per race: %.2f.' % (
            100 * len(wet) / n, 100 * len(surface) / n, sum(int(r['precip_seconds']) for r in wet) / max(1, len(wet)), sum(int(r['events']) for r in own) / n))
        lines.append('Peak weather: ' + ', '.join('%s %.1f %%' % (k, 100 * v / n) for k, v in peaks.most_common()) + '.\n')
    report = '\n'.join(lines)
    print(report)
    if args.csv:
        path = ROOT / args.csv
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    if args.md:
        path = ROOT / args.md
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# Weather distribution (%d seeds per track)\n\nGenerated by `tools/validation/weather_distribution.py`. Rows: `%s`.\n\n' % (args.seeds, args.csv or 'not written') + report + '\n')
    if failures:
        print('\nDISTRIBUTION FAIL:\n  ' + '\n  '.join(failures))
        return 1
    print('\nDISTRIBUTION PASS: %d races, every scenario and group within 3.5 sigma of its weight' % len(rows))
    return 0


if __name__ == '__main__':
    sys.exit(main())
