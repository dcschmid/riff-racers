# Riff Racers UI design system (type scale, display, motion)

One short reference for the rules every shell screen, the race HUD and the ceremony follow. The detailed architecture is in
[ui-architecture.md](ui-architecture.md); world-specific decoration is in [ui-fourth-iteration.md](ui-fourth-iteration.md).
Nothing here is genre specific: Core roles (focus, status, action, input, timing, type, layout) never come from a world theme.

## Display reference

* GUI canvas: **1280 x 720** units under one `ADJUST_FIT` root; `common/frame.lua` supplies the real visible bounds
  (`x0..x1`, `y0..y1`) so backgrounds, footers and help bars pin to the true window edges.
* Smallest primary reference: **Steam Deck, 1280 x 800 (16:10)**. At that size the canvas scale is exactly 1.0, so one canvas unit
  is one physical pixel and a 18-unit label is 18 px. The extra 80 px of height become 40 px above and below the canvas, filled by the
  full-bleed backgrounds; footers sit on the real bottom edge.
* Layout checks run at 1280 x 800, 1280 x 720 (compact 16:9), 1920 x 1080, 2560 x 1440 and the 16:10 desktop sizes
  (`tests/ui_motion.lua` bounds, `tests/hud_ui.lua` at seven sizes, native `*-shots` probes with `--sizes`).
* `game.project` is unchanged: fullscreen start stays; display mode is a Settings option that restarts once.

## Type scale

| Role (`common/tokens.lua` `type`) | Units | Use |
|---|---|---|
| `title` | 56 | screen titles (display font) |
| `heading` | 44 | hero numerals and headings |
| `button` | 24 | button labels |
| `body` | 22 | running text |
| `caption` / `min` | **18** | captions, table headers, hints, kickers, help bars: the smallest text that exists |

**Rule: no shell or HUD text is smaller than 18 units** (the HUD's 90 % scale option is the one explicit player choice that goes below
it). The rule is enforced where text is created, not by convention:

* `common/view.lua` `view.text` raises any requested size below `type.min` to `type.min`; `setup/skin.lua` `skin.display` does the same
  for the display font.
* `common/controls.fit` (and `results/layout.fit`, which delegates to it) shrinks a string to its column but **never below 18 units**;
  if it still does not fit, the string is cut and ends in `...` (UTF-8 safe).
* `hud/ui.lua` `ui.put` applies the same floor to HUD labels with a `maxw`, then truncates.
* `tests/test_ui_type_scale.py` (part of `unittest discover`) fails on any literal text size below 18 in `game/ui` (excluding the
  developer debug overlay), so the source never advertises a size the player does not get.

Consequences for layouts: leave about 22 units of line pitch for 18-unit text, size columns for real Lato metrics (use
`controls.fit` / `resource.get_text_metrics`, not character counts) and prefer shorter copy over smaller type.

## Surfaces, colour, controls

* Palette and roles: `common/tokens.lua` (`brand`, `text`, `surface`, `action`) shared by the HUD and the shell; selection always has a
  shape cue (bar, marker, check, underline), never colour alone. Strong UI Focus raises contrast further.
* Buttons: `common/buttons.lua` over `view.button` / `button_style.lua`; focus uses one 55 ms constant; disabled buttons stay
  focusable, play the disabled cue and never return a command.
* Panels, previews, glows: `common/setup/skin.lua`, `surface.lua`, `glow.lua`; icons are drawn from boxes in `common/icons.lua`.
* Worlds may decorate (accent, background motif, ambience) through `common/theme.lua`; they never change focus, status or geometry.

## Motion

* Every animation is a pure function of a clock (`view.time`, a carried reveal clock, or the HUD wall clock). There are no timers, tweens
  or listeners to leave behind after a skip or rebuild.
* Durations stay in the 150-300 ms window for transitions (`common/transition.lua`); reveal pages last 0.8-3 s and can be skipped with
  Confirm/Back; the action row is usable after a 0.3 s guard whatever is still revealing.
* **Reduced motion** (Settings > Accessibility > REDUCED MOTION, default off, stored in the preference profile):
  * `common/motion.lua`: `motion.set_reduced(bool)` is applied by `app/preferences.apply`. While set, every `motion.seg` window collapses
    to an 80 ms linear fade (springs and overshoot disappear, count-ups settle at once) and `motion.travel(distance)` returns 0, so slides
    become fades. Used by screen entrances/leaves (`setup/flow`, `chrome`), the results reveal, the HUD callouts, position pulse,
    finish card and countdown (they are built on `seg`), `transition.shake` (no wobble) and `view.finish` (no scale pop).
  * `common/calm.lua` returns true for REDUCED MOTION **or** REDUCED STAGE FLASHES; decorative ambience checks it: title/main-menu haze and
    light drift freeze, confetti is not spawned, spotlights stop breathing, the championship podium camera cuts instead of sweeping.
  * Unchanged by design: gameplay, race timing, input, audio, and the information that animations carry (the values still change).

## Adding or changing a screen

1. Build text with `view.text` / `skin.text` / `P.text`; never set a scale smaller than 18/22 on a label node by hand.
2. Derive motion from the screen clock with `motion.seg`; offsets go through `motion.travel`.
3. Take colours from `common/tokens.lua` or the resolved theme; take geometry from `common/frame.lua` for anything that must reach a
   screen edge.
4. Keep a view under about 240 nodes; stage screens (crowd, confetti, tables overlay) measure 234 (hub), 398 (race finish) and 430 (finale) of the 1024 `shell.gui` budget, so stay below about 500.
5. Add a pure model for the data, and put its assertions in `tests/`; native captures are for the picture, not for the logic.

## Stage language (added with UI Rework 2.0)

Show screens (hub, driver select, race finish, finale) are broadcast scenes, not forms: the 3D stage carries the picture and the GUI adds a **left text column**
(kicker, name, your result), **plates on the real podium steps**, and one bold primary button. Shared pieces live in `ui/stage/` (`shade`, `beams`, `crowd`, `confetti`, `fireworks`);
all are generated GUI nodes driven by the view clock and stay silent under REDUCED STAGE FLASHES / REDUCED MOTION (`common/calm`).
* One primary action per screen, focused on entry; secondary actions never repeat it. A reveal is skippable once (Confirm/Back); after that every press does what its button says.
* Full tables are overlays on the same screen (Y / Tab opens, B closes), never a separate station.
* Text keeps the 18-unit floor; names that do not fit are cut with `...`, never shrunk (`controls.fit`).
* A driver is represented by exactly one of: own 3D rig, or approved concept art (`presentation/concept`). Never by another character.
* Dev-only capture switches: `racing.show_hold`, `racing.show_tables`, `racing.show_clip`, `racing.show_pos` (all ignored in release builds).
