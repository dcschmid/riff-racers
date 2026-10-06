# Golden Sample Round 2 — Mika Blaze / Pulsefire GT-1

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.

Status: implemented and integrated for visual review; **not visually approved**.
The supplied images remain the primary targets. This round replaces Player 1 and
Kart 1 only. It does not authorize propagation to Drivers/Karts 02–12.

The new meshes have visibly smoother faces, hair curves, clothing, fenders and
wheels than the archived Round 1 pair. Reference fidelity is still limited by the
procedural sculpt and palette rendering; the known issues below are part of the
approval decision. Geometry density alone is not an approval criterion.

## Files and scope

Authoring and export:

- `tools/blender/hero_forms.py`: smooth interpolated profiles, curved tubes and
  applied bevels specific to the hero sample.
- `tools/blender/mika_{driver,style,head,hair,body,rig}.py`: sculpted face,
  reference palette/outfit, long high ponytail, fingered hands and compatible rig.
- `tools/blender/pulsefire.py`, `pulsefire_cockpit.py`, `pulsefire_wheel.py`:
  dedicated Pulsefire body, cockpit, spoiler and shared wheel.
- `tools/blender/build_mika_hero.py`, `build_pulsefire_hero.py`, `racer_assets.py`,
  `refine_roster.py`, `posed_meshes.py`: scoped generation and nondestructive seated
  export. `validate_anime_assets.py`, `validate_roster_assembly.py` and
  the retired static-era measurement tool provided inspection and exact measurements.
- `assets/blender/drivers/mika-blaze.blend` and matching processed GLB replaced;
  `assets/blender/karts/pulsefire-{gt-1,wheel}.blend` and matching GLBs added.
- `assets/blender/references/{mika-blaze,pulsefire-gt-1}.png` and
  `golden-sample.json`: user reference provenance; no reference raster ships in GLBs.

Integration and validation:

- `game/content/racers.json`, `assets/presentation.json`,
  `game/content/foundation/progression.json` and their generated Lua/resources.
- `game/core/racers/{definitions,view}.lua`,
  `game/core/progression/{profile,coop_save}.lua`: canonical kart ID, dedicated
  wheel factory and backward-compatible save migration.
- `game/render/hero.material`, `lowpoly.material`, `lowpoly.fp`: isolated hero
  lighting variant in the existing shader.
- `game/ui/showcase/{metal.collection,pose.lua,stage.script}` and
  `game/ui/shell.gui_script`: new Garage pair and opt-in close review cameras.
- Generated Mika model; new Pulsefire body/wheel `.model`, `.go`, `.factory`;
  factory references in the five race collections. `./tools/assets data` refreshed
  metadata/resources/credits without rebuilding roster geometry.
- `tools/asset_import/presentation_assets.py`, `tests/racers.lua`, `tests/coop.lua`,
  `tests/test_anime_assets.py`, `tests/test_presentation.py`.
- `tools/validation/golden_sample_shots.py` and
  `tools/render_audit/capture.py` (optional HUD-clock capture threshold);
  `tools/validation/runtime_probe.py` (owned-window native capture).
- `assets/licenses/ASSETS.md`, `docs/{architecture,asset-rules,roster-art-pass,
  golden-sample-pipeline,golden-sample-round-2}.md`.

The workspace already contained extensive unrelated changes. The list above
describes this task, not the entire working-tree diff. Original geometry is
registered as project CC0; user reference images are not relicensed. Immutable
source checksums are preserved.

## Generator limits and surface resolution

The old driver 10,000 / kart 8,000 / shared-wheel 1,200 triangle assertions and
whole-grid triangle quotas were removed from generation/validation tests. They
are not replaced with higher hard caps. Ambient scenery budgets remain separate.
Generation now requires an explicit asset selection; an empty selection fails.
Legacy helpers for the other roster entries retain their existing settings.

Mika uses a 65 × 96 head surface with integrated sockets, cheeks, nose bridge/tip,
jaw and chin; curved eyelids, brows, lips and ears; 32–40 path samples × 16 sides
on major hair clumps; dense curved clothing and boots; five-segment hardware
bevels. Ponytail weights have C1 transitions between the existing pony bones.
Pulsefire uses interpolated shell profiles with 40–76 path samples, 14 samples per
rounded corner, 65 × 32 fender arcs and an 80 × 16 steering ring. Tires use 72
circumferential × 12 axial samples; rim lips use 64 samples.

**The result substantially exceeds guidance:** Mika is 141,560 triangles versus
60–80k; the complete kart is 138,716 versus 70–100k; four complete wheels are
27,232 versus 8–15k. These are not small deviations. Curved surfaces, shell walls,
clumps and beveled parts account for the measured geometry. No blind decimation
was applied to meet a quota. This density should be reviewed with the visual and
hardware evidence before becoming a production template.

## Exact asset measurements

Source vertices are editable Blender vertices. GLB vertices include splits at
normal and vertex-color seams. The kart retains a body plus four instances of one
shared wheel mesh, as required by the existing steering/spin system.

| Measurement | Mika | Pulsefire body | Shared wheel | Complete Pulsefire |
| --- | ---: | ---: | ---: | ---: |
| Source vertices | 71,118 | 55,918 | 3,464 | 69,774 |
| Exported vertices | 113,359 | 86,508 | 3,752 | 101,516 |
| Triangles | 141,560 | 111,484 | 6,808 | 138,716 |
| Source mesh objects | 158 | 88 | 43 | 260 instances / 131 unique parts |
| Runtime model components | 1 | 1 | 1 per wheel | 5 |
| Unique exported meshes | 1 | 1 | 1 | 2 |
| Materials per source/GLB | 1 | 1 | 1 | 1 shared engine resource |
| `.blend` bytes | 1,761,718 | 996,710 | 162,876 | 1,159,586 unique bytes |
| GLB bytes | 5,327,428 | 4,107,288 | 162,120 | 4,269,408 unique bytes |

Mika rest body height is 1.662 m; head height 0.252 m; ratio 6.595 heads tall.
The pair has six runtime model components, three unique GLBs totaling 9,596,836
bytes, and 280,276 triangles when all six models are submitted once.

| Mika part | Triangles | Pulsefire part | Triangles |
| --- | ---: | --- | ---: |
| Head/face | 29,804 | Body shell/fenders/sidepods | 60,076 |
| Hair | 37,460 | Front assembly | 14,220 |
| Torso/outfit | 25,016 | Tires, four | 9,600 |
| Arms/hands | 18,864 | Rims/hubs, four | 17,632 |
| Legs | 16,600 | Cockpit/seat | 16,424 |
| Boots | 13,816 | Steering wheel | 6,996 |
| | | Rear wing/assembly | 13,768 |

Exact per-object measurements, bytes and SHA-256 hashes are in
[`measurements.json`](../build/evidence/golden-sample-round-2/measurements.json).
The old Mika had 9,314 triangles; old Riff Runner plus four old wheels had 10,908.
Their three unique GLBs totaled 404,988 bytes. Old files/build were archived
before replacing the active pair.

## Materials, rig and integration

Every GLB has one opaque `Surface`, one node and one primitive, with POSITION,
NORMAL and COLOR_0. There are no textures, runtime skin or animation tracks.
Opaque vertex alpha selects emissive, hair, metal, skin, satin/paint or matte
response. The shared `hero.material` softens the cel transition, preserves curved
volume, neutralizes skin light tint and controls highlights. Other roster actors
use their existing material variant. Only kart paint-coded panels repaint.

Mika preserves the 23 core bones and adds 28 finger bones: 51 authoring bones,
normalized weights, `Stand_Confident` and `Drive_Seated`. Export evaluates seated
temporary meshes and restores the artist's active action/frame. The runtime uses
the existing static seated mesh, whole-driver lean, wheel spin and steering.
This does not add skeletal animation playback. The maximum measured Mika/Pulsefire
hand offset is 0.0252 m. All 25 currently implemented combinations pass steering
±0.32 radians, driver lean ±0.065 radians and intersection checks; intentional
seat/grip contact is excluded from penetration failures.

Player 1 is `mika_blaze` / Mika Blaze; Kart 1 is `pulsefire_gt_1` / Pulsefire GT-1.
Legacy `riff_runner` resolves to the new kart; profile unlock/equipment and saved
co-op human assignments migrate safely and idempotently. Existing `kira_volt`
driver compatibility remains. The old `riff_runner` audio bank ID is deliberately
retained. Handling values, anchors, physics, collision, AI and reward balance are
unchanged. Lobby, Garage, Profile and Collection resolve canonical catalog data.

## Validation and evidence

- `./tools/validate`: PASS, including license/source checks, 265 Lua files,
  gameplay/content checks, the Lua suites and **125 Python tests**. Log:
  [validate-final.log](../build/evidence/golden-sample-round-2/validate-final.log).
- `./tools/defold build`: PASS with the final exports; metadata-only asset generation
  and all five race collections build successfully.
- Normal eight-racer gameplay capture: PASS, captured after the HUD clock reached
  10 seconds rather than relying on wall-clock countdown timing. Scale, seated
  pose, steering/wheel placement, camera framing and shader rendering were inspected.
- `./tools/defold coop-smoke`: PASS. Keyboard plus gamepad, two independent pads,
  reverse join order, analog/deadzone behavior, hotplug/reconnect, pause/settings,
  resize/fullscreen, selection, results and the five-track tour were exercised.
  Fast tour/results cases use explicit checkpoint fixtures; they are not evidence
  that a human drove three laps on every track. Xvfb graphics are diagnostic.
  [Co-op log](../build/evidence/golden-sample-round-2/coop-final.log).
- Final native `./tools/defold smoke`: PASS, three validated laps, 93 boosts,
  15 jumps and 16 landings; no script/resource errors. Bullet ground/ramp queries,
  model motion and the completed race were exercised on the Radeon 780M.
  [Wrapper log](../build/evidence/golden-sample-round-2/smoke-final-uncapped-gpu.log),
  [engine log](../build/evidence/golden-sample-round-2/runtime-final-gpu.log).

An earlier llvmpipe smoke timed out, and a default-VSync native attempt reached a
valid lap but exceeded its wall-clock timeout. A separate desktop-root capture
also timed out. Final native QA passed after using the owned game window and the
explicit `RIFF_SMOKE_VSYNC=0` presentation-pacing override. Gameplay configuration
and fixed simulation steps were unchanged. The optional engine web-service bind
logged a busy-port message; rendering and the race completed successfully.
An earlier concurrent virtual-gamepad QA run interfered with another X display;
the final Garage and co-op journeys ran separately and passed.

Blender/GLB checks pass: closed manifold meshes, baked transforms, normals/colors,
one opaque surface, no unintended textures, matching triangulation/bounds on
round-trip, normalized rig weights and nondestructive authoring-pose restoration.
Assembly results are in [`assembly.json`](../build/evidence/golden-sample-round-2/assembly.json).

Garage fresh/default, locked paint, Profile and Collection checks pass at
1280×720, 1920×1080 and 2560×1440; maximum Garage GUI nodes: 198, below the 240
budget. The 720p mid-progress/restart and input cases pass: paint equipment
survives restart and locked rewards refuse equip. Close review inspected face,
eyes, jaw, hands, ponytail, jacket, legs, boots, nose, fenders, tires, rims,
sidepods, seat and wing. Major curved surfaces no longer show the old coarse
polygon cages. Small part simplifications and reference differences remain below.

Representative actual-engine screenshots:

| Evidence | File |
| --- | --- |
| Old pair, ordinary Garage | [Old 720p Garage](../build/evidence/golden-sample-round-2/old-garage/1280x720/fresh-kart-default.png) |
| New pair, ordinary Garage | [New 720p Garage](../build/evidence/golden-sample-round-2/new-garage/1280x720/fresh-kart-default.png) |
| New pair, normal eight-racer gameplay | [Race](../build/evidence/golden-sample-round-2/race/racing.png) |
| Close Garage face | [Face](../build/evidence/golden-sample-round-2/close-garage/face.png) |
| Close Garage front wheel/sidepod | [Wheel](../build/evidence/golden-sample-round-2/close-garage/wheel.png) |
| Whole pair, close Garage | [Assembly](../build/evidence/golden-sample-round-2/close-garage/assembly.png) |
| Front/rear/side/portrait on race grid | [Front](../build/evidence/golden-sample-round-2/race/showcase-1.png), [rear](../build/evidence/golden-sample-round-2/race/showcase-2.png), [side](../build/evidence/golden-sample-round-2/race/showcase-3.png), [portrait](../build/evidence/golden-sample-round-2/race/showcase-4.png) |
| Co-op names/selection | [Lobby](../build/evidence/golden-sample-round-2/co-op/coop-lobby.png) |
| Co-op rendering/HUD | [Split screen](../build/evidence/golden-sample-round-2/co-op/coop-split-hud.png) |
| Native GPU completed race | [Finish](../build/evidence/golden-sample-round-2/native-smoke/finish.png) |

[`screenshots.json`](../build/evidence/golden-sample-round-2/screenshots.json)
indexes 73 selected PNGs with dimensions and hashes: old/new fresh Garage at three
sizes, three close Garage views, six race/grid views, co-op journey evidence and
four owned-window native smoke captures.
Additional mid-progress/input captures are in the new 720p Garage evidence folder.

The close views are actual Defold Garage renders using an opt-in development
camera. They are not Blender substitutes for engine validation. The ordinary
Garage GUI and camera remain intact. Paired ordinary Garage views use the same
1280×720 profile/default-paint framing and similar idle orbit timing.

## Performance evidence

The native benchmark confirmed **AMD Radeon 780M**, Mesa 25.2.8, OpenGL 4.6 and
Defold 1.13.2 debug. HIGH quality, VSync disabled, three-second warmup and roughly
12 seconds of wall-clock frame samples per run. Actual window/render dimensions
were checked before accepting each result. The archived old build and final new
build ran sequentially on the same desktop. No screenshot capture ran inside the
sampling interval. All twelve runs passed hardware/backend/resolution checks.

These are short debug measurements on a shared desktop, with substantial
run-to-run variance and occasional long frames. They establish measurable native
execution, not a precise geometry cost ratio or a release-performance guarantee.
The moving cases sample the opening race and need not show identical positions.
The split-screen case uses twelve racers and two actual viewports on a settled
grid. It is a separate graphics test from controller/co-op journey validation.

| Run | Median ms | p95 ms | Maximum ms | Average FPS |
| --- | ---: | ---: | ---: | ---: |
| Old 720p grid, 1 | 6.71 | 10.45 | 37.16 | 141.5 |
| New 720p grid, 1 | 7.08 | 12.92 | 38.23 | 127.7 |
| Old 720p grid, 2 | 3.82 | 8.86 | 118.86 | 198.8 |
| New 720p grid, 2 | 3.22 | 8.43 | 135.74 | 200.9 |
| Old 1080p grid, 1 | 8.67 | 15.00 | 44.67 | 102.2 |
| New 1080p grid, 1 | 10.75 | 17.38 | 41.95 | 87.8 |
| Old 1080p grid, 2 | 8.63 | 15.32 | 47.49 | 101.4 |
| New 1080p grid, 2 | 6.21 | 13.63 | 102.76 | 130.7 |
| Old 1080p opening race | 8.46 | 15.87 | 39.85 | 105.6 |
| New 1080p opening race | 4.23 | 7.68 | 15.37 | 221.7 |
| Old 1080p, 12 racers, split grid | 4.08 | 5.52 | 21.86 | 237.5 |
| New 1080p, 12 racers, split grid | 9.71 | 20.56 | 117.86 | 87.6 |

The new split-screen result's 20.56 ms p95 exceeds a 16.67 ms frame budget, despite
its 87.6 FPS average. This deserves controlled profiling and derived gameplay
LODs before full-roster production. The large old/new difference in that single
case and contradictory differences in other cases do not justify declaring the
new models faster or assigning a reliable regression percentage. No blind master
decimation was applied. Preserve the high-quality source for the approval review.

Raw JSON, device logs and frame statistics:
[performance/final/results.json](../build/evidence/golden-sample-round-2/performance/final/results.json).
Software/llvmpipe captures validate appearance and behavior only; their FPS was
not used as representative GPU performance.

The pair uses six model components, one shared engine material, three unique GLBs
and 9,596,836 GLB bytes. Complete solo racer assemblies before culling are:

| Field | Racer models | Old racer triangles | New racer triangles |
| --- | ---: | ---: | ---: |
| Five racers | 30 | 90,542 | 350,596 |
| Eight racers | 48 | 145,488 | 665,596 |
| Twelve racers | 72 | 218,798 | 998,960 |

These totals exclude environment meshes. The existing catalog repeats the first
pair at positions 1, 6 and 11; the twelve-racer field does not contain twelve new
hero pairs. Exact per-view visible model/triangle counts, actual draw calls,
separate CPU/GPU timings and memory counters were not exposed by this benchmark.
Assembly totals are not visible submission counters; co-op draws/culling also
depend on each viewport and independent human kart choices. See
[field-measurements.json](../build/evidence/golden-sample-round-2/field-measurements.json).

## Remaining visual issues and Stage 2 polish

- The face is smooth and expressive but more generic than the supplied Mika art.
  An artist should refine almond-eye anatomy, eyelid thickness, cheek/jaw shape,
  iris treatment and the confident asymmetrical smile before roster propagation.
- The long high ponytail is readable and smoothly curved after the weight fix,
  but its repeated ribbon layout and seated curl differ from the reference's
  varied flowing mass. Refine root overlap, clump spacing/taper and seated flow.
- Jacket and pants forms are cleaner than Round 1; cloth folds, seam placement,
  strap silhouettes, boot lacing and finger/thumb grip shape still need an artist's
  pass. Some small hardware is simplified and skin/color transitions remain graphic.
- Pulsefire has the intended stance, nose, fenders, sidepods, sport seat and wing.
  The seat pads, rim spokes, light housings and wing endplates are simpler than the
  reference. Tire grooves are shallow dark inserts rather than sculpted channels.
- The material remains deliberately stylized. Purple saturation, rim highlights,
  hair contrast and cloth sheen need visual tuning against the reference; the
  existing Garage environment is lower detail than the new pair.
- Hand reach and coarse penetration checks pass, but these do not establish perfect
  soft tissue contact at every extreme. Inspect thumb wrap, wrist shape and hair
  overlap manually in Blender and the captured side/rear views.
- Review the substantial geometry deviation with native GPU evidence. After visual
  approval, derive separate LOD1+ and profile supported hardware, full roster grids
  and co-op before any reduction of the master. Do not mass-regenerate the roster.

Drivers/Karts **02–12 were not rebuilt**. This repository currently implements
five pairs; every other existing roster `.blend` and GLB, the old shared wheel,
the archived Riff Runner, legacy driver source and immutable external source ZIP
remain byte-identical to the pre-task baseline. Evidence:
[`preservation.json`](../build/evidence/golden-sample-round-2/preservation.json).
The next step is visual approval of this pair, with the issues and density above
visible to the reviewer. No approval is inferred from passing automated checks.
