# Windows with Defold 1.14.2: DirectX 12, Vulkan, OpenGL (Sprint 6.5, package 6.5.06, 2026-12-31)

**Not tested on a real Windows computer.** There was none. Everything below comes from the program file, from the engine's source and from runs of the
Windows build under Proton on Linux (Proton Experimental 11.0, Radeon 890M and RTX 5070 Laptop). Under Proton DirectX 12 is translated to Vulkan, so
Windows drivers, speed, sound and the real desktop are open. **No new Windows release before the test in the last section has been done.**

## Choice

| Order | Interface | Why |
| --- | --- | --- |
| 1 | DirectX 12 | default of the engine since 1.14.2; no difference to Vulkan seen on the five tracks |
| 2 | Vulkan | taken by the engine itself if DirectX 12 does not start; slow on separate cards until Defold 1.14.3 ([linux-backends.md](linux-backends.md)) |
| 3 | OpenGL | taken by the engine itself if neither starts |

`game/render/desktop.appmanifest` now names OpenGL for Windows. With 1.14.1 it was a default of the engine; 1.14.2 replaced it by DirectX 12, and our
unchanged manifest gave a program without OpenGL. With DirectX 12 and Vulkan both missing that program ended with code 1 and showed nothing. The new one starts.
DirectX 12 must not be named, it comes from the engine. `tools/release/validation.py` refuses a Windows package that lacks one of the three.

Players choose in SETTINGS > GRAPHICS > RENDERER ([graphics-backends.md](../../graphics-backends.md)). For tests, ask for one by name with `--graphics-adapter=dx12`, `vulkan` or `opengl`. Then the engine does not change to another one if it fails.
The restart after a change between window and fullscreen repeats the running interface this way.

## Building on Linux

Bob 1.14.2 translates the Windows shaders with `libdxcompiler.so`. That library installs its own signal handlers over those of Java, and Bob ended with a
segmentation fault as soon as the shaders had to be built (3 of 3 attempts; no `hs_err` file). `tools/defold_build.py` therefore starts Bob for Windows with
`libjsig.so`, the JDK's own library for this case. Without it in the JDK the build prints a warning. Linux, web and Mac builds are unchanged.
Whoever calls Bob by hand needs `LD_PRELOAD=<JDK>/lib/libjsig.so`. No report about this was found in Defold's tracker.

## Known DirectX 12 defects of 1.14.2

| Report | State on 2026-12-31 | Do we use it? |
| --- | --- | --- |
| [#14029](https://github.com/defold/defold/issues/14029) only the first of several colour targets is cleared | fixed after 1.14.2 | no: all our targets have one colour buffer |
| #14036 clear after a compute shader | fixed after 1.14.2 | no compute shaders |
| #14056, #14058 vector fonts, RGBA16F as a texture | fixed after 1.14.2 | no vector fonts; our RGBA16F targets work (scene, 4 samples, checked in the log) |
| #13932, #13993 shaders with textures in both stages | fixed after 1.14.2 | **yes** (`driver_face`, `mika_skinned`), harmless: the textures of the face shader use the same sampler settings (nearest, clamped), so a mix-up changes nothing; driver selection and podium look the same as with Linux Vulkan |
| #14101 text without a sampler named `texture_sampler` | open | text is there in all pictures |
| #13940 depth range of the projection | open | world, shadows and sorting equal to Vulkan |
| #14146 constants of recorded draws | open | nothing seen |
| #14086 no start without `vulkan-1.dll` | open | the release package brings the file |
| #14177 crash on Windows 10 | closed 2026-12-28 | to be watched in the real test |
| Forum, 11 December: shaders with screen coordinates upside down | no example was ever sent | `gl_FragCoord` only feeds the noise in `post.fp`; no flips added |

## What was run (Proton, hidden session, no network)

| Check | DirectX 12 | Vulkan | OpenGL |
| --- | --- | --- | --- |
| Iron Chorus, first 35 to 45 s, Radeon and RTX | PASS | PASS | PASS |
| The other four tracks, rain and snow included, beside Linux Vulkan | PASS | – | – |
| ULTRA (4 samples, HDR) on both cards, PERFORMANCE on the Radeon | PASS | RTX ULTRA | – |
| Driver selection and podium (faces, skeletons, text) on the Radeon, beside Linux Vulkan | PASS | driver selection | – |
| Four window sizes, fullscreen on and off, window switch, minimise and back | PASS | PASS | PASS |
| Restart from window to fullscreen (release build) | PASS, stays on DirectX 12 | – | – |
| DirectX 12 cannot start | – | PASS, chosen by itself | – |
| DirectX 12 and Vulkan cannot start | – | – | PASS, chosen by itself |

## Test on a real Windows computer (open)

1. Unpack the test package into a new folder, start each of the three `.bat` files, drive one race on Iron Chorus and one on Thunderforge (rain) each time.
2. Look at faces, shadows, glow, text, puddles; change the window size; switch fullscreen in the settings; use Alt+Tab and Alt+Enter.
3. Keep `log.txt` after every start; it names the interface and the card. Note Windows version, card and driver version.
4. PASS needs a full race with DirectX 12 without errors, pictures that match the reference, and a smooth race. Otherwise choose Vulkan or OpenGL by the same test.
