#!/usr/bin/env python3
"""S4-39: the audio cost of Sprint 4, measured BEFORE against AFTER on one machine in one session (Radeon 890M / Ryzen AI 9 HX 370).

Two builds, one engine: `before` is the S4-03 baseline commit (b22a90a, built into its own tree), `after` is the current HEAD; both archives run on the SAME debug engine binary, with the
configuration of the S4-03 protocol (baseline/protocol.md: 1280x720 nested Xwayland, vsync off, seed 731, 12 drivers, wave capture, quiet and unlocked machine, one engine at a time in a private
network namespace). The two arms ALTERNATE inside every repetition (before, after, after, before, ...) so that a drift of the machine (heat, other load, the compositor) hits both alike. Every run goes through
baseline.run_once: the same acceptance checks as S4-03 (a rejected attempt is kept next to the data and never counted).

    bench_ab.py facts  --out DIR --arm before=DIR/game.projectc --arm after=DIR/game.projectc
    bench_ab.py run    --out DIR --arm before=... --arm after=... [--only AB-01,AB-11] [--reps 3] [--arms-for AB-11=old,after] [--arm old=...]
    bench_ab.py report --out DIR [--csv FILE]            # benchmark-before-after.csv (one row per scenario and metric) + summary.json + report.md

Nothing is estimated: a metric a scenario cannot deliver (a fixture has no render benchmark) is `NOT MEASURED`. A difference counts as REAL only if the two arms' ranges (min..max of the valid runs) do not
overlap AND the median differs by more than 3 %; S4-03 measured 5-20 % of run-to-run noise in fps and frame time (12-performance.md, section 6), so a smaller difference is reported as `within spread`, never as a gain.
Run it with the QA interpreter: .cache/ui-qa/bin/python tools/audio_pipeline/bench_ab.py ...
"""
import argparse
import csv
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import baseline as bl  # noqa: E402

# metric -> (unit, better, label). better: 'lower' | 'higher' | 'info' (a number that has no good direction: a count of what the game did)
METRICS = {
    'fps': ('fps', 'higher'), 'median_ms': ('ms', 'lower'), 'p95_ms': ('ms', 'lower'), 'p99_ms': ('ms', 'lower'), 'max_ms': ('ms', 'lower'),
    'rss_mib_end': ('MiB', 'lower'), 'rss_mib_max': ('MiB', 'lower'), 'cpu_cores': ('cores', 'lower'), 'cpu_cores_audio_threads': ('cores', 'lower'), 'gpu_gfx_busy_pct': ('%', 'lower'),
    'voices_median': ('voices', 'info'), 'voices_max': ('voices', 'info'), 'loops_max': ('loops', 'info'), 'voices_managed_peak': ('voices', 'info'),
    'audio_update_ms_mean': ('ms', 'lower'), 'audio_update_ms_peak': ('ms', 'lower'), 'load_to_countdown_s': ('s', 'lower'), 'load_to_racing_s': ('s', 'lower'),
    'rec_window_lufs': ('LUFS', 'info'), 'rec_window_true_peak_dbtp': ('dBTP', 'info'), 'rec_clipped_samples': ('samples', 'lower'),
    'problem_lines': ('lines', 'lower'), 'audio_problem_lines': ('lines', 'lower'), 'script_errors': ('lines', 'lower'),
}
HEADLINE = ('fps', 'median_ms', 'p99_ms', 'rss_mib_max', 'cpu_cores_audio_threads', 'voices_max', 'audio_update_ms_mean', 'load_to_racing_s', 'audio_problem_lines', 'script_errors')
REAL_PCT = 3.0
MIN_RUNS = 3       # the package: at least three valid repetitions per arm; with fewer no difference is ever called real
PRIORITY = {     # why a scenario is measured, in this order (the paket's 'groesste Lastfaelle'); AUDIO-01..15 do not exist (12-performance.md section 2), the AB ids are ours
    'AB-01': (1, 'twelve drivers, full field'), 'AB-11': (1, 'twelve drivers, dense field (stress) - many drifts, bursts, weaves'), 'AB-07': (2, 'injected drifts, landings, collisions, pause/resume'),
    'AB-10': (2, 'pit stop with crew'), 'AB-09': (2, 'final lap'), 'AB-12': (2, 'eleven laps, the longest race'), 'AB-08': (3, 'menus, track select, race transition, music restart'),
    'AB-06': (3, 'single kart'), 'AB-02': (4, 'other track: Razorline Riot'), 'AB-03': (4, 'other track: Into the Cathedral'), 'AB-04': (4, 'other track: Thunderforge'),
    'AB-05': (4, 'other track: Frostfire Run')}


def parse_arms(items):
    """NAME=path/to/game.projectc[+key=value[+key=value]]: an arm can carry extra engine configs (a switch of one audio feature, for the decomposition of a cost). Returns {name: Path}."""
    arms = {}
    for item in items:
        name, _, rest = item.partition('=')
        arms[name] = Path(rest.split('+')[0]).resolve()
    return arms


def arm_configs(items):
    """{name: {key: value}} of the `+key=value` parts of the arms."""
    out = {}
    for item in items:
        name, _, rest = item.partition('=')
        out[name] = dict(part.split('=', 1) for part in rest.split('+')[1:])
    return out


def arm_order(rep, names):
    return list(names) if rep % 2 else list(reversed(names))


def label_of(sid, arm, rep):
    return '%s_%s_r%d' % (sid, arm, rep)


def split_label(label):
    head, _, rep = label.rpartition('_r')
    sid, _, arm = head.partition('_')
    return sid, arm, int(rep)


def facts(args):
    arms = parse_arms(args.arm)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = {'schema': 'rr-bench-ab/1', 'stamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'engine': bl.ENGINE_BIN.as_posix(), 'engine_sha256': bl.sha256_file(bl.ENGINE_BIN),
            'arms': {n: {'project': str(p), 'game_arcd_sha256': bl.sha256_file(p.parent / 'game.arcd'), 'game_projectc_sha256': bl.sha256_file(p)} for n, p in arms.items()},
            'machine': bl.machine_state()}
    (out / 'facts.json').write_text(json.dumps(data, indent=1))
    print(json.dumps({n: a['game_arcd_sha256'][:16] for n, a in data['arms'].items()}))
    return 0


def run(args):
    from dev_lib.common import ensure_private_netns
    ensure_private_netns([sys.executable, *sys.argv])
    if args.display == 'headless':
        bl.SCREEN_CHECK, bl.DISPLAY_MODE = False, 'existing'
    arms = parse_arms(args.arm)
    extra = arm_configs(args.arm)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    only = args.only.split(',') if args.only else list(PRIORITY)
    per = dict(item.split('=', 1) for item in args.arms_for)
    status = out / 'status.jsonl'
    for sid in only:
        names = per[sid].split(',') if sid in per else [n for n in ('before', 'after') if n in arms]
        for rep in range(1, args.reps + 1):
            for arm in arm_order(rep, names):
                label = label_of(sid, arm, rep)
                done = out / 'raw' / label / 'run.json'
                if done.exists() and json.loads(done.read_text()).get('accepted'):
                    print(label, 'already accepted', flush=True)
                    continue
                scenario = {**bl.BY_ID[sid], 'project': str(arms[arm])}
                if extra.get(arm):                                       # a decomposition arm: the same archive with one audio feature switched off (a development config of the game)
                    scenario['config'] = {**scenario['config'], **extra[arm]}
                for attempt in range(1, args.retries + 2):
                    t0 = time.time()
                    result = bl.run_once(scenario, label, out, None, args.max_wait_h * 3600, 'wave')
                    with status.open('a') as f:
                        f.write(json.dumps({'label': label, 'attempt': attempt, 'accepted': result['accepted'], 'failed_checks': [k for k, v in result['checks'].items() if not v], 'seconds': round(time.time() - t0)}) + '\n')
                    print(label, 'attempt', attempt, 'ACCEPTED' if result['accepted'] else 'REJECTED ' + ','.join(k for k, v in result['checks'].items() if not v), flush=True)
                    if result['accepted']:
                        break
                    (out / 'raw' / label / 'run.json').rename(out / 'raw' / label / ('rejected-attempt%d.json' % attempt))
    return 0


# ---- report: pure functions over rows (tests feed them known data) ---------------------------------------------------------------------------------
def stats(values):
    v = [x for x in values if x is not None]
    if not v:
        return None
    return {'median': round(statistics.median(v), 3), 'min': min(v), 'max': max(v), 'n': len(v)}


def compare(before, after, better, real_pct=REAL_PCT):
    """before/after: stats dicts (or None). Returns (delta_abs, delta_pct, verdict). REAL only if the ranges do not overlap and the medians differ by more than real_pct."""
    if before is None or after is None:
        return None, None, 'NOT MEASURED'
    d = round(after['median'] - before['median'], 3)
    pct = round(100.0 * d / before['median'], 1) if before['median'] else None
    if better == 'info':
        return d, pct, 'info'
    if before['n'] < MIN_RUNS or after['n'] < MIN_RUNS:
        return d, pct, 'too few runs (<%d)' % MIN_RUNS
    overlap = not (after['min'] > before['max'] or after['max'] < before['min'])
    if overlap or pct is None or abs(pct) <= real_pct:
        return d, pct, 'within spread' if d != 0 or overlap else 'equal'
    worse = d > 0 if better == 'lower' else d < 0
    return d, pct, 'AFTER WORSE (beyond spread)' if worse else 'AFTER BETTER (beyond spread)'


def paired(rows_by_arm, metric, a='before', b='after'):
    """Median of the per-repetition percentage change after against before, for repetitions in which BOTH arms have a valid run."""
    by_rep = {}
    for arm, rows in rows_by_arm.items():
        for r in rows:
            if r.get(metric) is not None:
                by_rep.setdefault(r['rep'], {})[arm] = r[metric]
    deltas = [100.0 * (v[b] - v[a]) / v[a] for v in by_rep.values() if a in v and b in v and v[a]]
    return round(statistics.median(deltas), 1) if deltas else None


def table_rows(runs, facts_data=None, target='after'):
    """runs: list of baseline.row_of rows with 'arm' and 'rep' added (valid runs only). One output row per scenario, arm pair and metric; every other arm is compared with `target` (the arm named `after`
    in the before/after table, the optimized build in the table of the optimization). The columns keep their names: `before_*` is the other arm, `after_*` the target."""
    out = []
    scenarios = sorted({r['scenario'] for r in runs}, key=lambda s: (PRIORITY.get(s, (9, ''))[0], s))
    for sid in scenarios:
        arms = sorted({r['arm'] for r in runs if r['scenario'] == sid}, key=lambda a: (a != 'before', a != 'after', a))
        if target not in arms:
            continue
        for base in [a for a in arms if a != target]:
            by_arm = {a: [r for r in runs if r['scenario'] == sid and r['arm'] == a] for a in (base, target)}
            for metric, (unit, better) in METRICS.items():
                sb, sa = stats([r.get(metric) for r in by_arm[base]]), stats([r.get(metric) for r in by_arm[target]])
                if sb is None and sa is None:
                    continue
                d, pct, verdict = compare(sb, sa, better)
                out.append({'scenario': sid, 'priority': PRIORITY.get(sid, (9, ''))[0], 'case': PRIORITY.get(sid, (9, ''))[1], 'before_arm': base, 'metric': metric, 'unit': unit, 'better': better,
                            'before_median': sb and sb['median'], 'before_min': sb and sb['min'], 'before_max': sb and sb['max'], 'before_n': sb and sb['n'],
                            'after_median': sa and sa['median'], 'after_min': sa and sa['min'], 'after_max': sa and sa['max'], 'after_n': sa and sa['n'],
                            'delta': d, 'delta_pct': pct, 'paired_delta_pct_median': paired(by_arm, metric, base, target), 'verdict': verdict,
                            'before_archive_sha256': ((facts_data or {}).get('arms', {}).get(base, {}).get('game_arcd_sha256') or '')[:16],
                            'after_archive_sha256': ((facts_data or {}).get('arms', {}).get(target, {}).get('game_arcd_sha256') or '')[:16]})
    return out


def aa_control(runs, sid, a='before', b='before_b', metrics=('fps', 'median_ms', 'p99_ms', 'audio_update_ms_mean')):
    """The same build twice in one session (the A/A control): how far two arms that are identical differ, in percent of the first arm's median."""
    out = {}
    reps = {r['rep'] for r in runs if r['scenario'] == sid and r['arm'] == a} & {r['rep'] for r in runs if r['scenario'] == sid and r['arm'] == b}       # only repetitions both arms ran: the later ones drift
    for metric in metrics:
        sa = stats([r.get(metric) for r in runs if r['scenario'] == sid and r['arm'] == a and r['rep'] in reps])
        sb = stats([r.get(metric) for r in runs if r['scenario'] == sid and r['arm'] == b and r['rep'] in reps])
        if sa and sb and sa['median']:
            out[metric] = {'a_median': sa['median'], 'b_median': sb['median'], 'diff_pct': round(100.0 * (sb['median'] - sa['median']) / sa['median'], 1), 'a_n': sa['n'], 'b_n': sb['n']}
    return out


def load_runs(out):
    runs = []
    for path in sorted((Path(out) / 'raw').glob('*/run.json')):
        r = json.loads(path.read_text())
        if not r.get('accepted'):
            continue
        row = bl.row_of(r)
        sid, arm, rep = split_label(r['label'])
        row.update(arm=arm, rep=rep, scenario=sid)
        runs.append(row)
    return runs


def report(args):
    out = Path(args.out)
    runs = load_runs(out)
    facts_data = json.loads((out / 'facts.json').read_text()) if (out / 'facts.json').is_file() else None
    rows = table_rows(runs, facts_data, args.target)
    csv_path = Path(args.csv) if args.csv else out / 'benchmark-before-after.csv'
    if rows:
        with open(csv_path, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    if runs:
        with open(out / 'runs.csv', 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(runs[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(sorted(runs, key=lambda r: (r['scenario'], r['arm'], r['rep'])))
    rejected = {}
    for p in (out / 'raw').glob('*/rejected-attempt*.json'):
        rejected[p.parent.name] = rejected.get(p.parent.name, 0) + 1
    summary = {'valid_runs': {}, 'rejected_attempts': rejected, 'headline': {}, 'aa_control': aa_control(runs, 'AB-01')}
    for r in runs:
        summary['valid_runs'].setdefault(r['scenario'], {}).setdefault(r['arm'], 0)
        summary['valid_runs'][r['scenario']][r['arm']] += 1
    for row in rows:
        if row['metric'] in HEADLINE:
            summary['headline'].setdefault(row['scenario'], {})['%s vs %s: %s' % (row['before_arm'], 'after', row['metric'])] = [row['before_median'], row['after_median'], row['delta_pct'], row['verdict']]
    (out / 'summary.json').write_text(json.dumps(summary, indent=1))
    lines = ['| scenario | case | vs | metric | before median [min..max] | after median [min..max] | delta % | paired % | verdict |', '|---|---|---|---|---|---|---|---|---|']
    for row in rows:
        if row['metric'] in HEADLINE:
            lines.append('| %s | %s | %s | %s | %s [%s..%s] n=%s | %s [%s..%s] n=%s | %s | %s | %s |' % (row['scenario'], row['case'], row['before_arm'], row['metric'], row['before_median'], row['before_min'], row['before_max'], row['before_n'],
                                                                                                     row['after_median'], row['after_min'], row['after_max'], row['after_n'], row['delta_pct'], row['paired_delta_pct_median'], row['verdict']))
    (out / 'report.md').write_text('\n'.join(lines) + '\n')
    print('%d valid runs, %d rows -> %s' % (len(runs), len(rows), csv_path))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[1])
    sub = parser.add_subparsers(dest='cmd', required=True)
    for name in ('facts', 'run', 'report'):
        p = sub.add_parser(name)
        p.add_argument('--out', required=True)
        if name != 'report':
            p.add_argument('--arm', action='append', default=[], help='NAME=path/to/game.projectc (the archive next to it is used)')
    r = sub.choices['run']
    r.add_argument('--only')
    r.add_argument('--reps', type=int, default=3)
    r.add_argument('--retries', type=int, default=2)
    r.add_argument('--arms-for', action='append', default=[], metavar='SID=a,b', help='the arms of one scenario, in place of before,after')
    r.add_argument('--max-wait-h', type=float, default=3.0)
    r.add_argument('--display', choices=['nested', 'headless'], default='nested', help='headless: run inside `gamescope --backend headless` (the caller starts it), no screen-lock gate; the same for every arm')
    sub.choices['report'].add_argument('--csv')
    sub.choices['report'].add_argument('--target', default='after', help='the arm every other arm is compared with (after; opt for the table of the optimization)')
    args = parser.parse_args(argv)
    return {'facts': facts, 'run': run, 'report': report}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
