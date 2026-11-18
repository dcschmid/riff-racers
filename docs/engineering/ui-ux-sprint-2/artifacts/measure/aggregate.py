#!/usr/bin/env python3
"""Aggregate build/ui-baseline-pkg00/*.json (ui_baseline.py results) into German markdown tables for 10-performance.md."""
import json, statistics, sys
from pathlib import Path
src = Path(sys.argv[1])
runs = {}
for f in sorted(src.glob('*.json')):
    try:
        runs[f.stem] = json.loads(f.read_text())
    except Exception as e:  # noqa: BLE001
        print('<!-- unreadable', f.name, e, '-->')
def num(v, d=2):
    return '–' if v is None else (('%.' + str(d) + 'f') % v).replace('.', ',')
race = {k: v for k, v in runs.items() if v.get('mode') == 'race'}
menu = {k: v for k, v in runs.items() if v.get('mode') == 'menu' and not k.startswith('SMOKE')}
print('### RACE')
print('| Lauf | Strecke | Größe | fps (Mittel) | Median | P95 | P99 | max Bild | CPU Kerne (Haupt) | RSS Start→Ende MiB | GPU busy % | VRAM / GTT MiB | loadavg vorher→nachher | Tctl °C vorher→nachher |')
print('|---|---|---|---:|---:|---:|---:|---:|---|---|---:|---|---|---|')
for k, v in race.items():
    r = v['run']; fr = r.get('frames', {}); g = r.get('gpu') if isinstance(r.get('gpu'), dict) else {}
    b, a = v.get('before', {}), v.get('after', {})
    print('| %s | %s | %s | %s | %s ms | %s ms | %s ms | %s ms | %s (%s) | %s → %s | %s | %s / %s | %s → %s | %s → %s |' % (
        k, v['track'], v['size'], num(fr.get('avg_fps')), num(fr.get('median_frametime_ms')), num(fr.get('p95_ms_median_of_windows')), num(fr.get('p99_ms_median_of_windows')),
        num(fr.get('max_frame_ms'), 1), num(r.get('cpu_cores_total'), 3), num(r.get('cpu_cores_main_thread'), 3), *(r.get('rss_mib_start_end') or ['–', '–']),
        num(g.get('engine_gfx_busy_pct'), 1), num(g.get('vram_mib'), 1), num(g.get('gtt_mib'), 1), (b.get('loadavg') or ['–'])[0], (a.get('loadavg') or ['–'])[0], b.get('tctl_c'), a.get('tctl_c')))
print('\n### RACE-GRUPPEN (gleiche Strecke und Größe)')
groups = {}
for k, v in race.items():
    fr = v['run'].get('frames', {})
    if fr.get('avg_fps') is not None:
        groups.setdefault((v['track'], v['size']), []).append(fr)
print('| Strecke | Größe | n | fps Mittel (Min–Max) | Median-Frametime Mittel (Min–Max) | P99 Mittel (Min–Max) |')
print('|---|---|---:|---|---|---|')
for (t, s), frs in groups.items():
    f = [x['avg_fps'] for x in frs]; m = [x['median_frametime_ms'] for x in frs]; p = [x['p99_ms_median_of_windows'] for x in frs]
    rng = lambda xs, d=2: '%s (%s–%s)' % (num(statistics.mean(xs), d), num(min(xs), d), num(max(xs), d))
    print('| %s | %s | %d | %s | %s | %s |' % (t, s, len(frs), rng(f), rng(m), rng(p)))
print('\n### MENÜ-SZENEN')
print('| Lauf | Größe | Szene | Fenster (s) | fps | Median | P99 | max Bild | CPU Kerne (Haupt) | RSS MiB | GPU busy % |')
print('|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|')
for k, v in menu.items():
    for s in v.get('scenes', []):
        fr = s.get('frames', {})
        print('| %s | %s | %s | %s | %s | %s ms | %s ms | %s ms | %s (%s) | %s | %s |' % (
            k, v['size'], s['scene'], s.get('dwell_s'), num(fr.get('avg_fps')), num(fr.get('median_frametime_ms')), num(fr.get('p99_ms_median_of_windows')), num(fr.get('max_frame_ms'), 1),
            num(s.get('cpu_cores_total'), 3), num(s.get('cpu_cores_main_thread'), 3), s.get('rss_mib'), num(s.get('gpu_gfx_busy_pct'), 1)))
print('\n### LATENZEN (Tastendruck → Zustandsmarker im Log, ms)')
print('| Lauf | Größe | Übergang | n | Median | P90 | Max |')
print('|---|---|---|---:|---:|---:|---:|')
for k, v in menu.items():
    for name, st in (v.get('latency_ms') or {}).items():
        if st:
            print('| %s | %s | %s | %d | %s | %s | %s |' % (k, v['size'], name, st['n'], num(st['median_ms'], 1), num(st['p90_ms'], 1), num(st['max_ms'], 1)))
print('\n### START / LADEN')
print('| Lauf | Größe | Start bis INTRO (s) | Bestätigen → RACE_LOADING (ms) | → RACE_INTRO (s) | Intro-Skip → racing (s) | Bestätigen → racing (s) | HUD-Knoten | Log-Fehler |')
print('|---|---|---:|---:|---:|---:|---:|---:|---|')
for k, v in menu.items():
    rs = v.get('race_start', {})
    print('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (k, v['size'], v.get('boot_to_intro_s'), rs.get('confirm_to_RACE_LOADING_ms'), rs.get('confirm_to_RACE_INTRO_s'), rs.get('intro_skip_to_racing_s'),
                                                           rs.get('confirm_to_racing_s'), v.get('hud_nodes_at_race_start'), json.dumps(v.get('errors_in_log'))))
print('\n### SHELL-KNOTEN (max je Zustand, aus den Menü-Läufen)')
for k, v in menu.items():
    print('-', k, v['size'], json.dumps(v.get('shell_nodes_max')))
