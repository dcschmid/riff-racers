# Vector font A/B probe (UI/UX sprint 2, package 18)

An isolated Defold 1.14.1 project generator that compares the shipped distance-field fonts (`game/ui/fonts/hud_label.font`, `hud_display.font`) with static runtime vector fonts built from the same TTFs. **Nothing here is part of the game** and nothing in the game or in `./tools/validate` refers to it; the game's `game.project` is never touched.

* `vector_font_ab.py` - stages `build/vector-font-ab/<sdf|vec|vecfx>/`, builds with the pinned `bob.jar`, runs the game's debug engine in a nested Xwayland window, and analyses the pictures (FreeType area coverage as the yardstick). Start with `selftest`; the commands and their meaning are in the file's docstring.
* `summarize.py` - Markdown tables from the JSON results.
* `probe/probe.gui_script` - the in-engine side (scene switch, layout metrics, API check, frame-cost loop).
* Results and the decision: `docs/engineering/ui-ux-sprint-2/06-vector-fonts.md` Part B, data in `docs/engineering/ui-ux-sprint-2/artifacts/vector-fonts/`, pictures in `.../screenshots/package-18/`.

The runs open short-lived Xwayland windows on the desktop and refuse to start (they wait) while the screen is off or locked, because KWin then throttles the windows to 1 fps and timed results would be invalid.
