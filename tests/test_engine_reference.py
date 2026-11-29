"""S4-11: the engine-only reference renderer (tools/audio_pipeline/engine_reference.py) is deterministic, bounded and shows the soft release of the formerly sudden steps."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_reference  # noqa: E402


class EngineReference(unittest.TestCase):
    def render(self, name, seconds=12, intro=1.5, engine=None):
        out = Path(tempfile.mkdtemp())
        argv = [str(out), '--name', name, '--seconds', str(seconds), '--intro', str(intro)]
        if engine:
            argv += ['--engine', str(engine)]
        info = engine_reference.main(argv)
        return out, info

    def test_deterministic_and_bounded(self):
        first, a = self.render('a')
        _, b = self.render('b')
        self.assertEqual(a['wav_sha256'], b['wav_sha256'], 'the same inputs must give the same file')
        self.assertLess(a['peak_dbfs'], -3, 'the engine alone stays well below full scale')
        self.assertGreater(a['rms_dbfs'], -60, 'and is not silent')
        self.assertGreaterEqual(a['pitch_min'], .92 - 1e-6)
        self.assertLess(a['pitch_max'], 1.8)
        controls = (first / 'engine-reference-a-controls.csv').read_text().splitlines()
        self.assertEqual(a['frames'], len(controls) - 1)

    def test_the_intro_rev_is_released_softly(self):
        _, with_intro = self.render('intro', seconds=6)
        self.assertLessEqual(with_intro['max_step_per_frame']['pitch'], .04, 'no pitch jump when the intro rev ends')
        # (the layer gains also move at the launch, when the gas goes down at 3 s: that is the profile's 80 ms throttle response, not the rev)
        self.assertEqual(0, with_intro['frames_with_pitch_step_over_0.04'])
        self.assertGreater(with_intro['pitch_max'], 1.3, 'the rev raised the pitch during the intro (base 0.92 + 0.42)')

    def test_an_engine_without_the_soft_release_is_caught(self):
        """Control run: the S4-11 behaviour is really what the numbers measure (a copy with the old one-frame rev drop)."""
        source = (ROOT / 'game/core/audio/engine.lua').read_text()
        marker = 'state.rev=rev>=held and rev or smooth(held,rev,step,.2)'
        self.assertIn(marker, source)
        broken = Path(tempfile.mkdtemp()) / 'engine_hard.lua'
        broken.write_text(source.replace(marker, 'state.rev=rev'))
        _, info = self.render('hard', seconds=6, engine=broken)
        self.assertGreater(info['max_step_per_frame']['pitch'], .3, 'a dropped rev is a pitch jump of about 0.42 in one frame')


if __name__ == '__main__':
    unittest.main()
