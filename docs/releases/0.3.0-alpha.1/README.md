# Release 0.3.0-alpha.1

Published on 2026-12-30 at https://brimframe.itch.io/riffcharged-racing, the first build under the name Riffcharged Racing.

| Channel | Package | SHA-256 of the ZIP | itch.io build |
|---|---|---|---|
| `windows` | `RiffchargedRacing-Alpha-v0.3.0-alpha.1-beta-Windows-x86_64.zip` | `db3fdce5ddc570951efc61230761a3891124ed7c08fd04e7669b9b51991325fa` | #2977321 |
| `linux` | `RiffchargedRacing-Alpha-v0.3.0-alpha.1-beta-Linux-x86_64.zip` | `465d574ed232a2b128acc06050966693ebb25b671b3553c5974aeef6107acc86` | #2977334 |
| `macos-arm64` | `RiffchargedRacing-Alpha-v0.3.0-alpha.1-beta-macOS-AppleSilicon.zip` | `bb305bf531eb18589bf3fab1cd21ff568b996a03e8774e0d3c8cdd8c13e2009f` | #2977345 |
| `macos-intel` | `RiffchargedRacing-Alpha-v0.3.0-alpha.1-beta-macOS-Intel.zip` | `100597ef6089d0c7ec0fea06f55dbc323c6f2d7f1626eeec0bd96b90a9575154` | #2977359 |

- **Commit:** `d3caa61a29afa3927fdc49a54b17726d1c4e68f0`, build id `0.3.0-alpha.1-beta-d3caa61-11415ceb8ecb`, all four from the same clean clone. Full validation passed there (1,928 Python tests).
- **Approval:** the owner, 2026-12-30, recorded in the [release gate](../alpha/release-gate.md). No rehearsal: the test page does not exist.
- **Files:** [rc-manifest.json](rc-manifest.json) (every file with its hash, `frozen`), [SHA256SUMS.txt](SHA256SUMS.txt), [push-log.txt](push-log.txt), [audio-runtime-asset-list.csv](audio-runtime-asset-list.csv) (rights of the 136 sounds in this build).

## Checked after the upload

- All four channels were downloaded again with `butler fetch` and compared file by file with the manifest: PASS (59, 105, 59 and 59 files).
- The downloaded Linux build starts and reaches the main menu with an empty profile.
- itch.io's version query answers `0.3.0-alpha.1` on all four channels under the new address. The page is public.
- Licence audit of the Linux and Windows bundles: no text is missing; the macOS bundles hold the same licence folder.

## Not checked

- Windows and both macOS builds have never been started. The macOS apps are not signed.
- Installing and updating with the itch app, and the manual ZIP download from the page.

## Open on the page (owner, itch.io dashboard)

- The downloads are still called `riff-racers-windows.zip` and so on: itch.io kept the file names of the old uploads.
- The published 0.1.0 and 0.2.0 builds show no update notice, because itch.io no longer answers their query under the old address. A devlog has to tell those players.

Text for the devlog:

> **Riff Racers is now Riffcharged Racing, and 0.3.0-alpha.1 is out.**
>
> All five tracks were rebuilt: each has at least two shortcuts, two jumps and four hazards of its own, twelve pit bays, a concert stage and fuller stands. AI karts handle rain much better, and the game runs faster than before.
>
> Your saves stay valid. If you play an older version, please download this one by hand: older builds cannot tell you about it.
>
> Windows, Linux and macOS (Intel and Apple Silicon). The Windows and macOS builds have not been started by us yet, and the macOS app is not signed: on first start use System Settings, Privacy & Security, Open Anyway. Please tell us how it runs.

## Way back

A channel cannot be set back on itch.io. Unpack the ZIP of the last good build and push it under a new, higher version number with a new approval. The save format is unchanged since 0.1.0-alpha.1 (schema 5).
