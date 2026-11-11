#!/usr/bin/env python3
"""Aggregate an interleaved A/B series into baseline.csv / candidate.csv / comparison.csv / summary.md.

Usage: aggregate.py RESULTS_DIR

Input : RESULTS_DIR/<side>_<scenario>_r<k>.json   side in {baseline, candidate}
Rules : * a run counts only if valid (benchmark exit 0, racing window valid, requested render size reached, GPU confirmed)
        * both sides must report the pinned engine versions (1.14.0 vs 1.14.1) and the same size/backend/tier
        * per scenario/side the MEDIAN over runs is reported, with the min-max range
        * a difference is REPRODUCIBLE only if the run ranges of the two sides do not overlap
          (with n=3 per side that is the strictest honest statement; anything else is WITHIN NOISE)
        * warning levels from the brief (median frametime +5 %, P99 +10 %) flag a difference, they do not decide on their own
        * runs with a foreign engine or more than CONTAMINATION_CPU % non-engine CPU are counted per side
Memory: RSS, PSS, drm-memory-vram/gtt are separate views of the same DRAM and are never added.
"""
import csv, json, statistics, sys
from collections import defaultdict
from pathlib import Path

CONTAMINATION_CPU = 8.0
METRICS = [  # key path, label, unit scale, lower is better
    (('fps',), 'fps', 1, False), (('median_ms',), 'frametime_median_ms', 1, True), (('p95_ms',), 'frametime_p95_ms', 1, True),
    (('p99_ms',), 'frametime_p99_ms', 1, True), (('max_ms',), 'frametime_max_ms', 1, True),
    (('host', 'rss_kb_mean'), 'rss_mean_mib', 1 / 1024, True), (('host', 'vm_hwm_kb'), 'rss_peak_mib', 1 / 1024, True),
    (('host', 'pss_kb_mean'), 'pss_mean_mib', 1 / 1024, True),
    (('host', 'drm_vram_kib_max'), 'gpu_driver_vram_peak_mib', 1 / 1024, True),
    (('host', 'drm_gtt_kib_max'), 'gpu_driver_gtt_peak_mib', 1 / 1024, True),
    (('host', 'proc_cpu_pct'), 'engine_cpu_pct_of_one_core', 1, True),
    (('host', 'gpu_engine_gfx_busy_pct'), 'engine_gpu_gfx_busy_pct', 1, True),
    (('host', 'rss_slope_kb_per_min'), 'rss_slope_kib_per_min', 1 / 1, True),
]


def dig(d, path):
    for key in path:
        if not isinstance(d, dict) or key not in d:
            return None
        d = d[key]
    return d if isinstance(d, (int, float)) else None


def contaminated(run):
    host = run.get('host', {})
    return bool(host.get('foreign_engines_max')) or (host.get('other_cpu_pct') or 0) > CONTAMINATION_CPU


def load(results):
    runs = defaultdict(lambda: defaultdict(list))
    rejected = []
    for p in sorted(results.glob('*_r[0-9]*.json')):
        if '.contaminated' in p.name:
            continue                      # discarded attempts are kept as evidence only
        try:
            d = json.loads(p.read_text())
        except ValueError:
            continue
        side, _, rest = p.stem.partition('_')
        scenario = rest.rsplit('_r', 1)[0]
        if side not in ('baseline', 'candidate'):
            continue
        if not d.get('valid') or d.get('hardware') != 'hardware':
            rejected.append((p.stem, 'invalid run (exit %s, scope %s)' % (d.get('runner_exit'), d.get('sample_scope'))))
            continue
        expect = '1.14.0' if side == 'baseline' else '1.14.1'
        if d.get('engine') != expect:
            rejected.append((p.stem, 'engine reports %s, expected %s' % (d.get('engine'), expect)))
            continue
        runs[scenario][side].append(d)
    return runs, rejected


def summarize(rs):
    out = {'runs': len(rs), 'contaminated_runs': sum(contaminated(r) for r in rs)}
    for path, label, scale, _ in METRICS:
        values = [dig(r, path) * scale for r in rs if dig(r, path) is not None]
        out[label] = (statistics.median(values), min(values), max(values)) if values else None
    out['conditions'] = (
        '+'.join(sorted({str(r.get('tier')) for r in rs})),
        '+'.join(sorted({'%sx%s' % (r.get('width'), r.get('height')) for r in rs})),
        '+'.join(sorted({str(r.get('backend')) for r in rs})))
    return out


MIN_RUNS = 3


def judge(lower_better, b, c, n_b, n_c):
    if b is None or c is None:
        return 'NOT MEASURED', None
    delta = (c[0] - b[0]) / b[0] * 100 if b[0] else 0.0
    if min(n_b, n_c) < MIN_RUNS:
        return 'INSUFFICIENT RUNS (<%d)' % MIN_RUNS, delta
    separated = c[1] > b[2] or c[2] < b[1]          # the min-max ranges of the two sides do not overlap
    if not separated:
        return 'WITHIN NOISE', delta
    worse = delta > 0 if lower_better else delta < 0
    return ('REPRODUCIBLE WORSE' if worse else 'REPRODUCIBLE BETTER'), delta


def main():
    results = Path(sys.argv[1])
    runs, rejected = load(results)
    rows, base_rows, cand_rows, notes = [], [], [], []
    for scenario in sorted(runs):
        sides = runs[scenario]
        if not sides['baseline'] or not sides['candidate']:
            notes.append('%s: BLOCKED - valid runs baseline=%d candidate=%d' % (scenario, len(sides['baseline']), len(sides['candidate'])))
            continue
        sb, sc = summarize(sides['baseline']), summarize(sides['candidate'])
        comparable = sb['conditions'] == sc['conditions']
        for s, target in ((sb, base_rows), (sc, cand_rows)):
            for _, label, _, _ in METRICS:
                v = s[label]
                target.append([scenario, label, 'NOT MEASURED' if v is None else round(v[0], 3), '' if v is None else round(v[1], 3),
                               '' if v is None else round(v[2], 3), s['runs'], s['contaminated_runs']])
        for _, label, _, lower in METRICS:
            b, c = sb[label], sc[label]
            verdict, delta = judge(lower, b, c, sb['runs'], sc['runs']) if comparable else ('NOT COMPARABLE', None)
            warning = ''
            if delta is not None and label == 'frametime_median_ms' and delta > 5:
                warning = 'above the +5% median-frametime warning level'
            if delta is not None and label == 'frametime_p99_ms' and delta > 10:
                warning = 'above the +10% P99 warning level'
            if delta is not None and label in ('rss_mean_mib', 'pss_mean_mib') and delta > 10:
                warning = 'RSS/PSS more than 10% higher'
            rows.append([scenario, label, '' if b is None else round(b[0], 3), '' if c is None else round(c[0], 3),
                         '' if delta is None else round(delta, 2), '' if b is None else '%s..%s' % (round(b[1], 2), round(b[2], 2)),
                         '' if c is None else '%s..%s' % (round(c[1], 2), round(c[2], 2)), verdict, warning,
                         sb['runs'], sc['runs'], sb['contaminated_runs'], sc['contaminated_runs']])
    head = ['scenario', 'metric', 'median', 'min', 'max', 'runs', 'contaminated_runs']
    for name, data in (('baseline.csv', base_rows), ('candidate.csv', cand_rows)):
        with (results / name).open('w', newline='') as f:
            w = csv.writer(f)
            w.writerow(head)
            w.writerows(data)
    with (results / 'comparison.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['scenario', 'metric', 'baseline_1.14.0', 'candidate_1.14.1', 'delta_pct', 'baseline_range', 'candidate_range',
                    'verdict', 'warning', 'n_baseline', 'n_candidate', 'contaminated_baseline', 'contaminated_candidate'])
        w.writerows(rows)
    lines = ['# Level-1 summary (generated by aggregate.py)', '',
             'Median of valid runs. REPRODUCIBLE = the min-max ranges of both sides do not overlap; otherwise WITHIN NOISE.', '']
    by_scenario = defaultdict(list)
    for r in rows:
        by_scenario[r[0]].append(r)
    for scenario, items in by_scenario.items():
        lines += ['## ' + scenario, '', '| metric | 1.14.0 | 1.14.1 | delta | verdict | n b/c | contaminated b/c |', '|---|---:|---:|---:|---|---|---|']
        for r in items:
            lines.append('| %s | %s | %s | %s | %s%s | %s/%s | %s/%s |' % (
                r[1], r[2], r[3], '' if r[4] == '' else '%+.2f %%' % r[4], r[7], (' - ' + r[8]) if r[8] else '', r[9], r[10], r[11], r[12]))
        lines.append('')
    if rejected:
        lines += ['## Rejected runs', ''] + ['- %s: %s' % x for x in rejected] + ['']
    if notes:
        lines += ['## Notes', ''] + ['- ' + n for n in notes] + ['']
    (results / 'summary.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
