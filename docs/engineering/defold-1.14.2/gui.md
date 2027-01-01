# Interface and curved text (Sprint 6.5, package 6.5.17, 2027-01-01)

How the interface is built: `docs/ui-design-system.md`, `docs/engineering/ui-ux-sprint-2/`. This page: what Defold 1.14.2 changes for it, what was checked, and the new
building block for curved text.

## What 1.14.2 changes, and whether it touches the game

| Change in 1.14.2 | The game |
| --- | --- |
| Text nodes now draw with their own blend mode (#6508); 1.14.1 ignored it. Seen in a small test project: additive text glows in 1.14.2 and is plain in 1.14.1 | Not touched. Additive blending is used on box nodes only (glows, icons, spotlights, fireworks); no text node has a blend mode |
| Slice-9 code shared between GUI and sprites (#13471) | N/A: no node uses slice-9 |
| `gui.move_above` / `move_below` take over the parent of the reference (#12728) | N/A: not called |
| Window resizing with Vulkan and DirectX 12 corrected (#13640) | Checked with Vulkan and OpenGL, see below. DirectX 12: NOT_RUN, no Windows |
| `window.get_display_density()` and `get_display_density_scale(reference)` are new | Not needed. The shell scales with the window (`ADJUST_FIT`), and a scaled desktop opens a larger window, see below |
| Text on an arc or a Bézier path, for GUI text nodes and labels (#13521) | New building block below; not used on a game screen |
| Font and glyph builders changed | Both fonts, both glyph banks and both GUI scenes compile to the same bytes as with 1.14.1 |

## Curved text: `game/ui/common/curved_text.lua`

```lua
local curved=require "game.ui.common.curved_text"
local title=curved.arc(self,x,y,"WORLD CHAMPIONSHIP",44,color,{radius=420})     -- radius < 0: a bowl instead of a bow
local wave=curved.path(self,x,y,"IRON CHORUS",34,color,{knots={{position={-330,-12},out_handle={110,50}},{position={330,12},in_handle={-110,-50}}}})
title.set("DANIEL STORMFORGE")      -- new text in the same node
curved.set_enabled(false);title.refresh()     -- straight text, same place, same size
```

(x,y) is the middle of the line, curved or straight, so a layout does not change when curves are off. Labels have the same API (`label.set_curve`); the game has no label.

**When a line is drawn straight** (`title.plan.reason`): curves are switched off (`off`), the engine has none (`engine`, 1.14.1), the path is steeper than 50 degrees (`steep`), the
curve is tighter than four times the text size (`tight`), or the text would have to shrink below 70 % of its size or below the smallest size of the shell, 18 units (`long`).
Straight text is then shrunk and cut like every other line of the shell. So long names, other content and an older engine never produce an unreadable line.

Rules:

- **Ornament only.** Whatever the player needs while driving or deciding stays straight. `tests/ui_curved_text.lua` fails when anything under `game/ui/hud` uses the module.
- A curve that moves has to ask `common/calm.lua` like every other movement. The module itself moves nothing.
- `arc_angle` does not limit a line without line breaks: text longer than the angle simply runs on. The module therefore measures first and decides itself.
- Radius and knots are in the units of the scaled node. The module converts; whoever calls the engine directly has to divide by the scale of the node.
- Markup works with the two fonts of the game, curved and straight: `<color=#FFC857>GOLD</color> TROPHY`. A line that has to be cut loses its tags first, because
  `controls.fit` would cut through the middle of one; the rest of the shell has no markup.

The example is a page of the developer sheet, in development builds only: `--config=racing.menu_probe=1 --config=racing.boot_mode=ui_kit --config=racing.ui_kit_page=curve`. It shows
one changing text on a bow, in a bowl, on a path, and a ring; NEXT TEXT walks through names of the game, digits, every special character of the fonts and a name that is far too
long, and a line with markup; CURVES switches to straight text and back. `--config=racing.curved_text=0` starts with curves off. Whether a screen of the game gets curved text is a question of design and
was left open on purpose.

Checked by `./tools/defold ui-kit-shots --cases curve`: which line is curved, that nothing is clipped or overlaps, and that the letters on the screenshot lie where
`curved_text.bounds` calculates them. `layout_audit.lua` knows curved lines, so every layout check also works on a screen that uses them.

## Good to know: markup is always on

Both versions read `<color=…>`, `<size=…>` and the other tags in every GUI text, also with prebuilt fonts and the plain text layout. A single `<`, `>` or `&` stays text
(measured with the font of the game: `<`, `A < B > C`, `DRUM & BASS`), so the arrows of the menus are safe. Text from outside the game, a player name for example, would have to be
escaped (`&lt;`) before it is shown. Today every text comes from the game itself.

## Measured, 1.14.1 against 1.14.2

The same game code, compiled with the Bob of each version and run in the engine of each version.

| Case | Result |
| --- | --- |
| 22 cases (menus, settings, results, race display) in 1280x720, 1280x800, 1920x1080, 1024x768 (4:3) and 2560x1080 (21:9), 220 runs | no failure; the layout audit has the same findings in both |
| Pictures of the menus (22 in each size) | 110 of 110 the same: at most 0.03 % of the pixels differ |
| Race display | the same labels in the same places; only the moments in which it slides in (countdown, finish) differ, as the race does not repeat to the millisecond |
| Window resized while running: 7 sizes from 640x360 to 1900x800, then 40 changes in 3 s | the picture equals a window started in that size, apart from the swaying spotlights behind the main menu and the settings; keyboard focus moves, and on the developer sheet mouse clicks hit. OpenGL and Vulkan, both versions, four screens. With Vulkan also on the Radeon 890M and the RTX 5070 (picture of the developer sheet, 1.14.2) |
| Desktop scaling 100, 150 and 200 % | the engine opens 1280x720, 1920x1080 and 2560x1440; the picture equals an unscaled window of that size, nothing clipped, both versions |

The menus were drawn by software (Xvfb) except where a graphics card is named. Scaling was tested as X11 programs get it (`Xft.dpi`).

## Known, not from 1.14.2

- "DANIEL STORMFORGE" in the race display is 8.8 pixels high in a window 1280 wide, just under the 9 pixels the layout audit asks for. The same in both versions, since the new drivers
  have longer names.
- About 70 places in the older probes remember the length of a log in bytes and then cut it by characters. One "•" or "Ł" in the log and they miss the answer of the engine. Corrected
  in the shared `hud_shots_probe.press`; the others work as long as their logs are plain ASCII.
