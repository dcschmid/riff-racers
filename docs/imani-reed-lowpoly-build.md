# Imani Reed + Neo Soul Kart: first build, true low-poly (2026-11-10)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Twelfth and last fixed driver/kart pair of the true low-poly line after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)),
Tex Rivers ([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)), Rhythm Kaur ([rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)), Zoe Volt
([zoe-volt-lowpoly-rebuild.md](zoe-volt-lowpoly-rebuild.md)), Luca Moretti ([luca-moretti-lowpoly-build.md](luca-moretti-lowpoly-build.md)), Jax Monroe ([jax-monroe-lowpoly-rebuild.md](jax-monroe-lowpoly-rebuild.md)),
Nia Solara ([nia-solara-lowpoly-rebuild.md](nia-solara-lowpoly-rebuild.md)), Leo Cruz ([leo-cruz-lowpoly-build.md](leo-cruz-lowpoly-build.md)), Sage Chen ([sage-chen-lowpoly-build.md](sage-chen-lowpoly-build.md)) and Valen Koa
([valen-koa-lowpoly-build.md](valen-koa-lowpoly-build.md)) ([art-style.md](art-style.md)). **Like Luca, Leo, Sage and Valen this is not a replacement:** Imani had no model and no kart in the game before (slot 12 showed a
generic placeholder figure, the UI showed a generic portrait that looked like Kira's, the race entry used the `road_howler` placeholder kart). With this pair **all twelve drivers have their own model and kart**; no official
driver shows a placeholder figure any more (the placeholder pool is still resolved by `definitions.asset_id` for a driver without an asset, and the old karts stay registered for the garage).
**Nothing here is an approval of the model.** The Blender phase ended on 2026-11-07 ("schaut gut aus. wir schließen die Fahrer und Karts nun ab") without a formal reference sign-off and without anything having been seen in
Defold; the modeller's own estimate (not a measurement) was about 74/100 for the driver and about 74/100 for the kart, target 90 not reached. The integration was asked for on 2026-11-10 ("dann machen wir den letzten
Fahrer-Kart-Paarung"; the hand-over itself had said "after all drivers").

## Source

* Blender work file `~/Downloads/Drivers/imani-reed/blender/imani-reed-clips-v1.blend` (live MCP session, safe mode); the integration checkpoint with the portrait set-up (hidden collection `NPORTRAIT`: two orthographic
  cameras and three area lights, a `PORTRAIT_preview` material) is `imani-reed-integrated.blend`, copied as the editable masters `assets/blender/drivers/imani-reed.blend` and `assets/blender/karts/neo-soul-kart.blend`
  (full snapshots of the one work file, 29 actions on a fake user).
* References (MOSS set, hero seeds 12001 "Halo" for the driver and 12103 "Fin" for the kart, frozen by the owner on 2026-11-07): `assets/blender/references/imani-reed-lowpoly/`, registered as `imani-reed-lowpoly-*` in
  `golden-sample.json`; the heroes are the design authority, the front / side / back views fix proportions (the character side view is mirrored; the kart front, back and top views are perspective views). Formal
  reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/imani-reed/HANDOVER-game-integration.md` (2026-11-07), `reports/clip-table.md`, `reports/fahrer-durchgang-1-2026-11-07.md`,
  `reports/kart-durchgang-1-2026-11-07.md`. The 43 shipped files match `exports/MANIFEST.sha256` (checked at the start of this integration).

## Driver

* Mesh: one skinned mesh (`IMANI_skin`), **10,600 triangles** (5,835 points, 23,314 vertices after the flat-shading split), one material `Surface`, vertex colour `Color` (alpha = surface code), 34 parts merged (head
  1,362, **hair cloud 3,924**, gloves 496 each). The figure is 1.745 m to the helmet edge; the skinned `stand_idle` reaches **1.893 m with the hair cloud**, the soles on y = 0 (the preview framing uses 1.893). The **seated
  pose is the bind pose** (Defold shows the bind pose after a once clip); standing clips pose the same rig. The export is the hand-over's `exports/imani-reed-rigtest.glb` with the colours converted to sRGB (see "Colours");
  positions, normals, joints and weights are unchanged.
* Rig: **50 joints**, the same names and hierarchy as Luca, Jax, Leo, Sage and Valen (`root, spine, chest, neck, head`, face `jaw, brow.L/R, lid.L/R, eye.L/R, mouth.L/R`, per arm `clavicle, upper_arm, forearm, hand` and
  two-bone fingers, per leg `thigh, shin, foot, toe`; no `pelvis`). At most two influences per vertex, weights sum to 1. **The hands are open in the bind pose** (slightly curved); a fist or a grip exists only in the clip
  tracks of the finger bones. Whether the game's skeleton loader plays finger tracks unchanged is shown by the engine captures below (the fists on the wheel look closed), not verified bone by bone.
* The suit, helmet shell and seat use the satin code 0.75 which the shader treats as "paint"; nothing in `game/` writes the `paint` uniform (same decision as for the other new drivers); the codes were left as authored.
* Expressions are face-bone tracks inside the clips (gain 2.6); the game has no expression system and the engine's handling of joint scale tracks on the eye and lid bones was not verified.
* Decisions of the modeller beyond the hero (from the hand-over, not re-decided here): hero look instead of the palette bible's hex codes, a round open-face helmet with the ears covered, **no rear fin** (the hero draws none),
  the hair as a rigid cloud on the head bone (about 190 curl balls and 76 spiral hooks, 3.9k triangles), the head 2.5 cm in front of the torso, 5.6 heads instead of 6.5, **50 bones kept** (60 would have broken the other
  eleven drivers' contract).

## Clips

All 29 clips of the hand-over plus the new `trophy_raise` (180 frames) and `trophy_hold` (90 frames), 30 fps, keys from frame 0, 50 bones (150 channels each), no quaternion sign flips; `art_quality.check_driver_clips`
passes on all 31 in this repository. The frame counts of all one-shot clips equal what `driver_motion.DURATION` and `RESULT_LENGTH` hard-code. `drive_handbrake` and its lever curve are new for this driver
(`motion_clips.handbrake` in `racers.json`, the clip list of `assets/presentation.json`).

Imani in motion (from the hand-over): the gestures are subtle (expressions at gain 2.6); the largest rotation step of all clips is `drive_handbrake` with 17.55 degrees per frame (upper arm right, frame 10), then
`drive_brake_hard` 11.3, `victory_small` 10.2 and the drift exits 10.0; `drive_handbrake` has 109 arm/glove-seat pairs (the right seat cheek, depth up to 1.3 cm), `drive_brake_hard` 14 frame pairs, the drift exits 62 seat
pairs; two or three jaw edges stretch in the drifts and in `victory_stand`. Their readability at the game camera's size (the kart is 155-227 px wide) is **not checked**.

The podium clips were built in this integration (the hand-over predates them): from `stand_idle` frame 0 to the last pose of `victory_stand_hold`, per-bone quaternion slerp with staggered windows (arm from 3 %, fingers
from 55 % of the lift). **Imani's standing victory does not lift a hand** (its right hand ends 0.40 m below the head joint), so, as for Sage and Valen, the right arm chain was re-aimed: the upper arm points to
(-0.40, 0.88, 0.20) and the forearm to (-0.15, 0.95, 0.25) (world directions, a raised fist on the right side), the arm bones take the minimal rotation about the new directions and the arm is frozen at that pose in
the hold so the attached trophy does not swing; the hold is the same pose plus the breathing of `victory_stand_hold`. hand.R rises **0.841 m** (the test needs 0.28 m) and ends **0.298 m above the head joint** (needs
0.12 m); the hold's last frame equals the last frame of the lift (hand difference 0.0, smallest quaternion |dot| 0.99999994), the hold's first and last frame close the loop to a smallest |dot| of 0.99999, and the largest
per-frame joint rotation is 1.27 degrees in the lift and 0.62 in the hold. `tests/test_show_presentation.py` pins the lift. Only the right hand is up.

**Pedals move.** The pedal plates are their own models with the origin on the hinge, and `racers.json` carries the pedal curves of **9** clips (`pedals.curves`: gas up to 12 degrees, start 14, drift and drift exits 6, brake 14,
hard brake 19, garage 3; 20 clips have no angle) sampled in Blender from the same parameters as the foot IK, so the sole follows the plate. The optional `pedals` field of `game/core/racers/view.lua` and
[kart-pedals-and-calipers.md](kart-pedals-and-calipers.md) already existed.

## Kart

Six asset kinds, all with the origin on their pivot:

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `neo-soul-kart.glb` (body) | 4,722 | kart frame (ground y = 0, origin between the axles); the 12 meshes of the hand-over are **joined into one mesh**: frame, axle with chain, column, engine, exhaust, front block, horn-shaped nose, wing, two side pods, seat, handbrake mount; no tail fin |
| `neo-soul-kart-wheel-front.glb`, `-wheel-rear.glb` | 900 / 900 | tyre centre, axle X. **Symmetric model for both sides** (see below). Front radius 0.25, width 0.27; rear radius 0.2775, width 0.40; 14 spokes |
| `neo-soul-kart-steering.glb` | 280 | rim centre, flat, normal +Y; `tilt` -26.64 degrees (the rim normal leans 26.64 degrees from +Y towards the driver, `quat_rotation_x(-26.64)`), diameter 0.373 m |
| `neo-soul-kart-handbrake.glb` | 60 | hinge (-0.345, 0.22, -0.17), lever 0.395 m, rest tilted 7.4 degrees away from the driver; curve of 38 values 0 -> -42 -> 0 (identical for all karts: the pull towards the driver) |
| `neo-soul-kart-pedal.glb` | 32 (x2) | hinge at (+-0.13, 0.14, 0.50), one symmetric model for brake (left, x = +0.13) and gas (right, x = -0.13), rest angle 40 degrees baked in |

**The wheels.** The game spins one wheel model on both sides without mirroring, but the modeller authored them with spokes, a hub cap and a nut stem only on the outer face. The build
(`build/scratch/art-candidates/imani-new/`, a Python script on the GLBs, no Blender) keeps the tyre, the rim ring and the axle barrel (already symmetric) and **mirrors the outer-face parts** (14 spokes and the cap, 196
triangles per wheel) to the inner face (x -> -x, winding flipped); the wheels grow from 704 to 900 triangles each. **There is no brake disc**: the hand-over modelled none, so no wheel part carries the glowing-disc code
.375 (the tyre smoke, locking wheels and the other wheel effects do not depend on it; the glow of a hot disc is simply missing for this kart).

**No front brake calipers** (none were modelled: there are no discs).

Anchors are in `racers.json` (`neo_soul_kart`): front wheels (+-0.692, 0.25, 0.987) radius 0.25, rear wheels (+-0.72, 0.2775, -0.987) radius 0.2775, steering position (0, 0.778, 0.195), lever hinge
(-0.345, 0.22, -0.17), seat (0, 0, 0), `audio_profile` `riff_runner` like every new kart (renamed `standard` on 2026-11-10). No `scale` (1.0), no `body_factory`. The model count of the kart is 9 (body, four wheels, steering, lever, two pedals).
**The kart is 3.204 m long, 1.84 m wide, 0.885 m high, wheelbase 1.974 m, track 1.384 m in front and 1.44 m behind**; practically the size of the game's earlier karts. The front wheels turn about their centre as for
every kart (the hand-over's swivel-pin positions at x = +-0.52 are not used).

## Colours

The Blender master stores the palette as **linear** floats and the hand-over's GLBs carry them unchanged. The game's shaders use `COLOR_0` raw, so **the RGB of `COLOR_0` of the driver mesh and all six kart files is
converted to sRGB with the exact sRGB transfer function** (`srgb_colors.py`; alpha, i.e. the surface code, is untouched; skeleton clips are not affected), the owner's decision for Leo of 2026-11-10 applied to the
later drivers. The converted values reproduce the hero palette the modeller chose (open question 3 of the hand-over: hero look or the palette bible's hex codes; the delivered hero look was kept): Deep Green #0E5F3F,
Plum #55257A, Cream #EFE2BE, Warm Gold #D6AC38, Night #1A1C22 / #0B0C12. The master `.blend` keeps the authored linear values; a re-export from it needs the same conversion. The career portraits are Cycles renders of the
authored (linear) values with the view transform Standard and no extra 2.2 gamma node (portrait window 1.15 m, headshot window 0.74 m, exposure -0.15, `stand_idle` frame 0).

## A twelfth fixed pair

Imani sits with bent legs and reaching arms; the hand-over moved the seat 0.15 m forward and the wheel 0.136 m back against the hero kart (the hero's arms of 0.446 m would have been 1.5 times overstretched), the backrest
leans 14 / 18 / 22 degrees (pelvis / spine / chest), arms 0.81 and legs 0.90 extended, the hub at (0, 0.778, 0.195) and the pedals at (+-0.13, 0.14, 0.50). The clips are authored against **this kart's** cockpit. Same rule
and data as for the other pairs (`fixed_kart` on `imani_reed`, `fixed_driver` on `neo_soul_kart`, `definitions.paired_kart`); `race_entries[11]` in `racers.json` (1-based, slot 12) lists Imani on the Neo Soul Kart (it
used `road_howler`). The kart is not offered to other drivers and Imani never swaps karts. See [roster.md](roster.md). The kart ID `neo_soul_kart` and its display name "Neo Soul Kart" were the hand-over's proposal
and are free in the game.

## Triangle budget

The hand-over's racer was 18,542 triangles (skin 10,600 + kart 7,942). In this integration the kart is **8,726 triangles** (body 4,722, wheels 4 x 900, steering 280, lever 60, pedals 2 x 32; the symmetric wheels add
about 800), so a racer is **19,326 triangles** (Valen 20.9k, Sage 19.5k). This integration uses the delivered `clips-v1` as exported (no automatic decimation); the 3.9k-triangle hair cloud is the obvious place if the
twelve-racer GPU measurement (not made, see "Honest gaps") asks for savings.

## Project limits (`game.project`) raised with the owner's go-ahead

* **`[model] max_count` 304 -> 320.** With this pair `frostfire_run` needs at least 306 model components in `presentation_assets.validate_content` (iron chorus 284, razorline riot 304, cathedral of ash 297, machine
  reign 292); 320 leaves 14 spare. The owner approved the raise on 2026-11-10.
* **New `[factory] max_count = 256`** (Defold's default is 128). Found while integrating Valen: every own-kart driver adds seven factory components per collection (driver, kart, four wheel/steering/lever parts, the
  pedal), `main.collection` (Iron Chorus) had 126 at Sage's commit, 133 with Valen and 140 with Imani; the four race collections already exceeded 128 before Valen (134-139) and have 148-153 now. Over the limit the
  engine logs `Factory could not be created since the buffer is full (128)` and the race does not start (a control capture of Sage's own build on `razorline_riot` failed the same way). The quick checks cannot see it (the
  capacity check counts model components only); the full `validate`/`smoke` would. The owner approved the new section on 2026-11-10. See [valen-koa-lowpoly-build.md](valen-koa-lowpoly-build.md).

## Repo changes

* Data: `assets/presentation.json` (driver `imani-reed` with its 29 clips, kart parts `neo-soul-kart*` incl. `-pedal`), `game/content/racers.json` (driver asset with accent 0.58 / 0.22 / 0.72 = the colour in
  `presentation/palette.lua`, the fixed pair, anchors, lever curve and pedal curves, `race_entries[11]`), regenerated data (`./tools/assets data`), `game.project` (see above).
* UI: `game/ui/presentation/catalog.lua` (Imani is a 3D driver, height 1.893), `tools/asset_import/show_presentation.py` (podium and select actor), `concept.lua` (now empty: **no driver is shown from concept art any
  more**), the career portraits `ui/drivers/imani_reed.png` and `imani_reed_head.png` (Cycles, 32 samples with denoising, transparent, preview material from the `Color` attribute). **The concept cut-outs
  (`presentation/concept/imani_reed*.png`), `concept.atlas`, `concept_cutouts.py` and the manifest block `concept_art` are kept** as an unused fallback: the championship UI's concept-art paths (`shell.gui` texture
  `concept_art`, standees in the hub, driver select, finish and ceremony) are dormant but still reference the atlas, and `missing_own_models` in the manifest is now empty.
* Pinned hashes: `presentation/manifest.json` (driver, stand clip, trophy clips, preview bounds, `missing_own_models`), `ui/career-art.json`, registry entry `riff-career-presentation`, `golden-sample.json`.
* Tests: no free driver is left for the old fixtures. `tests/roster.lua` (a twelfth pair; "all twelve have their own model"; the placeholder pool is checked through `definitions.asset_id` on a synthetic driver; the
  "own kart asset" check now shows that a fixed pair keeps its kart), `tests/final_polish.lua` (the human selection of Imani ends in her fixed kart), `tests/championship_hub.lua` (every driver claims its registered kart),
  `tests/racers_view.lua` (the "other kart" is the old Ironclad because no race entry drives a kart without its own wheel any more; the borrowed placeholder driver falls back to the last slot),
  `tests/test_show_presentation.py` (twelve rig folders).

## Checked

Quick checks only (the owner runs the full validation once when all drivers are in):

* Lua quick tests: `roster` (1,821 assertions), `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`, `championship`, `championship_hub`, `championship_finish`, `race_intro`, `results_model`, `race_polish`,
  `audio`: all PASS (`racers_view` and `championship_hub` needed fixture changes, see "Repo changes").
* Python unit suite (`discover -s tests`, QA interpreter `.cache/ui-qa/bin/python` and its Lua library path): **288 tests, OK** (194 s).
* Model-component capacity of `validate_content` for all five tracks: **fails at the old limit 304** (`frostfire_run` needs 306), OK at 320 (see "Project limits"). `art_quality.inspect` on the mesh and the six kart files,
  `check_driver_clips` on the 29 clips and the two trophy clips: OK. `./tools/defold build`: OK.
* Engine captures on Iron Chorus **without any command-line override** (`build/evidence/art-benchmark/imani-1`: grid, race and the four showcase views; `imani-drive_handbrake`, `imani-drive_brake_hard`: the racing view
  and the front and side showcase, one frame each): Imani sits in the kart with the hands on the wheel and the feet on the pedals, both wheel models look symmetric with the gold spokes, the race starts and the engine logs
  show no `Factory could not be created` error. The two clip captures show a single frame each, not the peak of the pull.
* Show-review fixtures `imani-reed-ceremony` (Imani on top of the podium lifts the trophy above the head, the hold keeps it there), `pick-imani_reed`, `driver-imani_reed` (new portrait, "Neo Soul Kart") and `career`:
  4 PASS (`build/evidence/show-imani`).
* Numbers from the shipped files (not from the engine): in `drive_handbrake` the right hand follows the lever grip at a constant **0.076 m** from frame 9 to 28 with the repository's lever convention (rotation about X,
  negative = towards the driver, hinge (-0.345, 0.22, -0.17), the grip centre of the lever model) and returns to the wheel.

**`./tools/validate`, `./tools/defold smoke` and `input-smoke` were NOT run.**

## Honest gaps

* Not measured in the engine: hand-to-wheel at full lock (the clips use 34 / 72 / 40 degrees of wheel angle and the game's `steering_wheel.max_angle` is 92), the pedal angle against the clip cross-fade, the lever at
  the peak of the pull, the scale tracks of the eye and lid bones, GPU cost with twelve drivers (Imani is 19.3k triangles per racer with the kart).
* Known weaknesses of the Blender model (hand-over): the face is round and soft with painted gradients but flat shaded and far from the hero's soft painted face; the hair cloud is curl balls with spiral hooks, not
  continuous curls; the torso's S-curve is weaker than the hero's; the hands have two bones per finger and are open in the bind; the nose of the kart is a horn (the hero's is higher and sharper), the side pods are
  angular, the seat is shallower than the hero's, tubes are 8 / 12-sided, the chain is hardly visible. In motion: the 109 arm-seat pairs in `drive_handbrake` (up to 1.3 cm), the 17.55 degree step of that clip, the seat
  contact in the drift exits (62 pairs), 14 frame pairs in `drive_brake_hard`, subtle expressions, 2-3 stretched jaw edges in drifts and `victory_stand`.
* The kart has no brake discs and no front calipers, so nothing glows on its wheels.
* Colour consistency: Imani's vertex colours are sRGB-encoded (see "Colours"), the older drivers' are the modeller's linear values read raw by the shader; Imani therefore reads closer to the hero art but also lighter
  and less saturated than the older drivers next to them in a field of twelve; the engine's lighting was not re-tuned for this (same note as for Leo, Sage and Valen).
* The podium lift raises the arm from the side; the trophy's fit in the hand was checked in numbers and one show-review fixture only. Formal sign-off of the references and the owner's rating of the model are open.
