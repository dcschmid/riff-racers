"""S4-39: a voice is told its gain, pan and speed only when they change (game/core/audio/service.lua), and the pit audio step does its per-frame work only in frames in which a crew is at work
(game/core/audio/pit.lua). The Lua suite runs on both interpreters; the rest is the shape of the code: the cache lives on the voice handle, the fallback path is untouched, the only writers
of a voice's gain, pan and speed are the three cached setters."""
import os
import re
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402

SERVICE = (ROOT / 'game/core/audio/service.lua').read_text()
PIT = (ROOT / 'game/core/audio/pit.lua').read_text()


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
    def test_the_suite_runs(self):
        code, output = run_lane('tests.audio_redundant_calls')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO REDUNDANT CALLS PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_the_suite_under_the_engine_vm(self):
        code, output = run_lane('tests.audio_redundant_calls', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO REDUNDANT CALLS PASS', output)


class Shape(unittest.TestCase):
    def test_the_native_gain_pan_and_speed_calls_are_made_in_one_place_each(self):
        code = code_of(SERVICE)
        self.assertEqual(1, len(re.findall(r'sound\.set_gain\(', code)))
        self.assertEqual(1, len(re.findall(r'sound\.set_pan\(', code)))
        self.assertEqual(2, len(re.findall(r'go\.set\(h\.url,"speed"', code)))          # at the start of a controlled voice and in set_loop_pitch
        for other in (ROOT / 'game/core/audio').glob('*.lua'):
            if other.name == 'service.lua':
                continue
            text = code_of(other.read_text())
            self.assertNotRegex(text, r'sound\.set_(gain|pan)\(', other.name + ' bypasses the cache')

    def test_the_cache_is_on_the_handle_and_the_fallback_is_untouched(self):
        code = code_of(SERVICE)
        for field in ('applied_gain', 'applied_pan', 'applied_pitch', 'play_opts'):
            self.assertIn('h.' + field, code)
        self.assertIn('else go.set(h.url,"gain",g) end', code)
        self.assertIn('else go.set(h.url,"pan",pan) end', code)

    def test_the_pit_step_works_out_the_picture_only_when_a_crew_is_at_work(self):
        code = code_of(PIT)
        step = code[code.index('function M.step(state,session)'):]
        self.assertNotIn('local visible=M.visible(session)', step)
        self.assertIn('visible=visible or M.visible(session)', step)
        self.assertIn('table.sort(pending,by_priority)', step)
        self.assertNotIn('rec.fired={} end\n', step.replace('rec.fired={} end end', ''))


if __name__ == '__main__':
    unittest.main()
