# Archive manifests and optional worlds (Sprint 6.5, package 6.5.18, 2027-01-01)

**The game stays in one piece.** No package, no download, no shop, no `game.project` change. What exists is a tested prototype (`tools/dlc_prototype.py`) and this plan, so that
an optional world can be built later without surprises. Everything below was measured with Defold 1.14.2 on Linux; Windows and macOS are not tested.

## The short version

1. Worlds 01 to 05 belong to the game itself. Worlds 06 to 10 can each be one file beside the game, mounted locally.
2. Every package needs **two** rules: add the world, then take away everything the game itself reaches. Without the second one Bob moves drivers, karts and sounds **out of the
   game into the package**, without a warning, and the game no longer starts a race.
3. The engine hardly checks a package. The game has to do it before mounting: a label file beside the package with engine, content number, size and checksums.
4. Saves are ready: progress in a world that is not installed survives (`tests/optional_worlds.lua`).

## What the game consists of today

Size in the archive (LZ4). `results/shares.csv` of the package report has the whole table.

| Part | Files | MB |
| --- | --- | --- |
| Start, menus, music outside the races | 592 | 27.3 |
| Shared by all five tracks: drivers, karts, wheels, effects, race display | 912 | 17.5 |
| Podium and driver presentation | 253 | 11.3 |
| Shared by two to four tracks | 86 | 1.5 |
| The five tracks, each on its own | 11,591 | 164.3 (22 to 45 each) |
| Music of the five races | 10 | 25.6 |
| World showcase of the menu | 25 | 0.7 |
| **Together** | **13,469** | **248** |

What needs what (an arrow means "needs"; sizes as above):

```
start: app.collection, menus, saves, loader  ──proxy──>  race scene of a track (5)  ──>  that track only: road, scenery, hazards, its music
                     │                                            │
                     ├──proxy──>  world showcase                  └──>  core: drivers, karts, wheels, effects, race display
                     └──proxy──>  podium, driver presentation  ──────────────^

later:  start  ──one proxy, set_collection──>  world 06 (package)  ──>  core          never:  game ──> package,  package ──> other package
```

Tracks share almost nothing with each other, only the common core. So the seam for a package runs exactly between a world and the core. **The game contains World 01 and nothing of
another world** (registry, folders, resource list of the build; guarded by `tests/test_dlc_packages.py`). 41 small Lua files for development (172 KB) are part of it; they only act
in development builds.

A further world like this one would be about 190 MB in the archive. As a ZIP package that is an estimated 130 MB: Frostfire Run alone, taken out as an experiment, was 23.4 MB
without its music, and music does not get smaller.

### Larger than with 1.14.1, but quicker

The same game, bundled with both versions: archive 248 instead of 216 MB, download 167 instead of 156 MB (ZIP level 9), ready to race after 5.9 instead of 7.3 seconds
(Frostfire Run, Vulkan on an RTX 5070, three runs each, files already in memory; drawn by the processor with OpenGL 4.3 instead of 6.3). Bob prepares the geometry at build time. Packing without LZ4 makes the download larger (192 MB) and nothing quicker:
leave the compression as it is.

## Traps of the archive manifest

| What happens | What to do |
| --- | --- |
| A file that the game needs only behind a collection proxy counts as "not needed at the start". If a package selects it too, it is **moved** there. Tried with the real game and one track: 985 files gone from the base (drivers, karts, wheels, sounds, race display), Iron Chorus did not start. Bob: exit 0, no warning. The editor shows it only to somebody who looks. | Last rule of every package: `REMOVE` path `/game/app/app[.]collection`. It takes away everything the game reaches, through the proxies as well. Then check with `missing_from_base()` in `tools/dlc_prototype.py` |
| `/worlds/x/.*` also selects the source pictures, each becomes a second texture | Select the collection of the world and its description, nothing else |
| A rule without a match is only a warning by default | `no_match: ERROR`, then Bob stops |
| A world in the base that no proxy refers to is in neither part | Bob stops: "absent from the base and all packages" |
| `build` alone and the editor never leave anything out | Test with a bundle and `--all-packages`; without that option the bundle is complete |
| *Exclude* of a proxy no longer decides what goes into a package | It is still needed for `collectionproxy.set_collection()` |

The old way with `liveupdate.settings` is deprecated, and publishing to Amazon S3 was removed from the editor. The game never used either.

## What the engine notices, and what it does not

| Package | Engine alone (`liveupdate.add_mount`) | With our check |
| --- | --- | --- |
| missing, cut off, not a ZIP | refuses it | "missing" or "damaged" |
| one changed byte (60 random places) | refuses 10, mounts 50; of these 40 worlds do not load, 10 run. Never a crash | "damaged" |
| made with Defold 1.14.1 | **mounts it**, although the manual promises a version check; same with the release engine | "incompatible" |
| made for another state of the game | mounts it, the world does not load | "incompatible" |
| contains files of the game | **its copy wins over the game**, and Lua loaded from it stays after unmounting | prevented by the second rule |
| world already running, package unmounted | goes on | the game unloads first |

- `collectionproxy.load()` answers a missing world with `proxy_error`. The older messages `load` and `async_load`, which the game uses, answer nothing: a race on a missing track waits
  for ever and fills the log with errors. That cannot happen today, because nothing can be missing.
- Mounts last for one session. After a restart the game has to check and mount again.
- The engine has no `crypt` and no `ffi`, and `hash()` stops at the first zero byte. The prototype replaces zeros before it calls `hash()`: 16 ms for each MB, so about 2 s for a whole
  world. That belongs spread over several frames or into native code (the game already has an extension of its own). It finds damage; it is **no** protection against cheating.

## Plan for optional worlds

**Layers.** *Start* (menus, settings, saves, loader) and *core* (drivers, karts, wheels, effects, physics, race display) are always in the game, as are worlds 01 to 05. An optional
world holds its tracks, scenery, music, pictures and its description, nothing of the core. Something that several optional worlds share goes into the core, unless it is large.

**Names.** World 01 is `metal`. That id stands in every save and is never renamed; the number is only the order in the menu. Each later world gets such an id once. Package, folder
and mount have the same name as the world. No package and no folder is created before there is a world for it.

**Files.** `packs/<id>.zip` and `packs/<id>.json` beside the game. On macOS nothing may be written into the signed app, so the folder for saves is the second place to look. Not tested yet.

**Label.** `format`, `id`, `version`, `engine` (SHA-1 of the engine), `base_api`, `size`, `pieces` (a checksum for each MB), `tracks`. `base_api` is a number in the game; it goes up when a
shared file that packages rely on is renamed, removed or changes its meaning.

**Versions.** Packages are built in the same run as the game and published with it. A package for another engine or another `base_api` is left out, with a sentence for the player; the game
itself always starts.

**Loading.** Worlds of the game keep a proxy for each track. Optional worlds share one proxy with *Exclude* and `collectionproxy.set_collection()`, so an installed game can show a world it
did not know when it was built, as long as engine and `base_api` fit. Name, tracks and picture come from the description inside the package, not from Lua of the base.

**Limits.** All numbers in `game.project` (models, sounds, collision objects ...) are fixed in the game. An optional world has to fit into them; `./tools/riff-capacity` has to check it
like a track of the game.

**Saves.** Unknown worlds and tracks are kept: championship in progress, career, trophies, unlocked tracks, best times. Saved highlights of a missing world stay as files, but the library
calls them "INCOMPATIBLE / DAMAGED"; that needs a better sentence.

### Before the first optional world

1. `game/app/loader.lua`: `collectionproxy.load()`, and a way back to the menu on `proxy_error`.
2. `game/content/catalog.lua` and the generated `registry.lua`: accept the description of a mounted package. Today every track module is a fixed part of the base.
3. Take over `packs.lua` from the prototype, with the checksums in native code.
4. Release tools: build, label and test the packages; `missing_from_base()` as a gate; packages in `riff-capacity`.
5. Words in the menu for "not installed", "damaged", "does not fit this version", and for highlights.
6. Tests on Windows and macOS, and with the shop that delivers the files.

Shop, ownership, server and download are deliberately not part of this. **For the owner to decide later:** whether optional worlds are sold, given away or delivered as part of an update.

## Repeat it

```
python3 tools/dlc_prototype.py WORKDIR --shots                  # no network, hidden, about half a minute
python3 tools/dlc_prototype.py WORKDIR --release                # the same with the engine players get
python3 tools/dlc_prototype.py WORKDIR --fuzz 60                # and 60 packages with one random byte changed, a good minute
```

That makes 22 cases. The 23rd, a package written by an older Defold, needs such a file: `--older FILE`.

Manuals: [archive manifests](https://defold.com/manuals/archive-manifest/), [mounting](https://defold.com/manuals/live-update-scripting/),
[liveupdate](https://defold.com/ref/liveupdate-lua/), [collection proxies](https://defold.com/manuals/collection-proxy/).
