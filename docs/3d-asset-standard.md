# 3D production and Defold delivery

The visual authority is [art-style.md](art-style.md): **Premium Stylized Low-Poly
Anime Racing**. Its category/LOD guidance is implemented by
`tools/validation/art_policy.py`. Counts are metrics and advisory warnings, never
artistic rejection thresholds. This document specifies delivery, not a competing
art direction.

The binding production process is [3d-asset-pipeline.md](3d-asset-pipeline.md):
supplied reference art → direct live Blender MCP modeling → iterative comparison
and correction → QA → Defold 1.14.1. Use `riff-racers-3d` above external specialists.
The confirmed engine handoff is also indexed in its
[Defold export reference](../.claude/skills/riff-racers-3d/references/defold-export.md).

## Preserve masters

Never modify `assets/source`; license registry hashes remain binding. Editable
masters are in `assets/blender`, delivered runtime files in `assets/processed`.
New/reconstructed candidates default to `build/scratch/art-candidates`; publishing
requires an explicitly requested `--publish`. Historical recipes reconstruct old
content and are not approved new visual benchmarks. Normal builds export authored
sources; they must not reconstruct an actor from a lower-detail recipe.

Validators are read-only. They write evidence under `build/evidence`, never save
`.blend` files, strip master materials, purge master scenes or overwrite runtime
GLBs. Export uses independent evaluated copies and retains UVs/authored normals.
Unsupported textured/material mappings fail with an explanation rather than being
silently reduced to vertex colors. Do not bake arbitrary images to a palette.

## Export contract

Metres; glTF Y-up / +Z forward (Blender Z-up / -Y forward). Preserve existing
anchors, footprints and collision interfaces. Apply export transforms on copies;
source parts may retain intentional transforms. Non-manifold edges are reported
for visual meshes (open decals/foliage can be intentional); collision geometry
requires its own structural checks.

The current project binds the opaque `Surface` slot to a COLOR_0 palette shader.
RGB is palette color; alpha is a constant surface response per face:
0 emissive, .25 hair, .375 brake disc (steel that glows with the wheel's heat), .5 metal, .625 skin, .75 satin/paint, 1 matte. It is not opacity.
Garage recoloring depends on .75; fixed cockpit/trim must retain their codes.
This is a project material binding, not an engine-wide one-material ceiling.
Multiple master materials remain intact. To deliver textures or new runtime slots,
extend Defold model/material samplers explicitly and verify in the engine; the
current exporter refuses unconfigured mappings. Tangents are required when normal
maps are deliberately bound. No source texture downscale or lossy compression
occurs by default, and no texture profile currently imposes a project resolution
cap. Use category and LOD-appropriate derivatives and report decoded dimensions.

Subdivision, bevels and weighted normals can contribute quality. Static exports
evaluate modifiers on copies; mismatched viewport/render subdivision must be
resolved explicitly, never exported at silently lower resolution. Decimate,
Remesh and Weld are forbidden on automatic LOD0 export. Geometry Nodes require an
explicit reviewed bake. Triangulation is topology conversion, not reduction.
No Draco, meshopt, quantization or post-export simplification pass is enabled.

Animated production drivers require a rig and valid normalized weights. Retain
shoulders/elbows/knees/head/hand topology. Mika's runtime delivery is one skinned
mesh without animation plus ten separate action GLBs (one animation id per file,
including `stand_idle`), with baked frame sampling and animation-size optimization
disabled; see [mika-blaze-premium-rebuild.md](mika-blaze-premium-rebuild.md). Verify clip duration, hierarchy
and deformation; preserve the original rig/action state on every export, including
failure. Legacy static drivers remain usable pending rebuilding but do not pass a
new driver's rig requirement. Four influences in the supplied GPU shader are an
actual binding constraint, not a bone-count quota. Additional influences need an
explicit shader/runtime change.

## LODs

`tools/blender/lods.py` makes independent copies. No reduction is selected by
default. Explicit ratios affect LOD1/LOD2 copies only; LOD0 is never a reducer input.
Save variants to separate files, never the master path. A `.lods.json` beside an
asset records master SHA-256, required levels and export paths; validators check
missing variants, aliasing and master changes. Require variants only when the asset
brief/runtime actually uses them. Existing assets have no generated LOD suite and
runtime distance switching remains future work. Do not pretend absent LODs exist.

## Technical limits and performance

Keep the pinned Defold 1.14.1 engine and Lua/Bullet pipeline. There is no justified
project triangle, vertex, bone, animation-count or GLB-byte ceiling. GLB buffer
bounds, finite data, valid indices, nonempty surfaces, skin indices/weights and
positive-duration animation are hard structural checks. One skeleton root and
compatible model vertex space/material are necessary for engine skinning; see
[official model documentation](https://defold.com/manuals/model/).

Current configured pools remain: 1,536 collision objects (validator reserves
headroom at 1,400), 2,048 collection instances, 2,048 resources, 256 model components,
8 engine lights, 192 sound components and 48 playing sounds. The shader has six
practical light pools and twelve kart contact shadows, and the feedback system
has eighteen reusable shards. These bound engine allocation or fixed shader work;
they do not constrain source mesh fidelity. GUI max_nodes/headroom and audio
voice pools are separate UI/audio safety checks. Track slope, checkpoint and
collision tests remain gameplay invariants. The environment instance check now
uses actual configured model capacity with racers/effects/chunks reserved.

Measure representative twelve-racer races, busiest zones, split screen and garage
close-ups. Record hardware/backend, frame CPU/GPU time, draw calls/material slots,
visible geometry (including four wheel instances), texture/resource memory and
overdraw. A software smoke test is correctness evidence, not a desktop GPU FPS
certification. Change LODs, instancing or batching in response to measurements.
Do not infer game performance from one driver's polygon count.

## Commands

- `./tools/validate`: content/license/freshness checks, objective GLB/LOD checks and tests.
- `python3 tools/validation/art_quality.py`: all export metrics; optional explicit GLB paths.
- Live Blender MCP `get_scene_info` / `execute_blender_code` / `look`: source inspection, export-copy preparation, multi-angle reference and deformation review. Do not run ad-hoc headless Blender probes.
- `./tools/defold build` and `./tools/defold smoke`: engine delivery and startup/race correctness.

Only the established `./tools/assets build` rebuild pipeline may run headless
Blender, using the bundled launcher under `.agents/skills/riff-racers-blender-asset/scripts`.
Historical standalone Blender scripts remain tooling history, not an alternate modeling surface.
Visual approval and asset reconstruction remain separate from structural validity.
