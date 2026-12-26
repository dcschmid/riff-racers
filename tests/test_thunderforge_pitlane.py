"""Sprint 6 T04-T13: the Foundry Service Lane of Thunderforge: twelve unique slots that hold the real karts, and the steel plateau around them (floor plates, number shields, end caps, platforms).

The pit machine (P01-P09) and the lane data are untouched; the behaviour is proved by `tests/thunderforge_pit.lua`, `tests/thunderforge_exploit.lua` and `tools/validation/pit_lane_probe.lua`. This file pins
what the package decided: everything new is a picture (no collider, no life entry), it stays out of the way of karts and of the chase camera, and the driver can read which bay is which."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'tools/asset_import')]

from pit_dress import Lane                                      # noqa: E402
from test_thunder_drop import triangles                         # noqa: E402

WORLD = ROOT / 'game/worlds/metal/machine_reign'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = json.loads((WORLD / 'life.json').read_text())
PIT = TRACK['pitlane']
BAYS = PIT['bays']
LANE = Lane(PIT)
MARKS = {m['id']: m for m in TRACK['landmarks']}
NEW = ['pit_deck_%d_1' % k for k in range(1, 13)] + ['pit_blade_%d_1' % k for k in range(1, 13)] + ['pit_bay_end_north_1', 'pit_plateau_south_1', 'pit_plateau_north_1']
CAMERA_UP, CAMERA_BACK = 5.5, 11.0                              # the chase camera behind a kart


def points(item):
    """World corners of a landmark (x, y, z)."""
    s, c = math.sin(item['yaw']), math.cos(item['yaw'])
    p = item['position']
    return [(p['x'] + c * x + s * z, p['y'] + y, p['z'] - s * x + c * z) for t in triangles(item['asset']) for x, y, z in t]


def row(point):
    """(metres to the driver's right of the bay row's centre line, metres along it): the row is straight, bay 1 is the origin."""
    a, b = BAYS[0]['lane'], BAYS[-1]['lane']
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = point[0] - a['x'], point[2] - a['z']
    return dx * math.cos(h) - dz * math.sin(h), dx * math.sin(h) + dz * math.cos(h)


class Slots(unittest.TestCase):
    def test_twelve_unique_slots_on_one_level(self):
        self.assertEqual([b['id'] for b in BAYS], ['pit_bay_%02d' % k for k in range(1, 13)])
        self.assertEqual(len({(b['x'], b['z']) for b in BAYS}), 12)
        for a, b in zip(BAYS, BAYS[1:]):
            self.assertAlmostEqual(math.hypot(b['x'] - a['x'], b['z'] - a['z']), 10.0, 2)
        heights = {TRACK['points'][n - 1]['y'] for n in (PIT['entry_node'], PIT['exit_node'])}
        self.assertLess(max(abs(y) for y in heights), .05, 'fork, lane and merge stand on the same level as the bays')

    def test_the_zone_holds_every_kart_of_the_roster(self):
        size = []
        for path in sorted((ROOT / 'assets/processed/karts').glob('*-kart.glb')):
            p = [v for t in triangles(path.relative_to(ROOT)) for v in t]
            size.append((max(v[0] for v in p) - min(v[0] for v in p), max(v[2] for v in p) - min(v[2] for v in p)))
        self.assertEqual(len(size), 12)
        for bay in BAYS:
            self.assertGreater((bay['zone']['width'] - max(s[1] for s in size)) / 2, 1.0, 'room in front and behind')
            self.assertGreater((bay['zone']['depth'] - max(s[0] for s in size)) / 2, .8, 'room at the sides')


class OnlyPictures(unittest.TestCase):
    def test_no_collider_and_no_runtime_model(self):
        for name in NEW:
            self.assertFalse(MARKS[name].get('collision_boxes'), name)
        self.assertFalse([e['asset'] for e in LIFE if e['asset'].startswith(('tf-pit-deck', 'tf-pit-blade', 'tf-pit-plateau'))])


class Floor(unittest.TestCase):
    def test_every_bay_has_its_plate_flush_with_the_apron(self):
        for k, bay in enumerate(BAYS):
            p = points(MARKS['pit_deck_%d_1' % (k + 1)])
            self.assertGreaterEqual(min(v[1] for v in p), .045, 'over the apron, no flicker')
            self.assertLessEqual(max(v[1] for v in p), .105, 'a kart rolls over it, nothing sticks out of the floor')
            side = [row(v) for v in p]
            self.assertGreater(min(-s for s, _ in side), 4.05, 'not on the line of the through lane')
            self.assertLess(max(-s for s, _ in side), 9.2, 'in front of the counter wall')
            self.assertAlmostEqual((min(a for _, a in side) + max(a for _, a in side)) / 2, bay['s'] - BAYS[0]['s'], delta=.1)

    def test_the_dark_plate_lies_inside_the_painted_box(self):
        x, z = [v[0] for t in triangles(ROOT / 'assets/processed/metal/tf-pit-deck.glb') for v in t], BAYS[0]['zone']
        plate = max(triangles(ROOT / 'assets/processed/metal/tf-pit-deck.glb'), key=lambda t: abs((t[1][0] - t[0][0]) * (t[2][2] - t[0][2]) - (t[2][0] - t[0][0]) * (t[1][2] - t[0][2])))
        self.assertLess(max(abs(v[0]) for v in plate), z['width'] / 2 - .1, 'the yellow frame stays free')
        self.assertLess(max(v[2] for v in plate) - min(v[2] for v in plate), z['depth'] - .2)
        self.assertLess(max(x) - min(x), 10.0, 'one plate per bay, none over the next')


class Shields(unittest.TestCase):
    def test_shield_k_hangs_at_bay_k_and_faces_the_arriving_driver(self):
        for k, bay in enumerate(BAYS):
            m = MARKS['pit_blade_%d_1' % (k + 1)]
            self.assertTrue(m['asset'].endswith('tf-pit-blade-%d.glb' % (k + 1)))
            self.assertAlmostEqual(row((m['position']['x'], 0, m['position']['z']))[1], bay['s'] - BAYS[0]['s'], 1)
            heading = bay['yaw']
            self.assertAlmostEqual(math.sin(m['yaw']) * math.sin(heading) + math.cos(m['yaw']) * math.cos(heading), -1, 3, 'its face looks back along the lane')

    def test_the_shields_stay_out_of_the_way(self):
        for k in range(12):
            p = points(MARKS['pit_blade_%d_1' % (k + 1)])
            self.assertGreater(min(v[1] for v in p), 5.0, 'over the counter wall, over every kart')
            aside = min(-row(v)[0] for v in p)
            self.assertGreater(aside, 7.2, 'over the apron, not over the lane')
            self.assertGreater(aside - 6.0, 1.2, 'the chase camera of a kart in the box passes beside the neighbour\'s shield')

    def test_no_shield_covers_the_number_of_the_next_one(self):
        """From the lane (chase camera on the centre line) the numbers of the next four bays are free: the lane-side edge of a shield ends before the number of the one behind it begins."""
        edge = min(-row(v)[0] for v in points(MARKS['pit_blade_1_1']) if v[1] < 7.0)                             # the shield without its arm
        number = 9.2 - 1.02 + .6                                                                                  # hall-side end of a two-digit number
        for ahead in (15.0, 20.0, 25.0, 30.0):                                                                   # metres from the camera to the first of the four
            for k in range(3):
                near, far = ahead + 10 * k, ahead + 10 * (k + 1)
                self.assertGreater(math.atan2(edge, near), math.atan2(number, far), '%.0f m before the first one, shield %d' % (ahead, k + 1))


class Ends(unittest.TestCase):
    def test_both_ends_of_the_row_are_closed(self):
        south, north = MARKS['pit_bay_end_1'], MARKS['pit_bay_end_north_1']
        self.assertEqual(south['asset'], north['asset'])
        self.assertAlmostEqual(abs(south['yaw'] - north['yaw']), math.pi, 2, 'each looks away from the row')
        self.assertAlmostEqual(row((south['position']['x'], 0, south['position']['z']))[1], -5.0, 1)
        self.assertAlmostEqual(row((north['position']['x'], 0, north['position']['z']))[1], 115.0, 1)

    def test_the_platforms_stand_behind_the_pit_wall(self):
        wall = next(w for w in PIT['walls'] if w['side'] < 0)['points']
        for name in ('pit_plateau_south_1', 'pit_plateau_north_1'):
            p = points(MARKS[name])
            self.assertLess(max(v[1] for v in p), 4.0, name)
            for x, _, z in p:
                for (ax, az), (bx, bz) in zip(wall, wall[1:]):
                    if min(az, bz) - .01 <= z <= max(az, bz) + .01 and abs(bz - az) > .1:
                        edge = ax + (bx - ax) * (z - az) / (bz - az)
                        self.assertGreater(edge - x, .5, '%s reaches the pit wall at z %.1f' % (name, z))
            along = [row(v)[1] for v in p]
            self.assertTrue(max(along) < -5.4 or min(along) > 115.4, 'beside the row, not in it')


class Light(unittest.TestCase):
    def test_the_work_lights_leave_the_colours_of_the_bay(self):
        """2.0 washed hall, sign and box into one orange tone; the floor is still lit."""
        pools = [p for p in TRACK['light_pools'] if p['color'] == [1, .66, .34] and p['radius'] == 12]
        self.assertEqual(len(pools), 12)
        for p in pools:
            self.assertTrue(.6 <= p['intensity'] <= 1.0)

    def test_the_gantry_does_not_hide_the_lane_board(self):
        """Seen from the chase camera on the last metres before the gantry its near pylon stands beside the board, not in front of it."""
        gantry = next(m['s'] for m in PIT['markers'] if m['id'] == 'pit_speed_start')
        board = MARKS['pit_sign_lane_1']['position']
        for s in (24.0, 27.0, 30.0, 33.0, 36.0):
            x, z, yaw = LANE.at(s)
            cx, cz = x - CAMERA_BACK * math.sin(yaw), z - CAMERA_BACK * math.cos(yaw)
            turn = lambda px, pz: math.degrees((math.atan2(px - cx, pz - cz) - yaw + math.pi) % (2 * math.pi) - math.pi)
            px, pz, _ = LANE.at(gantry, -5.7)
            near, far = math.hypot(px - cx, pz - cz), math.hypot(board['x'] - cx, board['z'] - cz)
            free = abs(turn(px, pz) - turn(board['x'], board['z'])) - math.degrees(.55 / near) - math.degrees(1.7 / far)
            self.assertTrue(free > 0 or near > far, 'hidden from s %.0f' % s)


if __name__ == '__main__':
    unittest.main()
