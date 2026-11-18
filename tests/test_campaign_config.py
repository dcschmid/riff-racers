"""Reject malformed campaign (unlock/trophy) configuration before it is generated into Lua."""
import json,shutil,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/validation'))
sys.path.insert(0,str(ROOT/'tools/asset_import'))   # track_paths: the file used to rely on another test having added this path
from foundation import validate
class CampaignConfig(unittest.TestCase):
    def invalid(self,change,message):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            shutil.copytree(ROOT/'game/content',root/'game/content')
            path=root/'game/content/foundation/progression.json'
            data=json.loads(path.read_text());change(data['campaign']);path.write_text(json.dumps(data))
            self.assertTrue(any(message in error for error in validate(root)),message)
    def test_shipped_config_is_valid(self):
        self.assertEqual([e for e in validate(ROOT) if 'trophy' in e or 'campaign' in e],[])
    def test_duplicate_trophy(self):
        self.invalid(lambda c:c['trophies'].append(dict(c['trophies'][0])),'invalid/duplicate trophy ID')
    def test_unsorted_positions(self):
        self.invalid(lambda c:c['trophies'].reverse(),'trophy positions')
    def test_non_integer_position(self):
        self.invalid(lambda c:c['trophies'][0].update(position=1.5),'trophy positions')
    def test_missing_trophies(self):
        self.invalid(lambda c:c.update(trophies=[]),'trophy positions')
    def test_bad_unlock_position(self):
        self.invalid(lambda c:c.update(unlock_position=0),'unlock position')
if __name__=='__main__':unittest.main()
