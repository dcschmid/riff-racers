# Sage Chen + Lo-fi Kart: first build, true low-poly (2026-11-10)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Tenth fixed driver/kart pair of the true low-poly line after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)),
Tex Rivers ([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)), Rhythm Kaur ([rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)), Zoe Volt
([zoe-volt-lowpoly-rebuild.md](zoe-volt-lowpoly-rebuild.md)), Luca Moretti ([luca-moretti-lowpoly-build.md](luca-moretti-lowpoly-build.md)), Jax Monroe ([jax-monroe-lowpoly-rebuild.md](jax-monroe-lowpoly-rebuild.md)),
Nia Solara ([nia-solara-lowpoly-rebuild.md](nia-solara-lowpoly-rebuild.md)) and Leo Cruz ([leo-cruz-lowpoly-build.md](leo-cruz-lowpoly-build.md)) ([art-style.md](art-style.md)). **Like Luca and Leo this is not a
replacement:** Sage had no model and no kart in the game before (slot 10 showed a generic placeholder figure, the UI showed a generic portrait with headphones around the neck, the race entry used the `ironclad`
placeholder kart). Sage leaves the concept-art list (`game/ui/presentation/concept.lua`; Valen Koa and Imani Reed are still in it).
**Nothing here is an approval of the model.** The Blender phase ended on 2026-11-06 without a formal reference sign-off; the modeller's own estimate (not a measurement) was about 71/100 for the driver
(66-76) and about 68/100 for the kart (63-73), target 90 not reached. The integration was asked for with the hand-over pasted on 2026-11-10 (the hand-over itself had said "after all drivers").

## Source

* Blender work file `~/Downloads/Drivers/sage-chen/blender/sage-chen-clips-v9.blend` (= `sage-chen-work.blend`, live MCP session, safe mode); the integration checkpoint with the portrait set-up (hidden
  collection `NPORTRAIT`: two orthographic cameras and three area lights, a `PORTRAIT_preview` material) is `sage-chen-integrated.blend`, copied as the editable masters
  `assets/blender/drivers/sage-chen.blend` and `assets/blender/karts/lofi-kart.blend` (full snapshots of the one work file, 29 actions on a fake user). The fallback `sage-chen-clips-v8.blend` (no neck bulge, no
  suit folds, 10,174 skin triangles) was **not** used; see "Triangle budget".
* References (MOSS set, hero seeds 10001 "Pebble" for the driver and 10101 "Pebble-Nose" for the kart, frozen by the owner on 2026-11-06): `assets/blender/references/sage-chen-lowpoly/`, registered as
  `sage-chen-lowpoly-*` in `golden-sample.json`; the heroes are the design authority, the front / side / back views fix proportions (the side view is mirrored; the kart front view is a perspective
  view). Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/sage-chen/HANDOVER-game-integration.md`, `reports/runde9-nackenwulst-falten-2026-11-06.md` ... `driver-report`, `reports/clips-2026-11-06.md`.

## Driver

* Mesh: one skinned mesh (`SAGE_skin`), **11,126 triangles** (5,922 points, 20,714 vertices after the flat-shading split), one material `Surface`, vertex colour `Color` (alpha = surface code), 43 parts
  (`EC_*`) merged. The nominal figure is 1.80 m with the helmet (6.5 heads); the skinned `stand_idle` reaches **1.733 m**, the soles on y = 0. The **seated pose is the bind pose** (Defold shows the bind
  pose after a once clip); the standing figure is not exported, standing clips pose the same rig. The export is the hand-over's `exports/sage-chen-rigtest.glb` with the colours converted to sRGB
  (see "Colours"); positions, normals, joints and weights are unchanged.
* Rig: **50 joints**, the same names and hierarchy as Luca, Jax and Leo: `root, spine, chest, neck, head`, face `jaw, brow.L/R, lid.L/R, eye.L/R, mouth.L/R`, per arm `clavicle, upper_arm, forearm, hand` and
  two-bone fingers (`index1/2, middle1/2, ring1/2, pinky1/2, thumb1/2`), per leg `thigh, shin, foot, toe`; no `pelvis` joint. Weights: at most two influences per vertex, summing to 1; the modeller checked
  the binary on the day of hand-over (50 of 50 joints used).
* The suit, the helmet shell and the seat shell use the satin code 0.75 which the shader treats as "paint". Nothing in `game/` writes the `paint` uniform, so no garage paint repaints them today (same
  decision as for Luca, Rhythm Kaur, Zoe Volt and Leo); the codes were left as authored.
* Expressions (blink, brows, a quiet smile, a sober side glance, a disappointed brow) are face-bone tracks inside the clips; the engine's handling of joint scale tracks on the eye and lid bones was not verified.
* The ears are covered by the helmet shell as in the hero (owner decision of 2026-11-06; the brief had asked for visible ears), the hands are five-finger gloves with two phalanges each (the hero draws mittens),
  there are no headphones (the earlier generic UI portrait showed some).

## Clips

All 29 clips of the hand-over plus the new `trophy_raise` (180 frames) and `trophy_hold` (90 frames), 30 fps, keys from frame 0, 50 bones (150 channels each), no quaternion sign flips
(`glb_clip_tool.py fix`/`check` was run by the modeller on the shipped files; `art_quality.check_driver_clips` passes on all 31 in this repository). The frame counts of all one-shot clips equal what
`driver_motion.DURATION` and `RESULT_LENGTH` hard-code. `drive_handbrake` and its lever curve are new for this driver (`motion_clips.handbrake` in `racers.json`, the clip list of `assets/presentation.json`).

Sage's character in motion (from the hand-over): economical driving (`drive_idle` body +-0.5-1.2 degrees, head +-3 degrees), `drive_angry_*` a sober side glance with disappointed brows and a controlled
head shake, `victory` a quiet smile and a small fist, `victory_stand` a short side step and a gentle arm impulse with a calm end pose, `defeat` a calm exhale, sinking shoulders and a composed nod. The gestures
are deliberately small; their readability at the game camera's size (the kart is 155-227 px wide) is **not checked**.

The podium clips were built in this integration (the hand-over predates them): from `stand_idle` frame 0 to the last pose of `victory_stand_hold`, per-bone quaternion slerp with staggered windows (arm from
3 %, fingers from 55 % of the lift). **Unlike the other drivers the standing victory of Sage does not lift a hand** (its right hand ends 0.45 m below the head joint, by design), so the right arm chain was
re-aimed instead: the upper arm points to (-0.40, 0.88, 0.20) and the forearm to (-0.15, 0.95, 0.25) (world directions, a relaxed V on the right side, elbow slightly bent), the arm bones keep their minimal
rotation about the new directions, and the arm is frozen at that pose in the hold so the attached trophy does not swing; the hold is the same pose plus the breathing of `victory_stand_hold`. hand.R rises
**0.848 m** (the test needs 0.28 m) and ends **0.294 m above the head joint** (needs 0.12 m); the hold's last frame equals the last frame of the lift (hand difference 0.0, smallest quaternion |dot| 0.99999995),
the hold's first and last frame close the loop to a smallest |dot| of 0.99998, and the largest per-frame joint rotation in the lift is 1.19 degrees. The hand swings out to about 0.6 m beside the body at the
middle of the lift (an arm raised sideways); the hand path was checked in numbers (it stays outside the torso) and in the show-review capture. `tests/test_show_presentation.py` pins the lift. Only the right hand is up; the left arm stays at the side.

**Pedals move.** The hand-over's owner decision (a) applies: the pedal plates are their own models with the origin on the hinge, and `racers.json` carries the pedal curves of **9** clips (`pedals.curves`: gas up to
12 degrees, start 14, drift and drift exits 6, brake 14, hard brake 22, garage 3; 20 clips have no angle) sampled in Blender from the same parameters as the foot IK, so the sole follows the plate. The optional `pedals`
field of `game/core/racers/view.lua` and [kart-pedals-and-calipers.md](kart-pedals-and-calipers.md) already existed.

## Kart

Six asset kinds, all with the origin on their pivot:

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `lofi-kart.glb` (body) | 3,696 | kart frame (ground y = 0, origin between the axles); the 16 meshes of the hand-over are **joined into one mesh**: frame, floor lowered in front of the pedals, front axle with swivel pins and tie rods, steering column, shell seat, rear frame with lip, engine (ink crankcase, silver finned cylinder, clutch cover), exhaust, rear axle with chain and a static rear disc brake, Sage hood with deck plate, nose block, wing with cheeks, four stacked side pieces per side, brackets, pedal hinge blocks, roll hoop |
| `lofi-kart-wheel-front.glb`, `-wheel-rear.glb` | 1,248 / 1,092 | tyre centre, axle X. **Symmetric model for both sides** (see below). Front radius 0.26, width 0.31; rear radius 0.292, width 0.42; ten spokes, round 24-segment tyres |
| `lofi-kart-steering.glb` | 344 | rim centre, flat, normal +Y; `tilt` -51.1 degrees (the hand-over's value: the rim normal leans 51.1 degrees from +Y towards the driver, `quat_rotation_x(-51.1)`) |
| `lofi-kart-handbrake.glb` | 60 | hinge (-0.45, 0.36, -0.12), lever 0.41 m, rest tilted away from the driver; curve of 38 values 0 -> -42 -> 0 (Leo's file, identical for all karts: the pull towards the driver) |
| `lofi-kart-pedal.glb` | 60 (x2) | hinge at (+-0.14, 0.25, 0.58), one symmetric model for brake (left, x = +0.14) and gas (right, x = -0.14), rest angle 45 degrees baked in |

**The wheels.** The game spins one wheel model on both sides without mirroring (`view.lua` rotates about X and Y only), but the modeller authored them asymmetric: ten spokes and a cap only on the outer face,
a brake disc (front only) with a hub flange on the inner face. The build (`build/scratch/art-candidates/sage-new/`, a Python script on the GLBs, no Blender) keeps the tyre, the rim lips and the axle barrel (already
symmetric) and **mirrors the spokes (120 triangles) and the cap (28) to the inner face** (x -> -x, winding flipped); the disc (128 triangles) and its flange (28) move into the centre plane, between the two spoke
plates, and the disc gets the glowing-disc code .375 (it had .5, so it would not have glowed with the wheel heat). The sand rim lips and spokes keep the satin code 0.75. The rear wheel is the same without a disc.

**No front brake calipers.** The hand-over's two calipers (52 triangles each, `front_calipers` of the existing optional extension) sit on the inner side of the front hub over the disc. With one symmetric wheel
the inner face now carries spokes that spin through the (non-spinning) caliper, and the disc is no longer where the caliper wraps it; moving or trimming the caliper would be a change to the modelled part, so they
are **left out** (same decision as for Leo; the hand-over said the body is complete without them). Cost: two small parts of the hero kart's front wheels; benefit: two model components less per kart.

Anchors are in `racers.json` (`lofi_kart`): front wheels (+-0.79, 0.26, 0.9715) radius 0.26, rear wheels (+-0.84, 0.292, -0.9715) radius 0.292, steering position (0, 0.88, 0.25), lever hinge (-0.45, 0.36, -0.12), seat
(0, 0, 0). No `scale` (1.0), no `body_factory`. The model count of the kart is 9 (body, four wheels, steering, lever, two pedals). **The kart is 2.10 m wide, 3.13 m long, 1.09 m high with the roll hoop,
wheelbase 1.943 m, track 1.58 m in front and 1.68 m behind**: wider than the other new karts (1.84-1.88 m) and a little shorter than the old ones (3.2-3.3 m). It was left at scale 1.0 because a uniform scale
would also move the cockpit against the driver's seated pose; the hand-over offers narrower pods as the alternative. It has no rear wing (the owner's hero shows none), the front wing is wide and flat
(the hero's deeper seat and wing cheeks were not taken over: the seat back leans 15 degrees against about 31 degrees in the hero, because Sage's short limbs would not reach).

## Colours

The Blender master stores the palette as **linear** floats and the hand-over's GLBs carry them unchanged. The game's `riff_stylized.fp` / `lowpoly.fp` use `COLOR_0` raw (`albedo = var_color.rgb * tint.rgb`), so those
values would read much darker and more saturated than the hero art (Muted Sage as a dark forest green). Following the owner's decision for Leo (2026-11-10) **the RGB of `COLOR_0` of the driver mesh and all six
kart files is converted to sRGB with the exact sRGB transfer function** (`srgb_colors.py`; alpha, i.e. the surface code, is untouched; skeleton clips are not affected). The converted values reproduce the palette
hex codes exactly: Ink #293139, Slate Blue #4C617A, Muted Sage #779A8A, Soft Sand #DDD3BF, Dusk Lavender #948AAE (the five most frequent driver colours; the kart is 40 % Slate Blue). The master `.blend` keeps
the authored linear values; a re-export from it needs the same conversion. The career portraits are Cycles renders of the authored (linear) values with the view transform Standard and no extra 2.2 gamma node,
which is what the 2.2-gamma preview of the other drivers shows for sRGB-encoded values (portrait window 1.115 m, headshot window 0.46 m, exposure -0.15).

## A tenth fixed pair

Sage sits with bent legs and arms reaching forward; the limbs are short (arms 0.255 + 0.205 m, legs 0.391 + 0.455 m), so against the hero layout the seat is 0.145 m further forward, the wheel hub sits at
(0, 0.88, 0.25) Ø 0.32 and the pedals at (+-0.14, 0.25, 0.58) (hand-over "Sitzprobe": arm extension 79 %, leg extension 71 % seated; the hero layout would have needed 133 % / 102 %). Pedals, steering wheel,
seat and cockpit were built around that pose, and the clips are authored against **this kart's** cockpit. Same rule and data as for the other pairs (`fixed_kart` on `sage_chen`, `fixed_driver` on
`lofi_kart`, `definitions.paired_kart`); `race_entries[9]` in `racers.json` (1-based, slot 10) lists Sage on the Lo-fi Kart (it used the `ironclad` placeholder). The kart is not offered to other drivers and Sage
never swaps karts. See [roster.md](roster.md). The kart ID `lofi_kart` and its display name "Lo-fi Kart" were the hand-over's proposal and are free in the game.

## Triangle budget

Sage is the densest of the new drivers: 11,126 skin triangles against the hand-over's own orientation of 6,000-10,000 and 19,538 per racer with the kart (Leo 17.7k). The ring-shaped suit folds and the neck bulge
of the last modelling round cost about 950 skin triangles for little visible gain at kart size; the hand-over offers `clips-v8` (10,174 skin triangles) as a cheap fallback. This integration uses the delivered
`clips-v9` as it was exported (no automatic decimation) and leaves the decision to a measurement with twelve drivers on the target machine, which has not been made (see "Honest gaps"). The model-component
capacity check of `validate_content` passes for all five tracks (limit 304, unchanged).

## Repo changes

* Data: `assets/presentation.json` (driver `sage-chen` with its 29 clips, kart parts `lofi-kart*` incl. `-pedal`), `game/content/racers.json` (driver asset with accent 0.45 / 0.68 / 0.62 = the colour in
  `presentation/palette.lua`, the fixed pair, anchors, lever curve and pedal curves, `race_entries[9]`), regenerated data (`./tools/assets data`: driver and kart factories, the five race collections, the show
  collection and `kart_catalog.lua`).
* UI: `game/ui/presentation/catalog.lua` (Sage is a 3D driver, height 1.733), `tools/asset_import/show_presentation.py` (podium and select actor), `concept.lua`, `concept.atlas`, `concept_cutouts.py` and the
  manifest block `concept_art` (his concept cut-outs are removed: a driver is in exactly one of the 3D catalog or the concept list), the career portraits `ui/drivers/sage_chen.png` and `sage_chen_head.png`
  (Cycles, 32 samples with denoising, transparent, preview material from the `Color` attribute, exposure -0.15, `stand_idle` at frame 10, portrait window 1.115 m, headshot window 0.46 m; the earlier portraits
  showed a generic head with headphones, and `career-art.json` listed Miles Groove's mesh as their source).
* Pinned hashes: `presentation/manifest.json` (driver, stand clip, trophy clips, preview bounds, `missing_own_models`), `ui/career-art.json`, registry entry `riff-career-presentation`, `golden-sample.json`.
* Tests: `tests/roster.lua` (a tenth pair; the "driver's own kart" check and the placeholder-pool check now use Valen Koa), `tests/final_polish.lua` (the human-selection fixture is Valen Koa),
  `tests/test_show_presentation.py` (ten rig folders, two concept cut-outs), `tests/test_presentation.py` (the capacity check uses the real `[model] max_count` from `game.project`, see "Checked").

## Checked

Quick checks only (the owner runs the full validation once when all drivers are in):

* Lua quick tests: `roster` (1,810 assertions), `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`, `championship`, `championship_hub`, `championship_finish`, `race_intro`,
  `race_intro_shell`, `results_model`: all PASS.
* Python unit suite (`discover -s tests -p 'test_*.py'`, QA interpreter `.cache/ui-qa/bin/python` and its Lua library path): 288 tests, **two failures on the first run**, both in `tests/test_presentation.py`
  (`configured model component capacity exceeded`). Cause: the test called `validate_content` with the function's built-in default limit of 256 instead of the real `[model] max_count` (304) that `validate.py`
  and the five-track check use; Sage's race entry moves from `ironclad` (6 components) to the Lo-fi Kart (10), which grows the field by 4 and outgrows 256 (every further own-kart driver would do the same).
  The test now reads the limit from `game.project`. After that change `test_presentation`, `test_show_presentation` and `test_career_art` were re-run (22 tests, OK); the **whole suite was not run a
  second time** (the other 286 tests passed in the first run and are not touched by the change).
* Model-component capacity of `validate_content` for all five tracks at the real limit 304: OK, no raise needed. `art_quality.inspect` on the mesh and the six kart files, `check_driver_clips` on the 29 clips and
  the two trophy clips: OK. `./tools/defold build`: OK.
* Engine captures on Iron Chorus (`build/evidence/art-benchmark/sage-1`: grid, race and the four showcase views; `sage-drive_handbrake`, `sage-drive_brake_hard`: the racing view and the side showcase, one frame
  each): Sage sits in the cockpit with the hands on the wheel and the feet on the pedals, both wheel models look symmetric, the engine logs show only the `@render` socket line that every capture log of this
  repository has.
* Show-review fixtures `sage-chen-ceremony` (Sage on top of the podium lifts the trophy above the head, the hold keeps it there), `pick-sage_chen`, `driver-sage_chen` (new portrait, "Lo-fi Kart") and
  `career`: 4 PASS (`build/evidence/show-sage`).
* Numbers from the shipped files (not from the engine): in `drive_handbrake` the right hand follows the lever grip at a constant 0.075 m from frame 9 to 28 with the repository's lever convention (rotation
  about X, negative = towards the driver, hinge (-0.45, 0.36, -0.12), the grip centre of the lever model) and returns to the wheel; in the steering clips both hands stay 2.7-4.5 cm from the rim plane at
  the shipped tilt -51.1 degrees and position, at 0.13-0.22 m from the rim centre, which confirms position and tilt. The largest per-frame rotation of `drive_handbrake` is 29.5 degrees (the grip and the return).

**`./tools/validate`, `./tools/defold smoke` and `input-smoke` were NOT run.**

## Honest gaps

* Not measured in the engine: hand-to-wheel at full lock (the clips use 34 / 72 / 40 degrees of wheel angle, positive = left, and the game's `steering_wheel.max_angle` is 92), the pedal angle against the clip
  cross-fade, the lever at the peak of the pull, the scale tracks of the eye and lid bones, the **hand brake clip** (its right hand makes the largest rotation step of all clips, 29.5 degrees per frame at the grip
  and the return, and the arm is almost straight, extension 0.88; the hand-over only looked at stills and this integration at one engine frame plus the hand-to-lever numbers above, so a visible jerk in motion is
  unchecked; a smoother variant costs 17 more arm/seat contact pairs), GPU cost with twelve drivers (Sage is 19.5k triangles per racer
  with the kart).
* Known weaknesses of the Blender model (hand-over): the face is chunky (the gaze is only indicated), the suit folds are only gathering rings, the hands are low-poly gloves, the seat is flat compared with the
  hero, the kart's side panels are plates. In motion: `drive_handbrake` and `victory*` stretch the glove edges (up to 11 edges outside 0.75-1.25 of their length), `drive_brake_hard` has 6 contact pairs between
  the driver and the frame, the arm touches the seat in `drive_handbrake` (59 pairs, about 14 mm deep) and `victory` (14 pairs).
* The podium lift raises the arm from the side; the trophy's fit in the hand and the arm path were seen in one show-review fixture only, not frame by frame and not by the owner.
* Colour consistency: Sage's vertex colours are sRGB-encoded (see "Colours"), the older drivers' are the modeller's linear values read raw by the shader. Sage therefore reads closer to the hero art but also
  lighter and less saturated than the older drivers next to them in a field of twelve; the engine's lighting was not re-tuned for this (same note as for Leo).
* In the podium and select scenes the light parts of the suit and helmet read pale (lavender / near white) under the show lighting; the portrait renders are closer to the hero palette.
* The calipers are left out (see above). Formal sign-off of the references and the owner's rating of the model are open.
