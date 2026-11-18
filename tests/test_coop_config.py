"""Reject incompatible team configuration before generating runtime Lua."""
import json,shutil,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/validation'))
sys.path.insert(0,str(ROOT/'tools/asset_import'))   # track_paths: the file used to rely on another test having added this path
from foundation import validate
class CoopConfig(unittest.TestCase):
    def invalid(self,name,change,message):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            shutil.copytree(ROOT/'game/content',root/'game/content')
            path=root/'game/content/foundation'/name
            data=json.loads(path.read_text());change(data);path.write_text(json.dumps(data))
            self.assertTrue(any(message in error for error in validate(root)))
    def test_preserve_solo_grid(self):
        self.invalid('difficulties.json',lambda d:d[0].update(solo_ai_count=99),'Solo AI count')
    def test_negative_coop_grid(self):
        self.invalid('difficulties.json',lambda d:d[0].update(coop_ai_count=-1),'co-op AI count')
    def test_unknown_cup(self):
        self.invalid('coop.json',lambda d:d['tours']['metal_world_1'].update(championship='missing'),'unknown co-op championship')
    def test_duplicate_bonus(self):
        self.invalid('coop.json',lambda d:d['bonuses'].append(d['bonuses'][0]),'duplicate co-op bonus')
    def test_nonascending_threshold(self):
        self.invalid('coop.json',lambda d:d['tours']['metal_world_1']['thresholds'].reverse(),'thresholds must increase')
    def test_invalid_mix(self):
        self.invalid('coop.json',lambda d:d.update(vehicle_mix_gain=2),'vehicle mix')
