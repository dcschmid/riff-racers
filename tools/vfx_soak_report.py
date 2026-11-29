#!/usr/bin/env python3
"""Sprint 3 / AP-23: the verdict of a soak run (tools/vfx_soak_run.py). The rules are fixed BEFORE the numbers are looked at; every rule says what it compares with what.

  tools/vfx_soak_report.py report RUN_DIR [RUN_DIR ...] [--md FILE] [--json FILE]

Rules (FAIL = a defect of the run, WARN = look at it, INFO = a number):
  R1  the engine stays alive to the end and the driver finishes every step (no crash, no script/resource error, no step that could not be done)
  R2  no ERROR/WARNING line of the kinds shader, factory, particle, script, graphics (kind `other` is listed as WARN)
  R3  the listeners of the race bus: the same number for every event at every race of one track (a rebind that stacks listeners grows it)
  R4  nothing lives on after a race: the components in the scene graph of a MENU after a race (game objects, models, factories, particle effects, collision objects) are not more than in the FIRST menu after a race
      (the engine counters of the census exist only while a race collection is loaded, the scene graph is there in every state; the menu BEFORE the first race has one game object less, the shell loads its
      showcase on the way back: reported as INFO, the baseline tree has the same)
  R5  the same moment of the same track has the same scene: the components in the scene graph (game objects, models, factories, particle effects, collision objects) are identical at every start of a race
      of one track, and so are the engine's runtime counts within a small band (game object instances +-2 %, models +-2 %, factories equal)
  R6  no growth of the memory from visit to visit of one track. The FIRST visit pays for loading what the engine then keeps (measured here: +100 to +250 MiB per new content), so the visit n is compared with the
      visit n-1 and only from the THIRD visit on is a rise a defect: process PSS after leaving to the menu, GPU memory (VRAM+GTT) at that moment, the engine's own memory counter at the start of the race, and the Lua heap
      (its LOWEST census value of the cycle). Up to +5 % PASS, up to +10 % WARN, more FAIL. The Lua heap is garbage collected and the same state swings by up to 46 % between visits, so it is shown here and
      judged only by its trend in R10.
      The step from the first to the second visit is reported as INFO.
  R7  a restart gives the same start: the particle effects and game object instances 3 s after RETRY equal the first start of the track (+-25 % / +-6 absolute for the effects, which start by chance, +-2 % for the objects)
  R8  a pause adds nothing: the particle effects while paused are not more than 1.5 x those of the moment before (an emitter that is still being created during a pause would grow)
  R8b (added 2026-11-22, AFTER the first read of the driver sessions, which is why R8 above stays as it was fixed) inside ONE pause the particle effects of two census samples (the race clock stands still, so the
      same moment) never grow: R8 compares a sample from before the pause with one from inside it, and the race goes on for a moment in between (found by the driver session of Rhythm Kaur on Frostfire Run: 5 effects
      before, 14 in the pause, and 14 again five seconds later). Read from the engine log of the run (FX_CENSUS line, then the rmtp_ParticleFx of its profiler dump); without a log: INFO, not measured.
  R10 over five or more visits of ONE track (plan `same`) the least-squares trend of the process PSS at the race start and of the Lua heap from the second visit on, over those visits, as a share of their mean: up to +5 % PASS, up to +10 % WARN, more FAIL (Lua heap: twice those limits)
  R9  inside one long race (four or more snapshots of it) the game object instances and models stay within +-2 %, and at no snapshot of the run are more particle effects alive than the project's 64 emitters
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

GROW_WARN, GROW_FAIL = 0.05, 0.10
LUA_FACTOR = 2.0
OBJECT_BAND = 0.02
EFFECT_BAND, EFFECT_ABS = 0.25, 6
PAUSE_FACTOR = 1.5
CENSUS_LINE = re.compile(r'FX_CENSUS (\d+) wall=\S+ phase=(\S+) elapsed=(\S+) paused=(\S+)')
EFFECT_LINE = re.compile(r"rmtp_ParticleFx': (\d+)")
EMITTER_BUDGET = 64          # game.project particle_fx.max_count (read only: the project file is not touched by this package)
HARD_KINDS = ('shader', 'factory', 'particle', 'script', 'graphics')
SCENE_KEYS = ('goc', 'modelc', 'factoryc', 'particlefxc', 'collisionobjectc')


def num(snapshot, key):
    c = snapshot.get('census') or {}
    return c.get(key)


def by_track(snapshots, label_prefix):
    out = {}
    for s in snapshots:
        if s['label'].startswith(label_prefix) and s.get('track'):
            out.setdefault(s['track'], []).append(s)
    return out


def rel(a, b):
    return (b - a) / a if a else 0.0


def slope(xs, ys):
    """Least squares slope of ys against xs (units of y per x), None for fewer than three points."""
    if len(xs) < 3:
        return None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    den = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den else 0.0


def analyse(run):
    """-> dict(findings=[(rule, severity, text)], tables={...}) from one soak-run.json."""
    snaps = run.get('snapshots', [])
    findings, tables = [], {}

    def add(rule, severity, text):
        findings.append(dict(rule=rule, severity=severity, text=text))

    # R1
    if run.get('errors'):
        add('R1', 'FAIL', 'the driver stopped: ' + '; '.join(run['errors'])[:300])
    elif run.get('exit_code') is not None or not run.get('alive_at_end', True):
        add('R1', 'FAIL', 'the engine was not alive at the end (exit code %s)' % run.get('exit_code'))
    else:
        add('R1', 'PASS', 'engine alive after %d snapshots, %d cycles, %s s' % (len(snaps), len({s['cycle'] for s in snaps if s.get('cycle')}), run.get('wall_seconds')))
    # R2
    problems = run.get('log_problems', [])
    hard = [p for p in problems if p['kind'] in HARD_KINDS]
    other = [p for p in problems if p['kind'] not in HARD_KINDS]
    if hard:
        add('R2', 'FAIL', '%d log problems of the kinds %s, first: %s' % (len(hard), sorted({p['kind'] for p in hard}), hard[0]['line'][:200]))
    else:
        add('R2', 'PASS', 'no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics')
    if other:
        add('R2', 'WARN', '%d other ERROR/WARNING lines, first: %s' % (len(other), other[0]['line'][:200]))
    # R3
    races = [s for s in snaps if s['label'] == 'racing +0' or s['label'].startswith('restart') or s['label'].startswith('after results')]
    for track, items in by_track(races, '').items():
        seen = {json.dumps((num(s, 'by_event') or {}), sort_keys=True) for s in items if num(s, 'by_event') is not None}
        totals = sorted({num(s, 'listeners') for s in items if num(s, 'listeners') is not None})
        if len(seen) > 1 or len(totals) > 1:
            add('R3', 'FAIL', '%s: the listener counts of the race bus differ between races: totals %s' % (track, totals))
        elif totals:
            add('R3', 'PASS', '%s: %d snapshots, always %s listeners on the race bus' % (track, len(items), totals[0]))
    # R4
    shown = [s for s in snaps if s['label'] in ('start (track select)', 'menu after cycle', 'main menu', 'end') and isinstance(s.get('scene'), dict) and 'error' not in s['scene']]
    after = [s for s in shown if s['label'] != 'start (track select)']
    if after:
        base = after[0]['scene']
        grown = [(s['cycle'], s['label'], k, s['scene'].get(k), base.get(k)) for s in after[1:] for k in SCENE_KEYS if (s['scene'].get(k) or 0) > (base.get(k) or 0)]
        if grown:
            add('R4', 'FAIL', 'a menu holds more than the first menu after a race: %s' % grown[:4])
        else:
            add('R4', 'PASS', 'the scene graph of %d menu snapshots after a race never holds more than the first one (%s)' % (len(after), base))
        first_menu = next((s for s in shown if s['label'] == 'start (track select)'), None)
        if first_menu is not None and first_menu['scene'] != base:
            add('R4', 'INFO', 'the menu before the first race: %s, after a race: %s' % (first_menu['scene'], base))
        tables['menu_scene'] = [(s['cycle'], s['label'], s['scene']) for s in shown]
    else:
        add('R4', 'INFO', 'no menu snapshot with a scene graph: NOT MEASURED')
    # R5
    starts = by_track([s for s in snaps if s['label'] == 'racing +0'], 'racing +0')
    for track, items in starts.items():
        scenes = [s.get('scene') or {} for s in items]
        if len(items) < 2:
            add('R5', 'INFO', '%s: one start only, nothing to compare' % track)
            continue
        diffs = {k: sorted({sc.get(k) for sc in scenes}) for k in SCENE_KEYS if len({sc.get(k) for sc in scenes}) > 1}
        go = [num(s, 'rmtp_GOInstances') for s in items if num(s, 'rmtp_GOInstances') is not None]
        models = [num(s, 'rmtp_Model') for s in items if num(s, 'rmtp_Model') is not None]
        fac = {num(s, 'rmtp_Factory') for s in items if num(s, 'rmtp_Factory') is not None}
        bad = []
        if diffs:
            bad.append('scene graph differs: %s' % diffs)
        if go and (max(go) - min(go)) > OBJECT_BAND * max(go):
            bad.append('game object instances %s' % sorted(set(go)))
        if models and (max(models) - min(models)) > OBJECT_BAND * max(models):
            bad.append('models %s' % sorted(set(models)))
        if len(fac) > 1:
            bad.append('factories %s' % sorted(fac))
        if bad:
            add('R5', 'FAIL', '%s: %s' % (track, '; '.join(bad)))
        else:
            add('R5', 'PASS', '%s: %d starts, scene %s, instances %s' % (track, len(items), scenes[0], sorted(set(go))))
    # R6
    visits = {}
    for s in snaps:
        if s['label'] == 'racing +0' and s.get('track'):
            visits.setdefault(s['track'], []).append(s['cycle'])

    def of_cycle(cycle, label):
        return next((s for s in snaps if s.get('cycle') == cycle and s['label'] == label), None)

    def lua_low(cycle):
        values = [num(s, 'lua_kb') for s in snaps if s.get('cycle') == cycle and num(s, 'lua_kb')]
        return min(values) if values else None
    metrics = (('process PSS (menu)', 1.0, lambda c: ((of_cycle(c, 'menu after cycle') or {}).get('mem') or {}).get('pss')),
               ('GPU memory (menu)', 1.0, lambda c: (lambda m: (m.get('vram') or 0) + (m.get('gtt') or 0))(((of_cycle(c, 'menu after cycle') or {}).get('mem') or {}))),
               ('process PSS (race start)', 1.0, lambda c: ((of_cycle(c, 'racing +0') or {}).get('mem') or {}).get('pss')),
               ('engine memory counter (start)', 1.0, lambda c: num(of_cycle(c, 'racing +0') or {}, 'rmtp_Memory')),
               ('Lua heap, lowest of the cycle', LUA_FACTOR, lua_low))
    for track, cycles in visits.items():
        for n in range(1, len(cycles)):
            for name, factor, getter in metrics:
                x, y = getter(cycles[n - 1]), getter(cycles[n])
                if not x or not y:
                    add('R6', 'INFO', '%s %s: visit %d -> %d: NOT MEASURED' % (track, name, n, n + 1))
                    continue
                growth = rel(x, y)
                judged = n + 1 >= 3 and not name.startswith('Lua heap')      # the Lua heap is garbage collected: the same state swings by up to 46 % between visits (measured in plan `same`), so it is judged by its TREND (R10) only
                severity = ('FAIL' if growth > GROW_FAIL * factor else 'WARN' if growth > GROW_WARN * factor else 'PASS') if judged else 'INFO'
                add('R6', severity, '%s %s: visit %d -> %d (cycle %s -> %s): %+.1f %% (%s -> %s)%s' % (track, name, n, n + 1, cycles[n - 1], cycles[n], 100 * growth, x, y, '' if judged else (' (first load included)' if n + 1 < 3 else ' (garbage collected: see the trend in R10)' if name.startswith('Lua heap') else '')))
    # R10: the trend over many visits of ONE track (plan `same`): the first visit loads, the others must add nothing
    trends = (('process PSS at the race start', 1.0, lambda c: ((of_cycle(c, 'racing +0') or {}).get('mem') or {}).get('pss')),
              ('Lua heap (lowest value of the cycle)', LUA_FACTOR, lua_low))
    for track, cycles in visits.items():
        if len(cycles) < 5:
            continue
        for name, factor, getter in trends:
            series = [getter(c) for c in cycles]
            series = [v / 1024.0 for v in series if v]
            later = series[1:]
            k = slope(list(range(len(later))), later) if len(later) >= 4 else None
            if k is None:
                continue
            total = k * (len(later) - 1)
            share = total / (sum(later) / len(later))
            severity = 'FAIL' if share > GROW_FAIL * factor else 'WARN' if share > GROW_WARN * factor else 'PASS'
            add('R10', severity, '%s: %s over %d visits (visit 1 loads: %.0f MiB): trend %+.2f MiB per visit from visit 2 on, %+.1f MiB over %d visits = %+.1f %% of the mean (%s)' % (
                track, name, len(cycles), series[0], k, total, len(later) - 1, 100 * share, ', '.join('%.0f' % v for v in series)))
    if not any(len(c) >= 3 for c in visits.values()):
        add('R6', 'INFO', 'no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does)')
    allmenus = [s for s in snaps if s['label'] == 'menu after cycle' and (s.get('mem') or {}).get('pss')]
    if len(allmenus) >= 3:
        k = slope([s['cycle'] for s in allmenus], [s['mem']['pss'] / 1024.0 for s in allmenus])
        tables['pss_slope_mib_per_cycle'] = None if k is None else round(k, 2)
        add('R6', 'INFO', 'PSS of the menu snapshots: %.2f MiB per cycle over %d cycles (new content included)' % (k, len(allmenus)))
    # R7
    for track, items in starts.items():
        first_start = items[0]
        for s in snaps:
            if s.get('track') == track and s['label'].startswith('restart') and s['label'].endswith('racing +3'):
                fx, fx0 = num(s, 'rmtp_ParticleFx'), num(first_start, 'rmtp_ParticleFx')
                go, go0 = num(s, 'rmtp_GOInstances'), num(first_start, 'rmtp_GOInstances')
                if None in (fx, fx0, go, go0):
                    continue
                ok_fx = abs(fx - fx0) <= max(EFFECT_ABS, EFFECT_BAND * fx0)
                ok_go = abs(go - go0) <= OBJECT_BAND * go0
                add('R7', 'PASS' if ok_fx and ok_go else 'FAIL', '%s cycle %s %s: effects %s (start %s), objects %s (start %s)' % (track, s['cycle'], s['label'], fx, fx0, go, go0))
    # R8
    for i, s in enumerate(snaps):
        if s['label'].startswith('paused '):
            before = next((p for p in reversed(snaps[:i]) if p.get('track') == s.get('track') and num(p, 'rmtp_ParticleFx') is not None and p['label'].startswith(('racing', 'resumed', 'restart'))), None)
            if before is None or num(s, 'rmtp_ParticleFx') is None:
                continue
            a, b = num(before, 'rmtp_ParticleFx'), num(s, 'rmtp_ParticleFx')
            ok = b <= max(PAUSE_FACTOR * a, a + EFFECT_ABS)
            add('R8', 'PASS' if ok else 'FAIL', '%s cycle %s %s: effects %s while paused, %s before' % (s.get('track'), s['cycle'], s['label'], b, a))
    # R9
    over = [(s['cycle'], s['label'], num(s, 'rmtp_ParticleFx')) for s in snaps if (num(s, 'rmtp_ParticleFx') or 0) > EMITTER_BUDGET]
    if over:
        add('R9', 'FAIL', 'more particle effects alive than the %d emitters of the project: %s' % (EMITTER_BUDGET, over[:3]))
    peak = max([num(s, 'rmtp_ParticleFx') or 0 for s in snaps] or [0])
    for cycle in sorted({s['cycle'] for s in snaps if s.get('cycle')}):
        inside = [s for s in snaps if s.get('cycle') == cycle and s['label'].startswith('racing') and num(s, 'rmtp_GOInstances') is not None]
        if len(inside) < 4:
            continue
        go = [num(s, 'rmtp_GOInstances') for s in inside]
        models = [num(s, 'rmtp_Model') for s in inside]
        if (max(go) - min(go)) > OBJECT_BAND * max(go) or (max(models) - min(models)) > OBJECT_BAND * max(models):
            add('R9', 'FAIL', 'cycle %s: instances %s, models %s change inside one race' % (cycle, sorted(set(go)), sorted(set(models))))
        else:
            add('R9', 'PASS', 'cycle %s: %d snapshots of one race, instances %s, models %s, effects %s' % (cycle, len(inside), sorted(set(go)), sorted(set(models)), [num(s, 'rmtp_ParticleFx') for s in inside]))
    if not over:
        add('R9', 'PASS', 'at no snapshot more than %d effects alive (peak %s)' % (EMITTER_BUDGET, peak))
    pits = [num(s, 'pits') for s in snaps if num(s, 'pits') is not None]
    if pits:
        add('R-info', 'INFO', 'pit stops logged in the longest race: %s' % max(pits))
    return dict(findings=findings, tables=tables)


def pause_series(text):
    """-> [[effects at each census of ONE pause]] from the engine log: the FX_CENSUS lines with paused=true and the SAME race second (a pause stands still), each with the rmtp_ParticleFx of the profiler dump that follows it."""
    census = []
    for line in text.splitlines():
        m = CENSUS_LINE.search(line)
        if m:
            census.append(dict(paused=m.group(4) == 'true', elapsed=m.group(3), fx=None))
            continue
        m = EFFECT_LINE.search(line)
        if m and census and census[-1]['fx'] is None:
            census[-1]['fx'] = int(m.group(1))
    pauses, current = [], None
    for c in census:
        if c['paused'] and c['fx'] is not None:
            if current is not None and current['elapsed'] == c['elapsed']:
                current['fx'].append(c['fx'])
            else:
                current = dict(elapsed=c['elapsed'], fx=[c['fx']])
                pauses.append(current)
        else:
            current = None
    return [p['fx'] for p in pauses]


def pause_findings(text):
    """R8b: inside one pause the effects of two census samples never grow."""
    pauses = [p for p in pause_series(text) if len(p) >= 2]
    if not pauses:
        return [dict(rule='R8b', severity='INFO', text='no pause with two census samples in the engine log: NOT MEASURED')]
    grown = [p for p in pauses if any(b > a for a, b in zip(p, p[1:]))]
    if grown:
        return [dict(rule='R8b', severity='FAIL', text='%d of %d pauses: the effects grow inside the pause %s' % (len(grown), len(pauses), grown[:3]))]
    return [dict(rule='R8b', severity='PASS', text='%d pauses with two census samples: the effect count never grows inside a pause (samples %s)' % (len(pauses), pauses[:4]))]


def verdict(findings):
    if any(f['severity'] == 'FAIL' for f in findings):
        return 'FAIL'
    if any(f['severity'] == 'WARN' for f in findings):
        return 'WARN'
    return 'PASS'


def report(args):
    sections = []
    for directory in args.runs:
        run = json.loads((Path(directory) / 'soak-run.json').read_text())
        result = analyse(run)
        log = Path(directory) / 'engine.log'
        result['findings'] += pause_findings(log.read_text(errors='replace')) if log.exists() else [dict(rule='R8b', severity='INFO', text='no engine log in the run directory: NOT MEASURED')]
        result.update(dir=str(directory), plan=run.get('plan'), driver=run.get('driver'), verdict=verdict(result['findings']))
        sections.append(result)
        print('== %s plan=%s driver=%s -> %s' % (directory, run.get('plan'), run.get('driver'), result['verdict']))
        for f in result['findings']:
            print('  %-6s %-4s %s' % (f['rule'], f['severity'], f['text']))
    if args.json:
        Path(args.json).write_text(json.dumps(sections, indent=1) + '\n')
    if args.md:
        lines = []
        for r in sections:
            lines.append('### %s (Plan `%s`, Fahrer `%s`): **%s**\n' % (Path(r['dir']).name, r['plan'], r['driver'] or 'Standard', r['verdict']))
            lines.append('| Regel | Ergebnis | Befund |\n|---|---|---|')
            for f in r['findings']:
                lines.append('| %s | %s | %s |' % (f['rule'], f['severity'], f['text'].replace('|', '/')))
            lines.append('')
        Path(args.md).write_text('\n'.join(lines))
    return 0 if all(r['verdict'] != 'FAIL' for r in sections) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('report')
    p.add_argument('runs', nargs='+')
    p.add_argument('--md')
    p.add_argument('--json')
    args = parser.parse_args()
    return report(args)


if __name__ == '__main__':
    sys.exit(main())
