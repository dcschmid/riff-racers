# Kira Pulse + Pulse Kart: true low-poly rebuild (2026-11-09)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Second driver after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md), [roster.md](roster.md)) to replace an earlier dense model by a true low-poly one
([art-style.md](art-style.md)). Ids and file names are unchanged (roster ids are permanent); only the content of `kira-pulse*.glb` and `pulse-kart*.glb` was replaced.
The earlier production record is [kira-pulse-production.md](kira-pulse-production.md). **Nothing here is an approval of the model.** The owner released the
v0.35 model for rigging and integration on 2026-11-09 knowing the own estimate (about 79/100 for the driver, about 79/100 for the kart; target 90 not reached).

## Source

* Blender work file `~/Downloads/Drivers/kira-pulse/blender/kira-pulse-work.blend` (live MCP session, safe mode, nothing saved as scripts); snapshot masters
  `assets/blender/drivers/kira-pulse.blend` and `assets/blender/karts/pulse-kart.blend` (full copies of the work file after the integration, with all 31 clip actions on a fake user).
* References (new MOSS set, seed 4802): `assets/blender/references/kira-pulse-lowpoly/`, registered as `kira-pulse-lowpoly-*` in `golden-sample.json`. Hero is the design authority for the kart (the
  side, top and front views show no rear wing). Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/kira-pulse/HANDOVER-game-integration.md`.

## Driver

* Mesh: one skinned mesh `EXP_kira_mesh`, 7,246 triangles (the 81 parts of the seated figure joined), material `Surface`, vertex colour `Color` (alpha = surface code, as before).
  The **seated pose is the bind pose** (Defold shows the bind pose after a once clip). The standing figure `CHAR` is not exported; standing clips pose the same rig.
* Rig: 29 joints (the old 35 minus the ponytail `tail.*`, minus `mouth.D/L/R`): `root, pelvis, spine, chest, neck, head, clavicle/upper_arm/forearm/hand/fingers/thumb .L/.R, thigh/calf/foot .L/.R,
  brow.L/R, eye.L/R, mouth`. No game code reads the names. Weights are rule based per source part (limb blends at hip, knee, elbow and wrist, a z-blend in the torso, face decal islands to eye/brow,
  lips to `mouth`), at most 2 influences. Joints were measured from the seated geometry (shoulder (.105,.205,.59), elbow (.154,.025,.547), wrist (.116,-.089,.623), hip (.09,.16,.315),
  knee (.098,-.115,.432), ankle (.108,-.39,.258) in the kart frame); the standing parts map to the seated parts by exact rigid transforms (torso, head, neck, helmet and pauldrons rotate -10 degrees about X).
* Expressions: blink = eye bone scaled vertically, brows move and tilt, mouth scales. Shape keys were not exported (sparse accessors fail `art_quality`); the hands ship in the grip shape.
* Frames: kart frame = scene frame (ground z = 0). Blender (x, y, z) to glTF (x, z, -y).

## Clips

All 29 driver clips plus `trophy_raise` (180 frames) and `trophy_hold` (90 frames), 30 fps, keys from frame 0, all 29 bones with translation, rotation and scale, frame counts equal to the shipped clips
(the contract of `driver_motion.DURATION/RESULT_LENGTH`). The pose engine solves absolute bone matrices per frame (torso as world-axis rotations about the bone heads, two-bone IK for arms to the
steering rim rotated about its axis, for legs to the pedals; standing clips use the standing base pose) and writes them without depsgraph updates; quaternions are made continuous.

| Check | Result |
| --- | --- |
| Joint speed per frame (hands / head / feet / pelvis) | at most 0.049 / 0.040 / 0.008 / 0.008 m, all under the 0.065 / 0.045 / 0.03 / 0.015 limits |
| Loop closure of the looping clips and the four holds | 0.000 m; each hold's first frame equals the last frame of its result clip |
| Driver against kart (BVH triangle overlap, every frame of the 26 seated clips, steering rim and pedals excluded as intended contacts) | none, after the head-back lean in accel, hits, garage idle and victory was reduced (the head has about 3 cm to the roll hoop) |
| Trophy hand | hand.R z 0.728 to 1.294 m; the head joint is at 1.145 m (hand 0.149 m above it, 0.566 m above the start) |
| Standing soles | 6 to 8 mm above the ground plane |
| `art_quality.inspect` and `check_driver_clips` | pass for the mesh and all 29 clips |

Pedal curves (degrees per frame, from the same parameters that drive the foot) are in `racers.json` `pulse_kart.pedals.curves` for `drive_accel`, `drive_brake`, `drive_brake_hard`,
`start_anticipation` (loop), both drifts (loop) and both drift exits.

## Kart

Five asset kinds, all with the origin on their pivot ([kart-pedals-and-calipers.md](kart-pedals-and-calipers.md) for the pedal contract):

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `pulse-kart.glb` (body) | 2,238 | kart frame; contains the steering column, dash and the handbrake mount, no wheels, steering rim, pedals or lever |
| `pulse-kart-wheel-front.glb`, `-rear.glb` (identical) | 508 each | tyre centre, axle X. **One symmetric model for all four wheels**: the game rotates the same model on both sides without mirroring, so the hub caps and spokes exist on both faces and both faces are closed silver. The hidden inner brake disc of the old wheel was dropped (it had no visible surface in the Blender model, so it could not glow). |
| `pulse-kart-steering.glb` | 212 | rim centre, flat, normal +Y; `tilt` -50 degrees |
| `pulse-kart-handbrake.glb` | 84 | hinge on the side rail tube (-0.25, 0.352, -0.10); new, the earlier kart had a different lever |
| `pulse-kart-pedal.glb` (one for both pedals) | 24 | hinge at the stalk foot; gas (+0.099, 0.17, 0.555) is the left pedal as named in the model, brake (-0.099, 0.17, 0.555) the right |

Anchors are in `racers.json` (`pulse_kart`): front wheels (+-0.691, 0.25, 0.64), rear wheels (+-0.80, 0.25, -0.84), all radii 0.25, steering position (0, 0.68, 0.204), the standard 38-value hand brake curve.
No `scale` any more (1.0 instead of 1.3). The model count of the kart is 10 (body, four wheels, steering, lever, two pedals); the validator's capacity check passes at `[model] max_count = 304` for all five tracks.

## Repo changes

`assets/presentation.json` (pedal entry added, the scaled-body entry removed), `game/content/racers.json`, regenerated data (`./tools/assets data`), stale `game/content/wheels/pulse-kart-body.*` removed,
`tests/racers_view.lua` (the "other kart" fixture is now `entries[3]`, because `entries[2]` is Kira on her own wheel), the pinned hashes (`presentation/manifest.json`, `ui/career-art.json`, registry entry
`riff-career-presentation`), career portraits `ui/drivers/kira_pulse.png` (384x512) and `kira_pulse_head.png` (192x192), rendered with Cycles (32 samples, denoised, transparent, orthographic camera at
the figure centre + (1.1, -5, 0.25), key/fill/rim lights as in `career-art.json`).

## Honest gaps

* Not measured in the engine: the hand-to-wheel direction in full lock (the clip uses positive = left, the same sign as the game's `visual_steer`), the pedal/foot timing during the cross-fade, the expression
  signs at close range (angry brows are tilted from the bone axes, checked only at thumbnail size), the podium trophy and standing clips in the hub, GPU cost with twelve drivers.
* The left foot presses the gas (the model names the pedal at +x `gas`); this is anatomically unusual but only visible as which pedal moves.
* Fingers have no articulation (one bone for the four fingers, one for the thumb); the hands keep the grip shape in standing clips.
* The Pulse Kart is wider than the other karts (1.87 m over the tyres); the collision shape of the kart object is unchanged.
* Formal sign-off of the references and the owner's rating of the model are open.
