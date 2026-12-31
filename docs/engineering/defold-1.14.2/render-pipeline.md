# Render pipeline, materials and shaders with Defold 1.14.2 (Sprint 6.5, package 6.5.08, 2026-12-31)

**The picture is the same as with 1.14.1.** Comparing the two showed one fault that both versions have: with Vulkan on an NVIDIA card every glow
flickered in square blocks. It is fixed here ([the flicker](#glow-flickered-on-nvidia-with-vulkan)), and so are three smaller faults in the handling of render targets.
How the pipeline looks and why: [RENDERING_2_0.md](../../RENDERING_2_0.md).

## The frame

`game/render/racing.render_script` draws this, in this order. Every predicate matches a material tag; only `gui` and `text` use built-in materials.

| # | Pass | Target | State |
| --- | --- | --- | --- |
| 1 | Sun shadow (`shadow`, material `shadow_caster`), one map per view, not in every frame | shadow map | depth test and write, colour thrown away |
| 2 | Tyre and water marks (`wx_marks`), one map per view | marks map, 1024² | no depth |
| 3 | Clear, then per view: sky | scene | no depth test, no culling |
| 4 | World, drivers, karts (`model`) | scene | depth test `LEQUAL`, back faces culled, no blending |
| 5 | Glowing effects (`fx_add`) | scene | `ONE, ONE`, no depth write |
| 6 | Smoke and dust (`fx_alpha`) | scene | premultiplied, no depth write |
| 7 | Steam, cinders, driver's glasses (`steam`) | scene | premultiplied, alpha kept: it holds the glow mask |
| 8 | Spray, splashes, wet smoke, rain, snow (`wx_*`) | scene | premultiplied, no frustum culling: the shader places them |
| 9 | Bright pass, then blur across and down, once or twice | bloom A, B, A … | no depth, no blending |
| 10 | Final picture (`post_final`) | window | no depth, no blending |
| 11 | Menus and HUD (`gui`, then `text`) | window | stencil test, premultiplied |

Without render targets (`racing.post_processing=0`, or a driver that refuses them) steps 3 to 8 go straight to the window and 9 and 10 are left out.

## What 1.14.2 changes, and what it means here

Read in the engine sources of both versions (`ee283d4d` and `6e41e89f`).

| Change in the engine | Here |
| --- | --- |
| Camera, frustum and matrices are recorded per draw | nothing to do; sharing one constant buffer between views and blur passes is still correct, both versions copy it at `render.draw` |
| A frame can record a limited number of commands | split screen with 12 karts, ULTRA and rain stays inside it (30 s of racing on both cards) |
| A predicate without entries is skipped early | no visible change |
| Text in the GUI follows its blend mode | no text of ours sets one, only glow boxes do |
| A click on curved text tests the letters | no curved text |
| Vulkan: a resized window no longer reports `swapchain is out of date` | seen at every start on the Radeon with 1.14.1, never with 1.14.2 |
| Vulkan: a target with a readable depth buffer makes later passes wait for it | the basis of the fix below |

## Comparison with 1.14.1

Same source, both engines built from scratch without a warning, seeded race stopped at the same step, fixed cameras, 1600×900. Every pair was compared pixel by pixel; the largest differences were looked at.

| Scenes | Interface | Result |
| --- | --- | --- |
| All five tracks, 15 cameras each | Radeon, Vulkan | same |
| Iron Chorus and Thunderforge, 15 cameras each | Radeon OpenGL, RTX Vulkan, RTX OpenGL | same |
| Race stopped after 12 to 20 s on three tracks; hazards of four tracks at two moments (steam, flames, smoke, ash, ice, glasses) | Radeon, Vulkan | same |
| LOW and ULTRA; without render targets; split screen | Radeon, Vulkan | same |
| Title, driver selection, podium with results, HUD on the grid, HUD in split screen | Radeon, Vulkan | same |

"Same" means that only things differ which move on their own while the race stands: spectators, drivers' heads, flags, fans, cranes, rain, snow, confetti. Most views of the track differ in less than 0.1 %
of the pixels, those with many spectators or a large fan in up to 3 %, close views of the karts in up to 5 %, with rain or snow in up to 9 %. In three pairs the race stopped one step (0.02 s) apart, so the whole picture is shifted.
Order of depth, glass, smoke and glow is unchanged.

## Glow flickered on NVIDIA with Vulkan

- **What a player saw:** around lamps, flames and lit signs, blocks of about 64 pixels changed brightness from frame to frame, even in a race that stands still: up to 1.3 % of the pixels.
- **Where:** RTX 5070, Vulkan, 1.14.1 and 1.14.2, measured on HIGH with and without multisampling. Not on the Radeon, not with OpenGL, not on LOW (no glow). How strong it is depends on the window size: at 1600×900 it hardly shows. The published versions have it.
- **Why:** Defold tells Vulkan to finish a render target before the next pass reads it only when the target has a depth buffer that shaders may read (`CreateRenderPass` in
  `graphics_vulkan_device.cpp`, same code in the development version of 2026-12-31). Our bloom targets hold colour only. The blur read blocks that were still being written.
- **Fix:** on Vulkan both bloom targets get such a depth buffer (`chain_target` in `game/render/pipeline.lua`). Nothing uses it. If the driver refuses, the targets are made without it.
- **Proof:** ten pictures of a stopped race, share of pixels that differ from the usual picture:

| RTX, Vulkan | Before | After |
| --- | --- | --- |
| Iron Chorus, HIGH, 900×860 | 0.05 to 0.48 % | 0.00 to 0.01 % |
| Razorline Riot, in the race | 0.45 to 1.29 % | 0.00 to 0.02 % |
| Razorline Riot, ULTRA, 1000×600 | not measured | 0.00 to 0.03 % |

- **Cost:** nothing measurable. Grid with 12 karts, 1920×1080: Radeon on ULTRA 92.0 fps before, 92.1 after (three runs each); RTX on HIGH 26.2 before, 25.7 after (two runs each, inside the usual
  spread; Vulkan is slow on NVIDIA for [another reason](linux-backends.md#speed)). At 1920×1080 the two buffers need about 4 MB on ULTRA and 1 MB on HIGH.
- **Still open in the engine:** the scene target cannot be protected in this way, because Defold refuses a readable depth buffer with multisampling. No flicker was seen there or in the
  marks map: the pass that reads them has a depth buffer itself, and that seems to make the driver wait. An entry for Defold's issue list is prepared in the package evidence, not sent.

## Render targets: when they are made and given back

| Target | Made again when | Given back |
| --- | --- | --- |
| Scene | window size, colour format or sample count changes | before the new one is made |
| Bloom A, B | bloom level changes, or the scene is new | same |
| Shadow maps | size changes, or split screen starts | same |
| Marks maps | size changes, or split screen starts | same |

Three faults, all present before 1.14.2, all covered by `tests/render_targets.lua`:

1. **A driver without memory for a multisampled scene** got a plain one, but the pipeline asked again in every frame: 90 targets in 30 frames instead of 3.
2. **A refused bloom target** was asked for again in every frame as well, and the other half of the pair was kept. Now there is one line in the log and no glow until the window or the quality changes.
3. **A new shadow map was read before it was drawn**, for up to `shadow_rate` frames, at the start of split screen and after shadows were switched on again.

**Window size.** Race stopped, five sizes from 640×360 to 1600×900, then 60 sizes in five seconds, then the five sizes again:

| Card, interface | Picture after coming back | Graphics memory |
| --- | --- | --- |
| Radeon, Vulkan | 0.01 % differ | 802 → 802 MB |
| Radeon, OpenGL | 0.01 % | 821 → 827 MB |
| RTX, Vulkan | 0.02 % (before the fix up to 0.64 %: the flicker) | 362 → 362 MB |
| RTX, OpenGL | 0.02 % | 647 → 651 MB |

## Shaders and materials

- All 22 shader programs compile in both versions, with the same names and without a message.
- `mika`, `mika_skinned`, `hero` and `driver_face` use `riff_stylized.fp` but do not list the constants `weather` … `weather_f`. That is harmless: the render script sets them for every draw.
- Unused constants that cost nothing: `toon_light` (`lowpoly.fp`), `r2_road`, `r2_tone`, `weather_c`, `weather_e` (`riff_stylized.fp`), `fog_color` (`driver_glass.fp`).
- `gl_FragCoord` is only used for the noise in `post.fp`, so the different direction of Y between interfaces does not matter.

## Known in Defold, not ours to fix

| Issue | Here |
| --- | --- |
| #13926: depth-only targets on Vulkan work again since 2026-12-01 | the unused colour buffer of the shadow map could go; left as it is, it works everywhere |
| #13902: depth of a `.render_target` file reads wrong on Vulkan | not used, our targets are made in Lua |
| #13940: depth range differs between interfaces | the shadow lookup is right on Vulkan and OpenGL; look at it on DirectX 12 and Metal with the native tests |
| #14145: normals of skinned models with uneven bone scale | not used |

## Later: more cameras, more players

Two views exist (split screen). Nothing here was built further. Where to start:

- **Views** are a list: `self.views` in the render script, rectangles from `game/render/layout.lua`, one constant buffer, shadow map and marks map per view. A third or fourth view needs new rectangles and the
  same per-view objects; look for the places that count to two.
- **A mirror, a replay picture in the HUD, a second scene** need a target of their own. Draw it before the scene, and on Vulkan make it with `chain_target`, or it will flicker on NVIDIA.
- **Cost per view:** steps 1 to 8 run once per view, 9 and 10 once per frame. Measure the number of commands per frame: 1.14.2 answers `Command buffer is full` when it is too much.
- **Frustum culling** uses the camera of the view. The weather passes switch it off, because their shaders move the vertices.

## Not tested here

DirectX 12 and Metal pictures (no Windows, no Mac: 6.5.06 and 6.5.07), a Radeon 780M, an Intel card. The flicker fix is active on every Vulkan card; it was seen working on the Radeon and the RTX only.
