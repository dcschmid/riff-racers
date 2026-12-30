# Valen Koa + Percussion Kart: first build, true low-poly (2026-11-10)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Eleventh fixed driver/kart pair of the true low-poly line after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)),
Tex Rivers ([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)), Rhythm Kaur ([rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)), Zoe Volt
([zoe-volt-lowpoly-rebuild.md](zoe-volt-lowpoly-rebuild.md)), Luca Moretti ([luca-moretti-lowpoly-build.md](luca-moretti-lowpoly-build.md)), Jax Monroe ([jax-monroe-lowpoly-rebuild.md](jax-monroe-lowpoly-rebuild.md)),
Nia Solara ([nia-solara-lowpoly-rebuild.md](nia-solara-lowpoly-rebuild.md)), Leo Cruz ([leo-cruz-lowpoly-build.md](leo-cruz-lowpoly-build.md)) and Sage Chen ([sage-chen-lowpoly-build.md](sage-chen-lowpoly-build.md))
([art-style.md](art-style.md)). **Like Luca, Leo and Sage this is not a replacement:** Valen had no model and no kart in the game before (slot 11 showed a generic placeholder figure, the UI showed a generic
portrait with orange hair, a braid and headphones around the neck, the race entry used the `road_howler` placeholder kart). Valen leaves the concept-art list (`game/ui/presentation/concept.lua`; only Imani Reed is
still in it). **Nothing here is an approval of the model.** The Blender phase ended on 2026-11-07 without a formal reference sign-off and without anything having been seen in Defold; the modeller's own
estimate (not a measurement) was about 77/100 for the driver (72-82) and about 73/100 for the kart (68-78), target 90 not reached. The integration was asked for with the hand-over pasted on 2026-11-10 (the
hand-over itself had said "after all drivers").

## Source

* Blender work file `~/Downloads/Drivers/valen-koa/blender/valen-koa-clips-v1.blend` (live MCP session, safe mode); the integration checkpoint with the portrait set-up (hidden collection `NPORTRAIT`: two
  orthographic cameras and three area lights, a `PORTRAIT_preview` material) is `valen-koa-integrated.blend`, copied as the editable masters `assets/blender/drivers/valen-koa.blend` and
  `assets/blender/karts/percussion-kart.blend` (full snapshots of the one work file, 29 actions on a fake user). The fallback `valen-koa-d4-pre-skin-r3.blend` (kart 9,236 instead of 11,304 triangles) was
  **not** used; see "Triangle budget".
* References (MOSS set, hero seeds 11202 "Anvil" for the driver and 11304 "Terrace Tail" for the kart, frozen by the owner after the second hero round on 2026-11-06): `assets/blender/references/valen-koa-lowpoly/`,
  registered as `valen-koa-lowpoly-*` in `golden-sample.json`; the heroes are the design authority, the front / side / back views fix proportions (the character side view is mirrored; the kart front, back and top
  views are perspective views). Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/valen-koa/HANDOVER-game-integration.md` (2026-11-07), `reports/rig-und-clips-details.md`, `reports/clip-table.md`,
  `reports/polish-runde1-2026-11-07.md`. The 45 shipped files match `exports/MANIFEST.sha256` (checked at the start of this integration).

## Driver

* Mesh: one skinned mesh (`VALEN_skin`), **7,804 triangles** (5,152 points, 14,998 vertices after the flat-shading split), one material `Surface`, vertex colour `Color` (alpha = surface code), 41 parts merged.
  The nominal figure is 1.80 m with the helmet (about 5.4 heads, the hero's grid); the skinned `stand_idle` reaches **1.784 m**, the soles on y = 0. The **seated pose is the bind pose** (Defold shows the bind
  pose after a once clip); standing clips pose the same rig. The export is the hand-over's `exports/valen-koa-rigtest.glb` with the colours converted to sRGB (see "Colours"); positions, normals, joints and
  weights are unchanged.
* Rig: **50 joints**, the same names and hierarchy as Luca, Jax, Leo and Sage: `root, spine, chest, neck, head`, face `jaw, brow.L/R, lid.L/R, eye.L/R, mouth.L/R`, per arm `clavicle, upper_arm, forearm, hand` and
  two-bone fingers, per leg `thigh, shin, foot, toe`; no `pelvis` joint. At most two influences per vertex, weights sum to 1; the modeller checked the binary on the day of hand-over (50 of 50 joints used).
* The suit, helmet shell and seat shell use the satin code 0.75 which the shader treats as "paint". Nothing in `game/` writes the `paint` uniform (same decision as for Luca, Rhythm Kaur, Zoe Volt, Leo and
  Sage); the codes were left as authored.
* Expressions (anger = steep V brows, disappointment = raised inner brows, focus = lowered brows, joy = narrowed eyes) are face-bone tracks inside the clips at gain 2.2; the game has no expression system and
  the engine's handling of joint scale tracks on the eye and lid bones was not verified. The neutral face keeps the hero's heavy brows.
* Owner-visible decisions of the modeller beyond the hero (from the hand-over, not re-decided here): male reading, **visible ears** (the brief asked for them, the hero's helmet hides them), five-finger
  gloves with two phalanges each, a hollow faceted helmet, copper plates as a few flat angle plates, a stair-step rectangular wave on thigh and shin, a back plate smaller than the chest plate; the shoulder
  plates, elbow and knee balls are protection at the joints (the balls are not in the hero and are hardly visible at kart size).

## Clips

All 29 clips of the hand-over plus the new `trophy_raise` (180 frames) and `trophy_hold` (90 frames), 30 fps, keys from frame 0, 50 bones (150 channels each), no quaternion sign flips (`glb_clip_tool.py
fix`/`check` was run by the modeller on the shipped files; `art_quality.check_driver_clips` passes on all 31 in this repository). The frame counts of all one-shot clips equal what `driver_motion.DURATION`
and `RESULT_LENGTH` hard-code. `drive_handbrake` and its lever curve are new for this driver (`motion_clips.handbrake` in `racers.json`, the clip list of `assets/presentation.json`).

Valen's character in motion (from the hand-over): calm, powerful, grounded and rhythmic. `victory` is a double shoulder jerk and the right fist beside the head with a pump, `victory_stand` a rhythmic
two-step (right, then left) with opening arms, `defeat` a short disappointment and then composure, `drive_angry_*` a short shoulder tension, a side glance and a brief head shake. The gestures were only seen as
stills by the modeller; their readability at the game camera's size (the kart is 155-227 px wide) is **not checked**.

The podium clips were built in this integration (the hand-over predates them): from `stand_idle` frame 0 to the last pose of the hold, per-bone quaternion slerp with staggered windows (arm from 3 %, fingers
from 55 % of the lift). **Valen's standing victory does not lift a hand** (its right hand ends 0.45 m below the head joint: the arms open sideways), so, as for Sage, the right arm chain was re-aimed: the
upper arm points to (-0.40, 0.88, 0.20) and the forearm to (-0.15, 0.95, 0.25) (world directions, a raised fist on the right side), the arm bones take the minimal rotation about the new directions, and the arm
is frozen at that pose in the hold so the attached trophy does not swing; the hold is the same pose plus the breathing of `victory_stand_hold` (frames 0-89). hand.R rises **1.046 m** (the test needs 0.28 m)
and ends **0.410 m above the head joint** (needs 0.12 m); the hold's last frame equals the last frame of the lift (hand difference 0.0, smallest quaternion |dot| 0.99999995), the hold's first and last frame
close the loop to a smallest |dot| of 0.99994, and the largest per-frame joint rotation in the lift is 1.14 degrees (the hold's largest is 2.04 degrees, from the source hold's own motion). The hand swings out
to about 0.8 m beside the body in the middle of the lift. `tests/test_show_presentation.py` pins the lift. Only the right hand is up.

**Pedals move.** The pedal plates are their own models with the origin on the hinge, and `racers.json` carries the pedal curves of **9** clips (`pedals.curves`: gas up to 12 degrees, start 14, drift and drift
exits 6, brake 14, hard brake 22, garage 3; 20 clips have no angle) sampled in Blender from the same parameters as the foot IK, so the sole follows the plate. The optional `pedals` field of
`game/core/racers/view.lua` and [kart-pedals-and-calipers.md](kart-pedals-and-calipers.md) already existed (the hand-over's remark that the game does not know pedal animation is out of date).

## Kart

Six asset kinds, all with the origin on their pivot:

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `percussion-kart.glb` (body) | 5,740 | kart frame (ground y = 0, origin between the axles); the 18 meshes of the hand-over are **joined into one mesh**: frame, floor lattice lowered in front of the pedals, front axle with swivel pins and tie rods, steering column, bucket seat with rolls, rear frame with lip and stepped tail tower, engine (crankcase, finned cylinder, clutch cover, chain of links), exhaust, rear axle with chain and a static rear disc brake, hood with cover plate, nose block, wing with cheeks, four stacked side pieces per side, mounts, pedal blocks, roll hoop |
| `percussion-kart-wheel-front.glb`, `-wheel-rear.glb` | 1,800 / 1,644 | tyre centre, axle X. **Symmetric model for both sides** (see below). Front radius 0.23, width 0.19; rear radius 0.262, width 0.345; twelve crossed bronze spokes |
| `percussion-kart-steering.glb` | 280 | rim centre, flat, normal +Y; `tilt` -30 degrees (the hand-over's value: the rim normal leans 30 degrees from +Y towards the driver, `quat_rotation_x(-30)`), diameter 0.375 m |
| `percussion-kart-handbrake.glb` | 60 | hinge (-0.54, 0.40, -0.06), lever 0.358 m, **rest tilted 36.6 degrees away from the driver** (measured on the file; the hand-over text said 10 degrees); curve of 38 values 0 -> -42 -> 0 (Leo's file, identical for all karts: the pull towards the driver) |
| `percussion-kart-pedal.glb` | 60 (x2) | hinge at (+-0.15, 0.25, 0.58), one symmetric model for brake (left, x = +0.15) and gas (right, x = -0.15), rest angle 45 degrees baked in |

**The wheels.** The game spins one wheel model on both sides without mirroring (`view.lua` rotates about X and Y only), but the modeller authored them asymmetric: twelve crossed spokes, six nuts and a cap only
on the outer face, a brake disc (front only) with a hub flange on the inner face. The build (`build/scratch/art-candidates/valen-new/`, a Python script on the GLBs, no Blender) keeps the tyre, the rim ring
and the axle barrel (already symmetric) and **mirrors the outer-face parts** (spokes, nuts, cap: 472 triangles per wheel) to the inner face (x -> -x, winding flipped); the disc (128 triangles) and its
flange (28) move into the centre plane, between the two spoke plates, and the disc gets the glowing-disc code .375 (it had .5, so it would not have glowed with the wheel heat). The rear wheel is the same
without a disc. The mirrored spokes are why the wheels grow from 1,328 / 1,172 triangles in the hand-over to 1,800 / 1,644.

**No front brake calipers.** The hand-over's two calipers (52 triangles each, the optional `front_calipers` extension) sit on the inner side of the front hub over the disc. With one symmetric wheel the inner
face carries spokes that spin through the (non-spinning) caliper and the disc is no longer where the caliper wraps it; moving or trimming the caliper would be a change to the modelled part, so they are
**left out** (same decision as for Leo and Sage).

Anchors are in `racers.json` (`percussion_kart`): front wheels (+-0.6076, 0.23, 1.019) radius 0.23, rear wheels (+-0.6746, 0.262, -1.019) radius 0.262, steering position (0, 0.85, 0.44), lever hinge
(-0.54, 0.40, -0.06), seat (0, 0, 0), `audio_profile` `riff_runner` like every new kart (renamed `standard` on 2026-11-10). No `scale` (1.0), no `body_factory`. The model count of the kart is 9 (body, four wheels, steering, lever, two
pedals). **The kart is 1.72 m wide, 3.48 m long, 1.31 m high with the roll hoop, wheelbase 2.038 m, track 1.215 m in front and 1.35 m behind**: narrower than the other new karts (1.84-2.10 m) and longer than
every other kart (3.1-3.3 m). It was left at scale 1.0 because a uniform scale would also move the cockpit against the driver's seated pose; the hand-over names scaling or shortening the wheelbase as the
alternative (decision 6.2 there). The front wheels turn about their centre as for every kart (the hand-over's swivel-pin positions at x = +-0.52 are not used).

## Colours

The Blender master stores the palette as **linear** floats and the hand-over's GLBs carry them unchanged. The game's shaders use `COLOR_0` raw, so those values would read much darker and more saturated than
the hero art. Following the owner's decision for Leo (2026-11-10) **the RGB of `COLOR_0` of the driver mesh and all six kart files is converted to sRGB with the exact sRGB transfer function**
(`srgb_colors.py`; alpha, i.e. the surface code, is untouched; skeleton clips are not affected). The converted values land on the hero palette: Deep Turquoise #0E8A8C (the hand-over's #247D80 was
calibrated on the hero and reads a little lighter), Volcanic Charcoal #232728, Burnt Amber #B0580F / #C46A1C / #B8651F, Stone #C0B396, Copper #B2794D (the most frequent driver colours). The master `.blend`
keeps the authored linear values; a re-export from it needs the same conversion. The career portraits are Cycles renders of the authored (linear) values with the view transform Standard and no extra 2.2
gamma node (portrait window 1.28 m, headshot window 0.66 m, exposure -0.15, `stand_idle` frame 0).

## An eleventh fixed pair

Valen sits with bent legs and arms reaching forward (hand-over "Sitzprobe": arm extension 82 %, leg extension 86 %, torso 16 degrees back; hub at (0, 0.85, 0.44) in glTF metres, pedals at (+-0.15, 0.25, 0.58)).
Pedals, steering wheel, seat and cockpit were built around that pose, and the clips are authored against **this kart's** cockpit. Same rule and data as for the other pairs (`fixed_kart` on `valen_koa`,
`fixed_driver` on `percussion_kart`, `definitions.paired_kart`); `race_entries[10]` in `racers.json` (1-based, slot 11) lists Valen on the Percussion Kart (it used `road_howler`). The kart is not offered
to other drivers and Valen never swaps karts. See [roster.md](roster.md). The kart ID `percussion_kart` and its display name "Percussion Kart" were the hand-over's proposal and are free in the game
(`world_fusion_kart` would have been too close to `dance_fusion_kart`).

## Triangle budget

The hand-over's racer was 19,108 triangles (skin 7,804 + kart 11,304), above the 13-16k of the earlier drivers. In this integration the kart is **13,088 triangles** (body 5,740, wheels 2 x 1,800 + 2 x 1,644,
steering 280, lever 60, pedals 2 x 60; the symmetric wheels add about 1,900, the dropped calipers remove 104), so a racer is **20,892 triangles**, the densest of the new drivers (Sage 19.5k). The hand-over offers
`valen-koa-d4-pre-skin-r3.blend` (kart 9,236 before the chain links, seat rolls, new rims, swivel knuckles, tail ribs, blade nose and wide seat) as the cheap way back and recommends measuring twelve racers on the
iGPU first. This integration uses the delivered `clips-v1` as exported (no automatic decimation) and leaves the decision to that measurement, which has **not** been made (see "Honest gaps"). The model-component
capacity check of `validate_content` passes for all five tracks (limit 304, unchanged).

## Repo changes

* Data: `assets/presentation.json` (driver `valen-koa` with its 29 clips, kart parts `percussion-kart*` incl. `-pedal`), `game/content/racers.json` (driver asset with accent 0.86 / 0.52 / 0.26 = the colour
  in `presentation/palette.lua`, the fixed pair, anchors, lever curve and pedal curves, `race_entries[10]`), regenerated data (`./tools/assets data`: driver and kart factories, the five race collections, the
  show collection and `kart_catalog.lua`).
* UI: `game/ui/presentation/catalog.lua` (Valen is a 3D driver, height 1.784), `tools/asset_import/show_presentation.py` (podium and select actor), `concept.lua`, `concept.atlas`, `concept_cutouts.py` and the
  manifest block `concept_art` (his concept cut-outs are removed: a driver is in exactly one of the 3D catalog or the concept list), the career portraits `ui/drivers/valen_koa.png` and `valen_koa_head.png`
  (Cycles, 32 samples with denoising, transparent, preview material from the `Color` attribute, exposure -0.15; the earlier portraits showed a generic head, and `career-art.json` listed Ella Rune's mesh as
  their source).
* Pinned hashes: `presentation/manifest.json` (driver, stand clip, trophy clips, preview bounds, `missing_own_models`), `ui/career-art.json`, registry entry `riff-career-presentation`, `golden-sample.json`.
* Tests: `tests/roster.lua` (an eleventh pair; the "driver's own kart" check and the placeholder-pool check now use Imani Reed), `tests/final_polish.lua` (the human-selection fixture is Imani Reed),
  `tests/test_show_presentation.py` (eleven rig folders, one concept cut-out).

## Checked

Quick checks only (the owner runs the full validation once when all drivers are in):

* Lua quick tests: `roster` (1,815 assertions), `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`, `championship`, `race_intro`, `results_model`: all PASS.
* Python unit suite (`discover -s tests`, QA interpreter `.cache/ui-qa/bin/python` and its Lua library path): **288 tests, OK** (190 s).
* Model-component capacity of `validate_content` for all five tracks at the real limit 304: OK, no raise needed. `art_quality.inspect` on the mesh and the six kart files, `check_driver_clips` on the 29
  clips and the two trophy clips: OK. `./tools/defold build`: OK.
* Engine captures on Iron Chorus (`build/evidence/art-benchmark/valen-1`: grid, race and the four showcase views; `valen-drive_handbrake`, `valen-drive_brake_hard`: the racing view and the front and side
  showcase, one frame each; **with `--config factory.max_count=256` on the command line, see the next section**): Valen sits in the bucket seat with the hands on the wheel and the feet on the pedals, both wheel
  models look symmetric with the bronze spokes, the engine logs show no error. The two clip captures show a single frame each, not the peak of the pull (the lever is not visible in them).
* Show-review fixtures `valen-koa-ceremony` (Valen on top of the podium lifts the trophy above the head, the hold keeps it there), `pick-valen_koa`, `driver-valen_koa` (new portrait, "Percussion Kart") and
  `career`: 4 PASS (`build/evidence/show-valen`).
* Numbers from the shipped files (not from the engine): in `drive_handbrake` the right hand follows the lever grip at a constant **0.061 m** from frame 9 to 28 with the repository's lever convention
  (rotation about X, negative = towards the driver, hinge (-0.54, 0.40, -0.06), the grip centre of the lever model, 36.6 degrees rest tilt) and returns to the wheel.

**`./tools/validate`, `./tools/defold smoke` and `input-smoke` were NOT run.**

## Engine factory limit: found while checking, not fixed

The first capture hung. The engine log says `ERROR:GAMESYS: Factory could not be created since the buffer is full (128). Increase the 'factory.max_count' value in game.project`. `game.project` has no
`[factory]` section, so Defold's default of 128 applies. Counting the factory components per collection (every own-kart driver adds seven: driver, kart, four wheel/steering/lever parts and the pedal):

| Collection | Sage's commit (7b2961f) | with Valen |
| --- | ---: | ---: |
| `main.collection` (Iron Chorus) | 126 | **133** |
| `race_razorline_riot` | 134 | 141 |
| `race_cathedral_of_ash` / `race_frostfire_run` | 136 | 143 |
| `race_machine_reign` | 139 | 146 |

So Valen pushes the default track over the limit, **and the other four tracks were already over it at Sage's commit**: a control capture of Sage's own build on `razorline_riot` fails with the same error
(and the capture times out). Nothing in the quick checks catches this (the model capacity check counts `[model] max_count`, not factories); the full `validate`/`smoke` would. The captures above were
therefore run with the limit raised on the command line only (`--config factory.max_count=256`); **`game.project` was not changed** (project rule: ask first). The proposed fix is a `[factory]` section with
`max_count = 256` (the largest collection needs 146 with Valen and would need about 153 with a twelfth own-kart driver). Until that is applied, a build of this branch cannot start Iron Chorus. **Applied in the Imani Reed commit** (`[factory] max_count = 256` together with `[model] max_count = 320`, owner go-ahead 2026-11-10; see [imani-reed-lowpoly-build.md](imani-reed-lowpoly-build.md)).

## Honest gaps

* Not measured in the engine: hand-to-wheel at full lock (the clips use 34 / 72 / 40 degrees of wheel angle and the game's `steering_wheel.max_angle` is 92, taken over from Leo and not re-derived), the pedal
  angle against the clip cross-fade, the lever at the peak of the pull, the scale tracks of the eye and lid bones, GPU cost with twelve drivers (Valen is 20.9k triangles per racer with the kart).
* Known weaknesses of the Blender model (hand-over): the face is low-poly (the hero's face is painted), the seat lacks the forward shoulder cheeks of the hero, the tail tower is more angular than the hero's,
  the tubes are twelve-sided rather than round, the rims are simple spokes, the hands have no single finger joints, the suit has no folds. In motion: `drive_handbrake` and `drive_*_hard` stretch glove edges
  (21 and 17 edges outside 0.75-1.25 of their length), `drive_handbrake` has 14 arm-seat contact pairs, the hard-steering wrist bends up to about 58 degrees and the fist slides on the rim up to about 36 degrees,
  `stand_idle` stands with 1 cm bent knees and is not exactly the hero pose (silhouette IoU 0.84 / 0.68 / 0.77).
* The kart is 3.48 m long (every other kart 3.1-3.3 m) and 1.72 m wide (narrower than the other new karts).
* Colour consistency: Valen's vertex colours are sRGB-encoded (see "Colours"), the older drivers' are the modeller's linear values read raw by the shader; Valen therefore reads closer to the hero art but also
  lighter and less saturated than the older drivers next to them in a field of twelve; the engine's lighting was not re-tuned for this (same note as for Leo and Sage).
* The calipers are left out (see above). The podium lift raises the arm from the side; the trophy's fit in the hand was checked in numbers and one show-review fixture only. Formal sign-off of the references and the
  owner's rating of the model are open.
