"""S4-14: the native voice API protocol of the real Defold 1.14.1 engine (game/main/voice_probe.lua, tools/audio_pipeline/voice_protocol.py) and the Lua voice lifecycle contracts.
The fixture holds the numbers MEASURED in the real engine (levels of the left and right channel per phase, the free sound instances, the callbacks); the judgement of those numbers is code,
so a change of the expectations or a regression of a measured behaviour shows here."""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402
import voice_protocol  # noqa: E402

FIXTURE = ROOT / 'tests/fixtures/voice_protocol_engine_1_14_1.json'


def run_lane(prefix, module, interpreter=None):
    source = lua_suite.PRELUDE + prefix + "package.path='./?.lua;'..package.path\nrequire '" + module + "'"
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


class VoiceLifecycle(unittest.TestCase):
    def test_registry_contracts(self):
        code, output = run_lane('', 'tests.audio_voice_lifecycle')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO VOICE LIFECYCLE PASS', output)
        self.assertIn('rival loops through a reload on a real session', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'tests.audio_voice_lifecycle', 'luajit -joff')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO VOICE LIFECYCLE PASS', output)


class HazardCues(unittest.TestCase):
    """S4-14 follow-up: the cues of the timed hazards come from a bank that is attached in the world that has the hazard (the presses of Iron Chorus were requested from the bank of another world and stayed silent)."""

    def test_every_track_resolves_its_cues_and_a_real_lap_is_audible(self):
        code, output = run_lane('', 'tests.audio_hazard_cues')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO HAZARD CUES PASS', output)
        self.assertIn('incl. a real lap on Iron Chorus', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'tests.audio_hazard_cues', 'luajit -joff')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO HAZARD CUES PASS', output)


class RestartFromThePauseMenu(unittest.TestCase):
    """The scenario that found the leak: the race is paused and restarted from the pause menu three times in the REAL engine (solo, co-op), free sound instances counted after each restart."""

    def setUp(self):
        self.runs = json.loads((ROOT / 'tests/fixtures/voice_restart_engine_1_14_1.json').read_text())['runs']

    def test_solo_and_coop_restarts_strand_nothing(self):
        for key, mode in (('solo_fixed', 'solo'), ('coop_fixed', 'coop')):
            checks = voice_protocol.judge_restart(self.runs[key], mode)
            self.assertEqual([], [c for c in checks if not c['ok']], key)
            self.assertEqual(5, len(checks))

    def test_the_state_before_the_fix_is_caught(self):
        """Without the resume-before-stop line every restart strands 8 to 10 instances: 26 of 48 after three restarts (free 38 -> 14), every stop unanswered."""
        run = self.runs['solo_without_the_fix']
        failed = [c['check'] for c in voice_protocol.judge_restart(run, 'solo') if not c['ok']]
        self.assertEqual(2, len(failed), failed)
        self.assertEqual(26, run['summary']['stranded'])
        self.assertEqual([38, 30, 22, 14], [m['free'] for m in run['measures']])

    def test_a_co_op_restart_is_a_co_op_race(self):
        self.assertEqual({'coop'}, {m['mode'] for m in self.runs['coop_fixed']['measures']})
        self.assertGreater(self.runs['coop_fixed']['measures'][0]['registry'], self.runs['solo_fixed']['measures'][0]['registry'], 'two human engines are more voices than one')


class RealEngineProtocol(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(FIXTURE.read_text())

    def test_the_measured_numbers_meet_every_expectation(self):
        checks = voice_protocol.judge(self.result)
        failed = [c for c in checks if not c['ok']]
        self.assertEqual([], failed, failed)
        self.assertEqual(20, len(checks))

    def test_a_regression_of_each_measured_behaviour_is_caught(self):
        def flip(path, value, expect):
            data = copy.deepcopy(self.result)
            target = data
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            failures = [c['check'] for c in voice_protocol.judge(data) if not c['ok']]
            self.assertTrue(any(expect in f for f in failures), f'{path} -> {value}: expected a failed check containing "{expect}", got {failures}')
        flip(['phases', 'p2_a_pervoice_gain'], [-26.4, -26.0], 'changes A')                # a per-voice gain that does nothing
        flip(['phases', 'p2_a_pervoice_gain'], [-40.4, -40.0], 'leaves B alone')           # ... that also moves the other voice
        flip(['phases', 'p3_b_pervoice_pan_left'], [-24.9, -30.0], 'silent')               # a per-voice pan that does not move
        flip(['phases', 'p5_a_stopped_by_id'], [-120.0, -120.0], 'same component keeps playing')   # a stop that kills the neighbour too
        flip(['ladder', 'pervoice_.2'], [-30.0, -120.0], 'absolute')                       # per-voice gain not equal to the component's
        flip(['phases', 'service_reloaded_silence'], [-50.0, -50.0], 'hangs on')           # a reload that leaves loops running
        flip(['phases', 'service_b_four_rivals_again'], [-26.0, -27.0], 'doubled')         # a reload that doubles the loops
        for i, line in enumerate(self.result['api']):
            if line.startswith('FLOOD_RESULT'):
                data = copy.deepcopy(self.result)
                data['api'][i] = line.replace('free_instances_after=45', 'free_instances_after=38')
                failures = [c['check'] for c in voice_protocol.judge(data) if not c['ok']]
                self.assertTrue(any('paused bank gives every sound instance back' in f for f in failures), failures)       # the leak of releasing a paused bank

    def test_the_protocol_lines_hold_the_api_facts(self):
        text = '\n'.join(self.result['api'])
        self.assertIn('version=1.14.1', text)
        self.assertIn('play=function stop=function pause=function set_gain=function set_pan=function', text)
        self.assertIn('FLOOD numeric=60 none=0', text)        # sound.play returned an id for all 60 plays, also for the ones the engine could not play (it logged an error)
        self.assertIn('stop(A,{play_id=A}) ok=true', text)
        self.assertIn('message=sound_stopped play_id=', text)
        self.assertIn('message=sound_done play_id=', text)
        self.assertIn("bad type stop(A,{play_id='x'}) ok=false", text)       # the one thing that raises: a wrong type

    def test_marks_and_levels_come_out_of_a_recording(self):
        """The reading of a log and a stereo file: a tone on the left channel after silence is found as the onset, levels are per channel."""
        with tempfile.TemporaryDirectory() as folder:
            rate = 44100
            t = np.arange(int(rate * 1.5)) / rate
            tone = .1 * np.sin(2 * np.pi * 220 * t)
            audio = np.zeros((int(rate * 3), 2))
            audio[int(rate * 1.0):int(rate * 2.5), 0] = tone
            audio[int(rate * 1.0):int(rate * 2.5), 1] = tone * .1
            wav = Path(folder) / 'x.wav'
            sf.write(wav, audio, rate)
            log = Path(folder) / 'x.log'
            log.write_text('DEBUG:SCRIPT: VOICE_MARK name=start t=1.000\nDEBUG:SCRIPT: VOICE_MARK name=stop t=2.500\n')
            marks = voice_protocol.parse_marks(log)
            self.assertEqual({'start': 1.0, 'stop': 2.5}, marks)
            rec = voice_protocol.Recording(wav)
            self.assertAlmostEqual(1.0, rec.onset(), delta=.1)
            left, right = rec.level(1.2, 2.2)
            self.assertAlmostEqual(20 * np.log10(.1 / np.sqrt(2)), left, delta=.3)
            self.assertAlmostEqual(left - 20, right, delta=.3)


if __name__ == '__main__':
    unittest.main()
