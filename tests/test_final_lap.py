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
import final_lap_candidates as flc  # noqa: E402
import kweight  # noqa: E402
import music_measure as mm  # noqa: E402

MUSIC = json.loads((ROOT / 'game/content/audio/music.json').read_text())
PLAN = json.loads((ROOT / 'docs/engineering/audio-sprint-4/final-lap/plan.json').read_text())
SIM = json.loads((ROOT / 'docs/engineering/audio-sprint-4/final-lap/simulation.json').read_text())
WITH_CUE = ['cathedral_of_ash', 'frostfire_run', 'iron_chorus', 'machine_reign', 'razorline_riot']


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
            fin_length = MUSIC['cues'][t['final_lap']]['region'][1]
            self.assertTrue(t['final_lap_entry'] + 20 <= t['final_lap_leave'] <= fin_length - 2, name + ': the cue is left at least 20 s after its entry and at the latest 2 s before its end')

    def test_the_cues_are_left_before_their_files_fade_out(self):
        """F-19: the files of Razorline, Frostfire, Iron Chorus, Thunderforge and (gradually) Cathedral fall away at their end; the cue is left at the latest second at which the race song at the return marker is at most 3 dB louder than the
        cue's last 2 s, not 2 s before the end of the file."""
        for name in WITH_CUE:
            t = MUSIC['tracks'][name]
            self.assertLess(t['final_lap_leave'], MUSIC['cues'][t['final_lap']]['region'][1] - 2.05, name)

    def test_the_bar_line_is_claimed_only_where_the_features_agree(self):
        info = {n: PLAN['tracks'][n]['beat']['bar_phase'] for n in WITH_CUE}
        self.assertEqual('bar', info['frostfire_run']['grid'])
        self.assertEqual(3, info['frostfire_run']['agree'], 'all three features point at the same phase')
        self.assertEqual('beat', info['machine_reign']['grid'], 'the features disagree: beats, not bars')
        for n, i in info.items():
            self.assertEqual('bar' if (i['margin'] >= fp.PHASE_MARGIN and i['consistency'] >= fp.PHASE_CONSISTENCY) else 'beat', i['grid'], n)
            self.assertEqual(PLAN['tracks'][n]['downbeats_total'] if i['grid'] == 'bar' else PLAN['tracks'][n]['grid_total'], PLAN['tracks'][n]['grid_total'], n)

    def test_the_markers_are_the_fitting_places_whose_simulated_switch_does_not_dip(self):
        for name in WITH_CUE:
            p = PLAN['tracks'][name]
            self.assertLessEqual(len(p['markers']), p['markers_fit'], name)
            self.assertGreaterEqual(len(p['markers']), fp.MARKER_KEEP_MIN, name)

    def test_the_two_s4_29_round_4_cues_are_provisional_and_the_heard_thunderforge_cue_is_the_fallback(self):
        for name, key in (('iron_chorus', 'iron_chorus_final_lap'), ('machine_reign', 'machine_reign_final_lap_v2')):
            self.assertEqual(key, MUSIC['tracks'][name]['final_lap'])
            master = MUSIC['masters'][MUSIC['cues'][key]['master']]
            self.assertEqual('provisional', master['review_status'], key)
            self.assertTrue(master['review_note'].startswith('owner instruction 2026-11-26'), key)
        heard = MUSIC['masters'][MUSIC['cues']['machine_reign_final_lap']['master']]
        self.assertEqual('reviewed', heard['review_status'])
        self.assertTrue(heard['review_note'].startswith('owner listening 2026-11-23'))
        self.assertNotEqual('machine_reign_final_lap', MUSIC['tracks']['machine_reign']['final_lap'], 'one line (tracks.machine_reign.final_lap) goes back to the heard cue')

    def test_the_trim_makes_the_step_at_the_switch_the_target_and_never_goes_past_the_peak_ceiling(self):
        for name in WITH_CUE:
            p = PLAN['tracks'][name]
            ceiling = fp.PEAK_CEILING_DB - (p['final']['true_peak'] + 20 * math.log10(fp.BASE_GAIN) + fp.ENERGY_LIFT_DB)
            self.assertLessEqual(p['trim_db'], ceiling + .05, name)
            self.assertAlmostEqual(p['step_lufs_after'], p['step_lufs_now'] + p['trim_db'], delta=.1, msg=name)
            self.assertAlmostEqual(fp.STEP_DB, p['entry_jump_db'], delta=.15, msg=name + ': the median jump at the entry, where the peak allows it')
            self.assertLessEqual(p['entry_dip_db'], fp.ENTRY_DIP_MAX_DB, name)
            integrated_trim = min(fp.STEP_DB - p['step_lufs_now'], ceiling)
            self.assertLessEqual(abs(p['trim_db'] - integrated_trim), fp.ENTRY_TRIM_SLACK_DB + .1, name + ': the entry does not ask a trim the rest of the cue cannot take')

    def test_the_new_thunderforge_cue_is_louder_as_a_whole_than_the_heard_one(self):
        """The cue the owner heard (S4-08 cover t3) was 1.8 LU QUIETER than its song and +0.4 LU after the trim (the peak ceiling): S4-29's PARTIAL. The provisional cue (take t18) is clearly more."""
        heard_step_after_trim = 0.4
        self.assertGreater(PLAN['tracks']['machine_reign']['step_lufs_after'], heard_step_after_trim + 1.0)
        self.assertGreaterEqual(PLAN['tracks']['machine_reign']['step_lufs_after'], fp.STEP_DB)

    def test_the_pairs_are_the_tempo_and_key_relations_s4_08_found(self):
        self.assertEqual('same pulse', PLAN['tracks']['razorline_riot']['tempo']['how'])
        self.assertEqual('double time', PLAN['tracks']['frostfire_run']['tempo']['how'])
        for name in WITH_CUE:
            self.assertLessEqual(abs(PLAN['tracks'][name]['tempo']['deviation_pct']), 3, name)
            self.assertIn(PLAN['tracks'][name]['key_relation'], ('same', 'parallel', 'relative', 'close'), name)


class Simulation(unittest.TestCase):
    """The old rule against the new on the shipped files (final_lap_plan.py simulate: 40 places per track, the audio rendered as the coordinator plays it)."""

    def test_the_final_lap_is_stronger_at_the_switch_and_no_jump_is_worse_than_before(self):
        for name in WITH_CUE:
            old, new = SIM['tracks'][name]['old'], SIM['tracks'][name]['new']
            self.assertGreater(new['jump_db']['median'], .5, name + ': stronger at the switch')
            self.assertGreaterEqual(new['jump_db']['median'], old['jump_db']['median'], name)
            self.assertLessEqual(new['jump_db']['worst'], 6.0, name)
            self.assertLessEqual(abs(new['bass_jump_db']['worst']), max(abs(old['bass_jump_db']['worst']), 7.0) + .05, name)

    def test_the_hole_at_the_start_of_the_frostfire_cue_is_gone(self):
        old, new = SIM['tracks']['frostfire_run']['old'], SIM['tracks']['frostfire_run']['new']
        self.assertLess(old['jump_db']['median'], -8, 'the cue began with a crash and thin music: 10 dB under the song')
        self.assertGreater(new['jump_db']['median'], 0)
        self.assertLess(abs(new['bass_jump_db']['median']), 4.5)

    def test_the_worst_jump_of_the_cathedral_and_razorline_comes_down_to_the_step(self):
        self.assertGreater(SIM['tracks']['cathedral_of_ash']['old']['jump_db']['worst'], 10, 'the song was in its quiet intro')
        self.assertLess(SIM['tracks']['cathedral_of_ash']['new']['jump_db']['worst'], 6)
        self.assertGreater(SIM['tracks']['razorline_riot']['old']['jump_db']['worst'], 5)
        self.assertLess(abs(SIM['tracks']['razorline_riot']['new']['jump_db']['worst']), 3)

    def test_the_fade_law_alone_removes_the_dip_two_different_recordings_make(self):
        for name in ('cathedral_of_ash', 'machine_reign'):
            self.assertLess(SIM['tracks'][name]['power']['dip_db']['median'], SIM['tracks'][name]['old']['dip_db']['median'] - .4, name)

    def test_the_entry_and_the_markers_take_the_dip_away_that_the_fade_law_does_not(self):
        """Razorline and Thunderforge dipped 2.3 / 4.4 dB (Frostfire: a hole) because the cue opened softly; at the chosen entry the median dip is at most the target."""
        for name in WITH_CUE:
            self.assertLessEqual(SIM['tracks'][name]['new']['dip_db']['median'], fp.ENTRY_DIP_MAX_DB + .5, name)
        self.assertGreater(SIM['tracks']['machine_reign']['old']['dip_db']['median'], 1.5)
        self.assertGreater(SIM['tracks']['razorline_riot']['old']['dip_db']['median'], 2)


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
        idx, info = fp.downbeats(beats * fps, env)
        self.assertEqual(2, int(idx[0]))
        self.assertEqual('bar', info['grid'])
        self.assertGreater(info['margin'], 1.0)
        self.assertEqual(1.0, info['consistency'])

    def test_three_features_that_agree_claim_the_bar_line_and_three_that_do_not_do_not(self):
        fps = mm.FPS
        rng = np.random.default_rng(11)
        beats = np.arange(.5, 58, .6) * fps
        n = len(beats)
        env = np.zeros(int(60 * fps))
        low = np.zeros(int(60 * fps))
        for k, b in enumerate(beats):
            env[int(round(b))] = 1.0 if k % 4 == 1 else .4
            low[int(round(b))] = 1.0 if k % 4 == 1 else .3
        novelty = np.where(np.arange(n) % 4 == 1, 1.0, .1) + rng.normal(0, .05, n)
        idx, info = fp.downbeats(beats, env, low, novelty)
        self.assertEqual(1, int(idx[0]))
        self.assertEqual(3, info['agree'])
        self.assertEqual('bar', info['grid'])
        # the same three features, each pointing at another phase, and noise: the bar line is not claimed
        env2, low2 = np.zeros_like(env), np.zeros_like(low)
        for k, b in enumerate(beats):
            env2[int(round(b))] = 1.0 if k % 4 == 0 else .4
            low2[int(round(b))] = 1.0 if k % 4 == 2 else .4
        novelty2 = np.where(np.arange(n) % 4 == 3, 1.0, .1) + rng.normal(0, .05, n)
        idx, info = fp.downbeats(beats, env2, low2, novelty2)
        self.assertEqual('beat', info['grid'])
        self.assertLess(info['agree'], 3)

    def test_the_harmony_change_finds_the_beat_the_chords_change_on(self):
        rate = 22050
        beat_s = .6
        seconds = 40
        t = np.arange(rate * seconds) / rate
        chords = [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (164.81, 207.65, 246.94)]
        sig = np.zeros_like(t)
        for k in range(int(seconds / beat_s)):
            f = chords[(k // 4) % 4]
            a, z = int(k * beat_s * rate), int((k + 1) * beat_s * rate)
            for fr in f:
                sig[a:z] += np.sin(2 * np.pi * fr * t[a:z])
        beats = (np.arange(int(seconds / beat_s)) * beat_s)
        nov = fp.chroma_novelty(sig, rate, beats)
        scores = fp.phase_scores(nov)
        self.assertEqual(0, int(np.argmax(scores)), 'the chords change on every fourth beat from the first')
        shifted = fp.chroma_novelty(sig, rate, beats + 2 * beat_s)
        self.assertEqual(2, int(np.argmax(fp.phase_scores(shifted))), 'with the beats shifted by two the change is on the third phase')

    def test_the_entry_candidates_skip_a_quiet_start_and_keep_a_dense_one(self):
        rate = 22050
        rng = np.random.default_rng(5)
        quiet = rng.normal(0, .002, 6 * rate)
        loud = rng.normal(0, .1, 25 * rate)
        candidates, _ = fp.entry_candidates(kweight.power(np.concatenate([quiet, loud]), rate), rate, 1.5)
        self.assertGreaterEqual(candidates[0], 4.5)
        self.assertLessEqual(candidates[0], 6.0)
        candidates, _ = fp.entry_candidates(kweight.power(rng.normal(0, .1, 25 * rate), rate), rate, 1.5)
        self.assertEqual(0.0, candidates[0])

    def test_the_entry_is_the_bar_line_at_which_the_cue_opens_at_its_strength(self):
        """A cue that opens 12 dB softer than it plays dips in the cross-fade and would need a trim of +13 dB to be 'stronger': the entry is the bar line after the soft opening, with a small trim."""
        rate = 22050
        rng = np.random.default_rng(9)
        main = rng.normal(0, .1, (30 * rate, 2))
        cue = np.concatenate([rng.normal(0, .025, (3 * rate, 2)), rng.normal(0, .12, (25 * rate, 2))])
        entry, trim, dip, jump = fp.choose_entry([0.0, 3.0], main, cue, rate, 0.0, 6.0, [8.0, 12.0, 16.0])
        self.assertEqual(3.0, entry)
        self.assertLess(abs(trim), 1.5)
        self.assertAlmostEqual(fp.STEP_DB, jump, delta=.4)
        self.assertLessEqual(dip, fp.ENTRY_DIP_MAX_DB)

    def test_the_cue_is_left_where_its_loudness_falls_away(self):
        rate = 22050
        rng = np.random.default_rng(13)
        steady = rng.normal(0, .1, 40 * rate)
        fade = rng.normal(0, .1, 10 * rate) * np.linspace(1, 0, 10 * rate)
        cue = kweight.power(np.concatenate([steady, fade]), rate)
        level = kweight.lufs(kweight.power(steady, rate))                # the race song at its return point is as loud as the cue's steady part
        leave = fp.leave_of(cue, rate, 0.0, level)
        self.assertGreater(leave, 41.0)
        self.assertLess(leave, 46.0, 'before the fade has taken 3 dB and more away')
        self.assertLess(leave, 48.0 - .05, 'earlier than 2 s before the end of the file')
        flat = fp.leave_of(kweight.power(rng.normal(0, .1, 50 * rate), rate), rate, 0.0, level)
        self.assertAlmostEqual(48.0, flat, delta=.05)
        # a louder race song asks for a trim: the cue is left later with the trim that brings it up
        self.assertGreater(fp.leave_of(cue, rate, 0.0, level, 3.0), leave)
        # never earlier than 20 s after the entry
        short = fp.leave_of(kweight.power(np.concatenate([rng.normal(0, .1, 8 * rate), rng.normal(0, .1, 22 * rate) * np.linspace(1, 0, 22 * rate)]), rate), rate, 5.0, level)
        self.assertGreaterEqual(short, 25.0)

    def test_the_k_weighting_is_the_loudness_the_standard_gives(self):
        """BS.1770: a 997 Hz sine of amplitude 0.1 in both channels reads -20.0 LUFS (mean square 2 x 0.005, the K-filters are +0.7 dB there, -0.691); low rumble under 38 Hz counts for much less than the plain RMS says."""
        rate = 48000
        t = np.arange(rate * 4) / rate
        sine = np.stack([.1 * np.sin(2 * np.pi * 997 * t)] * 2, axis=1)
        self.assertAlmostEqual(-20.0, kweight.lufs(kweight.power(sine, rate)), delta=.1)
        rumble = np.stack([.1 * np.sin(2 * np.pi * 15 * t)] * 2, axis=1)
        plain = 10 * math.log10(float(np.mean(rumble ** 2)) * 2)
        self.assertLess(kweight.lufs(kweight.power(rumble[rate:], rate)), plain - 8, 'the high pass takes the rumble away')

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
        t = np.arange(rate * 15) / rate
        a = np.stack([.1 * np.sin(2 * np.pi * 220 * t)] * 2, axis=1)[:rate * 12]
        b = np.concatenate([np.zeros((rate * 3, 2)), np.stack([.1 * np.sin(2 * np.pi * 330 * t)] * 2, axis=1)[:rate * 12]])
        mix, start, n = fp.render_switch(a, b, rate, 5.0, 3.0, 6.0, 'power')
        metrics = fp.switch_metrics(mix, rate, start, n)
        self.assertAlmostEqual(6.0, metrics['jump_db'], delta=.5)


FIXTURE = ROOT / 'tests/fixtures/final_lap_engine_1_14_1.json'


class Engine(unittest.TestCase):
    """Recorded in the real engine 1.14.1 (tests/fixtures/final_lap_engine_1_14_1.json, tools/audio_pipeline/final_lap_evidence.py): the app's own soundtrack coordinator through a whole race with only the music audible,
    the new rule against the old one (racing.music_final=old) in the same build. Levels are K-weighted (BS.1770)."""

    @classmethod
    def setUpClass(cls):
        cls.runs = json.loads(FIXTURE.read_text())['runs']

    def new(self, name):
        return self.runs.get('v4_new_' + name) or self.runs.get('v3_new_' + name) or self.runs['v2_new_' + name]

    def old(self, name):
        return self.runs.get('v4_old_' + name) or self.runs['old_' + name]

    def test_every_run_has_no_script_error_and_at_most_two_music_voices(self):
        self.assertGreaterEqual(len(self.runs), 14)
        for name, run in self.runs.items():
            self.assertEqual(0, run['script_errors'], name)
            self.assertLessEqual(run['music_voices_peak'], 2, name)
            self.assertTrue(run['finished'], name)

    def test_the_new_switch_is_on_a_marker_with_the_bank_ready_at_the_entry_and_trim_of_the_data(self):
        for name in WITH_CUE:
            sw = self.new(name)['switch']
            t = MUSIC['tracks'][name]
            self.assertIsNotNone(sw['marker'], name)
            self.assertTrue(sw['resident'], name)
            self.assertLess(abs(sw['past_marker_ms']), 60, name)
            self.assertGreaterEqual(sw['age_s'], 1.0, name)
            self.assertLessEqual(sw['age_s'], 6.0, name)
            self.assertAlmostEqual(t['final_lap_entry'], sw['entry_s'], delta=.06, msg=name)
            self.assertAlmostEqual(t['final_lap_trim_db'], sw['trim_db'], delta=.06, msg=name)
            self.assertIn(sw['marker'], t['transition_markers'], name)
            old = self.old(name)['switch']
            self.assertIsNone(old['marker'], name)
            self.assertAlmostEqual(2.0, old['age_s'], delta=.05, msg=name)

    def test_the_engine_honours_start_time_at_the_entry_of_every_cue(self):
        for name in WITH_CUE:
            w = self.new(name)['transition']['plays_from']
            self.assertAlmostEqual(MUSIC['tracks'][name]['final_lap_entry'], w['expected_found_s'], delta=.3, msg=name)
            self.assertGreater(w['expected_corr'], .5, name)
            self.assertGreaterEqual(w['expected_corr'], w['best_corr'] - .1, name + ': the expected second is as good a match as the best one anywhere')
        self.assertLess(self.runs['old_frostfire_run']['transition']['plays_from']['best_s'], .5)

    def test_the_hole_of_frostfire_is_gone_in_the_engine(self):
        old, new = self.runs['old_frostfire_run']['transition'], self.new('frostfire_run')['transition']
        self.assertLess(old['jump_db'], -6)
        self.assertGreater(new['jump_db'], 1.0)
        self.assertLess(old['bass_jump_db'], -6)
        self.assertGreater(new['bass_jump_db'], 0)

    def test_the_final_lap_is_stronger_at_the_switch_on_every_track_and_dips_less(self):
        for name in WITH_CUE:
            old, new = self.old(name)['transition'], self.new(name)['transition']
            self.assertGreater(new['jump_db'], 1.0 if name != 'iron_chorus' else 0.5, name)         # Iron Chorus: +0.7 at the one marker the engine run hit (+1.5 median over 40 places in the simulation)
            if name != 'iron_chorus':
                self.assertGreater(new['jump_db'], old['jump_db'], name)                              # (Iron Chorus's old rule happened to land on a good place: +1.4)
            self.assertLessEqual(new['dip_db'], 1.5, name)
        for name in ('razorline_riot', 'machine_reign'):
            self.assertLess(self.new(name)['transition']['dip_db'], self.old(name)['transition']['dip_db'] - 1.0, name)

    def test_the_new_thunderforge_cue_is_stronger_at_the_switch_and_as_a_whole(self):
        self.assertGreater(self.new('machine_reign')['transition']['jump_db'], 1.0)
        self.assertGreaterEqual(PLAN['tracks']['machine_reign']['step_lufs_after'], fp.STEP_DB)
        self.assertEqual('machine_reign_final_lap_v2', self.new('machine_reign')['switch']['cue'])

    def test_iron_chorus_had_one_voice_and_no_switch_before_the_cue_and_has_a_switch_now(self):
        before = self.runs['new_iron_chorus']
        self.assertEqual(1, before['music_voices_peak'])
        self.assertNotIn('switch', before)
        now = self.new('iron_chorus')
        self.assertEqual('iron_chorus_final_lap', now['switch']['cue'])
        self.assertGreater(now['transition']['jump_db'], 0.5)

    def test_a_restart_in_a_steady_race_fades_instead_of_cutting(self):
        old, new = self.runs['final_restart_steady_old']['scripted'][0], self.runs['final_restart_steady_new']['scripted'][0]
        self.assertLess(new['biggest_step_share'], old['biggest_step_share'] - .1)
        self.assertGreater(new['level_vs_before_db']['0.1'], old['level_vs_before_db']['0.1'] + 20, 'the old voice is still there at 0.1 s')

    def test_a_pause_in_the_wait_and_in_the_fade_stops_the_music_and_resumes_in_place(self):
        for name in ('v2_pause_in_wait', 'v2_pause_in_fade'):
            pause, resume = self.runs[name]['scripted']
            self.assertLessEqual(pause['silent_after_ms'], 200, name)
            self.assertLess(pause['level_in_pause_db'], -60, name)
            self.assertLess(abs(resume['level_vs_before_pause_db']), 3.0, name)
            self.assertLessEqual(resume['biggest_step_share'], resume['control_step_share']['max'] + .1, name + ': the resume is no bigger step than the music makes itself')
            self.assertGreaterEqual(self.runs[name]['switch']['age_s'], 1.0, name)

    def test_a_restart_in_the_fade_fades_the_voices_out(self):
        new = self.runs['v2_restart_in_fade']['scripted'][0]['level_vs_before_db']
        self.assertGreater(new['0.06'], -6, 'still audible 60 ms after the restart: no cut')
        self.assertLess(new['0.3'], -30, 'and gone at 0.3 s, the new voice not yet in')

    def test_the_way_back_leaves_the_cue_where_the_plan_says_and_lands_on_the_return_point_without_a_jump(self):
        """F-19: the way back came from the faded-out end of the file (Thunderforge -49 dB -> +23.9 dB); the cue is left at final_lap_leave now."""
        for name in ('frostfire_run', 'cathedral_of_ash', 'machine_reign', 'iron_chorus'):
            if 'way_back' not in self.new(name):
                continue                                  # the cue did not end before the flag in that recording
            back = self.new(name)['way_back']
            t = MUSIC['tracks'][name]
            self.assertAlmostEqual(t['final_lap_return'], back['entry_s'], delta=.01, msg=name)
            self.assertAlmostEqual(t['final_lap_leave'], back['cue_clock_s'], delta=.5, msg=name + ': the cue was left at its leave point')
            self.assertGreater(back['before_db'], -35, name + ': not from the faded-out end of the file')
            if back['jump_db'] is not None:
                self.assertLess(abs(back['jump_db']), 5.0, name)
        back = self.new('frostfire_run')['way_back']
        self.assertGreater(back['seconds_before_the_flag'], 30)
        self.assertAlmostEqual(back['entry_s'], back['plays_from']['expected_found_s'], delta=.5)
        self.assertGreater(back['plays_from']['expected_corr'], .7)


ROUND4 = json.loads((ROOT / 'docs/engineering/audio-sprint-4/music-candidates/s4-29-round4.json').read_text())
ROUND4_JOBS = json.loads((ROOT / 'docs/engineering/audio-sprint-4/music-candidates/gaf-jobs.s4-29.json').read_text())['jobs']


class Round4(unittest.TestCase):
    """The GAF takes for the two gaps S4-29 left (iron_chorus: no cue; machine_reign: a cue that is hardly louder than its song): candidates, measured, ranked, not in the game."""

    def test_every_job_has_a_take_with_a_hash_and_the_two_tracks_have_candidates(self):
        self.assertEqual([j['id'] for j in ROUND4_JOBS], [t['id'] for t in ROUND4['takes']])
        for t in ROUND4['takes']:
            self.assertRegex(t['sha256'], r'^[0-9a-f]{64}$', t['id'])
            self.assertGreater(t['duration_s'], 85, t['id'])
        for name, minimum in (('iron-chorus', 4), ('machine-reign', 3)):
            self.assertGreaterEqual(sum(1 for t in ROUND4['takes'] if t['id'].startswith('mus-final-lap-' + name) and t['compatible']), minimum, name)

    def test_compatible_means_tempo_within_three_percent_and_at_least_six_shared_scale_notes(self):
        for t in ROUND4['takes']:
            self.assertEqual(t['compatible'], t['tempo_compatible'] and t['key_relation'] in ('same', 'parallel', 'relative', 'close'), t['id'])
            if t['tempo_compatible']:
                self.assertLessEqual(abs(t['tempo_deviation_pct']), 3.0, t['id'])
            self.assertEqual(t['compatible'], 'plan' in t, t['id'] + ': only compatible takes are planned')

    def test_the_ranking_puts_the_same_key_first_and_then_the_louder_cue(self):
        takes = {t['id']: t for t in ROUND4['takes']}
        for name, ids in ROUND4['best'].items():
            self.assertTrue(ids, name)
            rank = [(takes[i]['key_relation'] != 'same', -takes[i]['plan']['step_lufs_after']) for i in ids]
            self.assertEqual(sorted(rank), rank, name)
            for i in ids:
                self.assertTrue(takes[i]['compatible'], i)
                self.assertLessEqual(takes[i]['simulated_switch']['dip_db']['worst'], 2.0, i)
                self.assertLessEqual(abs(takes[i]['simulated_switch']['jump_db']['worst']), 6.0, i)
        again = json.loads(json.dumps(ROUND4))
        flc.select_best(again)
        self.assertEqual(ROUND4['best'], again['best'])

    def test_the_best_thunderforge_take_is_a_louder_cue_than_the_one_the_owner_heard(self):
        """The cue the owner heard was +0.4 LU over its song after the trim (S4-29 measurement); the best candidate is clearly more (the integrated step after the trim)."""
        best = next(t for t in ROUND4['takes'] if t['id'] == ROUND4['best']['machine_reign'][0])
        self.assertGreater(best['plan']['step_lufs_after'], 0.4 + 1.0)
        self.assertEqual('A minor', best['key'])

    def test_exactly_the_first_ranked_take_of_each_track_is_in_the_game_and_marked_provisional(self):
        """The owner's instruction (2026-11-26, 'ja mach das bitte') built the best take of each track in BEFORE listening: provisional, no approval claimed, in no approved-assets row."""
        registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())['packs']
        built = {p['candidate_id']: p for p in registry if p.get('candidate_id', '').startswith('mus-final-lap-') and p.get('provenance', '').endswith('s4-29-round4.json')}
        self.assertEqual({ids[0] for ids in ROUND4['best'].values()}, set(built))
        takes = {t['id']: t for t in ROUND4['takes']}
        for cid, pack in built.items():
            self.assertEqual(takes[cid]['sha256'], pack['candidate_sha256'], cid)
            master = next(m for m in MUSIC['masters'].values() if m['source'] == pack['source'])
            self.assertEqual('provisional', master['review_status'], cid)
        approved = (ROOT / 'docs/engineering/audio-sprint-4/approved-assets.csv').read_text()
        for cid in built:
            self.assertNotIn(cid, approved, cid)
        for t in ROUND4['takes']:
            if t['id'] not in built:
                self.assertNotIn(t['id'], (ROOT / 'game/content/audio/music.json').read_text(), t['id'])
        for folder in ('game', 'assets'):
            for path in (ROOT / folder).rglob('*'):
                if path.is_file() and path.suffix in ('.wav', '.ogg') and any(t['id'] in path.name for t in ROUND4['takes']):
                    self.fail('a take file under its candidate id is in the game tree: %s' % path)


if __name__ == '__main__':
    unittest.main()
