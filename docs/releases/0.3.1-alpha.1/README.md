# Release 0.3.1-alpha.1

Published on 2026-12-30 at https://brimframe.itch.io/riffcharged-racing: twelve new drivers and karts ([forma-racers.md](../../forma-racers.md)).

| Channel | Package | SHA-256 of the ZIP | itch.io build |
|---|---|---|---|
| `windows` | `RiffchargedRacing-Alpha-v0.3.1-alpha.1-beta-Windows-x86_64.zip` | `87db05d2a1edbe37e7f7f7a9b680bf17311f58e1b4d25511d62c3298b79f864d` | #2988108 |
| `linux` | `RiffchargedRacing-Alpha-v0.3.1-alpha.1-beta-Linux-x86_64.zip` | `38a9bbc777c68fda780c7f9b4ab9b106873138a46467cf5d9d4863b3154ef09b` | #2988115 |
| `macos-arm64` | `RiffchargedRacing-Alpha-v0.3.1-alpha.1-beta-macOS-AppleSilicon.zip` | `3f4b990ee9b9296523726a6e0d9b45a6153069802d8bab642bc0ac07284ee93d` | #2988130 |
| `macos-intel` | `RiffchargedRacing-Alpha-v0.3.1-alpha.1-beta-macOS-Intel.zip` | `74ef744c262ea423f582d5aa5a6c013a195d9f7e51992aae6ebd7ebfda6f9c9d` | #2988141 |

- **Commit:** `e2f32f25ff988e2bdd6aee86bae55dedf7ca88bd` (merge of pull request #8), signed tag `v0.3.1-alpha.1`, build id `0.3.1-alpha.1-beta-e2f32f2-8194eabc7b13`, all four from the same clean clone. Full validation passed there (191 Lua modules, 1,929 Python tests).
- **GitHub:** https://github.com/dcschmid/riff-racers/releases/tag/v0.3.1-alpha.1 (pre-release with the four ZIPs, checksums and manifest).
- **Approval:** the owner, 2026-12-30, recorded in the [release gate](../alpha/release-gate.md). No rehearsal: the test page does not exist.
- **Files:** [rc-manifest.json](rc-manifest.json) (every file with its hash, `frozen`), [SHA256SUMS.txt](SHA256SUMS.txt), [push-log.txt](push-log.txt), [audio-runtime-asset-list.csv](audio-runtime-asset-list.csv) (rights of the 136 sounds, the same as in 0.3.0-alpha.1).

## Checked before the upload

- The Linux package, unpacked into a folder with a space in its path, starts with an empty profile and reaches the starting grid of a race.
- A save written by the published 0.3.0-alpha.1 opens: Kira Pulse and the Pulse Kart become Daniel Stormforge and The Iron Valkyrie, and a changed volume stays.
- Licence audit of the Linux and Windows bundles: no text is missing. No local path, no private address and no key in any of the four bundles; the asset registry names the GitHub address of the project's own sound tool, as before.

## Checked after the upload

- All four channels were downloaded again with `butler fetch` and compared file by file with the manifest: PASS (59, 105, 59 and 59 files).
- itch.io's version query answers `0.3.1-alpha.1` on all four channels. The page is public.
- The published Linux build of 0.3.0-alpha.1 shows "UPDATE AVAILABLE, 0.3.1-alpha.1 is out" in its main menu. This is the first time the notice was seen with a real newer version.

## Not checked

- Windows and both macOS builds have never been started. The macOS apps are not signed.
- Installing and updating with the itch app, and the manual ZIP download from the page.

## Known

- Track pictures in the menus still show the former karts; those of Cathedral Circuit, Thunderforge and Frostfire Run also show the tracks before their rebuild.
- The open defects of 0.3.0-alpha.1 still apply ([release gate of Sprint 6](../../engineering/track-engineering-sprint-6/release-gate.md)).

Text for the devlog:

> **0.3.1-alpha.1 is out: twelve new drivers, twelve new karts.**
>
> The whole grid is new. All twelve drivers have moving faces and animations that follow the race: they steer, drift, brace for a jump, take a hit, celebrate and lose. Each one drives a kart of their own.
>
> There is also a new name on the grid: Daniel Stormforge in The Iron Valkyrie takes over from Kira Pulse and the Pulse Kart. Your saves stay valid, and progress in that slot carries over. Riff Rewind recordings from earlier versions cannot be watched in this one.
>
> Windows, Linux and macOS (Intel and Apple Silicon). The Windows and macOS builds have not been started by us yet, and the macOS app is not signed: on first start use System Settings, Privacy & Security, Open Anyway. Please tell us how it runs.

## Way back

A channel cannot be set back on itch.io. Unpack the ZIP of the last good build and push it under a new, higher version number with a new approval. The save format is still schema 5, but 0.3.0-alpha.1 does not know the ids of the new pair in slot 2; opening a newer save in it has not been tested.
