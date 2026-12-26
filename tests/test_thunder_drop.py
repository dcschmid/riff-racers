"""Sprint 6 T04-T07: the Thunder Drop, jump J1 of Thunderforge (ramp id `bridge_kicker` on the route `broken_bridge`). The flight itself is driven in the engine (tools/validation/cut_probe.py:
short_12, short_15, clear_17, the lift at the touch-down) and in tests/thunderforge_cuts.lua; this file pins what makes the landing honest: the edge, the abutment under it and a free flight."""
import json
import math
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACK = json.loads((ROOT / 'game/worlds/metal/machine_reign/track.json').read_text())
ROUTE = next(r for r in TRACK['shortcuts'] if r['id'] == 'broken_bridge')
FORK = TRACK['points'][TRACK['marks']['bridge_entry'] - 1]          # the metres of the chord start here; the route itself starts two nodes up the road (T04-T15)
KICKER = next(r for r in TRACK['ramps'] if r['id'] == 'bridge_kicker')
LANDING = next(m for m in TRACK['landmarks'] if m['asset'].endswith('tf-thunder-landing.glb'))
KART, RIDE = .85, .28                                          # the collision sphere of a kart, its middle over the road (kart.collisionobject, kart/tuning.lua)
GRAVITY, IMPULSE, LIP_S, LIP_Y = 9.81 * 1.65, 9.2, 58.9, 2.02   # the first tick in the air as the engine drives it (middle of the kart, height over the deck plane)
DECK_AHEAD = .4                                                # the road surface starts this far in front of the first route point of the platform (measured in the engine)
RECOVERY = .9                                                  # kart/tuning.lua: what a contact leaves of the speed


def chord(x, z):
    """(metres from the fork, metres to the driver's left) on the straight from the fork to the merge."""
    a, b = FORK, ROUTE['points'][-1]
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = x - a['x'], z - a['z']
    return dx * math.sin(h) + dz * math.cos(h), dx * math.cos(h) - dz * math.sin(h)


def triangles(asset):
    data = (ROOT / asset).read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    doc, blob = json.loads(data[20:20 + n]), data[28 + n:]

    def read(index, size):
        a = doc['accessors'][index]
        v = doc['bufferViews'][a['bufferView']]
        code = {5126: 'f', 5125: 'I', 5123: 'H', 5121: 'B'}[a['componentType']]
        step = v.get('byteStride') or struct.calcsize('<%d%s' % (size, code))
        at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return [struct.unpack_from('<%d%s' % (size, code), blob, at + i * step) for i in range(a['count'])]
    out = []
    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            points, index = read(p['attributes']['POSITION'], 3), [i[0] for i in read(p['indices'], 1)]
            out += [[points[i] for i in index[k:k + 3]] for k in range(0, len(index), 3)]
    return out


def placed(item):
    """The triangles of a landmark as (metres from the fork, metres over the deck plane, metres to the left)."""
    s, c = math.sin(item['yaw']), math.cos(item['yaw'])
    p, k = item['position'], item.get('scale') or [1, 1, 1]
    for t in triangles(item['asset']):
        out = []
        for x, y, z in t:
            x, y, z = x * k[0], y * k[1], z * k[2]
            along, left = chord(p['x'] + c * x + s * z, p['z'] - s * x + c * z)
            out.append((along, p['y'] + y - DECK, left))
        yield out


AIR = [i for i, p in enumerate(ROUTE['points']) if p.get('air')]
LIP, EDGE, END = ROUTE['points'][AIR[-1]], ROUTE['points'][AIR[-1] + 1], ROUTE['points'][AIR[-1] + 2]
DECK = EDGE['y']
BOX = LANDING['collision_boxes'][0]


class ThunderDrop(unittest.TestCase):
    def setUp(self):
        self.lip, self.edge, self.end = (chord(p['x'], p['z'])[0] for p in (LIP, EDGE, END))
        sx, cx = math.sin(LANDING['yaw']), math.cos(LANDING['yaw'])
        b = BOX['position']
        self.wall, self.side = chord(LANDING['position']['x'] + cx * b['x'] + sx * b['z'], LANDING['position']['z'] - sx * b['x'] + cx * b['z'])
        self.face = self.wall - BOX['size'][2] / 2
        self.top = LANDING['position']['y'] + b['y'] + BOX['size'][1] / 2 - DECK

    def test_one_optional_jump_down_to_a_long_landing(self):
        self.assertEqual([r['id'] for r in TRACK['ramps'] if r.get('route')], ['bridge_kicker'])
        self.assertEqual((KICKER['route'], KICKER['impulse'], KICKER['height']), ('broken_bridge', 9.2, 1.9), 'the take-off is the old one')
        self.assertAlmostEqual(LIP['y'] - DECK, 1.9, places=2, msg='the jump leads down')
        self.assertAlmostEqual(self.edge - self.lip, 20, places=1)
        self.assertAlmostEqual(self.end - self.edge, 16, places=1, msg='the landing field')
        self.assertEqual(END['y'], DECK, 'it is flat')
        gates = [c['node'] for c in TRACK['checkpoints']]
        self.assertFalse([g for g in gates if ROUTE['node'] <= g <= ROUTE['exit_node']], 'no gate of the lap lies beside the jump: the loop is always the other way')

    def test_the_abutment_fills_the_front_of_the_platform(self):
        self.assertAlmostEqual(self.side, 0, places=2)
        self.assertAlmostEqual(self.face + BOX['size'][2], self.edge, places=2, msg='it ends where the deck begins')
        self.assertAlmostEqual(self.face, self.edge - DECK_AHEAD, places=2, msg='and begins where the road surface begins')
        self.assertAlmostEqual(self.top, -.2, places=2, msg='a kart on the deck rolls over it')
        self.assertAlmostEqual(LANDING['position']['y'] + BOX['position']['y'] - BOX['size'][1] / 2, 0, places=1, msg='it reaches the floor of the gorge')
        self.assertGreater(BOX['size'][0] / 2, ROUTE['width'] / 2 + .5)

    def flight(self, speed, phase):
        """Tick by tick as the controller does it (the horizontal part of the contact normal pushes and brakes, kart/controller.lua M.contact): ('lands', metres the ground model lifts the kart, speed
        left) or ('falls', 0, speed left)."""
        dt = 1 / 60
        s, y, vy, v = LIP_S + phase * speed * dt, LIP_Y, IMPULSE, speed
        while y > RIDE - DECK:                                  # down to the floor of the gorge
            vy -= GRAVITY * dt
            y += vy * dt
            s += v * dt
            dx, dy = s - min(max(s, self.face), self.edge), y - min(y, self.top)
            reach = math.hypot(dx, dy)
            if reach < KART:
                nx, depth = (dx / reach, KART - reach) if reach > 1e-6 else (-1, s - self.face + KART)
                s += nx * depth
                if v * nx < 0:
                    v = (v - nx * nx * v) * RECOVERY
            if s >= self.edge - DECK_AHEAD and vy <= 0 and -1 <= y <= RIDE + .65:
                return 'lands', max(0.0, RIDE - y), v
        self.assertLess(s, self.face, 'a kart that is too low never gets into the platform')
        return 'falls', 0.0, v

    def test_nobody_is_lifted_onto_the_landing(self):
        """With the edge at 82 m and no wall a kart with 16.4 to 17.5 m/s was put up to 1.2 m higher in one tick, a slower one passed through the platform."""
        for speed in [k / 20 for k in range(160, 661)]:
            for phase in range(5):
                kind, lift, left = self.flight(speed, phase / 5)
                self.assertLess(lift, .4, f'{speed} m/s is lifted')
                if speed <= 15.5:
                    self.assertEqual(kind, 'falls', f'{speed} m/s is too slow')
                if 10 <= speed <= 15.5:
                    self.assertLess(left, 6, f'{speed} m/s is stopped by the abutment')
                if speed >= 16.5:
                    self.assertEqual((kind, left), ('lands', speed), f'{speed} m/s lands without touching anything')
        for speed in (17, 18, 20, 22, 25, 33):
            self.assertEqual(self.flight(speed, 0)[1], 0, f'{speed} m/s comes down onto the field, not up to it')

    def test_the_fastest_kart_lands_on_the_field(self):
        fall = (IMPULSE + math.sqrt(IMPULSE ** 2 + 2 * GRAVITY * (LIP_Y - RIDE))) / GRAVITY
        self.assertLess(LIP_S + 25 * fall + 1, self.end, 'a normal kart does not go faster than 25 m/s at the lip')

    def test_nothing_stands_in_the_flight(self):
        """The old far truss had a striped bar 1 m high and two lamps across the front of the landing."""
        near = [m for m in TRACK['landmarks'] if math.dist((m['position']['x'], m['position']['z']), (EDGE['x'], EDGE['z'])) < 60 and 'bridge' in m['id'] + m['asset'] or m is LANDING]
        self.assertGreaterEqual(len(near), 5)
        half = ROUTE['width'] / 2 + .3

        def middle(at, speed):
            t = max(0.0, at - LIP_S) / speed
            return max(RIDE, LIP_Y + IMPULSE * t - GRAVITY * t * t / 2) if at < self.edge else RIDE
        for item in near:
            for t in placed(item):
                a, b = min(p[0] for p in t), max(p[0] for p in t)
                if a > self.lip + .1 and b < self.end + .9 and max(p[2] for p in t) > -half and min(p[2] for p in t) < half:
                    # between the lowest line that still makes it (the under side of the sphere) and the highest one (the roof of the kart and the camera above it)
                    low = max(.1, min(middle(a, 16.5), middle(b, 16.5)) - KART) if b < self.edge else .1
                    self.assertFalse(max(p[1] for p in t) > low and min(p[1] for p in t) < 6.5, f"{item['id']} stands in the flight at {t[0]}")

    def test_the_name_and_the_field_are_seen(self):
        points = [p for t in triangles(LANDING['asset']) for p in t]
        self.assertGreater(max(p[1] for p in points), 10, 'the name board')
        self.assertLess(max(abs(p[0]) for p in points if p[1] < .1 and p[1] > 0 and abs(p[0]) < 3), ROUTE['width'] / 2 + .01, 'the painted field is not wider than the deck')
        self.assertTrue('tf-thunder-landing' in (ROOT / 'game/worlds/metal/machine_reign/overlay.lua').read_text(), 'its light')
        self.assertTrue('tf-thunder-landing' in (ROOT / 'assets/licenses/registry.json').read_text(), 'its licence entry')

    def test_the_pit_lane_is_elsewhere(self):
        pit = TRACK['pitlane']['points']
        self.assertGreater(min(math.dist((p['x'], p['z']), (q['x'], q['z'])) for p in pit for q in ROUTE['points']), 100)


class ProbeSpecTest(unittest.TestCase):
    """Sprint 6 T04-T16: the trials of the other two cuts had got the mouth of the bridge as well, so tools/validation/track_elements_engine.py started them at the wrong end of the track."""

    def test_only_the_bridge_trials_count_from_the_mouth_of_the_bridge(self):
        import sys
        sys.path.insert(0, str(ROOT / 'tools/validation'))
        import cut_probe
        mouth = ',mouth=%d' % TRACK['marks']['bridge_entry']
        self.assertEqual(cut_probe.full_spec('machine_reign', 'speed=22'), 'speed=22,route=broken_bridge' + mouth)
        self.assertEqual(cut_probe.full_spec('machine_reign', 'speed=22,route=broken_bridge'), 'speed=22,route=broken_bridge' + mouth)
        for route in ('furnace_cut', 'maintenance_cut'):
            self.assertEqual(cut_probe.full_spec('machine_reign', 'speed=18,route=' + route), 'speed=18,route=' + route)
        self.assertEqual(cut_probe.full_spec('razorline_riot', 'speed=22'), 'speed=22')                    # the fixture's own route
        self.assertEqual(cut_probe.full_spec('cathedral_of_ash', 'speed=22'), 'speed=22,route=broken_gallery')


if __name__ == '__main__':
    unittest.main()
