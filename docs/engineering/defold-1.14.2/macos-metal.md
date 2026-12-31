# macOS with Defold 1.14.2: Metal and OpenGL (Sprint 6.5, package 6.5.07, 2026-12-31)

**Never started on a Mac.** There was none. Everything below comes from the built apps, from the source of the engine and of LuaJIT at the pinned
version, and from tests on Linux. A finished cross build does not prove that the game runs. **No new macOS release before the test in the last section.**

## What is built

| | Apple Silicon | Intel |
| --- | --- | --- |
| Bob platform | `arm64-macos` | `x86_64-macos` |
| Program file | Mach-O arm64, no universal file | Mach-O x86_64, no universal file |
| Oldest macOS (program file and `Info.plist`) | 12.0 | 12.0 |
| Graphics | Metal, OpenGL | Metal, OpenGL |
| Signature | ad hoc from the linker, 1567 of 1567 pages intact; the app itself is not sealed | none |
| Notarized by Apple | no | no |
| Shaders | all 22 programs as Metal 2.2 and as GLSL 330 | same |
| Textures | same formats as on Linux; the Metal code offers them when the graphics unit does | same |
| Native launch, race, exit | **BLOCKED, no Mac** | **BLOCKED, no Mac** |

The engine takes Metal first and changes to OpenGL by itself if Metal does not start. `game/render/desktop.appmanifest` names both; Metal is a default
of 1.14.2 and only repeated there, **OpenGL would be lost without the entry** (as happened on Windows). `tools/release/stage_macos.py` refuses an app
that lacks one of the two. Players choose in SETTINGS > GRAPHICS > RENDERER ([graphics-backends.md](../../graphics-backends.md)).

macOS warns before the first start because the app is not signed with an Apple developer account and not notarized. Whether the unsealed Apple Silicon
app can be opened at all after a download is not known; that is the first question of the test. Paid signing is not planned.

## Building on Linux

```
python3 -c "import sys; sys.path.insert(0, 'tools'); from pathlib import Path; from release import versioning
versioning.settings(Path('build/macos.settings'), 'beta', 'macos-arm64', distribution='itch')"
java -jar .cache/defold/bob.jar --platform arm64-macos --architectures arm64-macos --variant release \
  --settings build/macos.settings --bundle-output <folder outside build/> resolve build bundle
python3 tools/release/stage_macos.py --arch arm64 --app "<folder>/RIFFCHARGED RACING.app" --release dist/beta/<version>
```

For Intel use `macos-intel`, `x86_64-macos` and `--arch intel`. Work in a clean copy of the repository, never in the project: Bob writes into `build/`,
and `--binary-output` cannot be used for macOS (Bob then misses its own `Info.plist`). `versioning.settings` writes the processor since 6.5.07; before, every Apple Silicon
build was edited by hand, and a wrong value picks the wrong channel for the update notice.

## Apple processors: LuaJIT may compile without end

[Defold #14186](https://github.com/defold/defold/issues/14186), open, reported 2026-12-27 for 1.14.0 and 1.14.2: LuaJIT takes the memory for its machine
code in pieces of 64 KiB that must lie close together. macOS often refuses the place for the next piece; LuaJIT then throws everything away and compiles
it again, for the whole run. It depends on the start (2 of 6 with a window in the report). LuaJIT fixed it in October 2026, 1.14.2 does not have the fix
([#13945](https://github.com/defold/defold/pull/13945) is open). Our published Mac versions up to 0.3.2-alpha have no protection.

A race of ours needs 7000 compiled pieces with 10 MiB, the example in the report 340 with 0.6 MiB. `game/core/lua_vm.lua` therefore asks for one piece
of 32 MiB on Macs with an Apple processor, and only there. The 8 MiB suggested in the report would run full after about 45 seconds of a race.
32 MiB hold a whole session between two clean-ups (`docs/performance.md`).

Tested on Linux with the LuaJIT version of the engine (3e223cb8, without Defold's own patch), an ARM jump range and a system that refuses every place (LuaJIT's own test switch), on
a twelve-kart race of our code:

| | CPU time | compiled | thrown away |
| --- | --- | --- | --- |
| x86, 40 s race, 64 KiB pieces | 16.1 s | 188,722 | 3,532 times |
| x86, 40 s race, with `lua_vm.lua` as on a Mac | 1.3 s | 2,508 | never |
| ARM code in an emulator, 8 s race, 64 KiB pieces | 61.1 s | 30,349 | 495 times |
| ARM code in an emulator, 8 s race, 32 MiB | 8.6 s | 1,357 | never |

The large piece costs nothing we could measure: in the real game on Linux (Iron Chorus, twelve karts, no frame limit, two pairs of runs) 130 against 127 fps on average with the same
processor time; equal runs differ by up to 11 %. Mac hardware may behave differently; the report saw 200 turn into 248 fps with 8 MiB.
This is a model of the reported situation, not a run on a Mac. Remove the setting when the engine has the newer LuaJIT.

## Known defects of 1.14.2 on macOS

| Report | State on 2026-12-31 | For us |
| --- | --- | --- |
| [#14027](https://github.com/defold/defold/issues/14027) crash when the Mac wakes up while sound is playing | open | **concerns us**, music plays almost always; nothing we can do in the game |
| [#14186](https://github.com/defold/defold/issues/14186) LuaJIT on Apple processors | open | see above |
| [#14120](https://github.com/defold/defold/issues/14120) every HTTPS request fails if `network.ssl_certificates` is set | fixed 2026-12-28, after 1.14.2 | not set today. Setting it (open decision about the update notice) would switch the notice off on Macs until the fix is in |
| [#12115](https://github.com/defold/defold/issues/12115) first sound about one second late | open | possible at the title screen |
| [#9840](https://github.com/defold/defold/issues/9840) V-Sync has no effect with OpenGL | open | only for players who choose OPENGL |
| #13603 textures lose their picture between frames, #13630, #13458, #13648 (Metal) | fixed before 1.14.2 | shadow and tyre-mark maps rely on the first one |

Storage buffers and compute shaders are not used. Shadow maps are plain (one sample) and readable, the scene target has four samples and no readable
depth: both are combinations the Metal code supports.

## Not known without a Mac

- Whether the picture is drawn in Retina pixels. `display.high_dpi` is off and `Info.plist` has no `NSHighResolutionCapable`; the engine does not pass the setting on
  to the window library. Sharper would also mean up to four times the pixels. Changing it needs the owner's decision (`game.project`).
- Look, speed, sound, controllers, fullscreen, window sizes, the restart after a change of renderer or window mode.
- Where the log goes in the itch app. Started from Finder it is `~/Library/Application Support/RIFFCHARGEDRACING/log.txt` (from the engine's source).

## Test on a real Mac (open)

The test package `MAC_TEST/` of the sprint folder holds both apps and an instruction (about 30 minutes, one Apple Silicon Mac; an Intel Mac counts separately).
Its log carries one extra line every 15 seconds with frame rate, window size and the state of the compiler; that line is not part of the game.
PASS for one kind of Mac needs: it opens the way macOS allows, a full race with Metal without errors, pictures that match the reference, a normal exit, and `emptied=0` in the log.
