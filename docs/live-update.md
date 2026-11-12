# Optional content and Defold Live Update

Current Metal World 1 ships entirely in each application bundle. All five tracks,
required UI/SFX/music and offline play remain base content. No network content
loader, excluded world or restructuring is introduced in this foundation.

The architecture already loads one scene through collection proxies and has
data-driven world/track/audio registries. That is a reasonable starting point for
later optional Punk/Synthwave worlds, tracks and large music packs. The current
generated race collections reference their resources as base assets; merely
uploading a track JSON or an arbitrary GLB will not make it loadable.

Future integration steps:

1. Author an optional collection and supported gameplay data against a specific
   application build. Mark its collection proxy **Exclude** and build a matching
   Live Update archive/Defold resource manifest. Resources referenced by included
   base collections remain base/shared resources; inspect dependency reports.
2. Publish a small signed content catalog with ID/version, `minimum_game_version`,
   accepted game/engine/base-manifest identities, archive size/hash and actual HTTPS
   URL. Minimum game version alone is insufficient: Defold resource/engine
   compatibility checks must remain enabled. A new engine/base resource graph can
   require a new archive even if content artwork has not changed.
3. Download, verify integrity/authenticity, mount through supported Live Update
   APIs, and wait for success before exposing the content as playable. Reject
   incompatible or missing resources visibly; do not silently load them.
4. Record installed compatible content IDs in user-writable storage and remount
   verified local archives at startup. Mount configuration is not a substitute for
   remounting. Quota/storage denial must preserve the base game and current saves.
5. Offline: installed compatible content works from local storage; unavailable
   optional content shows a download/unavailable state. All base content remains
   playable. Keep bounded cleanup/recovery and never delete player progression.

Future catalog concept (not a real hosted manifest): `id="punk_world_1"`,
`version="1.0.0"`, `minimum_game_version="0.3.0"`, plus exact accepted base/engine
identity and archive SHA-256/size. Treat optional content IDs in old saves as
unknown until installed; keep compatibility decisions explicit. Never load arbitrary
remote Lua, engine binaries or native extensions as a content pack.

Desktop archives live outside protected application files; HTML5 uses engine
virtual storage/IndexedDB subject to origin/quota rules. Test archive mounting,
restart/remount, interrupted downloads, engine upgrades and offline launches on
every supported platform before enabling a world download. Archive distribution
signing and Lua/code compatibility need stronger-model review.

Official references: [Live Update manual](https://defold.com/manuals/live-update/),
[Live Update API](https://defold.com/ref/stable/liveupdate-lua/),
[collection proxies](https://defold.com/manuals/collection-proxy/).
Use the pinned 1.14.1 API when implementation begins; do not disable its manifest
verification to work around incompatibility.
