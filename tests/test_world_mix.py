"""S4-23: the sound colour of Razorline Riot, as numbers (tools/audio_pipeline/world_mix.py): the rules hold, they find what they exist for, Razorline is not Iron Chorus, and the engine does what the model says."""
import copy
import json
import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402
import world_mix as wm  # noqa: E402

SOUNDS = wm.read_json(wm.SOUNDS)
RAZOR = wm.read_json(wm.WORLDS / 'razorline_riot.json')
IRON = wm.read_json(wm.WORLDS / 'iron_chorus.json')
TRACK = wm.track_of('razorline_riot')
FIXTURE = ROOT / 'tests/fixtures/world_mix_engine_1_14_1.json'
FIXTURE_CATHEDRAL = ROOT / 'tests/fixtures/cathedral_engine_1_14_1.json'


def problems(world, track=TRACK):
    return wm.check('razorline_riot', world=world, track=track, sounds=SOUNDS, assets=ASSETS)


ASSETS = wm.levels()


def run_lane(interpreter=None):
    source = lua_suite.PRELUDE + "package.path='./?.lua;'..package.path\nrequire 'tests.audio_emitters'"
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


class EmitterVoices(unittest.TestCase):
    """tests/audio_emitters.lua: the real voice service and the real ambience module on stand-ins for the natives (the emitter voices belong to the best emitters that can sound)."""

    def test_the_voices_go_to_emitters_that_can_sound(self):
        code, output = run_lane()
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO EMITTERS PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO EMITTERS PASS', output)


class Levels(unittest.TestCase):
    def test_the_asset_numbers_are_current(self):
        wm.levels(check_hashes=True)                                   # raises when a processed file changed after `measure`

    def test_every_layer_of_the_five_worlds_has_a_measured_level(self):
        for path in sorted(wm.WORLDS.glob('*.json')):
            world = wm.read_json(path)
            ids = set(world.get('global_layers', {})) | {s for z in world['zones'].values() for s in z} | {e['sound'] for e in world.get('emitters', [])}
            self.assertFalse(ids - set(ASSETS), path.name)


class Rules(unittest.TestCase):
    def test_iron_chorus_the_reference_keeps_its_own_rules(self):
        self.assertEqual([], wm.check('iron_chorus'))

    def test_razorline_keeps_them(self):
        self.assertEqual([], wm.check('razorline_riot'))

    def test_the_model_is_the_gain_rule_of_the_voice_service(self):
        w = {'global_layers': {'mw_crowd_stage': 1.5}, 'zones': {'arena': {'mw_crowd_stage': 1.0, 'ambient_scrapyard': .2}}}
        t = wm.targets(w, 'arena')
        self.assertEqual(2.0, t['mw_crowd_stage'], 'the sum of the global and the zone layer is clamped at 2 (service.lua set_loop_gain)')
        self.assertEqual(.2, t['ambient_scrapyard'])
        db = wm.effective_db('mw_crowd_stage', 1.0, SOUNDS, ASSETS)
        self.assertAlmostEqual(ASSETS['mw_crowd_stage']['lufs'] + 20 * __import__('math').log10(SOUNDS['mw_crowd_stage']['gain']), db, places=6)

    def test_r1_finds_a_louder_bed_than_iron_chorus_has(self):
        w = copy.deepcopy(RAZOR)
        w['zones']['arena']['mw_crowd_stage'] = 1.0
        w['global_layers']['mw_crowd_stage'] = .42                    # the old profile: global plus zone = 1.42
        self.assertTrue(any(p.startswith('R1 zone arena') for p in problems(w)))

    def test_r2_finds_an_invented_object_an_unregistered_sound_and_a_loop_as_accent(self):
        w = copy.deepcopy(RAZOR)
        w['emitters'].append({'prefix': 'nothing_stands_here', 'sound': 'mw_fire_crackle', 'radius': 20, 'gain': .5})
        w['zones']['arena']['mw_does_not_exist'] = .3
        w['accents']['ring'] = ['mw_crowd_stage']
        found = ' | '.join(problems(w))
        self.assertIn('matches no landmark', found)
        self.assertIn('mw_does_not_exist', found)
        self.assertIn('accent mw_crowd_stage', found)

    def test_r3_finds_an_accent_that_is_the_cue_of_a_hazard_of_its_zone(self):
        w = copy.deepcopy(RAZOR)
        w['accents']['alley'] = ['mw_spark_zap']                      # the old profile: the telegraph of the riot pyro is the same sound
        self.assertTrue(any(p.startswith('R3 accent mw_spark_zap in zone alley') for p in problems(w)))
        w = copy.deepcopy(RAZOR)
        w['accents']['core'] = ['mw_press_thud']                      # the strike of the presses
        self.assertTrue(any('mw_press_thud in zone core' in p for p in problems(w)))
        w = copy.deepcopy(RAZOR)
        w['accents']['alley'] = ['mw_metal_clank']                    # not a cue of the alley: fine
        self.assertEqual([], problems(w))
        w['cue_overrides']['flame']['strike'] = ['spark_zap', 1.0]    # an override names the cue, so an accent of that sound is a false cue again
        w['accents']['alley'] = ['mw_spark_zap']
        self.assertTrue(any('mw_spark_zap in zone alley' in p for p in problems(w)))
        w = copy.deepcopy(RAZOR)
        w['accents']['ring'] = ['mw_spark_zap']                       # no hazard in the ring: fine
        self.assertEqual([], problems(w))

    def test_r4_finds_more_loops_than_the_category_can_hold(self):
        w = copy.deepcopy(RAZOR)
        for sid in ('mw_industrial_hum', 'mw_cavern_drone', 'mw_factory_hum'):
            w['zones']['bridge'][sid] = .3
            w['zones']['core'][sid] = .3
        self.assertTrue(any(p.startswith('R4') for p in problems(w)))

    def test_r6_finds_an_accent_that_is_nearly_as_loud_as_the_engine(self):
        cathedral = wm.read_json(wm.WORLDS / 'cathedral_of_ash.json')
        track = wm.track_of('cathedral_of_ash')
        self.assertEqual([], wm.check('cathedral_of_ash'))
        w = copy.deepcopy(cathedral)
        del w['accent_levels']                                        # the bell at the default .65: -27.4 LUFS against the engine loop at -29.1
        found = wm.check('cathedral_of_ash', world=w, track=track, sounds=SOUNDS, assets=ASSETS)
        self.assertTrue(any(p.startswith('R6 accent mw_bell_toll') for p in found), found)
        w = copy.deepcopy(cathedral)
        w['accent_levels']['mw_bell_toll'] = .2
        self.assertEqual([], wm.check('cathedral_of_ash', world=w, track=track, sounds=SOUNDS, assets=ASSETS))

    def test_the_planned_cathedral_profile_keeps_the_rules_with_the_two_hall_sounds_assumed(self):
        """The profile of the hall accents (docs/engineering/audio-sprint-4/world-mix/cathedral_of_ash.planned.json) is what the game would get after the owner's listening. The two sounds do not exist in the game: they
        are assumed here with the loudness the candidates have (hall_render.py manifest, recorded_sources manifest) and the gain of the metal clank."""
        planned = json.loads((ROOT / 'docs/engineering/audio-sprint-4/world-mix/cathedral_of_ash.planned.json').read_text())
        import recorded_sources as rs
        hall = {c['id']: c for c in json.loads((ROOT / 'docs/engineering/audio-sprint-4/cathedral-hall/manifest.json').read_text())['candidates']}
        self.assertTrue(any(c['id'] == 'cathedral-accent-r1' for c in json.loads(rs.MANIFEST.read_text())['cuts']))
        sounds, assets = dict(SOUNDS), dict(ASSETS)
        # the project's effects are exported at -12 dBFS peak and come out at -28 to -29 LUFS (the flame bursts of the dry run: -27.9 to -29.0); the hall clank is rendered at the same peak
        for sid, lufs in (('mw_hall_clank', hall['hall-clank-r2']['integrated_lufs']), ('mw_hall_stone', -28.5)):
            sounds[sid] = dict(SOUNDS['mw_metal_clank'])
            assets[sid] = dict(ASSETS['mw_metal_clank'], lufs=lufs, file='assets/audio/processed/worlds/metal_world_1/%s.wav' % sid)
        found = wm.check('cathedral_of_ash', world=planned, track=wm.track_of('cathedral_of_ash'), sounds=sounds, assets=assets)
        self.assertEqual([], found)
        game = wm.read_json(wm.WORLDS / 'cathedral_of_ash.json')
        self.assertEqual({k: v for k, v in game.items() if k != 'accents'}, {k: v for k, v in planned.items() if k not in ('accents', '_note')}, 'the plan differs from the game profile in the accents only')
        self.assertNotIn('north_transept', planned['accents'], 'no accent where a block falls')
        self.assertNotIn('mw_bell_toll', planned['accents']['bell_tower'], 'no accent where the bell swings')

    def test_r3_and_r4_find_what_the_cathedral_had(self):
        before = json.loads(FIXTURE_CATHEDRAL.read_text())['before_profile']
        track = wm.track_of('cathedral_of_ash')
        found = wm.check('cathedral_of_ash', world=before, track=track, sounds=SOUNDS, assets=ASSETS)
        self.assertTrue(any(p.startswith('R3 accent mw_structure_creak in zone north_transept') for p in found), found)     # the telegraph of the falling block
        self.assertTrue(any(p.startswith('R3 accent mw_bell_toll in zone bell_tower') for p in found), found)               # the bell of the pendulum
        self.assertTrue(any(p.startswith('R4') for p in found), found)                                                       # eight ambience voices at once
        self.assertTrue(any(p.startswith('R6 accent mw_bell_toll') for p in found), found)

    def test_r5_finds_a_zone_whose_colour_is_not_there(self):
        w = copy.deepcopy(RAZOR)
        w['global_layers'] = {'mw_crowd_stage': .42}                  # no scrapyard bed, as loud as the old crowd
        w['emitters'] = [e for e in w['emitters'] if e['prefix'] == 'press_frame']
        self.assertTrue(any(p.startswith('R5 zone arena') for p in problems(w)))


class Razorline(unittest.TestCase):
    def test_razorline_is_not_iron_chorus(self):
        sounds = lambda w: set(w.get('global_layers', {})) | {s for z in w['zones'].values() for s in z} | {e['sound'] for e in w.get('emitters', [])}
        own = {s for s in sounds(RAZOR) if '/worlds/iron_chorus/' not in ASSETS[s]['file']}
        self.assertGreaterEqual(len(own), 5, sorted(own))
        self.assertTrue({'mw_fire_crackle', 'mw_chain_rattle', 'mw_wind_high', 'ambient_scrapyard', 'mw_machinery_hard'} <= own)
        for zone in RAZOR['zones']:                                  # every zone has something that is Razorline's own and within hearing of the zone's loudest layer
            _, layers = wm.bed(RAZOR, zone, SOUNDS, ASSETS)
            own_db = [db for db, sid, _ in layers if not wm.iron_file(sid, ASSETS)] + [wm.effective_db(s, g, SOUNDS, ASSETS) for s, g in wm.emitter_zones(RAZOR, TRACK).get(zone, []) if not wm.iron_file(s, ASSETS)]
            self.assertTrue(own_db and layers[0][0] - max(own_db) <= wm.OWN_WITHIN_DB, zone)

    def test_the_emitters_stand_on_the_objects_the_dress_file_made(self):
        landmarks = {l['id']: l for l in TRACK['landmarks']}
        for e in RAZOR['emitters']:
            ids = [i for i in landmarks if i.startswith(e['prefix'])]
            self.assertTrue(ids, e['prefix'])
            if e['sound'] == 'mw_fire_crackle':                       # a flame stands on every one of them (razorline_dress.py pylon(): "every flame on the circuit stands on a visible emitter")
                self.assertTrue(all(landmarks[i]['asset'].endswith('riot-flame-pylon.glb') for i in ids), e['prefix'])
            if e['sound'] == 'mw_chain_rattle':
                self.assertTrue(all('chain' in landmarks[i]['asset'] for i in ids), e['prefix'])

    def test_the_alley_accent_was_the_telegraph_of_the_riot_pyro(self):
        cues = wm.hazard_cues(TRACK)
        self.assertIn('spark_zap', cues['alley'])
        self.assertNotIn('alley', RAZOR['accents'])
        for zone, sounds in cues.items():                             # no accent of any zone repeats a hazard cue of that zone
            for sid in RAZOR['accents'].get(zone, []):
                self.assertNotIn(sid[3:], sounds, (zone, sid))

    def test_no_zone_bed_is_louder_than_the_arena_of_iron_chorus(self):
        cap = max(wm.bed(IRON, z, SOUNDS, ASSETS)[0] for z in IRON['zones'])
        for z in RAZOR['zones']:
            self.assertLessEqual(wm.bed(RAZOR, z, SOUNDS, ASSETS)[0], cap + .05, z)

    def test_the_pyro_strike_is_named_by_the_profile_and_waits_for_a_registered_sound(self):
        self.assertEqual(['flame_burst', 1.05], RAZOR['cue_overrides']['flame']['strike'])
        self.assertNotIn('cue_overrides', wm.read_json(wm.WORLDS / 'frostfire_run.json'), 'a world that does not ask is not touched')
        self.assertNotIn('mw_flame_burst', SOUNDS, 'nothing is registered before the owner has heard a cut: the strike is still the steam hiss')
        self.assertIn('flame_burst', wm.hazard_cues(TRACK, RAZOR)['alley'])

    def test_the_generated_lua_follows_the_json(self):
        lua = (wm.WORLDS / 'razorline_riot.lua').read_text()
        self.assertIn('Generated from razorline_riot.json', lua)
        for e in RAZOR['emitters']:
            self.assertIn('["prefix"]="%s"' % e['prefix'], lua)
        self.assertNotIn('["alley"]={"mw_spark_zap"}', lua)


class Analysis(unittest.TestCase):
    def test_the_octave_band_level_is_the_rms_of_the_band(self):
        import numpy as np
        rate = 48000
        t = np.arange(rate * 3) / rate
        x = .5 * np.sin(2 * np.pi * 1000 * t)                         # a sine of amplitude .5 has the mean square .125: -9.0 dBFS
        stats = wm.window_stats(np.stack([x, x], axis=1), rate, 0.5, 2.0)
        self.assertAlmostEqual(-9.0, stats['bands_db'][wm.BANDS_HZ.index(1000)], delta=.2)
        self.assertLess(max(v for i, v in enumerate(stats['bands_db']) if wm.BANDS_HZ[i] != 1000), -60)
        self.assertAlmostEqual(0.0, stats['mono_fold_db'], delta=.01)                 # identical channels: no loss in the mono fold-down
        self.assertAlmostEqual(1.0, stats['correlation'], delta=.001)

    def test_a_mono_fold_that_cancels_is_seen(self):
        import numpy as np
        rate = 48000
        t = np.arange(rate * 3) / rate
        x = .5 * np.sin(2 * np.pi * 440 * t)
        stats = wm.window_stats(np.stack([x, -x], axis=1), rate, 0.5, 2.0)             # out of phase: the mono sum is silent
        self.assertLess(stats['mono_fold_db'], -60)
        self.assertAlmostEqual(-1.0, stats['correlation'], delta=.001)
        wide = np.stack([x, .5 * np.sin(2 * np.pi * 440 * t + 1.3)], axis=1)
        self.assertGreater(wm.window_stats(wide, rate, 0.5, 2.0)['mono_fold_db'], -3.0)
        left_only = wm.window_stats(np.stack([x, 0 * x], axis=1), rate, 0.5, 2.0)
        self.assertGreater(left_only['balance_db'], 60)


class Recorder(unittest.TestCase):
    def test_the_bed_line_is_parsed(self):
        log = ('DEBUG:SCRIPT: AUDIO_BED 1795622719.199,1.000,arena,ambient_scrapyard:0.600:0.599:1;mw_crowd_stage:0.900:0.880:1,mw_fire_crackle:0.310:1\n'
               'DEBUG:SCRIPT: AUDIO_BED 1795622721.205,3.000,bridge,mw_wind_high:0.600:0.100:0,-\n')
        rows = wm.parse_beds(log)
        self.assertEqual(['arena', 'bridge'], [r['zone'] for r in rows])
        self.assertEqual((.9, .88, True), rows[0]['layers']['mw_crowd_stage'])
        self.assertEqual([('mw_fire_crackle', .31, True)], rows[0]['emitters'])
        self.assertEqual((.6, .1, False), rows[1]['layers']['mw_wind_high'])
        self.assertEqual([], rows[1]['emitters'])

    def test_the_session_carries_the_recorder_line(self):
        session = (ROOT / 'game/core/audio/session.lua').read_text()
        ambience = (ROOT / 'game/core/audio/ambience.lua').read_text()
        self.assertIn('print(ambience.bed_line(state.ambience,session))', session)
        self.assertIn('"AUDIO_BED %.3f,%.3f,%s,%s,%s"', ambience)
        self.assertIn('if state.record then', session)                # the line exists only under the dev switch racing.audio_state=1

    def test_the_field_report_calls_a_contact_that_cannot_have_happened_by_name(self):
        log = '\n'.join([
            'DEBUG:SCRIPT: AUDIO_CONTACT 10.000,wall_contact,1,barrier,c1,6.000,2.000,-,20.00,40,0.1,0.9',
            'DEBUG:SCRIPT: AUDIO_CONTACT 11.000,wall_contact,2,barrier,c2,12.000,2.000,-,5.00,41,0.1,0.9',      # an impact of 12 m/s at a speed of 5 m/s
            'DEBUG:SCRIPT: AUDIO_CONTACT 12.000,significant_collision,3,kart,c3,4.000,1.000,3,15.00,42,0.1,0.9',  # a kart that hit itself
            'DEBUG:SCRIPT: AUDIO_CONTACT 13.000,significant_collision,4,kart,c4,6.900,0.000,7,3.49,44,0.1,0.9',   # a kart at 3.5 m/s hit by a faster one: possible
            'DEBUG:SCRIPT: AUDIO_CONTACT 14.000,wall_contact,5,barrier,hash: [/circuit/rampbody1],0.161,0.823,-,0.84,20,-0.7,-0.6',   # the id of a prop body has a space in it
        ])
        report = wm.field_report(log, TRACK)
        self.assertEqual(5, report['events'])
        self.assertEqual(2, report['impossible'])


@unittest.skipUnless(FIXTURE.exists(), 'the engine fixture is recorded by tools/audio_pipeline/world_mix.py capture + analyze + fixture')
class Engine(unittest.TestCase):
    def setUp(self):
        doc = json.loads(FIXTURE.read_text())
        self.runs, self.before = doc['runs'], doc['before_profile']

    def zones_of(self, name):
        return self.runs[name]['zones']

    def test_the_fixture_was_recorded_from_the_profiles_in_the_repository(self):
        """The after-runs are the profile of this file, the before-runs the one of HEAD ea99115: a fixture recorded from another profile would prove nothing."""
        self.assertEqual(.42, self.before['global_layers']['mw_crowd_stage'])
        self.assertEqual(['mw_spark_zap'], self.before['accents']['alley'])
        self.assertEqual(.8, RAZOR['zones']['arena']['mw_crowd_stage'], 'the arena crowd the after-runs were recorded with')
        self.assertEqual(set(RAZOR['zones']) - {'detour'}, set(self.zones_of('after_bed')) - {'detour'})
        self.assertEqual(set(IRON['zones']), set(self.zones_of('iron_bed')))

    def test_the_engine_uses_the_gains_the_model_names_and_every_layer_runs(self):
        for name in ('before_bed', 'after_bed', 'iron_bed', 'iron_bed_after', 'before_lap', 'after_lap'):
            for zone, z in self.zones_of(name).items():
                self.assertLessEqual(z['gain_error'], .06 if zone == 'pit' else .03, (name, zone))
                self.assertEqual([], z['layers_not_running'], (name, zone))

    def test_the_model_is_what_the_engine_plays_the_bed_alone_in_the_recorded_mix(self):
        """racing.audio_bed_only=1 leaves only the ambience: the recording of a zone is its bed. The model (static arithmetic of the profile) agrees with it to 2 dB in every zone the lap stays in for
        more than three seconds (the start zone 'pit' lasts two seconds while the first loops start: 1.7 to 3.0 dB)."""
        for name, world in (('before_bed', self.before), ('after_bed', RAZOR), ('iron_bed', IRON), ('iron_bed_after', IRON)):
            for zone, z in self.zones_of(name).items():
                if zone == 'pit' or z['seconds'] < 3:
                    continue
                model = wm.bed(world, zone, SOUNDS, ASSETS)[0]
                self.assertLessEqual(abs(z['lufs_median'] - model), 2.0, (name, zone, z['lufs_median'], round(model, 1)))

    def test_razorline_got_quieter_where_it_was_louder_than_iron_chorus_and_the_bed_alone_peaks_lower(self):
        before, after = self.zones_of('before_bed'), self.zones_of('after_bed')
        cap = max(z['lufs_median'] for z in self.zones_of('iron_bed').values())
        for zone in ('arena', 'finale'):
            self.assertGreater(before[zone]['lufs_median'], cap + .5, 'before: louder than the loudest bed of Iron Chorus, in the engine too')
            self.assertLessEqual(after[zone]['lufs_median'], cap + .05, 'after: not louder')
            self.assertLessEqual(after[zone]['lufs_median'], before[zone]['lufs_median'] - 2.0)
        self.assertLess(self.runs['after_bed']['sample_peak_dbfs'], self.runs['before_bed']['sample_peak_dbfs'])

    def test_the_new_emitters_sound_where_their_objects_stand(self):
        after = self.zones_of('after_bed')
        self.assertIn('mw_chain_rattle', after['core']['emitters'])
        for zone in ('arena', 'alley', 'bridge', 'ring', 'finale'):
            self.assertIn('mw_fire_crackle', after[zone]['emitters'], zone)
        self.assertNotIn('mw_fire_crackle', self.zones_of('before_bed')['arena']['emitters'])
        self.assertIn('mw_wind_high', json.dumps(RAZOR['zones']['bridge']))

    def test_no_run_clips_and_none_has_a_script_error(self):
        for name, run in self.runs.items():
            self.assertEqual(0, run['samples_at_full_scale'], name)
            self.assertEqual(0, run['script_errors'], name)
            self.assertLess(run['sample_peak_dbfs'], -5.0, name)
        for name in ('after_lap', 'after_field', 'iron_lap_after'):
            self.assertEqual(0, self.runs[name]['category_full_lines'], name)

    def test_the_emitter_voices_are_no_longer_asked_for_in_vain(self):
        self.assertEqual('same_sound:mw_machinery_hard=69', self.runs['before_lap']['denied']['top'])
        self.assertIn('same_sound:mw_machinery_hard=67', self.runs['before_field']['denied']['top'])
        self.assertEqual('0/0/0/0/0', self.runs['after_lap']['denied']['by_reason'])
        self.assertEqual('same_sound:jump=1', self.runs['after_field']['denied']['top'], 'the one refusal left is the gameplay sound jump, not an emitter')
        self.assertEqual('same_sound:crowd_stage=33', self.runs['iron_lap']['denied']['top'])
        self.assertEqual('0/0/0/0/0', self.runs['iron_lap_after']['denied']['by_reason'], 'the same change takes the refusals away in Iron Chorus')

    def test_iron_chorus_does_not_change(self):
        before, after = self.zones_of('iron_bed'), self.zones_of('iron_bed_after')
        for zone in before:
            self.assertLessEqual(abs(before[zone]['lufs_median'] - after[zone]['lufs_median']), .6, zone)

    def test_the_dense_field_makes_no_impossible_contact_and_the_sounds_are_few(self):
        for name in ('before_field', 'after_field'):
            run = self.runs[name]
            field = run['field']
            self.assertEqual(0, field['impossible'], name)
            self.assertGreater(field['events'], 900, 'twelve karts from the standing start make a thousand contact events in 130 s')
            player, rivals = field['recorder_last']['AUDIO_HITS'], field['recorder_last']['AUDIO_HITS_RIVALS']
            self.assertEqual('0', player['events'], 'the AI-driven player touched nothing in 130 s: no contact sound of its own')
            self.assertLessEqual(int(rivals['hits']), 3, 'of the %s contact events of the rivals the audio makes at most a handful of sounds: %s' % (rivals['events'], rivals))
            self.assertLessEqual(int(rivals['heard']) + int(rivals['budget_held']), 6, rivals)
            self.assertLessEqual(run['ambience_voices_peak'], wm.AMBIENCE_VOICES, name)
            self.assertEqual(1, sum(1 for z in field['by_zone'] if z == 'arena'))
            self.assertGreater(field['by_zone']['arena']['events'], .9 * field['events'], 'the start grid makes nearly all of them')
        self.assertLess(abs(self.runs['before_field']['field']['events'] - self.runs['after_field']['field']['events']), 50, 'the profile change does not touch the contacts')


@unittest.skipUnless(FIXTURE_CATHEDRAL.exists(), 'recorded by tools/audio_pipeline/world_mix.py capture + analyze + fixture on cathedral_of_ash (S4-24)')
class CathedralEngine(unittest.TestCase):
    """S4-24 in the real engine (tests/fixtures/cathedral_engine_1_14_1.json): the engine has no reverb, the bed is where the profile says, the engine's bands are not covered, the mix is mono compatible."""

    def setUp(self):
        doc = json.loads(FIXTURE_CATHEDRAL.read_text())
        self.runs, self.before = doc['runs'], doc['before_profile']
        self.cathedral = wm.read_json(wm.WORLDS / 'cathedral_of_ash.json')

    def test_the_engine_has_no_reverb_or_filter_function(self):
        api = self.runs['after_bed']['sound_api']
        self.assertEqual(['get_group_gain', 'get_group_name', 'get_groups', 'get_peak', 'get_rms', 'is_music_playing', 'is_phone_call_active', 'pause', 'play', 'set_gain', 'set_group_gain', 'set_pan', 'stop'], api)
        for word in ('reverb', 'filter', 'effect', 'dsp', 'eq', 'echo', 'delay', 'lowpass', 'convol'):
            self.assertFalse([n for n in api if word in n.lower()], word)

    def test_the_fixture_was_recorded_from_the_profiles_in_the_repository(self):
        self.assertIn('mw_machinery', self.before['global_layers'])
        self.assertIn('north_transept', self.before['accents'])
        self.assertNotIn('mw_machinery', self.cathedral['global_layers'])
        self.assertEqual(.6, self.cathedral['global_layers']['ambient_cathedral'])
        self.assertEqual({'swing': {'swing': ['bell_toll', .35]}}, self.cathedral['cue_overrides'])
        self.assertEqual({'mw_bell_toll': .3}, self.cathedral['accent_levels'])

    def test_the_bed_of_the_loud_zones_came_down_and_none_is_louder_than_iron_chorus(self):
        before, after = self.runs['before_bed']['zones'], self.runs['after_bed']['zones']
        cap = -35.5                                                    # the loudest bed of Iron Chorus in the engine (tests/fixtures/world_mix_engine_1_14_1.json)
        for zone in ('grand_apse', 'ruined_gallery', 'bell_tower'):
            self.assertGreater(before[zone]['lufs_median'], after[zone]['lufs_median'] + 3.0, zone)
        for zone, z in after.items():
            if zone != 'pit':
                self.assertLessEqual(z['lufs_median'], cap - .5, zone)

    def test_the_bed_stays_under_the_engines_bands(self):
        """The bed alone against the whole mix of the same lap, octave bands 125 to 1000 Hz (the engine's): at least 9 dB under it, so the bed adds at most 0.5 dB to the mix there. The start zone `pit` lasts two seconds
        while the loops start and is not measured."""
        def worst(bed, lap):
            rows = []
            for zone, e in bed['zones'].items():
                l = lap['zones'].get(zone)
                if zone != 'pit' and l and 'bands_db' in e and 'bands_db' in l:
                    rows.append((max(e['bands_db'][i] - l['bands_db'][i] for i in range(2, 6)), zone))
            return max(rows)
        before = worst(self.runs['before_bed'], self.runs['before_lap'])
        after = worst(self.runs['after_bed'], self.runs['after_lap'])
        self.assertGreater(before[0], -6.0, 'before: the bed was within 6 dB of the mix in the engine bands (%s)' % (before,))
        self.assertLessEqual(after[0], -9.0, 'after: %s' % (after,))

    def test_the_random_bell_no_longer_covers_the_engine(self):
        before = self.runs['before_lap']['accents']['sounds']['mw_bell_toll']
        after = self.runs['after_lap']['accents']['sounds']['mw_bell_toll']
        self.assertGreater(before['median_rise_db'][3], 4.0, 'before: +4.6 dB at 250 Hz')
        for i in range(2, 7):                                                # 125 Hz to 2 kHz
            self.assertLessEqual(after['median_rise_db'][i], 3.0, 'band %s' % wm.BANDS_HZ[i])
        for sound, a in self.runs['after_lap']['accents']['sounds'].items():
            self.assertLessEqual(max(a['median_rise_db'][2:7]), 3.0, sound)

    def test_the_mix_is_mono_compatible_and_the_bed_is_centred(self):
        for zone, e in self.runs['after_lap']['zones'].items():
            self.assertGreater(e['mono_fold_db'], -1.0, zone)               # folding to mono loses less than 1 dB
            self.assertGreater(e['correlation'], .5, zone)
        for zone, e in self.runs['after_bed']['zones'].items():
            self.assertGreater(e['mono_fold_db'], -.2, zone)
            self.assertGreater(e['correlation'], .98, zone)
            self.assertLess(abs(e['balance_db']), 2.0, zone)

    def test_fewer_starts_are_refused_and_nothing_clips(self):
        def counts(run):
            same, full = (int(v) for v in run['denied']['by_reason'].split('/')[2:4])
            return same, full
        self.assertEqual((64, 79), counts(self.runs['baseline_bed']), 'the profile of HEAD on the build without the arbitration fix')
        self.assertLess(counts(self.runs['before_bed'])[0], 20, 'the arbitration fix: the crowd of the nave is no longer starved by an emitter')
        self.assertLess(counts(self.runs['after_bed'])[1], counts(self.runs['before_bed'])[1] / 2, 'the profile: fewer loops than the category can hold')
        for name, run in self.runs.items():
            self.assertEqual(0, run['samples_at_full_scale'], name)
            self.assertEqual(0, run['script_errors'], name)
        for name in ('before_field', 'after_field'):
            self.assertEqual(0, self.runs[name]['field']['impossible'], name)


PYRO_FIXTURE = ROOT / 'tests/fixtures/pyro_strike_dry_run_engine_1_14_1.json'


@unittest.skipUnless(PYRO_FIXTURE.exists(), 'recorded by the dry run of the pyro strike registration (08-metal-world-soundscapes.md section 12)')
class PyroStrikeDryRun(unittest.TestCase):
    """What the real engine did when the three pyro cuts were registered by hand (a dry run in the working tree, rolled back; the owner has not heard them): the strike of both riot pyros is the new sound,
    the telegraph the old one, nothing refused, no script error, and the gate's technical QA passed. The game itself still has no such sound (tests/test_recorded_sources.py)."""

    def setUp(self):
        self.doc = json.loads(PYRO_FIXTURE.read_text())

    def test_the_strike_is_the_flame_burst_and_the_telegraph_is_the_zap(self):
        for name, run in self.doc['runs'].items():
            strikes = [c for c in run['cues'] if c['stage'] == 'strike']
            telegraphs = [c for c in run['cues'] if c['stage'] == 'telegraph']
            self.assertEqual({'mw_flame_burst'}, {c['sound'] for c in strikes}, name)
            self.assertEqual({'mw_spark_zap'}, {c['sound'] for c in telegraphs}, name)
            self.assertEqual({'alley_jet_1', 'alley_jet_2'}, {c['hazard'] for c in strikes}, name)
            self.assertEqual(9, len(strikes), 'two laps pass both jets, 9 strikes are in the 120 m the cue is heard from')
            self.assertLessEqual(max(c['gain'] for c in strikes), 1.05, name)
            self.assertEqual('0/0/0/0/0', run['denied']['by_reason'], name)
            self.assertEqual(0, run['script_errors'], name)

    def test_the_gate_checked_the_three_files(self):
        self.assertEqual(['mw_flame_burst_r1', 'mw_flame_burst_r2', 'mw_flame_burst_r3'], [r['asset_id'] for r in self.doc['gate_qa']])
        for row in self.doc['gate_qa']:
            self.assertEqual('PASS', row['qa_result'], row)
            self.assertLessEqual(float(row['qa_true_peak_dbtp']), -11.0, row)
            self.assertLessEqual(float(row['duration_s']), 1.3)

    def test_the_game_is_still_without_the_sound(self):
        self.assertNotIn('mw_flame_burst', (ROOT / 'game/content/audio/sounds.json').read_text())
        self.assertNotIn('mw_flame_burst', (ROOT / 'game/content/audio/banks.lua').read_text())


if __name__ == '__main__':
    unittest.main()
