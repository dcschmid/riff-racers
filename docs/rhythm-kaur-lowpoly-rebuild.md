# Rhythm Kaur + Dance Fusion Kart: true low-poly rebuild (2026-11-09)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Fifth driver after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)) and Tex Rivers
([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)) to replace an earlier dense model by a true low-poly one ([art-style.md](art-style.md)). Ids and file names are unchanged
(roster ids are permanent); only the content of `rhythm-kaur*.glb` and `dance-fusion-kart*.glb` was replaced. The earlier production record is
[rhythm-kaur-production.md](rhythm-kaur-production.md) (superseded). **Nothing here is an approval of the model.** The Blender phase ended on 2026-11-04 with the owner's step-by-step "ja"
(hero, kart, driver, seat test, rig, 29 clips, expressions, ten polish rounds) but without a formal reference sign-off; the modeller's own estimate is about 71-75/100 for the driver and
about 73-77/100 for the kart (target 90 not reached, owner's wish was "at least 70 to 80"). The owner's hand-over text was the request to integrate (2026-11-09).

## Source

* Blender work file `~/Downloads/Drivers/rhythm-kaur/blender/rhythm-kaur-clips-v8.blend` (live MCP session, safe mode, nothing saved as scripts). The integration checkpoint with the two podium clips and
  the symmetric wheel export objects is `rhythm-kaur-v9-integrated.blend`, copied as the editable masters `assets/blender/drivers/rhythm-kaur.blend` and
  `assets/blender/karts/dance-fusion-kart.blend` (full snapshots of the one work file, 36 clip actions on a fake user).
* References (new MOSS set, hero seeds 6304 driver / 6404 kart, chosen by the modeller on the owner's request): `assets/blender/references/rhythm-kaur-lowpoly/`, registered as
  `rhythm-kaur-lowpoly-*` in `golden-sample.json`. The set is not pose-consistent (the side view has a stride and an S-curve, the three-quarter view is byte-identical to the hero); the hero is the
  design authority. Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/rhythm-kaur/HANDOVER-game-integration.md` and `reports/` next to it.

## Driver

* Mesh: one skinned mesh (the 110 rigid parts joined as `RHYTHM_skin`), **9,130 triangles**, 4,983 welded vertices (17,484 exported corners, flat shading), material `Surface`, vertex colour `Color`
  (alpha = surface code). Standing height **1.78 m** to the top of the helmet crest (the hand-over assumed 1.74 m); seated the helmet top is 1.216 m above the ground. The **seated pose is the bind
  pose** (Defold shows the bind pose after a once clip); the standing figure is not exported, standing clips pose the same rig. At most 2 influences per vertex, weights sum to 1, 0 unweighted.
* Rig: **53 joints**, more than any other shipped driver (29 / 34): `root, pelvis, spine, chest, clavicle/upper_arm/forearm/hand/fingers/thumb .L/.R`, **eight finger joints per hand**
  (`finger1-4.L/R` proximal, `finger1b-4b.L/R` middle and distal), the braid chain `braid.1-3`, `neck, head, brow.L/R, eye.L/R, lid.L/R, mouth.C/D/L/R, thigh/calf/foot .L/.R`. No game code reads
  the names. Defold builds and skins the 53-joint skeleton without complaint (build and engine captures).
* **Surface codes:** the model carries 0.25 (hair, 72 corners), 0.5 (metal, 358), 0.75 (satin: suit, skin and helmet, 8,384) and 1.0 (matt, 8,806); it has no 0.625 skin code, so skin is shaded
  as satin. The garage paint constant of the shader (`paint`, replaces the colour of code 0.75 when its weight is above zero) is not written by any script under `game/` (searched), so the
  satin code does not repaint the suit; had it been, Tex's matt-helmet fix would be needed for the whole body here. The mesh is shipped as modelled.
* Expressions (focused, happy, angry, disappointed, skeptical, blink) are face-bone tracks inside nine clips; the eyes narrow by scaling the eye bones (scale channels are part of every clip).
  Shape keys are not used. The face at race distance is about 20 px and not readable.

## Clips

All **29 clips of the hand-over** (30 fps, keys from frame 0, 53 bones with translation, rotation and scale = 159 channels, 0 quaternion sign flips after `glb_clip_tool.py fix`, rest pose of every clip
equal to the mesh GLB) plus new `trophy_raise` (180 frames) and `trophy_hold` (90 frames). One-shot frame counts equal what `driver_motion.DURATION` and `RESULT_LENGTH` hard-code (victory 104,
victory_small 54, victory_stand 111, defeat 80, angry 95, handbrake 38, brake_hard 24, hit_left/right 24, drift exits 22); the loops differ (idle 60, garage 90, stand 90, holds 90, drifts 24,
start 60) and close their loops. Measurements of the Blender phase (frame for frame, in `reports/clips-2026-11-03.md` of the hand-over) are not repeated here; the ones worth knowing:
skin stretch (largest relative edge change against the seated bind) driving 25 % or less, hand brake / angry / victory 45-65 %, standing clips up to 80 % at the hips; the braid does not touch seat,
frame or engine in any frame of the 29 clips (0 triangle pairs); the right arm touches seat and tub wall at the hand brake (penetration up to 0.9 cm).

**Podium clips (new, built in this integration).** The hand-over predates them. Both are baked from the existing actions: `trophy_raise` blends bone by bone (shortest-path slerp, smoothstep) from
`stand_idle` frame 0 to the last pose of `victory_stand_hold`; the right arm starts 3 % later, the right hand closes to a fist over the last 45 % (fist taken from `victory_stand` frame 36), the wrist
wave of the victory hold is replaced by its mean (a trophy glued to a waving hand would swing), the left hand rests on the hip and the face is the happy face of `victory_hold` frame 0.
`trophy_hold` is the 90-frame victory hold with the same fixed wrist and fist (torso breathing and braid motion kept; the loop closes at quat dot 0.99999). hand.R rises from z 0.83 m to 1.70 m
(the test needs 0.28 m), 0.234 m above the head joint (needs 0.12 m); the hold's last frame is identical to the raise's last frame. `tests/test_show_presentation.py` pins both.
The trophy is attached to `hand.R`; with a fully closed fist the trophy hangs where the wrist is, not between the fingers (the fist is not shaped around the trophy).

## Kart

Five asset kinds, all with the origin on their pivot (every file is **one mesh**; the hand-over's candidates had 65 / 4 / 4 / 3 / 1 primitives and were joined at GLB level):

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `dance-fusion-kart.glb` (body) | 8,345 | kart frame (ground y = 0, origin between the axles); 65 parts: tube frame (thickened, rear cross braces arched 4 cm), nose with real ribs, scoop and louvres, closed rear wheel shrouds, front arches, harness, seat with a notch for the braid, engine with cooling fins and chain guard, two wings, side pods with stripes; no wheels, steering rim or lever |
| `dance-fusion-kart-wheel-front.glb`, `-rear.glb` | 1,336 each | tyre centre, axle X. **Symmetric model for both sides**: the game spins one model on both sides without a yaw flip, so the outer half of rim and hub (cut at the axle plane, mirrored, winding checked against the partners: 0 bad normals) is mirrored to the inner face and the single brake disc sits in the centre plane. The disc carries surface code .375, so it glows with the wheel heat like on the other karts (the model used code .5). Front radius 0.24, tyre width 0.20; rear radius 0.27, width 0.26 |
| `dance-fusion-kart-steering.glb` | 304 | rim centre, flat, normal +Y; rim diameter 0.345, measured tilt 46 degrees, **sign taken from the Tex data (-46), checked in the engine side view** |
| `dance-fusion-kart-handbrake.glb` | 56 | hinge (-0.255, 0.16, -0.02), lever 0.36 m with 21.7 degrees rest tilt towards the driver, fore-aft grip bar; curve of 38 values to -16 degrees (short travel so the arm reaches the grip) |

Anchors are in `racers.json` (`dance_fusion_kart`): front wheels (+-0.72, 0.24, 0.85), rear wheels (+-0.76, 0.27, -0.85), steering position (0, 0.682, 0.298). The kart was 1.0 scale already; width over
the rear arches 1.85 m, length 3.08 m, wheelbase 1.70 m (the hero has 1.88 m, a deliberate change documented in `design-spec.json`). The model count of the kart is unchanged (7). There are **no pedal curves**:
the pedals are static parts of the body.

## A fourth fixed pair

Rhythm Kaur sits upright with her hands at 3 and 9 o'clock; pedals, steering wheel, seat, tub width (her elbows are 2.2 cm from the tub wall) and the braid notch in the seat back were built around that pose.
Same rule and data as for Mika, Kira and Tex (`fixed_kart` on `rhythm_kaur`, `fixed_driver` on `dance_fusion_kart`, `definitions.paired_kart`); `entries[4]` and `race_entries[4]` list Rhythm on
the Dance Fusion Kart (they used the Ironclad and the Riff Runner). The Dance Fusion Kart is not offered to other drivers and Rhythm never swaps karts. See [roster.md](roster.md).

## Repo changes

`game/content/racers.json` (pair, anchors, curve, starter entries), regenerated data (`./tools/assets data`: `racers.lua`, `kart_catalog.lua`; no collection changed because the model count is the same),
`tests/roster.lua` (a fourth pair; the "driver's own kart" check now uses Zoe Volt), `tests/final_polish.lua` (the human-selection fixture is Zoe Volt, Rhythm's kart is fixed now), the pinned hashes
(`presentation/manifest.json`, `ui/career-art.json`, registry entry `riff-career-presentation`), the career portraits `ui/drivers/rhythm_kaur.png` and `rhythm_kaur_head.png` (Cycles, preview material
from the `Color` attribute, `stand_idle` pose, the framing of the earlier portraits).

## Honest gaps

* Not measured in the engine: hand-to-wheel direction at full lock, spokes against fingers in drifts and hard steering (the Blender phase measured the finger-to-spoke overlaps only at the idle frame),
  the hand brake lever direction and its arm contact (the lever is not visible in the side review views, the pod wall hides it), the standing and podium clips next to the other drivers, scale of the 1.78 m figure in a
  field of twelve, GPU cost of 53 joints and 9.1k triangles times twelve drivers.
* The driver costs 3x the triangles of Tex (9.1k against 2.9k) and the kart 1.4x (8.3k body, 4 x 1.3k wheels); the art style says polygons are not a quota, but the budget of twelve of these is unmeasured.
* The modeller's own weak points stand: the face is flatter than the hero, the skin stretches up to 80 % in standing clips, the hands are small, the fingers are only played in a few clips and unreadable at race distance,
  the hero shows a rear body block where the model has an open shroud, the engine and frame are plainer than in the hero.
* **Validation:** the full `./tools/validate` and `./tools/defold smoke` were **not run** for this change (owner decision of 2026-11-09: once, at the end, when all twelve drivers are in). What did run: the Lua tests
  `roster`, `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`, the Python tests `test_show_presentation` and `test_presentation` (trophy lift contract, pinned hashes), `./tools/defold build`,
  engine captures of the race, the grid, four showcase views and the hand brake clip, and the show-review fixtures `rhythm-kaur-ceremony` and `pick-rhythm_kaur`.
* Formal sign-off of the references and the owner's rating are open.
