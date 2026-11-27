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
        self.assertIn('{name="victory",at=ENTER[1],skip=true}', FINISH)
        self.assertIn('moments.step(self.carry.moments,t,self.replay and "replay" or state.ceremony_skip and "skip" or nil)', FINISH)
        self.assertIn('m.you.tone=="win"', FINISH)
        self.assertIn('service.play_ui("crowd_podium_cheer")', FINISH)

    def test_the_finale_binds_its_sounds_to_the_champion_and_the_cup_and_not_to_the_build_of_the_screen(self):
        self.assertIn('{name="champion",at=podium.FINAL.enter[1],skip=true},{name="trophy",at=podium.GLINT.at}', CEREMONY)
        self.assertIn('moments.step(self.carry.moments,t,self.carry.replay and "replay" or state.ceremony_skip and "skip" or nil)', CEREMONY)
        self.assertIn('self.carry.replay=state.ceremony_skip==true', CEREMONY)
        self.assertEqual(1, CEREMONY.count('service.play_ui("crowd_podium_cheer")'))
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
        for action in ('results', 'victory', 'record', 'unlock', 'cheer', 'podium', 'champion', 'rewind', 'menu', 'newrace'):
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
        # what the package changed: from the S4-30 base to the work tree (its own commits and what is not committed yet), so that the packages after it have their own scope tests
        head = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-31 finish', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip() or base
        changed = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        changed += subprocess.run(['git', 'diff', '--name-only', head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        changed += subprocess.run(['git', 'ls-files', '--others', '--exclude-standard'], cwd=ROOT, capture_output=True, text=True).stdout.split()
        allowed = re.compile(r'^(game/core/audio/|game/content/audio/|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/|game/app/(flow|results_flow)\.lua$|game/app/app\.collection$|game/ui/(results/cues|championship/(finish|ceremony))\.lua$)')       # app.collection: generated, the shell's bank `ui` got two components (the podium cheer)
        self.assertEqual([], sorted(f for f in changed if not allowed.match(f)))
        for forbidden in ('game.project', 'game/core/rewind', 'game/core/race', 'game/core/results', 'game/core/championship', 'game/ui/results/model.lua'):
            self.assertEqual([], [f for f in changed if f.startswith(forbidden)])


@unittest.skipUnless(FIXTURE.exists(), 'the engine runs of S4-31 are not recorded yet')
class Engine(unittest.TestCase):
    """Defold 1.14.1: the real screens of the presentation (the probes of UI packages 12, 13 and 15, unchanged, with the dev recorder on), the coordinator's presentation scripts recorded as audio, and the crowd
    of the podium in the real mix."""

    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(FIXTURE.read_text())
        cls.flows = cls.doc['flows']['final']
        cls.finish = cls.doc['script']['finish']
        cls.finale = cls.doc['script']['finale']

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
            lag = run['stingers']['queued_to_start_s'][0]
            self.assertEqual('victory', lag['name'], name)
            self.assertLess(lag['lag_s'], 0.05, name)                 # it starts in the update that asked for it (the scene's music has arrived)
            self.assertEqual(['menu'], sorted({m for m, _ in run['stingers']['modes']}), name)

    def test_a_player_who_skips_the_show_hears_the_win_once_when_the_final_picture_appears(self):
        for name in ('finish-call-skip-early', 'finish-call-pad'):
            run = self.run_of(name)
            self.assertEqual(['victory'], run['stingers']['queued'], name)
            self.assertEqual(1, run['stingers']['started'], name)
            self.assertEqual({'victory': 99.0}, self.moments(name), name)             # the clock the skip sets
        for name in ('finish-call-finale-glint-skip', 'finish-call-finale-mash', 'finish-call-finale-deliberate'):
            run = self.run_of(name)
            self.assertEqual({'champion': 99.0}, self.moments(name), name)           # the champion, not the cup
            self.assertEqual(['victory'], run['stingers']['queued'], name)            # five Esc in 0.6 s are one announcement
            self.assertEqual(1, run['stingers']['started'], name)

    def test_leaving_at_once_after_the_skip_leaves_no_stinger_behind(self):
        run = self.run_of('demo-finale-final-skip')           # Esc, then Enter: the finale is left in the same breath
        self.assertEqual(['victory'], run['stingers']['queued'])
        self.assertEqual(0, run['stingers']['started'])
        self.assertEqual(['global_champion', 'global_championship'], run['cues'])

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
        self.assertLess(lags['victory'], 0.05)
        self.assertLess(lags['reward_unlock'], 2.0)          # waits for the end of the first stinger, and is inside STING_LATE
        self.assertEqual(['champion'], sorted({s for _, s in run['stingers']['modes']}))

    def test_the_finale_never_starts_the_plain_menu_music(self):
        for name in ('finish-call-finale-glint', 'finish-call-finale-glint-skip', 'finish-call-finale-mash', 'finish-call-finale-deliberate', 'demo-finale-final-recap', 'demo-finale-final-skip'):
            cues = self.run_of(name)['cues']
            self.assertNotIn('menu_main', cues, name)
            self.assertEqual('global_champion', cues[0], name)

    def test_the_real_series_watched_again_is_silent_and_never_starts_the_menu_music_in_between(self):
        run = self.flows['demo-finale-final-series-1280x720']
        cues = run['cues']
        for i, cue in enumerate(cues):
            if cue == 'global_champion':
                self.assertNotEqual('menu_main', cues[i - 1], cues)
        self.assertGreaterEqual(cues.count('global_champion'), 2)           # the finale watched, and watched again
        self.assertEqual(1, run['stingers']['started'])                       # the first watching (skipped by the probe): once; the second visit: nothing
        self.assertEqual(1, len(run['moments']))

    def test_the_podium_music_starts_once_in_every_finish(self):
        for name in ('finish-call-plain', 'finish-call-replay', 'finish-call-repeat', 'results-standings-quick-win'):
            self.assertEqual(['global_podium'], self.run_of(name)['cues'], name)

    def test_three_hooks_in_a_row_make_three_stingers_one_after_the_other_and_never_two_at_once(self):
        s = self.finish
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
        for v in self.finish['voices'][:2] + self.finale['voices']:
            if v['name'] == 'reward_unlock' and v in self.finish['voices']:
                continue                                           # that one is ended by the next race on purpose
            self.assertAlmostEqual(lengths[v['name']], v['length_s'], delta=0.1, msg=v['name'])
        for v in self.finish['voices'] + self.finale['voices']:
            self.assertLess(v['peak_dbfs'], -3.0, v['name'])
        for v in self.finish['voices']:
            self.assertGreater(v['during_lufs'], v['before_lufs'] + 3.0, v['name'])          # the stinger is heard over the music

    def test_the_finale_has_the_champion_stinger_and_after_it_the_cups(self):
        s = self.finale
        self.assertEqual(['victory', 'reward_unlock'], [v['name'] for v in s['voices']])
        first, second = s['voices']
        self.assertAlmostEqual(first['start_s'] + first['length_s'], second['start_s'], delta=0.05)       # the second starts when the first has ended
        self.assertEqual([], s['stingers']['dropped'])
        self.assertEqual(0, s['script_errors'])

    def test_a_stinger_that_the_next_race_ends_is_released_not_cut(self):
        last = self.finish['voices'][-1]
        newrace = next(x for x in self.finish['script'] if x['action'] == 'newrace')
        self.assertLess(last['length_s'], REGISTRY['cues']['reward_unlock_sting']['region'][1] - 0.5)       # it was ended before its end
        self.assertAlmostEqual(newrace['rec_s'], last['start_s'] + last['length_s'], delta=0.1)
        steps = [r['step_share'] for r in self.finish['releases']]
        self.assertLessEqual(steps[-1], max(steps[:-1]) + 0.05)          # the release is no bigger a step than the natural ends of the other two

    def test_the_music_follows_the_presentation(self):
        cues = [(c['cue'], c['scene']) for c in self.finish['cues']]
        self.assertIn(('results_main', 'nil'), cues)
        i = cues.index(('results_main', 'nil'))
        self.assertEqual([('global_podium', 'podium'), ('global_champion', 'champion')], cues[i + 1:i + 3])
        self.assertEqual('razorline_riot_continuous', cues[-1][0])


@unittest.skipUnless(FIXTURE.exists(), 'the engine runs of S4-31 are not recorded yet')
class EngineFollowUp(unittest.TestCase):
    """The crowd of the podium in the real mix, and co-op after Riff Rewind in the real journey."""

    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(FIXTURE.read_text())

    def test_the_podium_crowd_lifts_the_real_mix_and_the_method_is_quiet_before_it(self):
        c = self.doc['cheer']
        self.assertLessEqual(c['noise_before_db'], 0.6)                    # the two recordings agree before the cheer
        self.assertGreaterEqual(c['cheer_adds_db']['median'], 0.8)          # it is there
        self.assertGreaterEqual(c['cheer_adds_db']['max'], 2.0)
        self.assertLessEqual(c['cheer_adds_db']['max'], 6.0)                # and it does not bury the music
        self.assertGreater(c['with_cheer_lufs'], c['without_cheer_lufs'])

    def test_the_real_co_op_journey_gets_the_results_music_back_after_the_replay(self):
        c = self.doc['coop_rewind']
        self.assertEqual('PASS', c['result'])
        self.assertEqual(['REWIND_OFFER', 'REWIND_PLAY', 'REWIND_SAVE', 'RESULTS'], c['states'][1:])
        self.assertEqual(['results_main(results/nil)', 'global_riff_rewind(menu/rewind)', 'results_main(results/rewind)'], c['cues'])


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
