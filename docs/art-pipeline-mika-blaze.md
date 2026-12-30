# Mika Blaze + Hard Rock Kart: production state

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Binding workflow: [3d-asset-pipeline.md](3d-asset-pipeline.md). Art authority: [art-style.md](art-style.md).
Earlier history: [mika-blaze-golden-sample.md](mika-blaze-golden-sample.md), [mika-blaze-premium-rebuild.md](mika-blaze-premium-rebuild.md).

**Status 2026-10-23: `MODELING`.** Driver: two modelling passes done (second pass: legs, boots, shoulders and the face re-measured against the references), own estimate about 80/100 after a fifth pass (neck, eyes, nose, mouth, teeth, ear pads, helmet gloss, orthographic overlay checks; target 90 not reached; reaching 90 is a joint call with the owner). Owner decision 2026-10-23: finish the driver first, kart afterwards.
Kart: still the rejected blockout (`FAIL`), not touched in this pass. No rig, no animation, no export, no Defold work
was done; the shipped files under `assets/blender` and `assets/processed` are unchanged and still hold the earlier
blockout export (see [Working tree](#working-tree)). Nothing here is `APPROVED`; the owner has not reviewed it.

## References used

All under `assets/blender/references/mika-blaze-hardrock/` (copies of `~/Pictures/AI-Generated/drivers/mika-blaze/`,
registered as `mika-blaze-hardrock-*` in `assets/blender/references/golden-sample.json`): `character-hero`, `-front`,
`-side`, `-back` (repaired), `-three-quarter`; `kart-hero`, `-front`, `-side`, `-back` (repaired), `-top`; `design-spec.json`.
Hero and three-quarter define identity and style; front/side/back define proportions. The original frozen back views were not used.

## Reference conflicts and decisions

| Conflict | Decision |
| --- | --- |
| Visor: hero shows none, three-quarter a dark band across the brow, side a smoked bill that projects forward | Short smoked band on the helmet brow with a 3 cm lip; hero stays the identity source |
| The views disagree by several cm (AI art, not orthographic) | Front/three-quarter A-pose is the build pose; hero's hip-on-hand pose is not modelled |
| Dark silver `#7F858C` reads white under the project shading when used as albedo | Steel parts use a darker vertex albedo (about 0.24 to 0.29) that lights up to mid grey |
| Back reference shows tan patches at the elbows and red shoulder panels; no other view does | Not modelled yet; listed as open |
| Pauldron: hero angular layered plates, side view a smooth dome | Faceted dome with crest plus two lamellae |

## Method (Blender 5.2.2 LTS, MCP for Blender 2.1.9, safe mode on)

Everything was modelled in the live session through `execute_blender_code`; nothing was saved as script files.
Work file `build/scratch/mika-hr/mika-hardrock-work.blend` (git-ignored), collection `MIKA2`, character standing, feet at z=0, facing -Y, 1.81 m.
Checkpoints in `build/scratch/checkpoints/`: `mika-hardrock-rescue-v3-start.blend` (before this pass), `mika-hardrock-rescue-v3.blend` (after).
Material contract unchanged: one material `Surface`, corner colour attribute `Color`, RGB palette, alpha = surface response
(0 emissive, .25 hair, .5 metal, .625 skin, .75 satin, 1 matte).

| Area | What changed |
| --- | --- |
| C2 head | Old head had a pointed centre ridge (about 23 deg per side) with hard seam edges, which caused a hard light/dark split down the face. Rebuilt as a superellipsoid with a dense face grid and relief for brow, sockets, nose bridge, cheekbones, lips and chin (2.2k tris). Eyes with iris/pupil/glint/lash line, brows, a faceted nose mesh, a grin with two tooth rows and lips, sideburns. Face parts are placed with `Object.ray_cast` so they sit on the surface |
| C2 helmet | Parametric shell with wall thickness, face window, light trim on the open edges, brown lining on the inside of the cheek flaps, red ridge that follows the shell, brow band, oval ear cups with padding ring and gold bolt. Old wire rim `R_rim` and block visor removed |
| C3 upper body | Torso and measured panels kept (the torso already tapers: waist +-0.160 at z=1.15, chest +-0.236 at z=1.40). New pauldrons, back spine stripe and gold trim lines projected onto the torso |
| C4 arms/hands | Lofted sleeves on the old centre line (biceps, elbow, forearm), faceted elbow guards, flared gauntlets with steel plates, fists with fingers, thumb and knuckle plate |
| C5 lower body | Boots rebuilt in the measured foot frame (feet turned out about 32 deg): sole with overhang, tapering upper, steel toe cap, shaft, cuff, buckle. Knee pads rebuilt as domed octagons with rivets. Trousers untouched |

Triangles in `MIKA2`: 8,613 after the first pass (head+face 2,701, helmet 1,416, arms/hands/pauldrons 1,328, boots 720,
torso/panels 1,892, legs 556), 10,205 after the second pass (the helmet shell was rebuilt on a finer 40x16 grid so the face window is
a rounded arch; legs are lofted), 11,782 after the third pass (smooth nose mesh, ear pads, helmet panel faces). The earlier rescue state was 11,650. The advisory range in the art docs is not a quota.

## Second pass: face landmark measurement

The face still did not fit after pass one. A coordinate grid over the hero crop and over the Blender render gave landmark positions
normalised to the distance visor edge (0) to chin (1). Pass one had the features too low, the eyes about half as wide as the hero's,
and the face too narrow:

| Landmark | Hero | Pass one | Pass two target (z, m) |
| --- | --- | --- | --- |
| Brow | 0.04 | 0.10 | 1.662 (tucked under the visor) |
| Eye centre | 0.135 | 0.245 | 1.641, eye width about 40 percent of face width |
| Nose tip | 0.44 | 0.57 | 1.600 |
| Mouth centre / corners | 0.65 / 0.58 | 0.72 | 1.560 / 1.578, mouth width about 75 percent of face width, deep U |
| Face width / height | about 1.0 | 0.85 | face as wide as tall, steep V jaw (half widths 0.085, 0.077, 0.063, 0.045, 0.020 at z 1.603, 1.572, 1.541, 1.526, 1.507) |

Skin was measured on the hero (lit about 0.90/0.68/0.47, shade about 0.66/0.47/0.34) and the QA render lights have shadows switched off
(`LGT_key`, `LGT_fill`), otherwise the visor shadow made the face look brown. The collar was shortened so the chin and neck are visible.
The helmet window is cut by azimuth angle, not by face centroid, which removed the stair-step edge of the cheek flaps.

## Third pass (owner list: face, ear pads, boot sole, helmet panels, elbow patches)

- **Boots:** sole half width at the ball 0.107 (was 0.089), overhang 0.022, sole 0.044 thick, upper 10 percent wider, shaft and cuff 5 to 8 percent wider.
- **Ear pads:** the first attempt (pads facing the head) was seen edge-on from the front. Pads and their black rim are now tilted 50 degrees
  towards the front like the hero's cups: round brown ovals with a dark rim (`B_cheek_*`, `B_cupring_*`).
- **Helmet panels:** 33 panels (azimuth bands x height bands) with hard edges between panels, a per-panel brightness offset and a specular streak;
  outer faces are detected geometrically (normal against radial direction), not by colour.
- **Back:** tan elbow patches on the back of both sleeves, taken from the back reference although no other view shows them (owner asked for them).
- **Face:** relief for cheekbones, smile muscle and nasolabial folds; the nose is now a smooth lofted bump (10 rows x 9 columns) instead of
  faceted planes, with soft nostril shading; asymmetric smirk (mouth tilt of 5.5 mm so the corner on image-right is higher, that cheek
  bulges more, that eye narrows by 14 percent and that brow sits lower).

## Fourth pass: why face and helmet still did not fit (scale error)

Passes two and three converted hero pixels to metres with 3.08 mm/px, a value taken from my own model's face height. The body-derived
scale is **2.459 mm/px** (front blueprint: figure 735 px = 1.807 m). It is confirmed by the helmet: 108 px x 2.459 mm = 0.266 m against the
model's 0.272 m shell, and by the spec's 6.5 heads. With the right scale the hero face (visor edge to chin 52 px, width about 55 px) is
**0.128 x 0.136 m**; the model's face was 0.160 x 0.168 m, about 25 percent too large inside the helmet.

Fixes: face and all face parts scaled to 80 percent in width and height about the visor edge (visor edge z 1.656, chin 1.528, depth 92 percent),
visor band moved down 12 mm, outer ear discs moved 7.5 mm inwards (the hero silhouette has no protruding cups: half width 0.133 m),
ear pads rebuilt from the measured brown region (z 1.555 to 1.658, 0.043 m wide, tilted 50 degrees to the front), mouth rebuilt on the
scaled surface (width 0.101 m, teeth band z 1.574 to 1.555, corner height 1.580). The red stripe width (0.053 m) and the crown height
(z 1.806) were already right.

Method: the hero image is now in the scene as the locked image empty `REF_char_hero_face` (2.459 mm/px, visor edge z 1.656, face centre x 0; viewport
only, image empties are not rendered). The check is a 50 percent overlay of the hero crop on a 1024 px Blender render at the same scale
(`build/evidence/mika-hardrock/rescue-v7-head-overlay.png`). Automatic colour segmentation of the 55 px face was tried and dropped: eyes and brows
merge with the dark helmet and the eye whites are not white in the hero. Reference views disagree: the front blueprint gives a head height of
0.258 m (crown to chin), the hero 0.278 m; the hero was used for identity.

## Fifth pass: neck, eyes, nose, mouth, teeth, ear pads, helmet gloss

**Second measuring error:** the overlays of passes four used a perspective camera. The face sits 0.10 m in front of the origin, so it was
magnified (about 1.12x at 0.95 m camera distance, 1.37x at 0.35 m). All overlays are now rendered with an orthographic camera
(`CAM_v3_head`, ortho scale 0.40 m for the head, 0.1482 m for the face zoom; 1 px = 0.39 mm / 0.145 mm), so the scale is the same at every depth.

Read from the hero zoom (hero px, 2.459 mm each) and applied:
- **Neck:** the chin had floated 26 mm above the collar after the face was scaled. New elliptical neck (half width 0.040, z 1.452 to 1.568) with shade.
- **Eyes:** width 0.033 m (was 0.045), centre +-0.037 m, z 1.6405, brown iris (radius 0.0066, centred, no outward gaze), small pupil, glint,
  outer corner raised, right eye narrowed. Brows steeper (inner end low, touching the eye), built as three-row strips (two-row strips twisted on the brow ridge).
- **Nose:** lobe 0.038 m wide (was 0.058), short bridge, soft nostril shading by position instead of blocky patches.
- **Mouth:** line 0.086 m wide and teeth band 0.058 m (was 0.111 / 0.080), teeth band 0.0145 m tall, centre z 1.580; teeth are white with alpha 0 (emissive
  response) so they are not shaded grey. Whether the Defold shader renders alpha 0 as bright white is not verified yet.
- **Ear pads:** pads and dark rims sit on the ears (y 0, x 0.090, tilted 20 degrees); the outer cups are one smooth oval shell per side
  (x 0.126, outer extent 0.139 m) with a gold bolt instead of stacked discs.
- **Helmet gloss:** three painted reflections (key streak left of the stripe, rim light on the left side, weaker streak on the right) and a narrow highlight on the visor.
  They are vertex colours; the real gloss depends on the Defold shader and is not verified.

## Kart rebuild: scale, anchors, state (started 2026-10-23, after the owner released the driver)

The rejected blockout (`KART`, `KART_*`, excluded from the view layer) is not reused. The new kart lives in collection `KART2`; wheel templates in the
excluded collection `KART2_templates`. While the kart is built, `MIKA2` and `REF_character` are excluded from the view layer: re-include them for the assembly.

**Scale (assumption, to be verified by the seat test):** 3.6 mm per pixel in the side reference. Evidence: the seven existing karts are 2.07 to 2.63 m long and
1.51 to 1.74 m wide (GLB extents); at 3.6 mm/px the reference kart is 2.61 m long, about 1.56 m wide and 0.94 m to the top of the roll hoop, which sits in the class of
the Riff Runner (2.58 x 1.52 x 1.04). Front, back and top views have their own scales (2.55, 2.45, 3.67 mm/px for the width) because the AI views disagree:
the top view is compressed lengthwise (wheelbase 51 percent of the length, 64 percent in the side view). Length and height come from the side view, widths from front, back and top.

**Dimensions derived:** origin at the middle of the overall length, Blender -Y forward, ground z 0. Front wheel centre y -0.698, x +-0.655, radius 0.223, width 0.26;
rear wheel centre y +0.979, x +-0.625, radius 0.270, width 0.34; rim radius 0.124 / 0.140. Wheelbase 1.68 m, front track 1.31 m, rear track 1.25 m.
Wheel anchors in the game are visual only (the physics body is a fixed sphere of radius 0.85, anchors differ per kart), so the footprint may follow the reference.
At integration `racers.json` needs: wheels (-+0.655, 0.223, 0.698) front and (-+0.625, 0.270, -0.979) rear in game axes, `front_wheel_radius` 0.223, `wheel_radius` 0.27,
and a new seat (the old values belong to the blockout). Not changed yet.

**State:** K3 (wheels) first version in place and checked in orthographic side/front/back overlays (`build/evidence/mika-hardrock/kart-k1-wheels-overlay.png`, 1,172 triangles each,
4 instances sharing 2 templates). Not built: frame/suspension, nose, front wing, side pods, seat, steering wheel and column, engine, exhausts, rear axle and bumper, rear wing, roll hoop.
Checkpoint `build/scratch/checkpoints/mika-hardrock-kart-k1.blend`. Overlay cameras: `CAM_k2_side`, `CAM_k2_front`, `CAM_k2_back` (768 x 576, same framing as the reference images);
the reference images are locked empties `REF_kart_*` at the derived scales.

**State after the first full pass (same day), own estimate about 45/100, target 90 not reached.** `KART2` now holds 45 visible meshes (about 4,750 triangles of body
plus 4 wheel instances of 1,172 each plus the steering wheel; two wheel templates of 1,172 sit in `KART2_templates`), checkpoint `mika-hardrock-kart-k5.blend`.
Built: wheels (24 segments, 10 spokes, gold trim ring), tube frame, three chrome rails per side, double-wishbone front suspension, rear axle and bumper, roll hoop,
seat (cushion, back, red bolsters, gold insert), tilted steering wheel with column, faceted nose with gold stripes, dash, front wing with chevron and end plates,
side pods with vents and a red diagonal, engine (case, two finned cylinders, side tanks), two gold exhausts with hex tips, rear fenders over the tyres.
Verified in orthographic side/front/back overlays (`kart-k5-overlay.png`) and against the hero (`kart-k5-hero-compare.png`).

Known gaps (honest list): shapes are straight lofts and boxes, the reference has sculpted faceted panels with chamfers; nose has no gold side panels and a plain cut-off tip;
front wing is flat (reference has stepped gold/red facets and winglets); pods are blocky and lack the louvre-and-mesh detail; seat has no quilting and the cockpit has no foot box;
engine is boxes (reference: cast head, valve cover, pipes and silver exhaust manifolds); exhausts end plain, no gold clamps; rear fender looks like a dark block from the side
(reference: red wing with louvres and gold trim); no sidewall tread, no fine suspension links; materials are flat vertex colours without the hero's gloss.
**Reference conflict resolved:** side and back views show a tall red wing above the rear tyres, the hero shows a low fender over the tyre; I built the fender (hero = identity).
My first guess, tall fins, was wrong.
Not done: seat test with the driver (MIKA2 is still excluded from the view layer), game-axis export, rig of steering and wheels, Defold registration. Nothing exported or registered.

**Second kart pass (same day), own estimate about 55/100 (target 90 not reached).** `KART2`: 58 meshes, 13,368 triangles drawn (body 8,200, four wheel
instances 4,688, steering wheel 480), one material `Surface`; checkpoint `mika-hardrock-kart-k9.blend`; evidence `kart-k6-nose.png`, `kart-k7-engine-seat.png`, `kart-k8-hero.png`, `kart-k9-seat-test.png`.
Changes: nose rebuilt with a ridge, 10 stations and two gold bands, gold side trim; front wing with a gold leading band, red centre wedge and black rear zone (colours placed by chord fraction),
splitter, gold plate trim (the first winglet cones looked like random spikes and were removed); engine with round cooling fins, valve cover with three bolts, silver pipes; exhausts with silver
pipe, two gold clamps aligned to the pipe axis and gold hex tips; seat with 98 quilting squares ray-projected on cushion and back and gold piping; pods with gold-framed vents; gold arc on the
rear fenders; hard edges of nose, wing, dash, pods, fenders and sills bevelled (0.0065 m, one segment) so they read as chamfered facets.
Still open: pods are narrower and less sculpted than the hero's, the hero is chunkier overall (rear fenders larger and glossier); no sidewall tread on the tyres; no foot box; shapes still straight lofts;
the tube frame reads thin next to the hero's cast parts.

**Seat test (static, no rig):** Mika's standing figure was moved to sitting height (hips on the cushion, dz -0.52, dy -0.036), legs ignored. Head top z 1.287 against hoop top 0.956, so the helmet sits 0.33 m above the hoop;
shoulders (with pauldrons) +-0.447, torso +-0.236 against seat inner width about +-0.24 and hoop +-0.314; shoulder to steering wheel centre about 0.37 m, an arm reaches that with a bent elbow.
Overlap counts against the standing A-pose are meaningless for the final fit (arms hang through the dash and steering wheel, pelvis sinks into the cushion), they only show where the posed driver needs
clearance: dash, steering wheel, right pod, seat back. Verdict: scale is plausible, Mika looks large in this cockpit. A real verdict needs the seated pose after rigging. Note: `Object.hide_set` hides only in the viewport,
renders still show the object (legs appeared under the kart in the test renders); use `hide_render` for render-only hiding.
**Risk:** like the driver, the kart vertex colours carry baked directional shading (about 0.82 to 1.16 by face normal) and painted highlights. The Defold shader lights the model again, so the kart may look
double-shaded or flat there. Not verified in the engine; decide after a Defold test whether to export flat palette colours.

**Third kart pass: rig, seated pose, footwell, pedals, handbrake, longer nose (owner list of 2026-10-23).** Own estimate about 60/100 for the kart; the rigged
driver in the kart reads as a believable seated driver; target 90 not reached. Checkpoint `mika-hardrock-kart-k17-rigged.blend`; evidence `kart-k10-fender-pods.png`,
`kart-k11-cockpit.png`, `kart-k12-seated.png`, `kart-k13-cowl.png`, `kart-k14-longnose.png`, `kart-k15-hands.png`, `kart-k15-overview.png`, `kart-k16-pedals.png`.
- **Rear fender vs tyre:** the fender was a ramp that did not follow the tyre circle. It is now a shell concentric with the tyre (gap 0.045 m, superellipse exponent 5 so the tyre shoulders do not poke
  through) that rises into a lip at the rear. Pods are chunkier (xo 0.755, top 0.54) and the sills follow.
- **Tyres:** two tread grooves, shoulder step, sidewall band and 14 lettering blocks per side (2,180 tris each).
- **Nose +0.20 m:** nose, front wing, splitter and plates moved forward by 0.20 m, so the kart is now longer than the reference proportion (see numbers below). Reason: the seated legs need the foot area
  far enough forward (ankles at y -0.80, legs 0.78 of 0.85 m extended, knees at z 0.50 instead of 0.62), otherwise the cowl had to bulge over the knees.
- **Footwell:** floor, tub walls with a gold rail, console, pedal brackets; a cowl lofted over the leg envelope (measured from the posed, deformed leg meshes) with soft ramps closes it again. Legs and pedals
  exist but are hidden, like in the reference. The reference nose is a solid; this cowl is hollow in effect and 0.17 to 0.30 m wide, wider than the reference nose at the knees. Hide `K2_cowl` and `K2_nose`
  (`hide_render`) to see the legs and pedals.
- **Pedals:** `K2_pedal_gas` (right foot, x -0.075) and `K2_pedal_brake` (left foot, x +0.075), origin at the hinge (y -0.9375, z 0.17), pads on a 41 degree ramp with grip ridges, chrome brackets;
  static `K2_pedal_base`. Actions `pedal_gas_press` (0 to 18 degrees about X and back, frames 1/12/24) and `pedal_brake_press` (16 degrees). For Defold they would be exported as separate parts like the
  steering wheel and rotated by script.
- **Handbrake:** `K2_handbrake` at x -0.272, y 0.03, origin at the pivot, rubber grip with gold cap and a red release button; static ratchet sector `K2_handbrake_base`. Action `handbrake_pull` (0 to -42 degrees about X,
  hold, return, frames 1/14/30/40). The driver does not reach for it (both hands stay on the wheel).
- **Steering wheel:** moved to y -0.29, z 0.76 and tilted 58 degrees from horizontal (was 38); rim 0.015 m, red 12 o'clock marker, grip zones, gold hub ring. 38 degrees forced the forearm to run parallel to
  the rim.
- **Rig `RIG_mika`:** 20 bones (root, pelvis, spine, chest, neck, head, clavicle/upper_arm/forearm/hand and thigh/calf/foot on both sides). 77 rigid parts on one bone, torso (12 parts), neck, sleeves (6),
  trouser legs (4) with smoothed weights over the joints; every vertex weight sums to 1. 100 parts, one material, not merged into one skinned mesh (needed at export).
- **Seated pose by analytic two-bone IK:** hips on the cushion (0, -0.055, 0.455), spine/chest/neck lean back 7/13/9 degrees, ankles on the pedal pads, hands on the rim at 10 and 2 o'clock. Reach: arms 0.31 of
  0.45 m, legs 0.78 of 0.85 m. Wrist bend 91 degrees (the forearm is nearly parallel to the rim tangent at this wheel angle, not reducible by hand placement alone).
- **New hands:** each hand is a glove palm, four skin fingers curled around a rim channel (ring radius 0.0175 to 0.036), thumb and a steel knuckle plate; the rim passes through the ring centre (error 0.0 m).
- **Driver actions on the rig:** `sit_drive` (1 frame), `sit_gas` (right foot follows the gas pedal, frames 1/12/24), `sit_brake` (left foot follows the brake pedal). No steering clips yet.
- **Normals:** all loft caps were inverted (they were oriented against their own ring centre); `recalc_face_normals` now applied to all kart meshes, the left fender was inside out and was flipped.
Not done: steering clips (hands follow the wheel), a hand on the handbrake, hip-width/knee collision check against the pods, facial expression bones, export (no GLB written), Defold registration, `racers.json` anchors,
a flat-palette export decision for the baked shading, performance test for 12 karts.

**Fourth kart pass: open footwell, seat, one-piece side body (owner feedback with a screenshot).** Checkpoints `mika-hardrock-kart-k22-animated.blend`; evidence `kart-k18-seat-measure.png`,
`kart-k19-openfoot.png`, `kart-k20-seat-after.png`, `kart-k21-seat-shell.png`.
- **Footwell open again (the owner re-checked the reference: the cockpit is not closed):** the cowl is removed. The nose cone stays solid up to y -1.13 and gets its rear cap back as a bulkhead; behind it
  a low tub (walls up to z 0.30, flared to x 0.25 so the boots fit, gold rail) with the floor and the pedals; thighs, knees and boots are visible. A small dash bar holds the steering column.
- **Seat:** measured against the reference side view (cushion top about 0.45, back top about 0.76, strongly reclined). Cushion top was 0.35: raised by 0.10, backrest from (y 0.06, z 0.43) to (y 0.25, z 0.77),
  new high bucket side shells with a red rim and gold piping, 98 quilting squares re-projected. Hips on the cushion at z 0.558; spine/chest/neck lean 12/22/10 degrees.
- **Side pod and rear fender are one body:** the pod widens to x 0.845 at y 0.66 where the fender starts flush (same outer wall and top line 0.545), the fender hugs the tyre (gap 0.04) and closes in a
  tail behind the tyre instead of the open hollow end of the first version. Pod top lines match the reference side view.
- Steering wheel centre z 0.84 (was 0.76); the nose stripes were rebuilt on the nose only (they had been projected over the removed cowl).

**Animation set (Blender actions on `RIG_mika`, 30 fps, built through one pose function with IK, hands stay on the wheel unless the clip says otherwise).** Rig now has 25 bones: 20 body bones plus
`brow.L/R`, `eye.L/R`, `mouth` for the expressions (rigid face parts, brows tilt/lift, eyes and mouth scale; no morph targets because Defold support is not verified).
| Original-prompt state | Clips (frames) |
| --- | --- |
| DRIVING_IDLE | `seat_idle` (61, loop: breathing, micro head and wheel moves) |
| STEERING left/right | `seat_left`, `seat_right` (36), `seat_left_hard`, `seat_right_hard` (36): wheel lock 55 or 92 degrees, hands follow the rim, lean and head into the turn |
| DRIFTING | `seat_drift_left/right` (41, loop: counter-steer 38 degrees, lean 9, head 16, shoulders up), `seat_drift_left_exit`, `seat_drift_right_exit` (20) |
| IMPACT | `seat_hit` (24 frontal), `seat_hit_left`, `seat_hit_right` (24, direction aware) |
| ANGRY (rival bump) | `seat_angry` (90): jolt, head turns to the rival on the left, head shake x2, shoulders up, left fist shake, return to focused; mirrored version for a rival on the right not built |
| VICTORY_SEATED | `seat_victory` (100): happy face, head up, right fist pumps three times, left hand on the wheel, holds the fist up |
| VICTORY_STANDING | `stand_victory` (100): crouch, jumps with both fists, alternating pumps, holds both fists up; `stand_podium_idle` (91, loop, hands on the hips) |
| DEFEAT | `seat_defeat` (80): shoulders sink, head down, head shake, calm disappointed hold |
| extras | `seat_ready` (48 start, revving), `seat_brake_hard` (24), `seat_gas` (24), `seat_brake` (24), `seat_look_back` (60), `seat_small_victory` (50), `seat_handbrake` (54) |
| faces | `face_focused`, `face_happy`, `face_angry`, `face_disappointed` (1 frame, five face bones only) |
Kart side (objects, not the rig): `KART2_ctl` is the new parent of all kart objects and the rig (pivot at z 0.30) with `kart_idle_vibration`, `kart_drift_roll_left/right` (3.5 degrees),
`kart_impact_front/left/right`; wheel actions `wheel_spin_FL/FR/RL/RR` (cycles), `wheel_steer_left/right_FL/FR` (22 degrees); per clip `wheel_<clip>` (steering wheel angle) and pedal actions
`pedal_gas_*`/`pedal_brake_*`; `pedal_gas_press`, `pedal_brake_press`, `handbrake_pull` (standalone) and `handbrake_pull_drive` (lever synchronised with the driver's hand, grip error 0.0 m at frames 8/14/30/40).
The handbrake lever was raised by 0.09 m (with a mount post) because the grip was out of the arm's reach.
Verified in Blender by contact sheets of key frames (`anim-a-drive-clips.png`, `anim-b-reaction-clips.png`, `anim-c-faces.png`, `anim-d-standing.png`, `anim-e-handbrake.png`, `anim-f-chassis.png`) only.
**Not done / honest limits:** nothing exported, no Defold test, no game events wired (steering input, collision source and strength, cooldown, priority, confirmed win/defeat logic are game code that does not exist
yet); the fingers are one rigid fist (no horns gesture, no finger curl); the wrist stays bent 83 to 91 degrees on the wheel; clips are separate actions, no NLA blending or layers; the angry clip needs a mirror for a
rival on the right; the kart is 2.85 m long (reference class 2.07 to 2.63 m); the baked shading risk stays open; whole-clip checks only at key frames, no playback review of the motion.

**Fifth kart pass: deck cover, nose length, finger bones, mirrored angry clip (owner request after a screenshot).** Checkpoint `mika-hardrock-kart-k25-deck-fingers.blend`;
evidence `kart-k23-deck.png`, `kart-k24-deck-legs.png`, `anim-g-fingers.png`, `anim-h-gestures.png`, `anim-i-angry-mirror.png`.
- **Deck (`K2_deck`):** the reference has a cover from the nose up to the steering, so a thin roof (0.02 m shell, 580 tris) runs from the nose bulkhead (y -1.13) to the column (y -0.52), rising from z 0.51 to 0.75,
  open at the sides. Its front ring is the cone's rear ring (no step); two gold stripes continue those of the nose; gold lip trims and two chrome pillars hold it. Its height follows the **measured leg envelope** over nine
  poses (idle, gas, hard brake, hit, ready, handbrake, drift, defeat) plus 7.2 cm clearance: the knees reach z 0.67 at y -0.50, so the deck rises steeply behind y -0.68. Overlap test (BVH, deck against all driver parts)
  in twelve poses including victory and hard steering: no overlap. Tub walls lowered from 0.30 to 0.25 so the shins stay visible between wall and deck. Steering column ends inside the deck (dash bar and box removed).
- **Nose length:** the conical nose is scaled to 65 percent about the bulkhead and the front wing group moved back by 0.10 m (pedals, legs and tub untouched): kart now 2.73 m long, 1.70 m wide, 0.99 m high
  (was 2.85 m). Still longer than the seven shipped karts (2.07 to 2.63 m); the deck makes the front read long. 11,074 body triangles, 20,662 drawn.
- **Fingers:** 16 new bones (per hand `fout1-3` index and little finger, `fin1-3` middle and ring finger, `thumb1-2`), rotations about the world X axis through the joints at ring angles 12/84/158 degrees (thumb -30/34),
  weights blended over 12 degrees at the joints, every vertex sums to 1. Presets: grip (0), relaxed (-18/-22/-18), open (-60/-60/-45), fist (+16/+20/+14), horns (outer pair open, inner pair and thumb in a fist).
  Rig now has 41 bones. Every rig action keys every bone's rotation (checked for all 29 actions) so no clip leaves a finger in the pose of the previous one. Gestures: `seat_victory` right fist while pumping then
  horns held, `stand_victory` both fists then both horns, `seat_angry` and `seat_angry_right` fist while threatening, `seat_small_victory` fist, `stand_podium_idle` relaxed hands on the hips.
  Limits: two fingers share each bone group; the thumb cannot cross over the fingers (hinges about X only); grip fingers are the old rim channel, so the "open" pose swings the fingers away from the palm
  base rather than flexing like a human hand.
- **`seat_angry_right`** (90 frames) is the mirror for a rival on the right (head -50 degrees, right fist), built with the same pose function and mirrored keys; the left version is unchanged. The game must pick the clip
  by the side of the rival.
- Cleanup: `stand_idle` is an action of the earlier rig `v1_RIG_mika`; it briefly received finger channels from a loop over names, they were removed again.
Still open: export and Defold test (nothing exported or registered), game events, NLA/blending, baked vertex shading risk, `racers.json` anchors, a human-style hand rig (per-finger curl), playback review of the motion.

**Sixth kart pass: one-piece nose and cover, healthy arms, wheel arch, real fingers, motion review, game events (owner screenshots 5 to 7).** Checkpoint
`mika-hardrock-kart-k28-fixes.blend`; evidence `kart-k26-nose-one-piece.png`, `kart-k27-fender-arch.png`, `anim-j-hand-poses.png`, `anim-k-arms.png`, `anim-l-playback-strips.png`,
playable GIFs in `build/evidence/mika-hardrock/clips/*.gif` (steering, drift, hit, handbrake, angry, victory, defeat, standing victory, podium idle).
- **Nose and cover are one object (`K2_nose`, 1,436 triangles, was two parts with a step):** one cross-section family (13-point superellipse ring, exponent 2.6) from the tip to the steering column;
  the nose is a solid up to the bulkhead at y -1.13, behind it the same ring becomes a half shell (open sides and bottom, 0.02 m wall) whose crest follows the leg envelope (+7.2 cm) with a monotone cubic through
  the design heights; colours by ring segment (red centre, charcoal flanks, black rim), two gold stripes over the whole length, gold lip line, chrome pillars. Edges bevelled except the seam at the bulkhead.
- **Arms (owner: posture looked unhealthy):** the cause was measurable. The wheel was 38 to 58 degrees from horizontal and the forearm ran almost parallel to the rim: wrist bend 18.6 degrees against 31 for
  the cost function below. I searched wheel position, tilt and grip angle (276 and 132 candidates, 36 elbow swing angles each) for the lowest cost of wrist bend, elbow flexion (105 to 165 degrees),
  forearm pitch, elbow drop and elbow splay. New wheel: centre (0, -0.41, 0.82), 74 degrees from horizontal, hands at -10 and 190 degrees on the rim; at rest wrist bend 1.6 degrees, elbow flexion
  125 degrees, elbow 0.12 m below the shoulder. All drive clips were rebuilt for it. The elbow angle is optimised per frame inside a small window around the rest solution so it cannot flip.
- **Hands slide on the rim:** with 92 degrees of lock the grip point left the arm's reach (50 mm at the key frames). From 25 degrees on the grip angle follows the wheel at 45 percent, so the hands slide
  over the rim like hand-over-hand steering; steering clips have a key every 3 frames. Worst hand-to-rim error over all drive clips: 17 mm (the finger channel is 17.5 mm wide); feet on the pedals 15 mm worst.
- **Wheel arch (owner: tyre and cover looked like one piece, no gap):** the fender is a hood over the tyre with the lower edge of the outer wall concentric to the tyre (radius tyre + 0.05 m, rising from
  z 0.30 at both ends to z 0.59 over the tyre), so the tyre is visible under the arch with a clear gap; gold trim along the arch. The pods now end at y 0.60 with the fender's outer wall x (0.845) and the fender
  starts there, one flowing body. The fender is a closed shell (0 open edges), no overlap with the tyre or the pod (BVH test).
- **Fingers (owner: "two fingers share a bone group, thumb cannot cross, opening swings away instead of flexing"):** 30 finger bones: per hand index, middle, ring and little finger with three phalanx bones
  each, plus a thumb base bone (yaw across the palm) and two phalanges. Presets: grip, relaxed, open, fist (thumb across the fingers), horns. Rig 55 bones. Fingers are keyed in every clip (the standing and
  victory clips use fist and horns, the angry clip a fist). Limit: each finger is a single sausage mesh with one weight chain, there is no knuckle skin detail.
- **Motion review (owner: "clips only seen at key frames"):** every rig clip was sampled frame by frame (25 clips x up to 107 frames) for joint speed. It found: quaternion sign flips (13) that made
  Blender interpolate the long way round the joint (`seat_victory` hand jumped 0.29 m in one frame, `stand_victory` 0.42 m), arms that jumped between wheel and lever too fast, and the steering hand error above.
  Fixed by making all quaternions continuous (the pose function now flips the sign against the previous key) and stretching transitions (angry, handbrake, small victory, standing victory). Left over:
  the seated fist pump peaks at 0.07 m per frame (2.2 m/s) and the standing victory at 0.19 m per frame; both are celebration pumps. Playback was rendered as GIFs and reviewed as 8-frame strips; I could not
  watch them in real time.
- **Front tyres steer in the clips (owner: "beim Lenken bewegen sich die Reifen nicht"):** the clips only keyed the steering wheel; the tyres had separate stand-alone actions. Every clip with a steering
  wheel action now has `fw_<clip>_FL` and `fw_<clip>_FR`: tyre steer angle = 0.25 x wheel angle (23.5 degrees at the 94 degree lock, 10 degrees for drift counter-steer; positive = left, measured: both tyres
  head to +X) plus a continuous spin (15 degrees per frame). At full lock the tyres clear wing, nose, pods, sills and tub (BVH test). The rear tyres use `wheel_spin_RL/RR`. In the game the front tyres already
  steer by script (`view.lua`, 0.32 rad at full `visual_steer`) and the steering wheel turns by `steering_wheel.max_angle` (45 degrees registered); the baked hands assume 55 and 92 degree wheel angles, so
  `max_angle` and the clip choice will not match exactly in the game: needs a Defold check after export.
- **Parent inverse trap:** unparenting and re-parenting the rig lost its parent inverse (the driver floated 0.30 m above the seat); it is restored (`rig.matrix_parent_inverse = ctl.matrix_world.inverted()` at rest).

**Game events (`game/core/racers/driver_motion.lua`, `view.lua`, tests `tests/driver_motion.lua`, `tests/racers_view.lua`; all pass).** Every new clip is optional: a driver that does not list it in
`motion_clips` behaves exactly as before (the unchanged old tests prove it). Registered Mika does not list them yet, because the clips are not exported; nothing in `racers.json` or the shipped GLBs changed.
- **Rival bump / angry (`rival_bump`):** the contact event carries `severity` (how fast the reporting kart drove into the other one) and `impact_speed` (closing speed). The rammed driver has a low severity at a
  high closing speed: only that driver gets angry (closing >= 3 m/s, own share <= 50 percent). Walls, a head-on contact, a scrape, a contact without a source kart and a driver without the clip are ignored.
  Cooldown 7 s, a second bump while queued or playing is ignored, a bump waits at most 1.2 s behind a heavier hit and then plays after it; a hit or spin always interrupts it; steering beyond 0.65 ends the
  outburst so driving is never blocked; it never plays during the start. The side comes from `side_of(own, other)` (kart positions and yaw) and selects `drive_angry_left` or `drive_angry_right`.
- **Side hits:** `drive_hit_left/right` lean away from the other kart. **Drift:** a drift loop for the side it started on (counter-steering does not flip it), the exit one-shot when it ends.
  **Harder brake:** `drive_brake_hard` when the raw deceleration is below -16 m/s^2 (the smoothed rate crosses the normal threshold long before, found by a failing test). **Hand brake:** `handbrake(state)` (later wired to the drift start, see "Second integration pass").
- **Results:** `result_clip(position, podium, extra, field)` stays as before for drivers without `small_victory`; with it the winner celebrates fully, the rest of the podium pumps a fist, the upper half of the
  field stays calm and only the lower half is disappointed. The view passes the field size and still asks only once the race has marked the driver finished. `podium_clip` picks the standing victory or the
  standing idle for a podium screen; no screen asks for it yet.
- **Validation status:** see "Export and Defold integration" below (fixture decision, export, engine captures, validation results).
- **Standing victory:** wired in the logic (`podium_clip`) and exported, but nothing in the game asks for it (no 3D results screen, see "Second integration pass"). The hand brake is triggered by the drift start since the second pass.

**Mistake to avoid:** in the first attempt I left the two wheel templates visible at the origin, which looked like a fifth tyre in the middle of the kart (owner report).
Templates always go into `KART2_templates` and only the four instances are visible.

## Export and Defold integration (2026-10-23, owner: "Nimm unsere neuen Mika und deren Cart")

**Decision:** the new hard-rock Mika and his Hard Rock Kart are the registered ones. The old pink/purple benchmark Mika stays in git HEAD only. Mika's `kart_asset: hard_rock_kart` stays, so the unshuffled field
and the starter entries give Mika the Hard Rock Kart; `tests/roster.lua` (the two fixture checks) now accept `data.drivers[...].kart_asset` as the kart of a driver who owns one.

**Export (all from the live Blender session, independent export copies, masters untouched):**
- `assets/processed/karts/hard-rock-kart.glb` (70 body parts joined to one node `Surface`, 16,714 triangles, world frame of the kart: origin on the ground under the kart centre, forward = +Z in the game),
  `-wheel-front.glb` (R 0.223, 2,180 tris), `-wheel-rear.glb` (R 0.270), `-steering.glb` (868 tris, rim axis = local Y so the game can turn it about Y). Pedals are baked at rest; the hand brake lever is its own model (`hard-rock-kart-handbrake.glb`) since the second pass.
- `assets/processed/drivers/mika-blaze.glb`: the 100 parts joined into one skinned `Surface` mesh (13,092 tris, 55 joints, one root `root`, four influences at most, `COLOR_0` alpha = surface code, material `Surface`).
  **The bind pose is the seated pose (`seat_idle` frame 1).** Defold falls back to the bind pose when a once-played clip ends; the first export used the standing rest pose and the driver stood up through the kart
  after every finished one-shot (reported by the owner: "warum steht der Fahrer im cart"). The export copy bakes the seated deformation into the mesh and applies the seated pose as the rest pose of a copy of the rig;
  the master rig keeps its standing rest pose. Clip GLBs carry absolute bone transforms, so they stay valid. Measured with a forward-kinematics skinning check: the re-bound mesh matches the original under real clip poses
  (nearest-point deviation mean 0.1 to 0.4 mm, p99 at most 3 mm in seated clips, 8.5 mm in the standing clip, maximum 29 mm in the victory clip at the raised arm).
- 25 clip GLBs in `assets/processed/drivers/mika-blaze-animations/`, 30 fps, times start at 0, one animation each, all 55 bones keyed, all frames baked. Mapping: `drive_idle` = `seat_idle`, `drive_left/right` = `seat_left/right`,
  `drive_left/right_hard` = `seat_left/right_hard`, `drive_accel` = `seat_gas`, `drive_brake` = `seat_brake`, `drive_hit` = `seat_hit`, `garage_idle` = `seat_idle` (same motion, no own garage clip), `victory` = `seat_victory`,
  `defeat` = `seat_defeat`, `stand_idle` = `stand_podium_idle`, `start_anticipation` = `seat_ready`, `drive_drift_left/right` (+ `_exit`), `drive_hit_left/right`, `drive_angry_left` = `seat_angry`, `drive_angry_right` =
  `seat_angry_right`, `drive_brake_hard`, `drive_handbrake`, `victory_small` = `seat_small_victory`, `victory_stand` = `stand_victory`. Not exported (no game hook): `seat_look_back` and the four `face_*` expression actions.
- **Steering clips are trimmed to their hold loop.** `seat_left/right(_hard)` are "enter and hold" clips: frames 1 to 12 turn in, frames 13 to 36 hold, and frame 13 equals frame 36 (position gap 0.000 m, 0.07 degrees).
  The game loops them, so they are exported as frames 13 to 36 (24 frames); the entry is the cross-fade (0.16 to 0.18 s). Exported whole, they would have snapped back to neutral every 1.2 s. `start_anticipation` is the closed
  16-frame hold cycle (frames 16 to 32). Idle, both drift loops and the standing idle close exactly (0.000 m).
- Checks: `art_quality.inspect` and `check_driver_clips` pass for the mesh and all 25 clips (frame counts and times, 55 translation/rotation/scale channels each); the bone world positions computed from the clip GLBs equal the
  Blender poses to four decimals (`seat_left` frame 20, `seat_victory` frame 40, `seat_angry` frame 60: hands, head, pelvis, foot, finger tip, mouth).
- Masters: `assets/blender/drivers/mika-blaze.blend` and `assets/blender/karts/hard-rock-kart.blend` are full snapshots of the work file (copy-save; safe mode forbids writing single datablocks, so a clean
  per-asset file was not possible). The three blockout wheel/steering masters were removed; their parts are `K2W_front`, `K2W_rear`, `K2_steer_tpl` in `KART2_templates` of the kart master. The work file frame rate is now 30.
  Blockout exports are backed up in `build/scratch/backup-blockout-export/` (git-ignored).
  **Correction (detail pass, 2026-10-23):** those first snapshots did *not* contain the animation actions. Blender drops actions that have no user and no fake user when it saves, so the work file lost every
  clip source once it was reopened, and the masters only held the model and the rig. The GLB clips were the only copy. The detail pass recovered them (see below) and the driver master now carries them with a fake user.

**Registration:** `game/content/racers.json`: Mika's `motion_clips` (start, hard steering, drift with exits, side hits, angry left/right, hard brake, hand brake, small and standing victory), the Hard Rock Kart
`seat` {0,0,0} (driver and kart share the ground-origin frame; the driver's roll pivot is therefore on the ground, not at the hips: at the largest roll the hips move about 5 cm sideways), wheels (front +-0.655, 0.223, 0.698;
rear +-0.625, 0.270, -0.979), `wheel_radius` 0.27, `front_wheel_radius` 0.223, steering wheel position {0, 0.82, 0.41}, tilt -74 (measured from the Blender wheel normal), `max_angle` 92 (the hard clips hold the
wheel at 92 degrees, the normal ones at 55: the hands slide along a rotation-symmetric rim, they never leave it). `assets/presentation.json` lists all 25 clips; `./tools/assets data` regenerated `racers.lua` and the animation set.
`driver_motion.DURATION.victory_stand` corrected to 110/30 (the clip has 111 frames). `tests/racers_view.lua` keeps Mika on the hard-steering clips for its baseline sections (original contract) and asserts the registered map.

**Engine evidence** (`./tools/defold build`, then `tools/render_audit/capture.py --real` because `xvfb-run` is not installed on this machine; the game window appeared briefly on the desktop):
`build/evidence/art-benchmark/mika-hr-idle/showcase-1..4.png` (front, rear, side, portrait), `mika-hr-clips-sheet.png` (eight clips), `mika-hr-late-sheet.png` (before: standing after the clip ended),
`mika-hr-late2-sheet.png` (after: seated). All eight reviewed clips load and play without engine errors. The vertex-colour shading shows no visible double lighting in these captures (painted shading is within about
0.82 to 1.16). **Limit:** after a result clip ends (`victory`, `defeat`), the driver returns to the seated bind pose; the winning or defeated pose is not held (a held pose would need a one-frame hold clip started when the
once clip ends, which is not built).

**Still open / not verified:** steering lock against hands while driving was reasoned (rotation-symmetric rim) and not captured while steering, because the review start has no steering input; kart length 2.80 m against
the other karts (2.07 to 2.63 m) and the physics sphere radius 0.85 (the nose and tail overhang the sphere by about 0.55 m, so karts can visually overlap on contact); Hard Rock Kart handling values are the neutral
ones; no 12-driver performance measurement; Garage view and result screens not captured; `./tools/defold smoke` and `input-smoke` status below.

## Garage removed (2026-10-23, owner: "die Garage kann komplett weg")

The Garage showed no kart and no workshop on this machine (the shell's 3D stage drew only the sky; the owner saw the same), and the owner removed it for now. What changed for Mika and the Hard Rock Kart:
- **Solo plays Mika Blaze on the Hard Rock Kart** with no selection screen: `roster.default_player()` returns the first starter driver on that driver's own `kart_asset`. `tests/roster.lua` asserts it. Co-op still selects in its lobby.
- Everything in the sections below that mentions the Garage (Garage factories, `garage_idle` as a Garage clip, the Garage probes, the "Garage 3D stage is black" findings, `KARTS 6/6`) describes a feature that no longer exists; those parts stay as the record of that day. The kart's unlock in `initial_unlocks.kart` is harmless and stays (the validation expects every roster kart and driver to be open).
- Not touched: the driver clip `garage_idle` (a generic idle presentation clip, still part of the driver clip contract), the hand brake, the hold clips and `racing.showcase=15`.
- Gone with the Garage: the 34 cosmetic rewards, loadouts, the reward cards of the results page, the profile fields `equipped`, `seen_rewards`, `garage_loadouts`, the workshop assets, the `garage-shots` probe. See CHANGELOG.md and docs/progression.md. Revert the removal commit to bring everything back.
- The standing-victory podium is still not built; it would need a new 3D results scene, and the shell 3D stage (shared with the removed Garage) does not render the showcase models on this machine.

## Second integration pass (2026-10-23, owner: "das sollten wir noch mal ran", the five open points looked at one by one)

| Point | Result |
| --- | --- |
| Result pose after a once clip | **Fixed.** Defold shows the bind pose as soon as a once clip ends, so the victory fist dropped and the face reset. Four looping hold clips (`victory_hold`, `defeat_hold`, `victory_small_hold`, `victory_stand_hold`; two identical keys one second apart, because Defold ignores clips with one key) hold the last frame of the result clip, face included. `driver_motion.present_result(state, dt, clip)` plays the result clip once and hands over to the hold when `RESULT_LENGTH[clip]` (30 fps: frames - 1) has passed; drivers without hold clips behave exactly as before (unit test). Engine capture of the hold clips: fist up with the grin, and the disappointed face (`build/evidence/art-benchmark/hold-*`). The hand-over itself (result clip, then hold) is covered by the Lua tests, not by an engine capture, because the race fixture has no short race. |
| Hand brake | **Built (2026-10-23).** Design: the hand brake is the existing **drift button**, so there is no new key binding and no settings migration. The game emits `drift_start` for every kart with `driver_id`; `view.lua` listens and calls `driver_motion.handbrake(state)`. Mika pulls the lever with the right hand as the drift starts, then the drift pose resumes. The 2.1 s clip would have kept the hand off the wheel for the whole drift entry, so it is retimed to **38 frames (1.23 s)**: reach 11 frames, yank, hold 6, release 6, return 9 (hand speed at most 0.064 m per frame, loop closes at 0.000 m; built as `seat_handbrake_short`, exported as `drive_handbrake`). Rules in `driver_motion`: a pull that runs or cools down (`HANDBRAKE_WAIT` 2.5 s) takes no new request, so chains of short drifts do not keep the hand off the wheel; a request that arrives during a hit or an outburst waits at most `HANDBRAKE_WINDOW` 0.3 s and is then dropped (a hit or an outburst always owns the driver); drivers without the clip ignore the event. **The lever is its own model** (`hard-rock-kart-handbrake.glb`, 148 triangles, origin on the hinge) swung about X by `view.lua` with the 38 sampled angles of the Blender action (0 to -42 degrees) stored in `racers.json` (`handbrake_lever.curve`, hinge game position -0.272, 0.29, -0.03); the kart body no longer contains the lever. One more model per kart: the budget check counts it (worst track 275 of 288, `game.project` unchanged). Engine capture from the driver's right (new review view `racing.showcase=15`, looping clip): lever upright, hand grips, lever pulled back with the hand, hand returns. The Garage shows the lever upright. Review captures need `--config racing.review_loop=1`, because a once clip falls back to the bind pose before the capture starts. |
| Standing victory | **Not built, and why.** It needs a 3D results screen: today RESULTS is a pure GUI state (standings, trophy, no 3D figure), so nothing could show the standing driver. A podium scene means a new camera pose in `pose.lua`, stage objects in `stage.script`, a scene request when the results open (solo and co-op pages) and a free area in the results layout, plus decisions on where the figure stands, podium only or everyone, and the kart. It could not be verified on this machine: the Garage's 3D stage is black in the probe screenshots and in a normal run on the nested display, at HEAD as well, so a new shell 3D scene would be built blind. The driver side is ready: clip `victory_stand`, its hold `victory_stand_hold`, `driver_motion.podium_clip(position, podium, extra)`. |
| Wheel and hands while steering | Captured in the engine with the autoplay driving through a corner (`build/evidence/art-benchmark/mika-hr-steer/`, three moments, Iron Chorus node 266): the wheel turns with the clip, the hands stay on the rim, the front tyres turn. The clips hold the wheel at 55 degrees (normal) and 92 degrees (hard); the game turns the wheel model by `visual_steer x max_angle` and `max_angle` is registered as 92, so the full lock of the model equals the hard clips. Between the two the model and the baked hands differ by up to 37 degrees of rim rotation at medium input; the hands slide along a rotation-symmetric rim. Not a pixel-exact hand-to-rim measurement in the engine. |
| Kart length | Measured from the GLBs (game z): Hard Rock Kart 2.80 m, Riff Runner 2.58, Road Howler 2.51, Groove Machine 2.27, Ironclad 2.28, Pulsefire 2.15, Static Spark 2.07. Kart-vs-kart contact is a circle of radius 0.85 m (`tuning.radius`, `contact.lua`: centres closer than 1.7 m), so two identical karts overlap nose-to-tail by length - 1.7 m: Hard Rock Kart 1.10 m, Riff Runner 0.88 m, Road Howler 0.81, Ironclad 0.58, Static Spark 0.37. The new kart overlaps 0.22 m more than the longest shipped one. Width 1.71 m equals Ironclad, so side-by-side contact is fair. Physics untouched (the radius is a calibrated global). |
| Triangle budget | Hard Rock Kart 16.7 k + four wheels 8.7 k + steering 0.9 k + Mika 13.1 k = about 39 k. Riff Runner 14.3 k + its wheels 18.5 k = 33 k, `driver-01` 41 k, Kira Volt 37 k are shipped. Mika's set is lighter than `driver-01` on Riff Runner (about 74 k). Only one Hard Rock Kart and one Mika race in a field of twelve. **Measured frame time with twelve drivers: not done**, only the triangle counts above. |
| Garage and result screens | **Partly checked** (see the validation list below): the Garage list and counts are right, the Garage 3D stage is black in the probe (also at HEAD), so the new kart was not seen there; the results screen is 2D and shows no driver. |

**Garage factories (found while building the lever):** `shell_assets.py` generated Garage factories only for the kart body and the rear wheel. `garage_kart.lua` also creates `garage_wheel_<kart>_front` and `garage_steering_<kart>`, which did not exist for the Hard Rock Kart: choosing it in the Garage would have failed on the missing component (hidden before, because the kart was locked and the probes never cycled to it). The generator now emits the front wheel, steering wheel and lever factories for every kart that declares them, and `tests/roster.lua` checks that every factory the Garage creates exists in `garage_factories.go`. Cycling all six karts with Page Down in the Garage ran without an engine error (the Garage 3D stage itself is not visible on this display).

**Look changes (looked at in the engine against the references, `build/evidence/art-benchmark/mika-hr-final*/`):**
- The stepped light/dark checker on the nose top was baked per-face shading (grey 0.10 / 0.20 on neighbouring faces). Normalised: the nose top is red between the gold stripes and black outside (front reference).
- Flat-shaded kart parts (nose, fenders, hoop, frame, fins, pipes, trims, rails) got smooth shading below a 38 degree angle, hard edges kept.
- The shader's cool sky reflection made the metal parts lavender (pauldrons) and, after a first warm shift, beige (engine). Final: low-saturation grey metal on the driver (pauldrons, elbow guards, bracers, knuckles, buckles) is shifted warm (red x1.08, blue x0.88); on the kart (hoop, fins, cover, pipes, exhausts) the shift was taken back to about red x1.04, blue x0.99. In the engine the pauldrons read gunmetal and the engine silver-grey.
- From the chase camera the kart was almost black while every other kart is bright; the back reference shows red caps over the pods. The outer half of both rear fender tops (|x| >= 0.66) and the rear half of the pod tops are now red, the inner fender stays dark. The hero image keeps its dark fender with red outer edge, so this is a compromise between hero and back view, chosen for readability.

**Validation on the final tree (2026-10-23, all on this machine: Radeon 890M iGPU, Vulkan, Wayland session, silent):**
- `./tools/validate`: **exit 0, `VALIDATION PASS` (342 Lua files, 237 Python tests)**, third run. Run 1 failed in `tests/garage_model.lua:17` ("all real karts have preview IDs"): the Hard Rock Kart was registered but not unlocked, so the Garage showed a locked tile that can never be earned (hidden until then by the earlier roster failure, because the validation stops at the first failure). Fix: `hard_rock_kart` is in `initial_unlocks.kart` of `game/content/foundation/progression.json` (generated `progression.lua` regenerated), i.e. **every profile can pick the Hard Rock Kart from the start** (handling values are the neutral 1.0 of the other karts; this is a content decision of mine, one line to revert). Run 2 failed once in `tests/audio.lua:28` (`voices.count()==1`); the same test passed alone (3x), paired with its four predecessors and in the exact chain up to it, and passed in run 3. That test picks its ambience bank with `pairs()` over a hash table, whose order is not fixed, which would explain a one-off; not proven.
- **After the hand brake, the Garage factory fix and review view 15:** `./tools/validate` exit 0 again (`VALIDATION PASS`, 342 Lua files, 237 Python tests; `tests/roster.lua` now 1802 assertions including the Garage factory check), `./tools/defold build` exit 0, `smoke --display real` (iGPU, Vulkan, vsync on) `RUNTIME PASS`, `input-smoke` (nested display) `INPUT PASS`. The lines below describe the earlier validation of the same work.
- `./tools/defold build`: exit 0.
- `./tools/defold smoke --display real` (final tree, vsync on): `RUNTIME PASS`, five drivers, three valid laps, Mika in the Hard Rock Kart. The wrapper's root-window screenshot fails on this Wayland session; a scratch `import` shim in `build/scratch/bin/` (not in the repo) grabs the game window instead.
- `./tools/defold input-smoke`: **`INPUT PASS`** (keyboard start, acceleration, charged drift and release boost, pause/resume, recovery, restart). `xvfb-run` is not installed, so a scratch stand-in (`build/scratch/bin/xvfb-run`, not in the repo) starts a nested rootful Xwayland as a private display; its XTest keys and root screenshots stay inside it. A window flashes on the desktop meanwhile.
- `./tools/defold garage-shots --cases fresh,input`: both ok, 397 and 394 GUI nodes (budget 400; the unchanged HEAD gives 397 as well). The Kart tab shows "KARTS 6/6" and "COLLECTED 24/58" (HEAD: 5/5 and 23/57), as expected from the new kart. **The 3D stage of the Garage is black in the probe screenshots, at HEAD too** (same nested display), so the Hard Rock Kart was **not seen in the Garage**; only the list and counts were checked.
- `./tools/defold results-shots`: gold, silver and bronze ok. The case `fail12` fails here (2 of 2 runs: one Down key moves the focus twice, so Return leaves the screen at the wrong button); at HEAD the same case also fails, at another point (engine ended). The nested display is not a faithful stand-in for Xvfb for this key-driven probe, so `fail12` says nothing about this work. The results screen is plain 2D (standings, trophy), it shows no driver model, which also means nothing asks for the standing victory clip.
- Not run: the other Garage cases (`mid`, `new`, `full`), HUD, select and setup probes. Frame time with twelve drivers not measured.

## Detail pass (2026-10-23, owner: "Fahrer etwa 80/100, Kart etwa 60/100 ... wenn das alte Mika-Modell und Cart schon mehr Details hatte, koennen wir unseren auch besser und detaillierter gestalten", then "auf jeden Fall das Gesicht noch schoener machen und die Animationen von Fahrer und Cart auch besser, schoener und realistischer")

**Comparison first.** The old pink Mika and the old Riff Runner (imported once as a throw-away reference collection, deleted again) carried more small surface detail than ours: mesh grilles, end plates, vanes, bolts, layered armour, brake
discs, separate fingers. The pass adds exactly that, from the supplied references, and keeps faceted flat shading with uniform colour zones (the earlier per-face colour noise made the checker pattern).

**Kart** (`KART2`, body 16,566 to 16,958 triangles, each wheel 2,180 to 2,776):
- Real mesh grilles `K2_grille_L/R` in a dark frame, front-wing end plates `K2_endplate_L/R` with hex bolts, gold vanes `K2_vane_L/R`, the nose repainted red, gold fender slashes `K2_fender_slash_L/R` (raycast strips that follow the fender).
- Brake discs in both wheel templates (silver rings at |x| 0.054 to 0.066, front R 0.15 and rear R 0.182). The rim cap polygons (24-gons at |x| 0.101 front, 0.133 rear) were removed so the disc shows between the spokes.
- The metals were nearly white (`#DEDDE1` to `#F9F8FC`, in the engine they read as plastic). Engine cover and fins, hoop, rails, end plates, pipes, column, exhausts, pedals, lever, deck pillars, wheel hubs and the steering hub
  are now steel (about 62 percent of the old linear value; the pure white matte steering hub became metal). Gold and red were left alone.

**Face** (the owner's explicit wish). The old head was a coarse, soft sculpt with baked "shadow" vertex colours at the brow and mouth; that, not the shape, made it look blurry, and the brows hung low, so the look was
sullen. Rebuilt in four steps: (1) y-only smoothing of the front of the head and Gaussian features (shallower brow ridge and eye sockets, cheekbones, smile cheeks, chin); (2) the skin colour repainted as one warm
tone with a gentle side/under-chin falloff, blush and a light nose tip; (3) all face parts replaced by decal patches built from skin ray casts (0.4 to 3 mm forward of the surface): large almond eyes with a clamped
iris (three rings: pupil, brown, dark limbus), two catch lights, an upper lid ribbon with a small flick, a lower lid hint, thick arched brows, a lofted nose and a wide smile (dark interior, teeth, upper lip line,
lower lip, cheek creases at the corners); (4) the old `F_*` parts were deleted, the new ones keep the names and the single-bone weights (`eye.L/R`, `brow.L/R`, `mouth`, `head`). Hero reference: friendly, confident,
open smile, big dark eyes with a highlight.
**Bind pose and expressions.** Rest bones cannot carry scale, but the old `seat_idle` pose scales the eyes (z 0.85) and the mouth (x 0.88, z 0.55) and tilts the brows. Baking that into the seated mesh would have applied
the expression twice at runtime, so the exported bind mesh is baked with neutral face bones (the friendly open smile); every clip carries its own expression. The angry clips opened the mouth (z up to 1.2), which on
the new wide smile reads as laughter; they now clench instead (z 0.55 down to 0.37), and the defeat clips close the mouth almost completely (scaled by 0.6). Expression values per clip are in the clips, not in the bind.

**Body.** Pauldrons `A_pauld_L/R` (replace the six stacked barrels `A_pad1..3`): a flat-topped octagonal cap on an outward-up pole plus two overlapping plate rings that step down and outward, dark inner faces, a gold hex
bolt. Fingers and thumbs `NH_fingers_L/R`, `NH_thumb_L/R`: rounded eight-sided segments along the finger bones (knuckle bulge, fingertip, taper) instead of stacks of flat discs, same bone groups. The red chest panels
and gold trims were flat quads over a curved jacket, so the black jacket poked through as slivers; `R2_panel_L/R` and `G_panel_L/R` were subdivided twice and projected onto the jacket (2.8 mm for the red, 4.0 mm for the
gold). Mika 13,092 to 16,284 triangles.

**Animation** (the owner's second wish). The clip sources were gone (see the correction above), so all 29 clip GLBs were imported into the live session as actions `M_*` (the importer's bone frames equal the rig's:
`matrix_local` differs by at most 6e-6, so the actions apply directly; frames shifted to start at 1). The old clips were calm (idle: head 1 degree, arms 2 to 4; the steering poses were frozen), so an enhancement layer
was computed per frame in the live session and written to `E_*` actions (forward kinematics validated against Blender's own pose to 5e-7):
- **Breathing** (chest pitch, a little spine, clavicle shrug) in the idle loops and the long clips, **road and engine sway** (a gentle 4 to 5 Hz wobble of head and chest, stronger in drifts and hits), **head sway** in the idle loops.
- **Follow-through:** the head lags the chest by a low-pass of the chest's own motion (tau 0.1 s, share 0.5 to 0.65), so accelerating, braking, drifting and hits throw the head after the body instead of moving it rigidly.
- **Blinks** (eye bones scaled vertically about the lower lid, so the upper lid closes) at fixed frames in idle, victory and defeat clips, a flinch (eyes closed 12 frames) in every hit, a squint in the hard brake.
- **Hands stay put:** the torso and head additions are applied to the spine, chest, neck, head and clavicles, then a two-bone IK puts each arm back on the original hand position and orientation. Checked with Blender's evaluated pose over all
  frames of 14 clips: hand and fingertip deviation at most 1 mm (0 for most), forearm tail to hand head gap 0, no quaternion flips, every loop closes (head gap 0.00 degrees). The steering clips went from frozen to moving (head rms 0 to 1.5 degrees).
- **Hold clips** are now three-second loops of the last pose with breathing, sway and blinks instead of two identical keys; they are 91 frames, looping, and the game's contract (`LOOPING`, hand-over at `RESULT_LENGTH`) is unchanged.
- **Kart:** the body now squats under acceleration and dives under braking (`view.lua` `weight_transfer`: smoothed speed change, +-12 m/s^2 maps to +-0.05 rad, levels out in the air). It is added to the controller's own pitch by
  `bootstrap.script` through `view.pitch`, so physics and the chase camera never see it; `tests/racers_view.lua` pins sign, limit, airborne and reset.

**Export** (same contract as before, all from the live session): clips exported from a copy of the rig in its standing rest pose (absolute bone transforms), the mesh from a copy whose rest pose is the seated pose with neutral face bones;
the exporter needs `export_anim_slide_to_zero=True` because the actions start at frame 1, and `use_active_scene=True` or it writes every scene of the file. **First attempt crashed Blender:** exporting from a scene created with
`bpy.data.scenes.new` and `temp_override` killed the session inside the glTF operator (backtrace in `build/scratch/checkpoints/crash-export-new-scene.txt`); the add-on autosave in `/tmp` recovered everything but the last cleanup.
All exports now run in the main scene from temporary copies with only those selected. Checks on the final files: `art_quality.inspect` (driver 16,284 tris, 55 joints, no warnings), `check_driver_clips` for the 25 clips, frame counts and times for all 29, the five kart GLBs
(same bounding boxes, scene names and attributes as before).

**Engine evidence** (`build/evidence/art-benchmark/`, `capture.py --real`): `mika-hr-detail1/showcase-1..4.png` (front, rear, side, portrait), `clips2-sheet.png` (side hit, drift, angry, victory), `faces2-sheet.png` (angry, defeat hold, idle face).

**Follow-up (owner: "fix das": the red was brighter than the reference crimson, the glove blocks were plain).**
- **Red.** Measured, not guessed: the median red of the engine captures against the reference images (HSV of all red pixels; the references are painted renders, so the comparison is by saturation, value and hue, not by pixel position).
  Before: saturation 0.93 and RGB (162, 9, 26) on the kart, (175, 14, 30) on the suit, against 0.69 to 0.75 and (111 to 185, 30 to 61, 30 to 61) in the references: too saturated and a little magenta. All red vertex colours (10,048 corners on the driver and the kart) were recoloured
  from a backup attribute `Color0` (the original values stay in the masters): driver R x 0.74, kart R x 0.955, green and blue as 0.385 / 0.265 (driver) and 0.36 / 0.245 (kart) of the new red, which gives equal green and blue like the references.
  After, in the engine (same camera): kart (143, 40, 42) saturation 0.73, driver body (174, 42, 44) 0.72, suit in the portrait (126, 37, 41) 0.71, value 0.49 to 0.68 (reference 0.44 to 0.73). Four calibration rounds: the engine's lighting and its violet fill shift blue up and green down,
  so the first two attempts came out too dark and then too bluish; the numbers above are the fifth export. Before/after: `build/evidence/art-benchmark/red-before-after.png`, measurements by `build/scratch/tools/measure_red.py` (not in the repo).
- **Gloves** (reference crops enlarged: black fingerless glove with a diagonal steel knuckle plate, a steel cuff band over a black gauntlet with an angular steel plate and a strap). `A_cuffB_L/R` (gauntlet: black tube that widens to the elbow, steel band with a lip, dark strap, hexagonal steel plate with a raised dark panel) and
  `A_gloveB_L/R` (rounded glove body with a hexagonal knuckle plate on the back of the hand) replace `A_cuff_*`, `A_bracer_*`, `A_glove_*`, `A_knuckle_*`, are built along the forearm and hand bones (weights `forearm`/`hand`), mirrored for the right side, and the finger roots got a black fingerless sleeve (`NH_fingers_*`) so
  the glove ends where the fingers begin. Mika 16,844 triangles. Engine check: front zoom `build/evidence/art-benchmark/gloves-front-zoom.png`, side views `hands5*`.

**Validation of the pass:** `./tools/defold build` exit 0; `./tools/defold smoke --display real` (iGPU, Vulkan, vsync on) `RUNTIME PASS`, five drivers, three valid laps, Mika in the Hard Rock Kart with the new clips; `./tools/validate`: the Lua and content part
`VALIDATION PASS` (325 Lua files), the Python part 237 tests with one failure in the first full run, `test_graphics.test_software_rescues_once_then_warns_nonfatally` (timing-based, seen before, `['unknown'] != ['software']`), which passes alone and in a
second full run (237 OK). `input-smoke` was not run: no input or controller code changed. **Not measured:** frame time with twelve drivers; the face and the kart were not rated by the owner after the pass. The follow-up (red, gloves) was re-run on its own: `./tools/defold build` exit 0; `smoke --display real` `RUNTIME PASS` on the second run (the first run failed only in the wrapper's end-of-race screenshot, the scratch `import` shim did not find the game window in time); `./tools/validate` exit 0, `VALIDATION PASS` (325 Lua files) and 237 Python tests OK, with no timing failure this time.

## Rework 2026-10-26 (owner: "Mika noch mal angehen, detaillierter, der Vorlage anpassen, 34K bis 46K, wirklich auch am Gesicht arbeiten")

Method as for Tex Rivers ([tex-rivers-production.md](tex-rivers-production.md)): measure first, geometry, then painted vertex colours, decals only for the crisp parts, judge in the engine capture.
Work file `build/scratch/mika-hr/mika-hardrock-work.blend`, checkpoints `mika-v4-cp01..cp05` (git-ignored), export copies in `build/scratch/mika-hr/export/` (driver, 29 clips, kart), install script `build/scratch/mika-hr/install.sh`.
**Driver 16,844 -> 41,538 triangles** (head 12.6k, helmet 9.9k, face decals 1.5k, torso 2.0k, sleeves 2.5k plus 0.6k stripes, legs 1.4k, boots 2.5k); **Hard Rock Kart body 16,958 -> 20,806 triangles** (new faceted hood with a rolled rear lip, seat shell, two-element front wing with cut-outs and swept end plates, twin cylinders with ribbed covers, brass hex stacks), 55 joints unchanged, 29 clips re-exported. Hard Rock Kart body unchanged (16,958 triangles, re-exported, same bounds).
**Frame time is not a constraint:** with the foreign render job off the machine, Mika (16.8k) / Tex (45.5k) / Kira (33.6k) measured 85 to 88 / 79 to 86 / 79 to 81 fps at 1920x1080 Vulkan, unlimited fps, median 11.6 to 12.9 ms (two rounds, interleaved).
A first pair of runs (98 versus 50 fps) was contaminated by a background Blender render of another session (load average 14) and means nothing.

| Part | What was done |
| --- | --- |
| Measurements | the skin mask per row of `character-front.png` (face half widths 76 / 71 / 64 / 48 / 29 mm at z 1.62 / 1.60 / 1.56 / 1.53 / 1.51 m, chin bottom z 1.505) and the front-most silhouette of `character-side.png` (nose tip y -0.1225 at z 1.5875, brow -0.105, chin -0.0975); helmet widths and heights per row; the front blueprint centre column is 288, not the stripe at 289.5 |
| Head | rebuilt from tables as 71 rings x 89 columns of superellipses (front arc every 2.4 deg), Gaussian nose (tip ball, wings, ridge, base widened by 26 percent), brow ridge, cheekbones, muzzle; chin compressed by 18 percent below z 1.556 because the hero image has a shorter chin than the front blueprint; skin painted from formulas (key-light planes, nose flanks, smile lines, jaw shadow) |
| Face decals | rebuilt from the measurements: almond eyes (outer corner higher), iris, glint, thick lid line, tapered slanted brows, grin with a dark upper lip line, brighter teeth band and corner strokes; eye / brow / mouth bone heads moved to the new landmarks |
| Helmet | superellipse shell with the front opening snapped to the blueprint curve (cheek flap edge), solid wall and a padded taupe rim, 90 facet panels with custom normals, tapered red stripe (46 mm at the front, 20 mm at the back), visor lip, ear cups with a gold ring and a steel bolt, plush pads |
| Body | torso, pelvis and legs 16 to 25 percent deeper (side blueprint rows), subdivided once or twice with a small noise relief, then 35 to 70 clustered facets per part with custom normals; hands and boots about 20 percent bigger; pauldron and cuff steel brightened; collar taller; black cloth shifted to a neutral engine black |
| Second pass (same day, owner: "ja mach das alles") | helmet side rebuilt: big plush cheek pads, ear cups as flat cans with a dark rim ring, a recessed dark disc, a gold hub ring and a steel bolt; eyes 12 percent taller, brows 14 percent thinner and 1 mm higher; red sleeve stripes with gold piping built by ray casts on the sleeve (`A_stripe_*`, `A_pipe_*`, weights copied from the nearest sleeve vertex); pauldrons 24 to 26 percent bigger, gauntlet steel darkened and widened; boots rebuilt from the front/side crops: chunky shaft, flared cuff, ankle band, two instep straps ray-cast onto the toe (`O_shaft/rim/band/strap1/strap2`), trousers lengthened into the cuffs; four knuckle studs on each glove; kart front wing repainted in red / gold / black bands as in the front reference and the exhausts in brass |
| Third pass (same day, owner: "alles nach und nach gewissenhaft verbessern") | **helmet dome rebuilt from the enlarged side outline** (the side mask had missed the red stripe rim: dome apex z 1.80, back y 0.17, round in plan; monotone cubic tables, 72 columns x 28 rings, spike-free apex), longer visor, shell rim lifted at the back like the blueprint, ear cups reduced to the blueprint size (0.115 m, centre z 1.668), brows 22 percent thinner, extra planar skin shading (cheekbones, bridge, under-eye, temple, jaw); **boots**: faceted uppers with clustered normals, a faceted steel toe cap ray-cast from inside the toe (6 x 4 panels, chamfered edge row), two instep straps, side seams, buckle moved onto the shaft; **gloves**: black wrap with steel only on the outer-front sector, a bevelled knuckle plate (ray-cast patch) instead of studs; **suit**: red / gold panels, collar, spine stripe, sleeve stripes and trouser piping now take the clustered normals and tones of the torso / sleeve / leg facets they sit on (nearest-loop transfer), so they read as faceted shells and no longer as flat decals; **kart**: nose narrowed 34 percent and lowered 20 percent with a low ridge, side pods lowered into a wedge at the front, end plates 42 percent lower, front wing swept and curled (half strength), gold leading edge, twin finned cylinders and four brass hex stacks |
| Fourth pass (same day, owner: "Weiter verbessern") | **kart nose rebuilt** as a lofted 8-sided faceted cowl from 13 measured sections (side and front blueprints: width, top and bottom per y), flat shading, red centre panel with black flanks, gold edge strips along the shoulder edge and the lower edge (`K2_nose`, `K2_nose_stripe_*`, `K2_nose_trim_*`, 204 triangles) instead of the warped old loft; **front wing** re-coloured with a gold leading edge that follows a fitted curve (y = -1.391 + 0.635 x^2 - 0.499 x^4) and a red wedge growing with |x|, the top subdivided near the edge and collapsed to 3.5k triangles (a grid subdivision first gave 9.6k); steel toe caps 10 to 12 percent bigger |
| Fifth pass (same day, owner: "die Nase soll Platz lassen fuer Fuesse und Beine") | **the hood was rebuilt around the driver's legs.** The leg / boot / knee envelope was measured over 71 sampled frames of 11 clips (idle, both hard steering clips, accel, hard brake, handbrake, hit, both drifts, angry, start): the feet reach |x| 0.228 at y -1.05 to -1.10 and z 0.06 (heel) to 0.48 (toe top); my earlier nose was only 0.13 to 0.157 wide there, so both boots stuck out beside it (that was the strange look). New `K2_nose`: a thin 7-point arch (ridge, two chamfers, skirt) from 10 sections, 0.255 to 0.29 half width, skirt 5 to 17 cm deep, open underneath with an inner skin, so the legs sit under a roof and the boots are visible below the skirts like in the hero side view. A point-in-polygon test of all 76,088 leg vertices against the interpolated sections gives **0 violations** (a first closed 'loaf' variant also passed but looked like a black slab and was dropped). Front wing: an upper flap with camber and a gold front edge, two struts (`K2_fwing_up`, `K2_fwing_strut_*`); engine: ribbed valve covers with hex bolts (`K2_engine_ribs`, tiny in the chase view); eyes 7 percent wider, iris 4 percent wider, nose tip 3.6 mm forward with a longer ridge. **Not built, with reasons:** the tall rear wing (it exists only in the side blueprint; the back, top and hero views show no wing, a back view would show it as a wide plane behind the engine) and the boot heel block (the seated pose hides it behind the front wheel; the sole is only 5.8 cm thick, a block would lower the foot below the floor) |
| Sixth pass (same day, owner: "tiefere Haube mit Sitzschale, Fluegel-Ausschnitte und gepfeilte Enden, kraeftigere Haut- und Stahlschattierung, staerkere Anzug-Facettierung") | **suit** re-faceted with 22 to 45 clusters per part (spacing 7 to 10 cm, tone range 0.45 to 1.55, normals blended 94 percent toward the facet) and every panel on it re-transferred from the new facets; **skin**: 69 face clusters (2.1 cm) with tone 0.69 to 1.18 and normals only 32 percent toward the facet (a first, 1.25 cm version with 55 percent and tone 0.38 to 1.35 looked like a mosaic and was replaced); **steel** caps and knuckle plates restyled from the key-light angle with a wider value range (0.40 to 1.25); **hood** is 17 to 34 cm deep at the cockpit end with a rolled lip (`K2_nose_lip`) and a 0 / 100,305 clearance test against all leg vertices; **seat shell**: two side wings (x 0.270 to 0.296, profile starts 0.235 m behind the origin so the arms pass in front of them) and a curved back panel (`K2_shell_L/R/back`), tested over **29 clips: 0 contacts** (the first, longer wing profile was hit by the right arm in `drive_handbrake`: 979 vertices, fixed by cutting the front part); **front wing rebuilt** from formulas as two plates (main 1.9k, upper flap 0.9k triangles): two notches in the trailing edge at |x| 0.30 and 0.60, leading edge stepping back, tips raised and swept up, end plates with a swept profile (red outside, gold front edge), splitter lip, two struts; the whole wing tilted 4 cm front-down and 12 cm rear-up so it reads as a wing and not as a plate |
| Seventh pass (same day, owner: "Haut glatter als im Hero, Mund mit zwei Linien statt einer Lippenform; Haubenlinien, Sitz-Steppung und Gurte, Fluegel-Leitbleche; Stiefelnaehte und Absatz") | **mouth**: now one lip shape like the hero: upper lip line thin and skin-brown in the middle (RGB 0.42 / 0.21 / 0.16) and dark only towards the corners, no dark outline under the teeth, a 3.6 mm lower-lip band in lip pink directly under the teeth, dark corner wedges, skin around the mouth 10 percent redder; **skin**: three flat shading bands on the front of the face from the smoothed normal against the key light (0.82 / 0.93 / 0.99, the first try at 0.80 / 0.93 / 1.07 made the lit side pale pink), stored base `PreBand`; **boots**: sole arch (bottom raised 13 mm between heel and ball, nothing lowered, so the standing clips do not sink), a separate dark heel block 11.5 cm long (`O_heel_*`), a welt tube around the sole edge (`O_welt_*`), a raised back seam on the shaft (`O_bseam_*`); **hood**: five dark panel lines across the roof (`K2_hood_lines`); **seat shell**: diamond quilting stitched on the back panel, two harness straps with a buckle plate and gold piping along the wing edges (`K2_quilt_shell`, `K2_straps`, `K2_shell_piping`); **front wing**: ten vertical vanes under the main plane (`K2_wing_vanes`), the red wedge moved onto a real grid row so the colour edge is straight (the jagged edge came from colouring faces by a formula that did not match the row geometry). Clearance re-tested after the changes: 244,257 leg points over all 27 seated clips against the hood, **0 violations**; 0 arm or body hits on the seat wings |
| Expressions | the 29 clips carried the baseline of the OLD face (eyes z 0.85, brows tilted 6 degrees and 3 mm low, mouth 0.88 x 0.55); with the new face as neutral they were removed from every clip (eyes / 0.85, mouth x and z remapped, brows rotated back and scaled to 65 percent, 3 mm restored) |

**Mistakes found by looking at the engine capture (read before the next face):**
1. **Back-facing decals.** Disc patches (iris, glint) were built from quads and a fan: `orient()` flipped faces by `bmesh` normals that were not updated, so 138 of 180 iris triangles faced backwards. Blender showed them (culling off in my renders), the engine culled them: blank pink eyes. Call `bm.normal_update()` before flipping or read `polygon.normal.y` after `to_mesh`, and render QA with `show_backface_culling` on.
2. **Old expression baked into the clips** (see above). A new face needs the clips remapped and ALL 29 re-exported, not only the mesh.
3. **Whites.** Skin-coded white (code .625) is tinted by the warm engine light (G x0.79, B x0.82): pale pink at best, grey at worst. Fully emissive (code 0) whites at 0.99 bloom into a halo around the eyes. Emissive at about 0.70 (top, lid shadow) to 0.95 (bottom) reads as white without a halo.
4. **Skin.** Painted in Blender it looks green-grey; the measured engine gain is R x0.99, G x0.79, B x0.83 for skin, so the paint was lifted G x1.20, B x1.28 and landed on the hero (cheek 228,176,130 against 232,175,125).
5. **Dark cloth** read navy (25,24,47) in the engine because of the violet fill; warm-neutral paint (R x1.38, G x1.45, B x0.76 of 0.09/0.09/0.11) gives (34,36,34), the hero jacket is (38,37,36).
6. **`Color0` is the pre-recolour backup of the red.** Building `PreFacet` from `Color0` brought the old magenta red back on the torso, sleeves and legs; recolour rule (R x0.74, G = 0.385 R, B = 0.265 R) was re-applied. Take `Color`, not `Color0`, as the base.
7. **Facets with custom normals on the kart's red satin panels** produced pink camouflage blotches under the engine light (the nose, wing, fenders); reverted to the original flat shading. Facet clusters work on dark and matte cloth, not on satin red.
8. A moustache-like band appeared when a second, wide shadow was multiplied under the nose; shading must stay narrow around the nostrils.
9. **The side mask lies at the top of the helmet.** A distance-from-background mask lost the red stripe rim and a light edge, so the dome came out 25 to 30 mm too narrow and cone-shaped (apex spike). Read dome outlines from an enlarged, gridded crop of the reference (10x, 5 px lines), not from the mask; check the profile as a side overlay before building colour.
10. **Scale part sizes from the blueprint, not from the hero.** The ear cups were 0.15 m (hero impression) against 0.115 m in the blueprint and made the head look like a bowl; the front blueprint also shows them half a head lower than I had them.
11. **Facets on satin red** (kart nose, wing, fenders) stay flat-shaded with the zone colours; facets only on cloth, helmet and boots. Panels that sit on faceted cloth need the same normals as the cloth (nearest-loop transfer), otherwise they look like stickers.
12. **Eye whites:** emissive white at 0.99 blooms into a halo; 0.52 (top) to 0.80 (bottom) reads as white in the engine without the glow.
13. **Do not colour by polygon index after triangulation, and do not subdivide grids blindly.** The first nose colouring assumed `index // 2 = quad` and produced a chequerboard; colour by position (lateral fraction, normal) instead. A wing subdivision that looked cheap (2 cuts) came to 9.6k triangles; subdivide only the strip you need, then collapse-decimate and recolour from the new face centres.
14. **Measure what must fit inside before shaping the shell.** Narrowing the nose by 34 percent from a picture made it narrower than the feet. A leg envelope table (per y: max |x|, min / max z over the clips) and a point-in-polygon test of the real leg vertices against the section polygons caught it in two seconds. A closed solid around the feet passes the test and still looks wrong; the roof-and-skirt shape passes and looks like the hero.
15. **Always re-run the clearance test after reshaping the part.** The seat wings passed with the first profile, were redrawn, and the second test (the one that counts) was nearly forgotten; run the full 29-clip test as the last step of every change near the driver. **Facets on skin:** cluster size matters more than contrast; below about 2 cm and with more than 50 percent normal blend the face turns into a mosaic.
16. **Colour by the same rows the geometry has.** A colour zone that does not coincide with a vertex row is jagged after any triangulation or decimation; move the row to the zone boundary (interpolate its position between the neighbour rows) and then colour by face centre. **A heel must not lower the foot:** build it inside the sole height and lift the arch instead; the standing clips put the sole at z 0.
17. Capture trouble: `pgrep -x dmengine` did not find the engine, a stuck engine blocks the next capture; use `pkill -f '[d]mengine --config'` (the bracket keeps the pattern from matching its own shell).

**Estimate (own, not a rating, after the seventh pass):** driver face about 77/100, helmet about 78/100, suit and sleeves about 72/100, hands and boots about 73/100, kart about 78/100, overall about 78/100. Remaining gaps: the ear cups are sized to the blueprints (0.115 m); the hero draws them bigger and half hidden behind the cheek flaps, the eyes are a little narrow and the nose short against the hero's long nose, the skin planes are still simpler than the hero's, the boot toe cap is smaller than the hero's block and the heel block is not modelled, the knuckle plate is small, the kart hood is still a faceted arch without the hero's fine panel lines, the seat shell is a plain two-wing shape (no quilting on the shell, no belts), the front wing has no under-wing vanes, the engine has no valve-cover ribs, the hero's rear wing is not built (decision of the fourth kart pass).

## Quality report (own assessment, side-by-side crops; silhouette IoU not used as evidence)

| Component | Status | Observed deviation vs reference | Next correction |
| --- | --- | --- | --- |
| Face | NEEDS_WORK | Rebuilt in the detail pass: large almond eyes with iris and two catch lights, thick arched brows, lofted nose, wide smile with teeth and cheek creases, clean skin without baked smudges (engine portrait reads friendly and confident like the hero); jaw is still rounder than the hero's angular chin and the skin shading is simpler | Owner review, chin/jaw definition |
| Helmet | NEEDS_WORK | Dome silhouette matches the hero overlay; rounded face window, black visor, 33 hard-edged panels, painted white reflections, pads on the ears, smooth oval cups; reflections still weaker than in the hero, window/flap edges slightly stepped | Gloss contrast, flap edge |
| Shoulders | NEEDS_WORK | Detail pass: octagonal cap plus two stepped plate rings with a gold bolt instead of barrels; smaller and flatter than before, the reference plates are still more angular and sit closer to the neck | Owner review, plate shape |
| Chest / jacket | NEEDS_WORK | Panels, piping, heart and belt match; chest less muscular | Chest volume |
| Back | NEEDS_WORK | Spine stripe, gold lines, red shoulder caps and tan elbow patches present (patches only exist in the back reference, modelled on the owner's request) | none known |
| Arms | NEEDS_WORK | Organic now; gauntlets are too bulky and squared | Slim cuffs, bigger elbow guard |
| Hands | NEEDS_WORK | Rounded fingers with knuckles and a thumb, black fingerless glove with a steel knuckle plate, steel cuff band and angular plate on the gauntlet (follow-up); the plates are small in the chase view, the reference's are bigger and have a bevelled edge | Owner review, plate scale |
| Trousers | NEEDS_WORK | Lofted on the old centre line: taper to the ankle, calf, fold jitter, black outer panel and projected gold seam; still bright and slightly boxy | Colour depth, fold detail |
| Knee pads | NEEDS_WORK | Close to the three-quarter reference | Slight size/tilt tuning |
| Boots | NEEDS_WORK | Wide sole with overhang, taller shaft, padded cuff, larger steel cap, buckle; reference shaft is chunkier and flares more at the cuff | Cuff flare |
| Kart | NEEDS_WORK | Detail pass: mesh grilles, end plates, vanes, bolts, fender slashes, brake discs, steel instead of white metals, red nose; in the engine it now has the layered look of the hero; the red was recalibrated to the reference crimson (follow-up), the front wing is still simpler | Owner review, red depth, front wing |

## Not done (open)

Owner review and approval of driver and kart (the owner's ratings before the detail pass: driver about 80/100, kart about 60/100; nothing is APPROVED, my estimate after the pass is not a rating), 12-driver performance test, a held result pose,
a 3D results screen for the standing victory (needs a design and a way to see the shell 3D stage), a visual check of the Garage 3D preview of the new kart, QA/performance reports. Export, registration and engine captures are described above.

## Working tree

Everything is uncommitted. `game/content/racers.json` registers Mika's own kart (`kart_asset`), the Hard Rock Kart and Mika's clip map; `game.project` model `max_count` 288 was approved by the owner.
Safe rollback: tag `checkpoint/pre-mika-hardrock`, `build/scratch/checkpoints/` and `build/scratch/backup-blockout-export/`. The old Mika benchmark is only in git HEAD.

## Evidence

`build/evidence/mika-hardrock/`: `rescue-v3-c2-head-compare.png` (hero / three-quarter vs Blender head),
`rescue-v3-body-compare.png` (full body), `rescue-v3-front-tq-back.png` (front, three-quarter, back vs Blender).
Second pass: `rescue-v5-head-compare.png` and `rescue-v5-front-tq-back.png` (current state), `rescue-v4-*` (intermediate). Checkpoints
`mika-hardrock-rescue-v4.blend`, `mika-hardrock-rescue-v5.blend`. Third pass (newest): `rescue-v6-head-compare.png`,
`rescue-v6-front-tq-back.png`, checkpoint `mika-hardrock-rescue-v6.blend`. Fourth pass (newest): `rescue-v7-head-overlay.png` (hero / Blender / 50 percent
overlay at one scale), `rescue-v7-head-compare.png`, `rescue-v7-front-tq-back.png`, checkpoint `mika-hardrock-rescue-v7.blend`. Fifth pass (newest, orthographic): `rescue-v8-head-overlay.png`,
`rescue-v8-face-zoom.png` (hero / Blender / overlay), `rescue-v8-head-compare.png`, checkpoint `mika-hardrock-rescue-v8.blend`. Git-ignored.

## Tooling notes

Safe mode rejects lambdas, functions passed as arguments and `__import__`. New bmesh vertices have `index == -1` until
`index_update()`: use the vertex object itself as a dict key. `look` needs object names, not collection names. Assigning
`scene.camera` persists in the work file; the helper cameras are `CAM_v3_head` and `CAM_v3_body`. Import aliasing (`import math as m`)
is rejected as well. `Object.ray_cast` returns `(False, (0,0,0), ...)` on a miss: check the flag, otherwise projected strips get a vertex at
the world origin (thin wires across the model).

## True low-poly integration (2026-11-08)

Owner decision 2026-11-08: the true low-poly Mika Blaze and Hard Rock Kart modelled in Blender from
`~/Downloads/Drivers/mika-blaze/` (handoff `HANDOVER-game-integration.md`) **replace** the earlier 47k-triangle driver and 20k-triangle kart
in the game (ids and file names unchanged; the earlier masters stay in git history). The art direction changed globally
([art-style.md](art-style.md)); the field is deliberately mixed until other drivers are reworked ([roster.md](roster.md#mixed-art-direction)).
References: `assets/blender/references/mika-blaze-lowpoly/` (registered in `golden-sample.json`; AI-generated, formal sign-off open).
**Status: `INTEGRATED, NOT APPROVED`.** Nothing below is an owner sign-off; own estimate from the handoff is about 78/100 (driver) and 81/100 (kart).

| Item | Value |
| --- | --- |
| Driver mesh | one skinned primitive, 5,493 triangles, 10,742 GLB vertices, one opaque `Surface`, `COLOR_0` alpha codes 1 / .75 / .625 / .5 only (no hair .25 or emissive 0 part), <= 2 normalized influences |
| Skeleton | the 55 joints of the shipped GLB under one `root` (`pelvis`, `spine`, `chest`, `neck`, `head`, `clavicle/upper_arm/forearm/hand`, `idx/mid/rng/pnk 1-3`, `thumb0-2`, `thigh/calf/foot`, face bones `brow.L/R`, `eye.L/R`, `mouth`); the older docs' `spine_01/02` and `face_eye_*` names were never in the shipped file |
| Frame | the driver is exported **in the kart's frame** (origin on the ground below the kart centre, `seat = [0,0,0]`), bind pose = the seated pose, so a finished one-shot falls back to a seated driver |
| Clips | all 29 ids of `driver_assets.mika_blaze.motion_clips` + the base clips, 30 fps, baked (`export_force_sampling`, no optimisation), times start at 0, frame counts equal the shipped clips (24 loops, 61 idle/garage, 91 stand/holds, 41 drifts, 22 exits, 95 angry, 38 handbrake, 104 victory, 80 defeat, 54/111 small/stand victory) so `driver_motion.DURATION` / `RESULT_LENGTH` hold |
| Kart parts | body 7,332 triangles (shape key `press` of the throttle cable removed; dash, cable, pedal mounts and seats static), wheels 320 each (front r 0.234, rear r 0.272), steering 184, hand brake 212, pedal 324 (one symmetric model), two front calipers 208 each |

**Cockpit and anchors (kart glTF frame, Y up, +Z forward).** Wheels FL/FR `(+-0.78, 0.234, 0.72)`, RL/RR `(+-0.76, 0.274, -0.74)` (track 1.56 / 1.52 m,
wheelbase 1.46 m, earlier kart 1.31 / 1.25 / 1.68 m: bigger track, shorter wheelbase). Steering wheel `(0, 0.721, 0.116)`, tilt -33.4 degrees,
max angle 92. Hand brake hinge `(+0.315, 0.254, -0.16)` on the **left** of the driver (the earlier kart had it on the right), pull curve
unchanged. Pedal hinges `(+-0.123, 0.209, 0.44)`, brake on the left foot (+X), gas on the right. Handling factors stay 1.0; the visual
footprint grew, so check the contact shadow and Bullet footprint before judging the kart's racing line.

**Rig lesson (do not repeat).** The first rig of this asset had its arm joints one segment too low (upper arm at the elbow, fingers and ankle off the
geometry); the rest pose looked fine, the seated pose exploded. The joints were re-measured from the geometry (shoulder (0.27, -0.005, 1.425),
elbow (0.325, -0.017, 1.165), wrist (0.385, -0.03, 0.965), hip (0.125, 0, 0.875), knee (0.15, -0.02, 0.566), ankle (0.19, -0.005, 0.14) in the
feet-at-zero rig frame) and all weights were rebuilt by rule per source part. A rig is only checked once it is posed (here: a seated and an
arms-forward test pose), never from the rest pose.

**Authoring and export recipe (Blender 5.2, safe mode).** Poses come from one IK function (two-bone arms to the steering rim, two-bone legs to the
pedals that tip with the clip, torso/head as world-axis rotations about the bone heads, face bones: blink = `eye` scale Y, brows move/rotate, mouth
scales); every clip is baked frame by frame with all channels of all 55 bones keyed and continuous quaternions. The mesh GLB is exported from an
independent copy: evaluated mesh + a copy of the rig with the seated pose applied as rest (`pose.armature_apply`), rig object at the origin.
Clips are exported from the master rig (`ACTIVE_ACTIONS`, rig only), because glTF clips carry absolute local transforms. Safe mode forbids
`__import__`, `time`, lambdas and functions as parameters, so the helper `def`s travel with every call and clips are passed as precomputed lists.
Candidates are written to `build/scratch/art-candidates/mika-new/` before they are copied to `assets/processed/`.

**Pedals, followers, calipers, dash.** `racers.json` carries `pedals` (curves sampled from the clips: `drive_accel` gas 11.7 degrees, `drive_brake` 14, `drive_brake_hard` 21.7, looping `start_anticipation` gas 8), three `followers` and `front_calipers`; `game/core/racers/view.lua` drives them ([kart-pedals-and-calipers.md](kart-pedals-and-calipers.md)). The Blender prototype animated exactly three more parts with the pedals: the brake push rod (7 degrees at 14 degrees of pedal, rotation ratio 0.5) and the two pedal springs (compressed to 0.90 / 0.92 of their length); they are separate follower models (48 / 632 / 632 triangles). The only other animated thing, the throttle cable, was a shape key and stays static in the body. **The dash itself (`KART_dash`) never had an animation**, so there is nothing to split off; an earlier note of this document that blamed the dash was wrong (the shape key belongs to the throttle cable). The body now also contains the pedal mounts, pedal seats and dash cable that the first export had left out.

**Open / not verified.**
- The fixed pair (decision 6.2) is enforced when a field is built (`roster.lua`, `definitions.paired_kart`), not in a selection screen, because solo has none and co-op slots are fixed pairings; if a kart-selection screen is ever added it must honour `fixed_kart` / `fixed_driver`.
- The model-component budget (`[model] max_count`) was raised from 288 to 304 (owner go-ahead 2026-11-09): the Hard Rock Kart carries 15 models (body, 4 wheels, steering, lever, 2 pedals, 3 followers, 2 calipers) plus the driver, which needed 290 on `frostfire_run`.
- Pedal timing (numeric, Blender): the foot follows the pedal rigidly, so the ball of the foot stays 0.4-1.6 mm above the plate in every frame of the four pedal clips (the heel meets the hinge boss and sinks up to 1.7 cm into it, hidden inside the boot). The game starts the pedal curve with the clip while the driver pose cross-fades in (`driver_motion.BLEND`), so for the first 2-3 frames the plate leads the foot by at most the curve value there: 1.6 cm (accel), 3.0 cm (brake), 2.4 cm (hard brake), 2.9 cm (start) at the pad tip. Not captured frame by frame in the engine.
- Clip motion was checked numerically (per-frame joint speed, loop closure) and in Blender stills, not yet frame by frame in the engine; pedal timing against
  the clip cross-fade (`driver_motion.BLEND`) and foot-to-pedal contact are unverified in the engine.
- Expressions: blink/wink, brow raise and tilt, mouth width/height. A closed eye is a switch part: a 5 mm lash arc (16 quads, head-weighted, 2 mm above the skin, behind the 6 mm raised eye) that shows when the `eye` bone squashes the open eye; the grin is the existing mouth part scaled by the `mouth` bone. All five face joints are the shipped ones; there are no extra joints.
- Interpenetration (BVH triangle overlap, driver vs. the 26 body parts of the kart without wheels, steering, pedals, lever and cables; 18 clips sampled at five frames each): ten clips (idle, both hard steers, both drifts, handbrake, start, garage, defeat, small victory) never touch the kart; the rest overlap the seat by at most 27 triangle pairs (acceleration lean-back, both hits, the victory hold) and the frame by at most 6 (acceleration, hard brake). Hands and feet touch the steering wheel and pedals by design. Not swept: the other 11 clips and every frame in between.
- No GPU measurement with twelve drivers and karts was made.
