---
name: riff-racers-3d
description: Coordinate reference-based Riff Racers 3D production for drivers, karts, track assets, props, buildings, vegetation and animated environments, using installed Blender specialists and the existing Blender MCP with Defold 1.14.1 delivery.
---

# Riff Racers 3D production

Use this project coordinator before `blender-director` or any external Blender
specialist. Read [the production pipeline](../../../docs/3d-asset-pipeline.md).
Read `AGENTS.md`, `docs/qwen-rules.md`, relevant `docs/architecture.md` sections,
`docs/art-style.md` and `docs/blender-mcp.md` before production.

## Authority and scope

```
Riff Racers Project Rules
  > Riff Racers 3D Pipeline
  > concrete Reference Art
  > project-specific technical requirements
  > external Blender Skills
  > general Blender conventions
```

Project art direction is Premium Stylized Low-Poly Anime Racing: stylized,
music-driven, energetic arcade racing, strong silhouettes and high readability.
Low-poly is a visual style, never a polygon quota. Metal is one world; Rock,
Punk, Country, Pop, Electronic, Hip-Hop, Funk, Soul and future genres retain
distinct identities within that shared DNA.

Claude models directly in the live Blender session through the existing
`blender` MCP using the owner's supplied reference artwork. No generated 3D base
mesh is required. Do not use Local 3D Forge or TripoSR (Tripo SR / 3D Forge MCP)
unless the project owner explicitly requests them again. Do not call generators
or asset libraries merely because an external skill suggests them.

Preserve existing assets and gameplay unless the task explicitly changes them.
Installing skills or documenting this pipeline never authorizes driver, kart,
track or roster rebuilding. Never modify `assets/source`. Preserve provenance,
licenses and source checksums. Keep existing MCP/client settings; no competing
Blender server, replacement add-on, automatic setup or global skill installation.

## Reference-led execution

1. Inspect the actual scene, files and references. Write Reference Analysis using
   [the shared template](../references/reference-analysis-template.md): dimensions,
   ratios, silhouette, landmarks, identity, colors, views and unresolved evidence.
   Missing images/dimensions are unknowns, not permission to invent a new design.
2. FRONT / SIDE / BACK are primarily **geometry and proportion truth**. Align
   orthographic reference images/image planes to shared scale, ground and axes
   when useful. Measure height/width/depth, body/head/limb ratios or wheelbase,
   track width, wheel size, seat and relative landmark positions.
3. 3/4 and HERO are primarily **visual and style truth**: verify volumes, form
   transitions, face/character/kart identity, materials, colors and overall effect.
   Preserve the actual design; do not exaggerate it again under a style skill.
4. Follow: scale → proportions → silhouette → primary forms → secondary forms →
   functional parts → characteristic details → materials → rigging/animation →
   optimization → QA → export. UV/retopology work belongs where the task needs it.
5. At blockout, silhouette, primary forms, secondary forms, details and materials:
   **screenshot/render → compare to reference → explicit gap list → fix → repeat**.
   Use matched views and gameplay distance. Repeat until relevant gaps are resolved;
   the external three-pass cap and 8/10 scoring do not establish completion here.
   End with front/side/back, 3/4/hero and gameplay validation, then final corrections.

## Select specialists

Pass the brief, references, protected interfaces and Defold target to
[blender-director](../blender-director/SKILL.md). It chooses only useful technical
specialists; activating skills does not require spawning agents. Default style
support is [lowpoly-style](../lowpoly-style/SKILL.md) plus
[stylized-style](../stylized-style/SKILL.md), subject to the project overrides below.

Use [the actual category routes](../../../docs/3d-asset-pipeline.md#skill-routing)
for character, kart, track prop, environment, building, vegetation and animated
environment tasks. Reference matching is
[a shared workflow](../references/reference-image-match.md), **not an installed
standalone `reference-image-match` skill**. The existing
`riff-racers-blender-asset` skill remains a subordinate delivery helper with
templates and established tooling; it is not a competing coordinator.

## External rules that do not apply

- No automatic realistic vehicle proportions, chibi anatomy, PSX aesthetic,
  flat-only shading, blanket subdivision/bevel ban or reinterpretation of references.
  Other style skills require a concrete asset/world reason.
- External polygon/texture tables, 512px defaults, decimation ratios, LOD counts,
  Unity/Unreal/Godot exports and UCX naming are examples, never project standards.
  Preserve masters and LOD0; create separate LODs only for a requested, useful
  runtime integration. Measure a representative 12-driver + 12-kart scene.
- Upstream `get_viewport_screenshot` means **`look`** here. Object queries,
  modeling, reference planes, UVs, materials, rigs and export use
  **`execute_blender_code`**, after `get_addon_status` and `get_scene_info`.
  Read live tool schemas. Do not install upstream MCP configs or fall back to
  saved bpy scripts/headless modeling. Keep safe mode and telemetry settings.
- Do not apply transforms destructively to masters or replace authored materials
  with a palette to satisfy an exporter. Prepare independent export copies.
  Confirm delivery against [Defold export](references/defold-export.md). Blender builds, exporter options and the Draco/KTX2/Meshopt evidence are in
  [blender-versions-and-compression.md](references/blender-versions-and-compression.md); review cameras are recorded per
  [CAMERA_CAPTURE](../../../.agents/skills/riff-racers-reference-to-3d/references/CAMERA_CAPTURE.md).

## Game-ready gate

Gameplay readability outranks decorative detail. Distinguish visual environment
work from road, route, collision, pitlane, shortcuts, jumps, traps and obstacles;
preserve AI/navigation/physics/checkpoints/balance during a visual rework.

QA must cover reference fidelity, silhouette/proportions/colors/style at gameplay
and hero distance; topology, duplicate/hidden/non-manifold geometry and normals;
scale/rotation/location/origin/pivots; materials/textures/export bindings;
rig/weights/deformation/clips/expressions and driver-seat-wheel compatibility;
GLB structure, Defold appearance/animation and measured scene performance.
Intentional open foliage/decals are reviewed, not blindly repaired.

Keep candidates in `build/scratch`, evidence in `build/evidence`, masters in
`assets/blender` and approved runtime outputs in `assets/processed`. Use the
existing validation/build pipeline; never validate by saving or reducing masters.
Run `./tools/validate` and `./tools/defold build` after changes; add smoke for
rendering/physics/gameplay and input-smoke for input/controller changes. Do not
overlap wrapper and MCP builds. Report evidence, remaining reference gaps and
unverified engine/hardware claims honestly; an exported file alone is not done.
