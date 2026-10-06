# Mika Blaze focused refinement — pass 2 — 2026-10-06

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.

> Later pass: the [Golden Sample animation pass](mika-blaze-golden-sample.md) rebuilt Mika from her generator modules and replaced
> this document's rig, runtime-export and budget statements (it is now skinned and animated, 114,584 triangles, 52 bones). This
> file stays the record of passes 1 and 2.

Status: **integrated and validated refinement candidate, pending explicit visual approval**.
This pass refines the existing production character against the supplied concept art. Pulsefire GT-1,
every other driver and kart, driving physics, controls, saves and selection identities are unchanged.
**No roster propagation is authorized** until Mika receives explicit visual approval.

Pass 1 (earlier the same day) established the in-place refinement pipeline. Judged against the concept art and
the actual Garage, its result still had a flat mask-like face, spear-tipped bangs, side locks that read as
twin-tails, a bare lower skull from behind, plain boots and a floating hair tie. Pass 2 rebuilds those parts from
the archived Round 2 input with the same pipeline (the retired contour tool); pass 1 numbers are kept below for comparison.

## 1. What changed

- **Head:** new facial profile and jaw, vertices redistributed toward the face, relaxed anime eyes, closer brows,
  fuller lips, rebuilt ears, painted form shading.
- **Hair:** replaced rope-like tubes with a three-level hierarchy of flat cupped locks, a scalp cap with a
  designed hairline and a ponytail gathered at a bobble.
- **Hands:** lofted gloved palm with painted back-of-hand panel, continuous fingers with knuckle bulges and nails,
  thumb with a base.
- **Outfit:** violet-black jacket separated from a near-black crop top, orange hem piping, a real stand-up
  collar, baggy-to-gathered trousers with an elastic ankle cuff, and replacement chunky boots.
- **Budget:** 141,560 → **130,504** triangles (−7.8 %), 5.33 → 4.35 MB GLB, one runtime mesh and material.

## 2. Deliberately preserved

The 51-bone skeleton (names, parents, rest transforms), both authoring actions (`Stand_Confident`,
`Drive_Seated`) and their keyframes are identical to the archived input; the retired snapshot measurement tool asserts this against the
Round 2 base, pass 1 and the current file. The body, torso, sleeve, forearm and thigh meshes keep their topology
(arms group: 9,032 triangles in all three versions). Gameplay scale, seat pivot, grip anchors, the black/purple/orange
identity, headset, crop top, utility accessories, `hero_surface` constants of `mika.material`, the player ID,
factory, display data, save schema, AI/co-op logic and every kart are unchanged. The runtime GLB still has no skin or
animation: the exporter bakes `Drive_Seated`, and game-object steering/lean is the animation system.

## 3. Face

Measured against the three views of the real Garage ([face](../build/evidence/mika-refinement-v2/comparison/garage-face.png)).

- **Shape:** narrower heart-shaped jaw, a small rounded chin, cheek volume that lifts with the smile, gentle
  eye-socket and brow ridge, temple and jaw hollows. The face is a height field of an explicit side-view silhouette
  curved around the head, not a flat plate with bumps. Head 0.252 → 0.245 m, so the figure is 6.78 heads tall
  (was 6.60; target 6.5–7).
- **Resolution where it shows:** the 65 × 96 grid keeps its topology, but rows are denser around the eyes, nose and
  mouth, and columns crowd the front (about 1.7× the spacing density across the face).
- **Eyes:** almond openings whose lid profile has a rounded inner corner, a peak slightly inside centre and a
  sharper, lifted outer corner (opening height about 0.020 m on 0.058 m width, aspect 0.35 against 0.43 in pass 1, with the lids covering part of the iris).
  The iris is clipped by the lids, so the eyelids shape the eye. Golden gradient iris with limbal ring, tall
  pupil, two catchlights, upper-lid shadow and warm inner corner painted on the sclera, thick upper lash line with
  a tapering wing, lighter lower line, soft lid fold.
- **Brows:** closer to the lid, rising to an arch and tapering at the tail.
- **Nose:** narrow bridge, small rounded tip, subtle wings and nostrils, a nasion dip; understated from the front,
  with believable form in 3/4 and profile.
- **Mouth:** closed smile with lifted corners and a slight asymmetry, an upper lip with a bow and a fuller lower
  lip. Protrusion was reduced after the profile review so the mouth does not beak out past the nose tip.

## 4. Hair

- **Primary:** scalp cap with a hairline that dips over and behind the ear, volume at crown and back, shallow ridges
  radiating from the whorl, full nape coverage; the ponytail root is a dark bobble the hair gathers into.
- **Secondary:** ten bangs in three groups (two broad curtain sweeps, five medium locks, three thin strands) from a
  part just left of centre, tips kept above the brows; two framing locks per side; side-back and nape locks;
  four broad primary ponytail masses (36 % width at the tie blooming to full width) and six secondary locks of
  different length, yaw and wave.
- **Tertiary:** three thin accent strands and one crown curl.
- Locks are flat cupped blades that lie on the skull (frame follows the same height field as the head) or flow
  behind it, with sunk roots so they emerge from the hair mass.
- Colour: root shadow, a per-lock layer tone, faint pale tips, soft crest highlight; `HAIR_PINK` is slightly hotter
  than the shared `PINK` because the cool race key light bleaches a pastel pink toward lilac.
- No seat intersection: [`hair-clearance.json`](../build/evidence/mika-refinement-v2/hair-clearance.json).

## 5. Anatomy and hands

Limb lengths and the skeleton are unchanged; proportions are 6.78 heads with a slimmer jaw and a collar that covers
more of the neck. Each hand is now: a lofted palm (wrist to knuckle line, rounded closure) with a crisp purple
back-of-hand panel and orange trim painted per face, four continuous fingers (22 stations × 12 sides) with
knuckle bulges at the real joint stations, a glove hem and nails, and a thumb with a thenar base. Fingers and thumb
run slightly past the last bone tail so they have a real tip pad. Weights blend along the existing finger bones.
Hand-to-grip distance in the 25 assemblies is **26.3 mm maximum** (limit 65 mm; pass 1: 25.9 mm).

## 6. Outfit

- **Jacket:** violet-black shell over a near-black top, purple lining, orange satin hem piping, wider hem flare;
  sleeves use the same shell colour with satin racing panels. A new stand-up collar (open at the front, purple
  lining, orange piping) replaces two shoulder blobs.
- **Trousers:** fuller thigh, knee fold, gathered ankle blouse and an elastic cuff with an orange edge, over the
  retained cutouts, pockets and stripes.
- **Boots (replaced):** stacked-footprint sole (thick, orange midsole stripe, darker tread), a toe-box ramp to an
  ankle shaft, painted toe cap, heel counter and lace panel, padded collar with piping, flat wrapping instep and
  ankle straps with steel buckles, retained toe bumper. The footprint matches the old boot (about 12 × 21 cm).

## 7. Materials and shading

One opaque `Surface` material remains in source and GLB; `COLOR_0` alpha is a surface-response code, never
transparency (0 emissive, .25 hair, .5 metal, .625 skin, .75 satin, 1 matte). The shared hero shader flattens skin
lighting, so facial form is painted into vertex colour: cheek blush, brow/socket shade, shade beside and under the
nose, under the lower lip, under the jaw, forehead falloff under the bangs, and where the ear joins the head. Satin
is limited to racing panels and piping; textiles stay matte; hardware keeps the metal response. Normals come from
smooth curved topology; there is no faceting on the forehead, cheeks or nose. `mika.material` keeps its original
constants: an A/B of a crisper terminator was visually indistinguishable in the Garage, so it was not changed.
Blender previews use a EEVEE key/fill/rim and the Standard view transform; the old Workbench studio light and
AgX made skin and hair read grey and are not the Defold result.

## 8. Rig changes

None. Bone names, hierarchy, rest transforms and both actions are identical (asserted in the retired contour tool and
the retired snapshot measurement tool). New meshes bind to existing bones: palm to `hand.*`, fingers to their finger chains with
blended joint weights, boots to `foot.*`, trouser cuffs to `leg.*`, collar to `chest`, hair to `head` or the
three-bone `pony` chain. Deformation was inspected visually in both authoring poses (shoulders, elbows, wrists, neck, hips,
knees, ponytail) and no skinning artifacts were observed; the runtime export is the baked seated pose.

## 9. Triangles and geometry

| Metric | Round 2 base | Pass 1 | Pass 2 (current) |
|---|---:|---:|---:|
| Source vertices | 71,118 | 71,270 | 65,550 |
| Exported vertices | 113,359 | 115,125 | 87,039 |
| **Triangles** | **141,560** | **141,956** | **130,504** |
| Source mesh objects | 158 | 135 | 140 |
| Runtime mesh / node / primitive | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| Materials | 1 | 1 | 1 |
| GLB bytes | 5,327,428 | 5,388,828 | 4,352,648 |
| `.blend` bytes | 1,761,718 | 1,775,703 | 1,834,443 |
| Bones / actions | 51 / 2 | 51 / 2 | 51 / 2 |
| Heads tall | 6.60 | 6.60 | 6.78 |

| Triangle group | Round 2 base | Pass 1 | Pass 2 | Pass 2 vs base |
|---|---:|---:|---:|---:|
| Head / face (incl. ears, lips) | 20,104 | 21,144 | 20,376 | +272 |
| Eyes, lids, brows, lashes | 9,700 | 10,916 | 7,052 | −2,648 |
| Hair | 37,460 | 32,976 | 28,488 | −8,972 |
| Torso / outfit | 25,016 | 25,016 | 25,004 | −12 |
| Arms | 9,032 | 9,032 | 9,032 | 0 |
| Hands / wrist accessories | 9,832 | 12,144 | 7,848 | −1,984 |
| Legs / attached utility pieces | 16,600 | 16,600 | 18,328 | +1,728 |
| Boots / boot accessories | 13,816 | 14,128 | 14,376 | +560 |
| **Total** | **141,560** | **141,956** | **130,504** | **−11,056** |

Where geometry was spent and why: the **hair** is still the largest group, but its tris moved from 29 uniform
tubes to 34 shaped blades; broad ponytail masses and the cap get smooth 12-side, 44-station cross-sections and
thin accents get 8. **Legs** gained two trouser cuffs (1,728). **Boots** gained a real sole, shaft and straps for
+560. The **head** keeps its grid but spends rows and columns on the face. **Savings** came from hidden or
over-sampled geometry: eye layers (40 angular samples, 5–6 rings), 8-sided lid tubes, 22-station fingers, and
a 64 × 24 hair cap. All resolution parameters are named constants (see the pipeline doc), not quotas. The master
still exceeds the standard's ≈60–80k LOD0 guideline, as the Round 2 base already did; this pass does not reduce
it further without profiling evidence, and LODs remain separate scoped work.

## 10. Validation

- Source/GLB roundtrip **passed** (`validate_anime_assets.py`): 130,504 triangles, one material, zero non-manifold
  edges, one node/mesh, only `POSITION`/`NORMAL`/`COLOR_0`, surface codes in the allowed set, metre scale / Y-up /
  +Z-forward / seat pivot, restored authoring action.
- All 25 driver/kart assemblies **passed** at steering ±0.32 and lean ±0.065 rad: no body or wheel
  intersections ([`assembly.json`](../build/evidence/mika-refinement-v2/assembly.json)).
- Hair/seat clearance **passed** (zero intersections, 34 hair objects).
- `./tools/validate` **passed**: licenses and source hashes, 265 Lua files, world and gameplay assertions and 126
  Python tests, including that Mika's material cannot propagate to another asset
  ([`validate.log`](../build/evidence/mika-refinement-v2/validate.log)).
- `./tools/defold build` **passed**. `./tools/defold smoke` **passed** on the final asset (five drivers, Bullet
  ground/ramp queries, three valid laps) with `--probe-timeout 420`, in 4m45s, against 4m39s for the Round 2 base
  asset in the same session ([`smoke.log`](../build/evidence/mika-refinement-v2/smoke.log)). **At the default 180 s
  probe limit the final asset failed twice** (`Engine smoke exceeded 180 seconds`). An earlier run on the
  pre-final asset had passed that limit in 2m55s, so there is almost no margin. A control run of the unmodified
  Round 2 base asset also exceeded 180 s in this session, so the failures come from a slower, loaded machine
  (CPU-rasterized Xvfb, concurrent desktop and LLM-server load), not from the asset; Mika's triangle count went
  down. The default limit should be raised or the smoke run on a quiet machine. No input/controller code changed,
  so no input-smoke run was required.
- `python3 -m py_compile` of the changed tools and `git diff --check` **passed**.
- Controlled GPU timing (native Radeon 780M, OpenGL, 1920 × 1080, HIGH, VSync off, solo eight-racer scene, three
  interleaved 12 s runs each, same machine): pass 2 median **2.41–2.49 ms** (p95 4.05–4.36), Round 2 base
  **2.47–3.14 ms** (p95 4.35–5.26), pass 1 2.45 ms. That is no regression and within run-to-run noise. They are
  wall-clock full-scene frame times, not isolated GPU timestamps. Pass 1's recorded 17.6 ms median was measured
  under different system load and is not comparable. See
  [`performance/`](../build/evidence/mika-refinement-v2/performance/).

## 11. Evidence

Open the [review page](../build/evidence/mika-refinement-v2/review.html) for the three-up sheets (Round 2 base,
pass 1, pass 2). Studio views use one camera and one light for all three versions; the Garage views are actual
Defold captures with the same dev cameras. Studio skin looks pale because of the studio light; the Garage is the
presentation benchmark.

| View | Three-up sheet | Pass 2 only |
|---|---|---|
| Face close-up | [studio](../build/evidence/mika-refinement-v2/comparison/studio-face.png) · [Garage](../build/evidence/mika-refinement-v2/comparison/garage-face.png) | [after](../build/evidence/mika-refinement-v2/after/face.png) |
| Face 3/4, profile | [3/4](../build/evidence/mika-refinement-v2/comparison/studio-face-three-quarter.png) · [profile](../build/evidence/mika-refinement-v2/comparison/studio-face-profile.png) | |
| Front, seated | [sheet](../build/evidence/mika-refinement-v2/comparison/studio-front.png) | [after](../build/evidence/mika-refinement-v2/after/front.png) |
| Standing / 3/4 | [sheet](../build/evidence/mika-refinement-v2/comparison/studio-standing.png) | [after](../build/evidence/mika-refinement-v2/after/standing.png) |
| Side, seated | [studio](../build/evidence/mika-refinement-v2/comparison/studio-side.png) · [Garage](../build/evidence/mika-refinement-v2/comparison/garage-side.png) | [after](../build/evidence/mika-refinement-v2/after/side.png) |
| Rear, seated | [studio](../build/evidence/mika-refinement-v2/comparison/studio-rear.png) · [Garage](../build/evidence/mika-refinement-v2/comparison/garage-rear.png) | [after](../build/evidence/mika-refinement-v2/after/rear.png) |
| Seated 3/4 | [studio](../build/evidence/mika-refinement-v2/comparison/studio-three-quarter.png) · [Garage assembly](../build/evidence/mika-refinement-v2/comparison/garage-assembly.png) · [Garage body](../build/evidence/mika-refinement-v2/comparison/garage-body.png) | [after](../build/evidence/mika-refinement-v2/after/three-quarter.png) |
| Gameplay distance | [studio](../build/evidence/mika-refinement-v2/comparison/studio-gameplay-distance.png) · [grid](../build/evidence/mika-refinement-v2/race/grid.png) · [racing](../build/evidence/mika-refinement-v2/race/racing.png) | [after](../build/evidence/mika-refinement-v2/after/gameplay-distance.png) |
| Hands, upper body, legs, boots | [hands](../build/evidence/mika-refinement-v2/comparison/studio-hands.png) · [upper](../build/evidence/mika-refinement-v2/comparison/studio-upper-body.png) · [legs](../build/evidence/mika-refinement-v2/comparison/studio-lower-body.png) · [boots](../build/evidence/mika-refinement-v2/comparison/studio-boots.png) | |

## 12. Known remaining weaknesses

- The face is a static construction. Eyes, lids and lips are layered shapes, with no blend shapes, so there is no
  facial animation. Skin form is painted, not shaded, because the hero shader flattens skin lighting.
- Hair is baked in the seated pose. Lock tips are sharp and similar; in the standing pose the ponytail is a thin
  curtain behind the back; from behind and the side the cap is a smooth dome with shallow ridges. Some bare skin
  remains around the ear.
- Under the cool Iron Chorus lights the ponytail still shifts toward lilac in some race frames (every version does;
  the hotter hair pink improves but does not remove it). That is an environment-lighting limit, not geometry.
- The jacket's front opening, lapels and straps are the retained Round 2 forms, so the jacket still reads mostly at
  the sides and sleeves; cargo pockets, thigh cutouts and straps stay simple boxes; trouser graphics are simpler than
  the concept.
- Hands are stylized and the thumb sits on the +Z side as the rig dictates; fingers are not individually animated
  at runtime. Boots are mostly hidden in the Garage footwell and have no modelled tread.
- The neck still reads slightly long in close-ups; moving it would mean changing the rig pivots.
- 130k triangles is above the standard's 60–80k guideline and there are no LODs.

## 13. Recommended final polish

Artist adjustment of eye shading and lash weight; soften and vary ponytail tips and add secondary motion; widen the
jacket's front panels and rework the lapels; replace the cargo pockets with designed forms; LOD1/LOD2 for racing
distance after profiling; lighting tweaks for pink consistency in the Iron Chorus pools. None of this is started.
Do not use the refined construction as the roster template until Mika receives explicit approval.

## 14. Confirmation: no other driver or kart changed

[`preservation.json`](../build/evidence/mika-refinement-v2/preservation.json) compares 31 recorded files (every
other driver and kart source and GLB, the shared wheels, `lowpoly.fp`, `hero.material` and the Kenney source
archive) with the manifest recorded at the start of this pass: only `assets/blender/drivers/mika-blaze.blend` and
`assets/processed/drivers/mika-blaze.glb` differ. `assets/source` is untouched and `./tools/validate` re-verifies
its hashes. `game/render/mika.material` is byte-identical to its start state.

Other files touched by this pass, all outside any other driver or kart: development-only Garage review cameras
`body`, `rear`, `side` in `game/ui/showcase/pose.lua` (selected only by `racing.golden_review`; the normal Garage
camera is unchanged) and the matching view list in `tools/validation/golden_sample_shots.py`; one additive helper
`profile_at` in `tools/blender/hero_forms.py` (`profile()` itself is unchanged, and no other asset was rebuilt);
`mika_style.paint_grid`/`smoothstep`; the license registry entry for Mika.

## Files changed by this pass

- Production asset: `assets/blender/drivers/mika-blaze.blend`, `assets/processed/drivers/mika-blaze.glb`.
- Mika authoring: `tools/blender/mika_head.py`, `mika_hair.py`, `mika_hands.py`, `mika_clothing.py`, `mika_boots.py`
  (new), `mika_body.py`, `mika_style.py`, `review_mika.py`,
  `validate_mika_hair_clearance.py` (new), `hero_forms.py` (additive).
- Validation and evidence tooling: `tools/validation/mika_review_gallery.py` (new), `mika_preservation.py` (new),
  `golden_sample_shots.py`, `game/ui/showcase/pose.lua` (dev views).
- Registration and docs: `assets/licenses/registry.json`, this report, `docs/golden-sample-pipeline.md`.
- Evidence and logs: `build/evidence/mika-refinement-v2/` (generated, ignored).
