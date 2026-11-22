"""Sprint 4 / S4-04: tools/audio_pipeline/gaf_smoke.py (the one opt-in tool that starts a GPU job).
  * it refuses to start when VRAM is short, when a GAF generator already runs or when nvidia-smi does not answer, and says why;
  * it starts exactly one `gaf music` job and never an sfx (Stable Audio 3) job: that chain is REVIEW until the Stability registration is confirmed;
  * the check comes before the job; the output stays in the GAF output folder and is never copied into the repository."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import gaf_smoke as gs  # noqa: E402


class Precheck(unittest.TestCase):
    def test_go_when_free_and_idle(self):
        self.assertIsNone(gs.precheck(7422, set()))
        self.assertIsNone(gs.precheck(gs.MIN_FREE_MIB, set()))

    def test_refusals_say_why(self):
        self.assertIn('only 3712 MiB of VRAM free, 4600 MiB needed', gs.precheck(3712, set()))
        self.assertIn('ace-synth', gs.precheck(7000, {'ace-synth'}))
        self.assertIn('nvidia-smi gave no answer', gs.precheck(None, set()))

    def test_running_check_has_priority_over_free_memory(self):
        self.assertIn('already running', gs.precheck(100, {'sa3-generate'}))

    def test_new_files(self):
        self.assertEqual(gs.new_files({'a.wav', 'a.meta.json'}, {'a.wav', 'a.meta.json', 'b.wav', 'b.meta.json'}), ['b.meta.json', 'b.wav'])
        self.assertEqual(gs.new_files({'a'}, {'a'}), [])


class SourceGuards(unittest.TestCase):
    def test_only_a_music_job_and_the_check_comes_first(self):
        text = (ROOT / 'tools/audio_pipeline/gaf_smoke.py').read_text()
        self.assertEqual(text.count('/scripts/gaf" music'), 1)
        self.assertNotIn('" sfx', text)
        self.assertNotIn("'sfx'", text)
        self.assertLess(text.index('reason = precheck('), text.index('proc = subprocess.run([\'bash\''))
        self.assertIn('timeout=10', text)                                  # nvidia-smi is never called without a time limit
        self.assertNotIn('shutil.copy', text)                               # the test artefact is not copied into the repository


if __name__ == '__main__':
    unittest.main()
