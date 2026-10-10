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


def mouth_walls(track, pit=False):
    """Seal pieces of the shortcut openings, and of the pit lane openings when `pit` (a track opts in: Razorline Riot's frozen data must not change)."""
    pts = track['points']
    pieces = []
    for route in track.get('shortcuts', []):
        if route.get('kind') != 'corridor':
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
