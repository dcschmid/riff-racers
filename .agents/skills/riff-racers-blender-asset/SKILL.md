---
name: riff-racers-blender-asset
description: Technical delivery helper for the riff-racers-3d coordinator, with established Riff Racers Blender templates, provenance, collision and GLB export guidance for Defold 1.14.1.
---

# Riff Racers Blender Asset Creator

For Blender asset work, first load
[riff-racers-3d](../../../.claude/skills/riff-racers-3d/SKILL.md) via the repository
path `.claude/skills/riff-racers-3d/SKILL.md`. This legacy entry point remains a
subordinate technical delivery helper. The binding production workflow is
`docs/3d-asset-pipeline.md`; external specialists are selected by Blender Director.
Supplied reference artwork guides direct live Blender MCP modeling and repeated
comparison, not a generated base mesh or automatic asset-pack substitution.

The goal is not merely to produce a model. The goal is to deliver a **game-ready, stylistically coherent, legally traceable, performance-conscious GLB asset** that fits the existing Defold project.


## Blender installation used by this project

The primary Linux setup may use Blender from Flathub (`org.blender.Blender`).

Before invoking Blender from a shell, read:
`references/blender-flatpak.md`

Prefer the bundled launcher:

```bash
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh --version
```

It detects a native Blender executable first and falls back to the Flatpak installation. Set `RIFF_BLENDER_MODE=flatpak` to force Flatpak.

**State on this machine (2026-11-11):** Blender is a native build, there is no Flatpak, and **Blender 5.3.0 is the only installed version** (launchers `blender` and `blender-5.3`; 5.2.x removed at the owner's request). `./tools/assets build` fails on 5.3 until the owner approves the pipeline patch FR-7 (`docs/engineering/blender-5.3/patches/`), because the 5.3 glTF importer creates an Attribute node instead of a Color Attribute node. Facts, exporter-option changes and the measured equivalence between 5.2.x and 5.3: `.claude/skills/riff-racers-3d/references/blender-versions-and-compression.md`. The MCP setup is `docs/blender-mcp.md`.

Do not rewrite the asset pipeline to depend on host-installed Blender Python packages. The scripts in this skill are deliberately self-contained and use `bpy`.


## Mandatory operating rules

1. Inspect the repository and existing art/asset conventions before creating anything.
2. Model directly from supplied references. Adapt approved CC0 assets only when the task calls for adaptation; do not substitute them for a specified design.
3. Never edit files in `assets/source/`.
4. Preserve masters in `assets/blender/`. Build candidates under `build/scratch`;
   publish to master/runtime paths only for an explicitly requested replacement.
5. Never introduce an asset whose license is unknown or incompatible.
6. Avoid real band logos, product logos, trademarks, and recognizable commercial game IP.
7. Follow the Premium Stylized Low-Poly Anime Racing visual language in `docs/art-style.md`.
   Low-poly is a deliberate style, not aggressive polygon reduction. Use enough
   geometry for silhouette, anime faces, round wheels and deformation. Soft ranges
   never reject assets; report metrics and optimize after visual review.
8. Use the existing MCP for Blender exclusively (server `blender`, read `docs/blender-mcp.md` first). If unavailable, diagnose that setup; no competing MCP or saved-script/headless modeling fallback. Keep the `.blend` scene understandable to a human.
9. Prefer a small number of reusable materials.
10. Geometry should communicate shape; do not hide weak forms behind complex materials.
11. Keep collision geometry simpler than visual geometry.
12. Validate before export and validate again after export.
13. Do not declare success merely because Blender exported a file. Confirm dimensions, orientation, transforms, materials, naming, and final GLB presence.
14. If a Blender operation is uncertain, test it on a duplicate or temporary scene first.
15. Do not overwrite an existing approved asset unless the task explicitly requests replacement.

## Workflow

### 1. Read project context

Before editing, inspect:
- `docs/art-style.md`
- `docs/asset-rules.md`
- the requested world's documentation (Iron Chorus only for an Iron Chorus task)
- existing processed assets near the requested asset category
- existing naming conventions and material palette

Read relevant supporting references for the requested category:
- `references/art-direction.md`
- `references/defold-glb-rules.md`
- `references/track-modules.md`
- `references/kart-rules.md`
- `references/validation-checklist.md`

### 2. Define the asset brief

State briefly:
- asset purpose
- world/genre
- approximate gameplay dimensions
- visual silhouette
- material palette
- expected collision approach
- whether the asset is static, animated, or interactive
- source provenance if adapting an external asset

Do not spend a long response on planning. Move into implementation.

### 3. Build or adapt in Blender

Use Blender 5.1+ compatible operations.

For new models:
- establish scale first
- block out the silhouette
- confirm the asset reads from gameplay camera distance
- refine only geometry that will remain visible in-game
- use bevels selectively for readable highlights
- avoid decorative micro-geometry

For adapted CC0 assets:
- import into a working `.blend`
- keep the source untouched
- normalize scale/orientation
- remove irrelevant parts
- optimize only after silhouette, proportions, style, deformation, materials and
  in-game appearance pass review; use separate LOD copies for reductions
- preserve authored master materials; prepare compatible export copies and explicitly integrate any new runtime bindings
- make the result visually belong to Riff Racers rather than looking like an untouched asset-pack object

### 4. Scene hygiene

Before export:
- apply export transforms on independent copies
- place origin according to the asset type
- exclude hidden duplicates and helpers from export copies; retain source contents
- use clear object names
- avoid Blender-only procedural setups that do not survive GLB unless baked or converted
- keep material slots intentional
- ensure normals are sane
- remove accidental non-manifold geometry when relevant
- keep collision objects separately named if used

### 5. Validate visually

Use live Blender MCP for validation views (`look` with `angles` gives an auto-framed multi-view sheet; `wireframe`/`xray` shading shows topology):
- front
- side
- rear when relevant
- 3/4 perspective
- gameplay-distance view if useful

Review gameplay readability and hero/garage presentation; both are quality requirements.

### 6. Export

Export to GLB using the project conventions.

Candidate destination: `build/scratch/<task>/<asset-name>.glb`.
For an explicitly requested delivery/replacement, publish approved runtime output
to `assets/processed/<world-or-category>/<asset-name>.glb`.

Keep candidate masters in `build/scratch`; approved editable masters live under
`assets/blender/<world-or-category>/<asset-name>.blend`.

### 7. Validate exported result

After export, verify:
- GLB exists
- scale is plausible
- orientation is correct
- material count is expected
- no accidental source-path dependency remains
- animation is included only when intended
- exported asset can be referenced by the game
- no duplicate/unwanted objects were exported

Use host-side validators for GLBs and live MCP for Blender scene queries. Existing
standalone bpy scripts remain historical helpers; only the established asset
rebuild pipeline has a headless exception.

### 8. Record provenance

If any external asset was used, update the project's asset registry, normally:
`assets/licenses/ASSETS.md`

Record:
- asset name
- creator/source
- source URL
- license
- modifications made

Do not claim a license you have not verified.

## Asset categories

### Props
Examples: speaker towers, amplifiers, trusses, barriers, equipment cases, pipes, fans, stage lights.

Priorities:
1. silhouette
2. modular reuse
3. cohesive materials
4. measured scene performance and appropriate LODs

### Track modules
Track pieces must obey the geometry and snapping conventions in `references/track-modules.md`.

The road surface and collision alignment are more important than decoration.

### Karts
Follow `references/kart-rules.md`.

Do not build realistic cars. Preserve compact exaggerated arcade proportions and clear wheel/body separation.

### Landmarks
Landmarks may use more geometry than ordinary props, with readable silhouettes and measured scene performance.

Examples for Iron Chorus:
- Wall of Sound
- Furnace
- Main Stage
- Solo Bridge
- Final Riff gate

## Blender MCP behavior

The one Blender surface is MCP for Blender (`ahujasid/mcp-for-blender`, pinned 2.2.7; MCP server `blender`; add-on on `localhost:9876` in the
native Blender 5.3.0). Setup, safe mode and traps: `docs/blender-mcp.md`. When the server is available:
- start with `get_addon_status`, then `get_scene_info`; inspect the current scene before modifying it
- query objects, dimensions, bounding boxes, transforms, triangle counts, materials and collections with small `execute_blender_code` calls
- build and fix through `execute_blender_code`: deliberate bpy operations in the live session, not hundreds of fragile UI-like actions, and never
  as script files in the repository, in `/tmp` or through headless `--python` probes (the asset rebuild pipeline is the only headless run)
- check the result with `look` (multi-angle, camera, wireframe, rendered) and with measurements, not by eye alone
- save the `.blend` after meaningful milestones
- do not execute unrelated shell/network operations through Blender and do not access sensitive files outside the project
- `search_assets`, `import_asset` and `generate_3d` are listed but stay unused unless the owner asks for an external asset; such an asset is
  registered with license and source checksum like any other third-party asset (rule 5). Leave the add-on's library/generator toggles off.

`execute_blender_code` runs LLM-generated Python in the live Blender. Treat this as trusted-code execution. The client configs set
`BLENDER_MCP_SAFE_MODE=1`, which rejects `os`/`sys`/`subprocess`, `open`/`eval`/`exec`, handlers/timers and `wm.append`/`wm.link` while still
allowing bpy/bmesh/mathutils, rendering, saving and glTF export; rewrite a rejected script with bpy/bmesh instead of switching safe mode off.
Telemetry is off (`DISABLE_TELEMETRY=true`) and the add-on's telemetry consent stays off. Flatpak Blender cannot see `/tmp`: put renders and
reference images under `build/scratch/`.

## AI handoff rules

The skill must work with Codex, Claude Code, and a future YOLO-auto/Qwen worker.

Therefore:
- use explicit file paths
- keep scripts understandable
- avoid hidden state
- avoid magic naming
- document unusual choices
- prefer configuration over hard-coded per-world behavior
- leave the project in a state where another agent can continue without reverse engineering

## Completion report

At the end of an asset task report only the useful facts:
- asset created/adapted
- source/provenance
- `.blend` path
- `.glb` path
- dimensions
- triangle count if available
- material count
- collision approach
- validation performed
- remaining limitations

Do not claim completion if the GLB has not been generated or verified.

## Protected pipeline

Use `tools/blender/anime_polish.py` for approved-source export and
`tools/blender/validate_anime_assets.py` for read-only review. The generic export
helper writes candidates and refuses unconfigured material/texture conversions.
Do not save sources from validators or strip UVs/materials from masters.
`tools/blender/lods.py` creates separate requested variants; reduction is opt-in
and forbidden on LOD0. See `docs/3d-asset-standard.md` for rig, clip and material
bindings. Mika Blaze, Riff Runner and Metal environment samples are the new
benchmarks; legacy recipes are reconstruction history, not an artistic standard.
