# Update tests and release evidence

Local signing/fixture tools need Python cryptography; install it in a developer venv:

```sh
python3 -m venv .venv-updater
. .venv-updater/bin/activate
python3 -m pip install 'cryptography>=42,<47'
```

Launcher build tooling needs Python 3.11+ (`tomllib`) and Rust 1.92. The Defold
pipeline retains its existing prerequisites. Run core/unit and loopback integration tests:

```sh
cargo test --locked --manifest-path launcher/Cargo.toml --no-default-features
cargo clippy --locked --manifest-path launcher/Cargo.toml --all-targets -- -D warnings
cargo fmt --manifest-path launcher/Cargo.toml --check
./scripts/test-updater-local.sh --fixtures
./scripts/test-updater-local.sh --real-game
./tools/validate
./tools/defold build
./tools/defold smoke --backend opengl --probe-timeout 600
./tools/defold input-smoke --backend opengl
```

Fixture tests generate an ephemeral Ed25519 key in memory, serve numeric loopback,
install 0.1.0, authenticate/download/install/launch 0.1.1, and compare saved bytes.
Cases cover 404/offline, tampered JSON/signatures, wrong key/hash, unsupported schema,
invalid TLS certificates, interrupted transfer, EACCES, torn-pointer journal recovery, corrupt ZIPs, ENOSPC at preflight/download/extraction/journal/pointer writes,
unsafe paths/links/Windows names, missing executable, OS lock/directly running game,
equal/older server versions, broken first boot, manual recovery and confirmed Beta
to Stable downgrade. Rust units cover prerelease precedence, duplicate JSON keys,
HTTPS policy and exact-byte signature binding. All private keys and mock saves stay
outside the repository; local-test fault hooks are compiled out of production.

Real-game mode creates source snapshots outside the repository, shares the existing
Defold cache, builds full Linux standalone 0.1.0 and 0.1.1 game packages through the
same release scripts, retains them in `build/updater-real-artifacts`, launches native
Defold with isolated XDG data/state (including the required user-data parent), checks the
actual startup readiness protocol and save bytes, and replaces both engines with
deliberately failing test executables for rollback. A local-test-only process-group
deadline ends QA games after startup; production never kills a slow game. Logs are
`build/updater-real-<version>-build.log` and the command's captured output. To retry
runtime checks without repeating successful builds, explicitly select the retained
local releases:

```sh
./scripts/test-updater-local.sh --real-game --reuse-builds build/updater-real-artifacts
```

Missing versions are built through the normal release pipeline. This option is for
local QA; it neither publishes releases nor bypasses package/startup verification.

Builds are validated separately from runtime QA. Windows cross-build and PE/import
inspection establish artifact validity; they do not establish real Windows replacement,
crash recovery, keyboard/accessibility, locked-file or antivirus behavior. A real
Windows QA pass remains required before public distribution. Linux UI screenshots, keyboard interaction, dependency/size checks and measured supervisor RSS are recorded
with the candidate verification report. Signing, publishing, code-signing certificates
and launcher self-update are separate gates, never automatic test side effects.

Further fault coverage should include physical power loss on target filesystems,
Windows share locks and slow/broken DNS/TLS servers. The portable design recovers
using complete directories and durable pointer state; tests must keep checking the
current package and saves after every failure.

Native launcher UI QA (private Xvfb, synthetic game and isolated saves):

```sh
cargo build --locked --manifest-path launcher/Cargo.toml --features local-test
python3 tools/launcher_ui_test.py
```

This additionally needs Xvfb, xwininfo, ImageMagick and libXtst on Linux. It sends
real keyboard/mouse events, captures update/download/recovery/About/offline screens
in `build/evidence/launcher`, and exercises the game-request bridge and process lock.
Inspect screenshots as well as the assertions; this is basic keyboard coverage,
not a complete screen-reader certification. Do not distribute a local-test binary.

After retaining actual Linux/Windows releases from the same source snapshot and
building production launchers, inspect the complete portable candidates and actual
signing CLI without writing to `dist` or publishing:

```sh
python3 tools/standalone_verify.py \
  --linux-release build/updater-real-artifacts/0.1.1 \
  --windows-release build/updater-windows-artifacts/0.1.1
```

This requires Python jsonschema in addition to cryptography. Inputs must have matching
release provenance. Outputs live in `build/standalone-candidate/0.1.1`; signatures
use an ephemeral external key and the reserved `example.invalid` test hostname.
These are local QA candidates. See [launcher-verification.md](launcher-verification.md)
for the actual checks and public release requirements.
