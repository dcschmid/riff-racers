"""Stable Solo / Backstage route IDs and source-derived barrier mouths."""
from layout_path import distance
import math

def chord_frame(nodes, entry, exit_):
    a, b = nodes[entry - 1], nodes[exit_ - 1]
    length = distance(a, b)
    ux, uz = (b['x'] - a['x']) / length, (b['z'] - a['z']) / length
    return a, length, (ux, uz), (uz, -ux)


def route(nodes, marks, ident, name, entry_key, exit_key, profile, width, **extra):
    """profile rows are (u along chord, v lateral right+, deck height y, AI speed m/s)."""
    entry, exit_ = marks[entry_key], marks[exit_key]
    a, length, (ux, uz), (rx, rz) = chord_frame(nodes, entry, exit_)
    pts = [dict(x=round(a['x'] + ux * length * u + rx * v, 3), z=round(a['z'] + uz * length * u + rz * v, 3), y=round(a.get('y', 0) + (nodes[exit_ - 1].get('y', 0) - a.get('y', 0)) * u + y, 3), speed=speed)
           for u, v, y, speed in profile]
    b = nodes[exit_ - 1]
    pts[0].update(x=a['x'], z=a['z']); pts[-1].update(x=b['x'], z=b['z'])
    return dict(id=ident, name=name, node=entry, exit_node=exit_, width=width, points=pts, **extra)


def routes(nodes, marks, gate_list):
    def entry_gate(entry):
        return next(i + 1 for i, g in enumerate(gate_list) if g['node'] > entry)
    solo_profile = [(0, 0, 0, 22), (.14, 1, .9, 23), (.32, 1.8, 1.7, 24),
                    (.52, 1.2, 2, 24), (.72, -1.2, 1.6, 23), (.90, -.6, .6, 23), (1, 0, 0, 24)]
    maint_profile = [(0, 0, 0, 20), (.28, 1.1, 0, 21), (.5, -1.1, 0, 21), (.75, .9, 0, 21), (1, 0, 0, 22)]
    solo = route(nodes, marks, 'solo_bridge', 'SOLO BRIDGE', 'solo_entry', 'solo_exit', solo_profile, 5,
                 entry_gate=entry_gate(marks['solo_entry']), entry_u=.8, timeout=8,
                 exit_strength=8, exit_duration=.8, reward='solo', kind='bridge')
    maint = route(nodes, marks, 'maintenance_corridor', 'BACKSTAGE CUT', 'maint_entry', 'maint_exit', maint_profile, 5.4,
                  entry_gate=entry_gate(marks['maint_entry']), entry_u=.8, timeout=7,
                  exit_strength=5, exit_duration=.5, reward='maintenance', kind='corridor',
                  wall_penalty=dict(min_severity=4, speed_factor=.8, cooldown=1))
    # Barrier gaps are computed from where each barrier line crosses the route corridor.
    solo['openings'] = corridor_openings(nodes, solo, 1)
    maint['openings'] = corridor_openings(nodes, maint, 1)
    return [solo, maint]


def corridor_openings(nodes, r, side, margin=1.6):
    """Wall segments (node ranges) whose barrier would sit inside a corridor mouth."""
    from layout_features import frame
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
