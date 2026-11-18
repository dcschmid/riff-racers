# Settings system

The Settings screen uses the neutral Core buttons/panels, existing concert showcase and setup flow.
A category rail, seven visible option rows and a measured description/preset panel provide one layout
for Audio, Controls, Graphics, Gameplay, Accessibility and Credits. The mouse wheel reaches offscreen
options; keyboard/controller focus stays visible. [Third UI iteration](ui-third-iteration.md) records the
November 4 presentation update and its native evidence. The background uses a calmer stage
camera and darker overlay; menus and race HUD always render at native resolution.

## Ownership and extension

`game/core/preferences/schema.lua` owns labels, descriptions, defaults, bounds,
steps, allowed values and desktop availability. `bindings.lua` owns actual input
sources, conflict checking and sanitization. `runtime.lua` applies the profile to
audio, pacing and rendering. `game/core/progression/profile.lua` retains its public
API and existing protected save/backup policy. The Settings GUI model selects
definitions; it does not own defaults. Extend these modules rather than adding a
second preference store or screen-specific application logic.

The five original audio values remain at the profile root. New values live under
`preferences`, whose format version is 1; progression schema remains 4. Loading
old profiles fills missing values, preserves valid values including `false`, zero
and audio values between slider steps, and bounds invalid numeric input. Existing
Fans, unlocks, trophies, loadouts, records, difficulty and intro history remain
untouched. The historical `deadzone` field is retained for compatibility; it was
read-only and did not control the former native 20% gate. The new steering default
preserves that actual gate. See [save-migrations.md](save-migrations.md).

Changes apply and save through the existing application preferences boundary.
The screen reads the existing profile module's `pending` and `read_only` flags. It briefly shows SAVED,
retains NOT SAVED after a failed write even when Settings is reopened, and offers RETRY SAVE through the
same `save_settings` command. PROFILE PROTECTED explains that changes work only for this session and
keeps the original save protected. Unrelated update-launcher notices are shown in context, not as save failures.
Category reset, binding reset and reset all ask for deliberate confirmation,
defaulting to KEEP. Reset all changes preferences and driving assists only; it
does not erase progression or force a replay of the intro.

## Available options

| Category | Real behavior |
| --- | --- |
| Audio | Master, Music, SFX, Ambience and UI in 5% steps, including silence at 0%. Menu Music controls menus and track previews. Dynamic Music controls the existing Groove/Remix/final-lap gain increase. Mute When Unfocused mutes the master bus on desktop focus loss and restores the remembered mix. |
| Controls / General | Radial steering deadzone 0–40%, analog throttle/brake deadzones 0–40%, steering sensitivity 50–150%, Linear/Smooth/Quick response. Digital steering and fixed menu navigation thresholds remain independent. |
| Controls / Controller | Actual connected device name or generic indexed label, connection/mapping status, live stick, processed trigger bars and button names. Remap Drift, Remix and Recover, or reset controller bindings. |
| Controls / Keyboard | Remap Accelerate, Brake/Reverse, Steer Left, Steer Right, Drift, Remix and Recover, or reset keyboard bindings. Current bindings also appear in Controls help. |
| Graphics | Quality (AUTO / Performance ... Ultra), display mode, dynamic resolution, desktop V-Sync and frame limit, 3D render scale. |
| Gameplay | Opens the existing Driving Assists screen with its current recovery/guidance summary; Speed Camera controls speed/boost FOV expansion; Replay Intro preserves its existing action. Replay is unavailable during a paused race. |
| Accessibility | Race HUD scale 90/100/110/120%, Strong UI Focus, Reduced Stage Flashes, Reduced Bright Effects. Both solo and local co-op HUDs scale around their anchors. Settings layout stays fixed and readable. |
| Credits | View Credits opens the existing paginated people/tools/legal credits and returns to Settings. Credits are unavailable during a paused race. Existing registered notices remain authoritative. |

Controller remapping captures supported physical button positions and bumpers.
An occupied source produces a warning with explicit SWAP or CANCEL; the original
binding survives cancellation. Reserved pause/menu inputs and keyboard R (restart)
cannot be remapped. Steering axes/triggers keep their native mappings. Preferences
are shared by both local players, while live diagnostics show the first connected
mapped pad. Unplugging during capture cancels it and clears held/repeating input;
reconnection restores device status without manufacturing a controller name.

The native engine axis gate is zero so the application can apply one configurable
radial gate. Held-input protection uses that neutral range, including tiny native
quantization values, so joining, pausing and reconnecting do not block steering
until the stick crosses the opposite direction.

## Graphics (Rendering 2.0)

The Graphics category (see [RENDERING_2_0.md](RENDERING_2_0.md)) has six rows: **Graphics Quality** (AUTO, Performance, Low, Medium, High,
Ultra), **Display Mode** (Fullscreen / Borderless / Windowed, desktop only; Borderless is listed only where the window manager's real fullscreen exists, see below), **Dynamic Resolution** (AUTO / OFF), **V-Sync** and **Frame Limit** (desktop
only) and **Render Scale** (PRESET or 50-100 %). The detail panel shows the active level and the live 3D resolution. Only the 3D viewport
is scaled; the HUD and all menus render afterwards at native resolution. Quality never changes physics, AI, race timing or handling.

AUTO measures real frame times during races and adapts resolution and distant effects slowly (details and hysteresis in the Rendering 2.0
document); the last stable level is stored in the hidden `graphics.auto_level` preference. Changing Display Mode asks once to restart
(RESTART GAME / LATER): the pinned Defold 1.14.0 window API has no run-time fullscreen call, so the choice is applied by one `reboot` of the engine with
`display.fullscreen=0|1`. The first launch is always fullscreen because `game.project` starts fullscreen; a saved WINDOWED choice is
re-applied by one restart at start-up, never more than once (loop guard `racing.display_applied`). HTML5 ignores the option.

**Real fullscreen on Linux (UI sprint 2).** Since Defold 1.13.1 `display.fullscreen` creates a borderless window of monitor size and never sets the window manager's
fullscreen state (no run-time API, no exclusive mode). The native extension `native/riff_window` sends the standard EWMH request (`_NET_WM_STATE_FULLSCREEN`), so **FULLSCREEN**
now means the window manager's own fullscreen on Linux/X11 (panels and task bars stay out of the way, the manager sizes the window on scaled desktops). **BORDERLESS** keeps the plain borderless
window and is offered only when such a window manager runs. FULLSCREEN <-> BORDERLESS switches at once without a restart; only WINDOWED still restarts once. Every failure (no extension, no X server,
no EWMH manager, window not found) leaves the borderless window and the previous fit logic untouched. `game.project` is unchanged. Details and checks:
[ui-ux-sprint-2/07-menu-improvements.md](engineering/ui-ux-sprint-2/07-menu-improvements.md).

Old profiles keep working: `render_scale` and `vsync` / `frame_limit` carry over, the retired `bloom`, `particles`, `surface_detail` and
`color_grade` values are dropped, and every new value gets its default (quality AUTO, fullscreen, dynamic resolution AUTO, render scale PRESET).
The old Low / Medium / High quick presets and the derived CUSTOM label are replaced by the quality selector.
Display pacing is independent of quality. There is still no resolution selector or anti-aliasing row: anti-aliasing is part of the tier.

Audio presets likewise change the five actual mixers: Quiet
35/65/65/45/65%, Balanced 80/80/90/70/80%, Loud 100% throughout (Master/Music/SFX/
Ambience/UI). CUSTOM is derived from those five values. No preset is forced on
migrated profiles.

The pinned window API (verified through the Defold MCP with `version: "1.14.0"`) offers no run-time mode switch or display-mode enumeration, so Settings offers
no resolution or refresh-rate selector; the window mode uses the restart described above.

## Navigation and presentation

Up/down moves focus, left/right adjusts a value, Enter/A confirms, Esc/B returns,
and Tab/LB/RB switches categories. Controls has General/Controller/Keyboard tabs.
The mouse wheel moves within the option list without changing values. Scroll focus stays visible; fixed footer and reset actions remain outside
the option window. Mouse clicks use the same controls, including slider arrows,
and confirmation dialogs block click-through. Keyboard/gamepad footers follow
the existing last-device state. Remapping does not alter global menu navigation.

Core surfaces, fonts and buttons reuse the existing native helpers. A selected category or tab has
its own marker/underline and raised surface; keyboard/controller focus has a separate edge. The ON
word and knob use dark ink on the bright toggle, including Strong UI Focus. Category transitions
retain the existing 80 ms out / 120 ms in motion and widget interpolation.

`credits/measure.lua` and `credits/wrap.lua` supply real label-font metrics and word wrap for descriptions
and dialogs. The context says APPLIES NOW, NEXT RACE, AFTER THIS TOUR or RESTART TO APPLY as appropriate.
An active race/tour retains its existing assist snapshot; old launch metadata does not imply an active tour
when Settings is opened from the main menu. The live input panel prefers the lowest connected mapped pad,
reports additional unmapped inputs, and shows an actual unmapped device only when no mapped pad is available.
The common footer gives a concise mapping notice; the full diagnostic remains owned by the input router.

Dialog verbs name the actual action: RESET AUDIO, RESET BINDINGS, SWAP BINDINGS or RESTART GAME.
The left default is KEEP SETTINGS, KEEP BINDINGS or LATER; Capture offers CANCEL and names the action being bound.
Dialog help replaces category/adjust help, and the veil follows real window resizing. Closing/cancelling restores
the existing opener focus. Last category, sub-tab and scrolling focus still survive assists/credits returns.

## Changed areas

No new `.gui`, `.gui_script`, atlas, texture, model or art asset is required.
Construction stays inside the existing Shell GUI and FIT canvas.

- `settings/{screen,model,sections,widgets,detail,controller,dialogs,dialog_copy}.lua`: presentation,
  existing focus/scroll state, measured context, explicit modal copy and existing reset/capture reducer.
- `common/{buttons,status,controls,navigation,widgets}.lua`, `common/setup/{flow,skin}.lua`:
  native selection/focus palettes, presentation of owner flags, opt-in wheel routing, readable toggles and footer.
- Existing `core/preferences/{schema,bindings,runtime}.lua`, `core/progression/profile.lua` and
  `app/preferences.lua` remain the unchanged owners of defaults, input assignments, application and storage.
  This iteration introduces no preference, save format, migration, audio or graphics option.
- `ui/reconnect.lua`, `ui/race/screen.lua`, `app/{input_router,flow}.lua`: shared safe quit confirmation
  on Reconnect. The existing session/reclaim/pause ownership logic is retained; the modal uses fresh input gates.
- `app/settings_probe.lua`: development-only JSON includes actual progression fields so native reset/persistence
  checks compare real profile data; the retired `equipped` field is not invented for a stale test.

`game/main/gamepads.gamepads` derives from the pinned Defold 1.13.2
`bob.jar` resource `builtins/input/default.gamepads`, original SHA-256
`5b1743eb9b8d1ecdea7a78ba93969bad437a288e60811dfc78d925a4474e7438`.
Only native deadzone values and the provenance header differ. Defold License
Version 1.0 attribution is retained through `tools/release/Defold-LICENSE.txt`
and the existing release notice packaging. Built-in SDL controller mappings remain
unchanged. No asset source master or imported art licence is changed by this work.

## Verification and review

The original five audio buses have zero/max, master multiplication and focus-mute
contract coverage. Settings tests cover migration, false/invalid values, presets,
CUSTOM detection, scrolling, progression-safe reset, binding conflicts/swaps,
reserved sources, help captions, actual analog curves/trigger effects and neutral
held-input protection. Render assertions cover pacing, platform gating, rounded
scaled dimensions, both viewport constants and native GUI rendering.

Native Settings journeys use real keyboard/controller/mouse input and isolated
profiles. They verify categories/sub-tabs, scrolling, sliders/toggles, actual
render options, presets, confirmations, remapping, cancellation, hot-plug,
assists/credits return, restart persistence and reset without progression loss.
No preference values are injected. Native HUD checks verify live solo scaling and
co-op scaling, including 67% scene rendering with native-resolution HUD and
strong-focus edges. The opt-in development settings probe emits state only when asked;
it supplies no release UI or automatic debug output.

**Reduced motion (2026-11-07):** `accessibility.reduced_motion` (REDUCED MOTION, off by default, last accessibility row) collapses every UI/HUD transition to an 80 ms fade, removes slides, springs, shakes and count-ups, freezes the title/menu ambience and the podium camera sweep. Gameplay, timing, audio and the information shown are unchanged. See [ui-design-system.md](ui-design-system.md).

**Reduction contract of the screens (UI sprint 2, package 17, 2026-11-16):** The two options act separately (follow-up of 2026-11-16): `common/calm.lua` offers `calm.flashes()` (REDUCED STAGE FLASHES: effects that only change in brightness - the full-screen flash of the opening intro, the trophy shine, breathing glows and the focus halo's breath, the wrong-way warning's pulse), `calm.motion()` / `motion.reduced` (REDUCED MOTION: effects that only move - every slide through `motion.travel`, wobble through `transition.shake`, the focus halo jumps instead of gliding) and `calm()` (either option, for effects that move and light: the intro's light sweep, backdrop equalizers, the groove meter's beat ripple, the results waveform, ambience, confetti, spotlights). REDUCED BRIGHT EFFECTS halves the menu light (haze, beams, dust, arcs) on every screen that draws it, not only on Credits. Table of what each option does where, with the measured proof: [05-accessibility.md](engineering/ui-ux-sprint-2/05-accessibility.md) section 7; guards: `tests/ui_calm.lua`, `tests/test_ui_reduced_motion.py`, `./tools/defold calm-smoke`.

The November 4 UI uses native review sizes **1280×720, 1024×768, 1280×800, 1920×1080 and 2560×1080**.
An open dialog was additionally resized through its verified X11 engine window to 980×650, then cancelled safely.
Current pictures/provenance, node counts, final test results and limits are retained in the
[third iteration](ui-third-iteration.md). Older six-format results below belong to the earlier Settings implementation.

Linux native QA uses virtual Xbox-compatible pads, one/two-pad combinations,
keyboard, mixed keyboard/controller and mouse. Co-op covers reversed joins,
analog steering/deadzones, hot-plug, pause ownership, resizing, startup fullscreen,
five-track tours, restart/progression and Solo regression. Physical controller
brands, Steam Deck hardware, Windows and macOS are not claimed as tested.

Required project gates: `./tools/validate`, `./tools/defold build`,
`./tools/defold smoke`, `./tools/defold input-smoke`. Additional native gates:
`./tools/defold menu-smoke`, `./tools/defold menu-gamepad-smoke`,
`./tools/defold coop-smoke`, `./tools/defold settings-smoke`,
`./tools/defold settings-gamepad-smoke`, `./tools/defold settings-hud-smoke`,
`./tools/defold settings-save-smoke` (old, partial and damaged saves loaded by the real engine, then a restart on the same profile; development fixture
`racing.settings_save=hostile|old|partial`, only with `racing.settings_probe=1` and a throw-away `racing.preferences` name). The reachability, default, damaged-value and
restart rules of every option are also a pure test, `tests/settings_persistence.lua`; the state of every option is listed in
`docs/engineering/ui-ux-sprint-2/05-accessibility.md` section 6.
Settings/HUD probes run under Xvfb with the pinned debug engine; additional layout
sizes use `tools/validation/settings_probe.py <engine> <WxH> shots` under a matching
Xvfb screen. Run native pad probes sequentially: uinput
devices are visible to every engine, even on different Xvfb displays. Vulkan and
OpenGL Settings journeys passed on software rendering; this is not a physical
GPU benchmark or a guarantee that a display driver honors frame pacing.

Final results on 2026-10-09: validation passed **293 Lua files and 138 Python
tests**, including 39 focused preference/input contract assertions. Native build,
race smoke, input smoke, keyboard/gamepad menu journeys, full Settings persistence/
reset journey, Settings gamepad/mouse journey, scaled solo/co-op HUD journey and
co-op regression all passed. `git diff --check` passed. Existing uncommitted
Garage/Metal work and staged changes were preserved; no commit or release was
created. Temporary Settings screenshots, implementation scripts and isolated
probe saves were removed after review.

Typical Settings uses at most 311 GUI nodes; confirmation/capture states stay
below the 380-node Settings test budget inside the Shell's existing 1024 limit.
No new textures, blur passes, decorative particle systems or dependencies are
introduced. Default rendering retains the direct path; optional scale/Glow uses
one existing target/post pass. These are structural cost observations, not FPS
measurements.

## Remaining limits and next improvements

There are no fake shadow, lighting-tier, anti-aliasing, refresh-rate, motion blur,
rumble, camera-shake or global colourblind-filter controls. Rumble and disruptive
display modes need a proven platform API before controls can be offered. The
existing camera has speed FOV effects, not a separate shake system. Strong UI
Focus improves shared menu contrast without promising a redesigned high-contrast
skin for every screen. HUD scale covers actual race HUDs; a separate text-size
system is deferred until all menus can be reviewed safely.

Useful future work: physical Linux/Windows/handheld controller testing, measured
GPU quality comparisons, capability-backed display/rumble integration, an
additional display-safe confirmation flow when switching becomes supported, and
per-player input profiles if the game later needs distinct local preferences.
Preserve the shared schema and existing application APIs for these extensions.

## Delivery checklist

| Requested item | Result |
| --- | --- |
| 1. Visual redesign | Native three-column concert Settings; six icon categories, clear focus, restrained motion and contextual explanations. |
| 2. GUI files | Existing Shell resource reused; Settings construction is in the Lua files listed above. |
| 3. Scripts | Preference, input, application, audio/camera/HUD/render and verification scripts listed above. |
| 4. Shared helpers | Existing setup flow/skin, controls, typography, panels, focus and primitives extended. |
| 5. Architecture | Central schema, binding model and runtime application boundary. |
| 6. Migration | Additive preference version 1, root mixers and valid old values preserved; progression version 4 unchanged. |
| 7. Audio additions | Menu Music, existing dynamic intensity enable/disable, desktop focus mute. |
| 8. Controller additions | Steering/trigger deadzones, sensitivity, response and live connection/input diagnostics. |
| 9. Remapping | Seven keyboard driving actions and three real pad actions; deliberate conflict swap, cancellation and reset. |
| 10. Graphics additions | Quality (AUTO ... Ultra), display mode, dynamic resolution, pacing and scene scale. |
| 11. Runtime graphics | Quality/scene scale/pacing use runtime application; display mode requires the saved restart path. V-Sync/frame target are desktop-only and driver-dependent. |
| 12. Gameplay additions | Speed Camera, existing assists link/state and Replay Intro. |
| 13. Accessibility additions | Solo/co-op HUD scale, Strong UI Focus, reduced stage flashes and bright effects. |
| 14. Graphics presets | AUTO, Performance, Low, Medium, High, Ultra; pacing independent. |
| 15. Audio presets | Quiet/Balanced/Loud and derived Custom. |
| 16. Persistence | Existing save path/protection retained; autosave and restart verified. |
| 17. Display change | Explicit RESTART GAME / LATER; no unsupported runtime switch or automatic rollback countdown. |
| 18. Detection | Real name/index/mapping status, safe disconnect/reconnect, capture cancellation. |
| 19. Platform limits | Desktop pacing/focus options gated; virtual-pad Linux QA, other hardware requires validation. |
| 20. Resolutions | Current five-size review includes 4:3, 16:9, 16:10 and ultrawide; native modal resize also checked. |
| 21. Input coverage | Keyboard, one/two virtual pads, reversed joins, mixed input and mouse. |
| 22. Performance | Bounded GUI nodes, reused assets, default direct rendering; no hardware FPS claim. |
| 23. Build/tests | Required validation/build/smoke/input gates and additional native Settings/menu/co-op journeys. |
| 24. Limitations | Supported options only; display modes/rumble/AA/shadows/text-size/per-player profiles deferred. |
| 25. Future improvements | Physical hardware QA, measured quality profiles and capability-backed display/rumble support. |
