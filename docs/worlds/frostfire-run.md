# Frostfire Run (`frostfire_run`, Viking / Folk Metal, 140 BPM)

Registry id `frostfire_run` (display name **Frostfire Run**, difficulty 5, the finale of the first demo) · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/frostfire_run.py`
(plus `frostfire_run_cuts.py`, `frostfire_run_pit.py` and the `frostfire_run_dress_*.py` modules) · `record_layout` 2.

ICE MEETS FIRE: a mountain road at dusk, cold violet-blue on the west flank and in the snow, ember orange in the rift and the Maw. A lap of 2516 m over 27 m of height (steepest grade 8.8 %), 269 nodes,
22 gates, three alternative routes, a pit lane and two small jumps. The old track (1328 m, timber hump deck) was replaced in place; the handover with the evidence images is
[../handover-track-5.md](../handover-track-5.md), the concept map is `docs/handover-track-5/concept-map.jpg`, the generated plan `docs/handover-track-5/frostfire-plan.png`.

## Layout

| Section | Nodes | Length | What happens |
| --- | --- | ---: | --- |
| `start` FROSTFIRE GATE | 1-17 | 200 m | the grid and a 190 m start straight under the Frostfire Gate (left half frost, right half fire, the Frostfire emblem in the middle, FROST / FIRE lettering on both faces), banners, stands, bunting; the pit lane runs beside it |
| `fang` FROZEN FANG | 18-62 | 422 m | fast, wide: a long left sweep with the `fang_boost` pad (road rises 0 to 7 m), the frozen lake straight (`ice_lake` grip zone, ice plates beside the road), frozen waterfalls, rune posts, then the technical left hander |
| `split` SPLIT RUNE PASS | 63-97 | 293 m | the **LOW ROAD**, a 22 m wide bulge around the grand icefall (7 m falling to 4 m), and the **HIGH ROAD** ledge over its inside; route boards and rune monoliths at the fork, the High Road portal |
| `maw` DRAGON'S MAW | 98-112 | 152 m | the road runs through a giant dragon skull: bone ribs fade from frost-blue to ember-orange, dark rock, braziers, `ember_1/2` fire pads, then the Hellfire gate comes into view |
| `rift` INFERNO RIFT | 113-165 | 495 m | lava rivers, basalt, the 90 m run-up with the `leap_boost` pad and the rift loop (the main road bulges around the lava); the **HELLFIRE LEAP** crosses it on a chord |
| `collapse` FROSTFIRE COLLAPSE | 166-217 | 419 m | the climb to the glacier shelf (13 m, `ice_shelf` grip zone), glowing ice walls beside lava vents and steam; the **GLACIER CUT** through the crevasse; the NE corner climbs to the summit (27 m) |
| `valhalla` VALHALLA DESCENT | 218-259 | 420 m | the summit plateau with two small kickers (`valhalla_normal`, `valhalla_risk`), the whole landscape below, then the great descent: sweepers, height changes, banners, fire braziers and crowds on plinths, the gate visible far ahead; no second leap |
| `pit` | 260-269 | 116 m | the final straight to the line (pit lane entry at node 260, `final_boost` pad) |

Height: 0 m (grid) · 7 m (Fang) · 4 m (Split Low Road, Maw, Rift 4 to 6 m) · 13 m (glacier shelf) · 27 m (summit) · the descent back to 0 m. Node step 6 m on straights and arcs, coarser (up to about 15 m) on the large arcs
and long straights: curves cost one collision box per node, so the lap stays under the 1400 collider budget (1039 colliders, validator ok). All dressing is placed in metres from node marks, never in node counts.

## Shortcuts (three routes, one per trait)

All three are data-driven routes (`frostfire_run_cuts.py` describes each once, the dressing reads the same numbers). None grants checkpoint credit; each has a `confirm_gate` so an incidental pass does not count.

* **HIGH ROAD** (`high_road`, kind `bridge`, 8 m wide, 187 m long, `ai_trait` risk_tolerance): a narrow timber-and-ice ledge on trestles over the inside of the Low Road's bulge. It climbs to about 10 m above the road, kinks left and right,
  and is back at the road level 40 m before the merge, from where it lies flush over the road's inner edge (a deck that is still above the road where the two overlap in plan view would be a ceiling for the Low Road's inside lane). No walls, so a mistake is
  a fall. A clean drive is about 1.7 s faster than the Low Road (pure-Lua harness and the real-engine route bot agree to 0.01 s) for the risk; groove bonus 20. The Low Road is the wide, safe, longer line. Both are real racing lines and merge cleanly at `split_exit`.
* **HELLFIRE LEAP** (`hellfire_leap`, kind `bridge` with a route ramp, 9 m wide, 152 m chord, `ai_trait` jump_confidence, `ai_min_speed` 21.5): from the fork a straight run (the whole deck is at the road level and spans the rift on piers), a 7 m wide ramp
  (`leap_kicker`, 2.6 m high, impulse 10.5) with torches, a 32 m gap over the lava and a 42 m landing platform that runs flush into the road (long enough for a boosted jump). The ramp is in sight from the fork. A kart needs about 21.5 m/s at the lip;
  below that it falls into the rift and the shared recovery puts it back. Real engine: 22.5 m/s completes, 18 m/s drops into the rift, wrong angles fail. Groove bonus 26.
* **GLACIER CUT** (`glacier_cut`, kind `corridor`, 6 m wide, 118 m long at the shelf level, `ai_trait` drift_skill): the technical shortcut straight through the crevasse instead of around the glacier's loop: a flared mouth, four kinks (about 2 m, 23 degrees) between ice
  walls, a hard exit. Precision and a racing line, not a second jump; about 1.4 s faster when driven cleanly, a hard wall hit costs half the speed and forfeits the cut (`wall_penalty`). Groove bonus 18.

**Falling costs time.** After a missed jump or a fall from the High Road the recovery puts the kart near the *fork*, not into the middle of the bulge it skipped: `respawn_avoid` keeps interval recovery points out of the second half of both bulges and
`high_mid` / `leap_mid` sit at the start of them. The real-engine `cut-probe` measures a deliberate fall at 5.5 to 9.7 s slower than the safe loop, a clean jump 4.0 s faster.

## Jumps (Valhalla kickers)

`valhalla_normal` (offset -5.5, 9 m wide, 1.4 m high, impulse 7.0) is the safe line, `valhalla_risk` (offset +6.0, 5 m wide, 2.6 m high, impulse 9.6) the narrow high one, both on the flat summit plateau with the landing zones
`valhalla_normal_landing` (clean, no boost) and `valhalla_risk_landing` (perfect, boost 8 for 1 s). The Hellfire Leap is the only big jump of the lap.

## Pit lane

`frostfire_run_pit.py` plus the shared `pit_data.build`: entry at node 260 (116 m before the line), a one-way lane of 305 m with twelve bays, entry and exit gantries with lit text (amber / green), numbered bay signs 1-12, walls, lamps, crew, a flared exit
that merges at node 14; lane spans on the gates it crosses (22, 1, 2) so crossing the lane credits them exactly once, the AI pit line for later pit logic, `respawns` inside the lane. No pit-stop gameplay (later hooks only). The lane loses
7.3 s against the racing line over the same gates. `tests/frostfire_pit.lua` (78 assertions) and `tests/frostfire_exploit.lua` (29) cover the geometry and the anti-exploit rules; the real engine runs `pit-probe` (11 scenarios, including the
four-kart AI convoy and the last-corner barrier) and `pit-gamepad-probe` (analog steering through the lane).

## Art and look

* **Mood**: dusk, cold violet-blue with an aurora over the frozen north-west and the glow of the volcanoes in the south-east. The road is a lit slate with an icy sheen (`road_color` `[.19,.21,.27]`, sheen .9), never a black area; the hemisphere is blue from above and
  ember-orange from below, shadows are blue, the bloom (`.82 / .09`) picks up cyan ice and orange fire alike. The `look` table is in `game/worlds/metal/frostfire_run/overlay.lua`; practical light pools (gate, braziers, the Maw, the Hellfire gate, the glacier gate, lava, crystals, torches, rune posts, pit
  gantries, stands) are rules keyed by GLB path, at most six shaded at once.
* **Landmarks**: the Frostfire Gate (the first thing and the last), the grand icefall of the Split Rune Pass, the Dragon's Maw skull with its rib arches, the Hellfire gate with the rift and the lava below, the glowing Glacier gate, the hall of Valhalla on its mesa with the stranded longship,
  and the far ring of peaks, volcanoes and watch towers. 1021 dressing placements (about 325 more were skipped where the clearance rule found no room), 59 life entries, 23 chunks.
* **Kit**: 127 original CC0 modules (`ff-*`, 71,434 triangles in total) modelled interactively through the Blender MCP in the live session, documented with sizes in `assets/blender/metal/README.md` and registered in `assets/licenses/registry.json`; no generator scripts, no third-party geometry.
  The surface alpha codes follow the other tracks (0 emissive, .5 metal, .75 paint, 1 matte). The old Frostfire kit (8 GLBs and `.blend` masters), the old chunks and the old `frostfire-night` sky were removed.
* **Sky**: the generated `frostfire-dual` cubemap (`tools/render_audit/skyboxes.py frostfire_dual`): blue aurora to the north-west, a fire glow over the volcanoes to the south-east.
* **Weather**: soft snow around the kart (`environment.weather = {snow = 1.0}`, `game/core/environment/fx.lua` generalised from the rain; the quality tier decides how many emitters run, PERFORMANCE has none), embers, smoke and steam from the particle files with colour curves.
* **Crowds** only where something happens: the gate, the pit lane, the Maw approach, the rim of the rift, the descent plinths.

## Final polish (2026-10-12)

[../final-track-polish.md](../final-track-polish.md). Layout, gates, the three routes, the Valhalla kickers, the pit lane and pace are untouched (the AI got one shared corridor fix, see the polish doc). Added: **animated clansfolk terraces** (fur collars, horned helmets, beards,
axes and shields) on rock plinths where the road is raised (the start, the fork, the Maw approach, both ends of the Hellfire Leap, the Glacier gate, the summit, the descent), **pennants** on timber poles that sweep in the wind,
**road wear** (tyre marks, patches, stains, cracks, dirt and gravel; none on the ice plates), collision for the High Road portal legs. Props that stood on the asphalt moved: the High Road merge portal is 30 m further back, where its legs
are clear of the Low Road; the crystals at the Glacier Cut mouths stand beside the mouth instead of in it.

## Audio

`game/content/audio/worlds/frostfire_run.json`: eight zones keyed by the section ids (`pit start fang split maw rift collapse valhalla`), wind layers (high and gust) over everything, thirteen emitters (cavern drone in the Maw, fire crackle at braziers and lava, steam, wind gusts, distant and stage crowds), accents per section and a Hellfire Leap route cue. Music: Mureka
`mureka.metal.frostfire_run`, 140 BPM, section energy in the overlay.

## AI, camera, respawn, checkpoints

* The AI picks a route by chance = trait x value x chase x risk: aggressive and strong drivers take the High Road, confident jumpers the Hellfire Leap, drifters the Glacier Cut, more often when behind; no AI gets speed or grip it does not have. The real-engine expert profile takes all three routes every lap
  (3/0 each), the normal and novice profiles stay on the main line.
* The chase camera snaps within 30 m and follows jumps (`camera = {snap_distance = 30, jump_follow = 6}`); the Glacier corridor is the one place where the walls come close to the camera (the kart stays visible).
* 22 gates (no gate inside a route window), 54 respawns, 12 spawn slots. Recovery picks the latest respawn behind the kart in its gate interval and never grants checkpoint credit.

## Progression and challenges

`game/content/foundation/tracks.json`: challenges `frost_podium`, `high_roller` (High Road), `hellfire_leap` (150 fans), `glacier_runner` (Glacier Cut), `clean_descent`, `frostfire_pace` (lap under 96 s); `pace_target` 96 s; `calibration`
(track length 2516.4 m, flying laps from the real-engine `lap-probe`: novice 106.0 s, normal 99.8 s, expert 91.4 s, no hits or recoveries; route bots High Road 98.1 s, Hellfire Leap 96.0 s, Glacier Cut 98.4 s; bands novice 98-114 s, normal 92-107 s, expert 85-99 s); `record_layout` 2 (old best times do not
compete with the new lap). `results.json` has the route bonuses `high_road_completion` (200), `hellfire_leap_completion` (250) and `glacier_cut_completion` (200).

## Tests

`tests/frostfire_circuit.lua` (201: sections, levels, High Road, Glacier Cut, Valhalla kickers, recoveries, bot lap), `tests/frostfire_cuts.lua` (72: the Hellfire route structure, jump, speed, angle, credit, AI), `tests/frostfire_pit.lua` (78),
`tests/frostfire_exploit.lua` (29), plus `tests/look.lua`, `tests/foundation.lua` and the shared suites. Real engine (Xvfb, software rendering): `smoke`, `lap-probe`, `cut-probe` (17 scenarios), `pit-probe` (11), `pit-gamepad-probe`, `audio-smoke`; the images in
`docs/handover-track-5/` are real-GPU captures.
