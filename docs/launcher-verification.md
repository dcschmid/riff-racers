# Standalone launcher verification — 2026-10-05

The secure standalone foundation is implemented and locally validated. Public
distribution remains **REVIEW**: supply the owner's HTTPS endpoint/public keys,
build a clean release candidate, and complete real Windows runtime QA. Nothing was
published, tagged, pushed or committed. Existing unrelated workspace changes were
preserved. Root GAME_VERSION remains 0.1.0, SAVE_VERSION 4 and BUILD_CHANNEL dev;
0.1.0/0.1.1 stable QA games were built from isolated snapshots.

## Technology and produced binaries

Rust 1.92 + Slint 1.18.1, winit/software renderer, Rustls HTTPS, SHA-256 and strict
Ed25519 provide a native launcher with a separate reusable updater library. Lua
remains the gameplay language and Python remains release tooling. A separate Rust
process supplies portable TLS/signature/filesystem/process APIs without embedding
Python or a browser runtime. No Electron, Qt or extra game engine was added.

| Measurement | Actual result |
| --- | --- |
| Launcher version | 0.1.0, independent of game/save/schema versions |
| Linux binary | 14,550,872 bytes; Ubuntu 22.04/glibc 2.35 baseline |
| Windows binary | 10,727,424 bytes; PE32+ x86-64 GUI, Windows 10/11 target |
| Windows build | Produced on Linux using Docker, Rust GNU target and MinGW |
| Windows imports | System DLLs only; no MinGW/libwinpthread redistributable |
| PE protections | ASLR, NX, high entropy VA; deterministic timestamp 0 |
| Repeated launcher build | Both binaries byte-identical using the preserved builder image |
| Linux dependencies | Normal glibc/Fontconfig desktop libraries and X11/Wayland |
| Hidden production supervisor | 19,696 KiB RSS in native portable-game probe |
| Native UI debug QA | 50,840 KiB RSS; this is a test/debug build measurement |

Rust/Cargo dependencies are pinned. The builder uses Ubuntu apt packages: preserve
the builder image to reproduce its compiler/library environment. Launcher licenses,
including Slint's royalty-free About attribution, accompany portable packages.
Binary hashes/imports are in `build/launcher/artifact-inspection.json`.

## Contract, ownership and behavior

| Area | Implemented behavior |
| --- | --- |
| Manifest | Existing release.json schema 1, extended with explicit distribution, extraction limits and inventory digest; latest.json derives from it |
| Signature model | Exact manifest bytes with product/version domain prefix + NUL, detached Ed25519 sidecar; verify before parsing |
| Public keys | Build-time map of trusted IDs to raw 32-byte public keys; multiple IDs support rotation; remote metadata cannot add trust |
| Signing | External private key, mode 0600; package bytes checked before candidate generation; no upload |
| Check | One startup request to separate Stable/Beta paths, deadlines, SemVer including prereleases; authenticated equal version starts Play |
| Downloads | HTTPS, verified certificates, bounded redirects, exact signed size and SHA-256; full packages support skipped versions |
| Staging | Private random create-new directory on the install filesystem; compressed + expanded space estimate with reserve |
| Extraction | Bounded regular files under RiffRacers; traversal, absolute paths, links, Windows device/ADS paths and case collisions rejected |
| Validation | Full hash-bound inventory, resources, build metadata, fixed platform executable and Linux permissions |
| Install | Immutable app/versions/package-hash directories; journal plus atomic durable current/previous receipt replacement |
| First boot | Game confirms token/version/schema after profile/UI/graphics readiness; pending clears after startup survival or clean ready exit |
| Recovery | Retry Play or explicitly restore one previous application; no automatic save restoration |
| Process safety | OS lock and running-executable inspection; Windows game files and running launcher are never overwritten |
| Lifecycle | UI hides while a lightweight supervisor proves startup, holds lock and receives game Settings update-check requests; exits with ordinary game exit |
| Offline | Failed DNS/server/TLS/signature/schema/check leaves Play and Retry available; checks can be disabled |
| Channels | Stable default, optional Beta; confirmed channel changes/downgrades, conservative save-schema watermark; DEV hidden |
| Mandatory | Signed flag/reason and visible exceptional advisory; single-player offline Play remains available |
| Saves | Defold user-data paths and game-owned migrations remain independent; launcher never edits player saves |
| Distribution | Explicit standalone/steam/itch/web flag; only standalone managed sessions expose the launcher bridge |
| Logs | Rotating user-writable diagnostics, sanitized transport errors, no telemetry or secrets |

See [launcher.md](launcher.md), [updater.md](updater.md),
[update-manifest.md](update-manifest.md), [update-security.md](update-security.md),
[update-key-rotation.md](update-key-rotation.md) and
[standalone-distribution.md](standalone-distribution.md).

## Validation evidence

| Check | Result and evidence under build/ |
| --- | --- |
| Project validation | PASS: final workspace 120 Python tests/252 Lua files; updater-final-validation.log; same checks in actual 0.1.1 release |
| Defold development build | PASS after final tooling changes; updater-final-defold-build.log |
| Game smoke | PASS: five drivers, Bullet queries and three valid laps, OpenGL timeout 600; updater-smoke-opengl.log |
| Input smoke | PASS: native start/acceleration/drift/boost/pause/resume/recovery/restart; updater-input-opengl.log |
| Rust units/security | PASS: 5 tests; launcher-unit-tests.log |
| Rust lint/format | PASS: clippy all targets with warnings denied, cargo fmt --check; launcher-clippy.log |
| Release/bridge tests | PASS: 12 release Python tests and Lua launcher bridge; updater-release-tests.log, updater-bridge-tests.log |
| Secure fixture integration | PASS; updater-test.log |
| Real Defold update | PASS: 0.1.0 → 0.1.1, readiness, failed 0.1.2, restore, offline launch and real save bytes; updater-real.log |
| Native launcher UI | PASS: keyboard Update/Play, mouse About/confirmed restore, game-requested check, running-game lock, offline screen; launcher-ui-test.log |
| Production portable runtime | PASS: default-root native game launch, healthy marker, abnormal-exit recovery and unchanged save; launcher-production-probe.log |
| Windows game build | PASS from same 0.1.1 source snapshot; updater-windows-game.log |
| Portable packaging/signing CLI | PASS for both targets, ZIP CRC/inventories/permissions/checksums/receipt/schema and signing guards; updater-standalone.log |
| Semgrep | PASS: 3 custom Rust rules/15 files and 79 Python audit rules/7 updater tools, zero findings; updater-semgrep-rust.log, updater-semgrep-python.log |
| Dependency audit | Zero vulnerabilities, two unmaintained warnings; launcher-audit.log |
| Private-key scan | PASS: no private PEM blocks in source tree; updater-private-key-check.log |
| Launcher reproducibility | PASS: both targets rebuilt and SHA-256 identical; launcher-reproducibility.log |

Fixture failures explicitly cover no internet, 404, invalid signed JSON, unsupported
schema, tampered manifest, bad signature/wrong key, wrong hash/tampered package,
self-signed TLS rejection, interrupted download, ENOSPC at preflight/download/
extraction/journal/pointer writes, EACCES, corrupt ZIP, ../ and absolute entries,
symlink/device-name/case-collision entries, missing executable, process locks and
directly running game. They also cover torn-pointer recovery, equal/older server
versions, unproven first boot, known-healthy game crash, manual restore, Beta → Stable
confirmation and a newer version with an older save schema. Current application
and isolated save bytes survive the relevant failures. Keys are ephemeral and stay
in memory or outside the repository.

Initial Vulkan headless input/smoke attempts exceeded timing limits on the contended
software renderer. OpenGL input and the full 600-second smoke passed without
weakening assertions. The first real-game harness exposed its missing XDG user-data
parent; creating that isolated parent fixed the harness, and the complete real flow
passed on rerun. Screenshots were inspected; CPU-rendered QA is not GPU performance
or screen-reader certification.

The broader initial Python audit flagged the existing release/runtime.py dynamic
urllib URL. Its explicit HTTPS guard and pinned hash were inspected; it is outside
the new updater path. The targeted updater scans above have no findings.

## Local artifacts

Final production launchers deliberately embed explicit **offline** configuration,
since no owner endpoint or trusted production key was supplied. Signed-network
flows were validated with the separate local-test feature, never packaged for users.

| Portable QA package | Bytes |
| --- | --- |
| [Linux Standalone ZIP](../build/standalone-candidate/0.1.1/packages/RiffRacers-Demo-v0.1.1-Standalone-Linux-x86_64.zip) | 76,727,185 |
| [Windows Standalone ZIP](../build/standalone-candidate/0.1.1/packages/RiffRacers-Demo-v0.1.1-Standalone-Windows-x86_64.zip) | 69,034,277 |

The same candidate directory contains game-only packages with their original names,
combined release.json, four-package SHA256SUMS and reports/verification.json.
Its update-candidate uses an ephemeral key and reserved example.invalid QA URL;
it is not a production feed. Game artifacts retain matching dirty/unknown-commit
snapshot provenance. Do not publish these QA packages as a clean public release.
Native UI evidence is in `build/evidence/launcher`.

## Exact commands

```sh
# Both launchers, Linux baseline and Windows GNU cross-build from Linux:
./scripts/build-launcher.sh all --offline
# Production trust configuration is external and contains public keys only:
./scripts/build-launcher.sh all --config "$RR_LAUNCHER_CONFIG"
# Existing pipeline; requested version must match game/core/version.lua:
./scripts/build-release.sh 0.1.0 stable --distribution standalone --with-launcher --offline-launcher
./scripts/build-release.sh 0.1.0 stable --distribution standalone --with-launcher --launcher-config "$RR_LAUNCHER_CONFIG"
# Prepare signed metadata; publication remains an explicit separate action:
./scripts/prepare-update.sh 0.1.0 stable --base-url "$RR_RELEASE_BASE_URL" \
  --notes "$RR_RELEASE_NOTES_FILE" --signing-key "$RR_SIGNING_KEY_FILE" --key-id "$RR_SIGNING_KEY_ID"
# Repeatable signed loopback fixtures and actual Defold upgrade/recovery:
./scripts/test-updater-local.sh --fixtures
./scripts/test-updater-local.sh --real-game
./scripts/test-updater-local.sh --real-game --reuse-builds build/updater-real-artifacts
# Native UI test, using a distinct development-only binary:
cargo build --locked --manifest-path launcher/Cargo.toml --features local-test
python3 tools/launcher_ui_test.py
# Inspect retained matching Linux/Windows QA builds and exercise the signing CLI:
python3 tools/standalone_verify.py --linux-release build/updater-real-artifacts/0.1.1 \
  --windows-release build/updater-windows-artifacts/0.1.1
# Core checks and existing project/runtime checks:
cargo test --locked --manifest-path launcher/Cargo.toml --no-default-features
cargo clippy --locked --manifest-path launcher/Cargo.toml --all-targets -- -D warnings
cargo fmt --manifest-path launcher/Cargo.toml --check
./tools/validate
./tools/defold build
./tools/defold smoke --backend opengl --probe-timeout 600
./tools/defold input-smoke --backend opengl
```

Prerequisites and local static hosting are in [update-testing.md](update-testing.md).
Publishing order is versioned packages → uploaded-byte verification → versioned
signed metadata → atomic latest transition, with overlapping body signatures in the
sidecar to avoid cache races. No hosting provider or server credential is embedded.

## Remaining gates and future work

Real Windows launch/file-lock/replacement/recovery/UI/antivirus QA remains required;
PE inspection is artifact validation only. Windows code signing and reputation
testing need a separate release decision; no certificate was purchased or signature
faked. Owner HTTPS hosting/trust roots and a clean candidate are needed before
public distribution. Physical power-loss testing and broader accessibility testing
remain future validation. Startup proof is deliberately not a guarantee of long-term
game health. Cargo audit's unmaintained bincode 2.0.1 and ttf-parser 0.25.1 transitive
warnings require dependency maintenance review, not a false all-clear claim.

Launcher self-update is manual. A future signed helper/bootstrap must replace it
after exit, independently of ordinary game updates. Resume, binary deltas, chunked
assets and content-addressed downloads are optional future work when measured sizes
justify them. Optional worlds/music packs belong to Defold Live Update and separate
game/content compatibility manifests. Steam/itch/web continue their own update paths;
macOS does not block this foundation.

**Safe Qwen tasks:** bounded copy/spacing/color edits, structured release notes,
documented test commands, evidence updates and fixtures preserving existing APIs.
**Codex / optional Claude tasks:** trust/schema/signature changes, transport policy,
archive validation, durable installs, Windows lifecycle/locks, save compatibility,
key revocation, self-update and future delta/content boundaries. Public publishing,
accounts and credentials remain explicit owner actions.
