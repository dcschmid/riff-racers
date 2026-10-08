# Iron Chorus — anime arcade presentation pass

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.
> Iron Chorus was rebuilt from scratch as V2 on 2026-10-07 (new layout, sections, routes and kit);
> track names, route ids, lap lengths and file lists below describe that earlier pass. See
> [worlds/iron-chorus.md](worlds/iron-chorus.md) for the current track.

Implemented October 2026 against Defold 1.13.2. This supersedes the deliberately
faceted prototype presentation, without changing the circuit or racing systems.

## Result and scope

The entire circuit now shares a soft toon response: cool navy shadows, clean
steel surfaces, warm highlights, restrained colored rim lighting and explicit
amber emission. There are no black outlines, new render passes, PBR migration or
additional libraries. The existing palette shader and render script remain the
render architecture; native lights, PBR and post-processing remain opt-in.

The start/pit, Wall of Sound, Furnace Run, Main Stage, backstage, Solo Route,
Amplifier Straight and Final Riff retain their established placements. Existing
props have authored smooth/weighted normals and a coherent color hierarchy.
The Main Stage gains a broad canopy/fascia and three amber strips. The jump has
white approach chevrons and thin amber side guides. Its orange deck is shaded,
not an emissive flood. Existing midground geometry is preserved.

The native cubemap now has a blue-violet night gradient, broad cloud banks,
localized warm horizon glow and quieter industrial silhouettes. Its six faces
are 512×512 instead of 256×256: about 6 MiB uncompressed RGBA instead of 1.5 MiB.
This is procedural original artwork, not an external image dependency.

Existing grouped music reactions and reusable environment motion remain in use.
Three smoke configurations now set a minimum intensity of 0.65, preventing the
opaque smoke meshes from becoming black blobs during their scroll cycle. The
optional minimum defaults to zero, preserving other scroll configurations.

## Delivered assets

31 existing assets were polished through the connected Blender MCP, saved under
`assets/blender/`, and exported to matching paths under `assets/processed/`.
That historical pass used a legacy Blender MCP socket adapter; it has since been
retired. Current authoring uses the connected Blender MCP and bundled Blender launcher.

| Group | Assets |
| --- | --- |
| Drivers | kira-volt, jax-riot, nova-pulse, miles-groove, ella-rune |
| Karts | riff-runner, ironclad, static-spark, groove-machine, road-howler, shared wheel |
| Metal kit | wall-of-sound, metal-barrier-a/b, speaker-tower, equipment-case-stack, track-light, stage-truss, pipe-module, furnace-module, solo-route-gate, final-riff-arch |
| World life | ambient-worker, crowd-row-a/b, fan-rotor, stage-panel, light-sweep, smoke-plume, ambient-sparks, distant-rig |

Drivers have rounded heads, tailored torsos, large readable hair shapes and
simple graphic eyes. The five kart bodies use clean closed shells with distinct
proportions, accent colors and class silhouettes. Driver/kart definitions remain
separate; all 25 combinations retain the existing configuration architecture.
Wheel, seat and exhaust anchors are preserved. No handling profile, chase camera,
AI, checkpoints, lap validation or Groove gameplay implementation was replaced.

| Driver | Triangles | Kart | Triangles |
| --- | ---: | --- | ---: |
| Kira Volt | 2,228 | Riff Runner | 712 |
| Jax Riot | 2,012 | Road Howler | 724 |
| Nova Pulse | 2,348 | Static Spark | 676 |
| Miles Groove | 2,108 | Groove Machine | 712 |
| Ella Rune | 2,408 | Ironclad | 832 |

The shared wheel is 316 triangles. Five drivers, five bodies and twenty wheels
total **21,080 triangles**, below the 30,000 roster budget.

Every delivered GLB has one opaque `Surface` material, authored normals,
`COLOR_0`, metres, Y-up and the established +Z forward convention. Vertex-color
alpha is a mask: 1 means shaded, 0 means emissive; it is not transparency.
The runtime world still uses the shared palette and sky material domains.

Wall of Sound remains **18 × 7.988 × 3 m**, ground-center origin and **11,444
visual triangles**. An exact comparison of all 317 source objects confirms
unchanged vertices, faces, transforms and collision membership. The track
opening and overall silhouette are preserved.

## Validation and gameplay review

All 31 working files passed the skill scene validator and asset report, closed
mesh checks, applied transforms, one-material checks, emission-mask checks and
GLB import round-trip dimensions/triangle checks. Front, side, rear, three-quarter
and gameplay-distance previews are under `build/evidence/anime-arcade/assets/`.
Working files open with the asset scene active and no review cameras saved.

The full `./tools/assets build` regenerates the approved exports through
`anime_polish.export_approved()` before building the circuit. The pass therefore
survives the normal asset pipeline rather than depending on one manual export.

`./tools/validate` passes 29 Python tests plus the Lua gameplay, polish,
world-life, racer and native-animation assertions. Defold build, engine smoke
and polish smoke pass. The engine race probe completes three valid laps with
all five racers in 62.05 simulated seconds, with 30 boost hits, 15 jumps and 15
landings. The physics polish probe traverses the Solo Route and exercises paid
Amplify. Input/controller code is unchanged.

Actual engine chase-camera screenshots reviewed include Main Stage, Furnace
Run, Solo Route and Final Riff (`build/evidence/stage.png`, `furnace.png`,
`solo.png`, `final-riff.png`). Road edges, the jump, opponent silhouettes and
landmarks remain readable. These are engine captures, not Blender beauty renders.

## Performance and limits

Controlled repeats used the same pinned engine, Xvfb, 1280×720, four-sample MSAA,
vsync off, two llvmpipe threads and a stationary start-grid chase camera. Each
run lasted 15 wall seconds and excluded three warm-up seconds. The old project
was built from the rollback snapshot in a separate directory.

| Run | Mean FPS | Median frame, ms | p95 frame, ms |
| --- | ---: | ---: | ---: |
| Before, repeat 1 | 21.52 | 44.54 | 59.76 |
| Before, repeat 2 | 22.33 | 44.01 | 48.41 |
| After, repeat 1 | 21.09 | 46.86 | 50.66 |
| After, repeat 2 | 20.93 | 47.19 | 50.69 |
| Current geometry, legacy shader | 21.07 | 46.98 | 50.55 |

Average FPS decreases about 4.2%; average median frame time increases about
6.2%. The p95 measurements overlap and vary between baseline runs. The shader
toggle alone has no measurable FPS difference here. An earlier contended 7.46
FPS baseline is excluded from the comparison. Raw logs/JSON are in
`build/evidence/anime-arcade/`.

These are software-renderer observations, not a GPU certification. Hardware
60 FPS and a GPU p95 regression bound remain unverified. The benchmark covers
the start view; gameplay probes and section captures establish correctness and
readability, not whole-lap GPU timing.

Static scenery is **150,172 triangles**, up 156 (0.104%) from 150,016. Exported
vertices decrease from 354,189 to 264,469 through shared smooth normals; static
GLB size decreases from 13,135,728 to 10,266,200 bytes. No new model components,
physics bodies or particle pools were added: 83 active model components, 281
static collision bodies plus five karts, and the existing 18-shard effect pool.
Draw calls were not directly instrumented. Collision remains simple and
unchanged; decorative scenery has no new physics bodies.

## Reversibility and next work

Set `[racing] toon = 0` to compare the legacy shader on the current assets.
This does not restore the old geometry, sky or palette.

The disposable before-pass snapshots and their restoration utility were removed.
Use version control for historical revisions; current review/build commands are in
[repository-guide.md](repository-guide.md).

Safe Qwen/YOLO follow-ups: bounded placement/color tuning in existing world
configuration; extending current ambient-motion presets; captures of additional
chase-camera corners; hardware profiling with the documented benchmark. Preserve
material count, lane clearance and driver/kart separation. Shader architecture,
toon threshold changes, source mesh replacements and PBR adoption need explicit
visual/performance review. Keep PBR experimental: this pass needs no migration.

All geometry/art in this pass is original project work; provenance is recorded
in `assets/licenses/ASSETS.md`. No unknown-license assets or dependencies were
introduced. `assets/source/` and the registered source checksum remain unchanged.
