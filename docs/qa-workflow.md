# Automated QA and runtime debugging

The QA lane extends the existing `tools/defold`, pure Lua regression suites and
Defold MCP. Production still boots `/game/app/app.collectionc`, uses the same
arcade controller/Bullet, AI and authored tracks. No assets, balance, weather
probabilities, input bindings or `game.project` settings are changed by QA.

## Dependencies and prerequisites

| Tool | Pin / licence | Where it is used |
|---|---|---|
| Defold | 1.14.2, existing engine licence | `tools/defold-version.json` |
| Automation Bridge | **2.6.0**, no licence declared upstream | Existing opt-in settings overlay; SHA-256 in `tools/automation-bridge.json`; never shipped |
| Bridge Python wrapper | Official wrapper from the exact same verified 2.6.0 archive | `.cache/qa/bridge-python-<version>-<hash>/`; no pip dependency or project-file installer |
| DefTest | **2.9.0**, MIT, commit `a75fedc71dce2f7129126501c31f5d10c1815bac` | Test-only settings overlay, checksum in `tools/qa_lib/deftest.json` |
| Dear ImGui | 3.1.0, MIT, **not installed** | Compatibility attempt failed against the pinned engine; details below |
| Defold MCP | Existing Fulviuus/defold-mcp v1.0.2, MIT | Project inspection and version-specific API documentation; configuration unchanged |

The pins stay with Defold 1.14.2: Bridge 2.6.0 and DefTest 2.9.0 were built and run with it on
2026-12-31 ([dependencies.md](engineering/defold-1.14.2/dependencies.md)). Bridge **2.7.0** asks for
Defold 1.14.1 or newer; it was not tried, nothing here needs it. See [Bridge releases](https://github.com/defold/extension-automation-bridge/releases),
[DefTest](https://github.com/britzl/deftest/tree/2.9.0) and the
[official automated-testing manual](https://defold.com/manuals/automated-testing/).

Linux needs the existing JDK/Bob toolchain, Python 3.10+, Xvfb/xauth, `ip`,
`unshare` with unprivileged user/network namespaces and X11 libraries/`xprop`.
The existing `.cache/ui-qa` tools are reused when present. First builds need
network access to GitHub and the Defold build service. No global Python package
installation is performed. Run `tools/defold-mcp/start.sh` for the MCP check.

## Commands for Codex, Claude Code and developers

Run from the repository root, using the same commands in either agent:

```sh
./tools/qa doctor
./tools/qa unit
./tools/qa unit --pattern 'finish is immutable'
./tools/qa unit --pattern 'leaving the lane'
./tools/qa smoke --size 640x360
./tools/qa smoke --case race --track razorline_riot --size 640x360
./tools/qa smoke --matrix --size 640x360
./tools/qa smoke --case pitstop --size 1280x720
./tools/qa smoke --case overtake --size 1280x720
./tools/qa smoke --size 1280x720
./tools/qa gpu --size 1920x1080 --repeats 3
./tools/qa release-check
./tools/qa report
./tools/qa report --open
```

`doctor` checks the pinned wrapper, namespace/Xvfb prerequisites and the existing
MCP. It saves the complete official `editor.doctor()` diagnostic. A missing
editor is explicitly SKIPPED, and the runner uses the established Bob workflow
instead. The editor's `open_project(..., start_if_needed=False)` is probed without
starting an editor, adding a dependency to `game.project` or changing its bootstrap.
`project.build_and_run()` is deliberately not used for this overlay-only build:
an ordinary editor build has no Bridge. Editor and engine clients remain distinct.

`smoke` rebuilds the debug Bridge archive and matching engine, starts both client
and engine inside one private network namespace, negotiates the capabilities,
and uses the **official Python engine client**. It observes actual shell state,
drives ordinary key input with receipts, checks a twelve-driver/three-lap Warm-Up,
observes human movement while throttle is held, cancels/releases input, checks
AI checkpoint progress and saves native profiler scopes. Polling is bounded by
deadlines and observes state; there are no assumed gameplay sleep durations or
screen coordinates. Processes and their input leases are cleaned up on failure.

The matrix's first case is the complete Iron Chorus menu journey; the other four
start at the existing direct-race development entry. Solo currently uses its
default driver/kart and has **no selection screens**. The corresponding step is
SKIPPED with that reason; no fictional screen or successful selection is reported.

| Display name / brief name | Actual track ID |
|---|---|
| Iron Chorus | `iron_chorus` |
| Razorline Riot | `razorline_riot` |
| Cathedral of Ash / Into the Cathedral | `cathedral_of_ash` |
| Thunderforge | `machine_reign` |
| Frostfire Run | `frostfire_run` |

Case configuration lives in `tests/qa/runtime/cases.json`. The runtime check uses
seed 731, a unique temporary profile and explicitly dry weather. It does not
alter the production weather distribution or the player's saves. Window size
uses the existing `racing.menu_window` hook, preserving GUI design coordinates.
`--matrix` runs that declared case list and rejects individual case/track overrides.
Targeted `pitstop`/`overtake` cases on other tracks report BLOCKED before building;
those fixtures have not been authored or verified yet.

Commands exit **0** for required checks passed, **1** for failure and **2** for a
blocked prerequisite/capability. Optional SKIPPED/BLOCKED checks remain visible
inside a successful report. An empty DefTest filter fails instead of passing.
Other `tools/defold` actions reject `--bridge` before launching.
Complete QA commands serialize through `build/.qa.lock`; Bob retains its existing
`build/.defold.lock`. Do not rebuild the same archive manually while a test runs.

## Test lanes and artifacts

| Lane | Location / command | Scope |
|---|---|---|
| Unit | `tests/qa/unit`, `tools/qa unit` | Race gates/start/finish, formats, vehicle, weather, pitlane/tyres, debug guards |
| Integration | `tests/qa/integration` | Seeded twelve-driver session, grid, recovery, grudge cap |
| Existing regressions | `tests/*.lua`, `tests/test_*.py`, `tools/validate` | Remain authoritative; not replaced or weakened |
| Runtime / E2E | `tests/qa/runtime`, `tools/qa smoke` | Actual Defold/Bridge/input/scene/AI/screenshots |
| Visual smoke | `tests/qa/visual/README.md` | PNG/receipt integrity and manual layout/content review; no approved pixel baseline yet |

DefTest boots `tests/qa/runner.collection` using `tools/qa_lib/unit.settings` and
its own `build/qa/unit/data` and engine. It never writes the normal bootstrap.
The suites use fixed simulation steps/seeds; synthetic geometry tests are not
presented as Bullet/hardware tests. Existing native `smoke`, `input-smoke`,
`pit-probe` and `pit-shots` remain available for their established scenarios.

The complete content/gameplay validator runs in parallel (about 6 minutes; `--quick` for the
everyday loop, `--deep` for the production-length AI races): see `docs/validation.md`.
It includes twelve-driver Legendary races on all five tracks. The engine-compatible lane
used for this integration is `RIFF_QA_LUA='luajit -joff' ./tools/validate`;
it runs every assertion and preserves the default portable Lua lane. Use
`LP_NUM_THREADS=2 ./tools/defold smoke` to limit Mesa worker threads on a software
Xvfb host; this is still functional evidence, never a physical-GPU measurement.

Each run gets `build/qa/runs/<timestamp>-<command>-<unique>/` with `report.json`,
`report.html`, build/client/engine logs, state JSON and PNGs as applicable.
`build/qa/latest` points at the last completed invocation. Matrix artifacts have
one track subdirectory each. Failures keep their evidence and traceback. These
generated files are git-ignored, so archive the run directory separately when
sharing CI/review evidence. `tools/qa report` prints its absolute location.

Screenshots cover main menu, track selection, Warm-Up setup, race start and HUD.
Pitlane capture is SKIPPED in the normal menu journey. The separate `pitstop`
case captures actual service and merge states. Visual smoke does not establish driver/kart
reference fidelity: the independent multi-view **90/100** art target remains.

## Targeted pitstop and overtaking cases

Both cases use Iron Chorus, seed 731, **Headliner (seven laps), all twelve active
drivers**, dry weather and a unique save profile. They opt into
`racing.qa_scenario` at startup in development engines only. The fixture chooses
initial positions/velocities and the matching checkpoint interval, then starts
the racing phase. It does not represent a completed lap or a menu-to-pit journey.
The seeded checkpoint interval includes prior passage counts; crossing the finish
after that initial pose can wrap the lap. This fixture is not evidence of driving
a complete lap from the grid; ordered full-lap rules have separate regression tests.
No later teleport, forced finish, AI state, personality, service duration or
physics parameter is used to satisfy assertions. Other drivers remain active.

- `pitstop`: the human starts at the authored pit entry with worn dry tyres.
  Bridge sends the real **T** action; the existing native pit probe supplies analog
  driving inputs. The real machine must traverse request, entry, speed limit,
  approach, stop, service, release, exit, merge and racing. The observer checks
  stationary service, exactly one fresh set, released bay ownership, no recovery,
  no finish and at most one checkpoint per fixed step. The test exposed and now
  guards a booking bug: `speed_end` lies beyond the service bays. Booking begins
  in the speed zone; approach/queue inputs still respect the authored lane cap.
- `overtake`: the existing Jax Monroe AI starts behind a coasting human on the
  authored straight. Success requires an observed `OVERTAKE` targeting that human,
  a real completion-counter increment, departure from the maneuver and more
  than four metres of positive track clearance. A counter from another target,
  recovery, deadline or incomplete attempt cannot pass.

`scenario.json` retains the bounded transition trace, positions, speed, service
or AI counters and the terminal reason. `scenario-race.json` contains the actual
field. Screenshots are requested only while the labelled state is observed;
the trace also preserves short transitions between Bridge publications. These
are deterministic targeted fixtures, not full-race or queue-contention coverage.
The ordinary race snapshot has no scenario until explicitly enabled; the native
DefTest suite also tests the verifier's failure paths and release guard.

## Race, AI, vehicle and weather inspection

The existing `game/main/automation.lua` publishes live race/AI/balance/telemetry/
rivalry data. Its race snapshot now includes detached vehicle pose, yaw/pitch/roll,
throttle/brake/steer, grip multiplier, tyre condition/compound, pit state and shared
weather. Collision state is explicitly `Not available`; contact counters remain
available separately when telemetry is enabled. Pose is in metres, rotation in
radians, speed in metres/second. No parallel simulation state is maintained.

`game/app/automation.lua` adds `riff_racers.app`: actual shell screen, loaded
proxy kind, selected track/difficulty, race phase and revision. It is gated by
the native Bridge, the development engine/channel and `racing.automation`.
Shell data publishes at most every 0.1 simulated seconds; race data retains its
existing 0.5-second cadence. Normal builds do not evaluate these snapshots.
Registration/publication failures print `AUTOMATION_ERROR` and disable observation.

For the first iteration, the AI inspector is the recorded `ai.json` alongside
`race.json`, `rivalry.json` and `profiler.json`, not an ImGui dashboard. Join by
`slot`: race includes all twelve entrants and the human flag, AI lists eleven
AI drivers, rivalry uses driver IDs. Existing state/reason, lanes, target speed,
route, mistake, jump and pressure fields retain their meanings. Missing keys
mean **Not available**, never zero or an invented AI intent. A human has no AI
state. The five existing named commands remain parameterless and read-only;
**no new gameplay mutation commands** were added.

Live inspection of a running isolated Bridge uses its engine PID/service port:

```sh
nsenter --target <owned-engine-pid> --user --net --preserve-credentials \
  curl -fsS 'http://127.0.0.1:<port>/automation-bridge/v2/state?name=riff_racers.ai'
```

Alternatively run the official Python wrapper in that same namespace. Do not
expect the host-side MCP/editor client to reach a private namespace's loopback.
Use the existing MCP for project/API/resource inspection (`version: "1.14.2"`)
and follow [defold-mcp.md](defold-mcp.md) for its build/archive restart caveats.

## Debug and release boundaries

The [engine service](https://defold.com/manuals/engine-service/) listens on all
interfaces; the extension has no loopback bind setting. Therefore all supplied
Bridge launch paths (`qa smoke`, `defold automation-smoke`, `defold run --bridge`)
require a private network namespace, with only loopback brought up. They refuse
to launch when isolation is unavailable. An interactive `run --bridge` client
must enter that namespace. No unauthenticated LAN exposure is accepted as fallback.

The Bridge overlay is rejected for release, bundling, web/Windows and the rescue
engine. DefTest's dependency is only in the unit overlay. Normal release builds
contain neither extension. `release-check` builds and launches the real release
engine, waits for the existing authenticated launcher readiness signal, checks
that its owned window fills a 1600×900 Xvfb screen without a fullscreen override,
and checks the Bridge health route is absent/unreachable. It also checks the
release binary contains no Bridge HTTP route and its resource graph excludes
the test collection/DefTest/Bridge library. It supplies development race/fixture
overrides and verifies that the release engine ignores them. It does not certify physical
monitor switching, Wayland compositor behavior or controller hardware.

## ImGui compatibility and next steps

The separate **3.1.0** compatibility build failed with Defold 1.14.0:
`imgui_impl_defold.cpp` lines 28/32/33 report excess initializer elements for
`ShaderDesc` resource mappings; lines 171/172 report incomplete
`HLSLResourceMapping[]` types. Evidence: `build/qa/imgui-compat/build.log` and
`engine/x86_64-linux/log.txt`. No extension or partial input/focus/render hook
was installed. A verified older extension pin or an upstream compatibility fix
is a separate next step; preserve the project's Vulkan/OpenGL/fullscreen and
window-listener/input-router contracts when adding the hidden dashboard.
There is consequently no ImGui toggle/AI UI/weather-switch command in this version.
The existing F1 developer HUD/weather controls remain unchanged.

Further useful cases are defending termination, pit queue contention and AI pit
strategy, long recovery/collision soaks, wet/snow runtime matrices,
co-op driver selection and full race finish. Existing pure/native suites already
cover many of these; promote them deliberately rather than wrapping missing
features in passing placeholder tests. Damage repair is absent from gameplay.

## Performance evidence

Every runtime test attempts the real Defold Remotery profiler and saves its scope
aggregates. Unsupported/failed profiling is explicitly BLOCKED as an optional
diagnostic; the gameplay assertions remain independent.

`./tools/qa perf` compares a preserved pre-change archive/engine under
`build/qa/baseline/runtime` with the Bridge build, using the game's existing
wall-clock render benchmark: Iron Chorus, twelve drivers, seed 731, dry weather,
LOW, 640×360, OpenGL, uncapped, 25 seconds with the existing three-second warmup.
Preserve the baseline's build (`tools/defold_output.py` `copy`: the archive of a build up to
1.14.1, the loose files since 1.14.2) and matching `dmengine` there before changing sources, plus a `provenance.json`
identifying its commit/hash. Missing baseline is BLOCKED. Build the current
Bridge first. This intentionally measures startup/early-race behavior, including
countdown, rather than claiming steady-state race performance.

The initial Xvfb run reports hardware as **unverified** and very low FPS; active
validation/host load also affects it. It is diagnostic evidence, not a GPU
performance gate or proof of an optimization. Measure a repeated, idle-host
real-GPU scenario before setting frame-time budgets or judging overlay overhead.

`./tools/qa gpu` adds that physical-display lane. It needs the real `DISPLAY`,
NVIDIA PRIME, `nvidia-smi` and ImageMagick `import`; it has no Xvfb or
software fallback. It launches visible windows, uses owned X11 windows without
`wmctrl`, and retains the private network namespace for every engine. The current
normal and Bridge debug archives are rebuilt from the same working tree. Three
rotating repetitions compare normal, Bridge present with publication off, and
Bridge with publication on. This separates native-extension cost from snapshot
publication; it does not measure the deferred ImGui overlay.

The scenario is Iron Chorus, twelve drivers, seed 731, dry, HIGH, fixed 1920×1080,
uncapped, using the selected `--backend vulkan` or `--backend opengl`. OpenGL
additionally requires matching native renderer and hardware `glxinfo -B`
evidence. NVIDIA's direct context plus positive dedicated VRAM is accepted when
the driver omits Mesa's `Accelerated` field. Vulkan requires a selected
discrete/integrated native device type.
Five wall-clock seconds of warmup begin only after two simulated
racing seconds; twenty wall-clock seconds are then measured. Screenshots occur
inside warmup, before timing. Native device-selection evidence must name the
physical NVIDIA GPU. Owned-window capture waits for readiness within a bounded
three-second part of warmup, preserving transient capture errors; it blocks if
no valid capture is available before measurement.
Window and render resolutions must match. The race must
remain unpaused/racing and advance consistently with measured wall time.
Invalid device, scaling, duration or more than 15% within-mode median spread
produces BLOCKED, preserving samples instead of certifying an unstable baseline.
`gpu-summary.json` contains per-run and median FPS/frame-time statistics including
p95/p99, spread, selected hardware, driver evidence and settings. FPS is the
reciprocal of mean frame time, not of the median. Debug timings are machine- and
display-specific; ordinary desktop/compositor activity can still influence them.
Physical Vulkan and OpenGL showed pre-script startup hangs on this desktop; those runs
fail with retained logs rather than switching backends. See the
[follow-up evidence](reports/qa-followup-2026-11-07.md). A complete repeatable
physical-GPU baseline is currently BLOCKED. Run OpenGL explicitly to investigate
that backend independently; no fallback or successful certification is implied.
