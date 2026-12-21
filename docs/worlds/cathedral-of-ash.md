# Cathedral Circuit (`cathedral_of_ash`, Doom Metal, 74 BPM)

Registry id `cathedral_of_ash` (display name **Cathedral Circuit** since the rebuild of 2026-10-11) · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/cathedral_of_ash.py`
(plus `cathedral_cuts.py`, `cathedral_pit.py` and the `cathedral_dress_*.py` modules) · `record_layout` 2.

A moonlit gothic ruin at night: a lap of 2521 m over four levels (ground, the raised apse, the gallery plateau at 15 m, the dive back to the nave), 394 nodes,
steepest grade 6.2 % (8.6 % before the C03-T01 flow pass), two shortcuts, two jumps and a pit lane. The old track (1324 m, Doom Gates, Crypt Drop) was replaced in place; its handover is
[../handover-track-3.md](../handover-track-3.md).

## Layout

| Section | Nodes | Length | What happens |
| --- | --- | ---: | --- |
| `nave` | 1-23 | 225 m | start grid under the gantry, a straight between the arcades, rib arches with chandeliers, the stained-glass rose wall as the destination; `nave_boost` pad |
| `north_transept` | 24-63 | 195 m | a left bend, a snaking S through broken side halls and arch gates; `transept_boost` pad |
| `grand_apse` | 64-97 | 339 m | the half-circle sweep on a raised viaduct (rise 5.4 m); the apse wall of 15 stained-glass bays stands on the outside of the bend, the winged guardian statue on the sight line from the apex; `apse_boost` pad |
| `south_transept` | 98-122 | 191 m | flowing counter-bends with ruin walls and an arch gate |
| `cloister` | 123-147 | 120 m | the courtyard ring (16 m wide, arcade bays, trees, the well); `cloister_boost` pad; **Crypt Passage** (`cloister_cut`) through the middle |
| `ruined_gallery` | 148-285 | 745 m | a U-turn, the long climb to the gallery plateau (4 m), the gallery loop; **Broken Gallery** over the collapsed bay; the plateau with the **Ruin Gap** jump |
| `bell_tower` | 286-321 | 265 m | the drop from the plateau (5.2 m, eased over 110 m), the dive with the `flank_boost` pad, the **Bell Tower Jump** over the broken bridge, the Bell Tower dead ahead |
| `final_nave` | 322-388 | 374 m | a bend, the long run west, the finale chicane back into the nave, the pit entry before it; `final_boost` pad |
| `pit` | 389-394 | 36 m | the pit lane stretch before the start |

The node step is 4.8 m on small arcs and 6 m on straights, and coarser (8-15 m) on the large arcs (apse R100, the R80 and R90 sweeps, the R46/R50 bends of the south transept) and on the long tapered or smoothly
climbing straights: curves cost one collision box per node and a tapered straight cannot merge, so the lap (the longest of the five) stays under the 1400 collider budget (1382 before the gameplay pass, 1138 after its deck-only slabs). All dressing is placed in metres,
never in node counts, for the same reason.

Height: ground (0 m) in the nave and transepts, a raised road on arched viaducts in the apse (up to 10 m), the gallery deck at 4 m above the road of the loop, the plateau at 15.4 m,
the dive back to 0 m before the pit entry. Every raised road stands on `cath-viaduct-*` arch bays whose height matches the road, so no road floats.

## Shortcuts

* **Crypt Passage** (`cloister_cut`, kind `corridor`, 5.2 m wide, 91 m chord; the id and the old name Cloister Cut stay in tests, telemetry and the challenge `cloister_runner`, the display name is CRYPT PASSAGE since Sprint 6 C03-T05): straight through the courtyard instead of around its ring, as one S of +-2.9 m
  on 5.5-6 m legs (kinks to 20 degrees) between a pointed gate at each mouth, with seven stone vault ribs between the mouth gates and a straight run of 19 m to the merge. A wall touch from about 4 m/s counts (`wall_penalty` min_severity 4.0): a hit costs 60 % of the speed, forfeits the cut and the exit boost (9 m/s for 1.1 s when the passage is driven clean), and the AI's line slips
  reach the passage (`ai_line_mistakes` 3.0). `confirm_gate` 3 keeps incidental passes from counting. Groove bonus 14. See "Crypt Passage pass" below for the measured gain and risk.
* **Choir Gallery** (`broken_gallery`, kind `bridge` with a route ramp, 5.8 m wide, 142 m chord; the id and the old name Broken Gallery stay in tests, telemetry, `broken_gallery_completion` and the challenge
  `gallery_leap`, the display name is CHOIR GALLERY since Sprint 6 C03-T06): the upper gallery of the ruined chapel. Broken stairs climb to a 4 m deck, a 1.9 m ramp
  launches over a 22 m gap (the collapsed bay; the flooded yard lies below), a landing platform and a stair back down. A kart needs about 17 m/s at the lip (`ai_min_speed` 17); below that it
  falls into the water and the shared recovery puts it back. Four pointed stone arches (`cath-choir-arch`, scenery) frame the climb and the end of the platform. The route data is described once in
  `cathedral_cuts.py`, the dressing reads the same numbers. Groove bonus 22. See "Choir Gallery pass" below for the measured gain and risk.

## Jumps (twin ramps with landing zones)

* **Ruin Gap, shown as VAULT LEAP** (jump J1; the ids and the name Ruin Gap stay in tests, telemetry and data, the board over the road says VAULT LEAP since Sprint 6 C03-T07) at the end of the gallery plateau: `gap_normal` (offset -5.0, 8 m wide, 2.4 m high, impulse 7.8) is the safe line, `gap_risk` (offset +5.5, 5 m wide, 4 m high, impulse 10.8) is the high, narrow
  line over the collapsed bay. Both jumps are **kickers on a continuous road** (the main road has no `air` leg: a kart that skips the ramps just drives on; the one real gap of the lap is the Broken Gallery,
  22 m, with the flooded yard below; an earlier version of this page said otherwise). Landing zones `gap_normal_landing` and `gap_risk_landing` pay a boost for a clean landing.
* **Bell Tower Jump, shown as GALLERY STEP** (jump J2; the ids and the name Bell Tower Jump stay in tests, telemetry and data, the board over the road says GALLERY STEP since Sprint 6 C03-T08) after the drop: `bell_normal` (offset +5.0, 9 m long, 2.5 m high, impulse 8.0) and `bell_risk` (offset -5.5, 12 m long, 4.4 m high, impulse 11.2) over the broken bridge, with
  `bell_normal_landing` (clean, no boost) and `bell_risk_landing` (perfect, boost 9 for 1 s). Both jumps are **kickers on a continuous 18 m road** here too, the road beside the ramps is the bypass.

The sides swap between the two jumps. `special.lua` lets the AI choose by skill (`tests/competitive_ai.lua` covers the twin-ramp decisions); the real-engine `lap-probe` shows the expert profile using both cuts.

## Pit lane

A pit lane in the finale (`cathedral_pit.py`, `pit_data.build`): the entry 90 m before the finale chicane, a one-way lane with twelve bays (pitch 10 m; since 2026-12-08 the south loop lies 36 m further out so the bay row can grow backwards, 420 m of lane, merge unchanged) and a merge back onto the start
straight with a flared exit. The lane description is the Razorline one (`PIT` dict), adapted: entry/exit gantries with lit text, bay signs 1-12, walls, lamps and crew.
It has no pit-stop gameplay yet (later hooks only); `tests/cathedral_pit.lua` (75 assertions) checks the entry and exit windows and the bay geometry,
`tests/cathedral_exploit.lua` (29) the anti-exploit rules (the lane cannot be used to gain a lap or skip a gate). `./tools/defold pit-probe --track cathedral_of_ash` drives the lane in the real engine.

## Art and look

* **Mood**: night, blue-violet stone (road `[.23,.24,.31]`), warm torch and brazier pools, stained glass as the coloured emissives, a high moon, fog and bloom. Same technology as the other
  tracks, other numbers: the `look` table in `game/worlds/metal/cathedral_of_ash/overlay.lua` (exposure 1.10, saturation .94, bloom .72/.10, cool hemisphere light, stone road with sheen and detail).
* **Landmarks** (the hero silhouettes, placed relative to the lap): the nave arcade (rib arches with chandeliers, maroon banners with a lit organ-pipe mark (three pipes; it was a cross until Sprint 6 C03-T02) on every second pier) with the rose wall at its end, the start gantry and pilgrim stands, the Grand Apse wall with the winged
  guardian statue, the cloister gate and well, the Bell Tower at the foot of the east straight, the far ring of spires. Every landmark is placed where the chase camera looks (it sees about
  12 degrees above the horizon and 300 m ahead): the statue stands on the sight line from the apex, the tower dead ahead from the plateau.
* **Sky**: the generated `cathedral-vault` cubemap (moon, cloud banks, three skyline layers with lit windows and a few watch fires), `tools/render_audit/skyboxes.py cathedral_vault`.
* **Kit**: 72 original CC0 modules modelled interactively through the Blender MCP in the live session (`cath-*` and `flame-nave`, about 43k triangles in total), listed with sizes and triangle
  counts in `assets/blender/metal/README.md`; no generator scripts, no `.blend` masters. Surface alpha codes: 0 emissive (windows, flames, signs), .5 metal, .75 paint, 1 matte.
* **Fire** is a model (`flame-nave`) plus a flicker life entry plus embers and smoke (`game/core/environment/fx.lua`) and a light pool for braziers and torches; it thins with the quality tier.

## Final polish (2026-10-12)

[../final-track-polish.md](../final-track-polish.md). Layout, gates, both cuts, both jumps, pit lane and pace are untouched (the AI got one shared corridor fix, see the polish doc). Added: **stone balconies on pillars** beside the raised roads with **animated pilgrim terraces**
(both jumps, the mouth of the Broken Gallery, the plateau; more on the paving in the courtyard and on the last straight), **gothic banners** that sweep in the wind, the **ruined city on the paving** under and beside the
viaducts (broken walls, arcade fragments, piers, trees, braziers), ruin piers and two arch gates on the gallery plateau, a marshal post, **road wear**, collision for the start gantry's legs and the broken arch gates,
a slightly lighter stone road and hemisphere.

## Gameplay, collision and world-life pass (2026-10-12)

The track was **not** rebuilt: layout, gates, both cuts, both jumps (ramp data), the pit lane and the pace are the ones above. The pass audited what a kart can and cannot drive through, made the shortcuts and jumps grow out
of the architecture, added five fair traps and a layer of world life, and polished AI, respawns and audio around them. Handover with the findings and the traps that cost time:
[../handover-track-3.md](../handover-track-3.md) section 12.

### Collision (pass A)

`tools/asset_import/collision_audit.py` (static, from `track.json` and the glTF footprints; `tests/test_collision_audit.py`, 8 tests including a mutation check) and the real-engine
`./tools/defold collision-probe --track cathedral_of_ash` (249 scripted trials: a kart driven into the barrier at 161 places, into 24 props, into the cheeks of the 4 launch ramps of the main road from both sides, and 56 jump runs).

| Found | Fix |
| --- | --- |
| 83 gaps in the barrier, up to 1.42 m wide, on the outside of every kink (one box per node, each rotated to its own segment: a 1.7 m kart slips through) | opt-in `corner_miter` (`track_geometry.mitre`): the wall, route-wall, road and deck pieces of a kink are cut to the mitre line; 0 gaps over 0.6 m left |
| 217 nodes of the raised road with wedge-shaped holes between two slabs on the outside of a bend (a kart falls through a viaduct) | the same mitre for the slabs; 0 holes in 134,885 samples |
| 4 debris landmarks (two rubble heaps, the fallen column, the pew wreck) and the nose of the pit wall were solid-looking in the drivable area without a collider; the fallen blocks of the ruined arch gates lay 2-9 m into the road | the debris is boxed through the `OBSTACLE` / `SOLID` sets of `ghost_colliders.py` (always a box, reaching at most 1.5 m onto the asphalt); the blocks were **cut from the arch-gate model** (a box on them wedged the modern AI of the 12-kart field for 100 s a race, no box left a ghost); the cloister gates moved off the corridor mouths (`clear_route_spot`) |
| the stone bodies under the launch ramps were hollow (the kart drove into them from the side) | one thin solid cheek inside each plank edge, from where the body is half a metre high to the lip (`track_geometry.ramp_supports`, 10 boxes for the 5 ramps) |
| 1433 colliders (the budget is 1400) after the mitre | deck-only collision slabs under raised runs; the lap now has **1138** |

Boxes directly under a ramp plank stop a riding kart (the sphere reaches lower than the ride height suggests), and cheeks outside the plank narrowed the free road: both were tried and dropped. A kart that skips both
planks of a twin ramp has 2.3 m of centre line between the two inner cheeks (the kart is 1.7 m wide); this is a deliberate trade for solid stone and the first thing a human playtest should judge.
`racing.physics_debug=1` shows the Bullet shapes (`game/main/review.lua`, used once for the review).

### Traps (pass C)

Five hazards in three kinds (pass C; Sprint 6 added the stage fog, C03-T10, and the organ shutters, C03-T11, rows below), all on the beat grid of the 74 BPM music, none on a gate or within two nodes of a respawn, none an instant death, each with a telegraph of at least a second and a free lane of at least 4.4 m
(`tools/asset_import/tracks/cathedral_hazards.py`, `tools/validation/expanded.py`, `game/core/track/gimmicks.lua`):

| Trap | Where | What it does |
| --- | --- | --- |
| **Rubble fall** x2 (`press`) | North Transept, on the inside of the S, 75 and 122 m after the nave | a block hangs on a ruined gallery ledge 9.8 m above the road edge, shakes and sheds dust while a shadow patch grows under it (2 beats), drops, lies there for a second and crumbles; it covers the outer 6 m, the rest of the road is open |
| **Gargoyle jets** x2 (`piston`) | South Transept, opposite walls, half a cycle apart | a pilot flame glows in a stone beast's mouth and grows for a second, then a jet spits across the outer 7 m; contact scorches (speed x .75) once per episode |
| **Stage fog** x2 (`grate`, cue `fog`, Sprint 6 C03-T10) | Ruined Gallery, the outside of two bends (nodes 170 and 243, 79 nodes apart) | a fog machine behind the barrier breathes a bank of haze over the outer 7.5 m of the road (the shoulder and the outer 3.75 m of the asphalt) for 12 m: a beacon on the barrier lights and a pale patch gathers on the road for three beats, then the field is live for about 1.6 s (grip x.78, traction x.85, steering x.95, cornering cap 9.5 m/s^2, top speed x.96); never a hit, never a stop; 10 m of the road stay clear all the time |
| **Organ shutters** x2 (`gate`, cue `organ`, Sprint 6 C03-T11) | Final Nave, the west run (node 342, 135 m after the Bell Tower Jump landing, 89 m before the pit entry) | two banks of organ pipes on stone lofts, one behind each barrier, close **together** over a 12.97 s (16 beat) cycle: for three beats they creep over the shoulder (nothing solid), then slide in 7.5 m from each side in 1.2 s, stand for 1.6 s and open again in 1.2 s; closed they leave a marked corridor of 10.5 m in the middle (8.8 m for a kart centre), the footprint is painted on the road and a beacon on each barrier is lit from 18 m before; contact only pushes the kart out (no penalty), silent |
| **Bell pendulum** (`swing`, new kind) | Bell Tower, 68 m after the Ruin Gap | a bronze bell on an 8 m chain from a stone portal swings along the road every 4 beats; only the middle of the arc is low enough to hit (about 40 % of the time), 9 m of road is always free; a beacon on the barrier is lit while it is low and half a beat before, and a footprint patch rides under it (C03-T09) |

The hazard footprints are painted on the road (hatched gold and dark) before the telegraph starts. The visuals (shaking and falling block, flame length, bell angle, shadow growth) sample the same race clock as the gameplay
(`game/core/environment/life.lua`), and the AI dodges to the free lane only when the hazard will be live on arrival (`navigation.hazard_lane`). The optional collapsing passage of the brief was **not** built (see known issues).

### Shortcuts and jumps from the architecture (pass B)

`tools/blender/circuit_masonry.py`, opt-in through `palette.masonry` (every other track builds exactly as before): the corridor of the Cloister Cut has a flagstone floor with stone kerbs and a lighter sill at each mouth (laid
only where the corridor has left the road, so the cut opens in the edge of the road instead of lying on it as a dark strip); the Broken Gallery deck has stone kerbs, stair nosings and masonry piers instead of neon
strips and steel posts; every launch ramp stands on a stone body (cheeks, plinth, coping) and the road before it is repaved with ashlar panels and three warning bands; the landing strips are platforms with chevrons.
A ruined portal (`cath-bell-beam`, two lanterns on chains) spans the road 16 m before each ramp tail, so the leap is announced and the ramps stand inside a frame.

### Barriers

`barrier_zones` (per stretch, `cath-barrier-stone` / `-rail` / `-heavy`): the classic barrier on the start straight and from the finale chicane into the pit lane, coursed stone with blind lancets in the North Transept, the South Transept with the cloister and the first stretch of the final nave (nodes 24-63,
98-147, 322-360), a metal rail on the viaduct of the apse and on the whole gallery run down to the Bell Tower (64-97, 148-321), and a reinforced barrier around every trap and both jumps (seven overlapping stretches).

### World life (pass D)

On top of the flags, flames and terraces of the earlier passes: **four lanterns** on chains swing under the bell portal and two under each jump gate; **bat flocks** circle the Bell Tower spire and the guardian's head;
**smoke plumes** rise from six burning ruins; the **flooded yards breathe** (a slow brightness pulse on the water); the **pit crew** turns to watch the karts; the **terraces** no longer all bob alike (a third jump, a third rock from
side to side, a third bob on the beat); the **rubble** raises dust where it lands (`game/content/fx/dust.*`). Distant life is a life entry each; everything thins with the quality tier like the other deco.

### AI and respawns (pass E)

The AI dodges the new hazards (the swing joins `hazard_lane`) and keeps to the free strip beside the planks when it does not line up for a twin ramp (`navigation.ramp_lane`, masonry tracks only: the fixed calibration lane of
driver 1 ran exactly along a plank edge and stopped dead on a cheek, which cost 4 s a lap in the first version of the cheeks). A kart whose shortcut failed inside a corridor drives out along the corridor instead of pinning itself
against its wall (a fix of the earlier polish pass in `special.lua`). There is an extra respawn in the middle of the North Transept (`transept_mid`), and no respawn or gate sits within two nodes of a trap (`tests/cathedral_circuit.lua`).

### Audio

A synthesised bell (`tools/audio_pipeline/bell.py`, recipe `bell_toll`) tolls at the zero crossing of the pendulum; the rubble creaks while it telegraphs and thuds when it lands; the jets hiss on the strike
(`game/core/audio/ambience.lua`, one cue per hazard kind, positional). New emitters: bell portal, gargoyles, jump gates, cloister gate, stands and balconies.

### Performance

Colliders 1138 of 1400. Frame time on the real GPU (Radeon 780M, 1080p, HIGH): 151-179 fps at the nave, apse, cloister, both trap sites and the Bell Tower (`docs/verification.md`). The pass adds 16 kit modules (`assets/blender/metal/README.md`) and life entries for the hazard hardware, the lanterns, the bats and the plumes; the baked chunks grow by the masonry only.

## Flow pass (Sprint 6 C03-T01, 2026-12-18)

Three changes (the first two in `tools/asset_import/tracks/cathedral_of_ash.py`, the organ banks in `cathedral_dress_nave.py`; the pads of point 3 were dropped); the centre line (plan view), the node count (394), speed caps, gates, hazards, ramps, both shortcuts, the pit lane and the lap length (2521 m) are untouched.

**1. Height profile.** The generator laid each climb and descent as one straight rise, so the slope changed in one node: 8.6 percentage points at both ends of the tower drop (nodes 297 and 301), 6.1 at the foot of the
final descent (352), 5.0 at the mouth of the Cloister (122), at the Broken Gallery fork (188) and at the start of the flank dive (316), 4.3 in the first transept bends. `HEIGHT_EASE` now re-profiles six windows with
`ease_grade` (`layout_path.py`): the grade ramps in, holds and ramps out between the same end heights (windows 31-44, 108-122, 176-188, 229-249, 291-302 for the tower drop and 316-352 from the landing to the foot of the final
descent; 100 nodes change height by at most 1.8 m). The windows end on the fork nodes, the ramps and the landing zones stay flat, and the Cloister ring stays one level (`tests/cathedral_circuit.lua`). The largest grade step of the
lap is 2.8 points (before 8.6), the steepest grade 6.2 % (before 8.6 %). The tower drop starts about 50 m earlier (node 291) and is gentler; the plateau crest hides the road behind it from 94-98 m ahead instead of 62 m, and
the Bell Tower Jump ramp (node 305) is still reached on the flat. A flight check on the node height line found no airborne tick before or after at 24-38 m/s: the pass smooths the shape, it did not fix a hop.

**2. Cloister ring 14 -> 16 m** (`RING_WIDTH`, nodes 123-147). The ring (R 24, cap 20) was the narrowest road of the lap. In a 12-kart race (seed 731, three laps) the baseline logged three wall contacts, one of them at its mouth (node 123: 24.8 m/s into the 20 m/s corner, on the outside of the bend); after the height pass alone two of three were there. With the
wider ring the same race had no wall contact at all (and no recovery, 12 of 12 finished). The narrowest road is now 15 m. The speed caps stay: this is room, not a change of the corner.

**3. Decision pads: tried, not kept.** Two rectangular pads for the two long stretches without a decision (`apse_outer_boost` on the outside of the Apse sweep, node 75; `run_edge_boost` on the right edge of the west run, node 343;
9 x 3.6 m, strength 10 for 1.0 s) were built and raced. Same 12-kart race (seed 731, three laps), only the pads differ: without them two identical runs (spread 16.0 s, no wall contact, no reset); with them the spread was 29-31 s, one reset,
three wall contacts (two at the debris of node 180) and the two runs no longer matched. They were removed again (the generator keeps a comment); decisions for those stretches are a T10 task and need a different design.

**4. Organ banks as scenery** (a pure prop change, the road is as in 1 and 2). Two `cath-organ-shutter-frame` / `cath-organ-shutter` pairs (A07 modules, scale 1.7, pipes standing in the opening) on the outside of the last corner (`organ()` in `cathedral_dress_nave.py`; a third
bank had no room beside the pit lane). They are static: no collision box and no motion. The road of the "Orgel-Haarnadel" was not rebuilt (the 128-degree corner after the finale chicane is the nearest thing to a hairpin); the sliding
shutters as hazard H3 are a later package.

Not changed in the curvature: a trial with spiral transitions on the three Cloister arcs (heading and end pose kept, 25 nodes as before) lowered the largest curvature step in the ring only from 0.0094 to 0.0084 1/m^2, because
25 nodes at 5.4 m spacing cannot resolve a spiral, and it made the tightest radius smaller (23.9 m to 22.6 m). It was dropped. The arcs therefore still join without transition curves, which is how all five tracks are built, and no kart
needed a recovery there. Evidence: `REPORTS/C03-T01_TASK_REPORT.md` of the Sprint 6 track package.

## Light and emblem pass (Sprint 6 C03-T02, 2026-12-18)

Three areas, two visible changes each, no change to the road, the gates, the hazards, the pads or the pit lane.

* **Emblem.** The package rule says no real sacred symbols; the banners and flags carried a cross. `tools/asset_import/emblem_swap.py` moves the boxes of the cross in place (vertex count, indices, normals, colours, node names unchanged): three organ pipes of
  rising and falling height on the 8 `nave_banner` and on `cath-banner-a`, two pipes on `cath-flag-a/-b` (the animated flags on the plateau, the galleries and the Cloister). The nave banners are baked into the chunk GLBs (`metal-circuit-c01/c02_nave`), so they needed an
  `assets build --track cathedral_of_ash`; the flags are separate life entries.
* **Six static light pools** (`story_pools` in `cathedral_dress.py`; 17 -> 23 in `track.json`), palette Amethyst [.62,.46,1.0] / Candle Gold [1,.74,.30] / Cold Silver [.78,.84,.96] (Cold Silver had no use before). They hang high or stand outside the barrier line, no blink, no
  strobe, music shading as the older pools (energy .1-.2, pulse .05-.1), priorities 2.1-2.3 (start gantry 3.0, pit work lights 2.4-2.7).
  Entrance: amethyst in the nave (node `nave_portal` + 40 m, y 11, r 24, 1.6) and the emblem. Setpiece (Ruin Gap): gold over the landing platform (`gap_ramp` + 47 m, 6 m over the deck, r 20, 2.7), amethyst outside the left edge of the gap (r 20, 2.2).
  Finish: gold and amethyst over the two organ banks (5 m, r 20, 2.6), cold silver as the guide light of the pit mouth (12 m into the lane, 6.5 m, r 14, 2.0).
* **Candle light instead of fire** (owner go-ahead; rule "Kerzenlicht-Aequivalente ohne echtes Feuer nahe Strecke"). `tools/asset_import/candle_swap.py` squashes the flame geometry of `cath-torch` (69 stands), `cath-brazier` (14) and `flame-nave` (34 animated entries) in place
  to 40 % height and 85 % width and recolours it Candle Gold with a pale core: a low, steady lamp lens instead of a tall orange teardrop (vertex counts, indices and the stone parts unchanged; the accessor bounds are recomputed because the glTF validator rejects stale ones). The
  torches and braziers are baked into the chunks (`assets build`). The `flame-nave` life entries now `pulse` slowly (10 %, no flicker, no squash, no flare when a kart passes), `fx.lua` has no embers/smoke rule for `flame-nave` any more (the two tests that used it as the fx source now
  use `smoke-plume` / `flame-big`), and the light rules of torch and brazier are candle gold (1, .72, .32) with flicker .03 (was .2). Left as they were: the six `smoke-plume` ruin plumes 34-40 m beside the road (distant atmosphere, and they are the Cathedral's fx source for the co-op tests) and the
  two gargoyle `flame-jet` hazards (a game mechanic with its warning, not decoration).
* **Cross audit.** A scan of every `cath-*` GLB for a vertical bar crossed by a wider horizontal bar of the same colour finds only the two old emblems (now swapped) and two false hits (the balcony pillars and the belfry slats with their rail of the Bell Tower). The rose
  wall is a round window of coloured glass and the guardian statue has wings and a gold halo; neither shows a cross (engine pictures `audit_rose_wall`, `audit_statue`).
* Not done on purpose: speakers in niches, a choir gallery module and drip/organ hazards are other packages
  (T03, T11, T12). Sprint 17 beat sync is not started.

Evidence: `REPORTS/C03-T02_TASK_REPORT.md` of the Sprint 6 track package (before/after pictures at 1280x720, clear and rain, 12 karts on the road).

## Stage pass (Sprint 6 C03-T03, 2026-12-18)

The Grand Apse got a hero setpiece, a choir stage, and four freestanding speaker niches beside it. Both are the project's own geometry, modelled in the live Blender MCP session (no asset library, no external pack, so no licence gate; registry id `cathedral-choir-stage-c03-t03`).

| Asset | Size (m) | Triangles | Contents |
|---|---|---|---|
| `cath-choir-stage` | 23.2 x 11.6 x 11.9 | 2,005 | stone deck with two front steps, three pointed-arch niches with speaker stacks (octagonal silver rings, dark caps) and stained-glass heads (amethyst, cobalt), a choir-gallery arcade of nine glass lancets under a crenellated parapet, two pylons with candle lenses, four rear buttresses, an iron lighting traverse (box truss, seven candle-gold lenses) |
| `cath-speaker-niche` | 3.7 x 6.7 x 2.1 | 344 | gothic niche, two-cabinet speaker stack, glass head, candle lens on top (scale 1.3 in the track) |

Both use the kit contract (one `Surface` material, COLOR_0 only, alpha = surface code 0 emissive / .5 metal / .75 cabinet / 1 stone, no textures). The colours come from the existing kit palette (stone, dark iron, cabinet black, silver, gold, amethyst, cobalt, candle gold). There is no fire anywhere on it: the traverse and the pylons carry steady candle-gold lenses (the C03-T02 rule).

- **Place:** inside the apse bend at the apex angle, 62 m from the apse centre, front towards the road. Measured from the road centre line, the stage footprint is 26.4 m clear of the road edge (more than a road width), the niches 32-33 m. All five are props beyond the barrier line and carry no collider, like the other apse props. `stage()` in `cathedral_dress_apse.py` runs before the piers, so the Placer's claims keep the piers, ruin walls and ground plates out of the footprint (two ruin walls and the ground plates re-tiled).
- **Sight:** the stage is 11.9 m tall and stands inside the bend, so it never lies between a driver and the next piece of road. Against the statue (170.8, 461.3): only road nodes 69-71 have the stage box on the line to the statue, and there the statue is behind the kart and 180 m away; from nodes 84-100 the line is clear. The statue's own light rule (priority 2.8) must keep winning the shader's six pool slots, so the two new pools carry priority 1.5 (at 2.2 they took its slot and the statue lost 58 % of its contrast in the photo).
- **Light:** two pools, amethyst (15 m high, 12 m in front of the stage, radius 22, intensity 1.0) and candle gold (13 m high at the stage, radius 13, intensity .9), 25 pools in total. A first try with the pool 6 m high at intensity 2.0 washed the stone out to white and hid the glass heads.
- **Rebuild:** the stage is a baked landmark: `./tools/assets layout --track cathedral_of_ash --write`, `./tools/assets data`, `./tools/assets build --track cathedral_of_ash`, `./tools/defold build`. A pool change alone needs only the first two and the Defold build.

## Stands and crowd pass (Sprint 6 C03-T04, 2026-12-19)

**Inventory before the pass** (repo + pictures, `REPORTS/C03_T04_evidence/before/`): five grandstands `cath-stand-a/-b` (structure, 356 / 332 triangles, baked landmarks) on the east side of the start / finish straight, each with an animated people block (`crowd-cath-stand-a/-b`, 11.9k triangles, life entries); six pit stands (`cath-pit-stand`); 14 animated terraces (`crowd-cath-a/-b`) on stone balconies beside the raised roads and on the paving; no spectators along the nave. 19 moving crowd blocks of the 20 the budget allows (`docs/crowd-lod.md`). The stand crowd wore a rainbow (red, green, teal, blue, ochre shirts) and appeared as only two crowds, three times and twice.

**What changed**
- **Palette.** `tools/asset_import/crowd_palette.py` (idempotent, binary patch of the existing models, no geometry added) maps the saturated cloth colours of both stand crowds and of the stand banners onto Candle Gold / Amethyst / Cold Silver / Indigo; the dark robes, ivory, skin and hair stay.
- **No clones.** Stands 3, 4 and 5 take `crowd-cath-stand-a2` / `-b2` (mirrored along the stand, palette shifted by two steps) and `-a3` (palette shifted by one step): five different stands, the same triangles per stand, three more factories (`presentation.json`, generated content), no more life entries.
- **Static pilgrim terraces.** `cath-stand-arcade-a/-b/-c` (1,528 / 1,528 / 1,552 triangles, own Blender geometry): stone plinth with parapet and 19 hooded, raising or candle-bearing pilgrims in two rows. 11 of them stand behind two of every three nave arcade bays (7.8 m beyond the barrier line, behind the piers: seen through the pointed arches, the third bay stays open), one at the south end of the grandstand row. They are baked landmarks: no draw call of their own, no animation, no collider (like every prop beyond the barrier). A second wing north of the grandstands was dropped: the approach bends in from the east there and the crowd contract found the terrace 1.8 m inside the road.
- **Dark corridors.** Nothing was added in the Cloister Cut, the Broken Gallery or the pit lane; the balcony terraces on the raised roads and the ground terraces are unchanged (14, same places).
- **Not used:** AS15 (grandstand kit) and AS06 (posed humans): the project's own stand structure is already a 350-triangle module and the own crowd is richer than a static pack, so no external download (and no licence gate) was needed. AS07 / AS08 animated crowds: the existing life terraces already do the near-camera bobbing.
- Budgets (`tools/validation/crowd_contract.py`): crowd blocks 19 / 20 (unchanged), block triangles unchanged, stand triangles up by about 20k.

## Crypt Passage pass (Sprint 6 C03-T05, 2026-12-19)

**Finding (baseline 7f04463b).** The Cloister Cut was a free bonus: the corridor ran almost straight (+-1.6 m kinks over 12-17 m legs), 6 m wide, and a wall had to be hit from 6.5 m/s to count. In the 12-driver census (eight races, 565 entries) nobody ever failed it; the scripted gamepad pilot completed every trial, including a 3 m offset, noisy steering, a 9 m late hook and 25 m/s.

**Decision (owner, 2026-12-19).** No second route: `cloister_cut` stays the route id (tests, telemetry, `cloister_cut_completion`, nav), the display name is **CRYPT PASSAGE** (`name`/`label`, result entry, challenge `cloister_runner` shown as Crypt Runner), and the passage becomes a narrow vaulted service S. Generator: `tools/asset_import/tracks/cathedral_cuts.py` (`CLOISTER_S`, `NAME`).

| | before | after |
|---|---|---|
| width | 6.0 m | 5.2 m |
| line | 8 points, kinks <= 21 degrees on 12-17 m legs | 14 points, one S of +-2.9 m on 5.5-6 m legs, kinks <= 20 degrees, 19 m straight before the merge |
| wall touch counts from | 6.5 m/s | 4.0 m/s; a hit keeps 40 % of the speed (`speed_factor` 0.4, was 0.5) |
| exit boost for a clean run | 5 m/s for 0.5 s (about 0.10 s gained) | 9 m/s for 1.1 s (about 0.40 s gained, measured in the real kart controller) |
| AI | exact line | `ai_line_mistakes` 3.0 (the AI's own line slips reach the passage, as in the Foundry Lane) |
| scenery | none inside | seven `cath-crypt-rib` vault ribs (552 triangles each, own Blender geometry: stepped stone arch with a dark soffit ring, ridge beam, keystone and a hanging candle lens, scale 1.0, pilasters 2.95 m off the centre line on the wall lines of the 5.2 m passage), one every 2.5 m between the two mouth gates |

The fork and merge nodes (122 / 147), the gates, `confirm_gate`, the mouth gates and all route-independent data are unchanged. Ribs have no collision box and there is no ceiling, so the chase camera is not constrained. The vault can only fill the stretch between the mouth gates (route arc length 32 to 57 m): the corridor leaves the main road at about 22 m, and before the gates a pilaster would stand on the ring road's fence line, so no rib is placed there.

**Why the balance looks like this.** A single wall hit costs about 0.5-0.9 s in the pilot whatever the speed factor is (0.5 to 0.3 changed the gate time by 0.05 s), because the impact already removes most of the speed. The lever that separates clean from sloppy is therefore the reward: only a clean run earns the 1.1 s exit boost, the groove bonus 14 and the result, and a failed run adds the existing `failed shortcut` tyre damage (`route_fail_gain` 0.1) and the wall-hit damage of the pit system on top. The pit tables were not retuned.

**Measured (engine, debug build, Xvfb; scripted and gamepad pilots, not human drives).**
- Clean line, scripted pilot: +0.86 s against the road (was +0.91); gamepad pilot at 18 m/s +1.75 s (was +1.88). At 22 m/s the gamepad pilot is on the edge: completed in one run and in heavy rain (+1.14 s), `failed:wall` in the final dry run (the pilot is not deterministic). The exit boost adds about 0.4 s that the gate time does not include. 25 m/s and noisy steering fail on the wall in every run (before: all completed); a 3 m lateral offset and the 4 m / 9 m late hooks 14 m before the mouth flip between complete and `failed:wall` from run to run (three dry runs).
- 12-driver census, eight races: 551 entries, 7 failed on the wall (1.3 %, before 0 of 565), take rate 69-82 % (was 71-81 %), gain 0.6-0.9 s dry (was 0.8-1.2), 0.9-1.5 s in rain and on worn tyres.
- Expert lap bot (3 laps, real engine): 94.14 s (was 92.58), the passage 2 of 3 laps (was 3 of 3); still inside the calibration band 85-98 s. Normal and Novice laps are unchanged.
- Real 12-kart races, seed 731, three laps: headliner 12 of 12 finished, 16 of 16 entries completed; legendary_set 12 of 12 finished, 13 of 13 entries completed, no recovery.
A failed run at speed still gains time over the road in the scripted trials (25 m/s: +0.77 s) because speed dominates and the pilot does not model tyre damage; the price is the lost boost, groove, result and tyres.

**Rebuild:** a data change (`layout --write`, `assets data`) plus `./tools/assets build --track cathedral_of_ash` (5 chunks: c01, c08, c09, c18, c19; the others byte-identical), `nav_graph.py --pin` (the route has 14 points now) and `defold build`.

## Choir Gallery pass (Sprint 6 C03-T06, 2026-12-19)

**Finding (baseline ff91e9f4).** The second shortcut already exists: `broken_gallery` (kind `bridge`, nodes 188 to 229, 5.8 m wide, chord 141.8 m, `ai_min_speed` 17, `entry_gate` 15, `confirm_gate` 4). Its risk is the opposite of the Crypt Passage: not a squeeze but a **commitment**: a 22 m open gap that needs about 17 m/s at the lip (flooded yard below, `failed:deck` and the shared recovery otherwise). It was already a standalone route with its own id, own entry (a flared 9 m mouth with a gate tower pair), own bypass (4 m above the road on a stair, a ramp, the gap, a platform, a stair down) and own merge, and it never shares a stretch with route A (nodes 122 to 147 against 188 to 229). A second route would have duplicated it. The page said 135 m chord; the generator says 141.8 m (fixed above).

**Decision (applied from the Crypt Passage and Razorline precedent, not asked again).** No second route: `broken_gallery` stays the route id (tests, telemetry, `broken_gallery_completion`, challenge `gallery_leap`, nav, pins), the display name is **CHOIR GALLERY** (`name` / `label` of the route, the result entry, the challenge text). Gameplay data is unchanged on purpose: the measured risk is already distinct, speed-gated and readable. What was missing was identity: the route read as a plain plank deck on masonry piers.

**Added: four stone choir arches** (`cath-choir-arch`, own Blender geometry in the live session, 644 triangles, licence entry `cathedral-choir-arch-c03-t06`): two clustered piers on an 18 m column, ten voussoirs per half in alternating stone tones, a keystone, a gable with an amethyst lancet and two cobalt side lancets, gold pinnacles. They stand **beside** the deck (no collision box). The model is placed 1.3 times wider across the deck (`ARCH_SCALE`, landmark scale [1.3, 1, 1]): the inner plinth faces then stand 3.25 m off the centre line, clear of the kerbs (2.9 m) and of the 0.3 m the audit keeps, the outer faces 5.2 m out. `tests/test_choir_gallery.py` checks both: inner face past the kerb band, outer face more than 5 m from the main asphalt. (First version: scale 1.0, plinths 2.5 to 4.0 m off the centre line, i.e. 0.4 m onto the kerb band. The single `./tools/validate` caught it as a ghost solid in `test_collision_audit`; the fix is data only.) Placement by `cathedral_dress_ruins.choir_arches` from the same chord frame as the deck: three on the climb (chord 37.5 / 42.0 / 46.5 m), one on the platform (93.5 m, 14 m before the lip). None over the ramp, the gap, the touch-down or the descent, so the lip stays unobstructed and the merge stays in view. Further up the climb the right pier would stand on the main barrier line.

**"Two lane widths"** is the flared 9 m mouth against the 5.8 m deck. The route generator has one width per route, so no per-point width was added; narrowing was tested through the lateral-offset and dog-leg scenarios below instead.

**Measured (real engine, debug build, Xvfb, scripted and gamepad pilots, not human drives).** Before = baseline, after = this pass; gameplay data did not change, so differences are simulation noise.
- Gamepad pilot, dry: 22 m/s complete, gate 8.42 s against 11.4 s on the road (+3.0 s); 25 m/s +2.7 s; 18 m/s +3.6 s; 17 m/s completes; 16 m/s is the edge: `failed:deck` in the baseline run, completed with one deck-offroad count in the after run (take-off speed 16.2 against 17.0 m/s; the pilot is not deterministic at the edge, the lip needs about 17 m/s); 15, 14 and 10 m/s `failed:deck` with a recovery (gate time 13.5 to 18.6 s, -2.0 to -4.3 s). Noisy stick, 30 and 60 cm lateral offset and a 40 m / 90 m dog-leg complete; a 120 m dog-leg completes with one wall hit.
- Engine AI pilot: normal +1.78 s, slow `failed:deck` -4.27 s, angle `failed:deck` -4.04 s.
- 12-driver census (eight races, 8 x 12 drivers): take rate 60-81 %, gain 1.96-2.25 s dry, 2.83-3.40 s in rain, 2.93-3.17 s on worn tyres. Dry AI never fails the gap (it commits only at 17 m/s or more); failures only in rain and on worn tyres (11 of 229 entries in the four wet and worn races, 1 of 97 in the dry legendary race). Rain falling short was accepted in Sprint 5 (O-90).
- Expert lap bot (3 laps, real engine): 94.14 s (baseline 94.13 s), `broken_gallery` 3 of 3 laps, `cloister_cut` 2 of 3; Novice and Normal unchanged.
- Real 12-kart races (nine races: legendary_set seeds 731, 741 to 781, headliner 741 to 761, three laps, `FIELD PASS` all): 168 gallery entries, 168 completed, 0 failed, before 175 / 175 / 0. Kart contacts in nodes 175 to 240: 34 with 4 heavy (impact 8 or more) after, 36 with 5 before. The heavy ones sit at the merge (nodes 225 to 227) and the fork (180, 188, 190): 11 contacts (3 heavy) at 224 to 229 after, 21 (4 heavy) before. The races are not deterministic and the geometry of the merge is unchanged, so this is noise around one level, not an improvement.
- Lap time and route use: both shortcuts are used in the same races (Crypt Passage 2 of 3 laps, Choir Gallery 3 of 3 for the expert bot).

**Open: the merge.** The deck lands back on the inside of a left-hand corner exit, closing angle about 34 degrees at node 224, 0 at 228 over about 28 m, separation 8 to 3 m. A kart leaving the deck at 24 m/s meets road traffic that is faster (up to 36 m/s) or stopped (1.8 m/s after a collision), worst impact seen 24.1 (before) and 14.9 (after). It is a fair, fully visible merge (no blind side; the barrier is open there and the screenshots `in_chase_merge` and `merge_far` show it), and it is not new. A road-following tail like the Razorline Overdrive Deck would change route points, the nav pins and the chunks again; not done in this pass.

**Rebuild:** `layout --write` and `assets data` (route name and four landmarks), `./tools/assets build --track cathedral_of_ash` (two chunks changed: c11 +1,932 and c12 +644 triangles; the others byte-identical), `nav_graph.py` PASS without a new pin (route points unchanged), `defold build`.

## Vault Leap pass (Sprint 6 C03-T07, 2026-12-19)

**Finding (baseline 86711305).** The optional main-risk jump J1 already exists and is sound: the **Ruin Gap** twin ramps `gap_normal` / `gap_risk` at node 274 (see "Jumps"). Both are kickers on a **continuous 18 m road**: `gap_normal` covers -9 to -1 m of the lateral axis, `gap_risk` 3 to 8 m, the centre strip between them (-1 to 3 m, about 4 m) and the outer 1 m on the risk side stay road. A kart that ignores the ramps drives straight on, so the bypass is the road itself, there is no gap to fall into, and the pit lane (entry node 355, closest centre point 317 m from the road nodes 268 to 291) is nowhere near. What was missing was identity: the jump had no name anywhere a player can see it, the portal in front of it was a bare brown timber beam (outside the indigo / amethyst / cold-silver / candle-gold palette), and its **landing zones were not painted at all**. The cause is in `tools/blender/circuit_features.py::landing_strips`: plate and chevrons are placed at a fixed 4.5 cm over the ground, so on this viaduct (deck at 15.4 m) they lay 15 m under the road. Frostfire Run (Valhalla landing, deck 27 m) and Machine Reign (hammer landing, deck 12 m) use the same function on a raised deck and probably show the same gap; not checked and not touched, see "Open".

**Decision (applied from the Crypt Passage, Choir Gallery and Razorline Riot Gap precedent, not asked again).** No second jump, no retune: ids (`gap_*`, `gap_ramp`, `gap_landing`), data, landing zones and tests keep the name Ruin Gap, the jump is **shown as VAULT LEAP**. The measurements below found no defect to fix, so no gameplay value was touched.

**Added: a name board** (`cath-vault-leap`, own Blender geometry in the live session, 576 triangles, licence entry `cathedral-vault-leap-c03-t07`): 8.2 x 2.0 m, hangs 7.0 to 10.05 m over the deck on two chains from the portal's timber crossbeam (underside 10.0 m): cold-silver stone frame, dark indigo panel, candle-gold emissive lettering "VAULT LEAP" and four gold corner bosses on the +z face, a pointed gable with an amethyst lancet. `cathedral_dress_life.py::jump_gates()` places it for the Ruin Gap portal only (`jump_board_1`, `face='back'` so the lettering faces the kart coming up the plateau, on the lateral centre between the two ramp lanes where the lanterns hang, 0.5 m clear of each lantern). It is **scenery**: no collision box, 7 m over the road, over any chase camera (3.6 m). The Bell Tower portal (`jump_gate_2`, the next jump) is untouched.

**Added: a stone lintel for J1** (`cath-vault-beam`, 700 triangles, licence entry `cathedral-vault-beam-c03-t07`): the project's own `cath-bell-beam` frame re-imported into the live session; the brown timber crossbeam is recoloured to the cold-silver stone tones of the piers (same tone steps) and gets a candle-gold emissive inlay along both faces with four end bosses. Piers, hooks and every other vertex are unchanged (position and colour drift 0.0), the beam underside stays 10.0 m, so the lanterns and the board hang as before. `cath-bell-beam` stays the Bell Tower portal (`jump_gate_2`), so the next jump keeps its identity.

**Added: painted landing zones** (`cath-landing-perfect`, 180 triangles, and `cath-landing-clean`, 72, licence entries `cathedral-landing-*-c03-t07`), placed by `cathedral_dress_life.py::landing_marks()` as scenery (`landing_mark_1/2`, no collision box) flat on the deck: the **perfect zone** (boost 9 for 1 s) is a dark indigo plate with a candle-gold emissive frame, end lines and five forward chevrons, the **clean zone** two cold-silver lines and corner brackets. Each plate is 22 m long like its zone and centred on the part of the zone that can be driven (the risk zone reaches 9.5 m on a deck that ends at 9 m, so its plate sits at +5.2 m). The shared strips in `circuit_features.py` were **not** changed: `validate.py` compares the module hashes in every track's build manifest, so an edit there would mark all five tracks stale until each is rebuilt (about 17 minutes each).

**Measured (real engine, debug build, Xvfb, gamepad pilot, dry; not human drives).** Before = baseline 86711305, after = this pass. The gameplay data did not change, so differences are simulation noise.
- 48 ramp trials each (24 scenarios x 2 ramps): entry speeds 8, 10, 12 to 25, 30 and 34 m/s straight, 2.2 and 4.4 m oblique, late diagonal, the road centre at 22 and 25 m/s, fall at 12 and 14 m/s. **Landing class, jump count, recoveries and wall hits are identical in all 48** (the only wall hits are one each at `a20` and `late` on the narrow risk-ramp cheek, before and after; see "Open"). Air time 1.13 s (`gap_normal`) and 1.57 s (`gap_risk`), touch-down impact 10.3 to 10.5 and 14.6 to 14.8, time differences 0.01 to 0.2 s.
- Landing zones: `gap_risk_landing` pays the perfect landing (boost 9 for 1 s) from **20 m/s** to at least 34 m/s; below 20 m/s the kart lands short on the road (`landing=none`, no penalty, no recovery). `gap_normal_landing` is clean from **16 m/s**. At 8 and 10 m/s both ramps still complete without a recovery, the kart simply does not reach the zone.
- The jump is **time-neutral**: `gap_risk` at 22 m/s 7.9 to 8.0 s against the road at 22 m/s 7.9 to 8.0 s; the reward is the perfect-landing boost and the line, not the clock.
- 12-driver analytic census (eight races, headliner 731 to 751 and legendary_set 731, dry, rain, worn tyres): `gap_normal` 563 take-offs, 563 clean landings; `gap_risk` 157 take-offs, 134 perfect (the rest land short on the road); 0 recoveries in all eight races, every race finished 7 laps; flight deviation 0.0000 m, except three flights (0.03 to 0.49 m) with `cause_kart_contact=1` (a kart hit in flight).
- Nine 12-kart engine races (`FIELD PASS` all): kart contacts at nodes 262 to 292: 4 (1 heavy, impact 9.3, node 291 behind the landing) after against 6 (1 heavy) and 9 (3 heavy) in the two T06 runs. The races are not deterministic; the board has no collision and no gameplay hook, so this is the same population.
- Screenshots 1280x720, 1280x800 and in rain, before and after (`REPORTS/C03_T07_evidence/compare`): the board reads from the foot of the plateau, in the chase view it appears at the top edge like the beam before it, and it does not block the chase camera.

**Hooks.** Checkpoint gates, respawn `gap_landing` (node 283), audio events `jump`, `land`, `jump_landing` and the VFX are the existing ones and unchanged; the pass added no new hook, no trigger and no event.

**Open.** (1) **The ramp cheeks were measured and deliberately left alone.** An oblique entry from 4.4 m off the lane (`a20`) scrapes the stone cheek of the 5 m wide risk ramp once at no cost in time (8.0 s, the same as straight); the "late diagonal" (`late`, the lane is reached only on the ramp) scrapes it once and loses 1.1 s (9.1 s against 7.9 to 8.0 s), the jump completes in both. That is the intended price of the narrow, high plank, not a defect. Softening it means either widening the risk ramp (a retune of the jump's risk, not decided here) or a different cheek collider in `track_geometry.py::ramp_supports`, which every masonry track shares and whose hash is part of every build manifest. The same behaviour exists on the Razorline ramps (R02-T08). (2) Frostfire Run and Machine Reign probably have the unpainted landing zones described above (`landing_strips` at a fixed height on a raised deck); to be checked and fixed together, with a rebuild of each, when the owner wants it.

**Rebuild:** `layout --write` and `assets data` (board, then lintel and two landing marks), `./tools/assets build --track cathedral_of_ash` twice (board: `c13_ruined_gallery` +576 triangles; lintel and marks: `c13` +72 and `c14_ruined_gallery` +252, the others byte-identical), `nav_graph.py` PASS without a new pin, `defold build`. Tests: `tests/test_vault_leap.py` (4), the new Vault Leap block in `tests/cathedral_circuit.lua`, and the extra probe scenarios `s8 s10 s30 s34` in `tools/validation/ramp_probe.py`.

## Gallery Step pass (Sprint 6 C03-T08, 2026-12-20)

**Finding (baseline 65f294f3).** The second optional jump J2 already exists and is sound: the **Bell Tower Jump** twin ramps `bell_normal` / `bell_risk` at node 305, 245 m of road after the Ruin Gap (J1, node 274), a separate physics point (gates 20 / 21 / 22 at nodes 300 / 313 / 330, respawn `bell_landing` node 314). Like J1 both ramps are **kickers on a continuous 18 m road** (the main road has no `air` leg; the free lane between the ramps is -3.0 to +1.0 m, the 66 m behind them are flat): the bypass is the road itself, nothing to fall into, and the nearest point of the pit lane (entry node 355) is 185 m away. The jump differs from J1 in its demands: the narrow plank is on the **left** (`bell_risk`, offset -5.5, 12 m long, 4.4 m high, impulse 11.2; J1 has it on the right, 11 m, 4.0 m), it is entered straight after the 4.8 m drop of the gallery, and the swinging bell of the Bell Pendulum hangs over the lane of the safe ramp 107 m before it. What was missing was **identity and a visible landing**: no name anywhere a player can see, a bare brown timber portal, and its **landing zones were not painted at all** (the same gap as J1: `circuit_features.landing_strips` puts plate and chevrons 5 cm over the ground, so they lay 9.8 m under this raised gallery).

**Decision (applied from the Vault Leap, Choir Gallery, Crypt Passage and Razorline precedent, not asked again).** No second jump, no retune: ids (`bell_*`, `jump_ramp`, `bell_landing`), data and tests keep the name Bell Tower Jump, the jump is **shown as GALLERY STEP**. The measurements found no defect to fix, so no gameplay value was touched. The Bell Tower portal keeps the timber crossbeam (it is the model the Bell Pendulum hangs from, so the timber is the bell's identity; J1 has its own stone lintel).

**Added: a name board** (`cath-gallery-step`, own Blender geometry in the live session, 634 triangles, licence entry `cathedral-gallery-step-c03-t08`): 8.2 x 2.6 m, hangs 6.4 to 10.05 m over the deck on two chains from the portal's timber crossbeam (underside 10.0 m): cold-silver stone frame, dark indigo panel, **two lines of candle-gold emissive lettering GALLERY over STEP** (built-in Blender font as a mesh, like the Vault Leap board), two gold **stair icons** beside STEP and four gold corner bosses on the +z face, a **three-step stone crown** with an amethyst lancet on top. It is its own model, not a re-lettered J1 board: two lines, stepped crown and stairs instead of one line and a pointed gable, so the two jumps read differently from the approach. `cathedral_dress_life.py::jump_gates()` places it for the Bell Tower portal (`jump_board_2`, `face='back'`, on the lateral centre between the two ramp lanes where the lanterns hang, +5.0 and -5.5, so -0.25 m, 0.6 m clear of each lantern). **Scenery**: no collision box, 6.4 m over the road, over any chase camera (3.6 m).

**Added: painted landing zones.** `landing_marks()` (C03-T07) now runs for both jumps; the models `cath-landing-perfect` and `cath-landing-clean` are the J1 ones (22 m long like the zones): the perfect zone (`bell_risk_landing`, 38-60 m behind the node, boost 9 for 1 s) is the indigo plate with the gold frame and five forward chevrons on the driver's right (the risk lane, centre -5.2 m), the clean zone (`bell_normal_landing`, 24-46 m) two silver lines with corner brackets (lane +4.45). Scenery at the deck height 9.8 m (`landing_mark_3` / `_4`), centred on the drivable part of each zone, no collision box. `circuit_features.py` is still untouched (the hash of that module is in every track's build manifest).

**Measured (real engine, debug build, Xvfb, gamepad pilot, dry and wet; not human drives).** Before = baseline 65f294f3, after = this pass. The gameplay data did not change, so differences are simulation noise.
- 48 dry ramp trials (24 scenarios x 2 ramps, as for J1): entry speeds 8, 10, 12 to 25, 30 and 34 m/s straight, 2.2 and 4.4 m oblique, late diagonal, the road centre at 22 and 25 m/s, fall at 12 and 14 m/s. **Landing class, jump count, recoveries and wall hits are identical in all 48** (the only wall hits are one each at `a20` and `late` on the narrow risk-ramp cheek, before and after, as at J1); time differences 0.0 to 0.2 s.
- Windows: `bell_risk` pays the perfect landing (boost 9 for 1 s) from **20 m/s** (19 lands short), `bell_normal` is clean from **17 m/s** (16 lands short); below that the kart lands short on the road (`landing=none`, no penalty, no recovery), also at 8 and 10 m/s. Air time 1.15 s (`bell_normal`) and 1.63 s (`bell_risk`), touch-down impact 10.6 and 15.2.
- Time: `bell_risk` at 22 m/s 8.0 to 8.1 s against the road at 22 m/s 8.3 to 8.4 s (**-0.3 s**), `bell_normal` 8.4 s (neutral); a late diagonal onto the narrow ramp scrapes the cheek once and costs +1.3 to +1.5 s (9.7 to 9.8 s), the jump completes.
- **Wet** (`racing.weather_state=rain`, `racing.wetness=1`, seed 731: the heaviest sky this track allows, `heavy_rain` is rejected by its profile, over a road wet from the start): `s20 s22 s25 a20 late road22` on both ramps, **12 of 12 identical in landing class, walls and recoveries to the same wet baseline**, 0 recoveries, road at 22 m/s 8.3 to 8.4 s: the bypass is as safe as in the dry; `late` on the narrow ramp costs 10.1 s in the wet against 9.7 s dry.
- **Regression:** the Ruin Gap (J1) ramps again (see the T07 numbers, 48 trials), both shortcuts as controller trials (`route broken_gallery pad`: complete, 8.4 s against 11.4 s on the road, 1 jump, 0 walls, the same as before; `route cloister_cut pad`: a wall hit in the Crypt Passage, see "Open").
- Twelve-kart engine races (nine, `FIELD PASS` all): kart contacts at nodes 296 to 330: 6 (largest impact 6.0, none heavy) after against 2 (largest 3.7) before; the races are not deterministic and the board and marks have no collision, so this is the same population.

**Open.** (1) **Ramp cheeks, not changed:** as at J1 an oblique or late entry (`a20`, `late`) scrapes the cheek of the narrow `bell_risk` ramp once; `a20` costs +0.2 to +0.4 s, `late` +1.3 to +1.5 s dry and +1.8 to +2.0 s wet; the jump completes in every trial. The remedies are the same as in the Vault Leap pass (a wider risk ramp, a retune; or the shared cheek collider in `track_geometry.py::ramp_supports`, all masonry tracks), the decision stays with the owner. (2) **`route cloister_cut pad` is two-valued, with and without this pass:** the Crypt Passage trial with a clean stick at 22 m/s ends `complete` (2 wall touches) or `failed:wall` (1 touch): `complete` in 4 of 7 runs on the baseline 65f294f3 and in 1 of 5 runs with this pass, so a change from `complete` to `failed:wall` between the first runs of each state is this noise, not an effect of the pass (5 runs per state do not exclude a small shift; no chunk near the corridor changed). The pass touches only chunk `c16_bell_tower` and adds three scenery landmarks without collision; the cloister is 160 nodes earlier. A real wall-touch risk of that corridor (T05: "wall touch from 4 m/s") is not part of this package. (3) Frostfire Run and Machine Reign probably have the unpainted landing zones described in the Vault Leap pass; still not checked or touched. (4) Human drive, GPU frame time and the listening test of the jump sounds are `NOT_RUN`; the stills show only 3 to 4 of the 12 karts.

**Hooks.** Checkpoint gates 20-22, respawn `bell_landing` (node 314), the audio events `jump`, `land`, `jump_landing` and the VFX are the existing ones and unchanged; the pass added no new hook, no trigger and no event.

**Rebuild:** `layout --write` and `assets data` (board, two landing marks, three landmarks), `./tools/assets build --track cathedral_of_ash` (one chunk changed: `c16_bell_tower`, 185 to 188 objects, +886 triangles = 634 + 180 + 72; the others byte-identical), `nav_graph.py` PASS without a new pin, `defold build`. Tests: `tests/test_gallery_step.py` (9), the new Gallery Step block in `tests/cathedral_circuit.lua`, and the mark counts in `tests/cathedral_circuit.lua` / `tests/test_vault_leap.py` that now cover four zones.

## Bell Pendulum pass (Sprint 6 C03-T09, 2026-12-20)

**Finding (baseline 12d5f4d3).** The hazard H1 exists: `bell_pendulum`, a **free `swing`** at node 293 (period 3.243 s = four beats, arm 8 m, pivot 9.85 m, arc +-0.96 rad, rim under 1.4 m for 0.56 s per pass, two passes per period, lane 4.2 m to the left, radius 1.7 m, penalty x0.7), with **8.3 m of road the bell never reaches** (kart centres from -6.7 to +1.6 m; the contract measures it). Two defects, neither of which the old contract could see:
1. **The bell you see swung against the bell that hits.** The model faces forward and its life entry had no `sign`, so a positive angle, which `gimmicks.swing_state` (collision, AI and toll) reads as "forward", turned the model backwards. At a quarter period the hazard stood 7.1 m ahead of the portal line and the picture 7.1 m behind it (the engine picture at race clock 0.81 s matches the backward projection to 8 px); inside the low band (+-3.8 m along the road) a kart could be struck by a bell hanging up to 7.6 m from its picture, and pass through a bell that looked like a wall. Only at the lowest point (clock 0) did picture and hazard agree. Iron Chorus had solved this for its hammers (`sign`, "a positive angle moves the head forward, as gimmicks.swing_state has it"); the bell never got it. The G04 contract checked that the model turns, not where.
2. **It was the only trap of the track without a light or a shadow.** Rockfalls and gargoyle jets have a beacon and (the rockfall) a shadow patch; the bell had `warning 0.00 s` and the signal `swinging`, exempt from the contract by design.

**Decision.** No retune: period, arm, arc, clear height, penalty, lane, reach, the AI's dodge, the collision and the toll are untouched (a deterministic AI census of eight races is bit-identical, see below). The bell stays a **free pendulum** (its own identity: it never rests, the cadence is the music's, 4 beats), the pass makes it honest and readable: the mirror is fixed, the two cues the brief names (light and shadow, at the edge of the road only) are added in the kit's own modules, and the contract now requires them.

**Fixed: the mirror.** `cathedral_hazards.py` gives the pendulum entry `sign=-1`. New `tests/hazard_orientation.lua` runs the real scene module with real quaternions for every swinging hazard of the five tracks and compares where the head hangs with `gimmicks.swing_state` over a whole period (1 199 checks); it **fails on the baseline data** ("t=0.07 s: the bell hangs -1.00 m along the road in the picture and 1.00 m in the hazard") and has a mirrored-copy check so that it keeps noticing.

**Added: the three cues, all from the race clock.** (No new asset: both modules are the track's own rockfall warning.)
- **Beacon** `bell_pendulum_beacon` (`cath-beacon-lamp`, the post of the rockfalls and jets, scale 1.5) on the barrier line 13.5 m before the portal (8 m before the footprint, as the other traps), at the road height of its own place (the road falls 9 % there). Lit (1.0) while the bell is low enough to hit and for **`lead` = half a beat (0.405 s)** before, dark (0.12) through the cooldown: warning, active, cooldown read as dark - lit - dark. It is a `lamp` entry, so the quality tiers never thin it and the contrast rule holds (lit at least 4.4 times a dark lamp).
- **Footprint patch** `bell_pendulum_shadow` (`cath-rubble-shadow`, scale 1: 5.7 m across, 4.8 along, the hit footprint is the bell's 1.7 m plus a kart's 0.85 m) **rides on the road straight under the bell** (`gimmicks.swing_ground`, the node frame of the collision, the road height of the track points, `pitch` for the grade) and is a third of its size while the bell is high and full size from the moment it can hurt (`swing_nearness`); full size is the whole footprint a kart centre must stay out of.
- **Contract:** `hazard_contract.lua` now requires for a free pendulum: it moves, the beacon is lit and the patch grown at the last frame before it can hurt, and a `lead` of at least 0.35 s; mutation checks report a bell without lead, without beacon, without patch. The table row is now `bell_pendulum | swing | warning 0.41 | active 0.56 | cooldown 0.66 | 3.24 | lamp, shadow, swinging`. `tools/validation/warning_shots.py` (G05, the night readability measure) now includes free swings: 3 563 of 6 188 pixels of the beacon window change from the quiet frame (bell at the end of its arc) to the warning frame, between the rockfalls (3 833, 4 003) and the jets (3 368, 2 490).
- Code: `gimmicks.lua` `swing_warning`, `swing_nearness`, `swing_ground` (pure functions that need only the x, y, z of the track points, so they also run on a track that `query.prepare` has not touched, as the scene tests pass it; `extent`/`collide`/AI untouched); `life.lua` one branch for a swing without telegraph; the hazard row gets `lead`; `docs/validation.md` and `docs/visibility.md` state the new rule.

**Measured (real engine, debug build, Xvfb, gamepad pilot; not human drives).** Before = 12d5f4d3, after = this pass.
- **Lane trials** (`ramp_probe.py hazard bell_pendulum <lane> <start>`, 22 m/s, twelve start distances 40 to 73 m = one full cadence of 1.62 s): lane +4.2 (the bell's axis) hit in 6 of 12 phases both before and after (starts 40, 43, 46, 67, 70, 73); lane +2.8 hit in 4 of 12 (before 40, 43, 46, 73; after 40, 43, 46, 70: a 0.14 s step at the edge of the band); **lanes +1.2 and -3.0 hit in 0 of 12**, before and after; 0 walls and 0 recoveries throughout. A head-on hit leaves the kart at 0.5 to 3 m/s (the contact response, not tuned here, see "Open").
- **AI census** (`track_elements_probe.lua census`, eight analytic 12-driver races: headliner 731/741/751 dry, 731/741 in rain, 731 worn, 731 rain and worn, legendary 731): **bit-identical** before and after: all eight finished, 39 wall touches, 0 recoveries, hazard hits `bell_pendulum` 10, `gargoyle_2` 4, `ruin_fall_1` 3, `ruin_fall_2` 6.
- **Twelve-kart engine races** (nine, `FIELD PASS`, headliner and legendary_set): kart contacts at nodes 280 to 305: 5 (largest impact 3.8, none heavy) after against 7 (one heavy) before; not deterministic.
- **Pictures** (1280x720 and 1280x800, clear and rain, 12 karts partly in frame): the sequence at the same camera, race clock 0.81 s / 1.14 s / 0 s = cooldown (beacon dark) / warning (beacon lit, bell still high) / active (beacon lit, patch full size under the bell), `compare/` and `after/shots`. At 80 m the beacon is the first thing that reads (an orange post beside the portal); the patch reads from about 30 m.
- Dry/wet: the same trials and pictures in rain (`racing.weather_state=rain`, wetness 1: this track has no `heavy_rain`); there is no daytime variant of the track.

**Open.** (1) A head-on hit stops the kart almost dead (0.5 to 3 m/s): the bell is solid and `controller.contact` removes the speed along the contact normal on top of `penalty` 0.7; the hazard is avoidable (8.3 m of free road, a lamp and a rhythm) and was not retuned here: the owner may want a milder response. (2) H2 Stage Fog, H3 Organ Shutters and H4 Stone Drips are not in the track yet (C03-T10 to T12): the nearest other hazard is 100 m or more away, so no row is shared today; a later hazard within 40 m of node 293 joins the row and must leave the contract's 1 m common safe line (the contract fails otherwise). (3) The patch is small from the start of the approach; the beacon is the long-range cue. (4) Human drive, GPU frame time and a listening test of the toll are `NOT_RUN`.

**Hooks.** Gates, respawns, the audio events and the toll (`ambience.lua`, driven by the same clock; the hazard logic plays and reads no sound, `hazard_orientation.lua` checks the source) are unchanged; the pass adds no trigger and no event.

**Rebuild:** `layout --write` and `assets data` (hazard row, three life entries), then `./tools/assets build --track cathedral_of_ash` (about 17 minutes): `timed_hazards` is part of the track's geometry signature (`generate.py::signature`), so the new `lead` makes the build manifest stale (`GLB geometry stale`) although the builder ignores it. The rebuild changes **only `build-manifest.json`** (`track_geometry_sha256`); every chunk GLB is byte-identical. Then `defold build`. Tests: `tests/hazard_orientation.lua` (new, registered as the 167th Lua module), `tests/hazard_contract.lua` (extended), `tests/test_bell_pendulum.py` (new, 7 tests), `tests/hazards.lua` unchanged and green.

## Stage Fog pass (Sprint 6 C03-T10, 2026-12-20)

**Finding (baseline 2504ca83).** H2 did not exist: the track had two rockfalls, two gargoyle jets and the bell (H1) and no surface hazard; the A07 kit has no fog mesh ("Stage Fog needs an effect, not a mesh"). The weather's fog (`weather.json`, `game/core/weather/atmosphere.lua`) is random per weather roll and therefore no basis for a predictable hazard, and the brief forbids a new weather or physics engine.

**Decision.** Stage Fog is the existing `grate` surface (docs/grip-contract.md row 3b) with a new cue `fog`: the same cycle, footprint and multiplier slots as the Iron Chorus and Razorline grates, a milder film than the gravel. It is hazard-owned (the race clock, not the dice), so it is predictable.

**Where.** Two fields in the ruined gallery, on the outside of two bends, found by marks and metres (`cathedral_hazards.py`, `FOG_AFTER`): `stage_fog_1`, node 170, 114 m after `cloister_exit` (a right-hand bend, the field on the left edge as driven), and `stage_fog_2`, node 243, 79 m after `gallery_exit` (a left-hand bend, the field on the right edge). Three or more nodes from every gate and respawn, at least 40 nodes from every other trap, clear of the shortcut, the jumps and the pads. The layout generator drops the interval respawn at node 238 (inside the second field's window) and gives both sections the heavy barrier style it gives every trap section (`barrier_zones` 164-175 and 237-248). Dropping 238 left gate interval 15 (231 to 247) without a mid respawn (validator rule), so `extra_respawns` carries a run-up point `fog_run` at node 235 (`cathedral_hazards.fog_run_node`, 8 nodes before the field, outside the window and the heavy zone); the respawn ids changed, so `tools/validation/nav_ids.json` was re-pinned with `nav_graph.py --pin` (an intended change).

**What it does.** Period 12 beats (9.73 s), warning 3 beats (2.43 s), strike .30 / extended 1.30 / retract .45; live 1.57 s per cycle; the outer 7.5 m of the road from the barrier (the shoulder and the outer 3.75 m of the asphalt), 12 m long. Live: grip x.78, traction x.85, steering x.95, cornering cap 9.5 m/s^2, top speed x.96, drift charge untouched. No hit, no push, no reset, no stop (`tests/cathedral_fog.lua` proves it with the real `zones.grates`). The hazard contract measures warning 2.62 s, active 1.57 s, cooldown 5.53 s and a **safe line of 10.0 m** for each field.

**What you see.** A fog machine (`cath-fog-machine`, 308 triangles, a stone plinth with an iron road case, amethyst vent slits, status lamps and a horn tilted over the barrier top; static, baked into the chunk, no collision, scale .85) behind the barrier at each field; a beacon on the barrier before the field (`cath-beacon-lamp`, dark - lit, as the other traps); and the footprint patch `cath-fog-patch` (100 triangles, lit like the road, pale lavender in the middle and asphalt-coloured at the rim, a `shadow` life entry): it gathers over the three warning beats, lies over exactly the footprint while the field is live and thins out; through the cooldown it is gone and the road is clean. Measured on the engine pictures (same camera, same race clock, 12 karts partly in frame): inside the middle of the footprint the luminance rises from 0.33 to 0.55-0.57 and the readable structure (mean gradient of the road marks and surface) falls to 0.28-0.59 of the quiet picture when the field is live, and is unchanged (0.99-1.02) in the cooldown (`C03_T10_evidence/tests/contrast_inner.txt`). Reduced motion changes nothing here: the patch is a static scale change, no particles are used.

**Sound.** None: the fog is silent. The Cathedral's bank has no free cue for it (tried and rejected by the audio model: the steam vent is cue-free against the gargoyles, rule R11, 71 clashes; the structure creak is an accent of the ruined gallery, rule R3; the grate sizzle belongs to Iron Chorus and is not in the bank), so `ambience.lua` has an explicit silent branch for `cue = fog`, the world-mix model and the content check skip it, and the warning is the beacon and the patch (readable without sound).

**Recovery.** There is no reset: a kart on a live field is slowed by the film and steers a little less, and drives out of it on its own; the next respawn point behind a field is node 175 (an interval point) or node 247 (gate 16), as everywhere on the road (no hidden trigger, no teleport).

**Measured (real engine and analytic runs, not human drives).** AI: 12-driver probes (headliner 731 and 1203, legendary_set 731, encore 977; `probe_fog.lua`): 0 of 135 passes at a live field (816 passes in all) drove onto it; while the field is live the AI holds 0.5-0.9 m away from the field's side of the road, when it is not live it runs 1.6-2.2 m toward it (the outside line of the bend); the live passes cost no time (-0.29 to -0.003 s against the others). Census (eight races, T09 state against this pass): all eight finish, and its grate counters (`grate_enter`, `wall_after`) stay empty, i.e. no driver entered a live field; walls 39 against 40, recoveries 0 against 1 (node 142, 28 nodes before the first field, `fell below road`; the AI races are chaotic and no longer bit-identical because the field and the removed respawn change the race). Lane trials (`ramp_probe.py hazard`, pad pilot 22 m/s): the control lanes (+1.0 on `stage_fog_1`, -1.0 on `stage_fog_2`) 32 of 32 trials with 0 hits, 0 walls, 0 recoveries; the pad pilot that holds lane +6.0 / -6.0 (inside the field, 3.75-11.25 m from the centre) reaches the end of its scripted line in 32 of 32 trials and then touches the opposite wall, 8 nodes behind the field (`wall155` / `wall516`), in all 32, at every phase of the cycle (14 of 16 starts reach the field while it is not live), so the contact is not caused by the film; it is the end of the probe's line on a bend (a baseline run without the field was not made, `NOT_RUN`). No in-field lane result exists; the film is proven by `tests/cathedral_fog.lua` on the real `zones.grates`. Pictures: 1280x720 and 1280x800, clear and rain, warning, live and cooldown, `C03_T10_evidence/before` and `after`.

**Open.** (1) The fog machine is mostly hidden behind the heavy barrier from the road side and stands on a 0.7 m deck verge with its plinth over the drop. (2) H3 and H4 are not in the track yet (C03-T11, T12), so H1-H4 at the same time cannot be tested; the nearest other trap to a field is 302-307 m of road away (gargoyle_2, the bell). (3) No particle fog was added (no new FX system); if the owner wants volume, `steam.lua`'s puff mechanism can take a `fog` part. (4) Human drive, GPU frame time and the listening test were not run.

**Rebuild.** `layout --write`, `assets data`, `./tools/assets build --track cathedral_of_ash` (about 17 min; two new landmarks, the heavy barrier zones and the stale manifest), then `defold build`; after any change of the respawn list `python3 tools/validation/nav_graph.py --pin`. The respawn list is not part of the geometry signature (adding `fog_run` needed no chunk rebuild). Tests: `tests/cathedral_fog.lua`, `tests/test_stage_fog.py`, `hazard_contract.lua`, `audio_hazard_cues.lua`.

## Organ Shutters pass (Sprint 6 C03-T11, 2026-12-21)

**Finding (baseline 062efd9e).** H3 did not exist: the track had seven hazards (two rockfalls, two gargoyle jets, the bell, two stage fog fields) and no moving solid on the road except the bell. The A07 kit already had the modules (`cath-organ-shutter-frame`, `cath-organ-shutter`) but nothing placed them as a hazard; C03-T01 had put two static organ banks beside the finish as scenery only.

**Decision.** The Organ Shutters are the existing `gate` solid (`gimmicks.collide`, `gimmicks.extent`: the same contact as the Iron Chorus and Razorline gates) in a new place and with a different behaviour: **one pair, closing together on one node from both sides, leaving one marked corridor open**. The gargoyle jets alternate in bursts, the Razorline shutters alternate with a steel leaf; here nothing alternates and the answer is the middle of the road. Nothing new in physics, AI, audio or weather.

**Where.** `organ_shutter_1` (side +1) and `organ_shutter_2` (side -1), node 342 on the west run of the final nave (`cathedral_hazards.py`, `SHUTTER_AFTER`: 133 m after `jump_landing`, node 342 is 135 m of road on): a dead straight 18 m wide stretch, 89 m before the pit entry (355), 187 m before the finale chicane, 312 m behind the bell (the nearest other trap; the next one is 600 m ahead across the line, the rockfall at node 39). Clear of every gate (330/346/358), pad, ramp and shortcut. The layout generator drops the interval respawn at node 338 (inside the window of the pair) and `cathedral_of_ash.py` adds the run-up respawn `shutter_run` at node 334 (8 nodes, 51 m before the pair).

**What it does.** Period 16 beats (12.97 s), warning 3 beats (2.43 s: the pipes creep 1.5 m over the shoulder and nothing is solid before the leaf has travelled 1.65 m), strike 1.2 s, extended 1.6 s, retract 1.2 s; each leaf slides 7.5 m in from the barrier (the footprint is the outer 7.5 m, the shoulder and 3.75 m of asphalt, 1 m along the road). Closed they leave **10.5 m** open in the middle, **8.8 m** for a kart centre (lateral -4.3 .. 4.3). The contact only pushes the kart out (no penalty). The hazard contract measures warning 2.55 s, active 3.53 s, cooldown 6.90 s.

**What you see.** Behind each barrier a stone organ loft (`cath-organ-loft`, 300 triangles, own model: the viaduct deck ends at the barrier, so the parked pipes and the case need a floor) with the A07 case (`cath-organ-shutter-frame`, scale 1.25, baked into the chunk, no collision) and the A07 pipes (`cath-organ-shutter`, scale 1.5 = 7.5 m, a `timed` life entry on the hazard clock, `axis x`, `sign` = the side), parked in front of the case; a beacon (`cath-beacon-lamp`) on each barrier 18 m before is lit while the pair warns and is live; the footprint is painted on the road (dark field with a gold hatch, the generator's rule for every hazard). `tests/cathedral_shutters.lua` proves with the real scene module that the pipes' inner edge IS the edge of the solid at every moment it can hurt (529 assertions).

**Sound.** None, like the fog: both leaves close on one beat and every cue the Cathedral's bank has is cue-free (rule R11 refuses two sounds of one kind from one place); `cue = organ` marks the pair as silent in `ambience.lua`, `world_mix.py`, `content.py` and `tests/audio_hazard_cues.lua`. The warning is the beacon and the creeping pipes.

**A puddle left the footprint.** Weather puddle 17 (node 345, 4 m radius, 1.2 m off the middle, aquaplaning above 17 m/s) lay exactly in the corridor the pair closes on; every node from 338 to the pit is blocked by the puddle planner (hazard +-4, pit), so it was removed (19 puddles left, `weather.json`, surface matrix CSV regenerated) rather than moved.

**Fairness with H1, H2 and H4.** H1 (bell) and H2 (fog) are 312 m and 614 m of road away, so no kart is ever in two footprints at once; the hazard contract keeps >= 1 m of safe line for every row (H3: 8.8 m). **H4 does not exist yet (C03-T12)**; the simultaneous H1-H4 case cannot be tested until it does.

**Difficulty.** No difficulty-specific parameter was added: the rows are the same on every level, the AI profile alone changes (its approved `hazard_wait_*` parameters are untouched). Measured with 12 drivers on `warm_up`, `opening_act`, `headliner` (731, 1203), `encore` and `legendary_set`: 504 passes, 140 with the pair live at the node, **0 contacts**, the AI takes the middle (0.0-0.3 m off-centre while live, about 1.1 m otherwise), no time cost (-0.26 to +0.18 s against the not-live passes), up to 8 karts side by side in the corridor.

**Measured in the real engine (virtual gamepad pilot, not a human drive).** Lanes held through the pair at 14 arrival phases covering one whole cycle: lane 0.0 and lanes +-3.8 m: **42 of 42 runs clean** (0 hits, 0 walls); lanes +-4.2 m (0.2 m inside the footprint edge, the pilot wobbles about that much): 6 of 28 runs touch, all in the live window; lanes +-6.5 m (inside the footprint): 9 of 28 runs touch, all in the live window, none while the pair is idle or warning. Every hit time lies inside the analytic live window.

**Visual-effect side effects (found by the full validation, fixed).** The T01 atmosphere profile (`vfx.json` `tracks.cathedral_of_ash.atmosphere.motes`) had a drifting ember source at node 342, 6 m from the new pair and over the road inside the hazard's 30 m reading radius (`tests/vfx_depth.lua`: motes at least 30 m from every readable feature; `tests/vfx_visibility.lua`: nothing decorative over the road near a hazard): moved to node 334 (41 m before the pair, `lateral -6`, `height 5` unchanged; `vfx.lua` regenerated by `assets data`). The generator's `heavy` barrier zone 336-347 turned node 340 from stone to heavy, which `tests/vfx_sparks.lua` pinned as a stone stretch: the stone pin moved to node 330 and a new check pins the heavy stretch (340 and 347 heavy, 348 stone).

**Census (eight 12-driver AI races, T10 state against this pass).** All eight finish; walls 40 against 29, recoveries 1 against 2 (both `offtrack` at node 143, the exit of the Cloister Cut, 199 nodes from the pair and the same hot spot as T10's single baseline recovery at node 142, so not caused by the pair; the races are chaotic and not bit-identical to the baseline). One driver touched the pair: driver 9 of `headliner` 731 with worn tyres, on the outside line (lateral -6.0 m, inside the footprint), braked from 33 m/s to the AI's hazard-wait speed (about 6.4 m/s) and crept into the closed leaf from behind, no other kart within 8 m; the contact stops it for about a second, no penalty (the race replays identically, so this is one fixed case, not noise). Hazard-hit drivers against baseline: bell 5 (7), gargoyle 4 (4), rockfall 8 (9), organ shutter 1 (0). Evidence: `C03_T11_evidence/census_compare.txt`, `hit_detail/`.

**Open.** (1) H4 (C03-T12) is missing, so H1-H4 together are untestable. (2) The organ case stands 4.7 m out on the loft while the parked pipes cover the 7.5 m next to the barrier; they read as one organ, but the art-direction judgement is the owner's. (3) Human drive, GPU frame time and the listening test were not run.

**Rebuild.** `layout --write`, `assets data`, `./tools/assets build --track cathedral_of_ash` (about 17 min; only `c17_final_nave` changes, 4 new landmarks and the `heavy` barrier zone 336-347 that replaces the stone barrier of 252 triangles per piece with the 188 of the heavy one), then `defold build`; after any change of the respawn list `python3 tools/validation/nav_graph.py --pin`. Tests: `tests/cathedral_shutters.lua`, `tests/test_organ_shutters.py`, `hazard_contract.lua`, `audio_hazard_cues.lua`, `test_puddle_places.py`.

## Integration, collision and world-life pass (2026-10-14)

[../cathedral-integration-pass.md](../cathedral-integration-pass.md). The track was driven and audited again (static audit, real-engine collision probe 407 of 407, physics debug over the whole lap, 33 chase-camera captures, the 12-kart field race) and **held up**: no collider was missing and no invisible
wall was found. Changed: the grandstands of the start / finish straight have **people** instead of cones (68 / 66 per stand, animated life entries `crowd-cath-stand-a/-b`, structure baked); the twin ramps are the stone of the road with dimmed edge lines and warning bars instead of dark planks with neon; the six service bays hold a
tool cart, a tyre stack and a timing board; **crowds jump higher and flames flare as a kart passes** (`environment_animation.cheer`). Life entries 122 (model components 244 of 256). Surface codes, layout, gates, hazards, shortcuts, jumps, pit data and pace are unchanged.

## Audio

`game/content/audio/worlds/cathedral_of_ash.json`: nine zones keyed by the section ids (`pit nave north_transept grand_apse south_transept cloister ruined_gallery bell_tower final_nave`),
emitters for torches, portal braziers, apse braziers and the bell. Music: Mureka `mureka.metal.cathedral_of_ash`, 74 BPM, section energy in the overlay.

## Progression and challenges

`game/content/foundation/tracks.json`: challenges `cathedral_podium`, `cloister_runner` (Crypt Passage; displayed as Crypt Runner), `gallery_leap` (Broken Gallery), `quiet_vigil`, `nave_pace` (lap under 96 s); `pace_target` 96 s;
`calibration` (track length 2521 m, flying laps and bands from `lap-probe` (novice 109.9 s, normal 100.6 s, expert 92.7 s, no hits or recoveries): novice 102-118 s, normal 92-106 s, expert 85-98 s); `record_layout` 2 (old best times do not compete with the new lap).
`game/content/foundation/results.json`: the crypt bonus became `cloister_cut_completion` and `broken_gallery_completion`.

## Tests

`tests/cathedral_circuit.lua` (layout, levels, both cuts, twin-ramp jumps, recoveries, the traps on the beat grid, the ramp lanes of the AI, a bot lap), `tests/cathedral_cuts.lua`, `tests/test_choir_gallery.py` (name, four arches, placement), `tests/cathedral_pit.lua`, `tests/cathedral_exploit.lua`,
`tests/hazards.lua` (the shared hazard kinds including the pendulum), `tests/test_collision_audit.py` (static audit with a mutation check, obstacles, cheeks, hazards, barrier zones),
`tests/competitive_ai.lua` (rewritten for the new track: Broken Gallery (now Choir Gallery) by marks, twin-ramp decisions on a drop fixture, route prepare/special; not loosened), `tests/look.lua`.
Real-engine probes: `lap-probe` (novice/normal/expert), `cut-probe` (`broken_gallery`), `pit-probe`, `collision-probe`, `smoke`, `foundation-smoke --difficulties legendary_set --laps 3` (the 12-kart modern-AI race: the only probe that
sees a solid on the road wedge a racer), `input-smoke`.

## Known issues and open items

* No human playtest. The twin ramps leave 2.3 m of centre line between their inner cheeks; a racer who clips a cheek end at 25-35 m/s stops almost dead (it is stone). The modern AI does it a few times per 12-kart race, never costing a recovery.
* Not built from the brief: the optional collapsing passage, a tower clock, crowd cheering when a kart is close, gore hatching on the shortcut mouths.
* The bell, rubble and jet sounds were checked as events and asset checksums, not by ear. A GPU frame time was measured at six spots only.
* The cut-probe, pit-probe and the field race were repeated on 2026-10-14 with the same numbers; the AI dodges hazards whenever they will be live (2 hits in 180 passes), which is a shared rule and not tuned here.
* `corner_miter`, the masonry builder and `collision_audit.py` are used by this track alone; the other four tracks very probably have the barrier gaps and road holes this track had.
