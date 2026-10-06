#!/usr/bin/env python3
"""Iron Chorus lap layout: section spec -> racing line (and, later, every derived track field).

Run `python3 tools/asset_import/layout.py --plot build/layout.svg` to inspect the map.
"""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout_features import chunk_list, ground_extents
from layout_path import Path as Line, length_between, total_length, clearance_report, svg, distance

ROOT = Path(__file__).resolve().parents[2]
LEGACY = json.loads((ROOT / 'tools/asset_import/layout_legacy.json').read_text())

# Free closure parameters are solved so the loop closes exactly on node 1.
PARAMS = dict(
    furnace=dict(r_in=21, r_out=19, w=10, v=17),
    stage_straight=0.0, final_straight=0.0,
)


def build(stage_straight, final_straight, P=PARAMS):
    opening = LEGACY['opening_nodes']
    p = Line(opening[-1]['x'], opening[-1]['z'], 0, 'furnace')
    p.nodes = [dict(n, section='wall' if i < 16 else 'furnace') for i, n in enumerate(opening)]
    a, b = opening[-2], opening[-1]
    p.heading = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    f = P['furnace']
    # FURNACE RUN: medium-speed S-bends, narrower road, heavy braking into the first corner.
    p.straight(6, (13, f['w']), (20, f['v']))
    p.arc(-30, f['r_in'], f['w'], f['v'])
    p.arc(60, f['r_out'], f['w'], f['v'])
    p.straight(3, f['w'], f['v'])
    p.arc(-60, f['r_out'], f['w'], f['v'])
    p.arc(30, f['r_in'], f['w'], f['v'])
    p.straight(4, (f['w'], 13), (f['v'], 20))
    # BLAST FURNACE JUMP: widening approach, twin ramps, flat landing, taper.
    p.mark('jump_start')
    p.straight(14, (13, 20), (22, 25), section='jump')
    p.straight(12, 20, 25)
    p.mark('ramp')
    p.straight(12, 20, 25)
    p.straight(40, 20, 25)
    p.mark('landing_end')
    p.straight(10, (20, 13), (25, 22))
    p.mark('jump_end')
    p.arc(90, 26, (13, 10), (22, 15), section='backstage')
    p.mark('chicane_start')
    # BACKSTAGE CHICANE
    p.straight(3, 9, 14)
    for ang in (-30, 60, -60, 30):
        p.arc(ang, 16, 9, 14)
    p.straight(3, (9, 13), (14, 20))
    # SOLO SPLIT: main detour bulges outside; the deck cuts across the inside.
    p.mark('solo_entry')
    p.arc(-70, 22, 13, 21, section='solo')
    p.straight(8, 13, 21)
    p.arc(140, 22, 13, 21)
    p.straight(8, 13, 21)
    p.arc(-70, 22, 13, 21)
    p.mark('solo_exit')
    p.mark('stage_start')
    # SW corner, west edge and MAIN STAGE
    p.arc(90, 32, 14, 22, section='stage')
    p.straight(stage_straight, 14, 23, step=8)
    p.arc(90, 32, 14, 22)
    p.straight(60, (14, 16), (22, 22), step=8)
    # MOSH PIT SPIRAL: left U-turn with tightening radius
    p.mark('stage_exit')
    p.arc(-180, 38, 16, 22, radius_end=28, drift=True, section='mosh')
    p.mark('mosh_end')
    # AMP TUNNEL (west-bound)
    p.mark('tunnel_start')
    p.straight(140, (14, 12), (24, 26), step=8, section='tunnel')
    p.mark('tunnel_end')
    # hairpin back toward the north edge, then the MAINTENANCE split on the east-bound run
    p.arc(180, 24, 14, 17, section='maintenance')
    p.mark('maint_entry')
    p.arc(-60, 21, 13, 22)
    p.straight(8, 13, 22)
    p.arc(120, 21, 13, 22)
    p.straight(8, 13, 22)
    p.arc(-60, 21, 13, 22)
    p.mark('maint_exit')
    p.mark('final_start')
    # FINAL RIFF: sprint, drift sweeper, line
    p.straight(final_straight, (13, 15), (22, 25), step=8, section='final_riff')
    p.arc(35, 90, 15, 24, drift=True)
    p.mark('sweeper_end')
    p.straight(30, (15, 13), (24, 24), step=8, section='pit')
    return p


def solve():
    """Closure: stage and final straights are free; the loop must end exactly on node 1."""
    goal = LEGACY['opening_nodes'][0]
    def end(a, b):
        q = build(a, b); return q.x, q.z
    x0, z0 = end(0, 0); x1, z1 = end(1, 0); x2, z2 = end(0, 1)
    ax, az, bx, bz = x1 - x0, z1 - z0, x2 - x0, z2 - z0
    det = ax * bz - bx * az
    dx, dz = goal['x'] - x0, goal['z'] - z0
    return (dx * bz - bx * dz) / det, (ax * dz - dx * az) / det


def centerline():
    a, b = solve()
    q = build(a, b)
    nodes = q.nodes[:-1]  # the last point coincides with node 1
    return nodes, q.marks, (a, b)


LAST = {}
# Kit modules authored for the expanded circuit (see assets/blender/metal/README.md).
NEW_KIT = ('piston-housing', 'piston-head', 'furnace-gantry', 'amp-tunnel-segment', 'amp-tunnel-portal',
           'maintenance-door', 'maintenance-block', 'main-stage', 'stage-portal', 'led-screen',
           'spotlight-tower', 'crowd-silhouettes')


def assemble():
    from layout_features import (gates as make_gates, respawns, pads, ramps, landing_zones, pistons,
                                 pulse_lanes, routes, sections)
    nodes, marks, free = centerline()
    n = len(nodes)
    gate_list = make_gates(marks, nodes)
    points = []
    for i, node in enumerate(nodes, 1):
        point = {k: node[k] for k in ('x', 'z', 'speed', 'width')}
        for k in ('x', 'z'):
            point[k] = round(point[k], 4)
        if node.get('drift') or 5 <= i <= 16:
            point['drift'] = True
        if node['section'] == 'tunnel':
            point['shoulder'] = 1.5   # narrow visual framing inside the Amp Tunnel
        points.append(point)
    spawns = [dict(id=f'driver_{k}', node=node, lane=lane) for k, (node, lane) in enumerate(
        [(n, -2.1), (n, 2.1), (n - 1, -2.1), (n - 1, 2.1), (n - 2, -2.1),
         (n - 2, 2.1), (n, -4.9), (n, 4.9), (n - 1, -4.9), (n - 1, 4.9),
         (n - 2, -4.9), (n - 2, 4.9)], 1)]
    zones = sections(nodes)
    track = dict(
        id='iron_chorus', world_id='metal', laps=3, max_grid_size=12, width=12, shoulder=4, points=points,
        checkpoints=gate_list, finish='gate_1', spawns=spawns, boost_pads=pads(marks),
        ramps=ramps(marks), landing_zones=landing_zones(marks), timed_hazards=pistons(nodes, marks),
        pulse_lanes=pulse_lanes(marks, nodes), shortcuts=routes(nodes, marks, gate_list),
        respawns=respawns(nodes, gate_list, marks),
        music_triggers=[dict(id='stage_marker', node=marks['stage_start'] + 12, event='stage_approach')],
        remix_triggers=[], art_zones=zones, landmarks=[LEGACY['wall_of_sound'], *LEGACY['landmarks'].values()], marks=marks,
        assets=LEGACY['assets'], visual_kit=LEGACY['visual_kit'], skyline_compounds=[],
        ground=ground_extents(nodes), chunks=chunk_list(nodes))
    from layout_props import Placer
    from layout_scenery import dress
    placer = dress(Placer(track, nodes, marks))
    from layout_life import life_entries, light_pools, skyline, distant_rigs
    track['skyline_compounds'] = skyline(placer, track, nodes)
    track['landmarks'] = track['landmarks'] + placer.items + distant_rigs(placer, track, nodes, track['skyline_compounds'])
    track['light_pools'] = light_pools(placer, track, nodes)
    kit = dict(LEGACY['visual_kit'])
    for name in NEW_KIT:
        kit[name] = f'assets/processed/metal/{name}.glb'
    track['visual_kit'] = kit
    used = {i['asset'] for i in track['landmarks'] if i.get('asset')} | set(kit.values())
    chunks = [f"assets/processed/metal/circuit/metal-circuit-{c['id']}.glb" for c in track['chunks']]
    track['assets'] = sorted(used) + chunks + ['assets/processed/kart.glb']
    LAST.update(placer=placer, nodes=nodes, life=life_entries(placer, track, nodes))
    return track


def sections_report(nodes):
    seen, order = {}, []
    for i, n in enumerate(nodes, 1):
        s = n['section']
        if s not in seen:
            seen[s] = [i, i]; order.append(s)
        seen[s][1] = i
    return [(s, seen[s][0], seen[s][1], length_between(nodes, seen[s][0], seen[s][1] % len(nodes) + 1)) for s in order]


if __name__ == '__main__':
    if '--track' in sys.argv:           # generated tracks: tools/asset_import/tracks/<id>.py
        import tracklayout
        sys.exit(tracklayout.main(sys.argv[1:]))
    nodes, marks, free = centerline()
    print(f'nodes {len(nodes)}  length {total_length(nodes):.0f} m  stage_straight {free[0]:.1f}  final_straight {free[1]:.1f}')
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
