"""Sprint 6 T04-T06 and T04-T12: the Stormwalk Connector, shortcut B of Thunderforge (route id `broken_bridge`) and its Storm Crosswind, hazard H4 (`stormwalk_wind`). The behaviour is proved by tests/thunderforge_stormwalk.lua,
tests/hazard_contract.lua and tests/audio_hazard_cues.lua; this file pins the data, the placement, the registration of the modules and the validator rule for a wind."""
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

WORLD = ROOT / 'game/worlds/metal/machine_reign'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = [e for e in json.loads((WORLD / 'life.json').read_text()) if e.get('environment_animation', {}).get('hazard') == 'stormwalk_wind']
WIND = next(h for h in TRACK['timed_hazards'] if h['id'] == 'stormwalk_wind')
ROUTES = {r['id']: r for r in TRACK['shortcuts']}
ROUTE = ROUTES['broken_bridge']
FORK = TRACK['points'][TRACK['marks']['bridge_entry'] - 1]          # the metres of the chord start here; the route itself starts two nodes up the road (T04-T15)
MODULES = ('tf-stormwalk-truss', 'tf-stormwalk-landing', 'tf-wind-field', 'tf-wind-lamp', 'tf-wind-sock', 'tf-wind-gust')


def chord(x, z):
    """(metres from the fork, metres to the driver's left) on the straight from the fork to the merge."""
    a, b = FORK, ROUTE['points'][-1]
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = x - a['x'], z - a['z']
    return dx * math.sin(h) + dz * math.cos(h), dx * math.cos(h) - dz * math.sin(h)


class StormwalkRoute(unittest.TestCase):
    def test_one_route_with_its_own_place(self):
        self.assertEqual(ROUTE['name'], 'STORMWALK CONNECTOR')
        self.assertEqual([r['id'] for r in TRACK['shortcuts']], ['broken_bridge', 'furnace_cut', 'maintenance_cut'], 'the bridge was improved, no second route was added')
        spans = sorted((r['node'], r['exit_node']) for r in TRACK['shortcuts'])
        self.assertTrue(all(a[1] < b[0] for a, b in zip(spans, spans[1:])), 'no two shortcuts leave or bypass the same stretch')
        pit = TRACK['pitlane']
        self.assertTrue(pit['exit_node'] < ROUTE['node'] and ROUTE['exit_node'] < pit['entry_node'], 'the pit lane lies elsewhere')

    def test_a_fall_is_set_back_to_the_loop(self):
        self.assertTrue(ROUTE['node'] < ROUTE['fall_node'] < (ROUTE['node'] + ROUTE['exit_node']) / 2)
        for node in (ROUTE['node'], ROUTE['exit_node'] + 3, ROUTE['node'] + 3):
            track = copy.deepcopy(TRACK)
            if node == ROUTE['node'] + 3:                        # right behind the fork, and no respawn on the way there
                track['respawns'] = [r for r in track['respawns'] if not ROUTE['node'] <= r['node'] <= node]
            next(r for r in track['shortcuts'] if r['id'] == 'broken_bridge')['fall_node'] = node
            self.assertTrue(any('fall_node' in e for e in expanded.check(track)), node)

    def test_the_wind_ends_before_the_ramp_and_begins_after_the_road(self):
        s, v = chord(WIND['x'], WIND['z'])
        self.assertLess(abs(v), .05)
        self.assertGreaterEqual(s - WIND['length'] / 2, 33)
        self.assertLessEqual(s + WIND['length'] / 2, 42, 'the ramp begins at 52 m: 10 m to get straight again (T04-T12)')
        self.assertAlmostEqual(WIND['period'] / .5, round(WIND['period'] / .5), places=6, msg='on the beat of 120 BPM')

    def test_the_scene(self):
        self.assertEqual(sorted(e['asset'] for e in LIFE), ['tf-wind-gust', 'tf-wind-lamp', 'tf-wind-sock', 'tf-wind-sock'])
        placed = {l['asset'].rsplit('/', 1)[-1][:-4]: l for l in TRACK['landmarks']}
        for name in ('tf-stormwalk-truss', 'tf-stormwalk-landing', 'tf-wind-field'):
            self.assertIn(name, placed)
            self.assertNotIn('collision_boxes', placed[name], 'the deck keeps its open edges')
        gust = next(e for e in LIFE if e['asset'] == 'tf-wind-gust')
        self.assertLess(chord(gust['position'][0], gust['position'][2])[1], -ROUTE['width'] / 2, 'the gust starts beside the deck, on the windward side')
        self.assertAlmostEqual(math.remainder(gust['yaw'] - WIND['yaw'] - math.pi / 2, math.tau), 0, places=3, msg='and crosses it to the lee side')

    def test_the_picture_shows_the_field(self):
        """The painted rungs and the streaks of the gust lie where the wind blows, not beside it (T04-T12: the field got shorter, the models with it)."""
        def box(name, axis):
            data = (ROOT / 'assets/processed/metal' / (name + '.glb')).read_bytes()
            doc = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
            a = [doc['accessors'][p['attributes']['POSITION']] for m in doc['meshes'] for p in m['primitives']]
            return min(q['min'][axis] for q in a), max(q['max'][axis] for q in a)
        marks = next(l for l in TRACK['landmarks'] if l['asset'].endswith('tf-wind-field.glb'))
        self.assertAlmostEqual(math.hypot(marks['position']['x'] - WIND['x'], marks['position']['z'] - WIND['z']), 0, places=2)
        gust = next(e for e in LIFE if e['asset'] == 'tf-wind-gust')
        self.assertAlmostEqual(chord(gust['position'][0], gust['position'][2])[0], chord(WIND['x'], WIND['z'])[0], places=2)
        for name, axis in (('tf-wind-field', 2), ('tf-wind-gust', 0)):
            lo, hi = box(name, axis)
            self.assertLessEqual(max(-lo, hi), WIND['length'] / 2 + .3, name + ' is longer than the wind')
            self.assertGreaterEqual(hi - lo, WIND['length'] - 1.0, name + ' leaves a part of the wind unmarked')

    def test_the_merge_is_in_view(self):
        """The truss on the landing side has nothing tall on the side of the loop: its left side hid karts on the loop from 46 to 25 m before the merge."""
        data = (ROOT / 'assets/processed/metal/tf-stormwalk-landing.glb').read_bytes()
        n = struct.unpack('<I', data[12:16])[0]
        doc, blob = json.loads(data[20:20 + n]), data[28 + n:]
        for mesh in doc['meshes']:
            for primitive in mesh['primitives']:
                a = doc['accessors'][primitive['attributes']['POSITION']]
                at = doc['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)
                points = struct.iter_unpack('<3f', blob[at:at + a['count'] * 12])
                self.assertEqual([p for p in points if p[0] > 2.9 and p[1] > 1.0], [])
        self.assertNotIn('tf-bridge-truss', json.dumps(TRACK['landmarks']), 'the straight truss is gone')

    def test_modules_are_registered_and_plain(self):
        registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())
        text = json.dumps(registry)
        catalog = json.loads((ROOT / 'assets/presentation.json').read_text())
        for name in MODULES:
            data = (ROOT / 'assets/processed/metal' / (name + '.glb')).read_bytes()
            doc = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
            self.assertEqual([n['name'] for n in doc['nodes']], [name])
            self.assertEqual([m['name'] for m in doc['materials']], ['Surface'])
            self.assertNotIn('images', doc)
            self.assertTrue(name in text, name + ' has no licence entry')
        for name in ('tf-wind-lamp', 'tf-wind-sock', 'tf-wind-gust'):
            self.assertEqual(catalog[name]['track'], 'machine_reign')


class WindRule(unittest.TestCase):
    def errors(self, **change):
        track = copy.deepcopy(TRACK)
        wind = next(h for h in track['timed_hazards'] if h['id'] == 'stormwalk_wind')
        for key, value in change.items():
            if value is None:
                wind.pop(key)
            else:
                wind[key] = value
        return expanded.check(track)

    def test_the_real_one_passes(self):
        self.assertEqual(self.errors(), [])

    def test_broken_winds_are_found(self):
        a, b = FORK, ROUTE['points'][-1]
        h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])

        def at(s):
            return dict(x=a['x'] + math.sin(h) * s, z=a['z'] + math.cos(h) * s)
        for label, change, words in (
                ('a wind that takes grip', dict(grip=.7), 'only carries the kart'),
                ('a wind nobody can hold', dict(carry=9.0), 'wind carry'),
                ('a wind without a carry', dict(carry=None), 'own frame'),
                ('a wind on the road', dict(route=None), 'only a wind, a gust and a heat field stand on a route'),
                ('a wind on an unknown route', dict(route='nowhere'), 'deck of a shortcut'),
                ('a wind over the fork', at(20), 'reaches the main road'),
                ('a wind on the ramp', at(50), 'before the ramp'),
                ('the first field, 4 m before the ramp', dict(at(41), length=14.0), 'before the ramp'),
                ('a wind beside the deck', dict(x=WIND['x'] + 6), 'leaves the deck'),
                ('a wind under the deck', dict(y=WIND['y'] - 5), 'height of the deck'),
                ('a wind that punishes', dict(penalty=.7), 'no penalty'),
                ('a wind without a warning', dict(telegraph=.7), 'telegraph'),
                ('a wind wider than the deck', dict(width=9.0, reach=9.0), 'as wide as the deck')):
            found = self.errors(**change)
            self.assertTrue(any(words in e for e in found), label + ' is not reported: ' + '; '.join(found))


if __name__ == '__main__':
    unittest.main()
