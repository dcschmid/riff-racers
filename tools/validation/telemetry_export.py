#!/usr/bin/env python3
"""Self-describing export of ONE engine run's existing telemetry lines (Sprint 5, S5-03). Development evidence, not shipped; reads a log, never starts a game.

The game already prints its race data: RIFF_BUILD (build, commit), CAPINFO / CAPGRID / CAP (10 Hz samples) / CAPEV (events) with `racing.cap_log=1`
(game/main/devcap.lua), RIFF_TELEMETRY with `racing.ai_telemetry=1` (game/core/race/telemetry.lua). Those lines are positional arrays with no column names
and no units. This script adds exactly that: a test id, the declared conditions the game cannot know, column names with units, and a status per field
(MEASURED / DERIVED / DECLARED / NOT MEASURED). It writes <out>/<test-id>.json and <out>/<test-id>_samples.csv. It adds no instrumentation to the game.

    python3 tools/validation/telemetry_export.py ENGINE.log --test-id ID --input METHOD --weather W [--seed N] [--out DIR] [--active-drivers N]

Exit 0 = every required field is filled; exit 2 = a required field is empty (listed on stderr, the files are still written with `missing_required`).
Wall-clock stamps (`w`) differ between two identical runs; compare two exports with `--compare A.json B.json` (ignores the wall clock `w`, `created_utc`, `test_id`; compares the sample CSV too).
"""
import argparse, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib import common  # noqa: E402  (host_facts, git: the environment collector of the Sprint 6 bug reports)

SCHEMA = 'riff-telemetry-export/1'
# One CAP sample row per kart, in the order game/main/devcap.lua `sample` writes it. Units: metres and seconds of the game's own world (a kart's `speed` is m/s).
COLUMNS = [('driver_id', '1'), ('position', 'place'), ('laps_completed', 'laps'), ('track_distance_m', 'm'), ('track_lateral_m', 'm'), ('speed_m_s', 'm/s'),
           ('airborne', '0/1'), ('drifting', '0/1'), ('boost_active', '0/1'), ('finished', '0/1'), ('x_m', 'm'), ('z_m', 'm'), ('y_m', 'm'),
           ('finish_time_s', 's (0 until finished)'), ('pit_state', 'state'), ('pit_service_progress', '0..1'), ('tyre_condition', '0..1'), ('tyre_compound', 'id'),
           ('throttle', '0..1'), ('brake', '0..1'), ('steer', '-1..1 (+ = left)')]      # throttle and brake come with S5-05, steer with S5-06; a log of an older build has 18 (before S5-05) or 20 columns per row (the cells stay empty)
REQUIRED = ['test_id', 'commit', 'engine_version', 'platform', 'track', 'difficulty', 'laps', 'seed', 'active_drivers', 'input_method', 'weather', 'resolution']
# What the package asks for and where it comes from (None = no source in the game: NOT MEASURED).
FIELDS = {
    'speed': ('MEASURED', 'CAP column speed_m_s, 10 Hz'), 'steering_value': ('MEASURED', 'CAP column steer (-1..1, + = left; the value the kart was given, kart.visual_steer); builds before S5-06 do not write it'),
    'throttle_brake': ('MEASURED', 'CAP columns throttle and brake (0..1, the pedals the kart was given); builds before S5-05 do not write them'),
    'drift_phase': ('MEASURED', 'CAP column drifting (0/1) plus CAPEV drift_start / drift_boost; the charge tier is not sampled'),
    'ground_contact': ('MEASURED', 'CAP column airborne (0/1)'), 'tyre_state': ('MEASURED', 'CAP columns tyre_condition and tyre_compound (1 / "dry" when the kart has no tyre set: not distinguishable)'),
    'weather': ('DECLARED', 'not in the samples; the runner declares it (a race without weather options is dry and clear, game/main/runtime.lua)'),
    'pit_events': ('DERIVED', 'pit_state transitions of the 10 Hz samples (game bus events pit_release / pit_stop_done / tyres_fitted are not in CAPEV)'),
    'shortcuts': ('MEASURED', 'CAPEV special_route_enter / complete / failed'), 'jumps': ('MEASURED', 'CAPEV jump / land / jump_landing'),
    'collisions': ('PARTIAL', 'CAPEV race_incident (consolidated episodes); single contacts only in RIFF_TELEMETRY counters (ai_telemetry=1)'),
    'result_time': ('MEASURED', 'CAP column finish_time_s (the kart\'s exact finish time, rounded to 0.01 s)'),
}


def tagged(text, tag):
    """Payloads of every `<prefix>: TAG payload` log line."""
    return [m.group(1) for m in re.finditer(r'SCRIPT: ' + re.escape(tag) + r' (.*)', text)]


def parse(text):
    info = next((json.loads(p) for p in tagged(text, 'CAPINFO')), {})
    grid = next((json.loads(p) for p in tagged(text, 'CAPGRID')), [])
    samples = [json.loads(p) for p in tagged(text, 'CAP')]
    events = [json.loads(p) for p in tagged(text, 'CAPEV')]
    build = dict(re.findall(r'(\w+)=(\S+)', next(iter(tagged(text, 'RIFF_BUILD')), '')))
    telemetry = []
    for line in tagged(text, 'RIFF_TELEMETRY'):
        telemetry.append({k: (float(v) if re.fullmatch(r'-?\d+(\.\d+)?', v) else v) for k, v in re.findall(r'(\w+)=(\S+)', line)})
    return info, grid, samples, events, build, telemetry


def derived_pit(samples):
    out, last = [], {}
    for s in samples:
        for row in s['k']:
            driver, state = row[0], row[14]
            if driver in last and last[driver] != state:
                out.append({'t_race_s': s['t'], 'driver_id': driver, 'from': last[driver], 'to': state, 'source': 'derived from 10 Hz CAP samples'})
            last[driver] = state
    return out


def export(log_path, args):
    text = Path(log_path).read_text(errors='replace')
    info, grid, samples, events, build, telemetry = parse(text)
    host = common.host_facts(text)
    final = {}
    for s in samples:
        for row in s['k']:
            final[row[0]] = row
    results = [{'driver_id': d, 'position': r[1], 'laps_completed': r[2], 'finished': bool(r[9]), 'finish_time_s': r[13] or None} for d, r in sorted(final.items())]
    seed = info.get('seed', args.seed)
    seed_source = 'MEASURED (CAPINFO)' if 'seed' in info else 'DECLARED (runner)' if args.seed is not None else 'NOT MEASURED'
    width = samples[0].get('width') if samples else None
    manifest = {
        'schema': SCHEMA, 'test_id': args.test_id,
        'conditions': {
            'track': info.get('track'), 'difficulty': info.get('difficulty'), 'laps': info.get('laps'), 'track_length_m': info.get('length'),
            'seed': seed, 'seed_source': seed_source, 'active_drivers': args.active_drivers or info.get('drivers'),
            'input_method': args.input, 'weather': args.weather, 'weather_source': 'DECLARED (runner)',
            'resolution': f"{width}x{samples[0].get('height')}" if width else None},
        'build': {'commit': build.get('commit'), 'version': build.get('version'), 'channel': build.get('channel'), 'platform': build.get('platform'),
                  'architecture': build.get('architecture'), 'build_id': build.get('build'), 'dirty': build.get('dirty'), 'engine_version': host.get('engine_version'),
                  'graphics_backend': host.get('graphics_backend'), 'gpu': host.get('gpu')},
        'host': {k: host[k] for k in ('os', 'kernel', 'machine')},
        'grid': [{'driver_id': g[0], 'driver': g[1], 'kart': g[2], 'grid_slot': g[3], 'type': g[4]} for g in grid],
        'columns': [{'name': n, 'unit': u} for n, u in COLUMNS], 'sample_rate': 'about 10 Hz of race time; the spacing follows the frames (see the doc)',
        'sample_count': len(samples), 'events': [{'name': e.get('e'), 't_race_s': e.get('te', e.get('t')), 'wall_s': e.get('w'), 'data': {k: v for k, v in e.items() if k not in ('e', 't', 'te', 'w')}} for e in events],
        'pit_transitions': derived_pit(samples), 'results': results, 'ai_telemetry': telemetry,
        'field_status': {k: {'status': v[0] or 'NOT MEASURED', 'source': v[1]} for k, v in FIELDS.items()},
        'export': {'script': 'tools/validation/telemetry_export.py', 'created_utc': common.utc_stamp(), 'source_log': Path(log_path).name}}
    flat = {'test_id': args.test_id, 'commit': build.get('commit'), 'engine_version': host.get('engine_version'), 'platform': build.get('platform'), **manifest['conditions']}
    if not any(len(row) >= 20 for s in samples for row in s['k']):
        manifest['field_status']['throttle_brake'] = {'status': 'NOT MEASURED', 'source': 'this log has 18 columns per CAP row (a build before S5-05)'}
    if not any(len(row) >= len(COLUMNS) for s in samples for row in s['k']):
        manifest['field_status']['steering_value'] = {'status': 'NOT MEASURED', 'source': 'this log has fewer than 21 columns per CAP row (a build before S5-06)'}
    manifest['missing_required'] = [k for k in REQUIRED if flat.get(k) in (None, '', 'unknown')]
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    (out / f'{args.test_id}.json').write_text(json.dumps(manifest, indent=1, sort_keys=False) + '\n')
    with (out / f'{args.test_id}_samples.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['t_race_s', 'wall_s'] + [f'{n} [{u}]' for n, u in COLUMNS])
        for s in samples:
            for row in s['k']:
                writer.writerow([s['t'], s.get('w')] + row + [''] * (len(COLUMNS) - len(row)))
    return manifest


def comparable(path):
    m = json.loads(Path(path).read_text())
    m.pop('export', None); m['test_id'] = None
    for e in m['events']: e['wall_s'] = None
    samples = Path(path).with_name(Path(path).stem + '_samples.csv')      # the sample table is part of the run: compare it too, without the wall-clock column
    with samples.open() as stream:
        m['samples'] = [row[:1] + row[2:] for row in csv.reader(stream)]
    return m


def main(argv):
    p = argparse.ArgumentParser(description=(__doc__ or "").split('\n')[0])
    p.add_argument('log', nargs='?'); p.add_argument('--test-id'); p.add_argument('--seed', type=int); p.add_argument('--input'); p.add_argument('--weather')
    p.add_argument('--active-drivers', type=int); p.add_argument('--out', default=str(ROOT / 'build/evidence/telemetry')); p.add_argument('--compare', nargs=2)
    args = p.parse_args(argv)
    if args.compare:
        a, b = (comparable(x) for x in args.compare)
        same = a == b
        print('IDENTICAL (ignoring wall clock, created_utc, test_id)' if same else 'DIFFERENT')
        return 0 if same else 1
    if not args.log or not args.test_id: p.error('LOG and --test-id are required')
    manifest = export(args.log, args)
    print(f"EXPORT {args.test_id}: {manifest['sample_count']} samples, {len(manifest['events'])} events, {len(manifest['pit_transitions'])} pit transitions -> {args.out}")
    if manifest['missing_required']:
        print('MISSING REQUIRED: ' + ', '.join(manifest['missing_required']), file=sys.stderr); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
