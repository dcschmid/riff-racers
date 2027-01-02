# Saves, JSON and local builds with Defold 1.14.2 (Sprint 6.5, package 6.5.19, 2027-01-01)

**Saves of the old version open unchanged, and the old version opens saves of the new one.** No format, no path and no schema number was changed (`SAVE_VERSION` stays 5).
Checked on Linux; Windows and macOS are not tested.

## What the game stores

| File | Written with | Read by |
| --- | --- | --- |
| `riff_racers/preferences`, `.backup`, `.migration-backup` | `sys.save` | `game/core/progression/` |
| `riff_racers/preferences.damaged-<time>`, `.kept-<time>` | copied or renamed, never read again | only the player |
| `riff_racers/renderer-attempt` | `sys.save`, exists only while another graphics interface is tried | `game/core/preferences/renderer.lua` |
| `riff-racers/rewind-v1-<1..8>.json` (with a hyphen) | JSON with a checksum, `.tmp` and rename | `game/core/rewind/storage.lua` |

JSON is used for the highlights, for the answer of the update check and for development output. Nothing else of the player is JSON. Everything about schema, recovery and protection:
[save-compat.md](../../releases/alpha/save-compat.md).

## What changed in the engine

- **`sys.save` and `sys.load`: nothing.** The two source files behind them (`script_sys.cpp`, `script_table.cpp`) are the same in both versions.
- **JSON: written anew.** LuaCJSON is gone, Defold has its own code now. It behaves the same in everything we tried, and it is quicker: a full highlight file (2 MB) is written in 32
  instead of 121 ms and read in 15 instead of 40 ms. Only the wording of error messages may differ; the game does not look at it.

Both versions alike, good to know: numbers are written with 14 digits; `null` disappears from a table unless `decode_null_as_userdata` is set; an empty table becomes `{}`, also where a
list was meant; a list with large gaps is refused; the order of names is different in every run. So **compare contents, never bytes**.

## How it was checked

| Check | Result |
| --- | --- |
| 158 recorded cases of 1.14.1 (null, lists, Unicode, numbers, broken input, 400 random trees through JSON and through `sys.save`) | 158 the same |
| Files written by the other version, 20 JSON and 20 saves, in both directions | all as written |
| Saves of schema 1 to 5, newer, invalid, damaged | read alike by both |
| `tools/release/save_scenarios.py`: first start, upgrades, damage, no write permission, killed while writing, new profile, published 0.3.2-alpha (1.14.1) and back | all pass |

```
python3 tools/data_formats.py WORKDIR             # the pinned engine against the recorded results of 1.14.1, ten seconds; repeat it with every new Defold version
python3 tools/release/save_scenarios.py --jobs 5 --bundle <unpacked release>        # six minutes, hidden; own profile folders, never yours
```

## Going back to the old version

- A player who goes back to 0.3.2-alpha keeps everything. Only the choice of the graphics interface is unknown there; it is ignored and is gone after the next saving.
- The **current game does not run with Defold 1.14.1** any more: the head gestures (package 6.5.14) need `model.animation_layer`. Going back means going back with the code as well, as the
  rollback runbook of the sprint describes.
- Highlights: one recorded with each engine was played by the other. But a recording belongs to one `GAME_VERSION` and one state of the track; another game version does not offer it, with
  or without a new engine. That is intended.
- Before any experiment: copy the folder `riff_racers`. `preferences.backup` is the copy of the last successful saving; copying it over `preferences` brings everything back.

## Building on this computer

Everything is local and by hand. No GitHub Actions, no upload.

| Purpose | Command | What you get |
| --- | --- | --- |
| Play and test | `./tools/defold build` or `run` | `build/default`: **single compiled files, no archive.** Only for the engine in `build/engines`, cannot be given away |
| Check everything | `./tools/validate` | nothing is built |
| A version to give away | `./scripts/build-release.sh <version> beta linux --distribution itch --rc 1` | `dist/beta/<version>/`: compiled first, then packed (`game.arcd`, `game.arci`, `game.dmanifest`), ZIP, checksums, reports |

1. **Compiling is not packing.** Since 1.14.2 `build` only compiles and ignores `--archive`; `bundle` packs. Our release build calls `resolve build bundle` in one go, and
   `inspect_bundle` refuses a package without the archive files. Bob 1.14.2 comes from `tools/defold-version.json` and is checked by its SHA-256.
2. **An archive in `build/default` hides the new build.** `./tools/defold build` removes it; a build through the MCP or the editor does not.
3. **Never build a version again whose published files lie in `dist/`**: the folder is emptied first. Use a copy of the repository:

   ```
   git clone ~/dev/github/riff-racers /some/where/else && cd /some/where/else
   mkdir -p .cache && cp -r ~/dev/github/riff-racers/.cache/defold ~/dev/github/riff-racers/.cache/ui-qa .cache/       # Bob and the test tools, otherwise they are downloaded
   ./scripts/build-release.sh <version> beta linux --distribution itch --rc 1
   ```

4. The first build of a copy sends the window extension (`native/riff_window`) to Defold's build service. Nothing else leaves the computer.
5. What the release build runs for Linux (`<data>` = `build/releases/<channel>-<version>/linux`):

   ```
   java -jar .cache/defold/bob.jar --platform x86_64-linux --variant release --binary-output <data>/engine --settings build/version.settings --settings <data>/release.settings \
        --output <data>/data --build-report-json <report> --build-report-html <report> --bundle-output <temporary folder> resolve build bundle
   ```

   and once more for the OpenGL engine beside it, with `--settings tools/graphics-opengl.settings`, own folders (`opengl-engine`, `opengl-data`) and only `resolve build`.

6. Afterwards: `cd dist/beta/<version> && sha256sum -c checksums/SHA256SUMS.txt`, unpack the ZIP somewhere else and start it once. Checked this way on 2027-01-01: 13,469 files in the package,
   nothing missing, 174 MB as a ZIP.
7. Details, Windows and the list before a release: [releases.md](../../releases.md).

**Where the game looks for its files.** The packed game finds them from any folder, over a linked folder and in a path with a space or an umlaut, both through `riffcharged-racing` and when
the engine is started directly. Only a link to the **engine file itself** does not start, in 1.14.1 as well: link the folder instead. The start script stays the right way, as it brings the
libraries along. Saves never depend on the folder.

Bob's `--experimental-path-minification` is **not used**. It shortens the names inside the archive, and our tools compare names (`tools/defold_output.py`, license check).
