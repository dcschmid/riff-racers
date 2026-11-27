"""S4-31: the audio of the finish, the podium and the finale. The Lua suite runs the real coordinator, the moments and the result cues (both interpreters); the rest is the wiring (who sends which hook at which
moment, with which result id), what is development only, and the numbers the real engine measured (tests/fixtures/presentation_audio_engine_1_14_1.json)."""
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

MUSIC = (ROOT / 'game/core/audio/music.lua').read_text()
PLAYER = (ROOT / 'game/core/audio/music_player.lua').read_text()
MOMENTS = (ROOT / 'game/core/audio/moments.lua').read_text()
FINISH = (ROOT / 'game/ui/championship/finish.lua').read_text()
CEREMONY = (ROOT / 'game/ui/championship/ceremony.lua').read_text()
FIXTURE = ROOT / 'tests/fixtures/presentation_audio_engine_1_14_1.json'
REGISTRY = json.loads((ROOT / 'game/content/audio/music.json').read_text())
STINGERS = ('victory', 'new_record', 'reward_unlock')


def run_lane(interpreter=None, suite='tests.music_presentation'):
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
    def test_the_presentation_suite_runs_on_both_interpreters(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MUSIC PRESENTATION PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_presentation_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('MUSIC PRESENTATION PASS', output)


class Wiring(unittest.TestCase):
    def hook_calls(self):
        """Every `music_hook("victory" | "new_record" | "reward_unlock", ...)` in the game: (file, line, the call's text)."""
        calls = []
        for path in sorted((ROOT / 'game').rglob('*.lua')):
            if path.name in ('music.lua',):
                continue
            for number, line in enumerate(path.read_text().splitlines(), 1):
                for match in re.finditer(r'music_hook\(\s*"(victory|new_record|reward_unlock)"\s*(,\s*\{[^}]*\})?\s*\)', line):
                    calls.append((path.relative_to(ROOT).as_posix(), number, match.group(0)))
        return calls

    def test_every_stinger_hook_names_the_result_it_is_about(self):
        calls = self.hook_calls()
        self.assertGreaterEqual(len(calls), 5)
        for path, number, text in calls:
            self.assertIn('result=', text, '%s:%d %s' % (path, number, text))

    def test_the_stinger_hooks_come_from_the_screens_that_show_the_moment(self):
        senders = sorted({path for path, _, _ in self.hook_calls()})
        self.assertEqual(['game/app/results_flow.lua', 'game/ui/championship/ceremony.lua', 'game/ui/championship/finish.lua', 'game/ui/results/cues.lua'], senders)

    def test_a_solo_win_is_not_announced_at_the_classification(self):
        flow = (ROOT / 'game/app/results_flow.lua').read_text()
        line = next(l for l in flow.splitlines() if 'music_hook("victory"' in l)
        self.assertIn('r.mode=="coop"', line)

    def test_the_finish_screen_binds_the_victory_to_the_winner_stepping_up_and_to_a_live_show(self):
        self.assertIn('{name="victory",at=ENTER[1]}', FINISH)
        self.assertIn('moments.step(self.carry.moments,t,state.ceremony_skip)', FINISH)
        self.assertIn('m.you.tone=="win"', FINISH)

    def test_the_finale_binds_its_sounds_to_the_champion_and_the_cup_and_not_to_the_build_of_the_screen(self):
        self.assertIn('{name="champion",at=podium.FINAL.enter[1]},{name="trophy",at=podium.GLINT.at}', CEREMONY)
        self.assertIn('moments.step(self.carry.moments,t,state.ceremony_skip)', CEREMONY)
        self.assertEqual(1, CEREMONY.count('audio.play("championship_victory")'))
        self.assertEqual(1, CEREMONY.count('audio.play("trophy_unlocked")'))
        build = CEREMONY[CEREMONY.index('function M.enter'):CEREMONY.index('local function stage_time')]
        self.assertNotIn('audio.play(', build)

    def test_the_moments_are_pure(self):
        for word in ('gui.', 'go.', 'sound.', 'msg.', 'socket', 'require'):
            self.assertNotIn(word, MOMENTS)

    def test_the_recorder_lines_are_development_only(self):
        for tag in ('MUSIC_STING', 'MUSIC_CUE'):
            index = MUSIC.index('"' + tag)
            self.assertRegex(MUSIC[max(0, index - 900):index], r'M\.recording')

    def test_the_presentation_script_steps_exist(self):
        for action in ('results', 'victory', 'record', 'unlock', 'podium', 'champion', 'rewind', 'menu', 'newrace'):
            self.assertIn('step.action=="%s"' % action, MUSIC)

    def test_the_stinger_fade_out_is_one_number_and_longer_than_a_click(self):
        value = float(re.search(r'STING_OUT=([\d.]+)', PLAYER)[1])
        self.assertGreaterEqual(value, .1)
        self.assertLessEqual(value, .5)

    def test_the_priorities_put_the_victory_first_and_the_record_last(self):
        priority = dict(re.findall(r'(\w+)=(\d)', re.search(r'M\.STING_PRIORITY=\{([^}]*)\}', MUSIC)[1]))
        self.assertGreater(int(priority['victory']), int(priority['reward_unlock']))
        self.assertGreater(int(priority['reward_unlock']), int(priority['new_record']))

    def test_no_registry_data_and_no_asset_changed(self):
        for name in STINGERS:
            cue = REGISTRY['cues'][name + '_sting']
            self.assertFalse(cue['loop'])
            self.assertIn('approved by the owner after listening', cue['notes'])
            self.assertEqual(name + '_sting', REGISTRY['worlds']['metal'][name + '_sting'])

    def test_no_file_outside_the_audio_ui_and_shell_paths_is_touched(self):
        import subprocess
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-30 CHASE: docs', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('the S4-30 base commit is not in this history')
        changed = subprocess.run(['git', 'diff', '--name-only', base], cwd=ROOT, capture_output=True, text=True).stdout.split()
        changed += subprocess.run(['git', 'ls-files', '--others', '--exclude-standard'], cwd=ROOT, capture_output=True, text=True).stdout.split()
        allowed = re.compile(r'^(game/core/audio/|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/|game/app/(flow|results_flow)\.lua$|game/ui/(results/cues|championship/(finish|ceremony))\.lua$)')
        self.assertEqual([], sorted(f for f in changed if not allowed.match(f)))
        for forbidden in ('game.project', 'game/core/rewind', 'game/core/race', 'game/core/results', 'game/core/championship', 'game/ui/results/model.lua'):
            self.assertEqual([], [f for f in changed if f.startswith(forbidden)])


@unittest.skipUnless(FIXTURE.exists(), 'the engine runs of S4-31 are not recorded yet')
class Engine(unittest.TestCase):
    """Defold 1.14.1: the real screens of the presentation (the probes of UI packages 12, 13 and 15, unchanged, with the dev recorder on) and the coordinator's presentation script recorded as audio."""

    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(FIXTURE.read_text())
        cls.flows = cls.doc['flows']['new']
        cls.script = cls.doc['script']['razorline_riot']

    def run_of(self, name):
        key = next(k for k in self.flows if k.startswith(name + '-1280x720') and not k.endswith('reload'))
        return self.flows[key]

    def moments(self, name):
        return {m['name']: m['scene_s'] for m in self.run_of(name)['moments']}

    def test_the_winner_stinger_comes_when_the_winner_steps_up(self):
        for name in ('finish-call-plain', 'finish-call-repeat', 'finish-call-replay', 'results-standings-quick-win', 'results-standings-finish-win'):
            run = self.run_of(name)
            self.assertEqual(['victory'], run['stingers']['queued'], name)
            self.assertEqual(1, run['stingers']['started'], name)
            self.assertAlmostEqual(2.2, self.moments(name)['victory'], delta=0.1, msg=name)
            self.assertEqual({'lag_s': 0.0, 'name': 'victory'}, run['stingers']['queued_to_start_s'][0], name)
            self.assertEqual(['menu'], sorted({m for m, _ in run['stingers']['modes']}), name)

    def test_a_skipped_show_is_silent(self):
        for name in ('finish-call-skip-early', 'finish-call-pad', 'finish-call-finale-glint-skip', 'finish-call-finale-mash', 'finish-call-finale-deliberate'):
            run = self.run_of(name)
            self.assertEqual([], run['stingers']['queued'], name)
            self.assertEqual(0, run['stingers']['started'], name)

    def test_a_show_that_comes_back_is_not_played_again(self):
        # three visits to the saved highlights and four to the performance page: one stinger, from the first show
        for name in ('finish-call-replay', 'finish-call-repeat'):
            self.assertEqual(1, self.run_of(name)['stingers']['started'], name)

    def test_the_finale_has_its_champion_and_its_cup_on_the_clock_of_the_show(self):
        run = self.run_of('finish-call-finale-glint')
        m = self.moments('finish-call-finale-glint')
        self.assertAlmostEqual(4.4, m['champion'], delta=0.1)
        self.assertAlmostEqual(7.4, m['trophy'], delta=0.1)
        self.assertEqual(['victory', 'reward_unlock'], run['stingers']['queued'])
        self.assertEqual(2, run['stingers']['started'])
        lags = {x['name']: x['lag_s'] for x in run['stingers']['queued_to_start_s']}
        self.assertEqual(0.0, lags['victory'])
        self.assertLess(lags['reward_unlock'], 2.0)          # waits for the end of the first stinger, and is inside STING_LATE
        self.assertEqual(['champion'], sorted({s for _, s in run['stingers']['modes']}))

    def test_the_finale_never_starts_the_plain_menu_music(self):
        for name in ('finish-call-finale-glint', 'finish-call-finale-glint-skip', 'finish-call-finale-mash', 'finish-call-finale-deliberate', 'demo-finale-new-recap', 'demo-finale-new-skip'):
            cues = self.run_of(name)['cues']
            self.assertNotIn('menu_main', cues, name)
            self.assertEqual('global_champion', cues[0], name)

    def test_the_real_series_watched_again_is_silent_and_never_starts_the_menu_music_in_between(self):
        run = self.flows['demo-finale-new-series-1280x720']
        cues = run['cues']
        for i, cue in enumerate(cues):
            if cue == 'global_champion':
                self.assertNotEqual('menu_main', cues[i - 1], cues)
        self.assertGreaterEqual(cues.count('global_champion'), 2)           # the finale watched, and watched again
        self.assertEqual(0, run['stingers']['started'])

    def test_the_podium_music_starts_once_in_every_finish(self):
        for name in ('finish-call-plain', 'finish-call-replay', 'finish-call-repeat', 'results-standings-quick-win'):
            self.assertEqual(['global_podium'], self.run_of(name)['cues'], name)

    def test_three_hooks_in_a_row_make_three_stingers_one_after_the_other_and_never_two_at_once(self):
        s = self.script
        self.assertTrue(s['finished'])
        self.assertEqual(0, s['script_errors'])
        self.assertLessEqual(s['music_voices_peak'], 3)          # the music, the one that fades out, one stinger
        self.assertEqual(['victory', 'new_record', 'reward_unlock'], [v['name'] for v in s['voices']])
        starts = [v['start_s'] for v in s['voices']]
        ends = [v['start_s'] + v['length_s'] for v in s['voices']]
        for end, start in zip(ends, starts[1:]):
            self.assertLessEqual(end, start + 0.05)           # no overlap
        why = {(d['name'], d['why']) for d in s['stingers']['dropped']}
        self.assertEqual({('new_record', 'late'), ('reward_unlock', 'late'), ('victory', 'already played')}, why)

    def test_the_stingers_have_the_length_of_their_cues_and_no_clipping(self):
        lengths = {name: REGISTRY['cues'][name + '_sting']['region'][1] for name in STINGERS}
        for v in self.script['voices'][:2]:
            self.assertAlmostEqual(lengths[v['name']], v['length_s'], delta=0.1, msg=v['name'])
        for v in self.script['voices']:
            self.assertLess(v['peak_dbfs'], -3.0, v['name'])
            self.assertGreater(v['during_lufs'], v['before_lufs'] + 3.0, v['name'])          # the stinger is heard over the music

    def test_a_stinger_that_the_next_race_ends_is_released_not_cut(self):
        last = self.script['voices'][-1]
        newrace = next(x for x in self.script['script'] if x['action'] == 'newrace')
        self.assertLess(last['length_s'], REGISTRY['cues']['reward_unlock_sting']['region'][1] - 0.5)       # it was ended before its end
        self.assertAlmostEqual(newrace['rec_s'], last['start_s'] + last['length_s'], delta=0.1)
        steps = [r['step_share'] for r in self.script['releases']]
        self.assertLessEqual(steps[-1], max(steps[:-1]) + 0.05)          # the release is no bigger a step than the natural ends of the other two

    def test_the_music_follows_the_presentation(self):
        cues = [(c['cue'], c['scene']) for c in self.script['cues']]
        self.assertIn(('results_main', 'nil'), cues)
        i = cues.index(('results_main', 'nil'))
        self.assertEqual([('global_podium', 'podium'), ('global_champion', 'champion')], cues[i + 1:i + 3])
        self.assertEqual('razorline_riot_continuous', cues[-1][0])


class Docs(unittest.TestCase):
    def test_the_event_document_exists_and_names_every_sender(self):
        text = (ROOT / 'docs/engineering/audio-sprint-4/presentation-audio-events.md').read_text()
        for needle in ('finish.lua', 'ceremony.lua', 'cues.lua', 'results_flow.lua', 'flow.lua', 'moments.lua', 'victory', 'new_record', 'reward_unlock', 'championship_victory', 'trophy_unlocked', 'race_results'):
            self.assertIn(needle, text)

    def test_the_gap_matrix_row_of_the_stingers_tells_what_s4_31_did(self):
        text = (ROOT / 'docs/engineering/audio-sprint-4/audio-gap-matrix.csv').read_text()
        row = next(l for l in text.splitlines() if l.startswith('GM-MUS-02,'))
        self.assertIn('S4-31 (2026-11-27)', row)
        self.assertIn('presentation-audio-events.md', row)


if __name__ == '__main__':
    unittest.main()
