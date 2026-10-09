# Pre-race setup UI

World Select, Track Select, Race Difficulty and Driving Assists use one native
Defold GUI system derived from the title and main menu. The existing shell GUI
resource, atlases, licensed Lato fonts, content models, profile API, navigation
repeat and app commands are preserved. No imported bitmap, material, shader,
dependency or scene collection is added.

## File map

The screens are created at runtime; `game/ui/shell.gui` is unchanged.

| Area | Lua files under `game/ui/` |
| --- | --- |
| World/Track Select | `track_select/layout.lua`, `world.lua`, `track.lua`, `rail.lua`, `screen.lua` |
| Race Difficulty | `difficulty/layout.lua`, `cards.lua`, `detail.lua`, `screen.lua` |
| Driving Assists | `assists/screen.lua`, `panel.lua` |
| Shared setup presentation | `common/setup/tokens.lua`, `surface.lua`, `skin.lua`, `scene.lua`, `flow.lua` |
| Existing components extended | `common/view.lua`, `controls.lua`, `glow.lua`, `main_menu/surface.lua` |
| Stable stage camera | `showcase/pose.lua` |

Regression coverage is in `tests/setup_motion.lua`, `tests/ui_motion.lua` and
`tools/validation/pre_race_probe.py`; `tools/defold` exposes the native probe.
The companion architecture document is `docs/ui-architecture.md`.

## Shared presentation

`game/ui/common/setup/` contains:

- `tokens.lua`: title cyan/magenta/orange palette, text colors, spacing and motion.
- `surface.lua`: eight cached procedural textures, 2 MiB RGBA, using the
  existing main-menu clipped panel generator with optional height, edge and frame
  settings. Default main-menu output is unchanged.
- `skin.lua`: headings, readable text, panels, selected rows, primary/secondary
  buttons, preview frames and pointer arrows. Components retain `view.button`'s
  focus, disabled, command and hit-testing contracts.
- `scene.lua`: dim live showcase, restrained main-menu beams/haze/floor curves,
  waveform and a full-width footer. Paused Assists dims the frozen race instead.
- `flow.lua`: clock-derived grouped entrance/departure, same-screen swap and
  device-aware input hints. No timers or independent animation callbacks.

Focus uses a cyan outline, brighter text, a chevron or radio ring and at most an
eight-unit nudge / 1.5% text enlargement. Committed difficulty retains a filled
radio and warm frame when focus moves elsewhere; browsing a tier only previews
its details. Primary actions stay warm and stronger than secondary buttons.
Locked tracks retain readable labels, a lock icon and their actual unlock reason.

`common/controls.lua` offers an opt-in rounded switch. ON has a bright right knob
and ON text; OFF has a visible muted left knob and OFF text. Both are selectable.
The exponential switch time constant is 0.05 s, settling in about 0.15-0.20 s.
The larger detail switch also supports pointer input. Existing non-rounded toggle
callers keep their previous behavior. The shared disc texture is 128x128 for
smooth switch ends and radio indicators.

Entrance lasts 0.28 s with 0.045 s layer stagger; input is available during it.
Departure lasts 0.20 s and sends its command once while ignoring further input.
Back reverses slide direction. Preview/detail updates use 0.18 s motion and stat
bars use 0.28 s easing. Rebuilding a screen preserves its entrance clock and focus;
changing a world/track clears the completed departure guard before rebuilding.

## Layout and data

The GUI keeps the existing centered 1280x720 parent with native ADJUST_FIT. Titles
and decision columns remain inside a 52-unit canvas margin; type fitting protects
long titles and contextual track labels. Preview frames retain 16:9. Wider/taller
windows gain background space without stretching cards. Background and footer use
`frame.get()` visible bounds; the footer moves to the actual bottom on resize.
No extra 21:9 layout or resolution-specific texture is needed.

Select screens group progress/intensity and status on the left, a large preview on
the right, two actions below the left cards and the track rail below the preview.
Difficulty has five tier rows, a persistent selected/assist summary and a right
detail card containing preview, three stats, description and three actions.
Assists has two explanatory switch rows, a progression reassurance card, retained
difficulty summary and a consequence-focused detail card.

All values come from the existing pure models and runtime catalog. The repository
currently registers one world containing five tracks. World Select therefore
labels its five slots **TRACKS IN THIS WORLD** and disables world arrows while
only one world exists. It does not invent four locked worlds. Track Select's rail
is interactive and may browse locked tracks, but confirmation remains blocked.
Multiple-world selection still uses the existing catalog/model wrapping logic.

Keyboard WASD/arrows, Enter/Space and Escape retain their existing bindings.
Controller D-pad/stick, A/B and device-aware hints retain the central navigation
map and neutral-across-screen rule. Tier focus previews; confirm commits. Assist
confirm/left/right toggles immediately save. Left/right on Back does nothing.
Settings/Pause origins and next-race assist snapshots are preserved.

## Verification

`tests/setup_motion.lua`, included by `tests/ui_motion.lua`, checks safe bounds at
1280x720, 1366x768, 1920x1080, 2560x1440, 1920x1200 and 2560x1080, the stable setup
camera target, frame transparency and premultiplied texture buffers. Existing
select/setup models verify progression, trophy, tier and assist data.

Native probes use isolated save profiles and remove those saves on exit:

```sh
./tools/defold select-shots --sizes 1920x1080 --cases fresh,mixed,perfect
./tools/defold setup-shots --sizes 1920x1080 --cases difficulty,assists,settings,rebuild
./tools/defold pre-race-smoke --cases keyboard,gamepad
./tools/defold pre-race-smoke --cases layout --sizes 1920x1080,2560x1440,1920x1200,2560x1080
./tools/validate
./tools/defold build
./tools/defold smoke
./tools/defold input-smoke
```

`pre-race-smoke` checks the main-menu-to-race journey, held confirmation, all five
commits, locked refusal, pointer arrows/rail/switches, assist adjustment, return
flow, Legendary's 12-racer launch, persisted settings and a 240-node ceiling.
Gamepad mode uses a temporary Xbox-compatible Linux uinput device and the real
Defold input driver. Run gamepad probes sequentially. Layout mode captures every
screen and reloads saved state without launching a race. Screenshot evidence is
generated under ignored `build/evidence/pre-race/`; it is not a runtime asset.

The native stage and existing track preview atlas remain the visual sources.
The atmosphere deliberately stays quieter than the supplied concept art; there
is no photographic backdrop or added fire/bloom treatment in track previews.
Xvfb captures establish layout and behavior, not physical GPU performance or a
physical controller hardware certification.
