# Thunderforge (`machine_reign`, shown in the game as Industrial Metal; Power Metal race theme, 120 BPM)

Registry id `machine_reign` (display name **Thunderforge** since the rebuild of 2026-10-11, the id never changed) · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/machine_reign.py`
(plus `machine_reign_cuts.py`, `machine_reign_pit.py` and the `machine_reign_dress_*.py` modules) · `record_layout` 2.

A thunderstorm over a mountain forge at night: a lap of 2467 m over three levels (the grid at 0 m, the climb plateau at 22.4 m, the cliff and forge level at 30 m, the drop to the
12 m floor and back to 0 m), 282 nodes, steepest grade 9.2 % (10.7 % before the T04-T01 flow pass), three shortcuts, two jumps (one on a shortcut, one with twin ramps), twelve timed hazards and a pit lane. Difficulty 4 of 5. The old Machine Reign (1102 m, Line Zero, Conveyor Cut)
was replaced in place; its handover is [../handover-track-4.md](../handover-track-4.md).

## Layout (eleven phases)

| Phase | Section | Nodes | Length | What happens |
| --- | --- | --- | ---: | --- |
| 1 START / FINISH | `start` | 1-17 | 204 m | the grid straight under the THUNDERFORGE gate (a steel gate with a lit sign on both faces and the bolt emblem), the pit lane running beside it on the driver's right |
| 2 LIGHTNING CLIMB | `climb` | 18-54 | 279 m | rising and narrower: S-bends up a rock wall (rock on one side, the gorge on the other), guardrails, warning beacons, lightning pylons; `climb_boost` pad |
| 3 STORMWALK | `bridge` | 55-83 | 244 m | the plateau with the gorge: a safe, longer loop or the **Stormwalk Connector**, the jump over the collapsed bridge with a crosswind (see Shortcuts) |
| 4 CLIFF RUN | `cliff` | 84-109 | 241 m | fast wide curves along the cliff, the whole valley and the forge below as the view; `cliff_boost` pad |
| 5 THE FORGE | `forge` | 110-133 | 184 m | the forge hall: a portal, ribs and slit walls, crucibles, machines and a lava lake; a readable road through orange light; **Anvil Passage** through the middle; `forge_boost` pad |
| 6 FORGE DROP | `drop` | 134-157 | 222 m | the steep descent (9.2 %) with the lower track visible below |
| 7 THE HAMMER | `hammer` | 158-193 | 298 m | a hairpin, a long straight and a left sweep to the Hammer gantry with twin ramps (see Jumps) |
| 8 MAINTENANCE TUNNEL | `tunnel` | 194-228 | 231 m | the hairpin on the 12 m level; the **Maintenance Tunnel** cuts through its neck |
| 9 THUNDER RUN | `thunder` | 229-261 | 312 m | fast S-bends, a descent, a long straight (`thunder_boost`) and the important last corner into the grid |
| pit | `pit` | 262-282 | 254 m | the grid straight again (`final_boost`) with the pit entry on it |

The node step is 12 m on straights and arcs, finer in the cuts; dressing is placed in metres (`walk` / `place` / `stations` in `machine_reign_dress.py`), never in node counts. 55 respawn points (a ring of gate respawns
plus `bridge_landing`, `furnace_mid`, `hammer_landing`, `tunnel_mid`, `bridge_mid`, `forge_top`, `drop_top`, `cliff_mid`), 23 checkpoint gates (the auto gates keep out of the three route windows).

## Shortcuts

* **Anvil Passage** (`furnace_cut`, kind `corridor`, 6.0 m wide, 113 m chord, forge level; the name until Sprint 6 T04-T05 was Furnace Cut): through the furnace hall instead of around its loop, straight at a giant
  anvil, one tight bend of 47 degrees to the left in front of it, an open right-hander back. Brake to 16-18 m/s for the bend: 0.6 to 1.6 s faster than the loop, exit boost included. A wall hit from 5.5 m/s forfeits the
  cut (see "The Anvil Passage"). Groove bonus 14.
* **Maintenance Tunnel** (`maintenance_cut`, kind `corridor`, 5.6 m wide, 79 m route, 12 m level): the hairpin is the slowest corner of the lap (26 m radius); the tunnel is a roofed gallery of three segments across its
  neck (a slight S), lit by lamps, behind an entrance portal with a hazard frame that reads **MAINTENANCE - AUTHORIZED CREW ONLY**. The gallery is deliberately open at its exit and has no hill over it: the chase camera trails
  about 8 m behind the kart and 5 m up, and a solid slab or hill around the tunnel ends swallowed it (found with real-GPU captures). About 1.5 s faster than the hairpin; the least forgiving cut of the lap. Groove bonus 14.
* **Stormwalk Connector** (`broken_bridge`, kind `bridge` with a route ramp, 5.8 m wide, 142 m chord; the name until Sprint 6 T04-T06 was Broken Bridge): the old gorge bridge is cut in two. A flared mouth, two small kinks, the climb onto a 2 m deck, a 1.9 m ramp (impulse 9.2)
  and the **Thunder Drop** over a 20 m gap with the gorge below, a landing platform and a descent. A kart needs about 16 m/s at the lip (`ai_min_speed` 17); below that it hits the abutment, falls into the gorge and the shared recovery puts it back
  at the start of the loop (`fall_node`). The safe route is the longer loop that bulges outward. The jump gains roughly 2-3 s. A gust blows across the climb in the last 2.2 s of every six (see "The Stormwalk Connector"). Groove bonus 22. The route data is written once in `machine_reign_cuts.py`; the dressing reads the same numbers.

All three are telegraphed by sign boards and mouth beacons; the only obstacles in them are the machines and walls the player can see.

## Jumps (twin ramps with landing zones)

* **Thunder Drop** (J1, ramp `bridge_kicker`) on the Stormwalk Connector: down from the broken bridge onto a painted landing field, 1.9 m below the lip. Optional: the loop around the gorge is the way without a jump (see "The Thunder Drop").
* **Anvil Hop** (J2, the twin ramps of The Hammer, node 188) after the long straight: `hammer_normal` (offset -5.5, 9 m wide, 2.6 m high, impulse 8.2) is the safe wide low service ramp, `hammer_risk` (offset +6.0, 5 m wide, 4.6 m high, impulse 11.6)
  the narrow high line over the service platform. Landing zones `hammer_normal_landing` (22-46 m, clean) and `hammer_risk_landing` (40-64 m, perfect, boost 9 for 0.5 s). Optional: a free strip of 4.5 m between the ramps is the way without a jump (see "The Anvil Hop").

## Pit lane (the Foundry Service Lane)

`machine_reign_pit.py` with `pit_data.build`: the lane leaves the grid straight 70 m before the first bay with an entry swing (58 degrees, radius 30, 44 m out to the driver's right where the garages are), runs
along the straight past twelve service bays (pitch 10 m, bay signs 1-12), merges back with a flared exit (80 m on a 50 m radius since the gameplay pass; the mouth is an eight-node widening of the road). The lane is deliberately longer and slower than the racing line (it loses about 3.4 s over
the gates it crosses, `min_ratio` 1.1); it crosses the gates 1 and 2 (they carry lane spans) so there is no second finish line and no lap can be counted twice. Entry and exit gantries with lit text, PIT ENTRY and PIT LANE
signs, wall pieces, lamps and crew figures. It is the lane of the pit stops (`docs/pitstop.md`), for the player and the AI.

## Art and look

* **Mood**: cold storm blue, dark steel and the warm orange of the forge. Anthracite wet asphalt (road `[.20,.21,.25]` with a strong sheen; never a big black area), orange kerb lines and edge lights, a hemisphere that is blue
  from above and orange from the lava below. The `look` table in `game/worlds/metal/machine_reign/overlay.lua` (exposure 1.12, contrast 1.14, bloom tinted toward the forge); light pools per hero model (gate, portal, crucible, lava pools, Hammer gantry, tunnel).
* **Landmarks**: the start gate, the pit complex, the Forge (portal, ribs, crucible and lava lake, the blast furnace behind it, stacks with flames, the pipe bridge and crane), the Hammer gantry, the Maintenance Tunnel portal and gallery, the rock walls and
  spires of the mountain, the far ring of silhouettes and cranes. Placed where the chase camera looks (about 12 degrees above the horizon, 300 m ahead).
* **Sky**: the generated `night-sky-thunder` cubemap (heavy cloud banks lit from inside, a skyline of the valley), `tools/render_audit/skyboxes.py thunder_storm` -> `game/render/thunder-storm.cubemap`.
* **Weather**: light rain around the kart (`environment.weather={rain=1.0}`: up to four emitters ride 24 m above the focus kart, slanted 8 degrees off vertical because an exactly vertical emitter has no defined sprite orientation), 24 distant lightning bolt entries (`tf-bolt-a/b/c`,
  emissive sheets that blink at irregular intervals and are switched off between two strikes; no full-screen flash), flames on the stacks, rotating gears and manipulator arms. Everything is visual only and thins with the quality tier.
* **Quality tiers**: `game/render/quality_presets.lua` is the only place for the numbers; the new keys are `rain` (share of the rain emitters: PERFORMANCE 0, LOW .34, MEDIUM .67, HIGH 1, ULTRA 1.34), `deco` (gears and arms) and `storm` (bolts).
  Gameplay is identical on every tier.
* **Kit**: 81 original CC0 modules (`tf-*`, about 71k triangles) modelled interactively through the Blender MCP in the live session, listed with sizes and triangle counts in `assets/blender/metal/README.md`.
* **Particles**: the particle effects (embers, smoke, sparks, rain) only had scale and alpha curves; RED/GREEN/BLUE curves are required or the vertex colour is black. All four effects now have them.

## Gameplay, collision and world-life pass (2026-10-13)

[../thunderforge-gameplay-pass.md](../thunderforge-gameplay-pass.md) has the full report. The track was audited, not rebuilt; layout, gates, route data, the ramps' numbers and the pace stay (the lap probe moved by 0.1-0.3 s: 105.56 / 99.11 / 92.33 s).

* **Collision:** the corner mitre (`corner_miter`) closed 142 gaps in the barrier of the bends (up to 2.35 m) and 199 nodes with holes in the raised road; the pit wall and the hall's wall panels, which stood across their wall lines as fins, run along them; a Furnace Cut gate leg, a hall rib and a bridge truss
  that stood on the road, in the corridor or on the shoulder were moved. The static audit reports 0 / 0 / 0, the real-engine `collision-probe` passes 311 trials (105 aimed at the joints of the barrier), colliders 1103 -> 906.
* **Hazards** (`machine_reign_hazards.py`, 120 BPM beat grid): three **Thunder Coils** (H1, two on the Lightning Climb, one on Thunder Run, see [The Thunder Coils](#the-thunder-coils-sprint-6-t04-t09-2026-12-25)), two **rockfalls** on the Cliff Run, two **Steam Vents** in the Forge (H2, see [The Steam Vents](#the-steam-vents-sprint-6-t04-t10-2026-12-25)), two **Hammer Sweepers** in the S of the Forge Drop (H3, see [The Hammer Sweepers](#the-hammer-sweepers-sprint-6-t04-t11-2026-12-26)) and a pair of **hammers** before the U-turn of The Hammer. Each is telegraphed for at least a second (a blinking beacon, a lit grate or a hanging head, a painted danger field),
  leaves more than 4.4 m of road free, never costs more than a quarter of the speed and a push (a third at the Hammer Sweepers, which are solid), and is dodged by the AI; the steam is a slick edge (`grate`), not a hit. Red-orange means danger, yellow and black a shortcut or a warning, blue the safe route.
* **Shortcuts and ramps** (steel variant of `circuit_masonry.py`): the mouths are painted into the road (dashed yellow lane lines and arrows along the route), start with a bolted threshold plate where the route leaves the road and end the barrier in striped terminals; the Hammer ramps stand on steel bodies with cheeks,
  coloured by their role (blue safe, red-orange risky), on a repaved approach with a hatched gore between them.
* **Pit lane:** the wall is continuous (it was a comb of fins), the mouth is an eight-node widening of the road, the merge takes 80 m on a 50 m radius; the swing itself is bound by the 110 % rule of the pit validator.
* **Life:** four far cranes slew, a push-pull cargo train and two ingot carts shuttle on rails, roof fans and the pit crew turn; `deco_rank` places each in the quality tiers.

## Integration, collision and world-life pass (2026-10-14)

[../thunderforge-integration-pass.md](../thunderforge-integration-pass.md) has the full report. The track was audited a second time, not rebuilt; layout, gates, routes, hazards, the Hammer ramps' numbers, the pit lane numbers and the pace stay. The static audit still reports 0 / 0 / 0.

* **Collision:** the **pockets beside every shortcut mouth and merge and beside the pit lane's mouth and tail** are closed (17 seal pieces and 13 connectors, barrier landmarks with a collision box: `machine_reign_dress_cuts.seal_mouths`, `track_mouths.mouth_walls` / `mouth_connectors`). An opening removes whole barrier segments, so a pocket of 2-4 m remained between the end of the barrier and the corridor's own wall; the destructive collision probe (`--boost`) drove a kart off the Furnace Cut's mouth. The probe has a new trial family for it (24 `opening` trials), the audit is still 0 / 0 / 0, colliders 906 -> 936 of 1400.
* **Pit lane:** the orange edge of the flared mouth and merge no longer steps (opt-in `palette.pit_edge_smooth` in `circuit_features.pit_lane`); the twelve service bays hold a tool cart, a tyre stack and a timing board (`tf-pit-cart / -tyres / -display`, behind the counter wall) and their light pools hang over the bay fronts, so the interiors are lit.
* **The Hammer:** a raised loading dock (`tf-loading-dock`) on each side of the road at the height of the ramp lips, on shortened trestles (the plateau is a viaduct), so the twin ramps read as the loading ramps of an old transport yard.
* **People:** every crowd jumps when the kart passes (`cheer`, 55 m, as on the Cathedral Circuit); two observation decks (`tf-deck-support`, a 6 m trestle under a terrace crowd) on the outside of the first climb bend and of the last corner.
* **Signs and background:** eight SECTOR boards (`tf-sector-sign-1..8`) at the start of each section; a cableway across the valley (`tf-cableway`, two banded lattice towers and a double cable with marker lamps, and a gondola, `tf-cable-car`, that rides it: one life entry in the `deco` class from MEDIUM up).
* Budgets: life entries 115 -> 118, model components of the race collection 236 -> 239 of 256; colliders 906 -> 936 of 1400 (the seals); 15 new CC0 modules (README table "Thunderforge integration kit").

## Final polish (2026-10-12)

[../final-track-polish.md](../final-track-polish.md). Layout, gates, the three cuts, the Hammer, the pit lane and pace are untouched (the AI got one shared corridor fix, see the polish doc). The audit measured this track as the emptiest (7.6 props within 60 m of the road
against 19-27 on the others): the **Forge Works** now stand behind the start and grid straights and across the valley (warehouses, container stacks, tank farms, floodlight towers, flare stacks with a flame, cooling towers
with steam, pipe racks, slag and wet concrete ground plates; 12 new modules, light pools for the floodlights, warehouses, tanks, flare and cooling tower), **work-crew terraces** with hi-vis and head lamps on the start and grid
straights, **windsocks** along the road, a marshal post, **road wear** (tyre marks, patches, stains, cracks).

## Rework after the track packages (2026-12-23)

* **Broken Bridge** counts from gate 6 instead of 4. Gate 4 reached onto the road, so a kart that only ran wide in the bend was charged with a failed shortcut, which is tyre damage. `tests/track_elements.lua` holds the rule for all 13 routes: the confirm gate reaches at most 0.3 m onto the road.
* **Marks on the road.** Boost pads and landing zones are now painted on the surface of the road (`circuit_features.boost_pad`, `landing_strips`, `road_under`); until then plain pads and landing zones had a fixed height of 1-9 cm and lay invisible under every raised road. Here that were the landing zone of the Hammer, `cliff_boost` (25 m up) and `forge_boost` (30 m up).
* **Pit lane funnel** (`taper` in `machine_reign_pit.py`): the apron opens over 16 m before bay 01 and closes over 12 m behind bay 12 instead of a step ([pitstop.md](../pitstop.md)). One wall module stood 0.87 m beside its collision wall; fixed by `pit_dress.wall_modules`.
* **Pit cost of the AI** 18.0 s instead of 14.0 s ([pit-strategy.md](../pit-strategy.md)), measured.

## Flow pass (Sprint 6 T04-T01, 2026-12-24)

Only the height profile changed (`HEIGHT_EASE` in `tools/asset_import/tracks/machine_reign.py`, `ease_grade` in `layout_path.py`, which now also takes a different ramp length for each end). The centre line in plan view, the 282 nodes,
widths, speed caps, gates, hazards, pads, ramps, the three shortcuts, the pit lane and the lap length (2467 m) are untouched.

The generator laid every climb and descent as straight pieces, so the slope changed in one node: 8.3 percentage points at the foot (node 17) and at the head (54) of the Lightning Climb, 7.4 at both ends of the Forge Drop (133, 157) and
3.3 inside it (139, 143), 5.8 at both ends of Thunder Run (228, 250), 3.2 at both ends of the Cliff Run (83, 109). Now the grade ramps in, holds and ramps out between the same levels:

| Window | Nodes | Ramps in / out | Grade before | Grade after |
| --- | --- | --- | --- | --- |
| Lightning Climb | 17-56 | 30 / 45 m | 8.3 % | 8.5 % |
| Cliff Run | 83-109 | 30 / 30 m | 3.2 % | 3.6 % |
| Forge Drop | 133-158 | 36 / 36 m | 7.4 -> 10.7 -> 7.4 % | 9.2 % |
| Thunder Run | 228-250 | 30 / 30 m | 5.8 % | 6.8 % |

The largest grade step of the lap is 2.8 points (node 55). 108 nodes move by at most 1.2 m. The windows end on nodes whose height other things rely on: the flat grid straight with the pit exit, the fork (56) and the merge (81) of the
Broken Bridge, the level forge, hammer and tunnel floors (`tests/thunderforge_circuit.lua`), the foot of the last straight. The climb now ends at the fork, two nodes later than before; that is why it did not get steeper. The crest at its
head hides the road from 88 m ahead instead of 64 m.

Measured: the lap probe gives the same times, speeds and line at all 210 gate lines (105.73 / 99.20 / 92.35 s), only the height differs. In the rain nothing changed either: 119 against 126 hard wall hits in nine engine races each
(twelve karts, four laps), which is within the scatter.

**Puddles (follow-up, same day).** The hard wall hits in the rain came from the standing water: a puddle is aquaplaning above 17 m/s, and in a bend that ends in the barrier. Three of the fourteen puddles are gone: node 50 (in a bend on the
climb, now 7.5 % steep by the measure of the planner, which allows 7 %: water runs off there), node 242 (the bend of the Thunder Run) and node 257 (the last bend, six nodes behind `thunder_boost`). Nine engine races each in the rain (twelve karts, four laps, the
same seeds): 126 hard wall hits with them, 43 without. The planner's rules leave no harmless place for a replacement. Puddle 229 now fills first (`thr` 0.26, the part of puddle 50), so light rain still shows standing water. Three more
went the same day: 62 in the bend of the bridge plateau (8 hard hits in 18 races with it, 1 in nine without), 161 before the hammers and 219 in the second hairpin (32 of the 40 hits that were left in nine races). Eight puddles
are left, the fewest `weather_content.py` allows: 70, 87, 105, 154, 178, 201, 229, 237. (T04-T14 moved four of them outward and lets 178 fill earlier, see below.) `tests/test_puddle_places.py` holds the six nodes, `weather_content.py` the slope limit on every track.

Puddle 154 (end of the Forge Drop, T04-T03 follow-up) cannot go, eight is the minimum, and every free node of the planner lies in a bend that already threw karts out. It moved to the very edge of the road instead and became smaller:
8.2 m from the middle with a radius of 1.2 m (was 4.64 / 2.8). Karts pass there at 35 m/s up to 6.2 m from the middle, and most of those that graze the water end in the wall. Hard hits behind it in engine races in the rain: 6 in nine
at the old place, 21 in nine at 6.2 / 2.3, 3 in eighteen at 7.0 / 1.8, none in eighteen at the edge (`T04_T03_evidence/followup/`).

**Not changed, on purpose.** The plan has no transition curves; the largest curvature steps are the changes of direction in the tunnel hairpins (R 21, nodes 199-208). Twelve karts drive them without touching a wall in the dry, and spirals do
not fit the node spacing (tried on the Cathedral ring in C03-T01). The Hammer stays behind the bridge although the task's flow list names it first: moving it would be a new track.

## Light axes and forge light (Sprint 6 T04-T02, 2026-12-24)

The power metal language of the pit halls (war hammer, shield, plain geometric ornaments) now stands on the road, and the light tells one story: **gold is the forge, storm blue and electric white are the storm.** They stand opposite each other,
gold always on the driver's left, blue on the right. `tools/asset_import/tracks/machine_reign_dress_axis.py` places everything; three areas, two changes each:

| Area | 1 | 2 |
| --- | --- | --- |
| Entrance (nodes 1-22) | two mast pairs, `tf-axis-hammer` left and `tf-axis-shield` right, at z 77 and 178, 3.3 m behind the barrier line | a storm-blue pool on the rock at the foot of the Lightning Climb |
| The Forge (105-118) | the light of the portal and the crucible rebuilt (below) | `tf-forge-crest` on the portal: a gold hammer on a round plate of black iron on the left pillar, a storm-blue kite shield on the right one, ten ornaments along the arch, a gold and a blue pool in front of them |
| Finish (250-282) | two mast pairs on the grid straight, z -211 and -146 | a storm-blue pool outside the last corner |

**Forge light.** The portal pool lit asphalt and lines to the same orange, and on a wet road the portal, the crucible and the gate of the cut (today the Anvil Passage) threw a yellow-white glare over the line and the arrows. The glow of the forge comes from its emissive panels, so
the pools could shrink: portal 32 m / 2.8 at 12 m height -> 24 m / 1.0 at 22 m, crucible 46 m / 3.0 -> 20 m / 0.5, Cut gate 1.9 -> 0.7, hall ribs 1.6 -> 0.7 (the ribs hang over the middle of the road, so each one shone back under the kart). Contrast of the better edge line to the asphalt, 1280x720, eleven nodes, up to 45 m ahead (lowest value before -> after):
dry 1.1 -> 3.7, heavy rain 1.0 -> 2.4. Beyond 60 m in the rain the value is that of the unlit road, 2 to 5.

**Rules.** The lights of the axes are steady: no music entry, no flicker, no blink (`tests/thunderforge_circuit.lua`). The lights of the masts and of the forge stay at an intensity of 1.4 or less, the four free pools at 1.6: stronger ones left a glare over the edge line in the rain. No coil stands at the road side (the coil is the
warning of the Thunder Coils), no rune posts (those are Frostfire's). The ornaments are plain shapes, never letters or runes, and a shield never carries a bolt: the first version, a round blue shield with a white bolt in a pale ring, resembled the "flash and circle" of the British fascists of the 1930s and was replaced the same day (T04-T03 follow-up)
by the kite shield with a cross band and a boss that also stands on the shield arches of the Forge Stage. The right-hand masts leave the pit sign and the pit gantry free from 120 m on.

## The Forge Stage (Sprint 6 T04-T03, 2026-12-24)

The hero setpiece of the Forge Drop: a war hammer 43 m tall stands on its handle in the valley, its head is the roof of a concert stage, the handle the back wall. `tf-forge-stage` with a fan platform under a shield arch (`tf-shield-arch`)
on either side and a storm coil (`tf-storm-coil`) behind each arch, all at scale 1.2, placed by `tools/asset_import/tracks/machine_reign_dress_stage.py`.

* **Site.** Measured, not guessed: a scan over the whole ground scored every free spot by how large, how central and for how many metres of road the chase camera sees it (rocks, halls and the road decks hide it). The winner is (-378, -328), straight
  ahead of the descent: in full view for 195 m (nodes 135-155, 272 to 88 m away, never more than 38 degrees from the middle of the picture), on the longest stretch that had no landmark and no decision. A short second look comes from the approach to the Hammer jump, over the left ramp.
* **Order.** The stage is placed last and only the two rock needles on its site give way. Placed before the filler rules it would have moved rocks and far buildings on the whole track, because they draw from seeded streams.
* **Safety.** The nearest vertex is 23.7 m from the edge of the road (16 m wide there), so nothing has a collider. From no node does the group hide the road up to 150 m ahead or a warning point (hazard, ramp, landing, chevron, shortcut mouth) of the
  next 250 m of the lap.
* **Tunnel portal.** It stands behind the stage, seen across the valley from the whole descent. The coils stood beside the arches at first and the right one hid it; 18 m behind the front line of the stage they leave it free, and their heads still rise
  over the arches from every node of the descent (`T04_T03_evidence/followup/portal_free.py`; `tests/thunderforge_circuit.lua` holds the sight line).
* **Light.** Steady, no music entry, no flicker. The two rules have a low priority (1.3 and .7) on purpose: the shader has six light slots, and a higher one took them from the beacons of the jump and the tunnel mouth.
* **Signs.** One hammer, never two crossed ones (the sign of a far-right group). The shields are kites with a cross band, without a bolt. The arches carry no lit strip, because the yellow chevrons of the bend stand in front of them.
* The fan platforms carry people since T04-T04 (next section).

## The audience (Sprint 6 T04-T04, 2026-12-24)

1,033 people instead of 340. The new ones stand where the lap had nothing to look at, placed by `tools/asset_import/tracks/machine_reign_dress_stands.py`, last of all in `dress()`, so no seeded filler rule moves.

| Place | What | People | Distance |
|---|---|---|---|
| Main grandstand, left of the start straight | seven covered segments (`tf-stand-a` with a war hammer on the gable, `tf-stand-b` with a shield), four before the gate along the grid, three after it, opposite the pit halls | 512 | nearest vertex 6.9 m from the edge of the road, 2.9 m behind the barrier |
| Panorama gallery, outside the bend of the bridge plateau | two halves of `tf-gallery` in a shallow arc on lattice towers 28.5 m high, the deck 6 m above the road | 91 | 23.7 m |
| Platforms beside the Forge Stage | `crowd-tf-deck-a / -b` on the two `tf-shield-arch` | 90 | 88 m and more from the camera on the descent |
| Eight terraces and two trestles (LOOK-01) | unchanged places; the white bolt on their shields became the band and boss of the light axes | 340 | as before |

* **No clones.** Four different crowds share the seven segments, and no two neighbours are the same; every person has their own beat, height and movement (`docs/crowd-lod.md`).
* **Safety.** No collider: a kart cannot reach any of it. Every block of people is more than 30 m from steam, arc, rock fall, hammer and open fire. `crowd_contract.py` tests the whole surface against road, shortcuts and pit lane.
* **Sight.** From no node does a stand hide the road up to 150 m ahead or a warning point of the next 250 m. The yellow bend boards of the plateau stand in front of the dark gap between the gallery towers, below the people.
* **Light.** The stands glow by themselves (lamp bars and spots with an emissive surface) and have **no light rule**: tried, and seen from nodes 63 to 67 the gallery took the slots of the two beacons at the mouth of the Broken Bridge (six light slots per frame).
* **Windsock.** The first windsock moved 42 m down the straight; it hung in front of the last segment.
* **Signs.** Hammer or shield alone, diamonds, hourglasses, chevrons and bars. The flags of the fans carry a diamond; the shared flag of the other tracks has a bolt, which Thunderforge does not use on cloth or shields.

## The Anvil Passage (Sprint 6 T04-T05, 2026-12-24)

Shortcut A, a real decision instead of a free bonus. The place and the id (`furnace_cut`, nodes 111 -> 130, entry gate 10; 131 until T04-T15) are the old ones; there is no second route.

**Why.** The Furnace Cut had kinks of 2 m in a lane of 6.2 m, and a wall only counted from 6.5 m/s. In eight 12-kart races all 512 AI entries came through, and so did every gamepad run between 14 and 25 m/s, dry and in the rain.

**The lane** (`ANVIL` in `tools/asset_import/tracks/machine_reign_cuts.py`; s = metres along the chord from the fork, v = metres to the driver's left):

| Part | s | What the driver does |
|---|---|---|
| Mouth and gate | 0-35 | straight, 35 m to brake; the giant anvil stands exactly ahead, the horn, the glowing sword and the four arrows on its board point left |
| The bend | 35-44 | 47 degrees to the left, radius 12 m, 6.0 m wide: 16 to 18 m/s, 20 with luck |
| Around the horn | 44-65 | a right-hander of 69 degrees along the channel walls, radius 18 m: easier than the bend the board announces |
| Run out | 65-104 | opens up; the walls end at the edge of the road, from there the lane runs onto the outer lane, parallel to the road (since T04-T15; before, the last 20 m ran into the middle of it). The driver's right is open so that the road karts can be seen before the merge |

**Risk.** A hit from 5.5 m/s (it was 6.5) forfeits the cut and takes 80 % of the speed (it was half); the failed attempt damages the tyres (`game/core/pit/damage.lua`, shared rule). No checkpoint credit inside, as before.
**Reward.** Only a clean run gets the exit boost of 12 m/s for 1.6 s; the way through the bend alone is worth little at race pace. The walls end 12 m before the merge; from there the route field `exit_width` (13 m, `core/track/routes.lua`) lets a kart run wide on the open road without losing the cut.
**First version, dropped.** The right-hander around the horn had a radius of 11 m. Every gamepad run in the engine that braked for the signed bend crashed in the unsigned one behind it. Judge a cut in the engine: the Lua pilot steers without delay and gets through about 2 m/s faster; with its steering four frames late it matches the engine.
**AI.** `ai_line_mistakes` 3.0 lets the existing line slips reach the lane; the points carry the pace (17 m/s in the bend). The race AI code is unchanged. The calibration driver of the reference laps cannot brake for a bend by itself; the route field `brake_for` (first point, last point, m/s) tells it where (`ai/navigation.lua`).

**Dressing** (`channel()` in `machine_reign_dress_forge.py`). `tf-anvil` stands on its own steel column on the ground of the gorge, four `tf-anvil-wall` on struts line the outside of the bend. The three machines and the two robot arms moved
from the edge of the cut, where they hung in the air, onto the foundry deck beside it. One wall panel of the hall that would have reached 1.2 m into the lane is gone. Ten `tf-lane-joint` plates close the wedges that the straight floor pieces leave open on the outside of the corners. The nearest vertex to the lane is the outer face of the corridor wall
plus 0.25 m. The steam vents, the crucible and the lava lakes stay outside the lane.

## The Stormwalk Connector (Sprint 6 T04-T06, 2026-12-24)

Shortcut B. The place and the id (`broken_bridge`, fork at node 56 -> 81, entry gate 7; the route itself starts at node 54 since T04-T15) are the old ones; there is no second route, and the section of the lap (id `bridge`) reads STORMWALK since 2026-12-29 (owner decision; BROKEN BRIDGE before). The id stays because tests, telemetry, results and saves use it.

**Why.** The bridge had no risk of its own above 18 m/s: in eight simulated 12-kart races all 417 AI entries came through. A gap that only punishes slow karts is no decision for a fast one.

**The wind** (`WIND` in `tools/asset_import/tracks/machine_reign_hazards.py`, hazard `stormwalk_wind`): the existing hazard kind `grate` with the cue `wind` and the field `route`. It is the first hazard that stands on a shortcut.

| | |
|---|---|
| Place | the foot of the climb, 33.5 to 41.5 m behind the fork (until T04-T12: 34 to 48 m), over the whole deck; it ends 10.5 m before the ramp and never touches the road |
| Clock | 6.0 s (12 beats): quiet 1.8 s, warning 2.0 s, then the gust for 2.2 s |
| Effect | carries the kart sideways to the driver's left (lee side) at up to 4.8 m/s, eased in and out by the clock and over 3 m at both ends. Grip, steering, speed and tyres are untouched: a kart on the right half of the deck, or one that steers against it, stays on |
| Warning | two windsocks hang when it is quiet, rise during the warning and stand out while it blows; three white arrows above the name board and two red-orange bars on the posts light up with the warning; pale streaks cross the deck during the gust. The deck has red-orange rungs and white arrows where it blows |
| A fall | the kart rolls on through the gorge below the loop; the route field `fall_node` (`core/track/routes.lua`, 66 m behind the fork) sets it back to the start of the loop. Without it the recovery took the point nearest the kart and a fall was 1.2 to 2 s faster than the road; now it costs 1.8 to 2.7 s against the road |
| Sound | none of its own; the storm of the zone is the bed (`ambience.lua`) |

Code: `gimmicks.blow` (strength at a place and time), `zones.grates` (moves the kart), `core/ai/navigation.lua` and `revenge.lua` skip hazards on a route, because their lanes are measured from the road. The AI does not see the wind and holds the middle, where it gets over.
Validator (`check_wind` in `tools/validation/expanded.py`): a wind stands on the deck of a shortcut, ends at least 10 m before its ramp and stays away from the main road, only carries (no grip, no penalty), and is not stronger than a kart can hold.

**Hazard H4, Storm Crosswind (Sprint 6 T04-T12, 2026-12-26).** This wind is the fourth hazard of the track; there is no second one. The check of T04-T12 found that it spoiled the jump behind it: the field was 14 m long and ended 4 m before the ramp, so a kart that steered back
against the gust was still going sideways at the lip, flew slantwise and missed the landing on the windward side. In engine races 119 of 120 falls of the race AI were of that kind, none of them at the edge the wind blows to; a gamepad driver in the middle with 200 ms of reaction landed up
to 2.4 m off the middle (the deck ends at 2.9 m) and fell once in four runs in heavy rain. Now the field is 8 m long at the same strength and clock and 18.5 m lie between its end and the lip.

* The middle and the windward half are safe at 18 to 25 m/s, also with 200 ms of reaction and even if the gust never ended. The left edge (1.6 m off the middle and more) stays the risk.
* The signal is a promise: whoever passes the fork while it is dark meets no gust (from 18 m/s on; the jump needs 16.5 m/s at the lip).
* Different from H1 to H3: the coils and the hammers cost speed, the steam takes grip and pushes away from a wall. The wind takes neither speed nor grip and pushes toward an open edge, and it stands on a shortcut: whoever does not want it takes the loop, where no other hazard stands.
* Every warning is a picture (arrows, bars, windsocks, streaks, painted rungs), also on the lowest graphics level, in heavy rain and in dense fog.

**Dressing.** `tf-stormwalk-truss` replaces the first straight truss, whose front cross beams hung 0.7 to 1.0 m above the climbing deck so that karts drove through them. The new one follows the slope, its beams lie under the deck, and its lee side is torn off: that is where the wind throws you. `tf-stormwalk-landing` replaces the second one, whose left side hid the karts on the loop from 46 to 25 m before the merge; it is open on that side, and from 33 m on every kart beside you is in full view. `tf-wind-field` marks the deck, `tf-wind-lamp`, `tf-wind-sock` and `tf-wind-gust` are animated by the clock of the hazard (`life.lua`). No colliders.

## The Thunder Drop (Sprint 6 T04-T07, 2026-12-25)

Jump J1. The ramp (`bridge_kicker`, height 1.9 m, impulse 9.2), the ids, the gate and the respawns are the old ones; new are the landing edge, what stands under it, and that a driver sees where to land.

**What was wrong.** The ground rule of the kart (`core/kart/controller.lua`) puts a kart that is up to 1 m below a surface on top of it. With the edge 82 m behind the fork and only decoration under it, a kart with 16.4 to 17.5 m/s at the lip was put up to 1.23 m
higher in one tick, and a slower one flew through the platform and its pier and landed in the gorge behind them. A striped bar 1 m high and two lamps without colliders stood across the front of the platform and hid it from the lip.

**The landing.** The edge stands where a kart with 16.4 m/s arrives at deck height (80 m, the platform is 16 instead of 14 m long). Under it stands an abutment: a wall 7 m wide from the floor of the gorge to 0.2 m below the deck, its face where the road surface begins (0.4 m before
the edge). Numbers in `BRIDGE` (`gap`, `platform`, `abutment`) in `tools/asset_import/tracks/machine_reign_cuts.py`. Measured in the engine:

| Speed at the lip | Before | Now |
|---|---|---|
| up to 15.8 m/s | through the platform, down behind it | stopped by the abutment, falls in front of it, set back to the start of the loop |
| 15.9 to 16.0 | falls | scrapes over the edge, loses 3 to 6 m/s, step in height at most 0.36 m |
| 16.4 | lifted 1.23 m | clean, 0.00 m |
| 17.0 | lifted 0.57 m | clean, 0.00 m |
| 18 to 25 (more is not possible there) | clean, comes down 81.8 to 90.2 m behind the fork | the same |

Higher or lower walls were worked out tick by tick: with the top 0.3 m below the deck (the rule of the Backstage Step on Iron Chorus) and the face 0.1 m farther out, a scraping kart was still lifted 0.8 m. The other route jumps of the world were not looked at.

**What the driver sees.** `tf-thunder-landing`: a storm-blue field with a white touch-down line, a lightning bolt and two arrows, a warning band on the front, a gold bolt on each side of the edge and the name on a gate behind the field (7 m clear height). Nothing stands in the flight.
Its light is steady and storm blue; the red lamps of the lip (`tf-bridge-broken-b`) moved from inside the ramp line onto the steel posts. The field and the name read in dense fog.

Checks: `tests/test_thunder_drop.py` (geometry, the flight at 501 speeds and 5 tick phases, nothing in the flight), `tools/validation/cut_probe.py` (`short_12`, `short_15`, `clear_17`; the result line has `lift=`, limit 0.4 m for this track), `cut_probe` key `trace=1` for the flight per tick.

## The Anvil Hop (Sprint 6 T04-T08, 2026-12-25)

The second jump of the lap, independent of the Thunder Drop: the existing twin ramps `hammer_normal` / `hammer_risk` at node 188 on the main road, about half a lap behind J1. The ids, both ramps, gates, respawns and the AI are unchanged; the section of the road is still called The Hammer.

**The skill it asks for.** Thunder Drop: enough speed. Anvil Hop: a narrow ramp (5 m) at 20 m/s or more, taken straight, and then braking for the hairpin that starts 4 m behind the landing. Three ways, side by side: risk ramp, free strip (4.5 m, no jump), service ramp (9 m wide).

**What was wrong.** The perfect landing paid 9 m/s for a whole second. A kart touches down 43 to 47 m behind the ramp and the hairpin starts at 68 m, so the push lasted into the bend: 32 m/s at the turn-in instead of 24. On a wet road all nine karts of a series that
kept their line hit the outer wall at node 197 with 9 to 27 m/s. **Now the push lasts 0.5 s** (`hammer_risk_landing.boost_duration`, confirmed by the owner on 2026-12-25, O-99): one of 24 hits that wall. The gain over the free strip stays 0.1 s in the dry and drops from 0.3 to 0.2 s in heavy rain, because a driver who brakes in time could hardly use the second half anyway:

| Node 180 to 215, gamepad, a driver who brakes in time (mean of three) | Before | Now |
|---|---|---|
| dry: risk ramp / free strip / service ramp | 11.3 / 11.4 / 11.7 s | 11.3 / 11.4 / 11.7 s |
| heavy rain: risk ramp / free strip / service ramp | 11.9 / 12.3 / 12.8 s | 12.1 / 12.3 / 12.6 s |

9 m/s for 0.65 s and 7 m/s for 0.6 s were tried too: the first still hit the wall, the second was no better than 9 for 0.5.

**What the driver sees.** `tf-anvil-hop`: the loading dock on the left reaches over the risk lane with a service platform, 3.4 m clear, with an anvil on it whose top (5.5 m) shows above the lip of the ramp. It has no collider and needs none: in 50 flights from 5.5 to
25 m/s (nobody is faster at the lip) the wheels passed at least 0.45 m above it, and nothing of it hangs over the free strip. The gate 30 m before the ramps (`tf-hammer-gantry`) carries the name ANVIL HOP between RISK and SAFE; its boards are matt and dark, its letters dimmed and its light is gone,
because it washed the boards out and lay as a white patch on the wet road. Painted fields (`landing_mark_1/2`: `tf-hop-landing`, `tf-hop-landing-safe`) replace the generic strips: an anvil where the karts touch down, arrows, four brake bars before the hairpin.

Known: a kart that crawls up the risk ramp with 5.5 m/s clears the anvil, but its camera brushes it for a moment. In heavy rain a late change of lane can slide into the cheek of the risk ramp (single runs before and after); who lines up 70 m before it does not (0 of 6).

Checks: `tests/test_anvil_hop.py`, `tests/thunderforge_circuit.lua` (the twin ramps), gamepad runs in the engine (`T04_T08_evidence/pads.py`, `over.py`).

## The Thunder Coils (Sprint 6 T04-T09, 2026-12-25)

Hazard H1, the signature of the track. Before there was one "lightning arc" (`arc_climb`, node 45); its id, place and the mechanism stay: the shared `burst` hazard with the cue `arc` (`game/core/track/gimmicks.lua`), driven by the race clock.

| Coil | Where | Field (from the barrier) | Free for the middle of a kart |
|---|---|---|---|
| `arc_climb` | node 45, right, outside of the left-hander of the S on the Lightning Climb | 7 m, 5 m long | -4.2 to the left edge |
| `arc_climb_2` | node 47, left, outside of the right-hander behind it, half a cycle later | 7 m, 5 m long | right edge to 4.2 |
| `arc_run` | node 249, right, where a kart runs out of the last left-hander of Thunder Run | 7 m, 5 m long | -6.2 to the left edge |

**Only side lines.** All three stand on the outside of a bend and at least three nodes from the next gate or respawn (`tests/test_collision_audit.py`), where in simulated races at most 0.3 % of the karts drove before. The straight cut through the S of the climb is never touched (8.6 m wide). A hit costs a quarter of the speed, once, and never stops or pushes a kart.

**Cycle, 6 s = twelve beats at 120 BPM:** rest 2.8 s, load 2.0 s, strike 0.2 s, hold 0.6 s, drain 0.4 s. By the fairness contract: warning 2.12 s, live 0.82 s, pause 3.05 s. The music does not drive it: another tempo changes nothing.
Five seconds were too short for the pair on the climb: the strike of one coil lay 0.5 s before the warning of the other and the zap is 0.56 s long, so the second one was refused (audio rule R11, `tools/audio_pipeline/world_mix.py`). The offsets (2 s and 5 s) let the field of the first lap, twelve karts within two seconds, pass the climb between two strikes (dry, 36 simulated starts; in rain 9 of 288 karts pass node 45 while its coil is live, none was hit); with offsets 0 / 3 it met one, moved together and lost more karts to The Hammer later in the lap (13 instead of 1 hits in 60 simulated starts, all hazards 18 instead of 12; now 13).

**What the driver sees, without sound.** *Load:* the core of the coil (`tf-arc-charge`) fills with molten orange, one of four windows per beat; the beacon in front of it is lit; small arcs crackle over the whole field. *Strike:* one trunk and eight arms (`tf-arc-bolt`) from the electrode to the edge of the field,
so nothing hits where no arc stands. *Rest:* core empty, beacon dark, only the painted field on the road. The core is orange on purpose: orange and red mean danger on this track, blue the safe route.

**What was wrong.** The coil head glowed the same all the time, the warning was a lamp and a stub of 1 m; the bolt was 1.4 m wide in a field of 7 x 5 m; and the barrier beside the coil was missing in the picture but not in the collision: the shared builder leaves out the barrier modules within 3.4 m of a hazard, for pistons
whose housing stands there (`metal_props.piston_mouths`). `machine_reign_hazards.close_barrier` puts them back beside the coils, since T04-T11 beside the rockfalls and the hammers too; the Steam Vents lost the gap with T04-T10 (a `grate` leaves none), the Hammer Sweepers never had one.

New options of a `timed` life entry with `grow` (`game/core/environment/life.lua`): `fill` = n fills the column in n steps through the telegraph (`gimmicks.fill`), `hide` keeps it off the road while the hazard rests.

The interval respawn at node 251 is gone (it lay within two nodes of `arc_run`); the gates 246 and 255 keep theirs.

The random spark (`mw_spark_zap`) is no longer an accent of the zone `thunder`: there it means the coil now (audio rule R3).

Checks: `tests/thunderforge_coils.lua` (place, cycle, hits on the real `gimmicks.collide`, no strike into the first-lap field, a way through the whole lap with every road hazard live at once: at least 7.8 m), `tests/test_thunder_coils.py` (the arcs cover the field, the core fits the coil, the barrier is closed, no puddle), `tests/hazard_contract.lua`.

## The Steam Vents (Sprint 6 T04-T10, 2026-12-25)

Hazard H2. Two vents (`steam_vent_1/2`) stood here before as a `burst`: a white, glowing column in the middle of the danger strip that hid karts, cost 15 % of the speed and pushed 3 m/s toward the middle. Ids and nodes stay, the mechanism is now the shared surface hazard (`grate`, cue `steam`).

| Vent | Where | Field (from the barrier) | Dry for the middle of a kart |
|---|---|---|---|
| `steam_vent_1` | node 118, right, outside of the left 180-degree bend of the Forge | 7.5 m, 12 m long | -3.8 to the left edge |
| `steam_vent_2` | node 124, right, the same bend 44 m further | 7.5 m, 12 m long | -3.8 to the left edge |

**A slick edge, not a hit.** While the steam blows, the field is wet (grip .6, traction .75) and the jet pushes a kart off the barrier toward the middle of the road (`carry` 5 m/s, the slot of the Stormwalk wind). Both go through the surface interface of Sprint 5 (`zones.M.grates`, `docs/grip-contract.md` row 3b), no new physics; steering, speed and drift charge are never touched and nothing sets a kart back.
A first version without the push and with a cap on the side force (grip .7, limit 10 m/s²) looked harmless in the simulation and put karts into the outer wall in the engine, down to 3 m/s, even at the 20 m/s of the racing line; with the push and a cap of 12 it still happened in heavy rain at 24 m/s. As it is now no gamepad run from 20 to 24 m/s, dry or in heavy rain, reached the wall: the kart slides, is blown a metre or so toward the middle, on the outermost lanes at 22 to 24 m/s it brushes the slow verge (about 15 m/s for a moment), and it has its grip back at the end of the field.

**Cycle, 8 s = sixteen beats:** rest 4.0 s, warning 2.0 s, strike 0.3 s, hold 1.2 s, drain 0.5 s. The second vent blows one second BEFORE the first: a kart that met the first one live finds the second at rest at any speed from 12 to 36 m/s, and the hiss (0.8 s) of one is over before the other begins (R11). The offsets let the first lap through: 30 instead of 274 of about 700 simulated passes in lap 1, dry and rain, meet a live vent.

**What the driver sees, without sound.** *Rest:* a dark field with a red-orange hatch. *Warning:* the beacon at the near corner of the field (8 m farther up the road the leg of a crane hid it from 35 m out), the lit line along its edge and nine slots, a first wisp at the nozzles. *Live:* dense steam shoots from both nozzles over the barrier across the field to its edge. *After:* the lamps go out, what is left rises, drifts up to a few metres on over the road, tears apart and is gone within about two seconds; it is only a picture then, the grip is back.

**The steam** is real smoke, not a model: 320 soft puffs per vent that turn to the camera (`game/render/steam.vp`, `steam.fp`, mesh `wx_steam.glb` from `tools/asset_import/weather_volumes.py`, the technique of the tyre smoke). Every puff is placed from the race clock alone, so the steam matches the danger to the frame, stands still in a pause and runs backwards in a rewind. Karts stay visible through it, it does not glow, and it uses no particle emitter. The low quality tiers draw 60 % of the puffs, never none: it is a warning.

Checks: `tests/thunderforge_steam.lua` (place, cycle, the numbers on the real `zones.grates`, no speed or push from `gimmicks.collide`, driven runs dry and in heavy rain), `tests/test_steam_vents.py` (field, lamps and steam cover the slick strip, the driver sees the beacon on the approach, the barrier is closed), `tests/hazard_contract.lua`, `tests/thunderforge_coils.lua` (a way round everything live at once).

## The Hammer Sweepers (Sprint 6 T04-T11, 2026-12-26)

Hazard H3, new on the track: two war hammers lie along the barrier of the Forge Drop and turn out over their own half of the road at walking pace. Everything else here is over in a moment; these are slow, and the driver reads the angle of the handle.

| Hammer | Where | Takes (from the barrier) | Free asphalt |
|---|---|---|---|
| `hammer_sweeper_1` | node 147, left, the straight 16 m where the S changes direction, 9 % downhill | 10.7 m | 11.0 of 18 m |
| `hammer_sweeper_2` | node 159, right, inside of the long right-hander, 96 m further on level ground | 9.8 m | 11.9 of 18 m |

**Cycle, 12 s = twenty-four beats:** rest 5.0 s, warning 2.0 s, out 2.5 s, stands 1.0 s, back 1.5 s. The second hammer runs 4 s behind the first; the two are never all the way out together (at most 4.8 m each at the same moment). With both moving, the way is a wide slalom.

**Harmless first lap.** The field of twelve comes through 48 to 56 s and 52 to 60 s after the lights, while both hammers rest or warn (in 48 simulated starts, dry and in heavy rain, 111 of 1,152 passes of lap 1 met a hammer in motion or out, none touched it), after the second one has made a whole swing in sight of the karts on the descent.

**A boom, not a wall.** The hammer lies AHEAD of its hub and opens against the traffic to a slant of 60 degrees, then swings back with the traffic. Two versions were tried: with the hub at the far end the open hammer made a pocket, a kart that ran in was carried back up the road and lost 5.9 s; as a boom the same run costs 1.7 to 2.8 s in the simulation and up to about 3 s with a gamepad in the engine, without a wall and without a recovery.
It is solid: a hit takes 30 % of the speed, once per swing however often the kart touches it, and head-on the kart stands for a moment. The parked and the warning hammer push like a wall and never hit; a kart fits between hub and barrier; a kart in the air above 1.3 m clears it.

**What the driver sees, without sound.** *Rest:* blue handle with gold bands, cold iron head, painted field. *Warning:* handle and both striking faces heat up from dull red to orange (`tf-sweeper-heat`), a fan of light opens over exactly the ground the head will take (`tf-sweeper-warn`), the beacon at the near end is lit. *Out:* everything hot. *Back:* it cools.
The sound is a clank as the latch lets go and one as the hammer sets off (cue `hammer`); the creak and thud of the presses 50 m on would have run into each other (rule R11). The random clank is no longer an accent of the zone `hammer`: there it means the Hammer Sweeper now (R3).

**Shared code.** The hazard is the `sweep` of Iron Chorus with four optional numbers (`game/core/track/gimmicks.lua`): `head` (a disc at the end of the arm, and one hit per swing), `ahead`, `park` (the parked line follows the wall beside a bend) and the height counted from the grade of the road. Without them it does what it did; the grade moves the height a kart must clear by at most 0.1 m at the ends of the second Scaffold Sweep (3 %), the first one lies level.
`tools/validation/expanded.py` measures hub and parked hammer against the bent wall. A `lamp` on a swinging life entry tints it by the stage (`game/core/environment/life.lua`).

No difficulty level changes the hazards of any track, there is no released parameter for it; only the AI drivers differ.

The interval respawns at nodes 147 and 157 are gone (they lay in the fields); the gates 142, 152 and 163 keep theirs.

Checks: `tests/thunderforge_sweepers.lua` (place, cycle, first lap, the solid on the real `gimmicks.collide`, slalom, waiting and crash on the real controller, dry and in heavy rain), `tests/test_hammer_sweepers.py` (picture and solid agree at every angle, fan, heat, line of sight, barrier, the fairness gate finds a bad hammer), `tests/hazard_contract.lua`, `tests/thunderforge_coils.lua` (a way round everything live at once: at least 7.8 m).

## The steel plateau of the pit lane (Sprint 6 T04-T13, 2026-12-26)

Twelve service places on one level, with a floor of steel. The lane, the bays, the walls, the markers and the pit machine (P01-P09) are the ones of before, bit for bit; everything new is a picture without a collider and without a runtime model, placed last in `dress` (`machine_reign_dress_pit.service_deck`), so no other landmark moved.

**What was wrong.** The apron was bare concrete; the work lights over the bays (2.0) washed floor, box and number sign into one orange tone; the bay numbers hung flat on the hall and could not be read by the driver who was told "BOX 7"; the hall had an end wall in the south and an open grey box in the north; the PIT LANE board stood behind the pylon of the entry gantry.

| New | Where | What it does |
|---|---|---|
| `tf-pit-deck`, 12 x | the apron of every bay, 4.1 to 8.5 m beside the centre line | dark service plate inside the yellow box, seams, rivets, four flush guide lamps at the corners; at most 10 cm over the asphalt |
| `tf-pit-blade-1 ... -12` | under the roof edge at the middle of bay k, lowest point 5.0 m | a kite shield square to the lane, white number on black iron, faces the arriving driver |
| `tf-pit-bay-end`, second one | north end of the hall | closes the open end |
| `tf-pit-plateau`, 2 x | behind the pit wall at both ends of the hall | raised steel platform with railing, shields, tool chests, tyres, gas bottles and a small coil |

`BAY_LIGHT` is .9 (was 2.0). The PIT LANE board stands at 58 m of the lane (was 44 m), 21 m behind the entry gantry, free of its pylon.

Known and left alone: in the painted number 11 the second digit touches the white lane line, because `circuit_features.py` (shared by all five tracks) spaces the digits by 1.25 m. The shield over bay 11 reads correctly.

Checks: `tests/test_thunderforge_pitlane.py` (slots, karts, no collider, floor, shields, end caps, platforms, lights), `tests/thunderforge_pit.lua`, `tools/validation/pit_lane_probe.lua` (twelve drivers at once, stagger, storm, re-entry, faults).

## Surfaces, weather and readability (Sprint 6 T04-T14, 2026-12-26)

No second weather engine, no new grip number, no shader change: this pass maps what takes grip on the track and makes each of those places visible before a kart gets there.

| What is under the kart | Where | Grip | How the driver sees it |
|---|---|---|---|
| road after the weather | everywhere; `weather.json` ladder `clear` ... `heavy_rain`, storm scenario, wettest road 1.0 | falls with the wetness | the asphalt darkens and shines in patches, rain, spray, HUD forecast |
| standing water, 8 puddles | nodes 70, 87, 105, 154, 178, 201, 229, 237 | aquaplaning above 17 m/s | an electric white glint (this pass) |
| Steam Vents (H2) | nodes 118, 124, outer edge | .6, traction .75 while they blow | hatched field, beacon and lit slots 2 s before, smoke |
| Stormwalk wind (H4) | on the Stormwalk Connector | unchanged, carries 4.8 m/s sideways | arrows, windsocks, streaks 2 s before |
| kerb, shoulder deck, ground | beside the road, one class `offroad` for the handling | unchanged, lower top speed | orange and white edge line, kerb |
| steel of the cuts (`metal_routes`), bridge deck, ramps, pit lane | `track/material.lua` | unchanged (the pit lane has its own pace) | own colours; sound and sparks differ |

There are no `grip_zones`. **Snow and daylight do not exist on this track** (a night of storm, rain ladder), so they are no test cases.

**Water was invisible.** On the anthracite road standing water was dark on dark: its contrast to the wet road was 1.3 : 1 from the chase camera 35 m before it. Every puddle now has a light of its own in the electric white of the floodlights
(`machine_reign_dress_axis.puddle_pools`, field `puddle` in `light_pools`), .3 m over the road and as wide as its water; the road shader mirrors a light in standing water three times as strongly as in wet asphalt. Contrast from the same place now 1.6 to 5.1 : 1 (median 1.8),
from the eye 52 m before it 1.4 to 3.6 : 1 (median 2.2, was 1.4). It is a glint, not a sign. The light follows the fill of its puddle: a dry road, an empty puddle and the tiers without road reflections (LOW, PERFORMANCE) keep exactly the lights they had. There the shader lifts the water itself (2.4 : 1, unchanged).
In heavy rain it shines from 50 m before the water on HIGH and 35 m on MEDIUM; in rain with fog the median is 1.6 : 1 at 35 m and 2.1 : 1 at 20 m. The price: the shader lights the road with six lamps at a time (four on MEDIUM), so near a puddle a farther lamp goes out earlier; no warning beacon nearer than 55 m.

**Fog and warnings needed no change.** The edge lines stand out from the asphalt in dense fog and in rain with fog by 4 : 1 or more up to 45 m and about 2 : 1 at 80 to 100 m, at 720p and at 800p. The warning of each of the eleven road hazards is at least 1.5 times as bright as the same place at rest (chase camera, 32 m before it), dry, in
dense fog and in heavy rain, on HIGH and on PERFORMANCE; the shapes, the beacons and the timing are the same on every tier.

**Four puddles threw karts into the wall.** A puddle pulls a kart toward its wetter side. Karts that run wide in a wet bend grazed the INNER edge of the water and were pulled out into the barrier. In heavy rain that happened at 87 and 105 above all, which are full
only then; the older test races ran in plain rain, where 87 is two thirds full and 105 one third. 87, 105 and 229 moved to the edge of the road and became smaller, as puddle 154 did in T04-T03; 237 moved half way.

**But rain has to be felt** (owner). With all five fast puddles on the edge a race in plain rain had 1.4 aquaplanings left for twelve karts. So 178, on the line of the field at 23 m/s, fills in plain rain already (it only did in a downpour) and is the slide everybody has to catch, almost never with a wall behind it. 70 stays where it was.
237 is the one with a price: a kart that runs wide on the Thunder Run often pays with the wall. All three shine well before the kart gets there.

| Puddle | was (lateral / radius / `thr`) | is | inner edge | role |
|---|---|---|---|---|
| 87 | -5.37 / 3.66 / .72 | -8.0 / 1.5 / .72 | 6.5 m | defused |
| 105 | 5.25 / 2.94 / .77 | 8.4 / 1.5 / .77 | 6.9 m | defused |
| 229 | -5.54 / 2.74 / .26 | -7.2 / 1.6 / .26 | 5.6 m | defused |
| 237 | -5.04 / 3.24 / .86 | -6.4 / 2.2 / .60 | 4.2 m | punishes a wide line, from plain rain on |
| 178 | -5.54 / 3.35 / .81 | -5.54 / 3.35 / .60 | 2.2 m | the slide of every lap, from plain rain on |

Races in the real engine, twelve karts, four laps, the same seeds; per race:

| | aquaplanings | hard wall hits | of them behind a puddle | race time |
|---|---|---|---|---|
| heavy rain, before (13 races) | 45.6 | 12.2 | 10.6 | 419.7 s |
| heavy rain, all five on the edge (13) | 24.8 | 1.0 | .5 | 414.9 s |
| **heavy rain, now (13)** | 29.2 | 1.5 | .4 | 412.0 s |
| plain rain, before (18) | 7.4 | .8 | .1 | 400.5 s |
| plain rain, all five on the edge (18) | 1.4 | .9 | 0 | 399.4 s |
| **plain rain, now (18)** | 36.8 | 1.2 | .9 | 399.2 s |

No kart had to be put back on the track in the 31 races of the state now. In plain rain about one aquaplaning in four at 237 ends in the wall, at 178 one in 130.

Checks: `tests/thunderforge_surfaces.lua` (weather ladder, every source of grip loss, the places of the puddles, 178 on the line and full in plain rain, one light per puddle, what `lighting.lua` shows at 50 m), `tests/test_puddle_places.py` (the edges).

## Twelve karts at the cuts (Sprint 6 T04-T15, 2026-12-26)

No line of the race AI, the rivalry, the driving or the checkpoints changed. All 282 nodes, 23 gates, 55 respawns, the ramps, the hazards and the pit lane are where they were; only the lines of the three cuts end or start in another place (`machine_reign_cuts.py`).

| What went wrong | Cause | Now |
|---|---|---|
| Karts leaving the Anvil Passage or the Maintenance Tunnel ran into karts on the road | both cuts come back on the **outside** of a bend, where the road karts run up to 3.5 m wide, and went on to the middle of the road | they end on the outer lane, parallel to the road, 1 node earlier (`merge`: 4.5 m beside the middle at node 130, 3.7 m at node 210) |
| Karts of two lanes ran into each other at the mouth of the Stormwalk Connector | both steered for the same mouth only right in front of it, and the 19 degree kink 4 m behind it made the first one brake | the route starts two nodes up the straight (`lead`), so they meet beside each other; the first kink has 8 degrees |
| Wall pieces of both corridors stood up to 0.9 m on the asphalt | a wall piece is as long as its leg allows | a point of the route stands where the asphalt begins, so the walls end there |

Collisions between karts (one pair, less than 2 s apart = one; heavy = 4 m/s and more), same seeds before and after:

| | Before | After |
|---|---|---|
| 12 engine races over the first lap | 77 (64 heavy) | 23 (13 heavy) |
| 10 engine races over four laps in rain and heavy rain | 131 (89 heavy), 26 hard wall hits | 115 (62 heavy), 8 hard wall hits |
| 48 races of the Lua model over two laps | 348 (243 heavy) | 236 (151 heavy) |
| of these: fork of the bridge / merge of the passage / merge of the tunnel | 99 / 62 / 41 | 43 / 32 / 9 |

**Rules for the next change.** Two gates of a route need more than a step of driving between them (0.6 m at 36 m/s; the test asks for 1.5 m): with 0.1 m three of four karts lost the route without any message. A leg of 2 m in front of a kink costs as much as the old mouth. The lane must lie 0.4 m inside the
asphalt where it ends.
**What lies on the road is painted.** The steel floor and the raised yellow and black kerbs of both corridors end at the edge of the asphalt, from there dashed lines and arrows show the lane (opt-in `palette.merge_paint` in `circuit_masonry.py`, the same rule as on the Cathedral Circuit). The kerbs have no
collider, but up to 21 m of them on the driving line looked like an obstacle. A steeper line into the outer lane would have shortened them, too, but then the karts swing on to the middle and the collisions at the passage come back (32 -> 70 in 48 races).
**Tried and dropped.** Two other ends of the bridge (no gain). A start of the tunnel one node earlier (race gate 16 stands on its mouth, the validator forbids it; two nodes earlier the AI never took it). A start of the tunnel and the passage in the lane on their own side (`start_lane`, 1.5 to 3 m: fewer collisions at the
passage, but falls and lost runs).
**Left as it is, general AI.** The twin ramps of the Anvil Hop split the field into two lanes 12 m apart, and both steer for the tunnel mouth 50 m behind them: this is the most crowded place left. In a queue in front of the ramps a slow kart (7 m/s) can touch the inner cheek of the high ramp, because it gives up the ramp and takes it back.

## Track acceptance (Sprint 6 T04-T16, 2026-12-26)

Acceptance of the whole Sprint 6 Thunderforge work (T04-T00..T15) against the state before it (`1bdbfd26`): every mandatory module is in the track data and passes its probes (Anvil Passage and Stormwalk Connector, Thunder Drop J1 and Anvil Hop J2, Thunder Coils H1, Steam Vents H2, Hammer Sweepers H3, Storm Crosswind H4, the twelve bays, the Forge Stage, the stands). All five race lengths were driven at full distance with twelve karts, dry, in rain and in heavy rain, as analytic races and in the real engine. Report, 130 filled test rows and pictures: `REPORTS/T04-T16_TASK_REPORT.md`, `REPORTS/T04_T16_evidence/`.

**Three defects found and fixed.**

| defect | evidence | change |
|---|---|---|
| The exit of the pit lane stopped a kart that had asked for a stop on the start straight, and lost the request (all five tracks) | `pit_lane_probe.lua disturb` reported a visit without a request; asked after the start, 7 to 8 of 11 karts were stopped on the road | `manager.lua`: past the bays the lane takes no request, it waits for the next entry; `tests/pit_lane.lua` (section 8) |
| Black cracks in the rain sky | the 24 distant lightning bolts are lit for 4.5 % of their cycle; for the rest the sheet had the tint 0 and hung as a black bolt in front of the clouds (nodes 176, 240, 250; since the weather pass of October) | `life.lua` switches the model of a bolt (class `storm`) off between two strikes. The blink runs on: rhythm, peak and REDUCED STAGE FLASHES are the same. `tests/vfx_comfort.lua` checks one message per change, the pause and the return into reach |
| `cut_probe.py` drove every route from the mouth of the Stormwalk Connector (tool only, came with T04-T15) | `track_elements_engine.py` reported recoveries in all `furnace_cut` trials | `full_spec` takes the mouth of the route that is driven; `tests/test_thunder_drop.py` (`ProbeSpecTest`) |

**Races** (twelve karts, full distance): engine, 15 races (five lengths; dry 761, rain 762, heavy rain 763): 180 of 180 finished with every lap, **0 recoveries**, Stormwalk Connector 865 of 865 completed, Anvil Passage 886 of 892, Maintenance Tunnel 1002 of 1002. 26 hard wall contacts, 3 of them in the five dry races. Six of the 23 in rain follow an aquaplaning, all six at the puddle of node 237 (kept on purpose: the owner wants a bit of risk in the rain). Analytic, 15 races (same seeds, five of them with damage): 180 of 180 finished, 0 order violations, 3 recoveries, all in the Anvil Passage.

**Frame rate** (Radeon 890M, power-save profile, twelve karts, HIGH, before `1bdbfd26` / now, two runs each in turn): race 1280x720 104.2 / 103.3 fps, race 1280x800 103.1 / 98.9, heavy rain 1280x720 105.0 / 101.1, heavy rain 1280x800 111.4 / 104.2; slowest run 92.8 fps, no frame over 33 ms. The start grid has 135 draw calls (was 128) and 1.86 million vertices (was 1.52).

**Known, not changed here.**

* **Fixed on 2026-12-26, see [Ramp edges, shortcut lanes and bay numbers](metal-world-1.md#ramp-edges-shortcut-lanes-and-bay-numbers-2026-12-26).** The front end of a ramp cheek (`track_geometry.ramp_supports`) started where the plank is 0.72 m high and was 1.0 m high itself: a kart that rode up closer than about 1 m to the edge of the plank hit it head-on, up to its full speed (node 187: 4 of the 26 contacts). It was the same on all masonry ramps of World 1.
* No human has driven the finished track in this pass.

## Audio

`game/content/audio/worlds/machine_reign.json`: ten zones keyed by the section ids (`pit start climb bridge cliff forge drop hammer tunnel thunder`): outside (wind, gusts, a factory hum), the forge interior (machinery, steam, fire crackle, cavern drone)
and the tunnel (rumble, drone, hum); emitters for the crucible, the lava lake, the forge portal, the blast furnace, the stacks, the tunnel segments and the gorge falls; accents (spark zap, structure creak, press thud, steam vent, metal clank);
`metal_routes` `furnace_cut` and `maintenance_cut`. Music: `w01_04_thunderforge`, a heroic Power Metal race theme with anvil strikes on the accents (120 BPM, chosen by the owner on 2026-12-23, SOUND-01), and its final-lap cut; section energy in the overlay. The old Industrial Metal piece `machine_reign` is no longer played in the race; `genre` in `game/content/tracks.json` still names it, and that is the genre the player reads on the track select and on the NEXT TRACK card of the results (one source since 2026-12-29).

## AI, camera, respawn, checkpoints

* AI: the shared route logic decides by skill (`shortcut_usage`, `drift_skill`); `ai_min_speed` keeps it from taking the Stormwalk Connector too slow. The Maintenance Tunnel entry was reshaped (switchback dogleg with a corridor) after the AI could not enter the
  first version. The Hammer is chosen like the other twin ramps. Where the cuts leave and rejoin the road: "Twelve karts at the cuts".
* Camera: `camera.jump_follow=6` for the bridge and the Anvil Hop.
* Respawn: see above; recovery after a fall from the Stormwalk Connector returns to the start of the loop (`fall_node`, since Sprint 6 T04-T06), not to `bridge_landing`. Checkpoints: gates are 85 m apart outside the route windows; the routes' `confirm_gate` (3 for the two corridors, 6 for the Stormwalk Connector since 2026-12-23: the first gate that lies wholly beside the road) keep incidental passes from counting.

## Progression and challenges

`game/content/foundation/tracks.json`: challenges `thunder_podium`, `furnace_runner`, `bridge_leap`, `clean_forge`, `thunder_pace` (lap under 95 s); `pace_target` 95 s; `record_layout` 2 (old best times do not compete with the new lap);
`calibration` from `lap-probe` (see Tests). `game/content/foundation/results.json`: the conveyor bonus became `furnace_cut_completion`, `maintenance_cut_completion` and `broken_bridge_completion`.

## Generator and spec changes

* New: `machine_reign.py` (the lap), `machine_reign_cuts.py`, `machine_reign_pit.py`, `machine_reign_dress.py` and `_start`, `_mountain`, `_pit`, `_road`, `_forge`, `_cuts`, `_far`.
* `pit_data.merge` now limits its arc search to the feasible range (with a tight radius the straight between the two arcs ran backwards and the lane doubled back on itself).
* `tools/validation/pit_probe.py` finds the last corner by the track's own marks (`finale_chicane`, or `last_corner` for Thunderforge) and reads the gates before the first lane gate as part of a run.
* `tools/validation/cut_probe.py`: route per track (`broken_bridge`) and the `failed:deck` outcome of the timed-fall scenarios.
* Engine: `fx.lua` (rain follows the focus kart), `life.lua` (`deco` and `storm` classes), `bootstrap.script` (passes `environment.weather`), `quality_presets.lua`, the rain particle effect, `skyboxes.py`, `fx_sprites.py`, `presentation_assets.py` (rain factory for every race collection).

## Tests

`tests/thunderforge_circuit.lua` (sections, levels, both corridor cuts, the hammer jump, recoveries, a bot lap), `tests/thunderforge_cuts.lua` (the Stormwalk Connector: structure, lead, gate spacing, jump, speed, angle, credit, AI), `tests/test_mouths_and_merges.py` (`ThunderforgeMergesTest`: no corridor wall on the asphalt, the corridors rejoin on the outer lane), `tests/thunderforge_stormwalk.lua` and `tests/test_stormwalk.py` (its wind: clock, direction, strength, place, validator rule),
`tests/thunderforge_pit.lua` (lane structure, gate credit, anti-exploit, recovery, AI separation), `tests/test_thunderforge_pitlane.py` (slots and steel plateau), `tests/thunderforge_sweepers.lua`, `tests/thunderforge_exploit.lua`, `tests/look.lua`, `tests/foundation.lua`.
Real-engine probes: `lap-probe` (novice/normal/expert), `cut-probe` (`broken_bridge`), `ramp_probe.py wind broken_bridge <lane m> <speed> <race clock s>` (the wind with a virtual gamepad), `pit-probe` (11 scenarios: lane, slow lane, noisy driver, late braking, reverse, pocket, garage, corner, AI convoy, recovery, lane vs. racing line), `collision-probe` (311 trials: the barrier, its corner joints, the pit walls, the props, the ramp cheeks, 42 jump runs, shoulder runs), `foundation-smoke --difficulties legendary_set --laps 3` (the 12-kart modern-AI field), `smoke`.
Static: `tests/test_collision_audit.py` (`ThunderforgeAuditTest`: no gap, hole or ghost, a mutation check that the audit finds the old defects, wall pieces along their walls, the hazards' fairness and beat grid, the budgets, **the integration kit stands out of reach** (docks, trestles, decks, signs beyond the barrier, bay props behind the counter wall), **the decks carry their crowd**, **the pit edge follows the flare** with a mutation check), `tests/hazards.lua` (the `burst` kind), the hazard and ramp-lane blocks of `tests/thunderforge_circuit.lua`.
`collision_probe.py --boost` is the destructive variant of the real-engine probe (barrier head-on at 36 m/s and at 60 degrees, joints at 30, props at 30, ramp cheeks at 24, the twin ramps at 32 / 36 / 38 m/s).

## Smooth road slabs (2026-12-30)

Road slabs in a bend on a slope lay too flat (the pitch was taken from the slab's chord, not from the road): two neighbours met in a step, a dark bar across the asphalt. `true_slope` (Frostfire has it since F05-T01) is set now.
Largest step before and after, on the centre line: 16.4 to 3.6 cm; five metres beside it: 22.4 to 9.7 cm. What is left beside the centre is what flat boxes cost on a twisted road. `tests/test_road_clear.py` pins both numbers.
Heights of the centre line, walls, pads, paint and the lap stay as they were.
