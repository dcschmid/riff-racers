"""2026-12-29: no part of a model of any track is wound inside out (test_frostfire_winding.py did the `ff-*` modules in F05-T16; this one does the rest of the kit and the two libraries the crowd and the
garages are put together from). The engine culls back faces, so such a part is a hole: the rock columns of Thunderforge were hovering pieces, the marshals had no front, the floodlight tower lost 70 % of its
outline. `tools/asset_import/wind_outward.py NAME` turns the parts; the .blend master of a module has to be turned with it, or the next export brings the fault back."""
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/asset_import/wind_outward.py'
sys.path.insert(0, str(TOOL.parent))
import skins                                                            # noqa: E402
import wind_outward                                                     # noqa: E402


class ModuleWinding(unittest.TestCase):
    def test_no_module_of_any_track_has_a_part_inside_out(self):
        names = [p.stem for p in sorted((ROOT / 'assets/processed/metal').glob('*.glb')) if not p.stem.startswith('ff-')]
        self.assertGreater(len(names), 600)

        def check(part):
            done = subprocess.run([sys.executable, '-B', str(TOOL), '--check', *part], capture_output=True, text=True)
            return done.stdout + done.stderr
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(''.join(pool.map(check, [names[k::8] for k in range(8)])), '')

    def test_the_surfaces_a_driver_sees_are_there(self):
        """tools/asset_import/skins.py: tent walls that looked inward, cloths with one side, rocks without an end, the back of the Razorline garages."""
        self.assertGreater(len(skins.TABLE), 20)
        self.assertEqual({n: k for n in skins.TABLE for k in [skins.mended(n, (skins.KIT / (n + '.glb')).read_bytes())[1]] if k}, {})

    def test_the_libraries_the_crowd_and_the_garages_come_from(self):
        for name in ('crowd-figures', 'track-modules'):
            self.assertEqual(wind_outward.wrong(ROOT / f'assets/blender/metal/{name}.glb'), 0, name)


if __name__ == '__main__':
    unittest.main()
