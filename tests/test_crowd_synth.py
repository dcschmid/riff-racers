"""S4-07 follow-up: the procedural crowd is deterministic, swells and fades, stays clean, and the committed manifest matches the tool and the files."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import crowd_synth as cs  # noqa: E402
import gaf_preflight  # noqa: E402

SHORT = dict(seconds=1.2, curve=[(0, 0), (0.2, 1.0), (0.6, 0.8), (1.2, 0)], voices=8, excite=0.5, claps=40, gap_id='GM-AMB-06', subject='test swell')


class Render(unittest.TestCase):
    def render(self, take=1):
        with mock.patch.dict(cs.PIECES, {'test-short': SHORT}):
            return cs.render('test-short', take)

    def test_same_inputs_same_samples_other_take_differs(self):
        a, b, other = self.render(1), self.render(1), self.render(2)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, other))
        self.assertNotEqual(cs.seed_for('crowd-start', 1), cs.seed_for('crowd-start', 2))

    def test_it_is_clean_and_swells_then_fades(self):
        x = self.render()
        self.assertEqual(int(SHORT['seconds'] * cs.RATE), len(x))
        self.assertAlmostEqual(cs.PEAK, float(np.max(np.abs(x))), places=6)                    # no clipping, fixed headroom
        self.assertTrue(np.all(np.isfinite(x)))
        step = int(0.1 * cs.RATE)
        rms = [float(np.sqrt(np.mean(x[i:i + step] ** 2))) for i in range(0, len(x) - step + 1, step)]
        self.assertLess(rms[0], 0.6 * max(rms))                                                  # it builds up
        tail = float(np.sqrt(np.mean(x[-int(0.02 * cs.RATE):] ** 2)))
        self.assertLess(tail, 0.1 * max(rms))                                                    # and fades out to (near) silence (the last 20 ms, as the S4-07 screen measures it)
        self.assertLess(rms.index(max(rms)), 0.8 * len(rms))                                     # the loudest part is not at the very end

    def test_the_voice_metric_tells_one_voice_from_babble(self):
        """tonal_ridge is only useful if one steady voice scores far above a crowd of them; it cannot say that anything sounds like a crowd."""
        rng = np.random.default_rng(5)
        n = int(1.5 * cs.RATE)
        level = np.ones(n)
        single = cs.voice(rng, n, level, 0.5)
        crowd = sum(cs.voice(rng, n, level, 0.5) for _ in range(40)) / np.sqrt(40)
        noise = rng.standard_normal(n)
        with tempfile.TemporaryDirectory() as tmp:
            scores = {}
            for name, sig in (('single', single), ('crowd', crowd), ('noise', noise)):
                path = Path(tmp) / (name + '.wav')
                sf.write(path, sig / np.max(np.abs(sig)) * 0.5, cs.RATE, subtype='PCM_16')
                scores[name] = cs.analyse(path)['tonal_ridge']
        self.assertGreater(scores['single'], scores['crowd'])
        self.assertGreater(scores['crowd'], 0.0)
        self.assertGreater(scores['single'], 0.5)


class CommittedManifest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(cs.MANIFEST.read_text(encoding='utf-8'))

    def test_every_planned_take_is_listed_and_nothing_is_approved(self):
        ids = {t['candidate_id'] for t in self.doc['takes']}
        self.assertEqual({'%s-t%d' % (p, k) for p in cs.PIECES for k in cs.TAKES}, ids)
        for t in self.doc['takes']:
            self.assertIs(False, t['approved'], t['candidate_id'])
            self.assertEqual('pending', t['listening'], t['candidate_id'])                      # only the quality gate (S4-09) may change this
            self.assertEqual(64, len(t['sha256']))
            self.assertTrue(t['file'].startswith('candidates/crowd-synth/'))
            self.assertNotIn('/home/', json.dumps(t))
            self.assertEqual(cs.seed_for(t['piece'], t['take']), t['seed'])

    def test_manifest_was_rendered_by_this_version_of_the_tool(self):
        self.assertEqual({gaf_preflight.sha256(Path(cs.__file__))}, {t['script_sha256'] for t in self.doc['takes']})

    def test_files_in_the_candidate_store_match_when_the_store_exists(self):
        root = cs.store_root()
        present = [t for t in self.doc['takes'] if (root / t['file']).exists()]
        if not present:
            self.skipTest('candidate store not present on this machine')
        for t in present:
            self.assertEqual(t['sha256'], gaf_preflight.sha256(root / t['file']), t['candidate_id'])


if __name__ == '__main__':
    unittest.main()
