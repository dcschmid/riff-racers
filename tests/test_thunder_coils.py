"""Sprint 6 T04-T09: the Thunder Coils, hazard H1 of Thunderforge. Timing, hits and the way round them are proved on the real Lua (tests/thunderforge_coils.lua, tests/hazard_contract.lua); this file pins what a driver
sees: the arcs cover the field that hits, the core loads inside the coil, the boom hangs over every camera, the coil stands behind a closed barrier and no puddle lies in a field."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'tools/asset_import')]

from test_thunder_drop import triangles                         # noqa: E402

BASE = ROOT / 'game/worlds/metal/machine_reign'
TRACK = json.loads((BASE / 'track.json').read_text())
LIFE = {e['id']: e for e in json.loads((BASE / 'life.json').read_text())}
PTS = TRACK['points']
COILS = [h for h in TRACK['timed_hazards'] if h['id'].startswith('arc')]
KIT = 'assets/processed/metal/'
CAMERA = 5.5                                                   # height of the chase camera over the road


def points(asset):
    return [p for t in triangles(KIT + asset + '.glb') for p in t]


def span(asset):
    v = points(asset)
    return [(min(p[a] for p in v), max(p[a] for p in v)) for a in range(3)]


def frame(node, x, z):
    """(metres along the road from the node, metres to the driver's left)."""
    p, q = PTS[node - 1], PTS[node % len(PTS)]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    dx, dz = x - p['x'], z - p['z']
    return dx * math.sin(yaw) + dz * math.cos(yaw), dx * math.cos(yaw) - dz * math.sin(yaw)


def edge(node):
    p = PTS[node - 1]
    return p.get('width', TRACK['width']) / 2 + p.get('shoulder', TRACK['shoulder'])


class ThunderCoils(unittest.TestCase):
    def test_the_arcs_cover_the_field_that_hits(self):
        (x0, x1), (y0, y1), (z0, z1) = span('tf-arc-bolt')
        self.assertAlmostEqual(y1 - y0, 1.0, delta=.02, msg='one metre tall: the scale of the life entry is its height')
        for h in COILS:
            e = LIFE[h['id'] + '_bolt']
            along, left = frame(h['node'], e['position'][0], e['position'][2])
            self.assertAlmostEqual(along, 0, delta=.05)
            self.assertAlmostEqual(h['side'] * left, edge(h['node']) - .25 - h['reach'] / 2, delta=.05, msg='the arcs stand over the middle of the field')
            for have, want in ((z1 - z0, h['length']), (x1 - x0, h['reach'])):       # the module looks along the road: z runs along it, x across
                self.assertGreaterEqual(have, want - .5, 'no part of the field hits without an arc')
                self.assertLessEqual(have, want + .3, 'no arc where nothing hits')
            # it lies on the road, uphill and downhill: the slope of the model against the heights of the nodes around it
            n = h['node']
            q, r = PTS[n - 2], PTS[n % len(PTS)]
            grade = (r.get('y', 0) - q.get('y', 0)) / (math.dist((q['x'], q['z']), (PTS[n - 1]['x'], PTS[n - 1]['z'])) + math.dist((PTS[n - 1]['x'], PTS[n - 1]['z']), (r['x'], r['z'])))
            self.assertAlmostEqual(-math.tan(e.get('pitch', 0)), grade, delta=.012)
            self.assertTrue(e['environment_animation']['hide'], 'nothing lies on the road while the coil rests')
        # not only the outline: arcs come down in every quarter of the field
        low = [(p[0], p[2]) for p in points('tf-arc-bolt') if p[1] < .02]
        for sx in (-1, 1):
            for sz in (-1, 1):
                self.assertTrue(any(sx * x > 2.4 and sz * z > 1.5 for x, z in low), (sx, sz))

    def test_the_core_loads_inside_the_coil(self):
        coil, core = span('tf-arc-coil'), span('tf-arc-charge')
        self.assertAlmostEqual(core[1][1] - core[1][0], 1.0, delta=.001)
        self.assertGreater(core[0][1], .5, 'more than a metre wide: ten pixels at 720p from 60 m')
        for h in COILS:
            e = LIFE[h['id'] + '_charge']
            stand = min((m for m in TRACK['landmarks'] if m['asset'].endswith('tf-arc-coil.glb')), key=lambda m: math.hypot(m['position']['x'] - e['position'][0], m['position']['z'] - e['position'][2]))
            self.assertLess(math.hypot(stand['position']['x'] - e['position'][0], stand['position']['z'] - e['position'][2]), .01)
            foot = e['position'][1] - stand['position']['y']
            motion = e['environment_animation']
            self.assertEqual((motion['hazard'], motion['fill'], motion['up']), (h['id'], 4, True))
            self.assertLess(foot + motion['travel'], 7.4, 'the full core ends under the head of the coil')
            self.assertGreater(motion['travel'], 5)
        self.assertGreater(coil[1][1], 11, 'a big coil: it is seen over the karts')

    def test_nothing_hangs_low_over_the_road(self):
        for h in COILS:
            m = min((m for m in TRACK['landmarks'] if m['asset'].endswith('tf-arc-coil.glb')), key=lambda m: math.hypot(m['position']['x'] - PTS[h['node'] - 1]['x'], m['position']['z'] - PTS[h['node'] - 1]['z']))
            s, c = math.sin(m['yaw']), math.cos(m['yaw'])
            for x, y, z in points('tf-arc-coil'):
                _, left = frame(h['node'], m['position']['x'] + c * x + s * z, m['position']['z'] - s * x + c * z)
                if h['side'] * left < edge(h['node']) + .25:
                    self.assertTrue(y > CAMERA + 2 or y < 0, f'{h["id"]}: {y:.2f} m over the road, {h["side"] * left:.1f} m from the middle')

    def test_the_barrier_is_closed_beside_a_coil(self):
        from track_geometry import geometry
        pieces = [m for m in TRACK['landmarks'] if m['id'].startswith('coil_barrier')]
        walls = geometry(TRACK)[1]
        for h in COILS:
            p, q = PTS[h['node'] - 1], PTS[h['node'] % len(PTS)]
            yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
            mx, mz = p['x'] + math.cos(yaw) * h['side'] * edge(h['node']), p['z'] - math.sin(yaw) * h['side'] * edge(h['node'])
            left_out = 0
            for x, y, z, w, tall, length, turn, pitch in walls:              # the rule of tools/blender/metal_props.modular_barriers
                n = max(1, math.ceil(length / 6.75))
                for j in range(n):
                    along = (j + .5) * length / n - length / 2
                    px, pz = x + math.sin(turn) * along * math.cos(pitch), z + math.cos(turn) * along * math.cos(pitch)
                    if math.hypot(px - mx, pz - mz) < 3.4:
                        left_out += 1
                        near = min(pieces, key=lambda m: math.hypot(m['position']['x'] - px, m['position']['z'] - pz))
                        self.assertLess(math.hypot(near['position']['x'] - px, near['position']['z'] - pz), .02, h['id'])
                        self.assertAlmostEqual(near['scale'][2] * 4.5, length / n, delta=.01)
                        self.assertAlmostEqual(near.get('pitch', 0), pitch, delta=.001)
                        self.assertFalse(near.get('collision_boxes'), 'the wall itself is in the collision already')
            self.assertGreater(left_out, 0, 'the shared builder closes the gap itself now: drop close_barrier()')

    def test_no_puddle_lies_in_a_field(self):
        puddles = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())['puddles']['machine_reign']
        for h in COILS:
            for p in puddles:
                self.assertGreater(abs(p['node'] - h['node']), 4, h['id'])

    def test_the_three_modules_are_registered(self):
        shown = json.loads((ROOT / 'assets/presentation.json').read_text())
        for name in ('tf-arc-charge', 'tf-arc-bolt', 'tf-beacon'):
            self.assertIn(name, shown)
        registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())
        entry = next(a for a in registry['local_assets'] if a['id'] == 'thunderforge-thunder-coils-t04-t09')
        for name in ('tf-arc-coil', 'tf-arc-charge', 'tf-arc-bolt'):
            self.assertIn(name, entry['output'])
        self.assertIn('tf-arc-charge', (ROOT / 'assets/blender/metal/README.md').read_text())


if __name__ == '__main__':
    unittest.main()
