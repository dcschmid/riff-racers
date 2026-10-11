# Cathedral Circuit (`cathedral_of_ash`, Doom Metal, 74 BPM)

Registry id `cathedral_of_ash` (display name **Cathedral Circuit** since the rebuild of 2026-10-11) · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/cathedral_of_ash.py`
(plus `cathedral_cuts.py`, `cathedral_pit.py` and the `cathedral_dress_*.py` modules) · `record_layout` 2.

A moonlit gothic ruin at night: a lap of 2521 m over four levels (ground, the raised apse, the gallery plateau at 15 m, the dive back to the nave), 394 nodes,
steepest grade 8.6 %, two shortcuts, two jumps and a pit lane. The old track (1324 m, Doom Gates, Crypt Drop) was replaced in place; its handover is
[../handover-track-3.md](../handover-track-3.md).

## Layout

| Section | Nodes | Length | What happens |
| --- | --- | ---: | --- |
| `nave` | 1-23 | 225 m | start grid under the gantry, a straight between the arcades, rib arches with chandeliers, the stained-glass rose wall as the destination; `nave_boost` pad |
| `north_transept` | 24-63 | 195 m | a left bend, a snaking S through broken side halls and arch gates; `transept_boost` pad |
| `grand_apse` | 64-97 | 339 m | the half-circle sweep on a raised viaduct (rise 5.4 m); the apse wall of 15 stained-glass bays stands on the outside of the bend, the winged guardian statue on the sight line from the apex; `apse_boost` pad |
| `south_transept` | 98-122 | 191 m | flowing counter-bends with ruin walls and an arch gate |
| `cloister` | 123-147 | 120 m | the courtyard ring (arcade bays, trees, the well); `cloister_boost` pad; **Cloister Cut** through the middle |
| `ruined_gallery` | 148-285 | 745 m | a U-turn, the long climb to the gallery plateau (4 m), the gallery loop; **Broken Gallery** over the collapsed bay; the plateau with the **Ruin Gap** jump |
| `bell_tower` | 286-321 | 265 m | the drop from the plateau (4.8 m), the dive with the `flank_boost` pad, the **Bell Tower Jump** over the broken bridge, the Bell Tower dead ahead |
| `final_nave` | 322-388 | 374 m | a bend, the long run west, the finale chicane back into the nave, the pit entry before it; `final_boost` pad |
| `pit` | 389-394 | 36 m | the pit lane stretch before the start |

The node step is 4.8 m on small arcs and 6 m on straights, and coarser (8-15 m) on the large arcs (apse R100, the R80 and R90 sweeps, the R46/R50 bends of the south transept) and on the long tapered or smoothly
climbing straights: curves cost one collision box per node and a tapered straight cannot merge, so the lap (the longest of the five) stays under the 1400 collider budget (1382). All dressing is placed in metres,
never in node counts, for the same reason.

Height: ground (0 m) in the nave and transepts, a raised road on arched viaducts in the apse (up to 10 m), the gallery deck at 4 m above the road of the loop, the plateau at 15.4 m,
the dive back to 0 m before the pit entry. Every raised road stands on `cath-viaduct-*` arch bays whose height matches the road, so no road floats.

## Shortcuts

* **Cloister Cut** (`cloister_cut`, kind `corridor`, 6 m wide, 91 m chord): straight through the courtyard instead of around its ring. A narrow pointed arch at the mouth, a short S
  between the arcade piers, the well in the middle, a hard exit. About 1.2 s faster than the ring when driven cleanly; a hard wall hit costs half the speed and forfeits the cut
  (`wall_penalty`). `confirm_gate` 3 keeps incidental passes from counting. Groove bonus 14.
* **Broken Gallery** (`broken_gallery`, kind `bridge` with a route ramp, 5.8 m wide, 135 m chord): the upper gallery of the ruined chapel. Broken stairs climb to a 4 m deck, a 1.9 m ramp
  launches over a 22 m gap (the collapsed bay; the flooded yard lies below), a landing platform and a stair back down. A kart needs about 17 m/s at the lip (`ai_min_speed` 17); below that it
  falls into the water and the shared recovery puts it back. The route data is described once in `cathedral_cuts.py`, the dressing reads the same numbers. Groove bonus 22.

## Jumps (twin ramps with landing zones)

* **Ruin Gap** at the end of the gallery plateau: `gap_normal` (offset -5.0, 8 m wide, 2.4 m high, impulse 7.8) is the safe line, `gap_risk` (offset +5.5, 5 m wide, 4 m high, impulse 10.8) is the high, narrow
  line over the collapsed bay. The main road has no deck under the gap (an `air` leg), so a missed jump falls to the yard. Landing zones `gap_normal_landing` and `gap_risk_landing` pay a boost for a clean
  landing.
* **Bell Tower Jump** after the drop: `bell_normal` (offset +5.0, 9 m long, 2.5 m high, impulse 8.0) and `bell_risk` (offset -5.5, 12 m long, 4.4 m high, impulse 11.2) over the broken bridge, with
  `bell_normal_landing` (clean, no boost) and `bell_risk_landing` (perfect, boost 9 for 1 s).

The sides swap between the two jumps. `special.lua` lets the AI choose by skill (`tests/competitive_ai.lua` covers the twin-ramp decisions); the real-engine `lap-probe` shows the expert profile using both cuts.

## Pit lane

A pit lane in the finale (`cathedral_pit.py`, `pit_data.build`): the entry 90 m before the finale chicane, a one-way lane with six bays (pitch 10 m) and a merge back onto the start
straight with a flared exit. The lane description is the Razorline one (`PIT` dict), adapted: entry/exit gantries with lit text, bay signs 1-6, walls, lamps and crew.
It has no pit-stop gameplay yet (later hooks only); `tests/cathedral_pit.lua` (75 assertions) checks the entry and exit windows and the bay geometry,
`tests/cathedral_exploit.lua` (29) the anti-exploit rules (the lane cannot be used to gain a lap or skip a gate). `./tools/defold pit-probe --track cathedral_of_ash` drives the lane in the real engine.

## Art and look

* **Mood**: night, blue-violet stone (road `[.23,.24,.31]`), warm torch and brazier pools, stained glass as the coloured emissives, a high moon, fog and bloom. Same technology as the other
  tracks, other numbers: the `look` table in `game/worlds/metal/cathedral_of_ash/overlay.lua` (exposure 1.10, saturation .94, bloom .72/.10, cool hemisphere light, stone road with sheen and detail).
* **Landmarks** (the hero silhouettes, placed relative to the lap): the nave arcade (rib arches with chandeliers, maroon banners with lit crosses on every second pier) with the rose wall at its end, the start gantry and pilgrim stands, the Grand Apse wall with the winged
  guardian statue, the cloister gate and well, the Bell Tower at the foot of the east straight, the far ring of spires. Every landmark is placed where the chase camera looks (it sees about
  12 degrees above the horizon and 300 m ahead): the statue stands on the sight line from the apex, the tower dead ahead from the plateau.
* **Sky**: the generated `cathedral-vault` cubemap (moon, cloud banks, three skyline layers with lit windows and a few watch fires), `tools/render_audit/skyboxes.py cathedral_vault`.
* **Kit**: 72 original CC0 modules modelled interactively through the Blender MCP in the live session (`cath-*` and `flame-nave`, about 43k triangles in total), listed with sizes and triangle
  counts in `assets/blender/metal/README.md`; no generator scripts, no `.blend` masters. Surface alpha codes: 0 emissive (windows, flames, signs), .5 metal, .75 paint, 1 matte.
* **Fire** is a model (`flame-nave`) plus a flicker life entry plus embers and smoke (`game/core/environment/fx.lua`) and a light pool for braziers and torches; it thins with the quality tier.

## Audio

`game/content/audio/worlds/cathedral_of_ash.json`: nine zones keyed by the section ids (`pit nave north_transept grand_apse south_transept cloister ruined_gallery bell_tower final_nave`),
emitters for torches, portal braziers, apse braziers and the bell. Music: Mureka `mureka.metal.cathedral_of_ash`, 74 BPM, section energy in the overlay.

## Progression and challenges

`game/content/foundation/tracks.json`: challenges `cathedral_podium`, `cloister_runner` (Cloister Cut), `gallery_leap` (Broken Gallery), `quiet_vigil`, `nave_pace` (lap under 96 s); `pace_target` 96 s;
`calibration` (track length 2521 m, flying laps and bands from `lap-probe` (novice 109.9 s, normal 100.6 s, expert 92.7 s, no hits or recoveries): novice 102-118 s, normal 92-106 s, expert 85-98 s); `record_layout` 2 (old best times do not compete with the new lap).
`game/content/foundation/results.json`: the crypt bonus became `cloister_cut_completion` and `broken_gallery_completion`.

## Tests

`tests/cathedral_circuit.lua` (layout, levels, both cuts, twin-ramp jumps, recoveries, a bot lap), `tests/cathedral_cuts.lua`, `tests/cathedral_pit.lua`, `tests/cathedral_exploit.lua`,
`tests/competitive_ai.lua` (rewritten for the new track: Broken Gallery by marks, twin-ramp decisions on a drop fixture, route prepare/special; not loosened), `tests/look.lua`.
Real-engine probes: `lap-probe` (novice/normal/expert), `cut-probe` (`broken_gallery`), `pit-probe`, `smoke`, `input-smoke`.
