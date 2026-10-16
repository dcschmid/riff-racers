# Frostfire Run: master rescue, redesign, validation and polish pass (2026-10-14 / 15)

Track 5 (`frostfire_run`, the finale of the first demo) was **rebuilt in the places where the audit found structure that did not hold**, and kept where it held. The brief asked for the track to be driven, not read: the barrier and the raised road were audited statically and with the real Bullet scene, the forks were
driven by bots and by captures on the real GPU, and every claim below was measured after the change. Defold is 1.14.0 throughout (`./tools/defold` and the Defold MCP, `version: "1.14.0"`); every engine run was silent (`ALSOFT_DRIVERS=null`).
"The track decides the technique": nothing was added that the track did not need (no cubemap render target, no new shader; see section 12).

Principles that were followed: the fork is a lane of the road that peels off (never a second road laid over the first); a prop is never in the way of a route; a deck that lies over the road is level with it; a hazard is announced, fair and
on the beat; a measurement beats a guess. Evidence images are in [frostfire-rescue-pass/](frostfire-rescue-pass/).

## 1. Problems found (audit, before any change)

| Found | How | Where |
| --- | --- | --- |
| **80 barrier gaps (up to 2.0 m), 184 nodes with holes in the raised road, 84 solid props without a collider** | static audit `tools/asset_import/collision_audit.py` on the old data | the bends of the Fang, the Collapse and the descent; steel ramps; pit apron props |
| **11 of 24 opening trials drove off the road**: the kart ended 1-2 m below the deck at the mouths of the High Road, the Hellfire Leap and the Glacier Cut | destructive real-engine collision probe | the pocket between the end of the main barrier and the side wall of a corridor or the narrow deck |
| **The forks were a second road laid over the middle of the first**: a dark patch with a painted arrow, a deck that started on the road centre line | captures from the road and from the deck | the three forks |
| **The Hellfire ramp was a coloured wedge on an empty rift**; the landing had no counterpart | captures | the Leap |
| The expert bot of the lap probe **never took the Hellfire Leap** (it latched the route, dropped it in the same tick because the mouth was beside it) | `tests/lap_harness` and the real-engine lap probe | `game/core/ai/driver.lua` |
| **No hazard at all** on a 2.5 km lap | design review against the brief | the whole lap |
| Black masses in the fire half (basalt and obsidian bodies against the dusk), hard-edged blue rectangles on the Collapse climb (the ice shelf's frost patch) | captures | the Rift, the Collapse |
| The pit lane was 22 m wide with a 4 m flare and empty bays | captures, `pit-probe` | the pit straight |
| Nothing far away moved except the snow | captures | the background |
| The finale had no gate | captures | the Valhalla Descent |

Found **in this pass** (the audit of the first redesign): section 3, "The forks start on the wrong side".

## 2. Graphical glitches fixed

| Glitch | Cause | Fix |
| --- | --- | --- |
| Deck pieces and corridor floors shared a plane with the asphalt (z-fighting at the mouths and merges) | the deck lay exactly at the road height | opt-in `palette.deck_lift` = 2.5 cm for every piece that overlaps the road (`circuit_masonry.gallery`, `steel_corridor_floor`); and the **flush rows** of the High Road take the height of the road under them (section 5) |
| A **flight of steps** along the flared pit mouth and the barrier terminals | one straight piece per segment at its start extent | opt-in `pit_edge_smooth`: each edge piece runs from the edge point of its start to the edge point of its end |
| Rungs on the High Road's climb read as a ladder | the stone gallery's stair nosings every 1.5 m | opt-out `palette.deck_nosing = False` (the climb is a plain plate) |
| Masonry piers and trestles under a deck that lies on the road | `gallery()` stood a pier under every piece above 1.5 m | piers skip the footprint of the asphalt (opt-in), trestles skip deck pieces on the road |
| The frost patches of the ice shelf were hard blue rectangles | the patch drew its own colour with a hard edge | opt-in `frost_blend`: the width is constant, only the colour fades in from the colour of the road |
| Black masses of basalt and obsidian | vertex colours near black against a dark sky | the darkest vertices lifted by (0.040, 0.036, 0.058) times their darkness on 11 modules; the `ff-iceglow-wall-*` plates inset to 52 % |
| **A lava fall (a 17 m basalt body) beside the Hellfire deck, a peak's flank in the High Road, two crystals and an ice slab inside the Glacier corridor** | the props were placed relative to the main road and stood beside the old lanes | the audit `route_intruders` (every vertex of every landmark against the kart volume of every deck) now runs at the end of the dressing and drops what reaches in; pinned by a test (section 14) |
| Snow banks stood across the barrier openings and on tapering road | the bank rule did not know the openings | banks are skipped near an opening (4 nodes), within 36 m of a route and where the road width changes |
| Landing lights reached 0.35 m into the 9 m landing deck | lamp head 1.3 m wide at 5.0 m | 5.5 m |

## 3. Geometry redesign

**The forks start in the lane on the OUTSIDE of the bend they cut off.** The first redesign gave every route a lane (the road widens to 32 / 28 / 24 m before the fork, a painted lane, striped barrier terminals and a bolted threshold plate) but got
the **side wrong on all three**: the High Road started in the lane toward which the Low Road bulges and so had to cross the whole Low Road to leave it (a deck 0.9 to 1.8 m above the asphalt across the Low Road: a ceiling), and the Hellfire Leap and the Glacier Cut started on the
inside of their bends, so the painted lane crossed the road's centre line and its lane marks (found in the captures: the yellow dashes cross the white). The lanes are now **+8 (High Road), -8 (Hellfire Leap), -7 (Glacier Cut)** from the road's centre line, the side the
straight line leaves the road toward; the route boards (`HIGH ROAD` on one side, `LOW ROAD` on the other) already stood on those sides. Pinned by `tests/frostfire_world.lua` (lane side and width), `FrostfireAuditTest.test_routes_start_on_the_outside_and_never_cross_the_road`
(a deck that lies on the road never changes side of its centre line and is level with it within 45 cm) and the audit script of the pass (zero crossings, zero mismatches).

| Piece | Before | After |
| --- | --- | --- |
| Lap | 269 nodes, 2516 m, grid 22 m wide throughout | **344 nodes, 2571 m**; the road widens before each fork (32 / 28 / 24 m) and narrows after each merge; the last corner opens into a 30 m pit straight |
| Fork markings | dark patch, arrow | painted lane that splits off, bolted threshold plate, striped terminals, route boards 56 m ahead, rune monoliths at the fork, a portal |
| Merges | the deck ended abruptly on the road | each route merges **in parallel** in the same lane it left from (High Road: the deck runs flush over the inner lane for 46 m; Leap: 42 m landing platform flush with the road; Glacier: the exit lane) |
| Pit straight | 22 m, flare 4 m | **30 m**, flare 9.5 m tapering to 4.9 m over eight nodes |
| Valhalla Descent | no gate | two **arches** (`ff-valhalla-arch`, 42.6 m wide, x1.3) over the descent with a collision box per tower |

## 4. Collision and physics-debug findings

| What | Result |
| --- | --- |
| Static audit (barrier gaps over 0.6 m / holes in the raised road / ghost solids) | 80 / 184 / 84 -> **0 / 0 / 0**: opt-in corner mitre (`corner_miter`), 17 mouth seals and connectors (`track_mouths`), solid pit-wall noses, whitelist for the thin props; 1146 of 1400 colliders |
| Route-volume audit (new, `route_intruders`) | 7 intruders found after the lane change (lava fall, peak, slab, two crystals, three landing lights) -> **0** |
| Real-engine collision probe (365 trials: wall, prop, body, jump, opening) | **PASS 399 of 399** (275 wall, 52 prop, 4 body, 24 opening, 44 jump trials; on the old data **11 of 24 opening trials** ended below the road) |
| The same at boost speed (`--boost`) | **PASS 393 of 393** (38 jump trials at boost speed); 8 wall trials crossed the infinite plane of one wall piece on the outside of a bend or at the end of a pit-wall run and ended on the track, listed by the probe (`wall_a_60 wall_a_66 wall_a_95 wall_a_202 wall_b_143 wall_b_211 corridor_0 pit_38`), the same kind of note as on the other tracks |
| Physics debug (`racing.physics_debug=1`) | 18 chase and top-down captures with the engine's own debug draw (`graphics.max_debug_vertices=1000000`, the default 10,000 vertices ends after the first 40 m of road; stock OpenGL 1.14.0 engine, started by hand, toggled through the engine service): the three forks, both ends of every deck, the Leap ramp and landing, the Glacier corridor, the pit mouth, straight and exit, the three hazards, the Maw. The road slabs coincide with the road, the barrier boxes with the barrier, the deck slabs (0.24 m, the deck's width) with the decks, the two box towers of every arch with its towers, the ramp box with the ramp plank; **no box stands where nothing is drawn**, and the unsolid parts (lamps, posts, trestles, banners, signs, the crew) have none. The old tree, same view: the High Road deck started on the road's centre line ([phys_before_high_fork.jpg](frostfire-rescue-pass/phys_before_high_fork.jpg) against [phys_q01_high_fork.jpg](frostfire-rescue-pass/phys_q01_high_fork.jpg)). Beyond the pictures, the boxes of the High Road were driven: a `cut-probe` kart aimed 0.5 rad off the deck from its middle falls off in 4.7 s and is recovered (nothing invisible catches it), and a kart started 9 m beside the route line is held by the main barrier (one wall contact, then it completes the route) |

## 5. High Road and Low Road

The Low Road is the main line: a 22 m wide bulge around the grand icefall (7 m falling to 4 m). The **High Road** is a narrow (8 m), exposed, faster deck over the inside of that bulge. What changed:

* the lane is on the left side (+8): the deck peels off the road, never crosses it;
* the **head** runs on the road level (flush rows every 4 m take the *road's own* height, which differs from the end-point blend by up to 0.3 m) while the road's edge turns away, the climb starts at s = 30 m, crests 9.6 m over the blend at s = 78 m (8.3 m over the fork), kinks left and right
  and comes down at 17-19 %, the same grades as before (the steepest route segment is 19.2 %, the test limit 20 %);
* the **tail** is flush with the road from s = 136 m and runs parallel into the merge in the inner lane (46 m); a kart on the Low Road never runs under a deck;
* the audit script's numbers: 83 m of deck over the road, centre always on the + side, height mismatch over the road at most 0.16 m at two samples of the edge strip;
* a trestle only where the deck is off the road, a pier never on the asphalt, lantern posts only where they stand clear of it.

Time: a clean High Road lap is about 1.5 s faster than the Low Road (Lua harness: 102.0 s against 103.4 s; real engine: `lap-probe` route bot 100.80 s against the normal bot's 102.35 s, 3 of 3 laps), for the risk of a fall (no walls on the deck).

## 6. Hellfire Leap

The Leap is the remains of a destroyed stone bridge: the take-off abutment (`ff-leap-takeoff`: stepped masonry, a broken arch rib, torn timber beams, the parapet fragments) stands under the 2.6 m ramp, its counterpart (`ff-leap-landing`) at the far end of the 32 m gap, and the 42 m
landing platform is flat, wide (9 m), flush with the road and long enough for a boosted jump. The ramp has no generated body (`body=False`; the audit knows it). Lights stand beside the landing deck, torches on the abutment. The lane is -8 (outside of the left-bending loop), the mouth 16 m long, the gate at 14 m.
Real engine: a kart needs about 21.5 m/s at the lip; the `cut-probe` passes all 17 scenarios: 22.6 m/s at the lip completes, 18.2 m/s falls short of the platform, 10 m/s drops into the rift and is recovered, a clean jump is 3.3 s faster than the safe loop (8.07 s against 11.35 s), a deliberate fall loses 7.2 to 11.3 s.

## 7. Glacier Cut

A 6 m corridor straight through the crevasse (kind `corridor`, five kinks of about 2 m between ice walls) from the outside lane (-7) of the shelf road, which widens to 24 m before it. The crystals and the ice slab that stood in its path are gone (section 2); the iceglow walls are inset ice with fire behind
them; the exit merges in parallel. About 1.0 s faster than the loop for a clean drive.

## 8. Pit lane

30 m wide with the flared mouth (9.5 m tapering to 4.9 m), a smooth orange edge, filled bays (tool cart, tyres, timing board in the shared kit), lit bay interiors, gantries with lit text, walls, crew. The probes: `pit-probe` 11 of 11 pass (lane, lane_slow, noisy, main, late, reverse, pocket, garage, corner, convoy, recover; the lane loses 8.48 s against the racing line, rule 3 to 14 s; the four-kart AI convoy arrives 4 of 4 with no recovery); `pit-gamepad-probe` passes (analog steering through the lane, 16.6 s in the lane, no wall contact).
The lane is 8.5 s slower than the racing line over the same gates (17.15 s against 8.67 s; the rule is 3 to 14 s). **Found and fixed in the probe fixture**: the `corner` trial (a kart that runs straight on out of the last corner must be held by the barrier) started 4 nodes
inside a closing arc that is now nearly straight and 30 m wide, so no wall was ever reached, and on raised nodes it started the kart at ground height; it now starts where a straight-on kart reaches the barrier within the trial's five seconds and at the node's own height.

## 9. Hazards (new: three spots, six hazards, 140 BPM grid)

| Hazard | Where | Telegraph | Live | Free road |
| --- | --- | --- | --- | --- |
| **Falling ice** (`press`, solid) x2 | Frozen Fang, the bend after the frozen lake, inside of the bend, half a cycle apart | blue beacon blinks, snow falls, a pale patch grows on the road (1.7 s) | the cluster drops, lies one second, crumbles | 8 m beside the wall only |
| **Lava vents** (`burst`, flame) x2 | Inferno Rift run-up, one on each side | fissure plate glows, embers, beacon (1.3 s) | a column of fire for about a second: -15 % speed, 3 m/s toward the middle | at least 4.4 m |
| **Steam vents** (`burst`, steam) x2 | Frostfire Collapse climb, outside of the bend | orange and cyan slots, beacon (1.3 s) | a column of steam: -15 % speed, kick toward the middle | at least 4.4 m |

The timing, footprint and the AI's dodging are the shared gimmicks (`game/core/track/gimmicks.lua`; validator rules: telegraph at least 1.0 s, free lane at least 4.4 m, 1.2 s quiet, live 0.6-2.0 s). No hazard is on a gate, a respawn or inside a route window (tests). Painted footprints come from
`circuit_masonry.hazard_marks`. Hazard hits in the 12-kart AI field: 1 hit in 36 driver laps (`ice_fall_2`, one driver, once), 0 recoveries, 0 resets.

## 10. Background activity

Dragon's Maw: two cat **eyes pulse** (6 s), the **nostrils breathe fire** (an 11 s cycle) and smoke; **two avalanches** roll down far snow peaks every half minute (visual only); the biggest **volcanoes send up a plume**; the **crowds cheer** as the kart passes (55 m radius) and pennants sweep in the wind;
the sparks of the torches, the lava falls and the steam are existing life rules. All of it is 100 m or more from the road. Life entries 128, chunks 24, fixed 98: 250 of the 256 model components of the race collection.

## 11. AI

* the **legacy bot** (lap probe, lap harness) drops a route when it is farther than the mouth is wide from the route's polyline; with the lanes beside the road centre line it dropped the route in the same tick (Leap) and, after the lane change, **never entered the High Road** because the route's lane was 9.3 m from the
  bot's racing line (8.75 m allowed). The first tolerance now includes the lane's offset (`driver.lua`): a bot that wants only one route enters and completes it (pinned for all three routes in `tests/frostfire_world.lua`);
* the **modern AI** (races) picks a route by chance (trait x value x chase x risk), dodges the hazards on the beat and takes the routes without any extra speed or grip; the 12-kart field of `foundation-smoke --difficulties legendary_set --laps 3` finishes with **0 recoveries and 0 resets**, every driver completes every shortcut it entered (6/6, 7/7 in three laps), jumps 3/3 and 4/4, laps 91.9 to 97.5 s, **no teleport**;
* respawns: 54, interval recovery points stay out of the second half of the bulges and out of every hazard footprint; recovery never grants checkpoint credit.

## 12. Performance

Measured, not guessed (the engine's own profiler on the live OpenGL race, stock 1.14.0 engine, HIGH, 1080p, [profiler-opengl-fork.jpg](frostfire-rescue-pass/profiler-opengl-fork.jpg); frame times with `tools/render_audit/benchmark.py`).

| What | Before -> after |
| --- | --- |
| Triangles of the baked chunks | 496,823 -> 554,080 (+11.5 %: the widened roads and pit straight, the destroyed bridge, the hazards' hardware, the arches, the eleven new modules) |
| Colliders of the generated scene (budget 1400) | 1039 -> 1169; the live scene holds 1150 Bullet objects |
| Life entries / model components of the race collection (budget 256) | 59 -> 128 / 180 -> 250 (life 128 + 24 chunks + 98 fixed) |
| Draw calls, profiler, kart standing still at 4 places | grid 61, fork 177, rift 128, finale descent 105, pit 91 (the Split fork is the heaviest place: three routes, two crowds and the grand icefall in one view); 201 model components and 7 scripts in every view, 1,537 game objects at the grid |
| Frame time, AMD Radeon 780M, 1920 x 1080, HIGH, dynamic resolution off, 10 s at 20 m/s from the node, silent, old tree = HEAD in an isolated archive built the same way (`--output build/qa-head`), runs interleaved, median of three idle repetitions | **Vulkan** fork 7.79 -> 8.60 ms, rift 8.59 -> 8.76, descent 8.07 -> 8.13; **OpenGL** fork 5.77 -> 6.36, rift 6.24 -> 6.27, descent 5.59 -> 5.94 (the spots are the same places of the old and the new lap; p95 within 0.8 ms). **+0.0 to +0.8 ms, 114 to 168 fps everywhere**; the single runs of the same tree spread by 1 to 2 ms (the iGPU drifts), the first two repetitions on a cold GPU were 2x slower for old and new alike and are not used |

No guessing about the cost of the new life: the hazards, the eyes, the avalanche and the plumes are life entries and show as nothing in the profiler (the `anim` row of `Update` reads 0.002 ms at the grid with 41 component animations running; what the frame costs is the render list: `DrawRenderList` is 12 ms of the 17 ms step at the grid, in a 3072 x 1776 window on this desktop, with the profiler's own overlay drawn, so the absolute values are not comparable with the 1080p benchmark below). Cubemap reflections and new shaders were **not** used: the road already carries a sheen in the shared shader and a reflection of the dusk sky on a matte slate would show nothing; "the track decides the technique".

## 13. OpenGL and Vulkan

Both graphics paths ran a complete three-lap autoplay race of five karts on the real GPU of this machine with the wrapper's `smoke --display real --track frostfire_run`: **OpenGL** (`ADAPTER_FAMILY_OPENGL`, AMD Radeon 780M radeonsi) `RUNTIME PASS`, and **Vulkan** (the project's own 1.14.0 engine, `--backend vulkan`, AMD Radeon 780M RADV, confirmed by the benchmark logs) `RUNTIME PASS`; the captures of the forks, the Leap, the Glacier Cut, the hazards and the arches were taken on the Vulkan engine (`capture.py --real`), the physics debug, the profiler and the OpenGL frame times with the stock engine of the Defold MCP (`defold_build {archive: true, version: "1.14.0"}`, the engine started by hand with `ALSOFT_DRIVERS=null`, `toggle_physics_debug` / `toggle_profile` through the engine service on port 8001; never next to a build of the wrapper, the MCP screenshot was not used). The Xvfb probes (`smoke`, `lap-probe`, `cut-probe`, `pit-probe`, `collision-probe`, `foundation-smoke`) run the software rasteriser and are not a GPU measurement. Nothing differs between the two backends in what this pass added; the physics debug draw needs `graphics.max_debug_vertices=1000000` on a whole track (the default of 10,000 stops after 40 m of road).

## 14. Tests

* `tests/frostfire_world.lua` (659 assertions): forks (width, lane side, widening), hazards (fairness, beat grid, gates, respawns), route abuse (backwards, wrong gate, left across the edge), steel architecture, **every route entered and completed by a bot that wants it**, a bot lap;
* `FrostfireAuditTest` (11): static audit, route-volume audit (and its mutation check), routes never cross the road and are level with it, fairness gate, budgets;
* `frostfire_circuit` (217), `frostfire_cuts` (73), `frostfire_pit` (78), `frostfire_exploit` (29), `look`, `foundation`;
* real engine: `smoke --track frostfire_run` (Xvfb, real display Vulkan and OpenGL) pass, `lap-probe` (novice 108.45, normal 102.35, expert 94.51 s with `hellfire_leap=3/0 glacier_cut=3/0 high_road=3/0`, route bots high_road 100.80, hellfire_leap 98.68, glacier_cut 101.34 s, 0 hits, 0 recoveries), `cut-probe` 17 of 17, `pit-probe` 11 of 11, `pit-gamepad-probe` pass, `collision-probe` 399 of 399 and `--boost` 393 of 393, `foundation-smoke --difficulties legendary_set --laps 3` (12 karts) pass, `audio-smoke` pass, `input-smoke` pass, `smoke` on Iron Chorus, Razorline Riot, Thunderforge and the Cathedral pass (their manifests were rebaked after the shared builder edit, their GLBs are byte-identical), **`./tools/validate` pass** (313 Lua files, 214 Python tests). The wrapper's `defold build` was run after every regeneration..

## 15. Remaining issues (only real ones)

* **Human feel is unmeasured**: every drive here is a scripted bot or a capture; a keyboard and a gamepad playtest of the three forks, the Leap's 12 m ramp and the Glacier corridor is the next honest step.
* **The Split fork is the heaviest view** (177 draw calls, +0.6 to +0.8 ms against the old tree on the APU). Inside the noise and far above 100 fps, but if a low tier ever needs headroom, thin the `c05`-`c07` chunks or the two crowds there first.
* **Boost-speed collision notes**: 8 of 275 wall trials cross the infinite plane of one wall piece on the outside of a bend or at the end of a pit-wall run and end on the track (the probe lists them; the other tracks have the same kind of note).
* **Leads for the other tracks, not changed here**: `collision_audit.py <track>` now lists meshes that reach into a shortcut; most are gates and trusses that stand astride their route on purpose, `speaker-tower-giant-b` in the Iron Chorus Amp Cut and `tf-forge-wall-a` in the Thunderforge Furnace Cut are worth a look.
* The avalanche is visual only (no snow on the road, by design); the High Road has no walls (a fall is a recovery that costs 5 to 9 s, by design).

## 16. Follow-up (2026-10-15, evening): the items the first report called open

The report above listed seven things that the brief asked for and the pass had not done or had only half done. They were done next; everything was baked, built and driven again (the whole probe battery of section 14 on the final data, see "What the follow-up measured").

| Open item | What was done |
| --- | --- |
| **No short low-grip ice section** | The third frost zone **`ice_glaze`** on the Valhalla Descent, where the second and the third sweeper meet (nodes 298-300, **30 m**, 15 m wide on a 22 m road, grip .72, steering x1.12, the same numbers as the lake and the shelf): meltwater from the summit freezes across the S. The two lanes beside it (3.5 m) keep their grip, the patch is painted in (`frost_blend`), two crystal clusters and two ice slabs stand at its mouth, no recovery point and no hazard lies on it, nothing lies inside a shortcut window. It is a gentle slick, not a trap: the bots' lap times did not change by a hundredth (the descent is a sweeper at the speed of the grip), the field of 12 drove it with 0 respawns. `tests/frostfire_world.lua` pins length, lanes, position and the recovery points (659 assertions now) |
| **Background life only half** | Added: **swinging chain bowls** (new module `ff-chain-bowl`: 13 iron links, a bridle and a fire bowl, origin at the pivot, hung from the lintels of the first three Valhalla arches, a `sweep` of 0.2 rad about z, a period of 5 s: moving chains in a Viking key instead of gears), a **mist** at the foot of the grand icefall of the Split and at the second frozen waterfall of the Fang (two plumes of the white `smoke` effect; **not confirmed in a capture**: the views I took of the icefalls did not frame the plumes, the data and the fx rule are checked, the look is not), the braziers of the hall now **burn in a wave on the beat** (140 BPM). The volcano plumes and the two avalanches were already there; **snow plumes off the peaks were not built** (the fx range of 110 m would never play them) and moving gears do not belong to this world |
| **The finale was modest** | **Three** arches (112 m pitch, the 4th would not fit the widening last corner) whose brazier flames **pulse on the beat in a chase**, a quarter of a cycle from gate to gate, so a wave of fire runs down the descent toward the line (it costs no component: the flames are the same entries, now with a `pulse`); the three chain bowls swing under the lintels; the hall's four braziers run the same wave. Hall sparks 7 -> 3 and the pennants of the descent 66 -> 84 m pitch paid for it: **250 of 256 model components** |
| **Abuse tests: terrain shortcuts and side ramps** | `collision_probe.py --abuse` (shared tool, all five tracks): **side launches** (every ramp that is not a route's, at 10, 20 and 30 degrees off its line to either side, at a normal and a boost speed, unsteered; the kart may leave the track only if the shared recovery puts it back, it must end no further along the lap than the metres it drove or flew, and it must not be credited more gates than lie on its path) and **wallout** trials (the barrier from the OUTSIDE where the road is at ground level: a kart that is outside after a jump must not get in). Frostfire: **24 of 24 launches and 13 of 13 wallout trials pass**, at both speeds; 15 of the 24 took the ramp, 4 left the plateau and fell 27 m and were recovered, none gained a metre. **Terrain**: the barrier is continuous (275 wall trials, 36 m/s at 60 degrees), the only openings are the shortcut mouths (24 opening trials, sealed) and a kart on the terrain under an elevated road is recovered after 1.2 s (`fell below road`, measured by the `cut-probe` falls: 7 to 11 s lost); the Lua suites pin backwards, wrong gate and across the edge |
| **Only one AI race** | `foundation-smoke --laps 3` on the final data for **all five difficulties** (5, 6, 8, 10 and 12 karts): all pass, **0 respawns**, 0 hits in three of them, 1 hit (falling ice) in two; the one reverse manoeuvre of an AI in the 12-kart field (7 contacts) is the AI's own, not a recovery |
| **Other tracks only smoked** | Lap, cut, pit and collision probes (the last with the new `--abuse` trials) were run on all four: see "What the follow-up measured" |

### What the follow-up measured

All on the final data (`./tools/defold build` after the last bake, Xvfb engine runs one after the other, silent):

| Probe | Frostfire Run |
| --- | --- |
| `smoke` | pass on the final data (Xvfb); the real-display Vulkan and OpenGL smokes of the first report were not repeated after the follow-up's changes |
| `collision-probe --abuse` | **PASS 439 of 439** (275 wall, 55 prop, 24 opening, 44 jump, **24 launch, 13 wallout**) |
| `collision-probe --boost --abuse` | **PASS 433 of 433**, the 8 known plane-crossing notes of the bends, 4 launches left the plateau and were recovered |
| `cut-probe` / `pit-probe` / `pit-gamepad-probe` | 17 of 17 / 11 of 11 / pass |
| `lap-probe` | novice 108.45, normal 102.35, expert 94.51 s (all three routes 3/0), route bots high_road 100.80, hellfire_leap 98.68, glacier_cut 101.34 s, 0 hits, 0 recoveries: **to the hundredth the numbers of the calibration** (the glaze and the finale change no lap time) |
| `foundation-smoke --laps 3`, five difficulties | warm_up (5 karts), opening_act (6), headliner (8), encore (10), legendary_set (12): **all PASS**, 0 respawns, hazard hits 0 / 0 / 0 / 1 / 1 |
| Lua suites | `frostfire_world` 659, `frostfire_circuit` 217, `frostfire_cuts` 73, `frostfire_pit` 78, `frostfire_exploit` 29 |

The same battery on the other four tracks (they were rebaked in the first report, their GLBs are unchanged; the abuse trials are new for them too):

| Track | `lap-probe` novice / normal / expert | `cut-probe` | `pit-probe` | `collision-probe --abuse` |
| --- | --- | --- | --- | --- |
| Iron Chorus | 86.29 / 78.53 / 68.48 s (the calibration's numbers; the expert's Backstage Cut 1/2 is the recorded baseline) | n/a (ground corridors) | 11 of 11 | **PASS 482 of 482** (24 launch, 67 wallout) |
| Razorline Riot | 85.62 / 78.23 / 72.17 s | 17 of 17 | 11 of 11 | **FAIL 2 of 419**: `openingend_catwalk_cut_222_a` and `_249_a` (**fixed in section 17**), the 24 side launches and 13 wallout trials pass |
| Thunderforge (`machine_reign`) | 105.56 / 99.11 / 92.32 s | 17 of 17 | 11 of 11 | **PASS 401 of 401** (24 launch, 12 wallout; 6 launches left the plateau and were recovered) |
| Cathedral Circuit | 109.98 / 100.64 / 92.21 s | 17 of 17 | 11 of 11 | **FAIL 3 of 487**: `openingend_cloister_cut_124_a`, `_142_a` and `openingend_pit_357_a` (**fixed in section 17**), the 48 launches and 14 wallout trials pass |

**The side launches and the barrier from the outside pass on every track**: nothing gains lap distance, nothing is credited a gate it did not cross, nothing gets in across a barrier from the outside. The five failures are not new: they are the `openingend` trials of the Thunderforge integration pass, below.

### What the other tracks' handoffs still list as open

The handoffs of the other tracks list these as open; the first column says where, the last what this follow-up found.

| Where | Open item | State |
| --- | --- | --- |
| [thunderforge-integration-pass.md](thunderforge-integration-pass.md), "What was not done" | **The pocket beside a shortcut mouth on Razorline Riot (2 of 12 trials) and the Cathedral Circuit (5 of 18)**: "found, not fixed, their own passes own them" | **Fixed in section 17** (Razorline's seal helper skipped `bridge` routes, the Cathedral had no seals): `collision-probe --abuse` passes on both, all five tracks now pass the end trials |
| thunderforge-integration-pass.md, iron-chorus-gameplay-pass.md | Widening the road before each fork (Thunderforge, Iron Chorus); a parallel pit entry (the 110 % rule of the pit validator) | Design decisions, not defects; Frostfire got its widening in the first report because its fork nodes could move |
| cathedral-integration-pass.md, razorline-riot-corrective-pass.md | The shared AI dodges a hazard whenever it will be live on arrival (2 of 180 passes hit on the Cathedral, 11 hits in the Razorline field): a per-driver misjudgement is "a separate decision" for all five tracks | Open, shared AI; Frostfire's five fields: 2 hits in 123 driver laps |
| iron-chorus-gameplay-pass.md | `model.max_count` (a `game.project` setting) was not raised; 231 of 256 used | Frostfire now uses 250 of 256: the next addition to any track of this kind needs the setting or a trim |
| all passes, handoff.md "Known limitations" | No human lap, no physical gamepad; music acceptance pending a listening review | Open, cannot be done by a bot |
| cathedral-integration-pass.md | One start-up crash of the debug engine in about 60 launches (`profiler_basic.cpp ScopeEnd` assertion, before any game code); the loading screen under CPU load | Engine, not track; not seen in the engine runs of this follow-up |
| thunderforge-integration-pass.md | The hammer pair's gap (4.4 m free at its narrowest) wants a human's judgement | Open |

## 17. Second follow-up (2026-10-15, night): the pit lane and the two pockets

### The pit lane drove through a mountain

Reported by the owner after the first follow-up ("the pit lane of Frostfire is still very strange, you drive through a mountain, for example"). **Found by driving it**: a review start in the lane (`racing.review_pit=<metres>`, new, dev-only, `game/main/review.lua`) and a chase capture every 40 m showed the kart sitting **in the snow** at 70 m and 110 m, in front of **a dark wall** at 190 m and **inside a cyan translucent mass between the pylons of the exit gantry** at 230 m ([pit-before-buried.jpg](frostfire-rescue-pass/pit-before-buried.jpg), [pit-before-mountain.jpg](frostfire-rescue-pass/pit-before-mountain.jpg), [pit-before-exit.jpg](frostfire-rescue-pass/pit-before-exit.jpg)).

**Cause**: the lane lies at ground level 30-45 m beside the start straight, where the world's big props stand. The placer checks the clearance of a prop's **centre** (`Placer.free`: the pit footprint plus 2.5 m); the ground plates of the world are 80 x 80 m and up to 3 m high (a mound with tapered edges) and a peak is 40 m across, so a centre 40 m from the lane left the body over it: **four snow plates and one peak** stood on the lane, its apron and the exit gantry. Nothing audited it: `route_intruders` covered the shortcuts only and the static audit looks at props that stand on the ground, not at meshes that cover it.

**Fix**: `collision_audit.pit_intruders` (every vertex of every landmark against the lane footprint widened by 0.5 m, up to 4.5 m above it; the pit's own dressing and the barrier seals are excluded by name) now runs at the end of the Frostfire dressing like the route audit and drops what stands over the lane (5 landmarks, `skips['pit_intruder']`); `FrostfireAuditTest.test_no_mountain_stands_over_the_pit_lane` pins it with a mutation check (a plate laid over a bay is found). Run on the other four tracks as information: **none of them has a world prop over its pit lane** (Cathedral 0, Thunderforge 0; Razorline and Iron Chorus only their own pit walls and bays under other names).
Result: the lane lies on the ground with its asphalt, boxes, bays and crew ([pit-after-lane.jpg](frostfire-rescue-pass/pit-after-lane.jpg), [pit-after-bays.jpg](frostfire-rescue-pass/pit-after-bays.jpg), [pit-after-exit.jpg](frostfire-rescue-pass/pit-after-exit.jpg)); `pit-probe` 11 of 11, `collision-probe --abuse` 439 of 439, `smoke` pass on the rebaked data.

### The pockets of Razorline Riot and the Cathedral Circuit

Both were the open item of the Thunderforge integration pass ("found, not fixed"), re-measured in the first follow-up: Razorline `openingend_catwalk_cut_222_a` / `_249_a`, Cathedral `openingend_cloister_cut_124_a` / `_142_a` and `openingend_pit_357_a`: a kart that slid along the barrier into the end of an opening ended 3.5-4.5 m beside the road.

| Track | Cause | Fix |
| --- | --- | --- |
| **Razorline Riot** | `iron_chorus_dress.seal_mouths` (which Razorline calls) sealed `corridor` routes only and set no connectors; the Catwalk Cut is a `bridge` route | the helper takes `kinds` and `connectors` (defaults unchanged, Iron Chorus is byte-identical); Razorline asks for `('corridor', 'bridge')` and the connectors: **10 barrier pieces** (6 seals, 4 links) with boxes. The pit lane stays as it was (its data is frozen) |
| **Cathedral Circuit** | no seals at all | `cathedral_dress.seal_mouths`: the same pieces as Thunderforge and Frostfire for the Cloister Cut, the Broken Gallery and the pit lane's mouth and tail, each in the **barrier style of its stretch** (`barrier_zones`: stone, rail or the classic barrier): **24 pieces** (11 seals, 13 links) with boxes |

Both were rebaked (their other GLBs are unchanged; the only geometry that moved is those pieces). New tests: `RazorlineAuditTest.test_the_mouths_of_the_catwalk_cut_are_sealed` and `CollisionAuditTest.test_the_mouths_are_sealed` (Cathedral): every piece `track_mouths` computes exists as a landmark with its box, at its place.

**Measured after the fix** (real engine, Xvfb, silent, the data rebaked, `collision-probe --abuse`):

| Track | `collision-probe --abuse` | `--boost --abuse` | `pit-probe` | `cut-probe` | `lap-probe` novice / normal / expert | `smoke` |
| --- | --- | --- | --- | --- | --- | --- |
| Razorline Riot | **PASS 429 of 429** (was 2 of 419 failing) | **PASS 423 of 423** | 11 of 11 | 17 of 17 (one scenario crashed in the engine once, see below; run again: pass) | 85.62 / 78.23 / 72.17 s, `catwalk_cut=3/0`: **the same to the hundredth** | pass |
| Cathedral Circuit | **PASS 511 of 511** (was 3 of 487 failing) | **PASS 499 of 499** | 11 of 11 | 17 of 17 | 109.98 / 100.64 / 92.21 s, `cloister_cut=3/0 broken_gallery=3/0`: unchanged | pass |
| Frostfire Run (pit lane fix) | **PASS 439 of 439** | (not repeated: the lane fix removes props only) | 11 of 11 | n/a | n/a | pass |

The five `openingend` trials that failed now pass; nothing else changed in any lap time, and the seals do not stand in the way of any route (every cut scenario that completed before still completes, the bots enter and finish every shortcut).

### What is still not fixed, and why

* **Widening the road before a fork** (Thunderforge, Iron Chorus) and a **parallel pit entry**: they move nodes, gates, pads and respawns (a re-calibration of the pace of two shipped tracks) or break the 110 % rule of the pit validator; design decisions, not defects.
* **The shared AI dodges every hazard that will be live on arrival** (all five tracks): a per-driver misjudgement is one decision for all of them.
* **`model.max_count`** (`game.project`): changing it needs the owner's yes (AGENTS.md); Frostfire uses 250 of 256.
* **No human lap, no physical gamepad**; the hammer pair's 4.4 m gap on Thunderforge wants a human's eye.
* One intermittent **engine crash** at start-up (the engine's own profiler, `Remotery.c: SampleTree_Pop: Assertion 'sample != tree->root'`) hit one `cut-probe` scenario of Razorline Riot in this night's batch; the whole probe passed when it was run again (17 of 17). It is the engine, not a track; the Cathedral integration pass documents the same family (`profiler_basic.cpp`).

## Evidence (`docs/frostfire-rescue-pass/`, real-GPU captures of the final build unless noted)

| Image | What it shows |
| --- | --- |
| `high-fork.jpg`, `high-deck.jpg`, `high-merge.jpg` | the High Road: the lane that peels off the left of the road with its portal, the deck over the inside of the bulge, the merge in the inner lane |
| `leap-fork.jpg`, `leap-deck.jpg`, `leap-ramp.jpg`, `leap-exit.jpg` | the Hellfire Leap: the lane on the outside of the bend, the straight over the rift, the ramp on the take-off abutment of the destroyed bridge, the merge |
| `glacier-fork.jpg`, `glacier-corridor.jpg` | the Glacier Cut: the widened shelf road and the lane, the corridor between the iceglow walls |
| `hazard_ice.jpg`, `hazard_lava.jpg`, `hazard_steam.jpg` | each hazard at its telegraph (left) and at its live pose (right), the race clock frozen (`racing.review_clock`) |
| `maw.jpg`, `valhalla-arch.jpg`, `pit-entry.jpg`, `frost-patch.jpg` | the Dragon's Maw approach, the Valhalla arches, the pit entry of the 30 m straight, the frost patch that fades in from the road colour |
| `glaze.jpg`, `glaze-on.jpg` | the mouth of the ice glaze (crystals on both sides) and the painted patch under the wheels |
| `arch-chain-bowl.jpg`, `finale-arch3.jpg` | a Valhalla arch with the chain bowl hanging from its lintel, and the third gate framing the straight to the line |
| `phys_q01_high_fork.jpg`, `phys_before_high_fork.jpg` | the physics debug draw at the High Road fork, after and (old tree) before |
| `phys_q03c_high_side.jpg`, `phys_q05_leap_fork.jpg`, `phys_q06_leap_ramp.jpg`, `phys_q09_glacier_corridor.jpg`, `phys_q10_pit_entry.jpg`, `phys_q14_lava_vents.jpg` | the physics debug draw on the High Road deck, the Leap fork and ramp, the Glacier corridor, the pit entry and the lava vents (stock OpenGL engine) |
| `profiler-opengl-fork.jpg` | the engine's profiler at the Split fork (177 draw calls) |

The menu preview `assets/processed/ui/frostfire-run.png` is a fresh native-engine capture of the new lap (`tools/validation/menu_preview.py --track frostfire_run --node 322`). `docs/handover-track-5/frostfire-plan.png` was regenerated for the 344-node lap (`python3 tools/render_audit/track_plan.py game/worlds/metal/frostfire_run/track.json out.png`); the concept map next to it is the brief of the first redesign.

**Tools of the session**: the Defold MCP (`defold_build` with `version: "1.14.0"`, `defold_engine_command` for the physics debug and the profiler) and the Blender MCP (the eleven kit modules, modelled interactively in the live session). The TinyContext MCP failed to connect in this session (`CONNECTION_CLOSED`), so no decision was recalled from or saved to it; the decisions of this pass are in this file.
