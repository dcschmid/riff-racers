"""Sprint 6 C03-T08: J2 GALLERY STEP of Cathedral Circuit = the existing Bell Tower Jump twin ramps (`bell_normal` / `bell_risk`, node 305).

Like the Vault Leap (J1, tests/test_vault_leap.py) the jump keeps its ids and its data (the measurements of this package found a clean flight, stable landings and a continuous road beside it, so there is no retune);
this package gives it a name in the world, a board with the lettering GALLERY STEP on two chains from the timber crossbeam of the portal in front of the ramps (`cath-gallery-step`), and paints its two landing zones on
the deck (the generic strips of `circuit_features.landing_strips` lie 9.8 m below this raised road). The checks read the generated track data (track.json) and the models, so they fail when the generator, the data and
the models drift apart: the jump is a separate one (not at the physics point of J1, not near the pit lane), the road beside and behind it is the bypass, the board is scenery that faces the approaching kart and hangs clear of the
lanterns and the camera, the portal keeps the Bell Tower's timber lintel, and the landing zones are painted flat on the deck inside their zones."""
import json
import math
import unittest
from pathlib import Path

import numpy as np

from test_vault_leap import glb_primitive

ROOT = Path(__file__).resolve().parents[1]
TRACK = json.loads((ROOT / 'game/worlds/metal/cathedral_of_ash/track.json').read_text())
LIFE = json.loads((ROOT / 'game/worlds/metal/cathedral_of_ash/life.json').read_text())
METAL = ROOT / 'assets/processed/metal'
GLB = METAL / 'cath-gallery-step.glb'
PTS = TRACK['points']


class GalleryStepTest(unittest.TestCase):
    def setUp(self):
        self.ramps = {r['id']: r for r in TRACK['ramps']}
        self.board = next(l for l in TRACK['landmarks'] if l['id'] == 'jump_board_2')
        self.gate = next(l for l in TRACK['landmarks'] if l['id'] == 'jump_gate_2')

    def test_the_jump_data_is_the_bell_tower_jump_untouched(self):
        n, r = self.ramps['bell_normal'], self.ramps['bell_risk']
        self.assertEqual((n['node'], r['node'], TRACK['marks']['jump_ramp']), (305, 305, 305))
        self.assertEqual((n['offset'], n['length'], n['width'], n['height'], n['impulse']), (5.0, 9, 8.0, 2.5, 8.0))
        self.assertEqual((r['offset'], r['length'], r['width'], r['height'], r['impulse']), (-5.5, 12, 5.0, 4.4, 11.2))
        zones = {z['id']: z for z in TRACK['landing_zones']}
        z = zones['bell_normal_landing']
        self.assertEqual((z['start'], z['finish'], z['quality'], z['boost_strength']), (24.0, 46.0, 'clean', 0))
        z = zones['bell_risk_landing']
        self.assertEqual((z['start'], z['finish'], z['quality'], z['boost_strength'], z['boost_duration']), (38.0, 60.0, 'perfect', 9, 1.0))
        self.assertFalse(any(p.get('air') for p in PTS), 'the main road has no air leg: the jump is a kicker on a continuous road, the road beside it is the bypass')

    def test_it_is_a_separate_jump_and_not_near_the_pit_lane(self):
        j1, j2 = TRACK['marks']['gap_ramp'], TRACK['marks']['jump_ramp']
        along = sum(math.hypot(PTS[i]['x'] - PTS[i - 1]['x'], PTS[i]['z'] - PTS[i - 1]['z']) for i in range(j1, j2))
        self.assertGreater(along, 150.0, 'J2 is %.0f m of road after J1: a different physics point, not the same ramp under a second name' % along)
        self.assertNotEqual({r['node'] for r in TRACK['ramps'] if r['id'].startswith('gap')}, {r['node'] for r in TRACK['ramps'] if r['id'].startswith('bell')})
        lane = TRACK['pitlane']['points']
        road = PTS[TRACK['marks']['jump_ramp'] - 12:TRACK['marks']['jump_ramp'] + 12]
        nearest = min(math.hypot(p['x'] - q['x'], p['z'] - q['z']) for p in road for q in lane)
        self.assertGreater(nearest, 150.0, 'the pit lane is %.0f m from the jump, no overlap with the active pit lane' % nearest)

    def test_the_road_beside_and_behind_the_ramps_is_the_bypass(self):
        n, r = self.ramps['bell_normal'], self.ramps['bell_risk']
        node = PTS[n['node'] - 1]
        left, right = r['offset'] + r['width'] / 2, n['offset'] - n['width'] / 2        # the risk ramp covers -8.0..-3.0, the normal ramp 1.0..9.0
        self.assertGreaterEqual(right - left, 3.9, 'a free lane of four metres lies between the two ramps (pinned in tests/track_elements.lua)')
        self.assertGreaterEqual(node['width'], 17.9, 'the deck is 18 m wide at the ramps')
        run = PTS[n['node'] - 1:n['node'] + 11]
        self.assertEqual({p['y'] for p in run}, {node['y']}, 'the road behind the ramps is flat: the kart that skips them just drives on')

    def test_the_board_hangs_on_the_portal_scenery_only(self):
        self.assertTrue(self.board['asset'].endswith('cath-gallery-step.glb'))
        self.assertNotIn('collision_boxes', self.board, 'scenery: the board is 6.4 m or more over the road')
        self.assertAlmostEqual(self.board['position']['y'], self.gate['position']['y'], delta=.01, msg='the board stands on the deck level like the portal (its model hangs from 6.4 to 10 m)')
        turn = (self.board['yaw'] - self.gate['yaw']) % (2 * math.pi)
        self.assertAlmostEqual(turn, math.pi, delta=.01, msg='the lettering (local +z) faces the kart coming down the gallery, the portal itself is symmetric')
        shift = self.lateral(self.board['position']['x'], self.board['position']['z'])
        self.assertAlmostEqual(shift, (5.0 + -5.5) / 2, delta=.01, msg='the board is centred between the two ramp lanes, where the lanterns hang')
        node = PTS[TRACK['marks']['jump_ramp'] - 1]
        ahead = math.hypot(self.gate['position']['x'] - node['x'], self.gate['position']['z'] - node['z'])
        self.assertTrue(20.0 < ahead < 45.0, 'the board stands %.1f m before the ramps: late enough to belong to them, early enough to read it in time' % ahead)

    def lateral(self, x, z):
        """metres to the +offset side (the side of `bell_normal`, the ramps' offset axis) of the portal's centre, along the portal's own road frame"""
        heading = self.gate['yaw']
        return (x - self.gate['position']['x']) * math.cos(heading) - (z - self.gate['position']['z']) * math.sin(heading)

    def test_the_board_clears_the_camera_and_the_lanterns(self):
        pos, _ = glb_primitive(GLB)
        self.assertGreaterEqual(pos[:, 1].min(), 6.3, 'the underside is over any chase camera (a kart is 1.2 m high, the chase camera 3.6 m)')
        self.assertLessEqual(pos[:, 1].max(), 10.1, 'nothing reaches above the timber crossbeam (underside 10.0 m)')
        lanterns = [e for e in LIFE if str(e.get('id', '')).startswith('jump_lantern_1_')]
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
        self.assertGreater(int((emissive & front).sum()), 250, 'candle-gold emissive lettering (two lines) stands proud of the panel on the +z side')
        self.assertFalse(bool((emissive & (pos[:, 2] < -.05)).any()), 'nothing glows on the back of the board')
        rows = np.unique(np.round(pos[emissive & front & (np.abs(pos[:, 0]) < 2.0), 1], 1))
        self.assertTrue(bool(((rows > 7.7) & (rows < 8.8)).any()) and bool(((rows > 6.6) & (rows < 7.7)).any()), 'two lines of lettering: GALLERY over STEP')
        self.assertLessEqual(len(pos), 3200, 'a name board is a light model')

    def test_the_board_is_its_own_model_not_the_vault_leap_board(self):
        j1 = next(l for l in TRACK['landmarks'] if l['id'] == 'jump_board_1')
        self.assertTrue(j1['asset'].endswith('cath-vault-leap.glb'))
        self.assertNotEqual(self.board['asset'], j1['asset'])
        a, b = glb_primitive(METAL / 'cath-vault-leap.glb')[0], glb_primitive(GLB)[0]
        self.assertNotEqual(a.shape, b.shape)

    def test_the_bell_tower_portal_keeps_the_timber_lintel(self):
        gates = {l['id']: l['asset'].rsplit('/', 1)[-1] for l in TRACK['landmarks'] if l['id'].startswith('jump_gate_')}
        self.assertEqual(gates, {'jump_gate_1': 'cath-vault-beam.glb', 'jump_gate_2': 'cath-bell-beam.glb'})

    def test_landing_zones_are_painted_flat_on_the_deck_inside_their_zones(self):
        zones = {z['id']: z for z in TRACK['landing_zones'] if z['ramp'] in ('bell_normal', 'bell_risk')}
        self.assertEqual(sorted(zones), ['bell_normal_landing', 'bell_risk_landing'])
        marks = [l for l in TRACK['landmarks'] if l['id'] in ('landing_mark_3', 'landing_mark_4')]
        self.assertEqual(sorted(l['asset'].rsplit('/', 1)[-1] for l in marks), ['cath-landing-clean.glb', 'cath-landing-perfect.glb'])
        self.assertEqual(len([l for l in TRACK['landmarks'] if l['id'].startswith('landing_mark')]), 4, 'both jumps of the lap have their two zones painted')
        for z in zones.values():
            asset = 'cath-landing-perfect.glb' if z['quality'] == 'perfect' else 'cath-landing-clean.glb'
            mark = next(l for l in marks if l['asset'].endswith(asset))
            self.assertNotIn('collision_boxes', mark, 'paint, not an obstacle')
            self.assertAlmostEqual(z['finish'] - z['start'], 22.0, msg='the models are 22 m long, like the zones')
            node = PTS[z['node'] - 1]
            nxt = PTS[z['node']]
            yaw = math.atan2(nxt['x'] - node['x'], nxt['z'] - node['z'])
            dx, dz = mark['position']['x'] - node['x'], mark['position']['z'] - node['z']
            along, lateral = dx * math.sin(yaw) + dz * math.cos(yaw), dx * math.cos(yaw) - dz * math.sin(yaw)
            self.assertAlmostEqual(along, (z['start'] + z['finish']) / 2, delta=.6, msg=z['id'] + ': centred on the zone along the road')
            pos, _ = glb_primitive(METAL / asset)
            half = float(np.abs(pos[:, 0]).max())
            self.assertGreaterEqual(lateral - half, z['offset'] - z['width'] / 2 - .01, z['id'] + ': inside the zone (left)')
            self.assertLessEqual(lateral + half, z['offset'] + z['width'] / 2 + .01, z['id'] + ': inside the zone (right)')
            self.assertLessEqual(abs(lateral) + half, node['width'] / 2 - .05, z['id'] + ': on the deck, clear of the kerb')
            self.assertAlmostEqual(mark['position']['y'], node['y'], delta=.01, msg='at the deck height of the raised gallery, not at ground level')
            run = PTS[z['node'] - 1:z['node'] + 11]
            self.assertEqual({p['y'] for p in run}, {node['y']}, 'the road is flat over the zones (the plates are rigid)')
            heads = [math.atan2(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(run, run[1:])]
            dev = max(abs((h - heads[0] + math.pi) % (2 * math.pi) - math.pi) for h in heads)
            self.assertLess(math.degrees(dev), 4.0, 'the road is nearly straight over the zones')


if __name__ == '__main__':
    unittest.main()
