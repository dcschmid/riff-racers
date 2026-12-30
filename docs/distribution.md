# Distribution

The release ZIPs work for direct website downloads and optional itch.io/Steam
integration. Standalone play has no store dependency. Publishing is always a
separate explicit developer action; no accounts, credentials, URLs or uploads are
created by this foundation.

## Direct hosting and HTML5

Host Linux/Windows ZIPs, the checksum list and reviewed manifest/notes on an actual
HTTPS site. Links point to those immutable versioned artifacts. A future launcher
can consume a per-channel `latest.json` after hosting/signing exist; see
[updater-architecture.md](updater-architecture.md).

For web: deploy **the contents** of `html5/` (or unzip the HTML5 package) to a
static HTTP(S) host. `index.html` must be at the selected web root. Serve WASM as
`application/wasm`, JS/JSON with normal MIME types, and archive chunks without
altering bytes. The single-architecture non-threaded WASM build avoids requiring
cross-origin isolation headers. Keep filenames/case and relative paths intact;
deploy all assets atomically and use sensible versioned-cache invalidation.
Do not open `file://index.html`.

Use a stable origin for browser saves. Browser audio requires a user gesture;
`audio_startup.lua` delays music initialization until interaction. In the tested
Firefox build, click inside the game to reliably start sound, including after reload;
Enter alone after reload left the audio context suspended. Other browsers/touch
activation require their own QA. Fullscreen must
originate from a user gesture; retain Defold's template control. Browser controller
support follows browser/platform mapping and requires explicit QA. Embedded hosts
must allow fullscreen/autoplay and `gamepad` as appropriate. No itch-specific runtime code exists.
See [Defold's browser gamepad notes](https://defold.com/manuals/input-gamepads/#gamepads-in-html5).

## Optional itch.io / butler

Suggested target/channel notation:

```text
<owner>/riffcharged-racing:windows
<owner>/riffcharged-racing:linux
<owner>/riffcharged-racing:html5
# Public testing: windows-beta, linux-beta, html5-beta
```

**Alpha (ALPHA-12):** `scripts/publish-itch.sh` is now one script with three modes and a fixed allowlist
(`tools/release/itch-targets.json`). It pushes the unpacked bundle folder (never a ZIP) to the fixed channels
`windows` and `linux`, with the release manifest's `version_full` as `--userversion`. The older `-beta` channel
suffix and the `ITCH_TARGET` variable are gone. Details: `docs/releases/alpha/itch-deploy-runbook.md`.

```sh
./scripts/publish-itch.sh 0.1.0-alpha.1 beta                    # validate: local checks only, no butler, no network (default)
./scripts/publish-itch.sh 0.1.0-alpha.1 beta --mode dry-run --butler <pinned butler>    # + butler push --dry-run (offline)
./scripts/publish-itch.sh 0.1.0-alpha.1 beta --mode push --target test --rc-manifest <file> \
    --approve-version <v+rc.N> --approve-commit <12+ hex> --approve-hash-windows <sha256> --approve-hash-linux <sha256>
```

The older text below describes the HTML5 and stable channel plan and is kept for reference.

The account prefix is deliberately unspecified. Build first; butler is not a build
dependency. The script checks the manifest and ZIP hashes/sizes before constructing
commands and pushes the checked ZIP, not possibly edited extracted files.

```sh
./scripts/publish-itch.sh 0.1.0 stable       # dry run, no upload; works without butler
./scripts/publish-itch.sh 0.1.0 beta         # dry run beta channels
# After explicit developer approval, with locally installed butler:
export ITCH_TARGET='<owner>/riffcharged-racing'
# Configure BUTLER_API_KEY privately or use butler's local login.
./scripts/publish-itch.sh 0.1.0 stable --publish
```

Never commit API keys. `.env.itch.example` only illustrates configuration; scripts
do not source it automatically. Real `.env` files are ignored. For the itch browser
channel, configure the upload as a playable HTML5 build and verify embedding,
fullscreen and persistence on the actual published origin.
[Official butler push documentation](https://itch.io/docs/butler/pushing.html).

## Future Steam

Internal build → beta branch → tested public branch. Upload existing standalone
bundles through Steam's distribution tooling once an actual app/account exists.
Keep Steamworks optional and separate; core save/input/gameplay cannot require a
Steam client or online account. Add store achievements/cloud integration only in
a later scoped task with offline behavior. Steam credentials stay in local/CI
secret storage, never repository scripts.

## Future macOS (not a first-demo gate)

Defold targets `x86_64-macos` and `arm64-macos`. Decide whether to ship separate
Intel/Apple Silicon packages or a tested universal bundle using supported Bob
architectures; add targets to the existing platform map and package contract later.
Review the existing app manifest's legacy `x86_64-osx`/`arm64-osx` sections against
the pinned Bob platform names before enabling macOS; those entries are untested.
Linux can prepare cross-build work where supported, but public distribution needs
actual macOS execution on both required architectures, current renderer/runtime
compatibility, app identity, Apple developer signing, hardened runtime and
notarization/stapling using a macOS machine/runner and private credentials.
No signing/notarization is fabricated from Linux. Test Gatekeeper on a clean Mac
and protect the same user-data separation. Do not buy certificates or create
accounts as part of this task.
