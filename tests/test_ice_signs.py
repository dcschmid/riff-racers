"""Every ice zone is announced by a warning sign on both sides of the road (docs/visibility.md): the ice itself is hard to tell from the asphalt."""
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEAR, FAR = 25.0, 70.0          # metres of road between a sign and the first ice


def stations(track, x, y, z):
    """(metres along the lap, side) of a point: its foot on the closest stretch of road at about its height."""
    points, run, best = track['points'], 0.0, None
    for a, b in zip(points, points[1:] + points[:1]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        length = math.hypot(dx, dz)
        u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (length * length)))
        gap = math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u)
        if abs(a.get('y', 0) - y) < 5 and (best is None or gap < best[0]):
            best = (gap, run + length * u, 1 if dx * (z - a['z']) - dz * (x - a['x']) > 0 else -1)
        run += length
    assert best, 'no road near the height of (%.1f, %.1f, %.1f)' % (x, y, z)
    return best[1], best[2], run


def before_route_ice(track, route):
    """Metres along the shortcut from each ice sign beside it to its ice floor. The road is still beside the left edge there, so one sign on the closed side has to do."""
    points, out = route['points'], []
    for l in track['landmarks']:
        if not l['asset'].endswith('-sign-ice.glb'):
            continue
        x, z, run, best = l['position']['x'], l['position']['z'], 0.0, None
        for i, (a, b) in enumerate(zip(points, points[1:])):
            if i + 1 == route['ice']['from']:
                start = run
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            length = math.hypot(dx, dz)
            u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (length * length)))
            gap = math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u)
            if best is None or gap < best[0]:
                best = (gap, run + length * u)
            run += length
        if best[0] < route['width'] / 2 + 5.0:
            out.append(start - best[1])
    return out


def unannounced(track):
    """Ids of the ice zones that lack a sign on one of the two sides."""
    signs = [stations(track, *(l['position'][k] for k in 'xyz')) for l in track['landmarks'] if l['asset'].endswith('-sign-ice.glb')]
    points, missing = track['points'], []
    for zone in track.get('grip_zones', []):
        if zone['kind'] != 'frost':
            continue
        entry = points[zone['from'] - 1]
        s, _, lap = stations(track, entry['x'], entry.get('y', 0), entry['z'])
        if {side for at, side, _ in signs if NEAR <= (s - at) % lap <= FAR} != {-1, 1}:
            missing.append(zone['id'])
    return missing


class IceSigns(unittest.TestCase):
    tracks = {p.parent.name: json.loads(p.read_text()) for p in ROOT.glob('game/worlds/**/track.json')}

    def test_every_ice_zone_is_announced_on_both_sides(self):
        for name, track in self.tracks.items():
            with self.subTest(name):
                self.assertEqual(unannounced(track), [])

    def test_a_missing_sign_is_noticed(self):
        track = self.tracks['frostfire_run']
        ice = [l for l in track['landmarks'] if l['asset'].endswith('-sign-ice.glb')]
        routes = [r for r in track['shortcuts'] if r.get('ice')]
        self.assertEqual(len(ice), 2 * len(track['grip_zones']) + len(routes))
        first = track['grip_zones'][0]
        entry = track['points'][first['from'] - 1]
        near = min(ice, key=lambda l: math.hypot(l['position']['x'] - entry['x'], l['position']['z'] - entry['z']))
        less = dict(track, landmarks=[l for l in track['landmarks'] if l is not near])
        self.assertEqual(unannounced(less), [first['id']])

    def test_the_ice_of_a_shortcut_is_announced(self):
        for name, track in self.tracks.items():
            for route in track['shortcuts']:
                if route.get('ice'):
                    with self.subTest(name, route=route['id']):
                        self.assertTrue([d for d in before_route_ice(track, route) if 20.0 <= d <= FAR], before_route_ice(track, route))


if __name__ == '__main__':
    unittest.main()
