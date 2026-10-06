"""Gameplay features derived from the centre-line: gates, respawns, pads, jump, hazards, routes.

Everything is positioned by node index (1-based) and metre offsets so retuning the lap
geometry moves features with it. Lateral offsets are right-positive, like query.spawn.
"""
import math
from layout_path import distance, length_between

SECTIONS = [
    ('pit', 'START GRID', 'Festival loading apron and start truss'),
    ('wall', 'WALL OF SOUND', 'Fast opening sweep dominated by the Wall of Sound'),
    ('furnace', 'FURNACE RUN', 'Hot steel S-bends, pipes and timed pistons'),
    ('jump', 'BLAST FURNACE JUMP', 'Twin ramps over a furnace pit, wide landing'),
    ('backstage', 'BACKSTAGE CHICANE', 'Service cases and tight stage supports'),
    ('solo', 'SOLO ROUTE', 'Magenta waveform gates over an elevated bridge'),
    ('stage', 'MAIN STAGE', 'Festival stage portal, screens and speaker arrays'),
    ('mosh', 'MOSH PIT SPIRAL', 'Sweeping crowd arena with moving spotlights'),
    ('tunnel', 'AMP TUNNEL', 'Speaker tunnel with pulsing boost lanes'),
    ('maintenance', 'MAINTENANCE SHORTCUT', 'Service block with a hidden corridor'),
    ('final_riff', 'FINAL RIFF', 'Lit drift sweeper and the sprint to the line'),
]


def frame(nodes, i):
    """Position and heading of node i (1-based); heading is the direction to node i+1."""
    n = len(nodes)
    p, q = nodes[(i - 1) % n], nodes[i % n]
    return p['x'], p['z'], math.atan2(q['x'] - p['x'], q['z'] - p['z'])


def at(nodes, i, along=0.0, lateral=0.0):
    x, z, yaw = frame(nodes, i)
    return (x + math.sin(yaw) * along + math.cos(yaw) * lateral,
            z + math.cos(yaw) * along - math.sin(yaw) * lateral, yaw)


def node_at_distance(nodes, start, meters):
    """Node index reached `meters` after `start` along the lap."""
    n, total, i = len(nodes), 0.0, start
    while total < meters:
        total += distance(nodes[i - 1], nodes[i % n])
        i = i % n + 1
    return i


def sections(nodes):
    """Contiguous node ranges per section id, in lap order (covers every node once)."""
    runs = []
    for i, node in enumerate(nodes, 1):
        if runs and runs[-1][0] == node['section']:
            runs[-1][2] = i
        else:
            runs.append([node['section'], i, i])
    names = {s: (name, idea) for s, name, idea in SECTIONS}
    return [dict(id=s, name=names[s][0], nodes=[a, b], idea=names[s][1]) for s, a, b in runs]


def gates(marks, nodes):
    m = marks
    chosen = [1, 17, 27, m['jump_start'], m['landing_end'], m['chicane_start'] + 4,
              m['solo_exit'] + 3, m['stage_start'] + 18, m['stage_exit'] - 14, m['stage_exit'] + 14,
              m['mosh_end'] - 4, m['tunnel_start'] + 6, m['tunnel_end'] + 4, m['maint_entry'] - 5,
              m['maint_exit'] + 3, m['sweeper_end'] - 3]
    return [dict(id=f'gate_{k}', order=k, node=node) for k, node in enumerate(chosen, 1)]


def respawns(nodes, gate_list, marks, spacing=40.0):
    """Gate nodes plus a recovery point every ~40 m; extras sit after landings and routes."""
    picked = {}
    count = len(gate_list)
    for k, g in enumerate(gate_list):
        nxt = gate_list[(k + 1) % count]['node']
        node, last = g['node'], g['node']
        picked[node] = 'gate'
        while True:
            node = node_at_distance(nodes, node, spacing)
            span = length_between(nodes, g['node'], node)
            if span >= length_between(nodes, g['node'], nxt) - spacing * .5 or node == nxt:
                break
            picked[node] = 'interval'
    extras = {
        'jump_landing': marks['ramp'] + 7, 'solo_mid': (marks['solo_entry'] + marks['solo_exit']) // 2,
        'tunnel_mid': (marks['tunnel_start'] + marks['tunnel_end']) // 2,
        'maintenance_mid': (marks['maint_entry'] + marks['maint_exit']) // 2,
        'stage_front': marks['stage_start'] + 30,
    }
    for name, node in extras.items():
        picked[node] = name
    return [dict(id=f'respawn_{node}', node=node, kind=kind) for node, kind in sorted(picked.items())]


def pads(marks):
    return [
        dict(id='amp_boost', node=12, radius=4, strength=9, duration=1.1),
        dict(id='furnace_exit_boost', node=marks['jump_start'] - 2, radius=4, strength=6, duration=.7),
        dict(id='mosh_exit_boost', node=marks['mosh_end'] - 2, radius=4, strength=9, duration=1.1),
        dict(id='tunnel_boost_a', node=marks['tunnel_start'] + 3, radius=4, strength=10, duration=1.2),
        dict(id='tunnel_boost_b', node=marks['tunnel_end'] - 3, radius=4, strength=10, duration=1.2),
        dict(id='final_boost', node=marks['sweeper_end'] - 1, radius=4, strength=9, duration=1.1),
    ]


def ramps(marks):
    node = marks['ramp']
    return [
        dict(id='blast_normal', variant='normal', node=node, offset=-4.5, length=10, width=11, height=2.3, impulse=7.5),
        dict(id='blast_risk', variant='risk', node=node, offset=6.6, length=12, width=5.2, height=3.6, impulse=10.0),
    ]


def landing_zones(marks):
    """Perfect-landing strips: where a clean jump lands, measured along the track from the ramp node."""
    node = marks['ramp']
    return [
        dict(id='blast_risk_landing', ramp='blast_risk', node=node, offset=6.6, width=8.0,
             start=33.0, finish=52.0, quality='perfect', boost_strength=9, boost_duration=1.0),
        dict(id='blast_normal_landing', ramp='blast_normal', node=node, offset=-4.5, width=11.0,
             start=24.0, finish=44.0, quality='clean', boost_strength=0, boost_duration=0),
    ]


def pistons(nodes, marks):
    """Furnace Run timed pistons: periodic, telegraphed, always a free lane of >= 4.5 m."""
    f = [i for i, n in enumerate(nodes, 1) if n['section'] == 'furnace']
    a, b = f[len(f) // 4], f[(3 * len(f)) // 5]
    return [
        dict(id='furnace_piston_a', node=a, side=1, reach=7.5, length=3.2, period=4.0, offset=0.0, telegraph=.9, strike=.2, extended=1.5, retract=.4, creep=.8),
        dict(id='furnace_piston_b', node=b, side=-1, reach=7.5, length=3.2, period=4.0, offset=2.0, telegraph=.9, strike=.2, extended=1.5, retract=.4, creep=.8),
    ]


def pulse_lanes(marks, nodes):
    t0 = marks['tunnel_start']
    base = [(t0 + 6, -3.2, 0.0), (t0 + 6, 3.2, .5), (t0 + 10, -3.2, .5), (t0 + 10, 3.2, 0.0)]
    return [dict(id=f'amp_lane_{k}', node=node, offset=off, width=3.2, length=6.0, period=4, phase=ph,
                 duty=.5, strength=10, duration=.9) for k, (node, off, ph) in enumerate(base, 1)]


def chord_frame(nodes, entry, exit_):
    a, b = nodes[entry - 1], nodes[exit_ - 1]
    length = distance(a, b)
    ux, uz = (b['x'] - a['x']) / length, (b['z'] - a['z']) / length
    return a, length, (ux, uz), (uz, -ux)


def route(nodes, marks, ident, name, entry_key, exit_key, profile, width, **extra):
    """profile rows are (u along chord, v lateral right+, deck height y, AI speed m/s)."""
    entry, exit_ = marks[entry_key], marks[exit_key]
    a, length, (ux, uz), (rx, rz) = chord_frame(nodes, entry, exit_)
    pts = [dict(x=round(a['x'] + ux * length * u + rx * v, 3), z=round(a['z'] + uz * length * u + rz * v, 3), y=y, speed=speed)
           for u, v, y, speed in profile]
    b = nodes[exit_ - 1]
    pts[0].update(x=a['x'], z=a['z']); pts[-1].update(x=b['x'], z=b['z'])
    return dict(id=ident, name=name, node=entry, exit_node=exit_, width=width, points=pts, **extra)


def routes(nodes, marks, gate_list):
    def entry_gate(entry):
        return next(i + 1 for i, g in enumerate(gate_list) if g['node'] > entry)
    solo_profile = [(0, 0, 0, 21), (.10, 1.0, .5, 22), (.21, 2.0, 1.5, 22), (.34, 3.4, 2.3, 22), (.50, 3.0, 2.3, 22),
                    (.57, 0.4, 2.3, 19), (.66, -2.8, 2.2, 18), (.76, -1.6, 1.8, 19), (.87, .6, .9, 21), (1, 0, 0, 22)]
    maint_profile = [(0, 0, 0, 20), (.25, 1.3, 0, 21), (.5, -1.3, 0, 21), (.75, 1.3, 0, 21), (1, 0, 0, 20)]
    solo = route(nodes, marks, 'solo_bridge', 'SOLO', 'solo_entry', 'solo_exit', solo_profile, 4.8,
                 entry_gate=entry_gate(marks['solo_entry']), timeout=8, exit_strength=8, exit_duration=.8,
                 reward='solo', kind='bridge')
    maint = route(nodes, marks, 'maintenance_corridor', 'MAINTENANCE', 'maint_entry', 'maint_exit', maint_profile, 6.0,
                  entry_gate=entry_gate(marks['maint_entry']), timeout=7, exit_strength=5, exit_duration=.5,
                  reward='maintenance', kind='corridor')
    # Barrier gaps are computed from where each barrier line crosses the route corridor.
    solo['openings'] = [dict(side=1, **{'from': marks['solo_entry'] - 2, 'to': marks['solo_exit'] + 1})]
    maint['openings'] = corridor_openings(nodes, maint, 1)
    return [solo, maint]


def corridor_openings(nodes, r, side, margin=1.6):
    """Wall segments (node ranges) whose barrier would sit inside a corridor mouth."""
    hit = []
    for i in range(r['node'], r['exit_node'] + 1):
        x, z, yaw = frame(nodes, i)
        w = nodes[i - 1].get('width', 12) / 2 + 4.0
        wx, wz = x + math.cos(yaw) * side * w, z - math.sin(yaw) * side * w
        if min(point_to_route(wx, wz, r)) < r['width'] / 2 + margin:
            hit.append(i)
    if not hit:
        raise ValueError('route corridor never crosses the barrier line: ' + r['id'])
    runs = [[hit[0], hit[0]]]
    for i in hit[1:]:
        if i - runs[-1][1] <= 1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    return [dict(side=side, **{'from': a, 'to': b}) for a, b in runs]


def point_to_route(x, z, r):
    out = []
    for a, b in zip(r['points'], r['points'][1:]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
        out.append(math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u))
    return out


def chunk_list(nodes, short=70.0, long=140.0):
    """Visual chunks: contiguous node ranges (split by length/section) + ground + far quadrants."""
    chunks, start, run, label, count = [], 1, 0.0, nodes[0]['section'], {}
    for i in range(1, len(nodes) + 1):
        nxt = nodes[i % len(nodes)]
        run += distance(nodes[i - 1], nxt)
        last = i == len(nodes)
        boundary = nxt['section'] != nodes[i - 1]['section'] and run >= short
        if last or boundary or run >= long:
            section = nodes[start - 1]['section']
            count[section] = count.get(section, 0) + 1
            chunks.append(dict(id=f'{section}{count[section]}', nodes=[start, i]))
            start, run = i + 1, 0.0
    # Merge slivers (< 40 m) into their predecessor so no chunk is a thin strip.
    merged = []
    for c in chunks:
        span = length_between(nodes, c['nodes'][0], c['nodes'][1] % len(nodes) + 1)
        if merged and span < 40:
            merged[-1]['nodes'][1] = c['nodes'][1]
        else:
            merged.append(c)
    for k, c in enumerate(merged, 1):
        tally = {}
        for i in range(c['nodes'][0], c['nodes'][1] + 1):
            tally[nodes[i - 1]['section']] = tally.get(nodes[i - 1]['section'], 0) + 1
        c['id'] = f"c{k:02d}_{max(tally, key=tally.get)}"
    return merged + [dict(id='ground', nodes=[]), *(dict(id='far_' + q, nodes=[]) for q in ('ne', 'nw', 'se', 'sw'))]


def ground_extents(nodes, margin=110.0):
    xs = [n['x'] for n in nodes]; zs = [n['z'] for n in nodes]
    x0, x1, z0, z1 = min(xs) - margin, max(xs) + margin, min(zs) - margin, max(zs) + margin
    return dict(x=round((x0 + x1) / 2, 1), z=round((z0 + z1) / 2, 1), width=round(x1 - x0), depth=round(z1 - z0))
