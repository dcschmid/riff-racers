"""CLI report/plot for the Iron Chorus source generator."""
import sys, json
from pathlib import Path
from layout import ROOT, LAST, centerline, assemble
from layout_path import length_between, total_length, clearance_report, svg, distance

def sections_report(nodes):
    seen, order = {}, []
    for i, n in enumerate(nodes, 1):
        s = n['section']
        if s not in seen:
            seen[s] = [i, i]; order.append(s)
        seen[s][1] = i
    return [(s, seen[s][0], seen[s][1], length_between(nodes, seen[s][0], seen[s][1] % len(nodes) + 1)) for s in order]


def main():
    if '--track' in sys.argv and sys.argv[sys.argv.index('--track') + 1] != 'iron_chorus':
        # Other tracks: tools/asset_import/tracks/<id>.py.
        import tracklayout
        sys.exit(tracklayout.main(sys.argv[1:]))
    nodes, marks, free = centerline()
    print(f'nodes {len(nodes)}  length {total_length(nodes):.0f} m  service_straight {free[0]:.1f}  final_straight {free[1]:.1f}')
    for s, a, b, ln in sections_report(nodes):
        print(f'  {s:12s} nodes {a:3d}-{b:3d}  {ln:6.1f} m')
    print('marks', marks)
    for a, b in (('solo_entry', 'solo_exit'), ('maint_entry', 'maint_exit')):
        i, j = marks[a], marks[b]
        print(f'  route {a}->{b}: main path {length_between(nodes, i, j):.0f} m, chord {distance(nodes[i-1], nodes[j-1]):.0f} m')
    tight = clearance_report(nodes, 14)
    print('clearance (gap between road edges, node pairs):', [(round(g, 1), i, j) for g, i, j in tight])
    track = assemble()
    for key in ('checkpoints', 'respawns', 'boost_pads', 'ramps', 'landing_zones', 'timed_hazards', 'pulse_lanes'):
        print(key, [(x.get('id'), x.get('node')) for x in track[key]][:30])
    for r in track['shortcuts']:
        print(r['id'], 'entry_gate', r['entry_gate'], 'openings', r['openings'], 'points', len(r['points']))
    if '--write' in sys.argv:
        (ROOT / 'game/worlds/metal/track.json').write_text(json.dumps(track, indent=1) + '\n')
        (ROOT / 'game/worlds/metal/life.json').write_text(json.dumps(LAST['life'], indent=1) + '\n')
        print('wrote game/worlds/metal/track.json and life.json:', len(LAST['life']), 'life entries')
    if '--plot' in sys.argv:
        out = Path(sys.argv[sys.argv.index('--plot') + 1]); out.parent.mkdir(parents=True, exist_ok=True)
        extras = []
        for r in track['shortcuts']:
            extras.append(('line', [(q['x'], q['z']) for q in r['points']], '#ff4fd8' if r['kind'] == 'bridge' else '#7fffd4', r['width']))
        for ramp in track['ramps']:
            px, pz, yaw = __import__('layout_features').at(nodes, ramp['node'], 0, ramp['offset'])
            extras.append(('box', px, pz, ramp['width'], ramp['length'], yaw, '#ffb020'))
        for g in track['checkpoints']:
            gx, gz, yaw = __import__('layout_features').at(nodes, g['node'])
            extras.append(('text', gx + 3, gz + 3, 'G%d' % g['order'], '#ffffff'))
        for h in track['timed_hazards']:
            gx, gz, yaw = __import__('layout_features').at(nodes, h['node'], 0, h['side'] * 4)
            extras.append(('box', gx, gz, h['reach'], h['length'], yaw, '#ff3030'))
        from layout_props import SIZE
        palette = {'furnace': '#ff8040', 'pipe': '#c0c0c0', 'speaker': '#60a0ff', 'equipment': '#a07040', 'track-light': '#ffee60',
                   'stage': '#ff40c0', 'main-stage': '#ff40c0', 'crowd': '#40ff80', 'led': '#c060ff', 'spotlight': '#ffffff',
                   'amp': '#40e0e0', 'maintenance': '#e0e040', 'final': '#ff6060', 'solo': '#ff4fd8', 'piston': '#ff3030'}
        for item in track['landmarks']:
            name = item['asset'].split('/')[-1][:-4]
            w, d = SIZE.get(name, (3, 3))
            color = next((c for k, c in palette.items() if name.startswith(k)), '#8899aa')
            p = item['position']
            extras.append(('box', p['x'], p['z'], w, d, item['yaw'], color))
        print('props', len(track['landmarks']), 'skipped (no room)', LAST['placer'].skipped)
        svg(nodes, out, extras, title=f'Iron Chorus layout  {total_length(nodes):.0f} m')
        print('wrote', out)
