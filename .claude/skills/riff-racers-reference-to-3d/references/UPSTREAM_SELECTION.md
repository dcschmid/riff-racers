# Selective upstream reuse / integration policy (researched 2026-10-28)

Do NOT install the entire ecosystems globally just because this skill mentions them. Use the named specialist skills **if they are already installed**. Otherwise our written workflow is self-contained.

## 1 — RobLe3/cc-blender-skill (MIT)

https://github.com/RobLe3/cc-blender-skill

Select: `reference-to-3d`, `reference-analysis-validator`, `orthographic-registration`, `contour-to-mesh`, `multiview-fit-loop`, `fit-repair-optimizer`, `reference-look-calibration`.

What we adopt as independent **ideas**: reference manifest, verified view orientation, registered orthographic cameras, silhouette-first correction, reference-to-render repair list, look calibration **after** geometry. Do not rely on image similarity alone; wrong face with a matching silhouette still fails. Name availability may vary by upstream version.

## 2 — EL4CTEO/blender-skills (MIT)

https://github.com/EL4CTEO/blender-skills

Select: `blender-core`, `blender-scene-setup`, `blender-hardsurface-modeling` (kart), `blender-sculpting` (head), `blender-retopology-uv`, `blender-pbr-materials`, `blender-texture-baking`, `blender-geometry-nodes` (repeated world assets), `blender-character-rigging`, `blender-game-optimization`, `blender-asset-qa`.

Conditional only: `blender-facial-shapekeys` **after correct neutral face**; `blender-weather-fx` for scene/world tests. Avoid the generic all-engine `blender-export-pipelines` instructions overriding Defold-specific constraints.

## 3 — majidmanzarpour/blender-game-skills (MIT)

https://github.com/majidmanzarpour/blender-game-skills

Select **methodology**: evidence-gated stages, registered views, silhouette IoU **with documented masks**, ten-band width profiles, staged review folders, clean-scene GLB reimport. This repo provides independent bpy build scripts: these are NOT the default Riff Racers execution path because our established workflow models **directly through the configured Blender MCP**. Optional diagnostic image utilities from this package are not imported; we wrote our own.

## Integration boundary

- No upstream code vendored. Our helper scripts are independently authored; the source projects are credited for workflow ideas.
- Do not install upstream MCP servers, mix Blender MCP backends or change Working profile.
- Explicit masks or landmarks are needed for measurements. Do not threshold a visually complex scene and claim facial identity accuracy.
- No upstream QA script replaces a neutral face close-up comparison and human visual assessment.
