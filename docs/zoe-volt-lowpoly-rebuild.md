# Zoe Volt + Drum & Bass Kart: true low-poly rebuild (2026-11-09)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Fifth driver after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)), Tex Rivers
([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)) and Rhythm Kaur ([rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)) to replace an earlier dense model by a true
low-poly one ([art-style.md](art-style.md)). Ids and file names are unchanged (roster ids are permanent); only the content of `zoe-volt*.glb` and `drum-bass-kart*.glb` was replaced. The earlier
production record is [zoe-volt-production.md](zoe-volt-production.md) (superseded, the dense model of commit `df681fc`).
**Nothing here is an approval of the model.** The Blender phase ended on 2026-11-05 without a formal reference sign-off; the modeller's own estimate (not a measurement) was about 68-72/100 for the
driver and about 69-74/100 for the kart (target 90 not reached). The owner asked for the integration on 2026-11-09 (the hand-over itself had said "after all drivers").

## Source

* Blender work file `~/Downloads/Drivers/zoe-volt/blender/zoe-volt-p5-v1.blend` (= `zoe-volt-work.blend`, live MCP session, safe mode); the integration checkpoint with the two podium clips and the
  portrait set-up (hidden collection `NPORTRAIT`) is `zoe-volt-v6-integrated.blend`, copied as the editable masters `assets/blender/drivers/zoe-volt.blend` and
  `assets/blender/karts/drum-bass-kart.blend` (full snapshots of the one work file, 37 actions on a fake user).
* References (MOSS set, hero seeds 6501 "Lime-Slice" and 6604 "Equalizer-Pods", chosen by the owner on 2026-11-04): `assets/blender/references/zoe-volt-lowpoly/`, registered as
  `zoe-volt-lowpoly-*` in `golden-sample.json`; the heroes are the design authority, the front / side / back views fix proportions. Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/zoe-volt/HANDOVER-game-integration.md`, `reports/modeling-report-2026-11-04.md`, `reports/clip-scripts/README.md`.

## Driver

* Mesh: one skinned mesh (`ZOE_skin`, exported from a copy as `EXP_zoe_mesh`), **5,368 triangles**, 10,120 vertices after the flat-shading split, one material `Surface`, vertex colour `Color`
  (alpha = surface code). 1.75 m to the top of the helmet crest. The **seated pose is the bind pose** (Defold shows the bind pose after a once clip); the standing figure is not exported,
  standing clips pose the same rig. The export equals the hand-over's `exports/zoe-volt-rigtest.glb` (same size within four bytes).
* Rig: **48 joints**: `root, pelvis, spine, chest, neck, head`, face `brow/eye/lid .L/.R`, `mouth.C/D/L/R`, per arm `clavicle, upper_arm, forearm, hand`, four two-bone fingers
  (`finger1-4`, `finger1b-4b`) and `thumb`, per leg `thigh, calf, foot`. Weights: at most two influences per vertex on the body, no unweighted vertex, 47 vertex groups.
* The suit and the helmet use the satin code 0.75, which the shader treats as "paint". Nothing in `game/` writes the `paint` uniform (it stays at `w = 0`), so no garage paint repaints them
  today; the code was left as authored (the same decision as for Rhythm Kaur). If a garage-paint feature ever writes it, the black helmet and suit would need code 1.0 (as for Tex Rivers' helmet).
* Expressions (focused, happy, angry, disappointed, skeptical) are face-bone tracks inside twenty clips; the squint is a **scale** track on the eye bones (the engine's handling of joint scale
  tracks was not verified). Shape keys are not used.

## Clips

All 29 clips of the hand-over plus the new `trophy_raise` (180 frames) and `trophy_hold` (90 frames), 30 fps, keys from frame 0, 48 bones with translation, rotation and scale (144 channels),
no quaternion sign flips (`glb_clip_tool.py fix`/`check`: rest difference 0). The frame counts of all one-shot clips equal what `driver_motion.DURATION` and `RESULT_LENGTH` hard-code (victory 104,
victory_small 54, victory_stand 111, defeat 80, angry 95, handbrake 38, brake_hard 24, hit_left/right 24, drift exits 22); the looping clips close their loop (quaternion dot >= 0.99998).
`drive_handbrake` is **new for this driver** (the earlier Zoe had no hand-brake clip): `motion_clips.handbrake` in `racers.json` and the clip list of `assets/presentation.json` now name it.

| Check (measured in Blender by the modeller, see the hand-over) | Result |
| --- | --- |
| Hand-to-rim distance in the driving clips | 2-7 mm (bind 4.4 / 4.8 mm) |
| Largest relative edge stretch of the skin against the seated bind | driving clips 0.89-1.11, hand brake 0.61-1.36 (23 edges beyond 25 %), standing clips up to 1.5 (hips, thighs, shoulders) |
| Largest per-frame joint rotation | 27 deg (`victory_stand`, the arm swing), 21 deg (`drive_handbrake`), 16.6 deg (`victory`), 14.8 deg (fist closing) |
| Driver against kart | no extra triangle pair in any of the 26 seated clips beyond the bind contacts (hands on the rim, soles on the pedals, thighs in the seat) |
| `art_quality.check_driver_clips` (this session) | passes for the mesh and all 29 clips and for the two trophy clips |

The podium clips were built in this integration (the hand-over predates them): from `stand_idle` frame 0 to the pose of `victory_stand_hold` with the right arm taken from `victory_stand`
frame 62 (the highest, fist closed), left hand on the hip, happy face, per-bone quaternion slerp with staggered windows (body 10-80, left arm 16-76, right arm 34-124, right fingers 60-112).
hand.R rises **0.851 m** (the test needs 0.28 m) and ends **0.271 m above the head joint** (needs 0.12 m); the hold is the same pose plus breathing with the period of 89 frames, so both ends of the
loop equal the last frame of the lift (difference 0.0 in all three axes). Largest per-frame speed in the lift: hand 2.5 cm, forearm 1.4 cm; the sole stays within 2.3 mm of the floor.
`tests/test_show_presentation.py` pins both.

There are **no pedal curves**: the pedals are static parts of the kart body, the feet do not press them in the clips.

## Kart

Five asset kinds, all with the origin on their pivot:

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `drum-bass-kart.glb` (body) | 6,092 | kart frame (ground y = 0, origin between the axles); the 56 parts of the hand-over are **joined into one mesh**; contains frame, pods, nose, seat, engine, exhaust, wings and static pedals, no wheels, steering rim or lever |
| `drum-bass-kart-wheel-front.glb`, `-rear.glb` | 1,740 each | tyre centre, axle X. **Symmetric model for both sides**: the game rotates the same model on both sides without mirroring, so the outer half of rim, spokes, hub, nut and brake disc (x >= 0) is cut at the axle plane and mirrored to the inner face (winding flipped, checked). Front radius 0.24, tyre width 0.20 (0.214 with the sidewall ring); rear radius 0.255, width 0.26 |
| `drum-bass-kart-steering.glb` | 456 | rim centre, flat, normal +Y; measured rim normal (0, 0.73, -0.68), `tilt` -43 degrees (`quat_rotation_x(-43)` takes +Y to exactly that normal) |
| `drum-bass-kart-handbrake.glb` | 100 | hinge (-0.33, 0.47, -0.06), lever 0.34 m, rest 22 degrees towards the driver; curve of 38 values to -24 degrees (the pull) |

**Surface codes of the wheels were corrected** (they were wrong in the hand-over): the rim, spokes and hub carried the brake-disc code .375 and the disc itself .5. The shader makes .375 glow with the
wheel's heat, so a hot wheel would have lit its whole rim. The export now has .375 only on the two discs and .5 (polished metal) on rim, spokes and hub.

Anchors are in `racers.json` (`drum_bass_kart`): front wheels (+-0.75, 0.24, 0.87), rear wheels (+-0.79, 0.255, -0.87), steering position (0, 0.835, 0.24), seat (0, 0, 0). No `scale` (1.0), no
`body_factory`. The model count of the kart is 7 (body, four wheels, steering, lever). The kart is the longest of the roster (3.21 m with the rear wing, 1.84 m wide, 1.29 m high, wheelbase 1.74 m);
the registered wheel positions (+-0.75 / 0.87 m front, +-0.79 / -0.87 m rear) replace the earlier dense model's (+-0.60 / 0.94 and -0.72).

## A fifth fixed pair

Zoe sits laid back in a tall bucket seat with straight-ish legs; pedals, steering wheel, seat and cockpit were built around that pose. Same rule and data as for the other four pairs (`fixed_kart` on
`zoe_volt`, `fixed_driver` on `drum_bass_kart`, `definitions.paired_kart`); `race_entries[6]` in `racers.json` lists Zoe on the Drum & Bass Kart (it used the Road Howler). The Drum & Bass Kart is not
offered to other drivers and Zoe never swaps karts. See [roster.md](roster.md).

## Repo changes

`assets/presentation.json` (the clip `drive_handbrake`, the new `drum-bass-kart-handbrake` part), `game/content/racers.json`, regenerated data (`./tools/assets data`: new handbrake factory, the
five race collections, `kart_catalog.lua`), `tests/roster.lua` (a fifth pair; the "driver's own kart" check now uses Luca Moretti) and `tests/final_polish.lua` (the human-selection fixture is Luca Moretti,
because Zoe and Rhythm are fixed pairs), the pinned hashes (`presentation/manifest.json`, `ui/career-art.json`, registry entry `riff-career-presentation`), the career portraits
`ui/drivers/zoe_volt.png` and `zoe_volt_head.png` (Cycles, 32 samples, exposure -0.15, colour gamma 2.2 like the other portraits, the stand_idle pose at frame 10).

## Checked

Quick checks only (the owner runs the full validation once when all drivers are in): the Lua quick tests (`roster`, `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`), the whole
Python unit suite (`python3 -m unittest discover`, 288 tests, OK), the model-component capacity check of `validate_content` for all five tracks (limit 304, OK), `art_quality.inspect` and
`check_driver_clips` on the mesh, the 29 clips and the two trophy clips, `./tools/defold build`, engine captures on Iron Chorus (grid, race, four showcase views, the hand brake clip at four moments seen from
the left, rear and front) and the champion ceremony (`show-review zoe-volt-ceremony`: Zoe on the podium lifts the trophy above her head, the hold keeps it there). **`./tools/validate` and
`./tools/defold smoke` were NOT run.** The engine logs show no animation or resource errors (the single `Could not find '@render' socket` line appears in every engine run).

## Honest gaps

* Not measured in the engine: hand-to-wheel direction at full lock (the clips use positive = left like the game's `visual_steer`), wheel spin against the fingers in the drift and hard-steering clips,
  the lever's swing direction (derived: a negative curve value tips the grip towards the driver), the **scale tracks of the eye bones**, standing and podium clips in the hub, the 1.75 m figure next to
  the other drivers in a field of twelve, GPU cost with twelve drivers.
* The skin stretches at the hips, thighs and shoulders in the standing clips (edge ratios up to 1.5) because the body was bound in the seated pose; it was judged "not disturbing" in the Blender renders.
  The handbrake clip has an "elbow out" arm (the lever sits beside the shoulder) and a wrist bend of up to 61 degrees.
* The face is small (the mouth is 4.4 cm wide) and not readable at race distance (the head is about 20 px); no teeth, the gaze does not move.
* The black floor and foot plates of the kart carry the satin code .75 and read beige in the front showcase under the warm key light (set them to 1.0 if it bothers).
* The nose is a flat ramp where the hero shows a wedge; the side pods are lower than the hero's; the tyres and rims are plain; the hero's tail fin stands at the side, here in the centre (decision of the
  reference set). The back blueprint of the driver (turned head, A pose) was treated as an outlier.
* Formal sign-off of the references and the owner's rating of the model are open.
