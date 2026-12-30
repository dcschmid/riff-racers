# Nia Solara + Indie Pop Kart: true low-poly rebuild (2026-11-10)

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Eighth driver set in the true low-poly direction ([art-style.md](art-style.md)), after Mika Blaze ([art-pipeline-mika-blaze.md](art-pipeline-mika-blaze.md)), Kira Pulse ([kira-pulse-lowpoly-rebuild.md](kira-pulse-lowpoly-rebuild.md)),
Tex Rivers ([tex-rivers-lowpoly-rebuild.md](tex-rivers-lowpoly-rebuild.md)), Rhythm Kaur ([rhythm-kaur-lowpoly-rebuild.md](rhythm-kaur-lowpoly-rebuild.md)), Zoe Volt ([zoe-volt-lowpoly-rebuild.md](zoe-volt-lowpoly-rebuild.md)),
Luca Moretti ([luca-moretti-lowpoly-build.md](luca-moretti-lowpoly-build.md)) and Jax Monroe ([jax-monroe-lowpoly-rebuild.md](jax-monroe-lowpoly-rebuild.md)); it replaces the earlier dense Nia (about 24k triangles,
[nia-solara-production.md](nia-solara-production.md), superseded). Ids and file names are unchanged (roster ids are permanent); only the content of `nia-solara*.glb` and `indie-pop-kart*.glb` was replaced, and the
Indie Pop Kart gained a hand brake lever. **Nothing here is an approval of the model.** The Blender phase ended on 2026-11-03 with the owner's step-by-step "ja" (hero, kart, driver, rig, 29 clips, expressions,
polish rounds) but without a formal reference sign-off; the modeller's own estimate is about 75/100 for the driver and about 78-81/100 for the kart (target 90 not reached). The owner's hand-over text was the
request to integrate.

**History of this integration.** It was first built on 2026-11-09 in a separate git worktree and was never committed; that worktree was deleted on 2026-11-10 on the owner's instruction, and the owner then asked for
Nia to go into the game after all. This record is the second, complete integration: it was rebuilt from the candidate files that survived in `build/scratch/art-candidates/nia-new/` (driver, 29 clips, five kart parts,
podium clips, all verified again below) and from the Blender master; registration, tests, portraits, hashes and documentation were redone. The development-only showcase cameras of the first pass
(`game/main/showcase.lua`, views 22 to 24) were not recreated.

## Source

* Blender work file `~/Downloads/Drivers/nia-solara/blender/nia-solara-clips-v2.blend` (live MCP session, safe mode). The integration checkpoint is `nia-solara-v3-integrated.blend` (the clips file plus the two podium
  actions and a hidden portrait collection, 36 actions on a fake user), copied as the editable masters `assets/blender/drivers/nia-solara.blend` and `assets/blender/karts/indie-pop-kart.blend` (full snapshots of the one work file).
* References (MOSS concept art, hero seeds 5101 driver / 5202 kart, approved by the owner on 2026-11-02): `assets/blender/references/nia-solara-lowpoly/`, registered as `nia-solara-lowpoly-*` in `golden-sample.json`.
  They are AI concepts, not blueprints; the hero is the design authority. Formal reference sign-off is still open.
* Modelling hand-over with all measurements: `~/Downloads/Drivers/nia-solara/HANDOVER-game-integration.md` and `reports/` next to it.

## Driver

* Mesh: one skinned mesh (`EXP_nia_mesh`, exported from a copy of `NIA_skin`), **8,794 triangles**, 16,716 exported corners, material `Surface`, vertex colour `Color` (alpha = surface code), at most 2 influences per
  vertex. Standing height **1.682 m** to the helmet top (the hand-over assumed 1.70 m); seated the helmet top is 1.233 m above the ground. The **seated pose is the bind pose** (Defold shows the bind pose after a
  once clip); standing clips pose the same rig.
* Rig: **34 joints** with the Tex names (`root, pelvis, spine, chest, clavicle/upper_arm/forearm/hand/fingers/thumb .L/.R, neck, head, brow.L/R, eye.L/R, lid.L/R, mouth.C/D/L/R, thigh/calf/foot .L/.R`). Each hand has
  one `fingers` bone and one `thumb` bone, so the fingers are modelled singly but move together.
* Surface codes (corners): 0 emissive 72, 0.25 hair 3,372, 0.625 skin 674, 1.0 matt 12,598; there is no satin 0.75 code on the figure.
* Expressions (focused, happy, angry, disappointed, skeptical, blink) are face-bone tracks inside nine clips (victory, victory_small, defeat and their holds, both angry clips, start_anticipation); the other clips
  are neutral, and the neutral face smiles. The face at race distance is about 20 px and not readable.

## Clips

All **29 clips** (30 fps, keys from frame 0, 34 bones with translation, rotation and scale = 102 channels, 0 quaternion sign flips, rest pose of every clip equal to the mesh GLB; `check_driver_clips` passes for all)
plus new `trophy_raise` (180 frames) and `trophy_hold` (90 frames). The game had no hand brake clip for Nia before: **`drive_handbrake` (38 frames) is new for her** and is registered in the driver's `clips` list in
`assets/presentation.json` (an animation that is only in `racers.json` `motion_clips` is missing from the generated animation set and never plays) and as `motion_clips.handbrake`. One-shot frame counts equal what
`driver_motion.DURATION` and `RESULT_LENGTH` hard-code (victory 104, victory_small 54, victory_stand 111, defeat 80, angry 95, handbrake 38); `drive_brake` has 25 and `drive_hit` 23 frames (the longer of the two
frame counts that fit the game's seconds).

**Podium clips.** Built in Blender with the pose engine of the clips (the hand-over predates them): `trophy_raise` goes from the stand pose to the victory hold with the left hand on the hip and the right wrist
raised; `trophy_hold` is the 90-frame hold with a breathing period of 89 frames, so both of its ends are equal. Forward kinematics on the clip nodes (the maths of `tests/test_show_presentation.py`) gives: `hand.R` rises
by 0.836 m (the test needs 0.28 m) and ends 0.244 m above the head joint (needs 0.12 m); the last frame of the hold equals the last frame of the raise (difference 0).

## Kart

Five asset kinds, all with the origin on their pivot and **one mesh per file** (the hand-over's candidates had 45 / 4 / 4 / 4 / 2 primitives and were joined at GLB level):

| File | Triangles | Pivot / frame |
| --- | ---: | --- |
| `indie-pop-kart.glb` (body) | 6,376 | kart frame (ground y = 0, origin between the axles, front at +z); 45 parts: tube frame (petrol), nose with plate, spoiler, side pods with vents, bucket seat with cheeks, pedals (static), engine and exhaust, rear wing with end plates. No wheels, steering rim or lever. 1.72 m wide, 2.86 m long, 1.21 m high |
| `indie-pop-kart-wheel-front.glb`, `-rear.glb` | 788 each | tyre centre, axle X. **Symmetric model for both sides** (the game spins one model on both sides without a yaw flip): the outer halves of rim and hub and the inner half of the brake disc were mirrored (winding checked against the mirror partners: 0 inward-facing triangles, every part x-symmetric). Front radius 0.24, width 0.22; rear radius 0.25, width 0.27 |
| `indie-pop-kart-steering.glb` | 308 | rim centre, flat, normal +Y; rim diameter 0.372 |
| `indie-pop-kart-handbrake.glb` | 60 | hinge at the origin, lever 0.38 m (rest tilt 22 degrees towards the driver), T-bar grip. **New part for this kart** |

Anchors in `racers.json` (`indie_pop_kart`, glTF metres: x kept, y = Blender z, z = -Blender y): front wheels (+-0.68, 0.24, 0.79), rear wheels (+-0.72, 0.25, -0.79), steering position (0, 0.7417, 0.2182) with
tilt -46 degrees (the hand-over measured 46 degrees between rim normal and vertical; the sign follows the Tex data, -53.13), hand brake hinge (-0.375, 0.18, -0.06) with the hand-over's 38-value curve to -34 degrees
(`exports/handbrake-lever-curve.json`). There are **no pedal curves**: the pedals are static parts of the body.

**Brake discs do not glow.** The wheels carry surface code .5 on rim, hub and disc (248 corners) and no .375, so the brake-heat glow of the shader finds nothing on them. The Pulse Kart is in the same state; the
Dance Fusion, Drum & Bass, Punk Rock and Italo Disco karts do glow. Recoding the disc (it is mirrored into the wheel, not a separate part any more) would need the disc triangles identified first.

## An eighth fixed pair

Nia's seated pose, hands, feet, the hand brake reach and the 29 clips were authored against **this kart's** cockpit (the seat and the hand brake were moved 0.12 m forward for her short arms). Same rule and data as for
Mika, Kira, Tex, Rhythm, Zoe, Luca and Jax (`fixed_kart` on `nia_solara`, `fixed_driver` on `indie_pop_kart`, `definitions.paired_kart`); `entries[4]` and `race_entries[4]` list Nia on the Indie Pop Kart (they used the
Groove Machine). The Indie Pop Kart is not offered to other drivers and Nia never swaps karts. See [roster.md](roster.md).

## Repo changes

* `game/content/racers.json`: `drivers.nia_solara.fixed_kart`, `driver_assets.nia_solara.motion_clips.handbrake`, `karts.indie_pop_kart` (anchors, radii, steering, `handbrake_lever`, `fixed_driver`), `entries[4]` and
  `race_entries[4]`; `assets/presentation.json` (`drive_handbrake` in the clips list, the part `indie-pop-kart-handbrake`); regenerated data (`./tools/assets data`: `racers.lua`, `kart_catalog.lua`, the five race
  collections, `wheels/indie-pop-kart-handbrake.*`). The model budget `[model] max_count = 304` is unchanged and sufficient.
* Presentation: `catalog.lua` height 1.682 m, `preview_bounds` in the presentation manifest.
* Pinned hashes: `presentation/manifest.json` (source and podium clips), `ui/career-art.json`, registry entry `riff-career-presentation`, career portraits `ui/drivers/nia_solara.png` (384x512) and `nia_solara_head.png`
  (192x192): Cycles, 32 samples with denoising, transparent, preview material from the `Color` attribute with the 2.2 gamma node and exposure -0.15, `stand_idle` frame 10, the portrait collection of the master file
  (orthographic windows 1.076 m and 0.473 m, lights and offsets of `career-art.json`).
* Tests: `tests/racers_view.lua` (the "other kart" fixture is the first `race_entries` pairing on a kart without its own wheel: every starter entry is a fixed pair with its own wheel now), comments in
  `tests/roster.lua` and `tests/final_polish.lua`.
* Provenance: `golden-sample.json` (`nia-solara-lowpoly-*`), `assets/licenses/ASSETS.md`, this file.

## Honest gaps

* Not measured in the engine: hand-to-wheel direction at full lock, wheel spokes against fingers in drifts, the hand brake reach in the engine, the podium and standing clips next to every other driver, scale in a field of
  twelve, GPU cost of 34 joints and 8.8k triangles times twelve drivers.
* The modeller's own list: the right arm touches the seat by 3.2 cm when it reaches for the hand brake, the upper arm stretches by 40-41 % in the victory and hand brake clips, the lip envelopes stretch up to 47 % when
  she laughs, the neutral face smiles, hair is smoother than the hero's curls, the hands are block fists (one bone per hand), fabric has no folds, the kart frame is petrol where the hero has coral (a decision of the
  Blender phase), and the skin reads very orange in the heavy metal light.
* **Validation:** the full `./tools/validate` and `./tools/defold smoke` were **not run** (owner decision of 2026-11-09: once, at the end, when all twelve drivers are in). What did run: the Lua tests `roster`,
  `racers_view`, `racers`, `foundation`, `driver_motion`, `final_polish`, the Python unit tests, `./tools/defold build` and engine captures.
* Formal sign-off of the references and the owner's rating are open.
