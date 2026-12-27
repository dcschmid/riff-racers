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
FORGE = wm.read_json(wm.WORLDS / 'machine_reign.json')
FORGE_TRACK = wm.track_of('machine_reign')
TRACK = wm.track_of('razorline_riot')
FIXTURE = ROOT / 'tests/fixtures/world_mix_engine_1_14_1.json'
FIXTURE_CATHEDRAL = ROOT / 'tests/fixtures/cathedral_engine_1_14_1.json'
FIXTURE_ARENA = ROOT / 'tests/fixtures/arena_engine_1_14_1.json'
FIXTURE_FORGE = ROOT / 'tests/fixtures/forge_engine_1_14_1.json'
FIXTURE_WORLDS = ROOT / 'tests/fixtures/worlds_followup_engine_1_14_1.json'
FIXTURE_FROST = ROOT / 'tests/fixtures/frost_engine_1_14_1.json'
FIXTURE_WEATHER = ROOT / 'tests/fixtures/weather_engine_1_14_1.json'
# The profile of Frostfire Run until S4-26 (HEAD eda4a6f): a wind that ran at one level in every zone, a global high wind, a crowd of the start stand reaching the end of the descent, accents that were the hints of hazards.
FROST_OLD = json.loads('{"fade_seconds":1.4,"bank":"metal_world_1","global_layers":{"mw_wind_high":0.3,"ambient_frostfire":0.4},"zones":{"pit":{"mw_crowd_stage":0.4,"mw_wind_high":0.3},"start":{"mw_crowd_stage":0.45,"mw_wind_high":0.35},"fang":{"mw_wind_high":0.75,"mw_wind_gust":0.4},"split":{"mw_wind_gust":0.5,"mw_wind_high":0.45,"mw_crowd_distant":0.25},"maw":{"mw_cavern_drone":0.7,"mw_tunnel_rumble":0.35,"mw_fire_crackle":0.3,"mw_wind_gust":0.2},"rift":{"mw_fire_crackle":0.65,"mw_furnace_steam":0.3,"mw_cavern_drone":0.3,"mw_crowd_distant":0.2},"collapse":{"mw_furnace_steam":0.55,"mw_fire_crackle":0.35,"mw_wind_high":0.3},"valhalla":{"mw_wind_high":0.5,"mw_wind_gust":0.45,"mw_crowd_distant":0.55,"mw_fire_crackle":0.2}},"emitters":[{"prefix":"dragon_maw","sound":"mw_cavern_drone","radius":95,"gain":0.6},{"prefix":"rift_lava","sound":"mw_fire_crackle","radius":60,"gain":0.5},{"prefix":"collapse_lava","sound":"mw_fire_crackle","radius":55,"gain":0.45},{"prefix":"collapse_vent","sound":"mw_furnace_steam","radius":45,"gain":0.5},{"prefix":"maw_vent","sound":"mw_furnace_steam","radius":40,"gain":0.45},{"prefix":"icefall_grand","sound":"mw_wind_gust","radius":100,"gain":0.4},{"prefix":"valhalla_hall","sound":"mw_crowd_distant","radius":100,"gain":0.55},{"prefix":"start_stand","sound":"mw_crowd_stage","radius":55,"gain":0.5},{"prefix":"gate_brazier","sound":"mw_fire_crackle","radius":30,"gain":0.55},{"prefix":"maw_brazier","sound":"mw_fire_crackle","radius":28,"gain":0.55},{"prefix":"summit_brazier","sound":"mw_fire_crackle","radius":28,"gain":0.5},{"prefix":"descent_crowd","sound":"mw_crowd_distant","radius":55,"gain":0.5},{"prefix":"leap_crowd","sound":"mw_crowd_distant","radius":55,"gain":0.5}],"accents":{"fang":["mw_structure_creak","mw_spark_zap"],"split":["mw_structure_creak"],"maw":["mw_steam_vent"],"rift":["mw_steam_vent","mw_spark_zap"],"collapse":["mw_structure_creak","mw_steam_vent","mw_spark_zap"],"valhalla":["mw_spark_zap"]},"metal_routes":["hellfire_leap"],"cue_free":["spark_zap","structure_creak","press_thud"]}')
for _rule in FROST_OLD['emitters']:      # Sprint 6 F05-T04: two stands gave way to the Thermal Hall and the lookout; the old PROFILE is judged on the track of today
    _rule['prefix'] = {'start_stand': 'thermal_hall', 'leap_crowd': 'leap_lookout'}.get(_rule['prefix'], _rule['prefix'])


def problems(world, track=TRACK):
    return wm.check('razorline_riot', world=world, track=track, sounds=SOUNDS, assets=ASSETS)


ASSETS = wm.levels()
# The registry entry of mw_factory_hum as it was until the follow-up of S4-25 (removed: no profile names it). The tests that rebuild the profile of HEAD b5b25e8 (Thunderforge's cliff) need its numbers.
SOUNDS.setdefault('mw_factory_hum', {"asset": "/assets/audio/processed/worlds/metal_world_1/factory_hum.ogg", "category": "ambience", "bank": "metal_world_1", "gain": 0.34, "pitch_min": 0.98, "pitch_max": 1.02,
                                     "gain_min": 0.96, "gain_max": 1, "cooldown": 0.08, "max_voices": 1, "loop": True, "priority": 10, "positional": True})


def run_lane(interpreter=None, suite='tests.audio_emitters'):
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
        """The reference is the loudest bed Iron Chorus HAD when S4-23 measured it (wm.CAP_REFERENCE_LUFS, -35.5 LUFS): Iron's own arena is 1.7 dB lower since S4-22 (the swell has room above it)."""
        cap = wm.CAP_REFERENCE_LUFS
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
class IronArena(unittest.TestCase):
    """S4-22: Iron Chorus has ONE crowd loop in every zone and a crowd that answers the arena's swell (game/content/audio/worlds/iron_chorus.json `crowd_reaction`, game/core/audio/ambience.lua)."""

    def test_the_arena_suite_runs_on_both_interpreters(self):
        code, output = run_lane(suite='tests.audio_arena')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO ARENA PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_arena_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff', suite='tests.audio_arena')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO ARENA PASS', output)

    def test_every_zone_has_at_most_one_crowd_loop(self):
        track = wm.track_of('iron_chorus')
        for zone in IRON['zones']:
            self.assertLessEqual(len(wm.crowd_loops(IRON, track, zone, SOUNDS)), 1, zone)

    def test_r8_finds_the_second_crowd_the_profile_had(self):
        """The profile of HEAD 0ca6675 had `crowd_distant` as a GLOBAL layer under the zones' `crowd_stage`: two crowd recordings at once in six of the eight zones."""
        old = copy.deepcopy(IRON)
        old['global_layers']['crowd_distant'] = .55
        found = [p for p in wm.check('iron_chorus', world=old) if p.startswith('R8')]
        self.assertTrue(any('zone arena' in p for p in found), found)
        self.assertGreaterEqual(len(found), 6)

    def test_r9_finds_a_swell_that_would_cover_the_engine(self):
        loud = copy.deepcopy(IRON)
        loud['crowd_reaction'] = {'sound': 'crowd_stage', 'gain': 1.5, 'max': 2.0}
        self.assertTrue(any(p.startswith('R9') for p in wm.check('iron_chorus', world=loud)))
        self.assertEqual([], [p for p in wm.check('iron_chorus') if p.startswith('R9')])

    def test_the_ceiling_of_the_reaction_is_the_one_r9_keeps(self):
        peak = wm.reaction_peak('iron_chorus', IRON)
        self.assertEqual(1.1, peak, 'the biggest event of the arena is the flag')
        reaction = IRON['crowd_reaction']
        for zone, layers in IRON['zones'].items():
            if reaction['sound'] in layers:
                lifted = min(reaction['max'], layers[reaction['sound']] * (1 + reaction['gain'] * peak))
                self.assertLessEqual(lifted, reaction['max'] + 1e-9, zone)

    def test_the_content_check_knows_the_reaction(self):
        """tools/audio_pipeline/content.py check_profile: a profile with a reaction that the game would trip over is refused before it ships."""
        import tempfile
        sys.path.insert(0, str(ROOT / 'tools'))
        from audio_pipeline import content
        sounds = SOUNDS

        def errors_of(mutate):
            world = copy.deepcopy(IRON)
            mutate(world)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'iron_chorus.json'
                path.write_text(json.dumps(world))
                return content.check_profile(ROOT, path, sounds)
        self.assertEqual([], errors_of(lambda w: None))
        self.assertIn('invalid ambience crowd reaction', errors_of(lambda w: w['crowd_reaction'].pop('gain')))
        self.assertIn('invalid ambience crowd reaction', errors_of(lambda w: w['crowd_reaction'].update({'gain': 3})))
        self.assertIn('invalid ambience crowd reaction', errors_of(lambda w: w['crowd_reaction'].update({'max': 'loud'})))
        self.assertIn('invalid ambience crowd reaction', errors_of(lambda w: w['crowd_reaction'].update({'sound': 'steam_vent'})))
        self.assertIn('invalid ambience crowd reaction', errors_of(lambda w: w.update({'crowd_reaction': 'yes'})))
        self.assertIn('ambience crowd reaction names a layer no zone has', errors_of(lambda w: w['crowd_reaction'].update({'sound': 'ambient_arena'})))

    def test_the_reaction_touches_no_other_world(self):
        """S4-22 gave the lift to Iron Chorus alone; S4-27 gives it to the two worlds whose crowd loop is not under the rest of the zone (Razorline Riot, Frostfire Run) with a number of their own, and not to the
        Cathedral and Thunderforge, whose crowd layers sit 6 to 8 dB under their zones (a lift of at most +2.6 dB would not be heard)."""
        for name in ('cathedral_of_ash', 'machine_reign'):
            self.assertNotIn('crowd_reaction', wm.read_json(wm.WORLDS / (name + '.json')), name)
        mine = {name: wm.read_json(wm.WORLDS / (name + '.json')).get('crowd_reaction') for name in ('iron_chorus', 'razorline_riot', 'frostfire_run')}
        self.assertTrue(all(mine.values()))
        self.assertEqual(3, len({json.dumps(v, sort_keys=True) for v in mine.values()}), 'three worlds, three different answers')

    def test_the_generated_lua_follows_the_json(self):
        lua = (wm.WORLDS / 'iron_chorus.lua').read_text()
        self.assertIn('["crowd_reaction"]={["sound"]="crowd_stage",["gain"]=0.5', lua)
        self.assertNotIn('["global_layers"]={["crowd_distant"]', lua)


class SwellEvents(unittest.TestCase):
    """The events of the arena's swell, named by the race's own events (RR_EV lines), not by the height of a peak."""

    @staticmethod
    def trace(t0, shape):
        return [{'epoch': t0 + i * .05, 'race': i * .05, 'value': v, 'phase': 'racing'} for i, v in enumerate(shape)]

    def test_a_rise_that_begins_at_the_start_is_the_start_and_one_that_begins_nowhere_is_a_pass(self):
        up = [.2, .45, .62, .64, .6, .55, .5, .45, .4, .35, .3, .25, .2, .15, .1, .05, .0]
        rows = self.trace(100.0, up) + self.trace(150.0, [.1, .17, .2, .19, .17, .15, .12, .1, .08, .05, .02])
        events = wm.swell_events(rows, {'go': 100.0})
        self.assertEqual(['go', 'pass'], [e['kind'] for e in events])
        self.assertAlmostEqual(100.0, events[0]['start_epoch'], 1, 'the start of a rise is its first row, not the last row of what came before')

    def test_race_edges_read_the_laps_of_the_race(self):
        log = '\n'.join(['DEBUG:SCRIPT: RR_EV {"event":"session","laps_total":2,"phase":"countdown"}',
                         'DEBUG:SCRIPT: RR_EV {"event":"phase","phase":"racing","t":0,"w":1000.5}',
                         'DEBUG:SCRIPT: RR_EV {"event":"lap","driver_id":1,"lap":1,"t":70,"w":1070.0}',
                         'DEBUG:SCRIPT: RR_EV {"event":"lap","driver_id":2,"lap":2,"t":72,"w":1072.0}'])
        self.assertEqual({'go': 1000.5, 'final_lap': 1070.0}, wm.race_edges(log), 'a two-lap race: the last lap begins after lap 1, a rival\'s lap is not the player\'s')
        three = log.replace('"laps_total":2', '"laps_total":3')
        self.assertEqual({'go': 1000.5}, wm.race_edges(three))

    def test_the_duty_of_a_swell_that_never_ends_is_seen(self):
        rows = [{'epoch': float(i), 'race': float(i), 'value': .6, 'phase': 'racing'} for i in range(120)]
        duty = wm.swell_duty(rows)
        self.assertEqual(1.0, duty['share_over_0.50'])
        self.assertGreaterEqual(duty['longest_over_0.15_s'], 100)

    def test_the_masking_is_read_from_both_runs_by_kind(self):
        bands = len(wm.BANDS_HZ)
        bed = {'events': [{'kind': 'go', 'bands_after_db': [-60.0] * bands}]}
        mix = {'events': [{'kind': 'go', 'bands_after_db': [-45.0] * bands}, {'kind': 'pass', 'bands_after_db': [-40.0] * bands}]}
        out = wm.masking(bed, mix)
        self.assertEqual(['go'], list(out))
        self.assertEqual(-15.0, out['go']['worst_125_1000_db'])


class IronArenaEngine(unittest.TestCase):
    """S4-22, recorded in the real engine 1.14.1 (tests/fixtures/arena_engine_1_14_1.json): before = the profile of HEAD 0ca6675, after = the profile of this package."""

    def setUp(self):
        doc = json.loads(FIXTURE_ARENA.read_text())
        self.runs, self.before = doc['runs'], doc['before_profile']

    def test_the_fixture_was_recorded_from_the_profiles_in_the_repository(self):
        self.assertEqual({'ambient_arena': .4, 'crowd_distant': .55}, self.before['global_layers'], 'the before-runs are the profile of HEAD 0ca6675')
        self.assertNotIn('crowd_reaction', self.before)
        self.assertEqual({'ambient_arena': .4}, IRON['global_layers'])
        self.assertEqual(.85, IRON['zones']['arena']['crowd_stage'], 'the arena crowd the after-runs were recorded with')
        self.assertEqual({'sound': 'crowd_stage', 'gain': .5, 'max': 1.32}, IRON['crowd_reaction'])
        for name in ('before_bed', 'before_lap', 'before_race', 'after_bed', 'after_lap', 'after_race', 'after_racebed', 'after_racemusic'):
            self.assertEqual('iron_chorus', self.runs[name]['track'], name)

    def test_there_was_a_second_crowd_loop_in_four_zones_and_now_there_is_one_in_all(self):
        for name in ('before_bed', 'before_race'):
            loops = self.runs[name]['crowd_loops']
            for zone in ('arena', 'guitar', 'backstage', 'jump'):
                self.assertEqual({'2'}, set(loops[zone]), (name, zone, 'two crowd recordings under each other in every second of the stay'))
            for zone in ('canyon', 'forge'):
                self.assertEqual({'1'}, set(loops[zone]), (name, zone))
        for name in ('after_bed', 'after_race', 'after_racebed', 'after_racemusic'):
            for zone, counts in self.runs[name]['crowd_loops'].items():
                self.assertEqual({'1'}, set(counts), (name, zone, 'exactly one crowd loop in every second of every stay'))

    def test_every_restart_starts_one_crowd_loop_and_strands_nothing(self):
        before, after = self.runs['before_restart']['restart'], self.runs['after_restart']['restart']
        for retry in before['retries']:
            self.assertEqual({'crowd_distant': 1, 'crowd_stage': 1}, retry['crowd'])
        self.assertEqual(3, len(after['retries']))
        for retry in after['retries']:
            self.assertEqual({'crowd_stage': 1}, retry['crowd'], 'after every restart of the race: one crowd voice in the registry')
        self.assertEqual([10] * 3, [r['voices'] for r in before['retries']])
        self.assertEqual([9] * 3, [r['voices'] for r in after['retries']])
        for doc in (before, after):
            self.assertTrue(doc['pass'])
            self.assertEqual(0, doc['stranded'])
            self.assertEqual(4, len(doc['measures']))
            for m in doc['measures']:
                self.assertEqual((0, 0, 0, 0, 0, 0), (m['unmanaged'], m['stale'], m['unconfirmed'], m['play_failures'], m['stop_failures'], m['duplicates']), m)
        self.assertEqual([39] * 4, [m['free'] for m in after['measures']], 'one voice fewer than before (38 free)')

    def test_the_crowd_answers_the_four_events_and_did_not_before(self):
        def by(name):
            out = {}
            for e in self.runs[name]['lifts']:
                out.setdefault(e['kind'], []).append(e)
            return out
        before, after = by('before_race'), by('after_race')
        self.assertEqual(['final_lap', 'finish', 'go', 'pass'], sorted(before), 'the events are named by the race')
        for kind, events in before.items():
            for e in events:
                self.assertEqual(e['target'][0], e['target'][1], (kind, 'the old crowd never moved: its target was the zone level all through the event'))
        rest = {'go': .85, 'final_lap': .85, 'finish': .85, 'pass': .4}
        for kind, events in after.items():
            for e in events:
                self.assertEqual(rest[kind], e['target'][0], (kind, 'rests at the zone level before the swell'))
                self.assertGreater(e['target'][1], rest[kind] * 1.05, (kind, 'and rises with the swell'))
                self.assertLessEqual(e['target'][1], IRON['crowd_reaction']['max'] + 1e-9, (kind, 'never past the ceiling'))
        flag = after['finish'][0]
        self.assertGreater(flag['target'][1], after['go'][0]['target'][1], 'the flag is the biggest lift')
        self.assertGreater(after['go'][0]['target'][1], after['final_lap'][0]['target'][1])
        self.assertLess(max(e['target'][1] / .4 for e in after['pass']), 1.1, 'a pass is a small lift')

    def test_the_swell_is_never_a_permanent_cheer(self):
        for name in ('after_race', 'after_racebed', 'after_racemusic'):
            duty = self.runs[name]['reactions']['duty']
            self.assertLess(duty['share_over_0.15'], .08, name)
            self.assertLess(duty['share_over_0.50'], .02, name)
            self.assertLess(duty['longest_over_0.15_s'], 6.0, name)

    def test_the_bed_is_not_louder_than_before_in_any_zone(self):
        before, after = self.runs['before_bed']['zones'], self.runs['after_bed']['zones']
        for zone in before:
            self.assertLessEqual(after[zone]['lufs_median'], before[zone]['lufs_median'] + .3, zone)
        self.assertLess(after['arena']['lufs_median'], before['arena']['lufs_median'] - 1.0, 'the arena at rest is more than 1 dB lower: the swell has room above it')
        for zone, e in self.runs['after_bed']['zones'].items():
            self.assertLess(e['gain_error'], .05, (zone, 'the engine used the gains the model names'))
            self.assertEqual([], e['layers_not_running'], zone)

    def test_the_crowd_stays_out_of_the_engines_band_better_than_before(self):
        """Bed alone against the whole mix (the same lap, one run with only the ambience audible): in the octave that holds the crowd's centre (1 kHz) every zone is at least as far under the mix as before."""
        i = wm.BANDS_HZ.index(1000)
        for zone, b in self.runs['before_bed']['zones'].items():
            a = self.runs['after_bed']['zones'][zone]
            mix_b, mix_a = self.runs['before_lap']['zones'][zone]['bands_db'][i], self.runs['after_lap']['zones'][zone]['bands_db'][i]
            self.assertLessEqual(a['bands_db'][i] - mix_a, b['bands_db'][i] - mix_b + .05, zone)
        arena_b = self.runs['before_bed']['zones']['arena']['bands_db'][i] - self.runs['before_lap']['zones']['arena']['bands_db'][i]
        arena_a = self.runs['after_bed']['zones']['arena']['bands_db'][i] - self.runs['after_lap']['zones']['arena']['bands_db'][i]
        self.assertGreater(arena_b - arena_a, 1.0, 'the arena crowd sits more than 1 dB further under the mix at 1 kHz')

    def test_the_crowd_against_the_music(self):
        mix, bed = self.runs['after_racemusic'], self.runs['after_racebed']
        for zone, e in bed['zones'].items():
            if zone in mix['zones']:
                self.assertGreater(mix['zones'][zone]['lufs_median'] - e['lufs_median'], 12.0, '%s: the crowd alone is more than 12 LU under the mix with music' % zone)

    def test_no_run_clips_and_none_has_a_script_error(self):
        for name, run in self.runs.items():
            if 'samples_at_full_scale' in run:
                self.assertEqual(0, run['samples_at_full_scale'], name)
                self.assertEqual(0, run['script_errors'], name)
                self.assertEqual('0/0/0/0/0', run['denied']['by_reason'], name + ': no start of a sound was refused')
        for name in ('after_race', 'after_racemusic'):
            self.assertLess(self.runs[name]['sample_peak_dbfs'], -6.0, name + ': the probe\'s own headroom limit')


class ForgeProfile(unittest.TestCase):
    """S4-25: Thunderforge (machine_reign): the rules hold, and each rule finds what the profile of HEAD b5b25e8 had."""

    def test_the_profile_keeps_every_rule(self):
        self.assertEqual([], wm.check('machine_reign'))

    def test_r3_finds_the_two_accents_that_were_the_cue_of_a_hazard_of_their_zone(self):
        old = copy.deepcopy(FORGE)
        old['accents']['climb'] = ['mw_spark_zap']
        old['accents']['forge'] = ['mw_press_thud', 'mw_steam_vent']
        found = [p for p in wm.check('machine_reign', world=old, sounds=SOUNDS, assets=ASSETS) if p.startswith('R3')]
        self.assertEqual(2, len(found), found)
        self.assertTrue(any('mw_spark_zap in zone climb' in p for p in found))
        self.assertTrue(any('mw_steam_vent in zone forge' in p for p in found))

    def test_r4_finds_the_nine_voices_of_the_cliff_into_the_forge(self):
        self.assertEqual(9, wm.loop_sets(self.old_profile(), FORGE_TRACK, SOUNDS)[1], 'the profile of HEAD b5b25e8')
        self.assertLessEqual(wm.loop_sets(FORGE, FORGE_TRACK, SOUNDS)[1], 7)
        self.assertTrue(any(p.startswith('R4') for p in wm.check('machine_reign', world=self.old_profile(), sounds=SOUNDS, assets=ASSETS)))

    # the wind_gust of the zones in the profile of HEAD b5b25e8 and today (the global layer of 0.2 stays: in the track's own rain the wind in the forge and the tunnel is not masked)
    WIND = {'start': .25, 'climb': .35, 'bridge': .3, 'cliff': .4, 'drop': .45, 'hammer': .35, 'thunder': .45}

    @classmethod
    def old_profile(cls):
        old = copy.deepcopy(FORGE)
        old['zones']['cliff']['mw_factory_hum'] = .25
        old['zones']['forge']['mw_machinery_hard'] = .6
        old['zones']['tunnel']['mw_industrial_hum'] = .3
        return old

    def test_the_beds_changed_by_less_than_half_a_decibel_and_the_wind_did_not_move(self):
        old = self.old_profile()
        for zone in FORGE['zones']:
            before, after = wm.bed_peak(old, zone, SOUNDS, ASSETS, FORGE_TRACK), wm.bed_peak(FORGE, zone, SOUNDS, ASSETS, FORGE_TRACK)
            self.assertLess(abs(after - before), .6, '%s: %.2f -> %.2f' % (zone, before, after))
        self.assertEqual({'mw_wind_gust': .2, 'ambient_forge': .4}, FORGE['global_layers'])
        for zone, layers in FORGE['zones'].items():
            self.assertEqual(self.WIND.get(zone), layers.get('mw_wind_gust'), zone)

    def test_r10_finds_a_layer_that_is_masked_in_every_band(self):
        wind = wm.SPECTRAL_CLEAN['machine_reign']
        self.assertEqual(.55, wind, 'rain 1.0 of the track x 0.55 (game/core/audio/weather.lua)')
        self.assertEqual([], wm.masked_layers(FORGE, SOUNDS, ASSETS, wind))
        old = self.old_profile()
        names = {(z, sid) for z, sid, _ in wm.masked_layers(old, SOUNDS, ASSETS, wind)}
        # ALPHA-08: the Stable Audio beds were replaced by CC0-based beds with the same loudness and band split; the old profile's cliff hum is no longer found masked by the new forge bed (a history check, the shipped profile is checked above)
        self.assertEqual({('tunnel', 'mw_industrial_hum')}, names)
        self.assertTrue(any(p.startswith('R10') for p in wm.check('machine_reign', world=old, sounds=SOUNDS, assets=ASSETS)))

    def test_the_wind_of_the_forge_and_the_tunnel_is_masked_in_the_dry_and_not_in_the_rain_of_the_track(self):
        """Why the global wind stays: dry it would be a layer for nothing in two zones; in the rain Thunderforge gets (a ladder of rain: 70 % of the races) it is only 5 to 7 dB under the rest."""
        self.assertEqual({('forge', 'mw_wind_gust'), ('tunnel', 'mw_wind_gust')}, {(z, sid) for z, sid, _ in wm.masked_layers(FORGE, SOUNDS, ASSETS, 0.0)})
        self.assertEqual([], wm.masked_layers(FORGE, SOUNDS, ASSETS, .55))

    def test_the_lufs_gap_alone_would_have_deleted_audible_layers(self):
        """A crackle that is 15 dB under the rest in loudness is over it above 4 kHz: the five layers 12 dB under their zone's loudest are NOT all masked."""
        gap = []
        for zone in FORGE['zones']:
            total, layers = wm.bed(self.old_profile(), zone, SOUNDS, ASSETS)
            gap += [(zone, sid) for db, sid, _ in layers if layers[0][0] - db > 12]
        masked = {(z, sid) for z, sid, _ in wm.masked_layers(self.old_profile(), SOUNDS, ASSETS, .55)}
        audible = [pair for pair in gap if pair not in masked]
        self.assertIn(('drop', 'mw_fire_crackle'), audible)
        self.assertIn(('thunder', 'mw_machinery'), audible)
        self.assertIn(('hammer', 'mw_chain_rattle'), audible)
        self.assertTrue(set(FORGE['zones']['drop']) >= {'mw_fire_crackle', 'mw_machinery'}, 'they stay in the profile')

    def test_the_cue_free_cues_do_not_meet_in_thunderforge(self):
        self.assertEqual(['steam_vent', 'spark_zap', 'structure_creak'], FORGE['cue_free'])
        self.assertEqual([], wm.cue_clashes(FORGE, FORGE_TRACK, ASSETS))
        events = wm.cue_events(FORGE, FORGE_TRACK, 'steam_vent')
        self.assertEqual({'steam_vent_1', 'steam_vent_2'}, {h for _, h, _ in events})
        self.assertGreater(min(b[0] - a[0] for a, b in zip(events, events[1:])), .8 / .98 + .15, 'the jets alternate: the hiss is over before the next one asks')

    def test_r11_finds_two_hammers_that_strike_together(self):
        sync = copy.deepcopy(FORGE_TRACK)
        for h in sync['timed_hazards']:
            if h['id'] == 'hammer_2':
                h['offset'] = 0.3
        self.assertTrue([c for c in wm.cue_clashes(FORGE, sync, ASSETS) if c[0] == 'structure_creak'], 'creaks 0.3 s apart on a 1.6 s sound')

    def test_the_generated_lua_follows_the_json(self):
        lua = (wm.WORLDS / 'machine_reign.lua').read_text()
        self.assertIn('["cue_free"]={"steam_vent","spark_zap","structure_creak"}', lua)
        self.assertNotIn('mw_factory_hum', lua)
        self.assertNotIn('mw_industrial_hum', lua)

    def test_the_content_check_knows_cue_free(self):
        import tempfile
        sys.path.insert(0, str(ROOT / 'tools'))
        from audio_pipeline import content

        def errors_of(mutate):
            world = copy.deepcopy(FORGE)
            mutate(world)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'machine_reign.json'
                path.write_text(json.dumps(world))
                return content.check_profile(ROOT, path, SOUNDS)
        self.assertEqual([], errors_of(lambda w: None))
        self.assertIn('invalid ambience cue_free', errors_of(lambda w: w.update({'cue_free': 'steam_vent'})))
        self.assertIn('invalid ambience cue_free', errors_of(lambda w: w.update({'cue_free': [1]})))
        self.assertIn('ambience cue_free names a sound the bank has no one-shot of: nothing_here', errors_of(lambda w: w['cue_free'].append('nothing_here')))
        self.assertIn('ambience cue_free names a sound the bank has no one-shot of: machinery', errors_of(lambda w: w['cue_free'].append('machinery')))
        self.assertIn('ambience cue_free names a cue no hazard of the track asks for: bell_toll', errors_of(lambda w: w['cue_free'].append('bell_toll')))

    def test_the_forge_suite_runs_on_both_interpreters(self):
        code, output = run_lane(suite='tests.audio_forge')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO FORGE PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_forge_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff', suite='tests.audio_forge')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO FORGE PASS', output)


class OtherWorlds(unittest.TestCase):
    """The follow-up of S4-25: the four other metal worlds get what Thunderforge got (the hazards' cues without the sound's cooldown where R11 clears it, no layer that is masked in every band) and the ambience category
    has the voices for the weather. Lua evidence: tests/audio_world_budget.lua."""
    WORLDS = ('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'frostfire_run')
    # the layers the profiles had until HEAD e52a201 (zone, layer, gain): masked by 8 to 15 dB in every band that carries them, in the dry and in the heaviest weather of the track
    REMOVED = {'iron_chorus': [('canyon', 'machinery', .15), ('backstage', 'machinery', .35)],
               'razorline_riot': [('alley', 'mw_machinery', .3), ('finale', 'mw_machinery_hard', .25)],
               'frostfire_run': [('pit', 'mw_machinery', .12)]}
    CUE_FREE = {'iron_chorus': ['spark_zap', 'steam_vent'], 'razorline_riot': ['spark_zap', 'steam_vent'],
                'cathedral_of_ash': ['press_thud', 'steam_vent', 'structure_creak'], 'frostfire_run': ['spark_zap', 'structure_creak', 'press_thud']}

    @staticmethod
    def world(name):
        return wm.read_json(wm.WORLDS / (name + '.json'))

    def old(self, name):
        world = copy.deepcopy(self.world(name))
        for zone, sid, gain in self.REMOVED.get(name, []):
            world['zones'][zone][sid] = gain
        world.pop('cue_free', None)
        return world

    def test_r10_holds_every_world_at_the_wind_of_its_heaviest_weather(self):
        weather = wm.read_json(ROOT / 'game/content/foundation/weather.json')
        for name, wind in wm.SPECTRAL_CLEAN.items():
            profile = weather['profiles'][name]
            heaviest = max(weather['states'][w]['precip'] * (1.2 if weather['states'][w]['kind'] == 'snow' else .55) for w in profile['allowed_weather'] if 'kind' in weather['states'][w] and weather['states'][w]['precip'] > 0)
            self.assertAlmostEqual(heaviest, wind, delta=.02, msg='%s: the wind of game/core/audio/weather.lua at the heaviest state of its ladder' % name)
            self.assertEqual([], wm.masked_layers(self.world(name), SOUNDS, ASSETS, wind), name)
        self.assertEqual({'machine_reign', 'iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'frostfire_run'}, set(wm.SPECTRAL_CLEAN))

    def test_r10_asks_for_a_layer_to_be_masked_in_the_dry_and_in_the_weather(self):
        """The wind layers of Frostfire's maw are masked in the dry (11.2 dB) and lifted in a blizzard; the crowd of its split is masked only BY the blizzard's wind: both stay."""
        frost = copy.deepcopy(FROST_OLD)
        self.assertIn(('maw', 'mw_wind_gust'), {(z, sid) for z, sid, _ in wm.masked_layers(frost, SOUNDS, ASSETS, 0.0)})
        self.assertNotIn(('maw', 'mw_wind_gust'), {(z, sid) for z, sid, _ in wm.masked_layers(frost, SOUNDS, ASSETS, 1.2)})
        self.assertNotIn(('split', 'mw_crowd_distant'), {(z, sid) for z, sid, _ in wm.masked_layers(frost, SOUNDS, ASSETS, 1.2)})

    def test_the_layers_that_went_were_masked_and_the_beds_hardly_moved(self):
        for name, layers in self.REMOVED.items():
            old, new = self.old(name), self.world(name)
            found = {(z, sid) for z, sid, _ in wm.masked_layers(old, SOUNDS, ASSETS, wm.SPECTRAL_CLEAN[name])}
            gone = {('iron_chorus', 'backstage', 'machinery'), ('iron_chorus', 'canyon', 'machinery')}       # ALPHA-08 and SOUND-01: the replaced arena beds no longer mask these layers of the OLD profile (history only)
            self.assertLessEqual({(z, sid) for z, sid, _ in layers if (name, z, sid) not in gone}, found, name)
            if any((name, z, sid) not in gone for z, sid, _ in layers):
                self.assertTrue(any(p.startswith('R10') for p in wm.check(name, world=old, sounds=SOUNDS, assets=ASSETS)), name)
            for zone, sid, _ in layers:
                self.assertNotIn(sid, new['zones'][zone], '%s %s' % (name, zone))
                self.assertTrue(new['zones'][zone], '%s %s keeps a layer' % (name, zone))
            track = wm.track_of(name)
            for zone in new['zones']:
                before, after = wm.bed_peak(old, zone, SOUNDS, ASSETS, track), wm.bed_peak(new, zone, SOUNDS, ASSETS, track)
                self.assertLess(abs(after - before), .7, '%s %s: %.2f -> %.2f' % (name, zone, before, after))

    def test_cue_free_is_what_r11_cleared(self):
        for name, names in self.CUE_FREE.items():
            world, track = self.world(name), wm.track_of(name)
            self.assertEqual(names, world['cue_free'], name)
            self.assertEqual([], wm.cue_clashes(world, track, ASSETS), name)
            self.assertFalse([p for p in wm.check(name, world=world) if p.startswith(('R10', 'R11'))], name)

    def test_what_is_not_freed_would_meet_itself(self):
        """The creak and the thud of a field of presses (Iron Chorus, Razorline Riot) and the two steam jets of Frostfire ask for the same sound closer than it is long: the cooldown stays there."""
        for name, cue in (('iron_chorus', 'structure_creak'), ('iron_chorus', 'press_thud'), ('razorline_riot', 'structure_creak'), ('razorline_riot', 'press_thud'), ('frostfire_run', 'steam_vent')):
            world = copy.deepcopy(self.world(name))
            self.assertNotIn(cue, world['cue_free'], name)
            world['cue_free'] = [cue]
            self.assertTrue(wm.cue_clashes(world, wm.track_of(name), ASSETS), '%s %s' % (name, cue))

    def test_the_generated_lua_follows_the_json(self):
        for name in self.WORLDS:
            lua = (wm.WORLDS / (name + '.lua')).read_text()
            self.assertIn('["cue_free"]={%s}' % ','.join('"%s"' % n for n in self.CUE_FREE[name]), lua, name)
            for zone, sid, gain in self.REMOVED.get(name, []):
                self.assertNotIn('"%s"' % sid, lua.split('["%s"]={' % zone, 1)[1].split('}', 1)[0], '%s %s %s' % (name, zone, sid))

    def test_the_ambience_limit_of_the_module_is_the_one_the_rules_use(self):
        import re
        voices = (ROOT / 'game/core/audio/voices.lua').read_text()
        limits = dict((k, int(v)) for k, v in re.findall(r'(\w+)=(\d+)', re.search(r'limits=\{([^}]*)\}', voices).group(1)))
        self.assertEqual(wm.AMBIENCE_VOICES, limits['ambience'])
        self.assertEqual(7, wm.AMBIENCE_VOICES - wm.WEATHER_VOICES - wm.ONE_SHOT_ROOM, 'the profile of a world keeps its 7 loops: the 3 more voices are the weather\'s')
        for name in ('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign'):
            self.assertLessEqual(wm.loop_sets(self.world(name), wm.track_of(name), SOUNDS)[1], 7, name)

    def test_the_budget_suite_runs_on_both_interpreters(self):
        code, output = run_lane(suite='tests.audio_world_budget')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO WORLD BUDGET PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_budget_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff', suite='tests.audio_world_budget')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO WORLD BUDGET PASS', output)


class ProbeSeed(unittest.TestCase):
    """S4-E6 (2026-11-26): a probe that asks for weather gets a race seed (game/app/race_options.lua runtime(true)); until then every lap, race and pit probe with weather stopped at game/core/pit/forecast.lua:40.
    tests/race_options_probe.lua reproduces the stop with the real runtime on Frostfire Run and shows the start with the fix."""

    def test_the_probe_suite_runs_on_both_interpreters(self):
        code, output = run_lane(suite='tests.race_options_probe')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('RACE OPTIONS PROBE PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_probe_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff', suite='tests.race_options_probe')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('RACE OPTIONS PROBE PASS', output)

    def test_the_fix_is_on_the_probe_path_and_the_real_race_keeps_its_launch_seed(self):
        source = (ROOT / 'game/app/race_options.lua').read_text()
        self.assertEqual(1, source.count('seed=tonumber(require("game.core.build_info").dev_config("racing.race_seed",""))or 1} or {}'), 'one place, the probe path')
        self.assertIn('assists=launch.assists,seed=launch.seed,mode=launch.mode', source, 'the real race reads the seed of its launch')


class FrostProfile(unittest.TestCase):
    """S4-26, Frostfire Run: gusts instead of a wind carpet (R12), the bed in the heaviest snow (R13), the ice under the tyres (tests/audio_frost.lua). The profile before the package is FROST_OLD."""
    TRACK = wm.track_of('frostfire_run')

    @classmethod
    def world(cls):
        return wm.read_json(wm.WORLDS / 'frostfire_run.json')

    def test_the_profile_passes_every_rule_and_the_old_one_failed_five(self):
        self.assertEqual([], wm.check('frostfire_run'))
        before = copy.deepcopy(FROST_OLD)
        before['emitters'] = [e for e in before['emitters'] if e['prefix'] != 'gate_brazier']         # F05-T02: ice stands there now, the emitter would only add an R2 (no such landmark) that has nothing to do with the old mix
        old = wm.check('frostfire_run', world=before, sounds=SOUNDS, assets=ASSETS)
        self.assertEqual({'R3', 'R4', 'R10', 'R12', 'R13'}, {p.split()[0] for p in old})       # R8 (the start stand heard in Valhalla) went with F05-T04: the Thermal Hall ends 64 m before it. R10 only since SOUND-01: the new wind bed is stronger in the middle and masks a layer of the OLD profile
        self.assertEqual(4, len([p for p in old if p.startswith('R3')]))
        self.assertEqual(8, len([p for p in old if p.startswith('R12')]), 'the wind layers that ran at one level, in six zones')

    def test_the_wind_is_a_gust_and_not_a_carpet(self):
        world = self.world()
        under, duty = wm.gust_stats(world['gusts'])
        self.assertAlmostEqual(-4.6, under, delta=.1)
        self.assertAlmostEqual(.24, duty, delta=.02)
        self.assertEqual({'mw_wind_high', 'mw_wind_gust'}, set(world['gusts']['sounds']))
        self.assertLess(world['gusts']['rise'] + world['gusts']['hold'] + world['gusts']['fall'], world['gusts']['every'][0])
        self.assertNotIn('mw_wind_high', world['global_layers'], 'the global high wind ran in every zone')
        for zone in ('maw', 'rift'):
            self.assertFalse([sid for sid in world['zones'][zone] if 'wind' in sid], zone)

    def test_a_wind_layer_that_is_not_a_gust_is_found(self):
        world = copy.deepcopy(self.world())
        world['gusts']['sounds'] = ['mw_wind_gust']
        self.assertTrue([p for p in wm.check('frostfire_run', world=world) if p.startswith('R12') and 'mw_wind_high' in p])
        world = copy.deepcopy(self.world())
        world['gusts']['floor'] = .8
        self.assertTrue([p for p in wm.check('frostfire_run', world=world) if p.startswith('R12') and 'floor' in p])
        world = copy.deepcopy(self.world())
        world['gusts']['every'] = [4, 9]
        self.assertTrue([p for p in wm.check('frostfire_run', world=world) if p.startswith('R12') and 'not over' in p])

    def test_the_heaviest_snow_no_longer_buries_the_tyres(self):
        world, old = self.world(), copy.deepcopy(FROST_OLD)
        wind = wm.SPECTRAL_CLEAN['frostfire_run']
        self.assertEqual(1.2, wind, 'heavy snow 1.0 x 1.2 (weather.lua wind)')
        peaks = {z: wm.bed_peak_at(world, z, SOUNDS, ASSETS, self.TRACK, wind) for z in world['zones']}
        before = {z: wm.bed_peak_at(old, z, SOUNDS, ASSETS, self.TRACK, wind) for z in old['zones']}
        self.assertLessEqual(max(peaks.values()), -36.5 + .05)
        self.assertGreater(before['fang'], -34, 'the old wind lifted 2.2 times: 4.4 dB under the engine loop')
        for zone in ('start', 'fang', 'split', 'valhalla'):
            self.assertLess(peaks[zone], before[zone] - 2.0, zone)
            # F05-T01: the six steam vents of the Collapse stood in the infield of the start by mistake and their hiss was 1.5 dB of its bed; the mix itself is as the owner approved it
            # F05-T02: the crackle of the gate brazier went with the brazier. This sum counts every emitter at its foot; the brazier stood 26 m beside the road with a radius of 30 m, a kart at the edge heard it 30 dB lower
            floor = -39.5 if zone == 'start' else -38.6
            self.assertGreater(peaks[zone], floor, '%s: a gust in the blizzard is still above the quiet beds of the hot zones' % zone)
        self.assertEqual(.35, world['wind_lift'])

    def test_the_hazard_accents_and_the_crowd_are_clean(self):
        world = self.world()
        self.assertEqual(['mw_spark_zap'], world['accents']['fang'])
        self.assertNotIn('mw_steam_vent', world['accents']['collapse'])
        self.assertEqual(['mw_structure_creak'], world['accents']['rift'])
        stand = [e for e in world['emitters'] if e['prefix'] == 'thermal_hall'][0]
        self.assertEqual(34, stand['radius'], 'the closest node of Valhalla is more than 34 m from the Thermal Hall')
        self.assertEqual({}, {z: loops for z, loops in ((z, wm.crowd_loops(world, self.TRACK, z, SOUNDS)) for z in world['zones']) if len(loops) > 1})

    def test_the_beds_in_the_dry_stay_under_the_cap_and_close_to_what_they_were(self):
        world, old = self.world(), copy.deepcopy(FROST_OLD)
        for zone in world['zones']:
            peak = wm.bed_peak(world, zone, SOUNDS, ASSETS, self.TRACK)
            before = wm.bed_peak(old, zone, SOUNDS, ASSETS, self.TRACK)
            self.assertLess(peak, -36.5 + .05, zone)
            self.assertGreater(peak, before - 1.0, '%s: %.1f -> %.1f (a gust is as present as the carpet was, within 1 dB)' % (zone, before, peak))
            self.assertLess(peak, before + .7, zone)

    def test_the_content_check_knows_gusts_and_wind_lift(self):
        import tempfile
        sys.path.insert(0, str(ROOT / 'tools'))
        from audio_pipeline import content

        def errors_of(mutate):
            world = copy.deepcopy(self.world())
            mutate(world)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'frostfire_run.json'
                path.write_text(json.dumps(world))
                return content.check_profile(ROOT, path, SOUNDS)
        self.assertEqual([], errors_of(lambda w: None))
        for name, mutate in (('floor', lambda w: w['gusts'].update({'floor': 0})), ('sounds', lambda w: w['gusts'].update({'sounds': []})),
                             ('unknown', lambda w: w['gusts'].update({'sounds': ['nothing_here']})), ('every', lambda w: w['gusts'].update({'every': [15, 8]})),
                             ('overlap', lambda w: w['gusts'].update({'every': [3, 9]})), ('not a dict', lambda w: w.update({'gusts': 'yes'})), ('rise', lambda w: w['gusts'].update({'rise': 'slow'}))):
            self.assertIn('invalid ambience gusts', errors_of(mutate), name)
        self.assertIn('ambience gusts name no layer of the profile', errors_of(lambda w: w['gusts'].update({'sounds': ['mw_chain_rattle']})))
        self.assertIn('invalid ambience wind_lift', errors_of(lambda w: w.update({'wind_lift': -1})))
        self.assertIn('invalid ambience wind_lift', errors_of(lambda w: w.update({'wind_lift': True})))

    def test_only_frostfire_has_the_keys_and_the_generated_lua_follows_the_json(self):
        for name in ('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign'):
            world = wm.read_json(wm.WORLDS / (name + '.json'))
            self.assertNotIn('gusts', world, name)
            self.assertNotIn('wind_lift', world, name)
        lua = (wm.WORLDS / 'frostfire_run.lua').read_text()
        self.assertIn('["wind_lift"]=0.35', lua)
        self.assertIn('["gusts"]={["sounds"]={"mw_wind_high","mw_wind_gust"},["floor"]=0.4,["every"]={8,15},["rise"]=1.2,["hold"]=0.8,["fall"]=2.8}', lua)
        self.assertEqual({'GUST_CLEAN': ('frostfire_run',)}, {'GUST_CLEAN': wm.GUST_CLEAN})

    def test_the_frost_suite_runs_on_both_interpreters(self):
        code, output = run_lane(suite='tests.audio_frost')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO FROST PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_frost_suite_under_the_engine_vm(self):
        code, output = run_lane('luajit -joff', suite='tests.audio_frost')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO FROST PASS', output)


class FrostEngine(unittest.TestCase):
    """S4-26 in the real engine 1.14.1, dry (tests/fixtures/frost_engine_1_14_1.json): before = HEAD eda4a6f, after = the package. The weather runs (heavy snow) are NOT MEASURED: the probes cannot start with weather."""
    ICY = ('fang', 'split', 'valhalla')

    def setUp(self):
        self.runs = json.loads(FIXTURE_FROST.read_text())['runs']

    def test_the_wind_was_a_carpet_and_is_gusts(self):
        before, after = self.runs['before_bed']['wind'], self.runs['after_bed']['wind']
        for zone in ('start', 'fang', 'split', 'collapse', 'valhalla'):
            self.assertGreaterEqual(before[zone]['near_peak_share'], .94, zone)      # within 3 dB of itself 94 to 100 % of the time
            self.assertLessEqual(after[zone]['near_peak_share'], .35, zone)
            self.assertGreaterEqual(after[zone]['near_peak_share'], .15, zone)
            self.assertLess(after[zone]['min'], .45 * after[zone]['max'], '%s: a floor under half of the peak' % zone)
        self.assertGreater(before['fang']['min'], .6 * before['fang']['max'], 'the carpet barely moved')
        self.assertEqual(0.0, after['rift']['max'], 'the hot rift has no wind of its own')
        self.assertLessEqual(after['maw']['mean'], .15, 'what is left in the maw is the fade of the split before it (the zone is 15 nodes long), before: %.2f' % before['maw']['mean'])

    def test_a_zone_moves_while_the_kart_is_in_it(self):
        before, after = self.runs['before_bed']['loudness'], self.runs['after_bed']['loudness']
        for zone in self.ICY:
            self.assertLessEqual(before[zone]['range_p10_p95'], 2.0, zone)
            self.assertGreaterEqual(after[zone]['range_p10_p95'], 4.5, zone)
        self.assertEqual((3.2, 6.6), (before['_lap']['range_p10_p95'], after['_lap']['range_p10_p95']))
        for zone in ('maw', 'rift', 'collapse'):
            self.assertLess(abs(after[zone]['median'] - before[zone]['median']), 1.5, '%s: the hot part is where it was' % zone)

    def test_the_gusts_are_as_present_as_the_carpet_was_and_the_calm_between_is_the_price(self):
        """The first design (peaks 2 to 5 dB under the old carpet) was too quiet: the median of the fang fell 6.7 dB. Now the loudest 3 s of the fang is 1.0 dB under what the carpet was; the median is 5.3 dB under it."""
        before, after = self.runs['before_bed']['loudness'], self.runs['after_bed']['loudness']
        self.assertLessEqual(before['fang']['max'] - after['fang']['max'], 1.1)
        self.assertLessEqual(before['split']['max'] - after['split']['max'], 2.6)
        self.assertLessEqual(before['valhalla']['max'] - after['valhalla']['max'], 2.4)
        for zone in self.ICY:
            self.assertGreater(before[zone]['median'] - after[zone]['median'], 2.0, zone)
            self.assertLess(before[zone]['median'] - after[zone]['median'], 6.0, zone)
        self.assertLess(self.runs['after_bed']['sample_peak_dbfs'], self.runs['before_bed']['sample_peak_dbfs'], 'the bed is not louder anywhere')

    def test_the_ice_rolls_in_the_three_frost_zones_and_nowhere_else(self):
        for name in ('before_bed', 'before_lap', 'before_race'):
            self.assertEqual(0, self.runs[name]['ice']['swish_seconds'], name)
        for name, seconds in (('after_lap', {'collapse': 1, 'fang': 4, 'valhalla': 1}), ('after_race', {'collapse': 2, 'fang': 5, 'valhalla': 1})):
            ice = self.runs[name]['ice']
            self.assertEqual(seconds, ice['swish_seconds_by_zone'], name)
            self.assertLessEqual(ice['swish_max_gain'], 1.0, name)
            self.assertGreaterEqual(ice['swish_max_gain'], .9, '%s: the final level of the ice roll (ICE_LEVEL 1.0)' % name)

    def test_the_voices_and_the_refusals(self):
        for name, run in self.runs.items():
            self.assertEqual(0, run['refusals']['final']['category_full'], name)
            self.assertEqual(0, run['leaks']['rows_with_a_leak'], name)
            self.assertEqual(0, run['loop_balance']['unbalanced'], name)
            self.assertEqual(0, run['samples_at_full_scale'], name)
            self.assertEqual(0, run['script_errors'], name)
        for before, after, expect in (('before_lap', 'after_lap', (13, 6)), ('before_race', 'after_race', (19, 8))):
            self.assertEqual(expect, (self.runs[before]['refusals']['final']['same_sound'], self.runs[after]['refusals']['final']['same_sound']), 'the second crowd of Valhalla no longer asks for a voice that its sound has only one of')
        for name in ('after_bed', 'after_lap', 'after_race'):
            self.assertLessEqual(self.runs[name]['ambience_voices_peak'], 8, name)
        for name in ('before_bed', 'before_race'):
            self.assertEqual(9, self.runs[name]['ambience_voices_peak'], name)


class WeatherEngine(unittest.TestCase):
    """The first engine runs WITH weather (tests/fixtures/weather_engine_1_14_1.json), possible since the probe seed fix (S4-E6): the rain of S4-25 (the ambience limit of 8 against 11) and the snow of S4-26 (the files of eda4a6f
    against HEAD), one kart, two laps, the weather forced from the start."""

    def setUp(self):
        self.runs = json.loads(FIXTURE_WEATHER.read_text())['runs']

    def refused(self, name):
        return self.runs[name]['refusals']['final']['category_full']

    def test_the_rain_no_longer_runs_the_category_dry(self):
        """Thunderforge in heavy rain (1.0) and the Cathedral in rain (0.65): the lap of the Lua flight, now in the engine."""
        self.assertEqual((79, 0), (self.refused('before_forge_rain'), self.refused('after_forge_rain')))
        self.assertEqual({'forge': 21, 'drop': 16, 'hammer': 34, 'tunnel': 8}, self.runs['before_forge_rain']['refusals']['category_full_by_zone'])
        self.assertEqual((273, 0), (self.refused('before_cathedral_rain'), self.refused('after_cathedral_rain')))
        self.assertEqual(112, self.runs['before_cathedral_rain']['refusals']['category_full_by_zone']['bell_tower'])
        self.assertIn('mw_fire_crackle=136', self.runs['before_cathedral_rain']['refusals']['top'], 'the fire of the Cathedral waited for a voice')

    def test_the_limit_is_used_in_the_rain_and_the_total_stays_far_under_the_cap(self):
        for name, peak in (('before_forge_rain', 8), ('after_forge_rain', 10), ('before_cathedral_rain', 8), ('after_cathedral_rain', 11)):
            self.assertEqual(peak, self.runs[name]['ambience_voices_peak'], name)
        for name, run in self.runs.items():
            self.assertLessEqual(run['refusals']['voices_peak_sampled'], 16, '%s: all voices of the managed registry, the hard total is 33' % name)

    def test_the_weather_was_the_weather_that_the_run_names(self):
        """The first Cathedral run with the preset heavy_rain was a cloudy day (its ladder has no heavy rain): not kept. These are wet, snowy or dry as named."""
        for name in ('before_forge_rain', 'after_forge_rain'):
            self.assertIn('[0.00 heavy_rain]', self.runs[name]['weather']['scenario'], name)
            self.assertEqual((1.0, 0.0), (self.runs[name]['weather']['global_wet_max'], self.runs[name]['weather']['global_snow_max']), name)
        for name in ('before_cathedral_rain', 'after_cathedral_rain'):
            self.assertIn('[0.00 rain]', self.runs[name]['weather']['scenario'], name)
            self.assertEqual(.85, self.runs[name]['weather']['global_wet_max'], 'rain 0.65 of its ladder: the wetness caps at 0.85')
        for name in ('before_frost_snow_lap', 'after_frost_snow_lap', 'before_frost_snow_bed', 'after_frost_snow_bed'):
            self.assertIn('[0.00 heavy_snow]', self.runs[name]['weather']['scenario'], name)
            self.assertEqual((1.0, 0.0), (self.runs[name]['weather']['global_snow_max'], self.runs[name]['weather']['global_wet_max']), name)
        for name in ('after_frost_dry_lap', 'after_frost_dry_race'):
            self.assertIsNone(self.runs[name]['weather']['scenario'], name)
        for name in ('before_forge_rain', 'after_forge_rain', 'before_cathedral_rain', 'after_cathedral_rain'):
            self.assertGreaterEqual(self.runs[name]['weather']['hiss_max'], .9, '%s: the wet hiss of the tyres runs' % name)

    def test_the_blizzard_no_longer_buries_the_tyres(self):
        before, after = self.runs['before_frost_snow_bed']['loudness'], self.runs['after_frost_snow_bed']['loudness']
        for zone in ('fang', 'split', 'valhalla'):
            self.assertGreaterEqual(before[zone]['max'], -34.0, '%s: the old carpet in heavy snow: 4.4 dB under the engine loop' % zone)
            self.assertLessEqual(after[zone]['max'], -36.5 - .5, zone)
            self.assertLessEqual(before[zone]['range_p10_p95'], 1.2, zone)
            self.assertGreaterEqual(after[zone]['range_p10_p95'], 6.0, zone)
        for zone in ('start', 'collapse'):
            self.assertLessEqual(after[zone]['max'], -38.5, zone)
        wind_before, wind_after = self.runs['before_frost_snow_bed']['wind'], self.runs['after_frost_snow_bed']['wind']
        self.assertEqual({'fang': 3.19, 'split': 3.06, 'valhalla': 2.75}, {z: round(wind_before[z]['max'], 2) for z in ('fang', 'split', 'valhalla')}, 'the weather lifted the wind layers to a gain of 3 and more')
        for zone in ('fang', 'split', 'valhalla'):
            self.assertLess(wind_after[zone]['max'], 2.0, zone)
            self.assertLessEqual(wind_after[zone]['near_peak_share'], .35, zone)
            self.assertGreaterEqual(wind_before[zone]['near_peak_share'], .94, zone)
        self.assertLess(self.runs['after_frost_snow_bed']['sample_peak_dbfs'], self.runs['before_frost_snow_bed']['sample_peak_dbfs'] - 3)

    def test_the_model_reads_the_blizzard_to_within_a_decibel(self):
        """world_mix.py R13 (the bed at the peak of a gust in the heaviest weather) against the loudest 3 s of the engine: the old carpet and the new gusts."""
        wind = wm.SPECTRAL_CLEAN['frostfire_run']
        track = wm.track_of('frostfire_run')
        new = wm.read_json(wm.WORLDS / 'frostfire_run.json')
        old = copy.deepcopy(FROST_OLD)
        before, after = self.runs['before_frost_snow_bed']['loudness'], self.runs['after_frost_snow_bed']['loudness']
        for zone in ('start', 'fang', 'split', 'collapse', 'valhalla'):
            modelled_old = wm.bed_peak_at(old, zone, SOUNDS, ASSETS, track, wind)
            self.assertAlmostEqual(modelled_old, before[zone]['max'], delta=1.0, msg='%s: old' % zone)
            modelled_new = wm.bed_peak_at(new, zone, SOUNDS, ASSETS, track, wind)
            self.assertLessEqual(after[zone]['max'], modelled_new + .3, '%s: the engine is not louder than the model' % zone)

    def test_the_ice_rolls_in_the_final_level_and_in_the_snow_the_snow_rolls(self):
        for name, seconds in (('after_frost_dry_lap', {'collapse': 1, 'fang': 4, 'valhalla': 1}), ('after_frost_dry_race', {'collapse': 2, 'fang': 5, 'valhalla': 1})):
            ice = self.runs[name]['ice']
            self.assertEqual(seconds, ice['swish_seconds_by_zone'], name)
            self.assertGreaterEqual(ice['swish_max_gain'], .9, name)
            self.assertLessEqual(ice['swish_max_gain'], 1.0, name)
        for name in ('before_frost_snow_lap', 'after_frost_snow_lap'):
            self.assertEqual((44, .97), (self.runs[name]['ice']['swish_seconds'], self.runs[name]['ice']['swish_max_gain']), '%s: in a snowfall the swish is the snow\'s, before and after' % name)

    def test_the_snow_asks_for_fewer_single_voices(self):
        self.assertEqual((12, 5), (self.runs['before_frost_snow_lap']['refusals']['final']['same_sound'], self.runs['after_frost_snow_lap']['refusals']['final']['same_sound']))
        for name in ('before_frost_snow_lap', 'after_frost_snow_lap'):
            self.assertEqual(0, self.refused(name), name)

    def test_nothing_leaks_nothing_clips(self):
        for name, run in self.runs.items():
            self.assertEqual(0, run['leaks']['rows_with_a_leak'], name)
            self.assertEqual(0, run['loop_balance']['unbalanced'], name)
            self.assertEqual(0, run['samples_at_full_scale'], name)
            self.assertEqual(0, run['script_errors'], name)


class ForgeBaselineEngine(unittest.TestCase):
    """S4-25, recorded in the real engine 1.14.1 (tests/fixtures/forge_engine_1_14_1.json): before = the profile and the code of HEAD b5b25e8. The runs after the change are in ForgeEngine (second commit of the package)."""

    def setUp(self):
        doc = json.loads(FIXTURE_FORGE.read_text())
        self.runs, self.before = doc['runs'], doc['before_profile']

    def test_the_fixture_was_recorded_from_the_profile_of_head(self):
        self.assertEqual(.25, self.before['zones']['cliff']['mw_factory_hum'])
        self.assertEqual(.6, self.before['zones']['forge']['mw_machinery_hard'])
        self.assertEqual(.3, self.before['zones']['tunnel']['mw_industrial_hum'])
        self.assertEqual(['mw_spark_zap'], self.before['accents']['climb'])
        self.assertIn('mw_steam_vent', self.before['accents']['forge'])
        self.assertNotIn('cue_free', self.before)
        for name in ('before_bed', 'before_lap', 'before_race', 'before_restart'):
            self.assertEqual('machine_reign', self.runs[name].get('track', 'machine_reign'), name)

    def test_the_forge_ran_out_of_voices_and_nothing_else_did(self):
        """24, 21 and 33 loop starts refused for lack of a voice per lap, all in the forge (and two in the tunnel in the race): the fire and the drone of the forge waited for a voice."""
        for name, expect in (('before_bed', 24), ('before_lap', 21), ('before_race', 33)):
            r = self.runs[name]['refusals']
            self.assertEqual(expect, r['final']['category_full'], name)
            self.assertEqual(0, r['final']['same_sound'] + r['final']['no_bank'] + r['final']['no_component'] + r['final']['paused'], name)
            zones = r['category_full_by_zone']
            self.assertGreaterEqual(zones['forge'], expect - 2, name)
            self.assertLessEqual(set(zones), {'forge', 'tunnel'}, name)
            self.assertEqual(8, self.runs[name]['ambience_voices_peak'], name + ': the category was full')
        self.assertIn('mw_fire_crackle', self.runs['before_bed']['refusals']['top'])
        self.assertEqual(0, self.runs['before_restart']['refusals']['final']['category_full'])

    def test_nothing_leaked_before_either(self):
        """A layer whose target is 0 never ran on 6 s after a zone change (250 rows over three runs), and started minus ended loops was the registry's count in every sample: the problem was the budget, not a leak."""
        rows = 0
        for name in ('before_bed', 'before_lap', 'before_race'):
            run = self.runs[name]
            self.assertEqual(0, run['leaks']['rows_with_a_leak'], name)
            self.assertEqual(0, run['loop_balance']['unbalanced'], name)
            rows += run['leaks']['rows_checked']
        self.assertGreaterEqual(rows, 240)

    def test_the_hazards_asked_for_cues_and_two_accents_were_the_hint_of_a_hazard(self):
        race = self.runs['before_race']
        self.assertEqual(107, race['cues']['requested_total'])
        for key in ('steam_vent_1:strike', 'steam_vent_1:telegraph', 'arc_climb:strike', 'hammer_1:telegraph', 'rockfall_1:extended'):
            self.assertIn(key, race['cues']['requested'], key)
        self.assertIsNone(race['cues']['started'], 'the build of that time could not say whether a voice came of a request')
        accents = race['accent_requests']
        self.assertGreaterEqual(accents.get('forge:mw_steam_vent', 0), 1, 'a steam accent in the zone of the steam jets')
        self.assertGreaterEqual(accents.get('climb:mw_spark_zap', 0), 1, 'a zap accent in the zone of the arc')

    def test_the_restart_run_before(self):
        restart = self.runs['before_restart']['restart']
        self.assertEqual(3, len(restart['retries']))
        for retry in restart['retries']:
            self.assertEqual((11, 4), (retry['voices'], retry['ambience_voices']))
        self.assertEqual(0, restart['stranded'])
        self.assertTrue(restart['pass'])

    def test_no_run_clips_and_none_has_a_script_error(self):
        for name, run in self.runs.items():
            self.assertEqual(0, run['samples_at_full_scale'], name)
            self.assertEqual(0, run['script_errors'], name)


class ForgeEngine(unittest.TestCase):
    """S4-25 and its follow-up in the real engine 1.14.1 (tests/fixtures/forge_engine_1_14_1.json): before_* = HEAD b5b25e8, after_bed = e52a201 (limit 8), after_lap/race/restart = HEAD 82c40c7 (limit 11). Dry:
    the lap and race probes cannot start with weather (pit/forecast.lua:40, session.seed is nil on the probe path), the rain stays a Lua measurement."""

    def setUp(self):
        doc = json.loads(FIXTURE_FORGE.read_text())
        self.runs = doc['runs']

    def refused(self, name):
        return self.runs[name]['refusals']['final']['category_full']

    def test_the_forge_does_not_run_out_of_voices_any_more(self):
        self.assertEqual([24, 21, 33], [self.refused(n) for n in ('before_bed', 'before_lap', 'before_race')])
        self.assertEqual(8, self.refused('after_bed'), 'S4-25 alone (the profile, the limit still 8): the Lua flight said 8 as well')
        self.assertEqual({'forge': 7, 'hammer': 1}, self.runs['after_bed']['refusals']['category_full_by_zone'])
        for name in ('after_lap', 'after_race', 'after_restart'):
            self.assertEqual(0, self.refused(name), name)
            self.assertEqual('none', self.runs[name]['refusals']['top'], name)

    def test_the_limit_of_eleven_is_used_and_not_exceeded(self):
        for name in ('after_lap', 'after_race'):
            self.assertEqual(9, self.runs[name]['ambience_voices_peak'], name)       # the profile's 7, a one-shot, the cue
        for name, run in self.runs.items():
            self.assertLessEqual(run.get('ambience_voices_peak', 0), 11, name)
            self.assertLessEqual(run['refusals']['voices_peak_sampled'], 33, name)

    def test_every_cue_of_the_hazards_starts(self):
        for name, total in (('after_bed', 71), ('after_lap', 71), ('after_race', 107)):
            cues = self.runs[name]['cues']
            self.assertEqual((total, total), (cues['requested_total'], cues['started_total']), name)
        for sound, (asked, started) in self.runs['after_race']['cues']['by_sound'].items():
            self.assertEqual(asked, started, sound)
        self.assertIsNone(self.runs['before_lap']['cues']['started_total'], 'the sixth field of AUDIO_CUE did not exist at b5b25e8: the Lua probe measured 104 of 184')

    def test_the_beds_moved_by_half_a_decibel_at_most_and_the_forge_is_the_louder(self):
        before, after = self.runs['before_bed']['zones'], self.runs['after_bed']['zones']
        deltas = {z: round(after[z]['lufs_median'] - before[z]['lufs_median'], 1) for z in before}
        self.assertLessEqual(max(abs(d) for d in deltas.values()), .5, deltas)
        self.assertEqual(.5, deltas['forge'], 'the fire and the drone that waited for a voice now run (the model said -0.26: it did not know about the refusals)')
        self.assertLess(after['forge']['lufs_median'], -35.5, 'still under the cap of the loudest bed (R1)')

    def test_nothing_leaks_nothing_clips_and_the_loops_balance(self):
        for name, run in self.runs.items():
            self.assertEqual(0, run['leaks']['rows_with_a_leak'], name)
            self.assertEqual(0, run['loop_balance']['unbalanced'], name)
            self.assertEqual(0, run['samples_at_full_scale'], name)
            self.assertEqual(0, run['script_errors'], name)

    def test_the_restart_is_what_it_was(self):
        for name in ('before_restart', 'after_restart'):
            restart = self.runs[name]['restart']
            self.assertEqual([(11, 4)] * 3, [(r['voices'], r['ambience_voices']) for r in restart['retries']], name)
            self.assertEqual(0, restart['stranded'], name)
            self.assertTrue(restart['pass'], name)


class WorldsFollowUpEngine(unittest.TestCase):
    """The follow-up of S4-25 on the four other metal worlds in the real engine (tests/fixtures/worlds_followup_engine_1_14_1.json, one dry flying lap each): before = e52a201, after = HEAD 82c40c7.
    cues.by_sound = [requested, started] per sound from the sixth field of AUDIO_CUE."""
    FREED = {'iron': ('spark_zap', 'steam_vent'), 'razorline': ('spark_zap', 'steam_vent'), 'cathedral': ('press_thud', 'steam_vent', 'structure_creak'), 'frostfire': ('spark_zap', 'structure_creak', 'press_thud')}

    def setUp(self):
        self.runs = json.loads(FIXTURE_WORLDS.read_text())['runs']

    def sounds(self, which, world):
        return self.runs['%s_%s_lap' % (which, world)]['cues']['by_sound']

    def test_the_freed_cues_start_every_time_and_did_not_before(self):
        swallowed = {}
        for world, names in self.FREED.items():
            for name in names:
                asked, started = self.sounds('after', world)[name]
                self.assertEqual(asked, started, '%s %s' % (world, name))
                before_asked, before_started = self.sounds('before', world)[name]
                self.assertEqual(asked, before_asked, 'the same lap asks for the same cues')
                swallowed[(world, name)] = before_asked - before_started
        self.assertEqual({('iron', 'spark_zap'): 7, ('iron', 'steam_vent'): 7, ('razorline', 'spark_zap'): 4, ('razorline', 'steam_vent'): 5, ('cathedral', 'press_thud'): 0,
                          ('cathedral', 'steam_vent'): 7, ('cathedral', 'structure_creak'): 3, ('frostfire', 'spark_zap'): 3, ('frostfire', 'structure_creak'): 6, ('frostfire', 'press_thud'): 0}, swallowed)

    def test_what_overlaps_itself_is_still_held_back(self):
        for world, name, asked, started in (('iron', 'structure_creak', 47, 10), ('iron', 'press_thud', 49, 37), ('razorline', 'structure_creak', 29, 6), ('razorline', 'press_thud', 28, 21), ('frostfire', 'steam_vent', 22, 6)):
            self.assertEqual([asked, started], self.sounds('after', world)[name], '%s %s' % (world, name))
            self.assertEqual(self.sounds('before', world)[name], self.sounds('after', world)[name], 'unchanged by the follow-up')

    def test_the_cathedral_and_frostfire_stopped_running_out_of_voices_in_the_dry_too(self):
        refused = lambda which, world: self.runs['%s_%s_lap' % (which, world)]['refusals']['final']['category_full']
        self.assertEqual((21, 0), (refused('before', 'cathedral'), refused('after', 'cathedral')))
        self.assertEqual((3, 0), (refused('before', 'frostfire'), refused('after', 'frostfire')))
        for world in ('iron', 'razorline'):
            self.assertEqual((0, 0), (refused('before', world), refused('after', world)))
        self.assertIn('category_full:mw_fire_crackle=13', self.runs['before_cathedral_lap']['refusals']['top'])

    def test_what_is_not_the_category_is_not_touched(self):
        """same_sound: a sound with one voice that an emitter still holds (the Cathedral's crowd_distant, Frostfire's crowd and furnace): the follow-up did not change it."""
        same = lambda which, world: self.runs['%s_%s_lap' % (which, world)]['refusals']['final']['same_sound']
        self.assertEqual((9, 9), (same('before', 'cathedral'), same('after', 'cathedral')))
        self.assertLessEqual(abs(same('before', 'frostfire') - same('after', 'frostfire')), 2)

    def test_nothing_leaks_nothing_clips_no_script_error(self):
        for name, run in self.runs.items():
            self.assertEqual(0, run['leaks']['rows_with_a_leak'], name)
            self.assertEqual(0, run['loop_balance']['unbalanced'], name)
            self.assertEqual(0, run['samples_at_full_scale'], name)
            self.assertEqual(0, run['script_errors'], name)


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
