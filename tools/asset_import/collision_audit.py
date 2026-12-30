"""Static collision audit of a generated track: what a kart could drive through or fall through, found from track.json and the glTF footprints, before the engine runs.

  python3 tools/asset_import/collision_audit.py cathedral_of_ash

  wall_gaps      barrier pieces that leave a gap to the next one (a kart is 1.7 m wide; the pieces of a bend used to leave up to 2.4 m on its outside)
  road_holes     grid points of the raised road (asphalt and shoulder up to 1 m inside the barrier) that no road or deck slab covers (a kart falls through them)
  route_intruders  landmarks with a vertex in the kart volume of a shortcut (a prop that stands beside a raised deck and reaches up into it: invisible to the ghost audit, which looks at the prop's own base height)
  ghost_solids   solid props (the slab between 0.25 and 3.3 m above their base, measured from the glTF) that stand where a kart can be, at the height of the road, with no collider
                 box of the generated scene within 0.4 m of them (a barrier, a pit wall or a ramp cheek makes a prop solid by itself)
The actual-engine counterpart is tools/validation/collision_probe.py (it drives into all of it). Small decoration is a ghost on purpose: GHOST_OK lists it.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import ghost_colliders                      # noqa: E402
import track_paths                          # noqa: E402
from track_geometry import (geometry, deck_geometry, collision_slabs, route_walls, route_geometry, pit_walls, deck_gap_walls, pit_road, landmark_geometry, ramp_supports, segments, main_distance, pit_clearance, in_deck_gap, deck_gap)   # noqa: E402

KART = .85
KART_TOP = 1.75                          # the sphere of a kart reaches this high: a part of a prop that starts above it can only overhang
# decoration a kart may drive through (people, thin posts, lamps and signs, the crowd and the chevron boards): never worth a collider
GHOST_OK = ('cath-pit-crew', 'cath-pit-lamp', 'cath-pit-post', 'cath-pit-sign', 'cath-pit-bay-sign', 'cath-torch', 'cath-chevron', 'cath-banner', 'marshal-post', 'cath-lantern',
            # Thunderforge: the pit crew stands against the counter wall (the kart sphere is held 0.2 m off it by the wall), and the broken end of the bridge stands in the gap, below the
            # ramp lip a kart takes off from (the cut-probe drives it); the markers, lamps, signs and beacons are thin
            'tf-pit-crew', 'tf-pit-lamp', 'tf-pit-post', 'tf-pit-sign', 'tf-pit-bay-sign', 'tf-beacon', 'tf-chevron', 'tf-windsock', 'tf-bridge-broken',
            # Iron Chorus: the shared mechanics (pit-crew-a/b/c) stand against the counter wall of the bay row, 0.35 m off it
            'pit-crew',
            # Razorline Riot: the climb and the descent of the Catwalk Cut are deck modules on trestles: the deck plate itself rises 1.5 m across the module, so the flat slab of this audit (0.25-1.75 m above
            # the module's low end) always contains it; what stands on it is a lamp post at each corner and a rope between them (thin decoration, the rope hangs above kart height). The cut-probe
            # drives the whole deck
            'razor-cut-climb',
            # Frostfire Run: the pit crew stands against the counter wall of the bay row (the wall holds the kart 0.2 m off it); the lantern posts of the High Road are bolted to the outside of the
            # deck edge and the landing lights stand beside the landing deck (thin posts, as the torches and lanterns of the Cathedral)
            'ff-pit-crew', 'ff-high-post', 'ff-landing-light',
            # the two platforms of the Frostfire Leap: the body of the ramp rises under the plank, which this audit reads as a block. That nothing of them stands over the plank or the deck is measured
            # triangle by triangle in tests/test_frostfire_leap.py (until Sprint 6 F05-T07 this line only claimed it, and the masonry of the take-off stood as a wall across the lane)
            'ff-leap-takeoff', 'ff-leap-landing',
            # Thunderforge: paint and rung covers 5 cm thick that lie on the climb of the Stormwalk Connector; the deck rises 1.2 m under them, which this audit reads as a block (Sprint 6 T04-T06)
            'tf-wind-field',
            # Frostfire Run: the same on the climb of the High Road (Sprint 6 F05-T10): paint, a cap on the kerb, and lamp stakes outside the kerb, thin as the lantern posts between them
            'ff-wind-field')


# the dressing of the routes themselves: the portals and gates stand astride their route (their legs are outside the deck), the mouth seals and ramp abutments lie below or beside it
ROUTE_FURNITURE = ('ff-high-', 'ff-leap-', 'ff-trestle', 'ff-glacier-gate', 'ff-vent-causeway', 'ff-vent-heat', 'ff-barrier', 'ff-beacon', 'ff-ground-', 'ff-lava-pool', 'ff-bridge-', 'tf-lane-joint', 'tf-wind-field', 'ff-wind-field')


def load(track_id):
    return json.loads((ROOT / track_paths.for_id(track_id).track_json).read_text())


def corners(piece):
    x, y, z, w, h, d, yaw, pitch = piece
    return x, z, w / 2, d / 2 * math.cos(pitch), yaw


def wall_gaps(track, threshold=.6):
    """[(gap in metres, x, z)] between consecutive wall pieces of one run (end of a to the box of b, measured past the .5 m thickness)."""
    walls = geometry(track)[1]

    def ends(w):
        x, y, z, wd, h, d, yaw, pitch = w
        dx, dz = math.sin(yaw) * d / 2, math.cos(yaw) * d / 2
        return (x - dx, z - dz), (x + dx, z + dz)

    def reach(point, piece):
        (x0, z0), (x1, z1) = ends(piece)
        dx, dz = x1 - x0, z1 - z0
        u = max(0, min(1, ((point[0] - x0) * dx + (point[1] - z0) * dz) / (dx * dx + dz * dz)))
        return math.hypot(point[0] - x0 - dx * u, point[1] - z0 - dz * u)

    out = []
    for a, b in zip(walls, walls[1:]):
        end, start = ends(a)[1], ends(b)[0]
        if math.hypot(end[0] - start[0], end[1] - start[1]) < 12:
            gap = min(reach(end, b), reach(start, a)) - .5
            if gap > threshold:
                out.append((round(gap, 2), round(end[0], 1), round(end[1], 1)))
    return out


def road_holes(track, cell=.6):
    """[(node, x, z)] of grid points on a raised road that no slab covers (one per node at most), plus the sample count."""
    rects = [corners(p) for p in sum(collision_slabs(track), []) + pit_road(track)]            # the slabs of the Bullet scene, not the visual ones
    big = 8.0
    index = {}
    for r in rects:
        x, z, hw, hd, yaw = r
        span = hw + hd + 1
        for i in range(int((x - span) // big), int((x + span) // big) + 1):
            for j in range(int((z - span) // big), int((z + span) // big) + 1):
                index.setdefault((i, j), []).append(r)

    def covered(px, pz):
        for x, z, hw, hd, yaw in index.get((int(px // big), int(pz // big)), []):
            dx, dz = px - x, pz - z
            if abs(dx * math.cos(yaw) - dz * math.sin(yaw)) <= hw and abs(dx * math.sin(yaw) + dz * math.cos(yaw)) <= hd:
                return True
        return False

    segs = segments(track)
    n = len(segs)
    seen, found, total = set(), {}, 0
    steps = int(14 / cell)
    for i, s in enumerate(segs):
        if max(s['y'], s['y'] + s['dy']) < 1.0:
            continue                                 # on the ground (or within a metre of it): the terrain catches the kart
        for a in range(-steps, steps + 1):
            for b in range(-steps, steps + 1):
                px, pz = s['p']['x'] + a * cell, s['p']['z'] + b * cell
                key = (round(px / cell), round(pz / cell))
                if key in seen:
                    continue
                seen.add(key)
                best, shoulder, height = 1e9, s['shoulder'], 0.0
                for k in range(i - 3, i + 4):
                    t = segs[k % n]
                    p, q = t['p'], t['q']
                    dx, dz = q['x'] - p['x'], q['z'] - p['z']
                    u = max(0, min(1, ((px - p['x']) * dx + (pz - p['z']) * dz) / (dx * dx + dz * dz)))
                    d = math.hypot(px - p['x'] - dx * u, pz - p['z'] - dz * u) - t['width'] / 2
                    if d < best:
                        best, shoulder, height = d, t['shoulder'], t['y'] + t['dy'] * u
                if best < shoulder - 1.0 and height >= 1.0 and not in_deck_gap(track, px, pz):     # the road at the sample itself, not at the segment whose neighbourhood is probed: the first metre of a climb is caught by the terrain; a declared deck gap is a pit, not a hole
                    total += 1
                    if not covered(px, pz):
                        found.setdefault(s['node'], (s['node'], round(px, 1), round(pz, 1)))
    return sorted(found.values()), total


def colliders(track):
    """Every wall-group box of the generated scene as (x, z, half width, half depth, yaw)."""
    pieces = geometry(track)[1] + route_walls(track) + pit_walls(track) + deck_gap_walls(track) + ramp_supports(track) + [p[1:] for p in landmark_geometry(track)]
    return [corners(p) for p in pieces]


def near_collider(boxes, px, pz, within=.4):
    for x, z, hw, hd, yaw in boxes:
        dx, dz = px - x, pz - z
        lx = dx * math.cos(yaw) - dz * math.sin(yaw)
        lz = dx * math.sin(yaw) + dz * math.cos(yaw)
        if math.hypot(max(abs(lx) - hw, 0), max(abs(lz) - hd, 0)) <= within:
            return True
    return False


def surfaces_at(track, segs, px, pz, ylo, yhi):
    """True when (px, pz) is drivable at a height a prop slab [ylo, yhi] would block: the main road and its shoulder band, a corridor or route deck, the pit lane.
    On the main road the segments that cover the point are grouped by height: the segment ends of a wide road overlap their neighbours (a road of 18 m with nodes 5 m apart), so a point on a climb
    is covered by the end of a lower segment and by the deck itself. Only the deepest-inside segment of a height group (within 1.2 m) counts, the road a kart really stands on; roads at another level
    (the overpass) stay separate."""
    covering = []
    for s in segs:
        p, q = s['p'], s['q']
        dx, dz = q['x'] - p['x'], q['z'] - p['z']
        u = max(0, min(1, ((px - p['x']) * dx + (pz - p['z']) * dz) / (dx * dx + dz * dz or 1)))
        d = math.hypot(px - p['x'] - dx * u, pz - p['z'] - dz * u) - s['width'] / 2
        ry = p.get('y', 0) + (q.get('y', 0) - p.get('y', 0)) * u
        if d < s['shoulder'] - .25 - KART - .25:       # a footprint must reach a quarter metre into the part of the shoulder a kart can use
            covering.append((d, ry))
    levels = []
    for d, ry in sorted(covering):
        if all(abs(ry - other) >= 1.2 for other in levels):
            levels.append(ry)
    if any(ylo <= ry + 1.7 and yhi >= ry for ry in levels):
        return True
    for r in track.get('shortcuts', []):
        for a, b in zip(r['points'], r['points'][1:]):
            if a.get('air'):
                continue
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0, min(1, ((px - a['x']) * dx + (pz - a['z']) * dz) / (dx * dx + dz * dz or 1)))
            ry = a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u
            if math.hypot(px - a['x'] - dx * u, pz - a['z'] - dz * u) < r['width'] / 2 + .3 and ylo <= ry + 1.7 and yhi >= ry:
                return True
    return pit_clearance(track, px, pz) < .3 and ylo <= 1.7


def ghost_solids(track):
    """[(landmark id, asset, x, z)] solid footprints in the drivable area at the height of the road with no collider box near them."""
    boxes, segs, out = colliders(track), segments(track), []
    for item in track['landmarks']:
        name = Path(item.get('asset', '')).stem
        if item.get('collision_boxes') or not name or name.startswith(GHOST_OK):
            continue
        try:
            footprint = ghost_colliders.local_boxes(item, top=KART_TOP)
        except (OSError, KeyError, ValueError):
            continue
        p, yaw = item['position'], item['yaw']
        s, c = math.sin(yaw), math.cos(yaw)
        base = p.get('y', 0)
        for _, bx, bz, w, d in footprint:
            wx, wz = p['x'] + c * bx + s * bz, p['z'] - s * bx + c * bz
            # a sample point of the footprint that a kart could stand on (drivable, and not walled off: a collider within a kart radius keeps the kart away from it)
            free = [(sx, sz) for a in (-.5, 0, .5) for b in (-.5, 0, .5)
                    for sx, sz in [(wx + c * a * w + s * b * d, wz - s * a * w + c * b * d)]
                    if surfaces_at(track, segs, sx, sz, base + ghost_colliders.LOW, base + KART_TOP) and not near_collider(boxes, sx, sz, within=KART + .25)]
            if free:
                out.append((item['id'], name, round(wx, 1), round(wz, 1)))
    return out


def route_intruders(track, band=(-.3, 4.0), margin=.2):
    """[(landmark id, asset, route id, metres along the route)] landmarks with a vertex inside the kart volume of a shortcut: within half the route's width (plus `margin`) of its polyline and between `band` metres
    above its deck. The ghost audit only looks at the height of the prop's own base, so a tall prop (a basalt body, an ice slab, a lava fall) that stands on the ground beside a raised deck and reaches up into it
    is invisible to it. Props that are solid by design carry collision boxes (`ghost_colliders.add`); everything else, a mesh that lies in the deck's way, is reported."""
    import numpy as np
    out = []
    for item in track['landmarks']:
        name = Path(item.get('asset', '')).stem
        if not name or name.startswith(ROUTE_FURNITURE) or item.get('collision_boxes'):
            continue
        try:
            v = ghost_colliders.vertices(item['asset'])
        except (OSError, KeyError, ValueError):
            continue
        sc = item.get('scale') or [1, 1, 1]
        if not isinstance(sc, list):
            sc = [sc] * 3
        p, yaw = item['position'], item['yaw']
        s_, c_ = math.sin(yaw), math.cos(yaw)
        lx, ly, lz = v[:, 0] * sc[0], v[:, 1] * sc[1], v[:, 2] * sc[2]
        if item.get('pitch'):                                        # a module that lies on a climb (+ tips its +z end down, as in core/environment/life.lua)
            sp, cp = math.sin(item['pitch']), math.cos(item['pitch'])
            ly, lz = ly * cp - lz * sp, ly * sp + lz * cp
        wx, wy, wz = p['x'] + c_ * lx + s_ * lz, p.get('y', 0) + ly, p['z'] - s_ * lx + c_ * lz
        reach = math.hypot(wx.max() - wx.min(), wz.max() - wz.min())
        for route in track.get('shortcuts', []):
            run = 0.0
            for a, b in zip(route['points'], route['points'][1:]):
                dx, dz = b['x'] - a['x'], b['z'] - a['z']
                seg = math.hypot(dx, dz) or 1.0
                if math.hypot(p['x'] - a['x'] - dx / 2, p['z'] - a['z'] - dz / 2) > reach + seg:
                    run += seg
                    continue
                u = np.clip(((wx - a['x']) * dx + (wz - a['z']) * dz) / (seg * seg), 0, 1)
                near = np.hypot(wx - a['x'] - dx * u, wz - a['z'] - dz * u) < route['width'] / 2 + margin
                above = wy - (a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u)
                hit = near & (above > band[0]) & (above < band[1]) if not a.get('air') else near & False
                if hit.any():
                    out.append((item['id'], name, route['id'], round(run + float(u[hit][0]) * seg, 1)))
                    break
                run += seg
            else:
                continue
            break
    return out


def _world_triangles(item):
    """The landmark's mesh as (n, 3, 3) world triangles, or None when its file cannot be read."""
    try:
        t = ghost_colliders.triangles(item['asset'])
    except (OSError, KeyError, ValueError):
        return None
    import numpy as np
    sc = item.get('scale') or [1, 1, 1]
    t = t * np.array(sc if isinstance(sc, list) else [sc] * 3, float)
    p, s_, c_ = item['position'], math.sin(item['yaw']), math.cos(item['yaw'])
    return np.stack([p['x'] + c_ * t[..., 0] + s_ * t[..., 2], p.get('y', 0) + t[..., 1], p['z'] - s_ * t[..., 0] + c_ * t[..., 2]], axis=-1)


def road_steps(track, lateral=0.0, spacing=.1):
    """[(height, node)] the steps a wheel meets on the slabs of the Bullet scene along the line `lateral` metres beside the centre line, largest first: the surface is the highest slab at every
    point, a step is what it changes by from one point to the next (a 10 % grade alone gives 1 cm per 10 cm)."""
    roads, decks = collision_slabs(track)
    slabs = [(p, math.sin(p[6]), math.cos(p[6]), math.tan(p[7]), math.cos(p[7])) for p in roads + decks]
    points, out = track['points'], []
    for i, a in enumerate(points):
        b = points[(i + 1) % len(points)]
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        length, last = math.hypot(dx, dz), None
        near = [q for q in slabs if abs(q[0][0] - a['x']) < 40 and abs(q[0][2] - a['z']) < 40 and abs(q[0][1] - a.get('y', 0)) < 5]
        for k in range(int(length / spacing)):
            x, z = a['x'] + (dx * k * spacing + dz * lateral) / length, a['z'] + (dz * k * spacing - dx * lateral) / length
            top = None
            for p, s, c, slope, flat in near:
                along, side = (x - p[0]) * s + (z - p[2]) * c, (x - p[0]) * c - (z - p[2]) * s
                if abs(along) <= p[5] / 2 * flat and abs(side) <= p[3] / 2:
                    height = p[1] + p[4] / 2 / flat - along * slope
                    top = height if top is None else max(top, height)
            if top is not None and last is not None:
                out.append((abs(top - last), i + 1))
            last = top
    return sorted(out, reverse=True)


def road_points(track, margin=0.0, step=1.0):
    """(n, 4) array: x, road height, z, node of a grid of points on the driving surface (every `step` m along and across, out to `margin` m beyond the edge of the asphalt)."""
    import numpy as np
    out, pts = [], track['points']
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        seg = math.hypot(dx, dz)
        if seg < 1e-6:
            continue
        for k in range(max(1, int(seg / step))):
            u = k * step / seg
            half = (a.get('width', track['width']) + (b.get('width', track['width']) - a.get('width', track['width'])) * u) / 2 + margin
            lat = np.arange(-half, half + .01, step)
            y = a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u
            gap = deck_gap(track, i + 1)
            if gap:                                            # no asphalt over the pit of a deck gap (Iron Leap, Frostfire Run's crevasse)
                lat = lat[lat * gap['side'] <= gap['inner'] + min(margin, 0)]      # its edge keeps the same margin as the edge of the road
            out.append(np.stack([a['x'] + dx * u + dz / seg * lat, np.full(len(lat), y), a['z'] + dz * u - dx / seg * lat, np.full(len(lat), i + 1.0)], axis=1))
    return np.concatenate(out)


def road_intruders(track, items=None, band=(.03, 2.4), margin=0.0, points=None):
    """[(landmark id, asset, node, largest height)] landmarks without collision boxes whose surface lies over the road, between `band` metres above it (up to the head of the driver;
    chains and stays that hang higher are out of the way): a ground plate that reaches onto the asphalt, the rock under a terrace. The kart drives through them. The placer only knows the centre of a prop, and `route_intruders` looks at vertices, but a ground plate is 80 m wide with few of them: here every triangle is
    laid over a grid of road points (`road_points`), so a plate counts even when all its corners lie beside the road."""
    import numpy as np
    pts = road_points(track, margin) if points is None else points
    out = []
    for item in track['landmarks'] if items is None else items:
        if not item.get('asset') or item.get('collision_boxes'):
            continue
        tri = _world_triangles(item)
        if tri is None or not len(tri):
            continue
        lo, hi = tri.min(axis=(0, 1)), tri.max(axis=(0, 1))
        near = pts[(pts[:, 0] >= lo[0]) & (pts[:, 0] <= hi[0]) & (pts[:, 2] >= lo[2]) & (pts[:, 2] <= hi[2]) & (pts[:, 1] + band[0] <= hi[1]) & (pts[:, 1] + band[1] >= lo[1])]
        worst = None
        for a, b, c in tri if len(near) else ():
            det = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(det) < 1e-9:
                continue                                       # a vertical face covers nothing in plan view
            q = near[(near[:, 0] >= min(a[0], b[0], c[0])) & (near[:, 0] <= max(a[0], b[0], c[0])) & (near[:, 2] >= min(a[2], b[2], c[2])) & (near[:, 2] <= max(a[2], b[2], c[2]))]
            if not len(q):
                continue
            u = ((b[2] - c[2]) * (q[:, 0] - c[0]) + (c[0] - b[0]) * (q[:, 2] - c[2])) / det
            v = ((c[2] - a[2]) * (q[:, 0] - c[0]) + (a[0] - c[0]) * (q[:, 2] - c[2])) / det
            above = u * a[1] + v * b[1] + (1 - u - v) * c[1] - q[:, 1]
            hit = (u >= 0) & (v >= 0) & (u + v <= 1) & (above > band[0]) & (above < band[1])
            if hit.any():
                k = int(np.argmax(np.where(hit, above, -1e9)))
                if worst is None or above[k] > worst[1]:
                    worst = (int(q[k][3]), float(above[k]))
        if worst:
            out.append((item['id'], Path(item['asset']).stem, worst[0], round(worst[1], 2)))
    return out


def pit_intruders(track, own=('ff-pit-', 'tf-pit-', 'pit-'), margin=.5, band=(-.3, 4.5)):
    """[(landmark id, asset, vertices inside)] landmarks that are not part of the pit's own dressing (`own`: name prefixes) and have a vertex inside the pit lane footprint (the lane plus the apron in front of
    the bays, widened by `margin` m) between `band` metres above the lane's surface: a ground plate, a peak or a wall that stands over the lane (the kart drives through a mountain). The centre of a big prop
    can stand 40 m from the lane while its body reaches over it, which the placer's clearance check (centre only) does not see. The mouth and tail seals of the lane are barrier pieces of the pit's own
    dressing and are excluded by their asset, the shortcut seals likewise (`own` carries the barrier of the track when it uses one)."""
    import numpy as np
    from track_geometry import pit_clearance, pit_segments
    if not track.get('pitlane'):
        return []
    segs = pit_segments(track)
    reach = max(max(sg['left'], sg['right']) for sg in segs) + margin + 2.0
    x0 = min(min(sg['p']['x'], sg['q']['x']) for sg in segs) - reach
    x1 = max(max(sg['p']['x'], sg['q']['x']) for sg in segs) + reach
    z0 = min(min(sg['p']['z'], sg['q']['z']) for sg in segs) - reach
    z1 = max(max(sg['p']['z'], sg['q']['z']) for sg in segs) + reach
    out = []
    for item in track['landmarks']:
        name = Path(item.get('asset', '')).stem
        if not name or name.startswith(tuple(own)):
            continue
        try:
            v = ghost_colliders.vertices(item['asset'])
        except (OSError, KeyError, ValueError):
            continue
        sc = item.get('scale') or [1, 1, 1]
        if not isinstance(sc, list):
            sc = [sc] * 3
        p, yaw = item['position'], item['yaw']
        s_, c_ = math.sin(yaw), math.cos(yaw)
        lx, ly, lz = v[:, 0] * sc[0], v[:, 1] * sc[1], v[:, 2] * sc[2]
        wx, wy, wz = p['x'] + c_ * lx + s_ * lz, p.get('y', 0) + ly, p['z'] - s_ * lx + c_ * lz
        if wx.max() < x0 or wx.min() > x1 or wz.max() < z0 or wz.min() > z1:
            continue
        keep = np.where((wy > band[0]) & (wy < band[1]) & (wx > x0) & (wx < x1) & (wz > z0) & (wz < z1))[0]
        if len(keep) == 0:
            continue
        keep = keep[::max(1, len(keep) // 600)]
        inside = sum(1 for i in keep if pit_clearance(track, float(wx[i]), float(wz[i])) <= margin)
        if inside:
            out.append((item['id'], name, inside))
    return out


def main():
    track = load(sys.argv[1] if len(sys.argv) > 1 else 'cathedral_of_ash')
    gaps = wall_gaps(track)
    holes, samples = road_holes(track)
    ghosts = ghost_solids(track)
    intruders = route_intruders(track)
    pit_in = pit_intruders(track)
    print(f"{track['id']}: {len(gaps)} barrier gaps over .6 m (max {max([g[0] for g in gaps], default=0)} m), {len(holes)} nodes with holes in the raised road ({samples} samples), {len(ghosts)} ghost solids, {len(intruders)} meshes in a shortcut, {len(pit_in)} meshes over the pit lane (information)")
    for g in gaps[:10]:
        print('  gap', g)
    for h in holes[:10]:
        print('  hole', h)
    for g in ghosts[:20]:
        print('  ghost', g)
    for g in intruders[:20]:
        print('  in a route', g)
    for g in pit_in[:20]:
        print('  over the pit lane', g)
    return 1 if gaps or holes or ghosts else 0          # the route-volume list is information for the other tracks (their gates and trusses stand astride their routes on purpose); Frostfire Run pins it at 0 in tests/test_collision_audit.py


if __name__ == '__main__':
    sys.exit(main())
