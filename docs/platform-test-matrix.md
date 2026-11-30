# Platform test matrix

Candidate: demo 0.1.0 stable; dirty local engineering build. Date: 2026-10-04.
Build ID: `0.1.0-stable-a8e24f4-e6ac592c6b2c`.
Status vocabulary: **PASS**, **FAIL**, **UNTESTED**. Replace rows only with observed
evidence and identify hardware/browser/build. Evidence and public gates are in
[release-verification.md](release-verification.md).

| Check | Linux x86_64 | Windows x86_64 | HTML5 |
| --- | --- | --- | --- |
| Cross-platform bundle and ZIP integrity | PASS | PASS | PASS |
| Extracted game launch/loading | PASS | UNTESTED | PASS |
| Keyboard navigation/driving/pause | PASS | UNTESTED | PASS |
| Xbox physical controller | UNTESTED | UNTESTED | UNTESTED |
| PS physical controller | UNTESTED | UNTESTED | UNTESTED |
| Virtual controller smoke (development engine) | PASS | UNTESTED | UNTESTED |
| Audio playback (web: canvas click) | PASS | UNTESTED | PASS |
| Keyboard-only audio unlock after reload | UNTESTED | UNTESTED | FAIL |
| Save/load and restart/reload | PASS | UNTESTED | PASS |
| Existing save/application replacement | PASS | UNTESTED | UNTESTED |
| Migration failure/future schema (Lua contract) | PASS | UNTESTED | UNTESTED |
| Windowed launch | PASS | UNTESTED | PASS |
| Fullscreen activation / native physical mode | PASS | UNTESTED | PASS |
| Scaled X11 desktop fullscreen coverage | UNTESTED | UNTESTED | UNTESTED |
| 1280×720 content viewport | PASS | UNTESTED | PASS |
| 1920×1080 | UNTESTED | UNTESTED | UNTESTED |
| 2560×1440 | UNTESTED | UNTESTED | UNTESTED |
| Every track/AI finish/Results | UNTESTED | UNTESTED | UNTESTED |
| Ubuntu 22.04 actual baseline hardware | UNTESTED | UNTESTED | UNTESTED |

**REAL WINDOWS QA = STILL REQUIRED.** Wine is optional and is not final QA.
Physical controller and listening approval cannot be inferred from automated tests.
Linux: extracted ZIP launched from `/tmp`; native QA uses an isolated save profile.
Real AMD Radeon 780M Vulkan/OpenGL startup passed. On this scaled X11 desktop,
requested 1280×720 produced a 2560×1440 window; requested 1920×1080 was clamped to
3072×1776. These do not establish exact-pixel resolution acceptance. OpenGL
fullscreen used the active physical 1920×1200 monitor mode without an EWMH
fullscreen flag; coverage of the logical 3072×1920 desktop remains unverified.
The 1280×720 content checks use Xvfb, including its expected software-driver notice
on native Linux. Software rendering proves functional behavior, not GPU performance.

HTML5: Firefox 146.0.1, real WASM/WebGL2, 1280×720 canvas. Master volume 90% and
the actual IndexedDB save-file hashes survived reload. Audio produced nonzero
samples after a trusted click inside the canvas. Enter alone after reload left
AudioContext suspended; click the game to start sound. Touch and other browsers
remain untested. Gamepad API presence with zero connected pads is not controller QA.
Native Windows save behavior and old-save migration in browser storage still need
target-device tests even when engine-independent migration contracts pass.

## Alpha 0.1.0-alpha.1+rc.1 (ALPHA-06, 2026-11-30)

Commit `dcc468cd`, channel `beta`, distribution `itch`, clean tree. Hardware: one Linux machine (Fedora 44, AMD Radeon 890M, Vulkan),
headless compositor (`gamescope`). Details: [releases/alpha/ALPHA-06.md](releases/alpha/ALPHA-06.md).

| Check | Linux x86_64 | Windows x86_64 |
| --- | --- | --- |
| ZIP built, SHA-256 verified, file inventory matches | PASS | PASS |
| Extracted launch outside the repository, path with a space | PASS | UNTESTED |
| Read-only application folder | PASS | UNTESTED |
| Keyboard: menus, race start, driving, pause, quit (exit code 0) | PASS | UNTESTED |
| Developer keys (F1/End/Delete) inert in the beta engine | PASS | UNTESTED |
| OpenGL rescue engine starts (software GL under Xvfb) | PASS | UNTESTED |
| 60 Hz real time, 1920×1080, 12 drivers (race clock = wall clock) | PASS | UNTESTED |
| Frame-time distribution of the release engine | UNTESTED | UNTESTED |
| Race to the finish with the release engine | UNTESTED | UNTESTED |
| Physical controller, audio audibility, real desktop window/fullscreen | UNTESTED | UNTESTED |
| Ubuntu 22.04 hardware | UNTESTED | n/a |
| Licence inventory complete / all rights cleared | PARTIAL (15 REVIEW sounds, 2 concept images) | PARTIAL (same) |

**Windows: BLOCKED** until a real Windows machine runs the ZIP (E-5). The PE files were inspected statically and the bundle passed a smoke test under **Wine 11.21 (Staging)** on the Linux machine (extracted launch, menus, race, pause, quit with exit code 0, save under `%APPDATA%`; evidence in `releases/alpha/artifacts/alpha06/smoke-wine/`). Wine is not Windows: the real loader/driver stack, XInput, audio and Defender were not exercised, so the Windows column above stays UNTESTED.
