"""Where the cosmetic steel piers under elevated decks may stand (drawn by tools/blender/circuit_w1.piers).

The piers have no collision. Sprint 6 I01-T16: after the Iron Chorus spiral was tightened, one landed in the middle of the Amp Canyon exit under the
overpass and the karts drove straight through it. A pier is now left out wherever a road (the lap or a route, with its shoulder) passes under the deck.
Kept apart from track_geometry.py on purpose: that file is hashed into every track's build manifest, this rule only removes piers that stand over a road.
"""
import math
from track_geometry import deck_geometry

PIER_CLEAR = 1.5         # metres a pier keeps from the outer edge (shoulder) of any road below it


def under_road(track, x, z, top):
    """True when a road runs more than 2 m under height `top` within PIER_CLEAR of its shoulder's outer edge at (x, z): an overpass."""
    shoulder = track['shoulder']
    roads = [(track['points'], True, track['width'])] + [(r['points'], False, r.get('width', track['width'])) for r in track.get('shortcuts', [])]
    for pts, loop, width in roads:
        for i in range(len(pts) if loop else len(pts) - 1):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            run = dx * dx + dz * dz
            u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / run)) if run else 0.0
            if a.get('y', 0) + u * (b.get('y', 0) - a.get('y', 0)) < top - 2.0 and \
                    math.hypot(a['x'] + u * dx - x, a['z'] + u * dz - z) < a.get('width', width) / 2 + a.get('shoulder', shoulder) + PIER_CLEAR:
                return True
    return False


def pier_spots(track):
    """Every candidate pier: (deck index, side, x, z, top, yaw), at both edges of every second elevated deck piece, as circuit_w1.piers walks them."""
    out = []
    for k, (x, y, z, w, h, d, yaw, pitch) in enumerate(deck_geometry(track)):
        if k % 2 or y < 1.6:
            continue
        for sign in (-1, 1):
            out.append((k, sign, x + math.cos(yaw) * sign * (w / 2 - .9), z - math.sin(yaw) * sign * (w / 2 - .9), y - h / 2, yaw))
    return out


def deck_piers(track):
    """(x, z, top, yaw) of the piers that are built: every candidate that does not stand over a road."""
    return [(x, z, top, yaw) for _, _, x, z, top, yaw in pier_spots(track) if not under_road(track, x, z, top)]
