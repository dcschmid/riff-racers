"""S4-07: crowd swells cut from CC0 recordings: sources are CC0 and hashed, cuts are plain trims with fades, nothing is approved, and the cuts reproduce."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import gaf_preflight  # noqa: E402
import recorded_sources as rs  # noqa: E402


class Cutting(unittest.TestCase):
    def test_cut_is_a_plain_trim_with_fades(self):
        x = np.ones((rs.RATE * 6, 2))
        seg = rs.cut(x, dict(start=1.0, length=3.0, fade_in=0.5, fade_out=1.0))
        self.assertEqual((3 * rs.RATE, 2), seg.shape)
        self.assertLess(abs(seg[0, 0]), 1e-6)
        self.assertLess(abs(seg[-1, 0]), 1e-6)
        self.assertAlmostEqual(1.0, float(seg[rs.RATE * 2, 0]), places=6)                       # untouched in the middle: no other processing
        self.assertAlmostEqual(0.5, float(seg[int(0.25 * rs.RATE), 0]), delta=0.02)            # raised cosine: half way at half the fade

    def test_every_cut_stays_within_the_piece_budget(self):
        for c in rs.CUTS:
            self.assertIn(c['piece'], rs.PIECES, c['id'])
            self.assertLessEqual(c['length'], rs.PIECES[c['piece']]['max_length_s'], c['id'])
            self.assertLess(c['fade_in'] + c['fade_out'], c['length'], c['id'])


class Register(unittest.TestCase):
    def setUp(self):
        self.sources = rs.load_sources()
        self.entries = json.loads(rs.MANIFEST.read_text(encoding='utf-8'))['cuts']

    def test_committed_register_is_clean(self):
        self.assertEqual([], rs.verify(self.entries, self.sources))
        self.assertEqual({c['id'] for c in rs.CUTS}, {e['id'] for e in self.entries})
        for e in self.entries:
            self.assertEqual(64, len(e['sha256']))
            self.assertNotIn('/home/', json.dumps(e))
            self.assertEqual(rs.CC0, e['license_url'])
            expected = rs.OWNER_HEARD if e['piece'].startswith('crowd') else None if e['piece'].startswith(rs.HEARD_NOTHING) else rs.OWNER_HEARD_ONESHOTS
            self.assertEqual(expected, e['owner_heard'], e['id'])                                # informal owner result; the formal gate stays pending

    def test_the_pit_limiter_candidates_are_unheard_and_cannot_reach_the_game(self):
        limiter = [e for e in self.entries if e['piece'].startswith('pit-limiter')]
        self.assertEqual({'pit-limiter-on': 2, 'pit-limiter-off': 2}, {p: sum(1 for e in limiter if e['piece'] == p) for p in ('pit-limiter-on', 'pit-limiter-off')})
        for e in limiter:
            self.assertIsNone(e['owner_heard'], e['id'])                                         # nobody has listened: no result is invented
            self.assertEqual('pending', e['listening'])
            self.assertFalse(e['approved'])
            self.assertIn(e['source'], ('369797', '651534'))
        sys.path.insert(0, str(ROOT / 'tools'))
        from audio_pipeline import asset_gate
        self.assertFalse([c['id'] for c in asset_gate.approved_cuts() if c['piece'].startswith('pit-limiter')], 'the gate takes only cuts the owner has heard')
        game = (ROOT / 'game/content/audio/sounds.json').read_text(encoding='utf-8')
        self.assertNotIn('pit_limiter', game, 'nothing is registered in the game before the owner has listened (A-19)')

    def test_the_pyro_strike_candidates_are_unheard_and_cannot_reach_the_game(self):
        pyro = [e for e in self.entries if e['piece'] == 'pyro-strike']
        self.assertEqual(3, len(pyro))
        for e in pyro:
            self.assertIsNone(e['owner_heard'], e['id'])
            self.assertEqual('pending', e['listening'])
            self.assertFalse(e['approved'])
            self.assertIn(e['source'], ('637533', '459884', '412558'))
            self.assertLessEqual(e['duration_s'], rs.PIECES['pyro-strike']['max_length_s'])
        sys.path.insert(0, str(ROOT / 'tools'))
        from audio_pipeline import asset_gate
        self.assertFalse([c['id'] for c in asset_gate.approved_cuts() if c['piece'] == 'pyro-strike'])
        self.assertNotIn('flame_burst', (ROOT / 'game/content/audio/sounds.json').read_text(encoding='utf-8'))
        doc = json.loads(rs.SOURCES.read_text(encoding='utf-8'))
        self.assertNotIn('831929', doc['sources'], 'the flamethrower of 1bob is blown onto a microphone, the page says so: not used')
        self.assertEqual('low-medium', self.sources['459884']['provenance_risk'])

    def test_the_cathedral_accent_candidate_is_unheard_and_cannot_reach_the_game(self):
        cut = [e for e in self.entries if e['piece'] == 'cathedral-accent']
        self.assertEqual(['cathedral-accent-r1'], [e['id'] for e in cut])
        e = cut[0]
        self.assertIsNone(e['owner_heard'])
        self.assertEqual('pending', e['listening'])
        self.assertFalse(e['approved'])
        self.assertEqual('528525', e['source'])
        self.assertLessEqual(e['duration_s'], rs.PIECES['cathedral-accent']['max_length_s'])
        self.assertEqual('low-medium', self.sources['528525']['provenance_risk'])
        sys.path.insert(0, str(ROOT / 'tools'))
        from audio_pipeline import asset_gate
        self.assertFalse([c['id'] for c in asset_gate.approved_cuts() if c['piece'] == 'cathedral-accent'])
        self.assertNotIn('hall_stone', (ROOT / 'game/content/audio/sounds.json').read_text(encoding='utf-8'))
        doc = json.loads(rs.SOURCES.read_text(encoding='utf-8'))
        for sid in ('507934', '264058', '392233', '166326', '703248'):
            self.assertNotIn(sid, doc['sources'], 'looked at and not used (08-metal-world-soundscapes.md section 13)')

    def test_withdrawn_sources_are_documented_and_never_used(self):
        doc = json.loads(rs.SOURCES.read_text(encoding='utf-8'))
        self.assertIn('480772', doc['withdrawn'])                                                 # digitised Hollywood archive material, not the uploader's own recording
        self.assertTrue(doc['withdrawn']['480772']['reason'])
        self.assertFalse(set(doc['withdrawn']) & set(doc['sources']))
        self.assertFalse({c['source'] for c in rs.CUTS} & set(doc['withdrawn']))
        for sid, s in self.sources.items():
            if 'zip' not in s:
                self.assertIn(s['provenance_risk'], ('low', 'low-medium', 'medium'), sid)       # every kept Freesound source says what its page states

    def test_refusals(self):
        bad = copy.deepcopy(self.sources)
        next(iter(bad.values()))['license_url'] = 'http://creativecommons.org/licenses/by-nc/4.0/'
        self.assertTrue(any('not CC0' in e for e in rs.verify(self.entries, bad)))
        missing = copy.deepcopy(self.sources)
        del next(iter(missing.values()))['author']
        self.assertTrue(any('lacks author' in e for e in rs.verify(self.entries, missing)))
        approved = copy.deepcopy(self.entries)
        approved[0]['approved'] = True
        self.assertTrue(any('only the quality gate' in e for e in rs.verify(approved, self.sources)))
        many = [dict(self.entries[0], id='x%d' % i) for i in range(4)]
        self.assertTrue(any('limit' in e for e in rs.verify(many, self.sources)))

    def test_kenney_members_match_the_project_zip_and_its_licence_file(self):
        zips = {s['zip'] for s in self.sources.values() if 'zip' in s}
        self.assertTrue(zips)
        for name in zips:
            zf = zipfile.ZipFile(ROOT / name)
            self.assertIn('License: (Creative Commons Zero, CC0)', zf.read('License.txt').decode())
            self.assertEqual({s['zip_sha256'] for s in self.sources.values() if s.get('zip') == name}, {gaf_preflight.sha256(ROOT / name)})
        for sid, s in self.sources.items():
            if 'zip' in s:
                self.assertEqual(s['file_sha256'], hashlib.sha256(zipfile.ZipFile(ROOT / s['zip']).read(s['member'])).hexdigest(), sid)

    def test_store_matches_the_register_when_present(self):
        root = rs.store_root()
        files = [(sid, rs.source_file(root, sid)) for sid, s in self.sources.items() if 'zip' not in s]
        if not all(p.exists() for _, p in files):
            self.skipTest('candidate store not present on this machine')
        for sid, path in files:
            self.assertEqual(self.sources[sid]['file_sha256'], gaf_preflight.sha256(path), sid)
        with tempfile.TemporaryDirectory() as work:                                             # one cut re-rendered must equal the recorded hash
            entry = self.entries[0]
            cut_def = next(c for c in rs.CUTS if c['id'] == entry['id'])
            seg, _ = rs.render(root, cut_def, work)
            out = Path(work) / 'again.wav'
            rs.sf.write(out, seg, rs.RATE, subtype='PCM_16')
            self.assertEqual(entry['sha256'], gaf_preflight.sha256(out))


if __name__ == '__main__':
    unittest.main()
