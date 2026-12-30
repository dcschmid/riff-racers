# Main menu

The core actions are QUICK RACE, WORLD CHAMPIONSHIP, MY RACING CAREER, CO-OP,
SETTINGS, CREDITS and QUIT. A saved active championship adds CONTINUE CHAMPIONSHIP
immediately below Quick Race. Quick Race opens Track Select directly; World
Championship opens a single setup: twelve driver cards, five difficulties and a permanently visible Start action. Only multiple installed worlds expose a separate optional world picker. Tab and controller bumpers jump between sections.
See [world-championships.md](world-championships.md) for career, resume and trophies.

The second UI iteration uses the same neutral native button roles as Race Setup and Pause:
cyan with dark text for the primary QUICK RACE action, dark navy for secondary actions, a separate
focus bar and bright readable text. Focus does not move the click target or change font size.
The official Riffcharged Racing logo, existing concert showcase, brand artwork and ambient modules remain.
World-specific content does not determine button colour or navigation.

## Package 04 (UI sprint 2): what the menu offers, and what it does when a command is refused

- The seven core rows are the modes and places the game really has (`ui/main_menu/model.lua` `CORE`; `tests/ui_main_menu.lua` pins that each command has a
  handler in `game/app`). There is no time trial, driver or kart select state in the menu: those states are reserved in `flow.lua` and never entered.
- CONTINUE CHAMPIONSHIP is the first, pre-focused row only for a series that `championship_flow.continue()` would really resume
  (`model.resumable`: world installed, track list unchanged, every driver still in the roster). A series it would refuse is not offered; the World
  Championship hub still shows it and explains the refusal. The test runs both against the same series.
- A command the flow refuses (for example a failing save) keeps the screen. The menu used to stay faded out and ignore all input; it now comes back
  (`model.returns`: 0.2 s after a message, 1.5 s without) with the refusal cue and the flow's own message in the shared warning banner.
- A pointer moving over a button focuses it on the main menu, in the pause menu (list and dialog) and in Driving Assists (`input_router` sends `hover` only for the screens in
  `ui/common/hover.lua`, `view.hover`, `focus.hover`); a click still chooses. Keys and the pad keep the focus where they put it while the pointer rests. The other screens ignore
  pointer motion on purpose (their focus drives the 3D showcase, the shown tier, scrolling or a category: `hover.lua` names the reasons).
- QUIT asks first: Enter, a click, a drifted pointer or Up from the first row (the list wraps) open the pause menu's confirmation card (`QUIT RIFFCHARGED?`, STAY focused, `YES, QUIT`);
  Back and STAY close it and return the focus to QUIT; only YES quits (`model.act`).
- REDUCED MOTION: the rows, logo, tagline and theme panel no longer slide (`motion.travel`), and the leave sends its command after the short fade instead of 230 ms.

## Implementation

- `game/ui/main_menu/screen.lua`: composition, lifecycle, input, guarded 230 ms leave, hover and the return after a refused command.
- `model.lua`: pure action list, `resumable`, `returns` (Lua test `tests/ui_main_menu.lua`).
- `panels.lua`: seven/eight `common/buttons.lua` buttons, focus damping and clock-based entrance.
- `layout.lua`: FIT bounds, 40-unit buttons and 46-unit spacing; visible-edge logo/help placement.
- `hud.lua`: existing official logo, genre-neutral tagline, larger music-mechanic subtitle and Fans.
- `ambience.lua`: existing lightweight background effects, without added render targets or geometry.
- `game/ui/common/buttons.lua`: shared primary, secondary and destructive action palettes using
  pure `common/tokens.lua`; existing `view.button`, command, focus and picking APIs remain authoritative.

The logo keeps its 2048:682 aspect ratio and existing atlas/fonts/provenance. No new bitmap,
font, atlas, model, shader, game dependency or project setting is needed for this iteration.
The earlier stage camera/lighting and rendering resources remain unchanged.

## Motion and sizing

The 1280×720 canvas uses native ADJUST_FIT. `frame.get()` supplies the actual visible bounds;
extra ultrawide width belongs to the existing background, while the footer stays near the visible bottom.
The buttons retain a stable size and position during focus changes. A short entrance can fade/slide
content, but input is available immediately; leaving remains guarded against duplicate commands.
Same-screen rebuilds retain the opted-in clock and focus. There are no new timers or callbacks.

The earlier five-action UI checks at 1280×720, 1024×768, 1920×1080 and 2560×1080 reported 86 main-menu nodes and stable reentry. Championship navigation now adds the dedicated career/championship actions and optional Continue; see [the delivery report](world-championship-delivery.md) for current native evidence. Further
controller journeys, screenshots and limitations are recorded in [the second iteration](ui-second-iteration.md).
A node count is not a GPU performance measurement.

```sh
./tools/defold menu-shots --sizes 1280x720,1024x768,1920x1080,2560x1080
./tools/defold menu-smoke
./tools/defold menu-gamepad-smoke
```

The probes use isolated profiles and native engine input. Virtual Linux gamepads exercise the real
Defold driver; physical controller-family certification remains separate. The detailed baseline
for the previous design remains in the [UI audit](ui-ux-audit.md).
