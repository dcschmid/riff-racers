# Riff Racers 3D asset pipeline

This is the binding production workflow for new and explicitly requested reworked
drivers, karts, track assets, props, environments, buildings, vegetation and animated
environment assets. It prepares future work; it does not authorize automatic
roster, kart or track rebuilding. Art authority remains [art-style.md](art-style.md),
technical delivery [3d-asset-standard.md](3d-asset-standard.md), legal/source rules
[asset-rules.md](asset-rules.md).

```
REFERENCE ART
      ↓
REFERENCE ANALYSIS
      ↓
RIFF RACERS 3D RULES
      ↓
BLENDER DIRECTOR
      ↓
TASK-SPECIFIC BLENDER SKILLS
      ↓
CLAUDE + BLENDER MCP
      ↓
DIRECT BLENDER MODELING
      ↓
ITERATIVE REFERENCE / BLUEPRINT CORRECTION
      ↓
STYLIZED LOW-POLY GAME-READY ASSET
      ↓
OPTIMIZATION + QA
      ↓
DEFOLD 1.14.1
```

Claude models assets directly in Blender through the existing Blender MCP using
the supplied reference artwork. No automatically generated base mesh is assumed.
The same project rules apply when Codex works on an authorized asset task.

## Authority

```
Riff Racers Project Rules
        > Riff Racers 3D Pipeline
        > concrete Reference Art
        > project-specific technical requirements
        > external Blender Skills
        > general Blender conventions
```

Project rules include `AGENTS.md`, `docs/qwen-rules.md`, relevant architecture
and the authoritative art/export documents. A technical incompatibility must be
reported and solved explicitly; it is not permission to silently change a design.

Entry point: [riff-racers-3d](../.claude/skills/riff-racers-3d/SKILL.md).
It owns project style, reference fidelity, quality, game-ready and Defold rules.
[blender-director](../.claude/skills/blender-director/SKILL.md) is the subordinate
technical orchestrator selecting specialists. Skill activation is not automatic
agent delegation. The existing `riff-racers-blender-asset` remains a technical
delivery helper, available through its existing Claude symlink and `.agents` path.

## Reference analysis and correction

The owner's reference art is the visual source of truth. For implementation of
an existing design, preserve identity rather than freely reinterpreting it.
Analyze the supplied images before modeling: dimensions and ratios, silhouette,
landmarks, characteristic features, palette, materials, cameras and uncertainties.
Use the installed [analysis template](../.claude/skills/references/reference-analysis-template.md)
and [matching workflow](../.claude/skills/references/reference-image-match.md),
subject to the overrides in this document.

**FRONT / SIDE / BACK primarily establish geometry and proportions:** height,
width, depth, silhouette, relative positions, anatomy, head/shoulder/limb ratios,
vehicle dimensions, wheelbase, track width, wheel size, seat and building/prop
proportions. Where useful, align reference images/image planes in Blender with
consistent scale, axes and ground. Keep helpers out of export copies. Separate
perspective distortion or inconsistent views from measured geometry; record
unresolved conflicts instead of inventing missing dimensions.

**3/4 / HERO primarily establish visual and style truth:** volume, form transitions,
face/character/kart identity, design language, materials, color balance, recognizability
and overall effect. Rough front/side agreement alone is insufficient; the asset
must match from normal gameplay and three-quarter views too.

Model in this order: **scale → proportions → silhouette → primary forms → secondary
forms → functional parts → characteristic details → materials → rigging/animation
→ optimization → QA → export**. Schedule retopology/UVs where needed. No microdetail
before the underlying shape works.

At **blockout, silhouette, primary forms, secondary forms, details and materials**,
capture a screenshot/render, compare with the reference at matching view/scale,
write an actionable gap list, fix and repeat. Finish with multi-angle validation
and final corrections. Multiple improvement loops are required; a single modeling
pass, the external three-iteration cap or its 8/10 visual score is not acceptance.
If blocked by conflicting/missing evidence, report the gap; do not certify fidelity.

## Skill routing

All routes start with `riff-racers-3d → blender-director → reference analysis/match`
when artwork is supplied. All finish with `asset-optimization → qa-review →
export-pipeline adapted to the project → Defold validation`. Inspect both sides
of export; return to comparison/fixes when QA finds a gap.

`reference-image-match` is a **shared reference file**, not a separate installed
skill. Skill names below match the actual upstream directories. Only activate
skills needed by the task; availability does not require loading all 94.

| Asset | Technical specialists between the common start and finish |
| --- | --- |
| Character / driver | `character-artist → blender-modeler → lowpoly-style + stylized-style → retopology → uv-workflow (if needed) → materials → rigging → animation` |
| Kart | `vehicle-artist → hard-surface (if useful) → lowpoly-style + stylized-style → materials → collision-proxy (only if needed)` |
| Track prop | `prop-artist → hard-surface (if useful) → lowpoly-style + stylized-style → uv-workflow (if needed) → materials → collision-proxy (if needed)` |
| Environment asset | `environment-artist → prop-artist / hard-surface (as needed) → lowpoly-style + stylized-style → materials → uv-workflow (if needed) → collision-proxy (if needed)` |
| Building / structure | `environment-artist → hard-surface → lowpoly-style + stylized-style → uv-workflow (if needed) → materials → collision-proxy (if needed)` |
| Vegetation | `vegetation-artist → lowpoly-style + stylized-style → uv-workflow (if needed) → materials → collision-proxy (only for gameplay needs)` |
| Animated environment asset | `environment-artist / prop-artist → blender-modeler / hard-surface (as needed) → lowpoly-style + stylized-style → materials → rigging (if needed) → animation → collision-proxy (if needed)` |

Sculpting, hair-groom, cloth-sim, texture-workflow, procedural-modeling,
geometry-nodes, scene-assembly and set-dressing are optional specialists with a
specific benefit, not default dependencies. Bake/export only effects and animation
that the actual Defold runtime supports; Blender simulations are not runtime physics.

Default styles are `lowpoly-style + stylized-style` as adapted here. Premium
stylized low-poly means strong silhouettes, deliberate efficient geometry,
characterful proportions, clear colors and high-quality readability at speed.
It never means unfinished primitives, extreme faceting or minimum polygon count.
Ignore external PS1/PS2 defaults, mandatory tiny budgets, blanket no-subdivision
rules, texture caps and extra proportion exaggeration that contradicts references.
Anime, realistic, voxel, PSX, horror or other style skills need a concrete world/asset
reason; do not mix them automatically. The project's anime character direction
does not make the optional external `anime-style` a universal extra step.

## Own skill collection and Forma

Checked 2026-12-07 (Sprint 6 G08). The owner's skills live in `~/dev/github/skillset/skills/` and are linked into `~/.claude/skills/`.

| Tool | Use here |
| --- | --- |
| `forma-character-production` (workflow V2.0) | Drivers and karts only; its description excludes single props and environments, so track assets, stage modules, pit kit and crowd do not use it. |
| `lowpoly-reference-to-blender` | Modelling from reference images, props and environments included. |
| `game-asset-pipeline-shaders` | Material, texture and GLB audits. |
| Forma 0.4.2 (`~/.local/bin/forma`, `forma-mcp`) | Optional. The MCP server is registered in the owner's Claude client for `~/dev/github/forma-test` and, since 2026-12-09, for this repository (local scope, private to the owner, not in the repo; `claude mcp remove forma -s local` undoes it). Tools `eval`, `inspect`, `tx`, `export`; the CLI stays the documented path. |

All of them stay below `riff-racers-3d`. Where the two modelling skills allow background Blender scripts when the MCP is not connected, that does not apply here.

**Blender alone is the normal path; no step requires Forma.** Forma may supply technical base shapes (brackets, trusses, housings). Its GLB has the same metres and
axes but only positions, normals and UVs, no material and no `COLOR_0`: it passes through Blender for the `Surface` slot, colours and response codes before delivery.

Import gate for a new static module, passed by a test model on that date: material `Surface`; `FLOAT_COLOR` corner attribute `Color`; export with
`export_format='GLB', use_selection=True, export_materials='EXPORT', export_vertex_color='NAME', export_vertex_color_name='Color', export_yup=True`; origin on the
ground, forward +Z in the GLB; `python3 tools/validation/art_quality.py <glb>`; a look in the engine with `game/render/lowpoly.material`.

### Forma-to-Blender hand-over (A08)

Passed on 2026-12-09 with a throw-away stage-lamp bracket (7 parts, 132 triangles, not in the repository, not placed). Steps:

1. Forma source in Forma-Pipe, metres, front −Y, one named top-level part per piece (`forma eval --dialect pipe --strict --scene --json --out x.glb x.forma`).
   `--scene` writes each part as a glTF node, Y-up, front on +Z. All parts reported watertight, consistent winding, no degenerate faces.
2. Import that GLB into the live Blender through the MCP and rebuild it as **one mesh**: transform parts to world space, set flat shading, write a `FLOAT_COLOR`
   corner attribute `Color` (linear RGB, alpha = surface code, per part), one opaque material `Surface` with a Vertex Color node on Base Color.
3. Export with the import-gate settings above. Result: nodes 7 → 1, attributes `POSITION NORMAL TEXCOORD_0 COLOR_0`, material `Surface`, 132 triangles, bounding box unchanged.
4. Gates, in this order: `python3 tools/validation/art_quality.py <glb>`, then a look in the engine with `game/render/lowpoly.material`.

Evidence of why step 2 is not optional: the raw Forma GLB is **rejected** by `art_quality.py` (`ART QUALITY FAIL: ... Missing runtime position, normal or
surface colors`, exit 1); in the engine it renders in one flat colour. The hand-over GLB passes both.

Not part of the hand-over, by the standards above: no collision mesh on decor (road and wall boxes come from track data), no LOD copy (the engine has no mesh
LOD switching), no UV unwrap beyond what Forma writes. Precise meshes, retopology and anything organic stay Blender-only.

Fallback: if `forma` is missing, record `FORMA_UNAVAILABLE` in the task report and model the same part directly in Blender; no step depends on Forma.
Forma is GPL-3.0-or-later. Under GPLv3 section 2, output is covered only if the output itself is a covered work; plain primitives such as boxes and
cylinders are not, and no Forma code is shipped. Keep Forma shapes to generic technical forms and rework them in Blender.

### Export QA of the shipped GLBs (A09)

`./tools/validate` runs `tools/validation/asset_export_qa.py` over every GLB in `assets/processed/` (not `weather/`, which is GPU data). It reads only the
JSON chunk and accessor headers, about 4 s for 1,422 files, and writes `build/evidence/asset-list.csv`: path, sha256, bytes, triangles, vertices, nodes, meshes,
materials, bounding box, provenance (`REGISTRY`, `AMBIGUOUS`, `UNMAPPED`), registry ids, licence, source link.

| Check | Where | Result |
| --- | --- | --- |
| Material `Surface`, opaque, `COLOR_0` codes, textures, skins, clips | `art_quality.py` (existing) | fails the run |
| LOD manifests, master checksums | `art_quality.check_lods` (existing) | fails the run |
| Licence allow-list, licence file, source checksum, unregistered ZIPs | `validate.py` (existing) | fails the run |
| Collider or LOD names (`UCX_`, `UBX_`, `col`, `collision`, `collider`, `hitbox`, `phys`, `LOD0..`) on a node or mesh | `asset_export_qa.py` | fails the run: a collider or LOD copy would render as visible mesh |
| Static mesh node whose world transform is not identity (unapplied scale/rotation/location, mirrored, also through a parent). Allowed: a part without a transform of its own on a moved or turned bone, like the parts of the kart bodies | `asset_export_qa.py` | fails the run |
| Registry entry or licence text naming the Quaternius Asset License (QAL) | `asset_export_qa.py` | fails the run ([asset-rules.md](asset-rules.md) rule 5) |
| Triangle counts above 20,000 outside circuit chunks | `asset_export_qa.py` | note only: low-poly is no quota |
| A GLB that no registry entry names (`UNMAPPED`) | `asset_export_qa.py` | fails the run: add the file to an entry of `assets/licenses/registry.json` ([asset-rules.md](asset-rules.md) rule 4) |

What stays unchecked on purpose: **origin on the floor** (pendulum, hammer, sweeper and hanging props keep their pivot at the joint; 144 prop GLBs start more
than 5 cm off the ground; filter `bbox_min` in the CSV), **mesh colliders** (the engine builds none from a GLB; road and wall boxes come from track data, so a
collider mesh in a GLB is only ever a mistake) and **runtime LOD** (none exists; see "Performance, LOD and collision").

Provenance is matched from the registry text: a path named in `output`/`source`/`master`, a manifest or readme under `assets/processed`, or, for multi-word
props in `assets/processed/metal/`, the module name written anywhere in an entry. `AMBIGUOUS` means several entries share a folder (two track kits that
each list it); both are project originals. `UNMAPPED` was a documentation gap for 58 project-original modules until the entry `metal-modules-unlisted-a09` named them (2026-12-09; it records git history and builders, not an originality audit); since then it fails the run.

## Asset-specific requirements

Drivers must preserve silhouette, body/head proportions, face, hair, clothing,
shoes, accessories, hands, seated posture and kart compatibility. Inspect shoulder,
elbow, wrist, neck, hip, knee and ankle deformation. Prepare expression topology
and controls if expressions are intended.

Karts must preserve total dimensions, wheelbase, track width, wheel size, height,
seat/driver/steering positions, center-of-mass impression, front/side/rear identity
and signature details. Keep useful functional parts separate: body, front-left,
front-right, rear-left and rear-right wheels, steering wheel, driver seat, moving
parts and VFX/gameplay attachment points. Set usable origins/pivots; retain actual
runtime naming and anchors. These conceptual parts are not a new importer schema.
Vehicle skills must not turn arcade karts into realistic cars.

Track/environment scope includes buildings, stands, stages, bridges, tunnels,
rocks/ice, metal/industrial/cathedral structures, signs, barriers, lights,
decoration, boundaries, props, vegetation, jump modules, traps, obstacles, pitlane
assets, landmarks, backgrounds, animated elements and genre/music props.

## Gameplay and later track audits

**GAMEPLAY READABILITY > DECORATIVE DETAIL.** Preserve visible racing lines,
boundaries, pitlane entrances, jumps, fair hazard cues, shortcuts and sightlines.
Spectacle must remain readable at racing speed.

Distinguish **A: visual environment assets** from **B: gameplay-relevant geometry**
before a rework. Roads, racing routes, collision boundaries, pitlanes, shortcuts,
jumps, traps and obstacles affect AI, handling, navigation, pitstops, collision
and balance. Preserve their function in a visual task. Do not move them for aesthetics.
Authorized geometry changes edit track JSON and rebuild full derivatives before
claiming visual/collision consistency; see [architecture](architecture.md).

Do not overhaul existing tracks now. Later audit each track individually with
`KEEP / IMPROVE / REMODEL / REPLACE / ADD / REMOVE / OPTIMIZE`, recording asset,
reference gap, protected gameplay interface, evidence and proposed action.
Priorities: **P0 gameplay problem; P1 major visual problem; P2 important improvement;
P3 polish; P4 optional**. Preserve good existing work.

## Performance, LOD and collision

Plan for **12 drivers + 12 karts** together with track, environment, props,
animation, weather, VFX, UI and gameplay. Classify assets as Hero, Gameplay,
Standard, Background or Distant according to actual importance/screen size.
External polygon tables are not project budgets. Existing art ranges remain
advisory, not acceptance thresholds. Use target hardware, camera distance,
simultaneous instances, animation, material/draw-call cost, memory and actual
CPU/GPU profiling to justify budgets and optimization.

Preserve masters and LOD0. Produce separate requested LODs only when the real
Defold architecture can use them with measurable benefit. No Unity/Unreal LOD
hierarchy is assumed; distance switching is not implemented by installing skills.
Visual and collision meshes may differ. Prefer simpler collision where gameplay
allows it. Use the actual Riff Racers/Bullet resource pipeline; UCX names do not
automatically create Defold collision.

## MCP and engine boundary

Use the existing [Blender MCP](blender-mcp.md), `ahujasid/mcp-for-blender` **2.2.7**,
server `blender`, live native Blender 5.3.0, loopback port 9876. Start with
`get_addon_status → get_scene_info`; inspect actual tool schemas. Map external
`get_viewport_screenshot` examples to **`look`**, object/mesh queries and changes to
**`execute_blender_code`**. No second Blender TCP server/add-on or upstream config
copying. Keep safe mode, telemetry-off and shared `TMPDIR`; use `build/scratch`
for reference images/renders, not Flatpak-private `/tmp`.

No saved bpy scripts or headless modeling/inspection probes. The established
asset rebuild pipeline is the existing headless exception. If MCP is unavailable,
diagnose its existing setup; do not install a competing server or use the external
script-file fallback.

Target is **Defold 1.14.1**, regardless of installed Unity/Unreal/Godot specialists.
Use generic production knowledge, then the project-specific
[Defold export reference](../.claude/skills/riff-racers-3d/references/defold-export.md).
Check GLB/glTF, metres/axes/forward, transforms, meshes, armatures/clips, materials,
textures, normals, hierarchy, pivots, collision and runtime cost. Read actual
model/material/shader/caller contracts and use existing [Defold MCP](defold-mcp.md)
or official Defold documentation for uncertain facts; pass `version: "1.14.1"` (see `docs/defold-mcp.md`)
to versioned tools. Do not guess engine support or change game.project/dependencies
without the existing required owner approval.

## Required QA and delivery

| Gate | Required evidence |
| --- | --- |
| Visual | Reference fidelity, silhouette, proportions, colors, style, identity; gameplay distance, 3/4 and hero views, final multi-angle corrections. |
| Geometry | Topology, unnecessary/hidden geometry, non-manifold regions, duplicate faces, normals and measured mesh complexity. Intentional open foliage/decals need contextual review. |
| Transform | Scale, rotation, location, origins, functional pivots, orientation and preserved footprints/anchors. |
| Materials | Material count, texture dimensions/memory, unnecessary maps, Blender-only shader dependencies and configured export/runtime compatibility. |
| Animation | Rig, normalized weights, joint deformation, clips, driver/kart fit and expressions when applicable. Static assets record this gate as not applicable. |
| Engine | GLB/glTF structure and actual Defold import, materials, animation, readability and scene performance. |

Keep candidates in `build/scratch`, evidence in `build/evidence`, editable masters
in `assets/blender`, approved delivery in `assets/processed`, provenance in
`assets/licenses`. Never overwrite immutable `assets/source`. No implicit roster
rebuild or source-saving validators. Export preparation uses independent copies.

Run `./tools/validate` and `./tools/defold build` after changes, plus
`./tools/defold smoke` for rendering/physics/gameplay and `input-smoke` for input.
Never overlap wrapper and MCP builds. Export success alone is insufficient;
report paths, dimensions, metrics, references/views checked, engine evidence and
remaining limitations. A software smoke pass does not certify hardware FPS.

## Installed collection and maintenance

Installed on 2026-10-17 from
[arjun988/blender-skills](https://github.com/arjun988/blender-skills/tree/8f778d2405a214b508d4c7d80742be8e43acdd52),
revision `8f778d2405a214b508d4c7d80742be8e43acdd52`, pack **1.3.0**:
**94 specialists + 175 reference/template files** under `.claude/skills`
(9 shared references and 166 references within specialist directories).
Keep the whole tree; sibling `../references` and related-skill routing depend on it.
The existing delivery-skill symlink is retained; no second collection is installed.

The current upstream README recommends manual GitHub copying while marketplace
review is pending. QUICKSTART still advertises a plugin path and legacy MCP
setup. This integration uses only the supported manual skills tree, inspected at
the pinned revision; it does not install upstream `.mcp.json`, `.cursor`,
`CLAUDE.md`, plugin configuration or add-ons.

Every external SKILL.md carries a local project-precedence notice. The upstream
`dream-weirdcore-style` related-skill typo `surreal-mood` is corrected to the actual
`dream-surreal-mood`; other upstream skill resources are unchanged. MIT text is retained as
`.claude/skills/BLENDER-SKILLS-LICENSE.txt`. The adjacent
`blender-skills.lock.json` records every source path and upstream/installed SHA-256
plus revision and the local patch. This is tooling provenance, not a new art asset
pack in `assets/licenses/registry.json`.

For updates, inspect current upstream documentation/revision, compare the locked
tree, preserve local skill/configuration, install complete directories and shared
resources, reapply the project notices and refresh hashes. Validate links/routing,
licenses and MCP health before declaring the update done. Do not run upstream
MCP setup, overwrite client settings or install duplicate skill copies globally.

## Deprecated / historical workflow

**Do not use Local 3D Forge or TripoSR for the current Riff Racers asset pipeline
unless the project owner explicitly requests it again.** This also covers
`Tripo SR`, `3D Forge MCP`, automatically generated TripoSR base meshes and
`Reference → TripoSR → Blender Cleanup`.

The pre-install text audit found no occurrences of these old Forge/TripoSR names
in current project instructions, skills or docs. No historical reports were deleted.
The Blender MCP's optional Tripo generator is a different capability; it remains
off and does not become part of this workflow. Any future historic experiment
description must be labeled **Deprecated / Historical Workflow**, not offered as
current production instructions.
