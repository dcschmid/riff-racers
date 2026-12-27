"""The edges of the launch ramps and the paint of the pit lane and the shortcut lanes, on all five tracks (ramp edge package, 2026-12-26).

The solid cheeks under a ramp used to begin as an invisible 1 m high end face: a kart that rode within a metre of the plank edge, or passed close beside the ramp, was stopped head-on."""
import json, math, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/asset_import'), str(ROOT / 'tools/blender')]
import circuit_features, circuit_masonry, track_paths                                     # noqa: E402
from track_geometry import KART_RADIUS, RIDE_HEIGHT, box_top, ramp_frame, ramp_supports, ramps       # noqa: E402

TRACKS = ('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run')


def load(name):
    return json.loads((ROOT / track_paths.for_id(name).track_json).read_text())


def distance(box, x, y, z):
    """Metres from a point to a level box."""
    bx, by, bz, w, h, d, yaw, _ = box
    dx, dz = x - bx, z - bz
    lx, lz = dx * math.cos(yaw) - dz * math.sin(yaw), dx * math.sin(yaw) + dz * math.cos(yaw)
    return math.hypot(max(abs(lx) - w / 2, 0), max(abs(y - by) - h / 2, 0), max(abs(lz) - d / 2, 0))


class RampEdgeTest(unittest.TestCase):
    def test_a_kart_on_the_plank_never_touches_a_cheek(self):
        for name in TRACKS:
            track = load(name)
            boxes = ramp_supports(track)
            self.assertEqual(len(boxes), 4 * len(track['ramps']))
            for k, (r, plank) in enumerate(zip(track['ramps'], ramps(track))):
                px, pz, yaw, base = ramp_frame(track, r)
                for i in range(31):
                    for j in range(21):
                        along, off = (i / 30 - .5) * r['length'], r.get('offset', 0) + (j / 20 - .5) * r['width'] * .999
                        x, z = px + math.sin(yaw) * along + math.cos(yaw) * off, pz + math.cos(yaw) * along - math.sin(yaw) * off
                        top = box_top(plank, x, z)
                        if top is None:
                            continue                                                       # the last centimetres: the kart is off the lip
                        y = max(base, top) + RIDE_HEIGHT
                        for box in boxes[4 * k:4 * k + 4]:
                            self.assertGreater(distance(box, x, y, z), KART_RADIUS + .02, '%s %s: cheek reached %.1f m along, %.1f m across' % (name, r['id'], along, off))

    def test_the_high_end_stays_closed_from_the_side(self):
        """Up to the lip, wherever the plank is high enough for a kart to pass under it, the way in is blocked by a wall at road level; and the walls keep inside the plank edges."""
        for name in TRACKS:
            track = load(name)
            boxes = ramp_supports(track)
            for k, (r, plank) in enumerate(zip(track['ramps'], ramps(track))):
                px, pz, yaw, base = ramp_frame(track, r)
                for sign, cheek, front in ((-1, boxes[4 * k], boxes[4 * k + 2]), (1, boxes[4 * k + 1], boxes[4 * k + 3])):
                    for i in range(41):
                        along = (i / 40 - .5) * r['length'] * .98
                        edge = r.get('offset', 0) + sign * (r['width'] / 2 - .12)
                        x, z = px + math.sin(yaw) * along + math.cos(yaw) * edge, pz + math.cos(yaw) * along - math.sin(yaw) * edge
                        if box_top(plank, x, z) - base > KART_RADIUS + RIDE_HEIGHT:
                            self.assertLess(min(distance(b, x, base + RIDE_HEIGHT, z) for b in (cheek, front)), KART_RADIUS, '%s %s open at %.1f m' % (name, r['id'], along))
                    for x, y, z, w, h, d, byaw, _ in (cheek, front):
                        for a in (-1, 1):
                            for b in (-1, 1):
                                cx, cz = x + math.sin(byaw) * a * d / 2 + math.cos(byaw) * b * w / 2, z + math.cos(byaw) * a * d / 2 - math.sin(byaw) * b * w / 2
                                across = (cx - px) * math.cos(yaw) - (cz - pz) * math.sin(yaw) - r.get('offset', 0)
                                self.assertLess(abs(across), r['width'] / 2 + .02, name + ' ' + r['id'] + ': a wall beside the plank')

    def test_the_front_is_oblique(self):
        for name in TRACKS:
            track = load(name)
            boxes = ramp_supports(track)
            for k, r in enumerate(track['ramps']):
                yaw = ramp_frame(track, r)[2]
                for sign, front in ((-1, boxes[4 * k + 2]), (1, boxes[4 * k + 3])):
                    angle = math.degrees(math.atan2(math.sin(front[6] - yaw), math.cos(front[6] - yaw)))
                    self.assertTrue(12 < sign * angle < 25, '%s %s: %.0f degrees' % (name, r['id'], angle))


class PaintTest(unittest.TestCase):
    def test_bay_numbers_keep_clear_of_the_lane_line(self):
        for name in TRACKS:
            track = load(name)
            pit, marks = track['pitlane'], []
            circuit_features.pit_markings(track, pit, lambda part, x, y, z, w, h, d, color, yaw=0, pitch=0: marks.append((part, x, z, w, yaw)), 0, 0, 0)
            numbers = [m for m in marks if m[0] == 'pit-bay-number']
            self.assertGreater(len(numbers), 60, name)
            for _, x, z, w, _ in numbers:
                near = min((b for b in pit['bays']), key=lambda b: math.hypot(b['lane']['x'] - x, b['lane']['z'] - z))
                lx, lz, yaw = circuit_features.lane_frame(pit, near['s'])
                across = (x - lx) * math.cos(yaw) - (z - lz) * math.sin(yaw)
                self.assertGreater(across - w / 2, -(pit['width'] / 2 - .11 - .15), '%s bay %s: a digit on the white line' % (name, near['id']))
                self.assertLess(across + w / 2, -.5, name + ': clear of the centre dashes')

    def test_nothing_raised_lies_on_the_asphalt_of_a_steel_track(self):
        for name in TRACKS:
            track = load(name)
            if track['palette'].get('masonry') != 'steel':
                continue
            self.assertTrue(track['palette'].get('merge_paint'), name)
            pieces, painted = [], []
            circuit_masonry.steel_corridor_floor(track, lambda part, x, y, z, w, h, d, *_: pieces.append((part, x, z)) or {}, lambda key, default: default)
            circuit_masonry.fork_marks(track, lambda part, x, y, z, *_: painted.append((x, z)) or {}, lambda key, default: default)
            kerbs = [p for p in pieces if p[0] == 'corridor-kerb']
            self.assertGreater(len(kerbs), 20, name)
            for part, x, z in pieces:
                if part in ('corridor-kerb', 'corridor-floor'):
                    self.assertGreaterEqual(circuit_masonry.main_distance(track, x, z), 0, '%s: %s on the asphalt at %.1f %.1f' % (name, part, x, z))
            for route in track['shortcuts']:
                if route['kind'] == 'corridor':
                    for end, way in ((route['points'][0], route['points']), (route['points'][-1], route['points'][::-1])):
                        # a lane that leaves the asphalt within 11 m (the merge of the Lava Vent Bypass, Sprint 6 F05-T06: 10 m) has room for a mark every 2 m, not for seven
                        steps = [(a['x'] + (b['x'] - a['x']) * u / 8, a['z'] + (b['z'] - a['z']) * u / 8, math.hypot(b['x'] - a['x'], b['z'] - a['z']) / 8) for a, b in zip(way[:5], way[1:5]) for u in range(8)]
                        on_road = sum(step for x, z, step in steps if circuit_masonry.main_distance(track, x, z) < 0)
                        self.assertGreater(on_road, 8, '%s %s: the lane begins and ends on the road' % (name, route['id']))
                        least = 7 if on_road >= 11 else on_road / 2 - .5
                        self.assertGreaterEqual(sum(math.hypot(x - end['x'], z - end['z']) < 14 for x, z in painted), least, '%s %s: the lane is painted where it lies on the road (%.1f m)' % (name, route['id'], on_road))


if __name__ == '__main__':
    unittest.main()
