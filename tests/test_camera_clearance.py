"""The chase camera never runs through a sign (Sprint 6 F03).

Two name boards of Iron Chorus hung 3.0 to 6.8 m over their routes. The karts had room below them, the camera of
game/core/camera/chase.lua follows 4.9 m above the kart: the board filled the picture, hid the kart and was then flown through.
For every prop near the middle of a road or a route this looks through the camera at the places in front of it and measures how
much of the picture that ONE prop covers nearer than the kart (front faces, 16 x 7 rays). Arches, tunnels and gantries frame
the picture and stay below the limit; a board across the view does not.
"""
import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/asset_import'), str(ROOT / 'tools/validation')]
import track_paths  # noqa: E402
from glb import GLB  # noqa: E402

TRACKS = ('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run')
DISTANCE, SPEED_DISTANCE, HEIGHT = 7.1, .065, 4.9     # chase.lua: distance, speed_distance, 1.1 + height
LIMIT = .75                                           # share of the picture one prop may cover
FOV, ASPECT = math.radians(62), 16 / 9


def soup(path):
    """The triangles of a model, (n, 3, 3)."""
    glb, out = GLB(path), []
    for mesh in glb.doc['meshes']:
        for part in mesh['primitives']:
            points = np.array(list(glb.values(part['attributes']['POSITION'])), float).reshape(-1, 3)
            index = np.array(list(glb.values(part['indices'], False)), int).ravel()
            out.append(points[index].reshape(-1, 3, 3))
    return np.concatenate(out)


def way(points, closed):
    """Places every two metres: x, y, z, heading as (dx, dz), speed."""
    out = []
    for a, b in zip(points, points[1:] + points[:1] if closed else points[1:]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        length = math.hypot(dx, dz)
        if length < .01:
            continue
        for k in range(max(1, round(length / 2))):
            t = k / max(1, round(length / 2))
            ya, yb = a.get('y') or 0, b.get('y') or 0
            out.append((a['x'] + dx * t, ya + (yb - ya) * t, a['z'] + dz * t, dx / length, dz / length, min(a.get('speed') or 22, 25)))
    return np.array(out)


def cover(tri, place):
    """The share of the picture that the triangles cover nearer than the kart, seen from the camera behind the kart at `place`."""
    x, y, z, dx, dz, speed = place
    back = DISTANCE + SPEED_DISTANCE * speed
    ahead = 4 + .1 * speed
    eye = np.array([x - dx * back, y + HEIGHT, z - dz * back])
    f = np.array([x + dx * ahead, y + 1.1, z + dz * ahead]) - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    h, v = np.meshgrid((np.arange(16) + .5) / 8 - 1, (np.arange(7) + .5) / 3.5 - 1)
    rays = f + r * (h.ravel() * math.tan(FOV / 2) * ASPECT)[:, None] + u * (v.ravel() * math.tan(FOV / 2))[:, None]
    e1, e2, s = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], eye - tri[:, 0]
    n = np.cross(rays[:, None], e2[None])
    det = (e1 * n).sum(2)
    safe = np.where(det > 1e-9, det, 1)
    a = (s * n).sum(2) / safe
    w = np.cross(s, e1)
    b = np.einsum('tk,rk->rt', w, rays) / safe
    t = (e2 * w).sum(1) / safe
    return ((det > 1e-9) & (a >= 0) & (b >= 0) & (a + b <= 1) & (t > .1) & (t < back - 1.2)).any(1).mean()


def worst(track):
    """(share, prop id, line) of every prop that stands within 4 m of the middle of a line, largest share first."""
    paths = track_paths.for_id(track)
    data = json.loads((ROOT / paths.track_json).read_text())
    models, out = {}, []
    lines = [('main', way(data['points'], True))] + [(s['id'], way(s['points'], False)) for s in data['shortcuts']]
    for prop in data['landmarks']:
        p = prop['position']
        for name, places in lines:
            distance = np.hypot(places[:, 0] - p['x'], places[:, 2] - p['z'])
            if distance.min() > 4:
                continue
            if prop['asset'] not in models:
                models[prop['asset']] = soup(ROOT / prop['asset'])
            scale = prop.get('scale', 1)
            local = models[prop['asset']] * (np.array(scale, float) if isinstance(scale, list) else float(scale))
            c, s = math.cos(prop['yaw']), math.sin(prop['yaw'])
            tri = np.stack([local[..., 0] * c + local[..., 2] * s + p['x'], local[..., 1] + (p.get('y') or 0),
                            local[..., 2] * c - local[..., 0] * s + p['z']], -1)
            if tri[..., 1].max() < places[distance.argmin(), 1] + 2:       # paint, plates and grates on the road
                continue
            out.append((max(cover(tri, q) for q in places[distance < 14]), prop['id'], name))
    return sorted(out, reverse=True)


class CameraClearance(unittest.TestCase):
    def test_no_prop_fills_the_picture_of_the_chase_camera(self):
        for track in TRACKS:
            with self.subTest(track=track):
                found = worst(track)
                self.assertGreater(len(found), 0, 'no prop was looked at')
                self.assertEqual([], [f'{i} covers {100 * share:.0f} % of the picture on {line}' for share, i, line in found if share > LIMIT])

    def test_the_boards_across_the_routes_were_looked_at(self):
        ids = {i for _, i, _ in worst('iron_chorus')}
        self.assertTrue({'foundry_gate_1', 'step_board_1'} <= ids, sorted(ids))


if __name__ == '__main__':
    unittest.main()
