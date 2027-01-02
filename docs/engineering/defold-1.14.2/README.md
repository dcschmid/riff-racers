# Defold 1.14.2: toolchain migration (Sprint 6.5, package 6.5.03, 2026-12-31)

Extensions and other dependencies: [dependencies.md](dependencies.md) (package 6.5.04).
Vulkan and OpenGL on Linux: [linux-backends.md](linux-backends.md) (package 6.5.05).
DirectX 12, Vulkan and OpenGL on Windows: [windows-backends.md](windows-backends.md) (package 6.5.06).
Metal and OpenGL on macOS: [macos-metal.md](macos-metal.md) (package 6.5.07).
Render pipeline, materials and shaders: [render-pipeline.md](render-pipeline.md) (package 6.5.08).
Geometry reuse and the shared parts of Iron Chorus: [geometry-reuse.md](geometry-reuse.md) (package 6.5.09).
HDR textures, prototype and rules: [hdr-lighting.md](hdr-lighting.md) (package 6.5.10).
Skeletons, clips and animation layers of drivers and karts: [driver-rig-contract.md](driver-rig-contract.md) (package 6.5.11).
Controller for the animation layers, in the game for gestures of the head while steering and boosting: [animation-layers.md](animation-layers.md) (packages 6.5.12 and 6.5.14).
Skinning, and driver and kart in step: [skinning-and-sync.md](skinning-and-sync.md) (package 6.5.13).
Bringing a driver and kart into the game, handoff to Sprint 7: [driver-import.md](driver-import.md) (package 6.5.14).
Physics, order of calls, old against new engine: [physics.md](physics.md) (package 6.5.15).
Sound, music and streaming, old against new engine: [audio.md](audio.md) (package 6.5.16).
Interface, window sizes, display scaling and the building block for curved text: [gui.md](gui.md) (package 6.5.17).
Archive manifests, prototype and plan for optional worlds: [dlc-packages.md](dlc-packages.md) (package 6.5.18).
Saves, JSON and how to build on this computer: [saves-and-builds.md](saves-and-builds.md) (package 6.5.19).
The five tracks, old against new engine, and how to test whole races: [tracks.md](tracks.md) (package 6.5.20).

## Version lock

| | Before | Now |
| --- | --- | --- |
| Version | 1.14.1 stable | 1.14.2 stable, released 2026-12-10 |
| Engine, Bob and editor SHA-1 | `ee283d4dad9fa451dd6399d83602e1dc25133681` | `6e41e89fcfe6b560631b4387edbe3740c398f73c` |
| `bob.jar` SHA-256 | `f47e0d21…b710b45` | `360254ced485cd1ed35c56143acefc3954ee3753745e110699643c9fc9cdf7c9` |
| Editor `Defold-x86_64-linux.tar.gz` SHA-256 | – | `3e89e12b788de40ed60cc6a002119961d01a04da10ec405720fb0d00c76e16f3` |

Sources: `https://d.defold.com/stable/info.json`, the GitHub release `1.14.2` (not a prerelease) and its published
digests; both files were hashed after the download. `tools/defold-version.json` stays the only pin. Going back
means going back to the commit before this change: the old pin downloads and checks Bob 1.14.1 again.

## What had to change

1. **Bob no longer packs an archive in `build`.** `--archive` is ignored with a warning, only `bundle` writes
   `game.arcd`, `game.arci` and `game.dmanifest`. Development runs load loose files from `build/default`.
2. **An old archive must go.** The engine prefers `game.dmanifest` to the loose files. The 1.14.1 archive left in
   `build/default` made 1.14.2 print `ERROR:RESOURCE: Empty resource path` and never reach the game.
   `tools/defold_build.py` removes a leftover archive before every Bob run (`tools/defold_output.py`).
3. **`game.graph.json` has a new form** (version 2): an object with `nodes` and `outputs` (SHA-256 and size of every
   compiled file). The capacity analyzer, the audio manifest, the benchmark tools and the music matrix now read the
   build through `tools/defold_output.py`, which understands both forms. In their JSON, `game_arcd_sha256` and
   `arcd_sha256` hold a hash over the compiled files when there is no archive.
4. **The OpenGL rescue engine did not link** (`undefined symbol: dmPlatform::…`). Linux builds of 1.14.2 contain Vulkan
   and OpenGL by default; excluding Vulkan now also needs `libs: [platform]`. `game/render/opengl.appmanifest` holds
   what the 1.14.2 editor writes for "OpenGL" alone.
5. **Licences:** 20 of the 21 engine notices have the same bytes in 1.14.2. LuaCJson left the engine; its notice stays
   because `game.project` bundles it, with a remark in `assets/licenses/defold/sources.json`.
6. **`game/content/fx/fx.atlas` named eight images twice** (as image and as animation). Bob accepts that, the editor
   refuses to build, in 1.14.1 as well as in 1.14.2. The eight animation entries are gone; the ids are the same.

`game.project`, shaders, scripts, assets and saves are unchanged. All project settings exist in 1.14.2 with the same defaults.

## Good to know

- The packed archive grew from 225 MB to 262 MB: Bob prepares the vertex data at build time (`.modelbuffersc`, 179 MB
  packed) where 1.14.1 stored `.meshsetc` (142 MB).
- Do not rebuild while a game or probe runs from `build/default`: it loads its files one by one now.
- Bob refuses a `--bundle-output` below `build/`. Ours go to `dist/`.
- Bob writes `game.lupackages` beside the build output; it holds the project path in base64. It is not part of a bundle.
- The editor adds three lines to `.gitignore` when it opens the project (1.14.1 did too) and offers betas: decline both.

## Open, for later packages

- Windows: 1.14.2 starts from DirectX 12. Runs under Proton; a test on real Windows is still missing, no Windows release before it (6.5.06).
- macOS: both apps are built and checked on Linux, never started; no macOS release before a test on a real Mac (6.5.07).
