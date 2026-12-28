"""Sprint 6 F05-T06: the Lava Vent Bypass of Frostfire Run (route id `lava_vent_bypass`) and its two heat fields (`vent_heat_1`, `vent_heat_2`). The behaviour is proved by tests/frostfire_vents.lua and
tests/audio_hazard_cues.lua; this file pins the placement of the modules, their registration, the open view at the merge and the validator rule for a heat field."""
import copy
import json
import math
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'validation'))
import expanded  # noqa: E402

WORLD = ROOT / 'game/worlds/metal/frostfire_run'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = [e for e in json.loads((WORLD / 'life.json').read_text()) if str(e.get('environment_animation', {}).get('hazard')).startswith('vent_heat')]
HEAT = [h for h in TRACK['timed_hazards'] if h.get('cue') == 'heat']
ROUTES = {r['id']: r for r in TRACK['shortcuts']}
ROUTE = ROUTES['lava_vent_bypass']
MODULES = ('ff-vent-causeway', 'ff-lava-kettle', 'ff-vent-heat', 'ff-vent-heat-glow', 'ff-vent-lamp')


def glb(name):
    data = (ROOT / 'assets/processed/metal' / (name + '.glb')).read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + n]), data[28 + n:]


def points(name):
    doc, blob = glb(name)
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            a = doc['accessors'][primitive['attributes']['POSITION']]
            at = doc['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)
            yield from struct.iter_unpack('<3f', blob[at:at + a['count'] * 12])


def placed(name):
    return [l for l in TRACK['landmarks'] if l['asset'].endswith('/' + name + '.glb')]


def world(item, x, z):
    p, s, c = item['position'], math.sin(item['yaw']), math.cos(item['yaw'])
    return p['x'] + c * x + s * z, p['z'] - s * x + c * z


class VentRoute(unittest.TestCase):
    def test_a_way_of_its_own(self):
        self.assertEqual(ROUTE['name'], 'LAVA VENT BYPASS')
        self.assertEqual([r['id'] for r in TRACK['shortcuts']], ['high_road', 'hellfire_leap', 'glacier_cut', 'lava_vent_bypass'])
        leap, glacier = ROUTES['hellfire_leap'], ROUTES['glacier_cut']
        self.assertTrue(leap['node'] < ROUTE['node'] < ROUTE['exit_node'] < leap['exit_node'], 'inside the loop the leap jumps over')
        self.assertLess(ROUTE['exit_node'], glacier['node'])
        for other in (r for r in ROUTES.values() if r is not ROUTE):
            near = min(math.dist((p['x'], p['z']), (q['x'], q['z'])) for p in ROUTE['points'][3:-3] for q in other['points'])
            self.assertGreater(near, 12, 'the bypass runs into ' + other['id'])
        pit = TRACK['pitlane']
        self.assertGreater(pit['entry_node'], ROUTE['exit_node'], 'the pit lane lies elsewhere')

    def test_the_modules_stand_on_the_line(self):
        for name, count in (('ff-vent-causeway', 1), ('ff-lava-kettle', 1), ('ff-vent-heat', 2)):
            self.assertEqual(len(placed(name)), count, name)
            self.assertTrue(all('collision_boxes' not in l for l in placed(name)), name + ': the walls of the corridor are those of the track')
        way = placed('ff-vent-causeway')[0]
        self.assertEqual(sorted({p['y'] for p in ROUTE['points']}), [way['position']['y']])
        # over the lane and between the walls nothing of the causeway stands in the way of a kart or its camera (the board of the portal hangs over it)
        low = [p for p in points('ff-vent-causeway') if .2 < p[1] < 5.4]
        for x, _, z in low:
            at = world(way, x, z)
            self.assertGreater(min(expanded.route_distance(ROUTE, *at))[0], ROUTE['width'] / 2 + .8)
            self.assertGreater(expanded.road_distance(TRACK, *at), 1.0)

    def test_the_merge_is_in_view(self):
        """Karts on the loop come from the driver's left (the pocket with the kettle): from the second heat field on nothing beside the lane on that side is higher than the barriers."""
        way = placed('ff-vent-causeway')[0]
        self.assertEqual([p for p in points('ff-vent-causeway') if p[2] > 4 and p[1] > .5], [])
        kettle = placed('ff-lava-kettle')[0]
        top = max(p[1] for p in points('ff-lava-kettle')) * (kettle.get('scale') or [1, 1, 1])[1] + kettle['position']['y']
        self.assertLess(top, way['position']['y'] + .2, 'the rim of the kettle stays below the lane')

    def test_the_plates_show_the_fields(self):
        for h in HEAT:
            plate = min(placed('ff-vent-heat'), key=lambda l: math.dist((l['position']['x'], l['position']['z']), (h['x'], h['z'])))
            self.assertLess(math.dist((plate['position']['x'], plate['position']['z']), (h['x'], h['z'])), .3)
            self.assertAlmostEqual(plate['yaw'], h['yaw'], places=3)
        xs, zs = [p[0] for p in points('ff-vent-heat')], [p[2] for p in points('ff-vent-heat')]
        self.assertAlmostEqual(max(xs) - min(xs), HEAT[0]['width'], delta=.1)
        self.assertAlmostEqual(max(zs) - min(zs), HEAT[0]['length'], delta=.2)
        self.assertLess(max(p[1] for p in points('ff-vent-heat')), .07, 'a plate, not a step')
        self.assertEqual(sorted(e['asset'] for e in LIFE), ['ff-vent-heat-glow'] * 2 + ['ff-vent-lamp'] * 2)

    def test_modules_are_registered_and_plain(self):
        text = (ROOT / 'assets/licenses/registry.json').read_text()
        catalog = json.loads((ROOT / 'assets/presentation.json').read_text())
        for name in MODULES:
            doc, _ = glb(name)
            self.assertEqual([n['name'] for n in doc['nodes']], [name])
            self.assertEqual([m['name'] for m in doc['materials']], ['Surface'])
            self.assertNotIn('images', doc)
            self.assertIn(name, text, name + ' has no licence entry')
        for name in ('ff-vent-heat-glow', 'ff-vent-lamp'):
            self.assertEqual(catalog[name]['track'], 'frostfire_run')


class HeatRule(unittest.TestCase):
    def errors(self, **change):
        track = copy.deepcopy(TRACK)
        field = next(h for h in track['timed_hazards'] if h['id'] == 'vent_heat_2')
        for key, value in change.items():
            if value is None:
                field.pop(key)
            else:
                field[key] = value
        return expanded.check(track)

    def test_the_real_ones_pass(self):
        self.assertEqual(self.errors(), [])

    def test_broken_fields_are_found(self):
        h = next(h for h in HEAT if h['id'] == 'vent_heat_2')
        left = (math.cos(h['yaw']), -math.sin(h['yaw']))
        fork = ROUTE['points'][1]
        for label, change, words in (
                ('a field over the whole lane', dict(width=7.6, reach=7.6), 'less than 3 m of its lane free'),
                ('a field in the middle', dict(x=h['x'] + left[0] * 1.8, z=h['z'] + left[1] * 1.8), 'less than 3 m of its lane free'),
                ('a gap at the wall', dict(width=2.0, reach=2.0), 'slip past on the wrong side'),
                ('a field on the road', dict(route=None), 'stand on a route'),
                ('a field on an unknown route', dict(route='nowhere'), 'stands on a shortcut'),
                ('a field over the fork', dict(x=fork['x'], z=fork['z']), 'reaches the main road'),
                ('a field in the air', dict(y=h['y'] + 2), 'height of the lane'),
                ('a field without a frame', dict(yaw=None), 'own frame'),
                ('a field that blows', dict(carry=3.0), 'carries nobody'),
                ('a field that stops a kart', dict(speed=.3), 'top speed scrub'),
                ('a field nobody can steer on', dict(grip=.3), 'grate grip'),
                ('a field that holds a kart fast', dict(traction=.1), 'grate traction'),
                ('a field nobody can turn on', dict(lat=2.0), 'grate lateral limit'),
                ('the values of a heat field on a grate of the road', dict(cue=None, route=None), 'grate traction must be .5-1'),
                ('a field without a warning', dict(telegraph=.7), 'telegraph of at least 1.0 s')):
            errors = self.errors(**change)
            self.assertTrue(any(words in e for e in errors), (label, errors[:3]))


if __name__ == '__main__':
    unittest.main()
