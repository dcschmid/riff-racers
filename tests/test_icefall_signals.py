"""Sprint 6 F05-T11: the hardware of the Icefall Signals of Frostfire Run. The behaviour is proved by tests/frostfire_icefall.lua; this file pins what a driver sees: a flat zone that no snow covers and that is as large as the
footprint in the data, warning parts in the danger colour of the track (ice blue means "safe" here), a shelf that hangs over the zone and leaves room for the karts, and validator rules that really refuse a broken zone."""
import copy
import json
import math
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import expanded  # noqa: E402

WORLD = ROOT / 'game/worlds/metal/frostfire_run'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = json.loads((WORLD / 'life.json').read_text())
FALLS = [h for h in TRACK['timed_hazards'] if h.get('cue') == 'icefall']
RADIUS = .85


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


def wall(h):
    p = TRACK['points'][h['node'] - 1]
    return p.get('width', TRACK['width']) / 2 + p.get('shoulder', TRACK['shoulder']) - .25


def suffix(h):
    return '-verge' if h.get('verge') else ''


def across(h, x, z):
    a, b = TRACK['points'][h['node'] - 1], TRACK['points'][h['node']]
    yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    return (x - a['x']) * math.cos(yaw) - (z - a['z']) * math.sin(yaw)


class IcefallSignals(unittest.TestCase):
    def test_the_painted_zone_is_the_zone_that_hits(self):
        self.assertEqual([h['id'] for h in FALLS], ['ice_fall_v', 'ice_fall_1', 'ice_fall_2'])
        for h in FALLS:
            plate = next(l for l in TRACK['landmarks'] if l['id'].startswith(h['id'] + '_field'))
            self.assertTrue(plate['asset'].endswith(f'/ff-ice-field{suffix(h)}.glb'))
            p = list(attribute('ff-ice-field' + suffix(h), 'POSITION'))
            half, long = max(q[0] for q in p), max(q[2] for q in p)
            middle = across(h, plate['position']['x'], plate['position']['z'])
            self.assertAlmostEqual(middle - half, wall(h) - h['reach'], delta=.02, msg=h['id'] + ': the inner edge of the paint is the edge of the zone')
            self.assertAlmostEqual(middle + half, wall(h), delta=.02, msg=h['id'] + ': the paint ends at the barrier')
            self.assertGreaterEqual(long, h['length'] / 2 + RADIUS / 2, h['id'] + ': no hit in front of or behind the paint')
            self.assertGreater(abs(plate.get('pitch', 0)), .01, h['id'] + ': the plate lies on the grade of the road')
            lift = plate['position']['y'] - TRACK['points'][h['node'] - 1]['y']
            self.assertAlmostEqual(lift, .03, delta=.002, msg=h['id'] + ': over the paint of the frozen lake (up to 4.6 cm), which hid a part of the plate')
            ring = next(e for e in LIFE if e['id'] == h['id'] + '_shadow')
            self.assertGreater(ring['position'][1], plate['position']['y'] + .045, h['id'] + ': the ring lies over the paint')

    def test_the_paint_is_flat_and_stays_free_of_snow(self):
        for h in FALLS:
            y = [q[1] for q in attribute('ff-ice-field' + suffix(h), 'POSITION')]
            self.assertLessEqual(max(y), .06, 'a kart drives over it without a step')
            self.assertGreaterEqual(min(y), .02, 'above the asphalt, no flicker')
            for colour in attribute('ff-ice-field' + suffix(h), 'COLOR_0'):
                self.assertAlmostEqual(colour[3], .75, delta=.01, msg='snow lies on matte faces (alpha >= .9), see render/lowpoly.fp')

    def test_the_warning_shines_in_the_danger_colour(self):
        for name in ('ff-ice-crack', 'ff-ice-shadow', 'ff-ice-shadow-verge'):
            for r, g, b, a in attribute(name, 'COLOR_0'):
                self.assertLess(a, .02, name + ' is light: snow, fog and night do not cover it')
                self.assertTrue(r >= .9 and g <= .5 and b <= .1, name + ': red-orange, ice blue means safe on this track')
        for h in FALLS:
            ring = list(attribute('ff-ice-shadow' + suffix(h), 'POSITION'))
            half = h['reach'] / 2
            self.assertLessEqual(max(abs(q[0]) for q in ring), half, 'the ring stays inside its zone')
            self.assertGreaterEqual(max(abs(q[0]) for q in ring), half - .4, 'and fills it at the end of the warning')

    def test_the_shelf_hangs_over_its_zone_and_over_the_karts(self):
        ledges = [l for l in TRACK['landmarks'] if l['asset'].endswith('/ff-ice-ledge.glb')]
        self.assertEqual(len(ledges), 3)
        rock = list(attribute('ff-ice-ledge', 'POSITION'))
        for h in FALLS:
            ledge = min(ledges, key=lambda l: abs(across(h, l['position']['x'], l['position']['z']) - wall(h) - 2.4) + math.hypot(l['position']['x'] - TRACK['points'][h['node'] - 1]['x'], l['position']['z'] - TRACK['points'][h['node'] - 1]['z']))
            behind = across(h, ledge['position']['x'], ledge['position']['z'])
            self.assertLessEqual(behind - max(q[2] for q in rock), wall(h) - h['reach'] + .2, h['id'] + ': the shelf reaches over the whole zone')
            self.assertGreaterEqual(min(q[1] for q in rock if behind - q[2] < wall(h) - .05), 7.5, h['id'] + ': nothing of the jaw hangs lower than 7.5 m over the road')

    def test_every_zone_has_its_four_moving_parts(self):
        for h in FALLS:
            mine = {e['asset']: e['environment_animation'] for e in LIFE if e.get('environment_animation', {}).get('hazard') == h['id']}
            self.assertEqual(sorted(mine), sorted(['ff-beacon-lamp', 'ff-ice-crack', 'ff-ice-fall' + suffix(h), 'ff-ice-shadow' + suffix(h)]))
            self.assertEqual(mine['ff-ice-crack']['fill'], 4, 'a quarter of the crack a beat')
        self.assertFalse([l for l in LIFE if l['asset'].startswith('ff-ice-') and l.get('scale', 1) != 1], 'the models are built to size')

    def test_the_validator_refuses_a_broken_zone(self):
        def wrong(change, index=0):
            track = copy.deepcopy(TRACK)
            h = [x for x in track['timed_hazards'] if x.get('cue') == 'icefall'][index]
            h.update(change)
            found = []
            expanded.check_icefall(h, track, lambda ok, text: found.append(text) if not ok else None)
            return found
        self.assertEqual(wrong({}), [])
        self.assertEqual(wrong({}, 1), [])
        self.assertTrue(wrong(dict(reach=5.0)), 'a practice zone that reaches onto the asphalt')
        self.assertTrue(wrong(dict(penalty=.1), 1), 'ice that stops a kart')
        self.assertTrue(wrong(dict(push=3.0), 1), 'ice that throws a kart')
        self.assertTrue(wrong(dict(brittle=False), 1), 'ice that stays after a hit')
        self.assertTrue(wrong(dict(grip=.6), 1), 'ice that is a slippery road as well')


if __name__ == '__main__':
    unittest.main()
