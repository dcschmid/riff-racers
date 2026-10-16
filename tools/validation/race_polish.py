#!/usr/bin/env python3
"""Replay full-distance race matrices through the existing native field probe.

Run under Xvfb, with RIFF_PROJECT_FILE pointing at an immutable archived build.
Raw logs and structured summaries stay in build/evidence, outside release content.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import statistics

TRACKS = ['iron_chorus', 'razorline_riot', 'machine_reign', 'frostfire_run', 'cathedral_of_ash']
MODES = ['warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set']


def fields(line):
    return dict(re.findall(r'(\w+)=([^\s]+)', line))


def read_race(path):
    text = Path(path).read_text()
    drivers = {}
    for line in text.splitlines():
        if 'RIFF_TELEMETRY ' in line:
            row = fields(line)
            drivers[int(row['id'])] = row
        elif 'RIFF_LAPS ' in line:
            row = fields(line)
            drivers[int(row['id'])]['lap_times'] = [float(n) for n in row.get('values', '').split(',') if n]
        elif 'RIFF_LAP_EVENTS ' in line:
            row = fields(line)
            drivers[int(row['id'])]['incident_laps'] = [int(n) for n in row.get('incident_laps', '').split(',') if n]
    return list(drivers.values())


def summarize(results):
    profiles = {}
    modes = {}
    for race in results:
        rows = race.get('telemetry', [])
        if not rows:
            continue
        ordered = sorted(rows, key=lambda r: int(r['position']))
        race['winner'] = ordered[0]['profile']
        race['winning_margin'] = round(float(ordered[1]['time'])-float(ordered[0]['time']), 3)
        mode = modes.setdefault(race['difficulty'], {'races': 0, 'attempts': 0, 'passes': 0, 'defenses': 0, 'contacts': 0, 'impacts': 0, 'mistakes': 0, 'resets': 0, 'late_gains': 0})
        mode['races'] += 1
        for row in rows:
            profile = profiles.setdefault(row['profile'], {'starts': 0, 'wins': 0, 'podiums': 0, 'positions': [], 'laps': [], 'clean_laps': [], 'contacts': 0, 'impacts': 0, 'attempts': 0, 'passes': 0, 'defenses': 0, 'mistakes': 0, 'resets': 0, 'shortcut_successes': 0, 'shortcut_attempts': 0, 'jump_successes': 0, 'jump_attempts': 0, 'leading': 0., 'battles': 0., 'late_gains': 0})
            profile['starts'] += 1
            position = int(row['position'])
            profile['wins'] += position == 1
            profile['podiums'] += position <= 3
            profile['positions'].append(position)
            laps = row['lap_times']
            # Standing starts and recorded incident laps do not establish clean pace.
            clean = [v for i, v in enumerate(laps, 1) if i > 1 and i not in row.get('incident_laps', [])]
            profile['laps'].extend(laps)
            profile['clean_laps'].extend(clean)
            for key in ('contacts', 'impacts', 'attempts', 'passes', 'defenses', 'mistakes', 'resets', 'late_gains'):
                value = int(row.get(key, 0))
                profile[key] += value
                mode[key] += value
            for key in ('leading', 'battles'):
                profile[key] += float(row.get(key, 0))
            for field, prefix in (('shortcuts', 'shortcut'), ('jumps', 'jump')):
                success, attempts = map(int, row[field].split('/'))
                profile[prefix+'_successes'] += success
                profile[prefix+'_attempts'] += attempts
    for profile in profiles.values():
        profile['average_position'] = round(statistics.mean(profile.pop('positions')), 2)
        for key in ('laps', 'clean_laps'):
            values = profile.pop(key)
            profile[key+'_stats'] = {'count': len(values), 'mean': round(statistics.mean(values), 3), 'median': round(statistics.median(values), 3), 'variance': round(statistics.pvariance(values), 3), 'best': min(values), 'worst': max(values)} if values else None
    return {'races': results, 'profiles': profiles, 'difficulties': modes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine')
    parser.add_argument('--tracks', default=','.join(TRACKS))
    parser.add_argument('--difficulties', default=','.join(MODES))
    parser.add_argument('--seeds', default='731')
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--profile', action='store_true', help='Sample native profiler throughout Legendary races')
    parser.add_argument('--laps', type=int, help='Bounded development race (default: the full difficulty distance)')
    parser.add_argument('--output', default='build/evidence/final-polish')
    args = parser.parse_args()
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    os.environ['RIFF_FOUNDATION_EVIDENCE'] = str(output)
    import foundation_probe
    jobs = [(track, mode, int(seed)) for track in args.tracks.split(',') for mode in args.difficulties.split(',') for seed in args.seeds.split(',')]
    results = []
    failures = []
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        pending = {executor.submit(foundation_probe.run, args.engine, mode, args.laps, seed=seed, track=track, profile=args.profile and mode=='legendary_set'): (track, mode, seed) for track, mode, seed in jobs}
        for future in as_completed(pending):
            case = pending[future]
            try:
                result = future.result()
                result['telemetry'] = read_race(result['log'])
                results.append(result)
            except Exception as exc:
                failures.append({'case': case, 'error': str(exc)})
                print('FIELD FAIL', case, str(exc)[-1500:], flush=True)
            report = summarize(results)
            report['failures'] = failures
            (output/'summary.json').write_text(json.dumps(report, indent=2)+'\n')
    print('MATRIX', len(results), 'passed;', len(failures), 'failed', flush=True)
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
