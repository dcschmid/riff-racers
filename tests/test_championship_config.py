"""Content checks for enabled cups; no invented worlds or duplicate track registry."""
import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

class ChampionshipConfig(unittest.TestCase):
    def setUp(self):
        self.path=ROOT/'game/content/foundation/championships.json'
        self.original=json.loads(self.path.read_text())

    def test_installed_metal_series_uses_registry_ids(self):
        cups=self.original
        enabled=[cups['metal_world_1']]
        self.assertTrue(enabled[0]['enabled'])
        self.assertEqual(enabled[0]['races'],[t['id'] for t in json.loads((ROOT/'game/content/tracks.json').read_text()) if t['world_id']=='metal'])
        self.assertEqual(enabled[0]['trophy_id'],'metal_champion')
        self.assertTrue(enabled[0]['trophy_name'])
        self.assertEqual(json.loads((ROOT/'game/content/foundation/results.json').read_text())['championship_points'],[25,20,16,13,11,9,7,5,4,3,2,1])

    def test_enabled_cups_are_five_races_with_unique_world_and_trophy(self):
        enabled=[c for c in self.original.values() if c.get('enabled')]
        self.assertEqual(len({c['world_id'] for c in enabled}),len(enabled))
        self.assertEqual(len({c['trophy_id'] for c in enabled}),len(enabled))
        self.assertTrue(all(len(c['races'])==5 and len(set(c['races']))==5 for c in enabled))

if __name__=='__main__':unittest.main()
