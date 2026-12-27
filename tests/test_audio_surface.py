"""S4-16: the ground and the weather under a kart as the sound follows them (game/core/audio/ground.lua, feedback.lua, weather.lua) and the matrix that says which real state of the game each
sound belongs to (docs/engineering/audio-sprint-4/surface-audio-matrix.csv, tools/audio_pipeline/surface_matrix.py).

The Lua test runs in both interpreter lanes (the second without the real laps); the matrix is checked against the raw track, world and weather data by an independent derivation."""
import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402
import surface_matrix  # noqa: E402

MATRIX = ROOT / 'docs/engineering/audio-sprint-4/surface-audio-matrix.csv'
IDS = surface_matrix.IDS


def run_lane(prefix, interpreter=None):
    source = lua_suite.PRELUDE + prefix + "package.path='./?.lua;'..package.path\nrequire 'tests.audio_surface_matrix'"
    saved = os.environ.get('RIFF_QA_LUA')
    if interpreter:
        os.environ['RIFF_QA_LUA'] = interpreter
    try:
        code, output, _ = lua_suite.run_source(source)
    finally:
        if interpreter:
            if saved is None:
                os.environ.pop('RIFF_QA_LUA', None)
            else:
                os.environ['RIFF_QA_LUA'] = saved
    return code, output


def read(path):
    return json.loads((ROOT / path).read_text())


def table():
    return {row['row_id']: row for row in csv.DictReader(io.StringIO(MATRIX.read_text()))}


def track_ids(cell):
    return [part.split('(')[0] for part in cell.split(';') if part]


class SurfaceModel(unittest.TestCase):
    def test_rules_borders_fallbacks_weather_and_real_laps(self):
        code, output = run_lane('')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO SURFACE MATRIX PASS', output)
        self.assertIn('incl. a real lap on every track', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO SURFACE MATRIX PASS', output)


class Matrix(unittest.TestCase):
    def test_the_csv_is_the_generated_one_and_every_token_holds(self):
        self.assertEqual([], surface_matrix.check(MATRIX))

    def test_the_tracks_of_every_state_are_what_the_raw_data_says(self):
        """An independent derivation from the track, world and weather files (not the tool's own code path) for every state that depends on the track."""
        rows = table()
        weather = read('game/content/foundation/weather.json')
        metal, frost, snow, puddles, shelter, wet, thaw = [], [], [], [], [], [], []
        for track_id in IDS:
            world = read('game/content/audio/worlds/%s.json' % track_id)
            track = read(surface_matrix.track_file(track_id))
            profile = weather['profiles'][track_id]
            states = [weather['states'][name] for name in profile['allowed_weather']]
            if world.get('metal_routes'):
                metal.append(track_id)
            if any(zone.get('kind') == 'frost' for zone in track.get('grip_zones', [])):
                frost.append(track_id)
            if any(state['snow_cap'] > 0 for state in states):
                snow.append(track_id)
            if any(state['wet_cap'] > 0 for state in states):
                wet.append(track_id)
            if profile['ladder'] == 'snow':
                thaw.append(track_id)
            if weather['puddles'].get(track_id):
                puddles.append(track_id)
            if weather['shelter'].get(track_id):
                shelter.append(track_id)
        self.assertEqual(['razorline_riot', 'machine_reign', 'frostfire_run'], metal, 'the data: three tracks have a metal route')
        self.assertEqual(metal, track_ids(rows['G-04']['tracks']))
        self.assertEqual(snow, track_ids(rows['C-03']['tracks']))
        self.assertEqual(['frostfire_run'], snow, 'snow is Frostfire Run only')
        self.assertEqual(frost, track_ids(rows['C-04']['tracks']))
        self.assertEqual(frost, track_ids(rows['E-01']['tracks']))
        self.assertEqual(puddles, track_ids(rows['C-05']['tracks']))
        self.assertEqual(puddles, track_ids(rows['C-06']['tracks']))
        self.assertEqual(['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign'], puddles, 'Frostfire Run has no puddles')
        self.assertEqual(shelter, track_ids(rows['C-08']['tracks']))
        self.assertEqual(['iron_chorus', 'cathedral_of_ash', 'frostfire_run'], shelter, 'three tracks have a roof (Frostfire Run: the ice tunnel of the Glacier Cut, F05-T05)')
        self.assertEqual(wet + [t for t in thaw if t not in wet], track_ids(rows['C-02']['tracks']), 'the rain tracks, and a snow track by its melt water')
        self.assertEqual(wet, track_ids(rows['C-07']['tracks']))
        for row_id in ('G-01', 'G-02', 'G-05', 'G-06', 'G-07'):
            self.assertEqual(IDS, track_ids(rows[row_id]['tracks']), row_id + ': every track has asphalt, a pit lane, a kerb, a deck and a ground')
        # a shortcut route that is not metal: exactly the shortcuts of the track that its audio world does not list
        for track_id in IDS:
            world = read('game/content/audio/worlds/%s.json' % track_id)
            shortcuts = [route['id'] for route in read(surface_matrix.track_file(track_id)).get('shortcuts', [])]
            plain = [route for route in shortcuts if route not in world.get('metal_routes', [])]
            cell = {part.split('(')[0]: part for part in rows['G-03']['tracks'].split(';') if part}
            if plain:
                self.assertEqual('%s(%s)' % (track_id, ','.join(plain)), cell[track_id])
            else:
                self.assertNotIn(track_id, cell)

    def test_the_levels_the_matrix_quotes_are_the_ones_of_the_code(self):
        weather = (ROOT / 'game/core/audio/weather.lua').read_text()
        self.assertIn('step(wet,.12,.7)', weather)
        self.assertIn('step(snow,.1,.6)', weather)
        self.assertIn('(1+.35*drift)', weather)
        self.assertIn('(1+.4*drift)', weather)
        self.assertIn('.85+.45*speed', weather)
        self.assertIn('1-.65*(w.shelter or 0)', weather)
        rows = table()
        self.assertIn('0,12, 0,7', rows['C-02']['level'])
        self.assertIn('0,1, 0,6', rows['C-03']['level'])
        self.assertIn('65 %', rows['C-08']['level'])
        surfaces = (ROOT / 'game/content/audio/surfaces.lua').read_text()
        facts = surface_matrix.lua_facts()
        for class_name, expect in (('road', 'surface_road'), ('metal', 'surface_metal'), ('kerb', 'surface_kerb'), ('offroad', 'surface_offroad')):
            self.assertEqual(expect, facts['sound'][class_name]['sound'])
            self.assertIn('["sound"]="%s"' % expect, surfaces)
        # the levels of the rolling beds in the CSV are the generated content's
        self.assertIn('Pegel %s x' % facts['sound']['road']['gain'], rows['G-01']['level'])
        self.assertIn('Pegel %s x' % facts['sound']['metal']['gain'], rows['G-04']['level'])
        self.assertIn('Pegel %s x' % facts['sound']['kerb']['gain'], rows['G-05']['level'])
        self.assertIn('Pegel %s x' % facts['sound']['offroad']['gain'], rows['G-07']['level'])
        self.assertIn('DWELL %s s' % facts['timing']['dwell'], rows['G-01']['transition'])
        # the weather loops: the drift level by ground in feedback.lua is the one the CSV says
        feedback = (ROOT / 'game/core/audio/feedback.lua').read_text()
        self.assertIn('ground.is_offroad(state.surface) and .25 or state.surface=="metal" and .65 or .4', feedback)
        self.assertIn('0,4 road, 0,65 metal, 0,25 offroad und kerb', rows['G-10']['level'])

    def test_every_sound_type_in_use_has_a_real_state_and_nothing_is_mapped_to_a_state_that_does_not_exist(self):
        rows = table()
        sounds = {}
        for row in rows.values():
            for sound_id in filter(None, row['sound_ids'].split(';')):
                sounds.setdefault(sound_id, []).append(row)
        for sound_id in surface_matrix.DOMAIN_SOUNDS:
            self.assertIn(sound_id, sounds, sound_id + ' has no real state')
            self.assertTrue(any(r['tracks'] and r['status'] in ('COVERED', 'RESERVED') for r in sounds[sound_id]), sound_id + ' is mapped to no state that exists on a track')
        for row in rows.values():
            if row['status'] == 'NO_STATE':
                self.assertEqual('', row['tracks'] + row['sound_ids'], row['row_id'])
        # gravel, sand and grass: said not to exist, and no sound claims them
        gone = rows['G-08']
        self.assertEqual('NO_STATE', gone['status'])
        for sound_id in sounds:
            self.assertFalse(re.search(r'gravel|sand|grass|schotter', sound_id, re.I), sound_id)
        # the snow and ice sounds are not mapped to a track that cannot have snow
        for row_id in ('C-03', 'C-04'):
            self.assertEqual(['frostfire_run'], track_ids(rows[row_id]['tracks']))
        # every reserved state names the later package that owns it, and has a fallback today
        for row in rows.values():
            if row['status'] == 'RESERVED':
                self.assertRegex(row['owner_pkg'], r'S4-(17|18|19|26)')
                self.assertTrue(row['fallback'].strip(), row['row_id'] + ' needs a fallback')

    def test_the_check_notices_a_matrix_that_is_wrong(self):
        def broken(change):
            lines = list(csv.DictReader(io.StringIO(MATRIX.read_text())))
            change(lines)
            buffer = io.StringIO()
            writer = csv.DictWriter(buffer, fieldnames=surface_matrix.COLUMNS, lineterminator='\n')
            writer.writeheader()
            writer.writerows(lines)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'm.csv'
                path.write_text(buffer.getvalue())
                return surface_matrix.check(path)
        by_id = lambda rows, row_id: next(r for r in rows if r['row_id'] == row_id)

        def snow_on_iron_chorus(rows):
            by_id(rows, 'C-03')['tracks'] = 'iron_chorus;frostfire_run'
        self.assertTrue(any('not the generated one' in p for p in broken(snow_on_iron_chorus)), 'a state claimed on a track that cannot have it')

        def unknown_sound(rows):
            by_id(rows, 'G-05')['sound_ids'] = 'surface_gravel'
        self.assertTrue(any('surface_gravel is not a registered sound' in p for p in broken(unknown_sound)))

        def gravel_exists(rows):
            by_id(rows, 'G-08')['tracks'] = 'frostfire_run'
        self.assertTrue(any('does not exist must have no track' in p for p in broken(gravel_exists)))

        def dropped(rows):
            rows[:] = [r for r in rows if r['sound_ids'] != 'wx_splash']
        self.assertTrue(any('wx_splash is a sound of this domain and has no row' in p for p in broken(dropped)), 'a sound that lost its state')

        def bad_evidence(rows):
            by_id(rows, 'G-01')['evidence'] = 'test:tests/audio_surface_matrix.lua::this sentence is nowhere'
        self.assertTrue(any('token does not hold' in p for p in broken(bad_evidence)))

        def covered_nowhere(rows):
            by_id(rows, 'C-03')['tracks'] = ''
        self.assertTrue(any('exists on no track' in p for p in broken(covered_nowhere)))


TRIALS = ROOT / 'tests/fixtures/surface_trials_engine_1_14_1.json'


@unittest.skipUnless(TRIALS.exists(), 'the engine trials are not recorded yet')
class EngineTrials(unittest.TestCase):
    """What the real engine did (tools/audio_pipeline/surface_trials.py): the real kart drives over the road edge onto the ground; the ground model's counters of the audio debug line."""

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(TRIALS.read_text())

    def test_every_trial_ran_on_every_track_without_an_engine_error(self):
        self.assertEqual(IDS, list(sorted(self.data['cross'], key=IDS.index)), 'the crossing trials ran on all five tracks')
        for kind in ('cross', 'graze', 'follow'):
            for track_id, run in self.data[kind].items():
                self.assertEqual(len(run['trials']), run['trials_finished'], '%s %s: every trial finished' % (kind, track_id))
                self.assertEqual([], run['errors'], '%s %s: no engine error' % (kind, track_id))

    def test_the_sound_follows_the_ground_of_the_real_kart_and_nothing_else(self):
        for track_id, run in self.data['cross'].items():
            ground = run['ground']
            crossings = sum(1 for name in run['trial_surface_flips'] if name.startswith('edge_'))
            self.assertEqual(6, crossings)
            self.assertGreaterEqual(ground['changes'], crossings, track_id + ': at least one class change per crossing')
            self.assertLessEqual(ground['changes'], ground['raw'], track_id + ': the sound never changes more often than the material did')
            # the real kart went road -> off-road once per trial and was put back (the stuck rule or the next trial): 2 flips for 5 trials, 1 for the others (8 degrees: it stays on the ground).
            # Since the kerb is a class of its own, a crossing that stays on the kerb for the dwell is road -> kerb -> floor (two changes), a faster one road -> floor (one): 6 crossings and
            # 6 returns, plus one change for every kerb the sound followed, and none in between
            self.assertGreaterEqual(ground['starts']['kerb'], 1, track_id + ': the real kart was heard on the kerb')
            self.assertLessEqual(ground['starts']['kerb'], crossings, track_id + ': at most one kerb start per crossing')
            self.assertEqual(12 + ground['starts']['kerb'], ground['changes'], track_id + ': 6 crossings and 6 returns, plus one change per kerb start, and no change in between')
            self.assertEqual(0, ground['starts']['metal'], track_id + ': no metal route in these trials: the metal sound never starts')
            self.assertLessEqual(ground['starts']['offroad'], 6, track_id + ': at most one off-road start per crossing')
            self.assertEqual('road', ground['class'], track_id + ': the flush trial ends on the road')

    def test_what_the_engine_showed_about_short_touches(self):
        # The recording after the kerb became its own sound class shows ONE absorbed change in the real engine (Iron Chorus, the game pilot on the lanes along the edge): a change that was gone
        # before the dwell. Before that recording the counter was 0 in all 67 trials. The 8 Hz probe cannot see a touch shorter than 0.125 s, so the stays it did record are all long ones
        # (half a second at the least): that is how an absorbed touch (< 0.1 s) can be in the counter and not in the stays. Which touch it was is not recorded (NOT TESTED per touch).
        absorbed, shortest = 0, None
        for kind in ('cross', 'graze', 'follow'):
            for run in self.data[kind].values():
                absorbed += run['ground']['absorbed']
                for stays in run['trial_offroad_stays_s'].values():
                    for stay in stays:
                        shortest = stay if shortest is None else min(shortest, stay)
        self.assertGreaterEqual(absorbed, 1, 'the real engine absorbed a short change at least once in the recorded trials')
        self.assertGreaterEqual(shortest, 0.5, 'the shortest stay off the road that the 8 Hz probe recorded')

    def test_a_pilot_on_the_edge_stays_over_it_for_seconds_not_for_a_graze(self):
        # the game pilot on lanes along the road edge (its steering sways): where it touched the kerb at all it stayed 1.5 s or longer, never a graze under the dwell
        for track_id, run in self.data['follow'].items():
            touched = {key: stays for key, stays in run['trial_offroad_stays_s'].items() if stays and key.startswith('follow_')}
            self.assertTrue(touched, track_id + ': the pilot did touch the kerb on some lane')
            for key, stays in touched.items():
                self.assertTrue(all(stay >= 1.5 for stay in stays), '%s %s: %s' % (track_id, key, stays))


if __name__ == '__main__':
    unittest.main()
