"""Centre-line frames and chunking shared by every generated track.

Everything is positioned by node index (1-based) and metre offsets so retuning the lap
geometry moves features with it. Lateral offsets are right-positive, like query.spawn.
"""
import math
from layout_path import distance, length_between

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
