# Optional content and Defold Live Update

Current Metal World 1 ships entirely in each application bundle. All five tracks,
required UI/SFX/music and offline play remain base content. No network content
loader, excluded world or restructuring is introduced in this foundation.

The architecture already loads one scene through collection proxies and has
data-driven world/track/audio registries. That is a reasonable starting point for
later optional Punk/Synthwave worlds, tracks and large music packs. The current
generated race collections reference their resources as base assets; merely
uploading a track JSON or an arbitrary GLB will not make it loadable.

**How a package is built, checked and mounted with Defold 1.14.2 stands in [engineering/defold-1.14.2/dlc-packages.md](engineering/defold-1.14.2/dlc-packages.md)**
(Sprint 6.5, package 6.5.18: tested prototype, traps, plan). It replaces the steps that used to be here: they relied on the *Exclude* box and `liveupdate.settings`, which are
deprecated since 1.14.2, and on a version check of the engine that does not stop a package of an older Defold.

What still holds for a later download, which nobody has decided or started:

1. Publish a small signed catalog with id, version, accepted engine and content number, size, hash and HTTPS address of each package.
2. Download, verify, and only then mount. Reject what does not fit visibly; never load it silently.
3. Remember installed packages in the player's own storage and check and mount them again at every start.
4. Offline, installed worlds work and missing ones say so. The game itself always stays playable. Never delete progress.

Never load arbitrary remote Lua, engine binaries or native extensions as a content pack.

Desktop archives live outside protected application files; HTML5 uses engine
virtual storage/IndexedDB subject to origin/quota rules. Test archive mounting,
restart/remount, interrupted downloads, engine upgrades and offline launches on
every supported platform before enabling a world download. Archive distribution
signing and Lua/code compatibility need stronger-model review.

Official references: [Live Update manual](https://defold.com/manuals/live-update/),
[Live Update API](https://defold.com/ref/stable/liveupdate-lua/),
[collection proxies](https://defold.com/manuals/collection-proxy/).
Use the pinned 1.14.2 API when implementation begins.
