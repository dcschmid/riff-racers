# Iron Chorus full-track polish — 2026-10-05

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.
> Iron Chorus was rebuilt from scratch as V2 on 2026-10-07 (new layout, sections, routes and kit);
> track names, route ids, lap lengths and file lists below describe that earlier pass. See
> [worlds/iron-chorus.md](worlds/iron-chorus.md) for the current track.

This implementation changes Track 01 only. The previous 1,246 m flat festival lap
had ten small sections, a separate furnace jump and piston hazards. The new
1,267 m lap gives the opening circuit five recognizable concert areas, raised
route choices, a shared Solo jump and predictable equipment hazards.

## Layout and gameplay

- Main Stage now frames both the grid and the final approach with a large stage,
  finish portal, speakers, screens, crowd banks and amber light.
- Wall of Sound uses connected fast sweeps, giant arrays and opposing pulse zones.
- Rhythm Arena has a 16 m drift sweeper, a medium direction change and a clean exit.
- Solo climbs smoothly to a 3 m normal deck; the 5 m shortcut rises to 5 m height.
  Both roads descend/merge into the shared jump with a visible 65 m landing.
- Backstage tightens to 11–13 m around equipment infrastructure and offers a
  visible 5.4 m precision corridor. Its exit flows into the final drift pair and
  63 m stage approach.

No handling, difficulty, Groove, collision-engine, results, save or input balance
changes were used to achieve the design. The two pre-existing route IDs and jump
IDs are retained. “Maintenance Shortcut” is now displayed as “Backstage Cut.”

## Shortcuts and measurements

Actual Defold/Bullet three-lap probes use the existing AI controller with a parked
field. Flying averages exclude the standing first lap. These are bot measurements,
not a human comfort claim.

| Profile | Flying lap | Benefit versus normal | Route success/failure | Recoveries / hazard hits |
| --- | ---: | ---: | --- | --- |
| Normal | 49.13 s | — | Normal road | 0 / 0 |
| Solo only | 46.58 s | 2.55 s | Solo 3 / 0 | 0 / 0 |
| Backstage only | 47.77 s | 1.36 s | Backstage 3 / 0 | 0 / 0 |
| Expert: drifts, both routes, Amplify | 40.35 s | 8.78 s | Both 3 / 0 | 0 / 0 |

Solo replaces a 175 m detour with roughly 138 m of narrower raised deck. Its
gentle S-line rewards early alignment; contact, late steering and falling cost
time or fail its ordinary route validation. Backstage replaces a 121 m equipment
loop with about 95 m of corridor; the existing wall-hit penalty discourages
forcing the shortcut. Neither route skips or awards a checkpoint.

The pure-Lua calibration still gives a novice approximately 53 s and normal
approximately 49 s. A deliberately poor Solo steering profile takes about five
seconds longer than the clean route bot. The regression now tests that time loss
instead of requiring beginners to fail the gentler bridge.

## Hazards, collision and recovery

The two speaker pulses have a six-second deterministic period, three-second
phase separation and a 1.2 s amber warning. Panels and floor strips turn red
when active. A hit costs 15% velocity once per encounter with no displacement;
an open centre/opposite lane remains. Existing beat bonus lanes still work.

One road case moves 3.5 m sideways before the Backstage fork over an eight-second
cycle. Its warning precedes slow movement, and its actual 2.8 × 1.5 m rectangle
provides soft contact capped at 0.2 m correction per step. The parked case remains
solid; the empty space through which it will move is not an invisible wall.

The regenerated track has 15 ordered checkpoints and 33 recovery points. Gates
bracket both routes and the shared jump; recovery retains the validated interval
and selected deck height. New decorative meshes have no collision, apart from
four simple Solo support boxes placed outside the road. The Blender builder no
longer creates legacy piston-mouth wall gaps for concert hazards; visual barriers
and their Bullet boxes remain consistent.

## Visuals and pipeline

The pass reuses approved concert meshes, with 110 landmark placements and 30
ambient entries. A track-only world overlay supplies navy surroundings, amber
stage/finale emphasis, cyan rhythm/service guidance and restrained red warnings.
The established Solo magenta remains useful for route discovery. Existing shader
light pools, music response, crowd motion and opaque sweeps provide the hierarchy.
Audio section/emitter metadata follows the six start/return lighting zones.
The native HUD-free preview is regenerated from the final stage approach.

All layout work is in generator sources. Track/life JSON, Lua, collections,
models and GLBs were regenerated. Approved source assets and legal metadata were
preserved. Other tracks were rebuilt to validate the additive shared builder
change; their geometry, binary mesh buffers and ultimately checked-in GLB bytes
are unchanged. Only four build-manifest prop-builder hashes refresh.

## Verification

- Full source/asset/license validation, Lua gameplay suites and Python pipeline
  tests; the added concert suite covers pulse timing, once-per-encounter response,
  actual case footprints, amber/red tint and all recovery intervals/heights
  (111 concert checks). A separate sweep of all 33 recovery points against
  161 hazard phases finds zero unsafe contacts.
- Defold archive build and pre-partition runtime smoke: five racers, three validated laps,
  Bullet road/ramp queries and normal jump landings.
- Real Bullet Solo/Amplify probe and four three-lap route/skill profiles.
- Difficulty matrix: all 41 racers in five grids (5, 6, 8, 10, 12) finish
  three laps each with zero recoveries.
- Native co-op probe: split-screen guidance, both players, recovery, pause
  ownership, reconnect, results, progression and the existing five-track tour.
- Engine captures inspect stage/finale, arrays, rhythm, Solo entrance, basic and
  advanced jump lines, Backstage mouths, case movement and warning/active states.
- Semgrep: three custom rules, 850 tracked targets, zero findings.

Evidence is ignored under `build/iron-polish` and `build/evidence`, including
`lap-probe.json`, `foundation/matrix.json`, runtime/polish/co-op logs and
`art-benchmark/iron-polish*` captures. Virtual gamepad fixtures broadcast input
to all native engines, even on separate Xvfb displays; run input/co-op probes
separately from unattended race probes to avoid accidental pause interference.

The final change only repartitions the static visual chunks; a field-by-field
comparison confirms identical racing, collision, hazard, route and recovery data.
The earlier native smoke log is preserved as
`build/iron-polish/runtime-verified-before-cull.log`. A required fresh
`./tools/defold smoke` attempt after partitioning fails before game initialization:
the current sandbox denies local sockets, and GLFW cannot connect to X11.
See `build/iron-polish/smoke-cull-attempt.log`. This is an outstanding graphical
verification, not a passed final smoke check.

`./tools/validate` passed in full before the sandbox change (123 Python tests).
After the final partition, all source/asset/license checks and Lua gameplay
suites pass again, including 265 Lua files, 111 concert assertions and all five
tracks. The Python run has 118 passes and five environment errors, all from
`test_editor_http.EditorTests.setUp`: binding its local HTTP server is denied
with `PermissionError: [Errno 1] Operation not permitted`. The tests are preserved;
the final whole-command result is a failure until those five can run with local
socket access. See `build/iron-polish/validate-cull-final.log`. The final Defold
archive build passes (`build-cull-final.log`).

## Performance

Static triangles fall from 415,648 to 400,308 (−3.7%); static chunks fall from
16 to 15 in the first build, then increase to 19 for finer camera culling.
Simple static colliders rise from 621 to 686 (+10.5%) because the
raised road requires deck supports and route edges. This is well below the
existing 1,400 content budget and does not change runtime caps. There are no
new textures, materials, dynamic lights, transparent effects or decorative
physics bodies. One case and warning lamps use existing lightweight factories.

The initial matched HIGH/OpenGL software diagnostic (1280 × 720, vsync off,
llvmpipe, isolated 15 s runs) showed a material regression before the final
chunk optimization:

| Mode | Original median frame | First polish median frame | Change |
| --- | ---: | ---: | ---: |
| Solo, 8 racers | 83.83 ms | 117.76 ms | +40.5% |
| Co-op, 10 racers / 2 views | 150.89 ms | 213.38 ms | +41.4% |

Reports are `build/iron-polish/perf/iron-{before,after}-{solo,coop}.json`.
A rebuilt original checkout on the same host also measures 71.94 ms solo;
host variance does not establish that the regression has gone away.

Iron-only 40/100 m visual partition thresholds keep the exact same geometry in
smaller bounds. A static six-plane box/frustum diagnostic using exported GLB
bounds and the existing chase-camera parameters reduces estimated opening-section
triangle submissions from 169,500 to 144,833 (−14.6%) in solo, and from 181,556
to 157,811 (−13.1%) per co-op view. Whole-lap means fall 9.5% / 8.5% respectively.
This follows the [Defold 1.13.2 model culling implementation](https://github.com/defold/defold/blob/1.13.2/engine/gamesys/src/gamesys/components/comp_model.cpp#L2189).
See `build/iron-polish/culling-comparison.json`; it estimates static submissions,
without measuring actual frame times, camera smoothing, dynamic models or physics.

The sandbox now rejects UNIX sockets (`Operation not permitted`), preventing a
new X11/Defold benchmark. Final performance acceptance remains **open**, and the
earlier 40% regression must be remeasured after partitioning before claiming no
material performance loss. Target-GPU performance is also unverified.

## Significant files

- Layout sources: `tools/asset_import/layout.py`, `layout_features.py`,
  `layout_scenery.py`, `layout_life.py`, `layout_props.py`; added
  `layout_routes.py` and `layout_report.py`.
- Runtime: `game/core/track/gimmicks.lua`, `game/core/environment/life.lua`,
  `game/core/ai/driver.lua`, `game/main/polish_probe.lua`; added
  `game/worlds/metal/iron_chorus_overlay.lua`.
- Content sources: `game/content/tracks.json`,
  `game/content/foundation/tracks.json` (calibration only),
  `game/content/audio/worlds/iron_chorus.json`, `assets/presentation.json`.
- Pipeline: `tools/asset_import/presentation_assets.py`,
  `tools/blender/metal_props.py`, `tools/validation/expanded.py`.
- Tests: added `tests/iron_concert.lua`; updated `tests/track_features.lua`,
  `tests/polish.lua`, `tests/lap_budget.lua`, `tests/test_validation.py` and
  `tests/test_tracks_pipeline.py`.
- Generated: `game/worlds/metal/{track,life}.{json,lua}`, `circuit.collection`,
  chunk models, `game/main/main.collection`, `game/content/registry.lua`,
  `game/content/foundation/tracks.lua`, `game/content/audio/worlds/iron_chorus.lua`,
  added `game/content/environment/equipment-case-stack.{model,go,factory}`,
  `assets/processed/metal/circuit/*.glb`, `assets/processed/{build-manifest,circuit-report}.json`,
  `assets/processed/ui/iron-chorus.png`, and the four other track manifest hashes.
- Documentation: this report, `docs/worlds/iron-chorus.md`, `docs/verification.md`.

## Second-pass follow-up

Human first-lap/split-screen comfort and physical gamepad playtests should refine
the route entrances, warning readability and perfect-landing line. Measure on the
intended GPU/target hardware before setting a production frame-rate claim. The
final native smoke and matched solo/co-op benchmark are the first outstanding
checks once X11/socket access is available. If frame costs still regress, profile
the stage visibility and physics cost before adding more scenery. The
existing layered music hooks are preserved; a finished soundtrack remains its
own task. No later-track redesign is included.
