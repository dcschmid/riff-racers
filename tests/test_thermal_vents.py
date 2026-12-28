"""Sprint 6 F05-T09: the hardware of the Thermal Vent Sequence of Frostfire Run. The behaviour is proved by tests/frostfire_thermal.lua; this file pins what a driver sees: a flat plate that no snow covers, the same field
under the paint as in the data, a glow on every field and stacks that keep the name board of the leap free."""
import json
import math
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORLD = ROOT / 'game/worlds/metal/frostfire_run'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = json.loads((WORLD / 'life.json').read_text())
FIELDS = [h for h in TRACK['timed_hazards'] if h.get('cue') == 'thermal']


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


class ThermalVents(unittest.TestCase):
    def test_the_plate_is_flat_and_stays_free_of_snow(self):
        p = list(attribute('ff-thermal-field', 'POSITION'))
        self.assertLessEqual(max(q[1] for q in p), .06, 'a kart drives over it without a step')
        self.assertGreaterEqual(min(q[1] for q in p), .02, 'above the asphalt, no flicker')
        self.assertAlmostEqual(max(q[0] for q in p) - min(q[0] for q in p), 11.35, delta=.02)
        self.assertAlmostEqual(max(q[2] for q in p) - min(q[2] for q in p), 9.0, delta=.02)
        for colour in attribute('ff-thermal-field', 'COLOR_0'):
            self.assertAlmostEqual(colour[3], .75, delta=.01, msg='snow lies on matte faces (alpha >= .9), see render/lowpoly.fp')

    def test_the_glow_is_light_and_lies_over_the_plate(self):
        self.assertTrue(all(c[3] < .02 for c in attribute('ff-thermal-field-glow', 'COLOR_0')))
        g = list(attribute('ff-thermal-field-glow', 'POSITION'))
        self.assertLessEqual(max(abs(q[0]) for q in g), 11.35 / 2)
        self.assertLessEqual(max(abs(q[2]) for q in g), 4.5)

    def test_every_field_has_its_plate_its_glow_and_its_flame(self):
        self.assertEqual(len(FIELDS), 8)
        plates = [l for l in TRACK['landmarks'] if l['asset'].endswith('/ff-thermal-field.glb')]
        self.assertEqual(len(plates), 8)
        for h in FIELDS:
            mine = [e for e in LIFE if e.get('environment_animation', {}).get('hazard') == h['id']]
            self.assertTrue([e for e in mine if 'ff-thermal-field-glow' in json.dumps(e)], h['id'] + ' has no glow')
            self.assertTrue([e for e in mine if 'ff-flame-jet' in json.dumps(e)], h['id'] + ' has no flame')

    def test_no_stack_stands_in_front_of_the_name_board(self):
        board = next(l for l in TRACK['landmarks'] if l['asset'].endswith('/ff-sign-leap.glb'))
        node = TRACK['points'][130]; ahead = TRACK['points'][131]
        yaw = math.atan2(ahead['x'] - node['x'], ahead['z'] - node['z'])
        along = lambda p: (p['x'] - node['x']) * math.sin(yaw) + (p['z'] - node['z']) * math.cos(yaw)
        across = lambda p: (p['x'] - node['x']) * math.cos(yaw) - (p['z'] - node['z']) * math.sin(yaw)
        b = board['position']; right = [l['position'] for l in TRACK['landmarks'] if l['asset'].endswith('/ff-vent-stack.glb') and across(l['position']) < 0 and abs(along(l['position']) - along(b)) < 60]
        self.assertGreaterEqual(len(right), 3)
        for p in right:
            gap = along(p) - along(b)
            self.assertFalse(-8 < gap < 3 and abs(across(p) - across(b)) < 6, f'a stack stands {gap:.1f} m from the board')


if __name__ == '__main__':
    unittest.main()
