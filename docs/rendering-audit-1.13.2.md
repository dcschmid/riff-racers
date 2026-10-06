# Riff Racers rendering audit — Defold 1.13.2

> Historical rendering evidence from 2026-10-02, not current art or resource quotas.
> Use [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md)
> for production; the current shader has six practical-light pools. Historical
> texture sizes and experiment settings below are measurements, not asset ceilings.

2026-10-02. Bob and engine: pinned 1.13.2 / `20692b3`. Track, physics, AI,
checkpoints, kart controller and chase camera were preserved. No source asset was
modified. No Rendy, Operator, Illumination, Tweener or FMOD was installed.

## Architecture and implemented additions

| Area | Existing architecture / result |
|---|---|
| World rendering | Custom forward render script; depth/culling, 4× backbuffer MSAA, vertex-color `Surface` palette, diffuse shading, distance fog; GUI follows 3D. Static circuit is one 150,016-triangle GLB. |
| Native lights | Ambient + world-space directional components prepared in the main scene; switch **off by default** pending GPU acceptance. All four types, including point/spot, built and ran in the isolated subset. Existing emissive/music palette remains independent of illumination. |
| Sky | **Enabled:** six original 256×256 native cubemap faces, dark blue/charcoal gradient, angular industrial horizon and sparse amber lights. Uses the existing sky quad with camera-direction sampling; no sky collision or replacement of midground meshes. Defold supplies cubemap resources, not a dedicated Skybox component. |
| Grading / halo | **Enabled:** tiny saturation/cool-balance adjustment in the palette shader, no extra pass. **Prototype only:** optional full-resolution render target with grading and a restrained four-neighbour LDR highlight halo; disabled because it loses backbuffer MSAA. This is not HDR bloom or an emissive-only extraction. HUD is excluded. |
| World motion | **Enabled:** reusable `native_animation.lua` uses `go.animate` for seven fans, two panel pulses, four warning groups and three stage sweeps. Ten stationary pivots preserve local rotation axes. Section/Remix changes update animation strength; BPM config controls cycle duration. Pause cancels motion; resume restores full pulse/sweep range. Scroll/oscillate retain existing sampling. |
| Input | Explicit built-in gamepad mapping; original additional steering threshold `.15` moved into config without changing its response. Gamepad 0 owns player/UI input; disconnect clears held pad state; left shoulder now requests Remix. No kart handling change. |

Native lights require shaders that consume the engine LightBuffer; adding a light
component alone cannot illuminate the old material. The shader supports up to four
punctual lights; engine component capacity is eight, including ambient. In pinned
1.13.2 the light updater uses the owning GO transform, so set directional/spot
rotation on that GO rather than an embedded component offset.
[Official light manual](https://defold.com/manuals/light/),
[1.13.2 light updater](https://github.com/defold/defold/blob/1.13.2/engine/gamesys/src/components/comp_light.cpp),
[official skybox example](https://defold.com/examples/model/skybox/).

## Dependencies and PBR test

Production additions require **no third-party library**. PBR comparison copies only
the official MIT shader directory, pinned to `defold/asset-pbr` commit
`0a8748fb3d6180b20b84d0817b459e3b4e789c93`; the original comparison verified its archive SHA-256 and license.
The retired comparison added no production dependency. Nothing was added to main project
library dependencies. No upstream demo geometry, textures or camera library was
imported. The disposable comparison projects, archived fixture shaders and generator
were removed during repository cleanup; this report preserves the rendering decision.

The identical subset contains Wall of Sound, one speaker tower, one furnace and an
assembled Riff Runner/Kira kart. It compares the archived existing palette shader,
native Lambert, and **unmodified official PBR**, with the same camera/geometry and
same four light components. PBR provides a working GGX rendering path, but makes
our dark palette substantially lighter and reduces orange accent separation. The
current one-material vertex-color meshes do not encode separate cabinet/steel
roughness, metalness or emissive channels. The tested official shader has no IBL.
Recommendation: **do not migrate the game**. First agree a color-space/emissive
workflow and roughness/metalness authoring for this subset, then seek visual and
hardware-performance acceptance. Keep road, barriers and silhouettes on the
arcade palette material. [Official PBR source](https://github.com/defold/asset-pbr/tree/0a8748fb3d6180b20b84d0817b459e3b4e789c93).

## Performance evidence

Xvfb, 1280×720, vsync disabled, Mesa 25.2.8 **llvmpipe software rendering**, two
software threads. Fixed grid/subset view, 15 wall-clock seconds, first three
excluded. Numbers measure whole frame intervals, not GPU time or gameplay ticks.

| Test | FPS | Median / p95 frame ms |
|---|---:|---:|
| Original full game, before | 8.84 | 122.28 / 149.46 |
| Legacy switches, final repeat | 10.46 | 123.63 / 131.72 |
| Final safe defaults: sky + native motion + tiny grading | 8.88 | 130.79 / 135.76 |
| Same game, native lights enabled | 7.72 | 148.23 / 168.20 |
| Optional grading/halo target, final run, native lights off | 14.80 | 67.32 / 74.52 |
| Four-asset legacy subset, repeat | 27.02 | 40.64 / 48.05 |
| Four-asset native Lambert subset | 20.33 | 54.99 / 67.92 |
| Four-asset official PBR subset | 13.13 | 75.82 / 79.12 |

Host variation is substantial: full-game legacy repeats ranged 7.68–10.46 FPS,
safe-default repeats 8.41–8.88, and optional-target runs 9.23–14.80. Earlier subset
runs were 20.40 / 19.17 / 16.80 FPS.
Do not interpret the optional target's FPS as a quality-neutral speedup: its scene
is single-sampled whereas normal rendering retains 4× MSAA. Safe defaults sit
within the observed full-game range; native lighting/PBR remain opt-in until a
real GPU test. No reliable GPU timings or draw-call counter were available.
Historical measurements are retained here; disposable comparison images/logs were
removed. Current game frame measurements use `tools/render_audit/benchmark.py`.

There are 84 possible model components versus 83 before, within the configured
128; the added post model draws only when its pass is enabled. No new physics
bodies or particle emitters. The cubemap has approximately 1.5 MiB RGBA texels
before mipmaps; the optional 1280×720 color/depth target is approximately 7 MiB,
backend-dependent. Production uses two light components; no added shadows.

## Reversible switches and validation

Defaults in `game.project`:

```ini
[racing]
native_lights = 0
skybox = 1
native_animation = 1
color_grade = 1
post_processing = 0
bloom = 0
```

Engine `--config=racing.<name>=0/1` overrides them. For the visual baseline switch
skybox, native_animation, color_grade and native_lights off; keep post_processing
off. The old fixture shader was retired during cleanup. Main processed GLBs and
Blender files were not changed by the rendering audit.

Validation: `./tools/validate` passes 34 gameplay assertions, 27 Groove/Remix/Solo
assertions, motion/roster checks, source/license hashes and 24 Python tests,
including native animation pause/resume/full-range lifecycle and editor HTTP
failure paths. Production and all three subset projects compile under 1.13.2.
Engine race smoke passes five drivers / three validated laps; actual keyboard
input smoke also passes drift boost, pause/resume with frozen native scenery, and
recovery/restart. Chase views at Furnace, Stage and Final Riff were inspected.
Detailed evidence is recorded in `docs/verification.md`.

## Gamepad and automation audit / next visual pass

Pinned built-in Linux Xbox/PlayStation mappings generally use `.2` native dead
zones (some devices `.1`). The additional `.15` steering threshold is applied
after device mapping; triggers have no extra gameplay threshold. No calibration
or rescaling was imposed without hardware evidence. A physical pad was unavailable:
keyboard injection and pure adapter tests cannot certify a controller's mapping,
trigger rest position or effective dead zone. Test Xbox/DualSense neutral return,
full steering, triggers, unplug/reconnect and Remix on the target machine.
[Official gamepad manual](https://defold.com/manuals/input-gamepads/).

The editor HTTP client discovers `.internal/editor.port`, checks live OpenAPI and
uses compile/run with explicit success checks. No open editor was available, so
HTTP behavior was tested with a mock server; pinned Bob remains the validated
headless route. Commands and safeguards: `docs/defold-editor-automation.md`.

Next Iron Chorus pass: review sky/horizon and cabinet/truss contrast over a full
lap on a real GPU; test one native warm point light at Furnace Run and one stage
spotlight, within the matching configured shader allocation. Tune zone composition through data,
not controller/camera changes. Finish the PBR subset's palette/emissive authoring
before approval; keep bloom optional until an antialiased target path earns its
cost. Safe Qwen work: bounded light/animation config edits, sky generator palette
adjustments and the documented compile/run workflow, with the existing checks.
