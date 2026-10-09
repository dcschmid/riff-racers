# Settings system

The Settings screen uses the existing concert showcase and setup UI. A category
rail, seven-row scrolling option panel and focus description/preset panel replace
the former flat list. Audio, Controls, Graphics, Gameplay, Accessibility and Credits
share the same row widgets and focus model. The background uses a calmer stage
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
The screen briefly shows SAVED; protected or failed writes show SAVING UNAVAILABLE.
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
| Graphics | Desktop V-Sync and frame limit; 3D render scale; existing material surface detail, colour grading, optional emissive Glow and decorative Trail Density. |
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

## Graphics capabilities and presets

The pinned Defold runtime exposes
[V-Sync swap interval and update frequency](https://defold.com/ref/stable/sys-lua/).
V-Sync uses swap interval 1 and display pacing; the saved frame cap takes effect
with V-Sync off. OFF uses interval 0 and a 30/60/90/120/144 target. Fixed physics
remains at 60 Hz. Drivers can override presentation behavior. These two settings
are hidden outside Linux, Windows and macOS; those desktop platforms still require
their own hardware validation.

Render scale offers 50/67/75/80/90/100%. Only the 3D viewport/target is scaled;
camera aspect uses the native viewport, and GUI/HUD draw afterward at full size.
At 100% with Glow off, the existing direct rendering path remains active. Lower
scale or Glow uses the existing scene target and post material. Colour grading
is applied once, either directly or in post. Both split-screen passes receive
detail and accessibility constants. A target outside supported texture dimensions
falls back to direct rendering with a meaningful diagnostic.

The optional offscreen target is single-sampled; direct rendering retains the
project's startup multisampling. Reduced scale/Glow can therefore soften scene
edges. There is no runtime anti-aliasing selector. Glow adds a real halo through
the existing post shader and is off by default. Trail Density changes decorative
spark intervals (Low 0.16 s, Medium 0.09 s, High 0.055 s); it retains critical drift,
boost and race cues and the existing fixed particle pool.

| Quality preset | Render scale | Surface detail | Trail density |
| --- | --- | --- | --- |
| Low | 67% | Off | Low |
| Medium | 80% | On | Medium |
| High | 100% | On | High |

All three enable colour grading and disable Glow. CUSTOM is derived from actual
quality values, so individual quality changes cannot leave a stale preset label.
Display pacing is independent of quality presets. There is no Ultra label without
a corresponding extra quality level. The former quality API remains available;
its live diagnostics now reflect these actual profile values.

Audio presets likewise change the five actual mixers: Quiet
35/65/65/45/65%, Balanced 80/80/90/70/80%, Loud 100% throughout (Master/Music/SFX/
Ambience/UI). CUSTOM is derived from those five values. No preset is forced on
migrated profiles.

The pinned [window API](https://defold.com/ref/stable/window/) does not provide the
runtime fullscreen/borderless switching and display-mode enumeration needed for
the requested safe mode selector. Display mode, resolution and refresh-rate
selectors are therefore omitted. Settings never initiates a disruptive display
change, so there is no display-confirmation countdown or rollback state to persist.
Existing startup/window configuration and graphics recovery remain in place.
Do not add hardcoded modes in a future extension; first establish a supported
backend, enumerate capabilities and add known-good confirmation/timeout recovery.

## Navigation and presentation

Up/down moves focus, left/right adjusts a value, Enter/A confirms, Esc/B returns,
and Tab/LB/RB switches categories. Controls has General/Controller/Keyboard tabs.
Scroll focus always stays visible; fixed footer and reset actions remain outside
the option window. Mouse clicks use the same controls, including slider arrows,
and confirmation dialogs block click-through. Keyboard/gamepad footers follow
the existing last-device state. Remapping does not alter global menu navigation.

Shared setup skin, typography, clipped panels, focus motion and toggle widgets
are reused. Selected categories have an edge, outline, marker and icon emphasis;
selection never depends solely on colour. Only focused controls receive strong
emphasis. Category panels fade out for 80 ms and in for 120 ms; slider/toggle
interpolation survives preference-triggered GUI rebuilds. Last category, sub-tab
and scrolling focus survive closing Settings and returning from assists/credits.

## Changed areas

No new `.gui`, `.gui_script`, atlas, texture, model or art asset is required.
Construction stays inside the existing Shell GUI and its shared responsive safe
area. The intentional code areas are:

- `game/ui/settings/{screen,model,sections,widgets,detail,controller,dialogs}.lua`:
  screen composition, focus/scrolling, reusable rows, descriptions, live pad and
  reset/capture/conflict dialogs.
- `game/ui/common/{view,icons,navigation}.lua` and
  `game/ui/common/setup/{flow,skin}.lua`: existing shared helpers, four footer cells,
  native primitive category icons and stronger focus support.
- `game/core/preferences/{schema,bindings,runtime}.lua`, progression profile,
  application preferences/flow/controller/input router and opt-in settings probe:
  migration, application, saving, focus and binding capture.
- `game/core/kart/{input,input_preferences}.lua`, input devices, main bootstrap,
  input binding and gamepad map resources: actual configurable input and safe
  held-input handling. Controls help and Credits return routing reuse their APIs.
- Audio service/music/presentation, camera chase, feedback effects, solo/co-op HUD,
  render lighting/quality/preferences/script, lowpoly material/shader and showcase
  shader/pose: actual effects behind exposed settings.
- Settings Lua contract tests, audio/music/controls/render assertions and native
  Settings probes; existing menu/setup/shell probes follow the new category paths.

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

Reviewed native sizes: **1280×720, 1280×800, 1920×1080, 1920×1200,
2560×1440 and 2560×1080**. Two Settings-specific visual passes covered layout/focus/
readability first, then borders, spacing, toggle/slider sizing, calmer background,
typography and animations. The second pass reduced idle border emphasis and
improved context wrapping. Ultrawide uses centered bounded panels; 16:10 retains
the fixed footer. Review screenshots are temporary and removed after inspection.

Linux native QA uses virtual Xbox-compatible pads, one/two-pad combinations,
keyboard, mixed keyboard/controller and mouse. Co-op covers reversed joins,
analog steering/deadzones, hot-plug, pause ownership, resizing, startup fullscreen,
five-track tours, restart/progression and Solo regression. Physical controller
brands, Steam Deck hardware, Windows and macOS are not claimed as tested.

Required project gates: `./tools/validate`, `./tools/defold build`,
`./tools/defold smoke`, `./tools/defold input-smoke`. Additional native gates:
`./tools/defold menu-smoke`, `./tools/defold menu-gamepad-smoke`,
`./tools/defold coop-smoke`, `./tools/defold settings-smoke`,
`./tools/defold settings-gamepad-smoke`, `./tools/defold settings-hud-smoke`.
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
| 10. Graphics additions | Pacing, scene scale/detail/grade/Glow and trail density. |
| 11. Runtime graphics | Every exposed graphics option applies at runtime; V-Sync/frame target are desktop-only and driver-dependent. |
| 12. Gameplay additions | Speed Camera, existing assists link/state and Replay Intro. |
| 13. Accessibility additions | Solo/co-op HUD scale, Strong UI Focus, reduced stage flashes and bright effects. |
| 14. Graphics presets | Low/Medium/High and derived Custom; pacing independent. |
| 15. Audio presets | Quiet/Balanced/Loud and derived Custom. |
| 16. Persistence | Existing save path/protection retained; autosave and restart verified. |
| 17. Display rollback | No disruptive mode control is exposed; no unsupported mode change or countdown. |
| 18. Detection | Real name/index/mapping status, safe disconnect/reconnect, capture cancellation. |
| 19. Platform limits | Desktop pacing/focus options gated; virtual-pad Linux QA, other hardware requires validation. |
| 20. Resolutions | Six native sizes listed above, including 16:9, 16:10 and 21:9. |
| 21. Input coverage | Keyboard, one/two virtual pads, reversed joins, mixed input and mouse. |
| 22. Performance | Bounded GUI nodes, reused assets, default direct rendering; no hardware FPS claim. |
| 23. Build/tests | Required validation/build/smoke/input gates and additional native Settings/menu/co-op journeys. |
| 24. Limitations | Supported options only; display modes/rumble/AA/shadows/text-size/per-player profiles deferred. |
| 25. Future improvements | Physical hardware QA, measured quality profiles and capability-backed display/rumble support. |
