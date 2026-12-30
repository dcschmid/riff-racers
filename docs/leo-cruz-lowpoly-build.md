# Leo Cruz + Latin Pop Kart: first build, true low-poly (2026-11-10)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Ninth fixed driver/kart pair of the true low-poly line after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)),
Tex Rivers ([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)), Rhythm Kaur ([rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)), Zoe Volt
([zoe-volt-lowpoly-rebuild.md](zoe-volt-lowpoly-rebuild.md)), Luca Moretti ([luca-moretti-lowpoly-build.md](luca-moretti-lowpoly-build.md)), Jax Monroe ([jax-monroe-lowpoly-rebuild.md](jax-monroe-lowpoly-rebuild.md))
and Nia Solara ([nia-solara-lowpoly-rebuild.md](nia-solara-lowpoly-rebuild.md)) ([art-style.md](art-style.md)). **Like Luca this is not a replacement:** Leo had no model and no kart in the game before
(slot 09 showed a generic placeholder figure, the UI showed approved concept art, the race entry used the `riff_runner` placeholder kart). He leaves the concept-art list
(`game/ui/presentation/concept.lua`; Sage Chen, Valen Koa and Imani Reed are still in it).
**Nothing here is an approval of the model.** The Blender phase ended on 2026-11-06 without a formal reference sign-off; the modeller's own estimate (not a measurement) was about 70/100 for the
driver and about 70/100 for the kart (target 90 not reached). The integration was asked for with the hand-over pasted on 2026-11-10 (the hand-over itself had said "after all drivers").

## Source

* Blender work file `~/Downloads/Drivers/leo-cruz/blender/leo-cruz-clips-v10.blend` (= `leo-cruz-work.blend`, live MCP session, safe mode); the integration checkpoint with the portrait set-up (hidden
  collection `NPORTRAIT`: two orthographic cameras and three area lights, a `PORTRAIT_preview` material) is `leo-cruz-integrated.blend`, copied as the editable masters
  `assets/blender/drivers/leo-cruz.blend` and `assets/blender/karts/latin-pop-kart.blend` (full snapshots of the one work file, 29 actions on a fake user).
* References (MOSS set, hero seeds 9002 "Disc-Ears" for the driver and 9103 "Ring-Bumper" for the kart, frozen by the owner on 2026-11-06): `assets/blender/references/leo-cruz-lowpoly/`, registered as
  `leo-cruz-lowpoly-*` in `golden-sample.json`; the heroes are the design authority, the front / side / back views fix proportions (the side view is mirrored, the kart top view is rotated by 180 degrees
  and perspective-distorted). Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/leo-cruz/HANDOVER-game-integration.md`, `reports/polish-round-1.md` ... `-8.md`, `reports/clips-2026-11-06.md`.

## Driver

* Mesh: one skinned mesh (`LEO_skin`), **11,116 triangles** (6,181 points, 17,709 vertices after the flat-shading split), one material `Surface`, vertex colour `Color` (alpha = surface code). The nominal
  figure is 1.76 m with the helmet; the skinned `stand_idle` reaches **1.707 m** (knees bend softly, the soles stand on y = 0). The **seated pose is the bind pose** (Defold shows the bind pose after a once
  clip); the standing figure is not exported, standing clips pose the same rig. The export equals the hand-over's `exports/leo-cruz-rigtest.glb` byte for byte.
* Rig: **50 joints**: `root, spine, chest, neck, head`, face `jaw, brow.L/R, lid.L/R, eye.L/R, mouth.L/R`, per arm `clavicle, upper_arm, forearm, hand` and two-bone fingers (`index1/2, middle1/2, ring1/2,
  pinky1/2, thumb1/2`), per leg `thigh, shin, foot, toe`. Like Luca's rig it has no `pelvis` joint. Weights: at most two influences per vertex, summing to 1 (checked on the binary by the modeller), a knee
  cover (`EC_kneecover_L/R`) bridges the thigh and shin tubes.
* The suit and the Jade ear discs use the satin code 0.75 which the shader treats as "paint". Nothing in `game/` writes the `paint` uniform, so no garage paint repaints them today (same decision as
  for Luca, Rhythm Kaur and Zoe Volt); the code was left as authored.
* Expressions (grin, laugh, angry, disappointed, blink) are face-bone tracks inside the clips; the squint is a **scale** track on the eye bones (the engine's handling of joint scale tracks was not verified).
* The mesh is the densest of the new drivers (Luca 6.6k, Nia 8.8k) but still a quarter of the old drivers; the hand-over offered to take about 900 triangles out of the helmet / hair segments and the folds,
  that was **not** done (no automatic decimation).

## Clips

All 29 clips of the hand-over plus the new `trophy_raise` (180 frames) and `trophy_hold` (90 frames), 30 fps, keys from frame 0, 50 bones (150 channels each), no quaternion sign flips
(`glb_clip_tool.py fix`/`check` was run by the modeller on the shipped files; `art_quality.check_driver_clips` passes on all 31). The frame counts of all one-shot clips equal what `driver_motion.DURATION`
and `RESULT_LENGTH` hard-code. `drive_handbrake` and its lever curve are new for this driver (`motion_clips.handbrake` in `racers.json`, the clip list of `assets/presentation.json`).

Leo's character in motion (from the hand-over): `garage_idle` in a 120 BPM groove, `stand_idle` with a Latin hip sway, `victory_stand` with a step-touch, a shimmy, a hop and V-arms, a head turn of 34 degrees
to the opponent and a "what was that?" hand gesture in `drive_angry_*`.

The podium clips were built in this integration (the hand-over predates them): from `stand_idle` frame 0 to the last pose of `victory_stand_hold` (V-arms), per-bone quaternion slerp with staggered windows
(arm from 3 %, fingers from 55 % of the lift), the right arm chain frozen at its mean pose in the hold so the attached trophy does not swing; the hold is the same pose plus breathing. hand.R rises
**0.723 m** (the test needs 0.28 m) and ends **0.199 m above the head joint** (needs 0.12 m); the hold equals the last frame of the lift (difference 4e-10), the largest per-frame joint rotation in
the lift is 1.18 degrees. `tests/test_show_presentation.py` pins both. Both hands are up at the end (the V-arms of the source pose), the trophy sits in the right one.

**Pedals move.** The hand-over's owner decision 6.7 (a) applies: the pedal plates are their own models with the origin on the hinge, and `racers.json` carries the pedal curves of 10 clips
(`pedals.curves`: gas up to 11.7 degrees, start 15.7, drift 5.7, hand brake 7.7, brake up to 13.7, hard brake 21.7, garage 5.7; 16 clips have no angle) sampled in Blender from the same parameters as the
foot IK, so the sole follows the plate (without it the sole sank 5 cm into the plate on gas and 11 cm on a hard brake). The optional `pedals` field of `game/core/racers/view.lua` and
[kart-pedals-and-calipers.md](kart-pedals-and-calipers.md) already existed (Mika Blaze, Kira Pulse).

## Kart

Six asset kinds, all with the origin on their pivot:

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `latin-pop-kart.glb` (body) | 5,228 | kart frame (ground y = 0, origin between the axles); the 18 meshes of the hand-over are **joined into one mesh** (frame, front axle with swivel pins and tie rods, steering column, seat with bead and cushion, roll hoop 1.08 m, two-cylinder engine with clutch and ignition covers, exhaust with brass bells, rear axle with chain, static rear disc brake with caliper, nose block with two cream discs, V stripes and V hood, two jade side boxes); no wheels, steering rim, lever or pedals |
| `latin-pop-kart-wheel-front.glb`, `-wheel-rear.glb` | 756 / 548 | tyre centre, axle X. **Symmetric model for both sides** (see below). Front radius 0.245, width 0.24; rear radius 0.26, width 0.30 |
| `latin-pop-kart-steering.glb` | 256 | rim centre, flat, normal +Y; measured rim normal (0, 0.776, -0.631), `tilt` -39.09 degrees (`quat_rotation_x(-39.09)` takes +Y to that normal) |
| `latin-pop-kart-handbrake.glb` | 60 | hinge (-0.31, 0.34, 0.02), lever 0.37 m, rest 27 degrees away from the driver; curve of 38 values 0 -> -42 -> 0 (the pull towards the driver, direction checked against `view.lua` as for Luca) |
| `latin-pop-kart-pedal.glb` | 32 (x2) | hinge at (+-0.09, 0.186, 0.65), one symmetric model for brake (left, x = +0.09) and gas (right, x = -0.09), rest angle 45 degrees baked in |

**The wheels.** The game spins one wheel model on both sides without mirroring (`view.lua` rotates about X and Y only), but the modeller authored them asymmetric: spokes and a cream cap only on the outer
face, a small brake disc (front only) on the inner face. The build (`build/scratch/art-candidates/leo-new/`, a Python script on the GLBs, no Blender) keeps the tyre, the rim lips and the axle barrel (already
symmetric) and **mirrors the spokes (72 triangles) and the cap (28) to the inner face** (x -> -x, winding flipped, 0 flipped normals); the disc (180 triangles) moves into the centre plane, between the two spoke
plates, and gets the glowing-disc code .375 (it had .5 / 1.0, so it would not have glowed with the wheel heat). The cream cap keeps the satin code 0.75. The rear wheel is the same without a disc.

**No front brake calipers.** The hand-over's two calipers (76 triangles each, `front_calipers` of the existing optional extension) sit on the inner side of the front hub, next to the disc. With one symmetric wheel
the inner face now carries spokes that spin through the (non-spinning) caliper, and the disc is no longer where the caliper wraps it; moving or trimming the caliper would be a change to the modelled part, so they
are **left out** (the hand-over itself said the body is complete without them). Cost: two small parts of the hero kart's front wheels; benefit: two model components less per kart (the budget is tight).

Anchors are in `racers.json` (`latin_pop_kart`): front wheels (+-0.63, 0.245, 0.93) radius 0.245, rear wheels (+-0.64, 0.26, -0.93) radius 0.26, steering position (0, 0.86, 0.36), lever hinge (-0.31, 0.34, 0.02), seat
(0, 0, 0). No `scale` (1.0), no `body_factory`. The model count of the kart is 9 (body, four wheels, steering, lever, two pedals). The kart is 1.88 m wide, 3.23 m long (nose to rear bumper), 1.11 m high
with the roll hoop, wheelbase 1.86 m. It has no rear wing (the owner's hero shows none).

## Colours

The Blender master stores the palette as **linear** floats (Sunset Orange as 0.86 / 0.18 / 0.05) and the hand-over's GLBs carry them unchanged. The game's `riff_stylized.fp` / `lowpoly.fp` use `COLOR_0` raw
(`albedo = var_color.rgb * tint.rgb`), so those values read as a deeper, more saturated orange-red than the hero art (an engine capture on the first import showed a red suit and red helmet discs). By the owner's
decision of 2026-11-10 **the RGB of `COLOR_0` of the driver mesh and all six kart files is converted to sRGB with the exact sRGB transfer function** (`srgb_colors.py` in the candidates folder; alpha, i.e. the surface
code, is untouched; skeleton clips are not affected): the suit becomes #F2672C, the trousers #1F4FD8, the jade side boxes #14B58B, graphite #2A323B, cream #F3E3B8 (palette: #EF743F, #2461B9, #20A88D, #262D35,
#F2E8D5). The master `.blend` keeps the authored linear values; a re-export from it needs the same conversion. The career portraits are Cycles renders of the authored (linear) values with the view transform
Standard and no extra 2.2 gamma node, which is exactly what the 2.2-gamma preview of the other drivers shows for sRGB-encoded values (portrait window 1.091 m, headshot window 0.58 m, exposure -0.15).

## A ninth fixed pair

Leo sits with his legs bent and his arms reaching forward; his limbs are short, so the seat is 0.17 m further forward and the pedals at 45 degrees at (+-0.09, 0.65) against the hero layout (hand-over
"Sitzprobe": arm extension 81 %, leg extension 80 %, a measured seat probe). Pedals, steering wheel, seat and cockpit were built around that pose. Same rule and data as for the other pairs (`fixed_kart`
on `leo_cruz`, `fixed_driver` on `latin_pop_kart`, `definitions.paired_kart`); `race_entries[8]` in `racers.json` (1-based, slot 09) lists Leo on the Latin Pop Kart (it used the `riff_runner` placeholder). The kart is
not offered to other drivers and Leo never swaps karts. See [roster.md](roster.md).

## Repo changes

* Data: `assets/presentation.json` (driver `leo-cruz` with its 29 clips, kart parts `latin-pop-kart*` incl. `-pedal`), `game/content/racers.json` (driver asset with accent Sunset Orange 1.0 / 0.45 / 0.12 = the colour in
  `presentation/palette.lua`, the fixed pair, anchors, lever curve and pedal curves, `race_entries[8]`), regenerated data (`./tools/assets data`: driver and kart factories, the five race collections, the show
  collection and `kart_catalog.lua`).
* UI: `game/ui/presentation/catalog.lua` (Leo is a 3D driver, height 1.707), `tools/asset_import/show_presentation.py` (podium and select actor), `concept.lua`, `concept.atlas`, `concept_cutouts.py` and the
  manifest block `concept_art` (his concept cut-outs are removed: a driver is in exactly one of the 3D catalog or the concept list), the career portraits `ui/drivers/leo_cruz.png` and `leo_cruz_head.png`
  (Cycles, 32 samples with denoising, transparent, preview material from the `Color` attribute, exposure -0.15, `stand_idle` at frame 10, portrait window 1.091 m, headshot window 0.58 m; see "Colours" for the
  gamma; the earlier portraits showed a generic anime head).
* Pinned hashes: `presentation/manifest.json` (driver, stand clip, trophy clips, preview bounds, `missing_own_models`), `ui/career-art.json`, registry entry `riff-career-presentation`, `golden-sample.json`.
* Tests: `tests/roster.lua` (a ninth pair; the "driver's own kart" check and the placeholder-pool check now use Sage Chen), `tests/final_polish.lua` (the human-selection fixture is Sage Chen),
  `tests/test_show_presentation.py` (nine rig folders, three concept cut-outs).

## Checked

Quick checks only (the owner runs the full validation once when all drivers are in): the Lua quick tests (`roster`, `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`, `championship`,
`championship_hub`, `championship_finish`, `race_intro`, `race_intro_shell`, `results_model`), the whole Python unit suite (`discover -s tests -p 'test_*.py'` with the QA interpreter `.cache/ui-qa/bin/python`
and its Lua library path, 288 tests, OK), the model-component capacity check of `validate_content` for all five tracks (limit 304, OK, no raise needed), `art_quality.inspect` on the mesh and the six kart
files, `check_driver_clips` on the 29 clips and the two trophy clips, `./tools/defold build`, engine captures on Iron Chorus (grid, race, the four showcase views, the hand brake clip and the hard-brake clip in a
loop from the side) and the show-review fixtures `leo-cruz-ceremony` (Leo on top of the podium lifts the trophy above his head, the hold keeps it there), `pick-leo_cruz`, `driver-leo_cruz` and `career`.
**`./tools/validate` and `./tools/defold smoke` were NOT run.** The engine logs show no animation or resource errors (the `@render` socket line is in every capture log of this repo). The racing-view
screenshot of the hard-brake capture failed in the `import` shim (the showcase views of the same run were taken).

## Honest gaps

* Not measured in the engine: hand-to-wheel at full lock (the clips use 34 / 72 / 40 degrees of wheel angle, positive = left, and the game's `steering_wheel.max_angle` is 92), the pedal angle against the clip
  cross-fade (the plate leads the foot by a few frames while the engine blends clips, 0.06 to 0.30 s), the lever at the peak of the pull, the scale tracks of the eye bones, GPU cost with twelve drivers (Leo is
  17.7k triangles per racer with the kart).
* Known weaknesses of the Blender model (hand-over): the face is friendly but angular (about 20 px at race distance), the hands are low-poly blocks, the suit has only subtle folds, the kart's side IoU against the
  hero is 0.64 (the hero's roll hoop is higher than the 1.08 m the owner asked for). In motion: `victory_stand` and `drive_angry_*` fold at the wrist and elbow (linear blend skinning, no visible break in the
  modeller's close-ups), the soles penetrated the pedal plates by 2.4-11.2 cm before the pedal animation.
* Colour consistency: Leo's vertex colours are sRGB-encoded (see "Colours" below), the other drivers' are the modeller's linear values read raw by the shader. Leo therefore reads closer to his hero art but also
  lighter and less saturated than the other drivers next to him in a field of twelve; the engine's lighting was not re-tuned for this.
* The calipers are left out (see above). Formal sign-off of the references and the owner's rating of the model are open.
