# QA implementation evidence (2026-11-07)

This records the first iteration. The subsequent
[pitstop/overtaking and physical-GPU follow-up](qa-followup-2026-11-07.md)
adds targeted runtime coverage, a small verified pit-service correction and
the repeated physical-display benchmark; its final checks supersede these counts.

The prior pitstop/input/HUD work was committed and pushed to `main` as
`7648a760e299ca5fa8c50f214ecad2e6ea8d6c7c` at the owner's request. QA changes
remain on `qa/automated-runtime`; they were not pushed to main.

## Implemented

* Automation Bridge 2.5.0 → **2.6.0**, fixed archive/checksum and matching official
  Python client. Bridge 2.7.0 is engine-incompatible and was rejected.
* **DefTest 2.9.0**, isolated test collection/build, five focused Lua suites.
* `tools/qa`: environment check, full/filtered unit tests, individual runtime
  cases, a five-track matrix, release check, baseline comparison and reports.
* Read-only actual shell/scene state and extended vehicle/weather snapshots;
  original race/AI/rivalry APIs remain compatible. No new gameplay write command.
* Private network namespaces, blocked unsafe launch paths, owned process/input
  cleanup, unique QA profiles, durable structured reports and PNG receipts.
* Documentation in `docs/qa-workflow.md`, repository analysis, existing Bridge
  guide, architecture and README. No game/track/art/engine/pipeline rework.

Aggregate HTML/JSON with captures: `build/qa/runs/20261107-112606-acceptance-7fafab`.
`tools/qa report --open` opens the last completed report.

## Executed checks

| Check | Actual result | Evidence under `build/qa/` |
|---|---|---|
| Unmodified baseline build | PASSED, Defold 1.14.0 | `baseline/build.log` |
| Full final validation | PASSED: 388 Lua sources/content validation and 267 Python tests; exit 0 | `final-validate.log` |
| Normal debug build | PASSED | `final-build.log` |
| Existing native smoke | PASSED: Bullet queries, five-driver fixture, three valid laps | `final-smoke.log`, `../evidence/runtime.log` |
| Existing native input smoke | PASSED: keyboard start, acceleration, drift boost, pause/resume, recovery, restart | `final-input-smoke.log` |
| DefTest full suite | PASSED: 29 tests, 269 assertions | `runs/20261107-102315-unit-4f0e81` |
| DefTest single case | PASSED: `finish is immutable` filter | `runs/20261107-103406-unit-e66d45` |
| Empty DefTest filter | Expected FAILED, zero tests never pass | `runs/20261107-101907-unit-704a11` |
| Five native runtime cases | PASSED: 5/5, each 12 unique drivers, Warm-Up/3 laps, actual human input, AI gates, PNG and profiler | `runs/20261107-102104-smoke-678774` |
| Final Iron Chorus journey at 1280×720 | PASSED, includes menu/setup/start/HUD captures | `runs/20261107-102844-smoke-025a6e` |
| Original Bridge endpoint contract | PASSED: 34 capabilities, 15 named entries, state/command/event/no-eval checks and screenshot | `final-automation-contract.log` |
| Actual release engine | PASSED: launcher readiness, owned 1600×900 fullscreen window, Bridge HTTP absent/unreachable; resource graph excludes QA dependencies | `runs/20261107-103930-release-check-b623a8` |
| QA doctor / actual MCP | PASSED prerequisites and MCP; editor API SKIPPED (no editor running) | `runs/20261107-103403-doctor-32b2e8` |
| Tooling/security negative tests | PASSED: 11 Python tests | `qa-tool-tests.log` |
| Semgrep | Scan completed: 151 rules, 14 targets, 6 reviewed subprocess audit findings, no scan errors | `semgrep-final.json`, `semgrep-final.log` |
| Diff/syntax | `git diff --check`, Python compileall passed | Terminal checks |

The native matrix has 51 passed checks and 11 explicitly skipped checks (Solo
selection is absent, no pit capture in this journey, independent art review).
Profiler captures contain 120 frames per case. Screenshot integrity/dimensions
were machine-checked; Iron Chorus menu and all five track HUD images were also viewed.
Menu entrance animations may be present in first-state captures. These are not
approved pixel baselines or proof of 90/100 driver/kart likeness.

## Performance: diagnostic only

The preserved pre-QA archive and final Bridge use the existing benchmark with
matched settings: twelve racers, Iron Chorus, seed 731, dry, LOW, 640×360 OpenGL,
25 seconds, uncapped, existing three-second warmup. This includes startup and
countdown; validation was also consuming CPU. Graphics hardware is unverified.
No performance improvement or production frame budget is inferred.

| Build | FPS | Median ms | P95 ms | Max ms |
|---|---:|---:|---:|---:|
| before | 3.68 | 248.31 | 355.38 | 367.26 |
| bridge | 3.98 | 221.89 | 318.88 | 356.30 |

Raw data/logs: `build/qa/runs/20261107-103418-perf-c4d724`.
The earlier run is also retained; differences are dominated by unverified
rendering and host load. Measure steady-state real-GPU performance separately.

## Failed attempts and remaining limits

* Bridge 2.7.0 and ImGui 3.1.0 compatibility attempts FAILED as documented in the
  analysis. Bridge 2.6.0 resolves the former. ImGui remains deferred because of
  concrete ShaderDesc/HLSL mapping compile errors; no dashboard/toggle was installed.
* Early runner failures were fixed: report parsing, local Xvfb PATH, observing
  short input pulses, preserving GUI reference resolution and absent xwininfo.
  Their reports remain available and are excluded from the passing evidence.
* The initial full PUC-Lua baseline validation was interrupted, not passed; the
  complete final validation uses the supported LuaJIT `-joff` lane without
  disabling tests. An optional duplicate JIT-enabled run was also stopped; it is
  not included as a complete pass.
* A running editor was unavailable. The established Bob workflow was used;
  editor `project.build_and_run()` is not claimed as tested.
* Solo selection screens do not exist. Co-op selection and physical controller
  hardware were not certified by the new smoke. No input bindings were changed.
* No automatic pit-service E2E, wet/snow native matrix, long collision/recovery
  soak or approved visual regression baseline is claimed. Unit tests and
  existing suites cover their available logic; promote these as next scenarios.
* The extension's missing upstream licence is recorded; it remains confined to
  debug development engines. No production dependency or `game.project` change.
* Namespace socket error 19 and the Framework keyboard's unmapped system-control
  gamepad warning also occur before integration; retained in diagnostics.

Next useful QA work: controlled pass/defense/recovery runtime fixtures and native
pit-service coverage, followed by repeated real-GPU performance measurements.
For ImGui first resolve/pin a compatible extension and then test focus, Vulkan,
OpenGL and fullscreen before installing the hidden dashboard.

## Changed and new files

* `README.md`
* `docs/architecture.md`
* `docs/automation-bridge.md`
* `docs/qa-workflow.md`
* `docs/reports/qa-analysis-2026-11-07.md`
* `docs/reports/qa-completion-2026-11-07.md`
* `game/app/automation.lua`
* `game/app/controller.script`
* `game/main/automation.lua`
* `game/main/automation_inspect.lua`
* `tests/qa/integration/ai_session.lua`
* `tests/qa/runner.collection`
* `tests/qa/runner.script`
* `tests/qa/runtime/cases.json`
* `tests/qa/unit/automation.lua`
* `tests/qa/unit/pitlane.lua`
* `tests/qa/unit/race_rules.lua`
* `tests/qa/unit/vehicle_weather.lua`
* `tests/qa/visual/README.md`
* `tests/test_automation_bridge.py`
* `tests/test_qa_workflow.py`
* `tools/automation-bridge.json`
* `tools/automation-bridge.settings`
* `tools/defold`
* `tools/defold_build.py`
* `tools/qa`
* `tools/qa_lib/common.py`
* `tools/qa_lib/deftest.json`
* `tools/qa_lib/journey.py`
* `tools/qa_lib/performance.py`
* `tools/qa_lib/performance_runtime.py`
* `tools/qa_lib/release.py`
* `tools/qa_lib/release_runtime.py`
* `tools/qa_lib/report.py`
* `tools/qa_lib/runtime.py`
* `tools/qa_lib/unit.py`
* `tools/qa_lib/unit.settings`
* `tools/qa_lib/x11.py`
* `tools/validation/automation_probe.py`
