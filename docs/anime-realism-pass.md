# Stylized 2.5D Anime Realism — first foundation pass

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.

October 3, 2026. The official direction is now `docs/art-style.md`; it supersedes
the visibly low-poly prototype and the first compact anime-arcade interpretation.
This pass establishes a more dimensional foundation. It does **not** claim that
all characters/environment now meet the final premium art target.

## Implemented

- Existing shared shader: continuous volume light blended with controlled cel
  regions, softly blended satin/metal highlights, colored shadows and subtle rim.
  Distance haze begins at 45 m rather than 80 m. No new rendering architecture,
  fullscreen passes, outlines, libraries or PBR migration.
- Five existing original drivers: defined jaw/cheek/forehead volume, flat graphic
  anime eyes with colored irises, tapered sculpted hair locks, smoother fitted
  torsos. Clothing remains matte; skin/hair receive restrained satin response.
- Five existing karts: smoothed sculpted shells, separate class silhouettes,
  fenders positioned from the existing wheel configuration, rear diffuser blocks
  and radiused tyre profiles. Seat, steering, wheel and boost anchors are retained.
- Existing Iron Chorus kit: authored steel/matte response with the same palette
  and geometry. Selected large service-building/roof/stage edges receive broad
  two-segment bevels in the circuit builder. Small additional case/furnace bevels
  were removed after measuring their poor cost/readability tradeoff.
- Existing original cubemap: deeper navy/violet gradients, warm local horizon
  glow, broad cloud banks and quiet painted distant spotlight fans. The real
  midground and current grouped ambient/music motion are preserved.

All 31 affected working assets were edited/exported through the connected legacy
Blender MCP addon using a now-retired legacy socket adapter. No addon was installed.
Working files remain under `assets/blender/{drivers,karts,metal}` and matching GLBs
under `assets/processed/`. Sources open with a single active asset scene, canonical
`Surface`, applied transforms and no review camera.

## Material contract

One opaque `Surface` per GLB, metres, Y-up/+Z forward, authored normals and
`COLOR_0`. Alpha now stores response: **0 emissive, .5 metal, .75 satin, 1 matte**.
Old 0/1 assets remain compatible. Emission tests alpha below .1; output alpha
stays 1. No new vertex attribute, image sampler or runtime material is required.
The asset validator/tests check quantized codes and distinguish lit body colors
from emissive boost hardware.

`racing.surface_detail=0` disables the new volume/highlight/haze refinements on
current geometry for a shader comparison. It does not restore old models or sky.
Native light/PBR/post experiments remain opt-in; normal 4× MSAA is unchanged.

## Geometry and collision

| Model | Triangles |
| --- | ---: |
| Kira Volt | 2,904 |
| Jax Riot | 2,812 |
| Nova Pulse | 3,068 |
| Miles Groove | 3,080 |
| Ella Rune | 2,896 |
| Riff Runner | 1,300 |
| Ironclad | 1,420 |
| Static Spark | 1,264 |
| Groove Machine | 1,300 |
| Road Howler | 1,312 |
| Shared wheel | 396 |

The complete roster, including twenty wheels, is **29,276 triangles**, below
30,000. Static scenery changes from 150,172 to **151,084 triangles** (+0.607%),
264,469 to 265,849 exported vertices, and 10,266,200 to 10,321,304 GLB bytes.
The cubemap remains six 512×512 faces; its memory allocation is unchanged.

Wall of Sound remains 18 × 7.988 × 3 m and 11,444 visual triangles. Exact hashes
of source vertices, faces, transforms and collision membership match the approved
landmark. No collision body or racing geometry changes: 281 static bodies plus
five kart bodies. Existing 83 active model components and 18-shard pool remain.
No measured draw-call number is available; no material/component/pass was added.

## Verification

Work proceeded through a three-asset Kira/Runner/wheel prototype, full asset
rebuild, actual engine review/race probe, then the remaining roster and kit.
All 31 assets passed the skill scene validator and asset report, manifold checks,
dimension/transform/material checks, surface-code checks and GLB import round trip.
Front/side/rear/three-quarter/distance views remain under
`build/evidence/anime-arcade/assets/`; current reports are collected in
`build/evidence/anime-realism/asset-summary.json`.

`./tools/assets build`, `./tools/validate` and `./tools/defold build` pass.
Validation includes 30 Python tests, the existing Lua gameplay/polish/racer/world
life/native-animation checks, immutable source checksums and all 25 driver/kart
combinations. Actual engine smoke passes with all five racers completing three
valid laps. The physics polish probe passes Solo traversal and paid Amplify.
The optimized shader is rebuilt and tested again in the engine.

Reviewed engine chase-camera captures include grid, Furnace Run, Main Stage,
Solo and Final Riff. Road edges, launch chevrons, barriers, merges and opponents
remain visible. These screenshots are in `build/evidence/`; final copies accompany
this pass under `build/evidence/anime-realism/gameplay/`.

## Measured performance

Same engine/host, Xvfb 1280×720, 4× MSAA, vsync off, two llvmpipe threads,
15 wall seconds at the stationary ready grid, first three seconds excluded.
Runs are sequential; raw JSON/logs are in `build/evidence/anime-realism/`.

| Run | FPS | Median frame, ms | p95 frame, ms |
| --- | ---: | ---: | ---: |
| Before | 18.01 | 54.97 | 60.07 |
| Before repeat | 17.31 | 57.63 | 62.68 |
| Final optimized | 16.30 | 61.32 | 65.61 |
| Final optimized repeat | 16.11 | 61.96 | 66.22 |
| Current geometry, surface detail off | 16.21 | 61.54 | 66.22 |

The final mean FPS is about 8.2% lower, with average p95 about 7.4% higher than
the two before runs. This is not free polish. The detail switch alone makes no
measurable difference in the final software-renderer run; geometry and host
variation also affect timings. No target-GPU 60 FPS claim or whole-lap timing
claim can be made from these measurements.

The initial material prototype used variable powers and measured 14.33–14.42 FPS.
It was replaced by fixed polynomial highlight/volume calculations and skips
highlight work for matte/emissive surfaces. Those exploratory `after*.json` files
are retained, but **`optimized*.json` records the delivered shader**.

## Reproduction and reversal

Regenerate the original sky with `python3 tools/render_audit/skybox.py` when editing
its generator. Then run the existing full asset build, validation, Defold build
and smoke. Use the skill's `blender-run.sh` as `BLENDER` on this Flatpak setup.
The full asset build reexports annotated working files; it does not regenerate
the separate sky images automatically.

The disposable before-pass snapshots and pass-specific restoration utility were
removed. Use version control for historical revisions and the current asset standard
for source review/export.

## Remaining visual work

The official target is premium anime-inspired presentation; the delivered models
are still a modest procedural foundation. Clothing/elbow joins and seated poses
need further authored refinement, expressions are static, and there is no facial
rig, hair animation, environment reflection or cast-shadow solution. Distant
facilities remain deliberately simplified. Do not equate budget compliance with
final character appeal or solve those gaps by subdividing the whole track.

Safe next work: chase-camera visual comparisons, bounded palette/placement tuning,
hardware profiling and use of existing animation presets. Driver pose/face art,
new surface codes, lighting/shadow architecture or PBR adoption need explicit
visual/performance review. Preserve independent driver/kart config and working
race/camera/AI/Groove systems. No external assets or dependencies were introduced;
`assets/source/` and its registered hashes remain untouched.
