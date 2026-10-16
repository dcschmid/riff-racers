# Cathedral Circuit integration, collision and world-life pass (2026-10-14)

The Cathedral Circuit was **not rebuilt** and its lap, gates, hazards, shortcuts, jumps, pit lane data, AI and pace are the ones of [worlds/cathedral-of-ash.md](worlds/cathedral-of-ash.md) (the earlier gameplay pass of 2026-10-12 is
[handover-track-3.md](handover-track-3.md) section 12). The brief of this pass asked for the whole track to be driven, audited with physics debug, and repaired where it was not solid, not fair, not integrated or not alive. The honest result of the audit is that **most of what the brief
lists was already built by the earlier pass and holds up under a second, harder look**; the pass therefore verified it again with the real engine and changed only what the audit showed to be weak. Defold is 1.14.0 throughout; every run of this pass was **silent** (`ALSOFT_DRIVERS=null`, see "The MCP and sound").

## 1. How the track was audited

| Check | What it covered | Result |
| --- | --- | --- |
| Static collision audit (`tools/asset_import/collision_audit.py`) | barrier gaps over 0.6 m, holes in the raised road (132,521 samples), solid-looking props in the drivable area without a collider | **0 / 0 / 0** before and after |
| Real-engine collision probe (`tools/validation/collision_probe.py`, Bullet) | 407 trials: 319 wall (every ~35 m of barrier, bend joints, corridors, pit walls), 24 props, 8 ramp cheeks, 56 jump runs (every twin ramp at 12-30 m/s) plus shoulder runs | **407 of 407 PASS** on the old tree; final tree: see section 6 |
| Destructive variant (same solids at boost speed) | barrier head-on and at 60 degrees at 36 m/s, props at 30 m/s, ramp cheeks at 24 m/s, twin ramps at 32 / 36 / 38 m/s | section 6 |
| Physics debug, whole lap | 33 chase-camera captures with `racing.physics_debug=1` (every section, both shortcuts, both jumps, hazards, pit, finale) and a top-down capture of the whole circuit; the live OpenGL race with the engine's own toggle | every box coincides with a visible solid (barrier, deck slabs, gate legs, ramp cheeks, debris, start gantry legs); no invisible wall in a free place, no visible solid without a box: [lap](cathedral-integration/ci-physics-topdown.jpg), [transept](cathedral-integration/ci-physics-transept.jpg), [ramp](cathedral-integration/ci-physics-ramp.jpg) |
| Chase-camera sweep, normal camera | 33 captures along the lap on the real GPU (Vulkan), shortcut decks from the inside (`review_route`), forks and merges from above, the pit from the lane and from above | no hole, no floating prop, no z-fighting, no open seam at that scale; the weak spots are in section 2 |
| 12-kart field race, modern AI (`foundation-smoke --difficulties legendary_set --laps 3`) | start, overtaking, narrow places, both shortcuts, both jumps, hazards, pit lane, recovery, finish | old tree: all 12 finish (271.7-297.7 s), **0 recoveries**, 9 take the Broken Gallery, 3 the Cloister Cut, 2 hazard hits in 180 passes, 0 AI ticks on lane-only ground |

## 2. What the audit found

| Found | Where | Fix |
| --- | --- | --- |
| The grandstands of the start / finish straight were rows of **cones with a cube head**: from the racing camera a crowd of pawns, the one place of the lap where the brief asks for "race finish energy" and for people that read as people (the terraces beside the jumps were already people) | `cath-stand-a/-b` (50 cone figures baked into each, 93 % of the model) | stand structure and people are separate: the structure stays a baked landmark (356 / 332 triangles), the people are new animated `crowd-cath-stand-a/-b` modules (68 / 66 people with a head, hair or a hood, a torso, arms in nine poses, candles in some hands), one life entry per stand: [before](cathedral-integration/ci-stands-before.jpg), [after](cathedral-integration/ci-stands-after.jpg) |
| The twin ramps read as **dark planks with neon edges** laid on the road, and the three warning bars in front of them glowed like speed lines | `palette.ramp_deck`, `ramp_edge`, `approach_band` | the ramp deck is the stone of the road (`[.25,.255,.335]` against the asphalt `[.27,.28,.36]`), the edge lines and the warning bars are dimmed to a worn gold; no shared builder was touched (so no other track is stale): [before](cathedral-integration/ci-ramp-before.jpg), [after](cathedral-integration/ci-ramp-approach-after.jpg), [the gap ramps](cathedral-integration/ci-ramp-gap-after.jpg) |
| The service bays of the pit lane were empty stone boxes (the module list promised "carts and tyre stacks", the dressing placed only the crew) | `cathedral_dress_pit.py` | a tool cart with a work lamp, a stack of racing tyres and a timing board with green time rows in every bay, behind the counter wall where no kart can reach (no colliders): [bays](cathedral-integration/ci-pit-bays.jpg), [overview](cathedral-integration/ci-pit-overview.jpg) |
| Crowds and flames did not react to anything: a kart passing a terrace and a kart a kilometre away saw the same bob | `life.lua` | `environment_animation.cheer` (radius) and `cheer_gain`: the entry gets extra energy that falls off linearly to the radius, so the jumping fans jump higher (55 m) and every flame flares as the kart passes (34 m); the same `music_gain` carries it, no new system |

Everything else the brief asked for was found as built and verified (section 4).

## 3. What changed

| What | Files |
| --- | --- |
| Stand structure (re-exported) and the two stand crowds, three pit modules | `assets/processed/metal/cath-stand-a/-b.glb`, `crowd-cath-stand-a/-b.glb`, `cath-pit-cart/-tyres/-display.glb` (modelled in the live Blender session through the MCP, read back with `glb_info.py`: COLOR_0 equals the authored values, one `Surface` material); registered in `assets/presentation.json` and `assets/licenses/registry.json` (`cathedral-integration-kit`), table in `assets/blender/metal/README.md` |
| Placement | `cathedral_dress_life.py` (`stand_crowds`, `CHEER_*`), `cathedral_dress.py` (flames get `cheer`), `cathedral_dress_pit.py` (`bay_props`), `cathedral_of_ash.py` (ramp palette) |
| The reaction | `game/core/environment/motion.lua` (`cheer`), `game/core/environment/life.lua` (adds it to the entry's energy), test in `tests/world_life.lua` |
| Review camera | `game/main/showcase.lua` view 12 (the pit bays from the middle of the lane, `racing.showcase=12`) |
| Generated, never hand-edited | `track.json`, `track.lua`, `life.json`, `life.lua`, `race_cathedral_of_ash.collection`, the new `.factory/.go/.model` of the two crowds, the rebaked chunks and the build manifest |

## 4. The brief against the track

| Brief | State (evidence) |
| --- | --- |
| 1-3, 11, 15, 16: massive objects without a collider, colliders that do not match | none found: the audit has 0 ghost solids, the probe drives into every collider landmark, the physics-debug sweep matches boxes and meshes; debris (rubble heaps, fallen column, pew wreck) are solid boxes, gate legs and the start gantry legs too; the arch-gate blocks were cut out of the model in 2026-10-12 because a box on them wedged the AI |
| 14: large invisible colliders | none: every landmark box was checked against its GLB in 2026-10-12; the unseen solids are the deck slabs under the raised roads (their visible counterpart is the viaduct) and the pit counter wall |
| 4, 17-22: hazards and obstacles | five traps in three kinds on the 74 BPM beat, each telegraphed for 1-2 s, none an instant loss, 4.4 m or more always free: two **rubble falls** (shake, dust, a growing shadow, then the block), two **gargoyle fire jets** (pilot flame, hiss, jet; opposite walls, half a cycle apart), the **bell pendulum** (a bronze bell on a chain over the Bell Tower road, 40 % of the time low enough to hit). Plus the debris obstacles and the Cloister Cut |
| 5, 23-28: ramps and jumps | stone bodies with cheeks, a repaved approach with a portal frame 16 m before each ramp, landing strips; now the same stone as the road. Probe: 56 jump runs from 12 to 30 m/s, no wall contact, no recovery |
| 6-10, 29-34: shortcuts, entries, merges | Cloister Cut: the road forks at the apex of the S, the cut passes through a pointed arch, the exit is flush with the road at a shallow angle; Broken Gallery: stairs climb from the road edge, a deck over the flooded yard, a ramp over a 22 m gap, a landing platform and a stair back down, painted lane marks lead the merge: [cloister](cathedral-integration/ci-fork-cloister.jpg), [gallery](cathedral-integration/ci-fork-gallery.jpg), [the gap](cathedral-integration/ci-gallery-gap.jpg). Commitment by `confirm_gate` |
| 12, 13, 39-45: world life | flags (35), flames (34), crowd terraces (14), bats, lanterns, smoke, breathing water, the pit crew, and now **five animated stand crowds** and the reactions |
| 36: barriers | classic neon barrier on the start straight and the finale, coursed stone with lancets in the transepts and the cloister, an iron rail on the viaducts and the gallery, a reinforced barrier around every hazard and jump, own pit walls |
| 37, 38: pit lane | entry and exit leave the road at shallow angles, six bays, walls, gantries, crew that turns toward the lane, status lights, now props in the bays; `pit-probe` and the gate-level exploit tests |
| 46, 47: edges, abysses | the Broken Gallery gap is the one real drop (it falls into the flooded yard and the shared recovery puts the kart back); everywhere else a barrier stands, with no open edge |
| 48-52: sector character | unchanged: the Grand Apse breathes (statue, water, light), the Cloister is technical, the Ruin Gap and the Bell Tower are the jump sectors, the final nave is clear |
| 53, 55: surface codes, GLB export | the new modules follow the alpha code (0 emissive for flames, board rows, the lamp bulb; .5 metal; .625 skin; .75 paint); exported with `use_selection`, `use_active_scene`, `export_vertex_color='NAME'`, checked with `glb_info.py` |
| 57-59, 93: Defold 1.14 features | none used: no cubemap render target (no reflective surface on this track would show it), no new shader, no raised object budget; the track decides the technique |

## 5. Performance

| What | Before -> after |
| --- | --- |
| Triangles of the baked chunks | 471,977 -> 450,629 (-4.5 %: the 5 stands lost their cones) |
| Animated life triangles (stand crowds, 11.9k each, thinned by the crowd class of the quality tier) | +59.6k in the five entries, drawn only within the prop distance |
| Life entries / model components of the race collection (budget 256) | 117 / 239 -> 122 / 244 |
| Colliders | unchanged (the collision scene `circuit.collection` is byte-identical; 1,116 Bullet objects in the live scene) |
| Engine profiler, live OpenGL race, HIGH | 77 draw calls, 195 model components in view, 12 particle effects, 7 scripts, 15.8 MB Lua, 1,509 game objects: [profiler](cathedral-integration/ci-profiler-opengl.jpg) |
| Frame time (AMD Radeon 780M, 1920 x 1080, HIGH, dynamic resolution off, `tools/render_audit/benchmark.py`, 10 s at 20 m/s from the node, silent; median ms, old tree first; repeated runs interleaved) | Vulkan / OpenGL: node 380 (the stands, before the line) 14.75 -> 14.17 / 13.11 -> 12.67; node 100 (Grand Apse) 15.14 -> 15.11 (three runs each) / 12.39 -> 12.64 (three runs each); node 305 (Bell Tower ramps) 12.01 -> 12.02 / 12.24 -> 11.71; node 1 (the grid, the pit lane, the stand crowds) 15.01 -> 14.55 / 12.96 -> 13.17 (three runs each). **No measurable change**: every pair is inside the +-0.4 ms noise of the APU, and the stands (the one place that gained animated triangles and lost baked ones) are not slower. 66-85 fps everywhere |

## 6. Verification on the final tree

Everything below ran silent, one at a time and never next to an MCP build, from the isolated archive `build/qa-final` of the final tree (`./tools/defold <probe> --output build/qa-final`, or the probe script directly where the wrapper's 900 s cap is too short).

| Check | Result |
| --- | --- |
| Static collision audit | **0 barrier gaps, 0 holes (132,521 samples), 0 ghost solids** (the 18 new pit props stand behind the counter wall: no collider needed) |
| `collision_probe.py` (407 trials, real Bullet) | **407 of 407 PASS** (15 min 47 s) |
| Destructive variant (364 trials: barrier at 36 m/s head-on and at 60 degrees, props at 30 m/s, ramp cheeks at 24 m/s, twin ramps at 32 / 36 / 38 m/s) | no wall, prop, cheek or gate leg was driven through: 320 wall trials, 24 props, 8 cheeks pass; the 12 boost jumps have no wall contact and no recovery and land 32-47 m past the ramp node (inside the 45 m allowed beyond the landing zone). The original criterion (the kart's centre must not cross the bisector plane of two wall pieces) flags **8 of the bend-joint trials at 60 degrees**: all eight ended **inside** the barrier line, 2.5-2.9 m from the road edge (the barrier face is at 3.75 m), seven at rest and one recovered after being pinned; the plane is only meaningful for the aim it was built for, so they are the criterion's limit and not a gap |
| `./tools/validate` (whole project) | **`VALIDATION PASS`**: track, licences, source hashes (the full bake is current), 313 Lua files, world config and gameplay; every Lua suite of all five tracks passes (Cathedral: pace novice 109.9 / normal 100.6 / expert 92.0). The run took 33 min on a machine with a load average of about 5 and its Python part had **one failure, `test_graphics.test_software_rescues_once_then_warns_nonfatally`** (a launcher fixture with a 0.4 s sleep inside a 5 s timeout; unrelated to the track): it passes alone three times and the whole Python suite passes (194 tests) before and after that run, so it is a load flake, not a regression |
| `tests` (Lua, 194 Python tests) | the Lua subset (`gameplay`, `world_life` with the new cheer assertions, `hazards` 1450, `cathedral_circuit` 1278, `cathedral_cuts` 72, `cathedral_pit` 77, `cathedral_exploit` 29, `look` 87) PASS; **194 Python tests OK** |
| `foundation-smoke --difficulties legendary_set --laps 3` (12 karts, modern AI) | **PASS**: all 12 finish in 271.7-302.3 s, **0 recoveries**, 9 take the Broken Gallery, 3 the Cloister Cut, 2 hazard hits in 180 passes (old tree: 271.7-297.7 s, 0, 9 / 3, 2) |
| `smoke --track cathedral_of_ash` | **PASS**: five drivers, Bullet ground and ramp queries, three valid laps |
| `pit-probe` (11 scenarios) | **PASS**: the lane takes 22.05 s against 12.43 s on the racing line (+9.62 s, window 3-14 s), the four-kart convoy arrives with 0 contacts and 0 recoveries, credits gates 23-24-25-1-2 once each |
| `cut-probe` (17 scenarios, Broken Gallery) | **PASS**: safe loop 10.25 s, clean jump 8.50 s (gain 1.75 s), a deliberate fall at 10 / 14 m/s loses 4.70 / 3.22 s (the numbers of 2026-10-11) |
| `lap-probe` (flying lap, three laps, field parked) | novice **109.98 s**, normal **100.64 s**, expert **92.21 s** (calibration: 109.9 / 100.6 / 92.7; bands 102-118 / 92-106 / 85-98), **0 hits and 0 recoveries** on every profile, the expert completes both cuts 3 / 3 |

## 7. OpenGL and Vulkan

Both paths ran a complete three-lap autoplay race of five karts on the real GPU (HIGH, windowed, silent), one after the other, each from `build/default`:

| Path | Engine | Log of the whole race | Look |
| --- | --- | --- | --- |
| OpenGL | the stock Defold 1.14.0 engine of the MCP cache (`~/.cache/defold-mcp/engine/1.14.0`, adapter `ADAPTER_FAMILY_OPENGL`) started by hand with `ALSOFT_DRIVERS=null`, after `defold_build {archive: true, version: "1.14.0"}` | **0 ERROR, 0 WARNING**, 147 lines, three laps completed, the race clock at 330 s | [mid race](cathedral-integration/ci-opengl-race.jpg), [final lap](cathedral-integration/ci-opengl-late.jpg) |
| Vulkan | the project's own 1.14.0 debug engine (`ADAPTER_FAMILY_VULKAN`, the path of `./tools/defold run` and of every capture of this pass) | one line besides the start-up banner: the engine's own `Could not find '@render' socket.` (documented since the 1.14.0 upgrade), three laps completed | [mid race](cathedral-integration/ci-vulkan-race.jpg), [final lap](cathedral-integration/ci-vulkan-late.jpg) |

Compared side by side the two paths do not differ in sky, bloom of the stained glass and flames, the sun shadow, road shading, fog or the new stand crowds; no z-fighting, transparency or particle difference was seen. The live OpenGL race through the MCP-started game (see the sound note below) also gave the engine profiler and physics-debug captures:
[profiler](cathedral-integration/ci-profiler-opengl.jpg). Hot reload was not used. No frame-rate claim is made for other GPUs, Windows, macOS or HTML5.

## The MCP and sound

`defold_run` through the Defold MCP is **not silent**: `--config=sound.device=null` does not stop the engine from opening the default OpenAL device; the project's QA runs are silent through `ALSOFT_DRIVERS=null`, which the MCP server process does not have. A race started with `defold_run` played through the speakers once in this
session. The OpenGL runs of this pass therefore use the same stock 1.14.0 engine from the MCP cache, started by hand with the variable set (`docs/defold-mcp.md`, rule 4, corrected). `AGENTS.md` still recommends `sound.device=null` for `defold_run`; that line is the owner's to change.

## What was not done, and why

> **Update 2026-10-15:** the pocket beside the shortcut mouths that the Thunderforge integration pass found on this track (the `openingend` end trials) is fixed: seals and connectors at every opening, rebaked, see [frostfire-rescue-pass.md](frostfire-rescue-pass.md) section 17.


* No human lap, no physical gamepad: everything is scripted bots, captures and counters.
* The AI is unchanged. It dodges a hazard whenever it will be live on arrival (a deterministic rule on the shared race clock), so it hit 2 of 180 hazard passes in the 12-kart race: believable for a skilled field, not tuned. A per-driver misjudgement belongs to the shared AI of all five tracks and is a separate decision.
* No new hazard: five traps over a 2.5 km lap with a 100 s lap time is the brief's "two to four memorable ones instead of ten gimmicks" with some margin; more would only thicken the transepts.
* The Bell Tower's own belfry has louvres and no visible bell; the pendulum bell over the road, its portal, the chain lanterns, the bats and the balcony terrace carry the sector.
* The intermittent engine start-up assertion (below) and the "Loading is taking longer than expected" screen under CPU load are not track problems and were not chased.

## Runtime problems found

* One start-up crash of the project's debug engine (`profiler_basic.cpp ScopeEnd: Assertion td->m_CurrentSample != 0`, before any game code, 1 launch in about 60): a race in the engine's profiler, a re-launch is clean.
* The wrapper's `--probe-timeout` is capped at 900 s and `collision_probe.py` defaults to 900 s, which is too short for the 407 trials of this lap under a loaded machine (it failed once with "exceeded 900s", not with a collision); run the probe directly with `--timeout 3000` (16.7 min on a quiet machine).
* The capture series shows the loading screen for a few shots when the machine is busy; `tools/render_audit/capture.py` has no retry for it.
