"""What a winter road shows of its surface (Sprint 6 F05-T14, Frostfire Run): the ice floes of a frost zone and the dark bed under the edge lines. Drawn by tools/blender/circuit_w1, no collider.

The floes are the cells of a jittered grid with holes in it, so small and large plates lie side by side and none has the outline of a rectangle or of a tile; the large ones are cracked. They begin FRONT m before the first metre with less grip as single shards, are nearly closed on the ice itself
and end TAIL m after it: the driver sees the ice before the tyres feel it. Beside the zone, out to the edge lines, a thinner cover shows that the whole road freezes there when it snows
(pitstop.json surface.ice.spots names the same stretches). Nothing lies on a boost pad, in the footprint of a hazard or on the painted lane of a shortcut.

Kept apart from track_geometry.py on purpose: that file is hashed into every track's build manifest. Pure Python, so tests/test_winter_paint.py checks the same floes that are built.
"""
import math
import random
from track_geometry import deck_gap, road_slabs

FRONT, TAIL = 14.0, 10.0        # metres of floes before the first and after the last metre of a frost zone
CELL = 2.9                      # metres between two seeds of the grid
HOLES = .3                      # share of the seeds that are missing: their neighbours grow into the gap
JOINT = .055                    # half the gap between two floes: the same along every edge
CRACK = 1.75                    # a floe with a larger mean radius (metres) is broken in two
EDGE = .95                      # metres between a floe and the edge of the road (the edge line and its bed lie there)
FORK = 14.0                     # metres from the fork of a shortcut to its entry gate
LIFT = .035                     # metres over the asphalt: over the joints of the slabs, under every painted line
RIM = .17                       # width of the edge of a floe: bright towards the moon, dark on the other side
BED = (.42, .075, .03)          # the bed of an edge line: metres inside the edge of the road, metres outside it (where the kerb line begins), metres over the road


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Ribbon:
    """The road as (metres after a node, metres to the right): the mitred rings of the edge lines, so nothing overlaps in a bend."""

    def __init__(self, track):
        self.track, self.pts = track, track['points']
        n = len(self.pts)
        self.run = [math.hypot(self.pts[(i + 1) % n]['x'] - p['x'], self.pts[(i + 1) % n]['z'] - p['z']) for i, p in enumerate(self.pts)]
        yaws = [math.atan2(self.pts[(i + 1) % n]['x'] - p['x'], self.pts[(i + 1) % n]['z'] - p['z']) for i, p in enumerate(self.pts)]
        self.normal = []
        for i in range(n):
            ax, az, bx, bz = math.cos(yaws[i - 1]), -math.sin(yaws[i - 1]), math.cos(yaws[i]), -math.sin(yaws[i])
            size = math.hypot(ax + bx, az + bz)
            x, z = (ax + bx) / size, (az + bz) / size
            miter = 1 / max(.7, x * bx + z * bz)
            self.normal.append((x * miter, z * miter))
        self.slabs = [piece for piece, _ in road_slabs(track)]

    def locate(self, node, along):
        """(index of the segment, share of it) `along` m after `node` (1-based; negative = before it)."""
        i, n = node - 1, len(self.pts)
        while along < 0:
            i -= 1
            along += self.run[i % n]
        while along >= self.run[i % n]:
            along -= self.run[i % n]
            i += 1
        return i % n, along / self.run[i % n]

    def half(self, node, along):
        i, u = self.locate(node, along)
        a, b = (self.pts[k % len(self.pts)].get('width', self.track['width']) for k in (i, i + 1))
        return min(a, b) / 2 if a != b else a / 2          # the road slab of a segment has one width

    def at(self, node, along, lateral):
        i, u = self.locate(node, along)
        k = (i + 1) % len(self.pts)
        p, q, a, b = self.pts[i], self.pts[k], self.normal[i], self.normal[k]
        x = (p['x'] + a[0] * lateral) * (1 - u) + (q['x'] + b[0] * lateral) * u
        z = (p['z'] + a[1] * lateral) * (1 - u) + (q['z'] + b[1] * lateral) * u
        return x, z, p.get('y', 0) * (1 - u) + q.get('y', 0) * u

    def top(self, x, z, near):
        """Height of the asphalt at (x, z): the highest slab there, `near` = the height of the road's own line (a deck above or below is another road)."""
        best = None
        for sx, sy, sz, w, h, d, yaw, pitch in self.slabs:
            dx, dz = x - sx, z - sz
            if abs(dx) > 40 or abs(dz) > 40:
                continue
            ahead, side = dx * math.sin(yaw) + dz * math.cos(yaw), dx * math.cos(yaw) - dz * math.sin(yaw)
            if abs(ahead) <= d / 2 * math.cos(pitch) and abs(side) <= w / 2 + .01:
                y = sy + h / 2 / math.cos(pitch) - ahead * math.tan(pitch)
                if abs(y - near) < 1.5 and (best is None or y > best):
                    best = y
        return near if best is None else best


def blocked(track, ribbon):
    """[(x, z, yaw, half length, half width)] of what no floe may cover: boost pads and hazard footprints, with half a metre of asphalt around them."""
    out, pts = [], track['points']
    for pad in track.get('boost_pads', []):
        x, z, _ = ribbon.at(pad['node'], 0.0, pad.get('offset', 0))
        out.append((x, z, heading(pts, pad['node']), pad.get('length', 3.0) / 2 + .6, pad.get('width', 7.0) / 2 + .6))
    for h in track.get('timed_hazards', []):
        p = pts[h['node'] - 1]
        wall = p.get('width', track['width']) / 2 + p.get('shoulder', track['shoulder'])
        x, z, _ = ribbon.at(h['node'], h.get('offset', 0) if h.get('kind') != 'swing' else 0, h['side'] * (wall - h['reach'] / 2))
        out.append((x, z, heading(pts, h['node']), h['length'] / 2 + 1.2, h['reach'] / 2 + .6))
    return out


def heading(pts, node):
    p, q = pts[node - 1], pts[node % len(pts)]
    return math.atan2(q['x'] - p['x'], q['z'] - p['z'])


def lanes(track):
    """[(ax, az, bx, bz, clear)] of the shortcuts: their lanes are painted on the road at the fork and at the merge. A route may begin further up the open road than its lane peels off (the leads of
    F05-T15): the lane counts from its fork, FORK metres before the entry gate. Before it the road is as slippery as beside the route, so the ice runs on under the dashes of the lead."""
    out = []
    for r in track.get('shortcuts', []):
        a, b = r['points'][0], r['points'][1]
        whole = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        u = max(0.0, r.get('entry_u', 0) - FORK / whole)
        fork = dict(x=a['x'] + (b['x'] - a['x']) * u, z=a['z'] + (b['z'] - a['z']) * u)
        out += [(p['x'], p['z'], q['x'], q['z'], r['width'] / 2 + .5) for p, q in zip([fork] + r['points'][1:], r['points'][1:])]
    return out


def cover(along, lateral, total, half):
    """Share of the road under ice `along` m after the first metre of the zone and `lateral` m from its middle."""
    share = max(.2, .8 * smooth(-FRONT, 1, along)) + .17 * smooth(0, 6, along)                 # single shards from the first metre on: they are the announcement
    share = min(share, .97 * (1 - smooth(total - 3, total + TAIL, along)))
    return share if abs(lateral) <= half else share * .5


def middle(polygon):
    """(x, y, mean distance of the corners from it) of a polygon's corners."""
    x, y = sum(p[0] for p in polygon) / len(polygon), sum(p[1] for p in polygon) / len(polygon)
    return x, y, sum(math.hypot(p[0] - x, p[1] - y) for p in polygon) / len(polygon)


def clip(polygon, ax, ay, bx, by):
    """The part of a convex polygon that is closer to a than to b, less half a joint."""
    nx, ny = bx - ax, by - ay
    return cut(polygon, nx, ny, nx * (ax + bx) / 2 + ny * (ay + by) / 2 - JOINT * math.hypot(nx, ny))


def cut(polygon, nx, ny, limit):
    """The part of a convex polygon with nx * x + ny * y <= limit."""
    side = [x * nx + y * ny - limit for x, y in polygon]
    out = []
    for i, p in enumerate(polygon):
        q, s, t = polygon[(i + 1) % len(polygon)], side[i], side[(i + 1) % len(polygon)]
        if s <= 0:
            out.append(p)
        if s * t < 0:
            u = s / (s - t)
            out.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u))
    return out


def floes(track, zone, ribbon=None):
    """[dict(node, tone, shard, outer=[(x, y, z)], inner=[...], middle=(x, y, z))] of a frost zone, always the same ones for the same data."""
    ribbon = ribbon or Ribbon(track)
    total = sum(ribbon.run[n - 1] for n in range(zone['from'], zone['to'] + 1))
    rng = random.Random('ice:' + zone['id'])
    half = max(ribbon.pts[n % len(ribbon.pts)].get('width', track['width']) for n in range(zone['from'] - 3, zone['to'] + 3)) / 2
    rows, columns = int((FRONT + TAIL + total) / CELL) + 4, int(2 * half / CELL) + 5
    seed = {}
    for r in range(rows):
        for c in range(columns):
            spot = (-FRONT + (r - 1 + rng.uniform(-.48, .48)) * CELL, (c - (columns - 1) / 2 + rng.uniform(-.48, .48) + (.5 if r % 2 else 0)) * CELL)
            if rng.random() >= HOLES:
                seed[r, c] = spot
    stops, painted, out = blocked(track, ribbon), lanes(track), []
    lie = lambda s, lat: (lambda x, z, y: (x, ribbon.top(x, z, y) + LIFT, z))(*ribbon.at(zone['from'], s, lat))
    for (r, c), (s, lat) in seed.items():
        chance, small, tone, turn = (c * .618034 + r * .754878) % 1, rng.random(), rng.random(), rng.uniform(0, math.pi)          # evenly spread, not clumped: which floes of a thin cover are there
        dense = cover(s, lat - zone.get('offset', 0), total, zone['width'] / 2)
        if chance >= dense or not -FRONT <= s <= total + TAIL:
            continue
        cell = [(s - 9, lat - 9), (s + 9, lat - 9), (s + 9, lat + 9), (s - 9, lat + 9)]
        for i in range(-4, 5):
            for j in range(-4, 5):
                other = seed.get((r + i, c + j))
                if other and (i or j):
                    cell = clip(cell, s, lat, *other)
        if len(cell) < 3:
            continue
        first, last = min(p[0] for p in cell), max(p[0] for p in cell)
        edge = min(ribbon.half(zone['from'], first + (last - first) * k / 6) for k in range(7)) - EDGE
        cell = cut(cut(cell, 0, 1, edge), 0, -1, edge)
        if len(cell) < 3:
            continue
        cs, cl, radius = middle(cell)
        parts = [cell]
        if radius > CRACK:                                                                   # a straight crack through the middle: two plates that belong together
            nx, ny = math.cos(turn), math.sin(turn)
            at = nx * cs + ny * cl
            parts = [cut(cell, nx, ny, at - JOINT), cut(cell, -nx, -ny, -at - JOINT)]
        for part in parts:
            if len(part) < 3:
                continue
            cs, cl, radius = middle(part)
            if radius < .6:
                continue
            size = 1 - (1 - smooth(.55, .9, dense)) * (.12 + .26 * small)                          # nearly closed on the ice, single shards at the front and beside it
            part = [(cs + (a - cs) * size, cl + (b - cl) * size) for a, b in part]
            outer, centre = [lie(a, b) for a, b in part], lie(cs, cl)
            spots = outer + [centre] + [[u + (v - u) * k / 8 for u, v in zip(p, q)] for p, q in zip(outer, outer[1:] + outer[:1]) for k in range(1, 8)] + [[(u + v) / 2 for u, v in zip(p, centre)] for p in outer]
            if any(inside(stops, p[0], p[2]) or near_lane(painted, p[0], p[2]) for p in spots):
                continue
            rim = min(.3, RIM / (radius * size))
            out.append(dict(node=ribbon.locate(zone['from'], cs)[0] + 1, along=cs, lateral=cl, tone=tone, shard=size < .8, outer=outer,
                            inner=[lie(a + (cs - a) * rim, b + (cl - b) * rim) for a, b in part], middle=centre))
    return out


def floe_colors(floe, core, light, rim):
    """[edge, facet, edge, facet, ...] around a floe, cut like a stone: what faces the moon (it stands in the north-west) is lighter, the other side darker. One floe in six is old, dark ice."""
    mix = lambda a, b, t: tuple(p + (q - p) * t for p, q in zip(a, b))
    out, n, m = [], len(floe['outer']), floe['middle']
    base = mix(core, light, 0 if floe['tone'] < .16 else .25 + .6 * floe['tone'])
    for i in range(n):
        a, b = floe['inner'][i], floe['inner'][(i + 1) % n]
        dx, dz = (a[0] + b[0]) / 2 - m[0], (a[2] + b[2]) / 2 - m[2]
        facing = (dx * -.6 + dz * .8) / (math.hypot(dx, dz) or 1)
        out.append(mix(base, rim, .25 + .75 * facing) if facing > 0 else mix(base, core, -.8 * facing))
        out.append(mix(base, light, .55 * facing) if facing > 0 else mix(base, core, -.5 * facing))
    return out


def inside(stops, x, z):
    for sx, sz, yaw, length, width in stops:
        dx, dz = x - sx, z - sz
        if abs(dx * math.sin(yaw) + dz * math.cos(yaw)) < length and abs(dx * math.cos(yaw) - dz * math.sin(yaw)) < width:
            return True
    return False


def near_lane(painted, x, z):
    for ax, az, bx, bz, clear in painted:
        dx, dz = bx - ax, bz - az
        u = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        if math.hypot(x - ax - dx * u, z - az - dz * u) < clear:
            return True
    return False


def edge_bed(track, first, last, ribbon=None):
    """(vertices, faces) of the dark strip along both edge lines for the segments first..last. Snow never lies on it (surface code 0), so the coloured line keeps a dark neighbour when the road turns white."""
    ribbon = ribbon or Ribbon(track)
    pts, vertices, faces = track['points'], [], []
    count = len(pts)
    for sign in (-1, 1):
        base = len(vertices)
        for i in range(first - 1, last + 1):
            p, before, (nx, nz) = pts[i % count], pts[(i - 1) % count], ribbon.normal[i % count]
            half = (p.get('width', track['width']) + before.get('width', track['width'])) / 4          # the ring of the edge line (build.py road_edges)
            for offset in (half - BED[0], half + BED[1]):
                x, z = p['x'] + nx * sign * offset, p['z'] + nz * sign * offset
                vertices.append((x, ribbon.top(x, z, p.get('y', 0)) + BED[2], z))
        for k in range(last - first + 1):
            gap = deck_gap(track, (first - 1 + k) % count + 1)
            if gap and gap['side'] == sign:
                continue
            a, b = base + 2 * k, base + 2 * k + 2
            faces.append((a, a + 1, b + 1, b) if sign > 0 else (a + 1, a, b, b + 1))
    return vertices, faces
