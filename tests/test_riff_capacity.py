"""Tests for tools/riff_capacity (Defold capacity analyzer). Synthetic projects keep them hermetic; a few checks read the real repo and skip without a build."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from riff_capacity import analysis, build, change, check, errors, gate, graph, runtime, spawn, textproto  # noqa: E402
from riff_capacity.project import GameProject, Limits, verify_keys  # noqa: E402

GOOD = '[model]\nmax_count = 4096\n[factory]\nmax_count = 4096\n[collection]\nmax_instances = 8192\n[physics]\nmax_collision_object_count = 8192\n[sound]\nmax_component_count = 1024\n[particle_fx]\nmax_count = 1024\n'
OLD = '[model]\nmax_count = 304\n[collection]\nmax_instances = 2048\n[physics]\nmax_collision_object_count = 1536\n[sound]\nmax_component_count = 192\n[particle_fx]\nmax_count = 256\n'   # game.project before 5463bba


def glb(joints):
    body = json.dumps({'skins': [{'joints': list(range(joints))}] if joints else []}).encode()
    body += b' ' * (-len(body) % 4)
    return b'glTF' + struct.pack('<II', 2, 20 + len(body)) + struct.pack('<I', len(body)) + b'JSON' + body


def write(root, rel, text):
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text) if isinstance(text, str) else path.write_bytes(text)


class TextProto(unittest.TestCase):
    def test_nested_repeated_and_escapes(self):
        m = textproto.parse('name: "a"\ninstances { id: "x" position { x: 1.5 y: -2 } }\ninstances { id: "y" }\nflag: true\nmode: LOOP_FORWARD\ndata: "k: \\"v\\"\\nn: 3"')
        self.assertEqual([i['id'][0] for i in m['instances']], ['x', 'y'])
        self.assertEqual(m['instances'][0]['position'][0]['y'], [-2])
        self.assertEqual(m['flag'], [True])
        self.assertEqual(m['mode'], ['LOOP_FORWARD'])
        self.assertEqual(textproto.parse(m['data'][0]), {'k': ['v'], 'n': [3]})

    def test_rejects_broken_input(self):
        for bad in ('a { b: 1', 'a: "open', '}'):
            with self.assertRaises(textproto.TextProtoError):
                textproto.parse(bad)


class Graph(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        r = self.tmp.name
        write(r, 'a/prop.go', 'components { id: "model" component: "/a/prop.model" }\n')
        write(r, 'a/prop.model', 'mesh: "/a/p.glb"\n')
        write(r, 'a/prop.factory', 'prototype: "/a/prop.go"\n')
        write(r, 'a/rig.go', 'components { id: "model" component: "/a/rig.model" }\n')
        write(r, 'a/rig.model', 'mesh: "/a/r.glb"\nskeleton: "/a/r.glb"\n')               # create_go_bones not mentioned
        write(r, 'a/rig_off.model', 'mesh: "/a/r.glb"\nskeleton: "/a/r.glb"\ncreate_go_bones: false\n')
        write(r, 'a/r.glb', glb(7))
        write(r, 'a/sub.collection', 'name: "sub"\ninstances { id: "p" prototype: "/a/prop.go" }\n')
        data = ('components { id: "f" component: "/a/prop.factory" }\ncomponents { id: "f2" component: "/a/prop.factory" }\n'
                'embedded_components { id: "c" type: "collisionobject" data: "mass: 0" }')
        quoted = data.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
        write(r, 'a/root.collection', 'name: "root"\ninstances { id: "r" prototype: "/a/rig.go" }\ncollection_instances { id: "s" collection: "/a/sub.collection" }\n'
              'embedded_instances { id: "e" data: "%s" }\n' % quoted)

    def test_counts_follow_the_hierarchy(self):
        comp = graph.Project(self.tmp.name).collection('/a/root.collection')
        self.assertEqual(comp.instances, 3)                                     # rig + nested prop + embedded
        self.assertEqual((comp.counts['model'], comp.counts['factory'], comp.counts['collisionobject']), (2, 2, 1))
        self.assertEqual([f['prototype'] for f in comp.factories], ['/a/prop.go'] * 2)

    def test_bones_default_on_and_opt_out(self):
        project = graph.Project(self.tmp.name)
        self.assertEqual(project.collection('/a/root.collection').bones, 7)       # Defold 1.14.0 default: one game object per bone
        write(self.tmp.name, 'a/rig.model', 'mesh: "/a/r.glb"\nskeleton: "/a/r.glb"\ncreate_go_bones: false\n')
        self.assertEqual(graph.Project(self.tmp.name).collection('/a/root.collection').bones, 0)

    def test_cycle_is_an_error(self):
        write(self.tmp.name, 'a/loop.collection', 'name: "l"\ncollection_instances { id: "x" collection: "/a/loop.collection" }\n')
        with self.assertRaises(ValueError):
            graph.Project(self.tmp.name).collection('/a/loop.collection')


class Check(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(check.status(79, 100, 'modelled'), 'OK')
        self.assertEqual(check.status(80, 100, 'modelled'), 'WARN')
        self.assertEqual(check.status(100, 100, 'modelled'), 'WARN')
        self.assertEqual(check.status(101, 100, 'modelled'), 'FAIL')
        self.assertEqual(check.status(None, 100, 'unknown'), 'UNKNOWN')
        self.assertEqual(check.status(10, None, 'modelled'), 'UNKNOWN')

    def test_bounds_never_overclaim(self):
        self.assertEqual(check.status(500, 100, 'upper-bound'), 'UNKNOWN')       # an upper bound above the limit proves nothing
        self.assertEqual(check.status(50, 100, 'upper-bound'), 'OK')
        self.assertEqual(check.status(50, 100, 'lower-bound'), 'UNKNOWN')        # a lower bound below the limit proves nothing
        self.assertEqual(check.status(150, 100, 'lower-bound'), 'FAIL')
        self.assertEqual(check.status(64, 64, 'budget'), 'INFO')

    def test_known_304_306_conflict(self):
        """The original Frostfire Run / Imani Reed failure: 306 model components needed, 304 configured."""
        limits = Limits(GameProject('x', '[model]\nmax_count = 304\n'))
        rows = check.rows_for_world('frostfire_run', 'Frostfire Run', limits, {'pit': {'model': 306, 'instances': 10}})
        model = next(r for r in rows if r['key'] == 'model.max_count')
        self.assertEqual((model['status'], model['required'], model['configured'], model['suggested']), ('FAIL', 306, 304, 384))
        self.assertIn('model.max_count', check.recommendation(rows, limits))
        self.assertEqual(check.recommendation(rows, limits)['model.max_count'][0], 384)

    def test_recommendation_rounding_and_policy(self):
        self.assertEqual(check.suggest(306, 'dynamic'), 384)
        self.assertEqual(check.suggest(7, 'static'), 12)
        self.assertIsNone(check.suggest(64, 'budget'))
        self.assertIsNone(check.suggest(None, 'dynamic'))

    def test_recommendation_never_lowers_a_value(self):
        limits = Limits(GameProject('x', '[model]\nmax_count = 4096\n'))
        rows = check.rows_for_world('w', 'W', limits, {'grid': {'model': 100}})
        self.assertEqual(check.recommendation(rows, limits), {})


class Spawn(unittest.TestCase):
    def test_racer_factories_follow_view_lua(self):
        kart = {'factory': '#k', 'wheels': [0] * 4, 'wheel_factory': '#wr', 'front_wheel_factory': '#wf', 'steering_wheel': {'factory': '#s'},
                'handbrake_lever': {'factory': '#l'}, 'pedals': {'factory': '#p', 'brake': {'position': [0, 0, 0]}, 'gas': {'position': [0, 0, 0]}, 'followers': [{'factory': '#f1'}]}, 'front_calipers': [{'factory': '#c'}]}
        self.assertEqual(spawn.racer_ids(kart, '#d'), ['#k', '#d', '#wf', '#wf', '#wr', '#wr', '#s', '#l', '#p', '#p', '#f1', '#c'])

    def test_spawn_sites_registry_matches_source(self):
        self.assertEqual(spawn.drift(ROOT), [], 'a factory.create call site is not modelled: update SPAWN_SITES / the matching term in tools/riff_capacity/spawn.py')


class Change(unittest.TestCase):
    TEXT = '[project]\ntitle = X\n\n[model]\n# keep me\nmax_count = 304\n\n[physics]\nscale = 1.0\n'

    def project(self, text=None):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        path = Path(self.tmp.name) / 'game.project'
        path.write_text(text or self.TEXT)
        return GameProject(path)

    def test_set_value_edits_adds_and_keeps_everything_else(self):
        out = change.set_value(self.TEXT, 'model.max_count', 384)
        self.assertEqual(out, self.TEXT.replace('max_count = 304', 'max_count = 384'))
        added = change.set_value(self.TEXT, 'physics.max_collisions', 99)
        self.assertIn('[physics]\nscale = 1.0\nmax_collisions = 99', added)
        new_section = change.set_value(self.TEXT, 'factory.max_count', 256)
        self.assertTrue(new_section.endswith('[factory]\nmax_count = 256\n'))
        self.assertIn('# keep me', new_section)

    def test_apply_refuses_without_explicit_approval(self):
        p = self.project()
        for approvals, who in (({}, 'owner'), ({'model.max_count': 384}, ''), ({'model.max_count': 384}, '   '), ({'model.max_count': 'lots'}, 'owner')):
            with self.assertRaises(change.NotApproved):
                change.apply(p, approvals, who, 'why', self.tmp.name, write=True)
        self.assertEqual(p.path.read_text(), self.TEXT)

    def test_dry_run_writes_nothing_and_write_logs_old_value(self):
        p = self.project()
        diff = change.apply(p, {'model.max_count': 384}, 'owner in chat', 'Frostfire 306 > 304', self.tmp.name)
        self.assertIn('-max_count = 304', diff)
        self.assertEqual(p.path.read_text(), self.TEXT)
        change.apply(p, {'model.max_count': 384}, 'owner in chat', 'Frostfire 306 > 304', self.tmp.name, write=True)
        self.assertIn('max_count = 384', p.path.read_text())
        logged = json.loads((Path(self.tmp.name) / change.LOG).read_text().splitlines()[-1])
        self.assertEqual((logged['old'], logged['new'], logged['approved_by']), ('304', 384, 'owner in chat'))
        self.assertEqual(change.rollback_values(self.tmp.name), {'model.max_count': '304'})

    def test_plan_is_a_diff_only(self):
        p = self.project()
        result = change.plan(p, {'model.max_count': (384, 'because')})
        self.assertIn('+max_count = 384', result['diff'])
        self.assertEqual(p.path.read_text(), self.TEXT)


class Errors(unittest.TestCase):
    def test_engine_messages_map_to_the_limit(self):
        cases = {
            'ERROR:GAMEOBJECT: The game object instance could not be created since the buffer is full (2048). Increase the capacity with collection.max_instances': 'collection.max_instances',
            "ERROR:GAMESYS: Factory could not be created since the buffer is full (128). Increase the 'factory.max_count' value in [game.project](defold://open?path=/game.project)": 'factory.max_count',
            "ERROR:GAMESYS: Model could not be created since the buffer is full (304). Increase the 'model.max_count' value in [game.project](defold://open?path=/game.project)": 'model.max_count',
            'ERROR:PHYSICS: Physics world buffer full, world could not be created.': 'physics.world_count',
            'WARNING:PARTICLE: Max number of emitters reached (64), some objects will not be rendered. Increase the capacity with particle_fx.max_emitter_count': 'particle_fx.max_emitter_count',
            "ERROR:SOUND: Out of sound data slots (128). Increase the project setting 'sound.max_sound_data'": 'sound.max_sound_data',
        }
        for line, key in cases.items():
            self.assertEqual(errors.classify(line)['key'], key, line)

    def test_follow_on_and_noise(self):
        self.assertEqual(errors.classify("ERROR:SCRIPT: life.lua:36: could not find component 'model' when resolving '(null)'")['kind'], 'follow_on')
        self.assertIsNone(errors.classify('INFO:ENGINE: Defold Engine 1.14.0'))
        self.assertEqual(errors.classify('ERROR:X: something is exceeded')['kind'], 'unmapped')

    def test_log_summary_counts_repeats(self):
        line = 'ERROR:GAMEOBJECT: The game object instance could not be created since the buffer is full (2048). Increase the capacity with collection.max_instances'
        found = errors.scan_log('\n'.join([line] * 3 + ['INFO: ok']))
        self.assertEqual((len(found), found[0]['count']), (1, 3))


class Runtime(unittest.TestCase):
    def test_measure_peak_is_the_smallest_clean_value(self):
        def fake(root, track, overrides, **kw):
            value = int(overrides['collection.max_instances'])
            overflow = [{'kind': 'limit', 'key': 'collection.max_instances'}] if value < 2117 else []
            return {'ready': True, 'overflow': overflow}
        with mock.patch.object(runtime, 'run_once', fake):
            self.assertEqual(runtime.measure_peak('.', 't', 'collection.max_instances', 2048, 4096)['peak'], 2117)

    def test_measure_peak_demands_a_failing_run_below(self):
        calls = []

        def fake(root, track, overrides, **kw):
            value = int(overrides['collection.max_instances'])
            calls.append(value)
            return {'ready': True, 'overflow': [{'kind': 'limit', 'key': 'collection.max_instances'}] if value < 2000 else []}
        with mock.patch.object(runtime, 'run_once', fake):
            self.assertEqual(runtime.measure_peak('.', 't', 'collection.max_instances', 2000, 2100)['peak'], 2000)
            self.assertIn(1999, calls)                                           # the minimum sits on the window edge: 1999 must have been run and failed
            self.assertEqual(runtime.measure_peak('.', 't', 'collection.max_instances', 2200, 2300)['peak'], None)    # true minimum below the window: not reported

    def test_measure_peak_refuses_to_guess(self):
        with mock.patch.object(runtime, 'run_once', lambda *a, **k: {'ready': True, 'overflow': [{'kind': 'limit', 'key': 'k'}]}):
            self.assertIsNone(runtime.measure_peak('.', 't', 'k', 1, 10)['peak'])
        with mock.patch.object(runtime, 'run_once', lambda *a, **k: {'ready': False, 'overflow': []}):
            self.assertIsNone(runtime.measure_peak('.', 't', 'k', 1, 10)['peak'])


class RealProject(unittest.TestCase):
    """Reads the repository itself. Config is fixed through project_text so the result does not depend on the working-tree game.project."""

    @classmethod
    def setUpClass(cls):
        cls.good = analysis.analyse(ROOT, project_text=GOOD)

    def test_all_five_tracks_with_twelve_racers(self):
        tracks = [k for k in self.good['worlds'] if k not in ('app', 'presentation')]
        self.assertEqual(sorted(tracks), sorted(['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']))
        for k in tracks:
            racers = [t for t in self.good['worlds'][k]['terms'] if t['term'].startswith('racer ')]
            self.assertEqual(len(racers), 12, k)

    def test_imani_on_frostfire_brings_her_bones(self):
        terms = {t['term']: t for t in self.good['worlds']['frostfire_run']['terms']}
        imani = terms['racer imani_reed on neo_soul_kart']['counts']
        self.assertEqual(imani['bones'], 50)
        self.assertEqual(imani['model'], 10)                                     # driver, body, four wheels, steering, lever, two pedals
        self.assertGreaterEqual(self.good['worlds']['frostfire_run']['scenarios']['pit']['model'], 300)

    def test_oversized_config_has_no_errors_but_the_old_one_reproduces_the_failures(self):
        self.assertEqual(gate.evaluate(ROOT, project_text=GOOD)[0], [])
        errs = gate.evaluate(ROOT, project_text=OLD)[0]
        joined = '\n'.join(errs)
        self.assertIn('model.max_count=304', joined)
        self.assertIn('collection.max_instances=2048', joined)
        self.assertIn('factory.max_count=128', joined)

    def test_scan_matches_bob_when_built(self):
        project = graph.Project(ROOT)
        built = 0
        for scene in ('/game/main/main.collection', '/game/main/race_frostfire_run.collection'):
            compiled = build.compiled_collection(ROOT / 'build/default', scene)
            if compiled is None:
                continue
            built += 1
            self.assertEqual(build.compare_world(project.collection(scene), compiled), [], scene)
        if not built:
            self.skipTest('no build in build/default')

    def test_limit_inventory_matches_the_toolchain(self):
        jar, engine = ROOT / '.cache/defold/bob.jar', ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
        if not jar.is_file():
            self.skipTest('no bob.jar in .cache/defold')
        self.assertEqual(verify_keys(Limits(GameProject(ROOT / 'game.project')), jar, engine if engine.is_file() else None), [])


if __name__ == '__main__':
    unittest.main()
