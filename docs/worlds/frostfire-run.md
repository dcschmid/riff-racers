# Frostfire Run (`frostfire_run`, Viking / Folk Metal, 140 BPM)

Registry id `frostfire_run` (display name **Frostfire Run**, difficulty 5, the finale of the first demo) · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/frostfire_run.py`
(plus `frostfire_run_cuts.py`, `frostfire_run_hazards.py`, `frostfire_run_pit.py` and the `frostfire_run_dress_*.py` modules) · `record_layout` 3.

ICE MEETS FIRE: a mountain road at dusk, cold violet-blue on the west flank and in the snow, ember orange in the rift and the Maw. A lap of 2571 m over 27 m of height (steepest grade 9.9 %), 344 nodes,
23 gates, four alternative routes, a pit lane, two named jumps with a small safe ramp beside the second, and eighteen timed hazards in six spots. The old track (1328 m, timber hump deck) was replaced in place; the handover with the evidence images is
[../handover-track-5.md](../handover-track-5.md), the concept map is `docs/handover-track-5/concept-map.jpg`, the generated plan `docs/handover-track-5/frostfire-plan.png`. The **rescue pass of 2026-10-14 / 15**
(forks that start on the outside of their bend, a flush High Road, the destroyed bridge under the big jump (replaced by F05-T07), hazards, background life, the Valhalla arches, a 30 m pit straight, an audit that no prop reaches into a route) is
[../frostfire-rescue-pass.md](../frostfire-rescue-pass.md).

## Layout

| Section | Nodes | Length | What happens |
| --- | --- | ---: | --- |
| `start` FROSTFIRE GATE | 1-17 | 200 m | the grid and a 190 m start straight under the Frostfire Gate (left half frost, right half fire, the Frostfire emblem in the middle, FROST / FIRE lettering on both faces), banners, stands, bunting; the pit lane runs beside it |
| `fang` FROZEN FANG | 18-62 | 416 m | fast, wide: a long left sweep with the `fang_boost` pad (road rises 0 to 7 m), the frozen lake straight (`ice_lake` grip zone, ice plates beside the road), frozen waterfalls, rune posts, then the technical left hander |
| `split` SPLIT RUNE PASS | 63-114 | 329 m | the **LOW ROAD**, a 22 m wide bulge around the grand icefall (7 m falling to 4 m), and the **HIGH ROAD** ledge over its inside; route boards and rune monoliths at the fork, the High Road portal |
| `maw` DRAGON'S MAW | 115-129 | 151 m | the road runs through a giant dragon skull: bone ribs fade from frost-blue to ember-orange, dark rock, braziers, `ember_1/2` fire pads, then the Hellfire gate comes into view |
| `rift` INFERNO RIFT | 130-205 | 496 m | lava rivers, basalt, the 90 m run-up with the `leap_boost` pad and the rift loop (the main road bulges around the lava); the **FROSTFIRE LEAP** crosses it on a chord |
| `collapse` FROSTFIRE COLLAPSE | 206-280 | 414 m | the climb to the glacier shelf (13 m, `ice_shelf` grip zone), lava vents and steam; the **GLACIER CUT** through an ice tunnel; the NE corner climbs to the summit (27 m) |
| `valhalla` VALHALLA DESCENT | 281-329 | 445 m | the summit plateau with a small safe ramp (`valhalla_normal`) and the **GLACIER SHELF HOP** (`valhalla_risk`) over a crevasse in the road, the whole landscape below, then the great descent: sweepers, height changes, banners, fire braziers and crowds on plinths, three stone arches over the descent whose braziers pulse on the beat in a wave toward the line (140 BPM), chain bowls swinging under their lintels, a short **ice glaze** (30 m) at the S of the third sweeper; the gate visible far ahead; no second leap |
| `pit` | 330-344 | 120 m | the final straight to the line, 30 m wide (pit lane entry at node 330, `final_boost` pad) |

Height: 0 m (grid) · 7 m (Fang) · 4 m (Split Low Road, Maw, Rift 4 to 6 m) · 13 m (glacier shelf) · 27 m (summit) · the descent back to 0 m. Node step 6 m on straights and arcs, coarser (up to about 15 m) on the large arcs
and long straights: curves cost one collision box per node, so the lap stays under the 1400 collider budget (1293 colliders since F05-T15, validator ok). All dressing is placed in metres from node marks, never in node counts.

## Shortcuts (four routes)

All four are data-driven routes (`frostfire_run_cuts.py` describes each once, the dressing reads the same numbers). None grants checkpoint credit; each has a `confirm_gate` so an incidental pass does not count (High Road: gate 9 since 2026-12-23, the first one that lies wholly beside the road). **Each fork lies in the lane on the outside of the bend it cuts off** (+8 m, -8 m, -7 m from the
road's centre line; the road widens to 32 / 28 / 24 m before the fork and narrows after the merge), peels off the road with a painted lane, striped barrier terminals and a bolted threshold plate, and merges in parallel in the same lane. Since Sprint 6 F05-T15 the route itself begins 10 to 18 m before
its fork, near the racing line, and leads over into that lane: see [Leads of the forks](#leads-of-the-forks-sprint-6-f05-t15-2026-12-29). The route boards, rune monoliths and portals say where it is.
A deck that lies over the road is level with it (flush rows follow the road's own height), and `route_intruders` guarantees that no prop reaches into a route ([../frostfire-rescue-pass.md](../frostfire-rescue-pass.md), sections 3 and 5).

* **HIGH ROAD** (`high_road`, kind `bridge`, 8 m wide, 188 m long, `ai_trait` risk_tolerance): a narrow timber-and-ice ledge on trestles over the inside of the Low Road's bulge. It leaves the road level at s = 30 m, climbs 9.6 m (8.3 m over the fork), kinks left and right
  and comes down at 17-19 % to the road level at s = 136 m, from where it lies flush over the road's outer left-hand lane (+8 m) for 46 m into the merge (a deck that is still above the road where the two overlap in plan view would be a ceiling for the Low Road). No walls, so a mistake is
  a fall. A clean drive is about 1.3 s (harness) to 1.5 s (real-engine route bot) faster than the Low Road for the risk; groove bonus 20. The Low Road is the wide, safe, longer line.
* **FROSTFIRE LEAP** (`hellfire_leap`, called "Hellfire Leap" until Sprint 6 F05-T07; kind `bridge` with a route ramp, 9 m wide, 152 m chord, `ai_trait` jump_confidence, `ai_min_speed` 22.2): the big jump J1. A straight run between parapets on the road level, a 7 m wide ramp
  (`leap_kicker`, 2.6 m high, impulse 10.5) on a platform of basalt and embers, a 30 m gap over the lava and a 44 m landing on a platform of ice that runs flush into the road. The ramp is in sight from the fork. A kart needs about 21 m/s at the lip; below that the wall under the
  landing edge stops it, it falls into the rift and the shared recovery puts it back. A clean jump is 3.3 s faster than the safe loop, a deliberate fall loses 7.2 s to 11.3 s. See [Frostfire Leap](#frostfire-leap-sprint-6-f05-t07-2026-12-27). Groove bonus 26.
* **GLACIER CUT** (`glacier_cut`, kind `corridor`, 5.6 m wide, 119 m long at the shelf level, `ai_trait` drift_skill): the technical shortcut, since Sprint 6 F05-T05 an **ice tunnel** and a decision instead of a gift. 39 m of dry
  floor to brake on, then 48 m of ice floor (`ice` of the route) in one steady bend that swings about 11 m out of the straight, then a dry exit with a boost. Who arrives at 15 to 17 m/s comes through clean and gains about 0.5 to 0.8 s; 18 is the limit, and from there
  on the ice carries the kart into the outer wall, the hit keeps a fifth of the speed, forfeits the cut (`wall_penalty`) and the restart on the ice takes seconds. See [Glacier Cut](#glacier-cut-sprint-6-f05-t05-2026-12-27). Groove bonus 18.

* **LAVA VENT BYPASS** (`lava_vent_bypass`, kind `corridor`, 8 m wide, 91 m long at the rift level, `ai_trait` risk_tolerance, since Sprint 6 F05-T06): the short service way beside the lava kettle, inside the loop the Frostfire Leap jumps over. Its risk is neither
  speed nor grip but reading: two heat fields glow half a cycle apart and cover one half of the lane each. See [Lava Vent Bypass](#lava-vent-bypass-sprint-6-f05-t06-2026-12-27). Groove bonus 18.

**Falling costs time.** After a missed jump or a fall from the High Road the recovery puts the kart near the *fork*, not into the middle of the bulge it skipped: `respawn_avoid` keeps interval recovery points out of the second half of both bulges and out of every hazard footprint, and
`high_mid` / `leap_mid` sit at the start of them.

## Hazards (eighteen in six spots, 140 BPM grid)

`frostfire_run_hazards.py`; the timing and the AI's dodging are the shared gimmicks (`game/core/track/gimmicks.lua`). Every cycle is a whole number of beats (0.4286 s), every hazard is announced (beacon, glowing plate, a pale patch on the road), leaves at least 4.4 m of road free and is never on a gate,
a respawn or inside a route window. The **Icefall Signals** x3 (`grate` with `cue` icefall, Frozen Fang, the bend after the frozen lake, since Sprint 6 F05-T11, see [Icefall Signals](#icefall-signals-sprint-6-f05-t11-2026-12-28)); the **Thermal Vent Sequence** x8 (`grate` with `cue` thermal, the run-up to the leap, since Sprint 6 F05-T09, see [Thermal Vent Sequence](#thermal-vent-sequence-sprint-6-f05-t09-2026-12-27)); two **heat fields** on the Lava Vent Bypass (F05-T06); the **Ice Bridge Winds** (`grate` with `cue` icewind, on the High Road, F05-T10, see [Ice Bridge Winds](#ice-bridge-winds-sprint-6-f05-t10-2026-12-28)); the **Cinder Drifts** x2 (`grate` with `cue` cinder, the basalt bend after the leap, F05-T12, see [Cinder Drifts](#cinder-drifts-sprint-6-f05-t12-2026-12-28));
**steam vents** x2 (`burst`, steam, Frostfire Collapse climb, outside of the bend, the same penalty). Hardware: `ff-ice-ledge`, `ff-ice-field`, `ff-ice-crack`, `ff-ice-fall`, `ff-ice-shadow`, `ff-thermal-field` with `ff-thermal-field-glow`, `ff-cinder-bed`, `ff-cinder-drift`, `ff-cinder-scree`, `ff-steam-grate`, `ff-vent-stack`, a blinking beacon per hazard (shared `tf-beacon`; the Thermal Vent Sequence has one per half of the road), the jets from `ff-flame-jet` and the shared `tf-steam-jet`.

## Ice (three frost zones)

`ice_lake` (the Fang's frozen lake, 20 m wide, grip .74), `ice_shelf` (the shelf road before the Glacier Cut, 11 m wide, grip .7) and the short **`ice_glaze`** of the Valhalla Descent (nodes 298-300, 30 m, 15 m wide on a 22 m road, grip .72, steering x1.12): meltwater from the summit freezes across the S where the second and the third sweeper meet. The two lanes beside it (3.5 m each) keep their grip, two crystal clusters and two ice slabs stand at its mouth, and no recovery point puts a kart on it. A kart that arrives in the middle at the speed of the descent slides wide and has to be caught, one that keeps to the edge or lifts does not notice; the AI drives it with the shared controller, nothing changed for it (12-kart field: no recovery, no reset).

How the ice looks and where snow turns the road to ice: [Surfaces](#surfaces-weather-and-readability-sprint-6-f05-t14-2026-12-28).

## Jumps

* **J1, the Frostfire Leap** (`leap_kicker`, on its own route over the lava): the big jump, about 21 m/s at the lip. See [Frostfire Leap](#frostfire-leap-sprint-6-f05-t07-2026-12-27).
* **J2, the Glacier Shelf Hop** (`valhalla_risk`, offset +9.5, 5 m wide, 2.6 m high, impulse 9.6): a narrow ramp at the outer edge of the summit over a 27 m crevasse, about 19 m/s at the lip. Landing zone `valhalla_risk_landing` (perfect, boost 9 for 1.5 s). See
  [Glacier Shelf Hop](#glacier-shelf-hop-sprint-6-f05-t08-2026-12-27).
* The small ramp beside it (`valhalla_normal`, offset -6.5, 9 m wide, 1.4 m high, impulse 7.0, landing zone without a boost) stands on solid road at any speed, and 9 m of flat road lie between the two: nobody has to jump.

## Pit lane

`frostfire_run_pit.py` plus the shared `pit_data.build`: entry at node 330 (120 m before the line, the final straight is 30 m wide and the lane's mouth flares from 9.5 m to 4.9 m over eight nodes with a smooth orange edge), a one-way lane of 309 m with twelve bays (since F05-T13 a tool sledge, a tyre warmer and a boiler in each, lit interiors; see [Thermal service](#thermal-service-of-the-pit-lane-sprint-6-f05-t13-2026-12-28)), entry and exit gantries with lit text (amber / green), numbered bay signs 1-12, walls, lamps, crew, a flared exit
that merges at node 14; lane spans on the gates it crosses (23, 1, 2) so crossing the lane credits them exactly once, the AI pit line for later pit logic, `respawns` inside the lane. Stops are served by the shared pit system ([../pitstop.md](../pitstop.md)). The lane loses
8.5 s against the racing line over the same gates (17.15 s against 8.67 s; the rule is 3 to 14 s). `tests/frostfire_pit.lua` (78 assertions) and `tests/frostfire_exploit.lua` (29) cover the geometry and the anti-exploit rules; the real engine runs `pit-probe` (11 scenarios, all pass, including the
four-kart AI convoy and the last-corner barrier) and `pit-gamepad-probe` (analog steering through the lane, passes).

## Art and look

* **Mood**: dusk, cold violet-blue with an aurora over the frozen north-west and the glow of the volcanoes in the south-east. The road is a lit slate with an icy sheen (`road_color` `[.19,.21,.27]`, sheen .9), never a black area; the hemisphere is blue from above and
  ember-orange from below, shadows are blue, the bloom (`.82 / .09`) picks up cyan ice and orange fire alike. The `look` table is in `game/worlds/metal/frostfire_run/overlay.lua`; practical light pools (gate, braziers, the Maw, the Hellfire gate, the glacier gate, lava, crystals, torches, rune posts, pit
  gantries, stands) are rules keyed by GLB path, at most six shaded at once.
* **Landmarks**: the Frostfire Gate (the first thing and the last), the grand icefall of the Split Rune Pass, the Dragon's Maw skull with its rib arches, the Hellfire gate with the rift and the lava below, the ice tunnel of the Glacier Cut, the hall of Valhalla on its mesa with the stranded longship,
  and the far ring of peaks, volcanoes and watch towers. 1303 dressing placements of 171 modules, 188 life entries, 24 chunks (counted at F05-T16; the rebuild of October had 1084 and 147).
* **Kit**: 203 original CC0 modules (`ff-*`, F05-T16; 139 with about 77,800 triangles at the end of the October rebuild, the packages F05-T02 to T15 added the rest; 12 of the first 139, 5,608 triangles, are the rescue pass: the destroyed bridge of the Leap, the hazard hardware, the Maw's eye, the avalanche, the Valhalla arch and a swinging chain bowl) modelled interactively through the Blender MCP in the live session, documented with sizes in `assets/blender/metal/README.md` and registered in `assets/licenses/registry.json`; no generator scripts, no third-party geometry.
  The surface alpha codes follow the other tracks (0 emissive, .5 metal, .75 paint, 1 matte). The old Frostfire kit (8 GLBs and `.blend` masters), the old chunks and the old `frostfire-night` sky were removed.
* **Sky**: the generated `frostfire-dual` cubemap (`tools/render_audit/skyboxes.py frostfire_dual`): blue aurora to the north-west, a fire glow over the volcanoes to the south-east.
* **Weather**: soft snow around the kart (`environment.weather = {snow = 1.0}`, `game/core/environment/fx.lua` generalised from the rain; the quality tier decides how many emitters run, PERFORMANCE has none), embers, smoke and steam from the particle files with colour curves.
* **Crowds** only where something happens: the gate, the pit lane, the Maw approach, the rim of the rift, the descent plinths.

## Final polish (2026-10-12)

[../final-track-polish.md](../final-track-polish.md). Layout, gates, the three routes, the Valhalla kickers, the pit lane and pace are untouched (the AI got one shared corridor fix, see the polish doc). Added: **animated clansfolk terraces** (fur collars, horned helmets, beards,
axes and shields) on rock plinths where the road is raised (the start, the fork, the Maw approach, both ends of the Frostfire Leap, the Glacier gate, the summit, the descent), **pennants** on timber poles that sweep in the wind,
**road wear** (tyre marks, patches, stains, cracks, dirt and gravel; none on the ice plates), collision for the High Road portal legs. Props that stood on the asphalt moved: the High Road merge portal is 30 m further back, where its legs
are clear of the Low Road; the crystals at the Glacier Cut mouths stand beside the mouth instead of in it.

## Rework after the track packages (2026-12-23)

* **High Road** counts from gate 9, the first one wholly beside the road; before, a kart that only ran wide could be charged with a failed shortcut. `tests/track_elements.lua` holds the rule for all 13 routes.
* **Marks on the road.** Boost pads and landing zones are now painted on the surface of the road (`circuit_features.boost_pad`, `landing_strips`, `road_under`); until then plain pads and landing zones had a fixed height of 1-9 cm and lay invisible under every raised road. Here that were the perfect landing zone of Valhalla and `fang_boost`, `maw_boost`, `leap_boost`, `glacier_boost` and `summit_boost`. `maw_boost` and `leap_boost` are painted narrower beside the ember pads (`plain_plate`), their effect is unchanged.
* **Pit lane funnel** (`taper` in `frostfire_run_pit.py`): the apron opens over 16 m before bay 01 and closes over 12 m behind bay 12 instead of a step ([pitstop.md](../pitstop.md)).
* **Pit cost of the AI** 18.0 s instead of 14.5 s ([pit-strategy.md](../pit-strategy.md)), measured.

**2026-12-26:** the steel floor and the raised kerbs of the Glacier Cut end at the edge of the asphalt (`palette.merge_paint`), and the cheeks of the Valhalla kickers and of the Frostfire Leap no longer stop a kart that rides at the plank edge, see [Ramp edges, shortcut lanes and bay numbers](metal-world-1.md#ramp-edges-shortcut-lanes-and-bay-numbers-2026-12-26).

## Flow pass (Sprint 6 F05-T01, 2026-12-26)

**Heights only** (`HEIGHT_EASE` in `tools/asset_import/tracks/frostfire_run.py`, `ease_grade` in `layout_path.py`, as on [Thunderforge](machine-reign.md#flow-pass-sprint-6-t04-t01-2026-12-24)). The centre line in plan view, the 344 nodes, widths, speed
caps, gates, hazards, pads, ramps, the three routes, the pit lane and the lap length (2571 m) are untouched. The big slopes began and ended in one node: 9.6 percentage points at both ends of the summit climb (nodes 258, 280), 7.2 at both ends of
the Valhalla Descent (284, 322), 3.7 at both ends of the corner out of the rift (194, 215). Now the grade ramps in, holds and ramps out between the same levels:

| Window | Nodes | Ramps in / out | Grade before | Grade after |
| --- | --- | --- | --- | --- |
| Rift to shelf | 194-215 | 30 / 30 m | 3.7 % | 4.4 % |
| Summit climb | 251-281 | 24 / 30 m | 9.6 % | 9.9 % |
| Valhalla Descent | 284-322 | 30 / 36 m | 7.2 % | 7.9 % |

The largest grade step of the lap is 2.6 points (node 280). 86 nodes move by at most 1.2 m (node 319). The windows end on nodes whose height other things rely on: the merge of the Frostfire Leap (184) and the level run-out behind it, the glacier shelf with
the Glacier Cut (215-251), the flat summit under the Valhalla kickers (281-284), the foot of the descent before the pit entry (322). The summit climb now begins at the merge of the Glacier Cut and ends one node onto the summit; inside its old
length the eased climb would have been steeper than the 12 % limit. The crest before the summit hides the road from 72 m ahead instead of 54 m.

**Nothing lies on the road any more.** Three plinths and three snow plates reached over the asphalt, up to 9 m inside the edge and without a collider: the karts drove through them. Causes and rules:

* A terrace of `frostfire_run_dress_crowd.py` is placed in metres *along the lap*. Before, the place was a straight line from the mark with the height of the mark: five terraces stood 0.6 to 1.5 m above the road beside them, three beside the
  descent 4 to 12 m below it, out of sight. A `plinth` now takes the yaw of what stands on it, so its long side follows the road.
* A ground plate (80 x 80 m) is turned, and if need be pushed outwards, until no part of it lies over the road or the shoulder (`off_the_road` in `frostfire_run_dress_world.py`).
* `collision_audit.road_intruders` lays every triangle of a landmark over a grid of road points; `tests/test_road_clear.py` holds the rule for all five tracks.
* The six steam vents of the Collapse stood in the infield of the start straight (`at()` returns x, z and the heading, the code read x, y and z). They stand beside the climb now, and their hiss (`collapse_vent` emitter) no longer sounds on the frozen start straight: the bed of the zone `start` in heavy snow is 1.5 dB lower, the mix itself is unchanged.

**No step from road slab to road slab (`true_slope`).** The road of a raised run is one box per node. `corner_miter` lengthens the boxes in a bend, and the rise of the segment was then spread over the *lengthened* box: every slab of a bend on a slope lay
too flat and the next one began with a step, in the picture and in the collider: 12.5 cm on the centre line of the summit climb, up to 19 cm nine metres beside it, 70 places over 3 cm on the centre line of the lap. `true_slope=True` (opt-in,
`track_geometry.slab_on_slope`) keeps the grade of the lap: at most 2.4 cm on the centre line, none over 3 cm; nine metres beside it 10.7 cm, which is what flat boxes on a winding slope cost. The dark bars across the asphalt of the climb were the
ends of the wider deck slab under the road; the *visible* deck of a `true_slope` track is a sunk body and two shoulder strips (`deck_strips`), the collider stays one slab. `collision_audit.road_steps` measures it and `tests/test_road_clear.py` holds
the limits. The other four tracks had the same fault (centre line: Iron Chorus 17.8 cm, Thunderforge 16.4, Cathedral 7.9, Razorline 6.5) and have `true_slope` since 2026-12-30: 2.3, 3.6, 2.2 and 1.1 cm. Five metres beside the centre line up to 11.5, 9.7, 4.9
and 4.9 cm are left (before: 24.6, 22.4, 10.9 and 9.9), close to what flat boxes cost there.

The snowdrift strips are built in world coordinates and do not follow a change of the heights: run `python3 tools/asset_import/snowdrift_plan.py --follow-road` after one. `tests/test_frostfire_snowdrifts.py` compares every drift with the road at its node.
The master `assets/blender/metal/ff-snowdrift-kit.blend` still holds the heights of 2026-10-19 for the ten drifts beside the descent; the plan (`docs/reports/frostfire-snowdrift-plan.json`) has the shipped ones.

## The two fires (Sprint 6 F05-T02, 2026-12-27)

The genre of the track is viking folk metal (140 BPM, unchanged). It is told by one rule that holds from the gate to the line: **frost stands on the driver's left, fire on the right**, as on the towers of the Frostfire Gate. The marks are the
**snowflake** and the **flame** the stands already carried, and the instrument is the **war horn**. Placement and lights: `tools/asset_import/tracks/frostfire_run_dress_horns.py`.

| Area | First change | Second change |
| --- | --- | --- |
| Entrance (gate, start straight) | the avenue: snowflakes and flames on the towers and cloths, frost banners left, fire banners right, ice instead of a brazier beside the frost tower | a pair of war horns 16.4 m tall at the end of the straight (node 15) |
| Dragon's Maw to Frostfire Leap | two cold pools in front of the teeth, the ember light only in the throat | the ember wave: thirteen basalt columns that stand like a sound wave, on the left of the run-up (node 138; the leap forks off to the right) |
| Valhalla Descent | cyan left and ember right at each of the three gates | a second pair of horns between the second and the third gate (node 310) |

* **No wide light over the road.** The rules of `ff-start-gate` (36 m, 2.5) and `ff-valhalla-arch` (56 m, 3.0) are gone: they turned the road pink from edge to edge, and in heavy snow the edge lines vanished in one peach coloured surface.
  Ten steady pools stand beside the road instead (`story_pools`, 20 to 24 m, 1.3 to 1.4), and the light of the Maw went from 48 m / 2.0 to 32 m / 1.5 into the throat.
* **Nothing new blinks.** The new lights have no `music` and no `flicker` entry; the moving lights of this track are its warnings. No beacon, gantry, vent or pit light loses one of the six light slots to them.
* **No crosses.** The towers and cloths of the gate, `ff-barrier-b`, the rune stones and the leap gate carried glowing double crosses, the rune of two banners read as a Nordic cross. They are snowflakes, flames, half staves and a diamond, half
  ice and half ember. `tests/test_frostfire_emblems.py` searches the whole kit, `tests/frostfire_circuit.lua` holds the sides, the distances and the steady lights.
* The crackle emitter `gate_brazier` left the audio profile with the brazier. It was 30 dB down at the edge of the road, nobody heard it.
* The horns stand 5.6 m behind the barrier line, their bells reach back to 2.6 m beside the asphalt, 10 m up. Road, collision, navigation, gates, hazards, pit lane and lap times are untouched; the horns have no collision box.

## The Twin Dragon Stage (Sprint 6 F05-T03, 2026-12-27)

One hero setpiece, `ff-dragon-stage` (56.2 x 37.3 x 16.8 m, 5,714 triangles, scale 1.4: 79 m wide, 52 m high), placed by `tools/asset_import/tracks/frostfire_run_dress_stage.py`. A longship lies like a bridge across a block of ice and a field of
basalt columns; its hull is the stage. Bow and stern grow into two dragon necks, ice on the driver's left and basalt with ember seams on the right, and the heads face each other over the show. Between the necks hangs a lighting truss with ten lamps; it
carries the split sail with the snowflake and the flame of the stands. In front: two speaker stacks (crystal, basalt), two war drums, eight plain round shields, frozen strands and lava strands under the keel.

* **Site.** Behind the end of the start straight, 131 m straight ahead of its last node, turned 18 degrees toward the bend. The war horns of F05-T02 frame it from the grid on. It is in the picture from node 2 to node 24, 320 m down to 76 m away, never more
  than 5 degrees off the middle up to node 18. The Split Rune Pass (nodes 56-88) scored higher in the search, but there the stage would have stood in front of the grand icefall, the Maw and the volcanoes.
* **Clearance.** The nearest vertex is 27.9 m from the edge of the 24 m wide road, so the stage has no collider. It is placed last: an icefall, a crystal, a cliff and two pines on the site give way, nothing else on the lap moves.
* **Light.** Two steady pools (24 m, 1.5, priority 1.2), cyan left and ember right; no rule in `overlay.lua`, no music, no flicker. No sign, gate, beacon or pit light loses one of the six light slots to them.
* **Dark corner.** The outer basalt columns (model x > 14 m, below 7 m) carry no ember seams: from node 14 to node 18 the red ice sign of the Fang bend stands right in front of them, and an orange streak beside it took away its contrast.
* **Marks.** No letters, runes or crosses; the shields are plain discs with a boss. `tests/test_frostfire_emblems.py` holds the split and the size of the module, `tests/frostfire_circuit.lua` the clearance, the direction and the lights.

## The audience (Sprint 6 F05-T04, 2026-12-27)

2,130 people instead of 1,405, in 36 blocks from 16 different crowds (before: 30 blocks from four). Placed by `tools/asset_import/tracks/frostfire_run_dress_stands.py`, last of all in `dress()`, so no seeded filler rule moves.

| Place | What | People | Nearest vertex to the edge of the road |
|---|---|---|---|
| **Thermal Hall**, left of the start straight, opposite the pit halls | eight vaults of 21 m (`ff-hall-a` with a snowflake, `ff-hall-b` with ice crystals), three before the gate and five after it, seven rows under radiators, a glass parapet; end frames `ff-hall-end`, a crystal of steel and ice `ff-ice-crown` at each head. Six small stations stood here 48 m apart | 932 | 7.6 m |
| Lookouts `ff-lookout` behind stone and glass | two on the outer rim of the Split, one at the landing of the Frostfire Leap (node 188), on a rock plinth. They replace the timber platforms with box people | 89 | 19.2 m and 5.3 m |
| Concert crowd in front of the Twin Dragon Stage | two blocks on a terrace of rock and snow, frost before the ice dragon, fire before the basalt one, looking at the stage | 88 | 23.6 m |
| Seven stations `ff-stand-a / -b` (two before the Maw, five on the descent) | unchanged places, four crowds instead of two | 411 | 9.5 m |
| Sixteen terraces | unchanged except `crowd_5` and `crowd_6`: they stood 9 and 12 m from the lava vents and are at nodes 36 and 40 now, in the bend after the stage | 610 | 5.4 m |

* **Nobody on the volcano.** The stand and the platform on rock pillars over the lava are gone (the pillars stay as scenery). No spectator is nearer than 23 m to a timed hazard (steam vent 2, unchanged) or 36 m to the middle of a lava pool.
* **Two camps.** People on the driver's left belong to the frost, on the right to the fire, like the lights and marks of the track. The flags carry the snowflake or the flame.
* **No clones.** Four crowds share the eight vaults, the nearest twin is 84 m away; every person has their own beat, height and movement (`docs/crowd-lod.md`).
* **Sight.** From no node do the new stands hide the road up to 150 m ahead. One beacon (ice fall 1) is behind a terrace from node 21, 244 m away.
* **Light.** The hall glows by itself (cold arches, warm radiators at the back). Two rules in `overlay.lua` replace the light of the old stations; no beacon, gate or pit light loses one of the six light slots.
* **Sound.** The two crowd emitters follow the new stands: `thermal_hall` (34 m) and `leap_lookout` (55 m).
* **Tribunes.** `area_gap` 45 -> 28 m, otherwise the whole hall would cheer and go quiet as one.

## Glacier Cut (Sprint 6 F05-T05, 2026-12-27)

The first shortcut of the lap's cold half was a gift: an open steel walkway with four small kinks that every kart drove flat out, 1.9 s faster than the loop, 602 of 602 AI entries. It keeps its id (`glacier_cut`), its fork (node 220), its merge
(251) and its gates (15 before the fork, 16 behind the merge) and is a decision now.

* **The line** (`GLACIER` in `tools/asset_import/tracks/frostfire_run_cuts.py`, chord coordinates): a straight mouth in the outer lane, a bend to the right (34 m), one long left-hander of 60 degrees (46 m) and a bend back (about 32 m): 22 points, 119 m,
  5.6 m wide between the kerbs. The road's loop is 157 m.
* **The ice** (`ice` of the route, points 7 to 17, 39 to 88 m behind the fork; `zones.ice` in `core/track/zones.lua`, see [grip contract](../grip-contract.md)): grip x0.70, at most 9.5 m/s2 of cornering, traction x0.25. The first number decides who holds
  the bend, the last one what a mistake costs: who stands on the ice after a hit gets away slowly.
* **The walls**: a hit of 3.0 and more forfeits the cut, its exit boost (11 m/s for 1.6 s) and four fifths of the speed; from 20 m/s along the wall a touch of 1.0 is enough (`wall_penalty.fast`, `core/track/routes.lua`). Without that second
  limit a kart that never lifted scraped along the first bend at 1.6 to 2.7, was braked to the right speed for nothing and beat every clean run. Who did brake may brush the wall.
* **The guide wall** (`glacier_funnel`): the right-hand wall of the cut began with a blunt end in the shoulder of the fork; 45 of the 63 hard hits of the snow races of F05-T00 happened there. A barrier now leads to it at about 11 degrees.
* **The tunnel** (`ff-glacier-gate`, one kit module on the very line of the route): it says what is coming. The name over the mouth can be read from about 100 m, a snowflake sign stands 22 m before the ice, a white edge and a snowflake mark where the
  ice begins, five chevron boards stand on the outside of the bend, the frost glows at the mouths, ember cracks run through the wall on the fire side. Window bays look out on the loop. The snowfall all but stops for a kart inside (`shelter` in `foundation/weather.json`, three boxes).
* **AI**: approaches at 17 m/s, leaves the ice at 24, weighs the cut with the measured gain (`ai_hint.time_gain` 0.6) and takes it in about two laps of three instead of nearly always.
* **Tests**: `tests/frostfire_circuit.lua` (14 to 18 m/s come through, 22 and 25 lose the cut, the ice begins after at least 25 m of dry floor, the tunnel stands on the ice), `tests/zones.lua`, `tests/audio_frost.lua`, `tests/weather_gpu.lua`,
  `tests/test_ice_signs.py`.

## Lava Vent Bypass (Sprint 6 F05-T06, 2026-12-27)

The rift loop had one shortcut, the Frostfire Leap, and it asks for a fast kart. The service way on the inside of the loop is the other answer to the same bend: no jump, no minimum speed, but something to read. Both leave the same loop in the same
driving direction; the leap forks at node 145 on the outside lane, the bypass 40 m later (153), and it is back on the road (175) 45 m before the leap merges (184), so neither stands in the way of the other.

* **The line** (`VENTS` in `tools/asset_import/tracks/frostfire_run_cuts.py`): a mouth of 10 m in the lane beside the road's own bend, a right-hander of 60 degrees (20 m radius), a straight along the kettle, a right-hander of 68 degrees (18 m) and the merge
  in the lane of the road: 15 points, 91 m, 8 m wide. The road's loop is 154 m between the same nodes.
* **The heat fields** (`VENT_HEAT`, hazards `vent_heat_1` / `vent_heat_2`, kind `grate`, cue `heat`): 9 m long, exactly one half of the lane (4.0 m). The first covers the left half in the first bend, the second the right half before the second bend. Period 4.286 s
  (ten beats at 140 BPM), about 2 s hot, half a cycle apart; 1.07 s of rising glow warn. Hot means half the grip and top speed, a quarter of the traction and 3.5 m/s2 of cornering. The other half is never hot, so nobody has to stop and wait.
* **What it pays** (engine, virtual gamepad, node 139 to node 196, both fields hot on arrival): whoever drives round the glow is 0.9 to 1.6 s faster than the best run on the road, whoever drives straight through it is always slower. A hit on the wall of
  3.0 and more forfeits the exit boost and leaves a fifth of the speed (`wall_penalty`).

  | Run | dry | heavy snow |
  | --- | ---: | ---: |
  | best run on the road | 12.93 s | 13.87 s |
  | bypass, round the fields, at 18 / 20 / 22 / 25 m/s | 12.73 (first tuning) / 12.00 / 11.60 / 11.33 s | 13.13 / 12.93 / 12.60 s / not driven |
  | bypass, straight through both, at 20 / 22 / 25 m/s | 14.13 / 13.60 / 13.13 s | 15.00 / 14.53 / 14.47 s |

* **Signs**: the portal of basalt columns at the first field carries the name and two signal fields, each with a flame that burns while the field on its side is hot; iron plates with a red-orange and black border mark the fields when they are dark; ice-blue chevrons
  mark the half that is always free. The ice above and the lava below are told apart by colour, not by an invisible edge: snow lies only outside the barriers, the lane is steel on basalt from mouth to merge.
* **The merge**: karts on the loop come from the left, over the pocket with the kettle. The rim of the kettle stays below the lane and nothing of the causeway stands higher than the barriers from the second field on (`tests/test_lava_vents.py`).
* **No checkpoint** stands on the bypass or on the piece of road it cuts off (gates 12 and 13 lie before the fork of the leap and behind its merge); a failed run is set back to the fork (`vent_entry`, node 153). The pit lane is 155 nodes away.
* **AI** (`special.route_obstacles`): reads the fields as obstacles with their own clock, like the falling ice, and changes to the free half in time; `ai_hint.time_gain` .9.
* **Tests**: `tests/frostfire_vents.lua` (structure, fields, driven trials, AI traffic), `tests/test_lava_vents.py` (modules, view at the merge, the validator rule), `tests/track_elements.lua`, `tests/lap_integrity.lua`.

## Frostfire Leap (Sprint 6 F05-T07, 2026-12-27)

The jump itself was there and its take-off is unchanged. What was wrong could be measured: the masonry of the old take-off stood 2.1 to 2.3 m high and level across the lane, from 3.5 m before the ramp to its lip, so a driver saw a wall and drove through it; the landing edge had nothing solid under it, so a kart with 21.0 to
21.6 m/s was put up to 1.19 m higher in one tick and a slower one flew through the stone; and the deck had open edges beside the road.

* **It leaves from fire and lands on frost.** `ff-leap-takeoff` is a platform of folded basalt columns with embers behind the joints; its body rises under the ramp plank and nowhere above it, so the ramp and its chevrons are what the driver sees. `ff-leap-landing` is the same rock under ice: a line of cold light and icicles under the
  edge, a painted landing field where a normal kart comes down (109 to 113 m), an ice crystal on each side. Orange is the heat, blue is the safe ground, as on the rest of this track.
* **The edge** (`LEAP` in `tools/asset_import/tracks/frostfire_run_cuts.py`): it came 2 m nearer (gap 30 m instead of 32 m) and stands on an **abutment**, a wall from .2 m under the deck to the ground. The controller sets a descending kart that is up to 1.28 m too low onto a surface; the wall stops such a kart before it gets
  there. The jump did not become easier: 21 m/s still is the limit. The AI works out the speed it needs from the gap, so `ai_min_speed` went from 21.5 to 22.2, the value it used with the longer gap (`tests/route_progress.lua`).

  | Speed at the lip | before | now |
  | --- | --- | --- |
  | 14 to 20.6 m/s | falls, from 18 m/s on through the platform | falls, stopped by the abutment |
  | 20.8 to 21.2 m/s | falls / lifted 1.19 to 0.93 m | grazes the abutment and lands, lift 0.00 m |
  | 21.4 / 21.6 m/s | lifted 0.71 / 0.48 m | clean, 0.00 m |
  | 22 to 25 m/s, also with a boost | clean | clean, lands at 108.4 to 112.7 m |

* **The parapets** (`ff-leap-rail`, `ff-leap-rail-frost`, 36 pieces with a collider each): on both sides from the end of the road barrier to the lip and from the landing edge to the merge. Before the gap they stand so close that the middle of a kart is always in front of the plank, beside the ramp they climb with it; at the landing they open like a
  funnel. No funnel is longer than 2.2 m: every tick of contact costs a tenth of the speed, and a wall that closes in over 8 m (the first version) stopped a kart that rode along it. A kart that slides wide on the loop in snow used to cross the open deck and fall off its far edge.
* **The other way** is the loop itself, and since F05-T06 the Lava Vent Bypass inside it. No checkpoint stands beside the jump (gates 12 and 13 lie before the fork and behind the merge); a fall is set back to the start of the loop (`leap_mid`). The pit lane is 396 m away.
* **Tests**: `tests/test_frostfire_leap.py` (the flight tick by tick, nothing over the plank, parapets without a hole), `tests/frostfire_cuts.lua`, `tools/validation/cut_probe.py` (`short_18`, `short_20`, `clear_21_4`, `clear_22`, no lift over .4 m).

## Glacier Shelf Hop (Sprint 6 F05-T08, 2026-12-27)

Until now the summit had two ramps side by side on flat road. The narrow one was called the risk but nothing could go wrong on it, and at full throttle it was 0.04 s slower than driving past. Now the glacier has split the outer third of the road.

* **The crevasse** (`deck_gaps` `glacier_crevasse`, the mechanism of the Iron Leap): nodes 284 to 286, from 7 m left of the centre line to the road edge, 29 m along the middle and about 27 m in the lane of the ramp, 6 m deep with a floor of ice. A kart that falls lands there (it hits no void) and is set back after 3 s by the shared
  recovery. The far edge stands on an **abutment**, so nothing is lifted onto the road (see the Leap): lift 0.00 m in every run.
* **How to read it**: orange rails and chevrons lead up the ramp, a name board (`ff-sign-hop`) hangs behind the barrier at the height of the camera, the lip of the far side glows ice blue and the frozen landing field begins behind it. Ice peaks of the glacier (`ff-shelf-glacier`) rise behind the barrier, a rail
  closes the crevasse towards the free lane, a funnel (nodes 280 to 282) keeps a kart that comes in wide from driving past the ramp into the pit.
* **The way past**: 9 m of flat road between the ramps (-2 to +7 m), plus the safe ramp. A tunnel beside the jump, as the package text has it, does not exist on the summit: it is the highest open place of the lap.

  | Gamepad, engine, node 272 to 296 at full throttle | before | now |
  | --- | --- | --- |
  | Shelf Hop, dry / heavy snow | 7.93 / 8.40 s | 7.64 / 8.27 s |
  | free lane, dry / heavy snow | 7.89 / 8.31 s | 7.88 / 8.29 s |
  | safe ramp, dry / heavy snow | 8.60 / - s | 8.63 / 9.14 s |

  Up to 18.5 m/s a kart falls and loses about 3.3 s against one that just clears it, from 19 m/s it clears the crevasse, from about 21 m/s it reaches the boost field. In heavy snow a kart that comes through the bend at full throttle slides 2 m wide and scrapes the funnel; that eats the advantage, it does not fall.
* **The nodes of the summit** (281 to 290) were moved along the same line and the same heights (`respace_summit` in `tools/asset_import/tracks/frostfire_run.py`), because a gap begins and ends at a node. Four props that stood in the way and a pennant line that hung in the flight path of the camera are gone.
* **The AI** decides 180 m ahead and seldom gets across to the outer lane in time: it takes the hop far less often than the old ramp and drives past otherwise. Its logic is unchanged.
* **Tests**: `tests/test_glacier_shelf_hop.py`, `tests/frostfire_circuit.lua` (speeds, fall, recovery), `check_deck_gaps` in `tools/validation/expanded.py`. `pads.py` of the task evidence drives it with a gamepad in the engine.

## Thermal Vent Sequence (Sprint 6 F05-T09, 2026-12-27)

The signature hazard: the run-up from the Dragon's Maw to the Frostfire Leap (nodes 131, 132, 133 and 137, 33 / 44 / 55 / 88 m behind the exit of the maw) carries four rows of two marked floor fields. A wave of heat runs down one half of the road and eight beats later down the other. It replaces the two `burst` lava vents, which reached only the
outer 3 m, changed no grip and formed no sequence.

* **The rule for the driver**: *the half that is dark at the first row stays cold to the last one.* It holds without exception from 20 to 30 m/s (33 m/s: 0.8 % of all arrival times, 38 m/s: 6 %); from 17 m/s on one half is cold from end to end at any moment. The strip in the middle (1.4 m on each side of the centre line) never glows.
* **The clock**: 16 beats (6.857 s), 3 beats of warning (1.29 s, the slits of the field fill with a dull red and the beacon of that half blinks), .25 s to full heat, 1.35 s hot (yellow slits, flame on the stack behind the barrier), .35 s cooling. Offsets 0 / 1 / 2 / 4 beats on the left, + 8 beats on the right. Race clock only; the music plays no part.
* **Hot ground** (`track/zones.lua`): grip .6, traction .5, top speed .6, lateral limit 7. No push, no hit, no tyre damage, no solid body; a kart that drives through is slower and nothing else.
* **What it costs** (engine, virtual gamepad, full throttle, nodes 129 to 141): cold half 2.84 to 2.87 s, middle 3.14 s, hot half 3.53 to 3.55 s. Heavy snow: 2.98 to 3.02 / 3.31 / 3.59 s. No wall contact on any of these lines.
* **The fire pads** `ember_1/2/3` are always lit and always a reward; the wave decides which of them can be taken without crossing a hot field.
* **The barrier** is closed beside the fields. At the old vents its visible part had a gap of up to 7 m while the invisible wall stood (`piston_mouths` opens it beside every solid and every `burst`).
* **Hardware**: `ff-thermal-field` (static plate: basalt slabs, slits, orange and black border), `ff-thermal-field-glow` (life entry `timed` with `lamp` + `glow`), `ff-vent-stack` + `ff-flame-jet` behind the barrier, one `tf-beacon` per half. The A07 plate `ff-thermal-vent-plate` is not used: it is 11 cm high, only 4 x 4 m, and its edge is ice cyan, the colour of safe ground here.
* **Sound**: one voice per half (`silent` on the rows behind the first), the flame cue set and `grate_sizzle` under the own kart.
* **Tests**: `tests/frostfire_thermal.lua` (pattern, clock, the rule above, middle, reach, surface), `check_thermal` in `tools/validation/expanded.py`, `tests/frostfire_world.lua`, `tests/test_collision_audit.py`.

## Icefall Signals (Sprint 6 F05-T11, 2026-12-28)

Hazard H3, the secondary mechanic: three jaws of ice hang over the inside of the left bend after the frozen lake (`grate` with `cue` icefall, `brittle`; nodes 45, 47 and 50).

* **The rule for the driver**: the inside line is 0.33 s faster than the middle of the road, but only as long as no ice lies on it. A red crack in the shelf tells how long that is: it grows by a quarter on every beat, on the
  fourth the ice falls. The right half of the road is always free.
* **Clock**: 14 beats at 140 BPM (6.0 s): warning 1.71 s (four beats), ice on the road 1.22 s, the rest is quiet. It reads the race clock only.
* **What a hit does**: the ice breaks. The first kart that drives into it keeps .35 of its speed, once; it is not stopped, pushed or turned (its tyres take the damage of any hazard hit), and the zone is free for everybody behind it until the next cycle (`gimmicks.lua` `shatter`,
  `session.hazard_breaks`). In the engine at 25 m/s a hit costs 0.4 s, so it is slower than the free road. Until F05-T11 the ice was a solid block that stopped a kart dead (up to 3.6 s) and fed it into the second one.
* **The learning phase**: the first jaw (`ice_fall_v`, `verge`) stands over the shoulder only, 21 m before the first one that reaches into the road. The signals and the rule are the same, but nobody who stays on the road is ever hit. Its
  ice falls four beats before that of the next jaw, so everybody whom the next one could catch has just seen it happen.
* **No chain**: the two real zones are nine beats apart. A kart needs two or three beats for the 27 m between them, four to six after a hit: at no speed from 16 to 40 m/s and at no moment of the clock does one meet both
  (`tests/frostfire_icefall.lua` goes through all of them).
* **How it is announced**: the crack in the shelf (red-orange light, `ff-ice-crack`, life option `fill`), the red ring that grows on the marked zone, the beacon at the barrier, the creak of the ice; the thud as it lands. A smashed zone
  shows that it is free: ring and beacon go dark, the ice goes to pieces with chips and the crunch of an ice wall.
* **Race AI**: goes round the two real zones as it went round the falling ice (`navigation.hazard_lane`); the practice zone does not concern it.
* **Difficulty**: the same on every one of them; there is no released parameter for a single hazard, and none was added.
* **Tests**: `tests/frostfire_icefall.lua`, `tests/test_icefall_signals.py`, `check_icefall` in `tools/validation/expanded.py`, `tests/vfx_frost.lua`, `tests/frostfire_world.lua`.

## Ice Bridge Winds (Sprint 6 F05-T10, 2026-12-28)

Hazard H2, `bridge_wind`: a side wind on the climb of the High Road, the open ice bridge beside the lake (a `grate` with `cue` icewind on the route, node 76, 54 to 66 m behind the fork).

* **The rule for the driver**: the half to the right of the middle line is always calm. The wind takes the left half only (0.4 to 4.0 m left of the middle, 12 m long) and carries a kart toward the open left edge.
* **Clock**: 14 beats at 140 BPM (6.0 s): calm 2.3 s, warning 1.7 s (four beats), blowing 2.0 s with build-up and fade. It reads the race clock only, so it stands still in a pause and is the same in every rewind.
* **What it does**: `carry` 5 m/s sideways, grip .7, traction .8 through the slots of `zones.grates` ([grip contract](../grip-contract.md), row 3b). No hit, no penalty, no change of steering, speed or drift charge. Hands off the stick, a kart ends about 2 m further left.
* **How it is announced**: at the fork the arrows on the board under the first portal light up and the streamers lift; on the deck the left kerb pulses red and snow creeps over the painted ice toward the edge; while it blows the kerb burns orange and streaks of snow shoot over the left half. The right half stays clear in every phase (`tests/test_bridge_winds.py` recomputes the shader).
* **Way out**: steer against it. Who goes over the edge falls as before and comes back on the road at the fork, rolling (`routes.lua`, no change). In the engine at 22 m/s: High Road 10.2 s, Low Road 12.9 s, a fall about 16 s.
* **Race AI**: does not know the wind and needs no rule: its line runs beside the field.
* **Free line**: the Low Road never feels the wind, at no width.
* **Tests**: `tests/frostfire_winds.lua`, `tests/test_bridge_winds.py`, `check_icewind` in `tools/validation/expanded.py`, `tests/hazard_contract.lua`, `tests/frostfire_world.lua`.
* **Sound**: cue set `gust` (`ambience.lua`): `mw_gust_rise` howls up while it warns, `mw_gust_blow` falls over the deck with the strike, 1.7 s later. Both sound from the field itself, not from the road beside it, and carry 200 m (other hazards 120 m), because the kart that will meet the gust is 50 to 70 m away when the warning starts. Two CC0 recordings (L39), mixed in `riff_voices.py`. On the Low Road the gust is a faint wind in the background.

## Cinder Drifts (Sprint 6 F05-T12, 2026-12-28)

Hazard H4, the last of the lap: hot basalt ash on the outside of the left bend after the Frostfire Leap (`cinder_drift_1` / `_2`, two `grate`s with `cue` cinder, nodes 197 and 203, 62 and 122 m behind the merge of the leap).

* **The rule for the driver**: no ash, the outside is an ordinary lane. Ash on the road: stay in the middle, or drift through it. It takes **side hold and nothing else** (grip .5, side force at most 5 m/s²): a kart that corners in it
  runs wide, a kart that drifts in it charges **twice as fast**. No drag, no lost traction, no steering, no push, no hit.
* **Clock**: 12 beats at 140 BPM (5.14 s), both fields on the same beat: warning 1.71 s (four beats), ash on the road 1.68 s, then it thins out and rests. It reads the race clock only.
* **The safe line**: a field covers the shoulder and the outer 5.25 m of the 18 m road. The middle and the inside, 12.75 m, are never touched, and the warning never leaves the shoulder. The racing line of the bend runs on the inside.
* **Not a landing trap**: the first field begins 54 m behind the merge of the leap, and `check_cinder` refuses anything under 50 m. A kart that comes from the leap or from the bypass has the whole warning on straight road.
* **How it is announced**: the painted bed (dark, two wind waves, an orange edge) shows the reach all the time; the ash creeps out of the scree over the shoulder; the beacon 16 m before each field blinks; a gust rises. Then the dunes
  lie on the road, bright crests and dark troughs behind a burning front, and embers fly over them (`ff-cinder-gust`, a GPU point field, `game/render/cinders.vp` with the shared `gust.glsl`). When it goes, it thins out in place (life option `settle`).
* **Unlike the other three**: H1 (the heat fields) costs speed and lies on both halves in turn, H2 (the wind) pushes, H3 (the ice) breaks once. H4 only changes how the road holds, always on the outside, and it can be used.
* **Race AI**: goes round a live field on the middle lane like round every other grate. It does not drift through it on purpose; no new AI rule was added.
* **Barrier**: the two gaps in the barrier beside the steam vents behind the bend (nodes 206 and 212) are closed again (`close_barrier`).
* **Tests**: `tests/frostfire_cinder.lua` (clock, surface, free line, landing, and the way through H1 to H4 for 900 reproducible timings with traffic), `tests/test_cinder_drifts.py`, `check_cinder` in `tools/validation/expanded.py`.

## Thermal service of the pit lane (Sprint 6 F05-T13, 2026-12-28)

Twelve sheltered service places in front of the thermal building beside the start straight. The lane, the bays, the walls, the markers and the pit machine (P01-P09) are the ones of before, bit for bit; everything new is a picture without a collider and without a runtime model, placed last in `dress` (`frostfire_run_dress_pit.thermal_service`), so no other landmark moved except the two boards named below.

**What was wrong.** The driver who was told "BOX 7" could not read a number: the signs hang flat on the hall, orange on orange light. In heavy snow the apron turned white and orange and the yellow boxes vanished. The red light of the entry (2.2) and the green one of the exit (1.8) drowned the lane edges. The PIT LANE board stood behind a pylon of the entry gantry. The bays held the workshop of Thunderforge, and the north end of the hall was an open grey box.

| New | Where | What it does |
|---|---|---|
| `ff-pit-floor`, 12 x | the apron of every bay, 4.2 to 8.4 m beside the centre line | heated basalt: snow does not settle, the yellow box stays on dark ground; the water pipes glow turquoise (safe), not red (danger); at most 10 cm over the asphalt |
| `ff-pit-canopy`, 12 x | hall front, 9.2 to 6.5 m beside the centre line, over 6.2 m | shelter with heat lamps over crew and box; a chase camera at 6.0 m stays under the open sky |
| `ff-pit-hex-1 ... -12` | under the canopy at the middle of bay k, lowest point 5.0 m | number plate square to the lane, faces the arriving driver |
| `ff-pit-stake`, 34 x | 1 m behind the pit walls of both curves, every 6 m | a row of ice blue lamps shows where the lane bends when everything is white |
| `ff-pit-warmer`, `-boiler`, `-sledge` | in the bays behind the counter wall | the workshop of a thermal building instead of Thunderforge's cart, tyres and timing board |
| `ff-pit-edge-bed`, 79 x | under both orange lane edges, from the entry gantry through both curves and past the bays up to the edge of the main road, never on it (`edge_beds`) | heated basalt, nearly black with the surface code 0 (matt stone turned white with snow, satin stone where it mirrored the moon), .85 m into the lane, 4.5 cm high under paint of 7 cm: orange and snow are equally bright, the line had 1.0 to 1.4 : 1 against the snow beside it and has 6.1 and more on the bed. A filling in the colour of the line closes the notches between the straight painted pieces in the curves; a thin turquoise pipe ends the bed |
| `ff-pit-bay-end`, second one | north end of the hall | closes the open end |
| `ff-garage`, floor only | inside the twelve bays | satin instead of matt surface: no snow lies inside the heated hall any more |

`BAY_LIGHT` is .9 (was 2.0), `GATE_LIGHT` .4 (was 2.2 red and 1.8 green). The PIT LANE board stands beside the entry gantry, outside its pylon (40 m of the lane, 9 m to the side; was 44 m, 6.2 m), the PIT board in the pocket at 46 m, 14 m to the side. The signs on the hall stay: they read from the side, where the plates are edge-on.

Checks: `tests/test_frostfire_pitlane.py` (slots, karts, no collider, floor and snow, edge beds, canopy, plates, end walls, stakes, lights), `tests/frostfire_pit.lua`, `tools/validation/pit_lane_probe.lua` (twelve drivers at once, stagger, storm, re-entry, faults).

## Surfaces, weather and readability (Sprint 6 F05-T14, 2026-12-28)

What a kart can stand on, what it does to the grip and what the driver sees of it before:

| surface | where | grip | seen by |
|---|---|---|---|
| asphalt | the lap | 1; the weather road takes up to 29 % in heavy snow | slate, white in snow, coloured edge lines on a dark bed |
| frost zone | `ice_lake` 27-46, `ice_shelf` 211-219, `ice_glaze` 298-300 | x0.74 / 0.70 / 0.72 | snowflake signs 45 m before, blue floes 11 to 14 m before |
| weather ice | six road sections of 45 m on those zones, only when it snows | down to 0.56 of the dry road, times the zone | the same floes and signs, HUD word `ICE` |
| ice floor | Glacier Cut, points 7-17 | x0.70, 9.5 m/s2 | tunnel, snowflake mark, [Glacier Cut](#glacier-cut-sprint-6-f05-t05-2026-12-27) |
| hazard fields | thermal, heat, cinder, icewind | see each hazard | glow, beacon, at least one second of warning |
| kerb, shoulder deck, ground | beside the lines | off-road rules, same as on every track | coloured line, barrier |
| pit lane | twelve bays | asphalt | [Pit lane](#pit-lane) |

There is no standing water and no rain on this track.

* **Weather ice belongs to painted ice.** Until F05-T14 three stretches of 90 to 135 m froze at 17, 52 and 81 % of the lap: on the lake, in the middle of the lava loop and on the landing of the Glacier Shelf Hop. Nothing showed the last two, and
  the road lost up to a third of its grip there from one metre to the next. Now `surface.ice.spots.frostfire_run` in `pitstop.json` names the sections that lie on the frost zones; a track without an entry never freezes. The mechanism, the size of the step and the melting are unchanged.
  One spot is one section (`half` .009 of the lap), so the list says exactly which 45 m freeze.
* **The floes** (`tools/asset_import/winter_paint.py`, drawn by `circuit_w1.frost_patch`): cells of a jittered grid with holes in it, small and large plates side by side, the large ones cracked, cut like a stone with a bright edge toward the moon. They begin 11 to 14 m before the zone as single shards, cover four fifths of
  it and end 10 m behind it. Beside the zone a thinner cover reaches out to the edge lines, because weather ice takes the whole width. Their surface code is satin: snow does not cover them. They keep clear of the boost pad, the hazards and the
  painted lanes of the shortcuts, and they have no collider.
* **The dark bed** (`palette.edge_bed`, `circuit_w1.edge_beds`): 42 cm of near-black strip along the inside of both edge lines, all the way round, on which no snow lies. It is the idea of the heated pit lane edge (F05-T13) for the whole lap.
* **Hazards and graphics options.** Rest, warning and active of every hazard differ on HIGH and on PERFORMANCE, dry and in heavy snow. One thing did not hold: the steam of the climb is painted dark, because the emissive
  gain of the float scene target makes it white, and on PERFORMANCE and LOW (no such target) it stood there as grey rock. The entry's `ldr` (2.0) lifts the tint on those two tiers only (`life.lua`).
* A change to `winter_paint.py` or the palette moves no hash of the build manifest. `tests/test_winter_paint.py` therefore compares the built pieces with the data and says when the track has to be built again.

Checks: `tests/frostfire_surfaces.lua` (grip sources, weather ice on painted ice, none in a shortcut window or on a landing), `tests/test_winter_paint.py`, `tests/test_ice_signs.py`.

## Leads of the forks (Sprint 6 F05-T15, 2026-12-29)

High Road, Frostfire Leap and Glacier Cut used to begin AT their fork, 7 to 8 m beside the racing line. The race AI turns towards the first point of a route some 25 m before it, so half the field crossed the road on the last 20 m,
met in the mouth or slid on into its outer wall. In snow the swing also cost the speed the leap needs: a kart that gave the jump up there drove into the rail beside the ramp, some of them again and again.

| route | begins at node (was) | lane at the start | lane at the mouth and the merge | entry gate on the ground |
|---|---|---|---|---|
| `high_road` | 67 (70) | +2.0 m | +8 m | 2.2 m beside the old place |
| `hellfire_leap` | 143 (145) | -4.0 m | -8 m, second point still at -6.5 m | 1.7 m beside the old place |
| `glacier_cut` | 215 (220) | -2.5 m | -7 m | 0.4 m beside the old place |

* `LEADS` and `lead_in` in `frostfire_run_cuts.py`, `start_earlier(..., lane)` in `tracklayout.py`. No main node, race gate, respawn, ramp, hazard or pit bay moved, the decks and walls of leap and tunnel are the same, and the AI code is untouched: it only reads
  other route data. `from_fork` keeps the dressing where it was (it measures its metres from the fork).
* **High Road, end and speed.** From where the deck touches the road again it keeps to the lane +8 (it used to cut in to 4 m from the middle and swing out again, across the karts of the Low Road). The AI drives the deck at 20.5 to 22 m/s, it was told 17.5 to 20.
  Until then the AI gained nothing there (O-79, O-103) and still sent four of five karts over it; now it gains 0.2 to 1.2 s, and about a third of the field takes it on the first lap, six of ten later on.
* **What still counts from the fork.** The ice of a frost zone runs on under the dashes of a lead and keeps clear of the lane only from the fork on (`FORK` in `winter_paint.py`), so the road shows ice wherever it is slippery. The blind trials of
  `cut_probe.py` start on the straight line of the leap's run-up (`RUNUPS`), the steered ones drive the lead.
* Race gate 8 stands one node before the start of the High Road. The rule for a gate at a mouth (`entry_ready` in `ai/special.lua`, O-78) covers it like the Maintenance Tunnel of Thunderforge.

Checks: `tests/frostfire_leads.lua` (shape, entry gate, a lone AI from three lanes, dry and in heavy snow), `tests/track_elements.lua` (gate at the mouth), `tests/test_winter_paint.py` (ice under the lead), `tests/test_frostfire_leap.py` (start of the blind trials), `tools/validation/nav_ids.json`.

## Track acceptance (Sprint 6 F05-T16, 2026-12-29)

Acceptance of the whole Sprint 6 Frostfire work (F05-T00..T15) against the state before it (`005e4499`): every mandatory module is in the track data and passes its probes (Glacier Cut and Lava Vent Bypass, Frostfire Leap J1 and Glacier Shelf Hop J2, Thermal Vent Sequence H1, Ice Bridge Winds H2, Icefall Signals H3,
Cinder Drifts H4, the twelve bays, the Twin Dragon Stage, the Thermal Hall and its audience). All five race lengths were driven at full distance with twelve karts, dry, in snow and in heavy snow, as analytic races and in the real engine. Report, 130 filled test rows and pictures: `REPORTS/F05-T16_TASK_REPORT.md`,
`REPORTS/F05_T16_evidence/`.

**Three defects of the models found and fixed.** No track data, collider or navigation changed.

| defect | evidence | change |
|---|---|---|
| Closed parts of 25 kit modules were wound inside out. The engine culls back faces, so they were holes: the walls of the Gates of Valhalla, the vent stacks, the avalanche, the grates (since the rebuild of October) | up to 30 % of the outline of an arch and 77 % of a vent stack were missing, depending on the side | `tools/asset_import/wind_outward.py` turns exactly these parts (shape, colours and counts stay); `tests/test_frostfire_winding.py` |
| The rule above judged closed parts only (found 2026-12-29, after the acceptance): the snout and the teeth of the Dragon's Maw, the leap rails, the rim of the lava kettle and the ice glow walls had holes too, sail, lookout flags and the wall of the Thermal Hall had one side | drawings of the back faces, `docs/worlds/metal-world-1.md` | the rule covers open bodies that contradict themselves; `tools/asset_import/skins.py` adds second sides and lids; `tests/test_module_winding.py` |
| The name on the back of the start gate lay across the emblem and hung into the opening under the arch: every driver on the grid saw pale, mirrored splinters of letters | picture `w-start` | its two words stand beside the emblem (`WORDS` in `emblem_swap.py`); `tests/test_frostfire_emblems.py` |
| The pennants `ff-flag-a/-b` carried two pale bars, on red cloth nearly a national flag | picture of node 80 | two lozenges, the mark of the snow barriers (`LOZENGES`); `tests/test_frostfire_emblems.py` |

**Races** (twelve karts, full distance): engine, 15 races (five lengths; dry 771, snow 772, heavy snow 773): 180 of 180 finished with every lap, 1 recovery, High Road 855 of 855 completed, Frostfire Leap 792 of 792, Glacier Cut 736 of 765, Lava Vent Bypass 353 of 357. 42 hard wall contacts, 6 of them in the five dry races; 23 lie in or at the
mouth of the Glacier Cut, the wanted risk. Analytic, 15 races (same seeds, five of them with damage): 180 of 180 finished, 0 order violations, 3 recoveries, all in the Glacier Cut.

**Frame rate** (Radeon 890M, power-save profile, debug engine, twelve karts, HIGH, before `005e4499` / now, two runs each in turn): race 1280x720 104.1 / 89.2 fps, race 1280x800 99.7 / 92.9, heavy snow 1280x720 96.8 / 89.9, heavy snow 1280x800 97.5 / 91.6; slowest run 84.0 fps, no frame over 33 ms. The start grid has 138 draw calls (was 130) and
1.73 million vertices (was 1.31), with a new shadow map 281 (274) and 3.98 million (2.92). The game's main thread is the limit in both states (one core full, the graphics unit half busy): the packages cost about 1 to 2 ms per frame there.

**Known, not changed here.**

* **A pile-up in the ice tunnel.** In one race (three laps, heavy snow) two karts touched the wall at node 225 within a second and four more ran into them: six karts stood for 6.6 s, six runs of the route were lost, one kart was recovered. Six repeats with other seeds had no jam, about 115 races before it none longer than 3.7 s. The AI does not see the kart ahead on a route
  (`traffic.scan`), that is general AI.
* A kart that rides exactly on the outer edge of the small summit ramp (node 283) brushes its cheek (5 of the 42 contacts, no recovery), see [Ramp edges](metal-world-1.md#ramp-edges-shortcut-lanes-and-bay-numbers-2026-12-26).
* (Done the same day: the other four tracks had parts wound inside out as well, see [Models wound inside out](metal-world-1.md#models-wound-inside-out-2026-12-29).)
* `ramp_probe.py route lava_vent_bypass` starts beside the road, because the road bends in front of that mouth: use a start on the racing line (`start_node`).
* No human has driven the finished track in this pass.

## Audio

`game/content/audio/worlds/frostfire_run.json`: eight zones keyed by the section ids (`pit start fang split maw rift collapse valhalla`), wind layers (high and gust) over everything, twelve emitters (cavern drone in the Maw, fire crackle at braziers and lava, steam, wind gusts, distant and stage crowds), accents per section and a Frostfire Leap route cue. Music:
`w01_05_frostfire_run`, melodic death metal with a Nordic folk colour, 140 BPM (chosen by the owner on 2026-12-23, SOUND-01), and its final-lap cut; section energy in the overlay. The old Mureka piece `frostfire_run` is no longer played in the race; `genre` in `game/content/tracks.json` (Viking / Folk Metal) still
names it, and that is the genre the player reads, on the track select and on the NEXT TRACK card of the results (one source since 2026-12-29, `genre` in `game/ui/track_select/model.lua`).

## AI, camera, respawn, checkpoints

* The AI picks a route by chance = trait x value x chase x risk: aggressive and strong drivers take the High Road, confident jumpers the Frostfire Leap, drifters the Glacier Cut, risk takers who skip the leap the Lava Vent Bypass, more often when behind; no AI gets speed or grip it does not have. The real-engine expert profile (the legacy bot) takes all three routes every lap
  (3/0 each, lap 95.8 s), the normal and novice profiles stay on the main line. The 12-kart field of `foundation-smoke --difficulties legendary_set --laps 3` (the modern AI) finishes with no recovery and no reset, completes 6 or 7 shortcuts per driver in three laps (every one it entered: 6/6, 7/7), lands 3 or 4 jumps per driver (3/3, 4/4) and is hit by a hazard once in 36 driver laps (the second falling ice, one driver).
* The chase camera snaps within 30 m and follows jumps (`camera = {snap_distance = 30, jump_follow = 6}`); the Glacier Cut is the one place where walls and a roof come close to the camera: the tunnel is about 9 m wide at the height of the lens (4.9 m) and 8.7 m high.
* 23 gates (no gate inside a route window), 52 respawns (54 until F05-T11: the one at node 39 was too close to the practice zone of the icefalls, 53 until F05-T12: the one at node 195 would lie in the first cinder drift; around the bend 186 and 200 stay), 12 spawn slots. Recovery picks the latest respawn behind the kart in its gate interval and never grants checkpoint credit.

## Progression and challenges

`game/content/foundation/tracks.json`: challenges `frost_podium`, `high_roller` (High Road), `hellfire_leap` (150 fans), `glacier_runner` (Glacier Cut), `vent_reader` (Lava Vent Bypass), `clean_descent`, `frostfire_pace` (lap under 99 s); `pace_target` 99 s; `calibration`
(track length 2571.0 m, flying laps from the real-engine `lap-probe`: novice 108.5 s, normal 102.4 s, expert 95.8 s with High Road, Leap and Glacier Cut (94.5 s before the Glacier Cut had to be braked for, F05-T05), no hits or recoveries; route bots of 2026-10-12 High Road 100.8 s, Frostfire Leap 98.7 s, Glacier Cut 101.3 s; bands novice 101-117 s, normal 95-110 s, expert 88-102 s); `record_layout` 3 (old best times do not
compete with the new lap). `results.json` has the route bonuses `high_road_completion` (200), `hellfire_leap_completion` (250) `glacier_cut_completion` (200) and `lava_vent_bypass_completion` (200).

## Tests

`tests/frostfire_world.lua` (659: forks, hazards, route abuse, steel architecture, every route entered and completed by a bot that wants it, a bot lap), `tests/frostfire_circuit.lua` (2,477: sections, levels, High Road, Glacier Cut, the summit ramps and the Glacier Shelf Hop, recoveries, bot lap), `tests/frostfire_cuts.lua` (73: the Hellfire route structure, jump, speed, angle, credit, AI), `tests/frostfire_pit.lua` (78), `tests/test_frostfire_pitlane.py` (23: slots and thermal service),
`tests/frostfire_exploit.lua` (29), `FrostfireAuditTest` in `tests/test_collision_audit.py` (11: static audit, no mesh in a route, routes never cross the road), plus `tests/look.lua`, `tests/foundation.lua` and the shared suites. Real engine (Xvfb, software rendering): `smoke`, `lap-probe`, `cut-probe` (17 scenarios), `pit-probe` (11), `pit-gamepad-probe`, `collision-probe` (399 trials, 393 at boost speed), `foundation-smoke`, `audio-smoke`; the images in
`docs/handover-track-5/` and `docs/frostfire-rescue-pass/` are real-GPU captures.
