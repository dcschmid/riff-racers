#!/usr/bin/env python3
"""S4-15: what the twelve-driver stress test costs - the old selection rule against the new one, on a quiet machine, vsync OFF.

The stress test (game/main/field_probe.lua, scenario AB-11 of baseline.py) is run through the baseline tool, so it has the same conditions as every S4-03 run: Radeon 890M, 1280x720,
unlocked screen, one engine at a time in a private network namespace, gated on a quiet machine (below 12 % busy), the real audio mixed by OpenAL Soft (the `sound` thread runs), seed 731.
Two builds are measured ALTERNATELY (old, new, new, old, ...) so a drift of the machine hits both alike. Per phase of the test (grid, streams, weave, burst, empty) and over the whole 44 s:
CPU of the `sound` thread, of the main thread and of the whole process in cores (0.5 s samples of /proc), the cost of the audio update per physics step (from the probe) and the REAL frame
times (the RR_PERF windows of the game, 5 s each, wall-clock deltas of the rendered frames; only windows that lie completely inside a phase count, so a short phase may have none: NOT MEASURED).
The probe itself runs in fixed_update with the constant physics step, so it can say nothing about frame times.

  field_cost.py run    --old DIR/game.projectc --new DIR/game.projectc --out DIR [--reps 3]
  field_cost.py report --out DIR [--json FILE]

Run it with the QA interpreter (numpy + soundfile): .cache/ui-qa/bin/python tools/audio_pipeline/field_cost.py ... Nothing is estimated: what is not in the samples is NOT MEASURED.
"""
import argparse
import csv
import gzip
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import baseline as bl  # noqa: E402
import field_stress  # noqa: E402

STATES = ('old', 'new')
METRICS = [('sound_cores', 'sound thread (cores)', 4), ('engine_cores', 'process (cores)', 3), ('main_cores', 'main thread (cores)', 3), ('audio_ms_mean', 'audio step per physics step (ms)', 3),
           ('fps', 'frames per second (avg)', 1), ('frame_ms_p50', 'frame time median (ms)', 2), ('frame_ms_p95', 'frame time p95 (ms, median of windows)', 2),
           ('frame_ms_p99', 'frame time p99 (ms, median of windows)', 2), ('frame_ms_max', 'frame time max (ms)', 2), ('perf_windows', '5 s frame windows behind the numbers', 0)]


def load_samples(path):
    """The rows of the gzip CSV that baseline.save_samples wrote, in the shape window_stats reads."""
    rows = []
    with gzip.open(path, 'rt', newline='') as f:
        for r in csv.DictReader(f):
            rows.append({'t': float(r['t']), 'rss_kib': int(r['rss_kib']), 'hwm_kib': int(r['hwm_kib']), 'threads': int(r['threads']), 'busy': int(r['sys_busy_ticks']),
                         'total': int(r['sys_total_ticks']), 'ticks': json.loads(r['ticks_by_thread']), 'drm': None})
    return rows


def windows_of(log):
    """[(name, start, end)] in wall-clock seconds from the `w=` the probe prints in its START and phase lines; None when the build does not print them."""
    start = re.search(r'FIELD_PROBE START racers=\d+ w=([\d.]+)', log)
    result = field_stress.parse(log)
    if not start or any('w' not in result['phases'].get(name, {}) for name in field_stress.PHASES):
        return None, result
    out, t0 = [], float(start[1])
    for name in field_stress.PHASES:
        out.append((name, t0, float(result['phases'][name]['w'])))
        t0 = float(result['phases'][name]['w'])
    return out, result


def cpu(rows, t0, t1):
    stats = bl.window_stats(rows, t0, t1)
    if stats is None:
        return {}
    by = stats['cpu_by_thread']
    return {'sound_cores': by.get('sound', 0.0), 'engine_cores': stats['cpu_cores_total'], 'main_cores': by.get('Main', 0.0), 'other_cpu_pct': stats['other_cpu_pct'], 'window_s': stats['window_s']}


def frames_of(log, t0, t1):
    """The real frame times of the RR_PERF windows that lie completely inside [t0, t1] ({'perf_windows': 0} when there is none)."""
    s = bl.perf.summarize_frames(bl.perf.perf_windows(log, t0, t1))
    if not s.get('windows'):
        return {'perf_windows': 0}
    return {'perf_windows': s['windows'], 'fps': s['avg_fps'], 'frame_ms_p50': s['median_frametime_ms'], 'frame_ms_p95': s['p95_ms_median_of_windows'],
            'frame_ms_p99': s['p99_ms_median_of_windows'], 'frame_ms_max': s['max_frame_ms']}


def measure(folder):
    """One accepted run -> {'phases': {name: {metric: value}}, 'total': {...}, 'conditions': {...}} (None when the run is missing or was not accepted)."""
    done = Path(folder) / 'run.json'
    if not done.exists():
        return None
    run = json.loads(done.read_text())
    log = (Path(folder) / 'engine.log').read_text(errors='replace')
    windows, result = windows_of(log)
    if windows is None:
        return {'label': run['label'], 'accepted': run['accepted'], 'error': 'the probe lines carry no wall-clock time (w=): NOT MEASURED per phase'}
    rows = load_samples(Path(folder) / 'samples.csv.gz')
    phases, steps_sum, audio_ms = {}, 0, 0.0
    for name, t0, t1 in windows:
        p = result['phases'][name]
        phases[name] = {'steps': p['steps'], 'seconds': p['seconds'], 'audio_ms_mean': p['audio_ms_mean'], **frames_of(log, t0, t1), **cpu(rows, t0, t1)}
        steps_sum += p['steps']
        audio_ms += p['audio_ms_mean'] * p['steps']
    seconds = sum(result['phases'][n]['seconds'] for n in field_stress.PHASES)
    total = {'steps': steps_sum, 'seconds': round(seconds, 1), 'audio_ms_mean': round(audio_ms / steps_sum, 4), **frames_of(log, windows[0][1], windows[-1][2]), **cpu(rows, windows[0][1], windows[-1][2])}
    return {'label': run['label'], 'accepted': run['accepted'], 'phases': phases, 'total': total,
            'conditions': {'gate_busy_pct': run['gate'].get('busy_pct'), 'other_cpu_pct': total.get('other_cpu_pct'), 'load1': run['screen_before'].get('load1'), 'exit_code': run['exit_code'],
                           'probe_passed': result['passed'], 'rr_perf': run.get('frames_rr_perf')}}


def spread(values, digits):
    values = sorted(values)
    return {'median': round(statistics.median(values), digits), 'min': round(values[0], digits), 'max': round(values[-1], digits), 'n': len(values)}


def summarize(runs):
    """runs: {'old': [measure...], 'new': [...]} -> {state: {phase|'total': {metric: {median,min,max,n}}}} over the accepted runs."""
    out = {}
    for state, items in runs.items():
        good = [r for r in items if r and r.get('accepted') and 'phases' in r]
        out[state] = {'runs': len(good)}
        for scope in [*field_stress.PHASES, 'total']:
            cells = {}
            for key, _, digits in METRICS:
                values = [(r['total'] if scope == 'total' else r['phases'][scope]).get(key) for r in good]
                values = [v for v in values if v is not None]
                if values:
                    cells[key] = spread(values, digits)
            out[state][scope] = cells
    return out


def compare(summary, key, scope):
    """'same' | 'new higher' | 'new lower' | 'inside the scatter': the intervals [min..max] of the two states do not overlap -> a real difference of this measurement; else not separable."""
    old, new = summary['old'].get(scope, {}).get(key), summary['new'].get(scope, {}).get(key)
    if not old or not new:
        return 'NOT MEASURED'
    if new['min'] > old['max']:
        return 'new higher (separable)'
    if new['max'] < old['min']:
        return 'new lower (separable)'
    return 'inside the scatter'


def table(summary):
    lines = ['| scope | metric | old (median [min..max]) | new (median [min..max]) | verdict |', '|---|---|---|---|---|']
    for scope in [*field_stress.PHASES, 'total']:
        for key, label, _ in METRICS:
            old, new = summary['old'].get(scope, {}).get(key), summary['new'].get(scope, {}).get(key)
            if not old or not new:
                continue
            cell = lambda c: '%s [%s..%s]' % (c['median'], c['min'], c['max'])
            lines.append('| %s | %s | %s | %s | %s |' % (scope, label, cell(old), cell(new), compare(summary, key, scope)))
    return '\n'.join(lines)


def read_runs(out):
    runs = {state: [] for state in STATES}
    for folder in sorted((Path(out) / 'raw').glob('*_r*')):
        state = folder.name.split('_')[0]
        if state in runs:
            runs[state].append(measure(folder))
    return runs


def cmd_run(args):
    bl.ensure_private_netns([sys.executable, *sys.argv])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    projects = {'old': Path(args.old).resolve(), 'new': Path(args.new).resolve()}
    manifest = {'commit': bl.git('rev-parse', 'HEAD').strip(), 'reps': args.reps, 'order': 'alternating', 'scenario': 'AB-11',
                'builds': {s: {'project': str(p), 'game_arcd_sha256': bl.sha256_file(p.parent / 'game.arcd')} for s, p in projects.items()}}
    bl.write_json(out / 'manifest.json', manifest)
    for rep in range(1, args.reps + 1):
        for state in (STATES if rep % 2 else STATES[::-1]):           # alternate which state goes first
            label = '%s_r%d' % (state, rep)
            if (out / 'raw' / label / 'run.json').exists() and json.loads((out / 'raw' / label / 'run.json').read_text()).get('accepted'):
                print(label, 'already accepted', flush=True)
                continue
            scenario = {**bl.BY_ID['AB-11'], 'project': str(projects[state])}
            for attempt in range(1, args.retries + 2):
                result = bl.run_once(scenario, label, out, None, args.max_wait_h * 3600, 'wave')
                print(label, 'attempt', attempt, 'ACCEPTED' if result['accepted'] else 'REJECTED ' + ','.join(k for k, v in result['checks'].items() if not v), flush=True)
                if result['accepted']:
                    break
                (out / 'raw' / label / 'run.json').rename(out / 'raw' / label / ('rejected-attempt%d.json' % attempt))
    return cmd_report(args)


def cmd_report(args):
    out = Path(args.out)
    runs = read_runs(out)
    summary = summarize(runs)
    manifest = json.loads((out / 'manifest.json').read_text()) if (out / 'manifest.json').exists() else {}
    document = {'manifest': manifest, 'summary': summary, 'runs': runs}
    path = Path(args.json) if getattr(args, 'json', None) else out / 'summary.json'
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + '\n')
    print('runs accepted: old %d, new %d' % (summary['old']['runs'], summary['new']['runs']))
    print(table(summary))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    run = sub.add_parser('run')
    run.add_argument('--old', required=True)
    run.add_argument('--new', required=True)
    run.add_argument('--reps', type=int, default=3)
    run.add_argument('--retries', type=int, default=2)
    run.add_argument('--max-wait-h', type=float, default=1.0, help='how long one run may wait for an unlocked, quiet machine')
    report = sub.add_parser('report')
    for p in (run, report):
        p.add_argument('--out', required=True)
        p.add_argument('--json')
    args = parser.parse_args(argv)
    return {'run': cmd_run, 'report': cmd_report}[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
