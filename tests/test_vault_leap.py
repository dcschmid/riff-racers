"""Sprint 6 C03-T07: J1 VAULT LEAP of Cathedral Circuit = the existing Ruin Gap twin ramps (`gap_normal` / `gap_risk`, node 274).

The jump keeps its ids and its data (no second jump, no retune: the measurements of this package found a clean flight, stable landings and a continuous road beside it); this package gives it a name in the
world: a board with the lettering VAULT LEAP on two chains from the timber crossbeam of the portal in front of the ramps (`cath-vault-leap`). The checks read the generated track data (track.json) and the
model, so they fail when the generator, the data and the model drift apart: the board is scenery on the portal, faces the approaching kart, hangs clear of the lanterns and the camera, and the ramps are untouched."""
import json
import math
import struct
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TRACK = json.loads((ROOT / 'game/worlds/metal/cathedral_of_ash/track.json').read_text())
LIFE = json.loads((ROOT / 'game/worlds/metal/cathedral_of_ash/life.json').read_text())
GLB = ROOT / 'assets/processed/metal/cath-vault-leap.glb'


def glb_primitive(path):
    """(positions, colours RGBA 0..1) of the single primitive of a GLB."""
    data = path.read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + n])
    blob = data[20 + n + 8:]
    prim = doc['meshes'][0]['primitives']
    assert len(prim) == 1, 'one primitive (one Surface material)'

    def read(index, comps, dtype):
        acc = doc['accessors'][index]
        view = doc['bufferViews'][acc['bufferView']]
        arr = np.frombuffer(blob, dtype=dtype, count=acc['count'] * comps, offset=view.get('byteOffset', 0) + acc.get('byteOffset', 0)).reshape(acc['count'], comps)
        return arr, acc
    pos, _ = read(prim[0]['attributes']['POSITION'], 3, '<f4')
    col, acc = read(prim[0]['attributes']['COLOR_0'], 4, '<u2')
    return pos, col / 65535.0 if acc.get('normalized') else col


class VaultLeapTest(unittest.TestCase):
    def setUp(self):
        self.ramps = {r['id']: r for r in TRACK['ramps']}
        self.board = next(l for l in TRACK['landmarks'] if l['id'] == 'jump_board_1')
        self.gate = next(l for l in TRACK['landmarks'] if l['id'] == 'jump_gate_1')

    def test_the_jump_data_is_the_ruin_gap_untouched(self):
        n, r = self.ramps['gap_normal'], self.ramps['gap_risk']
        self.assertEqual((n['node'], r['node'], TRACK['marks']['gap_ramp']), (274, 274, 274))
        self.assertEqual((n['offset'], n['length'], n['width'], n['height'], n['impulse']), (-5.0, 9, 8.0, 2.4, 7.8))
        self.assertEqual((r['offset'], r['length'], r['width'], r['height'], r['impulse']), (5.5, 11, 5.0, 4.0, 10.8))
        zones = {z['id']: z for z in TRACK['landing_zones']}
        self.assertEqual((zones['gap_normal_landing']['start'], zones['gap_normal_landing']['finish'], zones['gap_normal_landing']['quality']), (22.0, 44.0, 'clean'))
        self.assertEqual((zones['gap_risk_landing']['start'], zones['gap_risk_landing']['finish'], zones['gap_risk_landing']['quality'], zones['gap_risk_landing']['boost_strength']), (36.0, 58.0, 'perfect', 9))
        self.assertFalse(any(p.get('air') for p in TRACK['points']), 'the main road has no air leg: the jump is a kicker on a continuous road, the road beside it is the bypass')

    def test_the_board_hangs_on_the_portal_scenery_only(self):
        self.assertTrue(self.board['asset'].endswith('cath-vault-leap.glb'))
        self.assertNotIn('collision_boxes', self.board, 'scenery: the board is 7 m over the road')
        self.assertAlmostEqual(self.board['position']['y'], self.gate['position']['y'], delta=.01, msg='the board stands on the deck level like the portal (its model hangs from 7 to 10 m)')
        turn = (self.board['yaw'] - self.gate['yaw']) % (2 * math.pi)
        self.assertAlmostEqual(turn, math.pi, delta=.01, msg='the lettering (local +z) faces the kart coming up the plateau, the portal itself is symmetric')
        shift = self.lateral(self.board['position']['x'], self.board['position']['z'])
        self.assertAlmostEqual(shift, (-5.0 + 5.5) / 2, delta=.01, msg='the board is centred between the two ramp lanes, where the lanterns hang')
        node = TRACK['points'][TRACK['marks']['gap_ramp'] - 1]
        ahead = math.hypot(self.gate['position']['x'] - node['x'], self.gate['position']['z'] - node['z'])
        self.assertTrue(20.0 < ahead < 45.0, 'the board stands %.1f m before the ramps: late enough to belong to them, early enough to read it in time' % ahead)

    def lateral(self, x, z):
        """metres to the +offset side (the side of `risk`, the ramps' offset axis) of the portal's centre, along the portal's own road frame"""
        heading = self.gate['yaw']                # a 'forward' prop has the road heading as its yaw; `at()` offsets along (cos, -sin)
        return (x - self.gate['position']['x']) * math.cos(heading) - (z - self.gate['position']['z']) * math.sin(heading)

    def test_the_board_clears_the_camera_and_the_lanterns(self):
        pos, col = glb_primitive(GLB)
        self.assertGreaterEqual(pos[:, 1].min(), 6.5, 'the underside is over any chase camera (a kart is 1.2 m high, the chase camera 3.6 m)')
        self.assertLessEqual(pos[:, 1].max(), 10.1, 'nothing reaches above the timber crossbeam (underside 10.0 m)')
        lanterns = [e for e in LIFE if str(e.get('id', '')).startswith('jump_lantern_0_')]
        self.assertEqual(len(lanterns), 2)
        centre = self.lateral(self.board['position']['x'], self.board['position']['z'])
        half = float(np.abs(pos[:, 0]).max())
        for e in lanterns:
            x, z = (e['position'][0], e['position'][2]) if 'position' in e else (e['x'], e['z'])
            gap = abs(self.lateral(x, z) - centre) - .52 - half
            self.assertGreaterEqual(gap, .5, 'the board is at least 0.5 m clear of the lantern at %.2f m (the lantern hangs 0.52 m either side of its lane): %.2f m' % (self.lateral(x, z), gap))

    def test_the_lettering_is_emissive_and_on_the_front(self):
        pos, col = glb_primitive(GLB)
        emissive = col[:, 3] < .05
        front = pos[:, 2] > .08
        self.assertGreater(int((emissive & front).sum()), 150, 'candle-gold emissive lettering stands proud of the panel on the +z side')
        self.assertFalse(bool((emissive & (pos[:, 2] < -.05)).any()), 'nothing glows on the back of the board')
        self.assertLessEqual(len(pos), 2400, 'a name board is a light model')


if __name__ == '__main__':
    unittest.main()
