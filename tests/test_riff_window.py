"""Static contract of the riff_window native extension (UI/UX sprint 2, real window-manager fullscreen on Linux).

The extension is compiled by the Defold extender, which this test cannot run; it pins the things that broke or could break silently:
the manifest must not add a static X11 library (a static libX11.a drags in xcb and the engine link fails), every platform needs the stub
branch, the Lua surface must match what game/core/preferences/wm_fullscreen.lua calls, and game.project must not name the extension
(extensions are found through ext.manifest; game.project stays under owner approval).
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "native/riff_window"


class RiffWindowExtension(unittest.TestCase):
    def test_manifest_has_no_static_x11_library(self):
        text = (EXT / "ext.manifest").read_text()
        self.assertRegex(text, r'name:\s*"RiffWindow"')
        self.assertIsNone(re.search(r"^\s*libs\s*:", text, re.M), "libs: [X11] pulls in libX11.a and breaks the engine link (undefined xcb_*)")

    def test_source_registers_the_lua_surface(self):
        source = (EXT / "src/riff_window.cpp").read_text()
        for name in ("available", "set_fullscreen", "is_fullscreen"):
            self.assertIn('{"%s"' % name, source)
        self.assertIn('MODULE_NAME "riff_window"', source)
        self.assertIn("DM_DECLARE_EXTENSION(RiffWindow, Register, 0)", source)      # the name in ext.manifest; the 8-argument form is deprecated since Defold 1.14.2

    def test_other_platforms_compile_a_stub(self):
        source = (EXT / "src/riff_window.cpp").read_text()
        self.assertIn("#if defined(DM_PLATFORM_LINUX)", source)
        self.assertIn("#else", source)
        self.assertIn('"unsupported platform"', source)

    def test_lua_wrapper_calls_only_what_exists(self):
        wrapper = (ROOT / "game/core/preferences/wm_fullscreen.lua").read_text()
        used = set(re.findall(r"m\.(\w+)", wrapper))
        self.assertEqual(used, {"available", "set_fullscreen", "is_fullscreen"})

    def test_game_project_does_not_reference_the_extension(self):
        project = (ROOT / "game.project").read_text()
        self.assertNotIn("riff_window", project)
        self.assertNotIn("RiffWindow", project)


if __name__ == "__main__":
    unittest.main()
