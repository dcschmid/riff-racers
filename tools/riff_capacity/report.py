"""Markdown and JSON reports from analysis.analyse(): the numbers, where they come from, and what is not known."""
import json
from pathlib import Path

from . import check

ORDER = ['collection.max_instances', 'model.max_count', 'factory.max_count', 'collectionfactory.max_count', 'collection_proxy.max_count',
         'particle_fx.max_count', 'particle_fx.max_emitter_count', 'particle_fx.max_particle_count', 'sound.max_component_count',
         'sound.max_sound_data', 'sound.max_sound_instances', 'physics.max_collision_object_count', 'physics.world_count', 'gui.max_count',
         'mesh.max_count', 'light.max_count', 'rig.max_instance_count', 'resource.max_resources']


def worst_rows(report):
    """Per key the world with the highest share of its configured capacity (UNKNOWN rows last)."""
    best = {}
    for r in check.worst_by_key(report['rows']):
        share = r['percent'] if r['percent'] is not None else -1
        if r['key'] not in best or share > (best[r['key']]['percent'] if best[r['key']]['percent'] is not None else -1):
            best[r['key']] = r
    return [best[k] for k in ORDER if k in best]


def findings(report):
    out = []
    for name, world in report['worlds'].items():
        pit = world['scenarios'].get('pit') or {}
        if pit.get('bones'):
            out.append('%s: %d of %d game objects are bone objects of the driver rigs (create_go_bones defaults to true in Defold 1.14.0); the pit crews opt out.'
                       % (world['name'], pit['bones'], pit['instances']))
            break
    dirty = [k for k, v in report['config'].items() if v['source'] == 'game.project' and report.get('committed', {}).get(k) not in (None, v['value'])]
    if dirty:
        out.append('game.project differs from HEAD for: %s (uncommitted working-tree change, not made by this tool).' % ', '.join(sorted(dirty)))
    for key, source, compiled in report.get('stale', []):
        out.append('STALE BUILD: %s is %s in game.project but %s in the compiled game.projectc: the engine in build/ still runs the old value.' % (key, source, compiled))
    count, newest = report.get('source_changes', (0, []))
    if count:
        out.append('%d inputs of the race worlds are newer than %s (e.g. %s). Engine measurements describe the build: an exact match stays valid, a difference may come from this (generated files are also touched without changing); rebuild before judging a difference.' % (count, report.get('build_dir'), ', '.join(newest[:2])))
    for rel, registered, found in report['drift']:
        out.append('UNMODELLED SPAWN SITE: %s holds %d factory.create calls, the model knows %d: update tools/riff_capacity/spawn.py.' % (rel, found, registered))
    for note in report.get('bob_diff', []):
        out.append('Bob cross-check: ' + note)
    return out


def markdown(report, measurements=None):
    rows, lines = worst_rows(report), []
    lines += ['# Riff Racers capacity report', '',
              'Generated %s by `riff-capacity` for Defold %s, HEAD %s, %d racers per race.' % (report['generated'], report['defold'], report['git']['head'], report['racers']),
              'game.project is %s.' % ('**modified in the working tree**' if report['git']['game_project_dirty'] else 'unmodified'), '',
              '## Capacity by resource (worst world)', '',
              '| Resource | World | Configured | Need | Share | Status | Certainty | Suggested |', '|---|---|---:|---:|---:|---|---|---:|']
    for r in rows:
        configured = '%s (%s)' % (r['configured'], r['source']) if r['configured'] is not None else 'UNBEKANNT'
        need = r['required'] if r['required'] is not None else 'UNBEKANNT'
        share = '%.1f %%' % r['percent'] if r['percent'] is not None else '-'
        suggested = r['suggested'] if r['suggested'] and r['status'] in ('WARN', 'FAIL') else ''
        lines.append('| `%s` | %s | %s | %s | %s | **%s** | %s | %s |' % (r['key'], r['label'], configured, need, share, r['status'], r['certainty'], suggested))
    lines += ['', '## Game objects and model components per track', '', '| Track | Static objects | Spawned (without bones) | Bone objects | Peak (grid) | Peak (with pits) | Model comps (grid) | (with pits) |', '|---|---:|---:|---:|---:|---:|---:|---:|']
    for tid, w in report['worlds'].items():
        if 'grid' not in w['scenarios']:
            continue
        g, p = w['scenarios']['grid'], w['scenarios']['pit']
        static = w['terms'][0]['counts']
        lines.append('| %s | %d | %d | %d | %d | %d | %d | %d |' % (w['name'], static['instances'] - static.get('bones', 0), g['instances'] - static['instances'] - g['bones'], g['bones'], g['instances'], p['instances'], g['model'], p['model']))
    notes = findings(report)
    if notes:
        lines += ['', '## Findings', ''] + ['* ' + n for n in notes]
    unknown = [r for r in rows if r['status'] == 'UNKNOWN']
    if unknown:
        lines += ['', '## UNBEKANNT (not provable statically)', ''] + ['* `%s`: %s' % (r['key'], r['label']) for r in unknown]
    if measurements:
        lines += ['', '## Engine measurements (runtime)', '', '| Track | Key | Modelled | Measured | Match |', '|---|---|---:|---:|---|']
        for m in measurements:
            exact = m.get('predicted') == m.get('measured')
            touched = m.get('sources_newer') or m.get('inputs_stable') is False
            match = 'exact' if exact else 'DIFFERS (inputs touched after the build: re-measure on a fresh build)' if touched else 'DIFFERS'
            lines.append('| %s | `%s` | %s | %s | %s |' % (m['track'], m['key'], m.get('predicted'), m.get('measured'), match))
    lines += ['', 'Recommendations are proposals: `game.project` changes need the owner\'s approval (`riff-capacity propose`, then `riff-capacity apply --approve ...`).', '']
    return '\n'.join(lines)


def jsonable(report, measurements=None):
    out = {k: v for k, v in report.items() if k != 'limits'}
    out['rows'] = [dict(r) for r in report['rows']]
    out['summary'] = [dict(r) for r in worst_rows(report)]
    out['measurements'] = measurements or []
    return out


def write(report, out_dir, measurements=None):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'report.md').write_text(markdown(report, measurements))
    (out / 'report.json').write_text(json.dumps(jsonable(report, measurements), indent=2, sort_keys=True) + '\n')
    return out
