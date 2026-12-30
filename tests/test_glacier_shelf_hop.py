"""Sprint 6 F05-T08: the Glacier Shelf Hop, jump J2 of the Frostfire Run (ramp id `valhalla_risk` on the summit): a crevasse cut into the road from the driver's left, jumped from the narrow ramp on
the inside lane. The flight itself is driven with a gamepad in the engine (18 m/s falls short, 19 m/s clears it, no lift at the landing) and in tests/frostfire_circuit.lua; this file pins what keeps
the jump optional and honest: the free lane beside it, the closed rail, the wall under the landing edge, a free flight, and paint where the karts come down."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'tools/asset_import')]
from test_thunder_drop import triangles                         # noqa: E402
import track_geometry                                           # noqa: E402

TRACK = json.loads((ROOT / 'game/worlds/metal/frostfire_run/track.json').read_text())
POINTS = TRACK['points']
RAMPS = {r['id']: r for r in TRACK['ramps']}
RISK, SAFE = RAMPS['valhalla_risk'], RAMPS['valhalla_normal']
ZONES = {z['ramp']: z for z in TRACK['landing_zones']}
GAP = TRACK['deck_gaps'][0]
ITEMS = {m['id']: m for m in TRACK['landmarks']}
FOOT, LIP = POINTS[RISK['node'] - 1], POINTS[RISK['node']]
YAW = math.atan2(LIP['x'] - FOOT['x'], LIP['z'] - FOOT['z'])
KART, RIDE = .85, .28                                          # the collision sphere of a kart, its middle over the road
GRAVITY, IMPULSE = 9.81 * 1.65, RISK['impulse']
CLEARS = 19.0                                                  # m/s: measured with a gamepad in the engine, 18 falls short


def frame(x, z):
    """(metres behind the lip of the risk ramp, metres to the driver's left of the middle of the road there)."""
    dx, dz = x - LIP['x'], z - LIP['z']
    return dx * math.sin(YAW) + dz * math.cos(YAW), dx * math.cos(YAW) - dz * math.sin(YAW)


def placed(item):
    """The triangles of a landmark as (metres behind the lip, metres over the summit deck, metres to the left)."""
    s, c, p = math.sin(item['yaw']), math.cos(item['yaw']), item['position']
    out = []
    for t in triangles(item['asset']):
        row = []
        for x, y, z in t:
            a, b = frame(p['x'] + c * x + s * z, p['z'] - s * x + c * z)
            row.append((a, p['y'] + y - LIP['y'], b))
        out.append(row)
    return out


def road(x, z):
    """(height of the road over the summit deck, metres to the left of its middle line) at a place."""
    best = None
    for a, b in zip(POINTS[276:300], POINTS[277:301]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = min(1.0, max(0.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
        d = math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u)
        if best is None or d < best[0]:
            h = math.atan2(dx, dz)
            best = (d, a['y'] + (b['y'] - a['y']) * u - LIP['y'], (x - a['x']) * math.cos(h) - (z - a['z']) * math.sin(h))
    return best[1:]


def wall(piece):
    """The four corners (metres behind the lip, metres to the left), bottom and top of a wall of the crevasse."""
    x, y, z, w, h, d, yaw, _ = piece
    s, c = math.sin(yaw), math.cos(yaw)
    return [frame(x + c * i * w / 2 + s * j * d / 2, z - s * i * w / 2 + c * j * d / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], y - h / 2 - LIP['y'], y + h / 2 - LIP['y']


class GlacierShelfHop(unittest.TestCase):
    def setUp(self):
        self.parts = track_geometry.deck_gap_parts(TRACK)
        self.corners, _, self.top = wall(self.parts['ends'][1])

    def landing_edge(self, left):
        """Metres behind the lip where the face of the landing wall stands, `left` metres beside the middle of the road at the lip (the edge runs across at an angle: the road bends there)."""
        (a, u), (b, v) = sorted(self.corners)[:2]
        return a + (b - a) * (left - u) / (v - u)

    def test_a_jump_of_its_own(self):
        self.assertEqual(len(TRACK['deck_gaps']), 1)
        self.assertEqual((GAP['ramp'], GAP['side'], GAP['built']), ('valhalla_risk', 1, 'kit'))
        self.assertEqual((RISK['node'], SAFE['node'], GAP['from_node']), (283, 283, 284))
        leap = next(r for r in TRACK['shortcuts'] if r['id'] == 'hellfire_leap')
        self.assertGreater(min(math.dist((p['x'], p['z']), (LIP['x'], LIP['z'])) for p in leap['points']), 300, 'J1 is somewhere else')
        self.assertLess(RISK['width'], SAFE['width'], 'J2 asks for a clean lane')
        self.assertIsNone(RISK.get('route'), 'it is a lane of the road, no shortcut')

    def test_the_regular_road_goes_on_beside_it(self):
        free = SAFE['offset'] + SAFE['width'] / 2, RISK['offset'] - RISK['width'] / 2
        self.assertEqual(free, (-2.0, 7.0), 'nine metres of flat road between the ramps')
        self.assertEqual(GAP['inner'], free[1], 'the crevasse is not wider than the ramp in front of it')
        self.assertGreaterEqual(LIP['width'] / 2 + GAP['inner'], 19, 'the road beside the crevasse')
        gates = [c['node'] for c in TRACK['checkpoints']]
        self.assertFalse([g for g in gates if RISK['node'] < g <= GAP['to_node'] + 4], 'the gate at the foot of the ramps counts for every lane, the next one stands behind the landing')
        mouth = [r['id'] for r in TRACK['shortcuts'] if RISK['node'] - 12 < r['node'] < GAP['to_node'] + 4]
        self.assertFalse(mouth, 'no other decision at the same place')

    def test_the_rail_closes_the_free_lane(self):
        rails = [wall(p) for p in self.parts['rail']]
        s = 0.0
        while s < self.landing_edge(GAP['inner']):
            here = [w for w in rails if min(a for a, _ in w[0]) <= s <= max(a for a, _ in w[0])]
            self.assertTrue(here, f'open edge {s:.1f} m behind the lip')
            self.assertGreater(max(w[2] for w in here), .95, 'as high as a barrier')
            s += .5
        for part in ('rail', 'under', 'ends'):
            for p in self.parts[part]:
                self.assertAlmostEqual(p[1] - p[4] / 2, GAP['floor'], places=2, msg='every wall stands on the floor of the crevasse')

    def test_whoever_falls_lands_on_a_floor(self):
        floor = track_geometry.deck_gap_floor(TRACK)
        for s in range(1, 27):
            for left in (8.4, 10, 12, 14.5):
                x, z = LIP['x'] + math.sin(YAW) * s + math.cos(YAW) * left, LIP['z'] + math.cos(YAW) * s - math.sin(YAW) * left
                inside = [f for f in floor if abs((x - f[0]) * math.cos(f[6]) - (z - f[2]) * math.sin(f[6])) <= f[3] / 2 and abs((x - f[0]) * math.sin(f[6]) + (z - f[2]) * math.cos(f[6])) <= f[5] / 2]
                self.assertTrue(inside, f'no floor {s} m behind the lip, {left} m to the left')
                self.assertAlmostEqual(max(f[1] + f[4] / 2 for f in inside), GAP['floor'], places=2)
        self.assertGreater(LIP['y'] - GAP['floor'], 3, 'the watchdog calls it off the road')

    def test_nobody_is_lifted_onto_the_landing(self):
        """The ground rule of kart/controller.lua puts a kart up to 1.28 m higher when it reaches the deck below its edge; the wall under the edge stops it first."""
        self.assertAlmostEqual(self.top, POINTS[GAP['to_node'] - 1]['y'] - LIP['y'] - GAP['abutment']['below'], places=2)
        deck = POINTS[GAP['to_node'] - 1]['y'] - LIP['y']
        for left in (RISK['offset'] - 1, RISK['offset'], RISK['offset'] + 1.5):
            face, dt = self.landing_edge(left), 1 / 60
            for speed in [k / 10 for k in range(100, 331)]:
                for phase in range(4):
                    s, y, vy = -.85 + phase / 4 * speed * dt, RISK['height'] + RIDE, IMPULSE
                    lift = None
                    while y > GAP['floor'] - LIP['y'] + RIDE:
                        vy -= GRAVITY * dt; y += vy * dt; s += speed * dt
                        dx, dy = s - max(s, face), y - min(y, self.top)
                        if math.hypot(dx, dy) < KART and s < face:
                            break                                           # the wall has it
                        if s >= face - .12 and vy <= 0 and y <= deck + RIDE:
                            lift = deck + RIDE - y; break
                    if lift is not None:
                        self.assertLess(lift, .3 + abs(vy) * dt, f'{speed} m/s is lifted at {left} m')
                    if speed >= CLEARS + 1:
                        self.assertIsNotNone(lift, f'{speed} m/s clears it at {left} m')
        self.assertGreaterEqual(RISK['ai_hint']['min_speed'], CLEARS + 1, 'the AI jumps with a margin')

    def test_nothing_hangs_in_the_flight(self):
        """The body of a kart and its camera (up to 9 m over the deck) fly between 7.5 and 12.5 m to the left."""
        near = [name for name, item in ITEMS.items() if item.get('asset') and math.hypot(item['position']['x'] - LIP['x'], item['position']['z'] - LIP['z']) < 70]
        self.assertGreater(len(near), 20)
        for name in near:                                                          # everything that stands there: a pennant line of the old summit hung 8.2 m over the road
            for t in placed(ITEMS[name]):
                for s, y, left in t:
                    if 7.6 < left < 12.4 and -RISK['length'] - .2 < s < 0:
                        self.assertTrue(y < .1 or y > 7.0, f'{name} stands {y:.1f} m over the ramp')
                    if 8.7 < left < 12.4 and 0 < s < 45:                      # the rail beside it follows the bend and ends at 8.5 m
                        self.assertLess(y, .1, f'{name} stands in the flight, {s:.1f} m behind the lip')

    def test_the_free_lane_is_free(self):
        for name in ('hop_crevasse_1', 'hop_glacier_1', 'hop_sign_1', 'landing_mark_1', 'landing_mark_2'):
            for t in placed(ITEMS[name]):
                for s, y, left in t:
                    if -30 < s < 27 and -11.5 < left < 6.9:
                        self.assertTrue(y < .1 or y > 7.0, f'{name} stands on the road {s:.1f} m behind the lip, {left:.1f} m to the left')

    def test_the_paint_lies_on_the_road_where_karts_come_down(self):
        for name, ramp in (('landing_mark_1', RISK), ('landing_mark_2', SAFE)):
            tris = placed(ITEMS[name])
            for t in tris:
                for s, y, left in t:
                    x, z = LIP['x'] + math.sin(YAW) * s + math.cos(YAW) * left, LIP['z'] + math.cos(YAW) * s - math.sin(YAW) * left
                    h, side = road(x, z)
                    self.assertTrue(.02 < y - h < .12, f'{name}: {y - h:.3f} m over the road {s:.1f} m behind the lip')
                    self.assertLess(abs(side), 12.75, f'{name} lies beside the road')
            zone, lip = ZONES[ramp['id']], ramp['length'] / 2
            behind = [p for t in tris for p in t if p[0] > 10]
            self.assertLess(min(p[0] for p in behind), zone['start'] - 5 + 1, f'{name} begins where the zone begins')
            for p in behind:
                self.assertLess(abs(p[2] - zone['offset']), zone['width'] / 2 + 1.1, f'{name} lies in the zone')
            self.assertGreater(lip, 4)
        self.assertGreater(ZONES['valhalla_risk']['start'] - 5, self.landing_edge(RISK['offset']) + .5, 'the zone that pays begins behind the edge')

    def test_the_kit(self):
        licences = (ROOT / 'assets/licenses/registry.json').read_text()
        readme = (ROOT / 'assets/blender/metal/README.md').read_text()
        for name in ('ff-shelf-crevasse', 'ff-shelf-glacier', 'ff-sign-hop', 'ff-landing-frost', 'ff-landing-safe'):
            self.assertIn(name, licences, 'its licence entry')
            self.assertIn(name, readme, 'its entry in the kit list')
        self.assertIn('ff-shelf-crevasse', (ROOT / 'game/worlds/metal/frostfire_run/overlay.lua').read_text(), 'its light')


if __name__ == '__main__':
    unittest.main()
