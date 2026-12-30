"""Sprint 6 T04-T08: the Anvil Hop, jump J2 of Thunderforge = the twin ramps `hammer_normal` / `hammer_risk` at node 188. The flights, the landings and the way round are driven in the engine
(tools/validation, tests/thunderforge_circuit.lua); this file pins what the package decided: the ramps are the old ones, the push of the perfect landing ends before the hairpin, the service platform hangs
where every flying kart is over it and every slow one drops in front of it, and the free strip, the shortcut mouth and the cameras stay clear."""
import json
import math
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))

from test_thunder_drop import triangles                         # noqa: E402

TRACK = json.loads((ROOT / 'game/worlds/metal/machine_reign/track.json').read_text())
RAMPS = {r['id']: r for r in TRACK['ramps']}
ZONES = {z['ramp']: z for z in TRACK['landing_zones']}
PTS = TRACK['points']
RISK, SAFE = RAMPS['hammer_risk'], RAMPS['hammer_normal']
Q, NEXT = PTS[RISK['node'] - 1], PTS[RISK['node']]
YAW = math.atan2(NEXT['x'] - Q['x'], NEXT['z'] - Q['z'])
GRAVITY, RIDE = 9.81 * 1.65, .28                               # kart/tuning.lua
LIP_S, LIP_Y, SLOWEST = 5.0, 4.5, 6.0                         # the first tick in the air in the engine: metres behind the node, height of the middle of the kart; a kart that only rolls (no throttle in the air)


def frame(x, z):
    """(metres behind the ramp node, metres to the driver's left)."""
    dx, dz = x - Q['x'], z - Q['z']
    return dx * math.sin(YAW) + dz * math.cos(YAW), dx * math.cos(YAW) - dz * math.sin(YAW)


def landmark(ident):
    return next(m for m in TRACK['landmarks'] if m['id'] == ident)


def placed(item):
    """Corner points of a landmark, triangle by triangle, as (metres behind the node, height over the road, metres to the left)."""
    s, c = math.sin(item['yaw']), math.cos(item['yaw'])
    p, k = item['position'], item.get('scale') or [1, 1, 1]
    for t in triangles(item['asset']):
        out = []
        for x, y, z in t:
            x, y, z = x * k[0], y * k[1], z * k[2]
            along, left = frame(p['x'] + c * x + s * z, p['z'] - s * x + c * z)
            out.append((along, p['y'] + y - Q['y'], left))
        yield out


class AnvilHop(unittest.TestCase):
    def test_the_ramps_are_the_old_ones(self):
        self.assertEqual((RISK['node'], SAFE['node']), (188, 188))
        self.assertEqual([RISK[k] for k in ('offset', 'length', 'width', 'height', 'impulse')], [6.0, 12, 5.0, 4.6, 11.6])
        self.assertEqual([SAFE[k] for k in ('offset', 'length', 'width', 'height', 'impulse')], [-5.5, 9, 9.0, 2.6, 8.2])
        free = (RISK['offset'] - RISK['width'] / 2) - (SAFE['offset'] + SAFE['width'] / 2)
        self.assertGreaterEqual(free, 4.4, 'the free strip between the ramps is the way round without a jump')

    def test_it_is_a_jump_of_its_own(self):
        route = next(r for r in TRACK['shortcuts'] if r['id'] == RAMPS['bridge_kicker']['route'])
        self.assertGreater(min(math.dist((Q['x'], Q['z']), (p['x'], p['z'])) for p in route['points']), 100, 'not at the point of J1, the Thunder Drop')
        for r in TRACK['shortcuts']:
            self.assertFalse(r['node'] <= RISK['node'] <= r['exit_node'], 'no shortcut runs beside the ramps')

    def test_the_push_ends_before_the_hairpin(self):
        """With 9 m/s for a whole second a kart reached the bend with 32 m/s; on a wet road nine of nine karts that kept their line hit the outer wall there. Half a second keeps the gain in time."""
        z = ZONES['hammer_risk']
        self.assertEqual((z['start'], z['finish'], z['quality'], z['boost_strength'], z['boost_duration']), (40.0, 64.0, 'perfect', 9, .5))
        z = ZONES['hammer_normal']
        self.assertEqual((z['start'], z['finish'], z['quality'], z['boost_strength']), (22.0, 46.0, 'clean', 0))

    def test_every_flying_kart_is_over_the_platform(self):
        """No collider: a kart that is thrown with 6 m/s or more passes over each part of it even without throttle (with throttle from 5.5 m/s, driven in the engine). Karts pass under it on the road beside the ramp."""
        platform = landmark('anvil_hop_1')
        self.assertNotIn('collision_boxes', platform)
        lane = (RISK['offset'] - RISK['width'] / 2 - 1, RISK['offset'] + RISK['width'] / 2 + 1)
        for t in placed(platform):
            if max(p[2] for p in t) < lane[0] or min(p[2] for p in t) > lane[1]:
                continue
            for s, y, _ in t:
                for nose in (-1.3, 0, 1.3):                      # the whole length of the kart
                    for speed in (SLOWEST, 8, 12, 20, 25, 30):     # 25 m/s is the most a kart reaches at the lip
                        time = max(0.0, s + nose - LIP_S) / speed
                        self.assertGreater(LIP_Y - RIDE + RISK['impulse'] * time - GRAVITY * time ** 2 / 2, y + .05, f'{speed} m/s, {s:.1f} m behind the node')
                self.assertGreater(s, RISK['length'] / 2 + 3, 'it starts well behind the lip')
                self.assertGreater(min(p[1] for p in t), 3.35, 'clear height for a kart below')

    def test_the_way_round_is_free(self):
        for t in placed(landmark('anvil_hop_1')):
            for s, y, left in t:
                self.assertGreater(left, 3.5, 'nothing hangs over the free strip')
                if y < 3.0:
                    self.assertGreater(left, Q['width'] / 2 + TRACK['shoulder'] - 1.1, 'legs and struts stay behind the edge of the shoulder below 3 m')
                if left < 13.2:
                    self.assertLess(y, 4.45 if left > 8.7 else 5.6, 'no part at the height of the chase camera (4.9 m) of a kart beside the ramp')
        mouth = next(r for r in TRACK['shortcuts'] if r['id'] == 'maintenance_cut')['points'][0]
        for ident, ramp in (('landing_mark_1', 'hammer_risk'), ('landing_mark_2', 'hammer_normal')):
            z = ZONES[ramp]
            points = [p for t in placed(landmark(ident)) for p in t]
            self.assertAlmostEqual(min(p[0] for p in points), z['start'], delta=.05, msg='the paint is the zone')
            self.assertAlmostEqual(max(p[0] for p in points), z['finish'], delta=.05)
            self.assertLessEqual(max(abs(p[2] - z['offset']) for p in points), z['width'] / 2 + .01)
            self.assertLessEqual(max(abs(p[2]) for p in points), Q['width'] / 2 + .5)
            self.assertTrue(all(.02 < p[1] < .1 for p in points), 'flat on the road')
            self.assertLess(max(p[0] for p in points), frame(mouth['x'], mouth['z'])[0], 'it ends before the mouth of the tunnel')

    def test_the_name_is_on_the_gate_and_nothing_glares(self):
        data = (ROOT / 'assets/processed/metal/tf-hammer-gantry.glb').read_bytes()
        n = struct.unpack('<I', data[12:16])[0]
        doc, blob = json.loads(data[20:20 + n]), data[28 + n:]
        prim = doc['meshes'][0]['primitives'][0]['attributes']
        a, b = doc['accessors'][prim['POSITION']], doc['accessors'][prim['COLOR_0']]

        def read(acc, code, size):
            v = doc['bufferViews'][acc['bufferView']]
            step, at = v.get('byteStride') or struct.calcsize('<%d%s' % (size, code)), v.get('byteOffset', 0) + acc.get('byteOffset', 0)
            return [struct.unpack_from('<%d%s' % (size, code), blob, at + i * step) for i in range(acc['count'])]
        glow = [(p, [v / 65535 for v in c]) for p, c in zip(read(a, 'f', 3), read(b, 'H', 4)) if c[3] < 6000]
        name = [p for p, c in glow if abs(p[0]) < 2.4 and p[1] < 16]
        self.assertGreater(max(p[1] for p in name) - min(p[1] for p in name), 3.4, 'two lines of 1.6 m: ANVIL / HOP')
        for p, c in glow:
            if p[1] < 15:
                self.assertLess(max(c[:3]), .65, 'the letters and arrows stay below the glow that swallowed them')
        boards = [[v / 65535 for v in c] for p, c in zip(read(a, 'f', 3), read(b, 'H', 4)) if abs(p[0]) < 11.6 and 11.3 < p[1] < 15.75 and abs(p[2] - 1.75) < .005 and c[3] > 60000]
        self.assertGreaterEqual(len(boards), 12, 'three matt boards')
        self.assertLess(max(max(c[:3]) for c in boards), .05, 'dark boards: as metal they mirrored the sky and the names were hard to read')
        lights = (ROOT / 'game/worlds/metal/machine_reign/overlay.lua').read_text()
        rows = [row for row in lights.splitlines() if '.glb"]=' in row]
        self.assertFalse([row for row in rows if 'tf-hammer-gantry' in row], 'no light on the boards: they stay dark behind the letters, and the wet road in front of the jump stays readable')
        line = next(row for row in rows if 'tf-anvil-hop.glb' in row)
        self.assertNotIn('music', line, 'steady light')
        self.assertLessEqual(float(line.split('intensity=')[1].split(',')[0]), 1.0)

    def test_the_licence_entries(self):
        registry = (ROOT / 'assets/licenses/registry.json').read_text()
        for asset in ('tf-anvil-hop', 'tf-hop-landing', 'tf-hop-landing-safe'):
            self.assertIn(asset, registry)


if __name__ == '__main__':
    unittest.main()
