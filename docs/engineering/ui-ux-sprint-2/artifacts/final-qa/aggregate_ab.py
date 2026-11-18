#!/usr/bin/env python3
"""UI sprint 2, package 19: Markdown tables from the interleaved A/B runs (A = main @ 9c41263, B = the final code).

    aggregate_ab.py DATA_DIR [STATUS.jsonl]   DATA_DIR holds race-A-<size>-r<n>.json / race-B-... / menu-A-... / menu-B-... (ui_baseline.py output)

Rule for a verdict (printed under every table): a difference between A and B is only called a difference when there are at least THREE pairs, ALL paired rounds
agree in sign AND the mean paired difference is larger than the largest spread (max - min) that one of the two variants shows between its own repeated runs.
With two pairs the sign can agree by chance (one in two), so two pairs can only be a "tendency". Anything else is "not separable from run-to-run noise" - the
same discipline as docs 10 A6 (differences under about 10 % are not proven with so few runs). A pooled line over every size (relative differences) follows."""
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def valid_steps(status_path):
    """Names whose LAST status row is a clean run (exit 0 and no sample with the display off or locked). A step that burnt all its attempts is invalid."""
    last = {}
    try:
        for line in Path(status_path).read_text().splitlines():
            row = json.loads(line)
            last[row['name']] = row
    except OSError:
        return None
    return {name for name, row in last.items() if row['exit'] == 0 and row['display_bad_samples'] == 0}


def load(directory, status_path=None):
    rows = defaultdict(list)
    valid = valid_steps(status_path) if status_path else None
    for path in sorted(Path(directory).glob('*.json')):
        if valid is not None and path.stem not in valid:
            print('<!-- skipped %s: its last status row is not a clean run -->' % path.stem)
            continue
        match = re.match(r'(race|menu)-([AB])-(\d+x\d+)-r(\d+)', path.stem)
        if match:
            kind, label, size, rnd = match.groups()
            rows[(kind, size, label)].append((int(rnd), json.loads(path.read_text())))
    return rows


def race_metrics(data):
    run, frames = data['run'], data['run'].get('frames', {})
    gpu = run.get('gpu') if isinstance(run.get('gpu'), dict) else {}
    return {'fps': frames.get('avg_fps'), 'p50': frames.get('median_frametime_ms'), 'p95': frames.get('p95_ms_median_of_windows'),
            'p99': frames.get('p99_ms_median_of_windows'), 'max': frames.get('max_frame_ms'), 'cpu_main': run.get('cpu_cores_main_thread'),
            'cpu': run.get('cpu_cores_total'), 'rss_end': (run.get('rss_mib_start_end') or [None, None])[1], 'gpu_pct': gpu.get('engine_gfx_busy_pct'),
            'vram': gpu.get('vram_mib'), 'gtt': gpu.get('gtt_mib')}


def fmt(v, digits=2):
    return '–' if v is None else ('%.*f' % (digits, v))


def verdict(name, a_vals, b_vals, rel=None):
    """a_vals / b_vals: per-round values in round order. Returns (text, paired diffs)."""
    pairs = [(a, b) for a, b in zip(a_vals, b_vals) if a is not None and b is not None]
    if len(pairs) < 2:
        return 'n < 2 pairs: no verdict', []
    diffs = [b - a for a, b in pairs]
    spread = max((max(v) - min(v)) for v in (a_vals, b_vals) if len([x for x in v if x is not None]) >= 2)
    mean = statistics.mean(diffs)
    same = all(d > 0 for d in diffs) or all(d < 0 for d in diffs)
    if same and abs(mean) > spread and len(pairs) < 3:
        return '%s: tendency only, B %s A by %+.2f in both pairs (larger than the repeat spread %.2f), n = %d pairs is too few for a verdict' % (name, 'above' if mean > 0 else 'below', mean, spread, len(pairs)), diffs
    if same and abs(mean) > spread:
        return '%s: B %s A by %+.2f (all %d pairs agree, larger than the repeat spread %.2f)' % (name, 'above' if mean > 0 else 'below', mean, len(pairs), spread), diffs
    return '%s: mean B-A %+.2f over %d pairs, repeat spread %.2f, signs %s: not separable from noise' % (name, mean, len(pairs), spread, 'agree' if same else 'differ'), diffs


def race_tables(rows):
    sizes = sorted({k[1] for k in rows if k[0] == 'race'}, key=lambda s: int(s.split('x')[0]))
    print('### Race (iron_chorus, Warm-Up, 12 racers, seed 731, autoplay, 60 s per run, 11 windows of 5 s)\n')
    print('| Size | Variant | n | fps mean (min–max) | median frame ms | P95 ms | P99 ms | max frame ms | CPU main thread | RSS end MiB | GPU busy % | VRAM MiB | GTT MiB |')
    print('|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    notes = []
    per_all = {}
    for size in sizes:
        per = {}
        for label in 'AB':
            runs = sorted(rows.get(('race', size, label), []))
            per[label] = [race_metrics(d) for _, d in runs]
            m = per[label]
            if not m:
                continue
            col = lambda k: [x[k] for x in m if x[k] is not None]
            fps = col('fps')
            print('| %s | %s | %d | %s (%s–%s) | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                size, label, len(m), fmt(statistics.mean(fps)), fmt(min(fps)), fmt(max(fps)), fmt(statistics.mean(col('p50'))), fmt(statistics.mean(col('p95'))),
                fmt(statistics.mean(col('p99'))), fmt(max(col('max')), 1), fmt(statistics.mean(col('cpu_main')), 3), fmt(statistics.mean(col('rss_end')), 1),
                fmt(statistics.mean(col('gpu_pct')), 1) if col('gpu_pct') else '–', fmt(statistics.mean(col('vram')), 1) if col('vram') else '–',
                fmt(statistics.mean(col('gtt')), 1) if col('gtt') else '–'))
        per_all[size] = per
        for key in ('fps', 'p50', 'p99', 'rss_end'):
            text, _ = verdict('%s %s' % (size, key), [x[key] for x in per['A']], [x[key] for x in per['B']])
            notes.append(text)
    print('\nPaired verdicts (round i of A against round i of B, run order alternated AB / BA):\n')
    for line in notes:
        print('* ' + line)
    rel = []
    for size in sizes:
        a = [x['fps'] for x in per_all[size]['A']]
        b = [x['fps'] for x in per_all[size]['B']]
        rel += [(y - x) / x * 100.0 for x, y in zip(a, b) if x and y]
    if rel:
        print('\nPooled over all %d pairs of every size, B against A in fps: mean %+.1f %%, range %+.1f %% .. %+.1f %%, B below A in %d of %d pairs.' % (
            len(rel), statistics.mean(rel), min(rel), max(rel), sum(1 for r in rel if r < 0), len(rel)))


def race_runs(rows):
    print('\n### Every race run (nothing dropped except runs that the display guard marked invalid)\n')
    print('| Run | fps | median ms | P99 ms | max frame ms | main thread | RSS start -> end MiB | GPU busy % | Tctl before -> after C | loadavg before |')
    print('|---|---:|---:|---:|---:|---:|---|---:|---|---:|')
    for (kind, size, label), runs in sorted(rows.items(), key=lambda kv: (kv[0][1], kv[0][2])):
        if kind != 'race':
            continue
        for rnd, data in sorted(runs):
            run, frames = data['run'], data['run'].get('frames', {})
            gpu = run.get('gpu') if isinstance(run.get('gpu'), dict) else {}
            print('| %s-%s-r%d | %s | %s | %s | %s | %s | %s -> %s | %s | %s -> %s | %s |' % (
                size, label, rnd, fmt(frames.get('avg_fps')), fmt(frames.get('median_frametime_ms')), fmt(frames.get('p99_ms_median_of_windows')), fmt(frames.get('max_frame_ms'), 1),
                fmt(run.get('cpu_cores_main_thread'), 3), fmt(run['rss_mib_start_end'][0], 1), fmt(run['rss_mib_start_end'][1], 1), fmt(gpu.get('engine_gfx_busy_pct'), 1),
                fmt(data['before'].get('tctl_c'), 1), fmt(data['after'].get('tctl_c'), 1), data['before']['loadavg'][0]))


def menu_tables(rows):
    sizes = sorted({k[1] for k in rows if k[0] == 'menu'}, key=lambda s: int(s.split('x')[0]))
    print('\n### Menu journey (one engine per run, 22 s dwell per scene)\n')
    print('| Size | Scene | A fps | B fps | A P99 ms | B P99 ms | A main thread | B main thread | A GPU % | B GPU % | A RSS MiB | B RSS MiB |')
    print('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for size in sizes:
        runs = {l: [d for _, d in sorted(rows.get(('menu', size, l), []))] for l in 'AB'}
        names = []
        for d in runs['A'] + runs['B']:
            for s in d['scenes']:
                if s['scene'] not in names:
                    names.append(s['scene'])

        def scene(l, name, key):
            vals = []
            for d in runs[l]:
                for s in d['scenes']:
                    if s['scene'] == name:
                        v = s['frames'].get(key) if key in ('avg_fps', 'p99_ms_median_of_windows') else s.get(key)
                        if v is not None:
                            vals.append(v)
            return statistics.mean(vals) if vals else None
        for name in names:
            if name.startswith('INTRO'):
                continue
            print('| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                size, name.split(' (')[0], fmt(scene('A', name, 'avg_fps'), 1), fmt(scene('B', name, 'avg_fps'), 1), fmt(scene('A', name, 'p99_ms_median_of_windows'), 1),
                fmt(scene('B', name, 'p99_ms_median_of_windows'), 1), fmt(scene('A', name, 'cpu_cores_main_thread'), 3), fmt(scene('B', name, 'cpu_cores_main_thread'), 3),
                fmt(scene('A', name, 'gpu_gfx_busy_pct'), 1), fmt(scene('B', name, 'gpu_gfx_busy_pct'), 1), fmt(scene('A', name, 'rss_mib'), 1), fmt(scene('B', name, 'rss_mib'), 1)))
    print('\n### Reaction times (key down -> first log marker of the target state, ms; median over all repeats of all runs of that size)\n')
    print('| Size | Transition | A median | B median | A P90 | B P90 | n A / n B |')
    print('|---|---|---:|---:|---:|---:|---|')
    for size in sizes:
        runs = {l: [d for _, d in sorted(rows.get(('menu', size, l), []))] for l in 'AB'}
        keys = []
        for d in runs['A'] + runs['B']:
            for k in d['latency_ms']:
                if k not in keys:
                    keys.append(k)
        for key in keys:
            vals = {}
            for l in 'AB':
                vals[l] = []
                for d in runs[l]:
                    stats = d['latency_ms'].get(key)
                    if stats:
                        vals[l].append(stats)
            if not vals['A'] and not vals['B']:
                continue

            def med(l, f):
                return statistics.mean(s[f] for s in vals[l]) if vals[l] else None
            print('| %s | %s | %s | %s | %s | %s | %d / %d |' % (size, key, fmt(med('A', 'median_ms'), 1), fmt(med('B', 'median_ms'), 1), fmt(med('A', 'p90_ms'), 1), fmt(med('B', 'p90_ms'), 1),
                                                                 sum(s['n'] for s in vals['A']), sum(s['n'] for s in vals['B'])))
    print('\n### GUI nodes (maximum over every rebuild of the state, per run; identical across sizes unless stated)\n')
    print('| State | A | B |')
    print('|---|---:|---:|')
    states = {}
    for (kind, size, label), runs in rows.items():
        if kind != 'menu':
            continue
        for _, d in runs:
            for state, count in d.get('shell_nodes_max', {}).items():
                states.setdefault(state, {}).setdefault(label, set()).add(count)
            if d.get('hud_nodes_at_race_start') is not None:
                states.setdefault('RACE HUD (HUD_NODES)', {}).setdefault(label, set()).add(d['hud_nodes_at_race_start'])
    for state in sorted(states):
        cell = lambda l: ', '.join(str(v) for v in sorted(states[state].get(l, []))) or '–'
        print('| %s | %s | %s |' % (state, cell('A'), cell('B')))
    print('\n### Race start (menu journey; Quick Race confirm -> racing)\n')
    print('| Size | Variant | confirm -> RACE_LOADING ms | confirm -> RACE_INTRO s | intro skip -> racing s | confirm -> racing s |')
    print('|---|---|---:|---:|---:|---:|')
    for size in sizes:
        for l in 'AB':
            for rnd, d in sorted(rows.get(('menu', size, l), [])):
                rs = d.get('race_start', {})
                print('| %s | %s r%d | %s | %s | %s | %s |' % (size, l, rnd, fmt(rs.get('confirm_to_RACE_LOADING_ms'), 1), fmt(rs.get('confirm_to_RACE_INTRO_s'), 3),
                                                              fmt(rs.get('intro_skip_to_racing_s'), 3), fmt(rs.get('confirm_to_racing_s'), 3)))


if __name__ == '__main__':
    data = load(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    race_tables(data)
    race_runs(data)
    menu_tables(data)
