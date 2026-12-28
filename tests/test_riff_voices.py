"""SOUND-01: the sounds computed by the project (riff_synth.py, riff_voices.py). Each recipe has its voice, names the recordings the voice mixes in, was chosen by the owner, renders the same samples each time,
and a loop has no step at its end."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from audio_pipeline import riff_voices as rv  # noqa: E402

RECIPES = [r for r in json.loads((ROOT / 'assets/audio/recipes.json').read_text()) if r.get('synth') == 'riff']
APPROVALS = json.loads((ROOT / 'docs/engineering/audio-sprint-4/listening-approvals.json').read_text())['approvals']
APPROVALS = {s: a for a in APPROVALS for s in ('sound-01-listening-1', 'sound-01-listening-2', 'f05-t10-listening-1') if s in a['scope']}


class Recipes(unittest.TestCase):
    def test_every_voice_has_one_recipe_and_every_recipe_a_voice(self):
        self.assertEqual(sorted(rv.VOICES), sorted(r['voice'] for r in RECIPES))
        for r in RECIPES:
            self.assertEqual(rv.VOICES[r['voice']]['loop'], r['loop'], r['voice'])

    def test_the_recordings_a_voice_mixes_in_are_named_and_registered(self):
        packs = {p['source']: p for p in json.loads((ROOT / 'assets/licenses/registry.json').read_text())['packs'] if 'source' in p}
        for r in RECIPES:
            self.assertEqual([dict(p) for p in rv.VOICES[r['voice']]['parts']], [{k: v for k, v in l.items() if k in ('source', 'member')} for l in r['layers']], r['voice'])
            for layer in r['layers']:
                self.assertEqual('CC0-1.0', packs[layer['source']]['license'], r['voice'])
                self.assertIn(r['output'], packs[layer['source']]['runtime_outputs'], r['voice'])

    def test_only_what_the_owner_chose_is_in_the_game(self):
        chosen = {name: {c[5:] for c in a['candidates'] if c.startswith('riff:')} for name, a in APPROVALS.items()}
        self.assertEqual({'sound-01-listening-1': 34, 'sound-01-listening-2': 11, 'f05-t10-listening-1': 2}, {s: len(c) for s, c in chosen.items()})
        self.assertEqual(set(rv.VOICES), set.union(*chosen.values()))
        for r in RECIPES:
            self.assertIn(r['voice'], chosen[r['approved_from']['set']], 'the approval a recipe names holds its sound')
        first, second = (APPROVALS['sound-01-listening-%d' % i] for i in (1, 2))
        self.assertEqual(set(first['rejected']), chosen['sound-01-listening-2'], 'what was rejected in the first round is what the second round chose')
        self.assertEqual({'2026-12-23'}, {first['date'], second['date']})


class Sound(unittest.TestCase):
    def test_a_voice_gives_the_same_samples_each_time(self):
        for name in ('navigate', 'confirm', 'jump', 'wx_splash'):
            a, b = rv.samples(name), rv.samples(name)
            self.assertTrue(np.array_equal(a, b), name)
            self.assertTrue(np.all(np.isfinite(a)), name)

    def test_a_loop_goes_on_without_a_step(self):
        for name in ('airtime', 'boost_loop', 'wx_tire_wet'):
            x = rv.samples(name)
            own = np.quantile(np.abs(np.diff(x)), .999)
            self.assertLess(abs(x[0] - x[-1]), 1.5 * own, name)

    def test_a_one_shot_starts_and_ends_in_silence(self):
        for name in ('go', 'landing_heavy', 'back', 'gust_rise', 'gust_blow'):
            x = rv.samples(name)
            peak = np.max(np.abs(x))
            self.assertLess(np.max(np.abs(x[-40:])), .01 * peak, name)
            self.assertLess(abs(x[0]), .02 * peak, name)


if __name__ == '__main__':
    unittest.main()
