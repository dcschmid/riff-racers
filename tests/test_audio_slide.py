"""S4-17: the drift loop follows how hard the tyres slide (game/core/audio/slide.lua, feedback.lua, weather.lua; tests/audio_slide.lua).

The Lua test runs in both interpreter lanes: the reference Lua (with real AI laps on all five tracks and the isolation of the simulation) and LuaJIT without JIT (the engine's interpreter, without the
real laps). What the Lua test pins: the model's rules, the real emitter on the real voice service (drift on and off, straight driving, a long drift, boost tiers, a flicker, a jump, wet and snow, co-op),
the tyre audio under braking pulses and a hand-brake drift, the weather following the slide, and the laps. The engine run (a full race with the AUDIO_DRIFT counters) is recorded in the fixture
tests/fixtures/slide_engine_1_14_1.json by tools/audio_pipeline/slide_race.py.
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
    source = lua_suite.PRELUDE + prefix + "package.path='./?.lua;'..package.path\nrequire 'tests.audio_slide'"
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


class SlideModel(unittest.TestCase):
    def test_rules_emitter_tyres_weather_and_real_laps(self):
        code, output = run_lane('')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO SLIDE PASS', output)
        self.assertIn('incl. real laps on all five tracks', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO SLIDE PASS', output)


class Wiring(unittest.TestCase):
    """The pieces the Lua test cannot see from inside: the numbers are the smoke's own, the debug line exists, the loop is a registered loop."""

    def test_the_drift_loop_is_a_registered_loop_that_slide_lua_drives(self):
        sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
        self.assertTrue(sounds['drift_loop']['loop'])
        feedback = (ROOT / 'game/core/audio/feedback.lua').read_text()
        self.assertIn('slide.keep(state.slide,running)', feedback)
        self.assertNotIn('driving and k.drifting', feedback, 'the drift loop is no longer a switch on the button')
        session = (ROOT / 'game/core/audio/session.lua').read_text()
        self.assertIn('AUDIO_DRIFT drifts=%d resumes=%d starts=%d level=%.2f tier=%.2f wet=%.2f', session)
        self.assertIn('feedback.step(state.feedback,session,dt,state.weather)', session)
        self.assertIn('weather_audio.step(state.weather,session,dt,state.feedback.surface,state.feedback.slide)', session)


class Reference(unittest.TestCase):
    """tools/audio_pipeline/drift_reference.py: the before/after listening files from a series of a lap (a synthetic series here: a hard drift, then a drift without a slide)."""

    def test_the_two_files_differ_where_the_emitters_differ_and_share_one_level(self):
        try:
            import numpy as np
            import soundfile as sf
            import drift_reference
        except ImportError:
            self.skipTest('numpy and soundfile are needed')
        columns = ['t', 'drifting', 'speed', 'slide', 'tier', 'old_gain', 'old_pitch', 'new_gain', 'new_pitch', 'skid_gain', 'skid_pitch']
        rows = []
        for i in range(60 * 8):
            t = i / 60
            on = 1 <= t < 6
            old = .7 if on else 0.0                                     # the switch: all at once
            new = (min(1, (t - 1) / .35) * .7 if on else max(0, .7 * np.exp(-(t - 6) / .16))) if t >= 1 else 0.0
            rows.append([t, int(on), 30, .1, 3, old, 1.18, new, 1.18, 0, .9])
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'series.csv'
            with open(source, 'w', newline='') as handle:
                writer = csv.writer(handle)
                writer.writerow(columns)
                writer.writerows(rows)
            self.assertEqual(0, drift_reference.main([str(source), folder, '--from', '0', '--to', '7']))
            report = json.loads((Path(folder) / 'drift-reference.json').read_text())
            old, new = sf.read(Path(folder) / 'drift-old.wav')[0], sf.read(Path(folder) / 'drift-new.wav')[0]
        self.assertGreater(report['old']['biggest_level_step_between_frames'], .6)
        self.assertLess(report['new']['biggest_level_step_between_frames'], .1)
        self.assertAlmostEqual(-3.0, max(report['old']['peak_dbfs'], report['new']['peak_dbfs']), delta=.2, msg='the louder file peaks at -3 dBFS, the other keeps its difference')
        self.assertEqual(len(old), len(new))
        quiet = slice(0, 40000)
        self.assertLess(float(np.abs(old[quiet]).max()), 1e-6)
        self.assertLess(float(np.abs(new[quiet]).max()), 1e-6)


class EngineRace(unittest.TestCase):
    """The recorded engine race (tools/audio_pipeline/slide_race.py record)."""
    FIXTURE = ROOT / 'tests/fixtures/slide_engine_1_14_1.json'

    def test_parse_reads_a_log(self):
        import slide_race
        log = ('DEBUG:SCRIPT: AUDIO_DRIFT drifts=3 resumes=1 starts=2 level=0.80 tier=2.00 wet=0.55 active=true loop=true\n'
               'DEBUG:SCRIPT: AUDIO_DEBUG speed=1 voice_failures=0 voice_audit=ok stale_callbacks=0 stop_unconfirmed=0 denied=0/0/141/0/0 mean_ms=0.2 p95_ms=1.00\n'
               'DEBUG:SCRIPT: AUDIO_DRIFT drifts=4 resumes=1 starts=2 level=0.00 tier=0.00 wet=1.00 active=false loop=false\n')
        got = slide_race.parse(log)
        self.assertEqual((4, 1, 2, 2, .55), (got['drifts'], got['resumes'], got['starts'], got['lines'], got['wet_factor_min']))
        self.assertEqual('ok', got['voice_audit'])
        self.assertEqual([], got['errors'])

    @unittest.skipUnless(FIXTURE.exists(), 'the engine race is not recorded yet')
    def test_the_recorded_race_has_real_drifts_and_no_restarts_or_errors(self):
        race = json.loads(self.FIXTURE.read_text())['race']
        self.assertGreaterEqual(race['drifts'], 20, 'three laps of AI drivers on Iron Chorus drift often')
        self.assertLessEqual(race['starts'], race['drifts'] - race['resumes'], 'no more voices than drifts, a flicker starts none')
        self.assertGreaterEqual(race['starts'], 1)
        self.assertEqual([], race['errors'])
        self.assertEqual('ok', race['voice_audit'])
        self.assertEqual(0, race['voice_failures'])
        self.assertEqual(0, race['stale_callbacks'])
        self.assertEqual(0, race['stop_unconfirmed'])
        self.assertEqual(0, race['playback']['clipped_samples'])
        self.assertLess(race['playback']['peak_db'], -6.0)


if __name__ == '__main__':
    unittest.main()
