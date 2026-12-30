# Luca Moretti + Italo Disco Kart: first build, true low-poly (2026-11-09)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Sixth fixed driver/kart pair of the true low-poly line after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)),
Tex Rivers ([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)), Rhythm Kaur ([rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)) and Zoe Volt
([zoe-volt-lowpoly-rebuild.md](zoe-volt-lowpoly-rebuild.md)) ([art-style.md](art-style.md)). **Unlike the others this is not a replacement:** Luca had no model and no kart in the game before
(slot 08 showed the generic `jax_riot` placeholder, the UI showed approved concept art, the race entry used the `ironclad` placeholder kart). He is the first of the five
"concept-art" drivers to get a rig; Leo Cruz, Sage Chen, Valen Koa and Imani Reed are still shown from concept art (`game/ui/presentation/concept.lua`).
**Nothing here is an approval of the model.** The Blender phase ended on 2026-11-05/06 without a formal reference sign-off ("das reicht mir", the owner on 2026-11-06); the modeller's own
estimate (not a measurement) was about 76/100 for the driver and about 80/100 for the kart (target 90 not reached). The owner asked for the integration on 2026-11-09 (the hand-over itself had
said "after all drivers").

## Source

* Blender work file `~/Downloads/Drivers/luca-moretti/blender/luca-moretti-clips-v6.blend` (= `luca-moretti-work.blend`, live MCP session, safe mode); the integration checkpoint with the
  portrait set-up (hidden collection `NPORTRAIT`: orthographic camera and three area lights) is `luca-moretti-integrated.blend`, copied as the editable masters
  `assets/blender/drivers/luca-moretti.blend` and `assets/blender/karts/italo-disco-kart.blend` (full snapshots of the one work file, 29 actions on a fake user).
* References (MOSS set, hero seeds 8001 "Sunset-Sweep" for the driver and 8103 "Crescent-Pod" for the kart, chosen by the owner on 2026-11-05):
  `assets/blender/references/luca-moretti-lowpoly/`, registered as `luca-moretti-lowpoly-*` in `golden-sample.json`; the heroes are the design authority, the front / side / back views fix
  proportions (the side view is mirrored, the kart front and top views are perspective views). Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/luca-moretti/HANDOVER-game-integration.md`, `reports/polish-2026-11-05.md`, `reports/clips-2026-11-05.md`.

## Driver

* Mesh: one skinned mesh (`LUCA_skin`), **6,564 triangles**, 10,154 vertices after the flat-shading split, one material `Surface`, vertex colour `Color` (alpha = surface code: .25 hair, .5 metal,
  .625 skin and eyes, .75 satin suit and helmet). **1.815 m** standing (1.822 m at the highest point of `stand_idle`). The **seated pose is the bind pose** (Defold shows the bind pose after a once
  clip); the standing figure is not exported, standing clips pose the same rig. The export equals the hand-over's `exports/luca-moretti-rigtest.glb`.
* Rig: **50 joints**: `root, spine, chest, neck, head`, face `jaw, brow.L/R, lid.L/R, eye.L/R, mouth.L/R`, per arm `clavicle, upper_arm, forearm, hand` and two-bone fingers
  (`index1/2, middle1/2, ring1/2, pinky1/2, thumb1/2`), per leg `thigh, shin, foot, toe`. There is no `pelvis` joint (the other drivers have one); the hips hang on `root`/`spine`. Weights: at most
  two influences per vertex, 50 vertex groups, cheek and brow vertices follow the mouth and brow bones.
* The suit and the helmet use the satin code 0.75 which the shader treats as "paint". Nothing in `game/` writes the `paint` uniform, so no garage paint repaints them today (the same decision as for
  Rhythm Kaur and Zoe Volt); the code was left as authored.
* Expressions (focused, happy, angry, disappointed, one-sided smile, blink) are face-bone tracks inside the clips; the squint is a **scale** track on the eye bones (the engine's handling of
  joint scale tracks was not verified).

## Clips

All 29 clips of the hand-over plus the new `trophy_raise` (180 frames) and `trophy_hold` (90 frames), 30 fps, keys from frame 0, 50 bones (150 channels each), no quaternion sign flips
(`glb_clip_tool.py fix`/`check`: rest difference 0, all loops closed). The frame counts of all one-shot clips equal what `driver_motion.DURATION` and `RESULT_LENGTH` hard-code (victory 104, victory_small
54, victory_stand 111, defeat 80, angry 95, handbrake 38, hit_left/right 24, drift exits 22). `drive_handbrake` and its lever curve are new for Luca (`motion_clips.handbrake` in `racers.json`, the clip
list of `assets/presentation.json`).

Luca's own character in motion (from the hand-over): `garage_idle` with six beats per loop, `stand_idle` in a three-beat groove with a one-sided smile (it contains a finger snap whose thumb bone turns up
to 73 degrees per frame), `victory_stand` with two step-touches, a 360 degree pirouette and an end pose with the right fist up and the left hand on the hip.

The podium clips were built in this integration (the hand-over predates them): from `stand_idle` frame 0 to the last pose of `victory_stand_hold` (right fist up, left hand on the hip), per-bone
quaternion slerp with staggered windows (arm from 3 %, fingers from 55 % of the lift), the right arm chain frozen at its mean pose in the hold so the attached trophy does not swing; the hold is the same pose
plus breathing (the body and face of the 90-frame `victory_stand_hold`). hand.R rises **0.712 m** (the test needs 0.28 m) and ends **0.154 m above the head joint** (needs 0.12 m); the hold
equals the last frame of the lift (difference 0.0), the largest per-frame joint rotation in the lift is 1.2 degrees. `tests/test_show_presentation.py` pins both.

There are **no pedal curves**: the pedals are static parts of the kart body.

## Kart

Five asset kinds, all with the origin on their pivot:

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `italo-disco-kart.glb` (body) | 7,788 | kart frame (ground y = 0, origin between the axles); the 23 meshes of the hand-over are **joined into one mesh** (frame, drop-shaped nose, crescent bumper, pods, rear wing, seat with wings, engine with fins and silver case, chain, exhaust, mounts, truss, static pedals); no wheels, steering rim or lever |
| `italo-disco-kart-wheel-front.glb`, `-rear.glb` | 1,392 / 1,316 | tyre centre, axle X. **Symmetric model for both sides**: the game rotates the same model on both sides without mirroring, so the outer half of rim, spokes, hub and nut (x >= 0) is cut at the axle plane and mirrored to the inner face (winding flipped, 100 % vertex match checked); the symmetric tyre stays whole; the front brake disc moves from x = -0.07 into the centre plane. Front radius 0.247, width 0.246; rear radius 0.26, width 0.328 |
| `italo-disco-kart-steering.glb` | 424 | rim centre, flat, normal +Y; measured rim normal (0, 0.758, -0.652), `tilt` -40.7 degrees (`quat_rotation_x(-40.7)` takes +Y to that normal) |
| `italo-disco-kart-handbrake.glb` | 60 | hinge (-0.36, 0.40, 0.12), lever 0.326 m, rest 24 degrees towards the driver; curve of 38 values to -41.85 degrees (the pull) |

Surface codes of the wheels were checked per part (the Zoe and Jax hand-overs had them swapped): only the front brake disc carries .375 (glows with the wheel heat), rim, spokes and hub are .5, the tyre
is 1.0; the rear wheel has no disc. The body carries one small brushed-steel part with code .375 (84 vertices) that is not a wheel part.

Anchors are in `racers.json` (`italo_disco_kart`): front wheels (+-0.62, 0.247, 0.949), rear wheels (+-0.63, 0.26, -0.949), steering position (0, 0.88, 0.40), lever hinge (-0.36, 0.40, 0.12), seat
(0, 0, 0). No `scale` (1.0), no `body_factory`. The model count of the kart is 7 (body, four wheels, steering, lever). The kart is 1.80 m wide, 3.31 m long with the rear wing and 1.2 m high, wheelbase
1.898 m, the longest of the roster.

The lever's swing direction is **derived from the engine code**, not only inferred: `view.lua` rotates the lever with `quat_rotation_x(rad(angle))`; a negative angle takes the +Y lever to -Z, which is
towards the driver, and the curve is negative for the pull.

## A sixth fixed pair

Luca sits laid back in a bucket seat with the legs forward and the chest against the seat wings; pedals, steering wheel, seat and cockpit were built around that pose (Layout L3 of the hand-over: hip
(0, -0.136, 0.585), thigh 0.41 m, shin 0.43 m, upper arm 0.265 m, forearm 0.21 m). Same rule and data as for the other pairs (`fixed_kart` on `luca_moretti`, `fixed_driver` on `italo_disco_kart`,
`definitions.paired_kart`); `race_entries[8]` in `racers.json` (1-based, slot 08) lists Luca on the Italo Disco Kart (it used the `ironclad` placeholder). The kart is not offered to other drivers and Luca never swaps karts.
See [roster.md](roster.md).

## Repo changes

* Data: `assets/presentation.json` (driver `luca-moretti` with its 29 clips, kart parts `italo-disco-kart*`), `game/content/racers.json` (driver asset with accent Tangerine 0.96 / 0.54 / 0.24, the
  fixed pair, anchors and lever curve, `race_entries[8]`), regenerated data (`./tools/assets data`: driver and kart factories, the five race collections, the show collection and `kart_catalog.lua`).
* UI: `game/ui/presentation/catalog.lua` (Luca is a 3D driver, height 1.822), `tools/asset_import/show_presentation.py` (podium and select actor), `concept.lua`, `concept.atlas`,
  `concept_cutouts.py` and the manifest block `concept_art` (Luca's concept cut-outs are removed: a driver is in exactly one of the 3D catalog or the concept list), the career portraits
  `ui/drivers/luca_moretti.png` and `luca_moretti_head.png` (Cycles, 32 samples, exposure -0.15, colour gamma 2.2 like the other portraits, `stand_idle` at frame 10; the earlier portraits showed a generic anime head with headphones, which
  contradicted the brief).
* Pinned hashes: `presentation/manifest.json` (driver, stand clip, trophy clips, preview bounds, `missing_own_models`), `ui/career-art.json`, registry entry `riff-career-presentation`, `golden-sample.json`.
* Tests: `tests/roster.lua` (a sixth pair; the "driver's own kart" check and the placeholder-pool check now use Leo Cruz), `tests/final_polish.lua` (the human-selection fixture is Leo Cruz),
  `tests/test_show_presentation.py` (eight rig folders, four concept cut-outs).

## Checked

Quick checks only (the owner runs the full validation once when all drivers are in): the Lua quick tests (`roster`, `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`), the whole
Python unit suite (`discover -s tests -p 'test_*.py'` with the QA interpreter `.cache/ui-qa/bin/python` and its Lua library path, 288 tests, OK; the system interpreter lacks `soundfile` and the
Lua audio library, which fails audio tests unrelated to this change), the model-component capacity check of `validate_content` for all five tracks (limit 304, OK, no raise needed),
`art_quality.inspect` on the mesh and the five kart files, `check_driver_clips` on the 29 clips and the two trophy clips, `./tools/defold build`, engine captures on Iron Chorus (grid, race, four
showcase views, the hand brake clip in a loop from three views) and the show-review fixtures `luca-moretti-ceremony` (Luca on the podium lifts the trophy above his head, the hold keeps it there),
`pick-luca_moretti`, `driver-luca_moretti` and `career`. **`./tools/validate` and `./tools/defold smoke` were NOT run.** The engine logs show no animation or resource errors.

## Honest gaps

* Not measured in the engine: hand-to-wheel at full lock (the clips use +34 / +72 / 40 degrees of wheel angle and positive = left like the game's `visual_steer`; the hand-over says the game's wheel angle
  was not compared), fingers against the spokes in drifts, the lever during the pull (the capture phases did not hit the peak), the **scale tracks of the eye bones**, the finger snap of `stand_idle` against
  the engine's blend (72.8 degrees of thumb rotation per frame), the 1.815 m figure next to the other drivers in a field of twelve, GPU cost with twelve drivers (Luca is 18.8k triangles per racer with the
  kart, more than the other new pairs).
* Known weaknesses of the Blender model (hand-over): the frame tube layout was only extended, not rebuilt, and the engine case is simpler than in the hero; face and suit folds are coarser than the hero
  (bumps of 2-5 mm); the hands are low-poly; side IoU of the kart 0.772. In motion: the small finger of the right hand in the standing victory clips (2 edges at 1.26 stretch), one upper-arm edge in the
  drift (0.73), one sash edge in the hand brake clip (1.25), the pelvis touches the seat in `drive_hit` (4 triangle pairs), the hand brake clip touches the frame (12 triangle pairs), the legs bend softly
  instead of kinking when standing.
* The face is small and not readable at race distance (the head is about 20 px); the portraits are the best place to see it.
* Formal sign-off of the references and the owner's rating of the model are open.
