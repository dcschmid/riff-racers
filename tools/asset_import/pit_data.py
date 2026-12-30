"""Derived pit lane data shared by every track with a pit lane: walls, main-barrier openings, gate spans, bays, markers and respawns.

A track describes its lane once, in a spec module (`tracks/<id>_pit.py`: `PIT` numbers, `centreline(ctx)`, `entry_node(ctx)`, `extents(ctx, path)`); `build(ctx, spec)`
turns that into the `pitlane` block of track.json and the checkpoint `gate_spans`. All of it comes from the lane centre line and the racing line, so retuning either one
moves walls, openings, spans and bays with it. Lateral offsets are right-positive; headings are radians clockwise from +Z, like the rest of track.json.
The lane is on the LEFT of the racing line (the main barrier openings and the nose pieces use the left barrier line).
"""
import math
from layout_path import distance

def merge(extent, shift, radius):
    """Right arc a, straight s, left arc a: lateral shift `shift` (m, positive) over `extent` m of the straight; returns (a, s) by bisection on a."""
    shift = abs(shift)

    def lateral(a):
        r = math.radians(a)
        return 2 * radius * (1 - math.cos(r)), 2 * radius * math.sin(r), math.sin(r), math.cos(r)

    def forward(a):
        side, along, sin, cos = lateral(a)
        s = (shift - side) / sin
        return along + s * cos, s
    hi_limit = math.degrees(math.acos(max(-1.0, 1.0 - shift / (2 * radius))))     # beyond this the two arcs alone already overshoot `shift` and the straight between them would run backwards
    lo, hi = 1.0, min(60.0, hi_limit)
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if forward(mid)[0] > extent else (lo, mid)
    a = (lo + hi) / 2
    return a, forward(a)[1]


def funnel_in(path, angle, radius, speed, PIT, step, run_in):
    """The arc in front of the garage row. The entry funnel of the apron (`PIT['taper'][0]` metres) is longer than the straight `run_in` between the arc and the first garage,
    so it begins on the arc: the same circle, sampled every `PIT['taper_step']` metres there."""
    tail = min(angle, math.degrees(max(0.0, PIT['taper'][0] - run_in) / radius))
    if angle - tail > .01:
        path.arc(angle - tail, radius, PIT['lane'], speed, step=step)
    if tail > .01:
        path.arc(tail, radius, PIT['lane'], speed, step=PIT['taper_step'])


def funnel_out(path, angle, radius, speed, PIT, step, gap):
    """The first merge arc behind the garage row: the exit funnel (`PIT['taper'][1]` metres) starts on the straight `gap` behind the last garage and ends on the arc."""
    tail = min(angle, math.degrees(max(0.0, PIT['taper'][1] - gap) / radius))
    if tail > .01:
        path.arc(tail, radius, PIT['lane'], speed, step=PIT['taper_step'])
    if angle - tail > .01:
        path.arc(angle - tail, radius, PIT['lane'], speed, step=step)


def lane_extents(path, PIT):
    """Drivable metres left / right of the centre line per node: the mouth is flared, the bay zone has the apron on its outer side, and the apron opens before the first garage
    and closes behind the last one in a straight funnel (`PIT['taper']`: metres of the entry and of the exit funnel). A 90-degree step at the ends of the garage row (every track
    before Sprint 6 I01-T16, four of them until the rework package after C03-T16) stands 5 m before the stop of bay 01 and 5 m behind bay 12: a hand-steered kart had 6 m to turn into
    bay 01 (a 56-degree jink) and 8.5 m to leave bay 12 (47 degrees), every other bay 27-40 m."""
    half = PIT['lane'] / 2
    nodes = path.nodes
    first, last = path.marks['bays_start'], path.marks['bays_end']
    s = [0.0]
    for a, b in zip(nodes, nodes[1:]):
        s.append(s[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    s_first, s_last = s[first - 1], s[last - 1]
    t_in, t_out = PIT['taper']
    for i, n in enumerate(nodes, 1):
        n['left'] = n['right'] = half
        if i <= len(PIT['flare']):
            n['left'] = n['right'] = PIT['flare'][i - 1]
        si = s[i - 1]
        if first <= i <= last:
            n['left'] = half + PIT['apron']
        elif s_first - t_in < si < s_first:                             # full width one sample before the garage row: the wall there is drawn at the narrower neighbour
            n['left'] = half + PIT['apron'] * min(1.0, (si - (s_first - t_in)) / (t_in - PIT['taper_step']))
        elif s_last < si < s_last + t_out:
            n['left'] = half + PIT['apron'] * (1.0 - (si - s_last) / t_out)
    return nodes


CORRIDOR = 0.3                 # a lane wall vertex closer than this to the main barrier line (or inside it) belongs to the road, not to a pit wall


def tidy(spec, path):
    """Lane nodes as plain track data: rounded x / z, authored AI speed and the drivable extents."""
    nodes = spec.extents(None, path)
    return [dict(x=round(n['x'], 3), z=round(n['z'], 3), speed=n['speed'], left=round(n['left'], 2), right=round(n['right'], 2)) for n in nodes]


def headings(pts):
    out = []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        out.append(math.atan2(b['x'] - a['x'], b['z'] - a['z']))
    return out


def offset(pts, h, i, lateral):
    return (pts[i]['x'] + math.cos(h[i]) * lateral, pts[i]['z'] - math.sin(h[i]) * lateral)


def arclength(pts):
    s, out = 0.0, [0.0]
    for a, b in zip(pts, pts[1:]):
        s += distance(a, b)
        out.append(s)
    return out


def at_s(pts, h, s_list, s):
    """(x, z, heading) at arclength s along the centre line."""
    s = max(0.0, min(s_list[-1], s))
    for i in range(len(pts) - 1):
        if s_list[i] <= s <= s_list[i + 1]:
            u = (s - s_list[i]) / max(1e-9, s_list[i + 1] - s_list[i])
            a, b = pts[i], pts[i + 1]
            return a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u, math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    return pts[-1]['x'], pts[-1]['z'], h[-1]


def nearest_node(ctx, x, z):
    return min(range(1, len(ctx.nodes) + 1), key=lambda i: math.hypot(ctx.nodes[i - 1]['x'] - x, ctx.nodes[i - 1]['z'] - z))


def barrier_distance(ctx, x, z):
    """Distance from (x, z) to the main barrier line (negative inside it): the road is |lateral| < width / 2 + shoulder there."""
    best = math.inf
    for i, p in enumerate(ctx.nodes):
        q = ctx.nodes[(i + 1) % len(ctx.nodes)]
        dx, dz = q['x'] - p['x'], q['z'] - p['z']
        u = max(0.0, min(1.0, ((x - p['x']) * dx + (z - p['z']) * dz) / (dx * dx + dz * dz)))
        d = math.hypot(x - p['x'] - dx * u, z - p['z'] - dz * u) - p['width'] / 2 - p.get('shoulder', ctx.meta['shoulder'])
        best = min(best, d)
    return best


def barrier_point(ctx, x, z):
    """Nearest point on the left main barrier line, so a pit wall can start / end exactly on it."""
    best = (math.inf, x, z)
    for i, p in enumerate(ctx.nodes):
        q = ctx.nodes[(i + 1) % len(ctx.nodes)]
        pe, qe = [(n['x'] + math.cos(math.atan2(q['x'] - p['x'], q['z'] - p['z'])) * -(n['width'] / 2 + n.get('shoulder', ctx.meta['shoulder'])),
                   n['z'] - math.sin(math.atan2(q['x'] - p['x'], q['z'] - p['z'])) * -(n['width'] / 2 + n.get('shoulder', ctx.meta['shoulder']))) for n in (p, q)]
        dx, dz = qe[0] - pe[0], qe[1] - pe[1]
        u = max(0.0, min(1.0, ((x - pe[0]) * dx + (z - pe[1]) * dz) / (dx * dx + dz * dz)))
        bx, bz = pe[0] + dx * u, pe[1] + dz * u
        d = math.hypot(x - bx, z - bz)
        if d < best[0]:
            best = (d, bx, bz)
    return best[1], best[2]


def wall_runs(ctx, pts, h, PIT):
    """Pit wall polylines: the road-side wall (+1) and the outer wall (-1, the garage back wall in the bay zone). Vertices on the racing
    road belong to the main barrier and are skipped; a run that begins or ends beside the main barrier is joined to it with a short nose piece."""
    half = PIT['wall'] / 2
    # The apron opens and closes in a sampled funnel (lane_extents). The outer wall runs through the narrower extent of each node and its neighbour before it: the lane slab of a
    # segment has the extent of its first node, so the wall covers the slab's edge in a widening funnel too (the difference per sample stays below the wall's thickness).
    runs = []
    for side in (1, -1):
        run, flush = [], []
        for i in range(len(pts)):
            prev = pts[i - 1] if i else pts[i]
            lateral = (pts[i]['right'] if side > 0 else -min(prev['left'], pts[i]['left'])) + half * side
            v = offset(pts, h, i, lateral)
            if barrier_distance(ctx, *v) >= CORRIDOR:
                run.append(v)
            elif run:
                flush.append(run)
                run = []
        if run:
            flush.append(run)
        for r in flush:
            if len(r) < 2:
                continue
            if barrier_distance(ctx, *r[0]) < PIT['wall'] * 4:
                r.insert(0, barrier_point(ctx, *r[0]))
            if barrier_distance(ctx, *r[-1]) < PIT['wall'] * 4:
                r.append(barrier_point(ctx, *r[-1]))
            runs.append(dict(id=f"pit_wall_{'road' if side > 0 else 'outer'}_{len(runs) + 1}", side=side, points=[[round(x, 3), round(z, 3)] for x, z in r]))
    return runs


def lane_contains(pts, h, x, z, margin=0.0):
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)
        if -0.02 <= u <= 1.02:
            lat = (x - a['x']) * math.cos(h[i]) - (z - a['z']) * math.sin(h[i])
            along = (x - a['x']) * math.sin(h[i]) + (z - a['z']) * math.cos(h[i])
            if -a['left'] - margin <= lat <= a['right'] + margin and -margin <= along <= math.hypot(dx, dz) + margin:
                return True
    return False


def openings(ctx, pts, h):
    """Left main-barrier segments that lie inside the lane (mouth and tail): {side, from, to} like the route openings."""
    n = len(ctx.nodes)
    hit = []
    for i in range(1, n + 1):
        p, q = ctx.nodes[i - 1], ctx.nodes[i % n]
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
        edge = lambda node: (node['x'] - math.cos(yaw) * (node['width'] / 2 + node.get('shoulder', ctx.meta['shoulder'])),
                             node['z'] + math.sin(yaw) * (node['width'] / 2 + node.get('shoulder', ctx.meta['shoulder'])))
        (ax, az), (bx, bz) = edge(p), edge(q)
        if any(lane_contains(pts, h, ax + (bx - ax) * t / 6, az + (bz - az) * t / 6, 0.6) for t in range(7)):
            hit.append(i)
    runs = []
    for i in hit:
        if runs and i - runs[-1][1] <= 1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    return [dict(side=-1, **{'from': a, 'to': b}) for a, b in runs]


def crossings(ctx, pts, gates):
    """Per gate order: (arclength s, lateral of the lane centre on the gate plane, half extents along the plane) where the lane crosses it."""
    s_list = arclength(pts)
    h = headings(pts)
    out = {}
    for g in gates:
        node = ctx.nodes[g['node'] - 1]
        nxt = ctx.nodes[g['node'] % len(ctx.nodes)]
        yaw = math.atan2(nxt['x'] - node['x'], nxt['z'] - node['z'])
        nx, nz = math.sin(yaw), math.cos(yaw)
        for i in range(len(pts) - 1):
            a = (pts[i]['x'] - node['x']) * nx + (pts[i]['z'] - node['z']) * nz
            b = (pts[i + 1]['x'] - node['x']) * nx + (pts[i + 1]['z'] - node['z']) * nz
            if a < 0 <= b:
                u = -a / (b - a)
                x = pts[i]['x'] + (pts[i + 1]['x'] - pts[i]['x']) * u
                z = pts[i]['z'] + (pts[i + 1]['z'] - pts[i]['z']) * u
                lateral = (x - node['x']) * math.cos(yaw) - (z - node['z']) * math.sin(yaw)
                cos = max(0.35, abs(math.cos(h[i] - yaw)))
                out.setdefault(g['order'], []).append((s_list[i] + (s_list[i + 1] - s_list[i]) * u, lateral, pts[i]['left'] / cos, pts[i]['right'] / cos))
    return out


def gate_spans(ctx, pts, gates):
    """{gate order: [lo, hi]}: lateral metres from the gate node, left negative, covering the racing road and the lane crossing."""
    spans = {}
    for order, hits in crossings(ctx, pts, gates).items():
        node = ctx.nodes[gates[order - 1]['node'] - 1]
        half = node['width'] / 2 + node.get('shoulder', ctx.meta['shoulder'])
        lo, hi = -half, half
        for _, lateral, left, right in hits:
            lo, hi = min(lo, lateral - left - .5), max(hi, lateral + right + .5)
        if lo < -half - .01 or hi > half + .01:                # only gates the lane reaches beyond the racing road get a span
            spans[order] = [round(lo, 2), round(hi, 2)]
    return spans


def gantry_s(ctx, pts, h, s_list, lo, hi, half=5.7):
    """First arclength in [lo, hi] whose gantry pylons (half m either side of the centre line) stand clear of the racing barrier: where a gantry can span the lane."""
    for s in range(int(lo), int(hi)):
        x, z, yaw = at_s(pts, h, s_list, float(s))
        if all(barrier_distance(ctx, x + math.cos(yaw) * side * half, z - math.sin(yaw) * side * half) > 1.6 for side in (-1, 1)):
            return float(s)
    return float(lo)


def build(ctx, spec):
    """The `pitlane` feature (track.json) and the checkpoint `gate_spans`."""
    PIT = spec.PIT
    path = spec.centreline(ctx)
    pts = tidy(spec, path)
    h = headings(pts)
    s_list = arclength(pts)
    marks = {k: v - 1 for k, v in path.marks.items()}                         # node index (0-based) of each named point
    gates = ctx.gate_list
    spans = gate_spans(ctx, pts, gates)
    cross = crossings(ctx, pts, gates)
    # Bays: service positions on the outer side of the lane, one per pitch along the bay zone
    s0 = s_list[marks['bays_start']]
    bays = []
    for k in range(PIT['bays']):
        s = s0 + PIT['pitch'] * (k + .5)
        x, z, yaw = at_s(pts, h, s_list, s)
        lane_edge = PIT['lane'] / 2
        stop = (x - math.cos(yaw) * PIT['stop'], z + math.sin(yaw) * PIT['stop'])
        garage = (x - math.cos(yaw) * (lane_edge + PIT['apron'] / 2), z + math.sin(yaw) * (lane_edge + PIT['apron'] / 2))
        bays.append(dict(id=f'pit_bay_{k + 1:02d}', s=round(s, 2), x=round(stop[0], 3), z=round(stop[1], 3), yaw=round(yaw, 4),
                         lane=dict(x=round(x, 3), z=round(z, 3)), zone=dict(width=6.0, depth=PIT['stop_depth']),
                         garage=dict(x=round(garage[0], 3), z=round(garage[1], 3), width=PIT['pitch'], depth=PIT['apron'])))
    # Named hooks for the future pit logic (speed zone, timing line, service points); no gameplay reads them yet
    def marker(name, s, kind):
        x, z, yaw = at_s(pts, h, s_list, s)
        return dict(id=name, kind=kind, s=round(s, 2), x=round(x, 3), z=round(z, 3), yaw=round(yaw, 4))
    # The speed zone starts under the PIT ENTRY gantry and ends under the PIT EXIT gantry: the hooks sit where the driver reads the lane begin and end.
    entry_s = gantry_s(ctx, pts, h, s_list, 24, 90)
    exit_s = gantry_s(ctx, pts, h, s_list, s_list[marks['merge_start']] + 12, s_list[-1] - 20)
    markers = [marker('pit_entry', 0.0, 'entry'), marker('pit_speed_start', entry_s, 'speed_start')]
    markers += [dict(id=b['id'], kind='bay', s=b['s'], x=b['x'], z=b['z'], yaw=b['yaw']) for b in bays]
    markers += [marker('pit_speed_end', exit_s, 'speed_end'), marker('pit_exit', s_list[-1], 'exit')]
    if 1 in cross:
        markers.append(marker('pit_timing', cross[1][0][0], 'timing'))
    if PIT.get('markers_extended'):                                           # the hooks of a later pit logic: where the lane proper starts and ends, where it merges
        markers += [marker('pit_lane_begin', s_list[marks['diversion_end']], 'lane_begin'), marker('pit_lane_end', s_list[marks['bays_end']], 'lane_end'),
                    marker('pit_merge', s_list[marks['merge_start']], 'merge')]
    # Respawns: every ~36 m along the lane, tagged with the gate the driver has passed at that point (recovery never grants credit)
    order_s = sorted((hits[0][0], order) for order, hits in cross.items())
    first = order_s[0][1] if order_s else 1
    respawns, s = [], 10.0
    while s < s_list[-1] - 12:
        near = [abs(s - c) for c, _ in order_s]
        if near and min(near) < 3.5:
            s -= 4.5
        passed = [order for c, order in order_s if c <= s]
        gate = passed[-1] if passed else (first - 2) % len(gates) + 1
        x, z, yaw = at_s(pts, h, s_list, s)
        respawns.append(dict(id=f'pit_respawn_{len(respawns) + 1:02d}', s=round(s, 2), x=round(x, 3), z=round(z, 3), yaw=round(yaw, 4), gate=gate))
        s += 36.0
    pit = dict(id=PIT['id'], entry_node=spec.entry_node(ctx), exit_node=nearest_node(ctx, pts[-1]['x'], pts[-1]['z']), width=PIT['lane'], wall=PIT['wall'], points=pts,
               walls=wall_runs(ctx, pts, h, PIT), openings=openings(ctx, pts, h), bays=bays, markers=markers, respawns=respawns,
               length=round(s_list[-1], 2))
    return dict(pitlane=pit, gate_spans=spans)
