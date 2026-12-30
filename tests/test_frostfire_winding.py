"""Sprint 6 F05-T16: no part of a Frostfire module is wound inside out. The engine culls back faces: until F05-T16 the light panels and the towers of the Gates of Valhalla, the steam stacks, the snow cloud of
the far peak, the board of the leap gate and more had holes, because parts of them were built from mirrored or reversed faces. `wind_outward` decides only where the answer is certain: on closed parts, and on open bodies whose own
triangles contradict each other (the dragon's snout, the leap rail, the rim of the lava kettle, 2026-12-29)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import wind_outward                                                     # noqa: E402

BOX = [(x, y, z) for x in (0., 1.) for y in (0., 1.) for z in (0., 1.)]
QUADS = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
OUTWARD = [t for a, b, c, d in QUADS for t in ((a, b, c), (a, c, d))]


def turn(triangles, which):
    return [(a, c, b) if t in which else (a, b, c) for t, (a, b, c) in enumerate(triangles)]


class FrostfireWinding(unittest.TestCase):
    def test_a_box_is_judged_by_its_outside(self):
        self.assertEqual(wind_outward.flips(BOX, OUTWARD), (set(), 0))
        self.assertEqual(wind_outward.flips(BOX, turn(OUTWARD, range(12))), (set(range(12)), 1))
        self.assertEqual(wind_outward.flips(BOX, turn(OUTWARD, {2, 3, 9})), ({2, 3, 9}, 1))

    def test_two_boxes_that_touch_along_an_edge_are_looked_at_one_by_one(self):
        beside = [(x + 1, y + 1, z) for x, y, z in BOX]
        both = OUTWARD + [tuple(i + 8 for i in t) for t in turn(OUTWARD, range(12))]
        self.assertEqual(wind_outward.flips(BOX + beside, both), (set(range(12, 24)), 1))

    def test_an_open_sheet_is_left_alone(self):
        self.assertEqual(wind_outward.flips(BOX, turn(OUTWARD, range(12))[:10]), (set(), 0))

    def test_an_open_body_is_judged_only_when_it_contradicts_itself(self):
        self.assertEqual(wind_outward.flips(BOX, turn(OUTWARD, {2, 3, 9})[:10]), ({2, 3, 9}, 1))
        self.assertEqual(wind_outward.flips(BOX, turn(OUTWARD, set(range(12)) - {2, 3, 9})[:10]), (set(range(10)) - {2, 3, 9}, 1))

    def test_a_flat_sheet_has_no_outside(self):
        sheet = [(float(x), float(y), 0.) for x in range(3) for y in range(3)]
        cells = [(a, a + 3, a + 4, a + 1) for a in (0, 1, 3, 4)]
        flat = [t for a, b, c, d in cells for t in ((a, b, c), (a, c, d))]
        self.assertEqual(wind_outward.flips(sheet, turn(flat, {3})), (set(), 0))

    def test_no_module_of_the_kit_has_a_part_inside_out(self):
        modules = sorted((ROOT / 'assets/processed/metal').glob('ff-*.glb'))
        self.assertGreater(len(modules), 130)
        self.assertEqual({m.stem: n for m in modules for n in [wind_outward.wrong(m)] if n}, {})


if __name__ == '__main__':
    unittest.main()
