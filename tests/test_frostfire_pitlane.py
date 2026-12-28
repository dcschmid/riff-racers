"""Sprint 6 F05-T13: the thermal service of Frostfire Run: twelve unique slots that hold the real karts, and the heated bays around them (basalt floor, canopy with heat lamps, number plates, snow stakes).

The pit machine (P01-P09) and the lane data are untouched; the behaviour is proved by `tests/frostfire_pit.lua`, `tests/frostfire_exploit.lua` and `tools/validation/pit_lane_probe.lua`. This file pins what
the package decided: everything new is a picture (no collider, no life entry), it stays out of the way of karts and of the chase camera, the floor stays free of snow, and the driver can read which bay is which."""
import json
import math
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'tools/asset_import')]

from pit_dress import Lane                                      # noqa: E402
from test_thunder_drop import triangles                         # noqa: E402

WORLD = ROOT / 'game/worlds/metal/frostfire_run'
METAL = ROOT / 'assets/processed/metal'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = json.loads((WORLD / 'life.json').read_text())
PIT = TRACK['pitlane']
BAYS = PIT['bays']
LANE = Lane(PIT)
MARKS = {m['id']: m for m in TRACK['landmarks']}
STAKES = sorted(k for k in MARKS if k.startswith('pit_stake_'))
BEDS = [k for k in MARKS if k.startswith('pit_edge_bed_')]
NEW = ['pit_%s_%d_1' % (part, k) for part in ('floor', 'canopy', 'plate') for k in range(1, 13)] + ['pit_bay_end_north_1'] + STAKES + BEDS
MODULES = ('ff-pit-floor', 'ff-pit-canopy', 'ff-pit-hex', 'ff-pit-stake', 'ff-pit-warmer', 'ff-pit-boiler', 'ff-pit-sledge', 'ff-pit-edge-bed')
CAMERA_BACK = 11.0                                              # the chase camera behind a kart


def points(item):
    """World corners of a landmark (x, y, z)."""
    s, c = math.sin(item['yaw']), math.cos(item['yaw'])
    p, k = item['position'], item.get('scale', (1, 1, 1))
    return [(p['x'] + c * x * k[0] + s * z * k[2], p['y'] + y * k[1], p['z'] - s * x * k[0] + c * z * k[2]) for t in triangles(item['asset']) for x, y, z in t]


def row(point):
    """(metres to the driver's right of the bay row's centre line, metres along it): the row is straight, bay 1 is the origin."""
    a, b = BAYS[0]['lane'], BAYS[-1]['lane']
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = point[0] - a['x'], point[2] - a['z']
    return dx * math.cos(h) - dz * math.sin(h), dx * math.sin(h) + dz * math.cos(h)


def road_depth(x, z):
    """Metres from the edge of the main road inward; negative beside the road."""
    best, pts = -1e9, TRACK['points']
    for a, b in zip(pts, pts[1:] + pts[:1]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = min(1, max(0, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
        best = max(best, min(a.get('width', TRACK['width']), b.get('width', TRACK['width'])) / 2 - math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u))
    return best


def vectors(doc, blob, index):
    acc = doc['accessors'][index]
    view = doc['bufferViews'][acc['bufferView']]
    assert acc['componentType'] == 5126 and acc['type'] == 'VEC3'
    at, step = view.get('byteOffset', 0) + acc.get('byteOffset', 0), view.get('byteStride', 12)
    return [struct.unpack_from('<3f', blob, at + i * step) for i in range(acc['count'])]


def vertex_colours(path, floor=None):
    """(red, green, blue, surface code) of every vertex, or of the up-facing ones under `floor` m; the code: 0 light, .5 metal, .75 satin, 1 matt."""
    data = path.read_bytes()
    size = struct.unpack('<I', data[12:16])[0]
    doc, blob, out = json.loads(data[20:20 + size]), data[28 + size:], []
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            acc = doc['accessors'][prim['attributes']['COLOR_0']]
            view = doc['bufferViews'][acc['bufferView']]
            assert acc['componentType'] == 5123 and acc['type'] == 'VEC4'
            at, step = view.get('byteOffset', 0) + acc.get('byteOffset', 0), view.get('byteStride', 8)
            height, up = (vectors(doc, blob, prim['attributes'][name]) for name in ('POSITION', 'NORMAL'))
            wanted = [floor is None or (y[1] < floor and n[1] > .85) for y, n in zip(height, up)]
            out += [tuple(v / 65535 for v in struct.unpack_from('<4H', blob, at + i * step)) for i in range(acc['count']) if wanted[i]]
    return out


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
        props = ['pit_bay_%s_%d_1' % (name, k) for name in ('sledge', 'warmer', 'boiler') for k in range(1, 13)]
        for name in NEW + props:
            self.assertFalse(MARKS[name].get('collision_boxes'), name)
        self.assertFalse([e['asset'] for e in LIFE if e['asset'].startswith(MODULES)])

    def test_the_workshop_is_frostfires_own(self):
        """Until this package the bays held the cart, the tyres and the timing board of Thunderforge."""
        self.assertFalse([k for k, m in MARKS.items() if '/tf-pit-' in m['asset']])
        for k in range(1, 13):
            for name in ('sledge', 'warmer', 'boiler'):
                for v in points(MARKS['pit_bay_%s_%d_1' % (name, k)]):
                    side, along = row(v)
                    self.assertGreater(-side, 9.3, 'behind the counter wall, out of reach of a kart')
                    self.assertLess(abs(along - 10 * (k - 1)), 4.9, 'inside its own bay')


class Floor(unittest.TestCase):
    def test_every_bay_has_its_floor_flush_with_the_apron(self):
        for k, bay in enumerate(BAYS):
            p = points(MARKS['pit_floor_%d_1' % (k + 1)])
            self.assertLessEqual(max(v[1] for v in p), .105, 'a kart rolls over it, nothing sticks out of the floor')
            side = [row(v) for v in p]
            self.assertGreater(min(-s for s, _ in side), 4.05, 'not on the line of the through lane')
            self.assertLess(max(-s for s, _ in side), 9.2, 'in front of the counter wall')
            self.assertAlmostEqual((min(a for _, a in side) + max(a for _, a in side)) / 2, bay['s'] - BAYS[0]['s'], delta=.1)

    def test_the_heating_does_not_look_like_a_hazard(self):
        """Red-orange light on the ground means danger on this track (Thermal Vent Sequence), ice blue means safe: the pipes in the floor of a service bay carry the turquoise water of the hot spring."""
        light = [c for c in vertex_colours(METAL / 'ff-pit-floor.glb') if c[3] < .1]
        self.assertTrue(light)
        for red, green, blue, _ in light:
            self.assertGreater(min(green, blue), 2 * red)

    def test_the_yellow_box_stays_free(self):
        """No plate covers the painted frame: seen from above no triangle reaches into the band of the frame."""
        zone, offset = BAYS[0]['zone'], 6.6 - 6.0                                                                # the floor's origin lies .6 m behind the middle of the box
        for t in triangles(METAL / 'ff-pit-floor.glb'):
            if max(v[1] for v in t) < .06:
                continue
            x, z = [abs(v[0]) for v in t], [v[2] - offset for v in t]
            inside = max(x) < zone['width'] / 2 - .1 and max(abs(v) for v in z) < zone['depth'] / 2 - .1
            beside = min(x) > zone['width'] / 2 + .1 or max(z) < -zone['depth'] / 2 - .1
            self.assertTrue(inside or beside, t)

    def test_snow_does_not_settle_on_it(self):
        """Snow lies on matt surfaces (code .9 and more, lowpoly.fp): the heated floor has none."""
        self.assertLess(max(c[3] for c in vertex_colours(METAL / 'ff-pit-floor.glb')), .9)
        hall = vertex_colours(METAL / 'ff-garage.glb', floor=.3)                                                # the floor of the heated hall behind the arches: it was white in heavy snow
        self.assertGreater(len(hall), 50)
        self.assertLess(max(c[3] for c in hall), .9)
        self.assertIn('float matte = step(.9, code);', (ROOT / 'game/render/lowpoly.fp').read_text(), 'the rule this floor relies on')


class EdgeBeds(unittest.TestCase):
    """The orange lane edges lie on heated dark basalt: orange and snow are equally bright (1.2 : 1 before)."""
    LINE = PIT['width'] / 2 - .45                                                                               # the middle of the painted edge, .5 m wide (circuit_features.pit_lane)

    def spans(self, key):
        """Metres of the lane at which the painted edge runs in its plain place: from the entry gantry to the end of the rows of stakes or to the edge of the main road."""
        marks = {m['id']: m['s'] for m in PIT['markers']}
        lo, hi, out = marks['pit_speed_start'] + 4, marks['pit_exit'] - 26, []
        for a, b, s in zip(PIT['points'], PIT['points'][1:], LANE.s):
            if abs(a[key] - PIT['width'] / 2) < 1e-6 and abs(b[key] - PIT['width'] / 2) < 1e-6 and lo <= s <= hi:
                out += [s + (LANE.s[LANE.s.index(s) + 1] - s) * k / 8 for k in range(1, 8)]          # between the points: on a point the direction across the lane jumps
        sign = 1 if key == 'right' else -1
        return [s for s in out if max(road_depth(*LANE.at(s, sign * lateral)[:2]) for lateral in (self.LINE, self.LINE - .85)) < -.6]

    def test_the_line_lies_in_the_bed_all_the_way(self):
        shapes = []
        for name in BEDS:
            m = MARKS[name]
            shapes.append((m['position']['x'], m['position']['z'], math.sin(m['yaw']), math.cos(m['yaw']), 2.5 * m['scale'][0]))
        for key, sign in (('right', 1), ('left', -1)):
            places = self.spans(key)
            self.assertGreater(len(places), 60, key)
            for s in places:
                for lateral in (self.LINE + .2, self.LINE - .25, self.LINE - .55):                              # behind the line, its lane side, and .3 m of dark floor beside it
                    x, z, _ = LANE.at(s, sign * lateral)
                    held = any(abs((x - px) * c - (z - pz) * n) <= half + .06 and -.40 <= (x - px) * n + (z - pz) * c <= .75 for px, pz, n, c, half in shapes)
                    self.assertTrue(held, '%s edge, %.1f m, %.2f m beside the centre line' % (key, s, lateral))

    def test_no_bed_lies_on_the_racing_surface(self):
        """At the merge the painted line runs on over the main road, the bed does not."""
        for name in BEDS:
            self.assertLess(max(road_depth(x, z) for x, _, z in points(MARKS[name])), 0, name)

    def test_the_line_has_no_notch_in_the_curves(self):
        """The painted pieces are straight and gape on the outside of a curve; the filling under them does not."""
        rows = {1: [], -1: []}
        for name in BEDS:
            m = MARKS[name]
            x, z, n, c, half = m['position']['x'], m['position']['z'], math.sin(m['yaw']), math.cos(m['yaw']), 2.5 * m['scale'][0]
            s = LANE.nearest_s(x, z)
            a = LANE.at(s)
            corner = lambda along, across, x=x, z=z, n=n, c=c: (x + c * along + n * across, z - n * along + c * across)
            rows[1 if (x - a[0]) * math.cos(a[2]) - (z - a[1]) * math.sin(a[2]) > 0 else -1].append((s, half, corner, (x, z, n, c)))
        for sign, row_ in rows.items():
            row_.sort(key=lambda r: r[0])
            joints = 0
            for (s0, half0, corner0, _), (s1, half1, corner1, (x, z, n, c)) in zip(row_, row_[1:]):
                if s1 - s0 > 1.3 * (half0 + half1):
                    continue                                                                                    # the bay row between the two curves of the left edge
                joints += 1
                for across in (-.25, .25):                                                                      # both rims of the line: the end of one piece lies on the next one
                    reach = min((corner0(e * half0, across) for e in (-1, 1)), key=lambda q: math.hypot(q[0] - x, q[1] - z))
                    along = abs((reach[0] - x) * c - (reach[1] - z) * n)
                    self.assertLess(along, half1 + .005, '%s side, %.1f m' % (sign, s0))
            self.assertGreater(joints, 20)

    def test_a_kart_rolls_over_it_and_the_paint_stays_on_top(self):
        for name in BEDS:
            p = points(MARKS[name])
            self.assertLess(max(v[1] for v in p), .066, 'the top of the painted line is .07')
            self.assertGreater(max(v[1] for v in p), .03, 'over the asphalt')
            for x, _, z in p:
                self.assertGreater(min(math.hypot(x - q['x'], z - q['z']) for q in PIT['points']), 2.0, name + ' reaches into the middle of the lane')

    def test_it_is_dark_free_of_snow_and_no_hazard(self):
        floor = vertex_colours(METAL / 'ff-pit-edge-bed.glb', floor=.1)
        bright = lambda c: .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
        edge = TRACK['palette']['pit_edge']
        paint = [c for c in floor if max(abs(a - b) for a, b in zip(c, edge)) < .01]                            # the filling under the line, in its colour
        stone, light = [c for c in floor if c not in paint and bright(c) < .1], [c for c in floor if c not in paint and bright(c) >= .1]
        self.assertTrue(paint and stone and light)
        for c in stone:
            self.assertLess(c[3], .1, 'code 0: matt stone turns white with snow, satin stone turns white where it mirrors the moon')
            self.assertGreater((bright(edge) + .05) / (bright(c) + .05), 6.0, 'the paint against its bed')
        for red, green, blue, _ in light:
            self.assertGreater(min(green, blue), 2 * red, 'turquoise like the pipes of the bays, not the red-orange of a hazard')


class Canopy(unittest.TestCase):
    def test_it_covers_the_crew_and_leaves_the_camera_free(self):
        for k in range(1, 13):
            p = points(MARKS['pit_canopy_%d_1' % k])
            aside = [-row(v)[0] for v in p]
            self.assertGreater(min(aside), 6.4, 'the camera of a kart in the box (6.0 m aside) stays under the open sky')
            self.assertLess(min(aside), 7.0, 'it reaches over the crew and the hall side of the box')
            self.assertGreater(min(v[1] for v in p), 6.0, 'over every kart and over the camera')

    def test_the_roofs_join(self):
        x = [v[0] for t in triangles(METAL / 'ff-pit-canopy.glb') for v in t]
        self.assertAlmostEqual(max(x) - min(x), 10.0, 2, 'one bay pitch: no gap and no overlap')


class Plates(unittest.TestCase):
    def test_plate_k_hangs_at_bay_k_and_faces_the_arriving_driver(self):
        for k, bay in enumerate(BAYS):
            m = MARKS['pit_plate_%d_1' % (k + 1)]
            self.assertTrue(m['asset'].endswith('ff-pit-hex-%d.glb' % (k + 1)))
            self.assertAlmostEqual(row((m['position']['x'], 0, m['position']['z']))[1], bay['s'] - BAYS[0]['s'], 1)
            self.assertAlmostEqual(math.cos(m['yaw'] - bay['yaw']), -1, 3, 'its face looks back along the lane')

    def test_the_plates_stay_out_of_the_way(self):
        for k in range(1, 13):
            p = points(MARKS['pit_plate_%d_1' % k])
            self.assertGreater(min(v[1] for v in p), 5.0, 'over the counter wall, over every kart')
            self.assertGreater(min(-row(v)[0] for v in p), 7.15, 'over the apron, not over the lane, and beside the chase camera of a kart in the box')

    def test_no_plate_covers_the_number_of_the_next_one(self):
        """From the lane (chase camera on the centre line) the numbers of the next four bays are free: the lane-side edge of a plate ends before the number of the one behind it begins."""
        edge, number = min(-row(v)[0] for v in points(MARKS['pit_plate_1_1'])), 8.05 + .58                         # .58: half a two-digit number
        for ahead in (15.0, 20.0, 25.0, 30.0):                                                                   # metres from the camera to the first of the four
            for k in range(3):
                near, far = ahead + 10 * k, ahead + 10 * (k + 1)
                self.assertGreater(math.atan2(edge, near), math.atan2(number, far), '%.0f m before the first one, plate %d' % (ahead, k + 1))


class Ends(unittest.TestCase):
    def test_both_ends_of_the_row_are_closed(self):
        south, north = MARKS['pit_bay_end_1'], MARKS['pit_bay_end_north_1']
        self.assertEqual(south['asset'], north['asset'])
        self.assertAlmostEqual(math.cos(south['yaw'] - north['yaw']), -1, 2, 'each looks away from the row')
        self.assertAlmostEqual(row((south['position']['x'], 0, south['position']['z']))[1], -5.0, 1)
        self.assertAlmostEqual(row((north['position']['x'], 0, north['position']['z']))[1], 115.0, 1)


class Stakes(unittest.TestCase):
    def test_a_row_of_lights_on_both_sides_of_both_curves(self):
        marks = {m['id']: m['s'] for m in PIT['markers']}
        found = {(side, end): 0 for side in 'lr' for end in ('in', 'out')}
        for name in STAKES:
            p = MARKS[name]['position']
            s = LANE.nearest_s(p['x'], p['z'])
            x, z, yaw = LANE.at(s)
            right = (p['x'] - x) * math.cos(yaw) - (p['z'] - z) * math.sin(yaw)
            self.assertTrue(s < marks['pit_bay_01'] - 5 or s > marks['pit_bay_12'] + 5, name + ' stands beside the bays')
            found['r' if right > 0 else 'l', 'in' if s < marks['pit_bay_01'] else 'out'] += 1
        for key, count in found.items():
            self.assertGreaterEqual(count, 6, key)

    def test_they_stand_behind_the_pit_wall(self):
        for name in STAKES:
            p = MARKS[name]['position']
            gap = 1e9
            for wall in PIT['walls']:
                for a, b in zip(wall['points'], wall['points'][1:]):
                    d = (b[0] - a[0], b[1] - a[1])
                    n = d[0] ** 2 + d[1] ** 2
                    if n:
                        u = max(0, min(1, ((p['x'] - a[0]) * d[0] + (p['z'] - a[1]) * d[1]) / n))
                        gap = min(gap, math.hypot(p['x'] - a[0] - d[0] * u, p['z'] - a[1] - d[1] * u))
            self.assertGreater(gap, .9, name)
            self.assertGreater(min(math.hypot(p['x'] - x, p['z'] - z) for x, z, _ in (LANE.at(s / 2) for s in range(int(PIT['length'] * 2)))), 5.0, name + ' stands in the lane')


class Light(unittest.TestCase):
    def pools(self, color):
        return [p for p in TRACK['light_pools'] if p['color'] == color]

    def test_the_lights_leave_the_colours_of_the_lane(self):
        """2.0 over the bays, 2.2 at the mouth and 1.8 at the tail drowned hall front, numbers and lane edges in one colour, worst of all on snow; the ground is still lit."""
        bays = [p for p in self.pools([1, .66, .34]) if p['radius'] == 12]
        self.assertEqual(len(bays), 12)
        for p in bays:
            self.assertTrue(.6 <= p['intensity'] <= 1.0, p)
        for p in self.pools([1, .30, .26]) + self.pools([.56, 1, .64]):
            self.assertTrue(.25 <= p['intensity'] <= .6, p)
        self.assertEqual((len(self.pools([1, .30, .26])), len(self.pools([.56, 1, .64]))), (1, 1))

    def test_the_gantry_does_not_hide_the_lane_board(self):
        """Seen from the chase camera on the way through the mouth both pylons stand beside the board, never in front of it."""
        gantry = next(m['s'] for m in PIT['markers'] if m['id'] == 'pit_speed_start')
        board = MARKS['pit_sign_lane_1']
        c = board['position']
        free = []
        for s in range(6, 40, 3):
            x, z, yaw = LANE.at(s)
            cx, cz = x - CAMERA_BACK * math.sin(yaw), z - CAMERA_BACK * math.cos(yaw)

            def turn(px, pz):
                return (math.atan2(px - cx, pz - cz) - yaw + math.pi) % (2 * math.pi) - math.pi
            ends = sorted(turn(c['x'] + k * 1.6 * math.cos(board['yaw']), c['z'] - k * 1.6 * math.sin(board['yaw'])) for k in (-1, 1))
            posts = [(turn(*LANE.at(gantry, lat)[:2]), math.atan(.85 / math.hypot(LANE.at(gantry, lat)[0] - cx, LANE.at(gantry, lat)[1] - cz))) for lat in (-5.7, 5.7)]
            rays = [ends[0] + (ends[1] - ends[0]) * (i + .5) / 60 for i in range(60)]
            free.append(sum(all(abs(r - at) >= half for at, half in posts) for r in rays) / 60)
        self.assertGreater(min(free), .95, free)                                                                 # .37 at its old place (s 44)


if __name__ == '__main__':
    unittest.main()
