"""S4-29: the final lap's transition. The Lua suite runs the real coordinator on all five tracks (both interpreters); the rest is the data (music.json: markers, entry, trim, way back), the tool that derives it
(tools/audio_pipeline/final_lap_plan.py) on signals with a known truth, and the numbers it measured on the shipped files."""
import json
import math
import os
import shutil
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools'))
import lua_suite  # noqa: E402
import final_lap_plan as fp  # noqa: E402
import music_measure as mm  # noqa: E402

MUSIC = json.loads((ROOT / 'game/content/audio/music.json').read_text())
PLAN = json.loads((ROOT / 'docs/engineering/audio-sprint-4/final-lap/plan.json').read_text())
SIM = json.loads((ROOT / 'docs/engineering/audio-sprint-4/final-lap/simulation.json').read_text())
WITH_CUE = ['cathedral_of_ash', 'frostfire_run', 'machine_reign', 'razorline_riot']


def run_lane(interpreter=None, suite='tests.music_final'):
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
    def test_the_transition_suite_runs_on_both_interpreters(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MUSIC FINAL PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_transition_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MUSIC FINAL PASS', output)


class Data(unittest.TestCase):
    def test_the_data_in_music_json_is_what_the_plan_derives_from_the_files_that_ship(self):
        self.assertEqual([], fp.check())

    def test_the_content_check_accepts_the_keys(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        from audio_pipeline import music
        self.assertEqual([], music.check(ROOT, runtime=False))

    def test_every_track_with_a_cue_has_markers_an_entry_a_trim_and_a_way_back(self):
        for name in WITH_CUE:
            t = MUSIC['tracks'][name]
            self.assertGreater(len(t['transition_markers']), 10, name)
            self.assertEqual(sorted(t['transition_markers']), t['transition_markers'], name)
            length = MUSIC['cues'][t['continuous']]['region'][1]
            self.assertTrue(all(0 <= m < length for m in t['transition_markers']), name)
            self.assertTrue(0 <= t['final_lap_entry'] <= MUSIC['cues'][t['final_lap']]['region'][1] - 10, name)
            self.assertTrue(-6 <= t['final_lap_trim_db'] <= 6, name)
            self.assertTrue(15 <= t['final_lap_return'] < length - 10, name)

    def test_iron_chorus_has_none_of_it_and_the_plan_names_the_gap(self):
        self.assertIsNone(MUSIC['tracks']['iron_chorus'].get('final_lap'))
        self.assertNotIn('final_lap_entry', MUSIC['tracks']['iron_chorus'])
        self.assertIn('gap', PLAN['tracks']['iron_chorus'])

    def test_the_trim_brings_the_step_to_the_target_and_never_past_the_peak_ceiling(self):
        for name in WITH_CUE:
            p = PLAN['tracks'][name]
            ceiling = fp.PEAK_CEILING_DB - (p['final']['true_peak'] + 20 * math.log10(fp.BASE_GAIN) + fp.ENERGY_LIFT_DB)
            self.assertLessEqual(p['trim_db'], ceiling + .05, name)
            self.assertAlmostEqual(p['step_lufs_after'], p['step_lufs_now'] + p['trim_db'], delta=.1, msg=name)
            if p['trim_db'] < ceiling - .05:
                self.assertAlmostEqual(fp.STEP_DB, p['step_lufs_after'], delta=.15, msg=name + ': the step is the target where the peak allows it')

    def test_the_cue_of_machine_reign_is_sparser_than_its_song_and_the_plan_says_so(self):
        """The one pair where 'stronger' does not hold by loudness: the final cue is 1.8 LU QUIETER than the song and the trim can bring it only to +0.6 (the peak ceiling): the evidence for PARTIAL."""
        p = PLAN['tracks']['machine_reign']
        self.assertLess(p['step_lufs_now'], 0)
        self.assertLess(p['step_lufs_after'], fp.STEP_DB - .5)

    def test_the_pairs_are_the_tempo_and_key_relations_s4_08_found(self):
        self.assertEqual('same pulse', PLAN['tracks']['razorline_riot']['tempo']['how'])
        self.assertEqual('double time', PLAN['tracks']['frostfire_run']['tempo']['how'])
        for name in WITH_CUE:
            self.assertLessEqual(abs(PLAN['tracks'][name]['tempo']['deviation_pct']), 3, name)
            self.assertIn(PLAN['tracks'][name]['key_relation'], ('same', 'parallel', 'relative', 'close'), name)


class Simulation(unittest.TestCase):
    """The old rule against the new on the shipped files (final_lap_plan.py simulate: 40 places per track, the audio rendered as the coordinator plays it)."""

    def test_the_switch_never_jumps_worse_than_before(self):
        for name in WITH_CUE:
            old, new = SIM['tracks'][name]['old'], SIM['tracks'][name]['new']
            self.assertLessEqual(abs(new['jump_db']['worst']), abs(old['jump_db']['worst']) + .05, name)
            if name != 'machine_reign':
                self.assertLessEqual(abs(new['bass_jump_db']['worst']), abs(old['bass_jump_db']['worst']) + .05, name)
        # the cue of Thunderforge was 1.8 LU quieter than its song, so the old switch DROPPED the bass (median -1.8 dB); the trim of +2.4 dB lifts it and the bass now rises (median +2.0, worst +6.3): not worse in size, the other way round
        new = SIM['tracks']['machine_reign']['new']
        self.assertLessEqual(abs(new['bass_jump_db']['worst']), 7.0)

    def test_the_hole_at_the_start_of_the_frostfire_cue_is_gone(self):
        old, new = SIM['tracks']['frostfire_run']['old'], SIM['tracks']['frostfire_run']['new']
        self.assertLess(old['jump_db']['median'], -8, 'the cue began with a crash and 4 s of near silence: 10 dB under the song')
        self.assertGreater(new['jump_db']['median'], -1)
        self.assertLess(abs(new['bass_jump_db']['median']), 4.5)

    def test_the_worst_jump_of_the_cathedral_and_razorline_comes_down_to_the_step(self):
        self.assertGreater(SIM['tracks']['cathedral_of_ash']['old']['jump_db']['worst'], 15, 'the song was in its quiet intro')
        self.assertLess(SIM['tracks']['cathedral_of_ash']['new']['jump_db']['worst'], 6)
        self.assertGreater(SIM['tracks']['razorline_riot']['old']['jump_db']['worst'], 6)
        self.assertLess(abs(SIM['tracks']['razorline_riot']['new']['jump_db']['worst']), 2)

    def test_the_fade_law_alone_removes_the_dip_two_different_recordings_make(self):
        for name in ('cathedral_of_ash', 'machine_reign'):
            self.assertLess(SIM['tracks'][name]['power']['dip_db']['median'], SIM['tracks'][name]['old']['dip_db']['median'] - .5, name)


class Tool(unittest.TestCase):
    """The measuring tool on signals whose truth is known."""

    def test_the_beat_tracker_follows_a_tempo_that_drifts(self):
        fps = mm.FPS
        rng = np.random.default_rng(3)
        beats, t = [], 0.7
        while t < 60:
            beats.append(t)
            t += (60 / 100) * (1 + .03 * math.sin(t / 9)) + rng.normal(0, .006)
        env = np.zeros(int(61 * fps))
        for b in beats:
            i = int(round(b * fps))
            env[max(0, i - 1):i + 2] += [.5, 1.0, .5][:len(env[max(0, i - 1):i + 2])]
        found = fp.refine(env, fp.track_beats(env, 60 * fps / 100))
        err = [min(abs(f - b) for b in beats) for f in found[3:-3]]
        self.assertLess(float(np.median(err)), .025)
        self.assertLess(float(np.max(err)), .06)

    def test_the_downbeat_is_the_accented_phase(self):
        fps = mm.FPS
        env = np.zeros(int(60 * fps))
        beats = np.arange(.5, 58, .6)
        for k, b in enumerate(beats):
            env[int(round(b * fps))] = 1.0 if k % 4 == 2 else .35
        idx, confidence = fp.downbeats(beats * fps, env)
        self.assertEqual(2, int(idx[0]))
        self.assertGreater(confidence, 1.5)

    def test_the_entry_skips_a_quiet_start_and_leaves_a_dense_one(self):
        rate = 22050
        rng = np.random.default_rng(5)
        quiet = rng.normal(0, .002, 6 * rate)
        loud = rng.normal(0, .1, 25 * rate)
        entry, _ = fp.entry_of(np.concatenate([quiet, loud]), rate, 1.5)
        self.assertAlmostEqual(6.0, entry, delta=1.5)
        entry, _ = fp.entry_of(rng.normal(0, .1, 25 * rate), rate, 1.5)
        self.assertEqual(0.0, entry)

    def test_the_power_fade_keeps_the_level_of_two_different_signals_and_the_amplitude_fade_does_not(self):
        rate = 22050
        rng = np.random.default_rng(7)
        a = rng.normal(0, .1, (rate * 12, 2))
        b = rng.normal(0, .1, (rate * 12, 2))
        dips = {}
        for law in ('amplitude', 'power'):
            mix, start, n = fp.render_switch(a, b, rate, 5.0, 0.0, 0.0, law)
            dips[law] = fp.switch_metrics(mix, rate, start, n)
        self.assertGreater(dips['amplitude']['dip_db'], 2.0)
        self.assertLess(dips['power']['dip_db'], 0.8)
        self.assertLess(abs(dips['power']['jump_db']), .5)

    def test_a_trim_and_an_entry_move_the_level_and_the_start_of_the_cue(self):
        rate = 22050
        a = np.ones((rate * 12, 2)) * .1
        b = np.concatenate([np.zeros((rate * 3, 2)), np.ones((rate * 12, 2)) * .1])
        mix, start, n = fp.render_switch(a, b, rate, 5.0, 3.0, 6.0, 'power')
        metrics = fp.switch_metrics(mix, rate, start, n)
        self.assertAlmostEqual(6.0, metrics['jump_db'], delta=.5)


FIXTURE = ROOT / 'tests/fixtures/final_lap_engine_1_14_1.json'


class Engine(unittest.TestCase):
    """Recorded in the real engine 1.14.1 (tests/fixtures/final_lap_engine_1_14_1.json, tools/audio_pipeline/final_lap_evidence.py): the app's own soundtrack coordinator through a whole race with only the music audible,
    the new rule against the old one (racing.music_final=old) in the same build."""

    @classmethod
    def setUpClass(cls):
        cls.runs = json.loads(FIXTURE.read_text())['runs']

    def new(self, name):
        return self.runs.get('final_new_' + name) or self.runs['new_' + name]

    def test_every_run_has_no_script_error_and_at_most_two_music_voices(self):
        self.assertGreaterEqual(len(self.runs), 15)
        for name, run in self.runs.items():
            self.assertEqual(0, run['script_errors'], name)
            self.assertLessEqual(run['music_voices_peak'], 2, name)
            self.assertTrue(run['finished'], name)

    def test_the_new_switch_is_on_a_marker_with_the_bank_ready_in_the_wait_the_rule_allows(self):
        for name in WITH_CUE:
            sw = self.new(name)['switch']
            self.assertIsNotNone(sw['marker'], name)
            self.assertTrue(sw['resident'], name)
            self.assertLess(abs(sw['past_marker_ms']), 60, name)
            self.assertGreaterEqual(sw['age_s'], 1.0, name)
            self.assertLessEqual(sw['age_s'], 6.0, name)
            old = self.runs['old_' + name]['switch']
            self.assertIsNone(old['marker'], name)
            self.assertAlmostEqual(2.0, old['age_s'], delta=.05, msg=name)

    def test_the_engine_honours_start_time(self):
        w = self.new('frostfire_run')['transition']['plays_from']
        self.assertAlmostEqual(6.0, w['expected_found_s'], delta=.3)
        self.assertGreater(w['expected_corr'], .9)
        self.assertLess(self.runs['old_frostfire_run']['transition']['plays_from']['best_s'], .5)

    def test_the_hole_of_frostfire_is_gone_in_the_engine(self):
        old, new = self.runs['old_frostfire_run']['transition'], self.new('frostfire_run')['transition']
        self.assertLess(old['jump_db'], -6)
        self.assertGreater(new['jump_db'], 1.5)
        self.assertLess(old['bass_jump_db'], -6)
        self.assertGreater(new['bass_jump_db'], 0)

    def test_the_jump_is_nowhere_worse_than_the_old_one_except_the_one_the_trim_turned_round(self):
        for name in WITH_CUE:
            old, new = self.runs['old_' + name]['transition'], self.new(name)['transition']
            if name == 'cathedral_of_ash':
                self.assertAlmostEqual(old['jump_db'], new['jump_db'], delta=1.0, msg=name)
            else:
                self.assertLessEqual(abs(new['jump_db']), abs(old['jump_db']) + .1, name)

    def test_thunderforge_is_not_stronger_in_the_engine_either(self):
        self.assertLess(self.new('machine_reign')['transition']['jump_db'], 1.0)

    def test_iron_chorus_has_one_voice_and_no_switch(self):
        run = self.runs['new_iron_chorus']
        self.assertEqual(1, run['music_voices_peak'])
        self.assertNotIn('switch', run)

    def test_a_restart_in_a_steady_race_fades_instead_of_cutting(self):
        old, new = self.runs['final_restart_steady_old']['scripted'][0], self.runs['final_restart_steady_new']['scripted'][0]
        self.assertLess(new['biggest_step_share'], old['biggest_step_share'] - .1)
        self.assertGreater(new['level_vs_before_db']['0.1'], old['level_vs_before_db']['0.1'] + 20, 'the old voice is still there at 0.1 s')

    def test_a_pause_in_the_wait_and_in_the_fade_stops_the_music_and_resumes_in_place(self):
        for name in ('new_pause_in_wait', 'new_pause_in_fade'):
            pause, resume = self.runs[name]['scripted']
            self.assertLessEqual(pause['silent_after_ms'], 200, name)
            self.assertLess(pause['level_in_pause_db'], -60, name)
            self.assertLess(abs(resume['level_vs_before_pause_db']), 3.0, name)
            self.assertLessEqual(resume['biggest_step_share'], resume['control_step_share']['max'] + .1, name + ': the resume is no bigger step than the music makes itself')
            self.assertGreaterEqual(self.runs[name]['switch']['age_s'], 1.0, name)

    def test_a_restart_in_the_fade_fades_the_voices_out(self):
        new = self.runs['new_restart_in_fade']['scripted'][0]['level_vs_before_db']
        self.assertGreater(new['0.06'], -6, 'still audible 60 ms after the restart: no cut')
        self.assertLess(new['0.3'], -30, 'and gone at 0.3 s, the new voice not yet in')

    def test_the_way_back_lands_on_the_return_point_where_the_race_goes_on_long_enough_to_measure(self):
        back = self.new('frostfire_run')['way_back']
        self.assertAlmostEqual(back['entry_s'], MUSIC['tracks']['frostfire_run']['final_lap_return'], delta=.01)
        self.assertGreater(back['seconds_before_the_flag'], 30)
        self.assertAlmostEqual(back['entry_s'], back['plays_from']['expected_found_s'], delta=.5)
        self.assertGreater(back['plays_from']['expected_corr'], .8)
        self.assertLess(abs(back['jump_db']), 6)

    def test_the_fixture_records_the_finding_about_the_tail_of_the_thunderforge_cue(self):
        back = self.new('machine_reign')['way_back']
        self.assertLess(back['before_db'], -40, 'the cue has faded out before its end')
        self.assertGreater(back['jump_db'], 15, 'F-19: the way back comes from near silence')


if __name__ == '__main__':
    unittest.main()
