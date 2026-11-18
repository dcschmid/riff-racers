"""Source-level guards of the reduction options (UI sprint 2, package 17; docs/engineering/ui-ux-sprint-2/05-accessibility.md part 7).

The behaviour is measured in tests/ui_calm.lua (recording fake of `gui`) and, for the shell, in the engine with REDUCED MOTION on
(`RIFF_MENU_REDUCED=1`). These checks pin the two habits that would silently bring a slide or a beat back:

* a layer that slides in by `(1 - progress) * distance` goes through `motion.travel`, which is 0 with REDUCED MOTION; a bare offset still
  travels (in 80 ms) after the player asked for none;
* a module that beats, breathes or sweeps by itself reads `calm()` (REDUCED STAGE FLASHES or REDUCED MOTION) or `motion.reduced`.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "game/ui"

SLIDE = re.compile(r"\(1\s*-\s*[A-Za-z_.]+\)\s*\*\s*-?\(?\d|-?\d+(?:\.\d+)?\s*\*\s*\(1\s*-")
MOVER = re.compile(r"set_position|hud\.place\(|\bplace\(|pos\.x\s*=|\.x\s*=")

# Modules whose own animation (a beat, a breath, a flash, a wobble) is part of what they draw. Each must consult the reduction options.
ANIMATED = {
    "intro/screen.lua": "full-screen flash, sweep and glow breath of the opening",
    "intro/timeline.lua": "flash, sweep, logo slam and kick",
    "intro/genres.lua": "genre label slides in from the side",
    "results/hero.lua": "trophy shine and waveform beat",
    "results/banner.lua": "banner equalizer beat",
    "results/podium.lua": "spotlights, shine and confetti",
    "common/controls.lua": "focus halo glide and breath, backdrop equalizer",
    "common/slider.lua": "focused bars breathe, a changed bar flashes white",
    "common/transition.lua": "blocked-press wobble",
    "common/setup/scene.lua": "backdrop equalizer",
    "title/screen.lua": "logo glow and prompt breathe",
    "main_menu/hud.lua": "logo glow breathes",
    "hud/w_groove.lua": "Amplify shake, full-meter shimmer, ready pulse",
    "hud/callouts.lua": "warning pulse",
    "hud/w_callouts.lua": "flank ticks beat",
    "hud/w_position.lua": "ticks beside the place beat",
    "hud/w_map.lua": "minimap halo breathes",
    "coop/lobby.lua": "continue glow breathes",
    "race/screen.lua": "loading dots count up three times a second",
    "main_menu/ambience.lua": "haze, beams and dust drift; REDUCED BRIGHT EFFECTS halves them",
    "title/ambience.lua": "haze, beams and dust drift; REDUCED BRIGHT EFFECTS halves them",
}
CONSULTS = ("calm", "motion.reduced", "motion.travel", "reduced")


class ReductionGuards(unittest.TestCase):
    def test_slides_go_through_motion_travel(self):
        bare = []
        for path in sorted(UI.rglob("*.lua")):
            for number, line in enumerate(path.read_text().splitlines(), 1):
                if SLIDE.search(line) and MOVER.search(line) and "travel(" not in line:
                    bare.append("%s:%d: %s" % (path.relative_to(ROOT), number, line.strip()[:120]))
        self.assertEqual(bare, [], "a slide offset that REDUCED MOTION cannot remove:\n" + "\n".join(bare))

    def test_animated_modules_consult_the_reduction_options(self):
        for relative, what in ANIMATED.items():
            text = (UI / relative).read_text()
            self.assertTrue(any(word in text for word in CONSULTS), "%s (%s) ignores REDUCED STAGE FLASHES / REDUCED MOTION" % (relative, what))

    def test_hand_made_wobble_is_gone(self):
        # A wobble is transition.shake (0 with REDUCED MOTION); a sine of 60 rad/s written out in a screen is not.
        for path in sorted(UI.rglob("*.lua")):
            if path.name in ("transition.lua", "w_groove.lua"):
                continue
            self.assertNotRegex(path.read_text(), r"math\.sin\(\s*[a-z_.]+\s*\*\s*60\s*\)", str(path.relative_to(ROOT)))

    def test_calm_reads_both_options(self):
        text = (UI / "common/calm.lua").read_text()
        self.assertIn("accessibility.reduced_flashing", text)
        self.assertIn("accessibility.reduced_motion", text)


if __name__ == "__main__":
    unittest.main()
