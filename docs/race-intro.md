# Race introduction

The existing race manager remains the authority: `ready` (with presentation substates `fly`, `grid`, `rev`) → `countdown` → `racing`. No second countdown, lap clock, vehicle controller, weather simulation, renderer or soundtrack player was introduced. Since the UI sprint 2 package 07 follow-up the manager can also hold the grid: `race.hold` (seconds, set by the shell for a solo race whose forecast asks for a weather call, `core/pit/choice.lua hold_seconds`) keeps the phase at `ready` after the opening (or instead of it being skipped) until it runs out, `race_manager.release` (Enter / A / Start / a click on START RACE) ends it, a paused race and the opening do not count it; without `race.hold` nothing changes. `racing.grid_hold=0` turns it off for development.

The manager samples `core/race/intro.lua` on the fixed clock only after the shell presents the loaded race. The 3.5 s flyover starts with an authored birds-eye view and zooms/dollies down into the starting arena. It includes a continuous 0.8 s approach to the grid; the 2.8 s grid sequence follows the actual field and focuses the player; 1.5 s rev-up blends into the exact stationary chase-camera pose. A seeded choice selects one of two authored flights and the side of the grid pass. The normal 3 s HUD lights/digits and GO sound follow. Movement, AI decisions, checkpoint credit, weather progression and lap time remain gated by the existing racing phase. The tick that publishes GO does not advance vehicle simulation ahead of its race clock.

`main/shell.lua` handles presentation/retry/release. `manager.skip_intro` is an idempotent operation: it finishes the presentation once and starts the existing countdown once. Release clears and blocks held physical inputs through the existing input adapter, resets the chase rig, restores split-screen when appropriate and removes the cinematic UI. The input router consumes Enter/Confirm/A before gameplay and suppresses repeated Confirm presses during countdown. Since the UI sprint 2 package 11 a mouse click skips like Enter/A (a double click on the button that started the race does not), every skip is recorded, and Esc/B/Start pressed again within the double-tap window of a skip are the rest of a mashed skip and never open Pause; the controller's Start pauses the countdown (it only started the grid's wait before). The bottom-right skip hint is a key cap with the words of the device in use (ENTER, A or ENTER / A, from `common/hints.lua`) on a dark plate, with a thin line showing how much of the 7.8 s is left (`ui/race/intro.lua`). There are no asynchronous cinematic timers or GUI tween chains to cancel. Focus loss terminates the intro without marking it viewed and enters the existing Pause flow; disconnect/reconnect uses the existing paused proxy lifecycle. Retry reconstructs the session and honours the current intro preference.

The existing `gameplay.race_intro` selector, profile sanitization, save storage and `seen_intros[track_id]` map are reused. Only natural completion reports `seen=true` to the persistent shell, which saves it. Manual skip and interrupted presentation never mark a track viewed. First Time Per Track and Always Skip go immediately to the same normal countdown. Co-op uses a single full-window opening and restores both chase viewports for countdown.

The grid and cards use `session.entries`, `grid_slot`, resolved driver/kart identity and actual kart transforms. No driver has an assumed physical position. Existing directed rivalry rows may label a real rival; no opening grudge is created. Existing start animation clips run through `driver_motion`; visual-only child transforms provide engine vibration. The collision root and controller coordinates never shake. Reduced Motion disables vibration. Three preallocated scaled instances of the existing smoke FX provide subtle rear exhaust; lower particle quality keeps only the player source. The six extra emitters fit the reserve left by `environment/fx.lua`. Existing engine low/high/opponent loops provide rev pitch and gain without allocating duplicate voices. The existing duck hook lowers music during rev-up and is cleared on release.

## Track camera data

Every registered Metal track overlay supplies `intro.paths` (two flights, each two world-space anchors with position, target and FOV). The opening uses 70° FOV from an authored overhead anchor, then narrows to 58° while descending into the starting arena and actual grid. The grid pass and hero pose derive from the live shuffled spawns. All have an authored closer fog alternative: `(0,38,-16) → (3,11,-35)`, targets `(0,0,-12) → (0,2,-10)`. The current weather visibility factor selects it; the existing weather shader/precipitation/lightning continue to render.

| Track / existing ID | Flight A eyes | Flight B eyes | Opening target |
| --- | --- | --- | --- |
| Iron Chorus / `iron_chorus` | (-10,115,-20) → (4,13,-42) | (12,125,-24) → (-3,14,-44) | (0,0,-12) |
| Razorline Riot / `razorline_riot` | (10,105,-20) → (-3,12,-40) | (-12,115,-24) → (3,13,-42) | (0,0,-12) |
| Cathedral Circuit / `cathedral_of_ash` | (-12,125,-20) → (3,14,-43) | (12,135,-24) → (-3,14,-45) | (0,0,-12) |
| Thunderforge / `machine_reign` | (12,140,-32) → (-3,14,-45) | (-12,150,-36) → (3,14,-46) | (0,0,-24) |
| Frostfire Run / `frostfire_run` | (-12,145,-24) → (4,16,-48) | (12,155,-28) → (-4,16,-50) | (0,0,-16) |

Every second anchor aims at `(0,3,-4)`. The repository's cathedral is currently named **Cathedral Circuit**, rather than “Into the Cathedral”; its existing identity/assets are preserved. The flights show the existing starting arena/gantry and skyline, not invented scenery or distant off-track routes. A new track supplies its own overlay anchors; absent cinematic data falls back to the existing immediate countdown.

## Verification tools

- `tests/race_intro.lua`: all five tracks, seeded fields, phase skips/repeated skips, pause, grid immobility, authoritative GO/time, preferences/history and every difficulty's 12-racer lap contract. Registered in `tools/validation/validate.py`.
- `tools/validation/intro_paths.lua`: exports real sampler poses for 48 combinations of player grid slot, flight and pass side per track, each in clear and fog visibility, sampled at 20 Hz.
- `tools/validation/intro_geometry.py`: optional offline QA against processed GLB triangles, including decorative geometry without Bullet collision. Uses QA-only numpy/trimesh/scipy/rtree; no game dependency. Reports sampled clearance plus a conservative continuous segment bound. Meshes and track geometry are not modified.
- `tools/validation/intro_probe.py <engine> full|fly|grid|rev|pad`: real shell selection, native 1280×800 captures, phase assertions and optional virtual Linux Xbox input. `RIFF_TRACK` chooses the actual track using the normal selector with the existing debug unlock. Track identity is asserted against the running race.
- `tools/validation/intro_preferences_probe.py <engine> 1280x800`: edits the real Settings UI, watches an intro, restarts the process and verifies stored history and both auto-skip modes.
- `racing.intro_probe=1`: development-only read-only transition/grid assertions and frame/memory observations. Normal play does not collect measurements.

Native evidence and execution outcomes are recorded in `docs/race-intro-verification.md`.

## Driver reactions at the start

The grid phase (or the countdown when the opening is skipped or off) is where the `pre_race` character reactions fire ([character-reactions.md](character-reactions.md)): one short head/face gesture for drivers near the player, with a glance toward a related rival on the next grid slot. Reactions are one-shot clips on the idle pose, survive the start pose cancel in `driver_motion`, never outlive the countdown by more than their own length and are skipped with the opening like everything else.
