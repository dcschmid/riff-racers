# Manifest contract

The existing `tools/release/release-manifest.schema.json` remains schema 1.
`GAME_VERSION`, `SAVE_VERSION` and generated `BUILD_CHANNEL` remain independent of
`schema_version` and `LAUNCHER_VERSION`. Existing game ZIP names and platforms remain.
`latest.json` is derived from `manifests/release.json`, retaining `game`, `version`,
`save_version`, `channel`, `mandatory`, `notes`, provenance and desktop `platforms`.

Desktop artifacts add `distribution`, `unpacked_size`, `file_count` and
`inventory_sha256`. Signed candidate preparation adds HTTPS `url`. `filename`, `size`
and `sha256` keep their existing meanings. `package-files.json` is a schema-1 inventory
of relative paths, sizes, SHA-256 hashes and executable flags; its own digest is in
artifact metadata. `file_count` and `unpacked_size` include the inventory file.

Optional `standalone_packages` describes initial launcher-inclusive ZIP downloads;
updates always consume the complete game-only artifact in `platforms`. Portable
packages add `launcher_version` and `offline_launcher`. HTML5 is kept independent.
Unknown update schema versions fail gracefully and preserve offline Play.

Signature sidecar (`latest.json.sig`):

```json
{"schema_version":1,"signatures":[{
  "key_id":"release-key-id",
  "algorithm":"ed25519",
  "manifest_sha256":"64 lowercase hex characters",
  "signature":"base64 Ed25519 signature"
}]}
```

Signature input is the exact JSON file bytes after the fixed product/version domain
prefix and zero byte, including its final newline. No client-side reserialization or
canonicalization is used. JSON is sorted/indented deterministically by the existing
release dump helper. An envelope may carry up to eight signatures for rotation or
old/new manifest hashes during an atomic publication transition.

`notes` is a bounded array of plain strings; arbitrary HTML is never rendered.
`mandatory` defaults false. Setting it true needs a `mandatory_reason`, for exceptional
save corruption, critical security or required online service compatibility fixes.
It remains an advisory for offline single-player play. Stable and Beta have separate
signed feed paths; normal users cannot choose DEV. Full packages permit direct jumps
between versions. The launcher uses SemVer precedence, never string ordering.
