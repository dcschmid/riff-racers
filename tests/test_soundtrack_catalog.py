import copy
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/soundtrack'))
from production import validate_catalog

class ProductionCatalogTests(unittest.TestCase):
    def test_real_catalog_and_reject_unsafe_ids_or_overlong_captions(self):
        catalog=json.loads((ROOT/'docs/audio-production/catalog.json').read_text())
        validate_catalog(catalog)
        for patch in [{'id':'../../escape'},{'caption':'x'*513},{'seed':-1},{'duration_seconds':1000}]:
            bad=copy.deepcopy(catalog);bad['cues'][0].update(patch)
            with self.assertRaises(ValueError):validate_catalog(bad)
        bad=copy.deepcopy(catalog);bad['cues'].append(bad['cues'][0])
        with self.assertRaises(ValueError):validate_catalog(bad)
