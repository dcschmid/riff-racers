# Extensions and dependencies with Defold 1.14.2 (Sprint 6.5, package 6.5.04, 2026-12-31)

The game has **no library dependency** in `game.project` and **one native extension**, our own `riff_window`. Everything else below is a development aid
and never part of a build for players.

## What is there

| Item | Pin and source | In the game? | With 1.14.2 |
| --- | --- | --- | --- |
| `riff_window` (`native/riff_window`), window manager fullscreen on Linux | own code | yes, a stub on Windows and macOS | works unchanged; declaration renewed (below) |
| App manifests `desktop`, `opengl` (`game/render`) | own files | yes | `opengl` fixed in 6.5.03; Windows contexts open (6.5.06) |
| Automation Bridge | 2.6.0, archive SHA-256 in `tools/automation-bridge.json`, no licence declared | no, `--bridge` builds only | works unchanged |
| DefTest | 2.9.0, MIT, archive SHA-256 in `tools/qa_lib/deftest.json` | no, own test collection | works unchanged |
| Defold MCP | v1.0.2, MIT, outside the repository | no | build, run, engine info, hot reload, stop work |
| Editor scripts and plugins | none | – | – |
| Bundled runtime libraries (OpenAL Soft and others for Linux, Vulkan loader for Windows) | `tools/release/runtime-lock.json`, URL and SHA-256 each | release packages | pins unchanged, not touched by the engine change |
| Launcher (Rust) | `launcher/Cargo.lock` | separate program | does not use the Defold SDK |

All pins are tags or files with a checksum, no branches. Nothing was updated and nothing new was added.

## Status by platform

| `riff_window` | Build | Run |
| --- | --- | --- |
| Linux x86_64, Vulkan + OpenGL engine | PASS, debug and release | PASS: under KWin (nested, Xwayland), without a window manager, without access to the X server |
| Linux x86_64, OpenGL rescue engine | PASS | PASS under KWin |
| Windows x86_64 | PASS, debug and release, on the build server | NOT_RUN, no machine |
| macOS Intel and Apple Silicon | PASS, debug and release, on the build server | NOT_RUN, no machine |

## The one change

1.14.2 marks `DM_DECLARE_EXTENSION` with eight arguments as deprecated. It still works, on all four platforms the only message was a compiler warning.
`riff_window` now uses the form with three arguments and a `Register` function that sets `Initialize` and `Finalize`. Every answer of its three functions
is the same before and after, including the error paths. This form needs Defold 1.14.2: going back to 1.14.1 means reverting this commit as well.

What is left comes from Defold: two unused-field warnings in its vector maths header (Windows) and one about duplicate libraries (macOS).

## Good to know

- **Build server:** Bob compiles the extension on Defold's public build server, for every engine, also for local releases. The sources of the extension and
  the app manifest are uploaded; it needs a network connection, no key, and costs nothing.
- **Extension events** (new in 1.14.2), gamepad and physics hooks: not used by us.
- **Network and certificates:** the game makes one HTTPS request per start, the update notice (`game/core/update_check.lua`, itch.io builds with the option on).
  The HTTP client of the engine changed in 1.14.2, so 14 cases were sent through both engines (good answer, chunked, 302, 404, 429, 500, HTML, empty, too slow,
  refused, unknown host, foreign certificate, no TLS, the real itch.io address): same status, same length, same 5 s limit.
  Neither version checks the server certificate, because `network.ssl_certificates` is not set. The game only compares a version number and opens a fixed
  page, so a faked answer can show a wrong notice and nothing more. Setting it would change `game.project` and needs the owner's word.
- **Working directory:** the extension reads no files. The Linux launcher finds the engine through its own path.
- `riff_window.is_fullscreen` asked directly after `set_fullscreen` can still give the old state: the window manager answers later. The game asks again after 0.3 s.
- The Linux engine must link `libX11.so.6` dynamically for this extension. The 1.14.2 engine does (`ldd`).
