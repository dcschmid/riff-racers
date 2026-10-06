# Riff Racers Launcher

The standalone launcher owns application updates; Defold owns gameplay, saves and
save migrations. Steam, itch and HTML5 builds use their own distribution update
systems. No telemetry, browser runtime, administrator privileges or account is required.

Rust 1.92 and Slint 1.18.1 were selected after inspecting the Lua/Defold and Python
release tools. Python remains the release orchestrator; embedding a Python runtime
in players' downloads would add a runtime dependency. Rust provides native Linux
and Windows binaries, Rustls HTTPS, strict Ed25519 verification, safe ZIP handling
and conventional process/file APIs. Slint's software renderer and winit supply a
small native UI with keyboard traversal and accessibility; no Electron, Qt, Skia
or browser shell. Slint's required AboutSlint attribution is in About launcher, using its
[royalty-free desktop license](https://slint.dev/agreements/slint-royalty-free-license.pdf).

Build both targets from Linux (Docker daemon required, Python 3.11+ for launcher build tooling):

```sh
./scripts/build-launcher.sh all --offline
./scripts/build-launcher.sh all --config "$RR_LAUNCHER_CONFIG"
```

The configuration is an external JSON file containing `offline:false`, `base_url`
(the HTTPS releases root), and `keys` (key ID to 32-byte public-key hex). No production
endpoint or key is invented. An explicitly offline binary can play but cannot update.
Runtime endpoint overrides and HTTP loopback require the separate `local-test` feature;
release packaging refuses that feature. Keys and endpoint are embedded at build time.

Docker installs Rust 1.92, GNU MinGW x86-64, compiler tools and native Linux development
headers on Ubuntu 22.04. Windows uses Rust
[`x86_64-pc-windows-gnu`](https://doc.rust-lang.org/nightly/rustc/platform-support/windows-gnu.html);
players do not need Rust, Python or MinGW installed. Windows 10/11 x86-64 is the
initial runtime target; Windows 7/8 compatibility is not promised.
Linux needs normal glibc 2.35+, desktop X11/Wayland libraries, Fontconfig and graphics
drivers; the game retains its separately packaged graphics/audio runtime. Launchers
are size-optimized with stripping and LTO. Exact sizes are recorded in
`build/launcher/{linux,windows}/build.json`; inspect ELF/PE dependencies for each candidate.
`--native` is for host development and does not establish the Ubuntu 22.04 baseline.
Windows links use `SOURCE_DATE_EPOCH=0` to suppress volatile PE timestamps. Cargo
dependencies and Rust are pinned; preserve the builder image for release reproduction,
since rebuilding its apt packages later can change compiler/system-library versions.

Startup checks once. An authenticated equal version launches the game; newer releases
show version, size, plain notes and Update/Play choices. Network or authenticity errors
leave Play and Retry available. Optional updates can be skipped. Important mandatory
updates show an advisory but do not create an always-online gate for single-player.
Settings contain Stable/Beta, startup checks and play after update. Channel changes,
downgrades and application restoration require the visible confirmation checkbox.
Beta can upgrade saves; old Stable applications may then open them read-only.

The window hides during play. A lightweight supervisor holds the game lock, accepts
the local game Settings update-check request and proves startup. It exits with the game.
The in-game request opens the launcher and checks once; close the game before installing.
That opened launcher stays visible after the game exits.
No network polling occurs while playing. Mouse and native keyboard focus/activation
work; controller navigation is left to the game.

Logs rotate at 1 MiB in `$XDG_STATE_HOME/riff-racers-launcher` (default
`~/.local/state/riff-racers-launcher`) or `%LOCALAPPDATA%/riff-racers-launcher`.
They contain version/platform/channel and verification/install/recovery outcomes,
with transport errors sanitized to avoid logging URL credentials or tokens.

Launcher self-update is manual in 0.1.0. A later signed bootstrap/helper can replace
the launcher only after it exits; ordinary game updates never replace it.

Measured builds, test evidence and remaining release gates are in
[launcher-verification.md](launcher-verification.md).
