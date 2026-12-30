"""Sprint 6 T04-T10: the Steam Vents, hazard H2 of Thunderforge. Where, when and what they do to a kart is proved on the real Lua (tests/thunderforge_steam.lua, tests/hazard_contract.lua); this file pins what a driver
sees: the painted field and its lamps cover exactly the strip that turns slick, the steam (game/render/steam.vp, recomputed here from the mesh and the constants of the shader) fills it while it is slick, drifts on over
the road and is gone, it does not glow, it comes out of nozzles over a closed barrier and no puddle lies in a field."""
import json
import math
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'tools/asset_import')]

from test_thunder_drop import triangles                         # noqa: E402
from track_geometry import geometry                             # noqa: E402
import weather_volumes                                          # noqa: E402

BASE = ROOT / 'game/worlds/metal/machine_reign'
TRACK = json.loads((BASE / 'track.json').read_text())
LIFE = {e['id']: e for e in json.loads((BASE / 'life.json').read_text())}
PTS = TRACK['points']
VENTS = [h for h in TRACK['timed_hazards'] if h['id'].startswith('steam')]
KIT = 'assets/processed/metal/'
VP = (ROOT / 'game/render/steam.vp').read_text()
V = {n: float(v) for n, v in re.findall(r'const float (\w+) = ([\d.]+);', VP)}
V.update({n: tuple(float(x) for x in v.split(',')) for n, v in re.findall(r'const vec3 (\w+) = vec3\(([^)]*)\);', VP)})
BOX = weather_volumes.STEAM_BOX


LAMP = 2.6                                                      # m over the road: the light of tf-beacon at scale 1.5


def eye(node):
    """Where the chase camera hangs behind a kart in the middle of the road at 20 m/s (game/core/camera/chase.lua: distance 7.1 + .065 v, height 1.1 + 3.8)."""
    a, b = PTS[node - 1], PTS[node % len(PTS)]
    yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    return a['x'] - math.sin(yaw) * 8.4, a['y'] + 4.9, a['z'] - math.cos(yaw) * 8.4


def hidden(a, b, tris):
    """Does any triangle cut the line from a to b (its last metre, the lamp itself, left out)?"""
    d = [q - p for p, q in zip(a, b)]
    end = 1 - 1 / math.dist(a, b)
    low, high = [min(p, q) for p, q in zip(a, b)], [max(p, q) for p, q in zip(a, b)]
    cross = lambda u, v: (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    dot = lambda u, v: u[0] * v[0] + u[1] * v[1] + u[2] * v[2]
    for t in tris:
        if any(max(p[i] for p in t) < low[i] or min(p[i] for p in t) > high[i] for i in range(3)):
            continue
        u, v, w = [t[1][i] - t[0][i] for i in range(3)], [t[2][i] - t[0][i] for i in range(3)], [a[i] - t[0][i] for i in range(3)]
        p = cross(d, v)
        det = dot(u, p)
        if abs(det) < 1e-9:
            continue
        q = cross(w, u)
        r, s, k = dot(w, p) / det, dot(d, q) / det, dot(v, q) / det
        if r >= 0 and s >= 0 and r + s <= 1 and 0 < k < end:
            return True
    return False


def fract(x):
    return x - math.floor(x)


def mix(a, b, t):
    return a + (b - a) * t


def smooth(low, high, x):
    t = max(0, min(1, (x - low) / (high - low)))
    return t * t * (3 - 2 * t)


def puffs(h, since):
    """The puffs of a vent `since` seconds after its field turned slick, as steam.vp places them: (x, y, z in the frame of the stack, alpha, is it a wisp)."""
    begins = h['period'] - h['strike'] - h['extended'] - h['retract']
    ends = begins + h['strike'] + h['extended']
    clock = 3 * h['period'] + begins + since
    places, _, randoms, _ = weather_volumes.steam(20261225)
    out = []
    for i in range(8, len(places), 4):                                                  # the first two quads only span the culling box
        (px, py, pz), (r1, r2, r3, r4) = places[i], randoms[i]
        wisp = py < .05
        born = mix(begins - h['telegraph'], begins, r1) if wisp else begins - V['LEAD'] + r1 ** 1.45 * (ends - begins + V['LEAD'])
        cycles = (clock - born) / h['period']
        age, turn = fract(cycles) * h['period'], fract(math.floor(cycles) * .618 + r3)
        life = mix(V['LIFE_MIN'], V['LIFE_MAX'], r2) * (.62 if wisp else 1)
        if age >= life:
            continue
        k = age / life
        mx, my, mz = V['MOUTH_A'] if px < 0 else V['MOUTH_B']
        mx += (fract(r4 * 7.3 + turn) * 2 - 1) * .85
        if wisp:
            out.append((mx + (turn - .5) * .5, my + .55 * age, mz + mix(.5, 1.3, r3) * (1 - math.exp(-age * 2.2)), .42 * smooth(0, .12, age) * (1 - k) ** 1.2, True))
        else:
            go, over = 1 - math.exp(-age * V['RUSH']), max(0, age + born - ends)
            out.append((mix(mx, px + (turn - .5) * .7, go) + math.sin(age * 2.6 + r2 * 6.28) * .16 * age, mix(my, py, smooth(0, .85, go)) + .34 * age ** 1.7 * mix(.6, 1.4, r3),
                        mix(mz, pz, go) + V['DRIFT'] * over * over / (over + .6) * mix(.5, 1.3, turn), mix(.40, .58, turn) * smooth(0, .05, age) * (1 - k), False))
    return out


def cloud(h, since):
    """The same as (metres along the field, metres from the middle line toward the vent, metres over the road, alpha, wisp)."""
    m = stack(h)
    s, c = math.sin(m['yaw']), math.cos(m['yaw'])
    out = []
    for x, y, z, alpha, wisp in puffs(h, since):
        along, left = frame(h['node'], m['position']['x'] + c * x + s * z, m['position']['z'] - s * x + c * z)
        out.append((along, h['side'] * left, y, alpha, wisp))
    return out


def vertices(asset):
    return {p for t in triangles(KIT + asset + '.glb') for p in t}


def alphas(asset):
    """The surface codes of a module (alpha of COLOR_0: 0 glows)."""
    data = (ROOT / (KIT + asset + '.glb')).read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    doc, blob = json.loads(data[20:20 + n]), data[28 + n:]
    a = doc['accessors'][doc['meshes'][0]['primitives'][0]['attributes']['COLOR_0']]
    assert a['type'] == 'VEC4', asset + ' lost the alpha of its colours'
    code, unit = {5126: ('f', 1), 5123: ('H', 65535), 5121: ('B', 255)}[a['componentType']]
    v = doc['bufferViews'][a['bufferView']]
    step = v.get('byteStride') or struct.calcsize('<4' + code)
    return {round(struct.unpack_from('<4' + code, blob, v.get('byteOffset', 0) + a.get('byteOffset', 0) + i * step)[3] / unit, 2) for i in range(a['count'])}


def frame(node, x, z):
    """(metres along the road from the node, metres to the driver's left)."""
    p, q = PTS[node - 1], PTS[node % len(PTS)]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    dx, dz = x - p['x'], z - p['z']
    return dx * math.sin(yaw) + dz * math.cos(yaw), dx * math.cos(yaw) - dz * math.sin(yaw)


def placed(h, asset, position, yaw, stretch=1.0):
    """The vertices of a module as (metres along the field, metres from the middle line toward the vent, metres over the road)."""
    x0, y0, z0 = position
    s, c = math.sin(yaw), math.cos(yaw)
    ground = PTS[h['node'] - 1]['y']
    out = []
    for x, y, z in vertices(asset):
        along, left = frame(h['node'], x0 + c * x + s * z * stretch, z0 - s * x + c * z * stretch)
        out.append((along, h['side'] * left, y0 + y - ground))
    return out


def stack(h):
    p = PTS[h['node'] - 1]
    return min((m for m in TRACK['landmarks'] if m['asset'].endswith('tf-vent-stack.glb')), key=lambda m: math.hypot(m['position']['x'] - p['x'], m['position']['z'] - p['z']))


def wall(h):
    p = PTS[h['node'] - 1]
    return p.get('width', TRACK['width']) / 2 + (p.get('shoulder') or TRACK['shoulder']) - .25


class SteamVents(unittest.TestCase):
    def test_the_painted_field_is_the_field_that_turns_slick(self):
        self.assertEqual(len(VENTS), 2)
        for h in VENTS:
            m = stack(h)
            field = [p for p in placed(h, 'tf-vent-stack', [m['position'][k] for k in 'xyz'], m['yaw']) if p[2] < .12 and p[1] < wall(h) - .6]
            self.assertAlmostEqual(min(p[1] for p in field), wall(h) - h['reach'], delta=.06, msg='its inner edge')
            for end in (min(p[0] for p in field), max(p[0] for p in field)):
                self.assertAlmostEqual(abs(end), h['length'] / 2, delta=.06, msg='its two ends')
            self.assertLessEqual(max(p[2] for p in field), .1, 'flat: a kart drives over it, nothing sticks out')

    def test_the_lamps_draw_its_edge(self):
        self.assertEqual(alphas('tf-vent-grate'), {0.0}, 'every part of the lamp module lights')
        for h in VENTS:
            e = LIFE[h['id'] + '_grate']
            lamps = placed(h, 'tf-vent-grate', e['position'], e['yaw'])
            edge = [p for p in lamps if p[1] < wall(h) - h['reach'] + .3]
            self.assertLess(min(p[0] for p in edge), -h['length'] / 2 + .1)
            self.assertGreater(max(p[0] for p in edge), h['length'] / 2 - .1)
            self.assertGreaterEqual(min(p[1] for p in lamps), wall(h) - h['reach'] - .05, 'no lamp on the dry road')
            self.assertLess(max(p[2] for p in lamps), .15)

    def test_the_steam_covers_the_field_while_it_is_slick(self):
        self.assertNotIn(0.0, alphas('tf-vent-stack'), 'at rest the vent is dark')
        for h in VENTS:
            live = h['strike'] + h['extended']
            for since in (.5, .9, live - .1):                                           # seconds after the field turned slick
                dense = [p for p in cloud(h, since) if p[3] > .12]
                self.assertGreater(len(dense), 40, (h['id'], since))
                inner = wall(h) - h['reach']
                self.assertGreaterEqual(min(p[1] for p in dense), inner - 1.0, 'thick steam stands in the field, not on the dry road')
                self.assertLessEqual(max(abs(p[0]) for p in dense), h['length'] / 2 + .8, 'nor beyond its two ends')
                front = [p[0] for p in dense if p[1] < inner + 2.2]
                for at in range(-4, 5):
                    self.assertLess(min(abs(x - at) for x in front), 1.5, f'{h["id"]}: no steam at the edge {at} m from its middle, {since} s')
                self.assertLess(sorted(p[2] for p in dense)[len(dense) // 2], 1.4, 'low: the driver of a kart in or behind it stays in sight')

    def test_the_steam_drifts_over_the_road_and_is_gone(self):
        """The owner's wish: real smoke that goes over the track and disperses."""
        for h in VENTS:
            live, inner = h['strike'] + h['extended'], wall(h) - h['reach']
            after = cloud(h, live + 1.0)
            self.assertLess(min(p[1] for p in after), inner - .3, 'what is left moves on over the road')
            self.assertLess(sum(p[3] for p in after), .35 * sum(p[3] for p in cloud(h, live - .1)), 'but thin: a second after the blast most of it is gone')
            self.assertLess(max([p[3] for p in cloud(h, live + 2.2)] or [0]), .13, 'two seconds after it only a breath is left')
            self.assertEqual(cloud(h, live + V['LIFE_MAX'] + .1), [], 'and nothing is left when the field rests')
            rest = h['period'] - h['strike'] - h['extended'] - h['retract'] - h['telegraph']
            self.assertLess(V['LIFE_MAX'], rest + h['retract'], 'long before the next warning')

    def test_the_warning_shows_wisps_only(self):
        for h in VENTS:
            for before in (.3, .8, 1.5):
                wisps = cloud(h, -before)
                self.assertTrue(all(p[4] for p in wisps), 'no puff of the blast before the blast')
            self.assertGreater(len(cloud(h, -.5)), 6, 'a thin steam that announces it')
            self.assertEqual(cloud(h, -h['telegraph'] - .05), [])

    def test_the_steam_material(self):
        fp = (ROOT / 'game/render/steam.fp').read_text()
        self.assertIn('atm_amount', fp, 'it recedes into the fog of the track')
        world = (ROOT / 'game/render/world_pass.lua').read_text()
        self.assertRegex(world, r'set_color_mask\(true,true,true,false\);render\.draw\(self\.steam', 'the bloom mask stays untouched: steam does not glow')
        self.assertIn('vec2(texcoord0.x, 1.0 - texcoord0.y)', VP, 'the importer turns v into 1 - v; without this every puff is cut in half')
        for h in VENTS:                                                                 # the culling box of the mesh holds every puff, or the steam would vanish at the edge of the view
            for since in [k * .25 - 2 for k in range(26)]:
                for x, y, z, _, _ in puffs(h, since):
                    for v, low, high in zip((x, y, z), *BOX):
                        self.assertTrue(low <= v <= high, (since, x, y, z))

    def test_it_comes_out_of_the_nozzles(self):
        for h in VENTS:
            m = stack(h)
            e = LIFE[h['id'] + '_steam']
            self.assertTrue(e['environment_animation']['steam'])
            self.assertLess(math.dist(e['position'], [m['position'][k] for k in 'xyz']), .02, 'the steam lives in the frame of the stack')
            self.assertAlmostEqual(e['yaw'], m['yaw'], delta=.001)
            metal = [p for p in vertices('tf-vent-stack') if p[1] > 1.4]
            for mouth in (V['MOUTH_A'], V['MOUTH_B']):
                self.assertLess(min(math.dist(mouth, p) for p in metal), 1.1, 'a jet starts in the mouth of a nozzle')
                self.assertGreater(mouth[1], 1.55, 'over the barrier, not through it')
            high = [p for p in placed(h, 'tf-vent-stack', [m['position'][k] for k in 'xyz'], m['yaw']) if p[2] > 1.4]
            self.assertGreater(min(p[1] for p in high), wall(h) - 1.0, 'the hardware ends above the barrier: nothing solid-looking hangs over the road')

    def test_the_beacon_warns_before_the_field(self):
        for h in VENTS:
            e = LIFE[h['id'] + '_beacon']
            along, left = frame(h['node'], e['position'][0], e['position'][2])
            self.assertLess(along, -h['length'] / 2)
            self.assertGreater(along, -h['length'] / 2 - 2, 'at the near corner of the field')
            self.assertTrue(e['environment_animation']['lamp'])

    def test_the_driver_sees_the_beacon_on_the_approach(self):
        """From the chase camera, 12 to 45 m ahead of the field, nothing that is built stands between the driver and the lamp. 8 m farther up the road the leg of a crane hid the first one at node 113."""
        built = [t for c in ('c07_cliff', 'c08_forge', 'c09_drop') for t in triangles(KIT + f'machine_reign/metal-circuit-{c}.glb')]
        for h, nodes in zip(VENTS, ((112, 113, 114, 115, 116), (119, 120, 121, 122))):
            x, y, z = LIFE[h['id'] + '_beacon']['position']
            for n in nodes:
                self.assertFalse(hidden(eye(n), (x, y + LAMP, z), built), f"{h['id']}: the lamp is hidden at node {n}")

    def test_the_barrier_is_closed_beside_a_vent(self):
        built = triangles(KIT + 'machine_reign/metal-circuit-c08_forge.glb')
        for h in VENTS:
            base = PTS[h['node'] - 1]['y']
            line = []                                                               # the collision wall beside the field as short pieces
            for x, y, z, w, tall, length, turn, pitch in geometry(TRACK)[1]:
                for j in range(int(length // .5) + 1):
                    t = -length / 2 + min(j * .5, length)
                    along, left = frame(h['node'], x + math.sin(turn) * t, z + math.cos(turn) * t)
                    if abs(along) < h['length'] / 2 and 9 < h['side'] * left < 13:
                        line.append((x + math.sin(turn) * t, z + math.cos(turn) * t))
            self.assertGreater(len(line), 20)
            near = [t for t in built if base + .9 < max(p[1] for p in t) < base + 1.6 and any(math.hypot(t[0][0] - x, t[0][2] - z) < 6 for x, z in line[::8])]
            for x, z in line:
                self.assertTrue(any(min(p[0] for p in t) - .35 < x < max(p[0] for p in t) + .35 and min(p[2] for p in t) - .35 < z < max(p[2] for p in t) + .35 for t in near), (h['id'], round(x, 1), round(z, 1)))

    def test_no_puddle_lies_in_a_field(self):
        puddles = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())['puddles']['machine_reign']
        for h in VENTS:
            for p in puddles:
                self.assertGreater(abs(p['node'] - h['node']), 3, h['id'])

    def test_the_modules_are_registered(self):
        shown = json.loads((ROOT / 'assets/presentation.json').read_text())
        registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())
        entry = next(a for a in registry['local_assets'] if a['id'] == 'thunderforge-steam-vents-t04-t10')
        for name in ('tf-steam-jet', 'tf-vent-grate', 'tf-beacon'):
            self.assertIn(name, shown)
        self.assertEqual((shown['tf-steam-jet']['model'], shown['tf-steam-jet']['material']), ('assets/processed/weather/wx_steam.glb', '/game/render/steam.material'))
        self.assertTrue(shown['ff-steam-jet']['model'].endswith('/tf-steam-jet.glb'), 'Frostfire Run keeps its column')
        for name in ('tf-vent-stack', 'tf-vent-grate'):
            self.assertIn(name, entry['output'])


if __name__ == '__main__':
    unittest.main()
