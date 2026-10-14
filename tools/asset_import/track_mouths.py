"""Opening sealing: wall pieces that close the gap beside a shortcut entrance or the mouth and tail of a pit lane.

An opening removes whole barrier segments (node granularity, ~5 m), so a free pocket remains between the end of
the main barrier and the corridor's own side wall (or the pit wall), wide enough for a kart to slip out onto the terrain. The layout spec places the part of every removed barrier segment that lies outside the corridor's
interior (the pit lane footprint) back as ordinary barrier landmarks with a collision box (`seal_mouths` in the Iron Chorus dressing), so the opening is
exactly as wide as the corridor or the lane. Landmarks already reach both the Bullet scene and the visual chunks, so the shared geometry
generator and Blender builder (hashed into every track's build manifest) stay untouched.

Pieces use the tuple format of track_geometry: (x, y, z, width, height, length, yaw, pitch).
"""
import math

STEP = .25                # sampling step along the barrier line (m)
PIT_KEEP = .15            # a barrier point this close to the pit lane footprint (lane plus apron) stays open: it is where the lane enters the road
OVERLAP = .75             # a seal piece ends this far beyond the corridor's half width: clear of the deck (test_validation) yet touching the corridor wall (outer face at half width + .6)


def _point_to_route(route, x, z):
    best = math.inf
    for a, b in zip(route['points'], route['points'][1:]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u))
    return best


def _seal(pts, track, gap, closed_at):
    """Seal pieces for one opening {side, from, to}: the stretches of its removed barrier segments where closed_at(x, z) holds (the sample is outside the opening's interior)."""
    count, pieces, sign = len(pts), [], gap['side']
    for node in range(gap['from'], gap['to'] + 1):
        p, q = pts[(node - 1) % count], pts[node % count]
        dx, dz = q['x'] - p['x'], q['z'] - p['z']
        length = math.hypot(dx, dz)
        if length < 1e-6:
            continue
        yaw = math.atan2(dx, dz)
        off = sign * (p.get('width', track['width']) / 2 + p.get('shoulder', track['shoulder']))
        n = max(1, int(length / STEP))
        run = None
        for k in range(n + 1):
            t = k / n
            x = p['x'] + dx * t + math.cos(yaw) * off
            z = p['z'] + dz * t - math.sin(yaw) * off
            closed = k < n and closed_at(x + dx / n / 2, z + dz / n / 2)
            if closed and run is None:
                run = k
            if not closed and run is not None:
                pieces.append(_piece(p, dx, dz, yaw, off, length, run / n, k / n))
                run = None
    return pieces


def mouth_walls(track, pit=False, kinds=('corridor',)):
    """Seal pieces of the shortcut openings (the routes of the given `kinds`: a bridge deck is as narrow as a corridor and leaves the same pocket), and of the pit lane openings when `pit` (a track opts
    in: Razorline Riot's frozen data must not change)."""
    pts = track['points']
    pieces = []
    for route in track.get('shortcuts', []):
        if route.get('kind') not in kinds:
            continue
        keep_clear = route['width'] / 2 + OVERLAP
        for gap in route.get('openings', []):
            pieces += _seal(pts, track, gap, lambda x, z: _point_to_route(route, x, z) > keep_clear)
    if pit and track.get('pitlane'):
        from track_geometry import pit_clearance
        for gap in track['pitlane'].get('openings', []):
            pieces += _seal(pts, track, gap, lambda x, z: pit_clearance(track, x, z) > PIT_KEEP)
    return pieces


def _piece(p, dx, dz, yaw, off, length, t0, t1):
    tm = (t0 + t1) / 2
    cx = p['x'] + dx * tm + math.cos(yaw) * off
    cz = p['z'] + dz * tm - math.sin(yaw) * off
    return (cx, .65, cz, .5, 1.5, (t1 - t0) * length + .3, yaw, 0)


def _ends(piece):
    x, _y, z, _w, _h, length, yaw, _pitch = piece
    return [(x - math.sin(yaw) * length / 2, z - math.cos(yaw) * length / 2), (x + math.sin(yaw) * length / 2, z + math.cos(yaw) * length / 2)]


def _box_distance(point, piece):
    """Plan distance from a point to the footprint of a wall piece (0 inside it)."""
    x, _y, z, w, _h, length, yaw, _pitch = piece
    dx, dz = point[0] - x, point[1] - z
    lx = dx * math.cos(yaw) - dz * math.sin(yaw)
    lz = dx * math.sin(yaw) + dz * math.cos(yaw)
    return math.hypot(max(abs(lx) - w / 2, 0.0), max(abs(lz) - length / 2, 0.0))


def mouth_connectors(track, pieces, reach=4.0, touch=.6):
    """Short pieces that close the seam between a seal piece and the barrier beside it. The barrier ends at the node where an opening starts and the seal begins on the segment after it; on the
    outside of a bend the two do not meet (each follows the normal of its own segment: 2.4 m apart at a 14 degree bend, 3 m at the tight S of the Maintenance Tunnel), and a kart that slid along
    the barrier drove through the seam. An end of a seal piece that touches nothing within `touch` metres (another seal, the barrier, a corridor wall, a pit wall) gets a piece to the nearest end of the
    main barrier or of a pit wall within `reach` metres."""
    from track_geometry import geometry, pit_walls, route_walls
    barrier = geometry(track)[1] + pit_walls(track)
    walls = barrier + route_walls(track)
    out = []
    for k, piece in enumerate(pieces):
        others = walls + pieces[:k] + pieces[k + 1:]
        for end in _ends(piece):
            if min(_box_distance(end, o) for o in others) <= touch:
                continue
            candidates = [(math.hypot(e[0] - end[0], e[1] - end[1]), e) for b in barrier for e in _ends(b)]
            gap, partner = min(candidates)
            if gap > reach:
                continue
            yaw = math.atan2(partner[0] - end[0], partner[1] - end[1])
            out.append(((end[0] + partner[0]) / 2, .65, (end[1] + partner[1]) / 2, .5, 1.5, gap + .3, yaw, 0))
    return out
