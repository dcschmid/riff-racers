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

## Iron Chorus V6: layout alignment and pit lane (2026-10-10)

Evidence on this Linux host under Xvfb/llvmpipe (software rendering) with bots and a virtual gamepad, never a human. `validate`, `build`, the pit probes, `smoke`, `input-smoke` and the lap probe ran before and again after the final cleanup (obsolete chunk files,
test exports) with identical results; `polish-smoke`, `foundation-smoke` and `coop-smoke` ran once, before it, on the same generated data.

- `./tools/validate`: PASS (149 Python tests; `tests/iron_chorus.lua`, the new `tests/iron_chorus_pit.lua` and `tests/iron_chorus_exploit.lua`, `tests/foundation.lua`, `tests/tracks.lua`; the pace check reads novice 85.8 / normal 78.1 / expert 68.2 s).
  `./tools/defold build`, `smoke` (five drivers, three valid laps), `input-smoke`, `polish-smoke`, `coop-smoke` and `foundation-smoke` (headliner field of 8, three laps) PASS.
- Real-engine lap probe, parked field, 3 laps (`./tools/defold lap-probe --track iron_chorus`): normal 78.19 s, novice 85.83 s, expert 68.48 s, Amp Cut 76.34 s, Backstage Cut 75.74 s,
  sloppy Backstage 84.40 s (never enters the corridor), pit lap (`pit:010`) 79.13 / 83.37 / 80.23 s; 0 recoveries and 0 wall hits in every profile; 0 accidental Backstage entries by the normal and the novice bot.
- Pit lane, `./tools/defold pit-probe --track iron_chorus`: 11 of 11 scenarios (full lane at 22 and at 14 m/s, an imprecise analog stick, the racing line past the entry, a late-braking driver, reverse driving, a cut into
  the pocket, a cut into the bay counter, straight on out of the last corner, a recovery in the lane, and a **four-kart convoy** on the AI pit line: all four inside the lane for 16.3 s, 0 recoveries, 2 kart contacts);
  lane 15.98 s against 7.87 s on the racing line over the same gates (+8.1 s). `pit-gamepad-probe` (virtual pad through the real input path): 15.5 s through the lane, 0 walls, 0 recoveries.
- Checkpoints: the lane credits gates 18, 1 and 2 exactly once, a reverse lane run credits nothing, a skipped gate or a wall cut earns nothing; the pit respawns return to the lane without credit.
  `tests/test_containment.py` flood-fills the plan view and proves the pit walls and mouth seals close the lane (without them it leaks).
- Profiler (software GL, field of 12, `racing.profile_dump=1`): peak 200 draw calls at the pit entry, median 56-172, `Sim` 4.0-5.9 ms, 866-898 MB, 1.494 M triangles (V5 1.392 M), 1108 static colliders (V5 1015) + 12 karts,
  229 of 256 model components (details in `worlds/iron-chorus.md`, "Performance").
- In-engine screenshots (`build/evidence/art-benchmark/ic-final`, not tracked): top-down (`showcase-8.png`), start grid, entry, lane, bays (two), speed-limit end, merge, exit straight, arena, finale, Amp Canyon, Guitar Bridge overpass and neck, forge, backstage, Speaker Jump.

**Defects found by this work and fixed:** the normal bot drifted into the Backstage Cut on every lap because the fork gate stood 10 m behind the corridor mouth (a latent V5 issue; gate now 15 m ahead); the jump ramps shortened to fit the first layout
broke the 12 % grade limit (restored 54 / 52 m); the lane tail leaked into the infield (barrier sealing now covers pit openings); the pit-probe start stood under a raised deck (it starts at road height now);
a first convoy run passed although no kart used the lane (the competitive race AI ignores a hand-assigned route; the probe now uses the legacy route-following AI and requires every kart to be inside the lane); and the shared
`seal_mouths` change leaked into Razorline Riot's generated data (found by `./tools/validate` as a stale `track.json`; the pit sealing is opt-in now and Razorline's data is byte-identical again).

**Not verified:** human play (lap feel, pit entry from a human hand), a physical gamepad, GPU frame time, audio; the layout match is a measure against a schematic minimap, not a survey; the expert bot is 0.5 s above the old 1:08 "very good" mark
(its band since the boost cap of 2026-10-09 is 65-72 s); the pit lane has no speed limit, stops, service or AI use, a bay count of 12 was not tried, and the other four tracks were not re-driven (their generated data is unchanged except for the
hash of the shared builder file `circuit_features.py` in their build manifests).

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

## Razorline Riot Round 4: pit lane (2026-10-09)

Pit lane infrastructure (see `worlds/razorline-riot.md`, "Pit lane"). Evidence on this Linux host under Xvfb/llvmpipe (software rendering), scripted bots, a virtual uinput gamepad and a virtual keyboard, never a human
hand or a physical controller. The tree also carries another session's uncommitted AI, UI and credits work (see the cut-probe note below); the engine probes below ran sequentially on a quiet host, after the last asset rebuild.

- `./tools/validate`: PASS (305 Lua files, 134 Python tests, both Lua bundles incl. the registry-wide `tests/tracks.lua` 1186 assertions over five tracks, the new `tests/razorline_pit.lua` 77 assertions and the new
  `tests/test_pitlane.py` 10 negative / positive validator cases). Mutating the data makes the tests fail as intended (a gate span removed: "credits gates ..."; a span shrunk to the road: gate 1 not credited).
  The shared builder files changed (`build.py`, `generate.py`, `circuit_features.py`, `track_geometry.py`), so every track's build manifest was stale: the other four tracks were rebuilt
  (`./tools/assets build --track iron_chorus --track cathedral_of_ash --track machine_reign --track frostfire_run`); their chunk meshes came out **bit-identical in content** (positions, normals, colours, indices of
  all 47 changed GLBs equal the committed ones; only the container bytes differed), so their committed GLB bytes were restored and only their `build-manifest.json` files changed.
- `./tools/defold build`, `smoke --track razorline_riot` (five drivers, three valid laps, 0 script/resource errors), `input-smoke` (keyboard), `polish-smoke`: PASS. Model budget 128 life entries + 19 chunks + 98 = 245 of 256 components
  (the removed pit-side arena pylons freed six animated flames).
- **Pit probe, real engine, 10 scenarios** (`./tools/defold pit-probe --track razorline_riot`, each expectation in `tools/validation/pit_probe.py`), all PASS: the lane lap credits gates 22-23-24-1-2 exactly once with one lap, 0 recoveries and 0 wall
  contacts (22 m/s and 14 m/s, and with a steering weave imitating an imprecise analog stick); the racing line credits the same gates; a late-braking pass of the entry at 26 m/s on the racing line touches nothing; the lane driven backwards
  credits nothing; a kart aimed across the road-side pit wall into the pocket, into the counter wall of the bay row, or straight on out of the last corner is stopped by the wall (and ends in the lane / on the road, without credit); a crash in the lane
  followed by the recover key returns to the lane without credit. **The lane is slower by geometry alone:** the same pilot at the same speed cap needs 21.83 s between gates 22 and 2 on the lane against 12.90 s on the racing line (loss 8.93 s;
  the brief's rough target is 5-10 s); no braking fields, timers or speed hacks.
- **Controller probe** (`./tools/defold pit-gamepad-probe`): a uinput virtual Xbox pad is the only input (Defold's real joystick driver and the game's own deadzone / curve); a Python pilot drives the racing line to the entry, the whole lane and the racing line after the exit
  with left-stick X and the two triggers at about 25 Hz: PASS (gates 22-23-24-1-2 credited once, 1 lap, 0 recoveries, 0 wall contacts, 21.4 s through the lane). This is a virtual pad, not a physical controller or a human hand.
- Lap probes (engine, parked field, three laps, normal wall time 223-262 s each): normal 78.26 s (laps 79.35 / 78.28 / 78.23, unchanged by the lane: the baseline in the Polish 3 notes is 78.08 s), expert 72.18 s, catwalk route-only 75.71 s (3/3 completions),
  and the AI on the pit line: `pit:010` (lane on lap 2 only) laps 79.35 / 83.95 / 80.03 s, `pit:111` (lane on every lap) 85.02 / 85.70 / 85.70 s, 0 recoveries, 0 hazard hits, three laps counted and finished. Lap 2 of `pit:010` ends on the timing line inside the lane,
  so the lane's tail (after the line) is part of lap 3: both laps together cost +7.4 s against the racing line. The expert figure is **not** a regression of this work: the pure-Lua pace printed by the very first `./tools/validate` run of the session, before any change, was already expert 72.2 s
  (the tree has another session's uncommitted AI changes; the Polish 3 note's 68.92 s predates them).
- AI separation: `tests/razorline_pit.lua` records 0 ticks of a flying lap on lane-only ground; `./tools/defold foundation-smoke --difficulties headliner,legendary_set` (8 and 12 AI karts, three laps, real engine): both PASS and a new counter in `game/main/foundation_probe.lua` (now an assertion) records **0 ticks of any AI kart on lane-only ground** in both races: the AI never turned into the lane.
- Visual review (`tools/render_audit/capture.py`, chase camera and `racing.showcase` 7 overviews, 30 captures in five rounds): blockout (collision and floor only), the first dressing, the polish round, and two final rounds. Rounds fixed: the entry board stood behind the ring's
  driftwall (moved into the pit wall pocket behind the fork, past the gantry's pylon), the painted bay numbers read mirrored (the engine shows data-right on screen-left), a crew platform overlapped the start gantry's speaker tower (moved clear), the lane floor had no
  guidance (centre dashes, numbered service boxes, chevrons), the south run was an empty field (scaffold crowd towers, banners, masts), the crew figures were blocks (rounded limbs, pads, helmets, headsets), the garages had flat roofs and plain backs (roof furniture, ribs, louvres, door, pipe), a sign had overlapping text.
- Geometry: 1.802 M triangles in 14 node chunks plus ground and four far quadrants (the Polish 3 note: 1.794 M, net +0.4 %: the 167 placed pit modules add about 177,000 triangles, the lane footprint removed the arena's pit-side stands and pylons, about 170,000);
  the largest chunk is now `c14_finale` with 284 k (it was about 167 k before the lane; the arena chunk is 268 k). 785 landmarks (167 pit); 1155 static colliders of the 1400 budget (+145: pit walls, floor slabs, four gantry boxes).
- **Software-render frame time (CPU rasterizer under Xvfb, one autoplay kart for 15 s per run, `racing.benchmark=1`, 1280x720, two runs, median of medians; not a GPU result, noise up to 25 %, no A/B against a pre-lane build because the
  Polish 3 state exists only in the working tree):** pit mouth and south run 128 ms, pit bays and tail 117 ms, start straight / arena 106 ms, knife alley 115 ms, razor bridge 149 ms, core pit 108 ms, riot finale 152 ms. Driving the pit lane lies in the same band as the other busy
  parts of the lap and is not the heaviest. The measured cost of the lane is geometry, not draw calls: the dressing is baked into the existing node chunks (no new model component), and the net triangle count is +0.4 % against the Polish 3 note. Frame time on a real GPU is **not measured**; nothing was reduced
  because nothing was measured to be too slow there. First things to check on a GPU: chunk `c14_finale` (284 k triangles, start straight with the garage row) and the arena chunk (268 k).
- **`cut-probe` (existing Catwalk Cut jump probe): 9 of 13 pass, 4 fail on a label, not on physics, and not because of the pit lane.** `slow`, `too_slow`, `offset_l` and `offset_r` end with the outcome `failed:recovery` where `tools/validation/cut_probe.py` expects `failed:deck` or `recovery`.
  Cause: an uncommitted edit of `game/main/runtime.lua` from another session (`runtime.respawn` now emits `special_route_failed{reason="recovery"}`; it is not in HEAD). Proof: with that single line neutralised, the same four scenarios pass with identical numbers
  (take-off 10.1 / 14.0 m/s, landing, air time, impact, end position and wall counts equal to the failing run) and only the label changes to `recovery`. The line was restored afterwards; `cut_probe.py` was not changed (it belongs to that change: its expectation should also accept `failed:recovery`).


- Not verified: a human lap through the lane, camera comfort in the narrow part from a human hand, a physical gamepad, GPU frame time, audio (no lane-specific audio exists), Windows / HTML5, split-screen co-op in the lane (the lane is 8 m wide, four karts fit abreast, but no co-op race was driven through it).

## Razorline Riot Round 5: final polish, validation and freeze (2026-10-10)

Audit, two fixes, new probes and the freeze (see `worlds/razorline-riot.md`, "Round 5"). Evidence on this Linux host under Xvfb/llvmpipe, scripted bots and a uinput virtual gamepad, never a human hand or a physical controller.
The tree also carries other sessions' uncommitted AI, UI and credits work; every number below is from the whole working tree.

- **Audit** (`tools/render_audit/capture.py`, chase camera at 60 review nodes over all seven sections, the pit lane from entry to exit, every stage of the shortcut by `--route`, `racing.showcase` 5 / 6 / 7 from the side, from below and from above): no placeholder, no floating or
  clipping object, no unfinished transition. Two real defects: the shortcut mouth announcing the route to every kart on the safe loop (found in `foundation-smoke`, not on a picture) and the pit-lane floor z-fighting with the road. Both fixed (below).
- `./tools/validate`: PASS (13 min; 134 Python tests, `tests/tracks.lua` 1186 assertions over five tracks, `tests/razorline_cut.lua` 71 (was 49; adds the safe-loop and entry assertions, mutation-checked: removing `confirm_gate` fails it), `tests/razorline_pit.lua` 77,
  the new `tests/razorline_exploit.lua` 37 (mutation-checked: a bidirectional gate crossing fails it), `tests/iron_chorus.lua` 552). Razorline pace bands 85.6 / 78.3 / 72.2.
- Shared modules: `circuit_features.py` is hashed into every track manifest, so the four other tracks were rebuilt headless; all 47 changed GLBs have identical positions, normals, colours and indices to the committed ones (checked with a GLB reader, only the material's
  `roughnessFactor` 0.5 / 0.65 differs, a headless-Blender default) and their committed bytes were restored: only the five `build-manifest.json` files changed. Iron Chorus' meshes are untouched.
- Clean build: `./tools/defold build --output build/clean-r5` (an isolated QA archive, built from nothing): PASS, and the final probes ran against that archive.
- **Final probes, real engine, clean archive:** `cut-probe` 17 of 17 (adds the timed scenarios: safe loop 9.43 s, clean jump 7.27 s, a deliberate fall 13.90 s / 11.70 s), `pit-probe` 10 of 10, `smoke --track razorline_riot` (five drivers, three valid laps), `input-smoke` (keyboard),
  `polish-smoke`, `coop-smoke` (its five-track tour included; it passes with the lane and the shortcut in place, but no co-op race was driven through the lane or the jump). Before the last rebuild, on the same code: lap probes (normal 78.26 s, novice 85.63 s, expert 72.18 s with 3 of 3 shortcuts, route-only 75.71 s, `pit:010` laps 79.35 / 83.95 / 80.03 s, no recovery, no hazard hit),
  `pit-gamepad-probe` (21.38 s through the lane, 0 walls), `cut_gamepad_probe.py` 5 of 5 (Knife Alley plain / drift / imprecise stick, the jump plain / imprecise stick: 0 walls, 0 recoveries, `deck_offroad` 0), `foundation-smoke` (8 karts headliner, 5 laps, and 12 karts legendary set, 7 laps: all finish,
  0 recoveries, 0 hard resets, **0 route failures** (16 before the fix, in each race), 0 ticks on lane-only ground, 27 of 27 shortcut attempts completed and 46 of 46 jumps landed in the 12-kart race, finish spreads 25 s and 28 s with no straggler).
- Iron Chorus (frozen, shared runtime path `routes.step` changed): `smoke` on the clean archive PASS (five drivers, three valid laps), `tests/iron_chorus.lua` 552 assertions in `./tools/validate`.
- Pure-Lua check of the fix over ten fields (seeds 731 and 17, five difficulties): route failures 0 in all, attempts and completions only where the bots' shortcut competence allows (warm-up and opening act: none, legendary set: 7 of 36 opportunities per race, all completed).
- **Profile (software rasterizer; `racing.profile_dump=1` at the review node of each area, median of four dumps):** simulation 3.4-4.8 ms, draw calls 50 (finale) - 116 (pit), 196 model components, 1.8 M triangles in 14 node chunks plus ground and four far quadrants, 1155 colliders of 1400,
  about 1.0 GB; Iron Chorus at its review node: 3.3 ms, 74 draw calls, 810 MB. Software frame times (50-102 ms against 53 ms at Iron Chorus' node) are not a GPU result.
- **Not measured:** GPU frame time (`benchmark.py` on the desktop session, Vulkan and OpenGL, reported 1 fps for every scene including Iron Chorus: an idle / vsync-throttled session; discarded), a physical gamepad, a human lap or jump, camera comfort from a human hand, audio, Windows / HTML5.

## Razorline Riot Polish 3 (2026-10-09)

Shortcut with a risk jump, new crowd and grandstands, Core Pit chains, material lift (see `worlds/razorline-riot.md`, "Shortcut: CATWALK CUT" and "Polish pass 3"). Evidence on this Linux
host under Xvfb/llvmpipe (software rendering), bots and a virtual keyboard, never a human. The final chain ran in a clean `git worktree` of `HEAD` plus only the Razorline Polish 3 files
(another session had uncommitted AI, UI and credits work in the main tree; its files were not part of the evidence). The host load average was 11-17 from other processes.

- `./tools/validate`: PASS (138 Python tests incl. the new route-ramp validator cases; registry-wide `tests/tracks.lua` 1186 assertions, Razorline pace bands 85.2 / 78.1 / 68.9; the new
  `tests/razorline_cut.lua`: 49 route structure, jump, speed, angle, checkpoint-credit and AI assertions). Model budget: 134 life entries + 19 chunks + 98 = 251 of 256 components.
- `./tools/assets build --track razorline_riot` (headless Flatpak Blender, rebuild only), `./tools/defold build`: PASS. The twelve new modules and the re-lit V2 / V2.1 modules were modelled / re-exported
  in the live Blender session through the MCP (no generator scripts); validated by `./tools/validate` (licence registry, build manifest, GLB geometry freshness).
- Real-engine jump trials, `./tools/defold cut-probe --track razorline_riot` (13 scenarios, each expectation in `tools/validation/cut_probe.py`): 10 and 14 m/s fall short into the pit and
  are recovered; 18, 22, 25 m/s and a boosted 25 m/s clear the gap (flight 1.2-1.3 s, landing impact 10.4-11.5, no wall contact on a completed route); a heading error of 0.12 rad misses the deck
  (`failed:deck`), 0.04 rad and a late steer input are forgiven; a lateral error of 2.5 m at the fork loses the mouth. All 13 PASS.
- `smoke --track razorline_riot` (five drivers, three valid laps, `WORLD_LIFE_READY 134 visuals`, 0 script/resource errors), `input-smoke` (keyboard), `polish-smoke` (Solo traversal incl. the jump,
  paid Amplify; its Groove expectation now adds the AIRTIME reward of a route ramp), `foundation-smoke --difficulties headliner,legendary_set` (8 and 12 AI karts, three laps; 8/8 and 11/12 take the shortcut,
  1 recovery in the 12-kart race) PASS.
- Lap probes (engine, parked field, flying lap 2 of 2): novice 85.17 s, normal 78.08 s, expert 68.92 s (catwalk 2/0), route-only 75.43 s (2/0; reproduced to the hundredth in a repeat run). One earlier
  route-bot run reported flying laps of 54.9 / 56.1 s with one recovery and no route entry, about 20 s faster than every other run, which would mean a skipped stretch. It took **788 s wall
  clock** for the lap against 150-210 s for every other profile and rerun (another session was running its own probes on the host), and it did not reproduce in three reruns (75.43 s each time; the
  pure-Lua harness gives 76.85 / 75.60 s with all 24 gates credited in order, and the `LAP_PROBE_GATE` lines of a rerun show every gate of the lap in order). The most likely cause is
  tunnelling through a thin barrier at a very low frame rate (the headless probes allow up to 8 fixed steps, about 3 m at 25 m/s, between contact checks); that is a property of the software-render probe on
  an overloaded host and was not proven here. Rule for these numbers: a lap probe counts only with a normal wall time. `lap-probe` now prints one `LAP_PROBE_GATE` line per credited gate so a skipped stretch shows up at once.
- Visual review (`tools/render_audit/capture.py --track razorline_riot --node ...` / `--route name=route:metres`, chase camera, plus `racing.showcase` 5 / 6 / 7 from the side, from below and from above):
  arena, alley (three views), bridge (three), the descent, core pit (four), the fork, every stage of the shortcut (mouth, climb, ramp, flight, landing, descent, from above, from the side, from below), the ring (two),
  the finale (two) and the grid, in four rounds. Rounds fixed: the first shortcut had no gate, aprons or clear mouth (SHORTCUT gate, steel aprons, a keep-out cone for chevrons, pylons and Core Pit walls),
  the loop hid the deck from the road (the loop bulges outward), the ramp and climb floated (trestles), the landing was a plain slab (torn rim), the crowd read as confetti (weighted wardrobe), the V2.1
  kit was near-black (material lift: 26 % to 4 % near-black vertices), the Core Pit had no hanging machinery (chain rigs), the gate mast stood on the barrier (moved 11.5 m out).
- Colour fix after user feedback ("the surroundings look emptier than before"): measured, the new stands had 95 % near-black metal against 22 % in V2.1 and a paint brightness of 0.31 against 0.57. Cause: bmesh colour layers are sRGB bytes decoded by the exporter (kit README, "Colour pitfall"). All 12 new modules were re-encoded and re-exported, terraces made warm sand and the crowd wardrobe brightened; old / new were captured from identical chase-camera and overview positions (arena, alley, ring, finale, fork, shortcut) and the new build now reads brighter than V2.1. Only colours changed: geometry, collision and every probe result above are unaffected; a game build and 4 capture runs loaded the new GLBs without errors.
- Geometry: 1.794 M triangles in 14 node chunks plus ground and four far quadrants (V2.1: 1.541 M, +16 %); 641 landmarks (V2.1: 630), 134 life entries (V2.1: 114); 1043 static colliders of the 1400
  budget (V2.1: 1029; +14: the four pit wall boxes, the route ramp and the extra route deck segments).
- **Software-render frame time (CPU rasterizer under load, not a GPU result):** A/B against the V2.1 build at nine fixed review nodes (`racing.benchmark=1`, 1280x720, two repetitions, median of medians):
  node 8 +20 %, 24 +3 %, 56 +3 %, 108 +33 %, 190 -3 %, 296 +7 %, 358 +13 %, the two jump views (route 40 / 70) -12 % / -9 %. The numbers are noisy (repetitions of the same node differ by up to 25 %), the
  trend follows the +16 % triangles and the denser crowd (stand-e/-f carry 14 k triangles against 11 k). Frame time on a real GPU is **not measured**; nothing was reduced because nothing was measured
  to be too slow there. First things to check on a GPU: the arena start straight (stands e / f, 29 + 27 instances) and the bridge (node 108).
- Not verified: a human lap or a human jump, camera comfort over the ramp and the landing from a human hand, a physical gamepad, GPU frame time, audio, Windows. Crowd readability and the "does the shortcut read at
  a glance" question are judged from captures, not tested with players.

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


## Rendering 2.0 (2026-10-10)

| Check | Result |
|---|---|
| `./tools/validate` | PASS: 312 Lua files, 149 Python tests; new `tests/graphics_quality.lua` (232 assertions), `tests/display_mode.lua` (21), `tests/look.lua` (37), `tests/settings_model.lua` (44), `tests/test_graphics.py`; re-run after the last generator and shader changes: PASS |
| `./tools/defold smoke --probe-timeout 600` | PASS (five drivers, three valid laps, software rendering) |
| `input-smoke`, `polish-smoke`, `menu-smoke`, `settings-smoke`, `settings-hud-smoke`, `coop-smoke` | PASS (the first `input-smoke` failed on a real defect, native scenery moving while paused, fixed in `life.lua`) |
| first launch fullscreen, windowed choice persists, no second restart | PASS end-to-end in the real engine (Xvfb with real key input); real X11 desktop: window 3072x1920 at 0,0 on a RandR-scaled panel |
| AUTO on a real GPU | PASS: 147 s soak, 3 changes, no oscillation; overloaded ULTRA run settles at the tier minimum |
| Tracks 3-5 | load, race, render (real GPU captures and the co-op five-track tour); no art changes |
| Not verified | Windows, macOS, HTML5 fullscreen; physical gamepads; human laps; GPUs other than the Radeon 780M |

Screenshots: `docs/rendering-2-0/` (`iron-before-*` / `iron-after-*`, `riot-before-*` / `riot-after-*`).

### Shortcut / glitch pass (2026-10-10, after the first owner review)

Both tracks were driven node by node (every 15th racing-line node, all three shortcuts in five to six positions) on the real GPU and compared with
the original renderer built from `00479aa`. Findings: the Iron Chorus shortcut corridors were flat black wedges and the Backstage hall a pale pink
box (already so in the original, not improved by the first Rendering 2.0 pass) -> corridor asphalt is now diamond plate and the hall an interior
(darker, warmer); the Core Pit road showed a bright reflection blob of the light pool (new in Rendering 2.0) -> reflection reduced and clamped; the
big cyan landing fields are identical to the original (intended Groove landing zones). The dark band at the top of the Razorline bridge entry is the
underside of the bridge arch cross beam passing the chase camera (also in the original). A first grating style also matched the dark infield floor and
was removed again for Razorline (`tests/look.lua` guards the look tables; a broken look once disabled both upgraded tracks at runtime).
Screenshots: `docs/rendering-2-0/iron-*-08/09/10-*-cut.jpg`.

Second owner review: a scaffold stood on the Guitar Bridge approach. Cause: the Amp Canyon exit gateway gantry (ground level, 22.7 m tall) was left under the
overpass deck by the V6 layout. A plan-view audit of all props of both tracks against elevated road (`tools/` ad-hoc script, not kept) found only this one
case (Razorline's `descent_wall_*` stand beside the descending bridge by design). Fixed by `gateway_node()` (node 125 -> 122) and an asset rebuild.
