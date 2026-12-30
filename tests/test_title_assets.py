"""The supplied logo exception cannot be reused to admit unknown assets."""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
from title_assets import supplied_logo

class TitleAssets(unittest.TestCase):
    def test_logo_pixels_and_provenance(self):
        from PIL import Image, ImageChops
        packs = json.loads((ROOT / 'assets/licenses/registry.json').read_text())['packs']
        pack = next(p for p in packs if p['id'] == 'riffcharged-racing-official-logo')
        self.assertTrue(supplied_logo(pack))
        source = ROOT / pack['source']
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), pack['sha256'])
        a, b = Image.open(source), Image.open(ROOT / pack['runtime_outputs'][0])
        self.assertEqual(a.mode, 'RGBA')
        self.assertEqual(a.size, (1800, 600))
        self.assertEqual(a.size, b.size)
        self.assertIsNone(ImageChops.difference(a, b).getbbox())
        self.assertEqual(b.getchannel('A').getextrema(), (0, 255))
        for field, bad in [('id', 'other'), ('origin', 'project_original'),
                           ('source', 'assets/source/unknown.png'),
                           ('license_file', 'unknown.txt'), ('runtime_outputs', ['unknown.png'])]:
            altered = copy.deepcopy(pack)
            altered[field] = bad
            self.assertFalse(supplied_logo(altered), field)
        self.assertFalse(supplied_logo({}))

if __name__ == '__main__':
    unittest.main()
