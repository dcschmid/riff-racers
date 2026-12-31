# Graphics backends and Linux diagnostics

Normal Riffcharged Racing gameplay expects a physical GPU. Software rasterizers are
diagnostics or unsupported-driver fallbacks, never the performance target.
The game continues to use Defold's render/material/shader abstraction and built-in
Bullet 3D. No physics, race rules, saves, assets or rendering framework were replaced.

## Engine and manifest

Defold is pinned to stable **1.14.2**, SHA `6e41e89fcfe6b560631b4387edbe3740c398f73c`
(`tools/defold-version.json`). The contexts of `desktop.appmanifest` were derived from the 1.14.0
editor sources; since 1.14.2 the Windows context also names OpenGL. Defold 1.14.2 changed the engine defaults underneath them: Linux links
Vulkan and OpenGL by itself, Windows starts from DirectX 12. `opengl.appmanifest` therefore names the plain
`platform` library now (without it the rescue engine does not link), and Windows would have lost OpenGL without a word.
`native_extension.app_manifest` in `game.project` points to
`/game/render/desktop.appmanifest`. Its contexts follow the pinned editor's
[official graphics choices](https://github.com/defold/defold/blob/1.14.0/editor/src/clj/editor/app_manifest.clj):

| Target | Included adapters | Preference |
| --- | --- | --- |
| Linux x86-64 | Vulkan, OpenGL | Defold Vulkan preference, OpenGL fallback |
| Windows x86-64 | DirectX 12, Vulkan, OpenGL | In this order, by the engine itself; test on real Windows pending |
| macOS Intel / Apple silicon | Metal, OpenGL | Native Metal configuration prepared; stability/build/GPU QA pending |
| Android, iOS, HTML5 | Pinned engine defaults | No platform contexts overridden |

The stock cached Linux engine previously included only OpenGL. Bob now builds
the manifest engine through the official Defold build service; the wrapper runs
`build/engines/<variant>/combined/x86_64-linux/dmengine`. All engine variants use
the same pin. There are no added production native extensions or library packages.
Builds are loose files since 1.14.2; only a bundle has a resource archive.

Up to 1.14.1 the combined desktop engines linked the Vulkan loader, a startup dependency
on `libvulkan.so.1` on Linux / `vulkan-1.dll` on Windows, even if OpenGL is selected. The Linux
engine of 1.14.2 no longer does: without the library, or if Vulkan cannot open a window or create its
context, it changes to OpenGL by itself, unless an interface was asked for by name. The Windows engine still
needs `vulkan-1.dll` to start (the package brings it) and changes from DirectX 12 to Vulkan to OpenGL by itself.
Tested matrix and commands: [linux-backends.md](engineering/defold-1.14.2/linux-backends.md),
[windows-backends.md](engineering/defold-1.14.2/windows-backends.md).
The Linux bundle keeps a separate OpenGL executable, built with `opengl.appmanifest` and
`tools/graphics-opengl.settings`, for what the engine does not notice: Vulkan by software. Future Windows
packaging must also cover the missing-loader case; the Linux shell launcher is
not a Windows launcher.

## The player's choice: SETTINGS > GRAPHICS > RENDERER

`graphics.renderer` is AUTO (the engine chooses) or one of the interfaces that are compiled in: DIRECTX 12, VULKAN, OPENGL on Windows, VULKAN, OPENGL
on Linux, METAL on a Mac. With fewer than two the row is hidden (web, OpenGL rescue engine). A choice this system does not have is ignored, not deleted.
The game applies it with the restart of `core/preferences/display.lua`: at once from Settings (it asks first), otherwise early in the next launch.

**Way back.** An interface asked for by name has no fallback in the engine; if it does not start, the process ends. `core/preferences/renderer.lua`
therefore writes the file `renderer-attempt` into the save folder before the restart and removes it after four seconds of running or a normal quit.
A launch that finds the file puts the choice back to AUTO and the main menu shows RENDERER RESET. If the file cannot be written, there is no restart.
Limits: a game that is killed within these four seconds also counts as failed. An interface that starts but draws wrong pictures is not noticed: then start with
`--backend=vulkan` or `opengl` (Linux launcher) or `--config=racing.renderer_fixed=1` (any system). Both ignore the saved choice for that session.
Tests: `tests/renderer_choice.lua`.

## Build and launch

```sh
./tools/defold build
./tools/defold run --backend auto
./tools/defold run --backend vulkan
./tools/defold run --backend opengl
./tools/defold bundle --variant debug
./tools/defold bundle --variant release
'dist/bundle/release/RIFFCHARGED RACING/riffcharged-racing'
'dist/bundle/release/RIFFCHARGED RACING/riffcharged-racing' --backend=opengl
'dist/bundle/release/RIFFCHARGED RACING/riffcharged-racing' --backend=auto --config=display.fullscreen=1
```

The packaged launcher captures selected-device details in private startup logs
under `${XDG_STATE_HOME:-$HOME/.local/state}/riff_racers/startup.*`. Release native
logging uses `project.write_log_file=2` and `project.log_dir`; it does not turn a
Release engine into a Debug engine. `display.display_device_info=1` requests native
device information. No log is uploaded.

The first automatic/Vulkan attempt is retried once with the OpenGL executable
only for a recognized graphics startup failure, loader failure, or selected CPU
rasterizer. A private readiness file prevents unrelated failures during gameplay
from restarting the game. An ordinary clean exit or gameplay crash is not retried.
A Vulkan engine asked for by name that ends with code 1 and an empty log counts as a graphics
failure too; that is how a Release engine of 1.14.2 reports a missing driver.
If the OpenGL fallback also selects software, it remains a nonfatal unsupported
fallback and displays one short GPU-driver warning. Fatal recognized graphics
failures print an understandable warning, with an optional system dialog if
`zenity` is already installed. No dialog program is a game dependency.

For deliberate software QA, `RIFF_ALLOW_SOFTWARE=1` keeps the first software
attempt. `RIFF_NO_DIALOG=1` suppresses optional launcher dialogs for automation.
These are diagnostic switches, not normal launch defaults. Direct engine/editor
launches bypass the Linux rescue script; inspect their device logs separately.
Startup log directories are retained for troubleshooting and can be deleted locally.

## Runtime diagnostics and F1

[`graphics.get_adapter_info()`](https://defold.com/ref/graphics/#graphics.get_adapter_info)
reports family, API version, limits and features.
`graphics.get_engine_adapters()` lists **compiled registered adapters**, not usable
drivers. Neither call exposes enough vendor/device identity to prove a physical
GPU. The panel truthfully shows `Physical GPU: unverified` unless the Linux launcher
has positively recognized software rendering.

The render script initializes diagnostics once. Debug logs include
`sys.get_sys_info().system_name`, engine version/SHA, active family/API, maximum
2D texture size, instancing, compute, storage buffers, texture arrays, multiple
targets, 3D textures and VSync capabilities. Missing APIs/features remain unknown
and never terminate the game. No advanced feature is enabled just because it exists.

F1 uses the existing developer flag in menus or races. The independent persistent
shell panel shows window/render pixels, configured fullscreen, wall-clock FPS and
frame time, quality, capabilities, registered adapters and both viewport regions.
Its text refreshes twice per second; there is no per-frame logging. Draw calls and
triangles are explicitly unavailable. The panel is gated by engine `is_debug` and
does not appear in a Release engine, even when file logging is enabled.

Native Metal is the macOS default in 1.14.0; the existing manifest still includes
OpenGL as well. macOS hardware/shader QA is required before shipping that
configuration. See the [official 1.14.0 release](https://forum.defold.com/t/defold-1-14-0-has-been-released/83348)
and pinned manifest choices above. No macOS success is inferred from Linux tests.

Fullscreen is selected at launch (`game.project` starts fullscreen; a saved Windowed
choice is applied by one engine `reboot`, see Rendering 2.0); the panel labels it **running**. Actual fullscreen is verified with
X11 QA against the active monitor mode. Defold 1.13.1+ uses
[borderless fullscreen](https://defold.com/2026/08/17/Defold-1-13-1/), which need not
set the EWMH fullscreen property. RandR scaling can make the logical desktop larger
than that mode; this is recorded as a separate display QA limitation. Existing
application focus handling retains its sole window listener.
Viewports and camera aspect ratios continue to follow actual window dimensions.

> **Superseded by Rendering 2.0 (2026-10-10):** the renderer now always draws the world into a scene render target (RGBA16F or RGBA8, 1/2/4 samples
> per quality tier, adapter limits checked, direct fallback if it cannot be created), blooms emissive surfaces and composites to the window before the
> HUD. Backbuffer multisampling is therefore off (`display.samples = 0`). The visual tiers PERFORMANCE / LOW / MEDIUM / HIGH / ULTRA and AUTO are real now
> (`game/render/quality_presets.lua`, [RENDERING_2_0.md](RENDERING_2_0.md)); `racing.graphics_quality` is only a development override of the saved
> choice, and `racing.post_processing=0` selects the legacy direct path. Fixed physics, AI, race accuracy and the save version never depend on quality.

The existing renderer already supports Solo and two-camera local co-op: one/two
world passes, one physics/AI/race/audio update. This work preserves that architecture.
Shaders remain Defold GLSL inputs with portable uniform blocks and common vertex
attributes; the Surface / vertex-color contract and shared materials are retained.

## Check the real GPU on Linux

```sh
./tools/linux/graphics-diagnostics
glxinfo -B
vulkaninfo --summary
vulkaninfo
lspci -nnk
```

These are optional development tools, never shipped-game dependencies. For OpenGL,
check the selected `Renderer` against `glxinfo -B`, direct rendering and
`Accelerated: yes`. Mesa vendor alone is not software: Radeon/Intel Mesa drivers
normally accelerate on the GPU. `llvmpipe`, `lavapipe`, `softpipe`, `SwiftShader`
and Vulkan device type `cpu` indicate CPU rasterization. Vulkan can enumerate both
a GPU and llvmpipe; inspect the **selected** device, not just the device list.

Check `LIBGL_ALWAYS_SOFTWARE`, `GALLIUM_DRIVER`, `MESA_LOADER_DRIVER_OVERRIDE`,
`LIBGL_ALWAYS_INDIRECT`, `VK_DRIVER_FILES` / `VK_ICD_FILENAMES`, `DRI_PRIME`, and
NVIDIA offload variables in the diagnostic output. Compare the environment of the
Editor, terminal and packaged launcher; desktop launchers may inherit different
settings. Remove accidental overrides at their source rather than permanently
forcing a particular device or driver into the game.

On hybrid Mesa systems, test `DRI_PRIME=1` as an explicit QA offload experiment.
On NVIDIA hybrid systems follow the installed driver's PRIME instructions; verify
the selected GPU afterwards. No hybrid override is imposed by Riffcharged Racing. Verify
both Wayland and X11 when those sessions become QA targets. A missing `/dev/dri`
device/permission, absent driver, bad ICD, or absent Vulkan loader needs an OS fix
or the supported OpenGL rescue path.

Xvfb OpenGL commonly selects llvmpipe. The Vulkan engine also selected llvmpipe on
this machine's Xvfb display because RADV could not present without DRI3. These private
input/regression runs are explicit software diagnostics; record native device
evidence and never call them GPU performance passes. Use the
real desktop for performance and display-mode QA. The benchmark refuses a GPU
pass without selected-device/OS evidence unless `--software-diagnostic` is explicit.
Desktop scaling can change render pixels even with `high_dpi=0`; the benchmark
sets window pixels through QA `wmctrl` before warmup and asserts actual dimensions.

## Bounded QA commands

```sh
./tools/validate
./tools/defold smoke --backend vulkan --probe-timeout 600
./tools/defold input-smoke --backend vulkan
./tools/defold menu-smoke --backend vulkan
./tools/defold coop-smoke --backend vulkan
python3 tools/validation/graphics_probe.py --engine 'dist/bundle/release/RIFFCHARGED RACING/riffcharged-racing' --project-file 'dist/bundle/release/RIFFCHARGED RACING/game.projectc' --release --label release-window
python3 tools/render_audit/benchmark.py --engine 'dist/bundle/release/RIFFCHARGED RACING/riffcharged-racing' --project-file 'dist/bundle/release/RIFFCHARGED RACING/game.projectc' --backend vulkan --resolution 1920x1080 --label release-vulkan-1080
```

Probes also accept `--display real`, `--engine <bundled executable>` and
`--project-file <bundled game.projectc>` through `tools/defold`. This ensures bundle
tests load bundled archives, not development archives. Long synthetic input journeys
normally use a private display to avoid mixing actual desktop keyboard input.
`RIFF_SHELL_EVIDENCE=<directory>` isolates menu-probe artifacts when another QA
session is active. For a short real-desktop input probe, `RIFF_FOCUS_INPUT=1`
explicitly focuses its owned game window before synthetic keys. Long real-desktop
races still pause on focus loss through the existing game policy; use a private
display for unattended result/save journeys and keep them separate from GPU proof.
Display QA requires optional development utilities wmctrl, xprop and ImageMagick.
On the Radeon `import -window` can return an old picture of a running game; a repeated picture is
no proof of a frozen game ([linux-backends.md](engineering/defold-1.14.2/linux-backends.md)).

Future Windows QA: both APIs on integrated/dedicated GPUs, Vulkan-loader absence,
windowed/fullscreen/resize, and packaged race/results/audio/save journeys.
Future macOS QA: native Metal on both architectures and shader/material validation.
Android, iOS and web require their normal platform builds before release. Current
default GLES/Vulkan, Apple and WebGL abstractions remain untouched; WebGPU can be
selected later when the pinned stable version and browser support justify it.
