# Art direction and automated quality-gate migration

> **Update 2026-11-08.** The authority [art-style.md](art-style.md) was retitled **True Low-Poly, Game-Ready Stylized 3D** by owner decision; "premium" no longer asks for added complexity and the roster is not rebuilt automatically (mixed field, see [roster.md](roster.md#mixed-art-direction)). The audit below describes the 2026-10-06 state and its gates; polygon guidance stays advisory.


2026-10-06. The authority is [art-style.md](art-style.md): **Premium Stylized
Low-Poly Anime Racing**. Low-poly is a deliberate visual language, not a target
for aggressive polygon reduction. [3d-asset-standard.md](3d-asset-standard.md)
specifies the actual delivery contract.

## Scope and evidence

The audit covered tracked and pre-existing untracked files: `docs`, `tools`,
`scripts`, `tests`, `game`, `assets` metadata, root instructions, `.agents` skill
instructions/templates/scripts, `.claude`, `.codex`, MCP configuration, release
wrappers, rendering experiments, Blender authoring/refinement/export/review tools,
GLB accessors, texture utilities and Defold pools/shaders. This checkout has no
`.github` directory or separate CI art gate. `tools/validate` and the release
validation wrappers are the automated entry points. Searches included Lua/script
assertions and literal numeric thresholds, not just Python budget names.

A read-only Blender inventory inspected **87 `.blend` files**. It found only
Armature modifiers in existing masters: no Decimate, Remesh, Weld or Geometry
Nodes modifier was hiding in them. The initial fingerprint manifest covers **278
downloaded source, editable master and runtime asset files**. These are protected
through this migration; no production roster or track geometry is reconstructed.
Existing Mika/Pulsefire files were already untracked when work began. Contrary to
some historical reports, the current catalog still uses the five original driver
and kart definitions; Mika/Pulsefire are not integrated into that catalog.

Evidence is under `build/evidence/art-migration`, `build/evidence/art-quality`,
and `build/evidence/art-quality.json`. Render captures show the existing art;
structural validity does not certify it against the new visual target.

## Quality-gate inventory

| Rule / location | Classification | Previous behavior → current behavior |
| --- | --- | --- |
| `docs/art-style.md` | REPLACE | Competing realism/artist-reference direction → global premium stylized anime direction, all asset categories, neutral branding and quality-first review. |
| `docs/3d-asset-standard.md`, asset rules, architecture/handoff, AGENTS/Qwen instructions, repository Blender skill and briefs | MODIFY | Old artistic guidance and competing production ranges → canonical style link, advisory category/LOD metrics and master preservation. |
| Historical art-pass, Golden Sample, Mika and legacy-audit reports | KEEP / MODIFY | Measurements retained; prominent historical notices supersede quotas, proposals and integration claims. They are not current production instructions. |
| World-life, Metal-world and verification reports | MODIFY | Historical 48/72 ambient and 128-model limits → explicitly dated measurements and current configured capacity; source-mutating exports are superseded. |
| Driver 10,000 / kart 8,000 / shared-wheel 1,200 triangle rejection in `refine_roster.py` and `test_anime_assets.py` | REMOVE / REPLACE | Hard failures → nonempty structural checks and shared advisory policy. |
| Full starter grid 100,000 triangles; circuit 150,016 × 1.2; exact Wall of Sound 11,444 triangles | REMOVE / REPLACE | Aggregate/exact topology assumptions → metrics and real export validity. Landmark placement dimensions remain an interface check. |
| Worker 900; crowd rows 3,000; crowd silhouettes 2,500 triangles | REMOVE / REPLACE | Arbitrary ambient quotas → structural validity, category guidance and measured scene performance. |
| Driver emissive coverage below 2%; mandatory emissive kart vertices, saturation and two response classes | REMOVE / REPLACE | Artistic palette assertions → valid surface codes and meaningful lit surfaces. |
| Garage paint >100 vertices; >10 cream vertices; fixed cockpit-coordinate region | REMOVE / REPLACE | Legacy layout/hue/count templates → real paint mask and fixed regions across all primitives. |
| Exactly five driver/kart definitions in presentation validation | MODIFY | Blocks roster extensions → nonempty valid definitions and checked references. The existing five entries are unchanged. |
| `life <= 72` in presentation validation, `tests/world_life.lua`, smoke bootstrap | REPLACE | Coarse prop quota → configured model-component capacity, scene chunks, complete racers, effects and headroom. Runtime smoke counts instantiated components. |
| Skill `validate_scene.py`: >6 material-slot warning | REPLACE | Arbitrary warning → slot/triangle metrics; legitimate unit/scale diagnostics remain. Adds reducer detection. |
| `validate_anime_assets.py`, `review_metal_kit.py`, `review_wall_of_sound.py` | REPLACE | Cleanup, material removal, saving masters and/or replacing shipped GLBs during review → shared read-only source/export review with scratch round trips and checksums. |
| `anime_polish.py` | REPLACE | Reconstruct actors during a polish/export path, save source, remove UVs and flatten unsupported mappings → load authored master, evaluate copies, preserve UVs, explicitly validate palette mappings, dispatch skinned export. |
| Historical authoring/refinement recipes | MODIFY | Default writes to production `.blend` / GLB paths → candidates under `build/scratch/art-candidates`, explicit named assets and explicit publication. |
| `golden_mika.py` | MODIFY | Wrong starter-driver index and unsafe output choice → actual Mika builder, isolated background process and protected candidate output paths. Still an old recipe awaiting visual rebuilding. |
| Skill `export_glb.py` | REPLACE | Broad visible-object export / generic modifier application → project exporter, explicit mapping, candidate paths and master protection. |
| `mika_export.py` | MODIFY | Mutable rig/action/frame state; UV removal; implicit export optimization → restored rig state, independent weighted mesh copies, retained UVs/bones, sampled asset-declared clips with no count ceiling, no animation-size optimization or Draco. |
| LOD creation | REPLACE / ADD | No existing automatic LOD pipeline found → explicit independent copies, no default reduction, separate files and master/runtime-LOD0 checksum manifests. |
| `art_policy.py`, `art_quality.py`, `glb.py`, main validator | ADD / MODIFY | No shared objective art gate; static-only GLB assumptions reject animation-only files → shared structural checks, metrics, animation/skin checks and LOD protection. |
| `validate_mika_clips.py`, `validate_mika_hair_clearance.py` | MODIFY | Assumes unregistered Pulsefire exists in catalog; hair test uses undeformed rest data → configurable candidate kart/seat and evaluated seated hair geometry. No simplification or quota. |
| `validate_roster_assembly.py` | KEEP / MODIFY | Keep steering/lean, wheel-body and hand-placement checks; add a reusable candidate-seat resolver. No count limit. |
| Track generators, `metal_props.py`, `circuit_chunks.py` | KEEP | Spatial partitioning, authored placement and palette-specific batching; no triangle reduction. Preserve actual gameplay/collision and build freshness. See material boundary below. |
| Legacy Kenney `build.py` import | KEEP | Immutable archive → explicit starter fallback derivative; texture-to-vertex palette bake is lossy, confined to this legacy fallback. It is not the new master exporter. |
| Image utilities and render/review cameras | KEEP | Contact-sheet resizing and review-image resolutions affect evidence only. No source/runtime texture downscaler, compression profile, low-resolution bake or post-export mesh optimizer was found. |
| Procedural cubemap utilities `render_audit/skybox.py`, `skyboxes.py` | KEEP | 1,024-pixel face defaults are configurable generator inputs, not texture ceilings or source downscalers. These manually invoked legacy generators are not part of asset build/export; replace their designs deliberately during the lighting/sky backlog. |
| Release/build wrappers, asset registry and manifests | KEEP | License/source hashes, export freshness, build/runtime errors and package integrity are real correctness checks. No extra art quotas found. |
| Runtime pools, shader work, GUI/audio bounds and gameplay tests | KEEP | Allocation/layout/audio/gameplay constraints, not artistic geometry quotas. Listed below. |

### Modifier and export findings

No original automatic Decimate/Remesh/Weld reduction, meshopt/Draco pass,
automatic LOD generator, aggressive merge-by-distance or geometry quantization
was found. Historical helpers use low segment/ring defaults to construct old
assets; these are frozen recipes, not new acceptance targets. They no longer run
implicitly to reconstruct the roster, and do not overwrite masters by default.
Future reconstruction must change the recipe to match the new brief.

Bevel and Weighted Normal operations intentionally improve contours/highlights.
Subdivision Surface contributes quality; export now refuses differing viewport
and render levels rather than silently choosing the lower one. Triangulation is
topology conversion. Armature deformation is retained. Geometry Nodes need an
explicit reviewed bake. Decimate, Remesh and Weld cannot be automatically exported
on LOD0, including hidden modifiers. The new optional Decimate path requires an
explicit ratio on independent LOD1+ objects and cannot overwrite master/LOD0 paths.

Existing primitive-building helpers sometimes omit generated UVs because those
old recipes only use vertex colors. The new approved-source exporter retains
authored UVs. The static track chunk path still omits unused UVs and consolidates
palette materials **on runtime derivatives**. Its imported landmarks already
carry the approved palette binding, and preserve authored normals. This is a
specific current batching contract, not permission to strip arbitrary textured
masters. New textured assets fail explicit sampler validation until corresponding
Defold bindings are supplied; they cannot silently fall back to palette baking.

There is no project texture-resolution/compression ceiling. Source textures remain
masters; future hero/gameplay/distant variants require separate outputs and visual
review. Existing graphics quality switches affect shading/post effects, not source
geometry. Benchmark scripts record actual backend/frame times, and reject claims
of GPU performance when only software rendering is available; they impose no
asset triangle ceiling.

## Geometry, rig and visual policy

Driver LOD0 starts around **15k–30k** rendered triangles; hero kart body around
**20k–40k**, excluding its separately instanced wheels; each close-up wheel around
**2k–6k**. Higher values remain valid when visually justified. Category-specific
environment ranges live in the canonical document and shared policy. The policy
warns above twice a preferred upper reference, never rejects or reduces geometry.
Generic environments have no single arbitrary triangle range.

Driver rigs retain shoulders, elbows, knees, head/hands and deformation topology.
The current Mika contract has nine named clips: `drive_idle`, `drive_left`,
`drive_right`, `drive_accel`, `drive_brake`, `drive_hit`, `garage_idle`, `victory`,
`defeat`. These are required gameplay/presentation states for that contract, not
an animation-count ceiling. Other profiles may declare their own required clips.
Faces use expressive anime eyes, clean lids/iris/pupil/highlights, a deliberately
simple nose and mouth, and appealing cheek/jaw planes. Hair uses large clumps;
clothing uses bold panels/folds. Karts are chunky graphic machines; mechanical
detail supports major shapes. Smooth shading, selected hard edges and useful
bevels replace mandatory faceting.

Tracks use readable surfaces, hazards, traps, jumps, shortcuts and pickups.
Metal uses oversized speakers, amplifiers, stage steelwork, arches, chains,
flame motifs and concert lighting with useful midvalues. Iron Chorus, Razorline
Riot, Machine Reign, Cathedral of Ash and Frostfire Run keep their identities and
gameplay. Terrain, vegetation, architecture, garage/lobby staging, menus and VFX
share the same visual language.

## Every changed test

| Test file | Change and reason |
| --- | --- |
| `tests/test_anime_assets.py` | Removes actor/wheel/crowd/circuit/grid caps and exact triangle count; removes arbitrary emissive ratios and material-count assertion; checks all primitives, real surface validity and garage paint/fixed-region masks rather than legacy vertex counts/hues/cockpit coordinates. Preserves landmark placement dimensions and nonempty geometry. |
| `tests/test_presentation.py` | Proves 80 props can pass when real capacity permits, capacity exhaustion still fails, roster extensions are valid and animated resource generation keeps skeleton/material/clips/default animation. |
| `tests/world_life.lua` | Replaces the 72-prop artistic assumption with nonempty, uniquely identified valid content; allocation checks belong to the configured-capacity validator. |
| `tests/test_art_quality.py` (new) | Behavior fixtures above historical caps and new preferred ranges stay valid; unexpected growth warns; corrupt/empty geometry, missing material/normal/rig/image, invalid transforms, default/LOD0 reducers, source writes, missing/aliased/stale LODs and overwritten runtime LOD0 fail. No fragile textual cap search. |
| `tests/blender_art_quality.py` (new) | Real Blender exports and real authoring acceptance use an 81,920-triangle fixture; source/LOD0 survive explicit independent reduced LODs; accidental LOD0 reduction and implicit full-roster reconstruction fail. All outputs are scratch candidates. |
| `tests/test_blender_art_pipeline.py` (new) | Runs the actual Blender regression in normal unittest discovery. Only skips when the supported launcher explicitly reports Blender unavailable; exporter/authoring failures fail the test. |

## Every changed verifier

- `tools/validation/validate.py`: delegates all runtime GLBs to the objective gate,
  accepts valid animation-only exports, verifies registered skins/clips/LOD
  manifests, writes metrics and reads model capacity from `game.project`.
- `tools/validation/art_quality.py` (new): reports triangles, vertices, bytes,
  meshes/nodes, materials, textures/dimensions, bones/clips; checks actual buffer,
  hierarchy, transform, surface, skin, animation and source/LOD correctness.
  Required animation states are a minimum; extra compatible clips are accepted.
- `tools/validation/glb.py` (new): reads embedded accessors/texture dimensions,
  validates ranges and finite data without rewriting assets.
- `tools/validation/art_policy.py` (new): shared advisory policy and explicit
  modifier acceptance; no old/new artistic hard ceiling.
- `tools/blender/asset_review.py` (new): checksum-protected source/export review,
  evaluated geometry comparison, temporary round trip, required clips and optional
  multi-angle captures. Open visual surfaces are diagnostics, not automatic
  non-manifold rejection.
- `tools/blender/validate_anime_assets.py`, `review_metal_kit.py`,
  `review_wall_of_sound.py`: each now delegates to that read-only review.
- `.agents/skills/riff-racers-blender-asset/scripts/validate_scene.py`: metrics
  replace the six-slot warning; destructive LOD0 modifier detection is added.
- `tools/asset_import/presentation_assets.py`: real model allocation replaces
  the prop cap; nonempty catalogs replace fixed five-definition assumptions.
- `game/main/bootstrap.script`: smoke checks actual instantiated models against
  configured capacity rather than rejecting the 73rd environment prop.
- `tools/blender/validate_mika_clips.py`, `validate_mika_hair_clearance.py`:
  explicit candidate seat/kart support; hair checks evaluated seated topology.
- `tools/blender/validate_roster_assembly.py`: same genuine clearance assertions,
  plus shared explicit candidate-seat resolution.

## Hard technical checks retained and why

| Constraint | Why it remains |
| --- | --- |
| Immutable `assets/source`, legal registry and source SHA-256 | Provenance/legal integrity; downloaded master content must not be destroyed. |
| Candidate output outside production by default; source/LOD0 hash and path separation; no automatic LOD0 reducers | Protect authored fidelity and prevent destructive export/validation. Publication remains explicit. |
| Nonempty triangulated GLB, embedded bounded buffers, supported accessor encoding, finite values, valid indices/attribute lengths and node hierarchy/transforms | Invalid binary/render input is a real technical failure. Sparse accessors need an explicit verified conversion in this pipeline. No triangle/vertex/byte quota is added. |
| Opaque `Surface` runtime binding, authored `COLOR_0` response codes; configured textures/UVs/tangents | Current project shader/model contract. Additional material/sampler paths require explicit engine resources; this is not a Defold-wide material-count limit. |
| One visual mesh for imported static chunk modules | Existing placement/batching importer contract; many editable parts may be joined on an export copy. It is not a source object limit or generic GLB rule. |
| Driver skin, valid hierarchy/indices/inverse bind matrices, normalized weights, four influences in the supplied GPU binding | Valid deformation and current shader inputs. No bone-count quota exists. More influences require an explicit runtime binding change. |
| One root bone, compatible skinning vertex space/material, positive-duration clips and compatible bone names/parents | Actual engine/animation compatibility. No arbitrary animation-count ceiling. See the [official Defold model manual](https://defold.com/manuals/model/). |
| Model components 256; collection instances 2,048; resources 2,048 | Configured engine allocation pools, not per-mesh fidelity. Content reserves 12 six-model racer assemblies, 18 feedback shards, 8 spare models and actual track chunks. Raise pools deliberately if profiling permits. |
| Collision objects 1,536, with validation headroom at 1,400 | Bullet allocation and reserve for dynamic/auxiliary objects. Visual detail need not become detailed collision geometry. |
| Engine lights 8; six shader practical pools; twelve kart contact shadows | Engine pool and fixed uniform/fragment work. Artistic composition can improve within them; changing them needs matching shader/performance work. |
| Feedback shard pool 18 | Bounded reusable runtime effect allocation, not a source VFX triangle cap. |
| GUI shell 512 nodes; HUD 256; smoke/review headroom thresholds 200/240/300/400, credits pagination and viewport-fit tests | Prevent allocation exhaustion, overflow and unreadable presentation; do not constrain Blender meshes. |
| Sound components 192, playing instances 48; managed voices 33 (SFX 20, ambience 8, UI 2), music residency/transition bounds, SFX 16 MiB | Audio allocation/memory/headroom checks; independent of visual asset geometry. |
| Finite handling/placement, four wheel anchors, required spawns/checkpoints, route connectivity/slope, collision/landmark interfaces, assembly clearance and build signatures | Gameplay and asset/runtime correspondence. Existing five-racer smoke fixtures remain fixtures, not the maximum roster. |
| Device texture/framebuffer capabilities | Actual backend limits queried at runtime; no project texture downscaling or guessed 1k/2k art ceiling. |

## Validation and backlog

| Check | Result |
| --- | --- |
| `./tools/validate` | PASS: content, legal/source hashes, build freshness, 266 Lua files and gameplay/UI/audio suites; **135 Python tests**, including the actual Blender regression, pass. |
| `./tools/defold build` | PASS with the pinned Defold 1.13.2 toolchain. |
| Isolated high-detail Defold import/animation probe | PASS: the newly exported **114,584-triangle / 76,496-vertex / 52-bone Mika** candidate builds with pinned Bob and the existing GPU skinning material; all **nine** clips play through completion in the actual engine. Scratch project and build/runtime logs are retained; production catalog is unchanged. |
| `./tools/defold smoke --probe-timeout 600` | PASS: five racers, Bullet ground/ramp queries and three valid laps. The initial 180-second run timed out under software rasterization; the longer supported probe allowance passes without changing art or simulation. |
| `python3 tools/validation/art_quality.py` | PASS: **190 runtime exports**, including the nine animation-only GLBs, with count/size/material/skin/clip metrics and advisory warnings. |
| Read-only Blender source/export review | PASS: Mika Blaze, Riff Runner, shared wheel and speaker tower; evaluated geometry and scratch GLB import agree. Multi-angle existing-art captures are retained. Mika review was repeated after accepting asset-declared clip lists. |
| Blender regression | PASS on Blender **5.2.0 LTS**: real 81,920-triangle driver/kart/wheel exports and authoring candidates, explicit independent LODs, no default reduction, and source/LOD0 preservation. |
| Assembly and animation clearance | PASS: **25** existing driver/kart combinations; evaluated Mika seated hair; all **nine** current clips sampled every third frame plus endpoints. No sampled hair/kart or unintended body/kart intersections; six intended seat-contact samples reported. |
| Python compilation / skill validation | PASS: `compileall` for tools/tests/skill scripts; skill-creator `quick_validate.py` for the repository Blender skill. |
| Security | PASS: Semgrep `p/python`, **151 rules across 75 Python targets**, zero findings/errors. The four files changed during final review were rescanned: zero findings. |
| Whitespace | PASS: `git diff --check`. |
| Asset fingerprints | PASS: **278/278 unchanged**, none missing: 87 Blender masters, 190 GLBs and the downloaded source archive. |

Validation logs are retained under `build/evidence/art-migration`; detailed source
reviews are under `build/evidence/art-quality`, and export metrics are in
`build/evidence/art-quality.json`. No failing check was disabled to accommodate
obsolete assumptions; numeric artistic gates were replaced with actual
behavior/structural regressions. Software smoke evidence certifies correctness,
not hardware frame rate or twelve-racer GPU performance.

The final repository searches revisited styles/artist references, literal old
driver/kart/wheel thresholds, ambient limits, modifiers, exporters, textures,
instructions and release scripts. Remaining old style/quota matches are historical
reports with superseding notices, inventory entries explaining removals, or explicit
prohibitions. New soft ranges and unrelated gameplay/audio/UI values remain
deliberately. No active old artistic cap or automatic hero simplifier remains.

The first visual rebuilds are **Mika Blaze, Riff Runner, their wheels and representative
Metal modules** (speaker/amplifier, barrier/arch, rock/vegetation and landmark).
Existing Mika is 114,584 triangles with 52 bones and nine clips: technically valid
above the guideline, still subject to the new visual brief. Existing Riff Runner
is 6,620 triangles and its shared wheel 1,072: they are legacy models, not new
approved standards (Riff Runner was rebuilt on 2026-10-07: see
[riff-runner-premium-rebuild.md](riff-runner-premium-rebuild.md)). The speaker tower reviewed here is 1,024 triangles.

Then review/rebuild the remaining roster, category-specific track art across all
five identities, terrain/vegetation/gameplay objects, garage/lobby presentation,
lighting/materials/decals and stylized VFX. Pulsefire and the other pre-existing
untracked experiments are candidates to review, not implicit replacements for
Riff Runner. Do not run historical mass recipes to populate the planned twelve
drivers/karts. Runtime LOD switching and measured hardware race/garage performance
remain follow-up work: this migration supplies protected LOD generation and
objective checks, not a claim that distance switching or GPU profiling happened.

The host's previously documented nonfatal engine profiler web-server startup error
also appears in the isolated probe. All nine clips complete and the engine exits
successfully; no script/resource/model/graphics error occurs. Profiler HTTP is not
part of the art-delivery check. See the existing host note in
[verification.md](verification.md).
