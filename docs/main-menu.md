# Main menu

The core actions are QUICK RACE, WORLD CHAMPIONSHIP, MY RACING CAREER, CO-OP,
SETTINGS, CREDITS and QUIT. A saved active championship adds CONTINUE CHAMPIONSHIP
immediately below Quick Race. Quick Race opens Track Select directly; World
Championship opens a single setup: twelve driver cards, five difficulties and a permanently visible Start action. Only multiple installed worlds expose a separate optional world picker. Tab and controller bumpers jump between sections.
See [world-championships.md](world-championships.md) for career, resume and trophies.

The second UI iteration uses the same neutral native button roles as Race Setup and Pause:
cyan with dark text for the primary QUICK RACE action, dark navy for secondary actions, a separate
focus bar and bright readable text. Focus does not move the click target or change font size.
The official Riff Racers logo, existing concert showcase, brand artwork and ambient modules remain.
World-specific content does not determine button colour or navigation.

## Implementation

- `game/ui/main_menu/screen.lua`: composition, lifecycle, input and guarded 230 ms leave.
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
