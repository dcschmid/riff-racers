> Historical kit measurements and reconstruction recipes. New art follows
> [docs/art-style.md](../../../docs/art-style.md); recorded counts are not limits.

# Metal world reusable production kits

After every export into `assets/processed/metal/` run `python3 tools/asset_import/wind_outward.py NAME` (turns faces that look inward; the engine draws only front faces) and `python3 tools/asset_import/skins.py`
(second sides and end faces of the modules in its table). `tests/test_module_winding.py` fails when a module needs one of them. A master `.blend` gets the same change in live Blender. Details: `docs/worlds/metal-world-1.md`,
"Models wound inside out".

## Spectators and stands (2026-12-23)

One figure library, `crowd-figures.blend` (master) and `crowd-figures.glb` (its export), modelled in the live Blender session: bodies, heads, hair, headgear, arms and props, each also as a plain `lite_*`
variant for the back rows, the five crowd terraces (`terrace_*`) and the Cathedral, Frostfire and Thunderforge stands (`stand_*`; since F05-T04 also `stand_ff_hall_a / _b / _end`, `stand_ff_ice_crown`, `stand_ff_lookout`). `tools/asset_import/crowd_build.py` puts the models of the game together from it:

    python3 tools/asset_import/crowd_build.py [--check] [name ...]

* Every person of a `crowd-*` model knows who they are (TEXCOORD_0), so `game/render/crowd.vp` moves each one on their own; the stand itself never moves. Details, costs and budgets: `docs/crowd-lod.md`.
* The colour attribute of a library part is an address, not a colour (slot, part, shade, surface); the builder looks the colour up in the track's wardrobe (`TRACKS`).
* The stands along the roads (`grandstand-iron`, `riot-stand-*`, `riot-alley-stand`, `cath-stand-*`, `ff-stand-*`, `ff-hall-*`, `ff-lookout`, `tf-stand-*`, `tf-gallery`) are baked into the circuit **without people**. Their people are life entries at the same origin
  (`stand_people` in `tools/asset_import/layout_life.py`).
* The sections below describe the earlier figures and stands. `grandstand-iron-crowd`, `-b`, `-c` and `-far` are no longer placed.

## Pit buildings, statue and choir stage per track (2026-12-23)

`track-modules.blend` (master) and `track-modules.glb` (its export), modelled in the live Blender session on the shared CC0 bodies of the kit below; `tools/asset_import/crowd_build.py` writes the models of the
game from it. Footprint, 10 m bay pitch, opening, counter (the collision line at -4.1 m) and the place of the number sign are unchanged; nothing has a collider. One `Surface` material, COLOR_0, front = glTF +Z.

| Module | W x H x D in m | Triangles | What makes it the track's own |
| --- | --- | ---: | --- |
| `iron-garage` | 10.0 x 9.8 x 8.2 | 4,564 | an amplifier: the fascia is the control panel with nine dials, pilot lamp and switches, three speaker cabinets with gold rims on each side, a truss with four double blinders and a bolt pick on the roof |
| `cath-garage` | 10.0 x 10.5 x 8.2 | 3,683 | a side gallery: three pointed arches, six lancets with abstract glass, a tracery band, candle lanterns, pinnacles, a gable with seven organ pipes |
| `tf-garage` | 10.0 x 10.1 x 8.2 | 5,988 | a forge hall: riveted posts, a band of plain geometric ornaments (diamond, wedges, bars, triangles; no letters), four round shields beside the number sign, a hammer between two lightning coils, a chimney |
| `ff-garage` | 10.0 x 10.3 x 8.2 | 2,874 | the thermal building: basalt columns, a show arch left of ice and right of glowing basalt, ice panes as balustrade, snow roof with icicles, crystals and three thermal pipes; no timber |
| `{iron,cath,tf,ff}-pit-stand` | 6.0 x 4.1 to 4.8 x 3.9 | 1,198 to 2,768 | the team stands in the same language (amplifier canopy over a row of speakers; pointed valance and glass; shields and coils; ice panes, snow and basalt) |
| `iron-pit-bay-end` | 0.86 x 7.6 x 8.2 | 5,372 | the end wall of the row as a 4x12 cabinet, the same from both sides (it closes both ends) |
| `tf-pit-bay-end` | 0.84 x 8.4 x 8.2 | 1,908 | riveted plates with a great round shield and two hammers |
| `ff-pit-bay-end` | 0.98 x 8.0 x 8.3 | 1,050 | a wall of basalt columns with a window half ice and half ember |
| `cath-statue` | 38.9 x 35.7 x 38.9 | 2,824 | figure, wings, plinth and candles as before; the halo and its rays are gone, behind the head stands a crown of nine organ pipes with candle-gold mouths |
| `cath-choir-stage` | 23.2 x 19.3 x 11.9 | 4,983 | deck, niches, speakers and truss as before; an organ of nineteen pipes between four towers instead of the battlement, two banners with the three pipes of the nave banners, footlights |
| `{cath,tf,ff}-pit-crew-a / -b` | 0.8 to 1.0 x 1.8 to 2.0 x 0.5 to 0.8 | 593 to 859 | the mechanics, put together from the figure library like the spectators (`CREW` in `crowd_build.py`; the tool and carry arms, wheel and wrench are in `track-modules`): monks in violet robes, smiths in leather aprons, ice-blue and orange parkas. `a` holds a wrench (Thunderforge: a hammer), `b` a kart wheel. Plain models, they do not cheer |

`grandstand_iron` and `pitdeck_iron` in the same file are the first versions of `grandstand-iron` and `iron-pit-stand-deck` with one correction: stripes that lay in the same plane as the wall behind them (and
flickered) stand 1 to 2 cm in front of it. The same was done on 2026-12-23 for the garages, the choir stage and the Cathedral stands; a face of another colour never shares a plane with a visible face below it.

The single masters of the first versions (`cath-garage.blend`, `cath-pit-stand.blend` and so on) stay as history; the tables further down describe those first versions.

## Modular Iron Chorus grandstand segment (2026-12-08, Sprint 6 A04)

`grandstand-lite-a` is one joined mesh: 636 triangles of structure, 1,296 of benches, 96 of lamps and 10,506 of spectators. It is split here into two layers with the same origin and footprint,
so either can replace it in place. No external geometry (the tevy grandstand is not used). **Prepared, not placed on any track.** No collider, like the stands today; no mesh LOD.

| Module | W x H x D in m | Triangles | Contents |
| --- | --- | ---: | --- |
| `grandstand-iron` | 16.8 x 13.0 x 15.6 | 2,412 | the existing terraces, benches and lamps in the Iron Chorus colours, plus a truss back wall, lit header and chevrons on the cheeks (visible at the ends of a row only) |
| `grandstand-iron-crowd` | 16.7 x 11.0 x 13.9 | 10,506 | the spectators of `grandstand-lite-a`; same geometry, clothing in the Iron Chorus family since A05 |

The names keep both under `tools/validation/crowd_contract.py` (corridor and stand-triangle checks). A `crowd-` name would count as a moving block (limit 20 per track), so use one only if the layer is animated.
Replacing all 19 Iron Chorus stands by both layers gives 245,442 stand triangles (today 256,846, including one detailed `grandstand-tall-a`); without the crowd layer 45,828.

## Iron Chorus spectator variants (2026-12-12, Sprint 6 I01-T04)

Built in the live Blender session from the A05 near layer (same 103 people, no external geometry). **Placed on Iron Chorus**: every stand there is now
`grandstand-iron` with one of the three spectator layers at the same origin, chosen so that stands within 24 m never show the same layer
(`fill_stands` in `tools/asset_import/tracks/iron_chorus_dress.py`). One `Surface` material, COLOR_0 only, smooth figures as in the source.

| Module | W x H x D in m | Triangles | Change against the near layer |
| --- | --- | ---: | --- |
| `grandstand-iron-crowd-b` | 16.7 x 11.0 x 13.9 | 10,506 | mirrored left to right (winding flipped, all 6,180 faces checked outward), tops recoloured inside the Iron Chorus family (seed 11) |
| `grandstand-iron-crowd-c` | 16.7 x 11.0 x 13.9 | 10,506 | same layout, tops recoloured (seed 29) |
| `crowd-iron-group-b` | 4.2 x 2.4 x 1.7 | 684 | the A05 standing group mirrored left to right (396/396 faces outward), tops and hair swapped between the six fans; alternates with `crowd-iron-group` |

The stage pit blocks `crowd-block-a` and `crowd-block-b` (Iron Chorus V2 kit) had their off-palette tops (teal, blue, violet, pink: 46 and 48 parts) recoloured inside the
Iron Chorus family in their own masters (owner approval 2026-12-12, seeds 41 and 43); positions, normals and indices of the GLBs are bit-identical to before.
These two masters are datablock files without a window layout: open them in one MCP call and export in the next, or the exporter finds no context.

Export: glTF 5.3.43, selection only, `export_vertex_color='ACTIVE'`, `export_all_vertex_colors=False`, `export_attributes=False`, Y up, after setting the
`Color` attribute active (the A05 master has no active colour attribute; without it the exporter drops COLOR_0). The same settings re-export the A05
master bit-identical in positions, normals, colours and indices.

## Pit garage and team stand kit from tevy (2026-12-08, Sprint 6 A06)

One garage and one pit-wall team stand per track palette, built in the live Blender session from tevy.dev's Pit Garage Block and Pit Wall Section (CC0, originals in
`assets/source/tevy/`, licence evidence and its limits in `assets/licenses/tevy-pit-models.txt`). **Placed on all five tracks** (2026-12-08, follow-up to A06). Visual only: no collider
(lane walls come from the track data). One `Surface` material, COLOR_0, flat shaded, front = glTF +Z.

| Module | W x H x D in m | Triangles | Changes against the source |
| --- | --- | ---: | --- |
| `iron-garage` | 10.0 x 9.75 x 8.2 | 2,552 | the shared body below plus: two speaker stacks (three cabinets with cones each) beside the bay, a stage-light truss with five lamps on the roof, a guitar pick sign |
| `razor-garage` | 10.0 x 10.98 x 8.42 | 3,643 | shared body plus 20 roof spikes and two neon lightning bolts; R02-T13 freight-container look: a crimson 40 ft container lying on the roof (corrugated long faces, corner castings, locking-bar door end, stencil plate, hazard band), a three-high container wall on the rear face (reaches 0.22 m behind the 8.2 m footprint), and a container front: one corrugated crimson container over the bay (castings, hazard band, two stencil plates, the number sign sits on it), black corner posts and two open corrugated door leaves with locking bars laid back against the facade; the roller shutter, fascia and glass band are gone. Ribs and fittings stay inside x ±5.0 m and the front line at -4.1 m (the counter, the collision line, is unchanged) |
| `cath-garage` | 10.0 x 8.8 x 8.2 | 2,132 | shared body plus: four stone buttress piers with pinnacles, three pointed arches over the bay, a battlement along the roof edge, six ember lanterns; the violet fascia is ash stone |
| `tf-garage` | 10.0 x 10.65 x 8.2 | 2,696 | shared body plus: two riveted steel columns, a copper pipe run with clamps and valves along the bay, two roof chimneys (one with a glowing top), a gear sign on the roof |
| `ff-garage` | 10.0 x 8.4 x 8.2 | 2,382 | shared body plus: a snow cap with drifts and 25 icicles, four log posts with a log header and braces, three lanterns, snow on the counter |
| `{iron,razor,cath,tf,ff}-pit-stand` | 6.0 x 4.0 x 3.8 | 740 | size unchanged |

Shared body of all five (1,568 triangles): open door, empty middle shortened, scaled to the 10 m bay pitch, two light strips, a 1.1 m front counter (it stands on the lane's collision line). The track themes are added on top in the live Blender session (2026-12-09): every addition stays inside the 10 x 8.2 m footprint (front face at -4.1 m, so the counter stays the collision line), vertex colours only, alpha codes as in the surface contract (lamps and neon 0, chrome 0.5, paint 0.75, stone and rubber 1). Only the five palette recolours of the shared body differ per track.

Placement (`tools/asset_import/tracks/*_dress_pit.py`, `pit_dress.team_stands`):

* **Garage:** 8.2 m deep, front at lateral -9.2 m (the counter is the collision line); number signs unchanged. The older `*-pit-bay-a/b/c` modules are removed (see below).
  Interior props stand in front of the back-wall benches; Thunderforge's roof fans sit at 7.45 m beside the roof unit.
* **Team stand:** six per track, each replaces one 6 m piece of the road-side pit wall near every second bay post, or the next free piece when something stands there
  (finish gantry). **Its front always faces the lane; never take over the yaw of the piece it replaces** (on Thunderforge those pieces have yaw 0, and a stand with
  that yaw reaches 2.55 m into the lane). They take the place of the Iron Chorus and Razorline crew platforms.
* **Number signs** for the new bays: `iron-pit-bay-sign-11/12`, `pit-bay-sign-7..12` (Razorline), `cath-pit-bay-sign-7..12`, same design as the existing ones.
* The plain shared body alone made the five pit lanes look alike (owner's observation); the themed additions above give each track its own face again. The older themed garages `*-pit-bay-a/b/c` (15 modules) and the two crew platforms were removed from the repository on 2026-12-09 once nothing placed them; they remain in git history (commit `aa01324c` and earlier).
* The `.blend` masters were written from the final GLBs (one object, one `Surface` material); the file-browser path remnant in them was overwritten with `//`.

## Iron Chorus crowd pilots (2026-12-08, Sprint 6 A05)

Built in the live Blender session from the parts of `grandstand-iron-crowd`; no external geometry (the Quaternius packs AS06 to AS08 are not used). **Prepared, not placed.**
One `Surface` material, COLOR_0 only, no rig, no collider, front = glTF +Z. Clothing families and measurements: `docs/crowd-lod.md`.

| Module | W x H x D in m | Triangles | Contents |
| --- | --- | ---: | --- |
| `grandstand-iron-crowd-far` | 16.7 x 10.0 x 13.5 | 3,502 | the same 103 people as the near layer, coarse; same origin, so it can stand in for it |
| `crowd-iron-group` | 4.2 x 2.4 x 1.7 | 684 | six standing fans in three poses, origin on the ground |

## Iron Chorus stage modules from CC0 concert props (2026-12-08, Sprint 6 A03)

Three modules at human scale (the track's own towers are 17 to 35 m), built in the live Blender session from iPoly3D's LowPoly Concert Props (CC0, `assets/licenses/registry.json`) plus original geometry.
**Prepared, not placed on any track.** One `Surface` material, COLOR_0 only, colours taken from the Iron Chorus speaker towers, edges from 45 degrees sharp, origin on the ground at the footprint centre,
front = glTF +Z. No collider: a placement keeps them outside every drivable surface. Masters keep the parts as separate objects.

| Module | W x H x D in m | Triangles | From the pack | Own geometry |
| --- | --- | ---: | --- | --- |
| `iron-pa-stack` | 3.1 x 3.8 x 1.3 | 4,942 | two bass cabinets, two columns | plinth, cone rings, bands |
| `iron-pa-truss` | 4.0 x 7.8 x 2.0 | 3,408 | two hung double cabinets | truss mast and arm, chains, two amber blinders |
| `iron-side-stage` | 9.4 x 6.6 x 7.1 | 6,052 | deck with stairs, three barricades, two cabinets | truss portal, five lamps, chevron backdrop, cone rings |

## Hazard module kit: surface strips, swinging and sliding hardware (2026-12-09, Sprint 6 A07)

26 original modules (8,928 triangles in total) for the planned hazards H1 to H4 of the five tracks, modelled in the live Blender session (prism and tube builders, per-face colours in the `Color` attribute, no `.blend` masters: the GLB is the source of truth).
**Prepared, not placed on any track and not in the catalog.** One `Surface` material, COLOR_0 only, alpha = surface code (0 emissive, .5 metal, .75 paint, 1 matte), origin on the ground at the footprint centre (except where the table says so), front = glTF +Z.
Colours are those of the track's own palette (`docs/engineering/track-engineering-sprint-6/art-standard.md`). No module has a collider: strips are 0.05 to 0.3 m high and a kart rolls over them; a grip change is a `grip_zones` entry (`game/core/track/zones.lua`, `docs/grip-contract.md`), solid hardware is the shared `timed_hazards` footprint.
Wind and fog hazards (Storm Crosswind, Ice Bridge Winds, Stage Fog) need an effect and are not part of this kit; what marks the endangered edge of the Ice Bridge Winds is listed under [the Ice Bridge Winds](#frostfire-run-the-ice-bridge-winds-sprint-6-f05-t10-2026-12-28).

| Track | Hazard | Module | W x H x D in m | Triangles | What |
| --- | --- | --- | --- | ---: | --- |
| Iron Chorus | H1 Resonance Hammers | `iron-resonance-hammer` | 4.00 x 10.23 x 3.06 | 344 | the hammer (swing entry, `timed` + `swing`, axis x): pivot drum at the origin, arm, a bass-cabinet head with speaker-cone faces. Hangs 9.78 m down; arm 7.35 m, head 2.35 m. Sprint 6 I01-T09: scaled x1.47 from the A07 module (at 6.65 m its head never came down to a kart) |
|  |  | `iron-hammer-boom` | 7.83 x 11.43 x 3.04 | 248 | static gallows boom: plinth, column, brace, lamp. Pivot 10.16 m above its origin, column 5.8 m out along -x (I01-T09: scaled x1.27 and the column moved out, so it stands behind the 4 m shoulder and the barrier while the hammer hangs over the outer lane) |
|  | H2 Hot Grates | `iron-hot-grate` | 6.00 x 0.05 x 4.00 | 588 | static base: hazard-striped frame, ten steel bars over nine open slots. Sprint 6 I01-T10: placed unchanged, two per grate at scale 2.0625 (12.375 x 8.25 m, one behind the other) on the apexes of the guitar descent S, tipped to the grade (`pitch`) |
|  |  | `iron-hot-grate-glow` | 5.30 x 0.01 x 2.94 | 108 | glow layer: nine emissive strips, origin on the glow plane. I01-T10 binds it with `lamp` + `glow` (tinted by the cycle: dark, a dull pulse while it warns, full glow while live) instead of `shadow` |
|  | H3 Scaffold Sweeps | `iron-scaffold-sweeper` | 7.56 x 2.61 x 1.40 | 520 | a low light truss that turns about its origin (swing entry, axis y): hub, two-chord truss with zig-zag struts, three amber lamps, a danger-red bumper, a counterweight. 0.41 to 1.1 m above the road, reaches 6.86 m. Sprint 6 I01-T11: the truss, lamps and bumper moved 0.25 m onto the hub's axis (the collider is a capsule along it) and the counterweight sits on top of the hub (it used to reach 2.2 m behind the hub and swung toward the barrier) |
|  |  | `iron-sweeper-base` | 13.80 x 0.10 x 13.80 | 376 | ground ring marking the swept circle (radius 6.9 m), hazard-striped, with a hub plinth. Not placed: on the guitar deck half of it would hang beside the barrier; the painted footprint (`circuit_masonry.hazard_marks`) marks the lane |
|  |  | `iron-sweeper-warn` | 6.93 x 0.00 x 6.97 | 48 | Sprint 6 I01-T11, new: the light fan, a flat 85-degree quarter from 0.75 to 7.0 m around the origin (the hub) on the model's -z side, amber rays and a gold rim, emissive. `shadow` grows it from the hub while the sweep warns. For a sweep on side -1 it is turned back by the open angle (a turn, not a mirror) |
|  | H4 Forge Grates | `iron-forge-grate` | 6.00 x 0.08 x 4.00 | 440 | static base: charcoal frame with ember edge lines, a steel lattice (nine bars along X over fourteen along Z) on a dark floor, gold bolts. Sprint 6 I01-T12: placed unchanged (GLB untouched) as six plates at scale 1.35417 (2 across x 3 along, 16.25 x 16.25 m) on the apex of the Iron Chorus finale U, bound with the new life `judder` (still, trembling while it warns, shaking while live) |
|  |  | `iron-forge-grate-warn` | 5.60 x 0.01 x 3.60 | 96 | warning outline (`shadow`) with four corner brackets. I01-T12: one per forge plate, same scale, `unlit`, `lamp` + `glow` (red pulse while warning, amber live) |
| Razorline Riot | H1 Shutters | `razor-shutter-frame` | 6.80 x 3.24 x 0.82 | 432 | static frame: two posts with red lamps, header, guide rail; opening 5.6 m |
|  |  | `razor-shutter` | 5.00 x 2.80 x 0.38 | 328 | the sliding panel (`timed` + `axis x`): corrugated steel, hazard band on both faces, red header and lamps. 5.0 m wide |
|  | H2 Gravel & Dust | `razor-gravel-patch` | 8.00 x 0.20 x 4.00 | 876 | static: a dust slab with 54 low stones (seed 7). Sprint 6 R02-T10: placed unchanged (GLB untouched) as four slabs per field at scale .75 (6 x 3 m each), a life entry (`timed`, `axis y`) that lies 0.30 m under the deck while it is clean and rises out of it on the hazard's clock |
|  |  | `razor-gravel-warn` | 8.40 x 0.01 x 4.40 | 96 | warning outline (`shadow`) in amber with red corner marks. Sprint 6 R02-T10: one per slab, same scale, `unlit`, `shadow` + `lamp` + `glow` (dull red pulse while the field warns, full amber while it lies there) |
|  | H3 Cargo Sliders | `razor-slider-track` | 9.00 x 0.10 x 2.80 | 252 | static: a 9 m floor track with two rails and hazard-striped end zones (the marked side field). Sprint 6 R02-T11: placed unchanged (GLB untouched), one per slider at scale 1.15 (10.35 m across the road), static, its top 4 cm over the deck, the outer 2.9 m behind the barrier (the container pocket) |
|  |  | `razor-cargo-slider` | 2.86 x 1.48 x 2.12 | 304 | the stopper (`timed` + `axis x`): a crimson container block with ribs, corner posts and end chevrons. Sprint 6 R02-T11: placed unchanged at scale 1.15 (3.3 x 1.7 x 2.4 m), parked with its inner edge on the barrier line, `timed` + `axis x` with `travel` = the reach (6.9 m), on the hazard's own clock |
|  | H4 Deck Rivets | `razor-deck-rivets` | 10.00 x 0.10 x 1.60 | 736 | five riveted deck plates with seams and crimson edge lines, 10 m long. Sprint 6 R02-T12: placed unchanged at scale .6 (6 m across the road = the reach, 0.96 m along), five strips 1.8 m apart, inlaid 5 cm in the deck and `timed` + `axis y` with `travel` .07 (they stand up while the field is live) |
|  |  | `razor-deck-rivets-warn` | 10.40 x 0.01 x 1.90 | 48 | warning outline (`shadow`) in red |
| Cathedral of Ash | H3 Organ Shutters | `cath-organ-shutter-frame` | 7.40 x 5.70 x 1.10 | 136 | static stone frame: two pillars with gold capitals and candle lamps, a header with a pointed gable and a glowing tracery. Sprint 6 C03-T11: placed unchanged (GLB untouched) at scale 1.25 as the organ case on each loft behind the barrier, facing the traffic |
|  |  | `cath-organ-shutter` | 5.00 x 3.72 x 0.60 | 876 | the sliding lamellae (`timed` + `axis x`): nine organ pipes of rising and falling height on a stone rail, silver with gold mouths. Sprint 6 C03-T11: placed unchanged (GLB untouched) as one life entry per bank, bound to the hazard (`timed`, `axis x`, `sign` = the side, `travel` = reach 7.5 m) at scale 1.5, so the 5.0 m module covers the 7.5 m footprint exactly when closed |
|  | H4 Stone Drips | `cath-stone-drip` | 5.02 x 0.07 x 3.46 | 256 | static: twelve flagstones with four wet puddles. Sprint 6 C03-T12: placed unchanged (GLB untouched) as two life entries on the inside edge of the last bend (scale 1.594: 8.0 m across = the reach, 5.5 m along each), `timed` + `axis y` with `travel` .095 on the hazard's own clock: they lie 7.5 cm under the deck while the field is dry and stand up 2 cm over it while it is live |
|  |  | `cath-stone-drip-warn` | 4.64 x 0.01 x 4.64 | 432 | three expanding ripple rings (`shadow`) in amethyst. Sprint 6 C03-T12: placed unchanged as one life entry at scale 1.724 (8.0 m, the reach), 6 cm over the deck, `shadow` (gather over the warning, hold while live, gone in the cooldown) |
|  |  | `cath-drip-spout` | 1.20 x 2.00 x 0.60 | 72 | the stalactite spout (static, hangs from its origin at the ceiling hook). Sprint 6 C03-T12: placed unchanged, three static spouts hanging from the iron hooks of `cath-drip-cornice`, 4.2 m over the ground |
| Thunderforge | H3 Hammer Sweepers | `tf-hammer-sweeper` | 9.58 x 1.30 x 1.57 | 1,152 | a double-faced war hammer that turns about its origin, the axis of the hub on the ground (`swing`, axis y): drum, storm-blue handle with five gold bands along +x, black iron head 8.3 m out, a roller under it; nothing on it glows. Sprint 6 T04-T11: remodelled under the same name (the arm of 216 triangles was never placed) and placed twice |
|  |  | `tf-sweeper-heat` | 9.25 x 0.87 x 1.60 | 300 | the hot parts of the hammer (life entry, same frame, `swing` + `lamp`: tinted by the state): seams along the handle, both striking faces, the joints of the head, a ring round the drum. New with T04-T11 |
|  |  | `tf-sweeper-warn` | 8.79 x 0.00 x 8.31 | 54 | the fan on the road (`shadow`), 66 degrees on the -z side, radius 9.1 m, with the ticks of a dial. New with T04-T11 |
|  |  | `tf-sweeper-base` | 14.00 x 0.10 x 14.00 | 376 | ground ring (radius 7.0 m) in molten orange and iron black with a hub plinth; not placed (T04-T11: the fan and the painted field do its work) |
| Frostfire Run | H1 Thermal Vent Sequence | `ff-thermal-vent-plate` | 4.00 x 0.11 x 4.00 | 328 | a floor field (`lamp`): basalt plate, ice-cyan edge, a lava ring and an ice ring around a navy centre. Dim while idle, lit while it telegraphs and is live; the whole model is tinted, so the frame dims too. Not placed: F05-T09 uses `ff-thermal-field` instead |
|  | H4 Cinder Drifts | `ff-cinder-drift` | 16.0 x 0.44 x 9.0 | 516 | remodelled in F05-T12, see "Frostfire Run, the Cinder Drifts" below |
|  |  | `ff-cinder-drift-warn` | 8.40 x 0.01 x 4.40 | 48 | warning outline (`shadow`) in lava orange; not placed: F05-T12 warns with the ash on the shoulder |

**States** come from the shared hazard clock (`gimmicks.stage`, `life.lua`); a `-warn` layer is an outline or ring that `shadow` grows from the middle (25 % to 100 %) while the hazard telegraphs, holds at full size while it is live and shrinks while it retracts; the base stays visible in the cooldown. Movers use `axis x` (slide, `travel` = metres) or `swing` (axis x pendulum, axis y sweeper). No audio, no colour-only cue.

**Placement rules** (the entry `position.y` is the road height plus):

| Module | y offset | Why |
| --- | ---: | --- |
| bases and statics | 0 | origin on the ground |
| `iron-hot-grate-glow` | +0.035 | origin on the glow plane, above the slot floor, under the bar tops (0.05) |
| `iron-forge-grate-warn` | +0.062 | above the lattice (0.06) |
| `razor-gravel-warn` | +0.07 | above the slab (0.06); stones poke through |
| `razor-deck-rivets-warn` | +0.08 | above the plates (0.07) |
| `ff-cinder-drift-warn` | +0.08 | above the dune edge |
| `cath-stone-drip-warn` | +0.06 | above the flagstones (0.05) |
| `iron-resonance-hammer` | +10.16 | on the boom's pivot (`iron-hammer-boom` stands at 0, origin under the pivot) |
| `iron-scaffold-sweeper`, `tf-hammer-sweeper` | +0.1 | on the ring's hub plinth (I01-T11 places the Iron truss without the ring: 0, on the road; its fan `iron-sweeper-warn` +0.05; T04-T11 the Thunderforge hammer: 0, its fan +0.055) |
| `razor-cargo-slider` | +0.06 | on the track floor; its rest position is 3.0 m to one side, `travel` 6.0 |
| `razor-shutter`, `cath-organ-shutter` | 0 | rest position one panel width beside the opening (x -5.5 / -5.2), 0.75 / 0.85 m in front of the posts, `travel` 5.5 / 5.2 |

Each warn layer shares x, z and yaw with its base. A pendulum or sweeper entry needs a `swing` hazard in `track.json` (`arm`, `pivot`, `drop`, `amplitude`, `period`; today only `bell_pendulum` exists): that is the package's gameplay work (`T09`, `T11`).
Probe 2026-12-09: every module except `cath-drip-spout` stood on its own track, animated ones bound to an existing hazard of that track (`shadow`, `axis x`, `lamp`), the pendulum and sweepers in their rest pose; idle, late telegraph and active rendered in the engine at 1280x720, then removed again.
`iron-hot-grate` was also rendered at 1280x800 with the field.

## Thunderforge integration kit: pit bays, loading dock, deck trestle, sector signs, cableway (2026-10-14)

Fifteen original, project-authored CC0 modules (12,600 triangles in total) for the integration pass of `machine_reign`, modelled interactively through the Blender MCP in the live session, one scene per module (box, cylinder and beam builders with per-face colours written to a `FLOAT_COLOR` `Color` attribute, the
SECTOR lettering as a font curve evaluated to a mesh; no generator scripts in the repository, no third-party geometry, no `.blend` masters: the GLB is the source of truth). One `Surface` material, COLOR_0 only (no UVs), alpha = surface code (0 emissive: lamps, screen rows, the digit; .5 metal; .75 paint; 1 matte), origin on the ground, glTF +Z
(Blender -Y) is the front, exported with `use_selection=True`, `use_active_scene=True`, `export_vertex_color='NAME'` and read back with `tools/render_audit/glb_info.py`.

| Module | W x H x D in m | Triangles | What |
| --- | --- | ---: | --- |
| `tf-pit-cart` | 1.1 x 1.9 x 0.6 | 276 | a wheeled tool cart in a service bay: a red body with three steel drawers, a tray, a work lamp on a pole (emissive bulb) |
| `tf-pit-tyres` | 1.6 x 0.9 x 1.0 | 748 | two stacks of racing tyres (4 and 3, each tyre a little out of line, a yellow band on the top one) with light hub discs on a wooden pallet |
| `tf-pit-display` | 1.6 x 2.2 x 0.5 | 192 | a timing board on a post: a dark screen with five green time rows, amber lap marks and a red status bar (emissive) |
| `tf-loading-dock` | 24.6 x 9.4 x 6.6 (origin 4.3 m behind the front edge) | 2,124 | a raised steel loading dock: a deck 2.8 m up on braced columns with a hazard-striped edge, bollards, four roller doors with lamps and levellers under a canopy. It stands beside the Hammer ramps at the height of their lips |
| `tf-deck-support` | 18.1 x 11.0 x 5.0 | 828 | a 6 m steel trestle with X braces, a hazard-striped slab edge, a ladder and two floodlight masts: the crowd terrace `crowd-tf-a / -b` (16.4 x 3.8) stands on its top (observation deck) |
| `tf-sector-sign-1` ... `-8` | 3.0 x 5.4 x 0.7 | 624-744 | the SECTOR boards at the start of every section of the lap (1 Lightning Climb ... 8 Thunder Run): a dark board with the word SECTOR, the bolt emblem and a big glowing digit on a post, a hazard stripe under the board and a lamp on top |
| `tf-cableway` | 127.6 x 46.0 x 8.0 | 2,700 | the freight cableway across the valley: two 44 m lattice towers 120 m apart (X bracing, rings, the upper third banded red and white like the flare stacks because a dark lattice vanished into the fog, a cross arm with cable shoes, a red warning lamp on top) and a double cable between them at 40.6 m with amber marker lamps every 24 m, taut (no sag, so the car stays on it). Static, baked into the chunks |
| `tf-cable-car` | 10.8 x 6.7 x 4.6 (origin on the cable line) | 336 | the gondola that rides it: a carriage on both strands, two hangers, a freight gondola of 10.4 m with door seams, warm windows on both long faces and a red lamp on the roof. A life entry (`oscillate` along the cable, +-52 m, `deco_rank` .5: from MEDIUM up) |

Placed by `tools/asset_import/tracks/machine_reign_dress_pit.py` (`bay_props`: the cart, the tyres and the board stand inside every one of the twelve bays behind the counter wall, where no kart reaches, so none of them has a collider), `machine_reign_dress_cuts.py` (`loading_docks`: one dock each side of the ramps, on `tf-trestle` columns to the ground because
the Hammer plateau is a viaduct) and `machine_reign_dress_yard.py` (`observation_decks`, `sector_signs`) and `machine_reign_dress_life.py` (`cableway`: in the valley beside the cliff run and the bridge plateau, the cable across the road's heading and 30 m or more clear of every road).

## Cathedral Circuit integration kit: the stand crowds and the service bays (2026-10-14)

Five new original, project-authored CC0 modules and two re-exports for the gameplay and integration pass of `cathedral_of_ash`, modelled interactively through the Blender MCP in the live session (box, frustum and octagonal-prism builders with per-face colours written to a `FLOAT_COLOR`
`Color` attribute; no generator scripts in the repository, no third-party geometry, no `.blend` masters: the GLB is the source of truth). One `Surface` material, COLOR_0 only, alpha = surface code (0 emissive: candle flames, the timing board rows, the lamp bulb; .5 metal; .625 skin; .75 paint), origin on
the ground, glTF +Z is the front, exported with `use_selection=True`, `use_active_scene=True`, `export_vertex_color='NAME'` and read back with `tools/render_audit/glb_info.py` (the COLOR_0 values equal the authored ones).

| Module | W x H x D in m | Triangles | What |
| --- | --- | ---: | --- |
| `cath-stand-a` / `-b` (re-exported) | 20.2 x 12.6 x 10.3 | 356 / 332 | the grandstand of the start / finish straight, structure only: four tiers, the back wall with its dark panels, the beam with its six banners and the two spire towers. The 50 cone-and-cube figures that were baked into it (5.1k triangles of the old 5.5k) are gone |
| `crowd-cath-stand-a` / `-b` | 17.9 x 5.1 x 5.6 / 17.1 x 5.1 x 5.6 | 11,920 / 11,832 | the people on those tiers (68 / 66, same origin as the structure): legs, a tapered torso (long robe or short tunic), a head of eight sides a little larger than life, hair or a hood with cowl, two-segment arms with hands in nine poses (down, high, V, wave, clap, hold, photo, pump, one arm up), a candle with a glowing flame in some hands. Skin, hair and clothes are chosen from the palette of the stand itself; a life entry per stand (`crowd-cath-stand-*` is a crowd-class asset: thinned and rate-limited by the quality tier) |
| `cath-pit-cart` | 1.1 x 1.9 x 0.6 | 192 | a wheeled tool cart in the bay: a painted body, three steel drawers with handles, a tray, a work lamp on a pole with a glowing bulb |
| `cath-pit-tyres` | 1.6 x 0.9 x 1.0 | 404 | two stacks of racing tyres (4 and 3, each tyre a little out of line) with light hub discs on a steel pallet |
| `cath-pit-display` | 1.6 x 2.2 x 0.4 | 120 | a timing board on a post: a dark screen with five green time rows and a red status bar (emissive) |

Placed by `tools/asset_import/tracks/cathedral_dress_life.py` (`stand_crowds`, one life entry per stand, lifted by its own amplitude so the bob never sinks the feet into the steps) and `cathedral_dress_pit.py` (`bay_props`: the cart, the tyres and the board stand inside every service bay, behind the counter wall where no kart reaches).

## Iron Chorus gameplay kit: stage pyro and lifting road barriers (2026-10-13)

Four more original, project-authored CC0 modules (2,608 triangles in total) for the gameplay pass of `iron_chorus` (the stage pyro in the arena sweep and the two lifting road barriers of the Amp Canyon), modelled interactively through the Blender MCP in
the live session like the rest of the kit (one scene per module, box / prism / frustum builders with per-face colours written to a `FLOAT_COLOR` `Color` attribute, no generator scripts in the repository, no third-party geometry, no `.blend` masters: the GLB is the source of
truth). One `Surface` material, COLOR_0 only, alpha = surface code (0 emissive, .5 metal, .75 paint), origin as noted, glTF +Z is the front (the side that faces the road), exported with `use_selection=True`, `use_active_scene=True`, `export_vertex_color='NAME'` and checked with
`tools/render_audit/glb_info.py`. Colour language of the lap: hazard yellow and black for warnings, red-orange for danger (the flames, the bumper of the barrier), blue for hydraulics. Placed by `tools/asset_import/tracks/iron_chorus_hazards.py`.

| Module | W x H x D in m | Triangles | What |
| --- | --- | ---: | --- |
| `iron-flame-grate` | 4.7 x 0.22 x 5.3 | 1,052 | the pyro nozzle plate in the road edge (static): a hazard-striped frame round a dark field, a glowing manifold ring, a centre barrel and six ring barrels (all below 0.25 m, so a kart rolls over them and no collider is needed), two louvred side vents and the gas-line cover that runs under the barrier; origin at the centre of the footprint, the cover points to the barrier (-Z) |
| `iron-pyro-rack` | 3.1 x 2.0 x 1.9 | 684 | the gas rack behind the barrier (static): two red bottles with white bands on a hazard-edged plinth in a steel frame, an orange header with a valve wheel, a down-pipe to the nozzle plate and a yellow warning diamond; origin at the plinth centre |
| `iron-lift-barrier` | 4.8 x 1.6 x 6.6 | 372 | the lifting road barrier (life entry, `timed` + `axis y`): a steel block with a chamfered shoulder, three yellow chevrons on the top pointing at the road, flight-case corner protectors, a danger-red bumper with a glowing slot on the road side and guide bars on the long faces; origin at its underside, it sinks 1.7 m with its top 0.15 m under the asphalt |
| `iron-lift-pump` | 2.7 x 1.7 x 1.6 | 480 | the hydraulic unit behind the barrier (static): a blue oil tank, a pump block with a motor drum, two accumulators with red caps, orange pressure lines and a hazard panel; origin at the plinth centre |

The beacon posts of both traps are the `tf-beacon` module of the Thunderforge kit, registered for this track under its own catalog key (`iron-beacon`: a catalog entry belongs to one race collection); the flames are the existing `flame-big` and `flame-core`, stretched with the hazard.

## Thunderforge gameplay kit: hazards and background life (2026-10-13)

13 more original, project-authored CC0 modules (5,662 triangles in total) for the gameplay pass of `machine_reign` (the hammer press, the steam vents, the lightning arc, the rockfall and the background life), modelled interactively through the Blender MCP in the live
session like the rest of the kit (one scene per module, box / cylinder / frustum / beam builders with per-face colours written straight to a `FLOAT_COLOR` `Color` attribute, no generator scripts in the repository, no third-party geometry, no `.blend` masters: the GLB is the
source of truth). One `Surface` material, COLOR_0 only, alpha = surface code (0 emissive, .5 metal, .75 paint, 1 matte), origin as noted, glTF +Z is the front (the side that faces the road for the hazard hardware), exported with `use_selection=True`, `use_active_scene=True`,
`export_vertex_color='NAME'` and checked with `tools/render_audit/glb_info.py`. The colour language of the track: hazard yellow and black for warnings, red-orange for danger, steam and arc in a cold white-blue. Placed by `tools/asset_import/tracks/machine_reign_hazards.py`
and `machine_reign_dress_life.py`.

| Module | W x H x D in m | Triangles | What |
| --- | --- | ---: | --- |
| `tf-hammer-frame` | 4.4 x 18.0 x 10.8 | 444 | the press frame beside the barrier: a hazard-banded pillar, an arm and a housing 17 m up and a guide sleeve (9.5-14.4 m) that the rod of the head slides in at every height; origin at the pillar foot, the housing stands 6.8 m toward the road |
| `tf-hammer-head` | 5.1 x 11.1 x 8.1 | 444 | the hammer (life entry, `timed` + `axis y`): a hazard-banded block with a glowing die face, origin at its underside, and a 9 m rod; 8 m across the road, 5 m along it, up 6 m, down to 0.2 m |
| `tf-vent-stack` | 12.0 x 9.3 x 11.1 | 1,805 | the Steam Vent (Sprint 6 T04-T10, before: a single pipe stack): twin exhaust stacks on a steel console under the road edge, a pressure drum with an orange hand wheel, a header pipe that follows the bend of the barrier (14 degrees at x 1.5) and two fishtail nozzles over the barrier; the painted 12.0 x 7.5 m danger field on the road is part of the model, so field and hazard share one frame. Origin 2.2 m behind the inner face of the barrier; matte, nothing on it glows |
| `tf-vent-grate` | 12.0 x 0.1 x 7.2 | 120 | the lamps of the field (life entry, `lamp`; T04-T10, before: a 6 m grating): a line along its edge and nine slots, all red-orange; dim at rest, lit from the first moment of the warning until the steam is gone |
| `tf-steam-jet` | 1.7 x 1.0 x 1.7 | 380 | a billowing column of 19 flat, faceted puffs in a cool blue-grey that fades toward the head, 1 m tall, origin at the nozzle (life entry, `timed` + `grow` + `up`: stretched to 6 m). **Reworked 2026-11-20** (it was three white cones, 108 triangles, which read as a solid tooth against the night sky): same name, same size, same origin, the colour kept below the shader's white so the emissive gain and the bloom do not burn it out; since T04-T10 only Frostfire Run (`ff-steam-jet`) shows it; the steam of Thunderforge's vents is a GPU smoke field (`assets/processed/weather/wx_steam.glb` with `game/render/steam.vp`), no model of this kit |
| `tf-arc-coil` | 4.0 x 15.4 x 8.6 | 1,556 | the Thunder Coil (Sprint 6 T04-T09, before: a lattice mast): plinth with a hazard band on a console that hangs under the road edge (3.8 m), five storm-blue winding packs with gold rims round an open cage, toroid, boom with insulator chain and electrode 6.2 m toward the road and 9 m up; nothing on it glows by itself |
| `tf-arc-charge` | 1.1 x 1.0 x 1.1 | 28 | the core of the coil (life entry, `timed` + `grow` + `up` + `fill`): molten orange, 1 m tall, fills the four windows of the cage one per beat up to 6 m |
| `tf-arc-bolt` | 7.0 x 1.0 x 5.1 | 492 | the discharge (life entry, `timed` + `grow` + `up`): one trunk and eight arms from the electrode to the edge of the whole danger field and a crackling outline on the road, 1 m tall, stretched to the 9 m of the boom |
| `tf-rock-ledge` | 9.4 x 9.9 x 14.2 | 132 | an outcrop of the rock wall with a shelf 9.4 m up that reaches 8 m over the road edge: the seat of the falling rocks; the buttress stays behind the barrier |
| `tf-rock-fall` | 8.1 x 3.0 x 5.1 | 96 | the loose cluster (life entry, `timed` + `fall`): eight angular rocks, origin at the base |
| `tf-fall-shadow` | 7.9 x 0.1 x 5.2 | 86 | the warning patch under it (life entry, `timed` + `shadow`): a dark octagon with an ember rim and hatch bars that grows during the telegraph |
| `tf-rail-piece` | 3.4 x 0.3 x 20.0 | 276 | 20 m of single track with ballast and sleepers (static, chained end to end) |
| `tf-ingot-cart` | 2.2 x 2.7 x 6.3 | 376 | a flatcart with a load of glowing ingots (life entry, `oscillate` along its rail) |
| `tf-cargo-train` | 3.3 x 4.8 x 56.3 | 2,108 | a push-pull set: a locomotive at each end and four cars (life entry, `oscillate` along its rail line, far from the road) |

## Final polish kit: people, flags and the Thunderforge works (2026-10-12)

28 original, project-authored CC0 modules (82,052 triangles in total) made in the last pass over the five tracks, modelled interactively through the Blender MCP in the live session (one scene per
module, `People Kit - <name>` / `Thunderforge Kit 2 - <name>` and so on; box, frustum, round-prism and sphere builders with per-face colours; no generator scripts in the repository, no third-party
geometry, no `assets/source` input, no `.blend` masters: the GLB is the source of truth). Same contract as the other kits: one `Surface` material, COLOR_0 only (alpha = surface code: 0 emissive, .25 hair,
.5 metal, .625 skin, .75 cloth / paint, 1 matte), colours written straight to the `Color` attribute, origin on the ground centre, glTF +Z front, exported with `use_selection=True`, `use_active_scene=True`,
`export_vertex_color='NAME'` and checked with `tools/render_audit/glb_info.py` and `art_quality.inspect`.

**People.** Every spectator is built from a tapered torso, neck, head, two-segment arms with hands and (in the front row) trousers and shoes, about 1.78 m tall (1.66-1.86 m with a per-person
height), turned up to 0.3 rad off the road, in eight arm poses (down, wave, high, V, clap, pump, photo, hold) with a theme wardrobe: pilgrims (hoods, caps, robes in plum, navy, maroon and ash,
candle lanterns), forge crews (hi-vis vests with reflective bands, hard hats with head lamps, rain hoods and caps, hand lamps), clansfolk (fur collars, horned helmets, beards, axes and shields)
and punks (leather with studs, mohawks in neon colours, flares and phones). A terrace is three tiers (16 x 3.8 m, 43-47 people, 8.0-9.7k triangles) with a rail and two banner poles. It is a life asset
that bobs on the beat (`oscillate`, `crowd_entries` in `tools/asset_import/layout_life.py`), reserved with `Placer.spot` (it keeps the clearance of every prop and never stands inside the barrier line).

| Module | W x H x D in m | Triangles | What |
| --- | --- | ---: | --- |
| `crowd-cath-a` / `-b` | 16.4 x 4.6 x 3.8 | 8,840 / 8,120 | pilgrims on a stone terrace, a third of them with a candle |
| `crowd-tf-a` / `-b` | 16.4 x 4.6 x 3.8 | 8,520 / 8,016 | forge crews on a steel terrace with hazard-yellow rail |
| `crowd-ff-a` / `-b` | 16.4 x 4.6 x 3.8 | 9,452 / 9,672 | clansfolk on a timber terrace |
| `crowd-riot-a` / `-b` | 16.4 x 4.6 x 3.8 | 8,864 / 8,432 | punks on a black steel terrace with a red rail |
| `marshal-post-a` | 3.4 x 4.1 x 2.0 | 528 | two marshals in orange coveralls, one waves a yellow flag, a red fire box (static, `tools/asset_import/people.py`) |
| `cath-balcony-a` / `-b` | 18.4 x 22.9 x 7.1 | 768 / 696 | a crenellated stone balcony on pillars that run 20 m down to the paving: the footing for a terrace beside a raised road (top level with the deck underside) |
| `cath-flag-a` / `-b` | 2.8 x 9.2 x 0.3 | 104 each | iron pole, gothic banner with an organ-pipe mark (two pipes; a cross until Sprint 6 C03-T02, `tools/asset_import/emblem_swap.py`; animated: a yaw sweep about the pole) |
| `ff-flag-a` / `-b` | 3.9 x 8.7 x 0.3 | 80 each | timber pole, swallowtail pennant with two lozenges (two pale bars until Sprint 6 F05-T16, `tools/asset_import/emblem_swap.py`; animated) |
| `tf-windsock` | 5.0 x 9.6 x 1.2 | 140 | steel pole, orange and white sock (animated) |
| `tf-container-stack-a` / `-b` | 13.2 x 5.6 x 9.0 / 13.4 x 5.6 x 6.8 | 1,596 / 1,116 | shipping containers, two high, ribs, door ends |
| `tf-tank-farm` | 25.0 x 13.6 x 11.0 | 780 | three storage tanks with a catwalk ring, ladders and a manifold |
| `tf-floodlight-tower` | 6.4 x 25.4 x 3.8 | 756 | lattice tower with a bank of cold-white lamps |
| `tf-flare-stack` | 5.6 x 36.0 x 5.6 | 284 | stack with a service platform (the flame is a life entry) |
| `tf-warehouse` | 29.8 x 12.4 x 14.0 | 652 | hall with roller doors, lamps, a lit clerestory and roof vents |
| `tf-cooling-tower` | 31.0 x 44.3 x 31.3 | 780 | hyperboloid shell (the steam is a life entry) |
| `tf-pipe-rack` | 24.3 x 5.4 x 2.4 | 840 | three pipes on A-frames with a catwalk |
| `tf-ground-slag-a` / `-b`, `tf-ground-wet-a` / `-b` | 80 x 0.2 x 80 | 996 / 996 / 420 / 420 | slag with glowing cracks and wet concrete plates (visual only) |

Placement is in `tools/asset_import/tracks/cathedral_dress_crowd.py` and `cathedral_dress_fields.py` (balconies, terraces, banners, the plateau piers and arch gates, the ruined city on the paving),
`machine_reign_dress_yard.py` (terraces, yards, trackside works, windsocks, the valley works), `frostfire_run_dress_crowd.py` (terraces on rock plinths, pennants) and `razorline_dress_crowd.py`.

## Frostfire Run kit (2026-10-12)

127 original, project-authored CC0 modules (`ff-*`, 71,434 triangles in total) for the rebuilt track 5 (`frostfire_run`, shown as "Frostfire Run", the finale of the first demo), modelled interactively through the Blender MCP in the live session, one scene per module (box / cylinder / lofted-ring / tube builders with per-face colours and baked rock lighting: snow settles on the up-facing faces, shade tints blue in the cold half and warm in the fire, lava veins and glow faces are emissive; lettering from text curves converted to meshes; no generator scripts, no third-party geometry, no `assets/source` input). One `Surface` material, COLOR_0 only (alpha = surface code: 0 emissive, .5 metal, .625 skin, .75 paint / satin, 1 matte), origin on the ground centre, glTF +Z front, exported with `use_selection=True`, `use_active_scene=True`, `export_vertex_color='NAME'` and checked with `tools/render_audit/glb_info.py`. No `.blend` masters (safe mode forbids library writes, the GLB is the source of truth). Sprint 6 F05-T16 turned the parts of 25 modules that were wound inside out (`tools/asset_import/wind_outward.py`, same shape, colours and counts): the engine culls back faces, so they were holes. Run it with `--check` after an export; `tests/test_frostfire_winding.py` keeps the kit clean. Palette: frost (ice cyan and violet emitters, snow white, blue-grey rock, slate roofs) against fire (ember-orange and hot-yellow emitters, black basalt, iron and gold trim); none of the emissives hits the shader's amber accent code. Counts are measurements, not limits; the placement footprints are the `SIZE` table in `tools/asset_import/tracks/frostfire_run_dress.py` (measured from these GLBs).

| Group | Modules (W x H x D in m, triangles) |
| --- | --- |
| Start | `ff-start-gate` 65.1 x 51.0 x 11.2, 6,796 (frost tower and ice crown on the driver's left, fire tower and obsidian crown on the right, lintel with the FROSTFIRE emblem, FROST / FIRE lettering, both faces); `ff-barrier-a` 0.6 x 1.4 x 4.5, 180; `ff-barrier-b` 0.6 x 1.7 x 4.5, 252 (road wall kit: Norse timber rail with snow, rune-stone rail with glowing runes); `ff-stand-a` 22.0 x 9.3 x 8.8, 1,718; `ff-stand-b` 22.0 x 9.3 x 8.8, 1,766 (grandstands with a hooded crowd, frost and fire palette); `ff-platform-a` 12.2 x 9.0 x 6.6, 600; `ff-platform-b` 12.2 x 9.0 x 6.6, 576 |
| Rock and mountains | `ff-rock-wall-a` 34.7 x 34.0 x 12.2, 375; `ff-rock-wall-b` 33.8 x 37.0 x 12.7, 375; `ff-rock-wall-c` 34.5 x 40.0 x 11.7, 375; `ff-rock-pillar-a` 16.0 x 24.0 x 13.1, 194; `ff-rock-pillar-b` 17.7 x 24.0 x 15.4, 194; `ff-rock-pillar-c` 20.3 x 24.0 x 15.9, 194; `ff-spire-a` 9.5 x 40.0 x 8.3, 207; `ff-spire-b` 10.1 x 48.0 x 9.1, 207; `ff-boulder-a` 5.5 x 2.1 x 4.1, 47; `ff-boulder-b` 4.3 x 1.8 x 4.0, 47; `ff-boulder-c` 5.2 x 2.2 x 4.6, 47; `ff-peak-a` 132.6 x 110.0 x 109.6, 498; `ff-peak-b` 162.6 x 122.0 x 113.6, 498; `ff-peak-c` 181.1 x 134.0 x 132.8, 498; `ff-mesa-a` 162.3 x 28.0 x 86.7, 259; `ff-mesa-b` 96.9 x 22.0 x 62.6, 259; `ff-pine-a` 5.1 x 12.3 x 5.1, 189; `ff-pine-b` 6.0 x 15.7 x 6.0, 189 |
| Fire world | `ff-basalt-wall-a` 32.3 x 38.4 x 15.6, 396; `ff-basalt-wall-b` 31.6 x 38.8 x 16.7, 392; `ff-basalt-wall-c` 32.1 x 45.1 x 16.3, 404; `ff-basalt-pillar-a` 19.6 x 24.0 x 19.3, 134; `ff-basalt-pillar-b` 23.0 x 24.0 x 26.9, 132; `ff-vspire-a` 8.3 x 38.0 x 8.6, 188; `ff-vspire-b` 9.3 x 46.0 x 8.1, 188; `ff-volcano-a` 208.1 x 95.5 x 149.1, 242; `ff-volcano-b` 160.2 x 120.6 x 163.8, 242; `ff-lava-pool-a` 53.5 x 3.8 x 41.6, 485; `ff-lava-pool-b` 39.4 x 3.8 x 51.7, 485; `ff-lava-pool-c` 34.4 x 3.8 x 34.9, 485; `ff-lavafall-a` 16.6 x 40.1 x 12.9, 106; `ff-lavafall-b` 13.4 x 32.9 x 12.9, 86; `ff-steam-vent-a` 7.3 x 3.3 x 6.5, 110; `ff-steam-vent-b` 7.3 x 3.3 x 6.6, 110 |
| Ice world | `ff-icefall-a` 19.2 x 46.0 x 19.1, 335; `ff-icefall-b` 14.5 x 38.0 x 18.5, 307; `ff-icefall-grand` 90.6 x 72.0 x 52.8, 1,046; `ff-iceglow-wall-a` 35.0 x 36.0 x 12.4, 375; `ff-iceglow-wall-b` 33.7 x 40.0 x 11.7, 375; `ff-ice-slab-a` 26.4 x 5.9 x 15.2, 57; `ff-ice-slab-b` 23.4 x 6.0 x 15.1, 57; `ff-ice-slab-c` 26.7 x 4.9 x 18.4, 57; `ff-crystal-a` 7.4 x 8.4 x 5.8, 216; `ff-crystal-b` 6.7 x 10.4 x 10.2, 288; `ff-crystal-c` 11.1 x 12.6 x 12.7, 360 |
| Ground plates | `ff-ground-snow-a` 80.0 x 2.9 x 80.0, 200; `ff-ground-snow-b` 80.0 x 2.3 x 80.0, 200; `ff-ground-snow-c` 80.0 x 3.0 x 80.0, 200; `ff-ground-ice-a` 70.0 x 0.5 x 70.0, 144; `ff-ground-ice-b` 70.0 x 0.5 x 78.6, 144; `ff-ground-basalt-a` 83.8 x 1.7 x 80.0, 308; `ff-ground-basalt-b` 87.8 x 1.4 x 80.0, 308 (flat, tapered edges, so the ground has form instead of a flat floor) |
| Landmarks | `ff-dragon-maw` 129.7 x 121.1 x 97.1, 3,350; `ff-valhalla-hall` 114.0 x 78.0 x 56.2, 1,934; `ff-icefall-grand` 90.6 x 72.0 x 52.8, 1,046; `ff-bone-arch` 12.8 x 11.2 x 2.4, 252; `ff-longship` 8.4 x 12.7 x 26.0, 556; `ff-brazier-big` 7.6 x 9.8 x 7.6, 200; `ff-totem-a` 2.2 x 6.2 x 2.2, 260; `ff-totem-b` 2.2 x 6.2 x 2.2, 260 (the Dragon's Maw is a horned skull the road runs through: ribs in frost-blue at the mouth turn ember-orange in the throat) |
| Routes | `ff-sign-high` 8.3 x 8.5 x 0.7, 3,120; `ff-sign-low` 8.3 x 8.5 x 0.7, 2,876; `ff-sign-leap` 8.6 x 8.5 x 0.7, 3,900; `ff-sign-glacier` 8.5 x 8.5 x 0.7, 4,460; `ff-high-portal` 19.9 x 15.6 x 2.0, 3,306; `ff-high-post` 0.5 x 3.2 x 0.6, 60; `ff-trestle` 11.7 x 11.2 x 2.0, 132; `ff-leap-gate` 21.8 x 19.4 x 3.8, 2,308; `ff-leap-torch` 2.4 x 9.4 x 2.4, 102; `ff-landing-light` 1.3 x 3.8 x 1.3, 64; `ff-rune-monolith-a` 4.8 x 12.4 x 2.8, 242; `ff-rune-monolith-b` 4.8 x 12.4 x 2.8, 242; `ff-bridge-norse` 7.0 x 8.5 x 30.4, 776; `ff-bridge-iron` 10.0 x 9.8 x 40.0, 636; `ff-bridge-broken-a` 7.2 x 3.6 x 15.5, 240; `ff-bridge-broken-b` 7.2 x 3.6 x 11.4, 216 |
| Road furniture | `ff-chevron-l` 3.4 x 4.2 x 0.3, 148; `ff-chevron-r` 3.4 x 4.2 x 0.3, 148; `ff-torch-post` 0.8 x 9.9 x 3.6, 216; `ff-rune-post-a` 0.9 x 3.3 x 0.9, 120; `ff-rune-post-b` 0.9 x 3.3 x 0.9, 120; `ff-beacon` 0.6 x 2.4 x 0.6, 56; `ff-sign-ice` 4.0 x 5.7 x 0.5, 256 (warning triangle with a snowflake before every ice zone, docs/visibility.md; added 2026-12-08); `ff-brazier` 1.6 x 2.2 x 1.6, 184; `ff-banner-a` 3.2 x 11.9 x 0.3, 180; `ff-banner-b` 3.2 x 11.9 x 0.3, 156; `ff-banner-c` 3.2 x 11.9 x 0.3, 180; `ff-pennant-line` 40.6 x 15.0 x 0.6, 404 (two poles with a catenary of pennants, the bunting over the road); `ff-snow-bank-a` 13.7 x 2.0 x 4.2, 115 and `ff-snow-bank-b` 14.5 x 2.0 x 4.8, 115 (drifted snow along the guard rails, no collision) |
| Pit lane | `ff-pit-wall-a` 6.1 x 1.5 x 1.2, 84; `ff-pit-wall-b` 6.2 x 3.4 x 1.2, 144; `ff-pit-wall-c` 6.0 x 1.0 x 1.1, 36; `ff-pit-wall-nose` 4.0 x 1.2 x 1.2, 36; `ff-pit-bay-end` 1.1 x 6.0 x 8.6, 24; `ff-pit-gantry-entry` 13.6 x 11.1 x 2.3, 1,668; `ff-pit-gantry-exit` 13.6 x 11.1 x 2.3, 892; `ff-pit-sign-entry` 5.8 x 4.8 x 0.5, 336; `ff-pit-sign-lane` 3.2 x 2.7 x 0.3, 432; `ff-pit-lamp` 3.1 x 11.7 x 1.2, 68; `ff-pit-post` 0.3 x 1.2 x 0.3, 32; `ff-pit-crew-a` 1.4 x 1.8 x 0.7, 120; `ff-pit-crew-b` 1.1 x 1.8 x 0.5, 112; `ff-pit-bay-sign-1..12` 2.9 x 1.9 x 0.3, 60-820 (digits as geometry) |
| Far field | `ff-far-tower-a` 13.0 x 85.0 x 13.0, 224; `ff-far-tower-b` 10.4 x 109.3 x 10.4, 218; `ff-far-fortress-a` 82.4 x 54.0 x 14.4, 450 (watch towers and a fortress for the horizon, no collision) |

Composition notes: the lap is dressed by climate (`heat`, 0 frost to 1 fire, see `frostfire_run_dress.py`): the start gate, stands, banners and pit complex; the Frozen Fang (ice walls, icefalls, crystals, frozen lake plates, rune posts, pines); the Split Rune Pass (route boards, rune monoliths, the grand icefall behind the Low Road's outer bend, the High Road's portals, lantern posts and timber trestles); the Dragon's Maw (the skull, bone ribs, braziers, totems, stands, lava and steam at the throat); the Inferno Rift (basalt walls, lava lake under the gap, lava falls, the Hellfire gate, torches and landing lights, piers, stands on the rim); the Collapse (glowing ice walls, slabs, crystals, vents, the Glacier gate and crevasse walls); Valhalla (the hall on its mesa, the stranded longship, banners, braziers, stands on plinths along the descent); the world (ground plates, cliffs, pillars, spires, mountains, volcanoes, far towers). Everything is placed node-relative by the generator, so retuning the lap moves the scenery with it. The sky is the generated `frostfire-dual` cubemap (`tools/render_audit/skyboxes.py frostfire_dual`), the snow sprite `assets/processed/fx/snow.png` comes from `tools/render_audit/fx_sprites.py`.

### Frostfire Run rescue-pass modules (2026-10-14)

12 further original CC0 modules (`ff-*`, 5,608 triangles in total), built the same way as the kit above (live Blender MCP session, one scene per module, one `Surface` material, COLOR_0 only, origin on the ground, glTF +Z front, `use_selection=True`, `use_active_scene=True`, `export_vertex_color='NAME'`; read back with `tools/render_audit/glb_info.py` and `tools/validation/art_quality.py`; the placement footprints are in the `SIZE` tables of `frostfire_run_dress.py` and `frostfire_run_hazards.py`).

| Group | Modules (W x H x D in m, triangles) |
| --- | --- |
| Hellfire Leap, the remains of the destroyed bridge (**both replaced by F05-T07, see below**) | `ff-leap-takeoff` 11.5 x 11.2 x 19.9, 1,044 (the take-off abutment under the ramp: stepped masonry, a broken arch rib, torn timber beams, parapet fragments outside the deck edge; origin at the foot of the ramp, the stone lies below the deck, so a kart only ever touches the ramp plank); `ff-leap-landing` 11.3 x 10.6 x 14.4, 768 (the counterpart at the far end of the gap, the stub of the old bridge under the landing platform) |
| Hazards | the ice jaws `ff-ice-ledge`, `ff-ice-fall` and `ff-ice-shadow` were remodelled for [the Icefall Signals](#frostfire-run-the-icefall-signals-sprint-6-f05-t11-2026-12-28); `ff-vent-grate` 6.0 x 0.15 x 7.5, 672 (fissure plate with a hazard border and glowing slots, the lava vent until F05-T09, no longer placed); `ff-steam-grate` 6.0 x 0.15 x 7.5, 672 (grate with orange and cyan slots, where lava meets ice); `ff-vent-stack` 3.0 x 6.6 x 2.9, 268 (the stack beside the barrier the column rises from) |
| Background life | `ff-dragon-eye` 5.7 x 4.6 x 0.35, 86 (cat eye laid over the glowing plates of the skull, `pulse`); `ff-avalanche` 33.4 x 16.1 x 21.4, 168 (rolling snow cloud on a far peak, `scroll`) |
| Moving chain | `ff-chain-bowl` 2.1 x 7.1 x 2.1, 324 (a chain of 13 links with a bridle and an iron fire bowl with emissive flames; **the origin is the pivot at the top ring**, the model hangs 7 m below it: the life entry `sweep` swings it about its z axis; hangs from the lintels of the Valhalla arches, scaled x0.75) |
| Finale | `ff-valhalla-arch` 42.6 x 18.0 x 7.4, 1,078 (a gate of two stone towers (at +-17.5 m) and a lintel over the descent; placed twice, scaled x1.3 across, with a collision box per tower and flames on the towers) |

Reworked in the same pass: `ff-iceglow-wall-a/b` (the orange window plates are inset to 52 % of the wall and the rings around them are ice coloured, so the wall reads as ice with fire behind it instead of a lit panel), and a gentle lift of the darkest vertices of the black basalt and obsidian (`ff-basalt-wall-a/b/c`, `ff-basalt-pillar-a/b`, `ff-vspire-a/b`, `ff-volcano-a/b`, `ff-lavafall-a/b`: +(0.040, 0.036, 0.058) times the vertex's darkness), so the fire half of the track never shows a black mass against the dusk sky. The hazard jets, the beacon lamp and the steam column reuse existing modules through the presentation catalog (`flame-riot`, `flame-riot-core`, `tf-beacon`, `tf-steam-jet`).

### Frostfire Run, the two fires (Sprint 6 F05-T02, 2026-12-27)

Three further original modules, built the same way (live Blender MCP session, one scene per module, one `Surface` material, COLOR_0 only, origin on the ground, glTF +Z front, no `.blend` master):

| Module | W x H x D in m, triangles | What it is |
| --- | --- | --- |
| `ff-horn-frost` / `ff-horn-fire` | 11.5 x 16.4 x 7.8, 820 / 11.1 x 16.4 x 7.8, 802 | giant war horn on a stone stave, the bell faces the oncoming driver and reaches 7 m to model +x (frost, the driver's left) or -x (fire); glowing strokes along the tube, a glow deep in the bell |
| `ff-ember-wave` | 21.9 x 10.0 x 2.3, 442 | thirteen basalt columns whose heights stand like a sound wave, a tapering ember seam on three sides of each |

Ornaments reworked, bodies unchanged: `ff-start-gate` 7,016 triangles (snowflakes on the frost tower, flames on the fire tower and the cloths), `ff-leap-gate` 2,460 (a flame on each pillar), `ff-rune-monolith-a/b` 230 (half staves instead of
crosses), `ff-barrier-b` 192 (a diamond, half ice and half ember), `ff-banner-a` 208 (flame), `ff-banner-c` 180 (half ice shard, half flame). `tests/test_frostfire_emblems.py` searches the whole kit for crosses.

### Frostfire Run, the Twin Dragon Stage (Sprint 6 F05-T03, 2026-12-27)

| Module | W x H x D in m, triangles | What it is |
| --- | --- | --- |
| `ff-dragon-stage` | 56.2 x 37.3 x 16.8, 5,714 | concert stage on a longship that lies across ice and basalt; bow and stern are two dragon necks (model -x ice, +x basalt) whose heads face each other over a lighting truss, a split sail (snowflake / flame), two speaker stacks, two war drums, eight plain shields |
| `ff-hall-a / -b` | 21.5 x 14.0 x 11.3 / 21.5 x 14.5 x 11.6, 1,095 / 1,051 | a vault of the Thermal Hall (F05-T04): seven rows under a snow-covered barrel roof, a cold arch of light toward the road, radiators at the back, a glass parapet with a row of light bars; a snowflake or ice crystals on the crown. Segments of 21 m share their columns |
| `ff-hall-end` / `ff-ice-crown` | 1.1 x 11.8 x 10.3 / 5.0 x 9.4 x 5.0, 172 / 136 | the frame at an open end of the hall / a crystal of steel and ice at its heads |
| `ff-lookout` | 13.9 x 7.2 x 5.0, 378 | a lookout of three rows behind a wall of stone and glass, snow roof, a flame on the gable |
| `ff-glacier-gate` | 24.6 x 16.0 x 64.0, 1,507 (was a free-standing gate of 18.2 x 12.1 x 4.5, 4,298) | the ice tunnel of the Glacier Cut (F05-T05), modelled on the line of the route: **origin on the lane at the middle of the ice (route point 12), +Z along the straight from the first to the last route point**, so it fits this route only. A faceted shell 8.7 m high and about 9 m wide with four window bays and two roof openings on the side of the loop, a band of cold light and icicles at both mouths, the name on a board that faces the driver, five chevron boards on the outer wall, three ember cracks on the fire side, ledges between the drawn barrier and the shell, and the ice floor of the rule `ice` (points 7 to 17, 4.5 m wide between the kerbs) with a snowflake where it begins |
| `ff-vent-causeway` | 17.0 x 17.0 x 59.7, 1,006 | the Lava Vent Bypass (F05-T06), modelled on the line of the route: **origin on the lane at route point 8, +Z along the lane**, so it fits this route only. Folded basalt columns from the lane down to the ground of the rift (6 m), a dark bed under the steel plates, ember seams, a portal of six columns at the first heat field with the name board (11.8 x 3.9 m, turned 12 degrees toward the road) and a dark signal field on each side of it, ice-blue chevrons on the half of the lane that is never hot |
| `ff-lava-kettle` | 18.0 x 5.7 x 29.8, 738 | the kettle beside the bypass: a rock rim with crusted lava 2.8 m above the ground and two spills; its rim ends below the lane, so the road behind it stays in view. Origin on the ground |
| `ff-vent-heat` / `ff-vent-heat-glow` | 4.0 x 0.05 x 8.9 / 3.0 x 0.01 x 7.6, 126 / 236 | the iron plate of a heat field with a red-orange and black border / its six glowing slots (an animated part: `lamp` + `glow` with the clock of the field) |
| `ff-vent-lamp` | 0.8 x 1.0 x 0.02, 42 | the signal flame of the portal, front = -Z; one per field, the left one for the left half |

Built the same way as the modules above (live Blender MCP session, one `Surface` material, COLOR_0 only, origin on the ground, glTF +Z front, no `.blend` master). Export with `export_vertex_color='NAME'` and `export_vertex_color_name='Color'`: with `'ACTIVE'`
and no render colour set, Blender 5.3 writes a white COLOR_0 and moves the colours to COLOR_1.

### Frostfire Run, the Frostfire Leap (Sprint 6 F05-T07, 2026-12-27)

Built the same way (live Blender MCP session, one `Surface` material, COLOR_0 only, no `.blend` master). `ff-leap-takeoff` and `ff-leap-landing` keep their file names and replace the remains of the destroyed bridge.

| Module | W x H x D in m, triangles | What it is |
| --- | --- | --- |
| `ff-leap-takeoff` | 14.9 x 8.2 x 15.3, 620 | the fire platform: folded basalt columns, embers behind the joints, a slab at deck level, the sloping body **under** the ramp plank, plinths for the climbing parapets, four fire slots under the lip; origin on the deck at the foot of the ramp, +Z = driving direction. Nothing may stand over the plank (`tests/test_frostfire_leap.py`) |
| `ff-leap-landing` | 17.6 x 11.7 x 15.1, 580 | the frost platform: frosted columns, a lintel with icicles and a line of light under the edge, the painted landing field 7.5 to 9 cm over the deck, an ice crystal of 5.6 m on each side; origin on the deck under the landing edge |
| `ff-leap-rail` / `ff-leap-rail-frost` | 0.7 x 2.1 x 4.0, 86 / 122 | the parapet of the deck, before and behind the gap; +X looks at the lane, the collider is .5 m thick around the origin, scaled in Z to the length of its place |
| `ff-leap-gate`, `ff-sign-leap` | bodies unchanged, 1,940 / 1,760 | the new name, FROST in ice blue, FIRE in orange, LEAP in gold; the lettering of the sign no longer runs over its frame |

### Frostfire Run, the Glacier Shelf Hop (Sprint 6 F05-T08, 2026-12-27)

Built the same way (live Blender MCP session, one `Surface` material, COLOR_0 only, no `.blend` master). All five are modelled in one frame, **origin on the deck in the middle of the road at the lip of the risk ramp (node `summit`), +Z = the direction of the ramps, +X = the driver's left**, so they fit this place only.

| Module | W x H x D in m, triangles | What it is |
| --- | --- | --- |
| `ff-shelf-crevasse` | 9.1 x 6.0 x 26.5, 438 | the crevasse: faceted ice walls that darken with the depth, glowing cracks, broken plates on a glowing bed 6 m down, a line of light and icicles under the edge of the landing. The colliders come from `deck_gaps` in the track data, not from the model |
| `ff-shelf-glacier` | 16.1 x 24.3 x 34.6, 613 | the glacier around it: the body under the deck down to 17 m, snow and ice crystals of 3 to 7 m behind the barrier, the rail of the free lane (snow cap, ember slit towards the lane) |
| `ff-sign-hop` | 9.4 x 7.6 x 1.4, 328 | the name board on a mast behind the barrier beside the lip, at the height of the camera, turned .2 rad towards the approach. Origin at the foot of the mast, front = -Z |
| `ff-landing-frost` / `ff-landing-safe` | 6.2 x 1.8 x 24.6 / 12.4 x 0.5 x 53.0, 132 / 64 | the painted fields behind the two ramps, 5 to 7 cm over the road and following its slope: a frozen field with a snowflake where a fast kart comes down / two lines and quiet arrows, with three more in the free lane between the ramps |

### Frostfire Run, the Thermal Vent Sequence (Sprint 6 F05-T09, 2026-12-27)

Built the same way (live Blender MCP session, one `Surface` material, COLOR_0 only, no `.blend` master). Both share one frame: origin on the road in the middle of the field, +X = toward the barrier, +Z = down the road. The placement scales them to the reach of the row and turns the right half by 180 degrees.

| Module | W x H x D in m, triangles | What it is |
| --- | --- | --- |
| `ff-thermal-field` | 11.35 x 0.05 x 9.0, 148 | the static floor plate, 3 to 5 cm over the road: dark bed, twelve pairs of basalt slabs with open slits between them, an orange and black border on the three sides without a barrier. Every face has the surface code .75 (paint): snow lies on matte faces only, so the warm field stays clear in heavy snow |
| `ff-thermal-field-glow` | 342 | the glow in the slits, a flame shape per slit, surface code 0 (light); life entry `timed` with `lamp` (dull red while it warns) and `glow` (yellow while it is hot) |

### Frostfire Run, the Icefall Signals (Sprint 6 F05-T11, 2026-12-28)

Hazard H3 on the inside of the left bend after the frozen lake. The ledge and the crack share one frame (origin 2.4 m behind the barrier, +z toward the road, x along it, the driver comes from -x: a ledge on the right side of a road needs a mirrored crack). Zone, ring and ice have their origin in the middle of the marked zone, +x toward the barrier, +z down the road; the entries of zone and ring carry the `pitch` of the road. No collider: the ice hits by its zone (`gimmicks.lua`).

| Module | Size (m), triangles | What it is |
|---|---|---|
| `ff-ice-ledge` | 10.5 x 13.3 x 16.0, 312 | static: a faceted cliff with a frozen fall and a shelf of ice that reaches 10.5 m over the road, 9.6 m high, fangs on the rim, snow on top |
| `ff-ice-field`, `ff-ice-field-verge` | 8.0 / 3.2 x 0.05 x 6.4, 62 / 35 | static: the marked zone, dark ice with an orange and black border on the three open sides and icicles as the picture of what comes down. Paint has the surface code .75, so no snow lies on it |
| `ff-ice-crack` | 0.01 x 2.0 x 9.1, 29 | the crack in the side of the shelf, red-orange light (surface code 0); life entry `timed` with `grow`, `fill` 4 and `hide`: a quarter more on every beat of the warning |
| `ff-ice-shadow`, `ff-ice-shadow-verge` | 7.2 / 2.7 x 0 x 5.8, 42 / 24 | the ring that grows on the zone while it warns, red-orange light (it was ice blue, the colour of "safe" on this track); life entry `timed` / `shadow` |
| `ff-ice-fall`, `ff-ice-fall-verge` | 7.4 / 3.1 x 4.1 x 4.3, 148 / 98 | the mass of ice that falls: a slab on its own fangs with broken shards on top; life entry `timed` / `fall` |

### Frostfire Run, the Cinder Drifts (Sprint 6 F05-T12, 2026-12-28)

Hazard H4 on the outside of the basalt bend after the leap. Bed and drift lie on the climb (the entries carry `pitch`, and `seat` in `frostfire_run_hazards.py` lifts them 1 cm clear of every road slab). No collider: the ash acts by its zone (`gimmicks.lua`). The flying embers are the point field `assets/processed/weather/wx_cinders.glb` (`weather_volumes.py`, shader `game/render/cinders.vp`).

| Module | Size (m), triangles | What it is |
|---|---|---|
| `ff-cinder-bed` | 8.9 x 0.02 x 16.0, 199 | static: the painted floor of a field, +x toward the barrier, +z down the road; dark basalt, an orange edge on the open sides, two wind waves. Paint has the surface code .75, so no snow lies on it |
| `ff-cinder-drift` | 16.0 x 0.44 x 9.0, 516 | the ash, origin at the foot of the barrier, +z into the road, x along it, its back bent with the bend: five dunes (.50 m at the barrier, .25 m on the asphalt), bright windward sides and dark troughs, a burning front and burning ends (surface code 0); life entry `timed` with `grow`, `hide` and `settle` |
| `ff-cinder-scree` | 9.3 x 16.7 x 6.9, 256 | static: basalt columns with lava seams and a slope of ash behind the barrier, the place the ash comes from; it reaches 11.5 m down into the rift |

### Frostfire Run, the thermal service of the pit lane (Sprint 6 F05-T13, 2026-12-28)

What makes the twelve service bays warm, readable and Frostfire's own. Everything is baked into the chunks `c01_start`, `c18_valhalla` (the entry) and `c19_pit`; no collider, no life entry, no letters, no runes, no crosses. The parts of a bay have +Z toward the lane and +X toward the arriving driver, the number plates +Z toward the arriving driver and +X into the hall. No masters: the GLB files are the source.

| Module | Size (m), triangles | What it is |
|---|---|---|
| `ff-pit-floor` | 10.0 x 0.06 x 4.3, 388 | heated floor of one bay, origin on the lane level 6.6 m beside the centre line: hexagonal basalt tiles, the yellow box lies free in a groove, a serpentine pipe with the turquoise water of the hot spring (surface code 0). The tiles have the surface code .75, so no snow lies on them; nothing on the floor is red or orange, that means danger on this track |
| `ff-pit-canopy` | 10.0 x 1.6 x 2.7, 390 | canopy over crew and hall side of the box, origin on the ground at the hall front: struts, ribs, two heat lamps, a rim of ice blue and orange lights, snow with equal ends (the twelve join without a step), icicles; lowest point 6.2 m |
| `ff-pit-hex-1` ... `-12` | 1.7 x 2.3 x 0.2, 92-284 | hexagonal number plate under the canopy, origin in the middle of the plate: ice white number on black basalt, rim half frost and half fire, two rods up to the canopy, snow on the upper edges. The digits are those of `ff-pit-bay-sign-1` ... `-12`, scaled |
| `ff-pit-stake` | 0.3 x 3.0 x 0.3, 136 | snow stake with orange and white bands and an ice blue lamp |
| `ff-pit-edge-bed` | 5.0 x 0.08 x 1.2, 60 | heated bed of the orange lane edge, origin in the middle of the line, +Z into the lane; scaled along X to the piece of the lane it follows. Five basalt slabs with cut corners, nearly black with the surface code 0 (no snow and no sheen, dark from every side), the turquoise pipe (code 0), and a filling in the colour of the line (`pit_edge`, 1.0 .48 .14) 8 mm under the paint |
| `ff-pit-warmer` | 2.2 x 1.7 x 0.9, 680 | rack that warms four tyres between glowing plates, three more lie on top |
| `ff-pit-boiler` | 1.2 x 3.3 x 1.2, 260 | boiler of the hot spring on a basalt foot, fire behind a barred window, pipes to the wall |
| `ff-pit-sledge` | 1.7 x 1.8 x 0.8, 302 | tool chest on steel runners with a tyre and a work lamp |
| `ff-garage` | unchanged geometry | the 87 triangles of its floor got the surface code .75 (was 1): snow no longer lies inside the hall |

### Frostfire Run, the Ice Bridge Winds (Sprint 6 F05-T10, 2026-12-28)

Hazard H2 on the climb of the High Road. Every module has its origin on the middle of the deck (the board and the masts: at the height of the deck), +x to the driver's left (the lee), +z the way the karts drive; the entries carry the `pitch` of the climb. No collider: the edge of the deck stays open. The gust itself is no Blender model but the point field `assets/processed/weather/wx_spindrift.glb` (`weather_volumes.py`, shader `game/render/spindrift.vp`).

| Module | Triangles | What it is |
|---|---|---|
| `ff-wind-field` | 556 | static: painted ice on the lee half (from 0.4 m left of the middle to the kerb, 12 m), white arrows toward the edge, a red and black kerb cap, four lamp stakes outside the kerb. Paint has the surface code .75, so no snow lies on it |
| `ff-wind-edge` | 68 | the light in the kerb and the stakes, surface code 0; life entry `timed` with `lamp` (pulses red while it warns) and `glow` (orange while it blows) |
| `ff-wind-fins` | 186 | static: torn ice blades on the windward edge, outside the kerb: they show where the wind comes from and why the half behind them is calm |
| `ff-wind-pole` | 88 | a mast bolted to the outside of the deck |
| `ff-wind-pennant` | 32 | a red and white streamer (life entry `timed` + `swing`), hangs while it is calm, stands out while it blows; four of them, two at the field, two on the first portal |
| `ff-wind-sign` | 108 | the dark board under the first portal, 3 m clear of the deck |
| `ff-wind-rune` | 24 | three arrows on the board (life entry `timed` + `lamp`); plain arrows, no runes, whatever the file name says |

## Thunderforge kit (2026-10-11)

81 original, project-authored CC0 modules (`tf-*`, 71,389 triangles in total, the three sky bolts included) for the rebuilt track 4 (`machine_reign`, shown as "Thunderforge"), modelled
interactively through the Blender MCP in the live session, one scene per module (box / cylinder / beam / prism / lofted-ring builders with per-face colours, lettering from text curves
converted to meshes, rock lighting baked into the face colours; no generator scripts, no third-party geometry, no `assets/source` input). One `Surface` material, COLOR_0 only
(alpha = surface code: 0 emissive, .5 metal, .625 skin, .75 paint, 1 matte), origin on the ground centre, glTF +Z front, exported with `use_selection=True`, `use_active_scene=True`,
`export_vertex_color='NAME'` and checked with `tools/render_audit/glb_info.py`. No `.blend` masters (safe mode forbids library writes, the GLB is the source of truth). Palette: cold storm
blue and dark steel, forge-orange emitters (alpha 0, they bloom), hazard yellow and black paint; none hits the shader's amber accent code. Counts are measurements, not limits; the
placement footprints are the `SIZE` table in `tools/asset_import/tracks/machine_reign_dress.py`.

| Group | Modules (W x H x D in m, triangles) |
| --- | --- |
| Start | `tf-start-gate` 44.6 x 32.1 x 7.0, 9,332 (steel gate with a lit THUNDERFORGE sign on both faces and the bolt emblem, the sign side faces the grid); `tf-barrier-a / -b` 0.6 x 1.5 x 4.5, 264 / 300 (road wall kit) |
| Rock and mountains | `tf-rock-column-a / -b / -c` 17.6 x 24 x 19.2 / 22.6 x 24 x 24.7 / 14.3 x 24 x 13.5, about 100 each; `tf-rock-wall-a / -b / -c` 26 x 30-38 x 14-19, 226 each; `tf-rock-boulder-b` 4.1 x 2.2 x 4.2, 20; `tf-peak-a / -b / -c` 186 / 168 / 221 m wide, 313-410 (far peaks, scaled per distance) |
| Road furniture | `tf-chevron-l / -r` 3.3 x 4.3 x 0.7, 132; `tf-lamp-post` 1.0 x 10 x 3.4, 116; `tf-pylon` 18 x 37.3 x 5.8, 1,016 (lightning pylon); `tf-beacon` 0.8 x 2 x 0.8, 140 (warning light); `tf-sign-jump` 4.3 x 4.5 x 0.6, 2,612 |
| Pit lane | `tf-pit-wall-a / -b / -c / -nose` 252 / 372 / 156 / 108; `tf-pit-bay-end` 120; `tf-pit-bay-sign-1..12` 2.9 x 1.9 x 0.3, 600-1,376 (digits as geometry); `tf-pit-gantry-entry / -exit` 13.2 x 10.8 x 2.0, 1,404 / 1,008; `tf-pit-sign-entry / -lane` 408 / 468; `tf-pit-lamp` 176; `tf-pit-post` 96; `tf-pit-crew-a / -b` 260 / 204 |
| The Forge | `tf-forge-portal` 36.8 x 36.6 x 8.4, 4,036; `tf-forge-rib` 28.4 x 17.2 x 2.4, 960; `tf-forge-wall-a` 1.7 x 7.8 x 12.2, 276; `tf-cut-gate` 12.6 x 10 x 4.0, 800 (gate of the Anvil Passage; the lettering read FURNACE CUT until T04-T05); `tf-forge-machine-a / -b / -c` 204 / 512 / 280; `tf-crucible` 25.4 x 46.5 x 28.6, 2,496; `tf-blast-furnace` 45.4 x 52.6 x 41.7, 1,936; `tf-stack-a / -b` 10 x 71 / 8.4 x 55, 512 each; `tf-silo-cluster` 1,428; `tf-hall-block` 420; `tf-pipe-bridge` 53 x 26.6 x 8, 2,184; `tf-crane-gantry` 46.4 x 37.1 x 5.8, 860; `tf-slag-heap` 456; `tf-lava-pool-a / -b` 424 each; `tf-lava-fall` 744; `tf-foundry-deck` 60 x 32.5 x 36.2, 3,336 |
| Cuts and jumps | `tf-bridge-truss` 576; `tf-bridge-broken-a / -b` 10.9 x 8.4 x 12.9, 480 each; `tf-bridge-pier` 8.8 x 22 x 8.8, 240; `tf-hammer-gantry` 31 x 22.1 x 4.0, 2,808 (gate of the Anvil Hop; the middle board read HAMMER until T04-T08); `tf-trestle` 192; `tf-tunnel-portal` 30 x 17.3 x 5.8, 4,096 ("MAINTENANCE - AUTHORIZED CREW ONLY"); `tf-tunnel-segment` 9.7 x 7.2 x 10, 376 |
| Light axes (Sprint 6 T04-T02) | `tf-axis-hammer` 6.1 x 14.0 x 3.0, 416 (riveted mast with gold ornaments and a pale steel war hammer head); `tf-axis-shield` 4.6 x 14.5 x 3.0, 400 (the same mast in electric white with a storm-blue kite shield: cross band, boss, no bolt); `tf-forge-crest` 37.1 x 22.2 x 1.0, 818 (a leaning gold hammer on a round plate of black iron, the kite shield, and the ornament arch, in the frame of `tf-forge-portal`, placed with the portal's position and scale). Hammer and gold stand on the driver's left, shield and blue on the right; plain geometric ornaments, no letters, no runes; baked into the chunks behind the barrier, no collision |
| The Forge Stage (Sprint 6 T04-T03) | `tf-forge-stage` 44.0 x 36.2 x 15.8, 4,150 (a war hammer standing on its handle: the head is the roof, the handle the back wall between two speaker walls of twelve cabinets, a box truss with nine lamps, two lattice towers, an anvil with a drum kit, two lower wings on trestles); `tf-storm-coil` 7.9 x 33.0 x 8.2, 766 (a riveted plinth, nine insulator discs, a flat ring head with a storm-blue rim); `tf-shield-arch` 14.0 x 17.6 x 8.1, 732 (a fan platform 8 m up with an arch of seven kite shields). One `Surface` material each, COLOR_0 only (alpha 0 emissive / .5 metal / .75 paint / 1 matte), origin on the ground, front +Z; in the track at scale 1.2: one stage, two arches, two coils = 7,146 triangles, baked into the chunks, no collision, no life entry |
| The audience (Sprint 6 T04-T04) | `tf-stand-a / -b` 20.8 x 15.7 x 10.8, 2,924 / 2,838 (a covered grandstand of five rows on a riveted steel plateau, storm-blue roof with an orange ornament band, kite shields on the back wall, two coils; a war hammer or a shield on the gable); `tf-gallery` 21.3 x 39.8 x 6.9, 3,300 (origin on the deck: three rows on two lattice towers that reach 28.5 m down, a truss with eight spots, two coil pylons, two banners). Bare stands, parts `stand_tf_a / _b / _gallery` of `crowd-figures.blend`, written by `crowd_build.py`, baked into the chunks, no collision; the people are the life entries `crowd-tf-stand-a ... -d`, `crowd-tf-gallery-a / -b`, `crowd-tf-deck-a / -b` |
| The Anvil Passage (Sprint 6 T04-T05) | `tf-anvil` 12.6 x 38.5 x 7.3, 1,072 (origin at the forge level: a giant anvil on a riveted drum, the column reaches 30 m down to the ground; a glowing sword on its face, a board with four emissive arrows; horn, sword and arrows point to the driver's left when +Z faces the driver); `tf-anvil-wall` 9.2 x 34.2 x 1.4, 362 (channel wall with three glowing billets on racks and a hazard band, two struts 30 m down, +Z faces the lane); `tf-lane-joint` 1.8 x 0.4 x 3.1, 38 (a floor plate with a piece of black kerb, origin at the corner of the lane, +Z points to its outer edge; closes the wedge that the straight floor pieces leave open on the outside of a corner). One `Surface` material, COLOR_0 only, plain shapes, no letters, no runes; baked into the chunks outside the corridor walls, no collision |
| The Stormwalk Connector (Sprint 6 T04-T06) | `tf-stormwalk-truss` 11.8 x 11.0 x 12.9, 659 (origin on the deck of the shortcut 44 m behind the fork, built on the slope of 2 in 22: the driver's right side is whole, the left side torn off and bent outward, a storm-blue board with the name STORMWALK, a dark field above it for the signal, two masts); `tf-stormwalk-landing` 9.8 x 8.3 x 12.5, 336 (the same truss for the slope of -2 in 17 behind the gap, no board, nothing tall on the driver's left, so that the loop is in view before the merge); `tf-wind-field` 4.4 x 0.8 x 7.8, 172 (red-orange covers for the yellow rungs and white arrows to the driver's left, same slope, origin in the middle of the wind 37.5 m behind the fork; 12.3 m and 268 until T04-T12); `tf-wind-lamp` 8.9 x 8.9 x 0.3, 84 (three arrows and two bars on the posts, emissive, a `blink` entry); `tf-wind-sock` 0.9 x 3.0 x 0.8, 80 (origin at the hinge, hangs down, a `swing` entry); `tf-wind-gust` 7.7 x 2.7 x 1.0, 96 (twelve pale streaks 1 m long in +Z, a `grow` entry stretches them across the deck). One `Surface` material, COLOR_0 only; the lettering is Blender's built-in font as a mesh; trusses and field are baked into the chunks, no collision |
| The Thunder Drop (Sprint 6 T04-T07) | `tf-thunder-landing` 12.1 x 13.8 x 18.4, 626 (origin on the deck in the middle of the landing platform, 8 m behind its edge: head of the abutment with a warning band, painted field with touch-down line, bolt and arrows, a gold bolt on each side of the edge, a gate with the name THUNDER DROP, 7 m clear height); `tf-bridge-broken-b` lost ten loose blocks that hung in the air (480 -> 360), its lamps stand beside the ramp; `tf-bridge-broken-a` is no longer placed |
| The Anvil Hop (Sprint 6 T04-T08) | `tf-anvil-hop` 12.5 x 6.0 x 2.5, 1,478 (origin on the road 9.7 m to the driver's left, 10.6 m behind the ramp node: a service platform on two posts behind the barrier, tapering girders, hazard bands, an anvil with a hot bar over the risk lane, a coal basket and a tool chest at the dock); `tf-hop-landing` 8 x 24, 46 (painted field of the perfect landing: anvil, arrows, four brake bars) and `tf-hop-landing-safe` 9.8 x 24, 24 (outline of the clean one), both 4-8 cm over the road, origin in the middle of the zone; `tf-hammer-gantry` now 2,808 triangles, the board between RISK and SAFE reads ANVIL HOP, all three boards matt and dark, emissive colours at most .62. No masters: the GLB files are the source |
| The steel plateau of the pit lane (Sprint 6 T04-T13) | `tf-pit-deck` 10.0 x 0.1 x 4.3, 112 (flush floor of one bay, origin on the lane level in the middle of the apron, +Z to the lane: dark plate, seams, rivets, four guide lamps); `tf-pit-blade-1 ... -12` 2.2 x 2.2 x 0.2, 143-341 (kite shield with the bay number on an arm, origin at the front of the hall, +X into the hall, +Z faces the driver; the digits are those of `tf-pit-bay-sign-1 ... -12`, scaled); `tf-pit-plateau` 9.0 x 3.1 x 8.5, 1,178 (raised steel platform, deck at 1.5 m, stair on the -Z side, four kite shields on the lane side). One `Surface` material, COLOR_0 only, emissive colours of the numbers at most .70, no runes; baked into the chunks, no collision, no life entry. No masters: the GLB files are the source |
| Far field and storm | `tf-far-forge-a / -b` 30 x 43.6 x 18.1, 244; `tf-far-crane` 60.9 x 49.6 x 4.7, 156; `tf-bolt-a / -b / -c` about 75 x 150 x 3.2, 408 / 432 / 384 (emissive bolt sheets, blink life entries, thinned by the `storm` quality key) |

Composition notes: the track is dressed in layers: the start (gate, stands of rock, barrier), the pit lane, the Forge hall (portal, ribs, walls, crucible and lava lake, machines on foundry decks,
blast furnace, stacks, pipe bridge, crane, slag), the cuts (the trusses and broken ends of the Stormwalk Connector over the gorge, the Hammer gantry and trestles, the Maintenance Tunnel gallery of segments
behind its entrance portal), the mountain (rock walls on the climb and the cliff run, pillars under the raised roads, spires and peaks), the road kit (chevrons, lamps, pylons, beacons, signs) and the far
ring (silhouettes, cranes, lava in the gorges, 24 distant lightning bolt entries). Everything is placed node-relative by the generator, so retuning the lap moves the scenery with it. The
sky is the generated `thunder-storm` cubemap (`tools/render_audit/skyboxes.py thunder_storm`), the rain sprite `assets/processed/fx/rain.png` comes from `tools/render_audit/fx_sprites.py`.

## Cathedral Circuit kit (2026-10-11)

72 original, project-authored CC0 modules (71 `cath-*` plus the animated `flame-nave`, 42,833 triangles in total) for the rebuilt track 3 (`cathedral_of_ash`, shown as
"Cathedral Circuit"), modelled interactively through the Blender MCP in the live session, one scene per module (`from_pydata` meshes with per-face colours, arch rings lofted
from arcs, lettering from text curves converted to meshes; no generator scripts, no third-party geometry, no `assets/source` input). One `Surface` material, COLOR_0 only
(alpha = surface code: 0 emissive, .5 metal, .625 skin, .75 paint, 1 matte), origin on the ground centre, glTF +Z front, exported with `use_selection=True` and
`use_active_scene=True` and checked with `tools/render_audit/glb_info.py`. No `.blend` masters exist: safe mode forbids library writes, so the GLB is the source of truth and
re-imports losslessly. The palette is moonlit stone (blue-grey, violet shadow, brown mortar), weathered iron, warm torch amber and the stained-glass hues (cyan, violet, cobalt, green,
magenta, all alpha 0 so they bloom; none hits the shader's amber accent code). Triangle counts are measurements, not limits.

| Asset | Size W x H x D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| cath-start-gantry | 35.1 x 20.1 x 3.9 | 3,728 | start/finish gantry over the grid: stone piers, a lit RIFFCHARGED banner (lettering of 2026-12-30: R, I, F, C, A and E are the letters of the earlier RIFF RACERS banner, H, G and D are drawn to their measures; everything else on the gantry is unchanged) and blind arches; the banner side faces the grid |
| cath-stand-a / -b | 20.2 x 12.6 x 10.2 | 5,488 / 5,456 | grandstands with a pilgrim crowd (about 5.5k triangles each) |
| cath-nave-bay-a / -b / -c | 14.2 x 33.4 x 3.7 | 802 / 826 / 826 | arcade bay on either side of the nave: half-piers, pointed arch and lancet windows of stained glass (three variants with different glass colours) |
| cath-nave-arch | 34.2 x 26.1 x 5.0 | 1,092 | rib arch over the road with a lit chandelier, every 14 m |
| cath-rose-wall | 73.1 x 76.9 x 17.8 | 3,586 | facade with a rose window of stained glass, seen at the end of the nave |
| cath-choir-stage | 23.2 x 11.6 x 11.9 | 2,005 | choir stage for the Grand Apse (Sprint 6 C03-T03): stone deck with steps, three pointed-arch niches with speaker stacks and stained-glass heads, choir-gallery arcade under a crenellated parapet, candle-lens pylons, iron lighting traverse with seven candle-gold lenses |
| cath-speaker-niche | 3.7 x 6.7 x 2.1 | 348 | freestanding gothic speaker niche with glass head and candle lens (Sprint 6 C03-T03), four of them stand beside the choir stage |
| cath-crypt-rib | 6.7 x 6.1 x 2.5 | 552 | vault rib for the Crypt Passage (Sprint 6 C03-T05): two stone pilasters on the corridor walls, a pointed arch of 12 voussoirs per side with a stepped soffit ring (apex 5.5 m over the floor), a keystone, a 2.5 m ridge beam under the crown and a candle lens on a hanger; one every 2.5 m along the straight legs of the passage (the beams meet), baked into the chunks, no collision box, no ceiling |
| cath-choir-arch | 7.8 x 27.5 x 1.4 (9.5 m over the deck, a column 18 m below it) | 644 | pointed gothic arch for the Choir Gallery (Sprint 6 C03-T06): two clustered stone piers with a column down to the ground, 20 voussoirs (apex 6.9 m over the deck), keystone, gable wall with an amethyst and two cobalt glass lancets (emissive), candle-gold pinnacles; three on the climb and one at the end of the landing platform of the Choir Gallery (placed with scale [1.3, 1, 1] so the plinths clear the kerbs), baked into the chunks, no collision |
| cath-vault-leap | 8.2 x 3.1 x 0.5 (hangs 7.0 to 10.05 m over the deck) | 576 | name board VAULT LEAP for the jump portal in front of the Ruin Gap (Sprint 6 C03-T07): silver stone frame, dark indigo panel, candle-gold emissive lettering and corner bosses, pointed gable with an amethyst lancet, two chains up to the timber crossbeam; placed centred between the two ramp lanterns, lettering towards the approach, baked into the chunk, no collision |
| cath-gallery-step | 8.2 x 3.65 x 0.5 (hangs 6.4 to 10.05 m over the deck) | 634 | name board GALLERY STEP for the jump portal in front of the Bell Tower Jump (Sprint 6 C03-T08): silver stone frame, dark indigo panel, two lines of candle-gold emissive lettering, two gold stair icons and corner bosses, three-step stone crown with an amethyst lancet, two chains up to the timber crossbeam; placed centred between the two ramp lanterns, lettering towards the approach, baked into the chunk, no collision |
| cath-fog-machine | 2.6 x 2.8 x 2.7 | 308 | stage fog machine of the Stage Fog fields (Sprint 6 C03-T10): stone buttress and cap, iron road case on four silver posts, amethyst vent slits, candle-gold and cobalt status lamps, silver horn tilted 18 degrees toward the road with an amethyst throat; two stand on the verge behind the barrier of the ruined gallery (scale .85, horn over the barrier top), baked into the chunks, no collision |
| cath-fog-patch | 7.5 x 11.8 x 0 | 100 | footprint patch of a Stage Fog field (Sprint 6 C03-T10): a flat superellipse from pale lavender at the middle to the asphalt colour at the rim, lit like the road; a life entry (`shadow`) that gathers while the field warns, lies there while it is live, thins out and is gone through the cooldown; flat scenery, no collision |
| cath-organ-loft | 9.8 x 6.4 x 4.5 | 300 | stone organ loft of the Organ Shutters (Sprint 6 C03-T11): a deck slab at road level with two corbel courses, a plinth and a podium into the ground (the viaduct deck ends at the barrier, so the parked pipes and the organ case need a floor), pilasters with candle-gold inlay, a kerb and two lamp bosses at the road-side corners; origin at the road-side edge centre at deck level, +x outward; two stand behind the barrier of the west run, one per side, baked into the chunks, no collision |
| cath-drip-cornice | 8.6 x 4.55 x 5.1 | 288 | ruined gutter gallery of the Stone Drips (Sprint 6 C03-T12): a stone wall on a plinth with two pilasters, a string course and two candle-gold emissive lenses, three corbel stacks stepping out to a 3.2 m deep cornice slab (gutter lip, cold-silver lead lining, three iron hooks under the lip, the spouts hang from them), a broken coping; origin on the ground at the middle of the wall face, the front (+z) toward the road; one stands behind the inside barrier of the last bend (its slab reaches over the barrier line), baked into the chunk, no collision |
| cath-vault-beam | 31.2 x 15.1 x 3.6 | 700 | the Vault Leap (J1) portal: the cath-bell-beam frame with a cold-silver stone crossbeam and a candle-gold emissive inlay instead of brown timber (Sprint 6 C03-T07); the Bell Tower portal keeps cath-bell-beam |
| cath-landing-perfect | 6.8 x 22 x 0.06 | 180 | perfect landing zone of the Ruin Gap and (C03-T08) of the Bell Tower Jump painted on the deck: dark indigo plate, candle-gold emissive frame, end lines and five forward chevrons (Sprint 6 C03-T07); flat scenery, no collision |
| cath-landing-clean | 7.6 x 22 x 0.04 | 72 | clean landing zone of the Ruin Gap and (C03-T08) of the Bell Tower Jump: two cold-silver lines and four corner brackets (Sprint 6 C03-T07); flat scenery, no collision |
| cath-stand-arcade-a / -b / -c | 13.1 x 3.4 x 4.0 | 1,528 / 1,528 / 1,552 | static pilgrim terrace (Sprint 6 C03-T04): stone plinth with parapet, 19 pilgrims in two rows in the track palette (hooded, raised arms, candle bearers); baked behind two of every three nave arcade bays and at both ends of the grandstand row |
| crowd-cath-stand-a2 / -b2 / -a3 | 18.0 x 5.1 x 5.6 | 11,920 / 11,832 / 11,920 | stand crowd variants (C03-T04): a2 / b2 mirrored along the stand, a3 unmirrored, each in its own palette shift, so the five stands of the start straight are not alike |
| cath-statue | 38.9 x 35.8 x 38.9 | 1,772 | winged guardian statue for the Grand Apse infield |
| cath-apse-bay-a / -b / -c | 24.4 x 44.5 x 7.5 | 688 / 652 / 640 | the apse ring: tall lancet bays placed around the 180 degree turn |
| cath-ruin-pier-a / -b / -c | 6.6 x 29.2 / 16.9 / 24.9 x 5.4 | 168 / 132 / 132 | broken piers of different heights (apse, ruins) |
| cath-cloister-bay-a / -b, cath-cloister-gate, cath-well | 8.1 x 14.2 x 3.1 / 11.0 x 13.5 x 3.3 / 4.8 x 5.7 x 4.8 | 422 each / 368 / 288 | the cloister: arcade bays, the pointed entry gate of the Cloister Cut, the well with a blue glow |
| cath-tree-a / -b, cath-bush | 4.2 x 11.2 / 8.2 x 4.3 / 4.7 x 1.4 x 3.5 | 116 / 116 / 164 | trees and a shrub for the courtyard |
| cath-bell-tower | 28.0 x 62.2 x 28.9 | 4,128 | the Bell Tower beside the gallery exit, the hero of the second half |
| cath-viaduct-05 / -08 / -11 / -14 / -17 | 12.4 x 5 / 8 / 11 / 14 / 17 x 25.6 | 262 each | arch bays under the raised roads (one module per height; the arch span is scaled to the available height so no ring pokes through the deck) |
| cath-ruin-wall-a / -b / -c, cath-arch-gate-a / -b | 14.6 x 12.9 / 10.9 / 13.4 x 5.9 / 37.8 x 39.3 / 32.7 x 5.0 / 10.0 | 228 each / 208 / 192 | transept ruin walls and the broken arch gates over the road (the three fallen blocks of `cath-arch-gate-b` lay in the road and were cut from the model in the gameplay pass of 2026-10-12: 192 -> 156 triangles, depth 10.0 -> 5.0 m; the field race of the modern AI had wedged against them) |
| cath-water-a / -b | 31.4 x 0.7 x 31.4 / 71.4 x 0.7 x 19.4 | 98 / 120 | water surfaces under the Ruin Gap and the Broken Gallery, the canal |
| cath-barrier-a / -b | 0.6 x 1.5 x 4.5 | 156 / 192 | the road wall kit (two variants) |
| cath-torch, cath-brazier, cath-banner-a, flame-nave | 1.0 x 5.3 x 1.0 / 2.7 x 5.8 x 2.6 / 3.0 x 10.4 x 0.4 / 1.2 x 2.8 x 1.1 | 240 / 286 / 86 / 214 | torch stands, braziers, a banner and the animated flame (a flicker life entry; embers and smoke through `fx.lua`) |
| cath-chevron-l / -r | 3.2 x 4.2 x 0.9 | 72 each | bend boards |
| cath-far-tower-a / -b, cath-far-nave-a / -b, cath-far-spire | 13.4 x 91.8 / 55.3 / 60.0 x 74 / 12.0 x 59.0 | 302 / 288 / 992 / 992 / 182 | far ring: towers, nave silhouettes and a spire for the horizon |
| cath-ground-plate-a / -b | 28.0 x 0.1 x 28.0 | 100 / 52 | flat flagstone plates on the ground so it has form instead of a flat floor |
| cath-pit-wall-a / -b / -c / -nose | 6.2 x 1.3 / 3.4 / 2.1 / 3.2 x 1.2 | 48 / 92 / 208 / 46 | pit lane wall in three heights and the nose |
| cath-pit-bay-end | 1.0 x 8.2 x 8.73 (x thickness, local +X outward) | 468 (was a 22-triangle slab) | the gable end of the service gallery (Sprint 6 C03-T13): wall, plinth, cornice and six merlons, two buttress piers with pinnacles and ember lanterns, a pointed lancet window with three candle-gold organ pipes in cold-silver glass (the mark of the nave banners; a mullion and transom until C03-T16, `emblem_swap.py`), an amethyst rose window; built in live Blender (one object, one `Surface` material, vertex colours as in `cath-garage`, lamps alpha 0, glass .5, stone 1). It is placed twice, at the entry end of the bay row and, turned about, at the exit end (`pit_bay_end`, `pit_bay_end_north`), visual only (no collider). |
| cath-pit-bay-sign-1..12 | 3.0 x 1.8 x 0.4 | 60-114 | the twelve numbered bay signs (digits as geometry) |
| cath-pit-gantry-entry / -exit, cath-pit-sign-entry / -lane | 13.3 x 15.9 x 1.9 / 6.0 x 6.8 x 1.1 / 3.6 x 2.7 x 0.6 | 622 / 536 / 177 / 256 | entry and exit gantries with lit text, the PIT sign at the entry and the lane sign |
| cath-pit-lamp, cath-pit-post, cath-pit-crew-a / -b | 2.3 x 11.8 x 1.6 / 0.4 x 1.0 x 0.4 / 0.8 x 1.7 x 1.2 | 136 / 32 / 144 / 92 | lamp mast, post, pit crew figures |

Composition notes: the track is dressed in layers, nave and start (arcade bays, rib arches, torches, rose wall, stands), the Grand Apse (statue, seven bays, ruin ring),
the cloister (arcade bays, gate, well, trees), the ruins (transept walls and gates, viaduct arches under raised roads, the bell tower, flooded yards, canal), the pit lane and
the far ring. `cath-viaduct-*` was re-exported after a first version whose low-height variants let arch rings poke through the deck (found with Blender ray casts and a capture;
fixed in the modules, not worked around in the placement). The sky is the generated `cathedral-vault` cubemap (`tools/render_audit/skyboxes.py cathedral_vault`).

## Cathedral Circuit gameplay kit (2026-10-12)

16 more original, project-authored CC0 modules (3,982 triangles in total) for the gameplay pass of `cathedral_of_ash` (traps, debris, world life, the barrier variants), modelled interactively through the Blender MCP in the live session like the
rest of the kit (one scene per module, `from_pydata` meshes with per-face colours written straight to a `BYTE_COLOR` `Color` attribute, lathes for the bell and the flame, no generator scripts, no third-party geometry). One `Surface` material,
COLOR_0 only, alpha codes as in the kit above (stone 1, iron and bronze .5, fire and glow 0, never the shader's amber accent code), origin as noted, glTF +Z is the front, exported with `use_selection=True` and `use_active_scene=True`
(the Blender MCP safe mode forbids classes, lambdas and `driver_namespace`, so the helpers are plain functions pasted into every call). Placed by `tools/asset_import/tracks/cathedral_hazards.py` and `cathedral_dress_life.py`.

| Asset | Size W x H x D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| cath-bell-pendulum | 3.4 x 9.5 x 3.4 | 544 | the swinging bell (life entry, `timed` + `swing`): origin at the pivot axle, a 12-link iron chain, a headstock and a 12-sided bronze bell (lathe, gold bands) with its clapper; lowest point the rim, 9.4 m under the pivot |
| cath-bell-beam | 31.2 x 15.1 x 3.6 | 628 | the stone portal over the road: two 13 m piers with pinnacles and corbels, a timber crossbeam (underside 10.0 m) with iron hooks (one with a chain stub); carries the pendulum and, without it, frames both jumps |
| cath-rubble-ledge | 9.9 x 11.8 x 8.1 | 252 | a ruined wall behind the barrier with a corbelled gallery fragment 9.8 m up that overhangs the road; the seat a loose block hangs on |
| cath-rubble-block | 7.2 x 3.8 x 5.9 | 132 | the falling block (life entry, `fall`): a broken chunk of cornice with satellite chunks, used at scale .75; origin at its base |
| cath-rubble-shadow | 5.7 x 0.04 x 4.8 | 54 | the warning patch under it (life entry, `shadow`): a dark octagon with an emissive ember rim and hatch bars that grows while the hazard telegraphs; since Sprint 6 C03-T09 also the footprint patch of the bell pendulum, which the scene module moves along the road under the bell (a third of its size while the bell is high, full size while it can hurt) |
| cath-gargoyle-jet | 4.0 x 4.0 x 5.2 | 284 | a crouching stone beast behind the barrier, its jaw over the barrier top, glowing eyes and a pilot flame in the throat |
| flame-jet | 1.6 x 1.6 x 1.0 | 176 | the jet (life entry, `grow`): two nested emissive lathes 1 m long, stretched to the reach of the hazard; origin at the nozzle |
| cath-rubble-pile-a / -b | 6.3 x 2.5 x 4.7 / 7.8 x 2.6 x 3.5 | 108 / 120 | static debris heaps (obstacles with a collision box), -b with broken roof beams |
| cath-fallen-column | 10.5 x 2.3 x 3.7 | 264 | a colonnade column of three drums and a capital lying across the shoulder (obstacle) |
| cath-pew-wreck | 5.9 x 2.0 x 5.2 | 180 | toppled pews and planks (obstacle) |
| cath-lantern-hang | 1.0 x 3.0 x 0.9 | 212 | an iron lantern with a lit core on a chain; origin at the hanging point, life entry (`sweep`) |
| cath-bat-flock | 16.2 x 3.4 x 16.2 | 420 | seven bats on a ring of 6-9.5 m radius, each flying along the ring; life entry (`rotate`), thinned by the quality tier like the other deco |
| cath-barrier-stone / -rail / -heavy | 0.6 x 1.5 x 4.5 | 252 / 168 / 188 | the barrier variants (same module frame as `cath-barrier-a`): a coursed stone parapet with blind lancets and a gold cat-eye line, a stone kerb with iron posts and two rails for the raised roads, a jersey-profile racing barrier with gold hazard blocks and amber lamps for the danger zones |

The bell toll (`mw_bell_toll`) is not a model: it is synthesized by `tools/audio_pipeline/bell.py` (eight inharmonic partials with their own decay times, a beating prime and a strike transient, recipe in `assets/audio/recipes.json`).

## Rendering 2.0: Main Stage with the Skull Titan (2026-10-10)

`main-stage-titan.glb` replaces `main-stage-led.glb` as the Iron Chorus Main Stage (placement, scale 1.3 and every collision/clearance rule are unchanged;
the old GLB stays as the approved baseline). It is the old stage GLB re-imported into the live Blender session through the MCP: the island of
2,202 faces of the old small skull was cut out (the stage itself, truss, speaker walls, LED wall and burners are untouched), then a **horned
skull** (cranium 31 m wide, horns 63 m across, 65 m tall from the roof pedestal; 41 m / 82 m / 85 m at the stage scale 1.3) was modelled on the roof pedestal: throne with a fire-lit step, spiked pylons, a cranium of three spheres with plates and cheek blocks, black
eye sockets with glowing amber eyes, steel brows with fire strips, 15 bone teeth, a steel jaw, two banded horns lofted along 120 degree arcs and a five-spike crown. 32,542 triangles in total (stage 31,532 -> +1,010), one `Surface`
material, COLOR_0 only. Colours: steel greys (alpha .5), bone and red paint (alpha .75), emissive amber and fire (alpha 0, deliberately away from
the shader's amber accent code r > .75, g > .28, b < .15: the eyes are (1.0, .62, .24), the fire strips (1.0, .24, .10)). Origin and orientation are the stage's.
The master `.blend` was not written: the project's safe mode forbids Blender library writes and the live session also holds unrelated
work; the GLB re-imports losslessly (`bpy.ops.import_scene.gltf`) and is the source of truth until a clean master export is made.

Since 2026-12-30 the LED wall says RIFFCHARGED (it said RIFF RACERS before): the 78 stroke boxes of the lettering were replaced by 86 in the same stroke font, colours and depths
(R, I, F, C, A, E from the old lettering, H, G, D from `shortcut-board`, `forge-gantry` and `foundry-lane-board`); every other triangle is untouched, 32,638 triangles.

## Rendering 2.0 landmark pass (2026-10-11)

Two hero silhouettes, modelled interactively through the Blender MCP in one scene each (boxes, cylinders, pyramids, an ellipsoid skull cranium and extruded outlines; no generator
scripts, no third-party geometry). Origin on the ground centre, glTF +Z is the front, one `Surface` material, COLOR_0 only (written straight to a `BYTE_COLOR` `Color`
attribute through `color_attributes[..].data[i].color`, so the exported values equal the authored ones; checked by reading `COLOR_0` back from the GLB). Emissive parts are
code 0 and avoid the shader's amber accent code. No `.blend` master was written (safe mode forbids library writes); the GLBs re-import losslessly. The live session also holds
unrelated work, so export with `use_active_scene=True`.

| Asset | Size W x H x D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| guitar-monolith | 25.5 x 47.4 x 25.0 | 1,792 | Iron Chorus Guitar Bridge: an upright red electric guitar on an octagonal stage plinth. Double-cutaway body with a raised cream-bound panel, a lightning bolt, two chrome pickups with six glowing pole pieces each, a bridge, four chrome knobs with lit red pointers, a 17-fret neck (twelve-tone spacing, pearl inlays), six strings, a headstock with a skull plate and six tuning pegs; the guitar leans 6 degrees. Placed at scale 1.5 with four `flame-brazier-tower` flames around the plinth |
| riot-citadel | 122.0 x 118.6 x 55.5 | 5,880 | Razorline Riot Blade Line destination: a bastion with a glowing gate and buttresses, a keep and two spired towers with about 200 lit windows (a fixed random pattern, one in eight red), a bone skull (cranium, brow, sockets with red eyes, teeth, jaw, steel straps and spine at the back) between two razor blades with red edges, two lattice crane jibs and two smokestacks with a glowing crown (the burning flames are generator emitters). Placed at scale .5 |

## Iron Chorus pit lane kit (2026-10-10)

32 original CC0 modules for the **Festival Service Lane**, the pit lane beside the start straight of Iron Chorus, modelled in the live Blender session through the MCP like the Razorline kits
(one scene per asset in a fresh scene of the session, boxes, cylinders, beams, extruded polygons and extruded text; no generator scripts in the repository; master `.blend` plus runtime GLB; the same
`Surface` / COLOR_0 contract, colours written straight to the `Color` attribute so the colour pitfall below does not apply). Origin on the ground (hanging signs: on their plate), glTF +Z is the face that
looks at the lane / the driver; the pit wall modules show the lane side to +Z and the hazard band with the sponsor plate to the track. Everything is placed from the lane data by
`tools/asset_import/tracks/iron_chorus_dress_pit.py`, nothing by hand; the shared helpers are `tools/asset_import/pit_dress.py`. The kit shares the module sizes and origins of the Razorline pit kit so
both dressings read the same lane data, but it is its own art: flight-case walls, amp-cabinet back walls, truss roofs with PA clusters, skull crests and electric blue / violet screens on anthracite and crimson.
Emissive parts use cold white, electric blue, violet, red and green, never the shader's amber accent code.

| Asset | Size W x H x D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| iron-pit-wall-a | 6.0 x 1.7 x 1.0 | 492 | pit wall, 6 m module: concrete plinth, flight-case body with steel ribs and latches, a lane-side LED strip and cable tray, a red / off-white hazard band and a sponsor plate with chevrons on the track side |
| iron-pit-wall-b | 6.0 x 3.7 x 1.3 | 724 | the same wall with a catch fence (posts, five wires, braces) and a work lamp on an arm over the lane; every third piece of the road-side wall |
| iron-pit-wall-c | 6.0 x 1.1 x 0.9 | 180 | low plain wall for the outer side of the lane |
| iron-pit-wall-nose | 4.0 x 2.1 x 1.0 | 184 | stepped, tapered end piece with hazard blocks and a red beacon where a pit wall meets the racing barrier (tall end at the wall, low end at the barrier) |
| iron-pit-bay-end | 0.9 x 6.0 x 8.2 | 184 | closing post, divider and roof end of the bay row (used at both ends) |
| iron-pit-bay-sign-1 ... -12 | 2.9 x 1.6 x 0.2 | 576 ... 1,336 | hanging BAY n plates with extruded, emissive numerals |
| iron-pit-gantry-entry / -exit | 12.7 x 9.7 x 1.3 | 2,544 / 2,156 | truss gantries over the lane: lattice pylons (the two collision boxes per gantry come from the track data), a lit PIT ENTRY / PIT EXIT sign with red / green triangles and a lamp row, a spot rig and a skull crest with horns |
| iron-pit-truss-light | 16.2 x 8.7 x 1.0 | 1,480 | overhead service truss from the post of a bay across the lane to a pylon in the pit wall zone (clear height 7.2 m), three work lamps, two PA cabinets and a beacon |
| iron-pit-light-mast | 3.6 x 12.7 x 1.1 | 400 | 12 m floodlight mast with six lamps, a PA cabinet and a beacon |
| iron-pit-tire-rack, iron-pit-kart-stand, iron-pit-tool-cart, iron-pit-service-rack, iron-pit-screen | see GLBs | 1,188 / 664 / 412 / 704 / 1,604 | apron and yard props: a three-shelf tyre rack, a kart on a service stand, a red tool cart, a flight rack with status LEDs and cables, a two-screen service display |
| iron-pit-marker-post | 0.3 x 1.2 x 0.3 | 180 | striped delineator with a red lamp |
| iron-pit-sign-entry / -lane / -merge | 5.6 x 5.9 x 0.5 / 3.4 x 3.0 x 0.5 / 3.4 x 3.0 x 0.5 | 1,932 / 552 / 1,016 | roadside PIT arrow board for the approach, PIT LANE board at the mouth, MERGE board before the tail (arrows point to +x for a lane on the right of the face, to -x for the merge) |

The 32 modules add 46,704 triangles to the repository. The crew are the shared static mechanics of the Razorline kit (`pit-crew-a / -b / -c`), flight cases, banners and speaker towers come from the
Iron Chorus kit. The lane floor (asphalt, apron, edge lines, centre dashes, bay boxes and numerals up to 10, the timing line) is painted by `circuit_features.pit_lane` from the track data and is not a kit module.

## Razorline Riot Round 4 pit lane kit (2026-10-09)

29 more original CC0 modules for the **Underground Riot Service Area**, the pit lane beside the start straight, modelled in the live Blender session through the MCP like the earlier Razorline kits
(one scene per asset in a fresh scene of the session, boxes, cylinders, beams, extruded polygons and extruded text; no generator scripts in the repository; master `.blend` plus runtime GLB; the same
`Surface` / COLOR_0 contract, colours written straight to the `Color` attribute so the colour pitfall below does not apply). Origin on the ground (wall-mounted signs: on their plate), glTF +Z is the
face that looks at the lane / the driver. Everything is placed from the lane data by `tools/asset_import/tracks/razorline_dress_pit.py`, nothing by hand.

| Asset | Size W × H × D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| pit-wall-a | 6.0 × 1.6 × 1.1 | 828 | pit wall, 6 m module: concrete plinth, crash panel, crimson / off-white hazard band, rail posts, a lane-side LED strip and cable tray, a sponsor plate with chevrons on the track side |
| pit-wall-b | 6.0 × 3.6 × 1.4 | 1,144 | the same wall with a catch fence (posts, wires, braces) and a work lamp on an arm; every third piece of the road-side wall |
| pit-wall-c | 6.0 × 1.2 × 1.1 | 304 | low plain wall for the outer side of the lane |
| pit-wall-nose | 4.0 × 1.9 × 0.9 | 552 | stepped, tapered end piece with hazard blocks and a red beacon where a pit wall meets the racing barrier (mouth and tail) |
| pit-bay-end | 0.9 × 5.7 × 8.2 | 576 | closing post, divider and roof end of the bay row |
| pit-bay-sign-1 ... -12 | 2.9 × 1.2 × 0.3 | 668 ... 1,240 | hanging BAY n plates with extruded, emissive numerals |
| pit-gantry-entry / -exit | 12.7 × 8.2 × 1.3 | 2,192 / 1,804 | truss gantries over the lane (8 m clear), lit PIT ENTRY / PIT EXIT sign with red / green triangles and status lamps; two collision boxes per gantry come from the track data |
| pit-truss-light | 16.2 × 8.5 × 1.0 | 1,188 | overhead service truss from the post of a bay across the lane to a pylon in the pit wall zone (clear height 7.2 m), three work lamps and a beacon |
| pit-light-mast | 3.6 × 12.7 × 1.1 | 748 | 12 m floodlight mast with six lamps and a beacon |
| pit-tire-stack, pit-equipment-cases, pit-crew-cart, pit-power-box | see GLBs | 848 / 728 / 692 / 420 | apron and yard props: tyre pallet, flight cases with an open toolbox and cable roll, red tool cart with an air tank, utility cabinet with a cable reel |
| pit-marker-post | 0.3 × 1.2 × 0.3 | 184 | striped delineator with a red lamp |
| pit-sign-entry / pit-sign-lane | 6.3 × 6.0 × 0.7 / 3.5 × 3.0 × 0.6 | 2,204 / 1,544 | roadside PIT arrow board for the approach, PIT LANE board at the mouth |
| pit-crew-a / -b / -c | 0.7-0.8 × 1.9 × 0.7-1.4 | 1,964 / 2,012 / 1,912 | static crew (rounded tapered limbs, knee and shoulder pads, belt and tool pouch, ears, eyes and brows, hair under a visor helmet, headset with a mic boom): a mechanic carrying a tyre, one with an air wrench, a crew chief with a tablet |

The 29 modules add 43,896 triangles to the repository; on the lap the dressing places 167 modules (about 177,000 triangles, concentrated in the two finale chunks and the arena chunk); the lane footprint removed the arena's pit-side stands and pylons (about 170,000 triangles), so the circuit grows by only 0.4 % (1.802 M against 1.794 M). The lane floor
itself (asphalt, apron, edge lines, centre dashes, bay boxes and numerals, chevrons, the timing line) is painted by `circuit_features.pit_lane` from the track data and is not a kit module.

## Razorline Riot Polish 3 kit (2026-10-09)

12 more original CC0 modules, modelled in the live Blender session through the MCP like the V2 / V2.1 kits (one scene per asset, bmesh boxes, beams,
cones, extruded text, painted hazard stripes; no generator scripts in the repository; master `.blend` plus runtime GLB; same `Surface` / COLOR_0 contract).
They build the hero structure of the Catwalk Cut (the risk shortcut with the jump), a Core Pit chain rig, and replace the V2.1 grandstands and the Knife Alley
wall with versions whose crowd is built from individual people: 14 poses (fists, horns, clapping, flag, phone, flare, drink, sign, rail lean, arms wide ...),
8 hair / headwear styles (short, mohawk, long, spikes, beanie, cap, bandana, bald), band-tee prints, tapered torsos, shades, banners on poles, and a weighted wardrobe (about 40 % dark neutrals, 25 % reds, 15 % off-white / grey, 20 % accents: a readable crowd, not confetti). A braced rear
(A-frames, a service catwalk, a ladder, a hazard door, a skull panel) keeps the back of every stand from reading as a black slab.

| Asset | Size W × H × D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| razor-cut-gate | 12.7 × 15.2 × 3.0 | 2,664 | SHORTCUT gate: a cantilever mast with a razor crest, a truss arm over the mouth, a hanging blade, a lit billboard (SHORTCUT / RISK JUMP, three chevrons, serrated crest) and hazard-striped under-lights |
| razor-cut-ramp | 5.3 × 5.4 × 8.6 | 1,700 | the kicker: steel plate with hazard kerbs and chevrons, a folded nose with beacons, side girders, two trestles and two hydraulic jacks (deck level 3.0 m is built in; 1.7 m rise) |
| razor-cut-climb | 6.0 × 6.5 × 11.2 | 1,596 | 11 m climb module (1.5 m rise): plates, kerbs, girders, three trestles, lamp posts with sagging chains; turned around it is the descent |
| razor-cut-landing | 6.0 × 8.8 × 13.4 | 1,568 | landing platform with a torn, serrated rim (hot edge, snapped cables, a hanging girder stub), painted landing chevrons, trestles |
| razor-cut-pit | 14.2 × 6.7 × 24.1 | 3,300 | the machinery bay under the gap: slag channel, rim blocks, wrecked conveyors, crates, drums, a gear, a collapsed press frame, flame stacks (its side walls are collision boxes in the track data) |
| razor-cut-crane | 21.0 × 20.3 × 2.6 | 3,740 | lattice crane gantry over the gap: chains, two loads, a broken catwalk dangling from one chain, a skull plate |
| razor-riot-gap | 7.6 × 17.0 × 14.7 | 533 | Riot Gap (Sprint 6 R02-T07): the abutment under the landing platform (6 × 2.4 × 1.2 m, hazard-striped lip, face 1.4 m inside the deck; collider in the track data) and, 11 m before it, the RIOT GAP board on two chains from the crane, its underside 13.2 m up (the chase camera reaches 11.7 m over the gap); origin at the pit's end wall, travel = glTF +Z, the board's face points at the oncoming driver |
| razor-container-kick | 20.7 × 6.8 × 11.9 | 5,392 | Container Kick (Sprint 6 R02-T08): the name board of the start-straight ramps: a three-container mast (crimson / steel / black) on a hazard-striped service plate at the foot, a 17.8 m truss arm with a beacon, and the CONTAINER KICK board (warm white letters, crimson frame) on two chains, its underside 6.9 m up; visual only, no collider; origin at the mast foot, the arm reaches towards the road (-X), travel = glTF +Z, the board's face points at the oncoming driver |
| razor-kick-plates | 3.6 × 6.7 × 0.05 | 1,188 | Container Kick service plates (Sprint 6 R02-T08): three flat steel plates (3.6 × 2.1 m, 3 cm high) with a hazard-striped border, a crimson chevron and rivet plates, lying in the free strip between the two ramp bodies (x +0.4, 140.3-147.0 m); visual only, no collider, so the strip stays 4.6 m wide for the karts; origin at the centre of the group, travel = glTF +Z |
| razor-shutter-gantry | 2.7 × 6.4 × 20.9 (x along the road, y up, z towards the road) | 456 | H1 Razorline Shutters (Sprint 6 R02-T09): the cantilever for the sliding leaf: a 20 m beam at 5.4-6.2 m with a hazard-striped inner section, an outer pylon 8.8 m behind the barrier line, two portal posts at the barrier line (the leaf runs between them), knee braces and a hanging end cap; no post on the road, no collider; origin on the ground at the barrier line, glTF +Z = towards the road centre (place with `face=road`); the leaf is the unchanged A07 kit panel `razor-shutter` scaled x1.4 and bound with `axis x`, travel 7.0 |
| razor-core-chains | 16.8 × 4.0 × 2.1 | 1,564 | Core Pit: two ballast blocks on chain bridles and a curtain of hooks under the roof rig |
| riot-stand-e / -f | 18.0 × 10.1 × 8.4 / 18.0 × 9.5 × 8.4 | 14,154 / 14,808 | grandstands, six tiers of 13 individual fans; f is roofed with an LED valance |
| riot-stand-g | 14.0 × 8.4 × 8.4 | 7,988 | small grandstand, four tiers of 10 fans |
| riot-stand-e-b | 18.0 × 10.1 × 8.4 | 14,154 | `riot-stand-e` mirrored left to right (winding reversed, all faces checked against their normals), every fan shirt recoloured inside the Razorline family (red, crimson, yellow, white, silver, black), seed 3 (Sprint 6 R02-T04) |
| riot-stand-e-c | 18.0 × 10.1 × 8.4 | 14,154 | `riot-stand-e` in the original orientation, shirts recoloured inside the Razorline family, seed 7 (R02-T04) |
| riot-stand-e-d | 18.0 × 10.1 × 8.4 | 14,154 | `riot-stand-e` mirrored, shirts recoloured inside the Razorline family, seed 19 (R02-T04) |
| riot-stand-f-b | 18.0 × 9.5 × 8.4 | 14,808 | `riot-stand-f` mirrored, shirts recoloured inside the Razorline family, seed 11 (R02-T04) |
| riot-stand-f-c | 18.0 × 9.5 × 8.4 | 14,808 | `riot-stand-f` in the original orientation, shirts recoloured inside the Razorline family, seed 13 (R02-T04) |
| riot-stand-f-d | 18.0 × 9.5 × 8.4 | 14,808 | `riot-stand-f` mirrored, shirts recoloured inside the Razorline family, seed 23 (R02-T04) |
| riot-alley-stand | 16.6 × 11.7 × 8.3 | 5,126 | Knife Alley platform: two rows of fans, scaffold, floodlights, speaker stacks and a skull billboard (replaces `riot-alley-wall`) |

**Colour pitfall (found and fixed after the first Polish 3 export).** `bmesh` colour layers hold sRGB-encoded bytes: a value written with `loop[layer] = (r, g, b, a)` is decoded to linear when
Blender reads the attribute and when the glTF exporter writes `COLOR_0`, so every colour in the first export came out roughly three times too dark (a terrace written as 0.37 exported as 0.115).
The grandstands read as dark skeletons with a dull crowd, and the Catwalk Cut kit as navy and orange instead of steel and yellow. The fix is to re-encode the attribute once after building
(`enc(c) = 1.055 * c ** (1 / 2.4) - 0.055`, alpha untouched), so the exported value equals the authored one; the Polish 3 modules were re-exported that way. Values in this README,
in the palette and in the old modules are GLB values. A new helper that writes colours through `bmesh` must re-encode them, or write `mesh.color_attributes[...].data[i].color` directly.
Grandstand terraces are warm sand again (cool grey made the crowd vanish), shirts are satin (alpha .75) and the wardrobe is bright (reds, whites, yellows, blues, teals with about one in eight dark).

Superseded and removed in this pass: `riot-stand-c`, `riot-stand-d`, `riot-stand-small` and `riot-alley-wall`. **Material pass:** the near-black share of the Razorline
kit fell from 26 % to 4 % of the vertices (measured on the final GLBs). The darkest V2 / V2.1 modules (`riot-tower-a`, `riot-core-wall`, `riot-crane`, `riot-core-roof`, `riot-flame-pylon`,
`riot-speaker-tower`, `riot-gantry`, `riot-banner-a/-b`, `razor-bridge-arch`, `razor-bridge-pier`, `riot-plaza`, `riot-barrier-a/-b`, `riot-driftwall-l/-r`) were
re-exported with their blackest vertex colours lifted to dark anthracite, warm-brown or plum tints (floor 0.12, strength 0.5; emissive vertices untouched; geometry
and triangle counts unchanged). Chevron boards and tyres keep their black on purpose: it carries the contrast.

## Razorline Riot V2 kit (2026-10-08)

29 original, project-authored CC0 modules for the rebuilt Razorline Riot, modelled interactively through the Blender MCP in one
fresh scene per asset (`Razorline Riot - <asset>`, built from bmesh boxes, frusta, extruded text and lofted tongues; no generator
scripts are kept in the repository) and published as master `.blend` plus runtime GLB. The same contract as the Iron Chorus kit applies:
one `Surface` material with COLOR_0 vertex colours (alpha = surface code: 0 emissive, .5 metal, .625 skin, .75 paint, 1 matte), no
textures, no animations, origin on the ground, glTF +Z front. Motion (flames, ember cluster, press rams) is done by life entries. The
palette is near-black anthracite, steel, crimson and off-white with warm hazard yellow, plum shade and a hot fire glow; emissive parts use
cold red / warm white so the shader's amber accent code is never hit. People are built from boxes, an icosphere head, hair clumps and
two-segment arms in nine pose combinations (stands carry 2 rows per terrace, the alley wall 2 rows). Triangle counts are measurements, not
limits. The dusk cubemap is generated by `tools/render_audit/skyboxes.py razorline_dusk` (moon, magenta-violet gradient, two gothic
skyline layers with lit windows and burning spires).

| Asset | Size W × H × D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| riot-gantry | 41.2 × 32.7 × 5.9 | 7,972 | RIFFCHARGED start/finish gantry: speaker towers, lit sign (lettering of 2026-12-30, made like the one of `cath-start-gantry`), skull crown, checker strip |
| riot-stand-a / -b | removed in V2.1 | | replaced by riot-stand-c / -d, which Polish 3 replaced by riot-stand-e / -f / -g |
| riot-barrier-a / -b | 0.7 × 1.9 × 4.5 / 0.7 × 3.4 × 4.5 | 156 / 456 | road wall kit (diagonal red/white, black/red with chain-link) |
| flame-riot, flame-riot-core, ember-riot | 3.6 × 7.4 × 3.1 / 2.1 × 4.6 × 1.5 / 3.4 × 7.0 × 2.8 | 480 / 176 / 440 | layered flame (nine tongues, bright core, rising embers) |
| riot-flame-pylon | 3.6 × 10.1 × 3.6 | 668 | burner pylon every flame stands on |
| riot-speaker-tower | 6.4 × 25.2 × 4.5 | 2,496 | A-frame line-array tower |
| riot-banner-a / -b | 4.2 × 12.9 × 1.5 | 528 / 376 | skull and bolt flags |
| riot-chevron-l / -r | 9.9 × 7.5 × 2.1 | 240 | bend boards (the glyph points into the bend) |
| razor-bridge-pier | 24.3 × 10.1 × 3.7 | 1,004 | W-shaped steel pier (scaled to deck width and height) |
| razor-bridge-arch | 18.2 × 30.2 × 3.4 | 952 | A-frame arch with a skull crown over the Razor Bridge |
| razor-press-frame / razor-press-head | 9.6 × 22.8 × 9.7 / 4.7 × 10.7 × 6.3 | 1,160 / 1,052 | cantilever press frame and the animated ram |
| riot-core-wall | 16.2 × 9.0 × 3.7 | 2,492 | Core Pit machine wall with pipes, chains and a warning skull |
| riot-core-portal | rebuilt in V2.1, see below | | Core Pit portal |
| riot-core-roof | 26.0 × 4.1 × 18.4 | 2,116 | roof module that turns the Core Pit into a tunnel |
| riot-shortcut-board | 9.3 × 7.7 × 2.0 | 2,504 | SHORTCUT sign with arrow and skulls |
| riot-driftwall-l / -r | 16.7 × 7.8 × 3.6 | 1,272 | painted driftwall with three giant chevrons (mirrored pair) |
| riot-tower-a, riot-crane | 16.0 × 65.3 × 12.9 / 48.4 × 44.0 × 6.0 | 1,052 / 1,792 | gothic skyline: tower, lattice crane with a hanging load (riot-tower-b, the factory-cathedral, was removed in V2.1: a solid black mass) |
| riot-plaza | 56.6 × 1.9 × 42.6 | 3,000 | painted infield plaza (skull, kerb blocks, barrels) |

### Razorline Riot V2.1 polish kit (2026-10-09)

36 more original CC0 modules and six rebuilt ones (`razor-press-frame`, `razor-press-head`, `riot-core-portal`, `riot-driftwall-l/-r`, `flame-riot`), all modelled in
the live Blender session through the MCP (one scene per asset, bmesh boxes, frusta, lofted tongues, extruded text; master `.blend` plus runtime GLB,
no generator scripts in the repository). The contract is the V2 one (one `Surface` material, COLOR_0 with alpha as surface code, ground-centre
origin, glTF +Z front). Crowd people now wear a calmer wardrobe (dark band tees, denim, a few reds and one-off pops) with six hair and four skin
tones and nine poses (arms up, one arm, clapping, horns, leaning, neutral). Triangle counts are measurements, not limits.

| Asset | Size W × H × D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| razor-bridge-truss | 20.5 × 5.1 × 0.7 | 600 | parapet truss and fascia girder along both deck edges (2.7 m parapet keeps the chase-camera sightline) |
| razor-bridge-gate / -exit | 24.5 × 31.2 × 2.3 / 23.7 × 28.8 × 2.2 | 3,412 / 2,144 | asymmetric razor-blade portals at the bridge entrance and exit, lit RAZOR BRIDGE / CORE PIT signs, braziers on the blade tips |
| razor-bridge-stays | 17.5 × 19.4 × 69.5 | 1,464 | cable fans from an arch crown to the deck |
| razor-bridge-bent | 24.2 × 10.3 × 3.4 | 492 | portal bent with X bracing and a maintenance catwalk, every third support |
| razor-bridge-catwalk | 20.0 × 2.6 × 2.0 | 1,192 | hanging service walkway under the deck edge |
| riot-core-wall-furnace / -fans / -pipes | 16.0 × 12.6 × 3.6 / 16.0 × 9.0 × 4.9 / 16.1 × 9.0 × 4.9 | 1,348 / 2,728 / 2,764 | Core Pit machine walls: glowing furnace bay, three ventilation fan housings (the rotors are separate), pipe manifold with a service catwalk |
| riot-core-hoist / riot-core-ingot | 18.0 × 2.6 × 2.5 / 2.0 × 3.7 × 1.2 | 400 / 180 | overhead travelling crane; its hot ingot on a chain is a separate part that swings (sweep life entry) |
| riot-fan-rotor | 3.5 × 3.9 × 0.4 | 208 | six-blade fan rotor, spun by a rotate life entry on the fan walls |
| riot-core-portal | 29.5 × 18.4 × 6.4 | 3,496 | rebuilt Core Pit portal: graphite pylons outside the barrier line, a lit CORE PIT lintel, braziers |
| riot-core-rig | 17.6 × 2.4 × 18.0 | 1,812 | roof rig: air duct, pipe bundle, cable ladder and caged lamps |
| razor-press-frame / razor-press-head | 10.0 × 22.8 × 9.4 / 7.7 × 14.4 × 8.1 | 1,632 / 1,240 | rebuilt press: cantilever frame with guide rails, hydraulic housing and service platform; ram with rod, crosshead and roller shoes on the rails |
| riot-scaffold-tower | 7.0 × 17.9 × 6.8 | 2,612 | four-level scaffold with two crowd platforms, banner and speakers |
| riot-fence-run, riot-adboards, riot-tyres, riot-barrier-lamp, riot-props-a / -b | see GLBs | 2,004 / 484 / 1,912 / 108 / 872 / 1,456 | trackside layer: crowd fence with fans, sponsor boards, tyre piles, barrier lamp, stage gear and yard gear |
| riot-light-span | 22.2 × 11.7 × 1.4 | 1,604 | overhead light truss over Knife Alley with spot cans, speaker stacks and pennants |
| riot-chevron-post-l / -r | 4.7 × 5.6 × 1.3 | 280 | compact post-mounted bend boards (every third bend, so a bend is not always one giant plate) |
| riot-lamp-post | 5.2 × 14.9 × 1.8 | 416 | tall floodlight mast |
| riot-hall-a, riot-silos, riot-container-stack | 39.6 × 22.5 × 16.6 / 34.7 × 28.6 × 14.4 / 13.2 × 7.8 × 5.9 | 1,844 / 3,144 / 2,544 | industrial midground: sawtooth hall with chimney, silo cluster with conveyor and stair tower, stacked containers |
| riot-tower-c, riot-mast, riot-stack, riot-stage-tower | 18.6 × 52.5 × 15.6 / 7.2 × 50.7 × 7.2 / 19.2 × 41.5 × 12.5 / 12.8 × 29.6 × 9.6 | 1,980 / 972 / 1,064 / 1,468 | skyline variety: stepped block with a lit window grid, lattice radio mast, boiler house with three stacks, LED stage tower |
| riot-yard-a, riot-rails | 40.6 × 1.0 × 28.6 / 30.2 × 1.4 × 6.4 | 924 / 588 | ground patches: painted yard apron and rail siding (tonal variety on the infield terrain) |
| flame-riot | 3.7 × 7.4 × 5.3 | 780 | rebuilt flame: bulbous S-curved tongues, red to orange to yellow |
| riot-driftwall-l / -r | 16.6 × 7.9 × 3.4 | 780 | rebuilt driftwall: graphite panels between buttress ribs, red coping with lamps, three chevrons |

The dusk cubemap was regenerated with three mixed industrial skyline layers (sawtooth halls, silo clusters, stacks, cranes, lattice masts, stepped
blocks and only a few gothic towers) instead of one repeated spiky skyline (`tools/render_audit/skyboxes.py razorline_dusk`, `mixed_layer`).

The legacy Razorline kit (`razor-blade-arch`, `razor-banner`, `razor-barrier-a/b`, brake and gate modules) is no longer used by the track;
it stays in the repository because the full legacy build still exports it and the gate modules belong to the other Metal World 1 tracks.

## Iron Chorus kit (2026-10-07)

57 original, project-authored CC0 modules for the rebuilt track, modelled interactively through the Blender
MCP in isolated `IC_<asset>` scenes and published (master `.blend` plus runtime GLB). Every asset has one
`Surface` material with COLOR_0 vertex colours, no textures and no animations; motion (rotating fans and wheel,
animated crowd, press rams, flames) is done by the engine's life entries. The palette is red / orange /
anthracite / near black with electric blue and violet accents and warm yellow-black hazard stripes. Emissive
parts avoid the shader's amber accent colour (r > .75, g > .28, b < .15) so they are not dimmed by the music
breathing. Dimensions are measured from the exported GLBs (Y-up, +Z front, origin on the ground). Triangle
counts are measurements, not limits. The daylight sky master is `sky-iron-day.blend`.

| Asset | Size W × H × D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| amp-rack-tower | 3.3 × 7.4 × 2.7 | 588 | canyon, forge |
| amp-wall-a | 16.5 × 22.9 × 7.8 | 5,228 | Amp Canyon wall |
| amp-wall-b | 16.5 × 20.2 × 8.0 | 4,308 | Amp Canyon wall |
| amp-wall-c | 8.5 × 28.2 × 6.8 | 3,880 | Amp Canyon wall |
| backstage-hall | 16.5 × 14.1 × 46.0 | 3,160 | Backstage Cut hall |
| backstage-step-board | 8.4 × 6.8 × 0.7 | 764 | Backstage Step name board over the route's kicker (Sprint 6 I01-T08) |
| blimp | 21.8 × 21.8 × 44.0 | 2,544 | sky life (orbit); RIFFCHARGED on both sides since 2026-12-30 (object `txt-riffcharged`) |
| bridge-pier | 24.3 × 10.1 × 5.2 | 204 | piers under the guitar descent |
| chevron-board-l | 9.0 × 4.9 × 0.6 | 452 | corner boards |
| chevron-board-r | 9.0 × 4.9 × 0.6 | 452 | corner boards |
| container-stack-a | 16.6 × 7.7 × 3.9 | 1,112 | backstage freight |
| container-stack-b | 16.6 × 7.7 × 3.9 | 1,112 | backstage freight |
| crowd-block-a | 15.9 × 5.1 × 5.8 | 8,872 | animated fan pit |
| crowd-block-b | 15.8 × 5.1 × 5.8 | 8,888 | animated fan pit |
| ferris-base | 36.3 × 31.4 × 15.7 | 428 | infield landmark |
| ferris-wheel | 57.8 × 57.8 × 5.1 | 3,648 | rotating wheel |
| festival-tent-a | 18.4 × 11.6 × 18.4 | 88 | infield |
| festival-tent-b | 18.4 × 11.6 × 18.4 | 88 | infield |
| festival-tent-c | 18.4 × 11.6 × 18.4 | 88 | infield |
| flame-big | 6.8 × 6.5 × 5.9 | 480 | animated fire |
| flame-brazier-tower | 3.9 × 10.3 × 3.7 | 424 | flame tower |
| flame-torch-tower | 6.3 × 16.7 × 6.0 | 904 | flame tower |
| flight-case-stack-a | 3.3 × 4.6 × 2.3 | 1,272 | backstage |
| flight-case-stack-b | 5.5 × 4.1 × 2.3 | 1,692 | backstage |
| forge-crane | 33.4 × 25.8 × 8.7 | 4,728 | Steelworks landmark |
| forge-furnace | 19.6 × 27.0 × 15.0 | 1,320 | Steelworks landmark |
| forge-gantry | 32.2 × 16.1 × 4.0 | 4,048 | Steelworks portal |
| forge-gear | 12.1 × 12.2 × 2.1 | 1,016 | Steelworks gear |
| forge-press-frame | 9.4 × 20.3 × 9.3 | 964 | press frame (static) |
| forge-press-head | 4.6 × 10.6 × 6.2 | 352 | press ram (animated) |
| forge-wall-a | 16.6 × 21.9 × 9.6 | 888 | industrial wall with furnace mouth |
| forge-wall-b | 16.6 × 20.0 × 9.6 | 1,212 | industrial wall with tanks |
| foundry-lane-board | 8.4 × 6.8 × 0.7 | 632 | Foundry Lane name board over the corridor (Sprint 6 I01-T05) |
| giant-guitar | 57.0 × 9.8 × 236.6 | 5,324 | Guitar Bridge |
| grandstand-lite-a | 16.6 × 10.6 × 14.5 | 6,868 | packed stands, far field |
| grandstand-lite-b | 16.6 × 10.6 × 14.5 | 7,060 | packed stands, far field |
| grandstand-tall-a | 16.6 × 10.9 × 14.5 | 17,656 | packed stands, near field |
| grandstand-tall-b | 16.6 × 10.9 × 14.5 | 17,380 | packed stands, near field |
| ground-dirt | 54.8 × 0.1 × 43.4 | 104 | infield ground |
| ground-yard | 67.5 × 0.1 × 44.1 | 200 | infield ground |
| iron-barrier-a | 0.7 × 1.3 × 4.5 | 376 | road wall kit |
| iron-barrier-b | 0.7 × 1.6 × 4.5 | 392 | road wall kit |
| iron-leap-board | 5.0 × 6.8 × 0.7 | 436 | Iron Leap name board beside the risk ramp of the Speaker Jump (Sprint 6 I01-T07) |
| iron-pit-stand-deck | 16.9 × 5.1 × 15.9 | 732 | steel deck under a `grandstand-iron` (same origin and front, stand at y 5.0) behind the pit garages (Sprint 6 I01-T13) |
| jump-arch | 44.2 × 26.1 × 5.1 | 6,268 | Speaker Jump |
| lava-pool | 17.0 × 0.3 × 16.6 | 272 | Steelworks |
| light-mast | 7.2 × 19.3 × 2.4 | 1,476 | floodlight masts |
| main-stage-led | 104.0 × 53.0 × 26.2 | 12,288 | Main Stage |
| metal-banner-c | 4.6 × 15.1 × 1.0 | 444 | skull banners |
| metal-banner-d | 4.6 × 15.1 × 0.6 | 164 | bolt banners |
| riot-container-stage | 57.0 × 23.4 × 23.0 | 10,492 | Razorline Riot container stage: stacked containers, asymmetric amp walls, diagonal LED backdrop, box-truss roof on two lattice towers, LED columns, static sirens, fan zone (Sprint 6 R02-T03; origin on the ground at the footprint centre, front +Z; one `Surface` material, alpha 0 emissive / .5 metal / .75 paint) |
| rock-butte | 38.0 × 29.8 × 29.2 | 94 | far field |
| rock-mesa-a | 67.2 × 25.4 × 48.5 | 141 | far field |
| rock-spire-cluster | 32.2 × 35.2 × 23.6 | 188 | far field |
| shortcut-board | 8.4 × 5.6 × 0.7 | 476 | shortcut signs |
| speaker-tower-giant-a | 6.7 × 17.6 × 5.6 | 3,888 | towers |
| speaker-tower-giant-b | 8.9 × 23.4 × 4.5 | 8,376 | towers |
| speaker-tower-giant-c | 13.5 × 32.7 × 6.4 | 6,672 | towers |
| stage-crate | 3.5 × 3.7 × 2.8 | 616 | Backstage Cut obstacle |
| start-grid | 12.0 × 0.1 × 19.5 | 624 | grid markings |
| tour-bus | 3.8 × 5.4 × 12.3 | 376 | infield |
| vent-rotor | 3.4 × 2.7 × 3.4 | 168 | rotating fans |

## Iron Chorus V4 pass (2026-10-08)

Rebuilt or added interactively through the Blender MCP (primitives, extrusions and lofted profiles built in the live scene; no
generator scripts are kept in the repository). Each module is an `IC_<asset>` scene saved as `<asset>.blend`, with the
`Surface` / COLOR_0 contract, exported through `tools/blender/anime_polish.py`. `tools/blender/validate_anime_assets.py` re-exports every
master into a scratch folder and checks it against the runtime GLB (27 of 27 match, no warnings). Size is W x H x D in metres as exported,
triangles are measurements, not limits.

| Asset | Size (m) | Triangles | What changed / why |
| --- | --- | ---: | --- |
| amp-gantry | 38.6 × 22.7 × 4.9 | 2,924 | new: truss gateway over the Amp Canyon road, hanging line arrays, skull banner |
| amp-wall-a | 16.6 × 22.2 × 7.4 | 9,024 | rebuilt: three guitar-amp stacks of different heights, slanted bass cab, heads with knobs and pilot lights |
| amp-wall-b | 16.7 × 20.9 × 8.4 | 4,128 | rebuilt: subwoofer wall with bass ports, hanging line arrays |
| amp-wall-c | 8.6 × 29.6 × 7.4 | 3,052 | rebuilt: slim bass tower with horn crown |
| speaker-tower-giant-a | 6.7 × 17.1 × 7.0 | 2,340 | rebuilt: PA tower with horns and floodlights |
| speaker-tower-giant-b | 8.9 × 23.0 × 8.0 | 3,928 | rebuilt: leaning stack with line array |
| speaker-tower-giant-c | 13.5 × 35.2 × 7.0 | 8,760 | rebuilt: stepped three-column monolith with crown and skull plate |
| grandstand-tall-a / -b | 17.0 × 13.1 × 15.6 | 33,376 / 33,180 | rebuilt: terraces with benches, aisle and rails, side cheeks, advertising board, roof truss, floodlights, hanging speakers; every fan is a person (head with hair or cap, torso, arms, legs, nine poses) |
| grandstand-lite-a / -b | 16.8 × 13.0 × 15.6 | 12,534 / 12,228 | rebuilt: same stand with simpler fans for the far field |
| crowd-block-a / -b | 16.2 × 4.4 × 4.8 | 5,658 each | rebuilt: standing mosh-pit fans on stepped risers, raised banners, crowd barrier; animated by the engine |
| flame-big | 3.2 × 6.1 × 4.3 | 376 | rebuilt: four lofted tongues (red to orange to tip), flickered by the `flicker` motion |
| flame-core | 1.2 × 4.4 × 1.8 | 282 | new: lighter core inside the flame, swirls on its own clock |
| flame-brazier-tower | 3.7 × 10.3 × 3.7 | 1,536 | rebuilt: braced tower, gas riser with valve, tank, guarded burner platform and nozzle crown |
| main-stage-led | 127 × 84.3 × 52.0 | 31,532 | rebuilt: wider deck with apron, two speaker tiers, LED wall with equaliser, roof truss grid with par cans and moving heads, burners, skull on a roof pedestal, banners, detailed rear wall |
| finish-gantry | 41.0 × 19.0 × 5.9 | 4,696 | new: finish line gantry with chequered beam, start lights, speakers and burner crowns |
| giant-guitar | 53.6 × 15.5 × 182.4 | 5,776 | rebuilt: sunburst body, pickups, bridge, knobs, rosewood neck with frets and strings on the road, pylons, headstock with tuners; everything above the deck stays outside the road width |
| forge-silo | 22.0 × 28.3 × 11.2 | 1,772 | new: three silos with catwalk, cage ladder, hoppers |
| forge-pipe-bridge | 32.4 × 15.3 × 4.8 | 1,720 | new: pipe rack with walkway spanning the road (9 m clearance) |
| forge-conveyor | 5.2 × 11.2 × 30.2 | 816 | new: inclined bucket conveyor with glowing slag |
| forge-ladle | 21.6 × 22.9 × 8.0 | 1,768 | new: gantry crane carrying a ladle, molten stream into a mould trough |
| backstage-cases | 6.7 × 2.9 × 4.0 | 1,108 | new: flight cases, a rack and a cable tray on a pallet |
| backstage-rack-wall | 6.8 × 4.3 × 3.8 | 1,584 | new: three equipment racks, console desk with monitors, cable bridge |
| backstage-truss-lights | 7.8 × 9.9 × 3.4 | 580 | new: free-standing truss tree with par cans and speakers |
| backstage-wagon | 3.8 × 2.8 × 2.3 | 556 | new: transport dolly with loaded cases |

Motion: `flicker` (new, `game/core/environment/motion.lua`) stretches and thins the flame with three incommensurate waves and deepens
with the music; the core uses the existing `rotate`. The coplanar cap faces of the speaker rim frustum (they lay on the steel can's front cap and under the cone's back cap and
flickered as z-fighting in the engine) were removed from every module that carries speakers. The skull of the Main Stage is the V3 geometry scaled 1.35 and lifted onto the roof.

The legacy kit table below is historical and still applies to the other tracks.

# Legacy Iron Chorus kit (historical)

Original project-authored CC0 geometry. Created through the connected Blender MCP
in isolated named scenes; the existing Wall of Sound was preserved.

Charcoal cabinets, faceted drivers, steel ribs/trusses, weighted supports and
restrained orange/amber accents repeat a consistent concert/industrial language.
Magenta waveform gates identified the former elevated Solo Route (removed in V2). The fan is
integrated into the furnace, and existing cyan pads retain boost guidance.

## Recorded measurements

Dimensions are width × height × depth, in metres. Each source has zero non-manifold
edges, identity visual transforms and origin (0, 0, 0) on the ground. Blender is
Z-up/-Y-front; exported GLBs are Y-up/+Z-front. One Surface material uses Color
exported as COLOR_0. No textures, animations or external dependencies.

| Asset | Dimensions (m) | Visual triangles | Materials |
| --- | --- | ---: | ---: |
| equipment-case-stack | 2.80 × 2.25 × 1.50 | 324 | 1 |
| final-riff-arch | 24.20 × 10.16 × 1.68 | 3,100 | 1 |
| furnace-module | 5.30 × 7.60 × 4.02 | 740 | 1 |
| metal-barrier-a | 0.65 × 1.50 × 4.50 | 376 | 1 |
| metal-barrier-b | 0.65 × 1.50 × 4.50 | 400 | 1 |
| pipe-module | 5.75 × 3.82 × 1.30 | 376 | 1 |
| solo-route-gate | 7.20 × 5.92 × 1.30 | 416 | 1 |
| speaker-tower | 2.80 × 6.40 × 2.40 | 1,024 | 1 |
| stage-truss | 6.18 × 1.00 × 1.00 | 344 | 1 |
| track-light | 1.10 × 5.75 × 1.15 | 140 | 1 |

Working files: `assets/blender/metal/<asset>.blend`.
Verified exports: `assets/processed/metal/<asset>.glb`.
Front, side, three-quarter and gameplay-distance reviews, plus machine-readable
reports are regenerated under `build/evidence/art-quality/metal/<asset>/`;
old source-directory previews have been removed.

## Authoring and integration

`tools/blender/metal_kit_geometry.py` provides closed-solid low-poly helpers.
`metal_kit.py` and `metal_kit_industrial.py` contain the ten original module briefs.
Creation deliberately rejects existing approved sources. Edit an approved working
file through Blender MCP; do not recreate it to adjust placement or palette.

Run the following background review with the names of edited modules:

```sh
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh --background \
  --python tools/blender/review_metal_kit.py -- speaker-tower stage-truss
```

The review reads the source and runtime export, checks topology/transforms/materials,
exports a scratch copy and verifies its GLB round trip. Add `--render` to generate
views under `build/evidence/art-quality`. It requires an isolated background process
and never saves a master or replaces a runtime export.

Place approved exports in `game/worlds/metal/track.json.landmarks`. Reuse `visual_kit`
barriers on existing wall boxes; do not replace collision with decorative meshes.
Only the four reachable Solo supports add simple collision boxes in this pass.
Track data and source GLB hashes are fingerprinted by the existing asset pipeline.

```sh
BLENDER=.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh ./tools/assets build
./tools/validate
./tools/defold smoke --cache /tmp/kart-tools --probe-timeout 600
./tools/defold polish-smoke --cache /tmp/kart-tools
```

Judge the chase-camera evidence in `build/evidence` after every meaningful visual
change. Blender views verify individual modules; gameplay wins for composition.
`assets/source` remains immutable. Provenance is in `assets/licenses/ASSETS.md`.

## World life and starter roster (2026-10-02)

See `docs/iron-chorus-world-life.md` for the implemented sky/background, ambient motion,
separate driver/kart configuration, new validated assets and final game evidence.
Current circuit: 150,016 triangles; 83 model components; 281 static + five kart bodies.
This pass adds no decorative collision or dynamic lights.

## Expanded circuit modules (2026-10-03)

Authored through background Blender (`tools/blender/make_kit.py` then `review_metal_kit.py`);
front is +Z, ground origin, one Surface material. Piston modules use a **front-plane origin**
(z=0 is the road-facing face; the body extends toward -z) so housing and head share one
placement and the head translates +Z by 0..reach (7.5 m).

| Asset | Dimensions w x h x d (m) | Triangles |
| --- | --- | ---: |
| piston-housing | 4.40 x 3.60 x 8.40 | 1,428 |
| piston-head | 3.00 x 2.55 x 8.20 | 428 |
| furnace-gantry | 32.00 x 11.50 x 2.40 | 2,400 |
| amp-tunnel-segment | 19.00 x 8.00 x 8.00 (tiles every 8 m) | 1,104 |
| amp-tunnel-portal | 19.00 x 9.80 x 2.40 | 2,172 |
| maintenance-door | 12.60 x 6.40 x 1.80 | 872 |
| maintenance-block | 14.00 x 7.40 x 22.00 | 1,636 |
| main-stage | 34.00 x 17.00 x 22.00 | 6,644 |
| stage-portal | 32.00 x 14.00 x 3.00 | 2,740 |
| led-screen | 13.00 x 8.40 x 1.80 | 1,364 |
| spotlight-tower | 2.60 x 11.00 x 2.60 | 860 |
| crowd-silhouettes | 8.00 x 2.30 x 3.60 | 1,996 |
| lane-lamp | 3.00 x 0.08 x 5.80 | 24 |

Placement is generated by `tools/asset_import/layout_scenery.py` (node-relative rules with
clearance checks); do not hand-place these in `track.json`. New emissive part names
(`piston-warning`, `screen-cell`, `tunnel-light`, `amp-glow`, `door-hazard`, `spot-lens`,
`portal-light`, `furnace-glow`, `stage-glow`) are registered in `anime_style.EMISSIVE`.
