"""S4-13: the camera-relative stereo model (game/core/audio/listener.lua): the Lua contracts under both interpreters, and the mono-downmix facts about the shipped assets.
No HRTF and no 3D audio engine is claimed anywhere: a pan, a distance gain, a small behind cue and a bounded Doppler hint."""
import json
import os
import shutil
import sys
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402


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


class ListenerModel(unittest.TestCase):
    def test_listener_contracts(self):
        code, output = run_lane('', 'tests.audio_listener')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO LISTENER PASS', output)

    def test_the_real_camera_recording(self):
        """60 s of the real chase camera and the rivals in earshot (Defold 1.14.1, Bullet): the pan is on the screen's side, the pan law of before S4-13 was mirrored."""
        code, output = run_lane('', 'tests.audio_listener_replay')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO LISTENER REPLAY PASS', output)
        self.assertIn('old pan mirrored on', output)

    def test_scripted_rivals_and_cameras_on_the_engine(self):
        code, output = run_lane('', 'tests.audio_spatial_engine')
        self.assertEqual(0, code, output[-1500:])
        self.assertIn('AUDIO SPATIAL ENGINE PASS', output)
        self.assertIn('21 checks', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        for module in ('tests.audio_listener', 'tests.audio_listener_replay'):
            code, output = run_lane('', module, 'luajit -joff')
            self.assertEqual(0, code, module + ': ' + output[-1500:])
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'tests.audio_spatial_engine', 'luajit -joff')
        self.assertEqual(0, code, output[-1500:])


class MonoDownmix(unittest.TestCase):
    """A pan only scales a channel; what could still cancel in a mono downmix is stereo content with opposite phase. The shipped sound effects are all mono; the music is ordinary stereo."""

    def test_every_shipped_effect_is_mono(self):
        data = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
        registry = data.get('sounds', data)
        assets = sorted({v['asset'] for v in registry.values() if isinstance(v, dict) and v.get('asset') and v.get('category') != 'music'})
        self.assertGreater(len(assets), 70)
        stereo = []
        for asset in assets:
            path = ROOT / asset.lstrip('/')
            self.assertTrue(path.exists(), asset)
            if sf.info(path).channels != 1:
                stereo.append(asset)
        self.assertEqual([], stereo, 'a stereo effect would have to be checked for phase cancellation (its pan acts as a balance, not a position)')

    def test_the_music_does_not_cancel_in_mono(self):
        files = sorted((ROOT / 'assets/audio/processed/music').glob('**/*.ogg'))
        self.assertGreater(len(files), 20)
        worst = 0.0
        for path in files:
            info = sf.info(path)
            if info.channels < 2:
                continue
            start = max(0, info.frames // 2 - 5 * info.samplerate)
            x, _ = sf.read(path, start=start, frames=10 * info.samplerate, always_2d=True)
            left, right = x[:, 0], x[:, 1]
            reference = np.sqrt(((left ** 2).mean() + (right ** 2).mean()) / 2)
            mono = np.sqrt((((left + right) / 2) ** 2).mean())
            loss = 20 * np.log10(max(mono, 1e-12) / max(reference, 1e-12))
            worst = min(worst, loss)
            self.assertGreater(loss, -3.0, f'{path.name}: the mono sum is {loss:.1f} dB below the stereo power (phase cancellation)')
        self.assertLess(worst, 0.0)


if __name__ == '__main__':
    unittest.main()
