"""Sprint 6 C03-T10: the Cathedral's hazard H2, Stage Fog (`stage_fog_1` at node 170 and `stage_fog_2` at node 243, the ruined gallery). It is the shared `grate` surface with a new cue, not a new
mechanism: the timing comes from gimmicks.stage/extent and the grip from zones.grates. The behaviour (the real window, the warning objects, the sound routing) is proved by tests/cathedral_fog.lua,
tests/hazard_contract.lua and tests/audio_hazard_cues.lua; this file pins the data, the placement, the registration of the two new assets and the validator rule."""
import json
import math
import struct
import unittest
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'validation'))
import expanded  # noqa: E402

WORLD = ROOT / 'game/worlds/metal/cathedral_of_ash'
TRACK = json.loads((WORLD / 'track.json').read_text())
LIFE = {e['id']: e for e in json.loads((WORLD / 'life.json').read_text())}
POINTS = TRACK['points']
BEAT = 60.0 / 74
FIELDS = [h for h in TRACK['timed_hazards'] if h['id'].startswith('stage_fog_')]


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


class StageFogRows(unittest.TestCase):
    def test_two_fields_one_row_shape(self):
        self.assertEqual([h['id'] for h in FIELDS], ['stage_fog_1', 'stage_fog_2'])
        for h in FIELDS:
            for key, value in dict(kind='grate', cue='fog', reach=7.5, length=12.0, grip=.78, traction=.85, steer=.95, lat=9.5, speed=.96, charge=1.0, strike=.30, extended=1.30, retract=.45, creep=0.0).items():
                self.assertEqual(h[key], value, h['id'] + ' ' + key)
            self.assertNotIn('penalty', h)
            self.assertNotIn('push', h)
        self.assertEqual([h['node'] for h in FIELDS], [170, 243])
        self.assertEqual([h['side'] for h in FIELDS], [1, -1], 'the outside of a left bend (right) and of a right bend (left)')

    def test_whole_beats_and_a_long_warning(self):
        for h in FIELDS:
            self.assertAlmostEqual(h['period'] / BEAT, 12, delta=.01)
            self.assertAlmostEqual(h['telegraph'] / BEAT, 3, delta=.01)
            self.assertAlmostEqual((h['offset'] / BEAT) % 1, 0, delta=.01)
            self.assertGreaterEqual(h['telegraph'], 1.0)

    def test_live_window_and_quiet(self):
        """The live window of a grate is where the extension reaches `solid` (gimmicks.extent): the same cycle the validator measures."""
        for h in FIELDS:
            live = [t / 50 for t in range(int(h['period'] * 50)) if expanded.hazard_extent(h, t / 50 + h['offset']) > 0]
            seconds = len(live) / 50
            self.assertTrue(1.2 <= seconds <= 2.0, seconds)
            self.assertGreaterEqual(h['period'] - seconds - h['telegraph'], 1.2)

    def test_the_validator_accepts_the_rows_and_names_the_cue(self):
        errors = expanded.check(TRACK)
        self.assertEqual([e for e in errors if 'stage_fog' in e], [])
        broken = json.loads(json.dumps(TRACK))
        for h in broken['timed_hazards']:
            if h['id'] == 'stage_fog_1':
                h['cue'] = 'smoke'
        self.assertTrue(any('unknown grate cue' in e for e in expanded.check(broken)))
        again = json.loads(json.dumps(TRACK))
        for h in again['timed_hazards']:
            if h['id'] == 'stage_fog_1':
                h['grip'] = 1.0
        self.assertTrue(any('grate grip' in e for e in expanded.check(again)), 'fog may not lose its grip penalty')

    def test_milder_than_the_gravel_and_never_a_stop(self):
        for h in FIELDS:
            self.assertGreater(h['grip'], .72)
            self.assertGreater(h['traction'], .80)
            self.assertGreater(h['speed'], .93)
            self.assertGreaterEqual(h['steer'], .9)


class StageFogPlacement(unittest.TestCase):
    def test_between_the_marks_and_clear_of_every_gate_respawn_and_other_trap(self):
        for h in FIELDS:
            for gate in TRACK['checkpoints']:
                self.assertGreaterEqual(abs(gate['node'] - h['node']), 3)
            for r in TRACK['respawns']:
                self.assertGreaterEqual(abs(r['node'] - h['node']), 3)
            for other in TRACK['timed_hazards']:
                if not other['id'].startswith('stage_fog_'):
                    self.assertGreaterEqual(abs(other['node'] - h['node']), 40, other['id'])
        self.assertTrue(TRACK['marks']['cloister_exit'] < FIELDS[0]['node'] < TRACK['marks']['gallery_entry'])
        self.assertTrue(TRACK['marks']['gallery_exit'] < FIELDS[1]['node'] < TRACK['marks']['gap_start'])

    def test_a_free_lane_remains(self):
        for h in FIELDS:
            p = POINTS[h['node'] - 1]
            wall = p['width'] / 2 + TRACK['shoulder'] - .25
            self.assertGreaterEqual(p['width'] - max(0, h['reach'] - (wall - p['width'] / 2)), 11.0)

    def test_the_patch_lies_over_the_footprint(self):
        for h in FIELDS:
            entry = LIFE[h['id'] + '_patch']
            self.assertEqual(entry['asset'], 'cath-fog-patch')
            self.assertTrue(entry['environment_animation']['shadow'] and entry['environment_animation']['hazard'] == h['id'])
            p = POINTS[h['node'] - 1]
            wall = p['width'] / 2 + TRACK['shoulder'] - .25
            forward, lateral = frame(h['node'], entry['position'][0], entry['position'][2])
            self.assertAlmostEqual(forward, 0.0, delta=.05)
            self.assertAlmostEqual(h['side'] * lateral, wall - h['reach'] / 2, delta=.05)
            self.assertTrue(p['y'] < entry['position'][1] < p['y'] + .2)
            self.assertNotIn('scale', entry, 'the patch is modelled at the size of the footprint')

    def test_beacon_and_machine(self):
        for h in FIELDS:
            beacon = LIFE[h['id'] + '_beacon']
            self.assertEqual(beacon['asset'], 'cath-beacon-lamp')
            self.assertTrue(beacon['environment_animation']['lamp'] and beacon['environment_animation']['fixed'])
            machines = [m for m in TRACK['landmarks'] if m['asset'].endswith('cath-fog-machine.glb')]
            p = POINTS[h['node'] - 1]
            wall = p['width'] / 2 + TRACK['shoulder'] - .25
            near = [m for m in machines if abs(frame(h['node'], m['position']['x'], m['position']['z'])[0]) < 2]
            self.assertEqual(len(near), 1, 'one fog machine at each field')
            forward, lateral = frame(h['node'], near[0]['position']['x'], near[0]['position']['z'])
            self.assertGreater(h['side'] * lateral, wall + .5, 'behind the barrier line, its horn reaches over it')
            self.assertLess(h['side'] * lateral, wall + 2.5)
            self.assertEqual(near[0]['scale'], [.85, .85, .85])


class StageFogAssets(unittest.TestCase):
    def test_the_two_models(self):
        for name, tris in (('cath-fog-machine', 308), ('cath-fog-patch', 100)):
            data, doc = glb(name)
            self.assertEqual(len(doc['meshes']), 1)
            self.assertEqual([m['name'] for m in doc['materials']], ['Surface'])
            primitive = doc['meshes'][0]['primitives'][0]
            self.assertEqual(sorted(primitive['attributes']), ['COLOR_0', 'NORMAL', 'POSITION'])
            self.assertEqual(doc['accessors'][primitive['indices']]['count'] // 3, tris)
            self.assertEqual(doc['accessors'][primitive['attributes']['COLOR_0']]['type'], 'VEC4')
            self.assertNotIn('images', doc, 'no textures')

    def test_the_patch_is_the_size_of_a_footprint(self):
        _, doc = glb('cath-fog-patch')
        box = next(a for a in doc['accessors'] if a['type'] == 'VEC3' and 'min' in a)
        self.assertAlmostEqual(box['max'][0] - box['min'][0], 7.5, delta=.05)
        self.assertAlmostEqual(box['max'][2] - box['min'][2], 12.0, delta=.3)
        self.assertEqual((box['min'][1], box['max'][1]), (0, 0), 'flat')

    def test_registered_with_licence_and_readme(self):
        registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())['local_assets']
        entry = next(e for e in registry if e['id'] == 'cathedral-stage-fog-c03-t10')
        self.assertEqual(entry['license'], 'LicenseRef-Project-Original')
        self.assertIn('cath-fog-machine', entry['output'])
        self.assertIn('cath-fog-patch', entry['output'])
        readme = (ROOT / 'assets/blender/metal/README.md').read_text()
        for name in ('cath-fog-machine', 'cath-fog-patch'):
            self.assertIn('| ' + name + ' |', readme)
        presentation = json.loads((ROOT / 'assets/presentation.json').read_text())
        self.assertEqual(presentation['cath-fog-patch']['factory'], 'env_cath_fog_patch')
        collection = (ROOT / 'game/main/race_cathedral_of_ash.collection').read_text()
        self.assertIn('env_cath_fog_patch', collection)
        for ext in ('model', 'go', 'factory'):
            self.assertTrue((ROOT / 'game/content/environment' / ('cath-fog-patch.' + ext)).is_file())


if __name__ == '__main__':
    unittest.main()
