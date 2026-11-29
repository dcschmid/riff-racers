"""S4-32: the click governor of the menus. The Lua suite runs the pure rules, the shell's own repeat timeline through the real navigation module, and the audio service (both interpreters); the rest is the wiring (which
files call what), the development switches, and the numbers the real engine measured (tests/fixtures/ui_audio_engine_1_14_1.json)."""
import json
import os
import re
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402

CUE = (ROOT / 'game/core/audio/ui_cue.lua').read_text()
SERVICE = (ROOT / 'game/core/audio/service.lua').read_text()
FIXTURE = ROOT / 'tests/fixtures/ui_audio_engine_1_14_1.json'


def constant(name):
    return float(re.search(r'^M\.%s=(-?[\d.]+)' % name, CUE, re.M)[1])


def run_lane(interpreter=None, suite='tests.ui_cue'):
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
    def test_the_governor_suite_runs_on_both_interpreters(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('UI CUE PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_governor_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('UI CUE PASS', output)


class Wiring(unittest.TestCase):
    def test_every_ui_sound_goes_through_the_governor(self):
        self.assertIn('function M.play_ui(id,options)', SERVICE)
        self.assertNotIn('M.play_ui=M.play_sfx', SERVICE)
        self.assertIn('ui_cue.decide(M.ui_gate,id,voices.time,muted,options and options.exact)', SERVICE)

    def test_the_governor_is_pure(self):
        for word in ('gui.', 'go.', 'sound.', 'msg.', 'socket', 'require'):
            self.assertNotIn(word, CUE)

    def test_a_muted_ui_or_a_window_without_focus_starts_nothing(self):
        # (S4-33) the volume that mutes a UI sound is the one of the GROUP it is mixed in: the podium cheer sounds in ambience, not in ui
        self.assertIn('M.volumes[def and (def.group or def.category) or "ui"]*M.volumes.master<=0 or not M.focused', SERVICE)

    def test_the_recorder_and_the_off_switch_are_development_only(self):
        self.assertIn('dev_config("racing.audio_state","0")', SERVICE)
        self.assertIn('dev_config("racing.ui_governor","on")', SERVICE)
        index = SERVICE.index('print(string.format("UI_SOUND')
        self.assertIn('function M.record_ui', SERVICE[index - 200:index])
        self.assertEqual(2, SERVICE.count('if record then M.record_ui('))          # a dropped request and a request that went through, nothing is printed without the switch

    def test_the_numbers_are_the_documented_ones(self):
        self.assertAlmostEqual(.18, constant('TAP_GAP'))
        self.assertGreater(constant('TAP_GAP'), 0.1334)             # above the repeat period of a 30 fps frame
        self.assertAlmostEqual(.25, constant('REPEAT_GAP'))
        self.assertAlmostEqual(-4, constant('REPEAT_DB'))
        self.assertAlmostEqual(.40, constant('LONG_GAP'))
        self.assertAlmostEqual(-6, constant('LONG_DB'))
        self.assertAlmostEqual(.8, constant('REFUSE_GAP'))
        self.assertGreaterEqual(constant('REFUSE_GAP'), 0.4)         # longer than the refusal sound itself

    def test_the_ui_files_the_package_touches_are_exactly_these_four_and_each_is_a_few_lines(self):
        import subprocess
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-31 follow-up: docs', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('the S4-31 base commit is not in this history')
        head = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-32', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip() or base
        changed = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        # the range ends at the package's own last commit (S4-33 found the work-tree form failing on the commits of the next package, as S4-31's did for S4-32)
        outside = sorted({f for f in changed if not re.match(r'^(game/core/audio/|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/)', f)})
        self.assertEqual(['game/app/pause_flow.lua', 'game/ui/championship/audio.lua', 'game/ui/championship/finish.lua', 'game/ui/common/commands.lua'], outside)
        for forbidden in ('game.project', 'game/core/rewind', 'game/ui/rewind', 'game/core/race', 'game/core/results', 'game/ui/results', 'game/ui/settings', 'game/ui/pause', 'game/ui/common/view.lua', 'game/ui/shell.gui_script'):
            self.assertEqual([], [f for f in changed if f.startswith(forbidden)])

    def test_the_driver_change_asks_for_the_navigation_click(self):
        text = (ROOT / 'game/ui/championship/audio.lua').read_text()
        self.assertIn('driver_selected="navigate"', text)
        self.assertNotIn('driver_selected="confirm"', text)

    def test_the_finish_chime_is_not_played_again_when_the_screen_is_shown_again(self):
        text = (ROOT / 'game/ui/championship/finish.lua').read_text()
        self.assertIn('if not self.replay then require("game.ui.championship.audio").play("race_results") end', text)
        self.assertEqual(1, text.count('play("race_results")'))

    def test_the_settings_preview_is_exact(self):
        text = (ROOT / 'game/app/pause_flow.lua').read_text()
        self.assertIn('exact=true', text)


@unittest.skipUnless(FIXTURE.exists(), 'the engine runs of S4-32 are not recorded yet')
class Engine(unittest.TestCase):
    """Defold 1.14.1, xvfb: the real screens with the dev recorder (UI_SOUND). The governor off is the behaviour before S4-32 in the same build."""

    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(FIXTURE.read_text())
        cls.flow = cls.doc['flow']
        cls.runs = cls.doc['runs']
        cls.off = ('off1', 'off2')
        cls.on = ('on1', 'on2')

    def test_a_held_direction_is_fewer_and_quieter_clicks(self):
        for name in self.off:
            hold = self.flow[name]['hold']
            self.assertGreaterEqual(hold['navigate_clicks_per_s'], 4.0, name)          # every second repeat, full level: the voice of the click is the only limit
            self.assertEqual(0.0, hold['navigate_mean_level_db'], name)
        for name in self.on:
            hold = self.flow[name]['hold']
            self.assertLessEqual(hold['navigate_clicks_per_s'], 3.4, name)
            self.assertLessEqual(hold['navigate_mean_level_db'], -3.0, name)
            self.assertGreater(hold['dropped'], 15, name)
        self.assertLess(max(self.flow[n]['hold']['started'] for n in self.on), min(self.flow[n]['hold']['started'] for n in self.off))

    def test_every_tap_is_heard_in_full(self):
        for name in self.off + self.on:
            taps = self.flow[name]['taps']
            self.assertEqual(taps['requests'], taps['started'], name)
            self.assertEqual(0, taps['dropped'], name)
            self.assertEqual(0.0, taps.get('navigate_mean_level_db', 0.0), name)

    def test_a_refusal_pressed_over_and_over_answers_less_often(self):
        for off, on in zip(self.off, self.on):
            self.assertGreaterEqual(self.flow[off]['refuse']['by_sound']['disabled']['started'], self.flow[on]['refuse']['by_sound']['disabled']['started'])
            self.assertLessEqual(self.flow[on]['refuse']['by_sound']['disabled']['started'], 2, on)
            self.assertGreaterEqual(self.flow[on]['refuse']['by_sound']['disabled']['started'], 1, on)

    def test_a_muted_ui_starts_no_voice(self):
        for name in self.off:
            self.assertEqual(self.flow[name]['muted']['requests'], self.flow[name]['muted']['started'], name)       # before: every request started a voice nobody hears
        for name in self.on:
            muted = self.flow[name]['muted']
            self.assertGreaterEqual(muted['requests'], 6, name)
            self.assertEqual(0, muted['started'], name)
            self.assertEqual(muted['requests'], muted['dropped'], name)

    def test_the_volume_preview_keeps_its_level(self):
        for name in self.on:
            self.assertEqual(0.0, self.flow[name]['mute-set']['navigate_mean_level_db'], name)

    def test_the_results_chime_is_heard_and_heard_once(self):
        chime = self.doc['results_chime']
        self.assertGreaterEqual(sum(v['denied'] for v in chime['before'].values()), 3)          # the category of two voices refused it in every finish reached by a press
        self.assertEqual(sum(v['requests'] for v in chime['before'].values()), sum(v['denied'] for v in chime['before'].values()))
        self.assertEqual(0, sum(v['denied'] for v in chime['after'].values()))
        self.assertEqual(sum(v['requests'] for v in chime['after'].values()), sum(v['started'] for v in chime['after'].values()))
        self.assertEqual(2, chime['before']['library']['requests'])           # entering the results and coming back from the library
        self.assertEqual(1, chime['after']['library']['requests'])            # the second one is a repeat and is not played

    def test_the_driver_select_makes_one_click_a_step(self):
        off = self.runs['driver_off']['inventory']['CHAMPIONSHIP_SETUP']['navigate']
        on = self.runs['driver_on']['inventory']['CHAMPIONSHIP_SETUP']['navigate']
        self.assertEqual(off['requests'], 2 * off['started'])               # the shell's click and the driver change: one of them is refused by the voice
        self.assertEqual(on['requests'], on['started'] + on['dropped'])
        self.assertGreaterEqual(on['why:same event'], 40)                   # the governor merges the two requests of a step
        self.assertEqual(0, on.get('denied', 0))                            # and the voice limit no longer has to
        self.assertGreaterEqual(self.runs['driver_pad']['inventory']['CHAMPIONSHIP_SETUP']['navigate']['why:same event'], 5)

    def test_the_riff_rewind_controls_sound_through_the_central_paths(self):
        keys = self.runs['rewind_keys']['inventory']
        for screen, sound in (('REWIND_OFFER', 'confirm'), ('REWIND_PLAY', 'confirm'), ('REWIND_PLAY', 'screen_transition'), ('REWIND_SAVE', 'confirm'), ('PAUSE', 'back')):
            self.assertGreaterEqual(keys[screen][sound]['started'], 1, (screen, sound))
        library = self.runs['rewind_library']['inventory']
        self.assertGreaterEqual(library['REWIND_LIBRARY']['navigate']['started'], 1)
        self.assertGreaterEqual(library['REWIND_LIBRARY']['confirm']['started'], 1)         # the delete arming press
        self.assertGreaterEqual(library['REWIND_LIBRARY']['back']['started'], 1)            # BACK TO RESULTS is a Back now
        self.assertNotIn('REWIND_PLAY', self.runs['rewind_keys']['inventory'].get('REWIND_LIBRARY', {}))

    def test_a_screen_change_that_comes_twice_is_one_swish(self):
        for case in ('keys', 'library', 'pad', 'saved-play'):
            play = self.runs['rewind_' + case]['inventory']['REWIND_PLAY']['screen_transition']
            self.assertGreaterEqual(play['dropped'], 2, case)

    def test_the_pause_opens_with_a_sound_and_closes_with_one(self):
        pause = self.runs['journey']['inventory']['PAUSE']
        self.assertGreaterEqual(pause['screen_transition']['started'], 1)
        self.assertGreaterEqual(pause['back']['started'], 1)
        self.assertGreaterEqual(pause['navigate']['started'], 1)

    def test_a_locked_entry_answers_with_the_refusal_on_the_pad_too(self):
        self.assertGreaterEqual(self.runs['gamepad']['inventory']['TRACK_SELECT']['disabled']['started'], 1)

    def test_the_two_requests_of_one_step_in_the_credits_are_one_click(self):
        credits = self.runs['journey']['inventory']['CREDITS']['navigate']
        self.assertGreaterEqual(credits['dropped'], 5)
        self.assertEqual(credits['dropped'], credits['why:same event'])

    def test_the_hook_scan_finds_the_shell_observer_and_the_command_table(self):
        files = {(r['file'], r['how']) for r in self.doc['hooks']}
        self.assertIn(('game/ui/shell.gui_script', 'shell focus observer'), files)
        self.assertIn(('game/ui/common/view.lua', 'command table'), files)
        self.assertEqual([], [r for r in self.doc['hooks'] if r['file'].startswith('game/core/audio/')])


class Docs(unittest.TestCase):
    def test_the_handoff_and_the_accessibility_document_exist(self):
        for name, needles in (('ui-audio-handoff.md', ('navigate', 'confirm', 'back', 'disabled', 'screen_transition', 'ui_cue.lua', 'championship/audio.lua', 'commands.lua', 'pause_flow.lua')),
                              ('11-accessibility.md', ('S4-32', 'ui_cue', 'Stummschaltung'))):
            text = (ROOT / 'docs/engineering/audio-sprint-4' / name).read_text()
            for needle in needles:
                self.assertIn(needle, text, name)


if __name__ == '__main__':
    unittest.main()
