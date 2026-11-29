"""S4-10: the read-only driving-state adapter (game/core/audio/drive_state.lua), run through the project's Lua runner: pure contracts, a real lap with a gameplay diff, a recorded fixture.
The second lane runs the same file under LuaJIT (the VM of the Defold engine) without the slow real-lap section."""
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402


def run_lane(prefix, interpreter=None, module='tests.audio_drive_state'):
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


class DriveStateAdapter(unittest.TestCase):
    def test_reference_lane_with_the_real_lap_and_the_gameplay_diff(self):
        code, output = run_lane('')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO DRIVE STATE PASS', output)
        self.assertIn('a real lap', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_engine_vm_lane_without_the_slow_section(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'luajit -joff')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO DRIVE STATE PASS', output)

    def test_engine_reads_through_the_adapter_and_survives_damaged_karts(self):
        """engine.lua: the sound is bit-identical with and without the snapshot on a real lap, and no damaged input raises."""
        code, output = run_lane('', module='tests.audio_engine_inputs')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO ENGINE INPUTS PASS', output)
        self.assertIn('bit-identical sound on', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_engine_inputs_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'luajit -joff', 'tests.audio_engine_inputs')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO ENGINE INPUTS PASS', output)

    def test_engine_loop_lifecycle(self):
        """S4-11: loops start once, pause/resume/restart/co-op, counters, soft release of the sudden things, no gap between the layers (real audio service, counting natives)."""
        code, output = run_lane('', module='tests.audio_engine_lifecycle')
        self.assertEqual(0, code, output[-2000:])
        self.assertIn('AUDIO ENGINE LIFECYCLE PASS', output)
        self.assertIn('real-session lifecycle', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_engine_loop_lifecycle_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'luajit -joff', 'tests.audio_engine_lifecycle')
        self.assertEqual(0, code, output[-2000:])
        self.assertIn('AUDIO ENGINE LIFECYCLE PASS', output)

    def test_engine_curves_against_the_recorded_driving_data(self):
        """S4-12: asymmetric gas, over-speed pitch, ranges and clipping headroom, speed noise at the thresholds (pure engine.parameters)."""
        code, output = run_lane('', module='tests.audio_engine_curves')
        self.assertEqual(0, code, output[-2000:])
        self.assertIn('AUDIO ENGINE CURVES PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_engine_curves_under_the_engine_vm(self):
        code, output = run_lane('', 'luajit -joff', 'tests.audio_engine_curves')
        self.assertEqual(0, code, output[-2000:])
        self.assertIn('AUDIO ENGINE CURVES PASS', output)

    def test_the_adapter_never_writes_to_gameplay(self):
        """Static guard next to the runtime proof in the Lua test (a kart whose every assignment raises): no assignment through `kart`, `session` or `race`, and no require."""
        import re
        source = '\n'.join(line.split('--')[0] for line in (ROOT / 'game/core/audio/drive_state.lua').read_text().splitlines())
        self.assertIsNone(re.search(r'\brequire\b', source), 'the adapter requires nothing')
        self.assertEqual([], re.findall(r'\b(?:kart|session|race)(?:\.[A-Za-z_]+|\[[^\]]+\])+\s*=(?!=)', source), 'no assignment through a gameplay table')
        self.assertEqual([], re.findall(r'\b(?:rawset|setmetatable|os\.|io\.|socket|sound\.|go\.|msg\.)', source), 'no engine, file or metatable access')

    def test_the_fixture_is_the_recording_of_a_real_lap(self):
        text = (ROOT / 'tests/fixtures/audio_drive_state_iron_chorus.csv').read_text()
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith('# S4-10 recorded fixture'))
        self.assertIn('finished=true', lines[1])
        self.assertGreater(len(lines), 1500)

    def test_the_real_engine_fixtures_are_recordings_of_the_engine(self):
        for name, minimum in (('audio_drive_state_engine_iron_chorus.csv', 1700), ('audio_drive_state_engine_wallhit.csv', 150)):
            lines = (ROOT / 'tests/fixtures' / name).read_text().splitlines()
            self.assertIn('real engine', lines[0], name)
            self.assertIn('Bullet 3D', lines[0], name)
            self.assertTrue(lines[1].startswith('# expect rows='), name)
            self.assertEqual(f'# expect rows={len(lines) - 3}', lines[1].split(' drift_start')[0], name)
            self.assertGreater(len(lines) - 3, minimum, name)
            self.assertEqual(21, len(lines[3].split(',')), name)


if __name__ == '__main__':
    unittest.main()
