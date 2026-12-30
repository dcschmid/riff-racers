# Tex Rivers + Backroad Kart: production record (Driver 03)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

> **Superseded on 2026-11-09:** the driver and the kart of this record were replaced by the true low-poly rebuild (new Blender model, new rig, all clips, a fixed pair with its own cockpit). The current state is [tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md); this file stays as the history of the first dense pass and its mistakes.

Binding workflow: [3d-asset-pipeline.md](3d-asset-pipeline.md). Art authority: [art-style.md](art-style.md). Method and mistakes to avoid come from the two earlier sets:
[art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md) and [kira-pulse-production.md](kira-pulse-production.md).

**Status 2026-10-25: first full pass modelled, rigged, animated, exported, registered and captured in the engine. `MODELING`, nothing is `APPROVED`.** Own estimate (not a rating):
driver about 70/100, kart about 62/100, target 90 not reached (quality report at the end). The owner has not seen this set yet.

## References (adopted, not redesigned)

`~/Pictures/AI-Generated/drivers/tex-rivers/` (roster build of 2026-10-23, hero art frozen by SHA-256 in `design-spec.json`, generated with Local Image AI `imgai`, MOSS-Image SFT, no reference
conditioning). Copies and checksums: `assets/blender/references/tex-rivers/`, registered as `tex-rivers-*` in `assets/blender/references/golden-sample.json`. Folders for the production outputs
exist next to the references (`blender/`, `renders/`, `reports/`).
Palette sand `#D8BE8A`, denim blue `#3A5F8F`, brown `#6B4A2E`, off-white `#F1EBDD`.

- **Existing validation, checked by eye:** `qa.json` says PASS (81 checks), three views carry a delegated human sign-off of 2026-10-23 ("kannst du alles auf pass setzen"): character back, kart back, kart front.
  The back views were looked at again on 2026-10-25: the character back shows the helmet stripe, the neckerchief and the back yoke straps (no face), the kart back shows the engine, the roll hoop and the rear bumper, not the nose. No view
  was regenerated; no hero was changed. This is a reference sign-off, not an approval of the model.
- **What the references show:** sand work jacket with brown leather shoulder yokes (front and back straps with rivets), two chest zip pockets, off-white neckerchief over a blue shirt, brown belt with an oval brass
  buckle, jeans with cream stitching and rolled cuffs, brown lace boots, leather gloves, a brown half-shell helmet with a short peak and a cream centre stripe with pinstripes and brass studs, a short beard with a soul patch and a wide smile.
  The kart is an open brown tube frame with a cream riveted nose cone and side pods, a blue bucket seat, a tall roll hoop, a rear engine with an exhaust, large tan dish wheels and a wooden steering wheel.
- **Reference conflicts and decisions:** the character views are separate generations (the far foot of the side view floats 0.11 m above the ground, the back view is 0.2 % wider than the front); the front
  blueprint wins for widths, the side blueprint for depths. The kart hero, front and top blueprints agree on an open frame with a closed nose cone; the side blueprint shows the same. No conflict needed a decision.
- **Scale:** per-view pixel scale from the silhouette masks, never from the model: character front 2.6201 mm/px (ground row 727, crown row 40, figure 1.80 m), side 2.4523 mm/px, back 2.6125 mm/px; kart side 3.5 mm/px
  (wheel diameters 0.455 m and 0.497 m, axles at y -0.58 and +0.907 m, length 2.43 m).

## Method (Blender 5.2.2 LTS, MCP for Blender, safe mode)

Everything was modelled in the live session; nothing was saved as a script file. Work file `build/scratch/tex-rivers/tex-rivers-work.blend` (git-ignored; a copy in `~/Pictures/AI-Generated/drivers/tex-rivers/blender/`),
checkpoints `tex-rivers-cp01..cp08`. Collections `TEX` (driver), `TEX_RIG`, `TKART`, `TKART_templates` (excluded from the view layer), `TEX_cams`/`TKART_cams` (orthographic cameras, one per blueprint view).
The helper code of the Kira session was recovered from its transcript (rig solver, clip functions, export recipe) and adapted; the shells, decals, face, helmet, hands, boots and the whole kart are new.

| Part | Content |
| --- | --- |
| Body | torso, pelvis, arms and legs lofted from the exact silhouette runs of the masks (12-sided torso, 8-sided limbs, superellipse sections, vertex at the extremes: a rotated first version was 8 % too thin), flat-shaded triangles with a per-face tone, then the shoulder area subdivided twice |
| Jacket | cream collar leaves, neckerchief ring and V, placket, two chest zip pockets with pulls, back yoke seam, belt with brass buckle (three rings), belt tabs, cuffs, shoulder yoke leather pads (front, back and top straps, copied face by face from the shell so they follow the facets), elbow patches, steel rivets |
| Jeans | pelvis loft, cream stitching (dashed ribbons: fly, waistband, front pockets, back yoke, back pockets, outer and inner seams), brass and steel rivets, rolled cuffs |
| Head | skin head (1.7k triangles) with brow ridge, eye sockets, cheekbones, nose and lips as height fields, beard as an offset shell from the head faces (886 triangles, stubble tones, soul patch), neck |
| Helmet | double-wall faceted shell (928 faces) with the front opening and ear flaps, peak with thickness, cream stripe and pinstripes projected from above, brass studs |
| Face | formula decals ray-cast onto the head: almond eyes (sclera, dark brown iris, pupil, glint, lash, lower lid), tapered brows, wide smile with upper teeth and lips, nasolabial lines; weights on `eye.L/R`, `brow.L/R`, `mouth.C/L/R/D` |
| Hands, boots | gloves (palm, four fingers in three phalanges, thumb, cuff, knuckle plate) and lace boots (outsole, welt, heel block, upper, toe cap, lace bars) |
| Kart | 44 tube paths for the frame (rails, hoop, braces, suspension, cage, bumper), cream nose cone with blue stripes, shield emblem and grille slot, side panels, floor pan, bucket seat with piping and quilting, wooden steering wheel on a column, rear engine block with cylinder fins, intake and a flared exhaust, pedals, hand brake lever with bracket, 150 rivets, louvres |
| Wheels | 44-sided tyres with a three-groove tread, rim barrel, seven-window dish, brake disc (surface code .375) and hub with six bolts; front R 0.2275 m, rear R 0.2485 m |

Skeleton `RIG_tex`: 32 bones (root, pelvis, spine, chest, neck, head, clavicles, arms, forearms, hands, one bone each for fingers and thumb, thighs, calves, feet, brows, eyes, `mouth.C/L/R/D`; no ponytail),
standing rest pose, weights from distance windows along the limb chains, decals take the weights of the nearest body vertex. 28 clips and four expression actions use the rig/clip contract of Mika and Kira
(seated pose by analytic IK on the steering model, per-frame speed limits). Tex's motion is deliberately calmer: smaller head and shoulder amplitudes, a hat tip with the right hand instead of a fist pump in
the seated victory, hands on the hip in the standing victory, the head drops under the peak in the defeat. The hand brake pull ends in a wrist bend of 4 to 63 degrees (the elbow clears the seat); all other clips stay inside the joint-speed limits except
the right forearm in `victory` (0.14 m per frame), `victory_small` (0.10) and `victory_stand` (0.21, hand 0.20) for a few frames, the reach to the helmet or into the air.

## Export and Defold integration

- `assets/processed/drivers/tex-rivers.glb`: one skinned `Surface` mesh, **39.8k triangles** (fidelity pass 2026-10-25: painted head, subdivided legs, arms and pelvis with fold relief and baked ambient occlusion in the vertex colours, rebuilt helmet, face, boots, hands and leather plates), 32 joints, `COLOR_0` alpha = surface code, **seated pose as the bind pose** (see the Mika note: Defold shows the bind pose after a once clip).
- 28 clip GLBs in `assets/processed/drivers/tex-rivers-animations/` (30 fps, all frames baked, `garage_idle` is a copy of `drive_idle`).
- `assets/processed/karts/backroad-kart.glb` (14.1k triangles after the third kart build: long streamlined tub with blue stripe, chevrons, shield emblem and rivets, front wing with brown plates, flank wedges, side pods with louvres, swept bucket seat with tan rims, silver engine box with intake pipes and a flared tail pipe, thicker roll cage), `-wheel-front.glb` and `-wheel-rear.glb` (2.3k each, with the brake disc), `-steering.glb` (rim axis = local Y), `-handbrake.glb` (hinge at the origin).
- Vertex colours are sRGB-encoded floats and carry a warm correction (blue channel x0.8 for warm colours, x1.1/x0.84 for off-white) measured in the engine, because the track lighting adds a violet fill (Kira's skin needed the same).
- Registration (same pattern as Kira): `assets/presentation.json`, `game/content/racers.json` (`driver_assets.tex_rivers`, `drivers.tex_rivers.driver_asset` and `kart_asset`, `karts.backroad_kart` with seat {0,0,0},
  wheels front +-0.55 / 0.2275 / 0.58 and rear +-0.572 / 0.2485 / -0.907, steering wheel {0, 0.745, 0.22} tilt -55 max 92, hand brake {-0.30, 0.30, -0.10}),
  `game/content/foundation/progression.json` (`initial_unlocks.kart` gets `backroad_kart`), then `./tools/assets data`.
  `tests/roster.lua` now expects Tex to have his own figure and kart (Nia Solara is the placeholder example). New dev review views `racing.showcase=19/20/21` (face straight on, face three-quarter, cockpit three-quarter).
- **Shown larger than modelled: `scale` 1.2** (`driver_assets.tex_rivers.scale` and `karts.backroad_kart.scale`; Kira Pulse and the Pulse Kart use 1.3; the owner asked on 2026-10-25 for realistically equal size, Kira a little smaller as a woman). First tried 1.1 / 1.25: that matched Mika's seated head-top height but not the presence in the grid view, because Mika's helmet and head are larger than Tex's realistic ones. Both sets looked small next to the other drivers and karts: measured side by side
  in the engine (showcase 3, same camera), Mika's Hard Rock Kart has rear tyres of R 0.27 m, a 1.31 m front track and a seated head top of about 1.43 m, the Pulse Kart R 0.18 m, 0.95 m and 1.06 m, the Backroad Kart R 0.25 m, 1.10 m and 1.37 m.
  The models stay as authored (reference-art size); `game/core/racers/view.lua` scales the game objects (`go.set_scale`) of the driver (its own factor), the wheels, the steering wheel, the hand brake lever and the kart body, and multiplies the seat, wheel, steering wheel and lever anchors and the tyre radii (the ground stays at -0.28 m), so the spin rate and the tyre smoke follow. The kart's own object carries the collision sphere (R 0.85 m) and the race script and stays at scale 1 (physics unchanged), so a scaled kart brings its body model as an object of its own (`body_factory`, a model-only entry `*-kart-body` in `assets/presentation.json`, category `wheels`)
  and the kart's own prototype (`karts/pulse-kart.go`, `karts/backroad-kart.go`) has no model component at all, so the number of model components per racer assembly is unchanged (an earlier version kept the root model disabled
  and added the body as a 7th model: `./tools/validate` then failed with "frostfire_run: configured model component capacity exceeded" (max_count 288), which is how the extra component was found). Showcase camera heights are measured from the ground, so the scaled sets' views multiply their heights by the factor. At 1.2 the Backroad Kart is 3.0 m long, 1.5 m wide with R 0.27 / 0.30 m tyres (the Hard Rock Kart has 0.22 / 0.27, the placeholder karts 0.33 to 0.355) and Tex's seated head top is 1.6 m (Mika 1.4 m: Tex is the big man of the roster); at 1.3 the Pulse Kart is 3.3 m long, 1.7 m wide with R 0.22 / 0.23 m tyres and Kira's head top about 1.38 m (4 % below Mika).
  Tests: `tests/racers_view.lua` (scaled anchors and radii), `tests/test_presentation.py` (bounds 0.5 to 2, every model of the set carries the factor, other sets none).
- Engine captures: `build/evidence/art-benchmark/tex-r9` (views 1 to 4, 19 to 21), `tex-clip-*` (victory hold, hand brake, defeat hold). Blender renders: `build/evidence/tex-rivers/` and `~/Pictures/AI-Generated/drivers/tex-rivers/renders/`.

## Mistakes made and corrected (read before the next driver)

1. **Isolated triangles were flipped by `recalc_face_normals`.** The first copy-face leather patches were built as separate triangles; Blender decides the orientation of a one-triangle island arbitrarily, half of them pointed inward and vanished
   under back-face culling (in Blender with `show_backface_culling` and in Defold). Orient every decal triangle against the nearest body face (BVH `find_nearest`), never recalc. A culling-on versus culling-off render difference is a fast audit.
2. **Dashed ribbons had the same problem** (each dash is its own island): fixed with the same nearest-surface orientation; the same check found flipped rivets and stitches on the kart.
3. **A decal patch is invisible if its source face has more than three vertices** after `subdivide_edges`: triangulate the shells before selecting faces.
4. **The Tex face first sat in the wrong place on the showcase camera**: the kart-local frame is 0.28 m below the Blender frame (`seat[2]-.28` in `view.lua`), so a camera target of 0.9 looked at the chest; the face views use 1.15.
5. The engine light turned every first colour pass violet or yellow (skin hue 34 to 37 against the hero's 29, beard blue 116 against 82). Measure regions in the engine capture and correct per hue, as for Kira.
6. Safe mode rejects `shutil`, `time`, functions as arguments and any name not defined in the same call; a call that is rejected changes nothing.
7. glTF export writes one "Armature must be the parent" warning per joined part (about 8k tokens per call): do the export in one call and read only the last line from the saved tool result.

8. **The rebuilt head had no vertex group.** After the dense 96-column head replaced the first one it was exported unweighted, so in the engine it stayed in the standing frame and floated 0.3 m above the neck while the helmet sat on the shoulders
   (the face showed the inside of the helmet). `H_head` now carries the `head` group at 1.0. Check every part for unweighted vertices after any rebuild, and look at the engine capture, not only the Blender viewport (which showed the head correctly).
9. **Legs inside the nose cone.** The cream nose slab reached the pelvis (rear ring at y -0.14, top 0.66 m) and swallowed thighs, knees, shins and boots; only torn blue shards of the jeans came out of its top. The top of the nose is now lowered
   toward a flat deck at 0.30 m from y -0.30 to -0.84 (nose, blue stripe, rivets and slit moved with it, the steering column reaches the deck), so the legs lie on it with the boots standing on the deck. The rolled jeans cuffs are 30 % lower and pushed 7 mm outside the shell.
10. **Loose vertices at the origin** (two each in `HP_stripe`, `HP_pin_L/R`, twenty in `JB_belt`, six in `TK_seatd`) came from earlier ribbon builds; they inflated the bounds and are removed.
11. **A component `scale` in a `.go` does not scale anything** (not the skinned driver, not the kart body, not the wheels): the engine ignores it. My first version wrote it there and multiplied only the anchors, so the wheels floated away from the unscaled
    body and the steering wheel hung in the air (the owner saw it on Kira's kart). Scale every game object with `go.set_scale`, give a scaled kart its body as a separate object, and verify a scale change by measuring the picture (wheel diameter, helmet height from the same camera), not by eye.
12. **Showcase heights are measured from the ground** (`kart.y - 0.28`), not from the Blender frame, so a camera for a set shown at scale s multiplies its heights by s (the first attempt added the 0.28 m again and looked at the helmet top).

13. **Rebuilt parts must be re-measured against the blueprint, not judged in the viewport.** The helmet, head, boots, hands and leather plates were rebuilt from gridded zooms (reference and own render at the same pixel grid, `grid2.py` / `grid3.py`
    in the session scratchpad) and silhouette IoU per body region (`seg.py` masks): front 0.93, side 0.90, back 0.90 now, weakest regions the profile of the head (nose and chin about 8 mm short) and the staggered feet of the standing blueprint.
14. **A decimate on a thin overlay plate lets the body shell poke through it** (white/brown flecks on the shoulders in the engine). The plates are built on a smoothed voxel proxy of the jacket; afterwards every plate vertex is pushed
    at least 3.6 mm out of the real shells (`find_nearest` signed distance). Check the engine capture at the shoulder, not the Blender render.
15. **Colour correction by hue and brightness is two separate steps.** The blue-channel lift for the violet engine light overshot twice (grey-violet cream, orange beard); measure the median colour of one region in the engine capture and the same
    region in the reference (HSV), then scale G and B by the log ratio divided by the measured gain (about 1.8 for the blue lift), not by a guess.
16. **Face decals must follow every change of the head.** Moving or decimating `H_head` after the decals were ray-cast makes them float or sink; rebuild eyes, brows, mouth, teeth from the formulas (code in the session, the numbers are in this file:
    eye centres x +-0.0325, z 1.660, half width 0.017; brows 0.008 to 0.066 from the centre line at z 1.689; mouth half width 0.048 at z 1.612) and move the facial bones with them.

17. **Decals need 3 to 4 mm of air to the surface at showcase distance (1.7 to 2.6 m).** Eye whites at 1 mm vanished in the engine while the Blender render showed them; offsetting along the surface normal also loses most of the
    separation where the normal is tilted, so the face decals are now offset along the view axis (y) with at least 2.2 mm (eye white) up to 4.4 mm (upper lip line), leather plates 5.8 mm and stitching, pocket and zip decals 3 mm over the shells.
18. **After moving a facial bone the 28 clips must be exported again.** The clips store absolute bone translations; with the old rest positions in the clips the mouth, eye and brow bones jumped back to the old place in the engine and the lower lip
    slipped 8 mm below the mouth ("the mouth looks strange"). Rule: any change of a rest position of `eye.*`, `brow.*`, `mouth.*` means mesh GLB and all clip GLBs.
19. **Face method that worked (2026-10-25):** reference crop and own front render at the same pixel scale (`facecmp.py`), geometry first (nose tip and wings, chin, brow ridge, cheeks as Gaussian bumps on the head, face region subdivided once and decimated back to 12k triangles),
    then the whole face painted into the vertex colours from formulas (eye sockets, visor shadow, nose flanks and tip, smile lines, cheek apples, stubble region with a jaw line taken from the blueprint, moustache, soul patch), then decals only for the parts
    that need crisp edges (eyes, brows, mouth). Judge it in the engine close-up (showcase 19), not in the Blender viewport (its studio light and the engine's violet fill give different colours).

20. **Profile check by silhouette rows.** The side blueprint mask and our side render were compared row by row (front-most x per height, `seg.py`): nose within 5 mm, but the chin ended 45 to 65 mm (measured in blueprint rows, about 10 to 15 mm real) short;
    the chin was moved 16 mm forward and 11 mm down, the visor raised 5 mm so the brows show, brows thinned by 18 %. The second tail pipe (`TK_tail2`, x -0.15, z 0.46) and clamp bands (`TK_bands`) were added to the engine.

21. **Helmet edge, facets, engine, eyes (2026-10-25 late).** The helmet shell was rebuilt with a real front opening whose edge is snapped onto the blueprint curve and a rolled brown bead along it (`HM_bead`), then decimated (shell 4.4k, bead 1.1k triangles);
    the jacket and jeans were re-painted in 31 to 64 larger facets per part with custom split normals blended 88 % toward the facet normal (flat planes with a soft edge, as in the hero); the engine got six cooling fins per cylinder (`TK_fins`),
    rivet rows (`TK_engrivets`) and flanges (`TK_flange`). The eyes were rebuilt from the front blueprint measurements (centres x +-0.032, half width 17 mm, 12 mm tall; iris radius 7 mm) and the brows widened by 40 %, set 12 mm apart.
    **Colour overshoot warning:** a second blue lift on the kart cream turned it pink-violet (h331) in the engine; the first calibration had already hit the hero (h36, s0.16, v0.92 at the tub). Measure first, then change.
    The driver is now 45.5k triangles (Kira 33.6k, Mika 16.8k): the scene budget of 12 drivers has not been measured (open item).

## Quality report (own assessment 2026-10-25, engine captures `tex-r9`, nothing here is an approval)

Status after the first report: the fidelity passes (painted head, fold relief, ambient occlusion, rebuilt helmet, face, boots, hands, leather plates, third kart build), the head weights, the leg and deck change and the racer scale 1.2 (driver and kart) described above came later.
Own re-estimate after the last engine capture (`build/evidence/art-benchmark/e17`): **driver about 82, kart about 76** against the 90 target (face rebuilt, jacket and jeans painted in facets, fatter dark tyres, thicker cage and bumper tubes); the older table below is not re-scored line by line.
Largest remaining gaps: the jacket and jeans have smooth shading where the hero shows crisp planar facets and fold lines; the nose and chin profile; the hero's tyres are fatter with a sidewall ring and a tread pattern; the cage tubes, bumper bar and
the twin-pipe engine are simpler than the hero's; the kart's cream is darker than the studio render under the track light.

Judged against the hero art at gameplay distance (chase camera), hero distance (showcase 1 to 4) and close-up (19 to 21). The scores are my own numbers on the component scale of `docs/art-pipeline-mika-blaze.md`.

| Component | Status | Observed deviation vs reference | Next correction | Score |
| --- | --- | --- | --- | ---: |
| Silhouette and proportions (driver) | OK | front IoU 0.94, side 0.90, back 0.90 (standing, own renders at the blueprint scale) | none known | 84 |
| Jacket, jeans, belt, boots, gloves | OK | all hero details present (pockets, zips, yokes, rivets, stitching, buckle, cuffs, laces); the surfaces are flat vertex colours, the hero has soft painted gradients and fold shading | fold relief on the jacket and jeans | 72 |
| Helmet | OK | shell, peak, stripes and studs match; the hero shell is smoother and glossier, the ear flaps are plain | gloss through the shader, flap shape | 70 |
| Face | NEEDS_WORK | proportions, eyes, brows and the wide smile follow the front blueprint; skin tone measured in the engine; the beard edge is stair-stepped (head mesh too coarse there), the nose is a smooth bump without the hero's shading, no ears | beard edge, nose shading, ear shapes | 55 |
| Hair | NEEDS_WORK | nape painted on the head, no strands; the helmet covers the rest | strand ribbons at the nape and the sideburns | 45 |
| Rig, clips, expressions | OK | 28 clips, four face actions, joint speeds sampled for every clip; wrist bend on the wheel 13 to 21 degrees in every driving clip (measured on every second frame), 4 to 63 degrees in the hand brake pull | real-time playback review | 74 |
| Kart: nose and body | OK | cream nose cone with the blue stripes, panels with rivets and louvres in the hero's positions; the hero's panels are more faceted and layered | faceted side bodies, nose shading | 62 |
| Kart: frame and suspension | OK | open brown tube frame with hoop, braces, suspension and cage as in the hero | thicker front axle, more cross links | 68 |
| Kart: wheels | OK | seven-window dish wheels with disc and bolts, three-groove tread; the hero tyres are fatter with a sidewall ring | tyre profile, hub detail | 66 |
| Kart: cockpit, seat, steering | OK | quilted bucket seat with piping, wooden wheel on a column, pedals, hand brake lever | seat headrest holes, dashboard | 63 |
| Kart: engine and rear | OK | block with fins, intake, exhaust and bumper; simplified compared with the hero's riveted twin-pipe engine | second pipe, rivet bands | 58 |
| Engine integration | OK | build, Lua tests (roster, racers, foundation, driver_motion, racers_view) pass; validation and smoke: see the status paragraph below | 12-driver frame time not measured | 70 |

Weighted by what the player sees most (chase view: silhouette, colour, kart rear and nose, wheels): **driver about 70, kart about 62. The target of 90 is not reached on either.** These are own numbers, not a rating by the owner.
What is missing compared with Kira's last state (89 / 84): about twelve rounds of detail (hair, facets, relief, gloss), none of them started here.
