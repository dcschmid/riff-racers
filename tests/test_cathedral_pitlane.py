"""Sprint 6 C03-T13: the Cathedral pit lane (the Sacristy Service Lane): twelve unique slots that fit the real karts, the gable ends of the service gallery and the ramp at the pit exit.

The pit machine (P01-P09) is untouched; its behaviour is proved by `tests/cathedral_pit.lua`, `tests/cathedral_exploit.lua` and `tools/validation/pit_lane_probe.lua`. This file pins the data
the package is about: the twelve slots and their footprint against the twelve roster karts, the two gable ends (`cath-pit-bay-end`, rebuilt from a 22 triangle slab), and the ramp that
carries the flat lane up onto the rising deck of the nave straight (the 0.32 m step that G01 found at the pit exit).
"""
import json
import math
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'validation'))
sys.path.insert(0, str(ROOT / 'tools' / 'asset_import'))
import track_navigation  # noqa: E402
import track_paths  # noqa: E402
from track_geometry import box_top, collision_slabs, pit_merge_ramps, pit_road  # noqa: E402

WORLD = ROOT / 'game/worlds/metal/cathedral_of_ash'
TRACK = json.loads((WORLD / 'track.json').read_text())
PIT = TRACK['pitlane']
LANDMARKS = {item['id']: item for item in TRACK['landmarks']}


def glb(path):
    data = path.read_bytes()
    size = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + size])
    lo, hi, tris = [1e9] * 3, [-1e9] * 3, 0
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            acc = doc['accessors'][prim['attributes']['POSITION']]
            lo, hi = [min(a, b) for a, b in zip(lo, acc['min'])], [max(a, b) for a, b in zip(hi, acc['max'])]
            tris += doc['accessors'][prim['indices']]['count'] // 3
    return lo, hi, tris


class Slots(unittest.TestCase):
    def test_twelve_unique_slots_in_lane_order(self):
        bays = PIT['bays']
        self.assertEqual(len(bays), 12)
        self.assertEqual([b['id'] for b in bays], ['pit_bay_%02d' % k for k in range(1, 13)])
        markers = {m['id']: m for m in PIT['markers']}
        self.assertEqual([markers[b['id']]['s'] for b in bays], [b['s'] for b in bays])
        self.assertEqual(len({(b['x'], b['z']) for b in bays}), 12)
        for a, b in zip(bays, bays[1:]):
            self.assertAlmostEqual(math.hypot(b['x'] - a['x'], b['z'] - a['z']), 10.0, 2, 'pitch of the bay row')
            self.assertAlmostEqual(b['s'] - a['s'], 10.0, 2)

    def test_the_zone_holds_the_largest_roster_kart_with_room(self):
        """The service zone is 6.0 m along the lane and 3.8 m across: the biggest of the twelve kart models (2.00 m x 3.48 m) keeps more than 0.8 m at every side."""
        dims = []
        for path in sorted((ROOT / 'assets/processed/karts').glob('*-kart.glb')):
            lo, hi, _ = glb(path)
            dims.append((hi[0] - lo[0], hi[2] - lo[2]))
        self.assertEqual(len(dims), 12)
        width, length = max(d[0] for d in dims), max(d[1] for d in dims)
        for bay in PIT['bays']:
            self.assertGreater((bay['zone']['width'] - length) / 2, .8, bay['id'])
            self.assertGreater((bay['zone']['depth'] - width) / 2, .5, bay['id'])
            self.assertGreater(10.0 - bay['zone']['width'], 3.0, 'two neighbouring zones keep a gap')

    def test_the_stop_point_is_on_the_apron_in_front_of_the_garage_counter(self):
        for bay in PIT['bays']:
            lateral = bay['lane']['x'] - bay['x']
            self.assertAlmostEqual(lateral, 6.0, 2)
            self.assertGreater(9.2 - (lateral + bay['zone']['depth'] / 2), 1.0, 'room between the zone and the counter wall')
            self.assertGreater((lateral - bay['zone']['depth'] / 2) - 4.0, .1, 'the zone stays out of the through lane')


class GableEnds(unittest.TestCase):
    path = ROOT / 'assets/processed/metal/cath-pit-bay-end.glb'

    def test_the_module_is_a_gable_end_not_a_slab(self):
        lo, hi, tris = glb(self.path)
        self.assertGreater(tris, 300, 'was a 22 triangle slab')
        self.assertLess(tris, 900)
        self.assertGreaterEqual(lo[0], -.5)
        self.assertLessEqual(hi[0], 1.0)                      # relief outward (local +X), at most 1 m
        self.assertAlmostEqual(hi[2] - lo[2], 8.2, 2)         # the depth of a garage
        self.assertLessEqual(hi[1], 8.8)                      # not above the pinnacles of cath-garage (8.72)

    def test_both_ends_of_the_row_are_closed_and_face_outward(self):
        south, north = LANDMARKS['pit_bay_end_1'], LANDMARKS['pit_bay_end_north_1']
        first, last = LANDMARKS['pit_bay_1_1'], LANDMARKS['pit_bay_12_1']
        self.assertEqual(south['asset'], north['asset'])
        self.assertTrue(south['asset'].endswith('cath-pit-bay-end.glb'))
        self.assertAlmostEqual(south['position']['x'], north['position']['x'], 2)
        self.assertAlmostEqual(abs(south['yaw'] - north['yaw']), math.pi, 2, 'turned about: the face of each looks away from the row')
        self.assertAlmostEqual(first['position']['z'] - south['position']['z'], 5.0, 1)
        self.assertAlmostEqual(north['position']['z'] - last['position']['z'], 5.0, 1)
        for cap in (south, north):                            # local +X of the module is outward: world direction (cos yaw, -sin yaw) in x, z
            outward = (math.cos(cap['yaw']), -math.sin(cap['yaw']))
            inside = (first if cap is south else last)['position']
            self.assertLess(outward[1] * (inside['z'] - cap['position']['z']), 0, 'the face points away from the garage row')

    def test_the_gable_adds_no_collider(self):
        """Visual only (like the crew and props of the lane): no collision box belongs to either end."""
        for cap in ('pit_bay_end_1', 'pit_bay_end_north_1'):
            self.assertFalse(LANDMARKS[cap].get('collision_boxes'))


class ExitRamp(unittest.TestCase):
    def test_cathedral_has_a_ramp_at_the_exit_and_flat_lane_slabs_elsewhere(self):
        ramps = pit_merge_ramps(TRACK)
        self.assertGreaterEqual(len(ramps), 3)
        for piece in ramps:
            self.assertLess(piece[6], math.pi)
            self.assertLess(piece[7], 0, 'rises along its length')
        self.assertTrue(set(ramps) <= set(pit_road(TRACK)))
        for paths in track_paths.tracks(ROOT):
            other = json.loads((ROOT / paths.track_json).read_text())
            if other['id'] != TRACK['id'] and other.get('pitlane'):
                self.assertEqual(pit_merge_ramps(other), [], other['id'] + ': no lane of the other four tracks steps up more than the kart follows')

    def test_the_ramp_starts_at_lane_level_and_ends_just_under_the_deck(self):
        roads, decks = collision_slabs(TRACK)
        slabs = roads + decks
        for piece in pit_merge_ramps(TRACK):
            x, _y, z, _w, _h, d, yaw, pitch = piece
            inward = (math.sin(yaw), math.cos(yaw))
            low = box_top(piece, x - inward[0] * (d / 2 - .02), z - inward[1] * (d / 2 - .02))
            edge = (x + inward[0] * (d / 2 - .15), z + inward[1] * (d / 2 - .15))
            high = box_top(piece, *edge)
            deck = max(t for t in (box_top(s, edge[0] + inward[0] * .2, edge[1] + inward[1] * .2) for s in slabs) if t is not None)
            self.assertIsNotNone(low)
            self.assertLess(low, .2, 'the low end is at lane level, or just above it where the lane footprint ends (beside the wall)')
            self.assertLess(abs((deck - .02) - high), .04, 'the high end is 2 cm under the deck top')
            self.assertLessEqual(math.tan(-pitch), .08, 'grade of at most 8 %')
            self.assertLess(abs((high - low) / (d - .17) - math.tan(-pitch)), .005, 'the top face is the plane of the pitch')

    def test_the_lane_centre_line_has_no_step_above_the_kart_limit(self):
        scene, kart = track_navigation.Scene(TRACK), track_navigation.tuning()
        line = track_navigation.drivable_lines(TRACK)['pit']
        steps = [h for h in track_navigation.walk(scene, 'pit', line, kart) if h['kind'] == 'step']
        self.assertEqual(steps, [], 'was a +0.32 m step at (-15.3, 56.5) (G01)')
        known = json.loads((ROOT / 'tools/validation/track_contract_known.json').read_text())
        self.assertFalse([k for k in known if k['track'] == 'cathedral_of_ash' and k['line'] == 'pit'], 'the finding is fixed and must not be listed any more')


if __name__ == '__main__':
    unittest.main()
