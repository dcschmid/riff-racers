# Vulkan and OpenGL on Linux with Defold 1.14.2 (Sprint 6.5, package 6.5.05, 2026-12-31)

**Both interfaces work on both cards. Vulkan is the faster one on the Radeon, but six times slower than OpenGL on the RTX** ([speed](#speed)). The start still prefers
Vulkan everywhere, OpenGL is the fallback, and the separate OpenGL engine stays in the package. The fix comes with Defold 1.14.3.
General background: [graphics-backends.md](../../graphics-backends.md).

## Backend matrix

Framework laptop, Fedora 45, kernel 7.3.8, KDE Plasma (Wayland, game through Xwayland). The device is read from the engine's own log, not from the manifest.

| Card | Interface | Device in the log | Whole race | Other four tracks | Window test |
| --- | --- | --- | --- | --- | --- |
| Radeon 890M (Mesa 26.2.8) | Vulkan | `AMD Radeon 890M Graphics (RADV STRIX1)` | PASS | PASS | PASS |
| Radeon 890M | OpenGL | `AMD Radeon 890M Graphics (radeonsi, strix1, …)` | PASS | PASS | PASS, also with the rescue engine |
| RTX 5070 Laptop (driver 620.85.02) | Vulkan | `NVIDIA GeForce RTX 5070 Laptop GPU` | PASS | PASS | PASS |
| RTX 5070 Laptop | OpenGL | `NVIDIA GeForce RTX 5070 Laptop GPU/PCIe/SSE2` | PASS | PASS | PASS |
| Radeon 780M | – | – | BLOCKED: not in this machine | | |

- **Whole race:** Iron Chorus, 5 karts, 3 laps, debug engine. All four end with the same race time (257.45 s), 85 boosts and 3 jumps.
- **Other four tracks:** the first 45 s, including rain on Thunderforge and snow on Frostfire Run. No engine or script message, the same objects, shadows and textures in the pictures.
- **Window test:** four sizes from 640×360 to 1600×900, fullscreen on and off, three switches to another window and back, minimise and restore. The engine installs its graphics once and never again.

Everything ran in a hidden KWin session with the real cards.

## Which card and interface does a player get?

- Without a wish the engine takes Vulkan and the device the driver lists as usable. On this laptop that is the **Radeon**, with 1.14.1 and 1.14.2 alike.
- The game never forces a card. A player with two cards uses the desktop's own setting ("run with dedicated graphics card").

| Wish | Command |
| --- | --- |
| Interface | `riffcharged-racing --backend=vulkan` or `--backend=opengl` (default `auto`); engine alone: `--graphics-adapter=…` |
| Vulkan on one card (test only) | `VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json`, or `nvidia_icd…` |
| OpenGL on NVIDIA (test only) | `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia` |
| OpenGL on Mesa (test only) | `__GLX_VENDOR_LIBRARY_NAME=mesa` |
| Which device is it? | `grep -e 'Vulkan device selected' -e 'Renderer:' ~/.local/state/riff_racers/startup.*/primary.native/log.txt` |

## When the start fails

Every fault below existed only inside the test process. Release packages, started through their launcher:

| Situation | 0.3.2-alpha (1.14.1) | 1.14.2 |
| --- | --- | --- |
| No Vulkan driver | engine uses OpenGL | the same |
| No Vulkan library | launcher starts the rescue engine | **engine uses OpenGL by itself** |
| Vulkan starts but cannot show a picture | **game ends without a word** | **engine changes to OpenGL by itself** (`Retrying with the next supported adapter`) |
| Vulkan only by software (llvmpipe) | launcher starts the rescue engine | the same |
| `--backend=vulkan` without a driver | engine uses OpenGL | engine ends; launcher starts the rescue engine (**fixed here**) |
| Neither Vulkan nor OpenGL | launcher shows the driver message | the same (**fixed here**) |

**The fix:** 1.14.2 reports failed graphics with new words, and a release engine asked for Vulkan by name ends without any log. The launcher knew neither, so a
player without a working driver saw nothing at all. `tools/linux/riffcharged-racing` now knows `Unable to create the graphics context`, `Failed to install graphics
adapter` and the silent case; `tests/test_graphics.py` holds the exact words. `Failed to open the graphics window` is left out on purpose: the engine may still
succeed after it.

**Why the rescue engine stays (6 MB):** the engine covers a missing driver or library itself now, but it accepts a software renderer without complaint. Only the
launcher notices that and starts OpenGL on the real card.

## Speed

Iron Chorus, 1280×800, HIGH, no VSync, one engine at a time, one run each (20 s; the last three rows 12 s).

| Card | Interface | fps | Median frame | Data sent to the card |
| --- | --- | ---: | ---: | ---: |
| Radeon 890M | Vulkan | 146 | 6.2 ms | – |
| Radeon 890M | OpenGL | 123 | 7.6 ms | – |
| RTX 5070 | **Vulkan** | **33** | 30.0 ms | – |
| RTX 5070 | OpenGL | 212 | 4.4 ms | – |
| RTX 5070 | Vulkan, second series | 25 (twice) | 40 ms | 12.6 and 13.5 GB/s |
| RTX 5070 | OpenGL, second series | 184 | 5.1 ms | 0.2 GB/s |
| RTX 5070 | Vulkan, model data on the card (test) | 183 | 5.1 ms | 0.3 GB/s |

**Why Vulkan is slow on the RTX (risk R16):** the engine keeps vertex and index data in system memory, and the card fetches them over the bus again for every frame.
`DeviceBufferUploadHelper` (`graphics_vulkan.cpp:2751`) asks for memory that is `HOST_VISIBLE | HOST_COHERENT`, and `GetMemoryTypeIndex`
(`graphics_vulkan_device.cpp:356`) takes the first type that fits. On this card that is system memory, although a later type fits too and lies on the card. The last row
is the proof: a test library that hid the system memory types from the engine, nothing else changed. A Radeon in the processor shares the system memory
and loses nothing.

- It is a defect of Defold, not of the game, and not new: 1.14.1 was just as slow (6.5.02). An empty scene runs at 3,300 fps with both interfaces.
- Other separate cards have it too: Defold issue [#13751](https://github.com/defold/defold/issues/13751) reports it for an RTX 3070 on Windows with Vulkan. Not tested by us.
- **Defold has fixed it** ([#13904](https://github.com/defold/defold/pull/13904), 2026-12-15). The fix is in the 1.14.3 beta, not in 1.14.2. Not tested by us; measure it when 1.14.3 is stable.
- **Until the game uses 1.14.3:** players with a separate card start the game with `--backend=opengl`.

## Good to know

- **Pictures of the X window can be old on the Radeon.** `import -window` returned the same picture several times (6 to 10 different ones out of 14), with both
  interfaces and with 1.14.1 too. The compositor showed 14 different ones out of 14, so the game does not stand still. Do not conclude a frozen picture from `import`.
- Without Xwayland the engine opens a native Wayland window and runs (seen once, Vulkan on the Radeon). Not a supported way to play.
- A saved WINDOWED choice makes a release build restart once at the start. The frame before that writes two script errors into the log
  (`input_router.lua:227`, `navigation.lua:104`: `init` has returned early, `self.nav` does not exist yet). 0.3.2-alpha does the same; players see nothing of it.
