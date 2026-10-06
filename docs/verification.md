# Iron Chorus vertical-slice verification

The later first-game-shell pass and its complete player-flow/controller evidence
are recorded in [game-shell-verification.md](game-shell-verification.md). The in-race HUD
tests, probes (`./tools/defold hud-shots`) and markers are described in [hud.md](hud.md).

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
