"""The synthesized tyre and brake sounds (tools/audio_pipeline/skid.py): registered, deterministic, loops without a seam, and shaped like what they are named for."""
import hashlib, json, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

try:
    import numpy as np
    import soundfile as sf
    from audio_pipeline import skid
except ImportError:                                           # the offline audio tools need numpy, scipy and soundfile
    skid = None

NAMES = ('skid_loop', 'disc_sizzle', 'lockup')


def recipe(name):
    for item in json.loads((ROOT / 'assets/audio/recipes.json').read_text()):
        if item['output'].endswith('/kart/tyres/%s.wav' % name):
            return item
    raise AssertionError('no recipe for ' + name)


@unittest.skipIf(skid is None, 'numpy, scipy and soundfile are needed')
class TyreSounds(unittest.TestCase):
    def test_recipes_manifest_and_registry_agree(self):
        manifest = json.loads((ROOT / 'assets/audio/processed/manifest.json').read_text())
        sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
        for name in NAMES:
            item = recipe(name)
            self.assertEqual(item['synth'], 'skid')
            self.assertEqual(item['layers'], [], 'a synthesized sound uses no recorded source')
            entry = manifest[item['output']]
            self.assertEqual(entry['recipe_sha256'], hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest())
            self.assertEqual(entry['sha256'], hashlib.sha256((ROOT / item['output']).read_bytes()).hexdigest())
        self.assertTrue(sounds['tyre_skid']['loop'] and sounds['disc_sizzle']['loop'] and not sounds['tyre_lockup']['loop'])
        for key in ('tyre_skid', 'disc_sizzle', 'tyre_lockup'):
            self.assertEqual(sounds[key]['bank'], 'race')
            self.assertEqual(sounds[key]['category'], 'sfx')

    def test_rendering_is_deterministic_and_matches_the_shipped_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in NAMES:
                item = dict(recipe(name))
                item['output'] = 'out/%s.wav' % name
                skid.render(item, root)
                self.assertEqual((root / item['output']).read_bytes(), (ROOT / recipe(name)['output']).read_bytes(), name + ' differs from the shipped file')

    def test_loops_repeat_without_a_seam_and_stay_below_full_scale(self):
        for name in ('skid_loop', 'disc_sizzle'):
            x, rate = sf.read(ROOT / recipe(name)['output'])
            self.assertEqual(rate, 44100)
            self.assertLess(np.max(np.abs(x)), .35, name + ' leaves headroom')
            step = np.abs(np.diff(x))
            self.assertLess(abs(x[0] - x[-1]), 6 * np.max(step) + 1e-3, name + ': the loop point is no bigger than the signal itself moves')

    def test_the_squeal_howls_the_sizzle_hisses_the_chirp_falls(self):
        from scipy import signal
        x, rate = sf.read(ROOT / recipe('skid_loop')['output'])
        f, p = signal.welch(x, rate, nperseg=4096)
        self.assertTrue(900 < f[np.argmax(p)] < 1500, 'the squeal has a pitch around 1.2 kHz')
        self.assertGreater(p[(f >= 800) & (f < 2000)].sum() / p.sum(), .45)
        x, rate = sf.read(ROOT / recipe('disc_sizzle')['output'])
        f, p = signal.welch(x, rate, nperseg=4096)
        self.assertGreater(p[f >= 5000].sum() / p.sum(), .5, 'the sizzle is mostly high hiss')
        x, rate = sf.read(ROOT / recipe('lockup')['output'])
        half = len(x) // 2
        def pitch(part):
            f, p = signal.welch(part, rate, nperseg=1024)
            return f[(f > 600) & (f < 3000)][np.argmax(p[(f > 600) & (f < 3000)])]
        self.assertGreater(pitch(x[:half // 2]), pitch(x[half:]), 'the chirp falls in pitch')
        self.assertLess(abs(x[-1]), 1e-3, 'and ends silent')


if __name__ == '__main__':
    unittest.main()
