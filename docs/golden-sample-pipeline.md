# Golden Sample source → Defold workflow

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.

The [canonical art direction](art-style.md) owns visual identity;
the [technical 3D asset standard](3d-asset-standard.md) owns geometry, LOD and
export-quality guidance. When separately authorized, this scoped workflow
rebuilds only Mika Blaze, Pulsefire GT-1 and its dedicated shared wheel.
Keep `assets/source` immutable. Other roster assets must remain untouched until
visual approval; never use a full asset rebuild for this operation.

## Mika Golden Sample pipeline (skinned, animated)

Mika is the first driver with a skeleton at runtime. `golden_mika.py` builds her from the `mika_*.py` modules (the same
builder reproduced the pass-2 source exactly, so the lost refinement archive is not needed), authors nine baked clips on
the existing rig and exports a skinned mesh plus one animation file per clip. The earlier in-place refinement and snapshot measurement tools were removed; `review_mika.py` still renders the studio views.

```sh
RIFF_BLENDER=.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh
# Candidate (never touches assets/): .blend plus a mirror of the exports under build/scratch/golden
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 --python tools/blender/golden_mika.py -- \
  --output "$PWD/build/scratch/golden/mika-blaze.blend"
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 --python tools/blender/review_mika.py -- \
  --input "$PWD/build/scratch/golden/mika-blaze.blend" --output "$PWD/build/evidence/mika-golden/review"
# Publish: replaces only Mika's source .blend and exported files
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 --python tools/blender/golden_mika.py -- --publish
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 --python tools/blender/validate_anime_assets.py -- drivers/mika-blaze
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 --python tools/blender/validate_roster_assembly.py
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 --python tools/blender/validate_mika_hair_clearance.py
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 --python tools/blender/validate_mika_clips.py
./tools/assets data && ./tools/validate && ./tools/defold build && ./tools/defold smoke --probe-timeout 540
```

Flatpak Blender cannot see `/tmp` and resolves relative script arguments from its own directory: keep scratch files under
the git-ignored `build/` and pass absolute paths after `--`.

Modules: `mika_head.py` (profile, eyes, brows, lips, ears), `mika_hair.py` (scalp cap, bangs, framing locks, ponytail
clumps), `mika_hands.py` (palm, fingers, thumb, and `HAND_SCALE` shared by mesh, rig joints and weights), `mika_body.py`,
`mika_clothing.py`, `mika_boots.py`, `mika_rig.py` (52 bones, four ponytail stages, two authoring poses),
`mika_weights.py` (position-based skin weights, at most four influences), `mika_clips.py` (the nine clips),
`mika_export.py` (skinned mesh and per-clip GLBs) and `golden_mika.py` (entry point). Resolution settings are named
constants, not quotas: `HEAD_ROWS_COUNT`/`HEAD_COLUMNS`, `EYE_ANGULAR`, `CAP_COLUMNS/ROWS`, `PONY_*`, `LEG_ROWS/COLUMNS`,
`UPPER_ROWS`, `HAND_SCALE`.

### Clips and Defold

`mika_clips.py` solves each frame fully (torso rotations about the bone heads, two-bone IK of both arms to the steering
wheel rim rotated about the wheel axis, legs on the pedals, the ponytail as a four-stage chain with a per-stage time lag)
before writing a single key, with the meshes hidden: an assigned action would overwrite hand-posed bones on every
dependency update. No Blender physics or constraints are used; Defold only receives baked bone transforms. Loops repeat
their first frame at the end. Findings that decide the export format (verified in Defold 1.13.2):

- one animation id per animation file, equal to the file name, so every clip is its own armature-only GLB listed in a
  `.animationset` (`animations { animation: "/path/clip.glb" }`); a GLB with several actions yields one unusable id;
- a clip with one key or zero duration is ignored and the model falls back to its rest pose, so every clip has at least two
  keys and the model sets `default_animation: "drive_idle"`;
- GPU skinning needs a local-space material with a skinned vertex program: `game/render/mika_skinned.vp` is
  `riff_stylized.vp` plus `bone_weights`/`bone_indices`, the `animation_data` uniform and Defold's `skinning.glsl`; the
  fragment program and every constant equal `mika.material`, and the catalog restricts both Mika materials to Mika.

`assets/presentation.json` lists the skeleton, `animation_dir`, clips and default animation; `./tools/assets data` generates
`mika-blaze.model` and `mika-blaze.animationset`. `tools/validation/validate.py` accepts an animation-only GLB (no meshes,
exactly one animation) and keeps the strict mesh contract for every other file. Playback is in
`game/core/racers/driver_motion.lua` (pure state machine, tested by `tests/driver_motion.lua`) driven by
`game/core/racers/view.lua`, the Garage by `game/ui/showcase/garage_kart.lua`.

## Round 2 pair authoring

```sh
RIFF_BLENDER=.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 \
  --python tools/blender/refine_roster.py -- \
  drivers/mika-blaze karts/pulsefire-gt-1 karts/pulsefire-wheel
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 \
  --python tools/blender/validate_anime_assets.py -- \
  drivers/mika-blaze karts/pulsefire-gt-1 karts/pulsefire-wheel
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 \
  --python tools/blender/validate_roster_assembly.py
$RIFF_BLENDER --background --factory-startup --python-exit-code 1 \
  --python tools/blender/validate_anime_assets.py -- drivers/mika-blaze karts/pulsefire-gt-1 karts/pulsefire-wheel
./tools/assets data
./tools/validate
./tools/defold build
./tools/defold smoke
./tools/defold coop-smoke
```

For a native desktop GPU smoke test, use
`RIFF_CAPTURE_GAME_WINDOW=1 RIFF_SMOKE_VSYNC=0 ./tools/defold smoke --display real --probe-timeout 420`.
This captures the owned game window and explicitly disables compositor VSync for
the QA session; fixed gameplay steps are unchanged. Xvfb uses its isolated root. Run virtual
gamepad QA separately from other engine sessions, because Linux gamepad events
are global across X displays.

`build_mika_hero.py` and `build_pulsefire_hero.py` are scoped convenience entry
points. `refine_roster.py` requires explicit arguments; empty selection fails.
The generator saves normal editable .blend scenes before exporting. Mika retains
an armature, named weighted mesh parts and her authoring poses. `posed_meshes.py`
evaluates temporary copies in `Drive_Seated` and restores the original action; the
static assembly validators still use it. Every other driver and the karts export
one joined, baked static node/mesh with one opaque `Surface` material, no skin,
textures or animation, and game-object lean, wheel spin and steering remain their
animation system. Mika alone exports a skinned mesh and per-clip animation files
(see above).

`hero_forms.py` provides C1 interpolated profiles, resampled curved tubes and
applied bevels. Their settings are specific to this sample; legacy roster helpers
are preserved. Mika's head uses 65 rows × 96 columns; refined major hair clumps use
44–48 path stations × 16–20 sides. Pulsefire shells use 40–76 longitudinal stations and
14 samples per rounded corner; tires use 72 circumferential segments. Five-segment
bevels give hardware corners readable curvature. These are authoring settings,
not triangle quotas or a reason to regenerate other assets.

`COLOR_0` RGB stores palette/gradient; opaque alpha stores response: 0 emissive,
.25 hair, .5 metal, .625 skin, .75 satin/repaintable body, 1 matte. The shared
`hero.material` selects softer volume lighting and neutralized skin-light tint in
the existing shader; other actors keep their original material variant. Garage
repaint changes only the kart's .75 surfaces. Collision remains independent.

`racers.json` selects the first driver/kart and dedicated wheel factory.
`definitions.lua` resolves `riff_runner` to `pulsefire_gt_1`; profile/co-op migration
preserves unlocks, equipment and progression. The existing audio profile is retained.
`./tools/assets data` generates catalog Lua, model/GO/factory resources and race
collections from this content; it does not regenerate Blender geometry.

Actual Garage close-ups are reproducible after building:

```sh
xvfb-run -a -s '-screen 0 1920x1080x24' \
  python3 tools/validation/golden_sample_shots.py /path/to/dmengine
./tools/defold garage-shots --sizes 1280x720 --cases fresh,mid,input
```

For a normal eight-racer screenshot after countdown, use
`tools/render_audit/capture.py --config racing.smoke=0 --config racing.menu_probe=1 --race-clock 10 --views grid,racing`
under Xvfb with the built engine. The HUD-clock threshold avoids capturing a
software-rendered countdown frame based solely on wall-clock delay.

The development-only `racing.golden_review` camera (see above) freezes the Garage review camera and hides its GUI. Ordinary Garage camera and UI are unchanged.
Xvfb captures validate appearance/behavior; software frame rates are not GPU
performance evidence. The native `tools/render_audit/benchmark.py` checks actual
resolution and GPU device logs before accepting a performance result. See the
[Round 2 report](golden-sample-round-2.md) for exact measurements and evidence.
