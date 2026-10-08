# Mika Blaze Golden Sample — skinned, animated (2026-10-06)

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.

Status: **integrated and validated candidate, pending explicit visual approval.** Only Mika Blaze changed. Pulsefire GT-1
geometry, Drivers/Karts 02–12, driving physics, controls, saves and selection identities are untouched, and no roster
propagation was authorized until Mika was approved. This pass used the superseded realism direction; current visual direction is [Premium Stylized Low-Poly Anime Racing](art-style.md); technical
guidance is the [3D asset standard](3d-asset-standard.md); the build recipe is the
[Golden Sample pipeline](golden-sample-pipeline.md). This pass supersedes the in-place refinement of
[mika-blaze-refinement.md](mika-blaze-refinement.md), which remains the record of passes 1 and 2.

## 1. What changed

| Area | Result |
|---|---|
| Runtime | Mika is now a **skinned mesh with nine baked clips** played by Defold. Before, the exporter baked a static seated pose and only game-object lean and steering moved. |
| Face | Rounder, shorter lower face (the chin now carries the face plane instead of receding), eyes 16 % wider with a 39 % taller opening (peak lid-to-lid height 20.2 → 28.0 mm) and the iris almost fully visible, readable nose with recessed nostrils, wider fuller lips, brows lowered to the new eye line, and ears rebuilt (the helix ring had been built in the wrong plane). |
| Hair | Bangs are fewer, broader, overlapping locks with blunt soft tips instead of spear points; the framing locks are wider with a clear left/right length difference; the ponytail is **five large clumps, two secondary locks and three accents** with S-waves and staggered lengths instead of thirteen slender near-parallel blades. |
| Hands | Judged about 30 % short of a 1.66 m figure in Round 2 (wrist to fingertip about 12 cm); scaled 1.30 along the hand and 1.12 across/through, identically in mesh, rig joints and weights. Maximum hand-to-grip offset 27.5 mm (limit 65 mm). |
| Rig | 52 bones (was 51): the ponytail has four stages. Skin weights are rebuilt as position-based gradients (before: 90.6 % of vertices rigid to one bone). |
| Clips | `drive_idle`, `drive_left`, `drive_right`, `drive_accel`, `drive_brake`, `drive_hit`, `garage_idle`, `victory`, `defeat`. |
| Budget | 130,504 → **114,584** triangles (−12.2 %). |

## 2. Final statistics (published source and exports)

| Metric | Round 2 (pass 2) | Now |
|---|---:|---:|
| Source vertices | 65,550 | **57,586** |
| Source triangles | 130,504 | **114,584** |
| Exported vertices / triangles | 87,039 / 130,504 | **76,496 / 114,584** |
| Mesh objects (source) | 140 | **138** (one joined mesh, one primitive, in the GLB) |
| Materials | 1 (`Surface`) | **1** |
| Bones / deform bones / helper-control bones | 51 / 51 / 0 | **52 / 52 / 0** |
| Actions | 2 single-frame poses | **9 clips + the 2 authoring poses** |
| Max skin influences per vertex | 2 | **3** (Defold limit 4) |
| Mesh GLB | 4,352,648 B | **5,370,136 B** (skin and weights added) |
| Nine clip GLBs | — | **1,203,148 B** in total (83–201 KB each) |
| Source `.blend` | 1,834,443 B | **2,516,817 B** (nine actions) |

Clip lengths at 24 fps: `drive_idle` 2.50 s (loop), `drive_left`/`drive_right` 1.50 s (loops), `drive_accel`/`drive_brake`
0.79 s, `drive_hit` 0.71 s, `garage_idle` 3.00 s (loop), `victory`/`defeat` 2.46 s. Loops repeat their first frame at the end.

Triangle distribution, with why each region has the geometry it has:

| Region | Round 2 | Now | Why |
|---|---:|---:|---|
| Head / face (incl. ears, lips) | 20,376 | 18,352 | The 65 × 96 head grid (12,476) is kept: it carries the face. Ears were rebuilt correctly and with fewer samples (hair covers most of them). |
| Eyes, lids, brows, lashes | 7,052 | 6,532 | Eye layers 40 → 30 angular samples; the lids still shape the visible eye. |
| Hair | 28,488 | 23,568 | The scalp cap's never-seen inner shell was trimmed (64 × 24 → 52 × 20) and the bobble slimmed; the clumps are fewer and larger with 12-sided, 44-station cross-sections. |
| Torso / outfit | 25,004 | 21,844 | Neck and headset cups were over-sampled; jacket, crop top and collar are unchanged. |
| Arms | 9,032 | 9,032 | Hero-visible in the Garage; unchanged. |
| Hands | 7,848 | 7,848 | Same continuous fingers (22 stations × 12 sides), now at the right size. |
| Legs | 18,328 | 18,328 | Unchanged. Reducing the trouser grid to 24 × 24 was tried and left comb-like shards because the grid also defines the cargo cutouts and the stripe colours, so it was reverted. |
| Boots / accessories | 14,376 | 9,080 | In the footwell; upper 52 × 32 → 38 × 22, straps lighter. |

**The master is still above the standard's ≈60–80k LOD0 guideline (114.6k, +43 % over the upper end).** Head, eyes, hair and
hands, the regions the brief names as highest value, hold 56 k of it; going lower would have meant cutting exactly those
or accepting artifacts in the visible legs. The guideline is not a quota, but this is a deviation that needs a decision
rather than a quiet pass, and LODs for racing distance remain separate scoped work.

## 3. Rig, weights and clips

- **Skeleton:** the 51 Round 2 bones keep their names, hierarchy and rest transforms; `pony.04` was added and the ponytail
  chain was re-fitted to the real hair centre line. Single root `root`, as Defold requires.
- **Weights:** `mika_weights.py` blends waist (pelvis/spine/chest), shoulder cap (chest/clavicle/upper arm), elbow, wrist,
  neck, hip, knee, ankle and the four ponytail stages along the limb or hair; fingers keep their joint blends.
- **Clips** are solved procedurally (see the pipeline doc): torso rotations, arm IK to the wheel rim rotated about the wheel
  axis, legs on the pedals, ponytail follow-through by per-stage time lag. Steering is readable through hand movement along
  the rim, forearms, a small shoulder and torso response, head stabilisation against the lean and a trailing tail.
  Acceleration sets the torso back and tightens the grip; braking shifts weight forward and swings the tail up; a hit is a
  jolt with head snap and damped recovery; `garage_idle` breathes, shifts weight and turns the head slowly with both hands
  on the rim; `victory` is a one-fist pump out to the side and above head height (never in front of the face);
  `defeat` is a sag with a head drop and turn.
- **Ponytail clearance:** the base seated pose streams the tail flat over the Pulsefire seat and rear wing (wing plane
  y 0.97–1.03, flap to 1.12, endplates 1.22 in kart space) and lets it droop only behind the kart. A cap on how far a lagged
  swing may droop each stage (`DROOP_CAP`) keeps it clear in every clip.

## 4. Defold integration

- `game/render/mika_skinned.vp`/`.material`: Mika-only GPU skinning; the shared `riff_stylized` shader, every other asset and
  `mika.material` are unchanged. Both Mika materials are restricted to Mika by the catalog validation.
- `assets/presentation.json` → generated `mika-blaze.model` (skeleton, animation set, `default_animation: drive_idle`) and
  `mika-blaze.animationset`; `racers.json` marks Mika `animated`.
- `game/core/racers/driver_motion.lua` is a pure state machine: steering has hysteresis and a minimum hold, the
  acceleration/braking one-shots come from the smoothed speed change with a cooldown, a hit (race-bus `wall_contact` or
  `significant_collision`) interrupts any one-shot, and fixed presentation clips restart only on change. `view.lua` calls
  `model.play_anim` **only when the state machine says so**, with cross-fades of 0.06 s (hit) to 0.30 s (relaxed poses),
  freezes playback while paused and plays `victory`/`defeat` when the driver crosses the line.
- The Garage plays `garage_idle` on the embedded `garage_driver`.
- Defold limits found and handled: one animation id per file (file name), clips with fewer than two keys are ignored (the model
  would fall back to the standing rest pose), and `animation_data` must be declared before the skinning include.

## 5. Validation (what ran, and what it showed)

| Check | Result |
|---|---|
| Source/GLB round trip (`validate_anime_assets.py`, new skinned branch) | **pass**: 114,584 triangles, 0 non-manifold edges, single material, 52 joints with a single root, weights normalised, at most 3 influences, rest-pose bounds, nine clips each one animation on exactly the skeleton's joints with the expected duration |
| All 25 driver/kart assemblies at steering ±0.32 and lean ±0.065 | **pass**; Mika's maximum hand-to-grip offset 27.5 mm |
| Hair against the seat, static pose | **pass**, zero intersections |
| `validate_mika_clips.py`: hair and body against the whole Pulsefire in every third frame of all nine clips | **pass**: 0 hair and 0 body intersections; the back touches the seat shell in `drive_left`, `drive_right`, `drive_hit` and `garage_idle` (6 triangle pairs, intentional contact, reported only). It found real hair/wing and hair/seat intersections in earlier iterations (accel, hit, victory), which the droop cap fixed |
| Unit tests (`tests/test_presentation.py`, six new cases) | **pass** |
| Lua `driver_motion` (hysteresis, one-shots, hit priority, results) and `racers_view` (stub-engine test of `view.lua`) | **pass** |
| `./tools/validate` | Lua suites and `VALIDATION PASS` (266 Lua files) pass. One graphics-wrapper test (`test_graphics … software_rescues_once…`, timing-dependent shell fixture in an untouched file) failed once during the full run and passed 3 of 3 times in isolation; see the closing section for the clean re-run |
| `./tools/defold build` | **pass** |
| `./tools/defold smoke --probe-timeout 540` | **pass**: five drivers, three valid laps. The log shows 133 clip changes for Mika: 49 idle, 29 left, 16 right, 21 accel, 17 brake, 1 victory at the finish. No `drive_hit` occurred in this clean autoplay run; the hit path is covered by `racers_view.lua` |

Not measured: GPU performance. Xvfb uses CPU rasterisation, so no timing from these runs is evidence for or against GPU cost.

## 6. Known gaps (read before approving)

- **Triangle budget** above the guideline, as above.
- **Outfit and body were not redesigned.** Jacket, lapels, cargo pockets, trouser graphics and boots are the Round 2 forms with
  new weights; torso and limb proportions are unchanged. The jacket still reads narrower than in the concept.
- **No facial animation.** Defold 1.13.2 supports glTF morph targets (`model.play_anim`, `get_blend_weights`,
  `set_blend_weights`) but the material needs morph handling in its vertex program (`morph_targets_weights`,
  `apply_morph_target()`), and Mika's face is many layered parts joined into one mesh, so blink, smile, focused and
  disappointed would need shape keys on the joined export mesh plus a shader change. That risks the shared surface contract
  and was not attempted: future polish.
- **The Results screen is GUI-only** (a 97 % dim over the race). `victory` and `defeat` therefore play during the 1.9 s finish
  coast (`RACE_FINISH`), when the camera still follows the kart; their main motion falls in the first second. A 3D hero on
  the Results pages is a layout decision, not an asset task.
- Mika is the only animated driver; the other four stay static. Wherever Mika appears (player, AI or co-op slot) the same
  code animates her.
- Hair clumps are cupped blades; from some angles the shading edges of the blades read as flat plates.

## 7. Evidence

Generated under `build/evidence/mika-golden/` (git-ignored, local): `before/` (Round 2 studio views from the backed-up source),
`after/` (the same views of the published source), `clips/` (frame strips of all nine clips), `garage/` (actual Garage
captures through the development camera), `race/` (smoke captures and the clip log), `validation/` (JSON reports).
The Round 2 source, GLB and modules are backed up with checksums outside the repository
(`~/dev/backups/racing-game/mika-pass2-20261006`) because the modules were untracked and `refine_mika.py` cannot be re-run.

## 8. Tooling note

The Blender MCP server that Claude Code started (`blender_mcp` from the Blender Lab) speaks a different protocol from the
installed add-on (Siddharth Ahuja's `mcp-for-blender`, on the same port), so every MCP tool call timed out. Live-session work
used the now-retired legacy socket adapter against the add-on; authoring, iteration and rendering ran
through the documented background Blender runner with rendered views. The project-scope configuration already names the
right client; the local-scope entry overrides it and should be removed (`claude mcp remove blender -s local`).
Superseded on 2026-10-08: server and add-on are now the matched pair from `ahujasid/mcp-for-blender` 2.1.9 (project-scope server `blender`);
see `docs/blender-mcp.md`.
