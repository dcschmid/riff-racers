#!/usr/bin/env python3
"""S4-16: what a change of the audio costs in a REAL race - two builds, run alternately through the baseline tool (scenario AB-01: Iron Chorus, twelve drivers, autoplay, vsync off, quiet gate,
the real audio mixed by OpenAL Soft, 90 s of racing measured after a 30 s warm-up).

Per run: the audio step of the game's own debug line (`update_ms` mean and the p95 bucket, every audio module of a physics step), the CPU of the `sound` thread and of the main thread in cores
(/proc, 0.5 s samples), and the real frame times (RR_PERF windows). Per state the median and the range of the runs; two states are called different only when their ranges do not overlap.

    race_cost.py run    --old DIR/game.projectc --new DIR/game.projectc --out DIR [--reps 4] [--scenario AB-01]
    race_cost.py report --out DIR
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import baseline as bl  # noqa: E402

STATES = ('old', 'new')
METRICS = [('update_ms_mean', 'audio step per physics step, mean (ms)', 3), ('update_ms_p95_bucket', 'audio step p95 bucket (ms)', 2), ('sound_cores', 'sound thread (cores)', 4),
           ('main_cores', 'main thread (cores)', 3), ('fps', 'frames per second (avg)', 1), ('frame_ms_p50', 'frame time median (ms)', 2), ('frame_ms_p95', 'frame time p95 (ms, median of windows)', 2),
           ('frame_ms_max', 'frame time max (ms)', 2)]


def measure(folder):
    done = Path(folder) / 'run.json'
    if not done.exists():
        return None
    run = json.loads(done.read_text())
    debug = run.get('audio_debug') or {}
    window = run.get('window') or {}
    by = window.get('cpu_by_thread') or {}
    frames = run.get('frames_rr_perf') or {}
    values = {'update_ms_mean': debug.get('update_ms_mean'), 'update_ms_p95_bucket': debug.get('update_ms_p95_bucket'), 'sound_cores': by.get('sound'), 'main_cores': by.get('Main'),
              'fps': frames.get('avg_fps'), 'frame_ms_p50': frames.get('median_frametime_ms'), 'frame_ms_p95': frames.get('p95_ms_median_of_windows'), 'frame_ms_max': frames.get('max_frame_ms')}
    return {'label': run['label'], 'accepted': run['accepted'], 'values': values, 'managed_peak': debug.get('managed_peak'), 'other_cpu_pct': window.get('other_cpu_pct'),
            'gate_busy_pct': run['gate'].get('busy_pct'), 'recording_peak_db': (run.get('recording') or {}).get('peak_dbfs')}


def spread(values, digits):
    values = sorted(values)
    return {'median': round(statistics.median(values), digits), 'min': round(values[0], digits), 'max': round(values[-1], digits), 'n': len(values)}


def summarize(runs):
    out = {}
    for state, items in runs.items():
        good = [r for r in items if r and r['accepted']]
        out[state] = {'runs': len(good)}
        for key, _, digits in METRICS:
            values = [r['values'][key] for r in good if r['values'].get(key) is not None]
            if values:
                out[state][key] = spread(values, digits)
    return out


def compare(summary, key):
    old, new = summary['old'].get(key), summary['new'].get(key)
    if not old or not new:
        return 'NOT MEASURED'
    if new['min'] > old['max']:
        return 'new higher (separable)'
    if new['max'] < old['min']:
        return 'new lower (separable)'
    return 'inside the scatter'


def table(summary):
    lines = ['| metric | old (median [min..max]) | new (median [min..max]) | verdict |', '|---|---|---|---|']
    for key, label, _ in METRICS:
        old, new = summary['old'].get(key), summary['new'].get(key)
        if old and new:
            cell = lambda c: '%s [%s..%s]' % (c['median'], c['min'], c['max'])
            lines.append('| %s | %s | %s | %s |' % (label, cell(old), cell(new), compare(summary, key)))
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
    bl.write_json(out / 'manifest.json', {'commit': bl.git('rev-parse', 'HEAD').strip(), 'scenario': args.scenario, 'reps': args.reps, 'order': 'alternating',
                                           'builds': {s: {'project': str(p), 'game_arcd_sha256': bl.sha256_file(p.parent / 'game.arcd')} for s, p in projects.items()}})
    for rep in range(1, args.reps + 1):
        for state in (STATES if rep % 2 else STATES[::-1]):
            label = '%s_r%d' % (state, rep)
            done = out / 'raw' / label / 'run.json'
            if done.exists() and json.loads(done.read_text()).get('accepted'):
                print(label, 'already accepted', flush=True)
                continue
            scenario = {**bl.BY_ID[args.scenario], 'project': str(projects[state])}
            for attempt in range(1, args.retries + 2):
                result = bl.run_once(scenario, label, out, None, args.max_wait_h * 3600, 'wave')
                print(label, 'attempt', attempt, 'ACCEPTED' if result['accepted'] else 'REJECTED ' + ','.join(k for k, v in result['checks'].items() if not v), flush=True)
                if result['accepted']:
                    break
                done.rename(out / 'raw' / label / ('rejected-attempt%d.json' % attempt))
    return cmd_report(args)


def cmd_report(args):
    out = Path(args.out)
    runs = read_runs(out)
    summary = summarize(runs)
    (out / 'summary.json').write_text(json.dumps({'summary': summary, 'runs': runs}, indent=2, sort_keys=True) + '\n')
    print('runs accepted: old %d, new %d' % (summary['old']['runs'], summary['new']['runs']))
    print(table(summary))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    run = sub.add_parser('run')
    run.add_argument('--old', required=True)
    run.add_argument('--new', required=True)
    run.add_argument('--reps', type=int, default=4)
    run.add_argument('--retries', type=int, default=2)
    run.add_argument('--scenario', default='AB-01')
    run.add_argument('--max-wait-h', type=float, default=1.0)
    report = sub.add_parser('report')
    for p in (run, report):
        p.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    return {'run': cmd_run, 'report': cmd_report}[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
