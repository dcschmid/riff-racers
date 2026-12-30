"""S4-28: the music state plan (game/core/audio/music_state.lua) and its routes. The Lua suite runs the real modules (the plan, the soundtrack coordinator music.lua, the rivalry thresholds) on both interpreters;
the rest is the registry and the documents the plan has to agree with."""
import json
import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402


def run_lane(interpreter=None, suite='tests.music_state'):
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
    def test_the_state_plan_suite_runs_on_both_interpreters(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MUSIC STATE PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_state_plan_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MUSIC STATE PASS', output)


class Registry(unittest.TestCase):
    """The plan's routes read music.json: the facts the contract names are the registry's."""

    def setUp(self):
        self.music = json.loads((ROOT / 'game/content/audio/music.json').read_text())

    def test_every_track_has_the_cues_the_routes_need(self):
        for name, track in self.music['tracks'].items():
            self.assertIn(track['continuous'], self.music['cues'], name)
            self.assertIn(track['main'], self.music['cues'], name)
            if track.get('final_lap'):
                self.assertIn(track['final_lap'], self.music['cues'], name)
                self.assertFalse(self.music['cues'][track['final_lap']]['loop'], name + ': a final-lap cue returns to the main cue 2 s before its end')

    def test_no_track_is_without_a_final_lap_cue(self):
        """Since SOUND-01 every track's final-lap cue is a part of the race song the owner chose. The fallback for a track without a cue stays tested in tests/music_state.lua."""
        gaps = sorted(n for n, t in self.music['tracks'].items() if not t.get('final_lap'))
        self.assertEqual([], gaps)
        for name, track in self.music['tracks'].items():
            song, final = (self.music['masters'][self.music['cues'][track[k]]['master']] for k in ('main', 'final_lap'))
            self.assertEqual(('reviewed', 'reviewed'), (song['review_status'], final['review_status']), name)
            self.assertTrue(song['review_note'].startswith('owner listening 2026-12-23'), name)
            self.assertIn('sound-01-listening-2', final['review_note'], name + ': the owner heard the cut and the switch to it')

    def test_the_world_has_the_results_music_and_the_victory_stinger(self):
        world = self.music['worlds']['metal']
        for key in ('results_music', 'victory_sting', 'garage_music', 'championship_music', 'podium_music', 'champion_music', 'menu_music', 'rewind_music'):
            self.assertIn(world[key], self.music['cues'], key)

    def test_the_transition_markers_exist_exactly_where_a_final_lap_cue_does(self):
        """S4-28 pinned the markers EMPTY (the wait was always two seconds); S4-29 fills them (tests/test_final_lap.py checks what is in them): a track with a cue has markers, a track without has none."""
        for name, track in self.music['tracks'].items():
            if track.get('final_lap') and track['final_lap'] != track['main']:
                self.assertTrue(track['transition_markers'], name)
            else:
                self.assertEqual([], track['transition_markers'], name)


FIXTURE = ROOT / 'tests/fixtures/music_state_engine_1_14_1.json'
PRIORITY = {'PRE_RACE': 1, 'RACE': 2, 'CHASE': 3, 'FINAL_LAP': 4, 'FINISH': 5, 'RESULTS': 6, 'VICTORY': 7}


class MusicEngine(unittest.TestCase):
    """S4-28, recorded in the real engine 1.14.1 (tests/fixtures/music_state_engine_1_14_1.json; tools/audio_pipeline/music_evidence.py): the app's own soundtrack coordinator through whole races. The lap fixture (one moving
    kart, two laps) on Iron Chorus (no final-lap cue: the fallback) and Razorline Riot (the final-lap cue), and the twelve-kart field with five grudges seeded (seven laps)."""

    @classmethod
    def setUpClass(cls):
        cls.runs = json.loads(FIXTURE.read_text())['runs']

    def test_all_three_runs_are_there_and_ran_through(self):
        self.assertEqual({'music_iron_chorus', 'music_razorline_riot', 'musicfield_duel_razorline_riot'}, set(self.runs))
        for name, run in self.runs.items():
            self.assertTrue(run['finished'], name)
            self.assertEqual(0, run['script_errors'], name)
            self.assertLessEqual(run['music_voices_peak'], 3, name + ': one voice, two while a crossfade lasts')

    def test_one_race_goes_through_every_main_state(self):
        seen = set()
        for run in self.runs.values():
            seen |= set(run['states_seen'])
        self.assertEqual({'PRE_RACE', 'RACE', 'CHASE', 'FINAL_LAP', 'FINISH', 'RESULTS', 'VICTORY'}, seen, 'seven states in the runs, and no flicker through OUT at the start of a race')
        field = self.runs['musicfield_duel_razorline_riot']
        self.assertEqual(['PRE_RACE', 'RACE', 'CHASE', 'FINAL_LAP', 'FINISH', 'RESULTS'], field['states_seen'], 'the twelve-kart race: every main state of one race, in order of priority')

    def test_the_states_only_go_up_except_the_duel(self):
        for name, run in self.runs.items():
            last = 0
            for t in run['transitions']:
                if 'CHASE' in (t['from'], t['to']) and t['from'] in ('RACE', 'CHASE') and t['to'] in ('RACE', 'CHASE'):
                    continue
                self.assertGreater(PRIORITY[t['to']], last - 1, (name, t))
                last = max(last, PRIORITY[t['to']])
            order = [t['to'] for t in run['transitions']]
            self.assertEqual(1, order.count('FINAL_LAP'), name + ': the last lap is one transition')
            self.assertEqual(1, order.count('FINISH'), name + ': the flag is one transition')

    def test_the_duel_is_debounced_in_the_real_race(self):
        field = self.runs['musicfield_duel_razorline_riot']
        episodes = field['chase_episodes']
        self.assertGreaterEqual(len(episodes), 3, 'the seeded grudges make duels')
        self.assertAlmostEqual(2.0, episodes[0]['start'], delta=.3, msg='the first duel is CHASE after CHASE_IN')
        for e in episodes:
            self.assertGreaterEqual(e['length'], 6.0 - .3, 'a CHASE lasts the dwell')
        for gap in field['chase_gaps_s']:
            self.assertGreaterEqual(gap, 6.0 + 2.0 - .3, 'two CHASE are CHASE_REARM + CHASE_IN apart (a first version had a gap of 2.9 s in this very race)')

    def test_the_plan_and_the_coordinator_agree_at_every_change(self):
        expect = {'PRE_RACE': {'race'}, 'RACE': {'race'}, 'CHASE': {'race'}, 'FINAL_LAP': {'final'}, 'FINISH': {'results', 'final'}, 'RESULTS': {'results'}, 'VICTORY': {'results'}}
        for name, run in self.runs.items():
            for t in run['transitions']:
                self.assertIn(t['mode'], expect[t['to']], (name, t))

    def test_the_final_lap_route_and_its_fallback(self):
        raz = self.runs['music_razorline_riot']
        self.assertEqual('razorline_riot_final_lap', raz['final_lap_cue'])
        self.assertAlmostEqual(2.0, raz['final_lap_cue_lag_s'], delta=.25, msg='the cue starts after the wait of 2 s')
        iron = self.runs['music_iron_chorus']
        self.assertIsNone(iron['final_lap_cue'], 'Iron Chorus has no final-lap cue: the song goes on')
        self.assertEqual(['none', 'iron_chorus_continuous', 'results_main'], iron['cue_sequence'])
        self.assertIn('FINAL_LAP', iron['states_seen'], 'and the plan still says FINAL_LAP')

    def test_the_results_come_with_the_flag_and_the_hold_is_the_fade(self):
        for name, run in self.runs.items():
            self.assertLess(run['results_cue_lag_s'], .2, name + ': the results music starts with the mode')
            self.assertGreaterEqual(run['finish_hold_s'], 1.5, name)
            self.assertLess(run['finish_hold_s'], 1.9, name + ': the hold is the 1.5 s fade, on the coordinator\'s clock, although the shell has paused the race')
        self.assertEqual('VICTORY', self.runs['music_razorline_riot']['results_state'])
        self.assertEqual('RESULTS', self.runs['musicfield_duel_razorline_riot']['results_state'], 'not first in the field race: RESULTS')


if __name__ == '__main__':
    unittest.main()
