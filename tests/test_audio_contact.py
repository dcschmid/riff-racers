"""S4-19: collisions and wall contacts as the sound follows them (game/core/audio/contact.lua, rivals.lua, feedback.lua, session.lua; tests/audio_contact.lua).

The Lua test runs in both interpreter lanes: the reference Lua (with the AI field on two tracks, the real kart contact of the race and the isolation of the simulation) and LuaJIT without JIT (the engine's
interpreter, without the field). What it pins: the numbers are the Sprint-3 spark cue's own, the continuous strength, one knock per press whatever the contact id, two bodies at one instant, a rebound, the
cooldown and the escalation, the material of the wall (metal, stone, ice, props), kart against kart, the scrape loop, the real streams of the engine (tests/fixtures/audio_contact_engine_*.csv), the rivals
(the nearest two within 50 m, one budget with the landings), the real kart contact of race/contact.lua (sustained overlap, a sandwich, a bounce, a scrum of twelve karts) and the AI field.
The engine run (counters of the AUDIO_HITS line) is replayed on the same events by the Lua test: tests/fixtures/contact_engine_1_14_1.json holds what the engine printed.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import lua_suite  # noqa: E402
import contact_stream  # noqa: E402


def run_lane(prefix, interpreter=None):
    source = lua_suite.PRELUDE + prefix + "package.path='./?.lua;'..package.path\nrequire 'tests.audio_contact'"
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


class ContactModel(unittest.TestCase):
    def test_rules_emitter_streams_rivals_physics_and_field(self):
        code, output = run_lane('')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO CONTACT PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO CONTACT PASS', output)


class Wiring(unittest.TestCase):
    """What the Lua test cannot see from inside: the debug line, the session's calls, the registered sounds the module plays."""

    def test_the_session_and_the_registry_carry_it(self):
        sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
        for name in ('collision_light', 'collision_medium', 'collision_heavy', 'wall_stone_hit', 'wall_ice_hit'):
            self.assertFalse(sounds[name]['loop'], name)
            self.assertEqual(3, len(sounds[name]['variants']), name)
        self.assertTrue(sounds['scrape']['loop'])
        session = (ROOT / 'game/core/audio/session.lua').read_text()
        self.assertIn('contact.bind_rivals(session,near)', session)
        self.assertIn('air=air.new(session,near)', session)
        self.assertIn('state.crash.step(session.race.elapsed)', session)
        self.assertIn('AUDIO_HITS events=%d episodes=%d hits=%d walls=%d karts=%d props=%d stone=%d ice=%d deduped=%d held=%d escalated=%d scrapes=%d rivals events=%d hits=%d deduped=%d held=%d heard=%d budget_held=%d far=%d', session)
        self.assertIn('AUDIO_CONTACT %.3f,%s,%s,%s,%s,%.3f,%.3f,%s,%.2f,%s,%.3f,%.3f', session)
        self.assertIn('AUDIO_HITS2 events=%d episodes=%d hits=%d walls=%d karts=%d deduped=%d held=%d', session)
        self.assertIn('hazard_hit', session)
        self.assertIn('on_cue', session)
        feedback = (ROOT / 'game/core/audio/feedback.lua').read_text()
        self.assertIn('contact.new(id,mix,{style=contact.style_resolver(session,id)})', feedback)
        self.assertIn('contact.step(state.contacts,race.elapsed,step)', feedback)
        self.assertIn('if d.kind~="barrier" then contact.hit(state.contacts,d,session.race.elapsed)', feedback, 'the barrier twin of a press stays out: the wall is heard through wall_contact')
        contact = (ROOT / 'game/core/audio/contact.lua').read_text()
        self.assertIn('air").class_of(data.airtime,data.impact_speed)', contact, 'the landing class is still air.lua\'s')
        air = (ROOT / 'game/core/audio/air.lua').read_text()
        self.assertIn('rivals.cue(shared,state,id,sound,gain,scale)', air, 'the landings of the rivals go through the shared budget')

    def test_the_sprint3_numbers_the_sound_shares_exist(self):
        vfx = json.loads((ROOT / 'game/content/foundation/vfx.json').read_text())
        wall, scrape, kart = (vfx['profiles'][k] for k in ('collision_wall', 'wall_scrape', 'collision_kart'))
        self.assertEqual([2, 5, 10], [c['from'] for c in wall['classes']])
        self.assertEqual((0.12, 0.25), (wall['gap'], wall['cooldown']))
        self.assertEqual((0.12, 0.25), (kart['gap'], kart['cooldown']))
        self.assertEqual([4, 10], [c['from'] for c in scrape['classes']])
        self.assertEqual(0.12, scrape['gap'])
        self.assertEqual({'metal', 'rail', 'heavy', 'stone', 'ice'}, set(vfx['sparks']['walls']['styles']))

    def test_no_word_the_sprint3_guards_forbid(self):
        for name in ('contact.lua', 'rivals.lua', 'air.lua', 'feedback.lua', 'session.lua'):
            text = (ROOT / 'game/core/audio' / name).read_text()
            self.assertNotIn('puff', text, name)
            self.assertNotIn('relevance', text, name)


class Streams(unittest.TestCase):
    """tools/audio_pipeline/contact_stream.py on a small synthetic log."""

    LOG = '\n'.join([
        'DEBUG:SCRIPT: AUDIO_CONTACT 2.150,wall_contact,1,barrier,hash: [/circuit/wall605],2.150,15.300,-,17.20,393,-0.2,-0.9',
        'DEBUG:SCRIPT: AUDIO_CONTACT 2.150,significant_collision,1,barrier,-,2.150,0.000,-,17.20,393,-0.2,-0.9',
        'DEBUG:SCRIPT: AUDIO_CONTACT 2.167,wall_contact,1,barrier,hash: [/circuit/landmark_start_gantry_1_solid2],1.100,15.000,-,17.00,393,0.0,1.0',
        'DEBUG:SCRIPT: AUDIO_CONTACT 6.000,significant_collision,3,kart,kart:3:4,6.500,0.000,4,24.00,40,0.0,0.0',
        'DEBUG:SCRIPT: AUDIO_CONTACT 6.000,significant_collision,4,kart,kart:3:4,6.500,0.000,3,23.00,40,0.0,0.0',
        'DEBUG:SCRIPT: AUDIO_DEBUG not a contact line',
        'DEBUG:SCRIPT: AUDIO_CONTACT 7.0,broken line',
    ])

    def test_cut_and_stats(self):
        with tempfile.TemporaryDirectory() as folder:
            log, out = Path(folder) / 'engine.log', Path(folder) / 'out.csv'
            log.write_text(self.LOG)
            self.assertEqual(0, contact_stream.main(['cut', str(log), str(out)]))
            rows = contact_stream.read_csv(out)
            self.assertEqual(5, len(rows), 'a line of another kind and a broken line are left out')
            self.assertEqual(['wall605', 'landmark_start_gantry_1_solid2', 'kart:3:4'], [r['contact'] for r in rows if r['event'] == 'w' or r['kind'] == 'k'][:3])
            self.assertEqual('-', rows[1]['contact'], 'the barrier twin of a press has no contact id')
            episodes = contact_stream.episodes(rows)
            self.assertEqual({1}, set(episodes))
            self.assertEqual(1, len(episodes[1]))
            self.assertEqual(2, episodes[1][0]['n'])
            self.assertEqual(0, contact_stream.main(['cut', str(log), str(Path(folder) / 'late.csv'), '--from', '5']))
            self.assertEqual(2, len(contact_stream.read_csv(Path(folder) / 'late.csv')))

    def test_the_fixtures_are_the_streams_the_test_replays(self):
        for name, presses in (('cathedral_cross', 6), ('frostfire_cross', 6), ('iron_graze', 7), ('iron_race', 1)):
            rows = contact_stream.read_csv(ROOT / ('tests/fixtures/audio_contact_engine_%s.csv' % name))
            self.assertGreater(len(rows), 700, name)
            self.assertEqual(presses, len(contact_stream.episodes(rows)[1]), name)


class Reference(unittest.TestCase):
    """tools/audio_pipeline/contact_reference.py with a small synthetic dump: a press the old rule answers twice (two ids) and the new model once, and the demo of the materials."""

    def test_the_two_files_of_a_pair_share_one_level_and_differ_where_the_emitters_differ(self):
        try:
            import numpy as np
            import soundfile as sf
            import contact_reference
        except ImportError:
            self.skipTest('numpy and soundfile are needed')
        head = ['t', 'which', 'kind', 'sound', 'gain', 'pitch', 'level']
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            rows = [[1.0, 'old', 'clank', 'collision_medium', .78, 1, 0], [1.05, 'old', 'clank', 'collision_light', .5, 1, 0], [1.0, 'new', 'clank', 'collision_medium', .85, .95, 0]]
            for i in range(240):
                t = i / 60
                active = 1.0 <= t < 2.0
                rows.append(['%.4f' % t, 'old', 'scrape', '', 0, 1, .6 if active else 0])
                rows.append(['%.4f' % t, 'new', 'scrape', '', 0, 1.05, min(.6, .6 * (t - 1) / .15) if t < 2.0 else max(0.0, .6 * (1 - (t - 2) / .2)) if t >= 1.0 else 0])
            (folder / 'press.csv').write_text('\n'.join([','.join(head)] + [','.join(str(v) for v in r) for r in rows]))
            demo = [[0, 'metal_wall_6', 'clank', 'collision_medium', .7, 1.0, 0], [1.2, 'stone_wall_6', 'clank', 'wall_stone_hit', .7, 1.0, 0], [2.4, 'metal_kart_6', 'clank', 'collision_medium', .63, 1.14, 0]]
            (folder / 'demo.csv').write_text('\n'.join([','.join(head)] + [','.join(str(v) for v in r) for r in demo]))
            self.assertEqual(0, contact_reference.main([str(folder)]))
            report = json.loads((folder / 'contact-reference.json').read_text())
            old, new = sf.read(folder / 'press-old.wav')[0], sf.read(folder / 'press-new.wav')[0]
            self.assertEqual(len(old), len(new))
            self.assertTrue((folder / 'demo.wav').exists())
        self.assertEqual(2, report['press']['old']['clanks'])
        self.assertEqual(1, report['press']['new']['clanks'])
        self.assertGreater(report['press']['old']['biggest_scrape_step_between_frames'], report['press']['new']['biggest_scrape_step_between_frames'] * 3)
        self.assertAlmostEqual(-3.0, max(report['press']['old']['peak_dbfs'], report['press']['new']['peak_dbfs']), delta=.2)
        self.assertEqual(3, report['demo']['clanks'])


class EngineProbe(unittest.TestCase):
    """The contact probe in the real engine (tests/fixtures/contact_probe_engine_1_14_1.json, recorded by tools/audio_pipeline/contact_probe_run.py from game/main/contact_probe.lua)."""

    @classmethod
    def setUpClass(cls):
        cls.runs = json.loads((ROOT / 'tests/fixtures/contact_probe_engine_1_14_1.json').read_text())['runs']

    def test_real_rams_a_crash_from_behind_and_two_silent_rubs(self):
        c = self.runs['karts']['counters']
        self.assertEqual('solo', c['session'])
        self.assertEqual(['233', '6', '4', '2'], [c['player_events'], c['player_hits'], c['player_karts'], c['player_walls']])
        self.assertEqual(['0', '0', '1', '6'], [c['player_held'], c['player_deduped'], c['player_escalated'], c['player_episodes']])
        self.assertEqual([3.4, 5.8, 11.4, 20.4], self.runs['karts']['kart_impacts'])

    def test_a_real_coop_race_every_human_has_its_own_emitter(self):
        c = self.runs['coop']['counters']
        self.assertEqual('coop', c['session'])
        self.assertEqual(['1', '1', '1'], [c['player_events'], c['player_hits'], c['player_karts']])
        self.assertEqual(['1', '1', '1'], [c['player2_events'], c['player2_hits'], c['player2_karts']])
        self.assertEqual('0', c['rival_hits'], 'a collision with a human kart is not a rival cue')

    def test_a_hazard_hit_sounds_through_the_ambience_and_adds_no_impact(self):
        run = self.runs['hazard']
        hits, cues = run['hazard_hits'], [c for c in run['cues'] if c['stage'] == 'extended' and c['hazard'] == 'core_press_a1']
        self.assertEqual(3, len(hits))
        for hit in hits:
            thud = [c for c in cues if 0 <= c['t'] - hit['t'] <= 0.15]
            self.assertEqual(1, len(thud), hit)
            self.assertEqual('mw_press_thud', thud[0]['sound'])
            self.assertGreater(thud[0]['gain'], 0.5)
        c = run['counters']
        self.assertEqual(['0', '0', '0'], [c['player_events'], c['player_hits'], c['rival_events']], 'a hazard hit sends no contact event: contact.lua plays nothing of its own')


if __name__ == '__main__':
    unittest.main()
