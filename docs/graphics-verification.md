# Graphics verification — 2026-10-04

## Cause, before and after

The historical software measurements came from the **OpenGL/Xvfb QA environment**,
which selected Mesa llvmpipe (`Accelerated: no`). They did not prove that a normal
Linux desktop launch used the CPU. The pinned stock Linux engine registered only
OpenGL; no application manifest had added Vulkan.

On the real X11 desktop, the original engine already selected hardware OpenGL on
AMD Radeon 780M / radeonsi. After this change, the combined engine selects Vulkan
on AMD Radeon 780M / RADV PHOENIX, device type `integrated_gpu`. OpenGL remains a
verified hardware fallback. API family alone never establishes physical GPU use.

The driver audit found `amdgpu`, `/dev/dri` access, direct/accelerated OpenGL 4.6,
Mesa 25.2.8, Vulkan device API 1.4.318 and loader 1.3.275. No software override,
hybrid/offload requirement, null adapter, custom native renderer, or shader/material
blocker was found. The session is X11; Wayland was not tested. Vulkan also enumerates
a CPU llvmpipe ICD, so enumeration alone is insufficient.

The new Vulkan engine **also selects llvmpipe under this machine's Xvfb**: RADV
cannot find a presentation queue without DRI3. Private input/long regression tests
are deliberately software diagnostics. They are not successful GPU benchmarks.

Driver evidence: `build/evidence/graphics/linux-driver.txt`; native selected-device
proof is recorded in every hardware QA JSON/log below. Build/launch instructions
and official pinned Defold references are in [graphics-backends.md](graphics-backends.md).

## Configuration and implementation

This historical pass used **1.13.2**, SHA `20692b3a510a29dde4df99401f0881bfcec1d9fb`.
The current 1.14.0 migration evidence is in [verification.md](verification.md#defold-1140-compatibility-pass-2026-10-13).
The manifest uses the pinned editor's supported graphics choices. Linux and Windows
include Vulkan + OpenGL. macOS contexts prepare native Metal + OpenGL; Metal needs
an actual macOS build and stability/shader/device QA before release. Android, iOS
and HTML5 contexts retain the pinned engine defaults.

`game.project` has exactly three graphics changes: `native_extension.app_manifest`
points to `/game/render/desktop.appmanifest`, `display.swap_interval=1` makes the
existing VSync intention explicit, and `racing.graphics_quality=HIGH` reserves
visual tiers. Physics and all current visual defaults are retained.

Linux bundling produces combined and independent OpenGL engines plus `riff-racers`.
The independent executable is necessary because the combined ELF links libvulkan
at process startup. The launcher retries once for recognized startup/loader failures
or a selected CPU renderer, protects normal exits/gameplay crashes from restart,
and warns if the remaining renderer is software. Logs and handshake files use a
private per-launch directory. No shipped game requires glxinfo, vulkaninfo, wmctrl,
ImageMagick, Python or a dialog program.

Debug startup logs query `graphics.get_adapter_info()` / `get_engine_adapters()`
once, including system/engine, family/API, texture limit and feature flags. F1 adds
a persistent debug-only panel with timing, dimensions, configured fullscreen,
compiled backends, capabilities, quality and both viewport regions. Release gating
was checked with native file logging enabled. Software warnings remain available
in Release. Missing capabilities are unknown, not fatal. Optional post targets
check reported dimensions/limits before creation.

LOW/MEDIUM/HIGH currently preserve the same visuals and simulation. Existing
Solo/co-op world passes, independent cameras and shared physics/AI/race/audio remain
intact; co-op was already implemented before this task. No shaders, materials, GLB
assets, Bullet handling, checkpoints, save schema or race rules were changed.

## Solo performance baseline

Approximate wall-clock measurements on the real AMD/X11 desktop, HIGH, Solo Iron
Chorus with its normal race field, 4x MSAA, current visual defaults, 3-second warmup
and about 12 seconds measured. VSync was disabled only for measurement; benchmark
audio uses the null device. Actual renderer dimensions are asserted after resizing
through X11, since desktop scaling can double requested startup dimensions.

| Build | API | Actual pixels | FPS | Mean frame ms | Median ms | p95 ms |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Debug | Vulkan | 1280×720 | 216.63 | 4.62 | 3.72 | 9.66 |
| Debug | Vulkan | 1920×1080 | 33.91 | 29.49 | 24.04 | 63.80 |
| Release | Vulkan | 1280×720 | 180.34 | 5.54 | 4.15 | 12.81 |
| Release | Vulkan | 1920×1080 | 34.43 | 29.04 | 22.30 | 64.86 |
| Release | OpenGL | 1280×720 | 67.31 | 14.86 | 12.74 | 32.26 |
| Release | OpenGL | 1920×1080 | 25.62 | 39.03 | 35.13 | 76.45 |

All six runs positively identify the physical GPU. Files are
`build/evidence/graphics/<debug|release>-<vulkan|opengl>-<720|1080>.json` and `.log`.
These are **provisional desktop observations**, not isolated performance targets.
Parallel private software QA and other desktop activity consumed CPU/memory resources,
especially during the 1080p runs. The measurements cannot establish a clean API
speed comparison or a 60-FPS co-op budget. Repeat under a quiet, consistent load
before making quality/render optimization decisions; do not infer a driver failure
or CPU rasterizer from FPS alone.

## Linux packaged/development matrix

Evidence names below are relative to `build/evidence/graphics/`.

| Check | Result | Evidence |
| --- | --- | --- |
| Development combined auto | Hardware Vulkan | `development-auto.json` |
| Debug packaged Vulkan, F1, resize | PASS, hardware | `debug-vulkan-window.json`, startup/F1/resized PNGs |
| Debug packaged OpenGL rescue, F1, resize | PASS, hardware | `debug-opengl-window.json` |
| Combined executable forced OpenGL | PASS, hardware | `debug-combined-opengl.json` |
| Release packaged auto, window/resize, F1 hidden | PASS, hardware Vulkan | `release-auto-window.json` |
| Release Vulkan fullscreen start | PASS, monitor-mode-sized borderless window | `release-auto-fullscreen.json` |
| Release OpenGL fullscreen start | PASS, hardware | `release-opengl-fullscreen.json` |
| Vulkan ICD unavailable | PASS, hardware OpenGL fallback | `release-no-vulkan.json` |
| Forced CPU Vulkan ICD | PASS, launcher rescues to hardware OpenGL | `release-software-vulkan-rescue.json` |
| Broken Vulkan loader (private LD_LIBRARY_PATH) | PASS, independent hardware OpenGL engine | `release-missing-loader.json` |
| Both APIs forced CPU | Diagnostic warning verified in Debug and Release; not a GPU pass | `debug-software-warning.json`, `release-software-warning.json`, warning PNGs |
| All five Metal World 1 tracks | PASS, physical Radeon Vulkan render and resize | `track-*.json` plus Iron Chorus debug window evidence |
| Optional post-processing/bloom, Vulkan and OpenGL | PASS, hardware, resize | `post-vulkan.json`, `post-opengl.json` |
| Native full race smoke | PASS, five drivers/three validated laps/Bullet/ramp/motion | `smoke-check.log`, `../runtime.log` and section PNGs |
| Native input regression | PASS, start/drive/drift/boost/pause/recovery/restart | `input-check.log`, `../input.log` |
| Native menu regression | PASS, intro/title/settings/save/menu/scene lifetime | `menu-check.log`, `../shell/` |
| Existing native co-op regression | PASS, two cameras, shared simulation, five-track tour, results, saves, resize, fullscreen, reconnect | `coop-check.log`, `../shell/coop-*.log` |
| Native audio fixture with music | PASS, recorded output, no clipping, peak −9.0 dB | `audio-check.log`, `../../audio-evidence/fixture-headliner-music1.json` |
| Final project build | PASS, pinned custom engine and refreshed archives | `build-final.log` |
| Final project validation | PASS, 73 Python tests plus Lua/track/license/gameplay checks | `validate-final.log` |
| Additional Solo result journey | PASS, private software diagnostic, actual finish/results/rewards/retry/menu/restarted save/garage | `menu-finish-private-check.log`, `solo-results-private/` |
| Real-desktop QA focus restoration | PASS, short owned-window input probe | `focus-check.log` |

Long private-display journeys are simulation/input/UI regression evidence, not GPU
performance evidence. Real hardware runs use selected native device details and
OS diagnostics. An initial Solo desktop race reached finalized results on physical
Vulkan, but lost a synthetic input acknowledgment. Another desktop run paused when
the window lost focus, as the existing game policy requires. The complete unattended
Solo journey passed on a private Xvfb display with the normal 1280×720 window and
game visuals. It selected llvmpipe and is
explicitly a software regression diagnostic, not GPU proof. Owned-process window
lookup, opt-in `RIFF_FOCUS_INPUT`, and optional `RIFF_SHELL_EVIDENCE` improve QA
isolation. Concurrent virtual gamepad tests can still send system-wide joystick
events; they must not be confused with rendering failures.

Fullscreen uses Defold's borderless behavior. This host reports a 3072×1920 scaled
RandR desktop and a physical 1920×1200 mode. The game creates a 1920×1200 borderless
window; the EWMH fullscreen flag need not be set. Scaled-desktop full coverage needs
separate display usability QA; the renderer follows the actual created window and
keeps its selected GPU/backend. No live fullscreen extension was added.

## Files affected by this task

- `game.project`
- `game/render/desktop.appmanifest`, `opengl.appmanifest`, `diagnostics.lua`,
  `quality.lua`, `racing.render_script`
- `game/ui/graphics_panel.lua`, `shell.gui`, `shell.gui_script`
- `game/main/render_benchmark.lua`
- `tools/defold`, `tools/defold_build.py`, `tools/graphics-opengl.settings`
- `tools/linux/riff-racers`, `graphics-diagnostics`, `graphics_evidence.py`
- `tools/render_audit/benchmark.py`
- `tools/validation/engine_args.py`, `graphics_probe.py`, `graphics_window.py`,
  `runtime_probe.py`, `input_probe.py`, `polish_probe.py`, `lap_probe.py`,
  `foundation_probe.py`, `audio_probe.py`, `menu_probe.py`
- `tests/test_graphics.py`
- `README.md`, `docs/architecture.md`, `docs/graphics-backends.md`, this report

Generated native engines, Debug/Release bundles, screenshots and QA logs live in
ignored build/cache/dist directories. Concurrent intro/title work also changed
shared UI files; that work was preserved and is not attributed to this graphics task.

## Remaining limits and next step

Evidence gate: **PASS** for the Linux GPU/backend configuration and the recorded
packaged/development checks. **REVIEW** for untested platforms and scaled-fullscreen
usability, and for an isolated performance budget. Web-browser/accessibility/database
release checks are **SKIP** for this native Defold change. This is not a certification
of a Windows/macOS/Steam/mobile/web release.

Windows/macOS hardware and bundled builds, dedicated GPUs, PRIME/hybrid systems,
Wayland, live Editor control, Steam packaging, Android/iOS and browser GPU targets
were not tested here. Windows packaging must cover the absent Vulkan-loader case;
the Linux shell rescue is not a Windows entry point. Native Metal is prepared using
pinned manifest choices, not certified by Linux results. No beta engine was adopted.

Before further local co-op work, repeat Solo timings on a quiet GPU desktop, then
measure the **existing two-camera renderer** at the same physical resolutions and
with the same normal simulation. Use that comparison to set a render budget and,
only if needed, implement visual quality costs. Physics/AI/race precision stays fixed.
