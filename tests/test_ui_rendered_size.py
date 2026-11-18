"""Rendered glyph heights of the UI fonts at the Steam Deck reference (UI/UX sprint 2, J2).

The nominal font size is not the readable size: Valve's guidance is about the height of the glyphs on screen (>= 9 px at 1280x800,
12 px preferred). This test reads the real cap height and x-height from the OS/2 table of the shipped Lato files (pure struct
parsing, no extra dependency) and checks them against the smallest text size the UI allows (`tokens.type.min`, 18 canvas units)
and against the smallest HUD size the player can choose (HUD SCALE 90 %).
"""
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "game/ui/fonts"


def lato_metrics(name):
    data = (FONTS / name).read_bytes()
    count = struct.unpack(">H", data[4:6])[0]
    tables = {}
    for index in range(count):
        tag, _checksum, offset, length = struct.unpack(">4sIII", data[12 + 16 * index:28 + 16 * index])
        tables[tag.decode()] = (offset, length)
    units = struct.unpack(">H", data[tables["head"][0] + 18:tables["head"][0] + 20])[0]
    os2 = tables["OS/2"][0]
    x_height, cap_height = struct.unpack(">hh", data[os2 + 86:os2 + 90])
    return units, x_height, cap_height


def rendered(size_units, canvas_scale, name="Lato-Bold.ttf"):
    """(cap px, x-height px) of text drawn at `size_units` canvas units; canvas_scale = min(w/1280, h/720) of the FIT root."""
    units, x_height, cap_height = lato_metrics(name)
    px = size_units * canvas_scale
    return px * cap_height / units, px * x_height / units


def ui_min_units():
    text = (ROOT / "game/ui/common/tokens.lua").read_text()
    return int(re.search(r"min=(\d+)", text).group(1))


class RenderedGlyphSize(unittest.TestCase):
    def test_font_tables_are_readable(self):
        for name in ("Lato-Bold.ttf", "Lato-BlackItalic.ttf"):
            units, x_height, cap_height = lato_metrics(name)
            self.assertEqual(units, 2000, name)
            self.assertTrue(0.45 < x_height / units < 0.6, name)
            self.assertTrue(0.65 < cap_height / units < 0.8, name)

    def test_menu_minimum_at_steam_deck_resolution(self):
        # 1280x800: FIT scale = min(1280/1280, 800/720) = 1.0, one canvas unit is one pixel.
        cap, x_height = rendered(ui_min_units(), min(1280 / 1280, 800 / 720))
        self.assertGreaterEqual(x_height, 9.0, "lowercase glyphs of the smallest menu text stay >= 9 px at 1280x800")
        self.assertGreaterEqual(cap, 12.0, "capitals of the smallest menu text reach the preferred 12 px at 1280x800")

    def test_menu_minimum_at_1280x720(self):
        cap, x_height = rendered(ui_min_units(), min(1280 / 1280, 720 / 720))
        self.assertGreaterEqual(x_height, 9.0)
        self.assertGreaterEqual(cap, 12.0)

    def test_layout_module_font_table_matches_the_font_files(self):
        # game/ui/common/layout.lua carries the cap and x-height ratios the engine-side layout audit uses; they must be the ones of the shipped fonts.
        text = (ROOT / "game/ui/common/layout.lua").read_text()
        for role, name in (("label", "Lato-Bold.ttf"), ("display", "Lato-BlackItalic.ttf")):
            match = re.search(role + r"=\{size=(\d+),cap=(\d+)/(\d+),x=(\d+)/(\d+)\}", text)
            self.assertIsNotNone(match, role)
            size, cap_n, cap_d, x_n, x_d = (int(v) for v in match.groups())
            units, x_height, cap_height = lato_metrics(name)
            self.assertEqual((cap_n, cap_d), (cap_height, units), role)
            self.assertEqual((x_n, x_d), (x_height, units), role)
            font = (ROOT / ("game/ui/fonts/hud_%s.font" % role)).read_text()
            self.assertEqual(size, int(re.search(r"^size: (\d+)", font, re.M).group(1)), role)

    def test_menu_minimum_at_desktop_sizes(self):
        # The same 18 unit floor on the FIT canvas at the desktop windows: the scale only grows with the window.
        for width, height in ((1920, 1080), (2560, 1440), (2560, 1600)):
            cap, x_height = rendered(ui_min_units(), min(width / 1280, height / 720))
            self.assertGreaterEqual(cap, 13.0)
            self.assertGreaterEqual(x_height, 9.2)

    def test_smallest_hud_scale(self):
        # HUD SCALE 90 %: the one explicit player choice below the 18-unit floor; capitals must stay >= 9 px (Valve minimum).
        cap, x_height = rendered(ui_min_units() * 0.9, 1.0)
        self.assertGreaterEqual(cap, 9.0, "HUD capitals at 90 % stay above Valve's 9 px minimum")
        self.assertGreaterEqual(x_height, 8.0, "HUD lowercase at 90 % is documented as 8.3 px (below 9 px; HUD copy is capitals)")

    def test_hud_scale_options_never_go_below_ninety(self):
        schema = (ROOT / "game/core/preferences/schema.lua").read_text()
        values = re.search(r'"hud_scale".*?values=\{([0-9, ]+)\}', schema).group(1)
        self.assertGreaterEqual(min(int(v) for v in values.split(",")), 90)


if __name__ == "__main__":
    unittest.main()
