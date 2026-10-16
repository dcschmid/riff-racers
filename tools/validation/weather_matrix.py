#!/usr/bin/env python3
"""Weather race matrix: many full 12-driver races under chosen weather, run in parallel in the analytic stand-in.

Each case is one `tests/weather_report.lua` run (a whole race of twelve drivers, same game code as the engine, analytic ground and
barrier clamp). Results are tabulated per case and compared with a dry baseline of the same track / difficulty / laps / race seed, so
what the weather did to pace, spread, slides, spins, steering corrections, wall contacts and recoveries is visible at a glance.
Development tool: the game never reads its output. Native races (foundation_probe.py) stay authoritative for walls and collisions.

  python3 tools/validation/weather_matrix.py --track iron_chorus --laps 3 --states light_rain,rain,heavy_rain
  python3 tools/validation/weather_matrix.py --track machine_reign --laps 5 --scenarios rain_front,light_shower --seeds 483927,100001
  python3 tools/validation/weather_matrix.py --track frostfire_run --laps 3 --states light_snow,snow,heavy_snow --csv out.csv

Lines of the report are parsed with the key=value format of tests/weather_report.lua (WEATHER_FIELD / WEATHER_DRIVER / WEATHER_TIMELINE).
"""
import argparse, csv, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / 'tools/validation/run_lua.py'
PAIR = re.compile(r'(\w+)=(\S+)')


def parse(output):
    field, drivers, timeline = None, [], ''
    for line in output.splitlines():
        if line.startswith('WEATHER_FIELD'):
            field = dict(PAIR.findall(line))
        elif line.startswith('WEATHER_DRIVER'):
            drivers.append(dict(PAIR.findall(line)))
        elif line.startswith('WEATHER_TIMELINE'):
            timeline = line[len('WEATHER_TIMELINE '):]
    return field, drivers, timeline


def run_case(case):
    track, difficulty, race_seed, laps, spec = case
    started = time.time()
    proc = subprocess.run([sys.executable, str(RUNNER), 'tests/weather_report.lua', track, difficulty, str(race_seed), str(laps), spec],
                          cwd=ROOT, capture_output=True, text=True, timeout=3600)
    field, drivers, timeline = parse(proc.stdout)
    return {'case': case, 'ok': proc.returncode == 0 and field is not None, 'field': field, 'drivers': drivers, 'timeline': timeline,
            'seconds': time.time() - started, 'error': (proc.stdout + proc.stderr)[-400:] if proc.returncode else ''}


def number(row, key):
    return float(row[key]) if row and key in row else float('nan')


COLUMNS = [('case', 24), ('scenario', 15), ('timeline', 0)]


def table(results, base):
    header = f"{'spec':34} {'scenario':14} {'fin':>5} {'mean':>8} {'d%':>6} {'spread':>7} {'walls':>5} {'spin':>4} {'recov':>5} {'mist':>4} {'cont':>4} {'flips':>5} {'slip':>6}"
    print(header)
    print('-' * len(header))
    for r in results:
        track, difficulty, race_seed, laps, spec = r['case']
        if not r['ok']:
            print(f"{spec[:34]:34} FAILED {r['error'][-120:]!r}")
            continue
        f = r['field']
        delta = 100 * (number(f, 'mean') / number(base, 'mean') - 1) if base else float('nan')
        print(f"{spec[:34]:34} {f['scenario'][:14]:14} {f['finished']:>5} {number(f, 'mean'):8.2f} {delta:+6.2f} {number(f, 'spread'):7.2f} "
              f"{int(number(f, 'walls')):5d} {int(number(f, 'spins')):4d} {int(number(f, 'recoveries')):5d} {int(number(f, 'mistakes')):4d} "
              f"{int(number(f, 'contacts')):4d} {number(f, 'flips'):5.1f} {number(f, 'slip'):6.3f}")


def driver_table(results, base_drivers):
    by_id = {d['id']: d for d in base_drivers}
    for r in results:
        if not r['ok'] or r['case'][4] == 'dry':
            continue
        print(f"\n{r['case'][4]}  ({r['timeline'][:150]})")
        print(f"{'id':>2} {'profile':30} {'dry':>8} {'wet':>8} {'delta':>6} {'pos':>5} {'mist':>4} {'spin':>4} {'slip':>6} {'drift':>6}")
        for d in r['drivers']:
            b = by_id.get(d['id'])
            if not b:
                continue
            print(f"{int(d['id']):2d} {d['profile'][:30]:30} {number(b, 'time'):8.2f} {number(d, 'time'):8.2f} {number(d, 'time') - number(b, 'time'):+6.2f} "
                  f"{b['position']:>2}>{d['position']:<2} {d['mistakes']:>4} {d['spins']:>4} {number(d, 'slip'):6.3f} {number(d, 'drift'):6.1f}")


def mean(values):
    values = [v for v in values if v == v]
    return sum(values) / len(values) if values else float('nan')


def swing(result, dry):
    """The biggest single-driver change of finishing time against the same driver's dry race (seconds, absolute): a runaway shows here."""
    base = dry.get(result['case'][2])
    if not base or result['case'][4] == 'dry':
        return 0.0
    by_id = {d['id']: number(d, 'time') for d in base['drivers']}
    return max((abs(number(d, 'time') - by_id[d['id']]) for d in result['drivers'] if d['id'] in by_id), default=0.0)


def aggregate(results, track, laps, difficulty, race_seeds, per_driver):
    """Over several race seeds: every case is compared with the dry race of the SAME race seed (same grid, same AI rolls)."""
    group = [r for r in results if r['case'][0] == track and r['case'][3] == laps and r['ok']]
    specs = []
    for r in group:
        if r['case'][4] not in specs:
            specs.append(r['case'][4])
    dry = {r['case'][2]: r for r in group if r['case'][4] == 'dry'}
    print(f'== {track}  {difficulty}  {laps} laps  {len(race_seeds)} race seeds ({race_seeds[0]}..{race_seeds[-1]}), each paired with its own dry race')
    header = f"{'spec':34} {'n':>3} {'d% mean':>8} {'d% min':>7} {'d% max':>7} {'spread':>7} {'gap12':>6} {'g12 max':>7} {'swing':>6} {'walls':>6} {'spins':>6} {'recov':>6} {'mist':>6} {'cont':>6} {'flips':>6} {'slip':>7} {'fin':>4}"
    print(header)
    print('-' * len(header))
    for spec in specs:
        rs = [r for r in group if r['case'][4] == spec]
        deltas = [100 * (number(r['field'], 'mean') / number(dry[r['case'][2]]['field'], 'mean') - 1) for r in rs if r['case'][2] in dry]
        finished = sum(1 for r in rs if r['field']['finished'].split('/')[0] == r['field']['finished'].split('/')[1])
        print(f"{spec[:34]:34} {len(rs):3d} {mean(deltas):+8.2f} {min(deltas, default=float('nan')):+7.2f} {max(deltas, default=float('nan')):+7.2f} "
              f"{mean([number(r['field'], 'spread') for r in rs]):7.2f} {mean([number(r['field'], 'gap12') for r in rs]):6.2f} {max([number(r['field'], 'gap12') for r in rs], default=float('nan')):7.2f} {mean([swing(r, dry) for r in rs]):6.1f} {mean([number(r['field'], 'walls') for r in rs]):6.1f} "
              f"{mean([number(r['field'], 'spins') for r in rs]):6.1f} {mean([number(r['field'], 'recoveries') for r in rs]):6.2f} "
              f"{mean([number(r['field'], 'mistakes') for r in rs]):6.1f} {mean([number(r['field'], 'contacts') for r in rs]):6.1f} "
              f"{mean([number(r['field'], 'flips') for r in rs]):6.1f} {mean([number(r['field'], 'slip') for r in rs]):7.4f} {finished:>2}/{len(rs)}")
    if per_driver:
        for spec in specs:
            if spec == 'dry':
                continue
            rs = [r for r in group if r['case'][4] == spec and r['case'][2] in dry]
            print(f'\n{spec}: mean over {len(rs)} race seeds, per driver (wet minus its own dry race)')
            print(f"{'id':>2} {'profile':30} {'dry':>8} {'wet':>8} {'delta':>6} {'d%':>6} {'pos d':>6} {'walls d>w':>10} {'spin':>5} {'mist d>w':>9} {'drift s':>8} {'slip':>7}")
            ids = sorted({int(d['id']) for r in rs for d in r['drivers']})
            for i in ids:
                rows_wet = [next(d for d in r['drivers'] if int(d['id']) == i) for r in rs]
                rows_dry = [next(d for d in dry[r['case'][2]]['drivers'] if int(d['id']) == i) for r in rs]
                tw, td = mean([number(d, 'time') for d in rows_wet]), mean([number(d, 'time') for d in rows_dry])
                pos = mean([number(w, 'position') - number(d, 'position') for w, d in zip(rows_wet, rows_dry)])
                print(f"{i:2d} {rows_wet[0]['profile'][:30]:30} {td:8.2f} {tw:8.2f} {tw - td:+6.2f} {100 * (tw / td - 1):+6.2f} {pos:+6.2f} "
                      f"{mean([number(d, 'walls') for d in rows_dry]):4.2f}>{mean([number(d, 'walls') for d in rows_wet]):<4.2f} {mean([number(d, 'spins') for d in rows_wet]):5.2f} {mean([number(d, 'mistakes') for d in rows_dry]):4.1f}>{mean([number(d, 'mistakes') for d in rows_wet]):<4.1f} "
                      f"{mean([number(d, 'drift') for d in rows_wet]):8.1f} {mean([number(d, 'slip') for d in rows_wet]):7.4f}")
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--track', action='append', required=True, help='track id (repeatable)')
    ap.add_argument('--difficulty', default='headliner')
    ap.add_argument('--laps', type=int, action='append', help='laps per race (repeatable; default 3)')
    ap.add_argument('--race-seed', type=int, default=731)
    ap.add_argument('--race-seeds', default='', help='several race seeds, comma separated (paired dry baseline per seed; overrides --race-seed)')
    ap.add_argument('--states', default='', help='forced weather states, comma separated (e.g. light_rain,rain,heavy_rain)')
    ap.add_argument('--scenarios', default='', help='scenarios, comma separated (e.g. rain_front,light_shower)')
    ap.add_argument('--seeds', default='483927', help='weather seeds for scenario cases, comma separated')
    ap.add_argument('--peak', default='', help='force the peak state of scenario events')
    ap.add_argument('--wetness', default='', help='extra case: dry sky, road wetness (0..1) locked, e.g. 1')
    ap.add_argument('--no-dry', action='store_true', help='skip the dry baseline')
    ap.add_argument('--drivers', action='store_true', help='print per-driver deltas')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 4) - 2))
    ap.add_argument('--csv', help='write one row per case to this CSV')
    args = ap.parse_args()
    laps_list = args.laps or [3]
    race_seeds = [int(v) for v in args.race_seeds.split(',') if v] or [args.race_seed]
    cases = []
    for track in args.track:
        for laps in laps_list:
            group = []
            if not args.no_dry:
                group.append('dry')
            group += [f'state={s}' for s in args.states.split(',') if s]
            if args.wetness:
                group.append(f'state=clear,wetness={args.wetness}' if 'snow' not in track and track != 'frostfire_run' else f'state=clear_cold,snow={args.wetness}')
            for scenario in [s for s in args.scenarios.split(',') if s]:
                for seed in [s for s in args.seeds.split(',') if s]:
                    spec = f'scenario={scenario},seed={seed}'
                    if args.peak:
                        spec += f',peak={args.peak}'
                    group.append(spec)
            cases += [(track, args.difficulty, race_seed, laps, spec) for race_seed in race_seeds for spec in group]
    print(f'{len(cases)} races on {args.jobs} workers', flush=True)
    started = time.time()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(run_case, cases))
    print(f'finished in {time.time() - started:.0f} s\n')
    rows = []
    for track in args.track:
        for laps in laps_list:
            if len(race_seeds) > 1:
                aggregate(results, track, laps, args.difficulty, race_seeds, args.drivers)
                rows += [r for r in results if r['case'][0] == track and r['case'][3] == laps]
                continue
            group = [r for r in results if r['case'][0] == track and r['case'][3] == laps]
            base = next((r for r in group if r['case'][4] == 'dry' and r['ok']), None)
            print(f'== {track}  {args.difficulty}  {laps} laps  race seed {race_seeds[0]}')
            table(group, base['field'] if base else None)
            if args.drivers and base:
                driver_table(group, base['drivers'])
            print()
            rows += group
    if args.csv:
        with open(args.csv, 'w', newline='') as handle:
            writer = csv.writer(handle)
            keys = ['track', 'difficulty', 'race_seed', 'laps', 'spec', 'weather_seed', 'scenario', 'finished', 'elapsed', 'mean', 'best', 'worst',
                    'spread', 'walls', 'spins', 'recoveries', 'mistakes', 'contacts', 'flips', 'slip', 'stuck', 'timeline']
            writer.writerow(keys)
            for r in rows:
                if not r['ok']:
                    continue
                f = r['field']
                writer.writerow([r['case'][0], r['case'][1], r['case'][2], r['case'][3], r['case'][4]] + [f.get(k, '') for k in keys[5:-1]] + [r['timeline']])
    return 0 if all(r['ok'] for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
