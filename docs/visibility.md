# Visibility, accessibility and low-poly standard (Sprint 6, G10)

What a warning in a race has to carry, which limits hold, and where each is checked. Background: Sprint 3
([effects](engineering/vfx-sprint-3/07-accessibility.md)), Sprint 5 ([race](engineering/gameplay-sprint-5/08-accessibility.md)),
UI/UX Sprint 2 ([menus and HUD](engineering/ui-ux-sprint-2/05-accessibility.md)).

## No warning by colour alone

Colour may add to a signal, never be the only carrier. Brightness, shape, movement or words have to say it too.

| Signal | What carries it besides colour |
|---|---|
| Presses and jets | a lamp that goes from dark to lit (at least 4 times brighter, `tests/hazard_contract.lua`), the moving part, a striped or hatched field on the road |
| Falling blocks and ice | a growing shadow and a beacon |
| Swinging bell | its movement, a hatched lane on the road, a beacon that is lit while the bell is low and half a beat before, and a footprint patch that rides under the bell (full size while it can hurt) |
| Stone drips (Cathedral, C03-T12) | wet dark flagstones (`cath-stone-drip`, two modules side by side, 2 cm under the deck while dry and 2 cm over it while live) exactly on the footprint on the inside edge of the last bend, amethyst ripple rings (`cath-stone-drip-warn`, a `shadow`) that gather over the 3-beat warning, a beacon on the barrier 14 m before the field, and a gutter gallery with three spouts (`cath-drip-cornice`, `cath-drip-spout`, static) behind the barrier; no sound, no colour-only cue (the slabs move, the rings appear) |
| Stage fog (Cathedral, C03-T10) | a beacon on the barrier before the field that goes from dark to lit, a pale lavender patch on the road that gathers over the 3-beat warning and covers exactly the footprint, the fog machine behind the barrier; the patch is lighter than the asphalt, not a colour only |
| Organ shutters (Cathedral, C03-T11) | a beacon on each barrier 18 m before the pair that goes from dark to lit, the two organ banks creeping 1.5 m over the shoulder through the 3-beat warning (nothing is solid yet), the footprint painted on the road (dark field, gold hatch), then the pipes sliding in 7.5 m from both sides and leaving a marked corridor of 10.5 m; silent (no free cue in the bank) |
| Thunder Coils (Thunderforge, T04-T09) | the core of the coil fills with molten orange, one of four windows per beat of the 2 s warning, the beacon in front of it is lit, small arcs crackle over the whole field; then one trunk and eight arms cover the field to its edge, so nothing hits where no arc stands; at rest only the painted field is on the road. Two coils stand on opposite sides of the climb's S half a cycle apart, the straight cut between them (8.6 m) is never touched |
| Jumps | chevrons, wide and narrow ramp, landing stripes |
| Shortcuts | boards with words and arrows |
| Boost pads (also the ember ones), conveyors | forward chevrons |
| Pulse boost lanes | on and off in brightness |
| Pit, tyres, damage (HUD) | words, numbers and segments ([S5-34](engineering/gameplay-sprint-5/08-accessibility.md), section 7.3) |
| Ice zones (Frostfire Run) | a warning triangle with a snowflake on both sides of the road, about 45 m before each zone (`tests/test_ice_signs.py`), and since Sprint 6 F05-T14 the ice itself: irregular blue floes that begin 11 to 14 m before the grip changes and stay blue in snow (`tools/asset_import/winter_paint.py`, `tests/test_winter_paint.py`) |
| Ice that the weather forms in snow (Frostfire Run) | it forms only on the painted ice of the zones above, so the same signs and floes announce it (F05-T14, `tests/frostfire_surfaces.lua`); the HUD says `ICE` while the kart is on it |
| Edge lines in snow (Frostfire Run) | a dark strip without snow runs along the inside of both lines (`palette.edge_bed`, F05-T14), so orange and ice blue keep a dark neighbour on a white road |

## Signs over the road

The chase camera follows 4.9 m above the kart (`game/core/camera/chase.lua`), more behind a jump. A sign or board that hangs across a road or a route therefore has its lower
edge at least **7 m** up. Room for the kart is not enough: two boards of Iron Chorus at 3 m filled the picture and hid the kart for a third of a second (Sprint 6 F03).
Checked on all five tracks: `tests/test_camera_clearance.py` (no single prop covers more than 75 % of the picture; arches and tunnels stay below 55 %).

## Warm and cool

Warm (orange, gold, red): fire jets, braziers, hazard fields, warning lamps, the stronger ember boost pads. Cool (cyan, blue): boost pads, ice, route lines.
Colour does not say whether something helps or hurts: **chevrons mean go, stripes and hatches mean danger.**

## Flashing

* No setting is needed to be safe from a strobe: native blinking or pulsing props change at most 0.9 times a second (limit 3), pulse lanes 0.6, a lightning bolt once
  per 8 s for 4.5 % of it. Among all bolts within reach of one place at most 5 start in one second; a filmed scan found no flash of a large area
  (`tools/vfx_flash_scan.py`, Sprint 3). Checked: `tests/vfx_visibility.lua`.
* REDUCED STAGE FLASHES takes the bolts down to 40 % and calms beat pulses; warnings are never dimmed (`game/core/environment/comfort.lua`).
* A new blinking object stays below 3 changes a second and belongs to a class that the setting dims if it is decoration.

## Light and weather

There is **no day and night cycle**. Each track has one light mood: Iron Chorus and Razorline Riot industrial dusk and night, Cathedral of Ash a moonlit blue hour,
Thunderforge a storm, Frostfire Run a twilight. Rain exists on the first four (Cathedral without heavy rain), snow only on Frostfire Run.

## Low-poly and materials

Measured over all 295 models the game's `.model` files use (Sprint 6, G10):

| Group | Models | Triangles | Faceted (flat-shaded) triangles, mean | Without vertex colour | Textured |
|---|---|---|---|---|---|
| Circuit chunks | 110 | 4.86 M | 89 % | 0 | 0 |
| Drivers | 12 | 92 k | 87 % | 0 | 0 |
| Karts | 72 | 104 k | 100 % | 0 | 0 |
| Props | 101 | 208 k | 74 % | 0 | 0 |

* One material rule: colour lives in the vertices, alpha is the surface response ([3d-asset-standard](3d-asset-standard.md)). No textures.
* Faceting is the style, not a quota: smooth shading and hard edges are chosen per surface ([art-style](art-style.md)).
* Known, left as it is: 9 800 zero-area triangles (0.2 %, invisible) and 13 doubled faces of different colour in three Razorline Riot chunks, 6 m above the road.

## Checking a change

* `./tools/validate` (hazard contract, ice signs, flash rates, HUD and menu contrast, reduced settings).
* A new zone with less grip needs its announcement before it ships: shape or words, not paint alone.
* `python3 tools/validation/warning_shots.py --out DIR [--size 1280x800] [--weather heavy_snow]` after changing lights, sky, haze or warning objects, then
  `python3 tools/validation/colour_sim.py DIR/sim DIR/sheet.png` (greyscale and colour-vision sheets).
* `./tools/defold pit-shots --sizes 1280x720,1280x800` and `./tools/defold hud-shots --cases preview` after changing pit or race messages.
