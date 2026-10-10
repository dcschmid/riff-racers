"""Multi-track pipeline: paths, closure solver, elevation geometry and the new track schema rules."""
import copy, importlib.util, json, math, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
spec = importlib.util.spec_from_file_location('validator', ROOT / 'tools/validation/validate.py')
validator = importlib.util.module_from_spec(spec); spec.loader.exec_module(validator)
import expanded, shell_assets, track_paths
from layout_closure import solve
from layout_path import Path as Line
from track_geometry import geometry, deck_geometry, route_geometry, ramps, has_elevation, MAX_GRADE


def load():
    return json.loads((ROOT / 'game/worlds/metal/track.json').read_text())


def errors(track):
    registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())
    return validator.validate(track, registry)


class Paths(unittest.TestCase):
    def test_legacy_and_generated_layouts(self):
        legacy = track_paths.TrackPaths(dict(id='iron_chorus', world_id='metal', runtime_module='game.worlds.metal.track'))
        self.assertTrue(legacy.legacy)
        self.assertEqual(str(legacy.track_json), 'game/worlds/metal/track.json')
        self.assertEqual(str(legacy.glb('c01_arena')), 'assets/processed/metal/circuit/metal-circuit-c01_arena.glb')
        self.assertEqual(str(legacy.race_collection), 'game/main/main.collection')
        new = track_paths.TrackPaths(dict(id='razorline_riot', world_id='metal', runtime_module='game.worlds.metal.razorline_riot.track'))
        self.assertFalse(new.legacy)
        self.assertEqual(str(new.track_json), 'game/worlds/metal/razorline_riot/track.json')
        self.assertEqual(str(new.model('c01_start')), 'game/worlds/metal/razorline_riot/circuit_c01_start.model')
        self.assertEqual(str(new.race_collection), 'game/main/race_razorline_riot.collection')
        self.assertEqual(str(new.glb_dir), 'assets/processed/metal/razorline_riot')

    def test_registry_tracks_resolve(self):
        for paths in track_paths.tracks(ROOT):
            self.assertTrue((ROOT / paths.track_json).is_file(), paths.id)

    def test_every_track_runs_three_laps_with_a_twelve_slot_grid(self):
        for paths in track_paths.tracks(ROOT):
            data = json.loads((ROOT / paths.track_json).read_text())
            self.assertEqual(data['laps'], 3, paths.id)
            self.assertEqual(data['max_grid_size'], 12, paths.id)
            self.assertGreaterEqual(len(data['spawns']), 12, paths.id)


class Closure(unittest.TestCase):
    def build(self, free):
        p = Line(0, 0, 0, 's', elevation=True)
        p.start(width=12, speed=20)
        p.straight(free[0], 12, 20, rise=3, ease='smooth')
        p.arc(90, 40, 12, 20, rise=-1.5)
        p.straight(free[1], 12, 20)
        p.arc(90, 40, 12, 20, rise=-1.5)
        p.straight(100, 12, 20)
        p.arc(90, 40, 12, 20)
        p.straight(100, 12, 20)
        p.arc(90 + free[2], 40, 12, 20)
        return p

    def test_position_and_heading_close(self):
        start = (0, 0, 0)
        free = solve(self.build, (60, 140, 8), start, [(5, 400), (5, 400), (-30, 30)])
        p = self.build(free)
        self.assertLess(math.hypot(p.x, p.z), 1e-5)
        self.assertLess(abs((p.heading + math.pi) % (2 * math.pi) - math.pi), 1e-6)
        self.assertLess(abs(p.y), 1e-9)
        self.assertTrue(all('y' in n for n in p.nodes))

    def test_flat_paths_never_write_height(self):
        p = Line(0, 0, 0, 's'); p.start(); p.straight(30, 12, 20); p.arc(90, 20, 12, 20)
        self.assertFalse(any('y' in n for n in p.nodes))


class ElevatedGeometry(unittest.TestCase):
    def climb(self, rise=6):
        """Up over nodes 0-8, down over 8-16, flat elsewhere (the lap closes at height 0)."""
        track = load()
        for i, p in enumerate(track['points']):
            p['y'] = round(rise * i / 8, 3) if i < 8 else round(rise * (16 - i) / 8, 3) if i < 16 else 0
        return track

    def test_flat_track_is_unchanged(self):
        # Every registry track is elevated now, so flatten a copy: no `y` anywhere must take the legacy flat path.
        track = load()
        for p in track['points']: p.pop('y', None)
        for r in track['shortcuts']:
            for p in r['points']: p.pop('y', None)
        road, walls, _ = geometry(track)
        self.assertFalse(has_elevation(track))
        self.assertEqual(deck_geometry(track), [])
        self.assertTrue(all(piece[1] == -.16 and piece[7] == 0 and type(piece[7]) is int for piece in road))
        self.assertTrue(all(piece[1] == .65 and type(piece[7]) is int for piece in walls))

    def test_elevated_pieces_follow_the_slope(self):
        track = self.climb()
        road, walls, _ = geometry(track)
        sloped = [r for r in road if r[7] != 0]
        self.assertTrue(any(r[7] < 0 for r in sloped) and any(r[7] > 0 for r in sloped))   # up = negative pitch
        self.assertTrue(any(w[7] != 0 for w in walls))
        decks = deck_geometry(track)
        self.assertTrue(decks)
        top = max(r[1] for r in road)
        self.assertGreater(top, 4.5)
        self.assertTrue(all(d[3] > 13 for d in decks))                  # road + shoulders + walls

    def test_route_ramps_and_air_legs(self):
        track = load()
        route = copy.deepcopy(track['shortcuts'][0])
        route['points'][2]['air'] = True
        track['shortcuts'] = [route]
        self.assertEqual(len(route_geometry(track)), len(route['points']) - 2)   # the air leg has no deck
        track['ramps'] = [dict(id='hi', route=route['id'], point=1, offset=0, length=8, width=5, height=1, impulse=6)]
        piece = ramps(track)[0]
        self.assertAlmostEqual(piece[1], .5 - .12 + route['points'][1]['y'], places=6)


class Schema(unittest.TestCase):
    def setUp(self):
        self.track = load()

    def check(self, mutate, message):
        track = copy.deepcopy(self.track); mutate(track)
        found = errors(track)
        self.assertTrue(any(message in e for e in found), (message, found[:4]))

    def test_good_track_has_no_errors(self):
        self.assertEqual(errors(self.track), [])

    def test_hazard_kinds_and_pair_fairness(self):
        h = self.track['timed_hazards'][0]
        def kind(t): t['timed_hazards'][0]['kind'] = 'laser'
        self.check(kind, 'unknown hazard kind')
        def pair(t):
            # The 16 m road with 4 m shoulders needs rams longer than the road's free lane to close it.
            a = copy.deepcopy(t['timed_hazards'][0]); a.update(id='mirror', side=-a['side'], reach=10, kind='doom')
            t['timed_hazards'][0]['reach'] = 10
            t['timed_hazards'].append(a)
        self.check(pair, 'closing together leaves only')
        self.assertEqual(h['side'] in (-1, 1), True)

    def test_new_zone_shapes(self):
        def frost(t): t['grip_zones'] = [dict(id='f', kind='frost', **{'from': 10, 'to': 20}, offset=0, width=40, grip=.5, steer=1.1, charge=1.3)]
        self.check(frost, 'leaves the road')
        def mult(t): t['grip_zones'] = [dict(id='f', kind='frost', **{'from': 10, 'to': 20}, offset=0, width=4, grip=.05, steer=1.1)]
        self.check(mult, 'multipliers out of range')
        def belt(t): t['conveyors'] = [dict(id='b', x=900, z=900, yaw=0, length=10, width=4, push=10)]
        self.check(belt, 'not on a road or route')
        def belt_push(t): t['conveyors'] = [dict(id='b', node=5, length=10, width=4, push=99)]
        self.check(belt_push, 'invalid conveyor')
        def pad_kind(t): t['boost_pads'][0]['kind'] = 'lava'
        self.check(pad_kind, 'unknown boost pad kind')
        def pad_shape(t): t['boost_pads'][0].update(length=-1, width=3)
        self.check(pad_shape, 'invalid rectangular pad')

    def test_route_kinds(self):
        def drop(t): t['shortcuts'][0]['kind'] = 'drop'
        self.check(drop, 'drop route needs an airborne leg')
        def air(t): t['shortcuts'][0]['points'][2]['air'] = True
        self.check(air, 'only a drop route may have airborne legs')
        def ramp(t): t['ramps'].append(dict(id='r', variant='risk', route=t['shortcuts'][0]['id'], point=1, offset=0, length=8, width=5, height=1.7, impulse=9))
        self.check(ramp, 'a route ramp needs an airborne leg')
        def jump(t):
            t['shortcuts'][0]['points'][2]['air'] = True
            t['ramps'].append(dict(id='r', variant='risk', route=t['shortcuts'][0]['id'], point=1, offset=0, length=8, width=5, height=1.7, impulse=9))
        track = copy.deepcopy(self.track); jump(track)
        found = errors(track)
        self.assertFalse(any('airborne' in e for e in found), found)
        def penalty(t): t['shortcuts'][1]['wall_penalty'] = dict(min_severity=0, speed_factor=2)
        self.check(penalty, 'invalid wall penalty')
        def endpoint(t): t['points'][t['shortcuts'][0]['node'] - 1]['y'] = 2.0
        self.check(endpoint, 'height differs')

    def test_elevation_rules(self):
        def steep(t):
            for i, p in enumerate(t['points'][:6]): p['y'] = i * 3.0
        self.check(steep, 'grade')
        def flat_ramp(t):
            n = t['ramps'][0]['node']
            for i in range(max(0, n - 3), n + 4): t['points'][i]['y'] = (i - n + 3) * .5
        self.check(flat_ramp, 'flat approach')
        def start(t):
            for p in t['points'][:3]: p['y'] = .5
        self.check(start, 'finish line must sit at height 0')

    def test_levels_must_not_overlap(self):
        track = self.track
        a, b = 20, 120
        for p in track['points']: p['y'] = 0
        track['points'][b]['x'], track['points'][b]['z'] = track['points'][a]['x'], track['points'][a]['z']
        track['points'][b]['y'] = 8
        found = expanded.check(track)
        self.assertTrue(any('overlap in plan view' in e for e in found))


class RegistryFields(unittest.TestCase):
    def setUp(self):
        self.worlds = json.loads((ROOT / 'game/content/worlds.json').read_text())
        self.tracks = json.loads((ROOT / 'game/content/tracks.json').read_text())

    def test_mureka_block(self):
        good = dict(music_id='mureka.metal.x', status='pending', genre='Thrash Metal', bpm=176, hooks=dict(race='a', results='b', final_lap='c'))
        self.assertEqual(shell_assets.validate_mureka(good, 'x'), [])
        for key, value in [('music_id', ''), ('status', 'done'), ('bpm', 5), ('hooks', {'race': 'a'}), ('hooks', {'race': 'a', 'results': 'b', 'warp': 'c'})]:
            bad = copy.deepcopy(good); bad[key] = value
            self.assertTrue(shell_assets.validate_mureka(bad, 'x'), key)

    def test_overlay_module_must_exist(self):
        self.tracks[0]['overlay'] = 'game.worlds.metal.nope.overlay'
        self.assertIn('missing track overlay module', shell_assets.validate(self.worlds, self.tracks))
        self.tracks[0]['mureka'] = {'music_id': ''}
        self.assertTrue(any('mureka' in e for e in shell_assets.validate(self.worlds, self.tracks)))


if __name__ == '__main__':
    unittest.main()
