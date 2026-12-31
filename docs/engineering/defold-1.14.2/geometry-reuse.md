# Geometry reuse (Sprint 6.5, package 6.5.09)

State 2026-12-31, Defold 1.14.2. What the engine shares by itself, what it cannot share, the pilot on Iron Chorus and the second track, Razorline Riot.

## What Defold 1.14.2 already does

Bob writes the vertex data of a model into a file named after its content (`_generated_model_buffers_<hash>.modelbuffersc`).
Models with the same geometry point to the same file, also when their materials differ.

| | |
|---|---|
| Models in the build | 612 |
| Vertex files | 364, 1,034 MB unpacked, none twice, none unused |
| Vertices that are exact copies inside one file | 0.7 % |

So there is nothing to gain from merging equal model files: the build does it. Examples: all wheels that are used at several places,
the beacons, the pit crews, the flame of Iron Chorus and Frostfire Run.

**Sharing does not save draw calls.** Each model is still drawn on its own.

## Looked at and left alone

| Candidate | Why not |
|---|---|
| Left and right wheel of a kart (23 pairs) | The same mesh, turned by 180 degrees. All of them together are 1.1 MB, under 1 % of a race. Using one mesh would change how the wheels of all twelve karts are mounted and spun |
| Flags in two colours (2 pairs) | Same shape, colours are stored in the vertices. 0.03 MB |
| Small textures repeated per animation (516 files, 32 different) | About 4 MB on disk. Written by Bob for the face animations, not by the project |
| Fewer vertices through smooth shading | About 70 % of the vertices exist only because the flat look needs its own normal and colour for each face. That is the art style |
| Smaller vertices (72 bytes, most track models use 40 of them) | Fixed by the engine |

## Where the memory really is

The parts beside the road (towers, stands, garages) are baked into about 20 large pieces per track, so that a whole stretch is one draw call.
A part that stands there 24 times is stored 24 times.

State before the pilot:

| Track | Pieces | Parts baked in | The same parts stored once |
|---|---:|---:|---:|
| Iron Chorus | 181 MB | 120 MB | 22 MB |
| Razorline Riot | 217 MB | 152 MB | 24 MB |
| Cathedral Circuit | 93 MB | 46 MB | 9 MB |
| Thunderforge | 119 MB | 53 MB | 16 MB |
| Frostfire Run | 111 MB | 57 MB | 14 MB |

## Pilot: Iron Chorus

Five modules are models of their own now, 84 copies: the speaker towers `speaker-tower-giant-c` (24) and `-b` (14), `amp-wall-a` (9),
`grandstand-iron` (25) and `iron-garage` (12). Everything else stays baked.

| Radeon 890M and RTX 5070, 1920x1080, HIGH, 12 karts | Before | After |
|---|---:|---:|
| Vertices in the pieces | 2.51 million | 1.51 million |
| Unpacked game data | 1,034 MB | 960 MB |
| Graphics memory in the race (Radeon) | 871 MB | 800 MB |
| Main memory in the race | 171 MB | 146 MB |
| Start of the game to the race, files not in the cache (3 runs) | 1.76 s | 1.56 s |
| The same, files in the cache (3 runs) | 1.33 s | 1.29 s, inside the spread |
| Draw calls, frame without / with shadow map | 200 / 361 | 252 / 454 |
| Model components, worst case | 308 | 392 |
| RTX, Vulkan, driving | 43.6 fps | 50.3 fps |
| RTX, Vulkan, split screen | 14.1 fps | 16.1 fps |
| Radeon, Vulkan, driving | 134 fps (132 to 135) | 138 fps (129 to 147), inside the spread |
| Radeon, Vulkan, split screen | 76 fps | 82 fps (77 to 87) |

- The gain on the RTX comes from R16: with Vulkan Defold 1.14.2 leaves the vertices in main memory, so fewer vertices help.
  With Defold 1.14.3 that reason goes away, the memory stays saved.
- With OpenGL the RTX reached the 60 fps limit of the test screen in every version. A difference there is not measured.
- In the trial before, the three loudspeaker modules alone (47 copies) gave 49.6 fps and 816 MB, all five 51.5 fps and 800 MB.

## Second track: Razorline Riot

Three modules, 64 copies: `riot-scaffold-tower` (29 of 37; the other eight have an uneven scale), `riot-container-stack` (23) and `razor-garage` (12).

| Radeon 890M and RTX 5070, 1920x1080, HIGH, 12 karts | Before | After |
|---|---:|---:|
| Vertices in the pieces | 3.02 million | 2.63 million |
| Unpacked game data (all tracks, after the pilot) | 960 MB | 931 MB |
| Graphics memory in the race (Radeon) | 937 MB | 909 MB |
| Main memory in the race | 171 MB | 149 MB |
| Start of the game to the race, files not in the cache / in the cache (3 runs) | 2.12 / 1.85 s | 2.14 / 1.83 s, inside the spread |
| Draw calls, frame without / with shadow map | 187 / 361 | 223 / 415 |
| RTX, Vulkan, driving (3 runs) | 40.4 fps (39.5 to 41.0) | 43.1 fps (42.6 to 43.4) |
| RTX, Vulkan, split screen (3 runs) | 14.3 fps (14.0 to 14.7) | 15.0 fps (14.4 to 15.3) |
| Radeon, Vulkan, driving (3 runs) | 120 fps (117 to 125) | 119 fps (115 to 126), inside the spread |
| Radeon, Vulkan, split screen (3 runs) | 76 fps | 76 fps |
| Model components, worst case | 368 | 432 |

All 177,976 triangles that left the pieces belong to one of the 64 copies and lie at most 0.08 mm beside it; nothing else in the pieces changed.

### How it works

1. `SHARED_MODELS` in `tools/asset_import/tracks/<track>.py` names the modules.
2. `./tools/assets layout --track <track> --write` lists the copies in `track.json` (`shared_parts`). Copies with an uneven scale or a pitch
   are left out and stay baked, because the engine would light them differently.
3. `./tools/assets data` writes one `part_<module>.model` per module and one object `visual_<landmark id>` per copy into `circuit.collection`.
4. `./tools/assets build --track <track>` leaves the copies out of the pieces.
5. `game/core/environment/scene.lua` gives them fog and concert light like the pieces.

The collision comes from the landmarks as before; no collision line changed. `tests/test_shared_parts.py` checks that every copy is there
exactly once, at its place. `./tools/riff-capacity check` counts them.

### Before more tracks get it

- Each copy costs a model component and up to two draw calls. Only modules with many vertices and many copies are worth it.
- `model.max_count` is 576 now. Razorline Riot needs 432 of them. Its seven next modules would save another 30 MB, but with 156 more copies: 588 components, over the limit.
- Cathedral Circuit, Thunderforge and Frostfire Run would save 10 to 15 MB with five modules each.
- Drawing all copies with one call (instancing) needs another vertex shader. That is not part of this package.

### Red bars of the loudspeakers (fixed 2026-12-31)

The red bars of the six loudspeaker modules flickered in stripes when the camera moved, before and after the pilot. Two causes:

- `amp-wall-a`, `-b`, `-c`: bar and grey post had their front in exactly the same plane, in `-b` the grey corner plates as well.
- `speaker-tower-giant-a`, `-b`, `-c`: the bar stood 10 mm behind the post. The camera starts at 0.1 m, so a 24-bit depth buffer cannot tell 10 mm
  apart from about 130 m on (calculated).

The front of each bar stands 30 mm before the posts now (`amp-wall-b`: posts, plates 30 mm, bars 60 mm), which is enough up to about 220 m (calculated). Only the four front
corners of a bar moved, its back stayed, so there is no gap. Number of triangles, colours, size and collision are the same. The change is in the Blender masters
(`assets/blender/metal/`), the exported modules and three pieces of Iron Chorus (`c03`, `c04`, `c05`).

In 54 pictures (18 places from 26 to 220 m, three camera positions 35 cm apart) the stripe pattern fell from 4,857 to 1,402 pixels. The rest are thin rings, kerbs and trusses.
Faces of bars and posts that look up still lie in one plane; they can only be seen from above the towers.

For new modules: parts of different colours need at least 30 mm between their fronts.
