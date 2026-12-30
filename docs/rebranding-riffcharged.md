# Riff Racers is now Riffcharged Racing

Decided by the owner in December 2026; in the game since `0.3.0-alpha.1`.

| | |
|---|---|
| Public name | **Riffcharged Racing** (titles in capitals: `RIFFCHARGED RACING`) |
| Short name | **Riffcharged** (the start gantries of Razorline Riot and Cathedral Circuit, the main stage of Iron Chorus, the airship, the question QUIT RIFFCHARGED?) |
| Address part | `riffcharged-racing` |
| File names of builds | `RiffchargedRacing-Alpha-v<version>-beta-<platform>.zip`, folder `RiffchargedRacing/`, `RiffchargedRacing.exe`, `./riffcharged-racing`, `RIFFCHARGED RACING.app` |
| Studio, tagline | BrimFrame, unchanged; "Fueled by Music. Driven by Speed." |
| **Riff Rewind** | keeps its name |
| Page | https://brimframe.itch.io/riffcharged-racing (public; the old address forwards to it) |

Logo and icon: [licence record](../assets/licenses/RIFFCHARGED-LOGO.txt), [ASSETS.md](../assets/licenses/ASSETS.md) ("Official title logo", "Game icon").

## Names that stay, and why

| Name | Where | Why |
|---|---|---|
| `riff_racers` | save folder (`sys.get_save_file`), log folder on Linux | Players' careers, championships, settings and best times lie there. The folder does not depend on the title; `tests/save_compat.lua` and `tests/test_releases.py` pin it. No migration is needed. |
| `riff-racers` | folder of the Riff Rewind recordings | The same. |
| `brimframe.riffracers` | macOS bundle identifier | macOS knows the app by it. |
| `game: "Riff Racers"` in `release.json`, `RiffRacers/`, `RiffRacersLauncher`, the signing domain | contract of the standalone launcher (`launcher/`) | Machine-readable, not in the itch.io downloads. The launcher does **not** accept the new folder and file names; it already did not accept the names of the alphas. Adapt it before it is ever shipped. |
| `riff_racers.*`, `RIFF_*`, skill names, repository, branch and remote | automation, logs, tools | Internal. |
| `RIFFRACERS…`, `RiffRacers…` in `packaging.PROGRAMS` | upload and download checks | A way back to `0.1.0-alpha.1` or `0.2.0-alpha.1` needs the old file names. |
| "Riff Racers" in dated reports, devlogs, older changelog entries and `docs/releases/alpha/` | documents | They describe what was released under that name. |
| Kart "Riff Runner", song and driver names | content | Not the name of the game. |

## Update check

The query and the page address come from `tools/release/itch-targets.json` (`brimframe/riffcharged-racing`). Asked on 2026-12-30: itch.io's version
query knows `0.2.0-alpha.1` on all four channels under the new address and answers "invalid game" under the old one. The two published alphas therefore no
longer show an update notice (they stay silent, as after any failed request; their link to the page is still forwarded). That cannot be changed from here:
announce the next build on the page and in a devlog.

The upload ledger is kept per project address: the entries of the old address do not count for the new one, so the script would not notice a second
upload of `0.1.0-alpha.1` or `0.2.0-alpha.1` with other content.

## Text for the page and the download

> **Riffcharged Racing** was called Riff Racers before. Your saves stay valid: the game still reads the same folder.
>
> **Linux:** extract the ZIP completely, open a terminal in the folder `RiffchargedRacing` and run `./riffcharged-racing`. If you had a menu entry, run `./install-desktop-entry` once more; it replaces the old one.
> **Windows:** extract the ZIP completely and start `RiffchargedRacing.exe`. A shortcut to `RiffRacers.exe` has to be made again.
> **macOS:** open `RIFFCHARGED RACING.app` (see `README.txt` in the download).

## Checked on 2026-12-30

Full validation (1,928 Python tests, all content and Lua checks), build and smoke test pass. Seen in the running game: intro, title, main menu, quit question,
credits, track select, update card, both start gantries and the main stage of Iron Chorus. The window title and class are `RIFFCHARGED RACING`.

Trial packages of all four platforms were built from a throwaway copy (`+rc.1`; its commit is not in this repository, so they are not for release).
The published Linux build `0.2.0-alpha.1` wrote a profile, the new Linux package started on it without changing a byte, and this source reads its settings.
Not started, for lack of the systems: the Windows package and both macOS apps.
