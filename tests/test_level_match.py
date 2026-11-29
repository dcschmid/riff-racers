"""S4-19 follow-up and S4-20: the variants of the wall sounds and of the pit wheel sounds have one loudness (tools/audio_pipeline/level_match.py, recorded-sources/levels.json, recipes.json peak_db, the exported WAV files)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import level_match  # noqa: E402

try:
    import numpy as np
except ImportError:                                                  # pragma: no cover
    np = None


@unittest.skipUnless(np is not None, 'numpy is needed')
class Measure(unittest.TestCase):
    def test_the_k_weighted_level_of_a_full_scale_sine_is_the_standard_one(self):
        t = np.arange(44100) / 44100
        x = np.sin(2 * np.pi * 997 * t)                                # BS.1770: a full-scale 997 Hz sine is -3.01 LUFS
        self.assertAlmostEqual(-3.01, level_match.level(x), delta=0.15)
        self.assertAlmostEqual(-3.01 - 6.02, level_match.level(x * 0.5), delta=0.15)

    def test_a_short_sound_has_less_energy_in_the_window_than_a_long_one(self):
        t = np.arange(int(.4 * 44100)) / 44100
        x = np.sin(2 * np.pi * 997 * t)
        short = x.copy()
        short[len(short) // 2:] = 0
        self.assertAlmostEqual(3.0, level_match.level(x) - level_match.level(short), delta=0.2)


class Committed(unittest.TestCase):
    def test_levels_recipes_and_exported_files_agree(self):
        self.assertEqual([], level_match.check())

    def test_the_variants_of_a_group_are_within_a_third_of_a_loudness_unit_of_each_other(self):
        for group, (folder, _) in level_match.GROUPS.items():
            levels = [level_match.level(*level_match.read_mono(ROOT / 'assets/audio/processed' / folder / ('%s_r%d.wav' % (group, i)))) for i in (1, 2, 3)]
            self.assertLess(max(levels) - min(levels), 0.6, (group, levels))          # before: 3.3 (stone), 7.0 (ice), 4.3 / 6.2 / 6.4 (pit wheel off / laydown / fit) at one sample peak

    def test_the_targets_are_the_references_own_and_no_variant_is_above_the_ceiling(self):
        data = level_match.load_levels()
        self.assertEqual({'class_sets', 'pit_wrench'}, set(data['targets_lu']))
        for reference, target in data['targets_lu'].items():
            self.assertAlmostEqual(level_match.reference_level(reference), target, delta=0.05)
        self.assertEqual(15, len(data['variants']))
        self.assertEqual({'class_sets': 6, 'pit_wrench': 9}, {r: sum(1 for v in data['variants'].values() if v['reference'] == r) for r in ('class_sets', 'pit_wrench')})
        for name, row in data['variants'].items():
            self.assertLessEqual(row['peak_db'], data['ceiling_peak_db'], name)
            self.assertEqual(level_match.peak_for(name), row['peak_db'])
        self.assertEqual(level_match.BASE_PEAK_DB, level_match.peak_for('crowd_start_swell_r1'), 'other sounds keep the export default of -12 dBFS')

    def test_the_export_recipe_of_the_asset_gate_is_the_recipe_in_the_bank(self):
        import asset_gate
        recipes = {Path(r['output']).stem: r for r in json.loads((ROOT / 'assets/audio/recipes.json').read_text()) if r.get('synth') == 'approved'}
        sources = asset_gate.read_json(asset_gate.rs.SOURCES)['sources']
        seen = 0
        for cut in asset_gate.approved_cuts():
            name = Path(asset_gate.output_path(cut)).stem
            self.assertEqual(recipes[name], asset_gate.recipe_for(cut, sources), name)
            seen += 1
        self.assertGreaterEqual(seen, 21)


if __name__ == '__main__':
    unittest.main()
