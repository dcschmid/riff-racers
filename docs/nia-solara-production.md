# Nia Solara + Indie Pop Kart: production record (Driver 04)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

> **Superseded on 2026-11-10:** the driver and the kart of this record were replaced by the true low-poly rebuild (new Blender model, new 34-joint rig, 29 clips plus a hand brake clip and the podium clips, a fixed pair with its own cockpit). The current state is [nia-solara-lowpoly-rebuild.md](nia-solara-lowpoly-rebuild.md).

Binding workflow: [3d-asset-pipeline.md](3d-asset-pipeline.md). Art authority: [art-style.md](art-style.md). Method and mistakes to avoid come from the earlier sets:
[art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md), [kira-pulse-production.md](kira-pulse-production.md), [tex-rivers-production.md](tex-rivers-production.md).

**Status 2026-10-26: modelled, rigged, animated (28 clips + 4 face actions), exported, registered and captured in the engine. `MODELING`, nothing is `APPROVED`.** Own estimate (not a rating, nothing here is an
approval): driver about 79/100, kart about 78/100 after round 12 (the owner asked for about 80); the target of 90 was **not** reached (quality report at the end). The owner has not seen this set yet.

## References (adopted, not redesigned)

`~/Pictures/AI-Generated/drivers/nia-solara/` (roster build of 2026-10-23, hero art frozen by SHA-256 in `design-spec.json`). Copies and checksums: `assets/blender/references/nia-solara/`,
registered as `nia-solara-*` in `assets/blender/references/golden-sample.json`. The folders `blender/`, `renders/`, `reports/` exist next to the references. No view was regenerated, no hero was changed,
no image pipeline was installed or re-run. `vehicle/materials.png` is unusable (it shows chibi figures) and was ignored.

- **Existing validation:** `qa.json` / `review.json` say PASS, the back view and the kart front view carry the delegated sign-off of 2026-10-23. Re-checked by eye on 2026-10-26 (front/side/back, three-quarter, hero;
  kart front/side/back/top/hero): usable as geometry references. This is a reference sign-off, not an approval of the model.
- **Palette:** the prompt's coral/mint is only a suggestion; the approved art uses apricot `#F4A261`, cream `#F6EBD3`, petrol `#176B7A`, soft yellow `#F2D56B`, blue seat `#2D6F9B`, navy tyres. Those were used.
- **Design facts:** cream open-face helmet with ONE apricot stripe (the front view shows two; the design spec says one), star decal, brass studs, curly brown bob (no ponytail, the hero's ponytail is ignored), apricot cropped
  jacket with cream sleeves and a petrol yoke, apricot sleeve stripe with petrol piping, wide petrol trousers with yellow side stripes and cuffs, yellow wrist watches, teal shoulder bag on the RIGHT hip, cream/apricot
  high-top sneakers. Kart: closed faceted apricot nose with two cream stripes, big front wing, faceted headlight pods with pale lenses, tall cream side pods, navy tyres with yellow five-spoke rims, blue bucket seat
  with apricot shell, rear engine with cylinders, apricot hoop.
- **Conflicts decided:** seat colour differs per view (hero navy, front blue, top teal, side apricot) -> blue cushion, apricot shell; kart wheelbase: side view 1.215 m wins over the top view; steering wheel plane: the top
  view shows 35 degrees from horizontal, the model uses 32 degrees (a flatter ring made the hands lie along the rim); front blueprint wins for widths and head size, side for depths.
- **Scale (per-view mm/px from the silhouette masks, figure 1.70 m):** front 2.3416, side 2.5487, back 2.6480; kart side 3.5 mm/px (front axle y -0.52 R 0.2415, rear axle y +0.695 R 0.277, track +-0.54, length 2.31 m).

## Method (Blender 5.2.2, MCP for Blender, safe mode)

Everything was modelled in the live session through `execute_blender_code`; nothing was saved as a script file. Work file `build/scratch/nia-solara/nia-solara-work.blend` (git-ignored; copy in
`~/Pictures/AI-Generated/drivers/nia-solara/blender/`), checkpoints `cp01-pre-colour`, `cp02-pre-face-gain`. Collections `NIA` (driver), `NIA_RIG` (`RIG_nia`, 33 bones), `NKART`, `NKART_templates` (wheel
templates, hidden from render), `REF_nia`, `NIA_cams`. Rounds: 6 for the character, 7 for the kart (blockout, silhouette, primary forms, secondary forms, details, materials, correction), each with a render and an
orthographic overlay against the reference (silhouette IoU is evidence only, never an approval).

Last silhouette overlays (Workbench, same scale as the references; the character ones were taken before the new shoes and wrist rings, the kart ones before the final spoiler/headlight corrections, so they are
stale by a small amount): character front IoU 0.87, side 0.81, back 0.72 (the back view is the weakest: bag, sleeves and hair differ); kart side 0.72, front 0.76, back 0.77, top 0.74. These are **not** 90 level numbers;
the kart nose, seat bolsters, engine and wing still differ from the hero.

## Export and Defold integration

- `assets/processed/drivers/nia-solara.glb`: one skinned `Surface` mesh, **24.2k triangles**, 33 joints, `COLOR_0` alpha = surface code (0 emissive, .25 hair, .5 metal, .625 skin, .75 satin, 1 matte), at most four
  influences per vertex (checked: 0 vertices above 4, 0 unweighted), **seated pose as the bind pose** (Defold shows the bind pose after a once-clip, see the Mika note).
- 28 clip GLBs in `assets/processed/drivers/nia-solara-animations/` (30 fps, every frame baked from the standing rest rig, `garage_idle` is a copy of `drive_idle`): drive idle/left/right/hard left/hard right/accel/
  brake/hard brake/hit/hit left/hit right/drift left/right with exits, angry left/right, victory (seated), victory small, **victory stand** (both arms raised), defeat, holds, stand idle, start anticipation.
  There is no hand-brake clip and no lever (the Indie Pop Kart has none; the contract allows both to be absent).
- `assets/processed/karts/indie-pop-kart.glb` (14.6k triangles after rounds 8 to 12), `-wheel-front.glb` / `-wheel-rear.glb` (1.86k each after the reduction of round 7: 20 tyre segments, a closed smooth-shaded tyre, a dark web, yellow rim ring, five spokes, hub and a brake disc; they were 2.5k), `-steering.glb` (0.7k).
- Registration (same pattern as Kira and Tex): `assets/presentation.json`, `game/content/racers.json` (`driver_assets.nia_solara`, `drivers.nia_solara.driver_asset` / `kart_asset`, `karts.indie_pop_kart`: seat {0,0,0},
  wheels front +-0.54 / 0.2415 / 0.52 and rear +-0.54 / 0.277 / -0.695, steering wheel {0, 0.90, 0.255} tilt -58 max 92), `game/content/foundation/progression.json` (`initial_unlocks.kart` gets `indie_pop_kart`),
  then `./tools/assets data`. No scale factor (1.0): the reference sizes match the other sets after the earlier scale pass. `tests/roster.lua` now expects Nia to have her own figure and kart (Rhythm Kaur is the
  placeholder example).
- **Colour calibration (measured in the engine, `tools/render_audit/capture.py` showcase 1, same camera):** the track light adds a violet fill, so vertex colours carry per-class gains (cream/apricot/yellow/petrol
  and skin); the helmet measured hue 261..271 / sat 0.21 before the correction (the hero cream is hue 37, sat 0.2), the skin read pink. Result is closer, not exact (see limits).
- Engine evidence: `build/evidence/art-benchmark/nia-r5` (views 1 to 4 and racing), `nia-clip-*` (14 looping clips, showcase 1 and 4), `nia-in-left/drift/brake` (scripted pedals on Iron Chorus node 156).

## Validation (2026-10-26)

**The final asset state (`nia-r9`) is NOT validated: the owner asked on 2026-10-26 not to run `./tools/validate` yet (fidelity first, as for Tex).** A second full run was started and stopped
before it finished because the assets changed again (it had passed `validate.py`'s first stages without an error line, nothing more is claimed).

The only complete run was on the state of `nia-r5` (`build/scratch/nia-solara/validate-1.log`): `./tools/validate` (`validate.py`) **`VALIDATION PASS`** (track, licenses, source hashes, 329 Lua files, world config, gameplay),
`./tools/defold build` exit 0, `./tools/defold smoke --display real` **`RUNTIME PASS`** (five drivers, Bullet ground/ramp queries, three valid laps), 244 Python unit tests: **243 OK, 1 failed**:
`tests/test_graphics.py` (startup recovery fixture expects the status `software`, got `unknown`). The fixture runs a shell script with `sleep 2` and is timing sensitive; it ran while Blender renders were
loading the machine. Re-run alone, twice, on the idle machine: 8 tests OK both times. No asset or content file is involved; treat it as a load flake. Targeted Lua tests (roster, racers, foundation,
driver_motion, racers_view) PASS on that state. Since then changed: kart vertex colours, nose stripes, wheels (rebuilt), helmet gasket/buttons/stripe, hair curls. A new full run is due once the owner agrees.

## Seat test (Blender, BVH on the evaluated pose, 12 clips)

Steering wheel, column, pods and dash never touch the driver in any tested pose. Remaining grazes (triangle pairs): hair vs seat back 40 (accel lean-back), shoe vs the nose tunnel 38 (hard brake, the pedal press),
jacket/trousers vs the seat stripe decal 12 (the stripe sits 5 mm on the cushion), hair vs head rest 16 (angry right), bag vs seat wing 10 (hard left, after halving the bag swing in the drift clips; it was 56 before).
No gap where the legs or the hands float: both hands hold the ring in the driving clips (checked in the engine captures `nia-clip-*`); only the angry clips take one hand off on purpose.

## Animation

Rig contract shared with Mika, Kira and Tex (`game/core/racers/driver_motion.lua`). Idle has rhythmic head motion and a blink; steering turns the wheel with both arms and the head looks into the curve; drift shows a
visible counter-steer; the hit clips react without taking over the controls (`drive_hit*` are short one-shots); the **angry** clips (`drive_angry_left/right`) are triggered by the existing rival-bump threshold with
cooldown (not copied from Mika: a glance toward the rival, an annoyed head move and a short hand gesture off the wheel, the other hand stays on it); seated victory (one hand raised in a wave), standing victory (both arms raised), defeat (head and shoulders drop,
hands rest on the wheel). Face: `face_focused`, `face_happy`, `face_angry`, `face_disappointed` as brow, eye-scale and mouth-bone poses; the clips carry them. After the first engine pass the expressions were too
weak (angry still smiled); brow tilt and mouth amplitudes were raised (brows x2.4/x2.0, mouth x2.2, frown x3.6 then partly taken back) and the mouth weights of the right half were mirrored from the left half (the right
corner followed the lower-lip bone and looked asymmetric).

## Round 7 (2026-10-26, after the owner's list: hair, helmet back, kart, wheels)

- **Helmet:** the references (side and hero) show a **dark charcoal gasket** around the face opening and a dark hem at the back, a large dark grey side button and ONE wide apricot stripe; the first version had an apricot
  bead, small brass studs and a second thin stripe. Now: charcoal gasket, dark buttons, one centred stripe (the thin one was removed, the wide one centred: it sat 7 mm off). The clear visor of the hero cannot be
  represented (the one surface material has no transparency).
- **Hair:** 18 soft curl blobs (smooth-shaded, 756 vertices) along the hem of the bob on the sides and front; the back stays a smooth skirt because of the seat back.
- **Kart:** nose stripes rebuilt as ray-cast ribbons (the old ones came out torn near the tip), body flanks cream like the hero, brighter rims; wheels rebuilt (see below).
- **Wheels 2.5k -> 1.86k:** a first reduction welded nothing and called `recalc_face_normals` on loose quads, which turned the tyres inside out; Blender showed them correctly (no backface culling) but the engine showed shredded
  strips. Rebuilt as a welded closed torus with a normal check on the outermost face. **Always render with `Material.use_backface_culling = True` before exporting a rebuilt part** (and set it back to False before the export:
  the glTF exporter writes `doubleSided` from it).
- Not done: seat bolsters and headrest panel, a rounder nose with the pods merged into the front, an engine cover rounder than a box, nothing was re-scored beyond a small bump (driver ~71, kart ~67).

## Round 8 (2026-10-26, owner: "mach weiter bis wir beides auf ca. 80 bekommen")

- **Kart:** the front fenders were removed (the hero and the side blueprint show bare front wheels with yellow rims); headlight pods rebuilt as round lathe parts (shell, yellow ring, pale lens); the nose, rear body, engine cover, bumper, spoiler and footboards got
  bevels and smooth shading (the body went from 284 to 868 faces, the whole kart from 4.4k to 8.5k triangles); front wing end plates; larger apricot footboards in front of the rear wheels; thicker apricot hoop (hero colour; the side blueprint shows steel tubes: style truth = hero);
  blue suspension arms and tie rods; seat colours desaturated to the measured hero seat (engine seat hue 223 sat 0.58, hero hue 217 sat 0.51); cream body flanks like the hero.
- **Driver:** per-class colour gains measured in the engine (cream warmer/less pink, petrol less saturated, skin a little yellower), **ambient occlusion baked into the vertex colours** in the seated pose (14 cosine rays, 0.12 m, strength 0.42; the unbaked base colours live in a second colour attribute `Color0`
  on every mesh; re-bake from `Color0`, never multiply `Color` twice), cleaner hair bob (scalloped hem, no beads), angry/disappointed mouths now really frown (corner drop x2 to x3 and the centre lifts with it) in the face actions and in `drive_angry_*`, `defeat`.
- **Seat test again** after the changes (pods, wing ends, footboards: no overlap with the driver): only the earlier grazes remain (hair/seat back in the accelerate lean, shoe/nose in the hard brake, bag/seat wing 10, seat stripe decal).
- A seat top panel and a flipped-out curl set were tried and removed (hair collided with the panel by 144 triangle pairs; the flips looked like acorn caps).

## Round 9 (2026-10-26, owner: "ja mach das bitte": visor, shoulder panels, seat wings, rounder nose, real curls)

- **Visor:** a pale-blue shell (solidified, 3.5 mm, surface code .5) over the face opening, hanging 38 mm in front of the helmet edge, with a charcoal rim tube. It reads as a translucent visor band; real transparency is not available in the one material.
- **Shoulder panels:** two raised petrol yoke plates on the front shoulders (`JY_yoke_R/L`), ray-cast onto the jacket and arm from the blueprint polygons (offset 1.2 to 6.6 mm in three stepped rings), weighted by nearest source vertex. The side and back views show the same panels only as decals.
- **Kart nose:** the faces in front of y = -0.50 were split off, subdivided once (Catmull-Clark) and joined back, smooth shaded, creases above 55 degrees kept sharp: the nose is rounder (the body went from 868 to 1780 faces). The two nose stripes were re-cast on it.
- **Seat wings:** two blue bolster tubes (`NK_bolster_L/R`, 290 faces each) along the seat sides from the cushion up the backrest. Collision probe: no contact with the driver in idle, hard left and drift right (a bag graze of 25 pairs in hard left was found before the bolsters were narrowed to 0.216 m and is gone).
- **Curls:** three attempts (soft beads, flip tufts, corkscrew ringlets as thin tubes at the hem) were all rejected after a render: beads and flips looked like acorns, the ringlets like worms lying on the shoulders. Not shipped. The scalloped hem of the bob is the only hair detail.
- **Known flaws left in:** two short dark tick marks at the ends of the nose stripes in the engine (the ray-cast ribbon meets the subdivided nose at a slant), the visor does not follow the helmet when the head turns in extreme clips (it is weighted to the head only), AO was re-baked for all 174 meshes.

## Round 10 (2026-10-26, owner: "ja mach da weiter": nose artefacts, visor, curls, trouser folds)

- **Nose stripe artefacts:** the dark ticks were not the stripes but a crack in the body mesh: the nose (subdivided) and the rest were split at y = -0.50 along a staggered seam (rows at y -0.52 and -0.48), and the subdivision shrank the nose rim. Two repair attempts failed (snapping the rim onto the rest edges and smoothing a window around the seam tore the surface; restored from the saved work file). Final: `bmesh.ops.bridge_loops` over the 156 boundary edges (232 bridge faces, boundary edges 0). The seam now reads as a soft panel line between nose cone and cowl; the stripes were re-cast (offset 5.5 mm).
- **Visor:** checked, not a flaw: the helmet shell, bead, trim and the visor and its rim are all weighted 100 % to the head bone, so they cannot drift apart in any clip.
- **Trouser folds:** the leg meshes were subdivided once (202 to 802 faces each) and given low-frequency fold relief (5.5 mm along the normal, diagonal waves, strongest at the knee and above the cuff) plus a matching valley darkening in the vertex colours. A first attempt with colour lines only looked like dirt (mottled) and was replaced. The yellow side stripes had to be rebuilt: ribbons with 34 x 4 samples, ray-cast onto the folded surface with the relief faded out under the stripe (4.5 mm offset), weighted by nearest vertex. AO re-baked for all 174 meshes.
- **Curls:** a fourth attempt was not made; three earlier ones were rejected (beads, flips, ringlets).
- **Seat test after the folds** (BVH, 7 clips): body/leg overlaps are the legs inside the nose tunnel (34 and 21 triangle pairs) and soles in the footwell; nothing pokes through in the engine captures (`nia-r15`). Pre-existing grazes unchanged: pelvis and seat back (28), hair and seat back in the accelerate lean (37), bag and the new bolster in a hard left (25, graze only), helmet and the roll hoop in the accelerate lean (14).

## Round 11 (2026-10-26, owner: "Mach da weiter": real curls, transparent visor, hand-modelled sleeve and shoulder folds)

- **Visor:** the solid shell hid nothing but also showed nothing of the face's depth, and real transparency is impossible (the one shared surface material writes no alpha; changing it would touch every kart and driver). It is now an **open frame**: a lip band at the helmet edge and a lip band at the outer edge, solidified 4 mm, pale blue (code .5), plus the charcoal rim tube. The face is visible through the opening, which reads as a clear visor in the engine (`nia-r16`).
- **Sleeves:** both arms subdivided once (162 to 642 faces) and given relief: puffed forearm (6 mm), diagonal wrinkles at the elbow, ripple gathers above the cuff (9 around the circumference), a drape wave on the upper arm; the cuff zone below z 0.995 is untouched so the cuff ring and wristband sit as before. The apricot sleeve stripes (`DC_sleeve_*`) were rebuilt as 40-sample ribbons subdivided and ray-cast onto the folded surface (7.2 mm offset). The shoulder panels of round 9 stay.
- **Curls (fourth, fifth and sixth attempt):** flattened tapered locks that curl inwards at the tip were built twice; they hid inside the shoulders or lay on the chest like hooks and were removed. What stays is a **rolled hem**: a tube (radius 11 to 13.5 mm, scalloped with the bob's lobes) along the front and side hem of the bob, in two arcs; the back is left out because the roll collided with the seat back and head rest (77 and 53 triangle pairs there; none for the two front arcs in idle, accelerate, hard left and victory). It reads as a curled bob end, not as individual ringlets as in the hero art.
- AO re-baked for all 174 meshes; the driver is 24.2k triangles (sleeves +2.2k, roll +0.3k).

## Round 12 (2026-10-27, owner: kart side pods, engine, seat cushion; frame time)

- **Side pods:** the two cream boxes (and the lower skirt slabs) were replaced by rounded superellipse slabs (24 around x 14 along, exponent 5.2 / 4.4, ends tapered), which read like the hero's soft cream flank pieces. Cost: the kart went from 11.7k to 14.6k triangles. The baked AO shows as a faint blocky pattern on them in the engine (14 rays per vertex on a sparse mesh); not fixed.
- **Seat cushion:** a blue rolled front edge (r 34 mm) and a thin apricot piping tube (r 8.5 mm) at the cushion front; no contact with the driver in idle, hard brake and hard left.
- **Engine:** looked at the back and side blueprints again: they show a dark engine block with twin exhaust pipes and an apricot rear body, which the model already has; nothing was changed.
- **Frame time (measured, not a validation):** `tools/render_audit/benchmark.py`, Vulkan on the Radeon 890M iGPU, HIGH, dynamic resolution off, 25 s of a 12-racer autoplay race on Iron Chorus, the window rendered 2560x1490 because of desktop scaling, nothing else running. With Nia and her kart (state `nia-r17`): run 1 74.7 fps, median 13.5 ms, p95 18.6 ms; run 2 79.8 fps, median 12.8 ms, p95 17.2 ms. With Nia replaced by the placeholder (driver_asset and kart_asset removed, rebuilt, then restored from a backup and rebuilt again, identical `racers.lua`): 73.4 fps, median 13.8 ms, p95 18.2 and 18.4 ms in both runs. The difference between the sets is inside the run-to-run noise (about 1 ms). Mika (41.5k), Tex (45.5k) and Kira (about 30k) are in the same field; this is the heaviest field measured so far. Logs: `build/evidence/graphics/nia-12-*.json`, `nia-ph-*.json`.

## Mistakes made and corrected (read before the next driver)

- A descending table passed to the interpolation helper returns its first row (head loft collapsed to a rod): tables must ascend. `x ** 0.55` of a tiny negative float gives a complex number: clamp with `max(0, ...)`.
- Blender safe mode rejects lambdas, walrus assignments, `__import__`, function-valued arguments and sorting with `key=lambda`; every call must repeat its helper definitions.
- Visible wheel templates at the origin render as a fifth wheel: `hide_render` on the templates collection.
- Fingers curl toward -y, the thumb must be on the outer side (the first hands had the thumb inside).
- The grip on a 45 degree wheel lay along the rim; the steeper 32 degree wheel fixed it.
- A trouser cuff, a wristband and a hand that all use the standing forearm axis are not aligned in the seated pose; wrist rings were rotated to the forearm axis and a skin tube was added so no gap shows.
- Shared helmet colours: a wrongly tinted patch (38 helmet faces had the apricot stripe colour) looked like a stair-stepped second stripe from the side.
- Mirrored lip weights: the left and right halves of the mouth must be symmetric before the amplitudes are raised, otherwise the larger amplitudes show the asymmetry.

## Quality report (own assessment after round 8, 2026-10-26; engine captures `nia-r13`, `nia-fin-*`; nothing here is an approval)

| Area (driver) | Max | Own score | Note |
|---|---|---|---|
| Silhouette / proportions | 20 | 16 | front IoU 0.86, side 0.81, back 0.72 (stale by a small amount); head, legs and torso match, bag and sleeves differ |
| Face and helmet | 25 | 21 | face and eyes read like her; charcoal gasket, side button, one stripe, open visor frame (face visible), rolled bob hem |
| Suit and protectors | 20 | 17 | jacket, collar, yoke decals, sleeve stripe, cuffs, vertex-colour AO in the seated pose; raised yoke plates, puffed sleeves with gathers, soft trouser fold relief |
| Boots, hands, details | 10 | 7 | laced high-tops, watches, bag details; hands are simple |
| Materials / colours | 10 | 8 | per-class gains measured in the engine light (seat now matches the hero at hue 223 / sat 0.58) |
| Multi-view | 10 | 7 | three views by overlay, 3/4 and hero by eye |
| Low-poly quality | 5 | 4 | 18.0k, clean bob, no stray geometry |
| **Driver** | 100 | **~79** | |

| Area (kart) | Max | Own score | Note |
|---|---|---|---|
| Silhouette / dimensions | 20 | 15 | side IoU 0.71 (the side blueprint shows a taller cowl than hero and front view; decision documented), width and wheelbase match |
| Nose / body | 20 | 17 | subdivided, rounder nose with two stripes, round headlight pods with yellow rings, wing with end plates; closed seam shows as a panel line |
| Chassis, suspension, wheels | 20 | 16 | bare front wheels as in the hero, blue tie rods, clean closed tyres (1.86k), spokes, discs |
| Cockpit / seat | 10 | 8 | bucket seat with wings, bolster tubes, rolled front edge with piping and stripe; mostly hidden by the driver |
| Engine / exhaust / rear | 15 | 10 | cream cover with cylinders, fins, two pipes, thick apricot hoop, rear wing |
| Materials | 5 | 4 | |
| Multi-view | 5 | 3 | |
| Low-poly quality | 5 | 3 | 11.5k plus wheels, bevelled and subdivided parts |
| **Kart** | 100 | **~78** | |

**Not reached: 80 (driver about 1 point short, kart about 3).** The honest gap is the soft sculpted detail of the references (real curls, a transparent visor, fold relief, the hero's glossy lighting), which procedural passes only approximate.

**Open / not done:** individual ringlets as in the hero art (six attempts, only a rolled hem shipped), a visor with real transparency and reflections (needs a shader change), sculpted instead of procedural folds (the relief is generated from formulas, not hand-sculpted), the kart gained rounder pods and a seat roll only in round 12, the 12-driver frame time is **not** measured for this set,
no LODs, owner review and approval pending, **`./tools/validate` and smoke not run on the final state (owner request)**, no commit/push (not requested).
