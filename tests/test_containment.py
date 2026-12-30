"""Iron Chorus containment: no kart can drive out of the track bounds.

Plan-view flood fill from the start line. Wall colliders (the same boxes the Bullet scene gets: main barriers, corridor
walls, corridor-mouth seals, pit lane walls, landmark boxes) are solid and inflated by the kart radius; the road, its shoulders, the
shortcut corridors and the pit lane with its apron are the allowed band. Any reachable point outside the band is a leak. The runtime watchdog
(game/core/track/offtrack.lua) is the fail-safe; this test keeps the geometry itself closed.
"""
import json, math, sys, unittest
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
from track_geometry import geometry, route_walls, landmark_geometry, pit_walls, deck_gap_walls   # noqa: E402
from track_mouths import mouth_walls                                   # noqa: E402

RES = .5
KART_RADIUS = .85         # game/core/kart/tuning.lua
MARGIN = 1.5              # band beyond the barrier line / corridor wall that still counts as "on the track"


def solid_cells(boxes, x0, z0, nx, nz):
    solid = bytearray(nx * nz)
    for bx, bz, w, length, yaw in boxes:
        hw, hl = w / 2 + KART_RADIUS, length / 2 + KART_RADIUS
        reach = math.hypot(hw, hl)
        c, s = math.cos(yaw), math.sin(yaw)
        for i in range(max(0, int((bx - reach - x0) / RES)), min(nx - 1, int((bx + reach - x0) / RES)) + 1):
            gx = x0 + (i + .5) * RES - bx
            for j in range(max(0, int((bz - reach - z0) / RES)), min(nz - 1, int((bz + reach - z0) / RES)) + 1):
                gz = z0 + (j + .5) * RES - bz
                if abs(gx * c - gz * s) <= hw and abs(gx * s + gz * c) <= hl:
                    solid[i * nz + j] = 1
    return solid


class Band:
    """Distance-to-polyline tests for the allowed band, with a coarse bucket grid so each query checks a few segments."""

    def __init__(self, segments, cell=24.0):
        self.cell, self.buckets = cell, {}
        for seg in segments:
            (ax, az), (bx, bz), half = seg
            for x in range(int((min(ax, bx) - half) // cell), int((max(ax, bx) + half) // cell) + 1):
                for z in range(int((min(az, bz) - half) // cell), int((max(az, bz) + half) // cell) + 1):
                    self.buckets.setdefault((x, z), []).append(seg)

    def contains(self, x, z):
        for (ax, az), (bx, bz), half in self.buckets.get((int(x // self.cell), int(z // self.cell)), ()):
            dx, dz = bx - ax, bz - az
            u = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))) if dx or dz else 0
            if (x - ax - dx * u) ** 2 + (z - az - dz * u) ** 2 <= half * half:
                return True
        return False


def leaks(track, sealed=True, pit=True):
    road, walls, _ramps = geometry(track)
    boxes = [(w[0], w[2], w[3], w[5], w[6]) for w in walls + route_walls(track) + deck_gap_walls(track) + (pit_walls(track) if pit else [])]
    boxes += [(x, z, w, d, yaw) for _id, x, y, z, w, h, d, yaw, _pitch in landmark_geometry(track)
              if y - h / 2 < 3.0 and (sealed or 'mouth_wall' not in _id)]
    pts = track['points']
    xs, zs = [p['x'] for p in pts], [p['z'] for p in pts]
    x0, z0 = min(xs) - 40, min(zs) - 40
    nx, nz = int((max(xs) + 40 - x0) / RES), int((max(zs) + 40 - z0) / RES)
    solid = solid_cells(boxes, x0, z0, nx, nz)
    segments = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        half = p.get('width', track['width']) / 2 + track.get('shoulder', 4) + MARGIN
        segments.append(((p['x'], p['z']), (q['x'], q['z']), half))
    for route in track.get('shortcuts', []):
        for a, b in zip(route['points'], route['points'][1:]):
            segments.append(((a['x'], a['z']), (b['x'], b['z']), route['width'] / 2 + MARGIN))
    for a, b in zip(track.get('pitlane', {}).get('points', []), track.get('pitlane', {}).get('points', [])[1:]):     # the pit lane and the apron in front of its bays
        segments.append(((a['x'], a['z']), (b['x'], b['z']), max(a['left'], a['right']) + MARGIN))
    band = Band(segments)
    start = (int((pts[0]['x'] - x0) / RES), int((pts[0]['z'] - z0) / RES))
    seen, queue, found = {start}, deque([start]), []
    while queue and len(found) < 20:
        i, j = queue.popleft()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if not (0 <= a < nx and 0 <= b < nz) or (a, b) in seen or solid[a * nz + b]:
                continue
            seen.add((a, b))
            x, z = x0 + (a + .5) * RES, z0 + (b + .5) * RES
            if band.contains(x, z):
                queue.append((a, b))
            else:
                found.append((round(x, 1), round(z, 1)))
    return found, len(seen)


class IronChorusContainment(unittest.TestCase):
    def test_no_exit_from_the_track(self):
        track = json.loads((ROOT / 'game/worlds/metal/track.json').read_text())
        found, reached = leaks(track)
        self.assertGreater(reached, 50000, 'the flood fill should cover the whole road network')
        self.assertEqual(found, [], f'a kart can leave the track near {found[:5]} (check corridor openings and wall coverage)')

    def test_pit_lane_is_closed(self):
        track = json.loads((ROOT / 'game/worlds/metal/track.json').read_text())
        self.assertTrue(track.get('pitlane'), 'Iron Chorus has a pit lane')
        found, reached = leaks(track)
        self.assertEqual(found, [], f'a kart can leave the pit lane or its mouth near {found[:5]}')
        # the pit walls are what closes it: without them the mouth and the tail leak into the infield
        found, _ = leaks(track, pit=False)
        self.assertTrue(found, 'without the pit walls the lane leaks (the test would not notice a regression otherwise)')

    def test_corridor_openings_are_sealed_on_the_outside(self):
        track = json.loads((ROOT / 'game/worlds/metal/track.json').read_text())
        sealed = [i for i in track['landmarks'] if i['id'].startswith('mouth_wall')]
        self.assertGreaterEqual(len(sealed), 4, 'every corridor opening gets its outside walls back')
        self.assertTrue(all(i.get('collision_boxes') for i in sealed), 'the seals are solid')
        # the dressing seals the corridor openings and the Backstage Bridge's (Sprint 6 I01-T06: a bridge mouth leaves the same pocket)
        self.assertEqual(len(sealed), len(mouth_walls(track, pit=True, kinds=('corridor', 'bridge'))), 'one landmark per sealed piece')
        found, _ = leaks(track, sealed=False)
        self.assertTrue(found, 'without the mouth walls the openings leak (the test would not notice a regression otherwise)')


if __name__ == '__main__':
    unittest.main()
