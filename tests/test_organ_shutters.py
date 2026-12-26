"""Sprint 6 C03-T11: the Cathedral's hazard H3, the Organ Shutters (`organ_shutter_1` and `organ_shutter_2`, both at node 342 on the west run of the final nave). It is the shared `gate` solid in a
new place, not a new mechanism: the timing comes from gimmicks.stage/extent and the contact from gimmicks.collide. The behaviour (the real contact window, the picture against the solid, the AI lane,
the silence) is proved by tests/cathedral_shutters.lua, tests/hazard_contract.lua and tests/audio_hazard_cues.lua; this file pins the data, the placement, the hand-made loft, the registration, the
puddle that left the footprint and the validator rule."""
import json
import math
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'validation'))
sys.path.insert(0, str(ROOT / 'tools' / 'asset_import'))
import expanded  # noqa: E402
import puddle_plan  # noqa: E402

WORLD = ROOT / 'game/worlds/metal/cathedral_of_ash'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = {e['id']: e for e in json.loads((WORLD / 'life.json').read_text())}
POINTS = TRACK['points']
BEAT = 60.0 / 74
PAIR = [h for h in TRACK['timed_hazards'] if h['id'].startswith('organ_shutter_')]


def frame(node, x, z):
    """(forward, lateral) of a world point in the road frame of a Lua node (1-based), the frame of landings.frame."""
    p, q = POINTS[node - 1], POINTS[node]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    dx, dz = x - p['x'], z - p['z']
    return dx * math.sin(yaw) + dz * math.cos(yaw), dx * math.cos(yaw) - dz * math.sin(yaw)


def glb(name):
    data = (ROOT / 'assets/processed/metal' / (name + '.glb')).read_bytes()
    length = struct.unpack('<I', data[12:16])[0]
    return data, json.loads(data[20:20 + length])


LAP = sum(math.hypot(POINTS[i % len(POINTS)]['x'] - POINTS[i - 1]['x'], POINTS[i % len(POINTS)]['z'] - POINTS[i - 1]['z']) for i in range(1, len(POINTS) + 1))


def distance(n0, n1):
    """Metres of road between two nodes, the short way round the lap."""
    lo, hi = sorted((n0, n1))
    d = sum(math.hypot(POINTS[i]['x'] - POINTS[i - 1]['x'], POINTS[i]['z'] - POINTS[i - 1]['z']) for i in range(lo, hi))
    return min(d, LAP - d)


class OrganShutterRows(unittest.TestCase):
    def test_two_rows_one_shape(self):
        self.assertEqual([h['id'] for h in PAIR], ['organ_shutter_1', 'organ_shutter_2'])
        for h in PAIR:
            for key, value in dict(kind='gate', cue='organ', reach=7.5, length=1.0, strike=1.2, extended=1.6, retract=1.2, creep=1.5, offset=0.0).items():
                self.assertEqual(h[key], value, h['id'] + ' ' + key)
            self.assertNotIn('penalty', h, 'a contact, not a hit')
        self.assertEqual([h['side'] for h in PAIR], [1, -1], 'one bank on each side of the road')
        self.assertEqual({h['node'] for h in PAIR}, {342}, 'both close on one node')

    def test_whole_beats_and_a_long_warning(self):
        for h in PAIR:
            self.assertAlmostEqual(h['period'] / BEAT, 16, delta=.01)
            self.assertAlmostEqual(h['telegraph'] / BEAT, 3, delta=.01)
            self.assertAlmostEqual((h['offset'] / BEAT) % 1, 0, delta=.01)
            self.assertGreaterEqual(h['telegraph'], 1.0)
        for key in ('period', 'telegraph', 'strike', 'extended', 'retract', 'creep', 'length', 'reach'):
            self.assertEqual(PAIR[0][key], PAIR[1][key], key)

    def test_nothing_is_solid_through_the_warning(self):
        """The validator's own extent: `gate` is solid from `creep / reach + .02` of the slide, so a creep of 1.5 m of a 7.5 m reach (.2) is not yet a wall."""
        h = PAIR[0]
        idle = h['period'] - h['telegraph'] - h['strike'] - h['extended'] - h['retract']
        for k in range(int(h['telegraph'] * 50)):
            self.assertEqual(expanded.hazard_extent(h, idle + k / 50 + h['offset']), 0, 'warning at %.2f s' % (k / 50))
        live = [t / 50 for t in range(int(h['period'] * 50)) if expanded.hazard_extent(h, t / 50 + h['offset']) > 0]
        self.assertTrue(3.0 <= len(live) / 50 <= 4.5, len(live) / 50)
        self.assertGreaterEqual(h['period'] - len(live) / 50 - h['telegraph'], 3.0, 'a real stretch of open road')

    def test_the_validator_accepts_the_rows_and_closes_the_corridor_rule(self):
        self.assertEqual(expanded.check(TRACK), [])
        broken = json.loads(json.dumps(TRACK))
        for h in broken['timed_hazards']:
            if h['id'].startswith('organ_shutter_'):
                h['reach'] = 11.0
        self.assertTrue(any('closing together leaves only' in e for e in expanded.check(broken)), 'a pair that closes the road is refused')
        short = json.loads(json.dumps(TRACK))
        for h in short['timed_hazards']:
            if h['id'].startswith('organ_shutter_'):
                h['telegraph'] = .3
        self.assertTrue(any('telegraph' in e for e in expanded.check(short)), 'a short warning is refused')

    def test_a_marked_corridor_stays_open(self):
        for h in PAIR:
            p = POINTS[h['node'] - 1]
            wall = p['width'] / 2 + TRACK['shoulder'] - .25
            free = p['width'] - 2 * (h['reach'] - (wall - p['width'] / 2))
            self.assertTrue(10.0 <= free <= 12.0, free)
            self.assertAlmostEqual(wall, 12.75, delta=.01)


class OrganShutterPlacement(unittest.TestCase):
    def test_west_run_of_the_final_nave_on_a_straight(self):
        zone = next(z for z in TRACK['art_zones'] if z['nodes'][0] <= 342 <= z['nodes'][1])
        self.assertEqual(zone['id'], 'final_nave')
        headings = [math.atan2(POINTS[i]['x'] - POINTS[i - 1]['x'], POINTS[i]['z'] - POINTS[i - 1]['z']) for i in range(337, 348)]
        self.assertEqual(len(headings), 11)
        for heading in headings:
            self.assertAlmostEqual((heading - headings[0] + math.pi) % (2 * math.pi) - math.pi, 0.0, delta=.02, msg='one straight, 11 nodes')

    def test_clear_of_every_gate_respawn_pad_ramp_route_and_other_trap(self):
        for h in PAIR:
            for gate in TRACK['checkpoints']:
                self.assertGreaterEqual(abs(gate['node'] - h['node']), 3, gate['id'])
            for r in TRACK['respawns']:
                self.assertGreaterEqual(abs(r['node'] - h['node']), 3, r['id'] if 'id' in r else r)
            for pad in TRACK['boost_pads']:
                self.assertGreaterEqual(abs(pad['node'] - h['node']), 10)
            for ramp in TRACK['ramps']:
                if 'node' in ramp:
                    self.assertGreaterEqual(abs(ramp['node'] - h['node']), 20)
            for route in TRACK['shortcuts']:
                self.assertTrue(h['node'] < route['node'] - 3 or h['node'] > route['exit_node'] + 3, route['id'])
            self.assertGreaterEqual(h['node'], TRACK['marks']['jump_landing'] + 10)
        others = [o for o in TRACK['timed_hazards'] if not o['id'].startswith('organ_shutter_')]
        self.assertEqual(len(others), 8)          # C03-T12: the Stone Drips (node 381, 232 m after the pair) is the eighth row besides the pair
        self.assertGreaterEqual(min(distance(o['node'], 342) for o in others), 200, 'the nearest other trap is far away: the pair is a row of its own (C03-T12: Stone Drips, about 232 m after it; was 250 m while the pair was the last trap of the lap)')
        self.assertGreaterEqual(distance(342, TRACK['pitlane']['entry_node']), 60)
        self.assertGreaterEqual(distance(342, TRACK['marks']['finale_chicane']), 150)

    def test_run_up_respawn_replaces_the_interval_one(self):
        respawns = {r['node']: r for r in TRACK['respawns']}
        self.assertIn(334, respawns, 'the run-up respawn 8 nodes before the pair')
        self.assertEqual(respawns[334].get('kind', respawns[334].get('id')), 'shutter_run')
        self.assertNotIn(338, respawns, 'the interval respawn inside the pair\'s window is dropped by the generator')
        self.assertTrue(40 <= distance(334, 342) <= 60)

    def test_no_puddle_in_the_footprint_window(self):
        """A puddle is aquaplaning above 17 m/s. Puddle 17 of the Cathedral (node 345, 4 m radius, 1.2 m off the middle) lay in the corridor the pair closes on; the puddle planner now keeps
        every node within 4 of the hazard clear and weather_content.py checks it."""
        weather = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())
        nodes = [p['node'] for p in weather['puddles']['cathedral_of_ash']]
        self.assertNotIn(345, nodes)
        self.assertEqual(len(nodes), 15)          # C03-T12: puddle 381 left the footprint window of the Stone Drips (19 -> 18); C03-T14: 28 threw karts into the wall (18 -> 17); C03-T16: 179 threw karts into the fallen column (17 -> 16); rework package: 105 pushed karts into the ring wall (16 -> 15)
        blocked = puddle_plan.blocked_nodes(TRACK, len(POINTS))
        self.assertTrue(all(n not in blocked for n in nodes), [n for n in nodes if n in blocked])
        for n in range(338, 347):
            self.assertIn(n, blocked)


class OrganShutterWhatYouSee(unittest.TestCase):
    def test_pipes_are_the_a07_module_bound_to_the_hazard(self):
        for h in PAIR:
            entry = LIFE[h['id'] + '_pipes']
            self.assertEqual(entry['asset'], 'cath-organ-shutter')
            c = entry['environment_animation']
            self.assertEqual((c['type'], c['hazard'], c['axis'], c['sign'], c['travel']), ('timed', h['id'], 'x', h['side'], h['reach']))
            self.assertAlmostEqual(entry['scale'] * 5.0, h['reach'], delta=.01, msg='the 5.0 m module is scaled to the footprint')
            p = POINTS[h['node'] - 1]
            wall = p['width'] / 2 + TRACK['shoulder'] - .25
            forward, lateral = frame(h['node'], entry['position'][0], entry['position'][2])
            self.assertAlmostEqual(forward, 0.0, delta=.05)
            self.assertAlmostEqual(h['side'] * lateral, wall + h['reach'] / 2, delta=.05, msg='parked behind the barrier line')

    def test_lamp_on_the_barrier_line_before_each_bank(self):
        for h in PAIR:
            beacon = LIFE[h['id'] + '_beacon']
            self.assertEqual(beacon['asset'], 'cath-beacon-lamp')
            self.assertTrue(beacon['environment_animation']['lamp'] and beacon['environment_animation']['fixed'])
            self.assertEqual(beacon['environment_animation']['hazard'], h['id'])
            nodes = range(h['node'] - 10, h['node'] + 1)
            near = min(nodes, key=lambda i: (POINTS[i - 1]['x'] - beacon['position'][0]) ** 2 + (POINTS[i - 1]['z'] - beacon['position'][2]) ** 2)
            before = distance(near, h['node']) - h['length'] / 2
            self.assertTrue(14 <= before <= 30, before)

    def test_loft_and_case_behind_the_barrier(self):
        for h in PAIR:
            p = POINTS[h['node'] - 1]
            wall = p['width'] / 2 + TRACK['shoulder'] - .25
            def here(m):
                forward, lateral = frame(h['node'], m['position']['x'], m['position']['z'])
                return abs(forward) < 3 and h['side'] * lateral > wall      # on this side of the road, behind the barrier

            lofts = [m for m in TRACK['landmarks'] if m['asset'].endswith('cath-organ-loft.glb') and here(m)]
            cases = [m for m in TRACK['landmarks'] if m['asset'].endswith('cath-organ-shutter-frame.glb') and here(m)]
            self.assertEqual((len(lofts), len(cases)), (1, 1), h['id'])
            self.assertAlmostEqual(h['side'] * frame(h['node'], lofts[0]['position']['x'], lofts[0]['position']['z'])[1], wall + .2, delta=.05)
            self.assertAlmostEqual(h['side'] * frame(h['node'], cases[0]['position']['x'], cases[0]['position']['z'])[1], wall + .2 + 4.7, delta=.05)
            self.assertEqual(cases[0]['scale'], [1.25, 1.25, 1.25])
            self.assertAlmostEqual(lofts[0]['position']['y'], p['y'], delta=.05, msg='the loft deck is the height of the road')


class OrganShutterSilence(unittest.TestCase):
    def test_every_audio_model_skips_the_organ_gate(self):
        for path, needle in (('game/core/audio/ambience.lua', 'elseif h.kind=="gate" and h.cue=="organ" then'),
                             ('tests/audio_hazard_cues.lua', 'hazard.kind=="gate" and hazard.cue=="organ" then return {} end'),
                             ('tools/audio_pipeline/content.py', "h['kind']=='gate' and h.get('cue')=='organ'"),
                             ('tools/audio_pipeline/world_mix.py', "h['kind'] == 'gate' and h.get('cue') == 'organ'")):
            self.assertIn(needle, (ROOT / path).read_text(), path)


class OrganLoftAsset(unittest.TestCase):
    def test_the_loft_is_one_surface_with_vertex_colour(self):
        _, doc = glb('cath-organ-loft')
        self.assertEqual(len(doc['meshes']), 1)
        self.assertEqual([m['name'] for m in doc['materials']], ['Surface'])
        primitive = doc['meshes'][0]['primitives'][0]
        self.assertEqual(sorted(primitive['attributes']), ['COLOR_0', 'NORMAL', 'POSITION'])
        self.assertEqual(doc['accessors'][primitive['indices']]['count'] // 3, 300)
        self.assertEqual(doc['accessors'][primitive['attributes']['COLOR_0']]['type'], 'VEC4')
        self.assertNotIn('images', doc, 'no textures')

    def test_the_loft_is_the_size_the_layout_assumes(self):
        _, doc = glb('cath-organ-loft')
        box = next(a for a in doc['accessors'] if a['type'] == 'VEC3' and 'min' in a and 'max' in a and a['max'][0] > 5)
        self.assertAlmostEqual(box['min'][0], 0, delta=.01, msg='origin at the road-side edge')
        self.assertAlmostEqual(box['max'][0], 9.8, delta=.01)
        self.assertAlmostEqual(box['max'][2] - box['min'][2], 4.46, delta=.02)
        self.assertAlmostEqual(box['max'][1], 1.22, delta=.02, msg='kerb height above the deck')
        self.assertAlmostEqual(box['min'][1], -5.2, delta=.02, msg='the podium reaches the ground below the viaduct deck')

    def test_registered_with_licence_readme_presentation_and_collection(self):
        registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())['local_assets']
        entry = next(e for e in registry if e['id'] == 'cathedral-organ-shutters-c03-t11')
        self.assertEqual(entry['license'], 'LicenseRef-Project-Original')
        self.assertIn('cath-organ-loft', entry['output'])
        readme = (ROOT / 'assets/blender/metal/README.md').read_text()
        self.assertIn('| cath-organ-loft |', readme)
        self.assertIn('Sprint 6 C03-T11: placed unchanged', readme)
        presentation = json.loads((ROOT / 'assets/presentation.json').read_text())
        self.assertEqual(presentation['cath-organ-shutter']['factory'], 'env_cath_organ_shutter')
        collection = (ROOT / 'game/main/race_cathedral_of_ash.collection').read_text()
        self.assertIn('env_cath_organ_shutter', collection)
        for ext in ('model', 'go', 'factory'):
            self.assertTrue((ROOT / 'game/content/environment' / ('cath-organ-shutter.' + ext)).is_file())


if __name__ == '__main__':
    unittest.main()
