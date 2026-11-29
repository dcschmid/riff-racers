"""S4-16 follow-up: the kerb sound (tools/audio_pipeline/kerb_sound.py, assets/audio/processed/kart/drift/surface_kerb.wav, docs/engineering/audio-sprint-4/kerb-candidates.json).

What is pinned: the source is a registered, hash-pinned CC0 file; the wired loop is exactly the recipe of the wired candidate; the sound registry and the surfaces table carry it like the other
rolling sounds; the loop is what the ledger says it is (rendered again, byte for byte), a seamless one-second loop whose pulse is the tick rate, steady in level, as loud as its neighbours and not
a copy of the floor's rattle. Nothing here is a listening verdict: nobody has heard the loop.

Run with the venv (it has scipy and soundfile): .cache/ui-qa/bin/python -m unittest tests.test_audio_kerb
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import kerb_sound  # noqa: E402

LOOP = ROOT / kerb_sound.OUTPUT
OFFROAD = ROOT / 'assets/audio/processed/kart/drift/surface_offroad.wav'


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Registration(unittest.TestCase):
    def test_the_source_is_a_pinned_registered_cc0_file(self):
        packs = {p['id']: p for p in read('assets/licenses/registry.json')['packs']}
        pack = packs['audio-kerb-62652']
        self.assertEqual('CC0-1.0', pack['license'])
        self.assertEqual(kerb_sound.SOURCE['sha256'], pack['sha256'])
        self.assertEqual(kerb_sound.SOURCE['sha256'], sha(ROOT / pack['source']))
        self.assertEqual([kerb_sound.OUTPUT], pack['runtime_outputs'])
        self.assertIn('/62652/', pack['url'])
        self.assertTrue(pack['download'].startswith('https://cdn.freesound.org/previews/62/62652_'))
        self.assertIn(kerb_sound.OUTPUT, packs['audio-impact-sounds']['runtime_outputs'], 'the Kenney grain is credited where it is used')
        self.assertNotIn('audio-fs-', pack['id'], 'audio-fs-* packs are rewritten by asset_gate apply-sfx; this one is not an approved cut')

    def test_the_wired_loop_is_the_recipe_of_the_wired_candidate(self):
        recipes = [r for r in read('assets/audio/recipes.json') if r['output'] == kerb_sound.OUTPUT]
        self.assertEqual([kerb_sound.recipe_of(kerb_sound.WIRED)], recipes)
        manifest = read('assets/audio/processed/manifest.json')[kerb_sound.OUTPUT]
        self.assertEqual(manifest['sha256'], sha(LOOP))
        ledger = read('docs/engineering/audio-sprint-4/kerb-candidates.json')
        self.assertEqual(ledger['candidates'][kerb_sound.WIRED]['sha256'], sha(LOOP), 'the committed loop is the ledger candidate (the output path is not part of the audio)')

    def test_the_game_carries_it_like_the_other_rolling_sounds(self):
        sounds, surfaces = read('game/content/audio/sounds.json'), read('game/content/audio/surfaces.json')
        kerb, floor = dict(sounds['surface_kerb']), dict(sounds['surface_offroad'])
        self.assertEqual('/' + kerb_sound.OUTPUT, kerb.pop('asset'))
        floor.pop('asset')
        self.assertEqual(kerb_sound.SOUND_GAIN, kerb.pop('gain'))
        self.assertGreater(kerb_sound.SOUND_GAIN, floor.pop('gain'), 'the kerb sits in the engine band and is a little louder than the beds above it (a choice: doc 06 section 10.2)')
        self.assertLessEqual(kerb_sound.SOUND_GAIN, 2 * 0.2, 'but not more than 6 dB over them')
        self.assertEqual(floor, kerb, 'same loop kind, voices, priority and bank as the floor loop: only the asset and the level differ')
        self.assertEqual({'sound': 'surface_kerb', 'gain': 1, 'pitch': 0.9}, surfaces['kerb'])
        self.assertEqual({'road', 'metal', 'offroad', 'kerb'}, set(surfaces))
        self.assertTrue((ROOT / kerb_sound.OUTPUT).with_suffix('.ogg').is_file(), 'the Vorbis derivative the game loads')
        banks = (ROOT / 'game/content/audio/banks.lua').read_text()
        self.assertIn('surface_kerb', banks)


class TheLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x, cls.rate = sf.read(LOOP)
        cls.m = kerb_sound.measure(cls.x)
        cls.floor = kerb_sound.measure(sf.read(OFFROAD)[0])

    def test_format_and_headroom(self):
        self.assertEqual(44100, self.rate)
        self.assertEqual(1, self.x.ndim, 'mono')
        self.assertAlmostEqual(kerb_sound.LOOP_S - kerb_sound.CROSSFADE_S, self.m['duration_s'], places=3)
        self.assertAlmostEqual(-18.0, self.m['peak_db'], delta=0.1, msg='the project peak of its rolling beds')

    def test_the_pulse_is_the_tick_train_and_the_seam_is_seamless(self):
        self.assertAlmostEqual(1 / kerb_sound.PERIOD_S, self.m['pulse_hz'], delta=1.0)
        self.assertLess(self.m['seam_jump_sd'], 0.15, 'the last sample continues into the first one')
        self.assertEqual(0, round(self.x.mean() / (abs(self.x).max()), 2), 'no DC offset')

    def test_the_level_is_steady_and_in_the_family(self):
        self.assertLess(self.m['level_drift_db'], 1.5, 'no swell inside the loop')
        # as loud as the other beds (A-weighted), neither buried under nor on top of the floor loop
        self.assertLess(abs(self.m['a_weighted_rms_db'] - self.floor['a_weighted_rms_db']), 4.0)

    def test_it_is_a_rumble_not_a_second_copy_of_the_floor_rattle(self):
        self.assertLess(self.m['centroid_hz'], self.floor['centroid_hz'] / 4, 'much lower than the floor loop')
        low = lambda m: m['bands_db']['80-160'] + 0  # noqa: E731
        self.assertGreater(low(self.m), low(self.floor) + 20, 'the body sits in the 80-160 Hz band where the floor loop has next to nothing')
        self.assertGreater(self.m['bands_db']['160-320'], self.floor['bands_db']['160-320'] - 3)


class Reproducible(unittest.TestCase):
    def test_every_candidate_renders_again_to_the_ledger_hash(self):
        ledger = read('docs/engineering/audio-sprint-4/kerb-candidates.json')
        with tempfile.TemporaryDirectory() as store:
            fresh = kerb_sound.render_all(store)
        self.assertEqual(set(ledger['candidates']), set(fresh))
        for cid, candidate in fresh.items():
            self.assertEqual(ledger['candidates'][cid]['sha256'], candidate['sha256'], cid)
            self.assertEqual(ledger['candidates'][cid]['measure'], candidate['measure'], cid)

    def test_a_whole_number_of_ticks_fits_the_loop(self):
        ticks = (kerb_sound.LOOP_S - kerb_sound.CROSSFADE_S) / kerb_sound.PERIOD_S
        self.assertAlmostEqual(kerb_sound.TICKS_PER_LOOP, ticks, places=6)

    def test_the_ledger_says_what_the_owner_approved_and_nothing_more(self):
        ledger = read('docs/engineering/audio-sprint-4/kerb-candidates.json')
        self.assertIn('author has not heard', ledger['status'], 'I have not heard them; the approval is the owner\'s')
        approval = ledger['owner_approval']
        self.assertEqual('2026-11-24', approval['date'])
        self.assertEqual('hör proben sind erstmal freigegeben', approval['wording'])
        self.assertIsNone(approval['variant_named'], 'the owner named no variant: only the wired one is marked')
        self.assertTrue(approval['provisional'])
        for cid, candidate in ledger['candidates'].items():
            wired = cid == kerb_sound.WIRED
            self.assertEqual('owner_approved_provisional' if wired else 'pending', candidate['listening'], cid)
            self.assertIs(wired, candidate['approved'], cid)


if __name__ == '__main__':
    unittest.main()
