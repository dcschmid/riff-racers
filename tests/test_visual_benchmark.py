"""Keep the stylized light rig, shader arrays and opt-in review tooling consistent."""
import re,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

class VisualBenchmark(unittest.TestCase):
    def test_light_arrays_match_shader_material_and_lua(self):
        lua=(ROOT/'game/render/lighting.lua').read_text()
        pools,karts=map(int,re.search(r'local POOLS,KARTS=(\d+),(\d+)',lua).groups())
        fp=(ROOT/'game/render/lowpoly.fp').read_text()
        self.assertIn(f'pool_pos[{pools}]',fp); self.assertIn(f'pool_col[{pools}]',fp)
        self.assertIn(f'kart_pos[{karts}]',fp); self.assertIn(f'kart_dir[{karts}]',fp)
        self.assertIn(f'i < {pools}; i++',fp); self.assertIn(f'i < {karts}; i++',fp)
        material=(ROOT/'game/render/lowpoly.material').read_text()
        for name,count in (('pool_pos',pools),('pool_col',pools),('kart_pos',karts),('kart_dir',karts)):
            line=next(l for l in material.splitlines() if f'name: "{name}"' in l)
            self.assertEqual(line.count('value {'),count,name)
        self.assertIn('CONSTANT_TYPE_WORLD',material)

    def test_world_light_rig_is_bounded_data(self):
        rig=(ROOT/'game/worlds/metal/lighting.lua').read_text()
        intensities=[float(v) for v in re.findall(r'intensity=([0-9.]+)',rig)]
        self.assertTrue(intensities and max(intensities)<=4.0)
        self.assertTrue(all(float(r)<=20 for r in re.findall(r'radius=([0-9.]+)',rig)))
        self.assertIn('lighting=require "game.worlds.metal.lighting"',(ROOT/'game/worlds/metal/world.lua').read_text())

    def test_review_camera_and_capture_stay_opt_in(self):
        self.assertNotIn('showcase',(ROOT/'game.project').read_text())
        self.assertIn('"racing.showcase","0"',(ROOT/'game/main/showcase.lua').read_text())

if __name__=='__main__':unittest.main()
