---
name: riff-racers-reference-to-3d
description: Rebuild approved Riff Racers reference art as high-fidelity premium stylized low-poly Blender assets (especially recognizable driver faces, hair, helmets, karts and track landmarks). Use for concept-image-to-3D, fixing inaccurate character likeness, multi-view Blender QA, LODs, rigging and Defold 1.14.1 handoff. Not for unrelated 3D projects.
---

# Riff Racers Reference-to-3D — v2.0.0

**Mission:** Make the actual asset look like its *approved* design, then make it run well. The reference is NOT inspiration to redesign. This is an orchestration skill; it supplies a tested QA toolbox but does not itself model, render, or connect to Blender.

## Mandatory environment contract

- Work **directly through the configured Blender MCP** with Blender **5.3.0** (the only installed build, qualified in `docs/engineering/blender-5.3/`); inspect the connected tools and the real `.blend` state before changing anything. No extra MCP server, TripoSR, Local 3D Forge or standalone procedural *model-generation* pipeline. Auxiliary scripts here only process reference images, comparison masks, landmark data and QA reports — they do not drive `bpy`.
- Keep Blender MCP **only in the user's Private profile**, never leak or register it in Working. Run Defold actions only through the existing project workflow (Defold **1.14.1**).
- Inspect project docs/code/scale before making geometry, never destructively replace current working models or track files. Create stage/backup or feature branch. Source hierarchy: approved Hero Art = **visual identity**; verified orthographic blueprint = **geometric evidence**; existing proven track topology = **gameplay truth**.
- Inspect image at useful resolution. If a composite sheet is supplied, crop *every view separately*, record crop provenance and **audit orientation**. A sheet's printed "PASS" refers only to source sheets, not the resulting 3D model.

## Follow this sequence, do not skip gates

1. **Intake:** Identify `driver`/`kart`/`track`/`major_environment`/`minor_environment`, source images, intended camera distance, target platform and required poses. Create `asset-brief.md`, unique design traits, uncertainty register and `ref/` copies. For composite references see `references/REFERENCE_CAPTURE.md` and `scripts/crop_blueprints.py`.
2. **Setup:** Use real MCP to create `REF_LOCKED`, `HIGH`, `GAME_LOD0`, `LOD1`, `LOD2`, `RIG`, `COLLISION`, `SOCKETS`, `CAMERAS`, `LIGHTS` as relevant. Lock/exclude reference planes from export; calibrate units, axes, cameras, ortho scale and neutral lighting. Never hide shape mismatch by changing only camera/crop/pose.
3. **Silhouette blockout:** Match proportions and profile first, including geometry thickness and hidden-view consistency. For **drivers read `references/FACES.md` first** and stop at face/head until the neutral face is convincing. For karts read `references/KARTS.md`; tracks/world assets read `references/WORLDS.md`.
4. **Geometry detail:** Correct major landmarks and unique identity features. Use real face topology (eyelids, orbit, nose, lips, jaw), individually constructed hair volume, correct helmet overlap and accessory landmarks. Do not use generic default heads, floating sphere eyes or merely different-colored clones. Read `references/FACE_FAILURE_RESCUE.md` when the face is wrong after an iteration.
5. **Reference loop:** Render **actual Blender output** from registered front/side/back/three-quarter (kart also top; track top/gameplay) and face-closeup cameras with a neutral light rig; compare reference/render/overlay and gameplay-size crops via `scripts/compose_review.py`. Optionally analyze *explicit masks* with `scripts/measure_masks.py` and *manually annotated points* with `scripts/compare_landmarks.py`. Write the top 3 measurable discrepancies. Fix geometry and repeat. Never invent score or pass because a script completed.
6. **Style:** Reproduce shape, material palette, readable facets, purposeful bevels, hand-crafted face curvature, baked detail and restrained highlights. Premium **stylized low-poly** ≠ flat primitives or untextured blockout. Read `references/PREMIUM_LOWPOLY.md`.
7. **Acceptance:** Record the actual render camera of every review view ([CAMERA_CAPTURE.md](references/CAMERA_CAPTURE.md)) and run `scripts/validate_review.py --require-camera-data`; a view direction is a recorded fact, not a checkbox. Score every required view. Drivers and karts require overall **≥90/100**, every view **≥80**, and driver neutral face **≥90** independently. Important tracks/landmarks aim ≥90 subject to real connectivity/collision correctness; minor props ≥80. Human review for **final** visual acceptance. An AI can create preliminary scores and continue iteration, but must not label them human-approved. See `references/REVIEW.md`, schema-v2 manifest and `scripts/validate_review.py`.
8. **Game-readiness:** After facial likeness: game rig, seated steering pose, deformation, expressions *if necessary*, mesh/texture LODs, simplified colliders, batching and atlas strategy; optimize measured game pixel impact and 12-driver + weather load, not arbitrary triangle numbers. Read `references/OPTIMIZATION.md`.
9. **Defold staged handoff:** After visual acceptance, export `.glb` + editable `.blend` + manifest and QA evidence; clean-scene GLB reimport and check animations, material bindings, transforms and names. Then integrate **on a separate staging path**, run Defold build and playtests (all 12 drivers, camera, wheels, collision, FPS/frame-time). Read `references/DEFOLD.md`. No claims of tested runtime until actually tested.

## Source skill routing (optional, no hidden dependency)

If installed, **read and reuse** matching external skills: `reference-to-3d`, `reference-analysis-validator`, `orthographic-registration`, `multiview-fit-loop`, `fit-repair-optimizer` from *cc-blender-skill*; `blender-core`, `blender-sculpting`, `blender-retopology-uv`, `blender-geometry-nodes`, `blender-character-rigging`, `blender-game-optimization`, `blender-asset-qa` from *Blender Agent Skills*. The *Blender Game Skills* evidence/round-trip method is guidance, **not authorization to use their separate model-building scripts**. This skill works when none is installed. Details, upstream URLs and licenses: `references/UPSTREAM_SELECTION.md`.

## Required evidence / stop rules

Deliver an editable `.blend`, asset brief, locked reference crops/provenance, aligned view renders and comparison sheets, face landmark/mask reports where used, iteration log, honest QA manifest/report, GLB/LODs/collision on approval and Defold validation log only when tested. If no Blender MCP access, no photos or no proof, report precisely what remains unverified; do **not** announce asset completion. Any obviously wrong face, missing signature features, mislabeled back/side reference, broken kart fit, physically impossible shortcut, or lost detail after LOD → gate FAIL and return to repair.
