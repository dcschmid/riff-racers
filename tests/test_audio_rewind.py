"""Named exception S4-E4: the sounds of the Riff Rewind playback (game/core/rewind/audio.lua) use the race's models for the drift loop, the flight loop and the landing
(game/core/audio/slide.lua, game/core/audio/air.lua). The Lua test (tests/audio_rewind.lua) runs in both interpreter lanes: the reference Lua and LuaJIT without JIT (the engine's interpreter)."""
import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402


def run_lane(prefix, interpreter=None):
    source = lua_suite.PRELUDE + prefix + "package.path='./?.lua;'..package.path\nrequire 'tests.audio_rewind'"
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


class RewindSounds(unittest.TestCase):
    def test_reference_lua(self):
        code, output = run_lane('')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO REWIND PASS', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO REWIND PASS', output)

    def test_the_change_is_the_three_sounds_and_nothing_else(self):
        source = (ROOT / 'game/core/rewind/audio.lua').read_text()
        self.assertIn('require "game.core.audio.slide"', source)
        self.assertIn('require "game.core.audio.air"', source)
        self.assertNotIn('"landing_medium",{gain=.4}', source, 'the one landing for every touch-down is gone')
        # what the file did before and still does: the engine layers, the pit service, the cue of a clip, the stop
        for kept in ('engine.step(state.engine,p.scene,dt)', 'require("game.core.audio.pit").step(state,p.scene)', 'collision="collision_medium"', 'function M.stop()'):
            self.assertIn(kept, source)


if __name__ == '__main__':
    unittest.main()
