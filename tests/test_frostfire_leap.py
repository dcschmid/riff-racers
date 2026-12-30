"""Sprint 6 F05-T07: the Frostfire Leap, jump J1 of the Frostfire Run (ramp id `leap_kicker` on the route `hellfire_leap`). The flight itself is driven in the engine (tools/validation/cut_probe.py:
short_18, short_20, clear_21_4, clear_22 and the lift at the touch-down) and in tests/frostfire_cuts.lua; this file pins what makes it honest: a ramp a driver can see, a landing that catches or stops
a kart but never lifts it, and parapets that keep a kart on the deck."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_thunder_drop import triangles                         # noqa: E402

TRACK = json.loads((ROOT / 'game/worlds/metal/frostfire_run/track.json').read_text())
ROUTE = next(r for r in TRACK['shortcuts'] if r['id'] == 'hellfire_leap')
KICKER = next(r for r in TRACK['ramps'] if r['id'] == 'leap_kicker')
ITEMS = {m['id']: m for m in TRACK['landmarks']}
TAKEOFF, LANDING = ITEMS['leap_ruin_1'], ITEMS['leap_ruin_2']
RAILS = [m for m in TRACK['landmarks'] if '/ff-leap-rail' in m['asset']]
AIR = [i for i, p in enumerate(ROUTE['points']) if p.get('air')]
FOOT, LIP, EDGE, END = (ROUTE['points'][i] for i in (AIR[0], AIR[-1], AIR[-1] + 1, AIR[-1] + 2))
DECK = EDGE['y']
KART, RIDE = .85, .28                                          # the collision sphere of a kart, its middle over the road (kart.collisionobject, kart/tuning.lua)
GRAVITY, IMPULSE, LIP_S, LIP_Y = 9.81 * 1.65, 10.5, 76.5, 2.70  # the first tick in the air as the engine drives it (middle of the kart, height over the deck plane)
SURFACE_AHEAD = .2                                             # the road surface starts this far in front of the first route point of the platform (measured in the engine)
FLUSH = 29.48                                                  # from the fork to the third point of the route, along the chord (cuts.LEAP)
RECOVERY = .9                                                  # kart/tuning.lua: what a contact leaves of the speed


def chord(x, z):
    """(metres from the fork, metres to the driver's right) on the straight from the fork to the merge."""
    a, b = ROUTE['points'][2], ROUTE['points'][-1]                 # the third point lies on the deck, FLUSH metres behind the fork; the first two bring a driver over from the straight (Sprint 6 F05-T15)
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = x - a['x'], z - a['z']
    return FLUSH + dx * math.sin(h) + dz * math.cos(h), -(dx * math.cos(h) - dz * math.sin(h))


def world(item, x, y, z):
    s, c, p, k = math.sin(item['yaw']), math.cos(item['yaw']), item['position'], item.get('scale') or [1, 1, 1]
    x, y, z = x * k[0], y * k[1], z * k[2]
    along, right = chord(p['x'] + c * x + s * z, p['z'] - s * x + c * z)
    return along, p['y'] + y - DECK, right


def placed(item):
    """The triangles of a landmark as (metres from the fork, metres over the deck plane, metres to the right)."""
    return [[world(item, *v) for v in t] for t in triangles(item['asset'])]


def wall(item, box):
    """(from s, to s, from v, to v, bottom, top) of a collision box; a box is placed in metres, only its yaw follows the landmark."""
    s, c, p, q, w = math.sin(item['yaw']), math.cos(item['yaw']), item['position'], box['position'], box['size']
    pts = [chord(p['x'] + c * (q['x'] + i * w[0] / 2) + s * (q['z'] + j * w[2] / 2), p['z'] - s * (q['x'] + i * w[0] / 2) + c * (q['z'] + j * w[2] / 2)) for i in (-1, 1) for j in (-1, 1)]
    y = p['y'] + q['y'] - DECK
    return min(a for a, _ in pts), max(a for a, _ in pts), min(b for _, b in pts), max(b for _, b in pts), y - w[1] / 2, y + w[1] / 2


class FrostfireLeap(unittest.TestCase):
    def setUp(self):
        self.foot_mid, self.lip, self.edge, self.end = (chord(p['x'], p['z'])[0] for p in (FOOT, LIP, EDGE, END))
        self.foot = self.lip - KICKER['length']
        self.box = wall(LANDING, LANDING['collision_boxes'][0])

    def plank(self, s):
        """Height of the ramp plank over the deck."""
        return max(0.0, (s - self.foot) / KICKER['length'] * KICKER['height'])

    def test_one_optional_jump_with_its_own_name(self):
        self.assertEqual([r['id'] for r in TRACK['ramps'] if r.get('route')], ['leap_kicker'])
        self.assertEqual((ROUTE['name'], ROUTE['label']), ('FROSTFIRE LEAP', 'FROSTFIRE LEAP'))
        self.assertEqual((KICKER['route'], KICKER['impulse'], KICKER['height'], KICKER['length']), ('hellfire_leap', 10.5, 2.6, 12.0), 'the take-off is the old one')
        self.assertAlmostEqual(self.edge - self.lip, 30, places=1)
        self.assertGreater(self.end - self.edge, 19, 'the landing field')
        self.assertEqual(END['y'], DECK, 'it is flat')
        gates = [c['node'] for c in TRACK['checkpoints']]
        self.assertFalse([g for g in gates if ROUTE['node'] <= g <= ROUTE['exit_node']], 'no gate of the lap lies beside the jump: the loop is always the other way')
        pit = TRACK['pitlane']['points']
        self.assertGreater(min(math.dist((p['x'], p['z']), (q['x'], q['z'])) for p in pit for q in ROUTE['points']), 100, 'the pit lane is elsewhere')

    def test_the_abutment_fills_the_front_of_the_platform(self):
        s0, s1, v0, v1, bottom, top = self.box
        self.assertAlmostEqual(s0, self.edge + .12, delta=.03, msg='its face')
        self.assertAlmostEqual(top, -.2, places=2, msg='a kart on the deck rolls over it')
        self.assertAlmostEqual(bottom + DECK, 0, places=1, msg='it reaches the ground under the lava')
        self.assertLess(v0, -ROUTE['width'] / 2)
        self.assertGreater(v1, ROUTE['width'] / 2)

    def flight(self, speed, phase):
        """Tick by tick as kart/controller.lua does it: ('lands', metres the ground model lifts the kart, speed left) or ('falls', 0, speed left)."""
        face, back, top = self.box[0], self.box[1], self.box[5]
        dt = 1 / 60
        s, y, vy, v = LIP_S + phase * speed * dt, LIP_Y + phase * speed * dt * KICKER['height'] / KICKER['length'], IMPULSE, speed
        while y > RIDE - DECK:
            vy -= GRAVITY * dt
            y += vy * dt
            s += v * dt
            dx, dy = s - min(max(s, face), back), y - min(y, top)
            reach = math.hypot(dx, dy)
            if reach < KART:
                nx, depth = (dx / reach, KART - reach) if reach > 1e-6 else (-1, s - face + KART)
                s += nx * depth
                if v * nx < 0:
                    v = (v - nx * nx * v) * RECOVERY
            if s >= self.edge - SURFACE_AHEAD and vy <= 0 and -1 <= y <= RIDE + .65:
                return 'lands', max(0.0, RIDE - y), v
        self.assertLess(s, face, 'a kart that is too low never gets into the platform')
        return 'falls', 0.0, v

    def test_nobody_is_lifted_onto_the_landing(self):
        """With the edge at 110 m and no wall a kart with 21 m/s was put 1.19 m higher in one tick, a slower one flew through the masonry."""
        for speed in [k / 20 for k in range(200, 661)]:
            for phase in range(5):
                kind, lift, left = self.flight(speed, phase / 5)
                self.assertLess(lift, .3, f'{speed} m/s is lifted')
                if speed <= 20:
                    self.assertEqual(kind, 'falls', f'{speed} m/s is too slow')
                if speed >= 21.5:
                    self.assertEqual((kind, left), ('lands', speed), f'{speed} m/s lands without touching anything')
        self.assertGreater(ROUTE['ai_min_speed'], 22, 'the AI jumps with a margin')
        for speed in (22, 24, 25):
            self.assertEqual(self.flight(speed, 0)[1], 0, f'{speed} m/s comes down onto the field, not up to it')
        fall = (IMPULSE + math.sqrt(IMPULSE ** 2 + 2 * GRAVITY * (LIP_Y - RIDE))) / GRAVITY
        self.assertLess(LIP_S + 33 * fall + 1, chord(ROUTE['points'][-1]['x'], ROUTE['points'][-1]['z'])[0], 'the platform catches a boosted kart')

    def test_a_blind_trial_starts_on_the_line_of_the_run_up(self):
        """F05-T15: the route begins with a lead that bends into the run-up. The blind trials of the engine probe start FLUSH metres before the run-up on its own line, the steered ones drive the lead."""
        sys.path.insert(0, str(ROOT / 'tools/validation'))
        import cut_probe
        self.assertEqual(cut_probe.RUNUPS['frostfire_run', 'hellfire_leap'], FLUSH)
        for name, (spec, _) in cut_probe.SCENARIOS.items():
            spec = cut_probe.OVERRIDE.get(('frostfire_run', name), (spec,))[0]
            self.assertEqual(f'runup={FLUSH}' in cut_probe.full_spec('frostfire_run', spec), 'blind=' in spec, name)
            self.assertNotIn('runup', cut_probe.full_spec('cathedral_of_ash', spec), name)

    def test_the_ramp_is_in_sight(self):
        """The masonry of the old take-off stood 2.3 m high and level across the lane, from 3.5 m before the ramp to its lip: a wall the karts drove through."""
        for item in (TAKEOFF, LANDING, ITEMS['leap_gate_1'], *RAILS, *(m for k, m in ITEMS.items() if k.startswith('leap_marker'))):
            for t in placed(item):
                a, b = min(p[0] for p in t), max(p[0] for p in t)
                left, right = min(p[2] for p in t), max(p[2] for p in t)
                half = 3.4 if self.foot - .5 < (a + b) / 2 < self.lip + .1 else 4.1      # the plank, the deck between its parapets
                if right < -half or left > half:
                    continue
                for s, y, v in t:
                    if abs(v) < half and y < 10:                                         # the beam of the gate hangs higher
                        over = self.plank(s) if s < self.lip + .1 else 0.0
                        self.assertLess(y, over + .11, f"{item['id']} stands {y - over:.2f} m over the lane at s {s:.1f}, v {v:.1f}")

    def test_the_parapets_keep_a_kart_on_the_deck(self):
        walls = [wall(m, b) for m in RAILS for b in m['collision_boxes']]
        self.assertEqual(len(walls), len(RAILS))
        for side, spans in ((1, ((19, self.lip - .3), (self.edge, 133))), (-1, ((35, self.lip - .3), (self.edge, 116.5)))):
            for lo, hi in spans:
                s = lo
                while s < hi:
                    here = [w for w in walls if w[0] <= s <= w[1] and (w[2] + w[3]) * side > 0]
                    self.assertTrue(here, f'open edge at s {s:.1f}, side {side}')
                    on_ramp = self.foot < s < self.lip
                    for w in here:
                        inner = min(abs(w[2]), abs(w[3]))
                        self.assertGreater(inner, KICKER['width'] / 2 + .75 if s < self.edge else 4.6, 'the lane stays free')
                        self.assertLess(inner, 5.4, 'no gap between the deck and the parapet')
                    if 37 < s < self.lip:
                        self.assertLess(min(min(abs(w[2]), abs(w[3])) for w in here) - KART, KICKER['width'] / 2, 'the middle of a kart stays in front of the plank')
                    if on_ramp:
                        self.assertGreater(max(w[5] for w in here), self.plank(s) + .6, 'the parapet climbs with the ramp')
                    s += .5

    def test_no_wall_closes_in_slowly(self):
        """Every tick of contact costs a tenth of the speed: along a funnel of 8 m a kart with 22 m/s came to a stand."""
        slope = {}
        for m in RAILS:
            b = m['collision_boxes'][0]
            (s0, _, v0), (s1, _, v1) = (world(dict(m, scale=None), 0, 0, k * b['size'][2] / 2) for k in (-1, 1))
            if abs(v1 - v0) / abs(s1 - s0) > .005:
                slope[m['id']] = abs(s1 - s0)
        self.assertEqual(len(slope), 4, 'one funnel at the head of each run')
        self.assertLess(max(slope.values()), 2.5)

    def test_what_a_driver_aims_at(self):
        colours = (ROOT / 'game/worlds/metal/frostfire_run/overlay.lua').read_text()
        licences = (ROOT / 'assets/licenses/registry.json').read_text()
        for name in ('ff-leap-takeoff', 'ff-leap-landing'):
            self.assertIn(name, colours, 'its light')
        for name in ('ff-leap-takeoff', 'ff-leap-landing', 'ff-leap-rail', 'ff-leap-rail-frost', 'ff-leap-gate', 'ff-sign-leap'):
            self.assertIn(name, licences, 'its licence entry')
        paint = [t for t in placed(LANDING) if all(0 < p[1] < .11 and abs(p[2]) < 4 for p in t)]
        self.assertGreater(len(paint), 10, 'a painted field')
        self.assertLess(min(p[0] for t in paint for p in t), self.edge + 1, 'it begins at the edge')
        self.assertGreater(max(p[0] for t in paint for p in t), self.edge + 10, 'and covers the place where a normal kart comes down (109 to 113 m)')
        crystals = [p for t in placed(LANDING) for p in t if p[1] > 1]
        self.assertTrue(crystals and all(abs(p[2]) > 5.6 for p in crystals), 'the ice beside the edge stands outside of the parapets')


if __name__ == '__main__':
    unittest.main()
