"""S4-24: the hall tail rendered ahead of time (tools/audio_pipeline/hall_render.py): the impulse response is ours and deterministic, the dry sound is kept, the tail is as long as it says, nothing is approved and the
game knows none of it (Defold 1.14.1 has no runtime reverb: tests/test_world_mix.py::Engine::test_the_engine_has_no_reverb_or_filter_function)."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import hall_render as hr  # noqa: E402


class ImpulseResponse(unittest.TestCase):
    def test_it_is_deterministic_has_unit_energy_and_a_pre_delay(self):
        a, b = hr.impulse_response(2.0), hr.impulse_response(2.0)
        self.assertTrue(np.array_equal(a, b))
        self.assertAlmostEqual(1.0, float(np.sum(a ** 2)), places=6)
        self.assertEqual(0.0, float(np.max(np.abs(a[:int(hr.RATE * hr.PREDELAY_S)]))), 'nothing before the pre-delay')

    def test_a_longer_reverberation_time_is_a_longer_tail(self):
        def energy_time(ir, fall_db=40.0):
            e = np.cumsum((ir ** 2)[::-1])[::-1]
            e = 10 * np.log10(e / e[0] + 1e-30)
            return float(np.argmax(e < -fall_db)) / hr.RATE            # Schroeder decay: the time the integrated energy needs to fall 40 dB
        short, long = energy_time(hr.impulse_response(1.0)), energy_time(hr.impulse_response(3.0))
        self.assertGreater(long, 2.0 * short)
        self.assertLess(short, 1.0)

    def test_the_high_bands_die_before_the_low_ones(self):
        from scipy import signal
        ir = hr.impulse_response(3.0)
        t0, t1 = int(hr.RATE * 0.8), int(hr.RATE * 1.8)
        low = signal.sosfilt(signal.butter(2, [90 / (hr.RATE / 2), 180 / (hr.RATE / 2)], 'band', output='sos'), ir)
        high = signal.sosfilt(signal.butter(2, [4000 / (hr.RATE / 2), 8000 / (hr.RATE / 2)], 'band', output='sos'), ir)
        self.assertGreater(float(np.sum(low[t0:t1] ** 2)), 10 * float(np.sum(high[t0:t1] ** 2)), 'a stone hall swallows the highs first')


class Candidates(unittest.TestCase):
    def test_the_dry_sound_is_kept_and_the_tail_is_longer_than_the_clank(self):
        for v in hr.VARIANTS:
            y = hr.render(v)
            self.assertLessEqual(len(y) / hr.RATE, 2.6)
            self.assertAlmostEqual(-12.0, 20 * np.log10(float(np.max(np.abs(y)))), delta=.05)
            dry, rate = sf.read(str(ROOT / v['source']))
            from scipy import signal
            ref = signal.resample_poly(dry if dry.ndim == 1 else dry.mean(axis=1), hr.RATE, rate)
            n = int(0.05 * hr.RATE)
            corr = float(np.corrcoef(y[:n], ref[:n])[0, 1])
            self.assertGreater(corr, 0.97, v['id'] + ': the first 50 ms are still the clank')
            self.assertGreater(hr.tail_time(y), hr.tail_time(ref, hr.RATE) * 2, v['id'])
        r2, r3 = (hr.tail_time(hr.render(v)) for v in hr.VARIANTS[1:3])
        self.assertGreater(r2, r3, 'the same room 6 dB lower under the clank is a shorter tail by the -30 dB measure')

    def test_the_render_is_reproducible(self):
        a, b = hr.render(hr.VARIANTS[0]), hr.render(hr.VARIANTS[0])
        self.assertTrue(np.array_equal(a, b))

    def test_the_manifest_is_clean_and_nothing_is_heard_or_approved(self):
        doc = json.loads(hr.MANIFEST.read_text())
        self.assertEqual([v['id'] for v in hr.VARIANTS], [c['id'] for c in doc['candidates']])
        for c in doc['candidates']:
            self.assertIsNone(c['owner_heard'], c['id'])
            self.assertEqual('pending', c['listening'])
            self.assertFalse(c['approved'])
            self.assertNotIn('/home/', json.dumps(c))
            self.assertEqual(hr.sha256(ROOT / c['source']), c['source_sha256'], 'the source clank changed')
        self.assertEqual([], hr.verify(hr.store_root()) if (hr.store_root() / doc['candidates'][0]['file']).exists() else [])

    def test_the_game_knows_none_of_it(self):
        for rel in ('game/content/audio/sounds.json', 'game/content/audio/banks.lua', 'assets/audio/recipes.json'):
            text = (ROOT / rel).read_text()
            self.assertNotIn('hall_clank', text, rel)
            self.assertNotIn('hall_stone', text, rel)


if __name__ == '__main__':
    unittest.main()
