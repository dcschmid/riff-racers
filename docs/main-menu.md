# Main-menu presentation

The main menu uses the title screen's official logo, neon palette and existing live
concert stage. The left column has a restrained brand/tagline and six angled HUD
panels; the right column keeps the stage above RACE THE RHYTHM, the supporting line,
live Fans and the existing equipped profile line. A device-aware keycap strip sits
inside the lower safe area. The app commands, progression, focus order and input
repeat/neutral rules are preserved.

## Files and assets

- GUI authoring resources: no `.gui` changes. `game/ui/shell.gui` already registers
  the official `title_logo` atlas and licensed Lato display/label fonts.
- `game/ui/main_menu/screen.lua`: composition, six-command dispatch, guarded leave.
- New `layout.lua`, `surface.lua`, `panels.lua`, `hud.lua`, `ambience.lua` beside it:
  geometry, native procedural surfaces, focus styling, branding/help, ambient motion.
- `game/ui/showcase/pose.lua` and `stage.script`: additive main-menu camera pose and
  title-style light pools; existing title, garage and other-menu paths remain.
- `game/ui/showcase/title_stage.glsl`: main-menu-only multicolour LED cells, warm
  continuous waveform and graphic floor trim. No geometry/export changes.
- New `game/ui/showcase/menu_sky.glsl`, `game/render/sky.fp` and `sky.material`:
  procedural venue silhouette/windows in the existing sky pass, behind live models.
  `menu_sky` defaults to zero; other scenes retain their previous sky.
- `tests/ui_motion.lua`, `tools/validation/menu_shots_probe.py` and `tools/defold`:
  bounds/alpha/camera contracts and reproducible native captures/navigation checks.
- `game.project`: resource-slot capacity raised from 2048 to 8192 after the old
  limit blocked SOLO race loading and direct-race smoke. The current resource graph
  contains 5347 unique nodes. Gameplay rules are unchanged.

No bitmap assets, fonts, atlases, models or dependencies were added. The two cached
panel textures are generated once at runtime: 512×64 RGBA each, 256 KiB combined.
The existing shared small glow/beam/arc textures are reused. The source logo and
all `assets/source` files remain untouched.

The logo remains 2048:682 with transparent alpha, from
`assets/processed/ui/riff-racers-logo.png` through `game/ui/title/logo.atlas`.
The dedicated compiled page is 2048×1024, approximately 8 MiB RGBA, with existing
linear filtering and default lossless compression. Its legal provenance and
losslessly optimized runtime copy are documented in [title-screen.md](title-screen.md).

## Focus, transitions and idle

Idle panels have navy translucent interiors, subdued cyan/magenta edges, opposing
clipped corners and sparse dots. Focus crossfades a cyan-to-magenta surface, reveals
the chevron/edge slash, increases glow, brightens the label, shifts the panel eight
canvas units right and slightly enlarges its text. Exponential damping reaches
95% in about 165 ms. The existing button hit/command API remains active.

The brand enters over 60–380 ms, tagline 170–460 ms, panels from 200 ms with 45 ms
stagger, theme 380–750 ms and help 180–480 ms. Input is available immediately; the
focused row remains visible during entrance. Confirm flashes its glow and fades/
slides the menu for 230 ms before posting the original command exactly once.
Escape follows the same leave back to the title.

Idle uses slow beam/pool movement, faint logo breathing, a selected-panel sweep,
16 sparse dust nodes, skyline-window breathing, LED pulse/wave motion and three
graphic racing curves. No timers, animation callbacks, blur, new render targets or
bloom pipeline were introduced. Clock-derived animations are discarded on leaving;
the shell carry preserves clock/leave state across same-screen rebuilds.

## Scaling

The existing centered 1280×720 `ADJUST_FIT` root supplies uniform scale.
`frame.get()` supplies actual visible bounds, including extra ultrawide width and
tall-window height. The left margin is 68 canvas units from the visible edge;
the help follows the visible bottom edge and the theme follows the visible right.
The logo width caps at 500 canvas units and its height follows the source ratio.
All six panels retain 48-unit height and 58-unit spacing.

The live stage uses the title's long lens with its center at 71.5% of window width
and 59.5% of window height. Below 16:9, vertical FOV widens to preserve horizontal
coverage. Background layers cover the full visible area; critical GUI copy remains
inside safe bounds. The outer right lighting tower may crop at 16:9/16:10 as scenery.

## Validation

Native captures and acknowledged input passed at 1280×720, 1366×768, 1920×1080,
2560×1440, 1920×1200 and 2560×1080. Each tested early WASD navigation, arrow keys,
Enter, Escape, a different focused row and title→menu reentry. Every main-menu
view used the same 115 nodes with no console errors or missing resources.
Pure contracts also cover 1024×768, source-logo ratio, panel/footer separation,
stage projection and guarded premultiplied panel alpha.

`./tools/validate` passed the registry/gameplay/Lua checks and all 137 Python tests.
The Defold 1.13.2 build passed. Actual-engine `smoke` completed three validated laps
for all five drivers; `input-smoke` passed acceleration, charged drift/boost, pause/
resume and restart. `menu-smoke` passed the complete keyboard journey, SOLO race
loading/return, nested screens, all credits pages and Quit. `menu-gamepad-smoke`
passed through a Linux virtual Xbox driver: A/B/Start, D-pad, analog sticks, race
pause/return, Controls/Settings, credits bumpers, Garage and disconnect handling.
No physical controller was available.

Additional native checks opened all six menu commands and returned, seeded 900 Fans
and a NEW reward through the existing QA profile path, held confirm across a screen
transition and reopened the menu seven times with stable node counts. The isolated
main-menu captures/actions/controller checks reported no console errors. The older
standard race probe encountered debug-port conflicts when run alongside another
probe; the isolated menu probe allocates its own ports.

A native 1920×1080 OpenGL run on AMD Radeon 780M reported approximately 58–60 FPS
with VSync during a ten-second idle check. F1 overlay rebuilds preserved focus and
115 nodes, and the run reported no errors. This is a short desktop check, not a
benchmark for every resolution or device.

Reproduce captures with:

```sh
./tools/defold menu-shots --sizes 1280x720,1366x768,1920x1080,2560x1440,1920x1200,2560x1080
```

The probe isolates its profile and debug service/profiler ports, and deletes its
save files on exit. Captures/logs go to `build/evidence/main-menu/<size>`; temporary
review captures and isolated build folders are removed after this task.

## Visual limits and next refinement

Glow, haze and beams use lightweight native GUI textures; they have no volumetric
occlusion. Floor accents are graphic light rather than mirrored reflections. The
stage keeps its existing stylized geometry; no masters were rebuilt or decimated.
A future art pass could tune cymbal/drum materials and stage fixture placement
against scene profiling, then consider music-driven LED motion. Physical controller
hardware review remains separate from the actual Linux virtual-driver checks.

Implementation references: [GUI layouts/FIT](https://defold.com/manuals/gui-layouts/),
[GUI texture/API](https://defold.com/ref/stable/gui/),
[materials/constants](https://defold.com/manuals/material/),
[gamepads](https://defold.com/manuals/input-gamepads/),
[resource capacity](https://defold.com/manuals/project-settings/#resource).
