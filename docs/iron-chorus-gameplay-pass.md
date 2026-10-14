# Iron Chorus gameplay, collision, integration and world-life pass (2026-10-13)

Iron Chorus was **not redesigned**: layout, sections, routes, gates, the Main Stage, the stands, the Amp Canyon, the Guitar Bridge, the Steelworks, Backstage, the Speaker Jump, the pit lane's authored numbers, the art direction and the pace are the ones of
[worlds/iron-chorus.md](worlds/iron-chorus.md) (the lap probe reproduces the calibrated times to within 0.5 s, see section 8). This pass drove, captured and audited the lap section by section and fixed what was not solid, not fair, not readable or not alive. It reuses the
machinery of the Cathedral and Thunderforge passes ([handover-track-3.md](handover-track-3.md) section 12, [thunderforge-gameplay-pass.md](thunderforge-gameplay-pass.md)): the static collision audit, the real-engine `collision-probe`, the opt-in corner mitre, the steel variant of
`tools/blender/circuit_masonry.py` and the shared hazard runtime. Where the brief asked for something an existing system already did, that system was extended, not duplicated.

How it was done: the old data was measured first (static audit, 31 chase-camera captures round the lap, top-down and physics-debug captures of the pit lane, the 12-kart field, the lap probes and the pit probe of the old tree in a `git worktree`), then Iron Chorus was changed in three
rebakes (`./tools/assets build --track iron_chorus`, about 10 min each) and driven again by the real engine after each. Everything is generated (`tools/asset_import/tracks/iron_chorus*.py` and the shared builders); no generated file was edited by hand. The four new kit modules were
modelled interactively through the Blender MCP (no bpy script is in the repository). The Defold MCP was used for builds (`defold_build` with the archive and `version: "1.14.0"`), a running game (`defold_run`, `engine_info`, `game_logs`, physics debug through `racing.physics_debug` and the engine command), and read-only checks.

## 1. Collision problems found and fixed

The static audit (`python3 tools/asset_import/collision_audit.py iron_chorus`) found on the old data **134 gaps in the barrier** (0.6-1.5 m: one box per node on the outside of a bend), **40 nodes with holes in the raised road** (38,108 samples) and **37 ghost solids** (solid-looking props
in the drivable area without a collider). It reports **0 / 0 / 0** now (37,941 samples), and the real engine agrees: `collision-probe` went from 351 of 352 trials (one failure that the Defold 1.14.0 pass had recorded and left alone) to **373 of 373** (263 wall and joint trials, 70 props, 4 ramp bodies, 36 jumps).

| Found | Cause | Fix |
| --- | --- | --- |
| 134 barrier gaps and 40 nodes with holes in the Guitar Bridge, the spiral, the descent and the plateau | one slab / box per node, each rotated to its own segment: a wedge on the outside of every bend | `corner_miter` (opt-in, shared `track_geometry.mitre`), deck-only collision under raised runs |
| a 4 m width step behind the Speaker Jump ramps (20 m to 24 m on one node) left a 1.5 m gap in the barrier and a hole in the plateau | a hard step in the layout | the landing deck widens over its first 30 m (`p.straight(30, (20, 24), 24)`) |
| **`prop_monolith_torch_2_solid0` of the old probe** (a flame tower of the guitar monolith) | the plinth stood 14 m from the neck and one of its four 15.6 m flame towers stood on the ground **under the edge of the descent**, 4.6 m from the asphalt, and rose through the barrier of the deck 11 m above it (a mesh intersection with a collider box under a road) | the plinth moves out until all four towers clear every road surface in plan by 14 m (`TORCH_CLEAR`) |
| 34 of the 37 ghost footprints stood on the pit apron: tool carts and **4.5 m tall flight-case stacks** that stood turned by 35 degrees half in the stop zone with no collider; the crew stood 0.8 m off the counter wall | decoration placed as if nothing could touch it | `apron_prop`: every apron prop stands flush against the counter wall, aligned with it, with one box measured from its GLB; the case stacks leave the stop zones; the mechanics stand 0.35 m off the wall, where no kart sphere can reach them (`GHOST_OK` lists `pit-crew`) |
| a pit wall **nose lay across the lane tail** (4.5 m, 2.6 m into the lane, no collider behind it) | the nose took the heading of the 2 m connector at the end of the wall | the nose takes the heading of the wall over its last 6 m and lies on the wall line |
| two **speaker towers stood inside pit garages** (up to 4.8 m overlap) and two flame towers inside crew platforms | the arena rules ran before the pit dressing and only knew the lane and apron footprint | `near_pit`: towers keep 15 m, torches 11 m from the lane footprint |
| the audit reported the first bridge pier of the plateau as a ghost | the end-cap disc of a lower segment of a wide road overlaps the deck above it | `surfaces_at` groups the covering segments by height and uses the road the kart really stands on (the overpass stays separate) |
| a **"Fan did not move" failure** in every smoke run and capture of Iron Chorus (recorded as an existing failure by the 1.14.0 pass) | `native_animation.lua` clamped a **negative speed** (a counter-rotating prop) to 0.001, i.e. 0.06 degrees per second: the gear of the forge stood still (and one prop of the Cathedral and three of Thunderforge), and the smoke assertion picked exactly that gear | a negative speed turns the other way at its absolute rate (`tests/native_animation.lua`); the default `./tools/defold smoke --track iron_chorus` is green again |

Bullet's debug draw (`racing.physics_debug=1`, with `graphics.max_debug_vertices=400000`: the default of 10,000 vertices is used up long before the kart's neighbourhood) agrees with what is seen: the steel ramp bodies with their cheeks, a crate of the Backstage Cut with the corridor kerbs, and a case stack of the pit apron
flush against the counter wall with its own box.

![ramp bodies and cheeks](iron-chorus-gameplay/ic-physics-ramp.jpg)
![a crate of the Backstage Cut](iron-chorus-gameplay/ic-physics-crate.jpg)
![a case stack of the pit apron](iron-chorus-gameplay/ic-physics-pit-apron.jpg)

The rule on this track: **solid-looking and bigger than a person = a collider** (the audit and the probe enforce it), small and flat = decoration that may be driven over (the pit crew, thin posts, banners, the nozzle plate of the pyro, whose caps stand below 0.25 m). Scratch audits (not in the
repository) found no prop whose footprint reaches asphalt other than bridge piers under raised decks, and no prop that intersects a deck band; the 131 overlapping footprints that remain are rocks, the guitar's own masts, props inside the Backstage hall and one-metre overlaps of the pit gantries.

## 2. New traps (four sites, two mechanisms next to the five forge presses)

`tools/asset_import/tracks/iron_chorus_hazards.py`; all on the 148 BPM beat grid (one beat 0.405 s), none within two nodes of a gate or a respawn, none on a shortcut, each telegraphed for more than a second, each with more than 4.4 m of road free, none an instant loss.
The footprint of each is painted on the road (dark field, red-orange hatch) before anything moves, the same shared clock drives gameplay, visuals and audio, and the AI dodges to the free lane only when the trap will be live on arrival (`navigation.hazard_lane`).

| Trap | Where | Cycle | What it does |
| --- | --- | --- | --- |
| **Stage pyro** (`burst`, new cue `flame`) x2 | FESTIVAL ARENA, the sweep in front of the Main Stage, on the **inside** (it guards the apex), 43 m apart, half a cycle off | 10 beats (4.05 s): a pilot flame, the beacon and the crackle of the ignition for 1.2 s, then a column of fire for about a second | a nozzle plate in the road edge with a hazard frame, fed by a gas rack behind the barrier; not solid: a hit costs 15 % of the speed and kicks the kart 3 m/s toward the middle of the road |
| **Lifting road barriers** (`press`) x2 | AMP CANYON, the straight before the big S, one on each side, half a cycle apart (the second one pushes the line toward the Amp Cut fork) | 8 beats (3.24 s): the beacon and a 0.3 m creep for 1.2 s, then the block rises in 0.2 s and stays up for 0.6 s | a steel block with a danger-red bumper and chevrons sinks flush into the road next to a hydraulic unit; solid, covers the 6.5 m next to its wall |
| Forge presses x5 (unchanged) | STEELWORKS | 8 beats | the existing C-frames and rams |

![the pyro, live](iron-chorus-gameplay/ic-jets-live.jpg)
![a lift, up](iron-chorus-gameplay/ic-lifts-up.jpg)
![a lift, telegraphing](iron-chorus-gameplay/ic-lifts-telegraph.jpg)

Not built, because a second site of the same kind would only have thickened the Steelworks: an industrial hammer (the presses are that), a moving barrier in the Backstage loop (all its straights are shorter than the 13.65 m housing of the old gate hardware, and the loop is a drift loop),
a stage mechanism on the Amp Cut mouth. Where they live: `iron_chorus_hazards.py`; runtime `game/core/track/gimmicks.lua` (`burst`, `press`), `game/core/environment/life.lua`, `game/core/audio/ambience.lua` (cue `flame`: one-shot sounds only, a loop of the bank cannot be played as a cue and
the first version asserted in the engine, which only a real run showed), fairness `tools/validation/expanded.py` (`flame` is a burst cue), tests `tests/iron_chorus.lua` and `tests/test_collision_audit.py` (`IronChorusAuditTest`). `life.lua` no longer thins out the visuals of a hazard (they follow its timeline
and must look the same on every quality tier) and sets the unlit flag of a stretched flame column; `fx.lua` no longer spawns embers and smoke at a flame that belongs to a hazard.

## 3. Shortcut and ramp transitions

The old mouths were **a dark rectangle laid on the main road** (the corridor floor was drawn over the part of the road it shares) and the Speaker Jump ramps were **flat wedges on the asphalt**. Both are fixed by the steel variant of `tools/blender/circuit_masonry.py` (opt-in through `palette.masonry = 'steel'`,
unchanged code):

| Before | After |
| --- | --- |
| ![](iron-chorus-gameplay/ic-amp-mouth-before.jpg) | ![](iron-chorus-gameplay/ic-amp-mouth-after.jpg) |
| ![](iron-chorus-gameplay/ic-backstage-mouth-before.jpg) | ![](iron-chorus-gameplay/ic-backstage-mouth-after.jpg) |
| ![](iron-chorus-gameplay/ic-ramp-before.jpg) | ![](iron-chorus-gameplay/ic-ramp-after.jpg) |

* **Mouths and exits** (Amp Cut, Backstage Cut): where a route still lies on the road its floor is not drawn, the road is painted instead (two dashed yellow edge lines and a yellow arrow every 8 m that point along the route), so the road visibly splits into a second lane that carries on as the shortcut;
  where the route leaves the road its floor starts with a bolted threshold plate and continues as steel plate with hazard-striped kerbs. The barrier ends in a yellow and black terminal with an amber lamp either side of each opening. The exits use the same marks, pointing away from the corridor.
  From above the fork reads as one road that splits: ![](iron-chorus-gameplay/ic-fork-amp-top.jpg) ![](iron-chorus-gameplay/ic-fork-backstage-top.jpg)
* **The Speaker Jump:** both ramps stand on a **steel body** with solid cheeks (blue edge: the safe ramp, red-orange edge: the risky one, matching the lanes), the 14 m of road before them are repaved in steel plates with weld seams and bolts, and each ramp has its own coloured lane with chevrons
  ![](iron-chorus-gameplay/ic-ramp-close-after.jpg). The AI keeps off the cheeks when it does not line up for a ramp (`navigation.ramp_lane`, which every masonry track uses).
* **Shortcut boards** now stand before the canyon walls are filled in (the new lift hardware had moved the random walls and one of the four boards had lost its spot).
* Not done: widening the main road before a fork (the dashed lane painted into the road does that job without touching nodes, gates or pads).

Risk and reward are unchanged and measured (section 7): the Amp Cut saves 2.0 s and the Backstage Cut 2.5 s against the normal line; a sloppy Backstage run takes 5.9 s longer than the normal one, and 7 of the 12 AI karts of the field miss the Backstage mouth at 25-30 m/s (the old tree: the same).

## 4. Pit lane

| Before | After |
| --- | --- |
| ![](iron-chorus-gameplay/ic-pit-bays-before.jpg) | ![](iron-chorus-gameplay/ic-pit-bays-after.jpg) |
| ![](iron-chorus-gameplay/ic-pit-merge-before.jpg) | ![](iron-chorus-gameplay/ic-pit-merge-after.jpg) |

* **Fixes:** the apron props and the crew (section 1), the nose pieces, the towers and torches that stood in the garages and the pocket. The wall, the mouth and the merge were already continuous; `collision-probe` drives into the pit walls at 18 places and the pit probe drives the lane in 11 scenarios.
* **Entry and exit:** unchanged geometry (the lane is bound by the 110 % anti-shortcut rule): the lane leaves on the ground two nodes after the Speaker Jump descent, the mouth is flared, a PIT ENTRY gantry stands on `pit_speed_start`, boards and posts lead in, orange dashed lines run into the lane. The merge takes 62 m on a 45 m radius into the left edge of the start straight, a PIT EXIT gantry stands on `pit_speed_end`.
* **Not faster than the road:** the lap probe's `pit:010` profile (the normal bot takes the lane on lap 2) drives 79.18 / 83.88 / 80.55 s against 79.18 / 78.62 / 78.43 s: the lane costs 7.4 s (the finish line is crossed inside the lane); the pit probe measures 15.98 s for the lane against 7.87 s for the racing line over the same gates (+8.11 s, window 3-14 s), 0 recoveries.
* **Hooks for later systems** exist as data and nothing reads them yet: `PIT_ENTRY` = `pit_entry`, `PIT_SPEED_LIMIT_START` = `pit_speed_start`, `PIT_LANE_BEGIN` = `pit_lane_begin`, `PIT_STALL_01..10` = `pit_bay_01..10`, `SERVICE_POINT` = the bay's `lane` point, `zone` and `garage`, `PIT_LANE_END` = `pit_lane_end`,
  `PIT_SPEED_LIMIT_END` = `pit_speed_end`, `PIT_MERGE` = `pit_merge`, `PIT_EXIT` = `pit_exit` (`track.pitlane.markers`, `.bays`, `.ai_route`).
* **Life:** four of the ten first mechanics turn slowly toward the lane and back (life entries, `sweep`); the others stand. No pit-stop mechanics, no crew AI.
* **The two pit fixtures that broke were fixtures, not the lane:** the convoy scenario of the pit probe spawns four karts 8 nodes before the route start, which is now **on the Speaker Jump plateau, inside the new ramp bodies** (a 23 m/s wall hit in the first second); a group whose route start lies within 16 nodes behind a ramp with a solid body now starts after the ramp and counts its contacts from the 2nd second (`game/main/pit_probe.lua`; the other four tracks keep their 8 nodes). The lap probe's pit profile dropped its route in the first frame (see section 7).

## 5. Background life (a few large motions, most of the world at rest)

`tools/asset_import/tracks/iron_chorus_dress.py`, `iron_chorus_dress_pit.py`: the **gantry crane of the Steelworks rolls on its rails** (12 m over 50 s) and **the ladle gantry** beside the road (7 m over 29 s): a new `local_axis` oscillation in `life.lua` (an offset along the prop's own axis; the smoke asserts that the crane has moved
after a second, `WORLD_TRAVEL_PASS`), the **forge gear now turns** (the native animation bug, section 1), four **pit mechanics turn**, the pyro flames and the lift blocks follow the hazard clock, the beacons blink with it. On top of the earlier flames, pit crowd on the beat, vent rotors, sparks, smoke, the ferris wheel and the blimp.
The cores of every second flame tower on the arena, jump and finale lines were dropped (the flame stays, the lighter core inside it does not): 13 model components went to the motion above. **Tried and dropped:** four moving searchlights on the Main Stage (the opaque `light-sweep` read as a stick on the deck, and on the speaker stacks it never showed at the camera's distance).
Model components: 113 life entries + 20 chunks + 98 reserved = 231 of 256.

## 6. Graphical glitches found and fixed

The flame tower through the deck, the pit nose across the lane tail, the case stacks half in the stop zones, the towers inside garages, the dark mouth patches and the flat ramps (section 3), the frozen gears, idle embers at the pyro. The 31 chase-camera captures at fixed nodes (`n003` ... `n356`, after the second bake) show no z-fighting, floating prop,
open seam or black hole at that scale; the new paint stands 1-4 cm above the road like the markings it joins, the nozzle plate and the barriers stay below the 0.25 m that the audit counts as solid. **Not fixed, deliberately:** the amp walls of the canyon touch each other at the corners where their random angle is 0.3-0.45 rad (four pairs overlap by up to 2.6 m, dark on dark, hidden by the stack).

**A runtime warning that only a long run showed.** The game log of a Defold-MCP session at the HIGH tier (`defold_run`, then `defold_game_logs`) printed `Max number of emitters reached (64), some objects will not be rendered` again and again: every flame tower plays an embers and a smoke effect of two emitters each, and a start
straight lined with towers needs more than the 64 emitters the engine allows in the scene. A 210 s session of the old tree counted **56 warnings**, the new tree before the fix 14. A first budget of 40 emitters cleared the review-node sessions, but a windowed Vulkan race of the whole grid (150 s) still counted **26**: a stopped effect keeps its emitters
until its last particle has died, so the sources a fast kart leaves behind and the ones it reaches next were alive together. `fx.lua` now counts **playing and dying effects** (`TAIL` = 7 s, the life of the smoke) against a budget of 52 emitters (the weather copies come off it), keeps a running effect while it stays in range and gives
free slots to the nearest sources; it no longer spawns embers and smoke at the flame of a hazard. Result: **0 warnings** in the 210 s review-node session and **0 in 200 s and 330 s of the same Vulkan race** (`tests/fx_budget.lua`, run by `tests/test_presentation.py`, models the engine's lifetime of a stopped effect; it fails on the old module and with `TAIL=0`).
The 10-position runs under the software renderer (MEDIUM tier) never showed the warning on either tree: the quality tier decides.

## 7. AI, checkpoints and respawns

* **12-kart field** (`foundation-smoke --difficulties legendary_set --laps 3`, real Bullet): all twelve finish three laps, **0 recoveries, 0 hazard hits** (the AI dodges every one of the nine hazards; the probe now counts `hazard_hit` events per hazard and driver and asserts that no hazard catches one driver more than once per lap), 0 AI ticks on lane-only ground, 17 failed route attempts against 16 on the old tree (both: the Backstage mouth at 25-30 m/s with the steering saturated, then the wall near the exit; the AI falls back to the road).
* **Lap probes** (three laps each, the field parked), flying lap new against old tree: novice 86.29 / 85.83 s, normal 78.53 / 78.19, Amp Cut 76.49 / 76.34, Backstage Cut 76.08 / 75.74, expert 68.48 / 68.48, sloppy Backstage 84.42 / 84.40; pit lap +7.4 s. 0 hits, 0 recoveries on every profile. The time moved 0-0.5 s.
* **The lap probe's pit profile never drove the lane** with the new data (it printed `LAP_PROBE_PIT_ENTER`, but the AI drops a route that starts more than half a lane width + 3 m away and the kart was 7.2 m from its first point; the old data happened to be 6.9 m): the probe now takes the route when the kart is within 4.5 m of its first point.
* **Checkpoints and respawns:** unchanged gates (`record_layout` stays 5); `tests/iron_chorus.lua` replays all 46 recovery points against the clock of every hazard (781 assertions), `IronChorusAuditTest` checks that none stands against a collider of its own level, the pit test (77 assertions) and the exploit tests pass. The two intervals the new traps cut got a mid respawn each (`sweep_mid`, `canyon_run`).
* **Controller:** the virtual-gamepad probes drive the pit lane (`pit-gamepad-probe`: gates 18-1-2-3, 0 walls, 0 recoveries) and `input-smoke` the keyboard path (drift, boost, pause, recovery, restart). No physical gamepad was available.

## 8. Verification

Everything below was run on the final tree, after the cleanup, from a clean isolated build (`./tools/defold build --output build/final-check`, then the probes with the same `--output`), one at a time and never next to an MCP build. The old-tree numbers come from a `git worktree` of `HEAD` that was removed afterwards.

| Check | Result |
| --- | --- |
| Static collision audit (`python3 tools/asset_import/collision_audit.py iron_chorus`) | old 134 barrier gaps, 40 nodes with holes in the raised road, 37 ghost footprints -> **0 / 0 (37,941 samples) / 0** |
| `./tools/defold collision-probe` (real Bullet, kart driven into walls, props, bodies and jump cheeks) | **373 of 373 PASS** (263 wall trials incl. joints, 70 props, 4 bodies, 36 jump cheeks) (old tree 351 of 352, `torch_2` went through) |
| `./tools/validate` | **exit 0**: track, licences, source hashes, 313 Lua files, world config and gameplay; `IRON CHORUS PASS` 781 assertions (presses, lifts, jets, shortcuts, respawns against every hazard clock), `IRON CHORUS PIT PASS` 77, `IRON CHORUS PIT EXPLOIT PASS` 29, `FX BUDGET PASS`, `NATIVE ANIMATION PASS`, **185 Python tests OK** (`IronChorusAuditTest` 9) |
| `./tools/defold smoke --track iron_chorus` | **PASS** five drivers, three valid laps, `WORLD_MOTION_PASS` (gear), `WORLD_TRAVEL_PASS` (gantry crane rolls on its axis) |
| `foundation-smoke --difficulties legendary_set --laps 3` (12 karts, hazards, recoveries) | **PASS** 12 racers, three laps, 0 recoveries, `FOUNDATION_HAZARDS total_hits=0 worst_repeat=0 hazards_hit=0 of 9` |
| `pit-probe` (11 scenarios), `pit-gamepad-probe` | **PASS** 11 scenarios (lane 15.98 s against 7.87 s on the racing line: the lane loses 8.11 s, 0 walls, 0 recoveries, the 4-kart convoy arrives with 0 contacts), `PIT GAMEPAD PROBE PASS` (gates 18-1-2-3, 0 walls) |
| `polish-smoke`, `input-smoke` | **PASS** (Solo traversal and paid Amplify on real Bullet), **PASS** (keyboard start, drift, boost, pause with frozen native scenery, recovery, restart) |
| `lap-probe` (flying lap, three laps, field parked) | **all five profiles reproduce the numbers below to the hundredth**: normal 78.53, Amp Cut 76.49 (`amp_cut=3/0`), Backstage Cut 76.08 (`backstage_cut=3/0`), pit:010 82.22, expert 68.48; 0 hits, 0 recoveries |

**Lap probes against the old tree** (flying lap, seconds): novice 86.29 / 85.83, normal 78.53 / 78.19, Amp Cut 76.49 / 76.34, Backstage Cut 76.08 / 75.74, expert 68.48 / 68.48, sloppy Backstage 84.42 / 84.40, pit profile 82.22 / 81.80 (laps 79.18 / 83.88 / 80.55 against 79.13 / 83.37 / 80.23: the lane costs 7.4 s over the two laps that cross it). 0 hits and 0 recoveries everywhere. Normal lap 1:18.5, inside the 1:10-1:20 band.

**OpenGL, through the Defold MCP** (`defold_build {archive:true, version:"1.14.0"}` then `defold_run {build_first:false}` with the stock 1.14.0 engine, OpenGL only): the traps, the pit lane and the review nodes were driven and captured in windows; `engine_command toggle_physics_debug` produced the three physics captures in `iron-chorus-gameplay/ic-physics-*.jpg`,
`toggle_profile` the profiler dumps; `defold_game_logs` showed the emitter warning described in section 6 and, after the fix, **0 warnings in 210 s at the HIGH tier**. `defold_hot_reload` was not trusted: every change was a stop, build, run.

**Vulkan and release-near.** The custom 1.14.0 debug engine of `./tools/defold` on a real GPU (AMD Radeon 780M, RADV) through its Vulkan adapter, windowed 1600x900, HIGH tier, dynamic resolution off, `racing.autoplay=1` (the whole grid races): **0 emitter warnings in 200 s and in 330 s** (the same race counted 26 in 150 s before the emitter accounting of section 6),
no other warning but the known `Could not find '@render' socket` of the engine's own default render and one swapchain `VK_SUBOPTIMAL_KHR` at window creation. [Vulkan HIGH race, lap 3](iron-chorus-gameplay/ic-vulkan-high-race.jpg). `./tools/defold run` (Vulkan by default) starts into the title. The **release variant** (`./tools/defold build --variant release --output ...`, remote engine build)
builds and runs 170 s on Vulkan without leaving the process, but a release engine ignores the `racing.*` developer options, so it stays on the title screen; the race itself is verified with the debug engine on the same backend.

**Frame time, real GPU, old tree against new** (`tools/render_audit/benchmark.py`, 1920x1080, HIGH, 12 s at 20 m/s from the node, median / p95 in ms):

| Node | Vulkan old | Vulkan new | OpenGL old | OpenGL new |
| --- | --- | --- | --- | --- |
| 1 (start straight, pit) | 9.37 / 12.39 | 9.49 / 12.52 | 7.85 / 10.79 | 7.70 / 10.51 |
| 30 (Festival Arena) | 8.85 / 12.04 | 8.66 / 11.74 | 6.95 / 9.96 | 6.94 / 9.68 |
| 72 (Amp Canyon) | 7.28 / 11.48 | 7.73 / 11.46 | 6.31 / 9.45 | 6.04 / 9.10 |
| 322 (finale) | 9.69 / 13.97 | 9.95 / 13.89 | 7.71 / 11.78 | 7.72 / 11.87 |

Frame rates 102-158 fps in all cells; the differences are within ±0.5 ms (noise of a 12 s run), the slowest frame of a window was 21-31 ms on the old tree and 15-19 ms on the new one (each window starts with loading hitches; this is a different cache state of the two directories, not a gain claimed). **Profiler counters** (software renderer, 1280x720, the last dump of a 120 s run, so a different part of the lap per run and indicative only):
draw calls 49 -> 69 at the start straight, 110 -> 114 (arena), 105 -> 105 (canyon), 187 -> 205 (finale); model components 206 -> 200; memory 894 -> 891, 875 -> 854, 857 -> 837, 901 -> 880 MB; the live model-vertex counter was higher (1.5-4.9 M -> 2.5-6.5 M) because the counter follows what the kart sees at that second; the real-GPU table above is the measure. Chunk triangles 1,493,207 -> 1,500,735 (+0.5 %), colliders in the chunks 1,165 -> 1,101.
Particles: at most 52 of the 64 emitters, none in the log.

**Clean-build re-test** in the order of the brief: clean build (`rm -rf build/final-check`, `./tools/defold build`) -> start (smoke) -> normal lap -> shortcut laps (Amp Cut, Backstage Cut) -> pit lap (`pit:010`, `pit-probe`) -> traps (smoke and field: every hazard, `FOUNDATION_HAZARDS`) -> ramps (collision-probe's 36 jump trials, the lap probes over the Speaker Jump) -> AI race (12 karts) -> respawns and checkpoints
(`tests/iron_chorus.lua` inside `./tools/validate`, `pit-probe recover`, the field's recoveries) -> collision sample (collision-probe) -> logs (no game `ERROR`, no `Max number of emitters`, no `Incorrect loop API`; the headless runs print the engine's own `Device selection failed ... Could not get a valid queue family` once before they fall back to the software device, and the windowed engines the `@render` socket line described above). A last `./tools/defold run --backend vulkan` of the final tree starts on the RADV device.

## What was not done, and why

* No human playtest and no physical gamepad (everything is scripted bots, captures and counters).
* `cut-probe` does not apply (it drives jump routes; Iron Chorus has ground corridors: its `slow` scenario waits for a fall that cannot happen).
* No Cubemap render targets (no reflective surface here would show them) and no raised object budget (231 of 256 model components are used; `model.max_count` is a `game.project` decision and was not needed).
* Moving stage lights, waving banners and a moving conveyor were not built (see section 5). No hammer, no moving barrier in the Backstage loop (section 2).

## Where things live

| What | Where |
| --- | --- |
| Hazards (sites, parameters, hardware) | `tools/asset_import/tracks/iron_chorus_hazards.py`; runtime `game/core/track/gimmicks.lua`, `life.lua`, `fx.lua` (emitter budget), `ambience.lua`; fairness `tools/validation/expanded.py`; tests `tests/iron_chorus.lua`, `tests/test_collision_audit.py` |
| Steel architecture | `tools/blender/circuit_masonry.py` (unchanged), palette keys in `iron_chorus.py` (`masonry='steel'`, `kerb_a`, `ramp_safe`, ...) |
| Collision audit and probe | `tools/asset_import/collision_audit.py` (`surfaces_at`, `GHOST_OK`), `tools/validation/collision_probe.py`, `tests/test_collision_audit.py` (`IronChorusAuditTest`) |
| Pit dressing fixes | `iron_chorus_dress_pit.py` (`apron_prop`, `footprint`, `CREW_LATERAL`, `TURNING_CREW`, nose heading) |
| Moving props | `iron_chorus_dress.py` (`moving`, `near_pit`, the crane and the ladle), `life.lua` (`local_axis`), `native_animation.lua` (negative speed) |
| Probes | `game/main/foundation_probe.lua` (hazard counters), `game/main/lap_probe.lua` and `game/main/pit_probe.lua` (route entry, convoy start), `game/main/bootstrap.script` (`WORLD_TRAVEL_PASS`) |
| Kit | `assets/blender/metal/README.md`, "Iron Chorus gameplay kit"; licence entry `iron-chorus-gameplay-kit`; catalog keys `iron-lift-barrier`, `iron-beacon`, `forge-crane`, `forge-ladle`, `pit-crew-a/-b` in `assets/presentation.json` |
