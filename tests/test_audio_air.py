"""S4-18: jumps, flight and landings as the sound follows them (game/core/audio/air.lua, feedback.lua, session.lua; tests/audio_air.lua).

The Lua test runs in both interpreter lanes: the reference Lua (with real AI laps, the AI field on two tracks and the isolation of the simulation) and LuaJIT without JIT (the engine's interpreter,
without the real laps). What it pins: the numbers are the Sprint-3 cue's own, the floor of a landing, the continuous gain, the quiet gap and the episode of a rough patch, the real emitter on the
real voice service (small and large landings, an edge hop, rapid contact, several jumps in a row, the flight loop), the rivals, the real kart physics on a washboard and on a ramp, the laps and the field.
The engine run (a full race with the AUDIO_AIR counters) is recorded in tests/fixtures/air_engine_1_14_1.json by tools/audio_pipeline/slide_race.py (`record-air`).
"""
import csv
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


def run_lane(prefix, interpreter=None):
    source = lua_suite.PRELUDE + prefix + "package.path='./?.lua;'..package.path\nrequire 'tests.audio_air'"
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


class AirModel(unittest.TestCase):
    def test_rules_emitter_rivals_physics_laps_and_field(self):
        code, output = run_lane('')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO AIR PASS', output)
        self.assertIn('incl. real laps, the AI field', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO AIR PASS', output)


class Wiring(unittest.TestCase):
    """What the Lua test cannot see from inside: the debug line, the session's calls, the registered sounds the module plays."""

    def test_the_session_and_the_registry_carry_it(self):
        sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
        for name in ('jump', 'landing_light', 'landing_medium', 'landing_heavy'):
            self.assertFalse(sounds[name]['loop'], name)
        self.assertTrue(sounds['airtime']['loop'])
        session = (ROOT / 'game/core/audio/session.lua').read_text()
        self.assertIn('air=air.new(session,near)', session)
        self.assertIn('AUDIO_AIR takeoffs=%d landings=%d dropped=%d debounced=%d flights=%d level=%.2f rivals heard=%d held=%d far=%d accents=%d splashes=%d', session)
        feedback = (ROOT / 'game/core/audio/feedback.lua').read_text()
        self.assertIn('air.landing(state.air,id,d.airtime,d.impact_speed,session.race.elapsed)', feedback)
        self.assertIn('air.flight_step(state.flight,step,k,driving)', feedback)
        self.assertNotIn('weight=="heavy" and 1 or weight=="medium" and .75 or .5', feedback, 'the three fixed gains are gone')
        contact = (ROOT / 'game/core/audio/contact.lua').read_text()
        self.assertIn('air").class_of(data.airtime,data.impact_speed)', contact, 'one rule for the class of a landing')

    def test_the_sprint3_numbers_the_sound_shares_exist(self):
        vfx = json.loads((ROOT / 'game/content/foundation/vfx.json').read_text())
        landing = vfx['profiles']['landing']
        self.assertEqual({'airtime': 0.08, 'impact_speed': 2}, landing['floor'])
        self.assertEqual(0.3, landing['cooldown'])
        self.assertEqual(0.5, vfx['profiles']['jump_takeoff']['cooldown'])
        self.assertEqual((3.0, 15.0, 0.55), (vfx['jumps']['landing']['impact_from'], vfx['jumps']['landing']['impact_full'], vfx['jumps']['landing']['floor']))


class Reference(unittest.TestCase):
    """tools/audio_pipeline/air_reference.py with small synthetic series: a flight of 1.2 s with a take-off and a heavy landing, and a washboard of ten landings."""

    def test_the_two_files_of_a_pair_share_one_level_and_differ_where_the_emitters_differ(self):
        try:
            import numpy as np
            import soundfile as sf
            import air_reference
        except ImportError:
            self.skipTest('numpy and soundfile are needed')
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            with open(folder / 'ramp.csv', 'w', newline='') as handle:
                writer = csv.writer(handle)
                writer.writerow(['t', 'airtime', 'grounded', 'speed', 'new_flight', 'old_flight', 'jump_new', 'jump_old', 'landing_new', 'landing_old', 'landing_sound_new', 'landing_sound_old'])
                level = 0.0
                for i in range(240):
                    t = i / 60
                    flying = 1 <= t < 2.2
                    air = t - 1 if flying else 0
                    old = min(.7, air * .3) if air > .4 else 0
                    level += (old - level) * (1 - np.exp(-(1 / 60) / (.15 if old > level else .06)))      # the new emitter: it swells and dies away
                    new = level
                    writer.writerow(['%.4f' % t, air, 0 if flying else 1, 25, new, old, 1.0 if i == 60 else 0, 1 if i == 60 else 0, .83 if i == 132 else 0, 0, 'landing_heavy' if i == 132 else '', ''])
            with open(folder / 'washboard.csv', 'w', newline='') as handle:
                writer = csv.writer(handle)
                writer.writerow(['t', 'which', 'sound', 'gain'])
                for i in range(10):
                    writer.writerow(['%.4f' % (1 + i * .2), 'old', 'landing_light', .5])
                writer.writerow(['1.0000', 'new', 'landing_light', .35])
            self.assertEqual(0, air_reference.main([str(folder), '--from', '0', '--to', '4']))
            report = json.loads((folder / 'air-reference.json').read_text())
            ramp_old, ramp_new = sf.read(folder / 'ramp-old.wav')[0], sf.read(folder / 'ramp-new.wav')[0]
            self.assertEqual(len(ramp_old), len(ramp_new))
        self.assertEqual(10, report['washboard']['old']['cues'])
        self.assertEqual(1, report['washboard']['new']['cues'])
        self.assertGreater(report['ramp']['old']['biggest_flight_step_between_frames'], report['ramp']['new']['biggest_flight_step_between_frames'] * 3)
        self.assertAlmostEqual(-3.0, max(report['ramp']['old']['peak_dbfs'], report['ramp']['new']['peak_dbfs']), delta=.2)
        self.assertEqual(2, report['ramp']['old']['cues'])


class EngineRace(unittest.TestCase):
    FIXTURE = ROOT / 'tests/fixtures/air_engine_1_14_1.json'

    def test_parse_reads_a_log(self):
        import slide_race
        log = ('DEBUG:SCRIPT: AUDIO_AIR takeoffs=1 landings=1 dropped=0 debounced=0 flights=1 level=0.00 rivals heard=2 held=1 far=5\n'
               'DEBUG:SCRIPT: AUDIO_AIR takeoffs=4 landings=3 dropped=1 debounced=2 flights=4 level=0.00 rivals heard=9 held=3 far=40 accents=2 splashes=1\n')
        got = slide_race.parse_air(log)
        self.assertEqual((4, 3, 1, 2, 4, 9, 3, 40, 2, 2, 1), (got['takeoffs'], got['landings'], got['dropped'], got['debounced'], got['flights'], got['rivals_heard'], got['rivals_held'], got['rivals_far'], got['lines'], got['accents'], got['splashes']))

    @unittest.skipUnless(FIXTURE.exists(), 'the engine race is not recorded yet')
    def test_the_recorded_race_has_one_landing_per_jump_and_no_errors(self):
        race = json.loads(self.FIXTURE.read_text())['race']
        self.assertGreaterEqual(race['takeoffs'], 3, 'three laps of AI drivers on Iron Chorus take the ramp')
        self.assertEqual(race['takeoffs'], race['landings'], 'one landing for every jump')
        self.assertEqual(race['takeoffs'], race['flights'], 'one flight loop for every jump')
        self.assertEqual(0, race['debounced'])
        self.assertEqual([], race['errors'])
        self.assertEqual('ok', race['voice_audit'])
        self.assertEqual(0, race['voice_failures'])
        self.assertEqual(0, race['playback']['clipped_samples'])


if __name__ == '__main__':
    unittest.main()
