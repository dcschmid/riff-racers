"""Sprint 6 F05-T10: the Ice Bridge Winds, hazard H2 of Frostfire Run. Where, when and what they do to a kart is proved on the real Lua (tests/frostfire_winds.lua, tests/hazard_contract.lua); this file pins what a driver
sees: painted ice, lamps and kerb cover exactly the half of the deck that is meant, the snow (game/render/spindrift.vp, recomputed here from the mesh and the constants of the shader) runs over that half while it warns
and blows and never over the calm half, the arrows hang over the deck and point the way the wind carries, no mast stands on the deck, and the validator rejects a wind that leaves no calm lane."""
import copy
import json
import math
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/asset_import'), str(ROOT / 'tools/validation')]

import expanded                                                 # noqa: E402
import weather_volumes                                          # noqa: E402

BASE = ROOT / 'game/worlds/metal/frostfire_run'
TRACK = json.loads((BASE / 'track.json').read_text())
LIFE = {e['id']: e for e in json.loads((BASE / 'life.json').read_text())}
WIND = next(h for h in TRACK['timed_hazards'] if h.get('cue') == 'icewind')
ROUTE = next(r for r in TRACK['shortcuts'] if r['id'] == 'high_road')
PLACED = {l['id']: l for l in TRACK['landmarks']}
HALF = ROUTE['width'] / 2
MOUTH = 14.0                                       # from the fork to the end of the mouth, the fourth point of the route (cuts.HIGH)
LEAD = MOUTH - sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(ROUTE['points'][:3], ROUTE['points'][1:4]))          # the route begins that far before its fork (Sprint 6 F05-T15)
VP = (ROOT / 'game/render/spindrift.vp').read_text()
V = {n: float(v) for n, v in re.findall(r'const float (\w+) = ([\d.]+);', VP)}
BEGIN = WIND['period'] - WIND['strike'] - WIND['extended'] - WIND['retract']
END = BEGIN + WIND['strike'] + WIND['extended']


def attribute(name, key):
    data = (ROOT / 'assets/processed/metal' / (name + '.glb')).read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    doc, blob = json.loads(data[20:20 + n]), data[28 + n:]
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            a = doc['accessors'][primitive['attributes'][key]]
            view = doc['bufferViews'][a['bufferView']]
            width = {'VEC3': 3, 'VEC4': 4}[a['type']]
            code, scale = {5126: ('f', 1), 5123: ('H', 65535), 5121: ('B', 255)}[a['componentType']]
            step = view.get('byteStride') or struct.calcsize(code) * width
            at = view.get('byteOffset', 0) + a.get('byteOffset', 0)
            for i in range(a['count']):
                yield tuple(v / scale for v in struct.unpack_from('<%d%s' % (width, code), blob, at + i * step))


def on_deck(x, z):
    """(metres along the High Road from its fork, metres to the left of its middle)."""
    best, run = None, LEAD
    for a, b in zip(ROUTE['points'], ROUTE['points'][1:]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        l = math.hypot(dx, dz)
        u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / l ** 2))
        ex, ez = x - a['x'] - dx * u, z - a['z'] - dz * u
        if best is None or ex * ex + ez * ez < best[0]:
            best = (ex * ex + ez * ez, run + u * l, (ex * dz - ez * dx) / l)
        run += l
    return best[1], best[2]


def spot(e):
    p = e['position']
    return (p['x'], p['y'], p['z']) if isinstance(p, dict) else tuple(p)


def fract(x):
    return x - math.floor(x)


def mix(a, b, t):
    return a + (b - a) * t


def smooth(low, high, x):
    t = max(0, min(1, (x - low) / (high - low)))
    return t * t * (3 - 2 * t)


def flakes(clock):
    """The flakes at a moment of the cycle as spindrift.vp places them: (x to the lee, y over the deck, z along it, alpha, half length, is it a snake)."""
    places, _, randoms, _ = weather_volumes.spindrift(20261228)
    out = []
    for i in range(8, len(places), 4):                                                  # the first two quads only span the culling box
        (px, py, pz), (r1, r2, r3, r4) = places[i], randoms[i]
        snake, cloud = py < .05, py >= .05 and r2 < .2
        born = mix(BEGIN - WIND['telegraph'], BEGIN, r1) if snake else BEGIN - V['LEAD'] + r1 * (END - BEGIN + V['LEAD'])
        cycles = (3 * WIND['period'] + clock - born) / WIND['period']
        age, turn = fract(cycles) * WIND['period'], fract(math.floor(cycles) * .618 + r3)
        speed = mix(V['CREEP_MIN'], V['CREEP_MAX'], r2) if snake else mix(V['FAST_MIN'], V['FAST_MAX'], r4) * (.72 if cloud else 1)
        life = (4.6 if snake else V['WAY']) / speed
        if age >= life:
            continue
        k, x = age / life, px + speed * age
        over = max(0, x - V['EDGE'])
        y = .07 if snake else max(.22, mix(py, py * .55 + .10, smooth(0, .45, k)))
        alpha = .62 * smooth(0, .25, k) * (1 - smooth(.65, 1, k)) if snake else (.5 if cloud else .85) * smooth(-.4, .9, x) * (1 - smooth(.6, 1, k))
        out.append((x, y - (.62 if snake else .11) * over * over, pz + (turn - .5) * .8, alpha, mix(.45, .95, r3) if snake else mix(.55, 1.25, r3) * (.75 if cloud else 1), snake))
    return out


class BridgeWinds(unittest.TestCase):
    def test_the_field_is_the_lee_half_of_the_climb(self):
        s, v = on_deck(WIND['x'], WIND['z'])
        self.assertGreaterEqual(v - WIND['width'] / 2, .39, 'the middle line and everything to its right is calm')
        self.assertLessEqual(v + WIND['width'] / 2, HALF + .01)
        self.assertTrue(53.6 < s - WIND['length'] / 2 and s + WIND['length'] / 2 < 67.6, 'on the straight climb, ten metres before the deck turns at its crest')
        self.assertNotIn('silent', WIND, 'the gust speaks for itself (ambience.lua, cue set `gust`)')

    def test_the_rise_leads_into_the_strike(self):          # the warning sound must still be there when the blow starts, and be over soon after
        recipes = {r.get('voice'): r for r in json.loads((ROOT / 'assets/audio/recipes.json').read_text())}
        self.assertTrue(.1 < recipes['gust_rise']['duration'] - WIND['telegraph'] < .4)
        self.assertGreater(recipes['gust_blow']['duration'], WIND['strike'] + WIND['extended'] + WIND['retract'], 'it blows as long as it pushes')

    def test_paint_and_lamps_lie_where_the_wind_blows(self):
        field = PLACED['wind_field_1']
        x, _, z = spot(field)
        self.assertAlmostEqual(on_deck(x, z)[1], 0, delta=.05, msg='the module stands on the middle of the deck')
        self.assertAlmostEqual(on_deck(x, z)[0], on_deck(WIND['x'], WIND['z'])[0], delta=.05)
        self.assertAlmostEqual(math.remainder(field['yaw'] - WIND['yaw'], math.tau), 0, places=3)
        flat = [p for p in attribute('ff-wind-field', 'POSITION') if abs(p[0]) < 3.2]
        self.assertGreaterEqual(min(p[0] for p in flat), .3, 'no paint on the calm half')
        self.assertLessEqual(max(p[1] for p in flat), .06, 'a kart drives over it without a step')
        self.assertGreaterEqual(min(p[1] for p in flat), .01, 'above the planks, no flicker')
        self.assertAlmostEqual(max(p[2] for p in flat) - min(p[2] for p in flat), WIND['length'], delta=.7)
        self.assertTrue(all(c[3] < .02 for c in attribute('ff-wind-edge', 'COLOR_0')), 'the kerb light is light')
        self.assertGreater(min(p[0] for p in attribute('ff-wind-edge', 'POSITION')), 3.3, 'and lies on the lee kerb')
        self.assertEqual(spot(LIFE['bridge_wind_edge']), spot(field))
        self.assertEqual(spot(LIFE['bridge_wind_snow']), spot(field))
        self.assertTrue(any(.7 < c[3] < .8 for c in attribute('ff-wind-field', 'COLOR_0')), 'paint without snow (alpha .75, render/lowpoly.fp)')

    def test_the_snow_warns_blows_and_is_gone_and_leaves_the_calm_half_free(self):
        seen = lambda t: [f for f in flakes(t) if f[3] > .05]
        self.assertEqual(seen(BEGIN - WIND['telegraph'] - .05), [], 'nothing moves over a calm deck')
        warn, live = seen(BEGIN - .5), seen(BEGIN + WIND['strike'] + .3)
        self.assertGreater(len(warn), 25)
        self.assertTrue(all(f[5] and f[1] < .15 for f in warn), 'the warning creeps over the ground')
        blast = [f for f in live if not f[5]]
        self.assertGreater(len(blast), 100, 'the gust is dense enough to be read as one')
        rows = {int((f[2] + WIND['length'] / 2) // 2) for f in blast if 0 < f[0] < HALF}
        self.assertTrue({0, 1, 2, 3, 4, 5} <= rows, 'over the whole length of the field')
        for i in range(120):
            for x, y, _, alpha, length, _ in seen(WIND['period'] * i / 120):
                self.assertGreater(x - length, -1.7, 'the calm half stays clear')
                self.assertLess(y, 2.3, 'nothing at the height of the camera (4.9 m)')
        self.assertLess(len([f for f in seen(.35)]), 12, 'and it is over with the wind')

    def test_the_mesh_box_holds_every_flake(self):
        low, high = weather_volumes.DRIFT_BOX
        for i in range(60):
            for x, y, z, alpha, length, _ in flakes(WIND['period'] * i / 60):
                if alpha > .02:
                    self.assertTrue(low[0] <= x - length and x + length <= high[0] and low[1] <= y <= high[1] and low[2] <= z <= high[2], (x, y, z))

    def test_the_arrows_hang_over_the_deck_and_point_to_the_lee(self):
        sign, lit = PLACED['wind_sign_1'], LIFE['bridge_wind_arrows']
        self.assertEqual(spot(sign), spot(lit))
        s, v = on_deck(spot(sign)[0], spot(sign)[2])
        self.assertAlmostEqual(v, 0, delta=.1)
        first = on_deck(WIND['x'], WIND['z'])[0] - WIND['length'] / 2
        self.assertGreater(first - s, 8, 'read before the field')
        self.assertGreaterEqual(min(p[1] for p in attribute('ff-wind-sign', 'POSITION')), 3.0, 'a kart passes under the board')
        p = list(attribute('ff-wind-rune', 'POSITION'))
        self.assertTrue(all(c[3] < .02 for c in attribute('ff-wind-rune', 'COLOR_0')))
        middle = (min(q[1] for q in p) + max(q[1] for q in p)) / 2
        tips = [q[0] for q in p if abs(q[1] - middle) < .05]
        ends = [q[0] for q in p if abs(q[1] - middle) > .15]
        self.assertGreater(max(tips), max(ends), 'the arrows point to the driver\'s left, where the wind carries')

    def test_masts_and_ice_blades_stand_outside_the_kerb(self):
        for name in ('wind_pole_1', 'wind_pole_2'):
            x, _, z = spot(PLACED[name])
            self.assertGreater(abs(on_deck(x, z)[1]), HALF, name)
        self.assertLess(max(p[0] for p in attribute('ff-wind-fins', 'POSITION') if p[1] > .3), -HALF, 'the blades stand on the windward edge, outside the deck')
        for l in PLACED.values():
            if '/ff-wind-' in l['asset']:
                self.assertNotIn('collision_boxes', l, l['id'] + ': the edge of the deck stays open')

    def test_the_shader_is_drawn_by_the_pass_of_the_steam(self):
        material = (ROOT / 'game/render/spindrift.material').read_text()
        self.assertIn('tags: "steam"', material)
        for uniform in ('steam_run', 'steam_cfg'):
            self.assertIn('name: "%s"' % uniform, material)
        kit = json.loads((ROOT / 'assets/presentation.json').read_text())
        self.assertIn('ff-spindrift', json.dumps(kit))
        self.assertIn('spindrift.material', (ROOT / 'game/content/environment/ff-spindrift.model').read_text())


class ValidatorRule(unittest.TestCase):
    def errors(self, **change):
        track = copy.deepcopy(TRACK)
        next(h for h in track['timed_hazards'] if h['id'] == WIND['id']).update(change)
        return expanded.check(track)

    def shifted(self, metres, along=0):
        yaw = WIND['yaw']
        return dict(x=WIND['x'] + math.cos(yaw) * metres + math.sin(yaw) * along, z=WIND['z'] - math.sin(yaw) * metres + math.cos(yaw) * along)

    def test_the_real_wind_passes(self):
        self.assertEqual(self.errors(), [])

    def test_a_wind_that_is_no_longer_fair_is_rejected(self):
        for name, change in dict(too_strong=dict(carry=7), no_carry=dict(carry=0), no_grip=dict(grip=.4), no_traction=dict(traction=.5), brake=dict(speed=.6), steers=dict(steer=.5), whole_deck=dict(width=8, reach=8),
                                 calm_half=self.shifted(-3), at_the_crest=self.shifted(0, 9), short_warning=dict(telegraph=.4), on_the_road=dict(route=None)).items():
            self.assertTrue(self.errors(**change), name)


if __name__ == '__main__':
    unittest.main()
