# Iron Chorus — Wall of Sound

Original project-authored CC0 landmark, created through the running Blender MCP
add-on. No external geometry, textures, branding or source assets were used.

The editable scene contains `VIS_wall-of-sound` (named cabinets, faceted drivers,
truss chords/braces, flight cases and orange strips) and `COL_wall-of-sound`.
The delivered GLB joins only visuals into one `Surface` mesh/material. It uses the
existing `Color` → `COLOR_0` contract; orange vertices use the existing Defold
concert shader's emissive classification rather than extra lights or materials.

- Dimensions: width 18 m, height 7.9879 m, depth 3 m.
- Visual triangles: 11,444 (11,468 including the two collision boxes). Source
  solids have no non-manifold edges.
- Pivot: ground centre `(0, 0, 0)`; all source mesh object transforms are identity.
- Blender: Z-up, front toward -Y. GLB: Y-up, front toward +Z, metres.
- Central opening: nominal 8 m wide, minimum hanging-array clearance 6.14 m.
- Collision: two separate simple box references, 24 triangles total, covering the
  reachable bases/stacks/supports. These are excluded from the visual GLB. Author
  their placement through the existing track JSON/Bullet pipeline; the current
  Wall of Sound landmark entry includes both boxes. The `.blend` collision meshes
  themselves do not automatically create physics.
- GLB: `assets/processed/metal/wall-of-sound.glb`.

The source asset remains independently editable. The full circuit build imports
its GLB at the node-8 outside sweep placement in `track.json`, facing the road,
and joins the visuals into the existing static environment. The 13 m road remains
clear; this landmark's 8 m opening is kept trackside. Run the full assets build
after changing the source GLB; its checksum is tracked in the circuit manifest.
Front, side, rear, three-quarter and gameplay-distance views and export/round-trip
measurements are regenerated under `build/evidence/art-quality/metal/wall-of-sound/`.
The old generated source-directory review has been removed.
GLB import splits vertices at faceted normals/color seams; this is expected and
does not imply holes in the original closed solids.

The restrained production polish preserves the original dimensions/opening. The
right middle stack shifts 0.12 m, and its top cabinet shifts 0.18 m with a 3-degree
cant. Thicker existing feet, four large gussets and four header knees reinforce
weight/support. Three rising orange strikes repeat on each portal light and base.
This adds 232 visual triangles and no materials. The edit is recorded separately
in `tools/blender/polish_wall_of_sound.py`; it does not reconstruct the landmark.

The final gameplay-readability pass is color-only: charcoal shells and dark cones
remain unchanged, while cabinet borders/baffles, front-facing steel and existing
base fascias/gussets gain modest separation. Three existing upper diagonals carry
restrained amber strikes through the same concert emissive shader. No vertices,
faces, transforms, objects, materials or collision references change. The guarded
edit in `tools/blender/readability_wall_of_sound.py` records and checks a geometry
fingerprint before saving. Existing weighted feet and braces connect the structure
to the industrial track without more decoration.

## Rebuild and review

From the project root, run these through the bundled launcher:

```sh
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh --background --python tools/blender/wall_of_sound.py
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh assets/blender/metal/wall-of-sound.blend --background --python tools/blender/polish_wall_of_sound.py
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh assets/blender/metal/wall-of-sound.blend --background --python tools/blender/readability_wall_of_sound.py
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh assets/blender/metal/wall-of-sound.blend --background --python tools/blender/review_wall_of_sound.py
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh assets/blender/metal/wall-of-sound.blend --background --python .agents/skills/riff-racers-blender-asset/scripts/validate_scene.py
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh assets/blender/metal/wall-of-sound.blend --background --python .agents/skills/riff-racers-blender-asset/scripts/quick_asset_report.py
```

The construction and polish recipes write candidates under `build/scratch/art-candidates`
by default; publishing an approved replacement requires an explicit `--publish`.
The review script runs in a
separate background process, exports only visual copies, reimports the actual GLB,
checks dimensions/counts/colors and renders inspection views into `build/evidence`
without saving the working `.blend` or replacing its runtime export. Run it in an
isolated background process because its temporary review scenes replace the process's
scene state.

For the documented rebuild sequence, the polish script also accepts a background
scene without the original interactive `Scene`; its geometry edits are identical.

Scene validation warns about the two collision boxes being hidden from render;
this is intentional. They remain visible as wireframe placement references.
