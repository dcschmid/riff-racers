"""S4-35: the player's audio options (reduced dynamics, stereo width, engine level) and their hand-over to Sprint 2. The Lua suites run the model, the factor of every registry sound, the real service and the real
coordinator (access) and the three proposed schema lines against the REAL preference code and Sprint 2's own tests (persistence), both interpreters. The rest is files (who calls what, the switches for development
only, the paths the package touches, that every cited visual signal exists) and the numbers the real engine measured (tests/fixtures/audio_access_engine_1_14_1.json: the protocol of the options;
tests/fixtures/audio_access_scenes_1_14_1.json: the mono check and the reduced-dynamics check)."""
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

ACCESS = (ROOT / 'game/core/audio/access.lua').read_text()
SERVICE = (ROOT / 'game/core/audio/service.lua').read_text()
MUSIC = (ROOT / 'game/core/audio/music.lua').read_text()
PLAN = (ROOT / 'game/core/audio/mix_plan.lua').read_text()
SOUNDS = (ROOT / 'game/content/audio/sounds.lua').read_text()
PROBE = (ROOT / 'game/main/access_probe.lua').read_text()
ENGINE = ROOT / 'tests/fixtures/audio_access_engine_1_14_1.json'
SCENES = ROOT / 'tests/fixtures/audio_access_scenes_1_14_1.json'
ACCESSIBILITY = ROOT / 'docs/engineering/audio-sprint-4/11-accessibility.md'
HANDOFF = ROOT / 'docs/engineering/audio-sprint-4/sprint2-audio-settings-handoff.md'


def code_of(text):
    return re.sub(r'--[^\n]*', '', text)


def run_lane(suite, interpreter=None):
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


class LuaSuites(unittest.TestCase):
    def test_the_access_suite_runs_on_both_interpreters(self):
        code, output = run_lane('tests.audio_access')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO ACCESS PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_access_suite_under_the_engine_vm(self):
        code, output = run_lane('tests.audio_access', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO ACCESS PASS', output)

    def test_the_three_proposed_schema_lines_against_the_real_preferences(self):
        code, output = run_lane('tests.audio_access_persistence')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO ACCESS PERSISTENCE PASS', output)
        for sprint2 in ('SETTINGS PERSISTENCE PASS', 'SETTINGS MODEL PASS', 'UI TEXT FIT'):
            self.assertIn(sprint2, output)        # Sprint 2's own tests ran, with the three lines in the schema, unchanged

    def test_the_schema_carries_exactly_the_lines_of_the_handoff(self):
        # approved by the owner 2026-11-27 (S4-E7): the three lines, nothing else of the preferences changed
        schema = (ROOT / 'game/core/preferences/schema.lua').read_text()
        block = re.search(r'-- BEGIN S4-35 schema\n(.*?)-- END S4-35 schema', HANDOFF.read_text(), re.S)[1]
        self.assertIn(block, schema)
        self.assertEqual(3, len(re.findall(r'^add\("audio","(reduced_dynamics|stereo_width|engine_level)"', schema, re.M)))


class Module(unittest.TestCase):
    def test_the_module_calls_neither_the_engine_nor_the_game(self):
        code = code_of(ACCESS)
        for word in ('sound.', 'go.', 'msg.', 'gui.', 'socket', 'physics.', 'sys.save', 'sys.load'):
            self.assertNotIn(word, code, word)

    def test_it_reads_preferences_only_through_the_schema_and_the_runtime(self):
        self.assertIn('game.core.preferences.runtime', ACCESS)
        self.assertIn('by_id', ACCESS)                 # the key is asked for only when the schema knows it
        self.assertNotIn('sys.', code_of(ACCESS))      # it never reads or writes a save file itself

    def test_the_keys_are_the_ones_of_the_handoff(self):
        for key in ('audio.reduced_dynamics', 'audio.stereo_width', 'audio.engine_level'):
            self.assertIn(key, ACCESS)
            self.assertIn(key, HANDOFF.read_text())

    def test_the_switches_for_development_are_development_only(self):
        self.assertIn('dev_config', ACCESS)            # build_info.dev_config answers only in a debug build
        self.assertIn('"racing.audio_"', ACCESS)
        for field in ('reduced_dynamics', 'stereo_width', 'engine_level'):
            self.assertIn(field, ACCESS)
        self.assertNotIn('os.getenv', ACCESS)
        self.assertNotIn('sys.get_config', code_of(ACCESS))

    def test_the_decisive_numbers(self):
        self.assertRegex(ACCESS, r'CEILING\s*=\s*-18')
        self.assertRegex(ACCESS, r'TAU\s*=\s*\.25')
        self.assertRegex(ACCESS, r'DUCK_SCALE\s*=\s*\.5')
        for name in ('cues', 'ui', 'engines'):
            self.assertRegex(ACCESS, r'EXEMPT\s*=\s*\{[^}]*\b%s\s*=\s*true' % name)    # race signals, menus and engines are never turned down

    def test_every_registry_sound_knows_its_static_peak(self):
        self.assertGreaterEqual(SOUNDS.count('["peak"]='), 98)
        self.assertEqual(SOUNDS.count('["bus"]='), SOUNDS.count('["peak"]='))                # one peak per registry sound (the file also lists the music banks)


class Wiring(unittest.TestCase):
    def test_the_service_applies_the_factor_and_the_width(self):
        self.assertIn('local access=require "game.core.audio.access"', SERVICE)
        self.assertIn('h.base_gain*h.gain*(h.access or 1)', SERVICE)
        self.assertIn('h.access=access.voice_factor(def)', SERVICE)
        self.assertIn('pan*access.state.width', SERVICE)
        self.assertIn('access.update(dt)', SERVICE)
        self.assertIn('access.version~=M.access_seen', SERVICE)
        self.assertIn('function M.set_bus_trim(bus,value)', SERVICE)

    def test_the_coordinator_scales_its_ducks_and_its_energy(self):
        self.assertIn('local access=require "game.core.audio.access"', MUSIC)
        self.assertIn('mix_plan.step(M.mix_state,M.mix_active,dt,access.duck_scale())', MUSIC)
        self.assertIn('chase_mix.target(M.plan.name,M.plan.chase)*access.duck_scale()', MUSIC)
        self.assertIn('access.energy_scale()', MUSIC)

    def test_the_plan_scales_every_cause_but_the_pit(self):
        self.assertIn('function M.step(s,active,dt,scale)', PLAN)
        self.assertIn('if scale and scale~=1 and owner and owner~="pit" then target=target*scale end', PLAN)

    def test_the_solo_switch_exempts_the_probe_voices_only(self):
        self.assertIn('not options.solo_exempt', SERVICE)
        self.assertEqual(0, len(re.findall(r'solo_exempt', MUSIC)))
        self.assertIn('solo_exempt=true', PROBE)

    def test_the_probe_goes_through_the_service_only(self):
        code = code_of(PROBE)
        self.assertNotRegex(code, r'\bsound\.(play|stop|set_gain|set_pan)')
        for call in ('audio.start_loop', 'audio.play_sfx', 'audio.set_bus_trim', 'access.set'):
            self.assertIn(call, code)

    def test_the_probe_is_reached_by_its_own_switch_only(self):
        probe = (ROOT / 'game/main/audio_probe.lua').read_text()
        self.assertIn('racing.access_probe', probe)
        world_mix = (ROOT / 'tools/audio_pipeline/world_mix.py').read_text()
        self.assertIn("'access'", world_mix)
        self.assertIn('AUDIO_FIXTURE_PASS access_probe', world_mix)

    def test_the_package_touches_only_audio_paths(self):
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-34 mix plan: docs', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('the S4-34 base commit is not in this history')
        head = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-35', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not head:
            self.skipTest('the S4-35 commits are not made yet')
        changed = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        # S4-E7 (the owner's approval of 2026-11-27, A-04): three files outside the S4 paths, named one by one
        approved = {'game/core/preferences/schema.lua', 'game/app/settings_probe.lua', 'tools/validation/settings_save_probe.py'}
        allowed = re.compile(r'^(game/core/audio/|game/content/audio/|game/main/(audio|group|access)_probe\.lua$|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/)')
        self.assertEqual([], sorted(f for f in changed if not allowed.match(f) and f not in approved))
        for forbidden in ('game.project', 'game/ui/', 'game/core/rewind', 'game/core/race', 'game/core/pit', 'game/core/progression', 'tools/defold'):
            self.assertEqual([], [f for f in changed if f.startswith(forbidden)], forbidden)
        self.assertEqual([], [f for f in changed if f.startswith(('game/app/', 'game/core/preferences/')) and f not in approved])
        # the approved schema change is the three lines and nothing else
        diff = subprocess.run(['git', 'diff', '-U0', base, head, '--', 'game/core/preferences/schema.lua'], cwd=ROOT, capture_output=True, text=True).stdout
        removed = [l for l in diff.splitlines() if l.startswith('-') and not l.startswith('---')]
        added = [l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++')]
        self.assertEqual([], removed)
        self.assertEqual(3, len(added))     # the markers of the hand-over are not in the schema, only the three lines
        self.assertTrue(all(l.startswith('+add("audio",') for l in added))


@unittest.skipUnless(ENGINE.is_file(), 'no engine fixture of the options protocol')
class EngineProtocol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(ENGINE.read_text())
        cls.checks = cls.doc['checks']

    def test_every_check_of_the_protocol_passed(self):
        self.assertTrue(self.doc['all_ok'])
        self.assertEqual({'width', 'engine', 'all_on', 'restored', 'dynamics', 'blend'}, {k for k in self.checks if k != 'plays'})
        for name, check in self.checks.items():
            if 'ok' in check:
                self.assertTrue(check['ok'], name)
        self.assertEqual(14, len(self.doc['phases']))

    def test_the_stereo_width(self):
        width = self.checks['width']
        self.assertGreater(width['full_balance_db'], 12)                     # the loop sits hard left: 16 dB between the ears
        self.assertLess(abs(width['centre_balance_db']), .3)                 # CENTRE: both ears the same
        self.assertTrue(.5 < width['narrow_balance_db'] < width['full_balance_db'] - 3)
        self.assertLess(abs(width['loop_level_change_centre_db']), .3)       # the width moves the sound, it does not make it louder or quieter
        self.assertLess(abs(width['restored_balance_db'] - width['full_balance_db']), .5)

    def test_the_engine_level(self):
        engine = self.checks['engine']
        for measured, expected in (('level_60_db', 'expected_60_db'), ('level_20_db', 'expected_20_db'), ('trim_api_db', 'expected_trim_db')):
            self.assertAlmostEqual(engine[expected], engine[measured], delta=.3, msg=measured)
        self.assertLess(abs(engine['restored_100_db']), .3)
        self.assertLess(abs(engine['trim_api_off_db']), .3)

    def test_the_options_together_and_taken_away(self):
        self.assertLess(abs(self.checks['all_on']['balance_db']), .3)
        self.assertAlmostEqual(-4.44, self.checks['all_on']['loop_db'], delta=.3)
        self.assertLess(abs(self.checks['restored']['loop_db']), .3)
        self.assertLess(abs(self.checks['restored']['balance_db']), .3)

    def test_the_accents_follow_the_factor_of_their_own_variant(self):
        dynamics = self.checks['dynamics']
        self.assertAlmostEqual(-8.58, dynamics['factor_strong_ice_db'], delta=.05)
        self.assertAlmostEqual(-4.29, dynamics['factor_moderate_ice_db'], delta=.05)
        self.assertAlmostEqual(-1.18, dynamics['factor_strong_heavy_db'], delta=.05)
        for name, plays in self.checks['plays'].items():
            self.assertGreaterEqual(plays['plays'], 30, name)
            self.assertLessEqual(plays['max_deviation_db'], 2.0, name)
        self.assertLessEqual(dynamics['strong_vs_untouched_db'], -6)

    def test_a_race_cue_is_never_turned_down(self):
        self.assertLessEqual(self.checks['dynamics']['cue_spread_db'], 1.5)    # `go` in all 14 phases, STRONG included
        levels = self.checks['dynamics']['cue_levels_dbfs']
        self.assertLessEqual(abs(levels['dyn_strong'] - levels['dyn_off']), 1.0)

    def test_the_change_is_a_ramp_not_a_step(self):
        blend = self.checks['blend']
        self.assertLessEqual(blend['largest_step_share'], .4)
        self.assertAlmostEqual(blend['expected_half_time_s'], blend['half_time_s'], delta=.1)


@unittest.skipUnless(SCENES.is_file(), 'no scene fixture of the mono and dynamics checks')
class EngineScenes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(SCENES.read_text())

    def test_centre_makes_the_effects_mono(self):
        full, centre = self.doc['mono']['engines_full_width']['mono'], self.doc['mono']['engines_centre']['mono']
        self.assertGreater(centre['mean_correlation'], .999)
        self.assertEqual(0.0, centre['fold_down_loss_lu'])
        self.assertLess(centre['mean_correlation'] - full['mean_correlation'], .05)    # the effects were mono-compatible before: the option adds little and loses nothing

    def test_the_mix_is_mono_compatible_in_every_recording(self):
        for name, scene in self.doc['mono'].items():
            self.assertLessEqual(abs(scene['mono']['fold_down_loss_lu']), 1.0, name)
            self.assertEqual(0.0, scene['mono']['share_negative_pct'], name)
            self.assertGreater(scene['mono']['min_correlation'], 0.0, name)
            self.assertEqual(0, scene['peaks']['clipped_samples'], name)

    def test_the_ducks_get_shallower_with_the_option(self):
        duck = self.doc['dynamics']['music_duck']
        self.assertLess(duck['off']['music_duck_db_min'], duck['moderate']['music_duck_db_min'])
        self.assertLess(duck['moderate']['music_duck_db_min'], duck['strong']['music_duck_db_min'])
        self.assertLessEqual(duck['strong']['music_duck_db_min'], -.5)       # the duck is still there: it is shallower, not gone

    def test_the_pit_tools_are_turned_down_by_strong(self):
        pit = self.doc['dynamics']['pit_tools']
        drop = pit['whole_recording_peak_dbfs']['strong'] - pit['whole_recording_peak_dbfs']['off']
        self.assertAlmostEqual(pit['expected_db']['loudest_sound_pit_wheel_fit'], drop, delta=1.0)
        last = pit['last_pit_wrench_dbfs']['strong'] - pit['last_pit_wrench_dbfs']['off']
        self.assertAlmostEqual(pit['expected_db']['pit_wrench'], last, delta=.5)

    def test_what_the_option_must_not_do_it_did_not(self):
        for kind in ('effects', 'mix'):
            for name, scene in self.doc['dynamics'][kind].items():
                self.assertEqual(0, scene['peaks']['clipped_samples'], kind + name)
                self.assertLessEqual(scene['peaks']['true_peak_dbtp'], -3.0, kind + name)
        mix = self.doc['dynamics']['mix']
        self.assertLessEqual(abs(mix['strong']['peaks']['mean_lufs'] - mix['off']['peaks']['mean_lufs']), .5)    # the loudness of the whole is the loudness it was


class UiProbe(unittest.TestCase):
    def test_the_engine_probe_of_the_menu_names_the_three_options_and_the_restart(self):
        text = (ROOT / 'tools/audio_pipeline/access_ui_probe.py').read_text()
        for needle in ("'reduced_dynamics'", "'stereo_width'", "'engine_level'", 'preferences_line', "run.close()", "'access-ui-%s-restart'", 'ACCESS UI PASS'):
            self.assertIn(needle, text, needle)
        self.assertNotIn('sys.save', text)          # it presses keys: it never writes a save itself

    def test_the_save_probe_reads_a_line_only_when_it_is_complete(self):
        text = (ROOT / 'tools/validation/settings_save_probe.py').read_text()
        self.assertIn('def preferences_line(run,index):', text)
        self.assertEqual(0, len(re.findall(r"json\.loads\(re\.findall\(r'SHELL_PREFERENCES", text)))      # no direct read of the half-written line


class VisibleSignals(unittest.TestCase):
    """11-accessibility.md section 6: every cited identifier is in its file, so the table does not age."""
    CITATION = re.compile(r'`(game/[\w/]+\.lua)`: `([^`]+)`')

    def test_every_citation_of_the_table_resolves(self):
        text = ACCESSIBILITY.read_text()
        section = text[text.index('## 6. '):text.index('## 7. ')]
        citations = self.CITATION.findall(section)
        self.assertGreaterEqual(len(citations), 11)
        for path, identifier in citations:
            self.assertTrue((ROOT / path).is_file(), path)
            self.assertIn(identifier.lower(), (ROOT / path).read_text().lower(), '%s: %s' % (path, identifier))

    def test_the_pit_words_of_the_table_are_the_words_of_the_hud(self):
        present = (ROOT / 'game/ui/hud/present.lua').read_text()
        for word in ('PIT STOP ASKED', 'PIT IN', 'SLOW DOWN', 'MERGE', 'SERVICE'):
            self.assertIn(word, present, word)

    def test_no_option_reads_or_writes_game_state(self):
        # the options are a consumer of events: nothing in the module or the probe reaches a race module
        for text in (code_of(ACCESS), code_of(PROBE)):
            for module in ('game.core.race', 'game.core.pit', 'game.core.kart', 'game.core.rewind', 'game.core.scoring'):
                self.assertNotIn(module, text, module)


class Docs(unittest.TestCase):
    def test_the_accessibility_document_has_the_sections(self):
        text = ACCESSIBILITY.read_text()
        for heading in ('## 5. S4-35', '### 5.2', '### 5.3', '### 5.4', '## 6. ', '## 7. ', '## 8. '):
            self.assertIn(heading, text, heading)
        for needle in ('REDUCED DYNAMICS', 'STEREO WIDTH', 'ENGINE LEVEL', 'Mono', 'Rollback', 'Kompressor', 'nichts gehört', 'NOT TESTED'):
            self.assertIn(needle, text.replace('**Offen / nicht belegt:** **nichts gehört**', 'nichts gehört'), needle)
        self.assertNotIn('{{', text)

    def test_the_handoff_carries_the_schema_block_and_the_contract(self):
        text = HANDOFF.read_text()
        block = re.search(r'-- BEGIN S4-35 schema\n(.*?)-- END S4-35 schema', text, re.S)
        self.assertIsNotNone(block)
        self.assertEqual(3, len(re.findall(r'^add\("audio",', block[1], re.M)))
        for needle in ('Parametervertrag', 'Standard', 'Neustart', 'Rücknahme', 'set_bus_trim', 'access.set', 'Offene Entscheidungen', 'tests/audio_access_persistence.lua'):
            self.assertIn(needle, text, needle)

    def test_the_scope_document_knows_the_package(self):
        scope = (ROOT / 'docs/engineering/audio-sprint-4/00-scope-and-safety.md').read_text()
        self.assertIn('access_probe', scope)
        self.assertIn('S4-35', scope)
        self.assertIn('sprint2-audio-settings-handoff.md', scope)
        self.assertIn('S4-E7', scope)
        self.assertRegex(scope, r'\| A-04 \|[^\n]*GRANTED')


if __name__ == '__main__':
    unittest.main()
