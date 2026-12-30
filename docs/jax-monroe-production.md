# Jax Monroe + Punk Rock Kart: production record (Driver 07)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

> **Superseded on 2026-11-09:** the driver and the kart of this record were replaced in place by the true low-poly build (new Blender model, new 50-joint rig, 29 clips plus the podium clips, a fixed pair with its own cockpit), which is registered in `racers.json`. The current state is [jax-monroe-lowpoly-rebuild.md](jax-monroe-lowpoly-rebuild.md); the text below describes the first, unregistered pass.

Repository snapshot, 2026-11-05: these reference files, exported assets and component resources are retained as production work in progress. The current canonical `game/content/racers.json` keeps Jax on its registered placeholder mapping; it does not assign these Jax/Punk Rock exports. Registration and capture notes below describe the earlier production sessions. Versioning these files does not activate a new driver or kart, or close the documented quality gates.

Binding workflow: [3d-asset-pipeline.md](3d-asset-pipeline.md). Art authority: [art-style.md](art-style.md). Method and traps come from the earlier sets
([zoe-volt-production.md](zoe-volt-production.md), [rhythm-kaur-production.md](rhythm-kaur-production.md), [nia-solara-production.md](nia-solara-production.md),
[art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)); the rubric is the `riff-racers-reference-to-3d` skill.

**Status 2026-10-31: modelled, rigged, animated (28 clips), exported, registered, captured in the engine (two sessions). `MODELING`, nothing is `APPROVED`.**
Own estimate after the second session (owner order "mach weiter bis wir 80 bei allen haben"), **not a rating, no human has approved anything**: driver about **65/100**,
kart about **68/100**, neutral face about **60/100** on the skill's rubric (tables below; session 1 ended at 58 / 55 / 55). The owner's 80 and the brief's 90 were
**not reached**; the quality gate is **FAIL**. Everything the brief lists as a delivery is either present with evidence or marked **NICHT GETESTET** in the checklist at the end.

## Phase 1: inventory and start state

- Repository: branch `main`, clean tree at the start (`git status` empty), HEAD `df681fc` (Zoe Volt). Nothing was overwritten; Zoe's work file was **forked**, not edited
  (`build/scratch/jax-monroe/jax-monroe-work.blend`, saved as a new file before any change).
- Roster check against the confirmed list: `docs/roster.md` row 07 `jax_monroe` / Jax Monroe, `racers.json` `roster_index 7`, `~/Pictures/AI-Generated/drivers/roster.json` entry "Jax Monroe, Punk Rock".
  **No conflict.** Found and left alone: the old placeholder driver asset `jax_riot` (`jax-riot.glb`, listed in `placeholders.driver_assets`, still paired with `riff_runner`/`ironclad`
  in `docs/roster.md` rows 02 and 08) and the race entry `jax_monroe` + `groove_machine` (a placeholder pairing). The kart pairing is now carried by `kart_asset: punk_rock_kart` on the driver
  (a defined kart asset wins over the placeholder pairing, `tests/roster.lua`).
- Reference inventory (all in `~/Pictures/AI-Generated/drivers/jax-monroe/`, all dated 2026-10-23, SHA-256 in `build/scratch/jax-monroe/ref/SHA256SUMS` and in
  `assets/blender/references/golden-sample.json` as `jax-monroe-*`): `character/` hero (`b1e6fd77...`, frozen), front, side, back, three-quarter, `blueprint.png`; `vehicle/` hero
  (`dedcfaee...`, frozen, `kart/hero.png` is the same file), front, side, back, top, `materials.png` (not used), `blueprint.png`; `design-spec.json`, `qa.json` (PASS 81, REVIEW_REQUIRED 0, FAIL 0),
  `validation.md`, `review.json`, `summary.md`, `repair-log.jsonl`, `generation-log.jsonl`, `design-overview.png`.
- **Approval status (honest):** the validator says PASS and `roster-status.json` says PASS, but `review.json` holds only two sign-offs (vehicle front and back) that were given
  as "delegiert an Claude auf Anweisung" ("kannst du alles auf pass setzen") on 2026-10-23. That is the same bulk sign-off as for every earlier driver, **not a human visual review of the
  views**. The brief says to stop at a missing approval; the earlier sets continued on exactly this basis and the owner accepted that, so the references were adopted as frozen
  and the production started. This is reported as an open point below. Nothing was regenerated, no hero was touched, `imgai` was not run (no approval was missing in the
  sense of the brief: the files exist, are hashed and the validator passes).
- **Palette conflict (decided):** the brief's Charcoal / Safety Orange / Dirty Ivory / Petrol Teal / Worn Nickel is explicitly "only if no approved palette exists". The approved references use
  black `#141416`, white `#F2F2EE`, red `#D42A2A` and acid yellow `#D8F218`; the **approved palette was used** (measured medians of the art: black (34,33,32), white (227,224,222), red (173,21,31),
  yellow (227,233,12), skin (215,163,124)). Likewise the brief's "no spikes" principle is overruled where the approved hero shows a **white spiked mohawk ridge on the helmet**: it is modelled
  as seen, as short, functional-looking faceted blades fixed to the shell (no loose chains, no spiked props on the kart other than the small yellow wing tips of the hero).
- Directory layout: the project's existing layout was kept (`character/`, `vehicle/`, `kart/`, `_candidates/`), plus the sub-folders the brief asks for (`blender/`, `renders/`, `reports/`,
  `character/hero|blueprints|validation`, `kart/hero|blueprints|validation`) were created next to it.
- Tools: `imgai` was not needed. Blender 5.2.2 LTS with MCP for Blender add-on 1.8 (protocol 13, `get_addon_status` up to date, safe mode on, all generators and libraries off). No Local 3D Forge,
  TripoSR or generator was called. Defold MCP was not used (builds through `./tools/defold`, so no MCP build can overlap).

## References: what the art says

- **Character:** wiry man, tan skin, long angular face with a narrow chin, thick slanted brows (angry look) over big white eyes with dark brown irises, a wide grin with teeth (the left corner
  higher, a cheek dimple), asymmetric short dark hair that pokes out only at the front above the brow, black open-face helmet with a short fixed peak, a round headset knob on each side,
  chin strap, a **white spiked ridge** with a **red centre stripe** (front) and **red side arcs** (side view); red scarf around the neck with a long torn tail; black jacket with **white asymmetric slash
  panels** (front: V chevron on the chest plus a diagonal band on the right; back: one long diagonal band), red pauldrons, **yellow dashed stitching**, a **yellow safety-pin badge** on the left chest,
  studded wrist band, fingerless black gloves, studded belt, black trousers with white angular knee patches and yellow side stripes, chunky black boots with white laces and white soles.
- **Kart:** short, wide and angular: white nose cone with two red stripes, wide black front wing with yellow end spikes, exposed grey tube frame with yellow bolts and joints, black bucket seat
  with red piping, rear horizontal engine with two silver exhausts, black pods with white/red slash panels and a yellow rear block, a rear wing, black tyres with yellow hub accents.
- **Conflicts decided:** (1) the side view shows a long low pod, the top view a wider body: side wins for length, top for width (the top view is not a second wheelbase). (2) The hero shows a
  small spoiler on the engine, the side view a big plate: a swept two-element wing was built (the BACK reference shows two separate horn-like wings). (3) The BACK character view
  has the hands lower and the legs wider than the front (different pose): front and side decide the body, the back view the back of the helmet and suit panels.

## Method (Blender 5.2.2, MCP for Blender, safe mode)

Work file `build/scratch/jax-monroe/jax-monroe-work.blend` (git-ignored); collections `JM` (driver), `JM_RIG` (`RIG_jm`, 50 bones: the shared project rig of the earlier sets without the
hair chains plus a three-bone scarf-tail chain), `JKART`, `JKART_templates` (wheel/steering templates, hidden in the viewport and the render), `REF_jm` (image empties), `JM_cams`.
Reference images are locked image empties (not selectable, not rendered, not exported); orthographic cameras `CAMo_front/side/back` (576x768, front 2.4716 / side 2.3803 / back 2.437 mm per pixel
from a 1.74 m crown-to-sole figure; hard measurement: the standing front blueprint), face cameras `CAMf_front/side` (4x crops of the reference), kart cameras `CAMk_side/top` and a hero-style
perspective camera. Every round: render the live geometry, overlay or place it next to the reference, list the gaps, change the mesh, render again (`overlay.py`/`sheet.sh`,
`fcmp.py`, `sbs.py`, `ksheet.sh`). Helper code is in `build/scratch/jax-monroe/code/` (`lib.py`, `panels.py`, `kartlib.py`, `jsolver.py`, `jclips*.py`).

## Driver

- `assets/processed/drivers/jax-monroe.glb`: one skinned `Surface` mesh, **20,772 triangles**, 50 joints, `COLOR_0` alpha = surface code (0 emissive, .25 hair,
  .5 metal, .625 skin, .75 satin, 1 matte), at most four influences per vertex, 0 unweighted vertices, seated pose as the bind pose (Defold shows the bind pose after a once-clip).
- Head: 3008-vertex loft from profile tables measured on the references with Gaussian relief (nose bridge and tip, alae, philtrum, brow ridge, eye sockets, cheekbones, lips, chin). Face decals
  (eyes with sclera, iris, pupil, highlight and a lash band with a flick; slanted thick brows; a grin with gum, teeth and lips) are ray-cast onto the head in the rest pose and weighted to
  `eye.L/R`, `brow.L/R`, `mouth.C/L/R/D`. **Every open decal was oriented against its host** (`find_nearest` + normal check, second pass reports 0) after the first engine capture
  showed that culling hides inward faces (the face vanished); QA is a backface-culling render.
- Helmet: 12-column x 14-row shell (double-walled), a fixed peak, ear cups with knobs, chin-strap tubes, 11 white/grey spikes along the ridge and a dark hair tuft cluster at the front; red/white
  stripes are ribbons projected onto the shell (the first version coloured shell faces by position and showed stair steps).
- Body: torso, legs and sleeves as lofts with measured tables, bare forearms, studded wrist bands, black fingerless gloves with skin fingertips on a 4-finger + thumb hand, belt with studs, pauldrons as
  stacked red caps, a red scarf (neck wrap, front drape, three-bone tail), white slash panels, **dashed yellow stitching** (dash ribbons projected along polylines, plus a second wider
  pass), knee patches front and back, back pockets, leg stripes, laced boots with white soles and straps. All panels are projected ribbons/patches (a patch system with weights copied
  from the host mesh by nearest vertex).
- 28 clips in `assets/processed/drivers/jax-monroe-animations/` (30 fps, baked, times shifted to start at 0, frame counts from the `driver_motion.lua` contract: accel/brake 25, hit 22,
  hits left/right 24, angry 95, victory 104, defeat 80, victory small 54, victory stand 111, drift exits 22, brake hard 24, steering/drift loops 48, idle 90, garage 120, start 60, holds 60).
  Personality as briefed: relaxed shoulders with an alert look in the idle; angry reaction = quick flinch, provocative side look towards the rival, a small defiant fist gesture, a cheeky grin
  afterwards; seated victory = raised fist and a broad grin; standing victory = crouch, short jump, "rock on" horns with the right hand, proud pose; defeat = annoyed tension, head shake,
  slump, defiant straightening. Steering and drift keep both hands on the rim (grip solved on the wheel ring).
  The runtime's clip contract has no separate expression clips: Focused / Happy / Angry / Sad are **bone channels inside the clips** (blink by eye scale, brows, mouth).
- Session 2 (2026-10-31) changes: the face decals were rebuilt from the front/side face crops (narrower slanted eyes with a dark iris, thick slanted brows, a wider grin whose
  lips follow a measured curve, nose tip lifted 1 cm, chin widened), ears and temple hair were added, the helmet got a peak, side decals (red wedge, yellow reflector line), wider red/white
  centre stripes, bigger white crest blades, a rounder rear lower edge and smooth shading; red shoulder yokes (`SH_yoke_L/R`) replace the pauldron blobs; the suit got a skin V-neck,
  chest wedges, a safety pin with loop, red sleeve stripes with white piping, a white back band with red yoke patches and bold yellow leg stripes (all ray-cast patches, weights from the host,
  orientation pass after every build). Vertex-colour ambient occlusion is baked into `Color` (`ColorBase x AO`, BVH ray test, 20 rays) for the driver and the kart; the export copies carry
  only `Color`. The skin is painted in vertex colour (warm tan base, blush on the cheeks, shadow in the eye sockets under the brim, at the nose wings and under the nose, a laugh line, a darker jaw underside), the brows are 32 percent thicker and the red yokes only cover the shoulder caps (the collar stays black as in the art). Laces (white zigzag ribbons and eyelet bars on both boots) and cloth-fold bulges (elbows, knees, hips, waist; the draped patches were moved with them) were added at the end. The defeat clips (`defeat`, `defeat_hold`) now close the mouth (`mouth.C` scale, `mouth.D` and the corners move) instead of keeping the grin; engine capture `jxclip-defeat` shows the clenched mouth.

## Kart

- `assets/processed/karts/punk-rock-kart.glb`: **3,268 triangles**, plus `-wheel-front.glb` / `-wheel-rear.glb` (812 each) and `-steering.glb` (416; the ring lies horizontal, the game tilts it about X).
- Layout (Blender, metres): wheelbase 1.455, track +-0.60 front / +-0.62 rear, front tyre R 0.19 x 0.20, rear tyre R 0.225 x 0.25, front wing 0.59 m ahead of the front axle, length about 2.3 m,
  seat back top at 0.88 m; wheelbase and length from the side blueprint (434 px for the wheelbase at 3.3525 mm/px). Registered wheels (Defold x, up, forward): front +-0.60 / 0.19 / 0.58,
  rear +-0.62 / 0.225 / -0.875, steering wheel hub {0, 0.60, 0.23} tilt -58, max angle 92, seat {0,0,0}.
- Parts: loft nose with ray-cast white and red stripes, one-piece chevron front wing with a raked white flap and red stripe, a second flap, end plates with yellow edges and yellow spikes,
  chin splitter, wedge side pods with white/red slash panels and a yellow rear block, tube frame (lower rails, roll hoop, stays, wishbones, rods, steering column) with yellow knuckles at every joint,
  bucket seat with bolsters, shoulder wings, headrest and red/white piping, rear cylinder engine with yellow bands, an air box, a block, two steel exhausts with yellow tips, a swept
  two-element rear wing with a white leading edge, red stripe, end plates and pylons, bumper beam with red inserts, wheels with a tyre profile, a yellow-ringed rim, five spokes and a brake disc.

- Session 2 (2026-10-31) changes: the pods are lofted solids (chamfered edges, white top, black underside, yellow rear plates with bolts, red/black/white decals draped on them), the nose is a
  faceted dome loft with a white centre blade, red and white flank ribbons and a yellow chevron, the front wing is a bevelled chevron with a raked white flap, an upper black flap, end plates and
  yellow V fins, the rear got two swept fins plus pod horns (white with a red stripe), the seat was rebuilt (bolsters, shoulder wings, headrest, red piping), two coil-over dampers per side
  (damper body, rod, yellow seat ring, red spring, yellow cap) and the tyres have a five-spoke silver rim with a yellow hub cap. Smooth shading is set on tubes, seat, tyres and engine parts.
  The kart body is now about 11.2k triangles (wheels 968 each, steering 416). Later in session 2: the rear engine became a lateral drum (axis along x) with yellow bands, cooling ribs, a red cap and an elbow pipe, two yellow-striped mufflers with silver tips flank the box, the rear fins moved outwards so the engine is visible from behind, and the nose got a yellow chevron.

## Fit and animation checks (done)

- Seat pose solved by the project's solver adapted to this rig (pelvis (0, 0.17, 0.375) pitch -12, hub (0, -0.23, 0.60), tilt -58, ring 0.125, feet (+-0.11, -0.50, 0.17));
  arm reach 0.443 of 0.463 (tight, no slack for a wider wheel).
- Per-frame motion limits for hands, forearms, head, feet and pelvis checked for all 28 clips (as in the earlier sets): 25 clean; `victory` forearm 0.073 (limit 0.055) and both
  `drive_hit_*` head 0.048 (limit 0.045) exceed the limit slightly and were **left** (fast punch and fast flinch by design).
- Collision test (BVH triangle pairs, driver groups against kart parts, 8 clips at selected frames): the helmet touched the roll hoop in the first fit, the hoop was moved back 5 cm and lowered
  by 19 percent: helmet/shell against the hoop now 0 to 6 pairs in the driving clips, **14 to 34 in idle, defeat and victory** (the hoop's cross tube passes through the back of the helmet by
  a few millimetres, not visible from the gameplay camera, **not fixed**). Flat contact overlaps (padded seat) are many: arms against the seat about 530, torso against the seat about 260,
  legs against the nose cowl about 250 (the legs go into the closed nose, hidden), scarf against the seat about 130. These were not resolved (no resolve pass was written); in the
  engine captures nothing reads as clipping from the gameplay and showcase cameras except the shin in the standing-victory capture that stands inside the seat.

## Engine evidence (Defold 1.14.0, `build/evidence/art-benchmark`)

- `jx1` (first slice), `jx2b`, `jx3` (face with correct normals, red/white helmet stripes), `jxclip-*` (angry left, victory, defeat, victory stand, drift left, left hard, start anticipation) and
  `jxw-*` (clear, heavy rain, snow) show the model in the real game on the desktop (Vulkan on the iGPU).
- Seen in the captures: pose, wheel contact, hands on the rim, steering wheel, wheels and wing read; the hair-pointing helmet reads as a punk helmet; the face is readable at showcase
  distance with a grin; **not good:** the kart still reads as a blockout (flat plates, simple cylinders, no bevels), the rear wing is two flat planes, the helmet's lower cheek corners read as
  black flaps in the three-quarter view, the defeat clip still shows a grin (the grin is baked into the mouth strips, the sad channel only moves the corners), the hero's glossy black
  suit with white slash plates is much busier than the model, the red scarf reads as a block at gameplay distance.

## Correction log (before / after, measured)

| Region | Before | Change | After |
|---|---|---|---|
| Legs and stance | straight pillar tubes, front/side/back IoU 0.502 / 0.472 / 0.410 | profile table fed to `itp()` was descending and returned the first row; tables sorted ascending, leg centre line and radii rebuilt | 0.602 / 0.477 / 0.547 |
| Boots | none | shafts, uppers, soles | 0.683 / 0.581 / 0.613 |
| Suit panels | plain black lofts | white slash panels, knee patches, stitching, stripes, pockets as projected patches | 0.771 / 0.735 / 0.697 |
| Shoulders, neck, waist | none | pauldron caps, scarf, belt, cuffs, wrist bands, gloves | 0.789 / 0.755 / 0.712 (final 0.787 / 0.752 / 0.709 after the face/helmet polish) |
| Face | first head with no features: a mannequin | eyes, brows and grin as ray-cast decals, then rebuilt with larger lids, thicker slanted brows, gum, teeth and lips; scarf lowered 4 cm so it no longer covers the chin | readable grin at showcase distance (`renders/h4`, `h5`, `h6` comparison sheets) |
| Face visibility in the engine | first engine capture: one eye missing, mouth gone | 154 + 170 + 110 inward-facing decal faces (eyes, mouth) flipped by the host-normal pass (`find_nearest`), 0 left | face correct in every engine capture after `jx3` |
| Helmet colours | stair-stepped colour blocks on the shell | stripes rebuilt as ray-cast ribbons on a plain black shell | clean red/white stripes (`jx3` and later) |
| Seat fit | legs hung 0.32 m below the kart (leg weights inverted) | weights `1 - k` fixed, decal weights copied again | legs reach the pedals, feet at z 0.03 to 0.15 |
| Helmet against the roll hoop | 86 triangle pairs in idle | hoop moved back 5 cm, lowered 19 percent | 14 to 16 pairs in idle, 0 in the steering/angry/start clips, up to 34 in victory/defeat (open) |
| Kart silhouette | blockout k0: side IoU 0.434 / top 0.497 | wheels, seat, engine, floor, nose, pods, wing | k1 0.636 / 0.670, k2 0.635 / 0.709, k3 0.679 / 0.704, final 0.680 / 0.719 |
| Kart cowl | cowl lower than the knees | cowl raised along y up to +17 percent | legs inside the cowl, wheel hands reachable |

These are silhouette numbers and counted overlaps; they are **not** evidence for a high rating.

## Validation (2026-10-30 / 31)

- Run 1 (installed == exported state, `build/scratch/jax-monroe/validate-1.log`): `validate.py` **failed** at `tests/racers_view.lua:380` with "Unknown race entry driver/kart". Cause: the test
  picks the driver that shows the `driver_01` placeholder figure through the roster (`showing("driver_01")`); the placeholder pool is assigned by roster slot (`pool[(slot-1)%6+1]`), and slot 7
  (Jax) was the last official driver on that figure (slot 1 is Mika's), so with Jax owning his model **no official driver shows the `driver_01` figure any more** and the helper returned nil.
  Not a model or asset defect; the test was changed (`tests/racers_view.lua`, `showing()` borrows the first placeholder driver for the test only and restores its view afterwards).
  Quick re-run of `gameplay`, `roster`, `racers`, `driver_motion`, `racers_view` and `racers_tyres` through the project's Lua runner: all PASS (`ROSTER PASS: 1776 assertions`, `RACERS VIEW PASS`).
  `validate.py` stops at the first failure, so the Lua sections **after** `racers_view` did not run in run 1.
- Run 1 also ran the rest of the chain: unit tests **244 OK** (`unittest discover`, 171 s) and `./tools/defold smoke` **RUNTIME PASS** (five drivers, Bullet ground/ramp queries, three valid laps).
- Run 2 (`validate-2.log`, same assets): `validate.py` again in full after the test fix: **`VALIDATION PASS`** (track, licenses, source hashes, 329 Lua files, world config and gameplay; `validate.py exit 0`). The 244 unit tests and the smoke run were **not repeated** after the test change (assets identical to run 1; the unit suite does not load `tests/racers_view.lua`; the smoke run starts the game, not that test).
- Run 3 (**final state of session 2**, `validate-4.log`; installed assets == exports of 2026-10-31 07:33, driver 31.6k and kart 11.2k triangles, new defeat clips): `validate.py` **`VALIDATION PASS`**
  (track, licenses, source hashes, 329 Lua files, world config and gameplay; `validate.py exit 0`; the line `SAVE ERROR: staged save rename failed: fixture error` in that log is the output of a
  deliberate fixture test, not a failure), `unittest discover` **244 tests OK** (173 s), `./tools/defold smoke` **RUNTIME PASS** (five drivers, Bullet ground/ramp queries, three valid laps).
  Engine captures of the same state: `jx11` (showcase, grid, racing), seven `jxclip-*` clips (angry, victory, defeat, standing victory, drift, hard left, start) and `jxw-clear/rain/snow`, all `CAPTURE PASS`.
- Run 4 (**very last state**, `validate-5.log`; installed == exports of 2026-10-31 09:02, driver 31.6k and kart 11.2k triangles, painted skin, thicker brows, shoulder plates only over the shoulders): `validate.py`
  **`VALIDATION PASS`** (`validate.py exit 0`), `unittest discover` **244 tests OK** (176 s), `./tools/defold smoke` **RUNTIME PASS**; engine captures `jx12`, the seven `jxclip-*` clips and `jxw-clear/rain/snow` all `CAPTURE PASS`.
  This supersedes run 3 for the asset state; run 3 (`validate-4.log`) validated the state before the skin/brow/shoulder change.
- **Not run:** `./tools/defold input-smoke` (no input or controller change), the GPU frame-time benchmark with twelve driver/kart sets (**NICHT GETESTET**, no numbers exist), a weather capture with thunderstorm (clear, heavy rain and snow were captured; thunder and cloud were not).

## Scores (honest, own, preliminary; rubric of the brief; after session 2)

| Character | Max | Own | Reason |
|---|---:|---:|---|
| Silhouette and proportions | 20 | 11 | IoU (rest pose, silhouette only, not evidence of a high score) front 0.789 / side 0.739 / back 0.722; body lofts still simple, hands small, torso boxy, scarf block |
| Face and helmet | 25 | 16 | helmet, peak, spikes, stripes, side decals and ears recognisable; face rebuilt from the crops, grin and brows still decal-based, three-quarter view not matched |
| Racing suit and protectors | 20 | 14 | yokes, chest wedges, pin, sleeve and leg stripes, back band, stitching placed from the references; no cloth folds, panels are flat ribbons on smooth lofts |
| Boots, hands, details | 10 | 7 | boots with ribbon laces and eyelets, studded wrist bands, gloves; fingers thin, no glove panels |
| Materials and colours | 10 | 8 | approved palette, surface codes valid, baked vertex AO; no gloss (the engine material has no specular for this set) |
| Multi-view consistency | 10 | 6 | front/side acceptable, back and 3/4 weaker |
| Premium low-poly quality | 5 | 3 | smooth helmet/tubes, still blockout-level in the lofts |
| **Total** | 100 | **65** | |

| Kart | Max | Own | Reason |
|---|---:|---:|---|
| Silhouette and dimensions | 20 | 13 | side IoU 0.741-0.766, top 0.757 (final export state), wheelbase from the blueprint, rear still differs from the art |
| Nose and body | 20 | 13 | nose dome loft with ribbons and chevron, lofted pods with decals and horns, wing flaps; panels are draped ribbons, no real bevel detail |
| Chassis, suspension, wheels | 20 | 14 | tube frame with knuckles, coil-over dampers, spoked silver rims, brake discs |
| Cockpit and seat | 10 | 7 | rebuilt bucket seat with piping, dash still one slab |
| Engine, exhaust, rear | 15 | 11 | lateral drum with bands, ribs, red cap and elbow pipe, striped mufflers with silver tips, swept fins; no chain/drive detail, no louvre box |
| Materials and colours | 5 | 4 | |
| Multi-view consistency | 5 | 3 | |
| Premium low-poly quality | 5 | 3 | |
| **Total** | 100 | **68** | |

Neutral face on its own: about **60/100** (rebuilt Gaussian-relief head with ears, decal eyes/brows/mouth, nose and chin corrected against the crops; the three-quarter
camera was not solved from landmarks and the lips/teeth are still flat strips). **The owner's 80 and the brief's 90 are not reached; the gate is FAIL.** The rubric asks for a human
review for the final acceptance; none happened.

## Open points and next concrete step

1. Human review of the references (the sign-off is the bulk delegation of 2026-10-23) and of the model; nothing here is approved.
2. To reach 80 honestly (own estimate of the gap): kart rear (a real engine box with the louvres and the pipe, chain guard, a rear diffuser with yellow inserts, the exhausts at the
   bumper corners), front brakes and arms, nose and wing edge bevels (the pods and the nose are lofts, not bevelled solids); driver hands (finger thickness, glove panels), cloth
   folds (extruded panels instead of ribbons), a rounder, softer jaw and a lip/teeth mesh instead of strips, a solved three-quarter face camera, laced boots with real laces.
3. Resolve the helmet/hoop cross-tube overlap (14 to 34 pairs in idle/victory/defeat, measured in session 1; not re-measured for the new helmet) and the leg/seat overlaps with a collision-correction pass.
4. Run `validate_review.py` with a schema-v2 manifest (not written for this set).

## Final checklist (ticks only with evidence)

- [x] Inventory of found files, hashes and approval status: this document, `reports/reference-SHA256SUMS`
- [x] Hero art with hash (character `b1e6fd77...`, vehicle `dedcfaee...`), status: frozen, delegated sign-off only (**not human-approved**)
- [x] Blueprints and validator protocol (`qa.json` PASS 81, `validation.md`) copied to `character/validation` and `kart/validation`; manual visual check done at reference-reading time
- [x] `.blend` with object/rig structure: `blender/jax-monroe-work.blend` (collections JM, JM_RIG, JKART, JKART_templates, REF_jm, JM_cams)
- [x] Multi-view sheets: `renders/fin_sbs.png`, `fin_sheet.png`, `fink_ksheet.png`, face comparisons `h4`-`h6`
- [ ] Detail comparison sheets for every region (face/helmet done; shoulder/hand/boot, kart nose, seat, steering, engine/rear only visible in the full-body and engine captures) - **partial**
- [x] Before/after mesh correction log for the problem regions (table above)
- [x] Separate honest 100-point tables for character and kart (**65 / 68 after session 2, face 60, gate FAIL**)
- [x] Seat fit and animation overview: seat solved, 28 clips baked, per-frame speed check, BVH overlap counts; **hand contact measured against the rim only by the solver's grip offsets, no vertex-to-rim distance measurement was made (NICHT GETESTET)**
- [x] GLB export and import details: one `Surface` mesh, `COLOR_0` alpha codes, 50 joints, 0 unweighted, installed bytes equal to the exports (`cmp`), Defold loads and plays all clips in the captures
- [x] Defold test records: `validate.py` PASS (run 2), 244 unit tests OK, smoke RUNTIME PASS (run 1), engine captures for the showcase, the gameplay camera, seven clips, clear/rain/snow weather
- [ ] Facial expressions tested in the engine: angry, happy and sad channels appear in the angry/victory/defeat captures (the defeat clip now shows a clenched mouth instead of the grin, `jxclip-defeat`); **Focused and Disappointed were not checked separately**
- [ ] Collision against rivals, angry cooldown with the grudge system: **NICHT GETESTET** (the reaction clips exist and are registered; the cooldown logic is the shared project code)
- [ ] Sunshine, rain, thunder, snow: clear, heavy rain and snow captured; **thunder NICHT GETESTET**
- [ ] 12 driver/kart sets performance: **NICHT GETESTET**
- [ ] Triangle budget: driver about 31.6k (orientation 6-10k) and kart about 11.2k (8-14k): driver over, kart inside; **not measured against draw calls or frame time**, no geometry was removed (the extra patches, laces and yoke plates added about 11k driver triangles)
- [ ] Both assets >= 90/100 (brief) or >= 80/100 (owner, session 2): **no** (65 / 68, face 60)
