# World 1 art and material standard for the five tracks (A02)

Subordinate to [art-style.md](../../art-style.md) (direction) and [3d-asset-standard.md](../../3d-asset-standard.md)
(delivery). It records what the five tracks do today and what a new or reworked track asset has to match.
Measured on `0d4df70c` (2026-12-08): 566 modules placed by the five tracks.

## Five palettes

Music identities stay as shipped. "Named" is the sprint package's wish list; the measured columns are area-weighted mesh
colours **before** lighting and look tables, which carry much of each mood (Razorline's red-violet dusk, for one).

| Track | Named | Largest surface | Accents on built objects | Glow (code 0) |
|---|---|---|---|---|
| Iron Chorus | charcoal, ember orange, brushed steel, gold | orange 76 % (desert) | red 64, orange 20, yellow 11 | white 33, red 20, yellow 19, orange 18 |
| Razorline Riot | black, hazard yellow, crimson, cold steel | black 75 % | orange 59, red 34, yellow 3 | orange 59, red 22 |
| Cathedral of Ash | indigo, amethyst, cold silver, candle gold | navy 71 % | orange 50, blue 20, violet 19 (about 1 % of the area) | orange 53, yellow 29, blue 9, violet 4 |
| Thunderforge (`machine_reign`) | storm blue, molten orange, iron black, electric white | black 64 %, navy 25 % | blue 46, orange 32, red 17 | orange 35, white 25, yellow 17 |
| Frostfire Run | ice cyan, deep navy, lava orange, dark basalt | steel blue 47 %, navy 26 % | blue 53, orange 34, red 10, cyan 2 | orange 37, cyan 22, white 20 |

**Style gate (screenshots, 1280×720): the five tracks are clearly distinct. Nothing is recoloured.** Where a measured accent
differs from the named one (Iron Chorus has little charcoal, Razorline little yellow), the shipped look wins.

Rule: a new asset takes its colours from modules already on that track. Colour numbers are no automatic gate: Iron Chorus and
Razorline, or Thunderforge and Frostfire, overlap by more than 80 % at some saturation thresholds and still read differently.

## Material IDs

One material named `Surface`, opaque, vertex colour `COLOR_0`, no textures. All 566 modules comply, and the full
`./tools/validate` fails on a processed GLB that does not. The alpha channel is the surface code:

| Code | Surface | Code | Surface |
|---|---|---|---|
| 0 | emissive (only this blooms) | 0.625 | skin (people) |
| 0.25 | hair (people) | 0.75 | satin, paint |
| 0.375 | brake disc | 1 | matte |
| 0.5 | metal | | |

## Facets

- An edge whose faces meet at **45° or more is sharp** (the rule of `tools/blender/anime_style.py:smooth`).
- Smooth shading stays where a form is meant to read as round: wheels, characters, pipes with shallow facets.
- No fake low-poly: facets come from geometry and normals, never from a texture or shader, and never from decimating a model.
- Share of flat-shaded triangles today: Iron Chorus 69 %, the other four 95 to 98 %.
- Not a validator gate; art-style.md allows intentional smooth shading.

After the pilot, 25 modules still shade a quarter or more of their faces round across hard edges, 21 of them on Iron Chorus. The largest or
most repeated: `light-mast` (23 placements), `grandstand-lite-a/-b`, `jump-arch`, `forge-gantry`, `ferris-wheel`. Changing
any of them is its own order.

## Colour count and triangles (advisory)

Colours per module: median 8, 90th percentile 37, highest 455 (crowd stands). Aim a new prop below about 40.

| Track | Modules | Placements | Triangles per module: median | 90th percentile | Highest |
|---|---|---|---|---|---|
| Iron Chorus | 108 | 667 | 1,016 | 5,776 | 33,376 |
| Razorline Riot | 107 | 905 | 1,192 | 4,012 | 14,808 |
| Cathedral of Ash | 100 | 1,069 | 228 | 992 | 11,920 |
| Thunderforge | 131 | 677 | 480 | 2,108 | 9,332 |
| Frostfire Run | 152 | 1,211 | 252 | 1,188 | 9,672 |

A new decor or hazard prop should stay below its track's 90th percentile or say why not. No asset is rejected for its
triangle count. The only binding budgets are the crowd budgets in [crowd-lod.md](../../crowd-lod.md).

## Edges of a prototype

| Topic | Rule |
|---|---|
| Scale | metres. Kart bodies are 1.44–1.85 wide, 1.03–1.30 high, 2.84–3.22 long; pit figures 1.70–1.93 tall |
| Mesh | one mesh, origin on the ground, GLB forward +Z, existing footprint and anchors kept |
| Export | GLB, selection only, materials, vertex colour `Color`, Y-up |
| Defold | a `.model` with `game/render/lowpoly.material`; placed through the track's dressing rules, then `./tools/assets` |
| LOD | no runtime mesh LOD switching and no instancing exist; do not assume either |
| Collider | none on decor. Road and wall boxes come from track data; a prop never adds collision |
| Licence | [asset-rules.md](../../asset-rules.md); an entry in `assets/licenses/registry.json` |

## Pilot: `forge-crane`

The 45° rule applied to one master and its export: same 302 objects, 4,728 triangles and colours; hard edges shaded round
fell from 81 % to 2 % of faces, flat triangles rose from 4 % to 76 %. Vertices 3,596 → 8,188, file 145 → 292 kB. The
difference shows close up (clean faces on the red legs) and hardly from the driving camera.

Saving a kit master from the Blender MCP: safe mode blocks `bpy.data.libraries.write`, and a normal save stores the file
browser's folder, which holds the home path. Overwrite that field completely and search the unpacked file before a commit
(`zstd -dc <file> | grep -a /home/`); the repository is public.
