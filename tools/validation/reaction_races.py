#!/usr/bin/env python3
"""Native twelve-driver races with the character reactions on (docs/character-reactions.md).

Every case is one `foundation_probe` race (AI field of twelve, autoplay human, Legendary Set by default, development weather) with
`racing.reactions=FULL racing.reaction_debug=1`. The log is read back for: script/resource errors, how many reactions of which kind
were played, and the finishing order and times of the field. `--identity` additionally runs the same race with the reactions OFF
(twice, to know the run-to-run noise of the probe itself) and compares the finishing order and every finishing time: the reactions
are presentation only, so a difference larger than the OFF/OFF noise would be a failure.

    xvfb-run -a python3 tools/validation/reaction_races.py --engine <dmengine> --output build/evidence/reactions --laps 3 --identity iron_chorus

Needs a display (run under xvfb-run; the engine build has no null graphics adapter). Raw logs stay in the output folder. No Steam Deck or other hardware is involved; the measurements are those of the machine that runs this.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/validation'))

# label, track, weather state, atmosphere (None = the track's own dry weather)
CASES = [
    ('iron-dry', 'iron_chorus', None, None),
    ('razorline-rain', 'razorline_riot', 'heavy_rain', 'rain_with_fog'),
    ('cathedral-fog', 'cathedral_of_ash', 'cloudy', 'fog_rolling_in'),
    ('thunderforge-rain', 'machine_reign', 'heavy_rain', 'rain_with_fog'),
    ('frostfire-snow', 'frostfire_run', 'heavy_snow', 'snow_with_fog'),
]


def fields(line):
    return dict(re.findall(r'(\w+)=([^\s]+)', line))


def read(path):
    text = Path(path).read_text()
    order = {}
    for line in text.splitlines():
        if 'RIFF_TELEMETRY ' in line:
            row = fields(line)
            order[int(row['id'])] = (int(row['position']), float(row['time']), row.get('profile'))
    reactions = [m.groups() for m in re.finditer(r'REACTION (\w+) (\w+) (\S+) -> (\w+)', text)]
    return dict(errors=len(re.findall(r'ERROR:(SCRIPT|RESOURCE)', text)), order=order, reactions=reactions)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--engine', default=str(ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'))
    ap.add_argument('--output', default=str(ROOT / 'build/evidence/reactions'))
    ap.add_argument('--laps', type=int, default=3, help='bounded race distance (default 3; omit the limit with 0 for the full 11-lap Legendary Set)')
    ap.add_argument('--difficulty', default='legendary_set')
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--cases', default=','.join(c[0] for c in CASES))
    ap.add_argument('--identity', default='', help='track id for the OFF/OFF/FULL identity comparison')
    ap.add_argument('--seed', type=int, default=731)
    args = ap.parse_args()
    out = Path(args.output).resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ['RIFF_FOUNDATION_EVIDENCE'] = str(out)
    os.environ.setdefault('RIFF_GRAPHICS_ADAPTER', 'opengl')
    os.environ['ALSOFT_DRIVERS'] = 'null'
    import foundation_probe
    laps = args.laps or None

    def race(label, track, state, atmosphere, mode):
        config = ['racing.reactions=' + mode, 'racing.reaction_debug=1', 'racing.graphics_quality=HIGH', 'display.fullscreen=0']
        if state:
            config += ['racing.weather_seed=483927', 'racing.weather_log=1', 'racing.weather_state=' + state, 'racing.atmosphere=' + atmosphere]
        result = foundation_probe.run(args.engine, args.difficulty, laps, seed=args.seed, track=track, config=config, label=label + '-' + mode.lower())
        data = read(result['log'])
        data.update(label=label, track=track, mode=mode, log=str(result['log']))
        return data

    chosen = [c for c in CASES if c[0] in args.cases.split(',')]
    jobs = [(c[0], c[1], c[2], c[3], 'FULL') for c in chosen]
    if args.identity:
        track = next((c for c in CASES if c[1] == args.identity), (args.identity, args.identity, None, None))
        jobs += [(track[0] + '-id', track[1], track[2], track[3], mode) for mode in ('OFF', 'FULL')]
        jobs += [(track[0] + '-id2', track[1], track[2], track[3], 'OFF')]
    results, failures = [], []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = {pool.submit(race, *job): job for job in jobs}
        for future in as_completed(pending):
            job = pending[future]
            try:
                results.append(future.result())
                r = results[-1]
                print('RACE', r['label'], r['mode'], 'errors', r['errors'], 'reactions', len(r['reactions']), 'drivers', len(r['order']), flush=True)
            except Exception as exc:
                failures.append(dict(case=job, error=str(exc)[-1500:]))
                print('RACE FAIL', job, str(exc)[-800:], flush=True)
    summary = []
    for r in sorted(results, key=lambda r: r['label']):
        kinds = Counter(e for _, e, _, _ in r['reactions'])
        gestures = Counter(g for _, _, _, g in r['reactions'])
        drivers = Counter(d for d, _, _, _ in r['reactions'])
        summary.append(dict(label=r['label'], track=r['track'], mode=r['mode'], errors=r['errors'], drivers=len(r['order']), reactions=len(r['reactions']),
                            by_event=dict(kinds), by_gesture=dict(gestures), by_driver=dict(drivers),
                            order=[r['order'][i][2] for i in sorted(r['order'], key=lambda i: r['order'][i][0])],
                            times={str(i): r['order'][i][1] for i in sorted(r['order'])}))
    identity = None
    base = {r['label']: r for r in results}
    if args.identity:
        stem = next((c[0] for c in CASES if c[1] == args.identity), args.identity)
        a, b, c = base.get(stem + '-id', {}), base.get(stem + '-id2', {}), None
        for r in results:
            if r['label'] == stem + '-id' and r['mode'] == 'FULL':
                c = r
            if r['label'] == stem + '-id' and r['mode'] == 'OFF':
                a = r
        if a and b and c:
            def delta(x, y):
                return max((abs(x['order'][i][1] - y['order'][i][1]) for i in x['order'] if i in y['order']), default=None)
            same_order = lambda x, y: [x['order'][i][0] for i in sorted(x['order'])] == [y['order'][i][0] for i in sorted(y['order'])]
            identity = dict(off_off_max_time_delta=delta(a, b), off_off_same_order=same_order(a, b),
                            off_full_max_time_delta=delta(a, c), off_full_same_order=same_order(a, c), reactions_in_off=len(a['reactions']), reactions_in_full=len(c['reactions']))
    report = dict(difficulty=args.difficulty, laps=args.laps or 'full', cases=summary, identity=identity, failures=failures)
    (out / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(identity) if identity else 'no identity comparison')
    print('REACTION RACES', len(results), 'passed;', len(failures), 'failed;', sum(s['errors'] for s in summary), 'script/resource errors', flush=True)
    return 1 if failures or any(s['errors'] for s in summary) else 0


if __name__ == '__main__':
    raise SystemExit(main())
