# Standalone launcher and updates

The Rust/Slint launcher now implements this contract for portable Linux and Windows
builds. See [launcher.md](launcher.md), [updater.md](updater.md),
[update-security.md](update-security.md) and [update-testing.md](update-testing.md).
The game remains independently playable offline. Launcher self-update is manual.

```text
RiffRacersLauncher (Linux / Windows)
  -> optional version check
  -> UPDATE AVAILABLE: [UPDATE] [PLAY CURRENT VERSION]
  -> download to staging
  -> verify trusted manifest + size + SHA-256
  -> extract safely and install beside current application
  -> switch active version after successful verification
  -> launch game
```

The launcher is a separate process. Wait for the game to exit before installation;
never overwrite its running executable. Store application versions separately from
`sys.get_save_file` data. Keep the last verified installed version and a small
transaction journal so interrupted downloads, disk full, failed extraction or
crashes cannot make the current installation unusable. Stage on the installation
filesystem; atomically switch a version pointer where supported. Windows locked
files require deferred cleanup. Remove stale staging safely with bounded retention.
Rollback restores application files, not a player's newer save; respect schema
compatibility and retain the migration backup.

No internet, TLS error, invalid manifest or server outage → **PLAY CURRENT VERSION**.
Updates default to optional. `mandatory=true` requires `mandatory_reason` describing
a concrete technical reason, and still cannot disable offline single-player play.
Never use mandatory updates as an always-online gate. Select the user's channel;
stable must not silently switch to beta/dev or downgrade to an older release.

## Manifest schema 1

Generated `manifests/release.json` is the source for a per-channel
`latest.json`. Its formal schema is `tools/release/release-manifest.schema.json`.
The canonical platform keys are `linux-x86_64`, `windows-x86_64`, `html5`.

Required fields: `schema_version=1`, `game`, SemVer `version`, independent
`save_version`, `channel`, `mandatory=false`, human `notes` array, `platforms`.
Each platform declares `filename`, lowercase SHA-256 and byte `size`. Current
metadata also records edition, engine pin, commit, source fingerprint, dirty state,
build ID and source date epoch. No public URLs are invented.

Hosting preparation adds an **HTTPS** `url` to each actual hosted artifact and
human notes. It can copy the verified release object into a channel's `latest.json`;
do not maintain a second version constant. Unknown schema/platform/channel,
invalid SemVer/hash/size, unavailable artifact and save incompatibility must cause
a safe refusal with current-version play available. Compare SemVer numerically,
not lexicographically. Treat notes as plain text, never executable markup.

## Security invariants

- HTTPS with normal certificate validation for manifests/artifacts; no insecure
  fallback and no downgrade to HTTP redirects. Set timeouts and download limits.
- Require exact byte size and SHA-256 **before** installing. Delete/reject failed
  integrity downloads; never launch them. A checksum delivered by the same
  compromised server is not authentication.
- The production launcher requires a signed manifest. Sign its exact bytes with
  domain-separated Ed25519 using an external key; embed only trusted public keys in the
  launcher. Define key rotation, revocation and anti-rollback rules. Never download
  a new trust key from an unverified manifest. Private keys remain outside Git.
- Validate archive paths, reject traversal/absolute paths/symlinks and unexpected
  executable names, cap expanded sizes and file counts. Install only into the
  selected application directory; never write user-data or arbitrary paths.
- No manifest shell commands, install hooks or remote Lua. Downloaded application
  executables are an explicit verified product update, not a generic code runner.
- Validate recovery after process interruption, disk full, locked files and failed
  launch. Keep a known-good version; ask before any incompatible save restoration.

Changes to updater trust, installation, recovery and the local game bridge require
stronger-model/security review. Signing, hosting and public rollout remain explicit
release actions. No files are published by the launcher or candidate helper.

## Application versus content

Application update: engine, Lua/code, renderer, native extensions or core systems →
new complete application bundle using the release pipeline.
Content update: supported optional world/track/music resources → possibly Defold
Live Update later. Content does not replace this launcher or the engine. See
[live-update.md](live-update.md) for project-specific preparation.
