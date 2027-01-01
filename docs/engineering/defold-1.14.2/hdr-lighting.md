# HDR textures: prototype, costs and rules (Sprint 6.5, package 6.5.10, 2027-01-01)

**Result: HDR textures work on Linux with both graphics cards and both interfaces, and they cost no measurable frame time. They are not part of the game:**
with the strength that fits the art style the difference can hardly be seen. The game keeps its painted reflections. Nothing in `game/` changed.

The frame itself has been HDR since Rendering 2.0: the scene target is RGBA16F from MEDIUM on ([RENDERING_2_0.md](../../RENDERING_2_0.md)). New in Defold 1.14.2 are
HDR **source** textures, Radiance `.hdr` pictures whose light sources are brighter than white. This package is only about those. It is no image-based lighting, no HDR display output.

## What 1.14.2 does with a `.hdr` picture

Measured with a small project: twelve patches from 0 to 200,000, read back from the screen. Radeon 890M and RTX 5070, Vulkan and OpenGL each. Same values on all four.

| Profile | Result |
| --- | --- |
| RGBA32F, and Defold's own profile | every value right |
| RGBA16F | right up to 60,000. **Above 65,504 Bob writes NaN**, the shader reads 0 |
| RGBA16F or RGBA32F with mipmaps | 7 levels for 64×32, averages right (stripes of 100 and 0 give 50), linear filtering right |
| RGBA (8 bit) only, or a custom profile file without a rule for `.hdr` | **the build stops**: "HDR textures require a texture profile with RGBA16F, RGBA32F, or ASTC texture formats." |
| ASTC plus RGBA (8 bit) | Bob drops the 8-bit format without a word |
| ASTC | blank 1×1 texture and an error line. **On the Radeon with OpenGL: magenta, without any message** |
| ASTC plus RGBA16F | the engine takes RGBA16F. On the Radeon with OpenGL it takes ASTC: magenta |
| `.hdr` files as faces of a `.cubemap` | the build stops: "Unknown texture format." Faces are PNG or JPEG only |

## Rules

1. Use RGBA16F, uncompressed. RGBA32F looks the same and needs twice the memory. No ASTC on desktop.
2. Limit the picture before the build to 64, the limit `post_bright.fp` uses as well. Never above 65,504: the bloom pass throws NaN away, the scene and the final picture do not.
3. `game.project` names no texture profiles today, so a `.hdr` would become RGBA32F. A file of our own needs a rule for `**/*.hdr` before the rule for `**`, and the same `Default` profile as Defold's.
4. There is no way back to 8 bit inside one texture. The fallback is a second picture as PNG, and the game has to choose.
5. Surroundings are a panorama (one 2D picture), not a cubemap. Sample with `textureLod`, otherwise the seam shows.
6. Colours: the game computes in display values (1 = white of the screen), without a conversion to linear light. A photographed `.hdr` is linear and has to be converted
   (power 1/2.2, then the limit) before it fits.
7. `render.enable_texture` needs the number `resource.get_texture_info(path).handle`. With the name of the texture the engine ends with a segmentation fault.
8. Load it only where it is used: a factory with `load_dynamically` per variant. A texture that came out 1×1 is not supported: use the PNG.

## Sizes

| Picture | RGBA 8 bit | RGBA16F | RGBA32F |
| --- | --- | --- | --- |
| Panorama 512×256 with mipmaps (built files) | 0.70 MB | 1.40 MB | 2.80 MB |
| Panorama 1024×512 with mipmaps | 2.8 MB | 5.6 MB | 11.2 MB |
| One sky of today, 6 × 1024² without mipmaps | 25 MB (18.9 MB in the build, stored as RGB) | 50 MB | 101 MB |
| 2048² without mipmaps | 17 MB | 34 MB | 67 MB |

Mipmaps add a third. They are needed here: they are the blur of the reflection. A sky in HDR is not worth it: twice the
memory of today, and every spot above 1 would start to glow (`post_bright.fp` adds everything brighter than white to the bloom), which changes the look of the track.

## The prototype

`tools/hdr_prototype.py COPY` puts it into a copy of the game and refuses the project itself. Metal and paint reflect a panorama of Razorline Riot's own generated sky instead of
the painted strips in `lowpoly.fp`. Light sources have their real strength (moon 7, floodlights 18). One texture for the whole world pass, bound by the render script like the shadow map,
so no model changes. Paint reflects about half as much as metal and one mip level softer. Source of the picture: the project's own generator, no foreign material.

| Check | Result |
| --- | --- |
| Switched off against the game without the prototype, 7 cameras | same picture: 0.03 to 0.84 % of the pixels differ, two equal runs differ by 0.02 to 0.60 % (people, flames) |
| Frame time at 2560×1440, off / 8 bit / 16F / 32F in turn inside one run | Radeon, Vulkan, HIGH: 7.63 / 7.68 / 7.58 / 7.56 ms close up, 10.00 / 10.11 / 10.26 / 9.96 ms start line. RTX, OpenGL: 2.85 / 2.82 / 2.85 / 2.88 ms. **The differences are within the spread** of one and the same variant (up to 0.35 ms). LOW, Radeon with OpenGL and RTX with Vulkan: the same |
| Frame time switched off against without prototype | 7.64 and 7.79 against 7.28 and 7.76 ms; 9.97 and 10.09 against 10.06 and 10.05 ms: inside the spread |
| Graphics memory, Radeon, 1600×900 | about 881 MB off, 1 to 3 MB more with a texture |
| 16F against 32F | same picture, inside the spread |
| Vulkan against OpenGL | same picture, inside the spread |
| Brightness of the whole picture | at most +0.5 of 255: the exposure stays |
| No float textures (simulated) | takes the PNG, same picture as with 8 bit |
| LOW | loads nothing, paints as today |
| Camera around a kart, 24 steps of 1.5° | 8 bit: 0.02 % of the picture is clearly brighter than today. 16F: 0.12 to 0.43 %, at most 0.11 more from one step to the next, no flashing |

What one sees: with 16F single faces light up where they mirror a lamp (rear wing, tank, lamp heads) and the bloom picks it up. With 8 bit the same picture does nothing visible, even
at three times the strength. So HDR is what makes the effect, but at a strength that keeps the flat colours it is small, and at three times the strength it washes out paint colours.

## Proposal for the quality tiers, if the owner wants it one day

| Tier | Reflection |
| --- | --- |
| PERFORMANCE, LOW | painted, as today; nothing is loaded |
| MEDIUM, HIGH, ULTRA | panorama 512×256, RGBA16F with mipmaps, 1.4 MB per track; the PNG (0.7 MB) where float textures are missing |

The default stays as it is. The best place for it would be where karts are seen close up: driver select and podium.

## Not tested

Windows (DirectX 12) and macOS (Metal). Real drivers without float textures: the fallback was only simulated. Weather, the other four tracks and split screen.
