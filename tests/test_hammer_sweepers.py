"""Sprint 6 T04-T11: the Hammer Sweepers, hazard H3 of Thunderforge. Where, when and what they do to a kart is proved on the real Lua (tests/thunderforge_sweepers.lua, tests/hazard_contract.lua); this file pins what a
driver sees: the hammer in the picture is the hammer that hits at every angle and lies in the plane of the road on the descent, the fan of light covers the ground it takes, the beacon is in sight on the approach, the
hot parts are a layer of their own, no puddle lies in a field and the barrier is closed beside the hammers, the rocks and the presses."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'tools/asset_import'), str(ROOT / 'tools/validation')]

from test_steam_vents import alphas, eye, hidden, vertices      # noqa: E402
from test_thunder_drop import triangles                         # noqa: E402
from track_geometry import geometry                             # noqa: E402
import expanded                                                 # noqa: E402

BASE = ROOT / 'game/worlds/metal/machine_reign'
TRACK = json.loads((BASE / 'track.json').read_text())
LIFE = {e['id']: e for e in json.loads((BASE / 'life.json').read_text())}
PTS = TRACK['points']
HAMMERS = [h for h in TRACK['timed_hazards'] if h['kind'] == 'sweep']
BEAMS = [h for h in TRACK['timed_hazards'] if h['kind'] in ('press', 'burst')]
KIT = 'assets/processed/metal/'
LAMP = 2.6                                                      # m over the road: the light of tf-beacon at scale 1.5


def mul(a, b):
    """Product of two quaternions (x, y, z, w)."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz


def about(axis, angle):
    q = [0.0, 0.0, 0.0, math.cos(angle / 2)]
    q[axis] = math.sin(angle / 2)
    return tuple(q)


def turned(q, v):
    x, y, z, _ = mul(mul(q, (*v, 0.0)), (-q[0], -q[1], -q[2], q[3]))
    return x, y, z


def shown(entry, points, angle=0.0):
    """Points of a life entry's model in the world, turned the way game/core/environment/life.lua does it: yaw, pitch, roll, then the swing about the model's own y."""
    q = mul(mul(about(1, entry['yaw']), about(0, entry.get('pitch', 0))), about(2, entry.get('roll', 0)))
    c = entry['environment_animation']
    if c.get('swing'):
        q = mul(q, about(1, angle * c.get('sign', 1)))
    k, o = entry.get('scale', 1), entry['position']
    return [tuple(o[i] + k * w[i] for i in range(3)) for w in (turned(q, p) for p in points)]


def frame(h, x, y, z):
    """World -> (metres forward of the hazard's node, metres to the left, metres over the grade of its segment)."""
    p, q = PTS[h['node'] - 1], PTS[h['node'] % len(PTS)]
    run = math.hypot(q['x'] - p['x'], q['z'] - p['z'])
    s, c = (q['x'] - p['x']) / run, (q['z'] - p['z']) / run
    f, left = (x - p['x']) * s + (z - p['z']) * c, (x - p['x']) * c - (z - p['z']) * s
    return f, left, y - p['y'] - (q['y'] - p['y']) * f / run


def arm(h, angle):
    """Python twin of gimmicks.sweep_state: the axis of the hub and the unit direction of the hammer."""
    a = angle + h['park']
    return h['along'], h['lateral'], math.cos(a) if h.get('ahead') else -math.cos(a), -h['side'] * math.sin(a)


class HammerSweepersTest(unittest.TestCase):
    def angles(self, h):
        return [h['open'] * k / 12 for k in range(13)]

    def test_the_hammer_in_the_picture_is_the_hammer_that_hits(self):
        self.assertEqual(2, len(HAMMERS))
        for h in HAMMERS:
            iron, heat = LIFE[h['id'] + '_iron'], LIFE[h['id'] + '_heat']
            self.assertEqual((iron['position'], iron['yaw'], iron.get('roll')), (heat['position'], heat['yaw'], heat.get('roll')), 'iron and heat are one hammer')
            for angle in self.angles(h):
                ox, oz, dx, dz = arm(h, angle)
                tip = 0
                for entry, asset in ((iron, 'tf-hammer-sweeper'), (heat, 'tf-sweeper-heat')):
                    for f, left, up in (frame(h, *w) for w in shown(entry, vertices(asset), angle)):
                        along, across = (f - ox) * dx + (left - oz) * dz, abs((f - ox) * dz - (left - oz) * dx)
                        self.assertLess(up, h['top'] + .02, 'a kart that clears `top` clears the model')
                        self.assertGreater(up, -.06, 'and no part of it dives into the road, on the descent either')
                        lean = .03 + .1 * up                                       # the hammer stands square on the grade of the descent, the solid is seen from straight above
                        solid = math.hypot(along, across) <= h['hub'] + lean or (0 <= along <= h['arm'] and across <= h['radius'] + lean) or math.hypot(along - h['arm'], across) <= h['head'] + .13 + lean
                        self.assertTrue(solid, '%s: a part of the model at %.2f / %.2f m is no part of the solid' % (h['id'], along, across))
                        tip = max(tip, along)
                self.assertAlmostEqual(h['arm'] + h['head'], tip, delta=.2, msg='and the solid is not longer than the model')

    def test_the_fan_covers_the_ground_the_hammer_takes(self):
        for h in HAMMERS:
            flat = [frame(h, *w) for w in shown(LIFE[h['id'] + '_warn'], vertices('tf-sweeper-warn'))]
            for f, left, up in flat:
                self.assertAlmostEqual(.055, up, delta=.05, msg='%s: the fan lies on the road, not in it' % h['id'])
            ox, oz, dx, dz = arm(h, 0)

            def turn(f, left):          # degrees from the parked line, + = over the road
                return math.degrees(math.atan2(-h['side'] * ((left - oz) * dx - (f - ox) * dz), (f - ox) * dx + (left - oz) * dz)) * (1 if h.get('ahead') else -1)
            rim = [(turn(f, left), math.hypot(f - ox, left - oz)) for f, left, _ in flat if math.hypot(f - ox, left - oz) > 8]
            self.assertAlmostEqual(h['arm'] + h['head'], max(r for _, r in rim), delta=.05, msg='its rim is the reach of the head')
            head = math.degrees(math.asin(h['head'] / h['arm']))
            self.assertAlmostEqual(math.degrees(h['open']) + head, max(a for a, _ in rim), delta=1, msg='it ends where the head ends')
            self.assertLessEqual(min(a for a, _ in rim), 1, 'and it begins where the hammer rests')

    def test_the_hot_parts_are_a_layer_of_their_own(self):
        self.assertNotIn(0.0, alphas('tf-hammer-sweeper'), 'nothing on the iron glows by itself: a parked hammer is cold')
        self.assertEqual({0.0}, alphas('tf-sweeper-heat'))
        self.assertEqual({0.0}, alphas('tf-sweeper-warn'))
        for asset, most in (('tf-hammer-sweeper', 1300), ('tf-sweeper-heat', 400), ('tf-sweeper-warn', 120)):
            self.assertLess(len(triangles(KIT + asset + '.glb')), most)
        for h in HAMMERS:
            self.assertTrue(LIFE[h['id'] + '_heat']['environment_animation']['lamp'] and not LIFE[h['id'] + '_iron']['environment_animation'].get('lamp'))

    def test_the_driver_sees_beacon_and_hammer_on_the_approach(self):
        solid = {}
        for h in HAMMERS:
            p = PTS[h['node'] - 1]
            near = []
            for item in TRACK['landmarks']:
                q = item['position']
                if item.get('asset') and math.hypot(q['x'] - p['x'], q['z'] - p['z']) < 90:
                    k, s, c = item.get('scale') or [1, 1, 1], math.sin(item['yaw']), math.cos(item['yaw'])
                    for t in solid.setdefault(item['asset'], triangles(item['asset'])):
                        near.append([(q['x'] + c * x * k[0] + s * z * k[2], q.get('y', 0) + y * k[1], q['z'] - s * x * k[0] + c * z * k[2]) for x, y, z in t])
            lamp = LIFE[h['id'] + '_beacon']['position']
            middle = shown(LIFE[h['id'] + '_iron'], [(h['arm'], 1.0, 0)], h['open'] / 2)[0]
            for back in (4, 6, 8, 10):
                a = eye(h['node'] - back)
                self.assertFalse(hidden(a, (lamp[0], lamp[1] - 0 + LAMP, lamp[2]), near), '%s: the beacon is hidden %d nodes before' % (h['id'], back))
                self.assertFalse(hidden(a, middle, near), '%s: the hammer is hidden %d nodes before' % (h['id'], back))

    def test_no_puddle_lies_in_a_field(self):
        puddles = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())['puddles']['machine_reign']
        self.assertGreaterEqual(len(puddles), 8)
        for h in HAMMERS:
            self.assertGreaterEqual(min(abs(p['node'] - h['node']) for p in puddles), 5, h['id'])

    def test_the_barrier_is_closed_beside_hammers_rocks_and_presses(self):
        """tools/blender/metal_props.piston_mouths leaves out every barrier module within 3.4 m of a press or a burst; close_barrier brings each one back at its place."""
        closed = [m for m in TRACK['landmarks'] if m['id'].startswith('coil_barrier')]
        n = len(PTS)
        for h in BEAMS:
            p, q = PTS[h['node'] - 1], PTS[h['node'] % n]
            yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
            edge = p.get('width', TRACK['width']) / 2 + p.get('shoulder', TRACK['shoulder'])
            mx, mz = p['x'] + math.cos(yaw) * h['side'] * edge, p['z'] - math.sin(yaw) * h['side'] * edge
            gaps = 0
            for x, _, z, _, _, length, turn, pitch in geometry(TRACK)[1]:
                count = max(1, math.ceil(length / 6.75))
                for j in range(count):
                    along = ((j + .5) * length / count - length / 2) * (math.cos(pitch) if pitch else 1)
                    px, pz = x + math.sin(turn) * along, z + math.cos(turn) * along
                    if math.hypot(px - mx, pz - mz) < 3.4:
                        gaps += 1
                        self.assertTrue(any(math.hypot(m['position']['x'] - px, m['position']['z'] - pz) < .05 for m in closed), '%s: no barrier at %.1f / %.1f' % (h['id'], px, pz))
            self.assertGreater(gaps, 0, h['id'])

    def test_the_fairness_gate_finds_a_bad_hammer(self):
        import copy

        def errors(**change):
            track = copy.deepcopy(TRACK)
            next(h for h in track['timed_hazards'] if h['id'] == 'hammer_sweeper_2').update(change)
            return ' '.join(expanded.check(track))
        self.assertEqual('', errors())
        h = HAMMERS[1]
        self.assertIn('stay on the shoulder', errors(park=h['park'] + .1, open=h['open'] - .1))
        self.assertIn('a kart must fit', errors(park=h['park'] - .1, open=h['open'] + .1))
        self.assertIn('does not match the swept arc', errors(head=1.0))
        self.assertIn('during the warning', errors(creep=.1))
        self.assertIn('at least 1.0 s', errors(telegraph=.5))
        self.assertIn('does not cover the swept arc', errors(length=7.0))
        self.assertIn('at most half', errors(extended=2.5))
        self.assertNotEqual('', errors(ahead=False), 'a hammer that lies behind its hub in this bend crosses the wall or the asphalt')

    def test_the_modules_are_registered(self):
        catalog = json.loads((ROOT / 'assets/presentation.json').read_text())
        licence = json.loads((ROOT / 'assets/licenses/registry.json').read_text())['local_assets']
        text = json.dumps([e for e in licence if e['id'] == 'thunderforge-hammer-sweepers-t04-t11'])
        for name in ('tf-hammer-sweeper', 'tf-sweeper-heat', 'tf-sweeper-warn'):
            self.assertEqual('machine_reign', catalog[name]['track'])
            self.assertIn(name, text)


if __name__ == '__main__':
    unittest.main()
