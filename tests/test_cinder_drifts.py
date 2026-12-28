"""Sprint 6 F05-T12: the hardware of the Cinder Drifts of Frostfire Run. The behaviour is proved by tests/frostfire_cinder.lua; this file pins what a driver sees: the painted bed and the ash that lies on it are the footprint of the
data, the warning stays on the shoulder, the ash is dark with a glowing front and no snow covers it, the embers of the gust (game/render/cinders.vp, recomputed here from the mesh and the constants of the shader) fly over the field
and nowhere else, the barrier at the steam vents has no hole any more, and the validator refuses a broken drift."""
import copy
import json
import math
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import expanded  # noqa: E402
from track_geometry import box_top, geometry, road_slabs  # noqa: E402

WORLD = ROOT / 'game/worlds/metal/frostfire_run'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = json.loads((WORLD / 'life.json').read_text())
POINTS = TRACK['points']
DRIFTS = [h for h in TRACK['timed_hazards'] if h.get('cue') == 'cinder']
VP = (ROOT / 'game/render/cinders.vp').read_text()
V = {n: float(v) for n, v in re.findall(r'const float (\w+) = (-?[\d.]+);', VP)}
RADIUS = .85


def attribute(path, key):
    data = (ROOT / 'assets/processed' / (path + '.glb')).read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    doc, blob = json.loads(data[20:20 + n]), data[28 + n:]
    out = []
    for primitive in doc['meshes'][0]['primitives']:
        a = doc['accessors'][primitive['attributes'][key]]
        view = doc['bufferViews'][a['bufferView']]
        width = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        code, scale = {5126: ('f', 1), 5123: ('H', 65535), 5121: ('B', 255)}[a['componentType']]
        step = view.get('byteStride') or struct.calcsize(code) * width
        at = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        out += [tuple(v / scale for v in struct.unpack_from('<%d%s' % (width, code), blob, at + i * step)) for i in range(a['count'])]
    return out


def frame(h):
    a, b = POINTS[h['node'] - 1], POINTS[h['node']]
    return a, math.atan2(b['x'] - a['x'], b['z'] - a['z']), math.atan2(b['y'] - a['y'], math.hypot(b['x'] - a['x'], b['z'] - a['z']))


def wall(h):
    p = POINTS[h['node'] - 1]
    return p.get('width', TRACK['width']) / 2 + p.get('shoulder', TRACK['shoulder']) - .25


def local(h, x, z):
    """(metres down the road from the middle of the field, metres to the driver's left)"""
    a, yaw, _ = frame(h)
    dx, dz = x - a['x'], z - a['z']
    return dx * math.sin(yaw) + dz * math.cos(yaw), dx * math.cos(yaw) - dz * math.sin(yaw)


def placed(q, position, yaw, pitch=0.0, roll=0.0):
    """A vertex in the world: the roll about z, then the pitch about x, then the yaw about y (environment/life.lua, Placer landmarks)."""
    x, y, z = q
    x, y = x * math.cos(roll) - y * math.sin(roll), x * math.sin(roll) + y * math.cos(roll)
    y, z = y * math.cos(pitch) - z * math.sin(pitch), y * math.sin(pitch) + z * math.cos(pitch)
    return position[0] + x * math.cos(yaw) + z * math.sin(yaw), position[1] + y, position[2] - x * math.sin(yaw) + z * math.cos(yaw)


def part(h, name):
    return next(e for e in LIFE if e['id'] == f'{h["id"]}_{name}')


def asphalt(x, z, slabs):
    """The top of the road under a point, its slabs drawn out over the shoulders."""
    tops = [box_top((sx, sy, sz, w + 2 * TRACK['shoulder'], tall, long, yaw, pitch), x, z) for (sx, sy, sz, w, tall, long, yaw, pitch), _ in slabs if math.hypot(sx - x, sz - z) < 25]
    return max((y for y in tops if y is not None), default=None)


class CinderDrifts(unittest.TestCase):
    def test_the_bed_and_the_ash_are_the_field(self):
        self.assertEqual([h['id'] for h in DRIFTS], ['cinder_drift_1', 'cinder_drift_2'])
        slabs = road_slabs(TRACK)
        for h in DRIFTS:
            bed = next(l for l in TRACK['landmarks'] if l['id'].startswith(h['id'] + '_bed'))
            spots = [placed(q, [bed['position'][k] for k in 'xyz'], bed['yaw'], bed.get('pitch', 0), bed.get('roll', 0)) for q in attribute('metal/ff-cinder-bed', 'POSITION')]
            ash = part(h, 'drift')
            spots2 = [placed(q, ash['position'], ash['yaw'], ash.get('pitch', 0), ash.get('roll', 0)) for q in attribute('metal/ff-cinder-drift', 'POSITION')]
            for name, some, low, high in (('bed', spots, .008, .12), ('ash', spots2, .035, .60)):
                along, beside = zip(*(local(h, x, z) for x, _, z in some))
                self.assertAlmostEqual(-min(beside), wall(h), delta=.06, msg=f'{h["id"]}: the {name} begins at the barrier')
                self.assertAlmostEqual(-max(beside), wall(h) - h['reach'], delta=.2, msg=f'{h["id"]}: the front of the {name} is the edge of the field')
                self.assertAlmostEqual(max(along), h['length'] / 2, delta=.1, msg=h['id'])
                self.assertAlmostEqual(min(along), -h['length'] / 2, delta=.1, msg=h['id'])
                over = [y - ground for x, y, z in some for ground in [asphalt(x, z, slabs)] if ground is not None]
                self.assertTrue(low <= min(over) and max(over) <= high, f'{h["id"]}: the {name} lies {min(over):.3f} to {max(over):.3f} m over the asphalt')
        self.assertGreater(min(q[1] for q in attribute('metal/ff-cinder-drift', 'POSITION')), max(q[1] for q in attribute('metal/ff-cinder-bed', 'POSITION')), 'the ash lies on the paint, no flicker')

    def test_on_the_road_the_ash_is_low(self):
        for x, y, z in attribute('metal/ff-cinder-drift', 'POSITION'):
            if z > 3.75:
                self.assertLessEqual(y, .30, 'on the asphalt it stays below the hub of a wheel: a surface, not an obstacle')

    def test_dark_ash_glowing_front_and_no_snow(self):
        for name in ('ff-cinder-bed', 'ff-cinder-drift'):
            for r, g, b, a in attribute('metal/' + name, 'COLOR_0'):
                self.assertTrue(a < .02 or abs(a - .75) < .01, name + ': snow lies on matte faces (alpha >= .9), see render/lowpoly.fp')
                self.assertGreaterEqual(r, b - .01, name + ': warm colours only, ice blue means safe on this track')
        front = [c for q, c in zip(attribute('metal/ff-cinder-drift', 'POSITION'), attribute('metal/ff-cinder-drift', 'COLOR_0')) if q[2] > 8.2 and c[3] < .02]
        self.assertGreater(len(front), 100, 'the front of the ash glows along its whole length')

    def test_every_field_has_its_parts(self):
        for h in DRIFTS:
            mine = {e['asset']: e for e in LIFE if e.get('environment_animation', {}).get('hazard') == h['id']}
            self.assertEqual(sorted(mine), ['ff-beacon-lamp', 'ff-cinder-drift', 'ff-cinder-gust'])
            self.assertEqual(len([l for l in TRACK['landmarks'] if l['id'].startswith(h['id'] + '_')]), 2, 'the bed and the scree')
            q = mine['ff-beacon-lamp']['position']
            near = min(range(len(POINTS)), key=lambda i: math.hypot(POINTS[i]['x'] - q[0], POINTS[i]['z'] - q[2]))
            p = POINTS[near]
            self.assertAlmostEqual(math.hypot(p['x'] - q[0], p['z'] - q[2]), wall(h) + .1, delta=.3, msg='the beacon stands on the line of the barrier')
            self.assertTrue(12 <= -local(h, q[0], q[2])[0] <= 26, 'and before the field')

    def test_the_embers_fly_over_the_field(self):
        """The program of gust.glsl for every flake of the mesh at moments of the cycle."""
        place, colour = attribute('weather/wx_cinders', 'POSITION')[8::4], attribute('weather/wx_cinders', 'COLOR_0')[8::4]
        for h in DRIFTS:
            gust = part(h, 'gust')
            begins = h['period'] - h['strike'] - h['extended'] - h['retract']
            ends, warns = begins + h['strike'] + h['extended'], begins - h['telegraph']
            x, z = gust['position'][0], gust['position'][2]
            self.assertAlmostEqual(-local(h, x, z)[1], wall(h) - h['reach'] / 2, delta=.02)
            tip = placed((1, 0, 0), (0, 0, 0), gust['yaw'])
            _, yaw, _ = frame(h)
            self.assertGreater(tip[0] * math.cos(yaw) - tip[2] * math.sin(yaw), .99, '+x of the gust points into the road')

            def flying(t):
                for p, (r1, r2, r3, r4) in zip(place, colour):
                    snake = p[1] < .05
                    born = warns + (begins - warns) * r1 if snake else begins - V['LEAD'] + r1 * (ends - begins + V['LEAD'])
                    age = (t - born) % h['period']
                    cloud = not snake and r2 < .2
                    speed = V['CREEP_MIN'] + (V['CREEP_MAX'] - V['CREEP_MIN']) * r2 if snake else (V['FAST_MIN'] + (V['FAST_MAX'] - V['FAST_MIN']) * r4) * (.72 if cloud else 1)
                    if t >= born and age < (V['CREEP_WAY'] if snake else V['WAY']) / speed:
                        yield p[0] + speed * age, p[2], snake
            quiet = list(flying(warns - .3))
            self.assertFalse(quiet, 'the air is clear while the drift rests')
            warning = list(flying(begins - .2))
            self.assertGreater(len(warning), 20)
            self.assertTrue(all(s for _, _, s in warning), 'only trickles while it warns')
            self.assertLessEqual(max(q[0] for q in warning) + h['reach'] / 2, POINTS[h['node'] - 1].get('shoulder', TRACK['shoulder']) - .25, 'and they stay on the shoulder')
            blast = [q for q in flying(begins + .6) if not q[2]]
            self.assertGreater(len(blast), 80)
            self.assertLessEqual(max(q[0] for q in blast), h['reach'] / 2 + 1.6, 'no ember flies over the free lane')
            self.assertGreater(max(q[0] for q in blast), h['reach'] / 2 - 1.5, 'the embers cross the whole field')
            self.assertLessEqual(max(abs(q[1]) for q in blast), h['length'] / 2)

    def test_the_barrier_at_the_steam_vents_is_closed(self):
        """The shared builder leaves a hole at every `burst`; Frostfire fills it with modules of its own kit."""
        fills = [l for l in TRACK['landmarks'] if l['id'].startswith('vent_barrier')]
        missing = 0
        for h in (h for h in TRACK['timed_hazards'] if h['kind'] == 'burst'):
            p, yaw, _ = frame(h)
            edge = p.get('width', TRACK['width']) / 2 + p.get('shoulder', TRACK['shoulder'])
            mx, mz = p['x'] + math.cos(yaw) * h['side'] * edge, p['z'] - math.sin(yaw) * h['side'] * edge
            for x, y, z, w, tall, length, turn, pitch in geometry(TRACK)[1]:
                count = max(1, math.ceil(length / 6.75))
                for j in range(count):
                    flat = ((j + .5) * length / count - length / 2) * math.cos(pitch or 0)
                    px, pz = x + math.sin(turn) * flat, z + math.cos(turn) * flat
                    if math.hypot(px - mx, pz - mz) < 3.4:
                        missing += 1
                        near = min(fills, key=lambda l: math.hypot(l['position']['x'] - px, l['position']['z'] - pz))
                        self.assertLess(math.hypot(near['position']['x'] - px, near['position']['z'] - pz), .01, h['id'])
                        self.assertAlmostEqual(near['scale'][2] * 4.5, length / count, delta=.01)
        self.assertEqual(missing, len(fills))
        self.assertEqual(missing, 3)

    def test_the_validator_refuses_a_broken_drift(self):
        def wrong(**change):
            track = copy.deepcopy(TRACK)
            h = next(x for x in track['timed_hazards'] if x.get('cue') == 'cinder')
            h.update(change)
            found = []
            expanded.check_cinder(h, track, lambda ok, text: found.append(text) if not ok else None)
            return found
        self.assertEqual(wrong(), [])
        self.assertTrue(wrong(side=1), 'ash on the inside of the bend')
        self.assertTrue(wrong(speed=.8), 'ash that brakes')
        self.assertTrue(wrong(traction=.5), 'ash that takes the drive')
        self.assertTrue(wrong(charge=1), 'ash without a reward')
        self.assertTrue(wrong(creep=5.0), 'a warning that creeps onto the road')
        self.assertTrue(wrong(reach=11.0), 'ash that closes the line')
        self.assertTrue(wrong(node=188), 'ash in the landing of the leap')


if __name__ == '__main__':
    unittest.main()
