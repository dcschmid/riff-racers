import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_import'))
import shell_assets

class ShellContent(unittest.TestCase):
    def setUp(self):
        self.worlds=json.loads((ROOT/'game/content/worlds.json').read_text())
        self.tracks=json.loads((ROOT/'game/content/tracks.json').read_text())
    def test_registered_content(self):
        self.assertEqual(shell_assets.validate(self.worlds,self.tracks),[])
    def test_invalid_identity_and_world_reference(self):
        del self.worlds[0]['id']
        self.assertIn('invalid/duplicate world id',shell_assets.validate(self.worlds,self.tracks))
        self.setUp();self.tracks.append(copy.deepcopy(self.tracks[0]));self.tracks[0]['world_id']='missing'
        errors=shell_assets.validate(self.worlds,self.tracks)
        self.assertIn('invalid/duplicate track id',errors);self.assertIn('unknown track world',errors)
    def test_missing_resources_and_bad_intro(self):
        self.tracks[0].update(preview='/missing.png',scene='/missing.collection',difficulty=True,intro={'position':[0,0,0],'target':[0,0,0]})
        errors=shell_assets.validate(self.worlds,self.tracks)
        for error in ('missing preview','missing race collection','difficulty must be 1..5','intro camera cannot look at itself'):
            self.assertIn(error,errors)
    def test_empty_world_and_preview_collision(self):
        world=copy.deepcopy(self.worlds[0]);world['id']='new_world';world['preview']='/missing/iron-chorus.png';self.worlds.append(world)
        errors=shell_assets.validate(self.worlds,self.tracks)
        self.assertIn('world has no tracks',errors);self.assertIn('preview filenames must be unique',errors)
