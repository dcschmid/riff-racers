"""S4-27: the crowd answers the race with a voice (game/core/audio/crowd.lua, `crowd_events` and `crowd_reaction` of the world profiles, rules R14 to R16 of tools/audio_pipeline/world_mix.py).

The Lua suite runs the real modules on both interpreters; the rest is the data: the five profiles are the output of the rule (so a number that drifts is found), a swell that would cover the engine, hide under its
crowd or turn the order of Sprint 3 round is found, and the content check refuses a profile that the game would trip over.
"""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools'))
import lua_suite  # noqa: E402
import world_mix as wm  # noqa: E402

SOUNDS = wm.read_json(wm.SOUNDS)
ASSETS = wm.levels()
WORLDS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']


def world(name):
    return wm.read_json(wm.WORLDS / (name + '.json'))


def run_lane(interpreter=None, suite='tests.audio_crowd'):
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


def rules(name, profile):
    return wm.swell_problems(name, profile, wm.track_of(name), SOUNDS, ASSETS)


class LuaSuite(unittest.TestCase):
    def test_the_crowd_suite_runs_on_both_interpreters(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO CROWD PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_crowd_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO CROWD PASS', output)


class Profiles(unittest.TestCase):
    def test_all_five_worlds_keep_the_rules(self):
        for name in WORLDS:
            self.assertEqual([], wm.check(name), name)

    def test_every_world_answers_with_the_three_events_and_no_two_alike(self):
        seen = set()
        for name in WORLDS:
            events = world(name)['crowd_events']
            self.assertEqual({'go', 'final_lap', 'finish'}, set(events), name)
            key = tuple(events[k]['gain'] for k in ('go', 'final_lap', 'finish'))
            self.assertNotIn(key, seen, name + ' answers like another world')
            seen.add(key)

    def test_the_profile_is_the_output_of_the_rule(self):
        """The numbers in the five files are what `world_mix.py crowd` computes (rounded to two places): a profile or an asset that moves is found here, not by ear."""
        for name in WORLDS:
            design = wm.swell_design(name, world(name), wm.track_of(name), SOUNDS, ASSETS)
            for kind, row in design['events'].items():
                self.assertAlmostEqual(row['gain_for_target'], world(name)['crowd_events'][kind]['gain'], delta=.0051, msg='%s %s' % (name, kind))

    def test_the_strongest_arena_reaches_the_ceiling_and_the_others_stop_short(self):
        designs = {n: wm.swell_design(n, world(n), wm.track_of(n), SOUNDS, ASSETS) for n in WORLDS}
        finish = {n: d['events']['finish']['target_db'] for n, d in designs.items()}
        self.assertEqual(1.0, designs['iron_chorus']['strength'])
        self.assertAlmostEqual(designs['iron_chorus']['ceiling_db'], finish['iron_chorus'], places=1)
        for n in WORLDS[1:]:
            self.assertLess(designs[n]['strength'], 1.0, n)
            self.assertLess(finish[n], designs[n]['ceiling_db'], n)
        self.assertLess(designs['cathedral_of_ash']['strength'], designs['razorline_riot']['strength'], 'the Cathedral cheers least (Sprint 3: finish 0.7 against 0.8)')

    def test_each_event_is_heard_in_the_zone_the_engine_measured(self):
        """The start in `pit`, the last lap and the flag in the first art zone of the track (engine, AUDIO_CROWD lines: Iron Chorus and Razorline Riot `arena`)."""
        for n in WORLDS:
            track = wm.track_of(n)
            rows = wm.swell_design(n, world(n), track, SOUNDS, ASSETS)['events']
            self.assertEqual('pit', rows['go']['zone'], n)
            self.assertEqual(wm.zone_order(track)[0], rows['finish']['zone'], n)
            self.assertEqual(rows['finish']['zone'], rows['final_lap']['zone'], n)

    def test_the_lift_is_given_where_the_crowd_loop_can_be_heard(self):
        have = {n for n in WORLDS if 'crowd_reaction' in world(n)}
        self.assertEqual({'iron_chorus', 'razorline_riot', 'frostfire_run'}, have)
        # the Cathedral's and Thunderforge's crowd layers sit well under their zones: even the biggest lift the rule R9 would allow is under the rest of the zone
        for name in ('cathedral_of_ash', 'machine_reign'):
            w = world(name)
            for zone, layers in w['zones'].items():
                for sid, gain in layers.items():
                    if 'crowd' not in sid:
                        continue
                    own = wm.effective_db(sid, gain * 1.35, SOUNDS, ASSETS)
                    rest = [wm.effective_db(o, og, SOUNDS, ASSETS) for o, og in wm.targets(w, zone).items() if o != sid and o in ASSETS]
                    total = 10 * __import__('math').log10(sum(10 ** (d / 10) for d in rest)) if rest else -99
                    self.assertLess(own, total, '%s %s: a lift of 35 %% still under the rest of the zone' % (name, zone))


class Rules(unittest.TestCase):
    def test_r14_finds_a_swell_that_would_cover_the_engine(self):
        loud = copy.deepcopy(world('iron_chorus'))
        loud['crowd_events']['finish']['gain'] = 1.0
        self.assertTrue(any(p.startswith('R14') for p in rules('iron_chorus', loud)))

    def test_r15_finds_a_swell_that_hides_under_its_crowd(self):
        quiet = copy.deepcopy(world('iron_chorus'))
        quiet['crowd_events']['go']['gain'] = .2
        self.assertTrue(any(p.startswith('R15') for p in rules('iron_chorus', quiet)))

    def test_r16_finds_the_order_of_sprint_3_turned_round(self):
        turned = copy.deepcopy(world('cathedral_of_ash'))
        turned['crowd_events']['final_lap']['gain'] = .62          # the last lap louder than the flag
        self.assertTrue(any(p.startswith('R16') for p in rules('cathedral_of_ash', turned)))

    def test_r16_finds_an_event_the_game_does_not_have(self):
        extra = copy.deepcopy(world('iron_chorus'))
        extra['crowd_events']['pass'] = {'gain': .3}
        self.assertTrue(any(p.startswith('R16') for p in rules('iron_chorus', extra)), 'a pass is not mapped (no Sprint 3 event, matrix GM-AMB-07)')

    def test_r16_finds_a_sound_with_more_than_one_voice_or_a_loop(self):
        sounds = copy.deepcopy(SOUNDS)
        sounds['crowd_start_swell']['max_voices'] = 2
        found = wm.swell_problems('iron_chorus', world('iron_chorus'), wm.track_of('iron_chorus'), sounds, ASSETS)
        self.assertTrue(any(p.startswith('R16') and 'go' in p for p in found))

    def test_a_world_without_the_key_has_nothing_to_check(self):
        bare = copy.deepcopy(world('iron_chorus'))
        bare.pop('crowd_events')
        self.assertEqual([], rules('iron_chorus', bare))


class ContentCheck(unittest.TestCase):
    def errors_of(self, mutate, name='iron_chorus'):
        from audio_pipeline import content
        w = copy.deepcopy(world(name))
        mutate(w)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / (name + '.json')
            path.write_text(json.dumps(w))
            return content.check_profile(ROOT, path, SOUNDS)

    def test_the_five_profiles_are_clean(self):
        for name in WORLDS:
            self.assertEqual([], self.errors_of(lambda w: None, name), name)

    def test_a_profile_the_game_would_trip_over_is_refused(self):
        self.assertIn('invalid ambience crowd events', self.errors_of(lambda w: w.update({'crowd_events': 'loud'})))
        self.assertIn('invalid ambience crowd events', self.errors_of(lambda w: w.update({'crowd_events': {}})))
        self.assertIn('invalid ambience crowd events', self.errors_of(lambda w: w['crowd_events'].update({'pass': {'gain': .3}})))
        self.assertIn('invalid ambience crowd event: go', self.errors_of(lambda w: w['crowd_events']['go'].update({'gain': 1.5})))
        self.assertIn('invalid ambience crowd event: go', self.errors_of(lambda w: w['crowd_events']['go'].update({'gain': 0})))
        self.assertIn('invalid ambience crowd event: go', self.errors_of(lambda w: w['crowd_events']['go'].update({'gain': 'loud'})))
        self.assertIn('invalid ambience crowd event: finish', self.errors_of(lambda w: w['crowd_events']['finish'].update({'range': 100})))
        self.assertIn('invalid ambience crowd event: finish', self.errors_of(lambda w: w['crowd_events'].update({'finish': .5})))


if __name__ == '__main__':
    unittest.main()
