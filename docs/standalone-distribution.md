# Standalone distribution

Build game ZIPs and separate portable launcher ZIPs using the existing release entry:

```sh
./scripts/build-release.sh 0.1.0 stable --distribution standalone --with-launcher --offline-launcher
./scripts/build-release.sh 0.1.0 stable --distribution standalone --with-launcher --launcher-config "$RR_LAUNCHER_CONFIG"
```

Keep `game/core/version.lua` at the requested GAME_VERSION. Desktop distribution
choices are `standalone`, `steam`, `itch`; HTML5 always generates `web` metadata.
`--with-launcher` requires standalone. Steam/itch/web contain no standalone launcher
and the game's launcher bridge is disabled by the explicit distribution flag.
`publish-itch.sh` refuses standalone desktop artifacts. Existing build channels,
checksums, provenance, license files and deterministic ZIP naming remain in use.

Initial ZIP names add `-Standalone-` before the platform label. Download, extract into
an arbitrary user-writable folder and launch RiffRacersLauncher[.exe]. Do not install
in `/usr` or Program Files for this portable workflow. No installer is necessary.

Prepare update metadata locally using an external signing key and a JSON notes array:

```sh
./scripts/prepare-update.sh 0.1.0 stable \
  --base-url "$RR_RELEASE_BASE_URL" --notes "$RR_RELEASE_NOTES_FILE" \
  --signing-key "$RR_SIGNING_KEY_FILE" --key-id "$RR_SIGNING_KEY_ID"
```

This creates `dist/stable/0.1.0/update-candidate/latest.json` and `.sig`, validates
existing package bytes and never uploads. Python cryptography is needed for signing.
Production configuration requires a real owner-supplied HTTPS endpoint/public keys;
an offline build is deliberately update-disabled. Never put server credentials in the launcher.

A generic static server/CDN/object store can serve:

```text
releases/
  stable/latest.json
  stable/latest.json.sig
  stable/0.1.0/manifests/release.json
  stable/0.1.0/packages/<existing-game-package.zip>
  beta/latest.json
  beta/latest.json.sig
  beta/<version>/packages/...
```

Publication is a later explicit release action: upload immutable versioned packages,
verify the uploaded bytes, upload versioned signed manifests, then atomically replace
latest. To avoid a body/sidecar race, publish a sidecar containing signatures for both
old and incoming body hashes first; atomically replace latest JSON, then retire old
signatures after cache TTL. Configure cache policy so sidecars refresh before latest.
A mismatch fails closed and still offers offline play. No dynamic backend is required.

Application updates do not download optional worlds. Steam/itch are optional channels,
HTML5 uses hosting/cache versioning, and macOS remains future work.
