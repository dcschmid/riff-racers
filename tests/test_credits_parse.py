import copy
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import credits_parse as cp

class Credits(unittest.TestCase):
    def test_audit_and_generated_outputs(self):
        self.assertEqual([], cp.audit(ROOT))
        self.assertEqual((ROOT / 'game/content/credits.lua').read_text(), cp.build(ROOT))
        self.assertEqual((ROOT / 'THIRD_PARTY_NOTICES.txt').read_text(), cp.notices(ROOT))

    def test_original_content_is_not_external(self):
        data = cp.content(ROOT)
        ids = {p for e in data['third_party'] for p in e.get('packs', [])}
        self.assertFalse(any(p.startswith('project-music') or p == 'riffcharged-racing-official-logo' for p in ids))
        self.assertEqual(6, len(data['sections']))
        self.assertIn('Daniel Schmid', data['sections'][0]['description'])
        self.assertIn('AceMusic', data['sections'][2]['description'])

    def test_external_coverage_cannot_be_removed(self):
        data = copy.deepcopy(cp.content(ROOT));data['third_party'].pop(0)
        self.assertIn('external registry coverage mismatch', cp.audit(ROOT, data))

    def test_source_attribution_cannot_drift(self):
        data = cp.content(ROOT);data['third_party'][0]['creator'] = 'Wrong'
        self.assertIn('credits metadata differs from its source of truth', cp.audit(ROOT, data))

    def test_legal_hash_cannot_drift(self):
        data = cp.content(ROOT);data['third_party'][0]['files'][0]['sha256'] = 'wrong'
        self.assertTrue(any('license bytes changed' in e for e in cp.audit(ROOT, data)))

    def test_licenses_are_references_not_copied_bodies(self):
        data = cp.content(ROOT)
        for entry in data['third_party']:
            self.assertTrue(entry['files'])
            for f in entry['files']:
                self.assertNotIn('body', f)
                self.assertTrue((ROOT / f['path']).is_file())

if __name__ == '__main__': unittest.main()
