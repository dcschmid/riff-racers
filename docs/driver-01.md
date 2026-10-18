# Driver 01 (roster id `driver_01`)

> **Status (2026-10-17, later):** the official twelve-driver roster ([roster.md](roster.md)) is fixed and does not contain
> a driver named "Driver 01" or "Nova". `driver_01` is no longer a roster id or a grid slot (Mika Blaze is slot 01); the
> figure, its rig and its 18 clips are unchanged and live on as the `driver_01` entry of `driver_assets`, one of the
> placeholder figures. Which official driver it becomes is open: set that driver's `driver_asset`. The "Decisions" below
> describe the state before the roster was fixed.

First driver of the final 12-driver roster. The production master is
`assets/blender/drivers/driver-01.blend`; the game mesh is `assets/processed/drivers/driver-01.glb`;
its 18 baked clips live in `assets/processed/drivers/driver-01-animations/`. Every modelling, rigging,
animation and export step was done in the live Blender 5.2 session through MCP for Blender
(`execute_blender_code`, `look`); no `.py` file, shell script, headless Blender run or external mesh was used.

## Decisions (2026-10-17)

- **Id and slot.** The new figure is `driver_01`. It takes the first grid slot (`entries[1]`, the player default,
  and `race_entries[1]`). Mika Blaze (`mika_blaze`, the approved benchmark of the 2026-10-07 rebuild) stays a defined
  driver on the grid at her second race slot (`late_attacker`); her masters, GLB, clips and tests are untouched.
- **Name.** The sheet is labelled "Nova", but Nova Pulse is driver 4 of the roster, so the display name is the
  placeholder **"Driver 01"** (`racers.json`, one string). The owner picks the final name; nothing else depends on it.
- **AI data.** `driver_01` carries an exact copy of Mika's base personality and kart pairing, so the calibrated AI field
  and the pace tables are unchanged (the only thing that moved is which id owns the slot). Re-tune it later in
  `personalities.json`; it is a content decision, not a code one.
- **Unlock.** `driver_01` is the first entry of `initial_unlocks.driver`.

## Visual authority

The user-supplied concept sheet is stored as `assets/blender/references/driver-01.png` (SHA-256
`6ac9608f79f6f34989698cb58f5b96d1b90293d53c40e2a2cb9fe050df9d9674`, registered in `golden-sample.json` as
`driver-01`; no licence assertion, not embedded in the runtime). Pixel measurements of the turnaround gave
**3.67 mm per reference pixel** against the shared skeleton: chin 1.343 m above the sole, puff top about 1.79 m, puff
about 0.30 m across and deep, head about 0.17 m wide, sole line −0.875 m (the origin is the seat/hip pivot).

Reproduced from the sheet: warm dark skin, almond brown eyes with a large iris, a heavy upper liner with a wing and a
lid crease, thick arched brows, a soft nose with nostrils and a tip highlight, the open smile with upper teeth, cornrows
with a centre part, the faceted puff of 20 rock-like lobes plus a hidden core behind and above the crown, the segmented
teal / purple / pink / white headband, two hanging strands per side (wavy and twisted), the headphones worn on the chest
(large teal / pink rings with a waveform emblem, resting on the collarbones as in the hero view), diamond earrings (teal
plate with a pink triangle and a silver hook), the cropped jacket (back: purple V panel with a bold teal heartbeat,
cream yoke, teal side wedges, charcoal hem; front: cream chest panels, purple shoulders and hem, teal diagonal wedges;
purple collar with a teal rim; compact puffed white sleeves with black armbands), white crop top with a black hem and a
small waveform, belt with a mint buckle, belt charm, cargo pocket, angular white / purple / teal leg panels, ankle
cuffs, fingerless gloves with a teal patch and chunky white / teal / purple / pink sneakers. Palette (raw vertex
colours): teal `0.41 0.90 0.78`, purple `0.64 0.38 0.83`, pink `0.99 0.33 0.73`, cream `0.97 0.925 0.89`, charcoal
`0.155 0.135 0.175`, grey `0.72 0.73 0.76`.

## Second pass (2026-10-17): closer to the sheet

The first delivery was judged too far from the sheet. Everything below was done in the live session (mesh only: the
skeleton, the rest pose, the bone names and therefore all 18 clip GLBs are unchanged; only `driver-01.glb` was
re-exported):

- **Face.** The skull front was flattened (cheeks pushed forward by up to 7 mm with a smooth falloff) so the wider eyes
  sit on a calmer plane, the jaw narrowed by up to 17 % towards a V and the chin lengthened by 6 mm. Eyes rebuilt from
  scratch: 16 x 5 sclera grid with a shading gradient, a 24-segment iris clamped to the lids (big iris like the sheet,
  darker rim, lighter lower crescent), two highlights (emissive), a thick upper liner that thickens towards the outer
  corner and ends in a wing, a lower lid line and a lid crease; the matching closed-eye arcs for blinks and happy eyes.
  Brows lowered 11 mm onto the lids. Mouth: the resting `mouth` piece is now the open smile with upper teeth, dark
  interior, fuller lower lip and corner creases; `mouth_grin` (teeth, tongue), `mouth_flat` and `mouth_o` were rebuilt
  to the same wider, higher layout. A new `nose_detail` part adds nostrils, alar creases and a tip highlight. The lower
  face skin shading was repainted by normal (form shading, warm cheeks). Every face piece is draped on the new skin and
  verified to sit on it (or 4.2 mm under it when hidden); the bone-switch scheme and all clips are untouched.
- **Hair.** The puff was rebuilt as 20 chunky rock-like lobes (7 x 5 jittered spheres) plus a hidden core, still inside
  the old bounds (x +-0.153, y 0.012..0.227, z 0.658..0.923), weighted to `head`/`puff_01..03` by height as before.
  The cap and braids were lifted from near black to dark brown.
- **Headphones.** Moved down and forward onto the chest and enlarged by 25 % (they hang on the collarbones in the hero
  view); the band follows the front arms.
- **Earrings.** Rebuilt as diamond plates with a pink triangle and a silver hook, turned 32 degrees outward.
- **Body.** Puffed sleeves and black armbands slimmed radially around the arm axis (about 0.68..0.92), jacket shoulders
  -12 %, crop top -10 %, chest -8 %. The jacket was recoloured with crisp plane cuts (back V panel and heartbeat, front
  panels and wedges, sides); the heartbeat ribbon is now 8 mm thick and follows the facets.

Runtime effect of the second pass: 37,464 triangles (was 34,562), 62,645 GLB vertices, 3.51 MB.

## Third pass (2026-10-17): head, face and hair rebuilt against a 3/4 comparison

The second pass was still judged "two different characters". This pass touched **only head, face, hair, headphones and
earrings** (no clothes, no clips, no skeleton; only `driver-01.glb` was re-exported). Method: three temporary comparison
cameras (front, 3/4 at 32 degrees / 6 degrees elevation, side; 105 mm lens at 1.15 m, no wide-angle distortion) in the
live session, a gridded crop of the sheet, and a reference | Blender | in-game strip after every pass. Two opt-in in-game
review views were added to `game/main/showcase.lua`: `racing.showcase=13` (face, straight on) and `14` (face, 3/4 from the
driver's left), both 15 degrees field of view, like the other review views.

- **Skull and face (geometry, not shading).** The head was rebuilt from per-height profile tables (half width, front and
  back depth) instead of patching the old loft: shorter face (head lowered 22 mm relative to the neck and puff), wider
  cheeks and cheekbones (half width 92-94 mm between z 0.54 and 0.60, was 85), a softer rounder jaw, a chin that ends where
  the sheet's does, a rounder and wider nose (bridge, tip, flaring alae and a philtrum ridge are real displacement, not
  paint) and a lower lip / chin pad. Vertex colours only add form shading (cheek warmth, nose bridge and tip, under-nose
  and socket shadow); the surface stays smooth shaded in the face and faceted everywhere else.
- **Eyes.** Rebuilt twice with the 3/4 view in mind: almond opening tilted 11 mm up towards the outer corner, larger iris,
  the upper lid thicker than the lower, an outer wing that rises, an inner-corner flick, a lid crease; the matching closed
  arcs for blinks and happy eyes. The eye balls sit flush (0.15-0.7 mm above the skin), they do not protrude.
- **Brows.** Strong, with a raised arch about two thirds out and a tapering tail (7.4 mm thick inside, 1.4 mm at the end),
  sitting on the brow ridge.
- **Mouth.** Wider (81 mm), corners lifted by 10 mm, fuller two-part lips (inner, mid, outer tones), upper teeth visible in
  the resting smile; `mouth_grin`, `mouth_flat` and `mouth_o` re-fitted to the new chin. The hidden pieces were checked to
  stay at least 0.7 mm behind the skin; the lowest vertex of every piece stays above the chin line.
- **Hair.** The puff is 22 low-poly lobes (21 + a hidden core) arranged in rings (top, upper ring, equator, lower ring) so
  it reads as separate clusters with dark valleys (face colour darkened by proximity to neighbouring lobes). The scalp is a
  shell with ten cornrow ridges, two braids framing the forehead and five further ridges at the back/sides. The headband is
  a wider loop (19.6 mm) around the base of the puff, higher in front, in the sheet's teal / pink / lilac / purple / cream
  segments. Four hanging locks (two per side) in different lengths (9.5-16.5 cm), thinner, with an irregular wave and a curl
  at the end of three of them.
- **Accessories.** Earrings: elongated teal diamond (51 x 84 mm) with a purple inlay, pink triangle and silver hook, turned
  48 degrees outwards. Headphones: charcoal cushions (90 mm), teal outer ring, purple-to-pink inner ring, pink waveform on a
  dark disc, a headband across the back of the neck; they hang on the collarbones and the jacket collar was lowered 3 cm so
  the neck is visible. Clip checks (BVH overlap): headphones, earrings, braids, head and jacket do not intersect.
- **Skin colour in the engine.** The shared skinned shader shifts the vertex colour warm and dark; the skin was retuned so
  the in-game pixels sit close to the sheet (engine cheek about `160-178 / 87-102 / 47-55`, sheet `178-184 / 94-101 / 55-63`).

Runtime effect of the third pass: 43,004 triangles, 69,703 GLB vertices, 4.17 MB (the 18 clips are unchanged, 3.24 MB).

## Fourth pass (2026-10-17): head and hair rebuilt from a blueprint, not from memory

The third pass was still rejected ("two different characters"). The brief for this pass: stop estimating, use the sheet
itself as a blueprint inside Blender, measure, match, validate, and only then export. Done in the live session only.

- **Blueprint.** The sheet (`assets/blender/references/driver-01.png`, relative path in the .blend) is loaded as the image
  `KIRA_REF_SHEET` and mapped onto locked planes: `KIRA_REF_FRONT` / `KIRA_REF_SIDE` (turnaround), `KIRA_REF_SIDE_HEAD`
  (profile close-up) and `KIRA_REF_BACK`, in `REF_KIRA_FRONT/SIDE/BACK` (`REF_KIRA_3Q` is the named placeholder for the hero
  view, which is used through the camera below). One scale for everything: 3.67 mm per sheet pixel, sole line at sheet
  row 550, figure centre line at column 607.5, ear canal at depth y = -0.002 (side view column 814). The planes, 30 landmark
  empties (`GUIDE_KIRA_LANDMARKS`: head top, chin, eye corners, brows, nose bridge / tip / sides, mouth corners, lips,
  cheeks, jaw, ears, hairline) and four fixed orthographic cameras (`CAM_FRONT`, `CAM_SIDE`, `CAM_PROF`, `CAM_3Q`, the last
  one solved from 12 landmark correspondences against the hero close-up: azimuth 8 deg, elevation 6 deg, roll 20 deg,
  561 px per metre, 7.6 px RMS) live in the collection `REF_KIRA` (viewport and render disabled, locked, never exported;
  the GLB contains exactly the 129 runtime parts).
- **Comparison method.** Silhouette outlines and 50 % blends of the model render over the sheet crop, at fixed cameras:
  front 537,52 140 px, side 744,52 140 px, hero 510,690 190 px. Checkpoints (scratch copies, removed afterwards):
  pass-3 state, silhouette, hair.
- **Silhouette first.** The head is rebuilt from per-height tables read off the sheet: chin 0.470, eye line 0.575,
  nose tip 0.543, hairline 0.680, head top 0.746; half width 88 mm at the eyes, 86 mm at the cheeks, 57 mm at the jaw
  line, 30 mm at the chin; the profile table carries brow ridge, eye socket, nose (15.6 mm projection), lips and chin
  from the side turnaround. Measured ratios against the sheet: chin-to-hairline 57.2 px (sheet 57), chin-to-eye-line
  29.5 (30), chin-to-nose 19.4 (18), jaw width 31.1 (31), cheek width 46.9 (48.5).
- **Face pieces from landmarks.** Eye corners at 7.0 / 23.5 px from the centre line, inner corner 3 px lower than the outer
  (tilt 22 mm over the eye), brows from the three brow landmarks, mouth 86 mm wide from the mouth corners, nose from the
  front and side tables. All pieces are draped on the new surface; hidden ones are at least 0.7 mm behind the skin
  (verified), visible ones at most 1.6 mm above it except the lips and brow ridges.
- **Hair from the sheet silhouettes.** The front and side turnaround hair is extracted as masks; distance transforms of
  both give how deep every point lies inside both silhouettes; low-poly lobes (6 x 4 facets, radius 47-60 mm) are placed
  greedily so that every point inside both silhouettes deeper than 16 mm is covered, mirrored left/right (the sheet puff is
  34 px off the centre line in the front view; it is centred here). Result: 44 lobes (26 mirrored pairs minus two near the ears; the lower ones are placed from the side silhouette alone so the hair mass reaches the back of the head) plus a hidden core, about 1.1 k
  triangles. Scalp: the head surface above a hairline curve (centre 0.680, temples 0.656, in front of the ears down to
  0.55), raised 3 / 6 mm in alternating columns as cornrows, with a parting; plaited frame braids follow the hairline.
  Headband: a loop around the puff base, front higher, lying on the scalp. Four hanging locks of different lengths.
- **Rig and clips.** Skeleton, rest pose, bone names, the face bones and the 18 clips are unchanged; the new head keeps the
  same `chest` / `neck` / `head` weights by height; the face pieces use the same bone groups. After the rebuild the
  hidden-piece depths and the four-influence limit were re-checked; the clips were re-rendered in the engine.

Runtime effect: 41,694 triangles, 67,561 GLB vertices, 4.04 MB (the 18 clips are unchanged, 3.24 MB).
Sheet | Blender | engine comparisons are in the published review page; the remaining deviations are listed below.

### Hair and eye refinement (same day, after the first blueprint comparison)

The first blueprint pass left the scalp as thin stripes and the eyes too round. Second look at the 3/4 blend:

- **Scalp.** Cornrows are now thick ridges (three columns raised 7.5 / 9.5 / 7.5 mm, one recessed groove of 2.2 mm, repeating every
  four columns, with the groove on the centre line as the parting) with alternating light and dark braid links every two rows;
  the front boundary is snapped to the hairline curve, so it is no longer stair-stepped.
- **Frame braids.** Twisted six-sided ropes (radius 10.5 mm, alternate corners 18 % smaller, every second ring turned by 30 degrees)
  along the hairline, from the parting down in front of the ears.
- **Hanging locks.** Rectangular ribbons (21 / 15 mm wide, 7 mm thick, tapering, gently waved) instead of round tubes, four of
  different lengths (10.4-17.8 cm).
- **Colour.** Hair darkened and cooled (0.78 / 0.74 / 0.92 of the earlier RGB) towards the sheet's near-black with a violet sheen.
- **Eyes.** The upper lid is lower (11.2 mm arch instead of 14 mm) and clips the iris, the iris is larger (radius 17.2 mm) and
  darker, the liner is thicker (4.4 mm at the lid root). Eye corners are unchanged (measured landmarks).

Runtime effect after this refinement: 41,244 triangles, 66,673 GLB vertices, 3.99 MB.

## How it was built

Mika's approved anatomical topology, 65-bone skeleton and shared cockpit pose supplied the internal starting point
(the master was copied under its new name before the first edit; `mika-blaze.blend` was never saved). Rebuilt for Driver
01: head, face (eyes, lashes, brows, four mouth states, closed-eye arcs), hair (cap with cornrow ridges, puff, band,
braids), earrings, headphone rings and emblems, all graphics, the crop top hem and emblem, the leg panels, the cuffs, the
charm, the skin form and every colour region. The jacket, sleeves, trousers, belt, gloves and sneakers keep Mika's
geometry, recoloured by region rules (face colour classes by position and normal). The head is a lofted skull with
analytic sculpting (nose, cheeks, brow ridge, lips, chin); face parts are draped on it with ray casts.

| Item | Value |
| --- | --- |
| Runtime mesh | one skinned primitive, 41,244 triangles, 66,673 GLB vertices, 3.99 MB; the 18 clips add 3.24 MB |
| Master | 129 mesh parts (leg panels and the jacket cut along planes for crisp colour blocks; `nose_detail` and `hair_cap_back` added in pass 3) in `DRIVER01_body/face/hair/cloth/acc`, rig `RIG_driver01` |
| Material | one opaque `Surface`; `Color` RGB = palette, alpha = surface code (0 emissive, .25 hair, .5 metal, .625 skin, .75 satin, 1 matte) |
| Skeleton | 73 deform bones, single root `root`, at most 4 normalized influences |
| Textures | none (vertex colours only) |
| Origin | seat/hip pivot; standing rest pose with the hip joints at the origin |

## Rig

Shared body bones (identical names and rest pose as Mika/Kira): `root`, `pelvis`, `spine_01/02`, `chest`, `neck`,
`head`, clavicle / upper arm / forearm / hand with three-bone fingers and thumbs, thigh / shin / foot / toe, `strap_01.R`
(belt charm). New for Driver 01:

- `puff_01..03`: three-bone chain up and back from the crown (the puff lobes are weighted by height).
- `braid.L_01..03`, `braid.R_01..03`: one chain per side, shared by both strands.
- Face switch bones. Pieces are authored **4.2 mm under the skin** (hidden) or on it (visible) and the bones translate
  them along local Y (forward): `face_eye_open.L/R` (visible, scale = wide / narrowed eyes), `face_eye_closed.L/R`
  (hidden arcs), `face_brow.L/R` (translate = raise, rotate = angry / worried), `face_mouth_smile` (visible),
  `face_mouth_grin`, `face_mouth_o`, `face_mouth_flat` (hidden). No morph targets: the project's skinned vertex program
  (`mika_skinned.vp`) has no morph path and bone switches are robust and cheap; the expression range is baked into the
  clips (see `expression_review`, frames 1 neutral, 13 smile, 25 excited, 37 focused, 49 surprised, 61 annoyed,
  73 victory grin, 85 wink; authoring action only, not in the Animation Set).

The seated base pose, the foot and hand targets and the chain lengths are stored as custom properties on
`RIG_driver01` (`base_names`, `base_q`, `base_l`, `base_chain`, `base_chain_pos`, `base_end_mats`) so clips can be
regenerated without the retired reference actions.

## Clips (24 fps, baked, one GLB each)

Authored by driving the bones in the live session: a two-bone IK keeps the hands on the grips (a rotating wheel model
about the real grip axis) and the feet on the pedals, spring follow-through drives the puff and braids, and the face
bones are keyed per frame; everything is baked to every frame, with no Blender-only constraint left in the export.

| Defold id | Frames | Loop | Requested name / use |
| --- | ---: | :---: | --- |
| `drive_idle` | 61 | yes | idle_race: breathing, 125 BPM head nod, blink, micro steering |
| `drive_left` / `drive_right` | 37 | yes | steer_left / steer_right (lean into the turn, head leads, wheel 17 deg) |
| `drive_left_hard` / `drive_right_hard` | 37 | yes | hard_left / hard_right (stronger lean, wheel 36 deg, focused face); right is its own clip, not a mirror |
| `drive_accel` | 20 | no | accelerate: pushed back, grin |
| `drive_brake` | 20 | no | brake: lurch forward, squint |
| `drive_boost` | 20 | no | boost: thrown back, whoop tilt, wide eyes, hair streams |
| `drive_hit` | 18 | no | hit: sideways jolt, wince, "O" mouth, head snap |
| `drive_airborne` | 37 | yes | jump: weightless bob, floating hair |
| `drive_land` | 20 | no | landing: compression, rebound, grin |
| `drive_spin` | 37 | yes | spin-out: dizzy head whip, wheel yanked |
| `drive_recover` | 24 | no | recover: head shake, composure, determined face to smile |
| `start_anticipation` | 49 | yes | start_ready: focused, looks left and right |
| `garage_idle` | 73 | yes | seated showcase: drums the wheel on the beat, wink |
| `stand_idle` | 73 | yes | standing presentation echoing the sheet's pose (V sign, hand on hip) |
| `victory` | 60 | no | victory: bounce, V sign, wink |
| `defeat` | 60 | no | defeat: slump, slow head shake, shrug, small smirk |

The Defold ids keep the roster's established `drive_*` scheme; the requested names above map one to one.

## Runtime

Defold 1.14.0, `/game/render/mika_skinned.material` (the shared skinned toon shader, despite its name; the same one Kira
uses), `model.play_anim` with `blend_duration` from `driver_motion.BLEND`, no texture, no extension.

- `game/content/racers.json`: `driver_01` with `animated` and `motion_clips` mapping the optional clips
  (`start`, `boost`, `airborne`, `land`, `left_hard`, `right_hard`, `spin`, `recover`). Drivers without a mapping keep the
  established behaviour exactly (unit-tested).
- `game/core/racers/driver_motion.lua`: new optional states, all pure logic. Hard steering: `|steer| > 0.78`, or a drift
  above 0.5, enters; it drops to the normal pose below 0.55 and to idle below 0.18; the 0.30 s hold still applies. A heavy
  impact (wall `>= 8` m/s, kart severity `>= 8`) is a spin-out for 0.9 s, then the recover one-shot, then the steady clip;
  medium impacts are still `drive_hit`; a hit cannot interrupt a spin. `view.lua` only passes `drifting`.
- Animation = visual reaction only: nothing writes to the kart or the physics.
- `tools/assets data` regenerates the model, animation set, factory, garage showcase factory and the race collections
  from `assets/presentation.json` (`driver-01`) and `racers.json`; never edit those by hand.

## Seat fit

The shared cockpit (grips at `±0.168, 0.27 up, 0.458 forward` of the seat point, footwell 0.60 forward, floor 0.54 down)
is unchanged. The puff reaches 0.25 m behind the spine axis and sits above the rear wing posts of the Riff Runner.
**Contact sweep (live Blender, BVH overlap against the Riff Runner mesh, six frames each of idle, both hard steers, boost,
hit, spin, landing, victory, acceleration and airborne): hair, head, ears, earrings and headphones never touch the kart
(0 overlapping polygons).** The puffy sleeves and cuffs and the waist overlap the cockpit walls and seat by a roughly
constant amount in every clip, idle included (the shared seat fit's baseline); in the engine captures that part sits
inside the kart body and nothing shows through. Hands stay on the grips except in `drive_spin` (worst 1.4 cm) and
`victory` (the raised arm, by design). The sweep covered the Riff Runner only; the other four karts share the cockpit, but
a future kart needs the same check.

## Evidence

Read-only: `art_quality.inspect(..., require_rig=True)` and `check_driver_clips` (one mesh, one material, 73 joints
under one root, 18 clips on the full skeleton); `tests/driver_motion.lua` and `tests/racers_view.lua` extended for hard
steering, spin and recover; `./tools/validate`, `./tools/defold build`, `./tools/defold smoke`. In the engine (software
renderer, silent): `tools/render_audit/capture.py --driver driver_01 --kart riff_runner --views none --showcase 1,2,3,4
--config racing.review_clip=<clip>` for every clip, plus grid and chase-camera captures. Re-export recipe: join evaluated
copies of the `DRIVER01_*` parts into one `Surface` object (limit 4 influences, normalize), export GLB with
`export_vertex_color='NAME'`, `export_vertex_color_name='Color'`, `export_skins`, no animations; export each action with
`ACTIVE_ACTIONS`, `export_force_sampling=True`, `export_optimize_animation_size=False` and only the rig selected.

## Known deviations

- The face is stylised cleaner than the painted sheet (flat toon shader, vertex-colour skin form, no texture): the
  sheet's soft cheek modelling, lip gloss, the glossy eye highlights and the hair-strand detail are approximated, not
  reproduced. In the 3/4 blend the eyes, brows, nose, mouth and chin overlap the sheet within a few millimetres; the eye
  is still a little rounder than the sheet's narrower almond, the nose reads smaller in 3/4, and the lower face is a little
  narrower than the painted cheek volume.
- The resting expression is the open smile; the broader laugh (`mouth_grin`) appears in boost / victory / garage.
- The scalp is still the weakest part, but much closer: thick cornrow ridges with braid links, a twisted frame braid along the
  hairline and ribbon locks. The rows run straight front to back, while the sheet's sweep from the parting and curve over the
  temples; the frame braid is a single rope, the sheet's is a thicker double braid; the hanging locks are shorter and
  straighter than the sheet's loose waves.
- The puff silhouette follows the sheet (front and side overlays), its 44 lobes are smaller and more numerous than the
  sheet's 25 or so large clusters, and in the engine it reads darker and more violet than in Blender.
- The in-game 3/4 view (`racing.showcase=14`) is a plain 3/4 camera without the sheet's 20 degree head roll, so Blender
  and sheet use the same camera, the engine view only approximately.
- Headphones hang on the collarbones like the hero view and the turnaround; close-up 3 (headphones over the ears) is not
  modelled, there is one placement only.
- The legs and sneakers still use the shared seated skeleton: the trousers are baggier and the stance narrower than the
  standing sheet, the sneakers less chunky (all of that sits in the footwell in the game).
- Whites read slightly lilac under the Iron Chorus lighting (shared shader and sky, same for every driver).
- No LODs (none is consumed at runtime); the figure is 41.2 k triangles, below the 47 k of Mika.
- GPU frame time with twelve of these on screen was not measured (the captures ran on the software renderer).

## Adding driver 02-12 the same way

1. Reference sheet to `assets/blender/references/` and `golden-sample.json` (hash, provenance).
2. Copy the closest master under the new name before the first edit; reshape / recolour parts, keep the 73-bone layout
   (add hair or accessory chains, never rename shared bones) so seat fit and clip data carry over.
3. Clips with the shared ids; reuse the rig's `base_*` properties as the seated pose.
4. Add one `presentation.json` entry (`driver-NN`), one `racers.json` driver (`motion_clips` for the optional clips), a
   personality and an unlock; run `./tools/assets data`, `./tools/validate`, `./tools/defold build`, `smoke`.
5. No `if driver == ...` anywhere: ids, clips and capabilities come from data.

Safe Qwen tasks: display name, accent colour, personality values, clip thresholds in `driver_motion.lua` (with the unit
test). Needs Codex / Claude: anything that changes the skeleton, the skinned shader or the clip contract.
