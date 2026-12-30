# Riffcharged Racing

Called **Riff Racers** until December 2026. Public name and titles are new; internal names stay on purpose:
the repository, the save folder `riff_racers`, the bundle identifier `brimframe.riffracers`, automation names,
skill names and the launcher contract ([what stays and why](docs/rebranding-riffcharged.md)).

A desktop arcade kart racer built with Defold 1.14.1, Lua and Bullet 3D.
Metal World 1 has five tracks, interchangeable drivers and karts, difficulty tiers,
scoring, unlocks and two-player local co-op. The native Rust + Slint
launcher supports signed updates, Stable/Beta channels, recovery and offline play.

[Art style](docs/art-style.md) defines Premium Stylized Low-Poly Anime Racing;
polygon counts are guidance, never quality-reducing limits. The
[3D asset standard](docs/3d-asset-standard.md) defines source preservation and export
contracts. [Repository guide](docs/repository-guide.md) maps current source, assets,
tools and generated output. Earlier visual-pass reports are historical evidence.

The [3D production pipeline](docs/3d-asset-pipeline.md) starts with supplied
reference artwork and direct modeling in the existing Blender MCP. Use
[riff-racers-3d](.claude/skills/riff-racers-3d/SKILL.md) above Blender Director and
the 94 installed specialists; compare references iteratively and deliver to
Defold 1.14.1. Pipeline setup does not rebuild existing assets.

## Linux quick start

Open `game.project` in **Defold 1.14.1** and choose **Project → Build** (Ctrl+B).
The processed assets are included; Blender is only needed when rebuilding assets.
The Defold editor is available from https://defold.com/download/.

For the command line, install Java 25 or newer and curl. The wrapper downloads the
pinned Bob builder into `.cache/defold` on first use. The application manifest
builds the matching engine with Vulkan and OpenGL through Defold's build service.

```sh
./tools/defold setup
./tools/defold build
./tools/defold run
./tools/defold bundle
```

`bundle` writes a Debug Linux bundle under `dist/bundle/debug/RIFFCHARGED RACING`.
Use `./tools/defold bundle --variant release` for `dist/bundle/release/RIFFCHARGED RACING`.
Launch its `riffcharged-racing` script for Vulkan preference and automatic OpenGL rescue.
Use `DEFOLD_CACHE=/path/to/cache` or `--cache /path/to/cache` to reuse a tool cache.
A graphical Linux session with a working GPU driver is required for normal play.
The engine migration and current baseline limitations are recorded in
[verification](docs/verification.md#defold-1140-compatibility-pass-2026-10-13).
See [graphics backends and Linux diagnostics](docs/graphics-backends.md) and
[hardware verification](docs/graphics-verification.md). `run --backend opengl`
or `run --backend vulkan` selects an API for development.

## Controls

| Action | Keyboard | Gamepad |
| --- | --- | --- |
| Accelerate | W / Up | Right trigger |
| Brake, then reverse | S / Down | Left trigger |
| Steer | A/D / Left/Right | Left stick or D-pad |
| Drift; release for charged boost | Space + steer | Right bumper or right face button + stick |
| Amplify (costs 60 Groove) | Q | Bottom face button or left bumper |
| Recover to last validated gate | Backspace | Top face button |
| Restart race (no confirmation) | R | — (keyboard only) |
| Pause / resume | Esc or Enter | Start |
| Debug geometry, telemetry and development graphics panel | F1 | — |

Face buttons are named by position (bottom = A / Cross). The Pause menu lists Controls with the
same table, and Settings (audio, Driving Assists) is reachable from both the main menu and Pause.
Solo uses one gamepad and Co-op takes two. Defold's built-in mapping handles recognized controllers; real
controller hardware still needs platform testing. Jumping occurs on the orange ramp;
there is no manual hop binding. The Foundry Lane, Backstage Bridge and Backstage Step on Iron Chorus are optional shortcuts that
reward a clean line with Groove and an exit boost. Cyan chevrons are boost pads. Shoulder surfaces slow you.

## Validation and smoke tests

The [automated QA workflow](docs/qa-workflow.md) adds isolated Automation Bridge
runtime tests, DefTest and structured reports without changing release dependencies:

```sh
./tools/qa doctor
./tools/qa unit
./tools/qa smoke --size 640x360
./tools/qa smoke --matrix --size 640x360
./tools/qa smoke --case pitstop --size 1280x720
./tools/qa smoke --case overtake --size 1280x720
./tools/qa gpu --repeats 3
./tools/qa release-check
./tools/qa report --open
```

Install Lua 5.4 or `liblua5.4-0` (the check runner also supports Lua 5.3/LuaJIT).
Python 3 is required for tooling, not for the running game.

```sh
./tools/validate
# Optional graphical integration check; install xvfb and imagemagick first:
./tools/defold smoke
./tools/defold input-smoke
./tools/defold polish-smoke
```

Validation checks content, licenses, untouched source checksums, Lua syntax, required
world configuration, race rules, handling and deterministic AI race completion.
The smoke test runs the actual Defold/Bullet game under Xvfb, saves screenshots/logs
in `build/evidence`, rejects script/resource errors, and requires five drivers to
finish three valid laps with boost-pad, ramp-jump and landing events.
The default race smoke timeout is 180 seconds; use `--probe-timeout 600` on
a CPU-contended software-rendering host. Headless probes increase frame catch-up
capacity without changing normal-play settings.
Xvfb's OpenGL commonly uses llvmpipe; Vulkan may still select a physical GPU.
Check the selected device log. Neither API family nor a passing smoke test alone
establishes hardware acceleration or a performance baseline.

## Rebuild assets

Production uses the existing MCP for Blender 2.1.9 add-on in Flatpak Blender
**5.2 LTS**; see [Blender MCP](docs/blender-mcp.md). The established headless
rebuild pipeline below is separate from live modeling and needs no extra add-ons.
Blender 4.5.3 was its earlier tested baseline.

```sh
BLENDER=/path/to/blender ./tools/assets build
./tools/validate
./tools/defold build
```

The full build reexports approved kit sources, imports the immutable Kenney fallback
kart archive, generates registry track chunks and matching collision resources,
and synthesizes the opt-in test loop. It does not rebuild the driver/kart roster.
Authoring tools create scratch candidates by default; inspect them before explicitly
publishing a source or export. Read the art standard before rebuilding assets.
`./tools/assets data` regenerates only track Lua and collision resources.
Every Defold build refreshes its archive so a previous bundle cannot mask edits.
Edit the registry track's JSON (`game/worlds/metal/track.json` for Iron Chorus),
never generated `track.lua` or collision resources.
Rebuild full assets when changing track geometry so visuals and collisions agree.

## Metal World 1 track pack

World `metal` has five tracks, all discovered from `game/content/tracks.json`
(Track Select has no per-track code): Iron Chorus, Razorline Riot (thrash), Cathedral Circuit (`cathedral_of_ash`, doom),
Thunderforge (`machine_reign`, industrial metal) and Frostfire Run (folk metal). Only the first is open at the start; a top-3
finish unlocks the next and earns a Gold/Silver/Bronze trophy (see [progression](docs/progression.md)).
See [Metal World 1](docs/worlds/metal-world-1.md).

Per-track authoring (specs live in `tools/asset_import/tracks/<id>.py`; Iron Chorus keeps its legacy paths):

```sh
./tools/assets layout --track <id> [--write] [--plot out.svg]   # solve, report, plot or write the layout
./tools/assets data                                             # regenerate Lua/collections/overlays for every registry track
BLENDER=/path/to/blender ./tools/assets build --track <id>      # one circuit; without --track the kit and every circuit
python3 tools/validation/run_lua.py tests/track_report.lua <id> # pure-Lua pace/route report (ZONES=1 NOTES=1 for detail)
./tools/defold lap-probe|smoke|menu-smoke|audio-smoke --track <id>
```

Never edit generated `track.lua`, `life.lua` or collections; edit the spec or `track.json` inputs and rebuild.

## Continue development

Read [architecture](docs/architecture.md), [gameplay](docs/gameplay.md),
[asset rules](docs/asset-rules.md), [art style](docs/art-style.md),
[Qwen rules](docs/qwen-rules.md), and [handoff](docs/handoff.md). The polished world is documented in
[Iron Chorus](docs/worlds/iron-chorus.md) and [Metal World 1](docs/worlds/metal-world-1.md).
Validation evidence and acceptance limits are recorded in [verification](docs/verification.md).

## Releases

Linux builds Linux x86_64, Windows x86_64 and HTML5 through `./scripts/build-release.sh <version> <channel>`. Read [docs/releases.md](docs/releases.md) for prerequisites, validation, packages, saves and the public QA gates. Publishing is a separate explicit action.
