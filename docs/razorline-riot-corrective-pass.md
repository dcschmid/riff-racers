# Razorline Riot corrective gameplay, collision and world-life pass (2026-10-13)

Razorline Riot was **not redesigned**: the seven sections and their order, the gates, the six Core Pit presses, the Catwalk Cut with its risk jump, the pit lane's authored numbers, the art direction and the pace are the ones of
[worlds/razorline-riot.md](worlds/razorline-riot.md) (the lap probe reproduces the calibrated times to within 0.1 s, see section 8). The freeze of Round 5 is lifted for this pass only, for a **collision, gameplay and technical-quality problem** (the criteria of the freeze). The pass
reuses the machinery of the Cathedral, Thunderforge and Iron Chorus passes ([handover-track-3.md](handover-track-3.md) section 12, [thunderforge-gameplay-pass.md](thunderforge-gameplay-pass.md), [iron-chorus-gameplay-pass.md](iron-chorus-gameplay-pass.md)): the static collision audit,
the real-engine `collision-probe`, the opt-in corner mitre, the steel variant of `tools/blender/circuit_masonry.py` and the shared hazard runtime. Where the brief asked for something an existing system already did, that system was extended, not duplicated.

How it was done: the old tree was measured first (static audit, `collision-probe`, 14 chase-camera captures, top-down plans of the fork and the pit lane, the lap probe's numbers from the Round 5 evidence), then the track was changed in four rebakes (`./tools/assets build --track razorline_riot`, about 10 minutes
each; one chunk-only bake for a quick look) and driven again by the real engine after each. Everything is generated (`tools/asset_import/tracks/razorline*.py` and the shared builders); no generated file was edited by hand. No new Blender module was needed: every new piece of hardware
is an existing kit module placed by data (see "What was not done"). The Defold MCP was used for the OpenGL run, the engine log, physics debug and profiler (`version: "1.14.0"` on every call, archive builds only, never next to a wrapper build).

## 1. Collision problems found and fixed

The static audit (`python3 tools/asset_import/collision_audit.py razorline_riot`) found on the old data **28 gaps in the barrier** (0.6-1.72 m: one box per node on the outside of a bend), **14 nodes with holes in the raised road** (19,739 samples: the wedge-shaped hole on the outside of every bend of the bridge
and the descent) and **43 ghost solids** (solid-looking props in the drivable area without a collider). It reports **0 / 0 / 0** now (19,702 samples), and the real engine agrees: `collision-probe` went from 286 of 286 trials (it can only test what has a collider) to **305 of 305** (229 wall trials, 37 props, 3 ramp bodies, 36 jump trials).

| Found | Cause | Fix |
| --- | --- | --- |
| 24 barrier gaps and 14 holes in the raised road (bridge, descent, the Catwalk's kinks) | one slab / box per node, each rotated to its own segment: a wedge on the outside of every bend | `corner_miter=True` (opt-in, shared `track_geometry.mitre`); deck-only collision under raised runs |
| 4 barrier gaps of 0.7-0.78 m, and a visible jog of the barrier line, at the bridge into the Core Pit and the last corner into the start straight | the road width and the shoulder changed in one step from one section to the next (up to 1.3 m of barrier line in one node) | `soften()` in `razorline_riot.py`: the barrier line (half the road plus the shoulder) never steps by more than 0.6 m from one node to the next; the shoulder grows toward the narrow side, widths, nodes and gates are untouched (pinned by `tests/razorline_circuit.lua`) |
| the **three bridge arches** (A-frames at the deck edge) had legs and struts on the deck shoulder with no collider | a hero structure placed with `spans=True` (no clearance rules, no boxes) | boxes measured from the module (`ghost_colliders.local_boxes`) and trimmed to the shoulder (`razorline_dress_bridge.arch_boxes`): the asphalt stays free by 0.15 m |
| the ends of the **parapet trusses** reached into the barrier line on the tight bends of the deck | a straight 20 m module on a curved barrier line leaves it by L^2 x curvature / 8 on the inside | `outset()`: measured, the first 25 cm step at which both ends clear the barrier |
| **pit apron props** (case stacks, a tyre stack) stood free, turned by 35 degrees, half in the stop zones, with no collider; two **pit wall noses** lay across the lane tail | decoration placed as if nothing could touch it; the nose took the heading of the 2 m connector at the end of the wall | `apron_prop`: flush against the counter wall, aligned, one box measured from the GLB, out of the stop zones; the crew stands 0.35 m off the wall (the kart sphere is held 0.85 m away by it); the noses lie on the wall line |
| the **Riot Kicker's** ramps were flat wedges on the asphalt (nothing under them) and the strip between them was 2.6 m | see section 3 | steel bodies with solid cheeks, a 4.6 m free strip between them |
| the hanging **ballast blocks** of the Core Pit hung with their undersides at 1.76 m, level with the kart's head | the module hangs from the roof rig | lifted by 0.5 m (`CHAIN_LIFT`): overhead, not an obstacle at head height |
| props sharing one spot: a banner pole inside a chevron post, a burner pylon in the middle of a parapet truss, an ad board behind a post | the barrier-line props are placed with `spans=True`, which skips every clearance rule | `crowded()` keeps them 1.2-1.4 m clear of every landmark placed before them |
| the climb and the descent of the Catwalk Cut (30 audit footprints) | not a defect: the deck plate of a sloped module rises 1.5 m across the module, so the flat slab of the audit always contains it; lamp posts at the corners and a rope above kart height are what stands on it | `razor-cut-climb` is listed in `collision_audit.GHOST_OK` with that reason; the `cut-probe` drives the whole deck |

**Invisible colliders.** Every one of the 40 landmark collision boxes was checked against the geometry of its GLB (vertices within 0.6 m of the box): none encloses empty space. The generated colliders each have their visible counterpart: the barrier (visible modules on the same line), the deck under the shoulders, the pit walls, the steel
ramp cheeks and the pit apron props. The only unseen solids that remain are the four pit walls of the machinery pit under the Catwalk's gap (they close the walled bay a short jump falls into; the bay's visible rim is the module).

## 2. Hazards (two mechanisms, the presses and the riot pyro)

`tools/asset_import/tracks/razorline_hazards.py`; all on the 176 BPM beat grid (one beat 0.341 s, twelve beats = 4.09 s), none on a gate or within two nodes of a respawn, none on a shortcut, each telegraphed for more than a second, each with more than 4.4 m of road free, none an instant loss.
The footprint of each is painted on the road (a dark field with a red-orange hatch, `circuit_masonry.hazard_marks`) before anything moves, the same shared clock drives gameplay, visuals and audio, and the AI dodges to the free lane only when the hazard will be live on arrival.

| Hazard | Where | What it does |
| --- | --- | --- |
| **Core Pit presses** x6 (unchanged: frame, ram, lamp, creep) | three rows of two, half a cycle apart, a free half every time | a press down is solid on the 6.5 m next to its wall. Row C moved one node (5 m) down the road: it stood two nodes behind gate 16, so a kart recovered at the gate came to rest ten metres before a live row |
| **Riot pyro** (`burst`, cue `flame`) x2 | KNIFE ALLEY, the two short links between the flicks: one jet on the **inside** of the following bend (it guards the apex), one on the **outside** (the line a driver takes into the flick), half a cycle apart | a nozzle plate in the road edge (an Iron Chorus kit module, hazard frame, glowing manifold), a gas rack behind the barrier, a blinking beacon 8 m ahead. A pilot flame and the beacon announce it for 1.02 s, then a column of fire stands on the plate for about a second. Not solid: a hit costs 15 % of the speed and kicks the kart 3 m/s toward the middle of the road |

Not built: a third mechanism (an industrial arm, a pendulum or a sliding plate in the Core Pit, anything on the ring or the bridge). The Core Pit already has six presses and its ballast chains; the bridge is the speed hero moment and the ring is the flow section (the brief's rhythm); a second site of the same kind would
only thicken the Core Pit. The Catwalk's risk jump is the third source of danger of the lap (a machinery pit with fire under a 22 m gap).

**AI.** Lap probe (three profiles, the field parked): **0 hazard hits and 0 recoveries** on every profile. The 12-kart field of `foundation-smoke` (legendary set, three laps, real Bullet): all twelve finish with **0 recoveries**, 10 of 12 take the Catwalk, 0 ticks on lane-only ground;
**11 hazard hits in 288 passes** of a hazard (seven by the first jet, two by press B1, two by press C2; the same driver twice in three laps at most, never twice in one lap). The AI of Iron Chorus takes none; here the jets sit between two bends that are 10 m apart and a bot cannot always change lane in
time. A hit costs 15 % of the speed (the jets) or a bump (a press); it did not lose a race by itself, and the field's finish spread (216.8-234.9 s) is that of Round 5.

## 3. Shortcut, risk jump and ramps

| Part | Before | After |
| --- | --- | --- |
| **Entry** | a dark plate with an orange outline and striped posts laid on the main road | the road splits: two dashed yellow edge lines and a yellow arrow every 8 m painted into the asphalt lead the lane to the deck (`circuit_masonry.fork_marks`), the barrier ends in a yellow and black terminal either side of the opening (`terminals`), the deck starts where it leaves the road with kerbs and glow lines, no plate lies on the asphalt |
| **Kinks** | 1.4 m and -1.2 m over 2 m and 7 m (35 and 55 degrees): the deck pieces and their kerbs met at visible corners | 0.8 m and -0.7 m at 15 / 22 m (under 20 degrees): the deck reads as one ribbon |
| **Coplanar overlap** | the deck lay exactly at the asphalt level where the two overlap, which the old kit plates hid | the flush deck lies 2.5 cm above the asphalt (`FLUSH`), a kart rides over it without noticing, nothing flickers |
| **Ramp, gap, landing** | kit modules on the generated deck: climb (20 m, 3 m rise), ramp, 22 m gap over the machinery pit, landing platform with a torn rim, descent | unchanged: these were already built as parts of the track |
| **Merge** | the same plate on the road | the descent ends flush at the road edge, the road is painted with the same lane marks pointing along the route, the barrier ends in terminals |
| **Riot Kicker** (twin ramps on the start straight) | flat wedges on the asphalt, a 2.6 m strip between them | steel bodies with solid cheeks, blue edge = the safe ramp, red-orange edge = the risky one, a repaved approach with a hatched gore; the ramps were moved 0.8 m apart: the free strip between the two bodies is 4.6 m (a `late` pit-probe pilot on the racing line clipped a cheek at 22 m/s in the 2.6 m strip) |

**The route's entry is confirmed at the fourth route gate** (the second kink, 22 m along the chord, 11 m from the safe loop) instead of the third (the first kink): with the kinks eased from 1.4 m to 0.8 m the first kink stands only 6.9 m from the loop and a kart on the outer lane of the loop could still
cross it (`tests/razorline_cut.lua` found it: "a kart on the safe loop never enters"). The polish probe's pilot (`game/main/polish_probe.lua`) steered at the first gate while a confirm-gated route was still pending; it follows the gates in both states now (a route without `confirm_gate` behaves as before).

**Measured** (`./tools/defold cut-probe --track razorline_riot`, real engine, 17 scenarios, all as expected, the numbers of Round 5 to the hundredth): the safe loop **9.43 s**, a clean jump **7.27 s** (gain 2.16 s, the contract is 1-6 s), a deliberate fall at 10 m/s recovered at once 13.90 s (loss 4.47 s), at 14 m/s 11.70 s: falling on purpose is
never faster than the loop. 18 / 22 / 25 m/s and a boosted 25 m/s land, 10 and 14 m/s do not, a heading error of 0.12 rad misses, 0.04 rad is forgiven. A kart that falls short returns to the safe loop without checkpoint credit (`runtime.respawn`, `failed:recovery`).

## 4. Pit lane

Entry (the road splits with orange dashed lines, a PIT ENTRY gantry and a PIT board), the pit wall, the six bays, the exit merge over 62 m and the anti-exploit contract were already continuous and are unchanged: the lane is longer than the racing line it replaces (352 m against 299 m) and loses 8.93 s against it (`pit-probe`, window 3-14 s), it credits the gates 22-23-24-1-2 in
lap order, once each (`tests/razorline_pit.lua`, `tests/razorline_exploit.lua`). What changed: the apron props are solid and flush (section 1), the nose pieces lie on their walls, the status lights blink (red at the entry, green at the exit), three mechanics turn toward the lane (section 5). No pit-stop mechanics, no crew AI, no speed limit.

## 5. Background life (a few large motions, most of the world at rest)

`tools/asset_import/tracks/razorline_dress_life.py` (the model-component budget of the race collection is 256: life entries + chunks + 98 reserved = 251 of 256 now):

| Motion | Count | How |
| --- | ---: | --- |
| **slewing cranes** on the skyline (the Razor Bridge, the arena, the ring) | 3 | `tf-far-crane` under its own catalog key, a yaw sweep about the tower, one swing every 30-50 s; `deco_rank` .10-.18: they run from the lowest quality tier that has any deco |
| **waving banners** on the start straight | 5 | the existing `riot-banner-a/-b` modules as flags (a yaw sweep about the pole, speed and phase differ per flag) instead of static landmarks |
| **stage lights**: blinking beacons beside the straight, phase-shifted along it | 6 | `blink`, a chase toward the gantry |
| **pit crew** turning toward the lane | 3 | the mechanics of three bays, `sweep` |
| **pit status lights** (red entry, green exit) | 4 | `blink` |
| **smoke plumes** on three skyline stacks | 3 | the generic `smoke-plume`, a scrolling column on the chimney top |
| presses, flame jets, press lamps | unchanged / 2 | the hazards' own clock |

The model budget paid for it: the bright core of the small pylon flames is dropped for two of three (20 of 44 cores kept; the big flames of the gantry, the blade braziers and the citadel keep theirs). `model.max_count` in `game.project` was **not** raised (a `game.project` decision; Defold 1.14.0 would allow it): the
additional objects were not needed for what moves. Crowd: the four bobbing riot terraces of the finale, the detour and the ring are unchanged; the grandstands of the arena and Knife Alley have their static crowd of individual people and no room for animated terraces beside them.

## 6. Graphical glitches found and fixed

The old kit plates lay on top of the new generated deck at the mouth and the kinks, doubled every kerb and flickered where their skirts met the deck (z-fighting at a kerb face); the sharp kinks left visible corners; three pairs of props shared one spot; the hanging ballast blocks stood at head height; the barrier line jogged by up to 1.3 m at two section boundaries.
A **53-capture chase-camera sweep** (every 7th node, 16 m/s, from the unchanged Defold build of the pass) shows no z-fighting, floating prop, open seam or black hole at that scale.

## 7. Performance

| What | Before -> after |
| --- | --- |
| Triangles of the 14 node chunks + ground + far field | 1,813,866 -> 1,793,266 (-1.1 %) |
| Colliders in the generated scene (budget 1400) | 1,172 -> 1,110 |
| Model components of the race collection (budget 256: life entries + chunks + 98) | 255 -> 251 |
| Active scripts, objects | no new script; the new life entries are native `sweep` / `blink` animations (cranes, flags, lights, crew) and three scrolling plumes |

**Frame time on the real GPU** (AMD Radeon 780M, RADV and the OpenGL driver, 1920 x 1080, HIGH, dynamic resolution off, `tools/render_audit/benchmark.py`, 12 s at 20 m/s from the node; median / p95 in ms, the old tree first):

| Node | Vulkan | OpenGL |
| --- | --- | --- |
| 1 (start straight, pit lane, Kicker) | 9.38 / 12.87 -> 9.58 / 13.08 | 6.87 / 9.70 -> 7.14 / 10.04 |
| 100 (Razor Bridge) | 6.77 / 9.10 -> 6.72 / 8.86 | 5.30 / 7.14 -> 5.29 / 7.16 |
| 190 (Core Pit exit, the Catwalk fork ahead) | 8.44 / 11.76 -> 9.19 / 12.74 | 6.23 / 9.62 -> 7.62 / 10.42 (four interleaved repeats: 6.71 -> 7.18) |
| 350 (finale, pit entry) | 10.64 / 14.32 -> 10.82 / 14.27 | 7.78 / 10.56 -> 8.07 / 10.75 |

Everything is at 91-182 fps. Node 100 is unchanged, nodes 1 and 350 move by 0.2-0.3 ms; **node 190 is 0.45-0.75 ms slower** and stays so in repeated, interleaved runs (the noise of the APU is about +-0.3 ms). The new life entries are not the cause: a build of the final tree without them (cranes, flags, stage and status lights, plumes, crew) measures the same 7.17 ms. What
remains are the static changes of the stretch (the steel road features and painted footprints, the lifted ballast chains, the fork); the triangle count there fell, so it is a material / overdraw effect that this pass did not chase further. The slowest frame of a window (21-42 ms against 12-25 ms) is the start-up hitch of the first seconds in every `final` run and not a stutter in the stretch.

**Profiler.** The engine's own overlay (`defold_engine_command toggle_profile`, OpenGL, HIGH, the start grid with eight karts): 252-267 draw calls, 220 model components, 26 particle effects (the emitter budget of `fx.lua` holds), about 1,600 game objects, 2,198 Bullet collision objects, 526 MB, 11-14 MB of Lua memory; the race
itself at 1,280 x 720 with vsync off ran at about real time (5 laps, 6:27 of race clock, in about 7 minutes of wall time). A software-rasterizer profile (Xvfb) was not used: it is not a GPU result.

## 8. Verification

Everything below was run on the final tree (after the last bake and the cleanup of the retired module), from isolated archives (`./tools/defold <probe> --output build/rr-final`), one at a time and never next to an MCP build. The old-tree numbers come from the same probes on the unchanged tree.

| Check | Result |
| --- | --- |
| Static collision audit (`collision_audit.py razorline_riot`) | old 28 barrier gaps, 14 nodes with holes in the raised road, 43 ghost footprints -> **0 / 0 (19,702 samples) / 0** |
| `./tools/defold collision-probe` (real Bullet: walls, props, bodies, jump cheeks) | old 286 of 286 (25 props) -> **305 of 305 PASS** (229 wall, 37 props, 3 bodies, 36 jumps) |
| `./tools/validate` | **exit 0**: track, licences, source hashes, 313 Lua files, world config and gameplay; `RAZORLINE CIRCUIT PASS` 976, `CUT PASS` 71, `PIT PASS` 77, `EXPLOIT PASS` 37 assertions; **194 Python tests OK** (`RazorlineAuditTest` 9 of them) |
| `./tools/defold smoke --track razorline_riot` | **PASS** five drivers, three valid laps, Bullet ground and ramp queries |
| `input-smoke`, `polish-smoke` | **PASS** (keyboard start, drift, boost, pause, recovery, restart), **PASS** (Solo traversal and paid Amplify on the pending route: the probe's pilot was adapted, section 3) |
| `cut-probe` (17 scenarios), `cut_gamepad_probe` (5), `pit-gamepad-probe` | **PASS**: safe loop 9.43 s, clean jump 7.27 s (gain 2.16 s), falls 13.90 / 11.70 s; the virtual pad drives Knife Alley (three variants, 0 walls), the entry and the jump (landing impact 10.4) and the pit lane (gates 22-23-24-1-2-3, 0 walls) |
| `pit-probe` (11 scenarios) | **PASS** (the `late` scenario failed once on a Kicker cheek, section 3): lane 21.83 s against 12.90 s on the racing line (+8.93 s, window 3-14 s), 0 recoveries, the 4-kart convoy arrives with 0 recoveries |
| `lap-probe` (flying lap, three laps, field parked) | novice **85.62 s**, normal **78.23 s**, expert **72.17 s** (`catwalk_cut=3/0`); 0 hits, 0 recoveries (Round 5: 85.63 / 78.26 / 72.18) |
| `foundation-smoke --difficulties legendary_set --laps 3` (12 karts, real Bullet) | **PASS**: all finish (216.8-234.9 s), 0 recoveries, 10 of 12 take the Catwalk, 0 ticks on lane-only ground, 11 hazard hits in 288 passes |
| **OpenGL, Defold MCP** (`defold_build {archive: true, version: "1.14.0"}`, `defold_run {build_first: false}`, stock 1.14.0 engine, HIGH, windowed, vsync off) | a complete 5-lap race of eight AI karts, **0 `WARNING` / `ERROR` lines** in 7 minutes (the game log has 28 lines), results screen reached; the hot reload was not used |
| **Vulkan** (the project's 1.14.0 debug engine, RADV, windowed 1280 x 720, HIGH, `racing.autoplay=1`, 400 s) | the only log line besides the start-up banner is the engine's own `Could not find '@render' socket`; no emitter warning, no script error |
| Physics debug (`racing.physics_debug=1`, `graphics.max_debug_vertices=400000`) | the ramp bodies with their cheeks, the barrier along the bridge and a case stack of the pit apron with its own box coincide with what is drawn: [kicker](razorline-corrective/rr-physics-kicker.jpg), [bridge](razorline-corrective/rr-physics-arch.jpg), [pit apron](razorline-corrective/rr-physics-pit-apron.jpg) |
| Chase-camera sweep (every 7th node, 53 captures) | no z-fighting, floating prop, open seam or black hole at that scale |

![the fork before](razorline-corrective/rr-before-fork.jpg)
![the fork from above](razorline-corrective/rr-after-fork-overview.jpg)
![the fork from the side](razorline-corrective/rr-after-fork-side.jpg)
![the risk jump: the gap](razorline-corrective/rr-after-gap.jpg)
![the merge](razorline-corrective/rr-after-merge.jpg)
![the Riot Kicker](razorline-corrective/rr-after-kicker-overview.jpg)
![a riot pyro jet, live](razorline-corrective/rr-jet-live.jpg)
![the press footprints of the Core Pit](razorline-corrective/rr-core-pit-hazard-field.jpg)

## What was not done, and why

> **Update 2026-10-15:** the pocket beside the shortcut mouths that the Thunderforge integration pass found on this track (the `openingend` end trials) is fixed: seals and connectors at every opening, rebaked, see [frostfire-rescue-pass.md](frostfire-rescue-pass.md) section 17.


* No human playtest and no physical gamepad (everything is scripted bots, captures and counters; the virtual-gamepad probes drive the pit lane and the shortcut).
* No new Blender modules. The Blender MCP was needed twice and was not the limiting factor: a flag, a crane, a beacon, a plume and the pyro hardware already exist in the kit and were reused under Razorline's own catalog keys (an entry belongs to one race collection). A modelled third hazard (a swinging steel ballast) was
  weighed and left out, see section 2.
* No Cubemap render targets (no reflective surface here would show them), no raised object budget, no new shader.
* The 11 AI hazard hits of the 12-kart field are not tuned away (the shared AI is not Razorline's to change).

## Where things live

| What | Where |
| --- | --- |
| Track spec (mitre, steel palette, ramps, press row C, respawn windows, `soften`) | `tools/asset_import/tracks/razorline_riot.py` |
| Hazards and their hardware | `tools/asset_import/tracks/razorline_hazards.py`; fairness `tools/validation/expanded.py`; test `tests/razorline_circuit.lua` |
| Catwalk deck (flush height, kinks) and its dressing | `razorline_cut.py`, `razorline_dress_cut.py` |
| Bridge arches, trusses | `razorline_dress_bridge.py` (`arch_boxes`, `outset`) |
| Pit | `razorline_dress_pit.py` (`apron_prop`, noses, crew, status lights) |
| Background life | `razorline_dress_life.py`; `game/core/environment/life.lua` (deco classes); catalog keys in `assets/presentation.json` |
| Collision audit, test | `tools/asset_import/collision_audit.py` (`GHOST_OK`), `tests/test_collision_audit.py` (`RazorlineAuditTest`) |
