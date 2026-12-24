"""S4-30: the duel mix. The Lua suite runs the model, the gain product, the REAL coordinator and the plan's hysteresis on random races (both interpreters); the rest is the yardstick (how the race songs move by
themselves), the wiring (what is read, what is not written, what is development only) and the numbers the real engine measured (tests/fixtures/chase_mix_engine_1_14_1.json)."""
import json
import os
import re
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools'))
import lua_suite  # noqa: E402
import chase_evidence as ce  # noqa: E402

MIX = (ROOT / 'game/core/audio/chase_mix.lua').read_text()
MUSIC = (ROOT / 'game/core/audio/music.lua').read_text()
PLAYER = (ROOT / 'game/core/audio/music_player.lua').read_text()
STATE = (ROOT / 'game/core/audio/music_state.lua').read_text()
FIXTURE = ROOT / 'tests/fixtures/chase_mix_engine_1_14_1.json'


def constant(name):
    return float(re.search(r'^M\.%s=(-?[\d.]+)' % name, MIX, re.M)[1])


def run_lane(interpreter=None, suite='tests.music_chase'):
    source = lua_suite.PRELUDE + "package.path='./?.lua;'..package.path\nrequire '%s'" % suite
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


class LuaSuite(unittest.TestCase):
    def test_the_duel_mix_suite_runs_on_both_interpreters(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MUSIC CHASE PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_duel_mix_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MUSIC CHASE PASS', output)


class Yardstick(unittest.TestCase):
    """The duel mix may not move faster than the music itself: the numbers are measured on the files that ship."""

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ce.NATURAL.read_text())

    def test_the_yardstick_is_what_the_files_that_ship_give(self):
        self.assertEqual(self.data, ce.measure_natural())

    def test_all_five_race_songs_are_measured(self):
        self.assertEqual({'cathedral_of_ash', 'frostfire_run', 'iron_chorus', 'machine_reign', 'razorline_riot'}, set(self.data['tracks']))

    def test_the_way_down_is_under_the_steepest_tenth_of_the_calmest_song(self):
        self.assertLessEqual(constant('MAX_DOWN'), self.data['calmest_p90_db_s'])

    def test_the_way_up_is_under_the_median_of_the_calmest_song(self):
        self.assertLessEqual(constant('MAX_UP'), self.data['calmest_median_db_s'])

    def test_the_way_up_is_slower_than_the_way_down(self):
        self.assertLess(constant('MAX_UP'), constant('MAX_DOWN'))
        self.assertGreater(constant('RELEASE'), constant('ATTACK'))

    def test_the_depth_is_heard_and_stays_under_the_projects_own_duck(self):
        self.assertGreaterEqual(-constant('DEPTH_DB'), 1.0)
        self.assertLess(-constant('DEPTH_DB'), 3.0)
        self.assertLess(-constant('FINAL_DEPTH_DB'), -constant('DEPTH_DB'))


class Wiring(unittest.TestCase):
    def test_the_plan_still_decides_and_is_still_read_only(self):
        # the plan module neither plays nor ducks nor knows the mix; its constants are S4-28's (the hysteresis was checked in S4-30 and kept)
        self.assertNotRegex(STATE, r'require\s*\(?\s*["\']game\.core\.audio\.chase_mix')
        m = re.search(r'M\.CHASE_IN,M\.CHASE_OUT,M\.CHASE_DWELL=([\d.]+),([\d.]+),([\d.]+)', STATE)
        self.assertEqual([2.0, 4.0, 6.0], [float(x) for x in m.groups()])
        self.assertIn('M.CHASE_REARM=6.0', STATE)

    def test_the_mix_reads_the_plan_and_the_race_is_not_written(self):
        body = MUSIC[MUSIC.index('function M.chase_step'):MUSIC.index('local update=M.update')]
        self.assertIn('chase_mix.target(M.plan.name,M.plan.chase)', body)
        self.assertNotRegex(body, r'M\.plan_in\.\w+\s*=[^=]')       # nothing is assigned into the table the race wrote
        self.assertNotRegex(body, r'input\.\w+\s*=[^=]')

    def test_the_gain_is_the_deeper_of_the_two_ducks_in_every_place_the_player_sets_a_voice(self):
        self.assertEqual(2, PLAYER.count('*level(state)'))                  # the retiring voices of a restart, and the current and the outgoing voice
        self.assertIn('math.min(state.duck,state.chase or 1)', PLAYER)
        self.assertNotIn('state.energy*state.duck', PLAYER)

    def test_the_development_switches_exist_and_go_through_dev_config(self):
        self.assertIn('dev_config("racing.music_chase","on")', MUSIC)
        self.assertIn('M.forced_duel', MUSIC)
        for action in ('duel', 'noduel', 'free'):
            self.assertIn('step.action=="%s"' % action, MUSIC)

    def test_a_release_build_has_no_recorder_and_no_forced_duel(self):
        # every print of the duel mix is inside record(), and the script is empty unless dev_config gives one
        body = MUSIC[MUSIC.index('function M.chase_step'):MUSIC.index('local update=M.update')]
        for tag in ('MUSIC_CHASE_G', 'MUSIC_CHASE ', 'MUSIC_DUEL'):
            i = body.index('"' + tag)
            self.assertIn('if M.recording then', body[:i])
        self.assertIn('M.recording=record()', MUSIC)          # read once in init: the check costs a pcall, the update runs every frame
        self.assertIn('dev_config("racing.music_script","")', MUSIC)

    def test_the_registry_has_no_key_for_it(self):
        music = json.loads((ROOT / 'game/content/audio/music.json').read_text())
        for tid, t in music['tracks'].items():
            self.assertNotIn('chase', t)
            self.assertNotIn('chase_db', t)
        self.assertNotIn('chase', json.dumps(music['worlds']).lower())

    def test_no_game_project_or_gameplay_file_is_touched_by_the_package(self):
        # S4-30 is audio code and tests only: the freeze of the sprint (docs/engineering/audio-sprint-4/00-scope-and-safety.md) holds; this lists what the package may have edited
        allowed = re.compile(r'^(game/core/audio/|game/content/audio/|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/)')
        import subprocess
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-29 round 4/5: section 11', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('the S4-29 base commit is not in this history')
        # up to the LAST commit of the package (its docs commit), not to HEAD: the packages after it have their own scope tests
        head = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-30 CHASE: docs', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not head:
            self.skipTest('the S4-30 commits are not in this history')
        changed = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        self.assertEqual([], [f for f in changed if not allowed.match(f)])


# the depths of the build that was recorded; SOUND-01 made them smaller (-1 and -0.5 dB: the music stays in front), the model that applies them is the same
RECORDED_DEPTH_DB, RECORDED_FINAL_DEPTH_DB = -2.5, -1.5


@unittest.skipUnless(FIXTURE.exists(), 'the engine runs of S4-30 are not recorded yet')
class Engine(unittest.TestCase):
    """Defold 1.14.1, music only (racing.audio_music_only=1): the same scripted duel with the mix (B) and without (A), and a real twelve-kart race with grudges set."""

    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(FIXTURE.read_text())
        cls.runs = cls.doc['runs']
        cls.pairs = {k: v for k, v in cls.runs.items() if 'fit' in v}

    def test_the_fixture_has_two_pairs_and_a_real_race(self):
        self.assertEqual({'razorline_riot_music_b', 'iron_chorus_music_b'}, set(self.pairs))
        self.assertIn('razorline_riot_musicfield_b', self.runs)

    def test_every_run_is_complete_without_a_script_error_and_with_at_most_two_music_voices(self):
        for name, r in self.runs.items():
            self.assertTrue(r['finished'], name)
            self.assertEqual(0, r['script_errors'], name)
            self.assertLessEqual(r['music_voices_peak'], 2, name)

    def test_the_music_is_down_by_the_depth_in_a_duel_and_in_the_last_lap_and_the_recording_says_so(self):
        for name, r in self.pairs.items():
            race = r['depth'][str(RECORDED_DEPTH_DB)]
            final = r['depth'][str(RECORDED_FINAL_DEPTH_DB)]
            self.assertAlmostEqual(RECORDED_DEPTH_DB, race['recorded_median_db'], delta=0.2, msg=name)
            self.assertAlmostEqual(RECORDED_FINAL_DEPTH_DB, final['recorded_median_db'], delta=0.25, msg=name)
            self.assertGreaterEqual(race['windows'], 200, name)
            self.assertGreaterEqual(final['windows'], 100, name)

    def test_the_recorded_gain_follows_the_logged_gain(self):
        for name, r in self.pairs.items():
            self.assertLess(r['fit']['rms_db'], 0.6, name)
            self.assertGreater(r['fit']['share_within_0_5_db'], 0.85, name)

    def test_the_music_is_not_touched_where_the_mix_is_at_unity(self):
        for name, r in self.pairs.items():
            self.assertLess(abs(r['untouched']['median_db']), 0.1, name)
            self.assertGreater(r['untouched']['p05_db'], -0.6, name)

    def test_the_gain_the_engine_was_given_never_moves_faster_than_the_deckel(self):
        for name, r in list(self.pairs.items()) + [('field', self.runs['razorline_riot_musicfield_b'])]:
            self.assertLessEqual(r['logged_gain']['steepest_db_s'], constant('MAX_DOWN') + 0.05, name)
            self.assertLessEqual(r['logged_gain']['min_db'], RECORDED_DEPTH_DB + 0.02, name)
            self.assertLessEqual(r['logged_gain']['max_db'], 0.0, name)

    def test_the_mix_adds_no_step_to_the_music_s_own_at_its_edges(self):
        for name, r in self.pairs.items():
            self.assertGreaterEqual(r['edge_step_ratio']['edges'], 5, name)
            self.assertLessEqual(r['edge_step_ratio']['median'], 1.0, name)
            self.assertLessEqual(r['edge_step_ratio']['max'], 1.25, name)

    def test_a_duel_of_two_seconds_is_a_chase_and_five_flickers_of_half_a_second_are_not(self):
        for name, r in self.pairs.items():
            phases = r['chase_phases']
            self.assertEqual(3, len(phases), name)              # p6 (+2 s), p38 (+2 s), p62 (+2 s) ... the five flickers between p32 and p36 make none
            for phase, expected in zip(phases, (8.0, 40.0, 64.0)):
                self.assertAlmostEqual(expected, phase['start'], delta=0.1, msg=name)
                self.assertGreaterEqual(phase['length'], 5.0, name)
            self.assertEqual(15, r['duel_flips'], name)
            self.assertEqual(3, sum(1 for t in r['targets'] if t['target_db'] == RECORDED_DEPTH_DB), name)

    def test_the_last_chase_runs_into_the_last_lap_and_the_overlay_has_the_last_laps_depth(self):
        for name, r in self.pairs.items():
            self.assertEqual('FINAL_LAP', r['chase_phases'][-1]['ended_by'], name)
            overlay = [t for t in r['targets'] if t['plan'] == 'FINAL_LAP' and t['overlay']]
            self.assertEqual([RECORDED_FINAL_DEPTH_DB], [t['target_db'] for t in overlay], name)
            self.assertTrue(r['final_switch'], name)

    def test_the_mix_stands_while_the_music_is_paused(self):
        for name, r in self.pairs.items():
            self.assertEqual(1, len(r['pause_gain']), name)
            pause = r['pause_gain'][0]
            self.assertEqual(0, pause['moving_samples_during'], name)
            self.assertEqual(RECORDED_DEPTH_DB, pause['target_db'], name)
            self.assertLess(abs(pause['gain_after_db'] - pause['gain_before_db']), 0.1, name)

    def test_the_mix_off_run_has_the_plan_but_no_duel_mix_at_all(self):
        for name in ('razorline_riot_music_a', 'iron_chorus_music_a'):
            r = self.runs[name]
            self.assertEqual(3, len(r['chase_phases']), name)
            self.assertEqual(0.0, r['logged_gain']['min_db'], name)
            self.assertEqual(0, r['logged_gain']['samples'], name)
            self.assertEqual([0.0], sorted({t['target_db'] for t in r['targets']}), name)

    def test_the_real_race_has_the_phases_of_s4_28_and_the_last_lap_with_its_overlay(self):
        r = self.runs['razorline_riot_musicfield_b']
        starts = [p['start'] for p in r['chase_phases']]
        lengths = [p['length'] for p in r['chase_phases']]
        self.assertEqual(4, len(starts))
        self.assertAlmostEqual(2.0, starts[0], delta=0.1)
        for got, want in zip(lengths[:3], (63.7, 11.3, 29.9)):
            self.assertAlmostEqual(want, got, delta=0.3)
        self.assertEqual('FINAL_LAP', r['chase_phases'][-1]['ended_by'])
        self.assertGreater(lengths[-1], 250)                      # the duel overlay carried through the last lap
        self.assertIn(RECORDED_FINAL_DEPTH_DB, [t['target_db'] for t in r['targets']])
        for a, b in zip(starts, starts[1:]):
            self.assertGreaterEqual(b - a, 14.0 - 0.3)

    def test_in_the_real_race_the_mix_turns_no_more_often_than_a_music_that_follows_the_raw_duel(self):
        study = self.runs['razorline_riot_musicfield_b']['raw_duel_study']
        self.assertGreaterEqual(study['raw_flips'], 10)
        self.assertLessEqual(study['mix_turns'], study['naive_turns'])
        self.assertLessEqual(study['mix_legs_down'], study['naive_legs_down'])


class Docs(unittest.TestCase):
    def test_the_gap_matrix_names_the_package_and_its_state(self):
        text = (ROOT / 'docs/engineering/audio-sprint-4/audio-gap-matrix.csv').read_text()
        row = next(l for l in text.splitlines() if l.startswith('GM-MUS-04,'))
        self.assertIn('S4-30', row)
        self.assertNotIn(',GAP,', row)

    def test_the_contract_tells_what_the_mix_does_in_chase(self):
        text = (ROOT / 'docs/engineering/audio-sprint-4/music-state-contract.md').read_text()
        self.assertIn('chase_mix', text)
        self.assertIn('racing.music_chase', text)


if __name__ == '__main__':
    unittest.main()
