"""Sprint 6 C03-T12: the Cathedral's hazard H4, Stone Drips (`stone_drips` at node 381, the inside of the last bend). It is the shared `grate` surface with a new cue, not a new mechanism: the timing
comes from gimmicks.stage/extent and the grip from zones.grates. The behaviour (the real window, the warning objects, the sound routing, the combination of all four families) is proved by
tests/cathedral_drips.lua, tests/hazard_contract.lua and tests/audio_hazard_cues.lua; this file pins the data, the placement, the registration of the new model and the validator rule."""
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
FIELD = next(h for h in TRACK['timed_hazards'] if h['id'] == 'stone_drips')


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


class StoneDripsRow(unittest.TestCase):
    def test_one_row_one_shape(self):
        for key, value in dict(kind='grate', cue='drips', reach=8.0, length=11.0, grip=.62, traction=.72, steer=.92, lat=8.0, speed=1.0, charge=1.0, strike=.30, extended=1.30, retract=.45, creep=0.0,
                               offset=0.0, node=381, side=1).items():
            self.assertEqual(FIELD[key], value, key)
        self.assertNotIn('penalty', FIELD)
        self.assertNotIn('push', FIELD)

    def test_whole_beats_and_a_long_warning(self):
        self.assertAlmostEqual(FIELD['period'] / BEAT, 10, delta=.01)
        self.assertAlmostEqual(FIELD['telegraph'] / BEAT, 3, delta=.01)
        self.assertGreaterEqual(FIELD['telegraph'], 1.0)
        fog = [h for h in TRACK['timed_hazards'] if h.get('cue') == 'fog']
        self.assertTrue(fog and all(abs(h['period'] - FIELD['period']) > 1 for h in fog), 'its own cycle: never in step with the fog')

    def test_live_window_and_quiet(self):
        """The live window of a grate is where the extension reaches `solid` (gimmicks.extent): the same cycle the validator measures."""
        live = [t / 50 for t in range(int(FIELD['period'] * 50)) if expanded.hazard_extent(FIELD, t / 50 + FIELD['offset']) > 0]
        seconds = len(live) / 50
        self.assertTrue(1.2 <= seconds <= 2.0, seconds)
        self.assertGreaterEqual(FIELD['period'] - seconds - FIELD['telegraph'], 1.2)

    def test_the_validator_accepts_the_row_and_names_the_cue(self):
        errors = expanded.check(TRACK)
        self.assertEqual([e for e in errors if 'stone_drips' in e], [])
        broken = json.loads(json.dumps(TRACK))
        for h in broken['timed_hazards']:
            if h['id'] == 'stone_drips':
                h['cue'] = 'smoke'
        self.assertTrue(any('unknown grate cue' in e for e in expanded.check(broken)))
        again = json.loads(json.dumps(TRACK))
        for h in again['timed_hazards']:
            if h['id'] == 'stone_drips':
                h['grip'] = 1.0
        self.assertTrue(any('grate grip' in e for e in expanded.check(again)), 'a slick may not lose its grip penalty')
        stop = json.loads(json.dumps(TRACK))
        for h in stop['timed_hazards']:
            if h['id'] == 'stone_drips':
                h['grip'] = .4
        self.assertTrue(any('grate grip' in e for e in expanded.check(stop)), 'and may not be a stop')

    def test_a_slick_not_a_film(self):
        """The other kind of surface: less grip and a lower cornering cap than the fog, and no drag at all."""
        for fog in (h for h in TRACK['timed_hazards'] if h.get('cue') == 'fog'):
            self.assertLess(FIELD['grip'], fog['grip'])
            self.assertLess(FIELD['traction'], fog['traction'])
            self.assertLess(FIELD['lat'], fog['lat'])
            self.assertGreater(FIELD['speed'], fog['speed'])
        self.assertEqual(FIELD['speed'], 1.0)
        self.assertEqual(FIELD['charge'], 1.0)
        # at the speed cap of the bend the surface asks for more than the field gives: it runs wide, it does not stop
        p = POINTS[FIELD['node'] - 1]
        a, b, c = POINTS[FIELD['node'] - 3], POINTS[FIELD['node'] - 1], POINTS[FIELD['node'] + 1]
        ab, bc, ca = (math.hypot(q['x'] - r['x'], q['z'] - r['z']) for q, r in ((b, a), (c, b), (c, a)))
        area = abs((b['x'] - a['x']) * (c['z'] - a['z']) - (c['x'] - a['x']) * (b['z'] - a['z'])) / 2
        radius = ab * bc * ca / (4 * area)
        need = p['speed'] ** 2 / radius
        self.assertTrue(FIELD['lat'] < need < FIELD['lat'] + 6, (radius, need))


class StoneDripsPlacement(unittest.TestCase):
    def test_the_inside_of_the_last_bend_clear_of_gates_respawns_pads_and_traps(self):
        n = FIELD['node']
        turn = sum(math.atan2(POINTS[i + 1]['x'] - POINTS[i]['x'], POINTS[i + 1]['z'] - POINTS[i]['z']) - math.atan2(POINTS[i]['x'] - POINTS[i - 1]['x'], POINTS[i]['z'] - POINTS[i - 1]['z'])
                   for i in range(n - 3, n + 4))
        self.assertGreater(turn, 0.5, 'a left bend, as driven')
        self.assertEqual(FIELD['side'], 1 if turn > 0 else -1, 'the INSIDE of the bend: the apex')
        for gate in TRACK['checkpoints']:
            self.assertGreaterEqual(abs(gate['node'] - n), 3)
        for r in TRACK['respawns']:
            self.assertGreaterEqual(abs(r['node'] - n), 3)
        for pad in TRACK['boost_pads']:
            self.assertGreaterEqual(abs(pad['node'] - n), 5, pad['id'])
        self.assertTrue(TRACK['marks']['finale_chicane'] + 5 < n <= 388 - 5)
        zone = next(z for z in TRACK['art_zones'] if z['nodes'][0] <= n <= z['nodes'][1])
        self.assertEqual(zone['id'], 'final_nave')
        for other in TRACK['timed_hazards']:
            if other['id'] != 'stone_drips':
                self.assertGreaterEqual(distance(other['node'], n), 200, other['id'])
        self.assertGreater(n, TRACK['pitlane']['entry_node'] + 20)

    def test_no_landing_is_followed_by_the_field(self):
        """A landing of the two jumps may not lead into the field: the nearest ramp is hundreds of metres of road behind it."""
        for ramp in TRACK['ramps']:
            if 'node' in ramp and ramp['node']:
                self.assertGreaterEqual(distance(ramp['node'], FIELD['node']), 400, ramp['id'])

    def test_no_puddle_on_the_footprint(self):
        """The puddle plan keeps four nodes of road around every hazard clear (a puddle changes the grip as well)."""
        count = len(POINTS)
        blocked = puddle_plan.blocked_nodes(TRACK, count)
        weather = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())
        for pud in weather['puddles']['cathedral_of_ash']:
            self.assertNotIn(pud['node'] % count, {(FIELD['node'] + d) % count for d in range(-4, 5)}, 'puddle %s' % pud['node'])
        self.assertIn(FIELD['node'] % count, blocked)

    def test_a_free_lane_remains(self):
        p = POINTS[FIELD['node'] - 1]
        wall = p['width'] / 2 + TRACK['shoulder'] - .25
        self.assertGreaterEqual(p['width'] - max(0, FIELD['reach'] - (wall - p['width'] / 2)), 11.0)

    def test_the_gap_to_the_shutters_holds_a_full_cycle(self):
        """225 m of road between the pair and the field: at the lap's speeds (22-28 m/s) it is 8-10 s, a whole cycle of the drips."""
        gap = distance(342, FIELD['node'])
        self.assertTrue(200 <= gap <= 260, gap)
        self.assertGreaterEqual(gap / 28, FIELD['period'] * .95)


class StoneDripsHardware(unittest.TestCase):
    def setUp(self):
        self.p = POINTS[FIELD['node'] - 1]
        self.wall = self.p['width'] / 2 + TRACK['shoulder'] - .25

    def test_slabs_rings_and_beacon_lie_over_the_footprint(self):
        slabs = [LIFE['stone_drips_slab_1'], LIFE['stone_drips_slab_2']]
        for e in slabs:
            c = e['environment_animation']
            self.assertEqual(e['asset'], 'cath-stone-drip')
            self.assertEqual((c['type'], c['hazard'], c['axis']), ('timed', 'stone_drips', 'y'))
            forward, lateral = frame(FIELD['node'], e['position'][0], e['position'][2])
            self.assertAlmostEqual(FIELD['side'] * lateral, self.wall - FIELD['reach'] / 2, delta=.1)
            self.assertAlmostEqual(5.02 * e['scale'], FIELD['reach'], delta=.1)
            self.assertAlmostEqual(self.p['y'] - e['position'][1], .075, delta=.005, msg='dry: under the deck')
            self.assertAlmostEqual(e['position'][1] + c['travel'] - self.p['y'], .02, delta=.005, msg='live: over the deck')
        fa, fb = (frame(FIELD['node'], e['position'][0], e['position'][2])[0] for e in slabs)
        self.assertAlmostEqual(abs(fa - fb), 3.46 * slabs[0]['scale'], delta=.05, msg='side by side, no gap, no overlap')
        self.assertAlmostEqual(abs(fa - fb) + 3.46 * slabs[0]['scale'], FIELD['length'], delta=.1)
        rings = LIFE['stone_drips_rings']
        self.assertEqual(rings['asset'], 'cath-stone-drip-warn')
        self.assertTrue(rings['environment_animation']['shadow'] and rings['environment_animation']['hazard'] == 'stone_drips')
        forward, lateral = frame(FIELD['node'], rings['position'][0], rings['position'][2])
        self.assertAlmostEqual(forward, 0, delta=.5)
        self.assertAlmostEqual(FIELD['side'] * lateral, self.wall - FIELD['reach'] / 2, delta=.1)
        self.assertAlmostEqual(4.64 * rings['scale'], FIELD['reach'], delta=.1)
        beacon = LIFE['stone_drips_beacon']
        self.assertEqual(beacon['asset'], 'cath-beacon-lamp')
        self.assertTrue(beacon['environment_animation']['lamp'] and beacon['environment_animation']['fixed'])
        self.assertEqual(len([e for e in LIFE.values() if e.get('environment_animation', {}).get('hazard') == 'stone_drips']), 4)

    def test_gallery_and_three_spouts(self):
        cornice = [m for m in TRACK['landmarks'] if m['asset'].endswith('cath-drip-cornice.glb')]
        spouts = [m for m in TRACK['landmarks'] if m['asset'].endswith('cath-drip-spout.glb')]
        self.assertEqual((len(cornice), len(spouts)), (1, 3))
        forward, lateral = frame(FIELD['node'], cornice[0]['position']['x'], cornice[0]['position']['z'])
        self.assertAlmostEqual(forward, 0, delta=.5)
        self.assertTrue(self.wall + .5 < FIELD['side'] * lateral < self.wall + 3, 'behind the barrier line')
        for m, along in zip(sorted(spouts, key=lambda m: frame(FIELD['node'], m['position']['x'], m['position']['z'])[0]), (-2.7, 0, 2.7)):
            f, l = frame(FIELD['node'], m['position']['x'], m['position']['z'])
            self.assertAlmostEqual(f, along, delta=.3)
            self.assertAlmostEqual(m['position']['y'], 4.2, delta=.05)
            self.assertTrue(self.wall - FIELD['reach'] < FIELD['side'] * l < self.wall, 'hanging over the field')


class StoneDripsAssets(unittest.TestCase):
    def test_the_cornice_model(self):
        _, doc = glb('cath-drip-cornice')
        self.assertEqual(len(doc['meshes']), 1)
        self.assertEqual([n['name'] for n in doc['nodes']], ['cath-drip-cornice'])
        self.assertEqual([m['name'] for m in doc['materials']], ['Surface'])
        primitive = doc['meshes'][0]['primitives'][0]
        self.assertEqual(sorted(primitive['attributes']), ['COLOR_0', 'NORMAL', 'POSITION'])
        self.assertEqual(doc['accessors'][primitive['indices']]['count'] // 3, 288)
        self.assertEqual(doc['accessors'][primitive['attributes']['COLOR_0']]['type'], 'VEC4')
        self.assertNotIn('images', doc, 'no textures')
        box = doc['accessors'][primitive['attributes']['POSITION']]
        size = [round(box['max'][i] - box['min'][i], 2) for i in range(3)]
        self.assertEqual(size, [8.6, 5.1, 4.55])
        self.assertEqual((box['min'][1], box['min'][0] + box['max'][0]), (0, 0), 'origin on the ground, centred along the road')
        self.assertGreater(box['max'][2], 3.0, 'the front (+z) carries the gutter slab toward the road')

    def test_the_a07_modules_are_unchanged(self):
        """The three modules of the A07 kit are placed byte for byte as delivered (their hashes are the ones of the registered kit)."""
        import hashlib
        expected = {'cath-stone-drip': '6d889c6dd5c3a003fb42bc3d72d0b39ddf6513f401ee82e9e1d85930784a8c49',
                    'cath-stone-drip-warn': '13db7d65cd8351bc12ef316945c43da99c42b6757b2a4ebf6dfaed6cd84a9788',
                    'cath-drip-spout': 'cbdfbaf458423f71646279eeffe9a4cb84c66ea30c90bd0c5f8e806f08c0f2fd'}
        for name, digest in expected.items():
            self.assertEqual(hashlib.sha256((ROOT / 'assets/processed/metal' / (name + '.glb')).read_bytes()).hexdigest(), digest, name)

    def test_registered_with_licence_catalog_and_readme(self):
        registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())['local_assets']
        entry = next(e for e in registry if e['id'] == 'cathedral-stone-drips-c03-t12')
        self.assertEqual(entry['license'], 'LicenseRef-Project-Original')
        self.assertIn('cath-drip-cornice', entry['output'])
        readme = (ROOT / 'assets/blender/metal/README.md').read_text()
        self.assertIn('| cath-drip-cornice |', readme)
        for name in ('cath-stone-drip', 'cath-stone-drip-warn', 'cath-drip-spout'):
            self.assertTrue(any('`' + name + '`' in line and 'C03-T12' in line for line in readme.splitlines()), name)
        presentation = json.loads((ROOT / 'assets/presentation.json').read_text())
        collection = (ROOT / 'game/main/race_cathedral_of_ash.collection').read_text()
        for name, factory in (('cath-stone-drip', 'env_cath_stone_drip'), ('cath-stone-drip-warn', 'env_cath_stone_drip_warn')):
            self.assertEqual(presentation[name]['factory'], factory)
            self.assertIn(factory, collection)
            for ext in ('model', 'go', 'factory'):
                self.assertTrue((ROOT / 'game/content/environment' / ('%s.%s' % (name, ext))).is_file())


class StoneDripsSilence(unittest.TestCase):
    def test_the_audio_tools_skip_the_field(self):
        sys.path.insert(0, str(ROOT / 'tools' / 'audio_pipeline'))
        import world_mix
        world = world_mix.read_json(world_mix.WORLDS / 'cathedral_of_ash.json')
        events = sum((world_mix.cue_events(world, TRACK, name) for name in ('steam_vent', 'structure_creak', 'grate_hiss', 'grate_warm', 'press_thud')), [])
        self.assertFalse([e for e in events if e[1] == 'stone_drips'], 'stone drips ask the bank for no cue')


if __name__ == '__main__':
    unittest.main()
