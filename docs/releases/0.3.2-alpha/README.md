# Release 0.3.2-alpha

Published on 2026-12-31 at https://brimframe.itch.io/riffcharged-racing: new track pictures in the menus. Everything else is the same as in [0.3.1-alpha.1](../0.3.1-alpha.1/README.md).

| Channel | Package | SHA-256 of the ZIP | itch.io build |
|---|---|---|---|
| `windows` | `RiffchargedRacing-Alpha-v0.3.2-alpha-beta-Windows-x86_64.zip` | `b0588fa3666fc4d82104644d89f95c2f6aca39776cb2fc2db3591efca78847d3` | #2997329 |
| `linux` | `RiffchargedRacing-Alpha-v0.3.2-alpha-beta-Linux-x86_64.zip` | `84ebb62ab88862032a2d5f1c38a3d49e7c49a9d36b20280fb37a6f3c416a41b6` | #2997331 |
| `macos-arm64` | `RiffchargedRacing-Alpha-v0.3.2-alpha-beta-macOS-AppleSilicon.zip` | `2329d1155d3f27e9271d07bfb58955122652b104a39b61da3559a55e7ef84c22` | #2997340 |
| `macos-intel` | `RiffchargedRacing-Alpha-v0.3.2-alpha-beta-macOS-Intel.zip` | `dcaadcc4e8f7f629614758bd103c0e651e5cf3ee91bb34e713e431fdf07be0a3` | #2997349 |

- **Commit:** `2ae01a18b679fa35675ac45b633345657da03c43` (merge of pull request #9), signed tag `v0.3.2-alpha`, build id `0.3.2-alpha-beta-2ae01a1-6d35898c097e`, all four from the same clean clone. Full validation passed there (1,929 Python tests, all Lua modules).
- **GitHub:** https://github.com/dcschmid/riff-racers/releases/tag/v0.3.2-alpha (pre-release with the four ZIPs, checksums and manifest).
- **Approval:** the owner, 2026-12-31, recorded in the [release gate](../alpha/release-gate.md). No rehearsal: the test page does not exist.
- **Version number:** without a number after `alpha`, as the owner ordered it. By the SemVer rules it is newer than `0.3.1-alpha.1` and older than a later `0.3.2-alpha.1`.
- **Files:** [rc-manifest.json](rc-manifest.json) (every file with its hash, `frozen`), [SHA256SUMS.txt](SHA256SUMS.txt), [push-log.txt](push-log.txt), [audio-runtime-asset-list.csv](audio-runtime-asset-list.csv) (rights of the 136 sounds, the same as in 0.3.1-alpha.1).

## Checked before the upload

- The Linux package, unpacked into a folder with a space in its path, starts with an empty profile and reaches a running race on Iron Chorus. Menu, race setup and loading screen show the new picture.
- A save written by the published 0.3.1-alpha.1 opens, and a changed volume stays.
- Licence audit of the Linux and Windows bundles: no text is missing. No local path, no private address and no key in any of the four bundles; the asset registry names the GitHub address of the project's own sound tool, as before.

## Checked after the upload

- All four channels were downloaded again with `butler fetch` and compared file by file with the manifest: PASS (59, 105, 59 and 59 files).
- itch.io's version query answers `0.3.2-alpha` on all four channels. The page is public.
- The published Linux build of 0.3.1-alpha.1 shows "UPDATE AVAILABLE, 0.3.2-alpha is out" in its main menu, so the version number without a trailing number is understood.

## Not checked

- Windows and both macOS builds have never been started. The macOS apps are not signed.
- Installing and updating with the itch app, and the manual ZIP download from the page.
- No new twelve-kart races and no new frame rate measurement: nothing in driving, tracks or rendering has changed since 0.3.1-alpha.1.

## Known

- The label BACK TO TRACK SELECT on the loading screen is wider than its button. It has been like this in earlier versions.
- The open defects of 0.3.0-alpha.1 still apply ([release gate of Sprint 6](../../engineering/track-engineering-sprint-6/release-gate.md)).

Text for the devlog:

> **0.3.2-alpha is out: new track pictures.**
>
> A small update. The track pictures in the menus now show the twelve new drivers and karts, and Cathedral Circuit, Thunderforge and Frostfire Run finally appear as they look since their rebuild. All five were taken in the game itself.
>
> Everything else is the same as in 0.3.1-alpha.1. Your saves stay valid. Riff Rewind recordings from earlier versions cannot be watched in this one.
>
> Windows, Linux and macOS (Intel and Apple Silicon). The Windows and macOS builds have not been started by us yet, and the macOS app is not signed: on first start use System Settings, Privacy & Security, Open Anyway. Please tell us how it runs.

## Way back

A channel cannot be set back on itch.io. Unpack the ZIP of the last good build and push it under a new, higher version number with a new approval. The save format is still schema 5, the same as in 0.3.1-alpha.1.
