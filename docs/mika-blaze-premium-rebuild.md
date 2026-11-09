# Mika Blaze — premium stylized rebuild (2026-10-07)

> **Superseded 2026-11-08.** The Mika Blaze rebuilt here (47k triangles, 65-bone rig, the "visual benchmark" below) was replaced in the game by the true low-poly Mika Blaze and Hard Rock Kart; see [art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md#true-low-poly-integration-2026-11-08) and [art-style.md](art-style.md). The text below is kept as history of the earlier, denser model; it is **not** the benchmark any more, and the 65-bone / `face_*` bone names it lists never matched the shipped 55-joint skeleton (`eye.L/R`, `brow.L/R`, `mouth`).


Status: **approved as the visual benchmark for the roster (2026-10-07).** Mika was rebuilt from
scratch against the red/black/white reference sheet now stored as
[`assets/blender/references/mika-blaze.png`](../assets/blender/references/mika-blaze.png)
(provenance and SHA-256 in `golden-sample.json`). Art authority remains [art-style.md](art-style.md);
delivery rules remain [3d-asset-standard.md](3d-asset-standard.md). Earlier Mika reports
([golden sample](mika-blaze-golden-sample.md), [refinement](mika-blaze-refinement.md)) describe the
superseded pink/purple design and the retired generator modules.

## How it was built

Authored interactively in the live Blender 5.2 session through Blender MCP (no generator script,
no AI mesh, no downloaded character). The editable master is
`assets/blender/drivers/mika-blaze.blend`; it is the only source of truth for geometry, weights and
actions. The historical `tools/blender/mika_*.py` modules cannot rebuild this asset and must not be
run against it. Iteration used matched-scale overlays of the reference (front/side/back at
3.146 mm per reference pixel) and EEVEE review renders, then real Defold captures.

Measured reference proportions (standing, sole at 0): chin 1.343 m, eyes 1.438 m, hair top 1.62 m,
shoulders 1.28 m, crop-top hem 1.13 m, belt 1.00 m, crotch ≈0.85 m, knee ≈0.53 m, shoe top ≈0.22 m.
Face width 0.165 m; eye opening ≈4.5 × 3.7 cm, eye centres ≈9.4 cm apart.

## Asset

| Item | Value |
| --- | --- |
| Runtime mesh | one skinned primitive, 47,282 triangles, 79,662 GLB vertices, 4.73 MB |
| Master parts | 218 mesh objects in `MIKA_body/face/hair/cloth/acc`, rig `RIG_mika` |
| Material | one opaque `Surface`; `Color` RGB = palette, alpha = surface code (0 / .25 / .5 / .625 / .75 / 1) |
| Skeleton | 65 deform bones, single root `root`, ≤ 4 influences, normalized |
| Origin | seat/hip pivot: standing rest pose with the hip joints at the origin, feet at −0.875 |
| Clips | ten action GLBs in `assets/processed/drivers/mika-blaze-animations/` |

Triangle use by region (before the final overlay re-projection, which added ≈1.3k in the graphic
overlays): hair 11,984 (scalp cap, bangs, framing locks, layered top, nape spikes, core plus 30 petals
of the ponytail, scrunchie); jacket/crop top/collar 7,588; head and ears 6,024; shoes and ankles 5,512;
arms, hands and gloves 5,272; pants, belt and straps 5,134; eyes, brows, mouth and expression pieces
2,456; headphones and earrings 1,176; midriff 812. The figure is above the 15k–30k guidance; no
reducer was used and no LOD is claimed (none is consumed at runtime).

Design notes: big amber eyes built as polar meshes clipped by the lid shape (pupil, gradient iris,
limbal ring, lid shadow) with emissive highlights on the same screen side, heavy upper lash line with
wing, thick angled brows between the bang tips, a small upturned nose and a smirking mouth; skin form
is painted into vertex colour because the hero shader flattens skin light. Hair is faceted, flat-shaded
clumps (chestnut with red streaks); the ponytail is a tapered core with petals so it reads as a bushy
fan from every side. Clothing uses triangulated flat facets; graphics (`01`, lightning bolts, checker
bands, piping, glove patches) are projected overlay parts with a little thickness.

Preview note: the master `Surface` material passes `Color` through a 2.2 gamma node so EEVEE shows the
raw palette values the way Defold does; this node is not exported.

## Rig, weights and expressions

Bones: root, pelvis, spine_01, spine_02, chest, neck, head; clavicle/upper_arm/forearm/hand and
thumb/index/middle/ring/pinky 01–03 per side; thigh/shin/foot/toe per side; pony_01–05; strap_01.R;
face switches `face_eye_open.L/R`, `face_eye_closed.L/R`, `face_mouth_smile`, `face_mouth_grin`.

Weights are rule based: chain blending along limbs with joint zones (shoulder, elbow, wrist,
knuckles, hip, knee), a spine blend with a shoulder zone for torso, crop top and jacket, a split crotch
for the pants, the whole face above the jaw loop on `head`, the ponytail projected onto its chain,
rigid shoes/belt/hardware. Expressions need no morph targets or shader change: closed-eye arcs and
the open grin sit 4.2 mm under the skin at rest and the face bones translate them out while the open
eyes or the smile move in (blink, wink, grin).

## Clips (24 fps)

| Clip | Frames | Use |
| --- | ---: | --- |
| `drive_idle` | 61 (loop) | breathing, beat head bob, micro steering, one blink |
| `drive_left` / `drive_right` | 37 (loop) | hands follow the wheel rim, lean into the turn, ponytail swings out |
| `drive_accel` / `drive_brake` | 20 | pressed back with a grin / lurch forward with a squint |
| `drive_hit` | 18 | sideways jolt, head snap, eyes shut, ponytail whip |
| `garage_idle` | 73 (loop) | relaxed look around, beat, blinks and a wink with a grin |
| `victory` / `defeat` | 60 | fist beside the head with grin and wink / slump, head drop, sigh |
| `stand_idle` | 73 (loop) | standing presentation: weight shift, sway, wink (not used by the race yet) |

Lengths match `driver_motion.lua` (`DURATION`); loops repeat their first frame at the end.

## Seat fit

All five karts share one cockpit relative to the seat point: grips at (±0.168, 0.27 up, 0.458
forward), cushion top 2 cm below the seat point, footwell wall 0.60 m forward, floor 0.54 m below.
Seated pose: hips 7 cm above the seat point, an 11° forward lean so the 0.46 m arms reach the grips,
ankles at 0.378 m forward / 0.42 m down, toes just behind the footwell wall. Live BVH checks in the
seated pose found no hair/kart contact and only intentional contacts (seat cushion, cockpit rim under
the baggy trousers, toe tips on the footwell wall, gloves around the grips).

## Defold integration

- `assets/presentation.json`: animated `mika-blaze` entry (skinned material, skeleton, ten clips,
  default `drive_idle`); generated `.model`, `.animationset`, factories and `racers.lua` via
  `./tools/assets data`.
- `game/content/racers.json`: driver `mika_blaze` (`animated`); she is the first entry (player
  default) in the Riff Runner. Kira Volt remains a defined driver but is no longer on the default grid.
- `game/content/foundation`: AI personality and initial unlock for `mika_blaze`.
- `game/core/racers/view.lua`: animated drivers get a `driver_motion` state; clips restart only when it
  says so, hits come from the race bus, pause freezes `playback_rate`, finishing plays victory/defeat.
- Garage: `garage_driver` uses Mika and plays `garage_idle` (`game/ui/showcase/garage_kart.lua`).
- `tests/driver_motion.lua` and `tests/racers_view.lua` now run in `./tools/validate`;
  `tests/foundation.lua` derives the duplicate-name expectation from the first entrant.

## Validation (final state)

| Check | Result |
| --- | --- |
| `art_quality.inspect` + `check_driver_clips` on the runtime GLBs | pass: 1 mesh/primitive, 1 opaque `Surface`, `COLOR_0` codes valid, 65 joints with one root, ≤ 4 normalized influences, 10 clips each with one animation on the full skeleton; no advisory warning |
| `validate_anime_assets.py -- drivers/mika-blaze` (read-only source/export/round trip) | `ART_SOURCE_VERIFIED drivers/mika-blaze 47282 triangles; master and runtime unchanged` |
| Re-export of the saved master | byte-identical to the shipped mesh GLB |
| `./tools/validate` | `VALIDATION PASS` (266 Lua files, incl. driver_motion and racers_view) and 131 Python tests OK |
| `./tools/defold build` | pass |
| `./tools/defold smoke --probe-timeout 900` | `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps` |
| `render_audit/capture.py` (grid, racing, four close views) and `golden_sample_shots.py` (Garage) | captured; Mika renders skinned and animated in race and Garage |

No input/controller code changed, so `input-smoke` was not required. Xvfb renders on the CPU; no
timing here is GPU performance evidence. Evidence sheets (git-ignored) are in
`build/evidence/mika-premium-rebuild/`: reference comparisons for body and face, driving and
expression clip strips, race and Garage captures.

Decal note: concave overlay outlines (bolts, `01`) must be triangulated after `normal_update()`;
without it a tilted ngon triangulates into a wrong shape. The overlays were rebuilt with that fix.

## Known gaps

- Pants are slimmer in profile than the reference; the reference hair mass is slightly larger.
- Kira Volt is off the default grid until a driver selection exists.
- `validate_mika_clips.py` / `validate_mika_hair_clearance.py` target the retired object names; the
  clearance for this asset was checked live in Blender (see Seat fit).
- No LODs; runtime distance switching does not exist yet.
