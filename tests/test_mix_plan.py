"""S4-34: the mix plan of the soundtrack's ducks. The Lua suite runs the model, the priority rule, the smoothing, the recorded race and the real coordinator (both interpreters: LuaJIT's length rule once lost the
cause of a duck in the engine and the other interpreter did not); the rest is files (who calls what, the switches for development only, the paths the package touches) and the numbers the real engine measured
(tests/fixtures/mix_priority_engine_1_14_1.json: the pit stop against the music, the long race before and after, the worst moments)."""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402

PLAN = (ROOT / 'game/core/audio/mix_plan.lua').read_text()
MUSIC = (ROOT / 'game/core/audio/music.lua').read_text()
AMBIENCE = (ROOT / 'game/core/audio/ambience.lua').read_text()
FIXTURE = ROOT / 'tests/fixtures/mix_priority_engine_1_14_1.json'
MIXING = ROOT / 'docs/engineering/audio-sprint-4/10-mixing.md'


def constant(cause, key):
    line = re.search(r'^\s*%s=\{([^}]*)\}' % cause, PLAN, re.M)[1]
    return float(re.search(r'%s=(-?[\d.]+)' % key, line)[1])


def run_lane(interpreter=None, suite='tests.mix_plan'):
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
    def test_the_mix_plan_suite_runs_on_both_interpreters(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MIX PLAN PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_mix_plan_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MIX PLAN PASS', output)


class Table(unittest.TestCase):
    def test_the_causes_and_their_numbers(self):
        self.assertEqual(-6, constant('pit', 'depth'))
        self.assertEqual(-3, constant('event', 'depth'))
        self.assertEqual(-1.5, constant('telegraph', 'depth'))
        self.assertEqual(.12, constant('event', 'attack'))                 # the event is what it was before S4-34
        self.assertEqual(.12, constant('event', 'release'))
        self.assertGreaterEqual(constant('telegraph', 'hold'), 1.6)        # bridges the median gap of the warnings of the recorded race (1.63 s)
        self.assertGreater(constant('pit', 'priority'), constant('event', 'priority'))
        self.assertGreater(constant('event', 'priority'), constant('telegraph', 'priority'))

    def test_the_way_back_is_never_faster_than_the_way_down(self):
        for cause in ('pit', 'event', 'telegraph'):
            self.assertGreaterEqual(constant(cause, 'release'), constant(cause, 'attack'), cause)

    def test_a_warning_is_a_hint_not_a_step(self):
        # the slope of its way back (dB per second) is under the 90th percentile of the music's own motion (1.65 dB/s, 10-mixing.md section 11)
        self.assertLessEqual(-constant('telegraph', 'depth') / constant('telegraph', 'release'), 1.65)

    def test_the_module_is_pure(self):
        for word in ('sound.', 'go.', 'msg.', 'gui.', 'socket', 'require'):
            self.assertNotIn(word, re.sub(r'--[^\n]*', '', PLAN), word)

    def test_no_limiter_or_compressor_is_claimed_or_called(self):
        code = re.sub(r'--[^\n]*', '', PLAN)
        for word in ('limiter', 'compressor', 'get_peak', 'get_rms'):
            self.assertNotIn(word, code)


class Wiring(unittest.TestCase):
    def test_the_coordinator_uses_the_plan(self):
        self.assertIn('local mix_plan=require "game.core.audio.mix_plan"', MUSIC)
        self.assertIn('mix_plan.step(M.mix_state,M.mix_active,dt,access.duck_scale())', MUSIC)       # S4-35: the player's reduced dynamics scales the depth (1 without it)
        self.assertIn('mix_plan.lifetime("telegraph",seconds)', MUSIC)

    def test_the_hazard_warning_names_its_cause(self):
        self.assertIn('audio.music_hook("duck",{seconds=.6,cause="telegraph"})', AMBIENCE)
        self.assertIn('M.duck(d.seconds,d.reason,d.active,d.cause)', MUSIC)

    def test_the_command_queue_keeps_the_argument_count(self):
        self.assertIn('n=select("#",...)', MUSIC)
        self.assertIn('(unpack or table.unpack)(command.args,1,command.n or #command.args)', MUSIC)

    def test_the_switch_for_the_build_before_is_development_only(self):
        self.assertIn('dev_config("racing.mix_priority","on")=="off"', MUSIC)
        # the default is the plan; the old rule stays in the same update for A/B
        self.assertIn('if mix_off() then', MUSIC)
        self.assertIn('local target=(M.duck_time>0 or next(M.ducks or {})) and 10^(-3/20) or 1', MUSIC)

    def test_the_recorder_lines_are_development_only(self):
        for tag in ('MUSIC_DUCK', 'MUSIC_MIX'):
            index = MUSIC.index('"' + tag)
            self.assertRegex(MUSIC[max(0, index - 700):index], r'M\.recording')

    def test_the_package_touches_only_audio_paths(self):
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-33 buses and mixer groups: docs', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('the S4-33 base commit is not in this history')
        head = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-34', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not head:
            self.skipTest('the S4-34 commits are not made yet')
        changed = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        allowed = re.compile(r'^(game/core/audio/|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/)')
        self.assertEqual([], sorted(f for f in changed if not allowed.match(f)))
        for forbidden in ('game.project', 'game/ui/', 'game/app/', 'game/main/', 'game/core/rewind', 'game/core/race', 'game/core/pit', 'game/core/preferences'):
            self.assertEqual([], [f for f in changed if f.startswith(forbidden)])


@unittest.skipUnless(FIXTURE.is_file(), 'no engine fixture of the mix plan')
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(FIXTURE.read_text())

    def test_the_pit_actions_stand_further_above_the_music(self):
        pit = self.doc['pit']
        before, after = pit['before'], pit['after']
        self.assertGreaterEqual(after['snr_lu_median'] - before['snr_lu_median'], 2.0)       # -10.1 LU to -7.4 LU: 2.7
        self.assertGreater(after['snr_peak_median_db'], before['snr_peak_median_db'] + 2.0)  # their peaks go from level with the music's to 2.8 dB above
        self.assertAlmostEqual(-6.0, after['music_duck_db_min'], delta=.1)
        self.assertAlmostEqual(-3.0, before['music_duck_db_min'], delta=.1)
        self.assertEqual(6, len(before['actions']))
        self.assertEqual(6, len(after['actions']))

    def test_the_switch_reproduces_the_build_before(self):
        pit = self.doc['pit']
        self.assertAlmostEqual(.8 * 10 ** (-3 / 20), pit['duck_gain_switch_off'], delta=.002)
        self.assertAlmostEqual(.8 * 10 ** (-6 / 20), pit['duck_gain_plan'], delta=.002)

    def test_the_pump_is_gone_in_the_long_race(self):
        long = self.doc['long_race']
        before, after = long['before']['duck'], long['after']['duck']
        self.assertGreaterEqual(before['dips_per_min'], 9)
        self.assertLessEqual(after['dips_per_min'], 3.5)
        self.assertEqual(before['requests'], after['requests'])                # the same race: the game asked for the same ducks
        self.assertGreaterEqual(after['min_db'], -3.05)

    def test_what_the_plan_must_not_change_it_did_not(self):
        long = self.doc['long_race']
        for key in ('sample_peak_dbfs', 'clipped_samples'):
            self.assertLessEqual(abs(long['before']['peaks'][key] - long['after']['peaks'][key]), .6 if key != 'clipped_samples' else 0, key)
        self.assertAlmostEqual(long['before']['peaks']['mean_lufs'], long['after']['peaks']['mean_lufs'], delta=.5)
        self.assertAlmostEqual(long['before']['fatigue']['slope_db_per_min'], long['after']['fatigue']['slope_db_per_min'], delta=.15)
        self.assertAlmostEqual(long['before']['fatigue']['lra_lu'], long['after']['fatigue']['lra_lu'], delta=.6)
        self.assertLessEqual(long['after']['jumps']['rises_over_9'], long['before']['jumps']['rises_over_9'] + 0)

    def test_the_worst_moments_stay_clear_of_full_scale(self):
        scenes = {'long race': self.doc['long_race']['before'], 'long race (plan)': self.doc['long_race']['after'], **self.doc['worst']}
        for name, scene in scenes.items():
            self.assertEqual(0, scene['peaks']['clipped_samples'], name)
            self.assertLessEqual(scene['peaks']['true_peak_dbtp'], -3.0, name)         # at least 3 dB of headroom in every scene, measured (the loudest: -5.5 dBTP)

    def test_the_mix_is_mono_compatible_in_every_scene(self):
        scenes = {'long race': self.doc['long_race']['after'], **self.doc['worst']}
        for name, scene in scenes.items():
            self.assertLessEqual(abs(scene['mono']['fold_down_loss_lu']), 1.0, name)    # nothing cancels in the fold-down
            self.assertEqual(0.0, scene['mono']['share_negative_pct'], name)            # no window with out-of-phase channels
            self.assertGreater(scene['mono']['min_correlation'], 0.0, name)

    def test_the_voice_budget_has_room_at_twelve_drivers(self):
        for name, voices in self.doc['voices'].items():
            self.assertLessEqual(voices['managed_peak'], 33, name)
            self.assertLessEqual(voices['managed_peak'], 24, name)                      # the measured peak is 22 of 33: a third of the budget is free
            self.assertLessEqual(voices['denied_category_full'], 0, name)


class Docs(unittest.TestCase):
    def test_the_mixing_document_has_the_section(self):
        text = MIXING.read_text()
        self.assertRegex(text, r'## 13\. S4-34')
        for needle in ('Prioritätsauflösung', 'Pit', 'Peak', 'Mono', 'Ermüdung', 'A/B', 'Rollback', 'racing.mix_priority'):
            self.assertIn(needle, text, needle)


if __name__ == '__main__':
    unittest.main()
