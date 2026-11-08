# Targeted runtime QA and physical GPU follow-up

This continues the [first QA iteration](qa-completion-2026-11-07.md) on
`qa/automated-runtime`. The original main commit/push remains `7648a760`.
No engine, art, track geometry, handling, personalities or grudge values changed.
No dependency was added beyond the first iteration's separate test overlays.

## Real pit-service defect and correction

The first native scenario failed with **zero services** at 14.183 simulated
seconds: `PIT_SPEED_LIMITED → PIT_WAITING` at lane station 220.187. Iron Chorus's
`speed_end` is 220, while its authored service bays lie at 105.48–195.48.
`manager.step()` previously waited for that exit marker before booking a bay;
every bay was already behind the kart. Evidence is retained at
`build/qa/runs/20261107-140147-smoke-f1f08c` (FAILED, not passing coverage).

The bounded correction books in `PIT_SPEED_LIMITED` and caps approach/queue pace
by the existing authored lane profile. Service timing, tyre rules, AI strategy,
track markers and handling are unchanged. The existing pure Lua contract now
uses an exit marker beyond its bays and checks the limited state at its actual
entry, followed by early booking. It passes all **128 assertions**. An additional
DefTest regression uses the real Iron Chorus anchors, so the synthetic marker
ordering cannot conceal this defect again.

The subsequent real-input human case completed exactly one service and merge
without recovery in 19.650 simulated seconds. It observed all nine pit states,
fresh tyres, stationary service and released bay ownership. Evidence:
`build/qa/runs/20261107-140500-smoke-4e7f1f`.

The first complete follow-up validator then FAILED on the third track's long
field race: `PIT_EXIT` compared a missing current lane projection with the merge
marker (`manager.lua:205`). A separate minimal reproduction against the exact
original `main` module also fails (`:203`), establishing this as an existing
lane-loss defect exposed by the changed trajectory. Evidence:
`build/qa/followup-baseline/validate-offlane-failure.log`,
`baseline-offlane-repro.log` and `pit-offlane-negative.log`.

The small correction uses the already stored measured `p.s` during the existing
off-lane grace period. It does not advance that distance; the existing hold-time
reset still restores racing and frees ownership. The focused pure Lua suite now
passes **132 assertions**, including no fabricated merge progress and bay release
after lane loss. A native DefTest integration regression covers this boundary
too. The failed full validator is retained and must be followed by a fresh full
run; it is not counted as a successful validation.

## Real overtaking and verifier coverage

The original Jax Monroe AI observed `FOLLOW → YIELD → OVERTAKE(target=1) →
RACE_LINE`, incremented its real completion counter and finished 4.326 metres
ahead of the coasting human at 5.467 simulated seconds. No AI trait, state or
counter was forced. Evidence: `build/qa/runs/20261107-140945-smoke-cf246e`.

Both targeted fixtures retain all twelve active participants on Headliner,
seed 731, dry Iron Chorus. They set explicit initial poses/checkpoint intervals
and start the racing phase; they do not claim a full menu-to-pit or full-race
test. Subsequent movement and transitions come from the game. The pit pilot
reuses existing analog input logic and the Bridge sends the real T binding.
The read-only `race.scenario` contains the bounded transition trace; release
engines ignore the startup fixture configuration.
The pit trace starts with 16 seeded passages and crosses two further gates,
including a lap wrap. It does not prove a complete driven lap from the grid;
full-lap checkpoint invariants remain covered by the separate race-rule suites.
This service E2E certifies the human's stop with the shared machine. AI pit-entry
strategy, successful AI service, bay queue contention and multi-stop races are
not certified by that case. A full-field race finishing also does not establish
that every requested AI stop received service; those need separate assertions.

The expanded native DefTest suite passed **35/35 tests**. Four new verifier tests
reject wrong-target/unobserved completion, recovery in the completion tick and
missing completion at the deadline, and accept the observed target clearance.
The two additional integration checks cover real bay ordering and the release
guard. Evidence: `build/qa/runs/20261107-141243-unit-aa70b6`.

## Physical GPU protocol

`tools/qa gpu` rebuilds matching current debug engines/archives and runs three
rotating repetitions of normal, Bridge publication off and Bridge publication
on. The real X11/XWayland display and private network namespace are used;
there is no software/Xvfb fallback. NVIDIA device selection, hardware type,
driver, fixed window/render resolution, active race clock and warmup evidence
are retained. Native benchmark sampling starts after the racing gate plus five
wall-clock warmup seconds; measurements last twenty seconds, with twelve racers,
HIGH, Vulkan, 1920×1080, seed 731, dry, uncapped.

The first launcher attempt timed out during startup (`@render` socket error).
An early external resize was removed: the launcher now waits for the native
warmup marker and only reads the window; the shell owns sizing. A second probe
was BLOCKED by an overly strict simulation-time boundary despite correct wall
warmup. The check now separately verifies warmup duration, racing state and
consistent measured race-clock advancement. Both rejected attempts remain in
`build/qa/runs/20261107-141622-gpu-0b7ddc` and
`build/qa/runs/20261107-141916-gpu-0af426`; neither is a successful baseline.

Commands, state inspection, report locations and the remaining ImGui limitation
are documented in [qa-workflow.md](../qa-workflow.md). Final repeated results and
the final regression checks are recorded below after execution.

The first full physical-display matrix retained eight valid samples but FAILED
on the last owned-window ImageMagick readback (`missing an image filename`). Its
partial evidence remains in `build/qa/runs/20261107-142055-gpu-504185`. Capture
now uses an explicit PNG target and bounded readiness polling within the first
three seconds of warmup, retaining transient errors and blocking if unavailable.
Readback cannot extend into the timed measurement. A fresh complete matrix is
required; the partial matrix is not presented as successful.

Another Vulkan startup hang occurred with the read-only window launcher in
`build/qa/runs/20261107-142813-gpu-0ed515`; the earlier resize is therefore not a
proven root cause. The captured native main-thread stack was waiting in XCB
`recvmsg` before any game-script readiness, and the bounded run failed. Vulkan
startup on this physical desktop remains unresolved. The tool also supports
an explicitly selected NVIDIA OpenGL lane, with matching native renderer and
direct NVIDIA `glxinfo -B` evidence and positive dedicated VRAM (the NVIDIA
driver omits Mesa's `Accelerated` field). There is no silent backend fallback.

The explicit OpenGL attempt also FAILED before script readiness with a native
startup timeout (`build/qa/runs/20261107-143124-gpu-d1c1c3`). The desktop startup
problem is therefore not established as Vulkan-only. A certified repeatable
physical-GPU baseline remains **BLOCKED**; the eight valid Vulkan measurements
are preliminary data, not a passed three-by-three matrix. No production FPS or
zero-overhead claim follows from them. The tool remains available to reproduce
and diagnose the physical-display failure; it never substitutes a software run.

Preliminary medians on **NVIDIA RTX 5070 Laptop GPU, driver 615.78.08**, HIGH,
Vulkan, 1920×1080, twelve racers, dry seed 731; each retained sample measured
twenty racing seconds after five wall-clock warmup seconds:

| Debug mode | Valid samples | FPS | Median ms | P95 ms | P99 ms |
|---|---:|---:|---:|---:|---:|
| Normal | 3 | 52.62 | 17.86 | 27.96 | 31.48 |
| Bridge present, publication off | 2 | 58.51 | 16.27 | 26.00 | 29.75 |
| Bridge publication on | 3 | 53.93 | 17.45 | 27.77 | 31.97 |

These are medians of per-run statistics, not pooled frame percentiles. Unequal
sample counts and desktop variability prevent a reliable overhead conclusion;
the apparent speed difference is not evidence of an optimization. The missing
ninth sample is not filled or estimated. Raw summary:
`build/qa/followup-baseline/gpu-preliminary.json`, retaining BLOCKED status and
the eight source samples. This compares current debug variants, not a historical
pre-QA physical-GPU archive or production release performance.

Additional startup controls retained under `followup-baseline` succeeded in
about seven seconds: preserved pre-QA engine/archive, current engine with old
archive, old engine with current archive, current engine/archive, and the latter
with uncapped settings. These single starts do not identify a root cause or
certify repeatability. Both no-Bridge binaries were checked to exclude the
Bridge route, while the Bridge binary contains it. The original/current engine
ELF build IDs differ although both are pinned to Defold 1.14.0.

The actual current `gpu_runtime.py` also completed a direct-launch control with
twenty racing seconds and a valid physical NVIDIA/HIGH/1920×1080 capture
(`followup-baseline/direct-launch-control`). That control ran alongside the
validator and is deliberately excluded from the idle-host preliminary table
and the required three-by-three baseline. Current gameplay does start and run
on the physical GPU, but sporadic startup failure remains unresolved.
A matching single control in a new process session (`setsid --wait`,
`followup-baseline/session-launch-control`) also completed. Uncapped mode and
process-session separation are therefore not established as individual root
causes; neither setting was weakened to manufacture a successful matrix.

The two new benchmark-boundary DefTest cases initially errored because assertions
were invoked from a helper outside Telescope's test environment. That test-only
scope error is corrected; the failed run is retained at
`build/qa/runs/20261107-152038-unit-26b25b`. It is not a passing suite result.

## Executed follow-up checks

| Check | Result / evidence under `build/qa/` |
|---|---|
| DefTest before the final benchmark boundary additions | PASSED: 35 tests, 282 assertions; `runs/20261107-142627-unit-ac2358` |
| Final DefTest with lane-loss and benchmark boundaries | PASSED: 38 tests, 292 assertions; `runs/20261107-153020-unit-68d2e4` |
| Complete final validator | PASSED: 390 Lua sources/content checks and 271 Python tests, exit 0; `followup-baseline/final-validate.log` |
| Single new lane-loss test | PASSED: one test, four assertions; `runs/20261107-153555-unit-1796a1` |
| Final menu-to-race journey at 1280×720 | PASSED: real twelve-driver/three-lap Warm-Up, input, captures and profiler; `runs/20261107-153033-smoke-abcdd2` |
| Final human service after lane-loss correction | PASSED; `runs/20261107-153314-smoke-95ebe3` |
| Final overtaking after lane-loss correction | PASSED; `runs/20261107-153510-smoke-4e2e37` |
| Final actual release after lane-loss correction | PASSED, development overrides ignored and Bridge absent; `runs/20261107-153446-release-check-ca14a6` |
| Human service at 1280×720 | PASSED, exactly one service and merge; `runs/20261107-142649-smoke-a78238` |
| Jax overtake at 1280×720 | PASSED, observed target and positive clearance; `runs/20261107-143028-smoke-c5dcdd` |
| Actual release engine | PASSED: fullscreen 1600×900, no Bridge route/library, QA fixture/boot overrides ignored; `runs/20261107-143100-release-check-a945fb` |
| Normal debug build | PASSED; `followup-baseline/final-build.log` |
| Existing native race smoke | PASSED: five-driver legacy fixture, Bullet ground/ramp, three validated laps; `followup-baseline/final-smoke.log` |
| Existing native input smoke | PASSED: actual keyboard start, acceleration, drift boost, pause/resume, recovery, restart; `followup-baseline/final-input.log` |
| Original Automation Bridge contract | PASSED: 34 capabilities, 15 named entries, six states, five commands, events and atomic screenshot; `followup-baseline/final-contract.log` |
| Repeated native race smoke after lane-loss correction | PASSED: five-driver legacy fixture, Bullet ground/ramp and three valid laps; `followup-baseline/acceptance-native-smoke.log` |
| Full-field track regression after lane-loss correction | PASSED: 2,163 assertions over all five tracks, including twelve-driver Legendary races; contained in `followup-baseline/final-validate.log` |
| QA Python failure/isolation/GPU/measurement/case-selection guards | PASSED: eight tests; `followup-baseline/workflow-tests-final.log` |
| Repository Semgrep security rules | PASSED: three rules, 28 targets, zero findings/errors; `followup-baseline/semgrep.json` |

The service, passing and ordinary race smoke screenshots were viewed. The
service image shows SERVICE progress and 0 km/h; visual inspection supplements
the state assertions, without certifying art likeness or a pixel baseline.

## Follow-up files

New files: `game/main/qa_fixture.lua`, `game/main/qa_observe.lua`,
`tests/qa/integration/pit_service.lua`, `tests/qa/unit/scenario_verifier.lua`,
`tests/qa/unit/benchmark.lua`, `tools/qa_lib/scenarios.py`,
`tools/qa_lib/gpu.py`, `tools/qa_lib/gpu_runtime.py` and this report.

Extended files: `game/core/pit/manager.lua`, `game/main/bootstrap.script`,
`game/main/render_benchmark.lua`, `game/main/automation.lua`, `tests/pitstop.lua`,
`tests/qa/runner.script`, `tests/test_qa_workflow.py`, `tools/qa`,
`tools/qa_lib/common.py`, `tools/qa_lib/runtime.py`,
`tools/qa_lib/release_runtime.py`, `README.md`, `docs/architecture.md`,
`docs/pitstop.md`, `docs/qa-workflow.md` and the first iteration's report.
The first report lists the initial integration's files. The complete Git-derived
list is retained in `build/qa/followup-baseline/changed-files.txt`.

## Final scope and remaining work

Self-contained aggregate HTML/JSON, selected original reports, captures, source
hashes and negative evidence:
`build/qa/runs/20261107-163106-followup-acceptance-502dd5`.
`./tools/qa report --open` opens this latest aggregate. Its BLOCKED status refers
to the explicitly identified GPU/ImGui additions; `functional_qa` is PASSED.

The functional QA foundation passes: Bridge 2.6.0 is reachable in isolated debug
runs, DefTest 2.9.0 runs full/filtered suites, the real menu journey and targeted
service/passing cases pass, reports/captures are saved, and actual release builds
exclude the Bridge and ignore development overrides. Normal debug/release
builds, native race/input tests and the full regression suite pass. All code
changes remain on `qa/automated-runtime`, uncommitted; no new main push was made.
Engine 1.14.0, project bootstrap, models, track geometry and input bindings remain
unchanged. The independent driver/kart 90/100 art review is not established here.

The repeatable physical-GPU baseline and ImGui dashboard remain BLOCKED for the
specific reasons above. The aggregate deliberately retains that status while
marking functional QA PASSED. Next useful work is physical-desktop startup
triage, followed by controlled AI pit-entry/service and bay queue-contention
cases. Keep full-race completion separate from successful AI service coverage;
do not change personalities or service balance to satisfy those future tests.
