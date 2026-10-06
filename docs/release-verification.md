# Release foundation verification

Candidate: demo 0.1.0 stable, 2026-10-04. This is a dirty local engineering
candidate, not a published release. Build ID: `0.1.0-stable-a8e24f4-e6ac592c6b2c`. The generated manifest identifies
the exact commit and source fingerprint; use that identity for bug reports.

Gate: **REVIEW** for public release. Local build/package foundations are implemented;
real Windows execution and the remaining human/platform checks in the
[checklist](release-checklist.md) are required before public approval.

## Evidence and scope

`dist/stable/0.1.0/reports/` is generated and ignored by Git. Keep it with the
candidate ZIPs when reviewing a release. A full rebuild clears that candidate
folder; archive QA evidence before rebuilding.
`release-gate.json` records the local foundation PASS and the public-release REVIEW
decision separately, including the observed keyboard-only browser audio failure.

| Check | Result | Evidence |
| --- | --- | --- |
| Canonical project validation | PASS: 240 Lua files and 117 Python tests | `validation.log` |
| Development engine build | PASS | `development/build.log` |
| Development race/AI/Bullet smoke | PASS | `development/smoke.log` |
| Keyboard/input smoke | PASS | `development/input-smoke.log` |
| Virtual Linux gamepad/navigation/reconnect smoke | PASS | `development/gamepad-smoke.log` |
| Linux, Windows and HTML5 release builds | PASS | `*-build.log`, `*-bob/` |
| ZIP layout/permissions/CRC/SHA-256 and binary dependencies | PASS | `artifact-integrity.json` |
| Formal manifest schema | PASS | `manifest-validation.json` |
| Linux extracted bundle runtime and application replacement | PASS | `native-qa/`, `native-hardware/` |
| Linux real OpenAL/PipeWire audio output | PASS: nonzero signal, no clipped samples | `native-audio/result.json`, `native-audio/menu.wav` |
| HTML5 WASM/WebGL2 runtime, save reload and fullscreen | PASS | `web-qa/` |
| HTML5 audio after canvas click | PASS: running AudioContext, nonzero samples | `web-qa/audio.json` |
| HTML5 keyboard-only audio unlock after reload | FAIL: canvas click required in tested Firefox | [Matrix](platform-test-matrix.md) |
| Save migration and future-schema protection | PASS | `save-migration-read.json`, `save-migration-read.log`, `future-save-result.json`, Lua release tests |
| Repository Semgrep rules | PASS: 0 findings, 0 errors | `security/semgrep.json` |
| itch.io interface | PASS: dry run only | `itch-dry-run.log` |
| Physical controllers, critical listening, real Windows | UNTESTED | [Matrix](platform-test-matrix.md) |

Native package QA uses an isolated user profile and launches from `/tmp` after ZIP
extraction. Keyboard menus, Iron Chorus driving and pause passed. Hostile direct-boot,
unlock and menu-probe flags were ignored, and F1 did not expose a debug overlay.
After replacing the separate application directory, settings still showed master 90%
and music 40%. Migration fixtures retain Fans 432, best total 99 and music 40%; the
bounded migration backup retains schema 1. A schema-99 fixture remains byte-identical
and logs protected/read-only behavior. Engine-independent tests exercise corrupt
files, migration failures, backup/write failures and browser rename failures.

Browser QA uses Firefox 146.0.1 with actual WASM and WebGL2 under Xvfb. It checks
keyboard menus/driving/pause, canvas-click AudioContext playback with nonzero audio
samples, save-file hashes before/after reload and actual fullscreen activation.
Master volume remains 90%; no page, resource or script errors occurred. After reload,
Enter alone leaves audio suspended in this browser; a click inside the game resumes it.
Do not claim keyboard-only audio activation has passed.
Browser profiles contain only QA data. Software rendering demonstrates functionality;
it does not establish browser GPU performance or physical gamepad support.

Linux hardware QA uses the AMD Radeon 780M with Vulkan and the separate OpenGL
rescue engine. Requested 1280×720 and 1920×1080 windows launched with real drivers;
scaling produced 2560×1440 and clamped 3072×1776 captures respectively. OpenGL
fullscreen used physical 1920×1200, matching the active monitor mode, without an
EWMH fullscreen flag. Complete coverage of the scaled logical desktop remains
UNTESTED; this existing limitation is also described in `graphics-verification.md`.
The audio monitor recorded 13 seconds with peak -22.77 dB and no clipped samples.
Playback evidence does not replace subjective mix/SFX listening approval.

## Remaining public gates

- Clean committed release candidate and reviewed human release notes.
- Real Windows ZIP execution: Vulkan/OpenGL, audio, saves, input and display.
- Ubuntu 22.04 baseline hardware, physical Xbox/PS controllers and critical audio listening.
- Every catalog track completes with AI/Results on each supported target.
- Chromium, actual embedded hosting, storage denial/private mode, additional resolutions
  and representative browser performance; review the observed Firefox audio click
  requirement and scaled X11 fullscreen coverage.
- Any later macOS distribution requires actual hardware/runner, signing and notarization.

No Wine runtime was available. Windows PE integrity inspection is packaging evidence,
not Windows QA. No uploads, tags or pushes were performed. See [releases.md](releases.md)
for exact commands and [handoff.md](handoff.md) for Qwen versus stronger-model task scope.
