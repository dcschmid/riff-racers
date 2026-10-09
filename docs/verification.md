# Iron Chorus vertical-slice verification

The later first-game-shell pass and its complete player-flow/controller evidence
are recorded in [game-shell-verification.md](game-shell-verification.md). The in-race HUD
tests, probes (`./tools/defold hud-shots`) and markers are described in [hud.md](hud.md).
The expanded Settings system, current options, migration and native layout/input
evidence are described in [settings.md](settings.md).

Verified on 2026-10-02: Linux x86_64, Defold 1.13.2
(`20692b3a510a29dde4df99401f0881bfcec1d9fb`), Java 25, Blender 4.5.3 LTS,
Lua 5.4 shared-library test runner, OpenGL/Bullet under a private Xvfb display.

## Final checks

- Full Blender asset rebuild passed. Mesh and Bullet scene derive from the same
  revised track JSON. Processed GLBs retain vertex colors and `Surface` material.
- `./tools/validate` passed: 31 original gameplay/input assertions, 27 polish
  assertions, five Python validation tests, 28 runtime Lua files, world/track schema,
  asset manifest, licenses and immutable source checksums. The deterministic fixture
  finishes all five AI-controlled racers in 62.07 simulated seconds.
- `./tools/defold build --cache /tmp/kart-tools` passed. All final engine probes also
  rebuild the archive before execution, covering Lua, models, shaders, GUI and collision.
- `./tools/defold smoke --cache /tmp/kart-tools --probe-timeout 600` passed on the
  actual engine: five racers completed three validated laps in 62.1833 simulated
  seconds, with 30 boost-pad entries, 15 ramp launches and 15 landings.
  See `../build/evidence/runtime.log`; the finish screenshot shows position, time
  and best lap. All four opponents finish the main circuit.
- `./tools/defold input-smoke --cache /tmp/kart-tools` passed actual keyboard
  injection: race start, acceleration, charged drift/release boost, pause/resume,
  recovery with preserved checkpoint state, and restart. See `../build/evidence/input.log`.
- `./tools/defold polish-smoke --cache /tmp/kart-tools` passed: the probe physically
  drives the raised Solo with ordinary controller inputs in 3.0833 simulated seconds,
  verifies its 22 Groove reward without checkpoint credit, then verifies paid Amplify
  activation and expiry. See `../build/evidence/polish.log`. Its resource supply and
  placement are explicit opt-in test fixtures, disabled in normal play.
- Screenshots in `../build/evidence` were inspected for current resources,
  silhouettes, road readability, camera, effects and HUD. Evidence/build artifacts are
  ignored. The wrapper now uses fresh archives: an old bundled `game.dmanifest`
  previously masked newly built loose resources.
- Semgrep passed three repository-specific rules on 89 files with zero findings.
  Rules cover unsafe Python deserialization/shell invocation and gameplay shell calls.
  This bounded lane does not replace resource, physics or license validation.

## Regression coverage

Checkpoint tests reject skipped finish, reverse/out-of-order/out-of-width crossings
and require every gate for three laps. Recovery cannot grant checkpoint credit.
Controller tests cover acceleration/max speed, all drift tiers, airborne/off-road
release cancellation, reverse, surface slowdown, jump/gravity/landing and contacts.
Polish tests cover capped Groove, tiny-hop rejection, paid Remix state/resource checks,
pause/expiry/restart, ordered Solo traversal, reverse/skipped gates, falling, timeout,
once-per-lap rewards and off-road terrain beneath its elevated deck.

Schema tests reject invalid routes and checkpoint bypasses. License checks reject
changed source hashes and unknown/missing metadata. Asset fingerprints detect stale
track geometry or Blender builder/prop changes.

## Historical rendering measurements and limitations

At the original pass, the combined static environment was 15,652 triangles (1.05 MB GLB); each adapted kart
is 3,052 triangles. The 18-object opaque effect pool adds at most 360 triangles,
no physics or dynamic lights. There are five moving kart bodies; route/road/barrier
colliders were static. These are historical measurements, not artistic quotas or a
measured target-GPU frame rate. Current policy is in [art-style.md](art-style.md).

This workstation was heavily CPU-contended during software rendering. Headless probes
use bounded extra fixed-step catch-up and a larger frame-time clamp; normal play
keeps the project defaults. The longer timeout changes only the probe's wall-time
allowance. Do not infer production frame rate from this host's test duration.

Human handling/Solo balance, camera comfort, physical gamepads, target-GPU performance,
other platforms and the Defold editor workflow remain unverified. The original looping
riff demonstrates music hooks; it is not a finished layered soundtrack. Current Linux
runtime/build checks do not update the older `dist/bundle` distribution automatically.
See `handoff.md` for safe tuning work and stronger-model tasks.

## Iron Chorus track production pass — 2026-10-02

This later pass preserves the existing 96-node racing layout, eight ordered gates,
AI line, ramp, pads, Solo traversal, handling and camera. Blender 5.2.0 LTS and the
connected Blender MCP authored ten original reusable modules; the Wall of Sound
was reused without rebuilding. Each module passed the skill scene validator and
asset report, closed-topology/transforms/origin checks, GLB structure/bounds checks
and import round-trip. Front, side, three-quarter and gameplay-distance views are
regenerated under `build/evidence/art-quality/metal/<asset>/`; historical measurements
remain in the kit README. Old source-directory review output was removed during cleanup.

The production environment has 124,212 triangles, 293,491 exported vertices and
one mesh/primitive/Surface material in a 10,883,828-byte GLB. Static bodies total
281, including four new simple Solo support boxes; five moving kart bodies and
the existing 18-object opaque effect pool are unchanged. No decorative machinery
physics, textures, transparent effects or dynamic lights were added. One static
primitive limits environment submissions, but draw calls and target-GPU frame
rate were not profiled. The larger scene needs hardware performance playtesting.

Validation passed 31 gameplay assertions, 27 polish assertions and 12 Python tests.
New coverage includes Lua serialization of hyphenated kit keys, art-zone/kit/skyline
schema, Solo support box separation from both driving surfaces, and configurable
Solo/Amplify presentation channels. Full asset rebuild and actual Defold archive
build passed. Graphical smoke completed all five racers over three validated laps
in 62.1833 simulated seconds, with 30 boosts, 15 jumps and 15 landings. The real
Bullet Solo probe completed in 3.0833 seconds, awarded 22 Groove without checkpoint
credit, and verified paid Amplify activation and expiry. Input code was unchanged;
the earlier keyboard probe remains the input evidence.

Chase-camera screenshots were inspected for the grid, Furnace Run, stage launch,
backstage, Solo approach, Amplifier Straight, Final Riff and finish approach.
Checkpoint-based smoke capture is opt-in and does not add labels to normal play.
`build/evidence/solo.png` shows the waveform gates and clear deck, while
`amplify.png` shows the existing paid effect. Amber fixtures react to chorus energy;
magenta fixtures emphasize SOLO and Amplify. Cool sky/fog, service silhouettes,
paneled barriers and continuous road-edge ribbons replace the empty prototype look.

Evidence: `build/evidence/runtime.log`, `polish.log`, zone PNGs and
`iron-chorus-production-report.json`. Sources remain hash-verified and no external
assets were introduced. Human driving comfort, target hardware performance and a
finished section-synchronized soundtrack remain open checks.

The final barrier review removes coplanar orange/steel cap faces while preserving
their 1.5 m silhouette and collision envelope. Both sources were saved through
Blender MCP, revalidated, re-exported and baked into the circuit. The targeted
Semgrep lane passed three rules on 12 changed authoring/validation/bootstrap files
with zero findings.

## Iron Chorus rebuild — 2026-10-07

Iron Chorus was rebuilt from scratch twice in one day (layout, kit, lighting, routes, tests) and then reworked into a ring around
the Main Stage with dense stands, an LED-wall stage and a crate-slalom shortcut; see [worlds/iron-chorus.md](worlds/iron-chorus.md)
for the design, the measured lap table and the performance counters. Evidence below was produced on this Linux host under
Xvfb/llvmpipe (software rendering, not a GPU test) with bots, not humans.

- `./tools/validate`: PASS (134 Python tests, 266 Lua files, registry-wide `tests/tracks.lua` with 1175 assertions over five
  tracks, `tests/iron_chorus.lua` with 448 press/shortcut/guitar/jump/recovery assertions, `tests/lap_budget.lua`: novice 79.6 /
  normal 73.3 / expert 59.1 s, Amp Cut -1.92 s, Backstage Cut -2.23 s). Old limits were adapted, not removed: lap length
  900-2600 m (was 900-1500), model capacity 256 (was 192), collider budget 1400 retained (the circuit uses 901 static boxes plus
  five karts), smoke timeout 600 s (was 180 s) because a three-lap race is about 220 s of race clock.
- `./tools/defold build`, `smoke` (five drivers, three valid laps, first-lap screenshot per section), `input-smoke` (keyboard
  drive, charged drift, pause/resume, recovery, restart), `polish-smoke` (real-Bullet Amp Cut traversal and paid Amplify),
  `coop-smoke`, `menu-smoke`, `menu-gamepad-smoke` and `foundation-smoke` (5/6/8/10/12 racers, zero recoveries) and
  `hud-shots --cases live` (intro, countdown, race HUD) all PASS. A `smoke --track razorline_riot` confirms the other tracks.
- Real-engine lap probe (3 laps, parked field): novice 79.70 s, normal 73.23 s, expert 59.01 s (Riff Score 29834), Amp Cut
  71.38 s, Backstage Cut 70.98 s, sloppy Backstage Cut 75.46 s (hits a crate, route fails), sloppy Amp Cut 75.35 s, all with
  zero press hits and zero recoveries. Evidence in `build/evidence/lap-probe.json`.
  The probe found two real defects the pure-Lua harness cannot see: a crate placed relative to the weaving route line instead of
  the corridor centre (the bot drove into it) and a Backstage Cut mouth so wide that ordinary main-road traffic started and
  failed the route every lap. Both are fixed (`tests/test_validation.py` now pins the crate geometry against the corridor centre).
- Profiler (`racing.profile_dump=1`): see the performance section of the track doc. Not verified: human lap times, controller
  feel on physical hardware, GPU frame time.

## Iron Chorus V4 (2026-10-08)

Quality, art, layout and gameplay pass on Iron Chorus only (the four other tracks are unchanged; their data and build manifests are
byte-identical apart from the shared component registration of the new `flame-core` model). Evidence was produced on this Linux
host under Xvfb/llvmpipe (software rendering) with bots and a virtual gamepad, never with a human, and was repeated after the clean-up
with identical results.

- `./tools/validate`: PASS (137 Python tests including `tests/test_containment.py`; 274 Lua files; `tests/iron_chorus.lua` 484
  assertions with the overpass; `tests/offtrack.lua` 14; registry-wide `tests/tracks.lua` 1175; `tests/lap_budget.lua`: novice 85.2 /
  normal 78.0 / expert 63.7 s). The V4 challenge calibration moved two test fixtures (`tests/foundation.lua`,
  `tests/garage_model.lua`: Riff 23000 -> 24000, above the new 23300 threshold).
- `./tools/defold build`, `smoke` (five drivers, three valid laps, 0 script/resource errors in the engine log), `input-smoke`,
  `polish-smoke`, `menu-gamepad-smoke` (real Linux driver through uinput) all PASS.
- Real-engine lap probe (3 laps, parked field): normal 77.99 s, expert 63.75 s, Amp Cut only 76.18 s, Backstage Cut only 75.70 s,
  novice 85.23 s, sloppy Amp Cut 79.51 s, sloppy Backstage Cut 92.48 s. No press hits and no recoveries except the sloppy Backstage
  bot, which has no reverse logic and sits against the face of crate 2 until the stuck rule resets it (4 recoveries; `stuck=3.0`,
  `off=0.0`, `outside=0.0` in `LAP_PROBE_RECOVERY`, so it is the stuck rule, not the off-track watchdog). Table: `worlds/iron-chorus.md`.
- Containment: `tests/test_containment.py` (flood fill from the start line, walls inflated by the kart radius, zero reachable cells
  outside the road band, and a negative case that finds the leaks when the corridor-mouth seals are left out) and `tests/offtrack.lua`
  for the runtime fail-safe.
- Visual review from the chase camera (`tools/render_audit/capture.py`, 15 final shots in `build/evidence/art-benchmark/v4-final`;
  shortcut interiors in `build/evidence/route-shots` via `./tools/defold lap-probe --profiles route:backstage_cut --shots`). Found
  and fixed: z-fighting speaker membranes, a pocket beside the corridor mouths, a featureless black Main Stage rear, hall equipment
  intersecting the corridor wall. Master check: `validate_anime_assets.py` re-exports all 27 changed or new masters, 27/27 match
  their runtime GLB, no warnings.
- Probe additions (opt-in, not used in normal play): `lap-probe --shots` takes screenshots inside every route the bot enters, and the
  lap probe prints `LAP_PROBE_ROUTE_ENTER` and `LAP_PROBE_RECOVERY` (position, stuck time and off-track timers of the previous frame).
- Not verified: human lap times and handling, physical gamepad feel, GPU frame time (the draw-call and triangle counters in
  `worlds/iron-chorus.md` are V3 numbers; the V4 chunks are heavier, see below), and audio.

Heavier scene, not yet profiled: the V4 stands carry about 33k triangles each in the near field, the Main Stage 31k and the chunks
more props than V3; the old rule applies (measure with `racing.profile_dump=1` on a GPU before reducing anything).

## Iron Chorus V5 final polish and freeze (2026-10-08)

Release polish on the V4 layout, then frozen (see `worlds/iron-chorus.md`, "V5 final polish" and "Benchmark for the other tracks"). Evidence on this
Linux host under Xvfb/llvmpipe (software rendering) with bots and a virtual gamepad, never a human; the final chain ran once after the last code change.

- `./tools/validate`: PASS (137 Python tests; `tests/iron_chorus.lua` 552 assertions including the new gate-integrity set for all 17 gates;
  `tests/foundation.lua` 94 including the record layout revision; registry-wide `tests/tracks.lua` 1175). The presentation validator's default model
  limit (192) was stale against `game.project` (256) and failed two Python tests once the circuit grew past 192; it follows the project now.
- `./tools/defold build`, `smoke` (five drivers, three valid laps, 255.2 s race clock, 0 script/resource errors), `polish-smoke`, `input-smoke`,
  `menu-gamepad-smoke`, `coop-smoke` and `foundation-smoke` (grids of 5, 6, 8, 10 and 12, every racer finishes, 0 recoveries) all PASS.
- Real-engine lap probe, parked field, 3 laps: normal 77.99 s, novice 85.23 s, expert 63.75 s, Amp Cut 76.18 s, Backstage Cut 75.70 s, sloppy Amp Cut
  not rerun, sloppy Backstage Cut 95.7 s (5 stuck-rule resets). Identical to V4 to the hundredth for every clean profile.
- **Real defect found by the 8-kart field and fixed:** one kart finished 72 s behind the field because it was bumped across the Speaker Jump gate plane
  between two steps and the gate check never saw the crossing, so it drove a full extra lap. After the fix the grid-of-8 spread is 11.2 s, like the other
  grids (10.7-16.1 s). The earlier probe numbers were not affected (parked field). See the V5 section of the track page.
- Profiler (`racing.profile_dump=1`, chase view, software GL): 111 draw calls at the grid, 153 at node 110, 140 at node 335 (HUD included; the V4 numbers
  in the same run were 105 / 138 / 140, within what the four dumped frames vary by); 180 model components, 1287 game objects, 875-894 MB process
  memory, Lua heap 6-9 MB, `Sim` 9.5-11.5 ms per frame. Circuit 1.392 M triangles (V4 1.382 M, +0.78 %), 1015 static colliders (unchanged).
  Frame time and FPS on a real GPU are **not measured**; nothing was reduced because nothing was measured to be too slow.
- Visual review: 12 chase-camera captures from grid to finale at fixed review nodes (`tools/render_audit/capture.py --node`), before and after. Checked:
  stage, arena, canyon, overpass, deck, forge, backstage, ramp, flight, landing, finale; flames, chevrons, floating props, supports, repetition, light.
  Crowd, stands, Main Stage, amp canyon, forge and backstage needed nothing and were not touched.
- Jump: pure-Lua kart model sweep over 14-30 m/s, three lanes, +-0.06 rad entry error, pad, drift and Amplify boosts. Both ramps launch from every
  speed and lane; a 0.06 rad error on the 5 m wide risk ramp misses it (the intended risk); no run recovers or hits a wall unless boosted past the
  plateau. Not a substitute for a human run.
- Not verified: a human lap, camera comfort over the overpass and the jump from a human hand, physical gamepad feel, GPU frame time, audio, Windows.
  Crowd animation, controller and co-op were exercised by the suites above only; the crowd is a measured design (every fan a person), not a measured
  readability test with players.

## Razorline Riot V2.1 polish (2026-10-09)

Art-only pass over the V2 lap (see `worlds/razorline-riot.md`, "Polish pass V2.1"). Evidence on this Linux host under Xvfb/llvmpipe (software rendering) with
bots and a virtual keyboard, never a human. The chain below ran once on the final state, in a clean `git worktree` of `HEAD` plus only the Razorline files, so
the unrelated working-tree changes of another session (Garage UI) could not influence it.

- `./tools/validate`: PASS (137 Python tests; registry-wide `tests/tracks.lua` 1186 assertions, Razorline pace bands unchanged: novice 85.0, normal 78.0, expert 69.5).
  The presentation validator's model budget holds: 114 life entries + 19 chunks + 98 = 231 of 256 model components (V2: 200).
- `./tools/assets build --track razorline_riot` (headless Flatpak Blender, rebuild only, no modelling), `./tools/defold build`: PASS.
- `smoke --track razorline_riot` (five drivers, three valid laps, 0 script/resource errors, `WORLD_LIFE_READY 114 visuals`, `WORLD_MOTION_PASS mounted fan rotation
  changed in engine`), `input-smoke` (keyboard, start node 12) and `polish-smoke` (Solo traversal and paid Amplify on the Catwalk) PASS;
  `foundation-smoke --difficulties headliner,legendary_set` (8 and 12 AI karts, three laps) PASS.
- Real-engine lap probe, parked field, flying lap 2 of 2: normal 77.95 s, expert 69.47 s; **identical to the V2 numbers to the hundredth**, 0 hazard hits, 0 recoveries,
  Catwalk 2/0 for the expert and 0/2 (entry missed, no penalty) for the normal bot, as in V2. The pit presses, the shortcut and the gates were not touched.
- Visual review: 20 chase-camera captures per round (`tools/render_audit/capture.py --track razorline_riot --node name=NODE:SPEED`) over six rounds: grid, arena, three in
  the alley, breakneck, three on the bridge, the descent, four in the pit, catwalk, two on the ring, two in the finale, finish. Rounds fixed: the bridge parapet blocked the
  sightline (lowered 3.4 -> 2.7 m), a black gothic factory dominated the bridge exit (module removed), crowd colours read as confetti (calmer wardrobe), flat red panels on the
  light span (slim pennants), the speaker towers never got placed because the start straight wraps over the finish line, the portal was a black mass (rebuilt) and
  spanning props near the Catwalk mouth were routed through `route_clear`.
- Geometry: 1.541 M triangles in 14 node chunks plus ground and four far quadrants (V2: 1.484 M, +3.8 %); the arena chunk went down 24 %, the bridge chunks up 95-237 %
  (the point of the pass), the far quadrants up 36-209 % (skyline variety). 630 landmarks (V2: 342), 114 life entries (V2: 83). 0 new colliders (decorations carry none).
- **Software-render frame time, measured, not explained:** with `racing.benchmark=1` at fixed review nodes (1280x720, llvmpipe, host load average 8-14 from other
  processes, so absolute numbers are inflated and noisy) V2 vs V2.1 median frame time: arena nodes 6 / 22 / 62 +29 % / +38 % / +25 %, node 110 +14 %, node 186 +6 %,
  Catwalk 232 -3 %, ring 295 -11 %. The arena result reproduced three times in repeated and interleaved runs, although that chunk has 24 % *fewer* triangles; reverting
  the far quadrants or the arena chunk to V2 did not change it. The cause is not identified (not vertex count; estimated, not profiled: the per-frame light-pool sort over about 90 anchors is far too small to account for it).
  This is a CPU-rasterizer number, not a GPU result: frame time on a real GPU is **not measured**, and nothing was reduced because nothing was measured to be too slow there.
  First thing to check on a GPU: the arena start straight.
- Not verified: a human lap, camera comfort at the new bridge portals, a physical gamepad (the keyboard and the virtual-gamepad menu probes ran; no gamepad drove a lap),
  GPU frame time, audio (`audio-smoke` was not rerun: no sound ids or ambience zones changed), Windows. Crowd readability is judged from captures, not tested with players.

## World life and starter roster (2026-10-02)

See `docs/iron-chorus-world-life.md` for the implemented sky/background, ambient motion,
separate driver/kart configuration, new validated assets and final game evidence.
At that historical pass: 150,016 triangles; 83 model components; 281 static + five kart bodies.
This pass adds no decorative collision or dynamic lights.

## Rendering audit — Defold 1.13.2 (2026-10-02)

- `./tools/validate`: PASS, 34 gameplay assertions, 27 polish assertions,
  motion/roster checks, original source/license hashes, 24 Python tests including
  native pause/resume/range lifecycle and bounded editor HTTP failure cases.
- `./tools/defold build`: PASS on the pinned Bob/engine; legacy/native/PBR subset
  projects also compile and run. No main-project library dependency was added.
- `./tools/defold smoke --probe-timeout 600`: PASS; five drivers finish three
  validated laps in 62.05 simulation seconds, 30 boost hits, 15 jumps/landings;
  mounted fan rotation changes in engine. Chase-camera screenshots reviewed at
  Furnace, Stage and Final Riff with the new cubemap; road edges remain readable.
- `./tools/defold input-smoke`: PASS, actual keyboard start/acceleration/drift boost,
  pause/resume including frozen native scenery, recovery/restart. The probe now
  releases steering after drift initiation instead of holding full lock until
  charge telemetry arrives, which could collide with a barrier on software hosts.
  Kart-controller behavior was not changed to accommodate the test.
- Opt-in single-sample postprocessing/halo: built, ran and screenshot inspected;
  remains disabled because it sacrifices normal MSAA. Native lighting remains
  opt-in. GPU adoption/performance acceptance is still pending.
- Frame JSON/log/screenshot evidence: `build/evidence/render-audit/`; methodology,
  measurements and reversible switches: `docs/rendering-audit-1.13.2.md`.
- No physical gamepad or running Defold editor was available. Adapter behavior and
  editor-client mock tests passed; live hardware/API certification is not claimed.

## Startup resource budget — 2026-10-03

- Reproduced startup exhaustion at 1024 resource slots; the build graph has 1081
  nodes. `game.project` now sets `resource.max_resources=2048`.
- `./tools/defold build --cache /tmp/kart-tools`: PASS.
- `./tools/defold run --cache /tmp/kart-tools`: reached the ready screen under Xvfb,
  remained running without resource/script errors, and was stopped after capture.
  Screenshot/log: `build/evidence/resource-fix-normal-run.{png,log}`.
- `./tools/defold smoke --cache /tmp/kart-tools --probe-timeout 600`: PASS; five
  drivers completed three validated laps in 165.8500 simulation seconds, with 91
  boost events and 14 jumps/landings. Runtime screenshots were inspected.
- `./tools/validate`: FAIL on an existing track/layout mismatch at
  `solo_production_gate_1` and `solo_production_gate_2`. Separately, 34/35 Python
  tests passed; collision clearance fails for `solo_production_gate_1_right`.
  Track geometry and generated assets were not changed by this configuration fix.
- The engine web-server error still occurs during successful startup and smoke;
  it is separate from the resource exhaustion.
