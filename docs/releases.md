# Release builds

Short version with the traps of Defold 1.14.2 (compiling is not packing): [saves-and-builds.md](engineering/defold-1.14.2/saves-and-builds.md).

Start here. Linux builds all first-demo targets using the pinned Defold 1.14.2 Bob;
Windows development tools are unnecessary. Nothing in the build script publishes,
tags, pushes, or modifies player data.

## Version and channels

Edit **`game/core/version.lua`**: `GAME_VERSION` identifies the application,
`SAVE_VERSION` identifies persistent data, and `BUILD_CHANNEL` defaults to `dev`.
The existing save schema is **5**, not 1. Do not bump it for ordinary application
changes. Add a tested sequential migration when its data shape changes.
`profile.VERSION` remains an API alias.

The release command must match the authored game version. It generates Bob
settings from that file; `game.project` deliberately has no duplicate version.
The title shows `Demo v<version>` (channel suffix for beta/dev, short commit for
dev). `build-info.txt` and the single startup `RIFF_BUILD` line supply version,
channel, platform, architecture, commit, dirty state and build ID for bug reports.
No telemetry is collected.

| Channel | Engine | Developer options |
| --- | --- | --- |
| dev | debug | Direct boot, F1, fixtures and probes available |
| beta | release | Production boot; developer flags ignored |
| stable | release | Production boot; developer flags ignored |

All developer configuration passes through `build_info.dev_config`; F1/debug
rendering also require `is_development()`. Both `dev` and
`sys.get_engine_info().is_debug` are required. Normal recovery, settings and input
remain available. Beta retains useful error logging without enabling cheats.
Dirty local beta/stable builds are permitted and identified explicitly; public
releases require the clean committed candidate described in the checklist.

## Prerequisites and commands

Build host: Linux, Python 3.10+, Java **25+**, curl, Git, binutils (`readelf`,
`objdump`), dpkg-deb, and the Lua interpreter/shared library already used by
`tools/validate`. First builds need HTTPS access to Defold's engine build service,
Bob archive, Ubuntu runtime archives and LunarG's Vulkan runtime. Cached Bob and
runtime downloads are SHA-256 checked; custom engines are built through Defold's
existing remote service. Do not claim an offline first build.

```sh
# Check configuration/assets/tests without creating a release or downloading Bob:
./scripts/build-release.sh 0.1.0 stable --validate-only
# Test candidate, all three targets:
./scripts/build-release.sh 0.1.0 beta
# Final local build, all three targets:
./scripts/build-release.sh 0.1.0 stable
# Faster single-target iterations:
./scripts/build-release.sh 0.1.0 beta windows
./scripts/build-release.sh 0.1.0 dev linux
./scripts/build-release.sh 0.1.0 stable html5
# Development checks remain supported:
./tools/defold build
./tools/defold smoke
./tools/defold input-smoke
```

Every invocation validates version/channel/schema, prerequisites, configured
resources, audio, production UI and the canonical project tests before Bob.
Errors identify the check or platform log. Validation is intentionally substantial;
it includes full track/Lua tests. No Blender regeneration is required for unchanged
assets; stale generated assets fail validation.

Full builds replace only the selected generated release directory and clean
isolated build work. Single-target builds retain other platforms **only when their
manifest provenance and checksums match**. If sources differ, run a full build.
An interrupted build has no successful manifest/checksum list. Concurrent release
invocations are serialized; stop editing build/game files during a build.

## Outputs

```text
dist/<channel>/<version>/
  linux/RiffchargedRacing/    # ./riffcharged-racing, combined + OpenGL rescue engines, lib/
  windows/RiffchargedRacing/  # RiffchargedRacing.exe, Vulkan loader and game/runtime files
  html5/                 # index.html, WASM/JS and archive chunks
  packages/              # release ZIPs
  checksums/SHA256SUMS.txt
  manifests/release.json
  reports/               # validation/build logs, Bob HTML/JSON, sizes.json
```

Stable names are `RiffchargedRacing-Alpha-v0.1.0-Linux-x86_64.zip`,
`RiffchargedRacing-Alpha-v0.1.0-Windows-x86_64.zip` and
`RiffchargedRacing-Alpha-v0.1.0-HTML5.zip`. Beta/dev add `-beta`/`-dev` after the version.
Desktop ZIPs contain `RiffchargedRacing/`; web ZIPs contain `index.html` at their root.
All generated builds, downloads, QA evidence and distributions are ignored by Git.

```sh
(cd dist/stable/0.1.0 && sha256sum -c checksums/SHA256SUMS.txt)
unzip dist/stable/0.1.0/packages/RiffchargedRacing-Alpha-v0.1.0-Linux-x86_64.zip -d /tmp/riff-demo
/tmp/riff-demo/RiffchargedRacing/riffcharged-racing
python3 -m http.server 8000 --directory dist/stable/0.1.0/html5
# Open http://localhost:8000/; click inside the game to start audio.
```

ZIP entry order, UTC timestamps and permissions are fixed. `SOURCE_DATE_EPOCH`
overrides the Git commit timestamp. This makes packaging identical for identical
bundle bytes; remote native compilation and Bob outputs may change, so this is
not a promise of byte-identical engine compilation across service changes.
The manifest records commit, dirty state and a SHA-256 source fingerprint to
distinguish local snapshots of the same commit.

`sizes.json` reports package/unpacked bytes, large bundle files, and source
music/audio/texture/model sizes. Source groups are estimates, not compressed bundle
totals; use the Bob resource reports for compiled/compressed sizes. No arbitrary
size ceiling is enforced. HTML archive chunks use Defold SHA-1 metadata for its
loader; public ZIP integrity uses SHA-256 separately.

Linux player baseline: Ubuntu 22.04+ x86_64 with normal graphics/audio services and
drivers. Redistributed libraries, notices and corresponding sources live in the
package; no Python, Java, Defold editor or development dependencies are needed to
play. The launcher resolves paths relative to itself, uses packaged libraries,
retains the existing OpenGL rescue, and writes startup logs in user state storage.
Actual Ubuntu 22.04 hardware remains a separate QA row.

Windows uses the combined Vulkan/OpenGL Defold engine. Its pinned, checked Vulkan
loader and license are included. Linux cross-building proves packaging;
**REAL WINDOWS QA = STILL REQUIRED**. Wine, if installed later, is only a smoke
test. See the maintained [matrix](platform-test-matrix.md) and
[candidate verification](release-verification.md) for observed results and remaining gates.

## Alpha builds (0.1.0-alpha.1, ALPHA-06)

The public alpha uses the `beta` channel (release engine, developer flags ignored), the `itch` distribution
(no launcher, no updater in the ZIPs) and the wordmark "Alpha". A release candidate is SemVer build metadata:
`--rc N` records `+rc.N` in the manifest (`rc`, `version_full`), `build-info.txt`, the RIFF_BUILD log line and the
title label ("Alpha v0.1.0-alpha.1+rc.1"). Only Linux and Windows are alpha targets; HTML5 is out of scope.
Evidence and open blockers: [alpha/ALPHA-06.md](releases/alpha/ALPHA-06.md), [alpha/license-audit.md](releases/alpha/license-audit.md).

```sh
git status --short                      # must be empty: a dirty tree is recorded as dirty=true
rm -rf dist/beta/0.3.2-alpha            # a new commit needs a clean output folder (a platform build refuses a manifest of another commit)
./scripts/build-release.sh 0.3.2-alpha beta linux   --distribution itch --rc 1
./scripts/build-release.sh 0.3.2-alpha beta windows --distribution itch --rc 1   # same commit; reuses the validation PASS of the same tree
(cd dist/beta/0.3.2-alpha && sha256sum -c checksums/SHA256SUMS.txt)
B=dist/beta/0.3.2-alpha
python3 tools/release/license_audit.py --out <evidence-dir> --bundle $B/linux/RiffchargedRacing --bundle $B/windows/RiffchargedRacing \
    --bob-report $B/reports/linux-bob.json --bob-report $B/reports/windows-bob.json
```

ZIPs: `RiffchargedRacing-Alpha-v0.3.2-alpha-beta-{Linux,Windows}-x86_64.zip` in `dist/beta/0.3.2-alpha/packages/`.
The two alphas before the rename are called `RiffRacers-Alpha-v…` ([rebranding](rebranding-riffcharged.md)). `build.py` empties
`dist/<channel>/<version>`: never build a version again whose published files lie there.
After building: unpack each ZIP into a fresh folder (with a space in the path), compare every file with
`package-files.json`, search the bundles for secrets/personal data, run the Linux bundle with real key presses
(XTest under `gamescope --backend headless`; `gamescopectl screenshot` takes real pictures there) and quit through the
menu. Protocol and scripts: `docs/releases/alpha/artifacts/alpha06/`. No byte-identical build is claimed; run the
whole procedure again on the final commit after the last feature work (ALPHA-14/15).

## Candidate to public release

Development → release candidate → edit version source → clean committed candidate
→ build/test all platforms → complete [checklist](release-checklist.md) → developer
creates `demo-v0.1.0` explicitly → explicit distribution action.
Never automatically dump Git commits into public notes. Update `CHANGELOG.md`
and copy the [notes template](release-notes-template.md).

The build does not produce a tag or upload. Optional publishing and future
Steam/macOS work are in [distribution.md](distribution.md); CI calls these same
scripts as documented in [ci-release.md](ci-release.md).

Defold references: [Bob](https://defold.com/manuals/bob/),
[bundling](https://defold.com/manuals/bundling/),
[HTML5](https://defold.com/manuals/html5/),
[engine information](https://defold.com/ref/stable/sys-lua/#sys.get_engine_info).
The engine pin governs behavior; do not apply newer-engine defaults blindly.

## Standalone launcher integration

Game ZIP names and `manifests/release.json` schema 1 remain the release contract.
Desktop artifacts now include a complete file inventory and explicit distribution.
HTML5 always uses `web`. Choose `--distribution steam` or `--distribution itch`
for platform-managed builds; these builds have no standalone launcher integration.

```sh
./scripts/build-launcher.sh all --offline
./scripts/build-release.sh 0.1.0 stable --distribution standalone --with-launcher --offline-launcher
# Replace the explicit offline mode with --launcher-config "$RR_LAUNCHER_CONFIG" for production.
./scripts/test-updater-local.sh --fixtures
./scripts/test-updater-local.sh --real-game
```

`--with-launcher` adds separately named `-Standalone-` portable ZIPs and
`standalone_packages` in the same manifest/checksum list. The existing game ZIPs
remain full update packages. Signed `latest.json` candidates are prepared separately
with `scripts/prepare-update.sh`, using an external private key; no command uploads
anything automatically. See [standalone-distribution.md](standalone-distribution.md),
[update-manifest.md](update-manifest.md) and [update-key-rotation.md](update-key-rotation.md).
The implemented launcher/update evidence is in [launcher-verification.md](launcher-verification.md).
