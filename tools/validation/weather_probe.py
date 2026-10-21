#!/usr/bin/env python3
"""Native weather races: real engine, real Bullet, twelve AI drivers, one race per weather seed, tabulated.

Each case is one `foundation_probe` race (AI only, autoplay) with development weather settings (racing.weather_seed / _state / _scenario,
racing.weather_log=1). The log is read back for the weather the field actually drove through (every change of the sky, peak precipitation,
road wetness and snow), the finishing times, recoveries, wall and kart contacts, and engine warnings. A dry race of the same race seed is
the baseline of every row. Development tool: the game never reads its output; the release build has none of these settings.

  xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/validation/weather_probe.py \
      build/engines/debug/combined/x86_64-linux/dmengine --track machine_reign --laps 2 --weather-seeds 1001,1002,1003,1004
  ...  --track frostfire_run --state heavy_snow --laps 2          (a forced state instead of seeded scenarios)
  ...  --scenario rain_front --weather-seeds 483927,100001        (a scenario with several seeds)

Run `./tools/defold build` first (the probes use build/default/game.projectc). Native races are slow (a few minutes each); the analytic
`tools/validation/weather_matrix.py` is the fast loop for tuning, this tool confirms it on the real physics.
"""
import argparse, csv, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/validation'))
PAIR = re.compile(r'(\w+)=([^\s]+)')


def read(log):
    text = Path(log).read_text()
    out = {'changes': [], 'weather': {}, 'drivers': [], 'recoveries': 0, 'walls': 0, 'contacts': 0, 'warnings': 0, 'errors': 0, 'samples': 0}
    for line in text.splitlines():
        if 'FOUNDATION_WEATHER_CHANGE' in line:
            out['changes'].append(dict(PAIR.findall(line)))
        elif 'FOUNDATION_WEATHER_SAMPLE' in line:
            out['samples'] += 1
        elif 'FOUNDATION_WEATHER ' in line:
            out['weather'] = dict(PAIR.findall(line))
        elif 'FOUNDATION_DRIVER ' in line:
            out['drivers'].append(dict(PAIR.findall(line)))
        elif 'FOUNDATION_RECOVERY' in line:
            out['recoveries'] += 1
        elif 'RIFF_TELEMETRY' in line:
            row = dict(PAIR.findall(line))
            out['walls'] += int(row.get('wall_contacts', 0))
            out['contacts'] += int(row.get('kart_contacts', 0))
        elif line.startswith('WARNING:'):
            out['warnings'] += 1
        elif 'ERROR:' in line:
            out['errors'] += 1
    times = sorted(float(d['time']) for d in out['drivers'])
    out['mean'] = sum(times) / len(times) if times else float('nan')
    out['gap12'] = times[1] - times[0] if len(times) > 1 else float('nan')
    out['spread'] = times[-1] - times[0] if times else float('nan')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('engine')
    ap.add_argument('--track', required=True)
    ap.add_argument('--difficulty', default='headliner')
    ap.add_argument('--laps', type=int, default=2, help='bounded development race (laps)')
    ap.add_argument('--race-seed', type=int, default=731)
    ap.add_argument('--weather-seeds', default='', help='comma separated weather seeds (seeded scenarios)')
    ap.add_argument('--scenario', default='', help='force a scenario (e.g. rain_front)')
    ap.add_argument('--state', default='', help='force a weather state for the whole race (e.g. heavy_rain)')
    ap.add_argument('--no-dry', action='store_true', help='skip the dry baseline race')
    ap.add_argument('--thaw', action='store_true', help='force the warm spell after a snow event (racing.weather_thaw=1): slush')
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--output', default='build/evidence/weather')
    ap.add_argument('--csv', default='')
    args = ap.parse_args()
    out = (ROOT / args.output).resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ['RIFF_FOUNDATION_EVIDENCE'] = str(out)
    import foundation_probe
    cases = []
    if not args.no_dry:
        cases.append(('dry', ['racing.weather=off']))
    if args.state:
        cases.append(('state-' + args.state, ['racing.weather_state=' + args.state, 'racing.weather_log=1']))
    for seed in [s for s in args.weather_seeds.split(',') if s]:
        config = ['racing.weather_seed=' + seed, 'racing.weather_log=1', 'racing.weather=on']
        if args.scenario:
            config.append('racing.weather_scenario=' + args.scenario)
        if args.thaw:
            config.append('racing.weather_thaw=1')
        cases.append(('seed-' + seed, config))
    if not cases:
        ap.error('nothing to run: give --state or --weather-seeds')
    results, failures = {}, []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = {pool.submit(foundation_probe.run, args.engine, args.difficulty, args.laps, seed=args.race_seed, track=args.track,
                               config=config, label=label): label for label, config in cases}
        for future in as_completed(pending):
            label = pending[future]
            try:
                results[label] = read(future.result()['log'])
            except Exception as exc:  # a failed race is reported, never hidden
                failures.append((label, str(exc)[-600:]))
                print('RACE FAIL', label, str(exc)[-600:], flush=True)
    dry = results.get('dry')
    print(f"\n{'case':16} {'scenario':15} {'changes':>7} {'peak p':>6} {'peak w':>6} {'peak s':>6} {'mean':>8} {'d%':>6} {'gap12':>6} {'spread':>7} {'recov':>5} {'walls':>5} {'cont':>4} {'warn':>4} {'err':>3}")
    rows = []
    for label, _ in cases:
        r = results.get(label)
        if not r:
            continue
        w = r['weather']
        delta = 100 * (r['mean'] / dry['mean'] - 1) if dry and label != 'dry' else 0.0
        print(f"{label:16} {w.get('scenario', 'dry'):15} {w.get('changes', '-'):>7} {w.get('peak_precip', '-'):>6} {w.get('peak_wet', '-'):>6} {w.get('peak_snow', '-'):>6} "
              f"{r['mean']:8.2f} {delta:+6.2f} {r['gap12']:6.2f} {r['spread']:7.2f} {r['recoveries']:5d} {r['walls']:5d} {r['contacts']:4d} {r['warnings']:4d} {r['errors']:3d}")
        rows.append([args.track, args.difficulty, args.laps, args.race_seed, label, w.get('seed', ''), w.get('scenario', 'dry'), w.get('changes', ''), w.get('peak_precip', ''),
                     w.get('peak_wet', ''), w.get('peak_snow', ''), round(r['mean'], 2), round(delta, 2), round(r['gap12'], 2), round(r['spread'], 2),
                     r['recoveries'], r['walls'], r['contacts'], r['warnings'], r['errors']])
    if args.csv:
        with open(args.csv, 'w', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(['track', 'difficulty', 'laps', 'race_seed', 'case', 'weather_seed', 'scenario', 'changes', 'peak_precip', 'peak_wet', 'peak_snow',
                             'mean', 'delta_pct', 'gap12', 'spread', 'recoveries', 'walls', 'contacts', 'warnings', 'errors'])
            writer.writerows(rows)
    (out / 'weather-summary.json').write_text(json.dumps({'results': results, 'failures': failures}, indent=2) + '\n')
    print(f"\n{len(results)} races, {len(failures)} failed")
    return 1 if failures or any(r['errors'] for r in results.values()) else 0


if __name__ == '__main__':
    sys.exit(main())
