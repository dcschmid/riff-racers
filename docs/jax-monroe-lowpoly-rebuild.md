# Jax Monroe + Punk Rock Kart: true low-poly integration (2026-11-09)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Seventh driver after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)), Tex Rivers
([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)), Rhythm Kaur ([rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)), Zoe Volt ([zoe-volt-lowpoly-rebuild.md](zoe-volt-lowpoly-rebuild.md))
and Luca Moretti ([luca-moretti-lowpoly-build.md](luca-moretti-lowpoly-build.md)). Unlike those six, Jax had **no registered model before**: the first Jax (dense, 31.6k triangles, [jax-monroe-production.md](jax-monroe-production.md)) was kept in the repository as unregistered work in
progress (its quality gate failed) and `jax_monroe` ran on a placeholder figure. The ids (`jax_monroe`, `punk_rock_kart`) and the file names `jax-monroe*.glb` / `punk-rock-kart*.glb` are unchanged, so the
new files replaced the old ones in place. **Nothing here is an approval of the model.** The Blender phase ended on 2026-11-05 with the owner's step-by-step answers (hero, view set, seven polish rounds)
but without a formal reference sign-off; the modeller's own estimate is about 71/100 for the driver (band 67-74) and about 73/100 for the kart (band 69-76); the target of 90 was not reached. The owner's
hand-over text was the request to integrate (2026-11-09).

## Source

* Blender work file `~/Downloads/Drivers/jax-monroe/blender/jax-monroe-polish-v7.blend` (live MCP session, safe mode, nothing saved as scripts), copied unchanged as the editable masters
  `assets/blender/drivers/jax-monroe.blend` and `assets/blender/karts/punk-rock-kart.blend` (full snapshots of the one work file, 29 clip actions on a fake user).
* References (MOSS concept art, hero seeds 7001 driver "Peak-Jet" / 7102 kart "Bolted-Wedge", chosen by the owner on 2026-11-05): `assets/blender/references/jax-monroe-lowpoly/`, registered as
  `jax-monroe-lowpoly-*` in `golden-sample.json`. They are AI concepts, not blueprints: the driver back view is a crop of a two-figure sheet, the kart front and top views are mirrored perspective views.
  The hero is the design authority. The earlier reference set `assets/blender/references/jax-monroe/` belongs to the superseded first pass. Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/jax-monroe/HANDOVER-game-integration.md` and `reports/` next to it (`polish-report`, `rig-und-clips-details`).

## Driver

* Mesh: one skinned mesh (`JAX_skin`), **5,988 triangles**, 11,278 vertices, material `Surface`, vertex colour `Color` (alpha = surface code), at most 2 influences per vertex. Standing height **1.774 m** (the
  hand-over says 1.78); seated, the helmet top is 1.524 m above the ground. The **seated pose is the bind pose** (Defold shows the bind pose after a once clip); the standing figure is not exported, standing
  clips pose the same rig. The mesh GLB is the hand-over's `jax-monroe-rigtest.glb` byte for byte (the file name there says "rigtest", the content is the final export).
* Rig: **50 joints** (`root, spine, chest, clavicle/upper_arm/forearm/hand .L/.R`, two bones per finger `index1/2, middle1/2, ring1/2, pinky1/2, thumb1/2`, `neck, head, brow.L/R, eye.L/R, jaw, lid.L/R,
  mouth.L/R, thigh/shin/foot/toe .L/.R`). The names differ from the Tex rig (`pelvis`, `calf`, `fingers`), as they do for Mika, Rhythm and Zoe; no game code reads the names. Defold builds and skins the
  50-joint skeleton (build and engine captures).
* Surface codes of the mesh (corners): 0.25 hair 456, 0.5 metal 880, 0.625 skin 1,794, 0.75 satin 6,728, 1.0 matt 1,420. The garage paint constant of the shader replaces code 0.75 only when a script writes it
  (no script under `game/` does, see [rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)), so the satin suit is shown as modelled.
* Expressions are face-bone tracks inside the clips (blink, brows, mouth, jaw); shape keys are not used. The face at race distance is a few pixels and not readable; it is readable in the showcase
  views and the podium.

## Clips

All **29 clips of the hand-over** (30 fps, keys from frame 0, 50 bones with translation, rotation and scale = 150 channels, 0 quaternion sign flips after `glb_clip_tool.py fix`, rest pose of every clip
equal to the mesh GLB) are shipped unchanged, plus new `trophy_raise` (180 frames) and `trophy_hold` (90 frames). One-shot frame counts equal what `driver_motion.DURATION` and `RESULT_LENGTH` hard-code
(victory 104, victory_small 54, victory_stand 111, defeat 80, angry 95, handbrake 38). `check_driver_clips` passes for all 29 and for both podium clips.

**Podium clips (new, built in this integration, in Python on the clip GLBs, not in Blender).** The hand-over predates them. Both are baked from the existing clips, bone by bone with shortest-path slerp:
`trophy_raise` goes from `stand_idle` frame 0 to the last pose of `victory_stand_hold` with a smoothstep; the right arm starts 3 % later and the right fingers close over the last 45 %. `trophy_hold` is
the 90-frame `victory_stand_hold` with the right upper arm, forearm and hand frozen at their mean rotation (the hold shakes the forearm by up to 21 degrees and a trophy glued to `hand.R` would swing); torso
breathing and the face are kept. The left hand rests at the hip (0.246 / 0.927 / 0.016 m) because that is where `victory_stand_hold` puts it. Forward kinematics on the clip nodes (the same maths as
`tests/test_show_presentation.py`) gives: `hand.R` rises from y 0.803 m to 1.918 m (the test needs 0.28 m), ends 0.434 m above the head joint (needs 0.12 m); the last frame of the hold is identical to the last
frame of the raise (difference 1e-10 m); the hold closes its loop (quat dot 0.999998); the largest rotation step in the raise is 1.26 degrees per frame. The fingers have two bones each, so the closed
fist is a loose curl and the trophy hangs at the wrist rather than between the fingers.

## Kart

Five asset kinds, all with the origin on their pivot and **one mesh per file** (the hand-over's candidates had 41 / 6 / 6 / 2 / 2 primitives and were joined at GLB level; `merge_glb`-style, positions, normals
and colours copied unchanged):

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `punk-rock-kart.glb` (body) | 5,728 | kart frame (ground y = 0, origin between the axles, front at +z); 41 parts: tube frame, wedge nose with bolted plates, two side pods with stripes, bucket seat, finned engine with chain and sprockets, exhausts, teal rear wing and spoiler, floor, pedals (static). No wheels, steering rim or lever. 2.88 m long, 1.82 m wide, 0.98 m high |
| `punk-rock-kart-wheel-front.glb`, `-rear.glb` | 1,492 / 1,252 | tyre centre, axle X. **Symmetric model for both sides** (the game spins one model on both sides without a yaw flip): the hand-over's wheel had spokes, nuts and the hub on the outer side and the brake disc on the inner side, so spokes and nuts are mirrored to the other face, the hub is cut at the axle plane and mirrored (winding checked: 0 inward-facing triangles), and the single brake disc moved to the centre plane. Front radius 0.247, tyre width 0.27; rear radius 0.26, width 0.30 |
| `punk-rock-kart-steering.glb` | 456 | rim centre, flat, normal +Y; rim diameter 0.342 with a T-shaped hub (left, right, top spoke) |
| `punk-rock-kart-handbrake.glb` | 100 | hinge at the origin, lever 0.28 m with a grip bar |

**Surface codes of the wheels.** The hand-over gave rim, hub, spokes, nuts **and** disc the code .375. In the shader .375 makes a part glow with the wheel's brake heat, so the whole wheel would have glowed
red; the other karts give only the brake disc .375 and the metal parts .5. The wheel GLBs were recoded the same way (rim, hub, spokes, nuts .5; disc .375). The body keeps its codes as modelled (7,160 corners
of frame tubes and steel parts carry .375; the body takes no heat uniform, so they stay plain steel).

Anchors in `racers.json` (`punk_rock_kart`, glTF metres from the hand-over's Blender values, x kept, y = Blender z, z = -Blender y): front wheels (+-0.79, 0.247, 0.835), rear wheels (+-0.76, 0.26, -0.835),
steering position (0, 0.80, 0.19), handbrake hinge (-0.344, 0.40, -0.02). **Steering tilt is -60 degrees**: the hand-over measured the rim plane as 30 degrees from the vertical, and the data convention is the
angle between rim normal and +Y (60 degrees); the sign follows the other karts (top of the rim forward, the T-hub's top spoke at the top). It is not a derived formula (Zoe 43 -> -50, Nia 46 -> -58); it was
checked in the engine side view (the rim leans about 30 degrees from the vertical, top forward). The handbrake uses the standard 38-value curve to -42 degrees (the one the drive_handbrake clip was authored
for). There are **no pedal curves**: the pedals are static parts of the body.

## A seventh fixed pair

Jax sits with the hands on a steeply inclined wheel that is 0.80 m high and only 0.19 m ahead of the origin, on a bucket seat in an open tube frame; his seated pose, hands, feet and the 29 clips were authored
against **this kart's** cockpit. Same rule and data as for Mika, Kira, Tex, Rhythm, Zoe and Luca (`fixed_kart` on `jax_monroe`, `fixed_driver` on `punk_rock_kart`, `definitions.paired_kart`); `race_entries[6]`
lists Jax on the Punk Rock Kart (it was the Groove Machine); the starter `entries` never contained him. The Punk Rock Kart is not offered to other drivers and Jax never swaps karts. See [roster.md](roster.md).

## Repo changes

* `game/content/racers.json`: `drivers.jax_monroe` (`driver_asset`, `kart_asset`, `fixed_kart`), `driver_assets.jax_monroe` (accent = the hero's signature orange 0.96 / 0.32 / 0.12, 29 clip names),
  `karts.punk_rock_kart`, `race_entries[6]`; regenerated data (`./tools/assets data`: `racers.lua`, `kart_catalog.lua`, the five race collections and the show collection, the new
  `wheels/punk-rock-kart-handbrake.*` and `ui/presentation/karts/punk-rock-kart-*.*`). `assets/presentation.json` got `jax-monroe` (29 clips) and the five kart parts.
* The model budget `[model] max_count = 304` (game.project) is unchanged: `presentation_assets.validate_content` reports no error on any of the five tracks with the Punk Rock Kart added.
* Presentation: `game/ui/presentation/palette.lua` (accent changed from the first Jax's red to the orange), `catalog.lua` (height 1.774 m, ground 0; the first Jax stood 0.023 m below the ground),
  `preview_bounds` in the presentation manifest. The first Jax had career portraits that showed another figure and a workaround (`jax_monroe_live*.png`, mapped in `championship/presentation.lua`, listed in
  `art.atlas` and the manifest); the workaround and the two stale images were removed, the career portraits are now real renders.
* Pinned hashes: `presentation/manifest.json` (source and podium clips), `ui/career-art.json` (the Jax record now points at `jax-monroe.glb`), registry entry `riff-career-presentation`, career portraits
  `ui/drivers/jax_monroe.png` (384x512) and `jax_monroe_head.png` (192x192): Cycles, 32 samples with denoising, transparent, preview material from the `Color` attribute with the 2.2 gamma node and exposure -0.15,
  `stand_idle` frame 10, orthographic window 1.135 m centred at z 1.2635 (head top 5 % below the top edge), head window 0.49 m centred at z 1.55, the lights and offsets of `career-art.json`.
* Tests: `tests/roster.lua` (Jax has his own figure and is a fixed pair, so `own>=8`; the placeholder example and the free-driver fixture stay Leo Cruz), `tests/final_polish.lua` (comment), `tests/racers_view.lua`
  (`showing()` borrows a placeholder driver when no official slot maps to a placeholder asset any more: slots 1 and 7 both shared `driver_01`, and both have their own model now).
* Provenance: `golden-sample.json` (`jax-monroe-lowpoly-*`), `assets/licenses/ASSETS.md`, this file.

## Honest gaps

* Not measured in the engine: the hand brake lever direction and arm contact (the side pod hides it in the side views), the hands against the spokes in drifts, the pedal and brake-disc heat in a real braking
  zone, the standing and podium clips next to all other drivers (the podium capture with Mika and Kira looks right), GPU cost of 50 joints and 6.0k triangles times twelve drivers.
* **Standing clips are distorted at the hips** (known from the hand-over, section 7): the seated bind pose needs a 90 degree hip turn in the standing clips, the skin stretches by a factor of 0.19-0.54 at the
  thigh roots and elbows in `stand_idle` and `victory_stand`. The stretch sits under the torso block and is not visible in the podium capture, but it is a real weakness; the fix would be a second bind pose
  or corrective bones, i.e. a rig change that re-bakes all clips.
* Steering lock above 70 degrees looks angular, the face has few facets, folds are bands, the fingers have two bones (no single joints), the underside of the torso cap is visible only from below, the materials
  have no ambient occlusion or gradients (the game's material does the shading), the driver's clearance in three clips is 7-12 triangle pairs (`drive_accel` against the frame, `drive_brake_hard` against the
  floor, `start_anticipation` against the frame).
* The accent colour, the tilt sign, the code recode of the wheels, the fixed pair and the removal of the live-portrait workaround are decisions taken without the owner (he did not answer the hand-over's
  section 4); the first Jax stays in the git history only.
* **Validation:** the full `./tools/validate` and `./tools/defold smoke` were **not run** for this change (owner decision of 2026-11-09: once, at the end, when all twelve drivers are in). What did run: the
  Lua tests `roster`, `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`, all 288 Python unit tests (with the QA interpreter), `./tools/defold build`, engine captures of the race, the grid, four
  showcase views, the hand brake and hard-left clips, and the show-review fixtures `jax-monroe-ceremony` and `pick-jax_monroe`.
* Formal sign-off of the references and the owner's rating are open.
