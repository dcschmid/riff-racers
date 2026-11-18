"""Source-level layout rules of UI sprint 2, package 03 (docs/engineering/ui-ux-sprint-2/02-design-system.md part C).

The measured rules (glyph heights, clipping, overlap, contrast on the screenshot) run in the engine (`./tools/defold layout-shots`) and in
tests/ui_layout.lua. These checks pin the two decisions that would silently regress in source: toggle labels name their colours, and character-count wrapping does not spread.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "game/ui"


def lua_files():
    return sorted(p for p in UI.rglob("*.lua"))


class LayoutRules(unittest.TestCase):
    def test_round_toggles_name_their_label_colours(self):
        # White is the default label colour; on the orange assist track it measured 2.5:1. A round toggle must say label_on (the colour of the word ON).
        calls = 0
        for path in lua_files():
            text = path.read_text()
            if path.name == "controls.lua" and path.parent.name == "common":
                continue
            for match in re.finditer(r"controls\.toggle\(", text):
                window = text[match.start():match.start() + 340]
                if "round=true" in window:
                    calls += 1
                    self.assertIn("label_on=", window, "%s: round toggle without label_on" % path.relative_to(ROOT))
        self.assertEqual(calls, 3, "the two Assists toggles (card, detail switch) and the Settings toggle: a new round toggle must be added here with its label colours")

    def test_no_screen_wraps_copy_by_character_count(self):
        # A character count says nothing about the width of a proportional font. Text wraps with credits/wrap.lua on measured widths through layout.paragraph
        # (measured wrap, widow control, "..." instead of lost lines); widgets.wrap, the old character-count wrapper, is gone and must not come back.
        for path in lua_files():
            self.assertNotIn("widgets.wrap(", path.read_text(), str(path.relative_to(ROOT)))
        self.assertNotIn("function M.wrap(", (UI / "common/widgets.lua").read_text())
        users = [str(p.relative_to(UI)) for p in lua_files() if "layout.paragraph(" in p.read_text()]
        for expected in ("assists/panel.lua", "assists/screen.lua", "track_select/track.lua", "track_select/world.lua", "results/upnext.lua", "difficulty/detail.lua"):
            self.assertIn(expected, users)

    def test_safe_margins_have_one_source(self):
        # The numbers live in common/frame.lua; the HUD and the setup tokens read them (tests/ui_layout.lua pins the values).
        self.assertIn("frame.MARGIN.hud", (UI / "hud/layout.lua").read_text())
        self.assertIn("frame.MARGIN.setup", (UI / "common/setup/tokens.lua").read_text())
        self.assertNotRegex((UI / "hud/layout.lua").read_text(), r"SAFE_X,M\.SAFE_Y=\d")


try:
    import numpy as np
    sys_path_ok = True
except ImportError:      # the pixel module needs numpy and Pillow; the engine-side rules above do not
    np = None


@unittest.skipIf(np is None, "numpy is not installed")
class PixelContrast(unittest.TestCase):
    """tools/validation/layout_pixels.py: exact text colour from the engine against the background of the picture."""

    @classmethod
    def setUpClass(cls):
        import sys
        sys.path.insert(0, str(ROOT / "tools/validation"))
        import layout_pixels
        cls.px = layout_pixels

    def test_wcag_black_on_white(self):
        ring = np.full((40, 3), 255.0)
        median, worst = self.px.exact_contrast((0, 0, 0), 1.0, ring)
        self.assertAlmostEqual(median, 21.0, places=2)
        self.assertAlmostEqual(worst, 21.0, places=2)

    def test_foreground_is_exact_not_estimated(self):
        # text.primary (245,247,255) on surface.base (12,18,34)
        ring = np.tile([12.0, 18.0, 34.0], (40, 1))
        median, _ = self.px.exact_contrast((245 / 255, 247 / 255, 1.0), 1.0, ring)
        self.assertAlmostEqual(median, 17.45, places=1)      # text.primary on surface.base, WCAG

    def test_worst_background_is_the_brighter_tail_for_light_text(self):
        ring = np.vstack([np.tile([12.0, 18.0, 34.0], (30, 1)), np.tile([200.0, 200.0, 200.0], (10, 1))])
        median, worst = self.px.exact_contrast((1.0, 1.0, 1.0), 1.0, ring)
        self.assertLess(worst, median)

    def test_alpha_blends_with_the_background(self):
        ring = np.tile([0.0, 0.0, 0.0], (40, 1))
        full, _ = self.px.exact_contrast((1.0, 1.0, 1.0), 1.0, ring)
        half, _ = self.px.exact_contrast((1.0, 1.0, 1.0), 0.5, ring)
        self.assertLess(half, full)

    def test_rectangle_without_ink_is_not_located(self):
        flat = np.full((60, 200, 3), 30, dtype=np.uint8)
        inner, ring = self.px.regions(flat, [50, 20, 120, 40], 60)
        self.assertLess(self.px.ink_presence(inner, ring), self.px.UNLOCATED)
        flat[30:50, 60:110] = 250      # bright glyph rows inside the rectangle
        inner, ring = self.px.regions(flat, [50, 20, 120, 40], 60)
        self.assertGreater(self.px.ink_presence(inner, ring), self.px.UNLOCATED)


if __name__ == "__main__":
    unittest.main()
