"""Collision for big solid props that stand where a kart can drive.

A landmark is decoration and has no collision unless its placement rule gives it boxes. Most props stand beyond the barrier line, where nothing can reach them. A few kinds are
placed on the shoulder or straddle the road edge on purpose (flame towers on the headstock crest, the pressing frames, gate legs, the crystals at a corridor mouth); a kart used to
drive straight through them. This pass measures the footprint of those kinds (the geometry of the GLB between the road surface and kart height, 0.5 m cells, clustered), and adds one
box per cluster, but only where the box reaches the drivable area (inside the barrier line of the road, a shortcut corridor or the pit lane). Thin posts and small decoration (torches,
banners, snow drifts, lamp posts) are left out on purpose: they would only make the barrier lumpy.
"""
import math
import struct
import json
from pathlib import Path
import numpy as np
from track_geometry import main_distance, pit_clearance

ROOT = Path(__file__).resolve().parents[2]
CELL = .5
LOW, HIGH = .25, 3.3                     # metres above the prop's base: the slab a kart can hit
MIN_AREA = .8                            # smaller clusters are posts and trim
MAX_BOXES = 8
LANE_KEEP = 1.0                          # P08: a solid prop keeps this far from the pit lane's centre line (a kart is a 0.85 m sphere, so a kart that drives the lane's middle never touches it)
TRIM_STEP, MIN_SIDE = .05, .25           # a box that comes closer is shortened on the side that faces the lane, never below MIN_SIDE
INSIDE = 1.0                             # a box counts as "in the way" when it reaches at least this far inside the barrier line (a kart at the barrier is 0.85 m from it)
SOLID = frozenset((
    'flame-brazier-tower', 'backstage-cases', 'backstage-wagon', 'forge-press-frame', 'light-mast',
    'cath-start-gantry', 'cath-arch-gate-a', 'cath-arch-gate-b', 'cath-pit-wall-nose',
    'ff-crystal-a', 'ff-crystal-b', 'ff-high-portal', 'ff-pit-wall-nose',
    'razor-press-frame', 'riot-flame-pylon'))
# Obstacles are meant to be hit: debris that lies on the shoulder and may reach a metre onto the asphalt edge (never the racing line). Always one box around the whole cluster, asphalt or not.
OBSTACLE = frozenset(('cath-rubble-pile-a', 'cath-rubble-pile-b', 'cath-fallen-column', 'cath-pew-wreck'))      # the arch gates are not obstacles: their fallen blocks lay in the road (the modern AI has no idea of static solids and wedged against them), they were cut from the model and only the piers beyond the barrier remain
BLOCK = frozenset(('flame-brazier-tower', 'light-mast', 'riot-flame-pylon', 'ff-crystal-a', 'ff-crystal-b', 'backstage-cases', 'backstage-wagon')) | OBSTACLE   # one box around the whole cluster (towers, blobs, stacks)
_cache = {}
_triangles = {}


def primitives(path):
    """(vertices, triangles) of every primitive of a GLB: (n, 3) and (m, 3, 3) arrays in the model's own space."""
    data = (ROOT / path).read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + n])
    base = 20 + n + 8
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            pa = doc['accessors'][prim['attributes']['POSITION']]
            pv = doc['bufferViews'][pa['bufferView']]
            off = base + pv.get('byteOffset', 0) + pa.get('byteOffset', 0)
            stride = pv.get('byteStride', 12)
            raw = np.frombuffer(data, dtype=np.uint8, count=pa['count'] * stride, offset=off).reshape(pa['count'], stride)
            v = raw[:, :12].copy().view('<f4').reshape(pa['count'], 3)
            ia = doc['accessors'][prim['indices']]
            iv = doc['bufferViews'][ia['bufferView']]
            ioff = base + iv.get('byteOffset', 0) + ia.get('byteOffset', 0)
            dt = {5123: '<u2', 5125: '<u4', 5121: 'u1'}[ia['componentType']]
            idx = np.frombuffer(data, dtype=dt, count=ia['count'], offset=ioff).reshape(-1, 3)
            yield v, v[idx]


def triangles(path):
    """All triangles of a GLB as one (n, 3, 3) array."""
    if path not in _triangles:
        _triangles[path] = np.concatenate([tri for _, tri in primitives(path)]).astype(np.float64)
    return _triangles[path]


def vertices(path):
    if path in _cache:
        return _cache[path]
    out = []
    for v, tri in primitives(path):
        mid = (tri + np.roll(tri, 1, axis=1)) / 2
        out.append(np.concatenate([v, tri.mean(axis=1), mid.reshape(-1, 3)]))
    _cache[path] = np.concatenate(out).astype(np.float64)
    return _cache[path]


def clusters(cells):
    """8-connected components of a set of (i, j) cells, each dilated by one cell so a lattice tower reads as one block."""
    grown = {(i + a, j + b) for i, j in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}
    seen, out = set(), []
    for start in grown:
        if start in seen:
            continue
        stack, comp = [start], []
        seen.add(start)
        while stack:
            i, j = stack.pop()
            comp.append((i, j))
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    q = (i + a, j + b)
                    if q in grown and q not in seen:
                        seen.add(q)
                        stack.append(q)
        out.append([c for c in comp if (c in cells)])
    return [c for c in out if c]


def cover(cells):
    """Greedy cover of a cell set by rectangles (i0, i1, j0, j1), so an L-shaped footprint does not become one big box that closes the free road beside it."""
    left, out = set(cells), []
    while left:
        i, j = min(left)
        i1 = i
        while (i1 + 1, j) in left:
            i1 += 1
        j1 = j
        while all((a, j1 + 1) in left for a in range(i, i1 + 1)):
            j1 += 1
        out.append((i, i1 + 1, j, j1 + 1))
        left -= {(a, b) for a in range(i, i1 + 1) for b in range(j, j1 + 1)}
    return out


def local_boxes(item, top=HIGH):
    """Boxes (area, x, z, w, d) in the landmark's local frame, scale applied, for the slab between LOW and `top` (HIGH: the box height; the audit passes the height of a kart, so an overhang does not count)."""
    sc = item.get('scale') or [1, 1, 1]
    if not isinstance(sc, list):
        sc = [sc] * 3
    pts = vertices(item['asset'])
    x, y, z = pts[:, 0] * sc[0], pts[:, 1] * sc[1], pts[:, 2] * sc[2]
    m = (y >= LOW) & (y <= top)
    cells = {(int(math.floor(a / CELL)), int(math.floor(b / CELL))) for a, b in zip(x[m], z[m])}
    block = Path(item['asset']).stem in BLOCK
    boxes = []
    for comp in clusters(cells):
        if len(comp) * CELL * CELL < MIN_AREA:
            continue
        rects = [(min(c[0] for c in comp), max(c[0] for c in comp) + 1, min(c[1] for c in comp), max(c[1] for c in comp) + 1)] if block else cover(comp)
        for i0, i1, j0, j1 in rects:
            if (i1 - i0) * (j1 - j0) * CELL * CELL >= (MIN_AREA if block else 1.0):
                boxes.append(((i1 - i0) * (j1 - j0), (i0 + i1) / 2 * CELL, (j0 + j1) / 2 * CELL, (i1 - i0) * CELL, (j1 - j0) * CELL))
    boxes.sort(reverse=True)
    return boxes[:MAX_BOXES]


def on_asphalt(track, x, z, w, d, yaw):
    """True when any part of the rectangle lies on the asphalt (or within 15 cm of its edge): collision on the road itself would be an obstacle in the racing line."""
    s, c = math.sin(yaw), math.cos(yaw)
    for a in (-.5, -.25, 0, .25, .5):
        for b in (-.5, -.25, 0, .25, .5):
            if main_distance(track, x + c * a * w + s * b * d, z - s * a * w + c * b * d) < .15:
                return True
    return False


def in_the_way(track, x, z, w, d, yaw):
    """True when the world rectangle reaches the drivable area: inside the barrier line of the road, near a corridor, or in the pit lane."""
    s, c = math.sin(yaw), math.cos(yaw)
    for a in (-.5, 0, .5):
        for b in (-.5, 0, .5):
            px = x + c * a * w + s * b * d
            pz = z - s * a * w + c * b * d
            if main_distance(track, px, pz) < track['shoulder'] - INSIDE:
                return True
            if pit_clearance(track, px, pz) < .3:
                return True
            for r in track.get('shortcuts', []):
                for p, q in zip(r['points'], r['points'][1:]):
                    dx, dz = q['x'] - p['x'], q['z'] - p['z']
                    u = max(0, min(1, ((px - p['x']) * dx + (pz - p['z']) * dz) / (dx * dx + dz * dz or 1)))
                    if math.hypot(px - p['x'] - dx * u, pz - p['z'] - dz * u) < r['width'] / 2 + .3:
                        return True
    return False


def lane_samples(track, step=.5):
    """The pit lane's centre line, sampled every `step` metres (empty without a pit lane)."""
    pts = [(p['x'], p['z']) for p in (track.get('pitlane') or {}).get('points', [])]
    out = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az) / step))
        out += [(ax + (bx - ax) * i / n, az + (bz - az) * i / n) for i in range(n)]
    return out + pts[-1:]


def keep_off_lane(samples, wx, wz, w, d, yaw):
    """(wx, wz, w, d) of the box, shortened on the side that faces the pit lane until it is LANE_KEEP away from the lane's centre line; None when that would leave less than MIN_SIDE."""
    s, c = math.sin(yaw), math.cos(yaw)
    while samples:
        best = None
        for px, pz in samples:
            lx, lz = (px - wx) * c - (pz - wz) * s, (px - wx) * s + (pz - wz) * c
            ex, ez = max(abs(lx) - w / 2, 0), max(abs(lz) - d / 2, 0)
            if best is None or math.hypot(ex, ez) < best[0]:
                best = (math.hypot(ex, ez), lx, lz, ex, ez)
        if best[0] >= LANE_KEEP:
            break
        _, lx, lz, ex, ez = best
        if (ex >= ez and w - TRIM_STEP >= MIN_SIDE) or d - TRIM_STEP < MIN_SIDE:
            if w - TRIM_STEP < MIN_SIDE:
                return None
            sign = 1 if lx > 0 else -1
            w -= TRIM_STEP
            wx, wz = wx - sign * c * TRIM_STEP / 2, wz + sign * s * TRIM_STEP / 2
        else:
            sign = 1 if lz > 0 else -1
            d -= TRIM_STEP
            wx, wz = wx - sign * s * TRIM_STEP / 2, wz - sign * c * TRIM_STEP / 2
    return wx, wz, w, d


def add(track):
    """Give every in-the-way solid landmark its collision boxes (idempotent: landmarks that already carry boxes are left alone). Returns the number of boxes added."""
    added = 0
    for item in track['landmarks']:
        name = Path(item.get('asset', '')).stem
        if (name not in SOLID and name not in OBSTACLE) or item.get('collision_boxes'):
            continue
        p, yaw = item['position'], item['yaw']
        s, c = math.sin(yaw), math.cos(yaw)
        boxes = []
        lane = lane_samples(track) if name in SOLID else []
        for k, (_, bx, bz, w, d) in enumerate(local_boxes(item)):
            wx, wz = p['x'] + c * bx + s * bz, p['z'] - s * bx + c * bz
            if in_the_way(track, wx, wz, w, d, yaw) and (name in OBSTACLE or not on_asphalt(track, wx, wz, w, d, yaw)):
                fit = keep_off_lane(lane, wx, wz, w, d, yaw)
                if fit is None:
                    continue
                (nx, nz, w, d), (ox, oz) = fit, (wx, wz)
                bx, bz = bx + c * (nx - ox) - s * (nz - oz), bz + s * (nx - ox) + c * (nz - oz)
                boxes.append(dict(id='solid%d' % k, position=dict(x=round(bx, 3), y=round(HIGH / 2, 3), z=round(bz, 3)), size=[round(w, 3), round(HIGH, 3), round(d, 3)]))
        if boxes:
            item['collision_boxes'] = boxes
            added += len(boxes)
    return added
