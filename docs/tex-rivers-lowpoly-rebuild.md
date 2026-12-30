# Tex Rivers + Backroad Kart: true low-poly rebuild (2026-11-09)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Third driver after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)) and Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)) to replace an
earlier dense model by a true low-poly one ([art-style.md](art-style.md)). Ids and file names are unchanged (roster ids are permanent); only the content of `tex-rivers*.glb`
and `backroad-kart*.glb` was replaced. The earlier production record is [tex-rivers-production.md](tex-rivers-production.md) (superseded).
**Nothing here is an approval of the model.** The Blender phase ended on 2026-11-02 with the owner's step-by-step "ja" (kart, driver, 1.80 m, rig, clips, expressions) but without a
formal reference sign-off; the own estimate is about 70/100 for the driver and about 76/100 for the kart (target 90 not reached). The owner asked for the integration on 2026-11-09.

## Source

* Blender work file `~/Downloads/Drivers/tex-rivers/blender/tex-rivers-clips-v7.blend` (live MCP session, safe mode, nothing saved as scripts); the integration checkpoint with the two podium
  clips is `tex-rivers-v8-integrated.blend`, copied as the editable masters `assets/blender/drivers/tex-rivers.blend` and `assets/blender/karts/backroad-kart.blend` (full snapshots of the one
  work file, 36 clip actions on a fake user).
* References (new MOSS set, seed 4907): `assets/blender/references/tex-rivers-lowpoly/`, registered as `tex-rivers-lowpoly-*` in `golden-sample.json`. Hero hashes `36b33cf4...` (driver) and
  `c741d4e6...` (kart) are the design authority. The vehicle back view shows two exhaust pipes (owner decision: one) and is not registered. Formal reference sign-off is still open
  (validator REVIEW_REQUIRED for vehicle front/back).
* Modelling hand-over with all measurements: `~/Downloads/Drivers/tex-rivers/HANDOVER-game-integration.md` and `reports/rig-und-clips-details.md`.

## Driver

* Mesh: one skinned mesh (the 62 rigid parts joined as `TEX_skin`, exported as `EXP_tex_mesh`), 2,902 triangles, 1,673 welded vertices, material `Surface`, vertex colour `Color`
  (alpha = surface code, as before). 1.80 m to the top of the helmet. The **seated pose is the bind pose** (Defold shows the bind pose after a once clip); the standing figure is not exported,
  standing clips pose the same rig.
* **The helmet is matt in the shipped mesh.** The model carries the satin code 0.75 on the helmet and its skirt (324 corners); the shader replaces 0.75 by the garage paint colour, which would
  have repainted the helmet with the kart paint. The export copy sets those corners to 1.0 (matt). The master keeps 0.75.
* Rig: 34 joints (the 32 names of the old Tex plus `lid.L/R`): `root, pelvis, spine, chest, clavicle/upper_arm/forearm/hand/fingers/thumb .L/.R, neck, head, brow.L/R, eye.L/R, lid.L/R,
  mouth.C/D/L/R, thigh/calf/foot .L/.R`. No game code reads the names. At most 2 influences per vertex, weights summing to 1, no unweighted vertex; the elbows blend over a long ramp
  (+-0.15 m).
* Expressions (focused, happy, angry, disappointed, skeptical) are face-bone tracks inside nine clips (start, victory, victory_small, defeat, both angry clips, ...). Shape keys are not used.
  The hands are closed fists (fingers and thumb are one shell per hand); no articulation.

## Clips

All 29 driver clips plus `trophy_raise` (180 frames) and `trophy_hold` (90 frames), 30 fps, keys from frame 0, 34 bones with translation, rotation and scale, no quaternion sign flips
(`glb_clip_tool.py fix`). All one-shot clips have exactly the frame counts that `driver_motion.DURATION` and `RESULT_LENGTH` hard-code (victory 104, victory_small 54, victory_stand 111, defeat 80,
angry 95, handbrake 38, brake_hard 24, hit_left/right 24, drift exits 22). Looping clips differ from the other drivers (idle 60, garage 90, stand 90, holds 90, drifts 24, start 60 frames);
they carry no fixed duration in the code and close their loop (0.4-0.6 mm).

| Check (measured in Blender over every frame, see the hand-over) | Result |
| --- | --- |
| Hand-to-rim distance in the driving clips | 0-3.5 mm |
| Largest relative edge stretch of the skin against the seated bind | driving clips 3-15 %, hand brake 40 %, angry 42 %, victory/defeat 21-40 %, standing clips 53-57 % (hips when standing up from the seated bind) |
| Largest per-frame joint rotation | 4-20 degrees (20.3 on the forearm in the fist pump); trophy_raise 16.0 |
| Driver against kart | only the steering rim (intended grip) and, in the two hard steering clips, 15 triangle pairs more at the bonnet; the fist briefly cuts the rim when it lets go in `victory` and `victory_small` |
| `art_quality.inspect` and `check_driver_clips` | pass for the mesh and all 29 clips, and for the two trophy clips |

The podium clips are new (the hand-over of 2026-11-02 predates them): standing figure, left hand on the hip, right arm raised overhead. hand.R rises 1.196 m (the test needs 0.28 m) and ends
0.479 m above the head joint (needs 0.12 m); the hold starts and ends in exactly that pose (difference 0.0). `tests/test_show_presentation.py` pins both.

There are **no pedal curves**: the pedals are static parts of the kart body, the feet do not press them in the clips. The Pulse/Hard Rock karts animate theirs; for this kart it stays open.

## Kart

Five asset kinds, all with the origin on their pivot:

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `backroad-kart.glb` (body) | 4,576 | kart frame (ground y = 0, origin between the axles); contains the steering column, the pedals, the seat and the brake cable, no wheels, steering rim or lever |
| `backroad-kart-wheel-front.glb`, `-rear.glb` | 1,244 each | tyre centre, axle X. **Symmetric model for both sides**: the game rotates the same model on both sides without mirroring, so the outer half of rim, hub and brake disc is mirrored to the inner face (the modelled wheel had its hub cap with lugs only outside). Front radius 0.24, tyre width 0.27; rear radius 0.26, width 0.32 |
| `backroad-kart-steering.glb` | 256 | rim centre, flat, normal +Y; measured rim normal (0, 0.80, 0.60), `tilt` -53.13 degrees |
| `backroad-kart-handbrake.glb` | 56 | hinge (-0.37, 0.41, -0.03), lever 0.32 m; curve of 38 values to -36 degrees (the earlier levers went to -42: shorter travel so the arm reaches the grip) |

Anchors are in `racers.json` (`backroad_kart`): front wheels (+-0.68, 0.24, 0.79), rear wheels (+-0.73, 0.26, -0.68), steering position (0, 0.80, 0.49). No `scale` any more
(1.0 instead of 1.2), no `body_factory`. The model count of the kart is 7 (body, four wheels, steering, lever).

## A third fixed pair

Tex Rivers sits leaning back with almost straight legs; pedals, steering wheel, seat and cockpit were built around that pose. Same rule and data as for Mika and Kira (`fixed_kart` on
`tex_rivers`, `fixed_driver` on `backroad_kart`, `definitions.paired_kart`); `entries[3]` and `race_entries[3]` in `racers.json` list Tex on the Backroad Kart (they used `static_spark` and
`ironclad`). The Backroad Kart is not offered to other drivers and Tex never swaps karts. See [roster.md](roster.md).

## Repo changes

`assets/presentation.json` (the scaled body entry removed), `game/content/racers.json`, regenerated data (`./tools/assets data`), stale `game/content/wheels/backroad-kart-body.*` removed,
`tests/roster.lua` (a third pair; the "driver's own kart" check now uses Nia Solara), `tests/racers_view.lua` (the "kart without its own wheel" fixture is `entries[4]`),
`tests/test_presentation.py` (no shipped racer is scaled any more: the scale bound and the body-factory rule are tested on a fixture), the pinned hashes
(`presentation/manifest.json`, `ui/career-art.json`, registry entry `riff-career-presentation`), the career portraits `ui/drivers/tex_rivers.png` and `tex_rivers_head.png`.

## Honest gaps

* Not measured in the engine: hand-to-wheel direction at full lock (the clips use positive = left like the game's `visual_steer`), wheel spin in the drift and hard-steering clips
  (spokes touch the fingers at larger wheel angles), standing and podium clips in the hub, scale of the 1.80 m figure next to the other drivers in a field of twelve, GPU cost with twelve drivers.
* Hands are fists, the gaze does not move, the lips are one shell without a jaw, the laugh lines separate from the cheek when smiling. At race distance the face is about 20 px and not readable.
* The driver looks slimmer than the hero ("sturdy"); the nose and side pods of the kart are less voluminous than the hero; the roll bar is a single arch where the hero has a double arch.
* Decals 0.5-5.5 mm above their surface (helmet stripe, seams, seat patch) were not checked in the engine at close range.
* Formal sign-off of the references and the owner's rating of the model are open.
