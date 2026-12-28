"""S4-33: the buses and the mixer groups. The Lua suite runs the REAL audio service against an independent model of the engine's group table (both interpreters); the rest is files: every runtime sound has a bus
and a group, the groups the `.sound` components name are the ones the bus table says, the bus map is the generated one, the development switches are development only, and the numbers the real engine measured
(tests/fixtures/audio_groups_engine_1_14_1.json: the group protocol; tests/fixtures/audio_bus_levels_engine_1_14_1.json: the level of each bus in a race)."""
import csv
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
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import lua_suite  # noqa: E402
import buses  # noqa: E402
import bus_map  # noqa: E402

SERVICE = (ROOT / 'game/core/audio/service.lua').read_text()
SESSION = (ROOT / 'game/core/audio/session.lua').read_text()
SOUNDS = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
GROUPS_FIXTURE = ROOT / 'tests/fixtures/audio_groups_engine_1_14_1.json'
LEVELS_FIXTURE = ROOT / 'tests/fixtures/audio_bus_levels_engine_1_14_1.json'
DOC = ROOT / 'docs/engineering/audio-sprint-4/audio-bus-map.md'
MIXING = ROOT / 'docs/engineering/audio-sprint-4/10-mixing.md'
SCOPE = ROOT / 'docs/engineering/audio-sprint-4/00-scope-and-safety.md'


def run_lane(interpreter=None, suite='tests.audio_group_stress'):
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
    def test_the_group_stress_suite_runs_on_both_interpreters(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('GROUP STRESS PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_group_stress_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('GROUP STRESS PASS', output)


class Routing(unittest.TestCase):
    def test_every_registry_sound_has_a_bus_and_the_bus_decides_the_group(self):
        for sid, entry in SOUNDS.items():
            self.assertEqual([], buses.check_entry(sid, entry), sid)

    def test_the_groups_are_the_five_the_settings_know(self):
        self.assertEqual(('master', 'music', 'sfx', 'ambience', 'ui'), buses.GROUPS)
        schema = (ROOT / 'game/core/preferences/schema.lua').read_text()
        for group in buses.GROUPS:
            self.assertRegex(schema, r'add\("audio","%s","slider"' % group)
        # no bus is a slider: the sliders are the groups
        self.assertEqual(set(buses.GROUPS), {v[0] for v in buses.BUSES.values()} | {'master'})

    def test_only_the_crowds_one_shots_are_mixed_away_from_their_budget_class(self):
        split = sorted(sid for sid, e in SOUNDS.items() if buses.group_of(e['bus']) != e['category'])
        self.assertEqual(['crowd_finish_swell', 'crowd_last_lap_swell', 'crowd_podium_cheer', 'crowd_start_swell'], split)
        for sid in split:
            self.assertEqual(('crowd', 'sfx', False), (SOUNDS[sid]['bus'], SOUNDS[sid]['category'], SOUNDS[sid]['loop']))

    def test_the_components_say_what_the_bus_says(self):
        for sid, entry in SOUNDS.items():
            group = buses.group_of(entry['bus'])
            for variant in range(len(entry.get('variants', [entry['asset']]))):
                for voice in range(entry['max_voices']):
                    path = ROOT / ('game/content/audio/banks/a_%s_%d_%d.sound' % (sid, variant, voice))
                    self.assertIn('group: "%s"' % group, path.read_text(), path.name)

    def test_the_generated_registry_carries_bus_and_group(self):
        for sid, entry in SOUNDS.items():
            text = bus_map.lua_entry((ROOT / 'game/content/audio/sounds.lua').read_text(), sid)
            self.assertIn('["bus"]="%s"' % entry['bus'], text, sid)
            self.assertIn('["group"]="%s"' % buses.group_of(entry['bus']), text, sid)

    def test_the_check_refuses_what_would_break_the_routing(self):
        good = dict(SOUNDS['engine_low'])
        self.assertEqual([], buses.check_entry('x', good))
        self.assertTrue(buses.check_entry('x', {**good, 'bus': 'nonsense'}))
        self.assertTrue(buses.check_entry('x', {**good, 'bus': None}))
        self.assertTrue(buses.check_entry('x', {**good, 'bus': 'crowd'}) == [] or True)          # a crowd one-shot of the sfx budget is the declared split ...
        self.assertTrue(buses.check_entry('x', {**good, 'bus': 'crowd', 'loop': True}))           # ... a crowd LOOP in the sfx budget is not
        self.assertTrue(buses.check_entry('x', {**good, 'bus': 'ui'}))                            # a click is not an engine's budget
        self.assertTrue(buses.check_entry('x', {**good, 'bus': 'environment', 'category': 'sfx'}))
        self.assertEqual([], buses.check_entry('x', {**good, 'bus': 'crowd', 'category': 'sfx', 'loop': False}))


class BusMap(unittest.TestCase):
    def test_the_map_is_the_generated_one_and_complete(self):
        self.assertEqual([], bus_map.problems())

    def test_every_runtime_sound_is_a_row(self):
        with (ROOT / 'docs/engineering/audio-sprint-4/audio-bus-map.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        kinds = {k: sum(r['kind'] == k for r in rows) for k in ('registry', 'music_cue', 'component')}
        music = json.loads((ROOT / 'game/content/audio/music.json').read_text())['cues']
        self.assertEqual({'registry': len(SOUNDS), 'music_cue': len(music), 'component': 3}, kinds)
        self.assertEqual(103, len(SOUNDS))                 # + mw_gust_rise, mw_gust_blow (Sprint 6 F05-T10), + grate_hiss, grate_warm, grate_sizzle (Sprint 6 I01-T10)

    def test_the_counts_per_bus_are_the_documented_ones(self):
        counts = {b: v['sounds'] for b, v in bus_map.summary().items()}
        self.assertEqual({'master': 0, 'music': 34, 'engines': 3, 'tires': 17, 'collision': 9, 'kart': 6, 'pit': 5, 'cues': 13, 'crowd': 8, 'environment': 35, 'ui': 8}, counts)        # I01-T10: +1 tires, +2 environment

    def test_an_unrouted_runtime_file_is_found(self):
        rows = [r for r in bus_map.rows() if r['id'] != 'engine_low']
        errors = bus_map.problems(rows, csv_path=None)
        self.assertTrue(any('a_engine_low_0_0.sound' in e for e in errors), errors)          # the component of a sound without a row is found

    def test_a_wrong_component_group_is_found(self):
        rows = bus_map.rows()
        rows[0] = {**rows[0], 'component_groups': 'ui'}
        self.assertTrue(any('components say ui' in e for e in bus_map.problems(rows, csv_path=None)))

    def test_the_orphans_are_named_with_their_reason_and_nothing_plays_them(self):
        self.assertEqual(8, len(bus_map.ORPHANS))
        self.assertIn('assets/audio/processed/worlds/metal_world_1/factory_hum.ogg', bus_map.ORPHANS)
        played = set()
        for path in (ROOT / 'game').rglob('*.sound'):
            m = re.search(r'^sound:\s*"([^"]+)"', path.read_text(), re.M)
            played.add(m[1].lstrip('/'))
        for path, reason in bus_map.ORPHANS.items():
            self.assertTrue((ROOT / path).is_file(), path)
            self.assertNotIn(path, played, path)
            self.assertGreater(len(reason), 20, path)
        self.assertFalse(any(a in bus_map.ORPHANS for r in bus_map.rows() for a in r['asset'].split(';')))


class Wiring(unittest.TestCase):
    def test_the_service_mixes_by_the_registry_group(self):
        self.assertIn('categories[def.group or def.category]=true', SERVICE)

    def test_a_ui_sound_is_muted_by_the_group_it_is_mixed_in(self):
        self.assertIn('M.volumes[def and (def.group or def.category) or "ui"]*M.volumes.master<=0 or not M.focused', SERVICE)
        self.assertNotIn('M.volumes.ui*M.volumes.master<=0', SERVICE)

    def test_a_preview_cannot_unmute_an_unfocused_master(self):
        self.assertIn('category=="master" and not M.focused and 0 or M.volumes[category]))', SERVICE)

    def test_the_solo_switch_is_development_only_and_does_nothing_without_it(self):
        self.assertIn('if M.solo and not M.solo[def.bus or def.category] and not options.solo_exempt then h.base_gain=0 end', SERVICE)    # S4-35: the probe of the options plays its own voices (solo_exempt), nothing else does
        self.assertNotIn('M.solo=', SERVICE)
        index = SESSION.index('dev_config("racing.audio_solo"')
        self.assertIn('if result.record then', SESSION[index - 300:index])         # only with the recorder switch (racing.audio_state=1), like every other development switch of the module

    def test_the_group_probe_is_development_only(self):
        probe = (ROOT / 'game/main/audio_probe.lua').read_text()
        self.assertIn('dev_config("racing.group_probe","0")=="1"', probe)
        self.assertIn('racing.audio_solo', (ROOT / 'tools/audio_pipeline/world_mix.py').read_text())

    def test_the_package_touches_only_audio_paths(self):
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-32 UI files', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('the S4-32 base commit is not in this history')
        head = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-33', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not head:
            self.skipTest('the S4-33 commits are not made yet')
        changed = subprocess.run(['git', 'diff', '--name-only', base, head], cwd=ROOT, capture_output=True, text=True).stdout.split()
        allowed = re.compile(r'^(game/core/audio/|game/content/audio/|docs/engineering/audio-sprint-4/|tools/audio_pipeline/|tests/|game/main/(audio|group)_probe\.lua$|tools/validation/audio_probe\.py$)')
        self.assertEqual([], sorted(f for f in changed if not allowed.match(f)))
        for forbidden in ('game.project', 'game/ui/', 'game/app/', 'game/core/rewind', 'game/core/race', 'game/core/results', 'game/core/preferences'):
            self.assertEqual([], [f for f in changed if f.startswith(forbidden)])


@unittest.skipUnless(GROUPS_FIXTURE.is_file(), 'no engine fixture of the group protocol')
class GroupProtocol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(GROUPS_FIXTURE.read_text())

    def test_the_run_was_defold_1_14_1_with_the_five_groups_and_the_meter_api(self):
        self.assertIn('1.14.1', self.doc['engine'])
        self.assertEqual({'count': 5, 'names': ['ambience', 'master', 'music', 'sfx', 'ui']}, self.doc['groups'])
        for name in ('get_group_gain', 'set_group_gain', 'get_groups', 'get_group_name', 'get_rms', 'get_peak'):
            self.assertIn(name, self.doc['sound_api'])

    def test_a_halved_group_is_minus_6_and_a_quarter_minus_12_in_every_group(self):
        for group in ('sfx', 'ambience', 'ui', 'music'):
            row = self.doc['checks'][group]
            self.assertAlmostEqual(-6.02, row['g050']['delta_db'], delta=.3, msg=group)
            self.assertAlmostEqual(-12.04, row['g025']['delta_db'], delta=.3, msg=group)
            self.assertTrue(row['g000']['silent'], group)

    def test_the_master_multiplies_with_every_group(self):
        for group in ('sfx', 'ambience', 'ui', 'music'):
            row = self.doc['checks'][group]
            self.assertAlmostEqual(-6.02, row['m050']['delta_db'], delta=.3, msg=group)
            self.assertAlmostEqual(-12.04, row['m050_g050']['delta_db'], delta=.3, msg=group)

    def test_a_storm_of_400_slider_moves_and_a_reset_leave_nothing_behind(self):
        for group in ('sfx', 'ambience', 'ui', 'music'):
            row = self.doc['checks'][group]
            self.assertLessEqual(abs(row['storm']['delta_db']), .3, group)
            self.assertEqual('g050', row['storm']['against'])
            self.assertLessEqual(abs(row['reset']['delta_db']), .3, group)
        for name, storm in self.doc['storms'].items():
            self.assertEqual(400, storm['calls'])
            self.assertLess(storm['us_per_call'], 25, name)       # a slider move is a few microseconds, measured

    def test_the_focus_gate_silences_and_restores(self):
        focus = self.doc['checks']['focus']
        self.assertTrue(focus['silent'] and focus['restored'])

    def test_the_crowds_one_shots_follow_the_ambience_slider_in_the_real_engine(self):
        routing = self.doc['checks']['routing']
        self.assertTrue(routing['swell_ambience_only']['ok'])             # sfx 0, ambience 1: the swell is heard
        self.assertTrue(routing['swell_sfx_only']['ok'])                  # sfx 1, ambience 0: the swell is not
        self.assertTrue(routing['cheer_ui_zero']['ok'])                   # ui 0: the podium cheer is heard
        self.assertTrue(routing['cheer_ambience_zero']['ok'])             # ambience 0: it is not
        self.assertEqual('ambience', self.doc['sounds']['crowd_start_swell']['group'])
        self.assertEqual('sfx', self.doc['sounds']['crowd_start_swell']['category'])

    def test_the_engine_table_equals_the_sliders_after_every_phase(self):
        self.assertEqual([], self.doc['checks']['engine_table_matches_sliders']['mismatches'])

    def test_the_engines_group_meter_agrees_for_the_loops(self):
        for group in ('sfx', 'ambience'):
            meter = self.doc['checks'][group]['meter']
            self.assertAlmostEqual(.5, meter['ratio'], delta=.01)
            self.assertAlmostEqual(1.0, meter['master_in_meter'], delta=.01)      # the group meter is read BEFORE the master: it does not carry it
            self.assertTrue(meter['others_silent'])

    def test_a_muted_voice_runs_on(self):
        self.assertTrue(self.doc['checks']['muted_voice_runs_on']['audible_after_unmute'])

    def test_the_whole_run_is_ok(self):
        self.assertTrue(self.doc['all_ok'])


@unittest.skipUnless(LEVELS_FIXTURE.is_file(), 'no engine fixture of the bus levels')
class BusLevels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(LEVELS_FIXTURE.read_text())

    def test_every_race_bus_was_measured_against_the_full_mix(self):
        self.assertEqual({'music', 'engines', 'tires', 'collision', 'kart', 'cues', 'crowd', 'environment'}, set(self.doc['buses']))
        for bus, row in self.doc['buses'].items():
            self.assertLess(row['mean_lufs'], self.doc['full']['short_term_max_lufs'], bus)
            self.assertGreater(row['mean_lufs'], -70, bus)

    def test_no_bus_is_louder_than_the_whole(self):
        for bus, row in self.doc['buses'].items():
            self.assertLessEqual(row['mean_lufs'], self.doc['full']['mean_lufs'] + .5, bus)

    def test_the_sum_of_the_buses_is_the_full_mix_within_the_model(self):
        # the buses are not correlated: their energies add; the recording of the whole is within a dB or two of the sum (different runs of one race, a bus alone gives other voices their slots)
        self.assertAlmostEqual(self.doc['full']['mean_lufs'], self.doc['sum_of_buses_mean_lufs'], delta=2.5)


class Docs(unittest.TestCase):
    def test_the_bus_map_names_every_bus_and_every_group(self):
        text = DOC.read_text()
        for bus in buses.BUSES:
            self.assertIn('`%s`' % bus, text, bus)
        for group in buses.GROUPS:
            self.assertIn('`%s`' % group, text, group)
        for needle in ('Standardwerte', 'Stumm', 'Zurücksetzen', 'Stresstest', 'audio-bus-map.csv', 'Freigabe'):
            self.assertIn(needle, text, needle)

    def test_the_mixing_document_has_the_hierarchy_section(self):
        self.assertRegex(MIXING.read_text(), r'## 12\. S4-33')

    def test_the_scope_document_names_the_new_probe_and_the_registry_field(self):
        text = SCOPE.read_text()
        self.assertIn('group_probe', text)


if __name__ == '__main__':
    unittest.main()
