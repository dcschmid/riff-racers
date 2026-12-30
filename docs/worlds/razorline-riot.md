# Razorline Riot (Thrash / Speed Metal, 176 BPM) — V2 / Polish 3

Registry id `razorline_riot` · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/razorline_riot.py` (layout, gates, pads,
hazards, shortcut) and `tools/asset_import/tracks/razorline_dress.py` (scenery, animated life, light pools).

> **V2 FULL REBUILD (2026-10-08).** The first Razorline (1119 m rounded rectangle, Breakneck Gates, Pit Dive) was replaced by a new
> 1.9 km lap built around the *Razorline Riot overview* concept art: a riot arena under a RIFFCHARGED gantry, a knife-curve alley, a
> raised steel bridge, a roofed press pit, a catwalk shortcut, a painted driftwall ring and a flaming finale. Only the track id,
> the Thrash identity (176 BPM, crimson/black dusk), the registry slot and the shared systems were kept. Iron Chorus was not touched.

> **V2.1 POLISH (2026-10-09).** Layout, laps, gates, hazards, routes, AI and pace are unchanged; this pass is art only. The audit of the V2
> lap (arena, alley, breakneck, bridge, core pit, catwalk, ring, finale) found a thin outer ring (road + barrier + black backdrop), a bridge
> that read as a road on a platform, a core pit that was walls and signs, one repeated spiky skyline and a confetti-coloured crowd. The pass
> added three environment depths instead of one, a hero structure for the bridge, machine variety for the core pit, a mixed industrial
> skyline, calmer crowd clothing and a recoloured, brighter dusk fill. Details: "Polish pass V2.1" below; the new modules are in the kit README.

> **POLISH 3 (2026-10-09).** Not a rebuild: the seven sections, their order, the gates and every number outside the Catwalk Cut stayed. The pass
> turned the shortcut into a real risk / reward feature with a **risk jump over a machinery pit**, replaced the grandstands and the Knife Alley
> platform with versions whose crowd is made of individual people, hung chains and ballast blocks in the Core Pit roof, lifted the near-black
> share of the kit from 26 % to 6 %, and added the review and test tooling for jumps (`cut-probe`, `tests/razorline_cut.lua`). Details: "Polish pass 3" below.

> **ROUND 4 (2026-10-09): PIT LANE.** Not a new section and not a gameplay system: the infrastructure for pit stops. A service lane (the "Underground Riot Service Area") leaves the Riot Finale before
> the last chicane, loops outside the last corner and runs beside the start straight with six service bays (twelve since 2026-12-08); it is part of START / RIOT ARENA + FINALE. The racing line, every gate, hazard,
> route, pace band and the Catwalk Cut are unchanged. No speed limit, no stops, no service, no AI use: only the lane, its hooks and its anti-exploit contract. Details: "Pit lane" below.

> **FINAL / FROZEN (ROUND 5, 2026-10-10).** Razorline Riot is the second finished Metal demo track. Layout, the seven sections, the gates, hazards, the Catwalk Cut with its risk jump, the pit lane, the kit, lighting, crowd and skyline are done:
> from now on the track changes only for a **bug, a collision, AI, performance or gameplay problem, the real pit-stop task (it may extend the pit lane hooks, not rebuild its geometry) or an engine compatibility issue**, and never for taste
> (no more art passes, no re-laid curves for a second of lap time). What Round 5 found and fixed, the final numbers and what could not be measured are in "Round 5" below; the evidence is in `docs/verification.md`. After any such fix run
> `./tools/validate`, `./tools/defold cut-probe` / `pit-probe` / `smoke` (and `lap-probe` and `foundation-smoke` if a route, the AI or a gate was touched).

> **CORRECTIVE PASS (2026-10-13).** The freeze was lifted for a collision, gameplay and technical-quality problem: [../razorline-riot-corrective-pass.md](../razorline-riot-corrective-pass.md). Layout, sections, gates, the six presses, the Catwalk Cut's
> numbers and the pace are unchanged (the lap probe reproduces the calibrated times to within 0.1 s). New: the corner mitre and a barrier line that never jumps (0 barrier gaps, 0 holes in the raised road, 0 ghost solids; `collision-probe` 308 of 308), solid arch legs,
> pit apron props and ramp bodies, **two riot pyro jets in Knife Alley** next to the Core Pit presses, the steel variant of the road features (a painted fork and merge for the Catwalk Cut, steel ramp bodies for the Riot Kicker, painted hazard footprints), and a few large
> background motions (three slewing cranes, waving banners, a chase of stage lights, a turning pit crew, status lights, smoke on three stacks).

> **RIOT CITADEL (2026-10-11).** The Blade Line (the 178 m start straight) had no destination. `riot-citadel.glb` (5,880 triangles, scaled .5: 61 m wide, 59 m tall) is a gothic-industrial fortress with a bone
> skull between two razor blades, lit towers, crane jibs and two burning smokestacks, standing in the infield 260 m from the grid, a little left of the straight's axis and facing down it. It is a landmark only:
> no road, gate, collision, AI or pace data changed, and no other prop was displaced. Placed by `riot_citadel()` in `razorline_dress.py`; see [../RENDERING_2_0.md](../RENDERING_2_0.md#landmark-pass-2026-10-11).
>
> **RENDERING 2.0 LOOK (2026-10-10).** Art direction only, no geometry: `environment.look` in `razorline_riot/overlay.lua` gives the night its finish (exposure .95,
> contrast 1.20, red-orange bloom of the emissive neon, violet shadow tint, vignette .22, red rim light, neon sheen on the asphalt). Embers and smoke rise above
> the 47 flame pylons. See [../RENDERING_2_0.md](../RENDERING_2_0.md).

A clockwise, pear-shaped lap that starts bottom-left heading north (the HUD shows the section names briefly when a racer enters them):

| # | Section (HUD name) | Nodes | Length | Peak height | Normal bot | Character |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 1 | RIOT ARENA | 1-31 | 182 m | 0 | 7 s | 178 m start straight between scaffold stands, burner pylons, banners and speaker towers, the Riot Kicker (twin ramps) and the RIFFCHARGED gantry over the line |
| 2 | KNIFE ALLEY | 32-70 | 191 m | 0 | 9 s | six rapid direction changes (r 22-26 m, 14-16 m wide, drift) between riot walls with crowd platforms; chevrons on every flick |
| 3 | RAZOR BRIDGE | 71-144 | 402 m | 8 m | 16 s | swing north-east, climb to a raised 11-12 m wide steel deck (W-piers every 20 m), a left kink, an S-flick, the 11 m neck under the arches, a right bow, an S-flick and the long descent |
| 4 | CORE PIT | 145-221 | 401 m | 0 | 17 s | the descent into the pit, a portal, a roof that turns the complex into a tunnel, three hanging-press rows, a left-right squeeze and a closing kink between machine walls |
| 5 | OVERDRIVE DECK | 222-254 | 154 m | 3 m (route) | 7 s | the safe loop swings out and back in three drifting arcs; the shortcut crosses the infield on a narrow raised deck and jumps a 22 m gap over a machinery pit (route name OVERDRIVE DECK since Sprint 6 R02-T06) |
| 6 | DRIFTWALL RING | 255-328 | 347 m | 0 | 12 s | three big fast sweepers (r 96-150 m) along the painted driftwall: flow; a shallow loop to the outside with the **Cutline Alley** as its chord (Sprint 6 R02-T05) |
| 7 | RIOT FINALE | 329-374 | 226 m | 0 | 9 s | a straight, a fast flick, a knife chicane, the last corner and the line |
| 0 | START GRID | 375-380 | 36 m | 0 | 1 s | grid below the gantry |

380 nodes, 1940 m (372 nodes and 1906 m before the Cutline Alley loop of Sprint 6 R02-T05; nodes from 297 on moved by +8, dated sections below keep the numbers of their day), 24 gates, 53 respawns, 12 spawns; 8 m peak (the bridge), steepest grade 6.7 % (limit 12 %; 10.2 % before the flow pass below), no overlapping roads and so no
`crossings`. The road is 11-18 m wide (neck 11 m, start 18 m) with 1.4-3 m shoulders; the barrier line hugs the narrow sections (`SHOULDER`
in the spec). Palette: asphalt `[.27 .27 .32]`, crimson/white kerbs, plum ground; lighting is a rose-magenta dusk key with violet shade
(`overlay.lua`).

## Flow pass (Sprint 6 R02-T01, 2026-12-15)

Only the height profile of the Razor Bridge changed; the plan view, the node count (372), widths, speed caps, gates, hazards, pads, the Catwalk Cut and the pit lane are untouched.
Before, the climb (nodes 70-98) ended in a 14 m stretch at 10.2 % that stopped dead at the crest (node 98, a 10.2 point grade step at a 26 m/s cap, two nodes before `bridge_boost`), and the
descent (nodes 144-175) switched from -2.7 % to -7.9 % at node 163 and stopped dead at its foot (node 175). Now each is one profile (`ease_grade` in `layout_path.py`, shared with Iron Chorus):
the grade ramps in over `GRADE_EASE` = 30 m, holds and ramps out over 30 m, between the same end heights (0 and `BRIDGE_HEIGHT` = 8 m). Climb 6.7 %, descent 6.0 %, the largest grade step
of the lap 1.3 points (before 10.2). A flight check on the node height line (controller ground rule) found no airborne tick before or after at 24-38 m/s: this smooths the shape, it did not fix a hop.
The bridge dressing follows the heights: its parapet trusses, piers and bents start where the deck is 1.1 m above the terrain (`DECK_MIN`), which now happens earlier on the climb (the truss row starts at node 77 instead of 81)
and the deck is low sooner on the descent (the row ends at node 168 instead of 172), so the whole row shifts about four nodes toward the start. Evidence: `REPORTS/R02-T01_TASK_REPORT.md` of the Sprint 6 track package.

## Thrash light pass (Sprint 6 R02-T02, 2026-12-15)

Palette keys of the track: Black, Hazard Yellow, Crimson, Cold Steel. Genre language that already stands: skull gantry with the RIFFCHARGED board, container PA walls, red/white curbs,
flame towers, searchlight fans in the sky, 13 blinking `razor-beacon` lamps (the start-straight chase and the pit lights). This pass adds only light: six pools in `light_pools()`
(`tools/asset_import/tracks/razorline_dress.py`, 30 -> 36 in `track.json`), two per area, no geometry, no life entry, no code.

| Area | Pool | Colour | Where |
|---|---|---|---|
| Entrance | 1 | Crimson | start straight, left of the barrier, node 20 |
| Entrance | 2 | Hazard Yellow | right of the barrier at the Knife Alley braking point, `alley_start` - 4 |
| Setpiece (Razor Bridge) | 3 | Cold Steel | over the middle of the climb, between `bridge_top` and `razor_neck`, 6.5 m above the deck |
| Setpiece (Razor Bridge) | 4 | Hazard Yellow | right of the barrier where the deck turns down, `bridge_descent` + 4 |
| Finish | 5 | Hazard Yellow | right of the barrier on the approach to the knife chicane, `ring_end` + 20 |
| Finish | 6 | Crimson | over the last corner into the arena, `finale_chicane` + 10 |

Rules kept: every pool is a static glow (no blink, no strobe), so nothing here depends on the reduced-flashing switch; the existing `blink` beacons still obey it
(`game/core/environment/comfort.lua`). Four pools stand outside the barrier; the two over the road (bridge climb, last corner) hang 6 m above the deck. No pool was placed at a hazard lamp, a landing or a pit sign, and `tools/validation/warning_shots.py` measures the Razorline warning lamps unchanged (3339 / 1840 changed pixels before, 3337 / 1846 after). The cold-steel pool on the bridge is the strongest change (a visible white-blue pool on the deck in heavy rain); its intensity is the single number 1.0 in `light_pools()`.
Priorities are 2.5-2.6, under the start gantry (3.4), so the shader (nearest six by priority-weighted distance) never prefers them over it. The music entry is the same restrained
shading as the older pools; no beat code was added (Sprint 17 owns that). The pit lane's own pools are untouched.

## Container stage (Sprint 6 R02-T03, 2026-12-15)

A second hero landmark next to the Riot Citadel: `riot-container-stage.glb` (57.0 x 23.4 x 23.0 m, 10,492 triangles, one `Surface` material, alpha codes 0 / .5 / .75, origin on the ground at the footprint
centre, front +Z), modelled in the live Blender MCP session (own geometry, no third-party asset, registry entry `razorline-riot-container-stage-r02-t03`; no `.blend` master, the GLB is the source of truth, as for the citadel).
It carries the art-direction wording for this track in one piece: two tiers of ribbed shipping containers (crimson, black, cold steel, hazard yellow) with a stepped apron shifted 3 m, diagonal hazard stripes and
two warning triangles; a 6 x 3 LED backdrop whose red panels run on a diagonal; an **asymmetric** amp wall (tall stepped stack on the left, wide low stack with a bass horn on the right); a box-truss roof
on two lattice towers with hanging line arrays and par cans; four red/black LED columns of different heights; four sirens (red left, hazard yellow right); a grated fan zone with a crowd barrier.
Everything glows statically (emissive alpha 0, no animation, no blink), so nothing in it needs the reduced-flashing switch.

Placement (`riot_stage()` in `tools/asset_import/tracks/razorline_dress.py`, placed after the skyline so the seeded background streams keep their positions): centre (160, -140), front turned north to (160, -83), yaw 0, in the open ground south
of the finale straight, 49 m from the road centre; the nearest corner of its footprint stands **38.5 m from the road edge** (about two and a half road widths) and 41.8 m from the pit lane, so it has **no collider** (like the citadel; the drivable area and the barrier
line are unchanged). The only thing displaced is the midground silo `mid_silos_5` that stood in its footprint; nothing else moved and `life.json` is unchanged. Only background fillers (`mid_`, `skyline_`) may be cleared; any other item in the footprint aborts the layout.
Site choice is measured, not guessed (`visibility.py`, kept with the task evidence): a line-of-sight model with every landmark footprint as a blocker and the eye 4 m above the road asks how much of the stage front (9 x 6 sample grid, 0-23 m) a driver sees.
The first two sites failed: an infield site north of the finale straight is hidden by the 10 m grandstands (0 nodes), and a site outside the Driftwall Ring is hidden by the ring walls and stands at driver height (screenshots show only the top). The chosen site is seen from **54 road nodes (269-324, about 265 m of the ring exit and the finale straight)**, with at least 35 % of the front face visible; it
is no sight blocker (it stands beside the road, not ahead of it), does not stand in front of the pit lane or the start gantry, and sits behind the finale grandstands and the crowd barrier. Load: +7,348 triangles in chunk `c13_finale` (207,392 -> 214,740: +10,492 stage, -3,144 silo), no new model component, no life entry.

## Grandstand crowds (Sprint 6 R02-T04, 2026-12-15)

> Superseded on 2026-12-23: people and stands were rebuilt (`tools/asset_import/crowd_build.py`), every fan moves on their own, the stands no longer contain people. See [crowd-lod](../crowd-lod.md). The placement below still holds.

Inventory (track data, not the picture): 43 scaffold grandstands (`riot-stand-e` 23, `riot-stand-f` 20; 14,154 / 14,808 triangles, six tiers of 13 individual fans each), 2 `riot-stand-g`, 13 `riot-alley-stand` (Knife Alley),
6 `razor-pit-stand`, 4 `riot-core-wall-fans` and four animated terraces `crowd-riot-a/-b` (life entries, 2 draw calls). All stands are baked into the circuit chunks: no draw call of their own, always full detail, 733,278 triangles of the 800,000 budget
(`tools/validation/crowd_contract.py`, unchanged). Along the lap the 43 stands are: arena 16 (nodes 1-31, both sides), ring 11 (behind the driftwall, one side), finale 12, grid 4; the alley platforms 13 (Knife Alley), the pit stands 6 (nodes 5-8 and 364-372).

Findings: all 43 stands were only two meshes, so neighbours were identical crowds, and the fans wore teal, green and blue (the Razorline clothing family in `docs/crowd-lod.md` is yellow, crimson, red, white, silver, black).

Change: three meshes per stand type instead of one (`riot-stand-e-b/-c/-d`, `riot-stand-f-b/-c/-d`, same triangles, footprint, origin and front as before; -b and -d mirrored, windings checked; every fan shirt, 4,452 to 4,504 small triangles with
alpha .75, recoloured inside the Razorline family by a fixed colour map with its own seed per mesh). The rainbow originals `riot-stand-e/-f` stay in the kit but are no longer placed. `STANDS` in `razorline_dress.py` cycles -c, -b, -d, so the roofed and
open stands alternate exactly as before and no position, yaw or collider moved (layout diff against HEAD: all 43 stands only changed their asset name, nothing moved, `life.json` unchanged). The warm stand light of `overlay.lua` has one rule per variant.
The alley platforms (`riot-alley-stand`) and the animated terraces keep their old clothing (not part of this pass).

Cost, measured with the engine's own counters (`tools/vfx_lod_profile.py`, quality HIGH, 1280 x 720, 12 karts, software Vulkan, 3 repeats, scene `grid` = settled start grid, scene `crowd` = review view 8 nodes before the first tribune): draw calls 327 and 187 and model vertices
6,956,919 and 5,781,315 are **identical before and after**; the moving crowd costs 2 draw calls and 50,592 vertices as before. CPU times moved by less than the run spread and are no finding. There is still no mesh LOD and no instancing; the next lever,
if a view ever needs it, is a coarse layer for the 11 ring stands behind the driftwall (159,618 triangles, standing behind a wall that is higher than a driver's eye; not measured for visibility in this pass): a separate order.

## Shortcut A: CUTLINE ALLEY (Sprint 6 R02-T05, 2026-12-15)

Inventory first: before this pass the lap had one route, `catwalk_cut` (a bridge with a risk jump; it stays the shortcut it was and is the one the T00 audit maps to "Overdrive Deck"). Nothing in the repo was named Cutline Alley (searched routes, marks, kit and docs), so it is a **new route with its own id `cutline_alley`** (`kind = "corridor"`, name `CUTLINE ALLEY`), not a rename.

Site, measured: a chord search over the whole lap (end angles, gain, clearance to every other road, landmarks) found no existing place with a usable bulge; the one candidate in Knife Alley lies inside the road's own barrier. The Driftwall Ring had no decision at all, so its counter-curve (-34 degrees, r 150, 87.7 m, nodes 280-299) became the **safe loop**
(`CUTLINE_LOOP` in `razorline_riot.py`: out left 100 degrees at r 18, back round 166 degrees at r 20.88, in left 100 degrees at r 18; 119 m, AI speed 17-20 m/s, 15 m wide) and the shortcut is the straight line between its two ends, `cutline_entry` / `cutline_exit` (marks 279 / 306). The middle radius is solved so the loop ends on the **same pose** as the curve it replaced: everything after it keeps its place on the road (the closure parameters 61.26 / 27.67 / -12.0 are unchanged); the lap has 8 more nodes (380).

| | |
|---|---|
| Lane | 87.7 m chord, 5.6 m between steel walls (`track_geometry.route_walls`), mouth flared to 9.0 m, AI speed 24 m/s |
| Line | a gentle parabola (8.7 degrees at both ends) with one S of 1.7 m in the middle: fork and merge are tangent to the ring sweeper (8 degrees), no oblique merge; no kink turns more than 25 degrees |
| Risk | the S needs a clean line; a hard wall hit (>= 4 m/s) fails the route, takes 45 % of the speed and the exit boost; the AI can slip (`ai_line_mistakes` 2.0, trait `drift_skill`); a crawl under 12 m/s runs into the 8 s timeout |
| Reward | exit boost 6 m/s for 0.6 s, Groove `cutline` (14), result bonus `cutline_alley_completion` (150) |
| Gates | no gate inside either route window (the Catwalk and this one); the gate before the entry gate stands 19 m ahead of the fork (265, 275), the lap keeps its 24 gates, the finale gates keep their old places on the road (the pit lane crosses two of them, gate spans identical) |
| Dressing | existing kit only (no asset, no download): two `riot-shortcut-board` at the fork, four `riot-container-stack` rows behind the lane walls where the layout leaves room, two hot-orange light pools; the barrier mouths are sealed by the shared `seal_mouths` |

Measured in the real engine (debug build, Xvfb, Bullet): see the task report. Not changed: AI logic, physics, weather, audio engine, `game.project`.

## Shortcut B: OVERDRIVE DECK (Sprint 6 R02-T06, 2026-12-15/16)

The second Razorline shortcut already existed: the raised steel deck with the risk jump is the **Catwalk Cut route**, `catwalk_cut` (3-4.7 m above the infield, a 22 m gap over a machinery pit, a landing platform and a descent that rejoins the road). It is exactly what
the package describes, so no second route was added (a new one would have repeated route A's or this one's decision). It is a different decision from Cutline Alley: a deck with a jump against a ground corridor with a precise entry, 76 m of road and a mandatory gate between the two windows,
no node and no gate in common, and no connection to the pit lane (345 m from the nearest pit lane point, the test demands more than 60 m; `tests/razorline_cut.lua` pins all of it).

**Name.** The driver sees **OVERDRIVE DECK** (route name and label, the result entry `catwalk_cut_completion`, the challenge `dive_deep`). The **id stays `catwalk_cut`** (tests, navigation pin, results and saves key on it) and the section of the lap has the same display name (section id `detour`; it read CATWALK CUT until 2026-12-29, owner decision).

**Groove fix.** The overlay keyed the reward `catwalk_cut` while the route's reward key is `catwalk`, so the route paid the world default 22 instead of the documented 18. The key is `catwalk` now (Cutline Alley's `cutline` already matched), and `tests/track_elements.lua` demands a Groove entry under the reward key of every route of all five tracks.

### The merge (R02-T06 follow-up: moved behind the hairpin)

**Finding (first state, `0a166fe7` + rename).** In four 12-kart races the re-entry (nodes 250-259) held 25 of the 92 kart-to-kart touches and 8 of the 16 heavy ones (closing speed 8 m/s or more) of the whole lap, in every race, and every heavy contact of the two diagnostic runs lay at node 252: a deck kart
(23-24 m/s) against a road kart (closing 9-16 m/s). The cause was the layout. The loop ends in an r16 hairpin (nodes 249-253, road heading 250 -> 189 degrees); the straight deck ended on the *outside* of that bend and its last 16 m lay across the outer half of the asphalt exactly where the road karts leave the hairpin,
through a barrier opening of only 10 m. From the loop the exit showed late as a yellow rail behind the opening (`before/merge_from_loop-*.png`).

**Change.** The deck joins the road nine nodes later, behind the hairpin, and follows the road on its last stretch:
- `CUT_MERGE_NODES = 9` (`razorline_riot.py`): the new mark `cut_merge` (node 263) is the route's exit node (it was `cut_exit`, 254); the loop and every road node stay where they are. The chord grows from 123 m to 164 m, and the deck (climb, ramp, gap, landing, descent) turns 2.9 degrees about the fork, which moves the descent end 6 m
  away from the road: the deck now meets the right edge of the road at node 252 at 5 degrees instead of crossing the hairpin apex at 40 degrees.
- `MERGE_TAIL = 8` (`razorline_cut.py`): from node 255 the last route points follow the road, with the lateral offset easing (smoothstep) from the chord's 6.3 m to 0 at node 263. The deck therefore never closes on the road at more than 14 degrees and joins tangent (a straight chord reached the merge node at 20 degrees: `nav_graph.py` allows 20, the test 16).
  The strip beside the road is the deck pieces of the generic route builder (flush, orange edge, yellow centre line); nothing new was modelled and no asset is used.
- Gates: the window now ends at 263, so the gate behind it moves from 256 to 265, and the lap keeps its 24 gates: the one that went missing between the two shortcuts stands 3 nodes before the deck's fork (218, 33 m behind gate 211) because `tests/lap_integrity.lua` passes each gate on a 30 m detour and two gates 24 m apart broke it. The pit tests' gate orders 22-24 stay.
  The route's `entry_gate` is 18 now (it was 17).
- Content that sat in the longer window: the rain puddle #13 (node 264 -> 271) and the Razorline fog bank (node 264 -> 271, 18 m left) in `weather.json`, which the puddle planner and the atmosphere validator keep clear of routes. The recovery limit of the deck in `tests/lap_integrity.lua` is 29 m (measured 28.9 m, was 28): the deck joins 9 nodes later, so the landing maps 0.9 m earlier in the lap.
- No AI rule, no physics, no new asset. Navigation pin re-pinned (`nav_ids.json`, route exit node and gate/respawn ids).
- The Blender rebuild also re-rolled the random wear decals (`circuit_wear.py` draws from one sequence per track; the deck now has 19 legs instead of 11) in the chunks c01 and c09-c15 (0.1-0.3 % of their vertices, no props or geometry of the lap).

**Result (12 karts, `foundation-smoke`, seed 731, three laps, real Bullet; before = `0a166fe7` state, after = this state):**

| race | kart touches (whole lap) | touches at nodes 250-268 | heavy there (>= 8 m/s) | Overdrive Deck enter/complete/failed | Cutline Alley |
|---|---|---|---|---|---|
| dry, legendary_set | 84 -> 10 | 8 -> 2 | 3 -> **0** | 23 / 23 / 0 (12 of 12) | 22 / 22 / 0 |
| dry, headliner | 6 -> 2 | 4 -> 0 | 1 -> **0** | 23 / 23 / 0 | 24 / 24 / 0 |
| heavy rain, legendary_set | 64 -> 25 | 30 -> 2 | 3 -> **0** | 25 / 25 / 0 | 28 / 28 / 0 |
| heavy rain, headliner | 30 -> 5 | 10 -> 1 | 2 -> **0** | 23 / 23 / 0 | 22 / 22 / 0 |

All four finish (`FIELD PASS`), 0 recoveries, 0 route failures, no pit intrusion. The races are not deterministic and four are a sample; the places of the heavy contacts were the same in all four before, and none is left. A first experiment that only lowered the AI speed on the last deck metres (21 -> 18) brought 8 heavy contacts down to 5 and was dropped.
One heavy contact remained in a race of the intermediate state (rain, node 260: a road kart at 23 m/s into a kart standing at 2.8 m/s), which is not a deck merge.

Measured in the real engine (debug build, Xvfb, Bullet; scripted bots and a virtual gamepad pilot, not a human playtest). `cut-probe` = 17 scenarios, 36 m before the mouth to the next mandatory gate (now 265, was 256):

| | dry | heavy rain |
|---|---|---|
| safe loop, AI pilot | 11.18 s | 11.42 s |
| clean jump 22 m/s | 9.18 s (**+2.00 s**) | 9.15 s (**+2.27 s**) |
| deliberate fall at 10 m/s, recovered | 18.50 s (**-7.32 s**) | 18.48 s (-7.06 s) |
| fall at 14 m/s | 13.75 s (-2.57 s) | 13.77 s (-2.35 s) |
| 18 m/s (minimum), 25 m/s, boosted 25 m/s | complete | complete |
| heading error 0.12 rad (either side), entry offset 2.5 m | `failed:deck` / mouth wall | same |
| 0.04 rad (blind to the landing), late steer | complete | complete |
| gamepad pilot 22 m/s: deck vs road | 9.12 s vs 10.78 s (**+1.66 s**) | 9.12 s vs 11.78 s (**+2.66 s**) |
| gamepad pilot 25 / 18 m/s | +1.62 s / +2.02 s | +2.75 s / +2.25 s |
| gamepad pilot 14 / 10 m/s | falls, recovery (17.45 s / 22.80 s) | 14 m/s falls (17.47 s) |
| 9 m angled entry (`dog90`) | `open`: no route credit, 9.97 s, 1 wall | `open`, 10.27 s, 1 wall |

`lap-probe` (three laps, AI): novice 88.47 s, normal 80.10 s (unchanged, they take the safe loop), expert 72.03 s (it was 71.36 s: the deck is 41 m longer); both shortcuts used 3 of 3 laps, 0 recoveries. The risk is the jump itself and the entry line: a kart under about 16 m/s, one that arrives at an angle of 0.12 rad or one that misses the 9 m mouth by 2.5 m pays more than the route gains
(a fall costs 2.4-7.3 s against a 1.7-2.7 s gain), a clean line pays every lap. The angled entry (`dog90`) lost its route credit in dry weather too; it still gets through.

Not measured here: a human or a physical gamepad, the frame time (Xvfb is CPU rasterised), `./tools/riff-capacity check` (UNKNOWN, unchanged). `game.project` is untouched.

## Jump J1: RIOT GAP (Sprint 6 R02-T07, 2026-12-16)

The Riot Gap is the risk jump of the Overdrive Deck (route ramp `cut_kicker`, 22 m gap between the ramp on the raised deck and the landing platform). It already existed (a route jump on a shortcut counts as a jump), so no second one
was built: the safe loop is the bypass, the pit lane is on the other side of the track, checkpoints, respawns, groove and jump effects are the existing ones. It gained its name in the world and a closed pit end.

**Defect found and fixed.** The pit's end wall is 1.8 m high, the platform deck is 3 m high and was open underneath. A kart at about 16-16.7 m/s at the fork cleared the wall and drove on *under* the platform (route failed, but the kart
passed through the platform's face and lost only +0.7 s). An abutment (6 x 2.4 x 1.2 m) now stands under the platform, its face 1.4 m inside the deck: the short kart stops against it and the ordinary fall recovery puts it back on the safe
loop. It is recessed on purpose. A kart that lands the jump is already up on the deck before its collision sphere can reach the face, so the block cannot touch a good jump. A block at the pit wall did: any wall contact costs speed
(`controller.contact`), and the 17 m/s arc runs only 0.4 m above the 16.6 m/s one, so no height separated the two (measured: 17 m/s landed at 12-14 m/s).

**Name.** The driver sees **OVERDRIVE DECK** (route name and label, the result entry `catwalk_cut_completion`, the challenge `dive_deep`). The **id stays `catwalk_cut`** (tests, navigation pin, results and saves key on it) and the section of the lap has the same display name (section id `detour`; it read CATWALK CUT until 2026-12-29, owner decision).

**Groove fix.** The overlay keyed the reward `catwalk_cut` while the route's reward key is `catwalk`, so the route paid the world default 22 instead of the documented 18. The key is `catwalk` now (Cutline Alley's `cutline` already matched), and `tests/track_elements.lua` demands a Groove entry under the reward key of every route of all five tracks.

### The merge (R02-T06 follow-up: moved behind the hairpin)

**Finding (first state, `0a166fe7` + rename).** In four 12-kart races the re-entry (nodes 250-259) held 25 of the 92 kart-to-kart touches and 8 of the 16 heavy ones (closing speed 8 m/s or more) of the whole lap, in every race, and every heavy contact of the two diagnostic runs lay at node 252: a deck kart
(23-24 m/s) against a road kart (closing 9-16 m/s). The cause was the layout. The loop ends in an r16 hairpin (nodes 249-253, road heading 250 -> 189 degrees); the straight deck ended on the *outside* of that bend and its last 16 m lay across the outer half of the asphalt exactly where the road karts leave the hairpin,
through a barrier opening of only 10 m. From the loop the exit showed late as a yellow rail behind the opening (`before/merge_from_loop-*.png`).

**Change.** The deck joins the road nine nodes later, behind the hairpin, and follows the road on its last stretch:
- `CUT_MERGE_NODES = 9` (`razorline_riot.py`): the new mark `cut_merge` (node 263) is the route's exit node (it was `cut_exit`, 254); the loop and every road node stay where they are. The chord grows from 123 m to 164 m, and the deck (climb, ramp, gap, landing, descent) turns 2.9 degrees about the fork, which moves the descent end 6 m
  away from the road: the deck now meets the right edge of the road at node 252 at 5 degrees instead of crossing the hairpin apex at 40 degrees.
- `MERGE_TAIL = 8` (`razorline_cut.py`): from node 255 the last route points follow the road, with the lateral offset easing (smoothstep) from the chord's 6.3 m to 0 at node 263. The deck therefore never closes on the road at more than 14 degrees and joins tangent (a straight chord reached the merge node at 20 degrees: `nav_graph.py` allows 20, the test 16).
  The strip beside the road is the deck pieces of the generic route builder (flush, orange edge, yellow centre line); nothing new was modelled and no asset is used.
- Gates: the window now ends at 263, so the gate behind it moves from 256 to 265, and the lap keeps its 24 gates: the one that went missing between the two shortcuts stands 3 nodes before the deck's fork (218, 33 m behind gate 211) because `tests/lap_integrity.lua` passes each gate on a 30 m detour and two gates 24 m apart broke it. The pit tests' gate orders 22-24 stay.
  The route's `entry_gate` is 18 now (it was 17).
- Content that sat in the longer window: the rain puddle #13 (node 264 -> 271) and the Razorline fog bank (node 264 -> 271, 18 m left) in `weather.json`, which the puddle planner and the atmosphere validator keep clear of routes. The recovery limit of the deck in `tests/lap_integrity.lua` is 29 m (measured 28.9 m, was 28): the deck joins 9 nodes later, so the landing maps 0.9 m earlier in the lap.
- No AI rule, no physics, no new asset. Navigation pin re-pinned (`nav_ids.json`, route exit node and gate/respawn ids).
- The Blender rebuild also re-rolled the random wear decals (`circuit_wear.py` draws from one sequence per track; the deck now has 19 legs instead of 11) in the chunks c01 and c09-c15 (0.1-0.3 % of their vertices, no props or geometry of the lap).

**Result (12 karts, `foundation-smoke`, seed 731, three laps, real Bullet; before = `0a166fe7` state, after = this state):**

| race | kart touches (whole lap) | touches at nodes 250-268 | heavy there (>= 8 m/s) | Overdrive Deck enter/complete/failed | Cutline Alley |
|---|---|---|---|---|---|
| dry, legendary_set | 84 -> 10 | 8 -> 2 | 3 -> **0** | 23 / 23 / 0 (12 of 12) | 22 / 22 / 0 |
| dry, headliner | 6 -> 2 | 4 -> 0 | 1 -> **0** | 23 / 23 / 0 | 24 / 24 / 0 |
| heavy rain, legendary_set | 64 -> 25 | 30 -> 2 | 3 -> **0** | 25 / 25 / 0 | 28 / 28 / 0 |
| heavy rain, headliner | 30 -> 5 | 10 -> 1 | 2 -> **0** | 23 / 23 / 0 | 22 / 22 / 0 |

All four finish (`FIELD PASS`), 0 recoveries, 0 route failures, no pit intrusion. The races are not deterministic and four are a sample; the places of the heavy contacts were the same in all four before, and none is left. A first experiment that only lowered the AI speed on the last deck metres (21 -> 18) brought 8 heavy contacts down to 5 and was dropped.
One heavy contact remained in a race of the intermediate state (rain, node 260: a road kart at 23 m/s into a kart standing at 2.8 m/s), which is not a deck merge.

Measured in the real engine (debug build, Xvfb, Bullet; scripted bots and a virtual gamepad pilot, not a human playtest). `cut-probe` = 17 scenarios, 36 m before the mouth to the next mandatory gate (now 265, was 256):

| | dry | heavy rain |
|---|---|---|
| safe loop, AI pilot | 11.18 s | 11.42 s |
| clean jump 22 m/s | 9.18 s (**+2.00 s**) | 9.15 s (**+2.27 s**) |
| deliberate fall at 10 m/s, recovered | 18.50 s (**-7.32 s**) | 18.48 s (-7.06 s) |
| fall at 14 m/s | 13.75 s (-2.57 s) | 13.77 s (-2.35 s) |
| 18 m/s (minimum), 25 m/s, boosted 25 m/s | complete | complete |
| heading error 0.12 rad (either side), entry offset 2.5 m | `failed:deck` / mouth wall | same |
| 0.04 rad (blind to the landing), late steer | complete | complete |
| gamepad pilot 22 m/s: deck vs road | 9.12 s vs 10.78 s (**+1.66 s**) | 9.12 s vs 11.78 s (**+2.66 s**) |
| gamepad pilot 25 / 18 m/s | +1.62 s / +2.02 s | +2.75 s / +2.25 s |
| gamepad pilot 14 / 10 m/s | falls, recovery (17.45 s / 22.80 s) | 14 m/s falls (17.47 s) |
| 9 m angled entry (`dog90`) | `open`: no route credit, 9.97 s, 1 wall | `open`, 10.27 s, 1 wall |

`lap-probe` (three laps, AI): novice 88.47 s, normal 80.10 s (unchanged, they take the safe loop), expert 72.03 s (it was 71.36 s: the deck is 41 m longer); both shortcuts used 3 of 3 laps, 0 recoveries. The risk is the jump itself and the entry line: a kart under about 16 m/s, one that arrives at an angle of 0.12 rad or one that misses the 9 m mouth by 2.5 m pays more than the route gains
(a fall costs 2.4-7.3 s against a 1.7-2.7 s gain), a clean line pays every lap. The angled entry (`dog90`) lost its route credit in dry weather too; it still gets through.

Not measured here: a human or a physical gamepad, the frame time (Xvfb is CPU rasterised), `./tools/riff-capacity check` (UNKNOWN, unchanged). `game.project` is untouched.

## Pace (normal bot 78 s, 1:10-1:20 for a normal driver)

Measured with the real Bullet engine (`./tools/defold lap-probe --track razorline_riot`, AI-controlled player kart, parked field,
two laps, flying lap = lap 2; the pure-Lua harness `tests/track_report.lua` agrees to 0.1 s):

| Profile | Flying lap | Notes |
| --- | ---: | --- |
| novice bot | 85.17 s (engine) | 1:25, inside the beginner target of 1:20-1:30 (V2.1 harness 84.95 s) |
| normal bot | 78.08 s (engine) | 0 recoveries, 0 hazard hits; this profile never takes a route (V2.1: 77.95 s) |
| expert bot (drift, routes) | 68.92 s (engine) | catwalk 2/2, 0 failures; human laps are not measured (the expert bot is a calibrated bot, not a playtest) (V2.1: 69.47 s) |
| route-only bot | 75.43 s (engine) | 2 of 2 jumps cleared; saves 2.65 s on the normal bot (V2.1: 75.77 s harness) |

The Polish 3 numbers are from the real engine in a clean worktree (parked field, flying lap 2 of 2, host load average 11-17, repeated: the route-only lap reproduced to the hundredth).
The lap is 9 m longer (the safe loop bulges outward, see below) and the shortcut is shorter than before, so the normal and novice laps moved by +0.1 s and +0.2 s, the expert lap by -0.5 s.

The brief's 7-section time budget (10 / 12 / 13 / 15 / 12 / 16 / 12 s of a 90 s lap) is met in order and proportion on the 78 s lap
(7 / 9 / 16 / 17 / 7 / 12 / 9 s); the bridge is the longest section on purpose (hero moment, kinks and the descent).
The engine foundation smoke (`./tools/defold foundation-smoke --track razorline_riot --difficulties headliner,legendary_set`) races 8 and 12 AI
karts for three laps (V2.1: all finish, a finish spread of about 11 s, 11 of 12 karts took the Catwalk; Polish 3: see "Polish pass 3"). The five-driver race
smoke, `polish-smoke` (Solo traversal and Amplify on the Catwalk) and the keyboard `input-smoke` (start node 12) pass; physical gamepads were not tested. Foundation bands
(`game/content/foundation/tracks.json`): novice 80-92, normal 72-84, expert 62-74; challenge `breakneck_pace` under 72 s; `record_layout` 2
parks the old 45 s times (see progression.md).

## Signature: PRESS ROWS (Core Pit)

Six `press` hazards in three rows (A on the entry straight, B after the squeeze, C on the exit kink): period 4.09 s (12 beats at 176 BPM),
1.0 s telegraph (lamp 7 m before the row and the ram creeping), 0.2 s strike, 0.7 s extended, 0.5 s retract, reach 6.5 m on 12-13 m of road.
Each row has one press per side half a period apart so one half of the road is always open (the validator keeps >= 4.4 m free; AI uses the
shared `hazard_lane` rule). Visuals (`razor-press-frame` cantilever, animated `razor-press-head` ram with chains and hazard stripes, `gate-lamp`)
share the clock of the hazard through life entries; there is no random timing.

## Hazard H1: RAZORLINE SHUTTERS (Sprint 6 R02-T09, 2026-12-16)

Two industrial sliding gates, `razor_shutter_1` and `razor_shutter_2`, on the ring straight after the Cutline Alley rejoins (mark `cutline_exit` 306): nodes 314 (the driver's left) and 324 (the driver's right), 47 m apart, half a cycle apart. The press rows of the Core Pit stay what they were (the PRESS ROWS signature); the shutters are a separate hazard with their own look, 260 m of the ring that had no decision (T00 hotspot) now has one.

Each is the shared `gate` kind (`gimmicks.lua`: a solid that slides in from the wall, footprint `reach` from the wall, `length` along the road) with a 16-beat cycle (5.45 s at 176 BPM): idle 1.79 s, warning 1.36 s (the leaf creeps 2 m, which is still over the 2.75 m shoulder, so nothing is solid yet), strike 0.30 s, standing out 1.50 s, retract 0.60 s. Measured by `tests/hazard_contract.lua`: warning 1.40 s, active 2.18 s, cooldown 1.88 s. The leaf is 9.0 m long (first tuning 7.0 m: the AI never touched it), so it closes the outer 6.25 m of the 15 m asphalt (42 %) and never more; the other side is always open (the leaves are 8 beats apart, so they are never out together; free width never under 8 m, `tests/razorline_shutters.lua`). The AI reads the reach through the shared `hazard_lane`/`hazard_exposure` rules; no new AI.

**What the driver reads (no sound needed):** a tall `razor-beacon` 16 m before each gantry (lamp dark -> lit with the warning), the leaf creeping out of its pocket behind the barrier, the painted hazard field with its gold hatch on the outer 6.25 m of the asphalt (`circuit_masonry.hazard_marks`, any footprint), then the leaf slamming across. The audio reuses the existing piston cue set (creak in the warning, clank when it stands out); the warning never depends on it.

**Hardware.** `razor-shutter-gantry` (new, original Blender module, 456 triangles, no collider): a cantilever beam 20 m long at 5.4-6.2 m, one pylon 8.8 m behind the barrier line, two portal posts at the barrier line that the leaf passes between, knee braces, hazard-striped inner section, no post on the road (the kit frame `razor-shutter-frame` would have put one there). The leaf is the A07 kit panel `razor-shutter` (GLB untouched), scaled x1.4 to 7.0 x 3.9 m so its travel is the reach, bound with `timed` + `axis x` on the hazard's own clock. Both are placed in `razorline_hazards.py` (`dress_shutter`); visual front = solid front (`tests/razorline_shutters.lua`: parked inner edge on the wall line, closed inner edge on `wall - reach`).

## Hazard H2: GRAVEL & DUST (Sprint 6 R02-T10, 2026-12-16)

Two fields of loose gravel and dust, `gravel_dust_1` and `gravel_dust_2`, on the **outside edge of the exit of each bend of the Razor Bridge S** (nodes 116 and 129, 57 m apart; the S is the gentle +24 / -28 degree
double bend of the deck at the fastest pace of the lap, 27-28 m/s, between the marks `bridge_top` 98 and `bridge_descent` 144). Field 1 lies on the right (the outside of the left bend), field 2 on the left, half a
cycle (8 beats, 2.7 s) apart. This is the "edge surface that punishes the wide exit": the racing line of the S is the inside, the gravel is where a kart that carries its speed out ends up.

It is the shared `grate` kind of `gimmicks.lua` with the cue `gravel` (the same footprint and cycle, no new mechanism, `zones.grates` is the grip window of `docs/grip-contract.md` row 3b): footprint `reach` 6.0 m from the barrier
face (the 1.15 m shoulder and the outer 4.85 m of the 11-12 m deck) and `length` 12.0 m along the road. While it lies there a grounded kart on it has **grip .72, traction .80**, at most **9 m/s^2** of lateral acceleration (it runs
wide and is caught again as soon as it leaves the field) and **93 %** of its top speed; steering and drift charge are untouched. It is never a hit: no penalty, no push, no reset, nothing happens to a kart in the air or on the
inside. 16 beats (5.45 s at 176 BPM): idle 2.0 s with a clean deck, **warning 1.36 s**, strike 0.30 s, lying 1.3 s, swept away in 0.45 s. Measured by `tests/hazard_contract.lua`: warning 1.56 s, active 1.57 s, cooldown 2.33 s,
safe line 4.9 / 5.9 m (the contract's minimum is 4.4 m). The AI reads the field through the shared `hazard_lane`/`hazard_exposure` rules (a live grate is a hazard of its `reach`); no new AI.

**What the driver reads (no sound needed):** a `razor-beacon` on the shoulder 14 m before each field (lamp dark -> lit with the warning), the amber outline of the field growing on the deck and pulsing dull red while it warns
(`razor-gravel-warn`: `shadow` + `lamp` + `glow`, unlit), then the slab (`razor-gravel-patch`, a dust slab with 54 stones) surging up out of the road and the outline turning full amber; through the cooldown the deck is clean
(the slab lies 0.30 m under the road) and the painted footprint (`circuit_masonry.hazard_marks`) is the only mark. The audio plays the press cue set (a creak in the warning, a thud as the load lands): the warning never depends on it.
There is no new dust particle effect (a Gravel field has no vfx of its own; the slab is the dust).

**Safe line, recovery.** At least 4.4 m of the road are never touched, and the whole inside of the S (the racing line) is clean. There is no reset: a kart that is slowed or runs wide drives on and is caught by the barrier like on
any other edge; the recovery points 112, 126 and 134 stay out of the footprints (`tests/razorline_circuit.lua`: a recovery point is never in or within two nodes before a footprint). Tests: `tests/razorline_gravel.lua`.

## Hazard H3: CARGO SLIDERS (Sprint 6 R02-T11, 2026-12-17)

Two crimson cargo containers, `cargo_slider_1` and `cargo_slider_2`, in the **long left bend of the Driftwall** (nodes 233 and 242, 9 nodes = about 42 m apart, between the Core Pit's last press at 214 and the Overdrive Deck's
exit at 254). It is the one place of the lap where the kart is slow (17 m/s), the road is wide (14 m, 2.6 m shoulder), the ground is level and the bend never lets go for 110 m: the zone the Razorline lap lacked ("a long outer
arc that drives alike"), and the place where the planned flow wants a container slalom. The first slider stands on the **inside** of the bend (the line a driver wants), the second on the **outside** (where the bend throws him),
half a cycle apart: you weave from the inside container to the outside container, which is the slalom. The Overdrive Deck's route (`catwalk_cut`) lies 30 m and more inside the bend and never touches them.

It is the shared `gate` kind of `gimmicks.lua` (a solid that slides in from the wall, footprint `reach` x `length`) with a cycle of its own: **28 beats = 9.5 s**, a 4-beat warning (1.36 s, the container only creeps 1.8 m over the shoulder),
then it **crawls out for 2.0 s** (front speed at most 3.8 m/s: you see it come, you choose), stands for 0.5 s and **crawls back for 2.4 s** (at most 4.3 m/s). The footprint is 6.9 m from the barrier face and **2.4 m along the road**:
a container is a stopper, not a wall: it covers the outer 4.55 m of the 14 m road (a third) but only for the 2.4 m it is deep, so a kart passes in front of it or behind it (timing) or on the free side (line). The two containers are
never out together (half a cycle apart, each out for 4.3 s), so the free width never drops under 9.4 m. Solid like the press (a contact, never a stop of the race); the AI reads its reach through the shared `hazard_lane`. Measured by
`tests/hazard_contract.lua`: warning 1.56 s, active 3.87 s, cooldown 4.12 s, safe line 7.8 m. Tests: `tests/razorline_sliders.lua`.

**What the driver reads (no sound needed):** the `razor-beacon` on the shoulder 24 m before the container (dark -> lit with the warning), the painted field on the asphalt (`circuit_masonry.hazard_marks`, dark with a gold hatch, 4.5 x 3.8 m),
and the hardware itself: a floor rail (`razor-slider-track`, hazard-striped end zones, 10.35 m across the road from the pocket behind the barrier to the stop line) with the container (`razor-cargo-slider`, 3.3 x 1.7 x 2.4 m, scaled 1.15)
standing in its pocket behind the barrier line while the hazard rests and sliding along the rail on the hazard's own clock. The audio plays the `gate` cue set (the same heavy slide as the Shutters, no new cue). Difficulty does not change the
hazard (the ladder only changes laps and the AI's configuration); the safe line is the same on every level.

**Safe line, recovery.** At least 9.4 m of the road are free at every moment (the contract's minimum line is 7.8 m); there is no reset. A container is a contact like the press (a push off the container, no speed penalty is set), the barrier catches a kart like at any edge. The recovery points 237, 245 and 254 lie outside the footprints (`tests/razorline_circuit.lua`).

## Hazard H4: DECK RIVETS (Sprint 6 R02-T12, 2026-12-18)

The finale of the lap. Two fields of riveted deck seams, `deck_rivets_1` and `deck_rivets_2`, on the **outside of the long left bend** that turns the lap onto the start-finish straight (nodes 365 and 370, five nodes
= about 23 m apart, after the mark `finale_chicane` 360; 20 m/s, 16 m of road, level ground). It is the one place where a driver has just got off the brakes of the chicane and wants to carry a drift (the mini-turbo) onto the
straight: the seams tax exactly that. They lie across the outer 6 m of the road like the expansion joints of a deck: five steel seams in a row, 9 m long, with crimson edge lines. The racing line (the inside) is clean.

It is the shared `grate` surface of `zones.grates` with the cue `rivets` and the cycle of the lap that is **quickest of all (12 beats = 4.1 s)**: a 3-beat warning (1.02 s, the red outline pulses and the beacon lights), then the seams **stand up out of
the deck** (7 cm, 0.25 s) and stay live for about 1.3 s, then they sink back. Never a solid and never a hit. A grounded kart on a live seam has **85 % grip, 88 % steering and 30 % of its drift charge**; its top speed
and its traction are untouched (no drag, no lateral cap). A drift across the seams slides looser and builds almost no mini-turbo: you take the line, or you pay the boost you would have carried onto the straight. The two fields are half a cycle apart and
never live together. Tests: `tests/razorline_rivets.lua` (placement, timing, the real grip window, the effect on a real drift step, the hardware).

**Apart from H1-H3:** H1 Shutters are fast solid leaves on the ring straight, H2 Gravel & Dust is the other face of the same surface (it takes speed, traction and grip, never charge or steering; on the bridge S), H3 Cargo Sliders are slow solid
containers (the one hazard that is a hit) in the Driftwall bend. H4 is the only hazard that cuts the drift charge and the only surface that leaves the speed alone, the only one with the quick 12-beat cycle, and the only one in the finale;
each hazard sits 40+ nodes from the others (shutters 324: 41 nodes; sliders 233/242: 123 nodes before; gravel on the bridge) so the lap never chains two of them and two live fields never overlap.

**What the driver reads (no sound needed):** the `razor-beacon` on the shoulder before each field (22 m before the first, 6 m before the second, which starts only 14 m after the first ends: a beacon never stands beside the other field; dark -> lit with the warning), the painted field on the asphalt (`circuit_masonry.hazard_marks`), and the hardware itself: five seam strips
(`razor-deck-rivets` at scale .6, 6 m across the road) that lie inlaid in the deck through the cooldown (the seams are always there to see, like real deck joints) and stand up on the hazard's own clock, each under its red outline
(`razor-deck-rivets-warn`, `shadow` + `lamp` + `glow`, unlit: it grows and pulses red through the warning and burns full while the seams are up). The audio plays the press cue set (a hard steel clack); nothing depends on it.
Rain, fog and the low graphics tiers: the outline and beacon are lamp-and-glow entries read from the same clock (checked in `tools/validation/warning_shots.py`), the seams are plain geometry (no shader, no particles).

**Safe line, recovery.** At least 10 m of the 16 m road are free at every moment (measured by `tests/hazard_contract.lua`: warning 1.18 s, active 1.32 s, cooldown 1.59 s, safe line 11.3 m); there is no reset, no hit, no speed penalty. The two fields are outside every landing (the twin ramps lie 35+ nodes behind the
fields; the nearest landing zone is node 25), and no recovery point lies inside a footprint (a gate-interval recovery point `finale_mid` at node 361 stands before them). The AI reads the reach through the shared `hazard_lane`.
Difficulty: the ladder changes laps and the AI's configuration only; the fields are the same on every level.

## Signature 2: RIOT PYRO (Knife Alley, corrective pass 2026-10-13)

Two `burst` hazards (cue `flame`) on the two short links between the flicks of Knife Alley (nodes 46 and 61, four nodes from the gates 42 and 57): the first on the inside of the following bend (it guards the apex), the second on its outside (the line into the flick), half a cycle apart.
Twelve beats (4.09 s at 176 BPM): a pilot flame, a blinking beacon 8 m ahead and the painted footprint announce it for 1.02 s, then a column of fire stands on the nozzle plate for about a second; 15 % of the speed and a 3 m/s kick toward the middle of the road,
never a stop. Hardware (`razorline_hazards.py`): the `iron-flame-grate` nozzle plate and the `iron-pyro-rack` gas rack of the Iron Chorus kit, the Razorline flame (`flame-riot` and its core, stretched with the hazard), a `razor-beacon`. The press row C moved one node (5 m) down the road
(it stood two nodes behind gate 16).

## Jump J2: CONTAINER KICK (Sprint 6 R02-T08, 2026-12-16; the twin ramps `kicker_normal` / `kicker_risk`, formerly "Riot Kicker")

Two ramps on the flat start straight (node 25, 90 m after the first grid mark; node 21 until 2026-12-08, moved so the longer pit lane merges ahead of them) between burner pylons, both on steel bodies with a 4.6 m free strip between them (corrective pass: a wide safe ramp on the left (6.2 m wide,
1.9 m high, impulse 7.0, clean landing) and a narrow one on the right (4.4 m wide, 3.2 m high, impulse 9.5) whose landing strip 30-48 m later pays a
*perfect landing* (14 Groove and a 9 m/s, 1 s boost). Nothing is fatal; a missed strip only loses the bonus. It gives the race the one jump the shared race
smoke requires (`jumps > 0`) and a risk/reward choice in the first seconds.

**R02-T08: this is the second, independent, optional jump of the track.** The Riot Gap (J1, route ramp `cut_kicker` on the Overdrive Deck, node 221 on) is a route jump over a pit; the Container Kick is a road ramp pair on the start straight. They share no physics point, no node window, no landing zone (on the 1940 m lap the Kick lies at 148 m and the Gap's fork at 1177 m: 1028 m apart one way, 912 m the other), and neither depends on the other. The bypass is the 4.6 m free strip between the ramps (and, for the safe ramp, the whole 16.5 m road): a kart that takes neither ramp loses nothing (road22 7.7 s against 7.5 s over the risk ramp at 22 m/s and 7.7 s over the safe ramp).

**Name and visibility.** The driver sees **CONTAINER KICK**: a name board (`razor-container-kick`, original Blender module, 5392 triangles, no collider) hangs on a 17.8 m truss arm from a three-container mast (crimson / steel / black, hazard-striped service plate under it) at x +13.2, 5 nodes (27-29 m) before the ramps, its board 6.9-10.1 m up, so the chase camera (5.5 m, 11.7 m only in the air) sees it on the approach and never has it in front of the kart. The ids stay `kicker_normal` / `kicker_risk` (display name only, as with `catwalk_cut` in R02-T06). Three flat hazard-striped **service plates** (`razor-kick-plates`, 3 cm high, 1,188 triangles, no collider) lie in the 4.6 m strip between the ramp bodies (x +0.4, 140.3-147.0 m, crimson chevrons in the direction of travel), so the jump reads as "between the service plates" while the bypass and its width are unchanged; the cheeks stay as they were. The pit exit merges 3 nodes before the ramps from the driver's right (the pit lane lies at x -4 to -12); the mast stands on the driver's left (x +13.2), beyond the 11.2 m barrier line.

**Ramp trials** (`tools/validation/ramp_probe.py`, real engine, scripted pilot, dry and heavy rain identical):

| ramp | result |
|---|---|
| `kicker_normal` | clean in all 14 scenarios (12-25 m/s, +-2.2 m / +-4.4 m lateral error, late steer, fall at 12/14 m/s), 0 wall contacts; clean landing from 15 m/s |
| `kicker_risk` | jumps at every speed (air 1.37 s, impact 12.6-12.9 m/s); perfect landing from 19 m/s; 22 m/s: 7.5 s |
| `kicker_risk`, oblique approach (heading error 0.2 rad or a diagonal from the middle of the road in the last 20 m) | the left cheek of the risk ramp's steel body is hit head-on (impact 17.5-21 m/s, +0.4-1.2 s); the oblique *landing* hits nothing |

**Fixed on 2026-12-26** for all five tracks, see [Ramp edges, shortcut lanes and bay numbers](metal-world-1.md#ramp-edges-shortcut-lanes-and-bay-numbers-2026-12-26). The finding as it was in T08: the steel bodies' cheeks (`rampbody0..3`, 1 m high wall boxes made by the shared `track_geometry.ramp_supports`) are hit head-on by pack karts: 12-13 hits at 20-23 m/s in two 12-kart races (rain, seed 731), always at node 24 on `rampbody2`, the same hotspot `docs/final-race-polish-2.md` names. The cause is lane keeping (a committed AI route skips `nav.ramp_lane`), not the ramps; a cheek taper in the generator would rebake all five tracks, and moving the risk ramp outwards changes the engine-measured free strip pinned by S5-22. Neither was done in T08.

## Shortcut: OVERDRIVE DECK, id `catwalk_cut` (Polish 3: the risk jump)

HAUPTROUTE = SAFE, SHORTCUT = FASTER BUT RISKY. At the fork the safe loop (14 m wide, three drifting arcs, neutral light, burner pylons) swings out
to the infield and back; the shortcut is a 5.8 m wide `bridge` route (`kind = "bridge"`) that runs straight across between the same two mandatory gates
(`cut_entry` 221 -> `cut_merge` 263, R02-T06: the deck joins the road nine nodes behind the loop's hairpin; no gate lies between, the validator rejects one). The route is built from the numbers in
`tools/asset_import/tracks/razorline_cut.py` (`CUT`); the kit modules of `razorline_dress_cut.py` read the same numbers, so retuning the cut moves the deck, the ramp
and the dressing together.

| s (m along the 164 m chord, R02-T06; it was 123 m) | What | Gameplay |
| --- | --- | --- |
| 0-12 | the mouth: flared to 9 m (`entry_width`), steel aprons, the SHORTCUT gate over it (`razor-cut-gate`: mast, razor crest, truss arm, lit billboard, hazard under-lights) | the entry gate for the route sits at 10.2 m |
| 15 / 22 | two small kinks (0.8 m and -0.7 m, under 20 degrees), flush with the road (2.5 cm above the asphalt) | the technical line |
| 24-44 | the climb (two modules, 3 m rise) | 15 % grade |
| 44-52 | the ramp (1.7 m, hydraulic trestles, hazard nose with beacons) | route ramp `cut_kicker`, impulse 9.0 |
| 52-74 | **THE GAP**, 22 m | a machinery pit under it: slag channel with fire, wrecked conveyors, a collapsed press, a crane gantry with chains, loads and a broken catwalk; its four side walls are collision boxes |
| 74-87 | the landing platform with a torn rim, painted landing chevrons | the same 5.8 m as the deck |
| 87-104 | the descent (two modules) back to the road level | 17 % grade |
| 104-129 | flush, still on the straight chord: it leaves the outside of the hairpin and meets the road's right edge at node 252 (5 degrees) | the barrier opening (nodes 250-255, `Ctx.corridor_walls`) |
| 129-164 | the merge strip: the last 8 nodes follow the road (`MERGE_TAIL`, a smoothstep of the lateral offset from 6.3 m to 0), 14 degrees at most against the road, tangent at node 263 | an acceleration lane on the inside of the first ring sweeper, 35 m long |

**Numbers (measured, real engine, `./tools/defold cut-probe --track razorline_riot`, 13 scenarios, all as expected).** A kart needs about 17 m/s at the lip; the flight is
1.2-1.3 s and 23-30 m long. 18 m/s lands on the platform, 22 and 25 m/s land in its middle, at the 38 m/s boost cap the kart lands on the descent deck (overshooting is never
a fall). 10 and 14 m/s fall short into the pit and are recovered (the shared off-road watchdog after 3 s, or the human's recover key); a heading error of 0.12 rad misses the
5.8 m deck, 0.04 rad is forgiven; a lateral error of 2.5 m at the fork loses the mouth. The route grants **no checkpoint credit** (also after a failed jump and its recovery)
and pays only once per lap: Groove reward `catwalk` (18) and an exit boost (9 m/s, 1.0 s). `tests/razorline_cut.lua` pins the structure, the speed sweep, the angles, the
credit and the AI rule in `./tools/validate`.

**Respawn.** A kart that misses the gap lands in the walled pit (no way out but the recover key or the off-road watchdog after 3 s) and returns to the latest respawn point behind its nearest road node (measured with `runtime.respawn` from each route point: a fall into the pit returns to node 229 or 238 on the **safe loop**, a fall at the ramp foot to the last point before the fork, node 219), never on the infield; the route state is cleared and no checkpoint credit is given.

**Route length 136 m against 176 m of safe loop**; the shortcut saves about 3.2 s on the normal bot, more for a driver who holds the line (expert 69.0 s against
the normal bot's 78.7 s). The safe loop is deliberately comfortable: wide, no jump, no walls close to the line.

**Readability, without UI markers.** The environment explains the choice: from the Core Pit exit the SHORTCUT billboard (orange glyphs on a dark plate, hazard stripes, razor
crest) stands over the mouth, two SHORTCUT boards stand on the outside of the fork, the deck is dark steel with hot-orange hazard kerbs and a yellow centre line, the light on
the deck, the ramp, over the pit and on the landing is hot orange (`light_pools`) while the safe loop gets a neutral cool light, and nothing of the usual scenery (chevrons, pylons, walls) stands in the mouth cone
(`razorline_cut.keep_out`). The ramp and the landing are lit and visible from the climb.

**AI.** Route chances come from the track's `ai_trait` (`shortcut_usage`). The route declares `ai_min_speed` (16 m/s): a bot that arrives slower (traffic, a wall hit) stays on
the safe loop instead of falling into the pit; one that is fast enough commits and clears the jump. Real engine, `foundation-smoke` (three laps): 8 karts (headliner) all finish with 0 recoveries and every kart takes the route; 12 karts (legendary set) all finish with 1 recovery in the whole race, 11 of 12 take the route
(finish spread 17 s). Pure-Lua harness, same field: 11 of 12 complete the route at least once, every AI take-off is 24-26 m/s (none falls short), 1 kart lost the 5.8 m deck in traffic. Bots with a larger lateral error at the fork miss the 9 m mouth and drop the attempt without penalty (karts 5 and 10 did so repeatedly): that is the "AI uses the shortcut
only when it can hold the line" behaviour; no bot attempts the jump with too little speed. `routes.on_deck` accepts a kart that is still in the air over the landing deck
(a jump ends above the deck it lands on).

## Art and VFX

The V2 kit was 29 new original modules (V2.1 added 36 and rebuilt six, see the polish section and the kit README; riot-stand-a/-b and riot-tower-b were removed) (`assets/blender/metal/README.md`, "Razorline Riot V2 kit"): the RIFFCHARGED gantry, two scaffold
grandstands (every fan a person, 2 rows per terrace), riot walls with crowd platforms, the W-pier and the A-frame arch of the bridge, the press
frame/ram, the core wall, portal and roof, painted driftwall pairs, bend boards, burner pylons with a layered flame (outer tongues + bright core
+ embers), banners, speaker towers and a gothic skyline (towers, factory-cathedrals, cranes) plus a dusk cubemap with moon, magenta-violet
gradient and lit skyline layers. Counts on the lap (V2.1): 630 landmarks and 114 life entries, 1.54 M triangles in 14 node chunks plus ground and four far-field quadrants (V2: 1.48 M with 342 landmarks and 83 life entries; Iron Chorus: 1.39 M),
1010 static colliders of the 1400 budget (decorations carry none), 231 of 256 model components (V2: 200; the budget formula is life entries + chunks + 98). Frame time on a real GPU is not measured: only software
rendering under Xvfb was available. Chevrons only stand on the outside of real bends and point into them; the driftwall carries the
direction on the outside of the ring.

## Pit lane (Round 4, 2026-10-09)

Source of truth: `tools/asset_import/tracks/razorline_pit.py` (the numbers `PIT` and the centre line), `razorline_pit_data.py` (walls, openings, gate spans, bays, markers, respawns: the `pitlane` block of
`track.json`), `razorline_dress_pit.py` (the dressing, placed from that data only) and `circuit_features.pit_lane` (the painted floor). Runtime: `game/core/track/pitlane.lua`.

**Layout.** The lane leaves the racing line 90 m before the finale chicane (`entry_node`, finale straight), swings out to the outside of the last corner (a 24 degree left arc, a straight, a
right arc), runs west of the start straight 26.2 m from its centre line, passes twelve bays (10 m pitch, `PIT.bays`, 120 m of bays beside the Riot Arena) and merges into the left edge of the start
straight about 20 m before the Riot Kicker (`exit_node` 22). 381 m long against 329 m of racing line between the same two nodes (a validator rule requires at least 110 %). 8 m wide (the flared mouth 14 m for its first 16 m),
a 5.2 m apron in front of the bays, the stop box of each bay 3.8 m x 6 m. The crew sees the track side (stands, crowd, pyro) across the pit wall zone; the pit side has the service area.

| s (m along the lane) | What | Hooks (`pitlane.markers`) |
| --- | --- | --- |
| 0 - 16 | the mouth: flared, orange edge lines, painted chevrons, hazard nose pieces where the walls meet the racing barrier | `pit_entry` |
| 35 | the PIT ENTRY gantry over the lane (lit sign, red triangles, status lamps), the PIT arrow board in the pocket behind it, a PIT LANE board | `pit_speed_start` (35 m) |
| 35 - 192 | the lane: south run and the loop around the last corner, scaffold crowd towers, banners and masts outside | |
| 189 - 309 | the bays: twelve garages behind a counter (collision line), numbered signs, crew, carts, tyre stacks; truss spans over the lane; six team stands in the pit wall | `pit_bay_01` ... `pit_bay_12`, `pit_timing` (the finish line crosses the lane here) |
| 321 - 381 | the PIT EXIT gantry (green), the tail, the merge, nose pieces at the racing barrier | `pit_speed_end` (321 m), `pit_exit` (381 m) |

**Not a route.** A route (shortcut) never straddles a checkpoint gate; a pit lane crosses five of them (22, 23, 24, the finish line and 2). The lane therefore shares the checkpoints: gates 23, 24, 1 and 2 carry a lateral `span`
(`checkpoints[].span`, metres around the gate node, left negative) that covers the lane (gate 1: 40.7 m to the left, so the finish line continues across the lane and the timing line is painted there); gate 22 is crossed
inside the road width, where the lane still overlaps the racing road. `query.crossed` tests the plane against `[gate.lo, gate.hi]`. A lap through the lane credits 22, 23, 24, 1, 2 in order, exactly like the racing line:
no second finish line, no double count, no missed lap.

**Anti-exploit contract** (`tools/validation/pitlane.py`, `tests/test_pitlane.py`, `tests/razorline_pit.lua`, `./tools/defold pit-probe`):
- the lane crosses exactly the gates that lie on the racing line between its entry and its exit, once each, in lap order, inside their span (no skipped gate, no early or second finish);
- it is longer than the racing line it replaces (>= 110 %) and slower by geometry alone: the same pilot at the same speed cap needs 22.6 s between gates 22 and 2 on the lane against 12.9 s on the racing line (loss 9.7 s, the target is 5-10 s; no braking fields, no timers, no speed hacks);
- a reverse run, a pass without gate 21, a second pass in the same lap and a recovery grant nothing; the road-side pit wall, the counter wall of the bay row and the racing barrier hold a kart that tries to cut between lane and track;
- the pocket between the racing barrier and the pit wall is not road (`query.surface` offroad): nothing drivable lies between them.

**Surface, walls, recovery.** `query.surface` knows the lane polygon (`pitlane.contains`, with the apron), so the lane is road (grip, the off-track watchdog stays quiet). The walls are collision boxes along the authored
polylines (`track_geometry.pit_walls`), the lane floor has its own slabs (`pit_road`), and the left racing barrier has openings at the mouth and the tail (`pitlane.openings`, read by `wall_gap`). Recovery:
`race_manager.recovery_spawn` returns to a **pit respawn** (`pitlane.respawns`, about every 36 m, each tagged with the gate the lane has passed there) when the kart is in the lane and not on the racing asphalt, otherwise to
the racing respawns as before; never credit, never on the racing line, never behind a wall. The colliders grew from 1010 to 1155 of the 1400 budget.

**AI.** The race AI never turns into the lane (its lane is clamped to the road; the openings are on the barrier, not on the line); `tests/razorline_pit.lua` records zero ticks of a flying lap on lane-only ground.
The lane is also an AI pit line for later: `pitlane.ai_route` is a route-shaped polyline (`ai_path`, `ai_info`): 12 nodes of racing line with the speed ramping down to the lane's entry speed (a bot is slow before it
leaves the line; the legacy AI drops a route more than 7 m from its line, so it has to be handed over on the line), the lane, and 6 nodes of departure. `racing.review_route=riot_pit:<metres>` (metres from the lane entry) drives the
autoplay AI along it, and the lap probe profile `pit:<laps>` (`pit:010` takes the lane on lap 2 only) hands it to the AI at the approach on the chosen laps. Nothing in a race uses it yet.

**Hooks for the pit gameplay task.** `pitlane.markers` (`pit_entry`, `pit_speed_start`, `pit_bay_01` ... `06`, `pit_timing`, `pit_speed_end`, `pit_exit`: position, heading, arclength), `pitlane.bays` (stop position, lane point, service zone, garage footprint),
`pitlane.points` (the centre line with drivable extents and authored AI speeds), `pitlane.respawns`, `pitlane.walls` / `openings`, `track.pitlane.segments` and `pitlane.locate / contains / progress` in Lua. A pit speed zone is
`pit_speed_start` -> `pit_speed_end` (arclength 35 -> 286 m, entry gantry to exit gantry); a service trigger is the `zone` box of a bay. No code reads these yet (the probe and the review start are the only users of the lane data besides
surface and recovery).

**Dressing (the kit is in `assets/blender/metal/README.md`, 29 modules).** Pocket (between the racing barrier and the pit wall): three crew platforms with strategy desks, light masts, a power box and cases. Pit wall: plain, fenced and
lamp pieces, noses at both ends. Lane: PIT ENTRY / PIT EXIT gantries, the painted floor (white centre dashes, orange chevrons, numbered service boxes, the timing line), overhead trusses with work lamps, bay signs. Apron: crew with a tyre or
an air wrench, a cart, cases or a tyre stack per bay. Garages: three equipment variants with alternating fascia colours and an end cap. Outside: scaffold crowd towers, banners, masts. Light: warm pools over the bays, red at the mouth, green at the tail.
The grandstands, speaker towers and pylons of the arena's pit side were removed (the lane footprint is reserved in `layout_props.Placer.free`), the track side keeps its crowd: the asymmetry is the point.

**Evidence** (this tree, real engine under Xvfb, scripted bots; physical gamepads, human laps and GPU frame time are not measured): see "Round 4 evidence" in `docs/verification.md`.

## Polish pass V2.1 (2026-10-09)

Goal: from a playable level to a finished one, without touching the lap. Everything below is art, lighting and placement; no gate, node, pad,
hazard, route, collider, AI or tuning value changed (`./tools/validate` pace bands and the lap probes are unchanged, see "Evidence").

**Audit.** The V2 lap was driven at 20 chase-camera nodes (arena, three in the alley, breakneck, three on the bridge, the descent, four in the
pit, catwalk, two on the ring, two in the finale, finish) and judged for readability, density, depth, landmark, asset quality, light, material
variety, crowd, repetition and silhouette. Findings and what was done:

| Area | Finding in V2 | V2.1 |
| --- | --- | --- |
| Riot Arena | good, but dark crowd and stands that read as black blocks | two new grandstands (open / roofed) with a readable two-row crowd in a calm wardrobe, speaker towers (V2 never placed them because the start straight wraps over the finish line), lamp masts |
| Knife Alley | walls + one giant chevron per bend | overhead light spans with speakers and pennants, scaffold crowd towers, sponsor boards, tyre piles, barrier lamps, stage and yard gear; every third bend board is a compact post-mounted one |
| Breakneck Row | no identity | a tight scaffold net on both sides (12 towers, every 13 m), five light spans |
| Razor Bridge | a road on a platform, black void beside it | parapet trusses on both deck edges, two razor-blade portals (entrance and exit with lit signs and braziers), cable-stay fans from the three arches, a portal bent with a maintenance catwalk on every third support, hanging service walkways, scaffold towers, silos, halls and containers beside it |
| Core Pit | track + walls + signs | rebuilt portal with a lit CORE PIT sign, four wall types (plain, furnace bay, ventilation fans, pipe manifold with a service catwalk), roof rig with duct, pipe bundle and caged lamps, hoists, rebuilt presses (frame with guide rails, hydraulic housing and service platform; ram with rod, crosshead and roller shoes); the fans spin and the hoist load swings (life entries) |
| Catwalk Cut / Ring / Finale | thin outer ring: road, barrier, dark backdrop | three depths (below), lamp masts on the sweepers, brighter driftwall with buttress ribs and lit coping, painted yards and a rail siding on the infield |
| Skyline | one spiky silhouette repeated | the cubemap has three mixed layers (halls, silos, stacks, cranes, lattice masts, stepped blocks, a few gothic towers) and the placed skyline mixes tower-c, boiler stacks, masts, stage towers, halls, silos and cranes |

**Three depths.** Foreground (`razorline_dress_outer.trackside`, `overhead`): barrier lamps, sponsor boards, tyre piles, crowd fences, chevron posts,
stage/yard gear, light spans. Midground (`midground`, `breakneck`, `lamp_posts`): scaffold towers, container stacks, halls, silos, small stands 12-60 m
from the road, standing on the terrain. Background (`skyline` plus the cubemap): 64 mixed placements 70-210 m out and the three sky layers.
Placement is node-relative and seeded; `Placer.put` keeps non-spanning props clear of every road, route and previously placed prop, and
`route_clear` keeps the spanning boards, lamps, fences and gear 4-8 m away from the shortcut deck and its mouth flare.

**Crowd.** Fans are people (head with hair, torso, two-segment arms) in nine poses with six hair and four skin tones, a calmer wardrobe (dark band
tees, denim, a few reds, one-off pops), size variation and the occasional empty seat; two terrace variants alternate along the straights and the
sides of the arena, plus a crowd fence run, small stands and scaffold platforms.

**Materials and light.** Anthracite, graphite panel, concrete, rust, brick and chrome steel replace flat black in the new modules (alpha codes keep
paint / metal / matte / emissive separation). The dusk fill was lifted (`shade_color` .60 .42 .68, `fill_color` .36 .27 .43) so black shapes keep
their form, and practical light rules were added for the bridge gate, the furnace walls, the roof rig, the lamp masts and the stage tower.

**Pyro.** `flame-riot` was rebuilt as bulbous, S-curved tongues (red -> orange -> yellow) around the existing animated bright core and embers;
the flicker/stretch animation and the burners are unchanged, the bridge gates carry two braziers each.

**Gameplay safety.** No new collider; decoration stands outside the barrier line (pylon inner faces 9.3 m against a 8.7 m barrier line at the pit
portal, gate blades at the deck edge + 0.7 m, deck parapet trusses at the edge + 0.2 m). The one structure over the road is the light span at 7.2 m and
above (the chase camera and the kart pass below it).

**Review tooling.** `racing.showcase` has three opt-in track-review views for any `racing.review_node` shot: `5` side view from outside the road,
`6` from below and beside raised decks, `7` a high overview from behind (`tools/render_audit/capture.py --config racing.showcase=6 --node name=NODE:SPEED`).

**Where things live.** `tools/asset_import/tracks/razorline_dress.py` (orchestration, arena, alley, ring, finale), `razorline_dress_bridge.py` (truss, gates,
stays, piers, catwalks), `razorline_dress_core.py` (walls, roof rig, hoists, animated machine parts) and `razorline_dress_outer.py` (the three
depths, breakneck, lamp masts, ground patches, skyline). New life assets are registered in `assets/presentation.json`. The kit table is in
`assets/blender/metal/README.md`; the dusk cubemap comes from `tools/render_audit/skyboxes.py razorline_dusk`.

## Polish pass 3 (2026-10-09)

Goal: bring the lap closer to the *Razorline Riot overview* (the seven areas readable, hero moments, risk / reward) and to the Iron Chorus bar, without a
rebuild. **Layout fidelity:** the order (arena, knife alley, razor bridge, core pit, shortcut with jump, driftwall ring, finale) and every section outside the Catwalk
Cut are unchanged: Core Pit nodes 145-221 (400.7 m), the press rows at 187 / 206 / 213, the 24 gates and the pace bands. The lap has one more node (372, the nodes after the cut shift by one; the safe loop of the Catwalk Cut
bulges outward, `DETOUR` in the spec, so that the elevated part of the shortcut stays 5.7 m clear of the road; its chord and length equal the V2.1 loop). The reference
image was compared again for every area (silhouette, density, landmarks, height, trackside architecture, crowd, light, hero moment):

| Area | Gap to the reference | Done |
| --- | --- | --- |
| Riot Arena | crowd read as dark blocks from the chase camera | grandstands rebuilt (`riot-stand-e/-f/-g`): 6 tiers of 13 individual fans each in 14 poses, 8 hair / headwear styles, band tees, flags, phones, flares; braced rear, floodlight masts, speakers, LED valance on the roofed one |
| Knife Alley | single crowd row on the platforms | `riot-alley-stand`: two rows of fans, scaffold with floodlights, speaker stacks and a skull billboard |
| Razor Bridge | good (portals, arches, stays, parapet trusses); the pier / arch were near-black | piers, arches, banners re-lit (material pass); under-deck and side views checked (`racing.showcase` 5 / 6) |
| Core Pit | hanging machinery missing (the reference shows heavy blocks on chains) | `razor-core-chains`: two ballast blocks on chain bridles and a curtain of hooks under the roof rig on every second roof module; the walls, roof and portal re-lit |
| Shortcut | a plain 6.6 m catwalk with three kinks, no jump | the risk jump over a machinery pit with fire (see "Shortcut" above): gate, aprons, climb, ramp, pit, crane, landing, descent |
| Driftwall Ring / Finale | good; the driftwall black panels | driftwalls re-lit, lamp masts and stands as before |
| Skyline | mixed after V2.1 | unchanged (halls, silos, stacks, masts, cranes, stage towers, a few gothic towers); the near-black gothic tower and crane were re-lit |

**Material pass.** Near-black vertices of the Razorline kit fell from 26 % to 4 % (kit README). The darkest modules were re-exported with their blackest colours lifted to dark
anthracite / warm brown / plum (floor 0.12, strength 0.5, emissive untouched, geometry unchanged); chevrons and tyres keep their black for contrast. Red stays the accent.

**Colour correction.** The first Polish 3 export had a colour-space bug (bmesh colour layers are sRGB bytes, the exporter decodes them to linear: everything came out about three times too dark), which made the surroundings look emptier than V2.1: dark grandstand skeletons, a dull crowd, a navy shortcut. All twelve modules were re-encoded and re-exported (kit README, "Colour pitfall"); the terraces are warm sand again and the crowd wardrobe is bright. Compared old against new from the same chase-camera and overview positions, the stands, the crowd and the roofs now read brighter than in V2.1.

**Light.** Hazard light on the shortcut (hot orange pools at the gate, the ramp, over the pit and on the landing), neutral cool light on the safe loop; the grandstand rules follow the renamed stands.

**New kit (12 modules).** `razor-cut-gate / -ramp / -climb / -landing / -pit / -crane / -apron`, `razor-core-chains`, `riot-stand-e / -f / -g`, `riot-alley-stand`
(measurements in the kit README). Removed: `riot-stand-c`, `riot-stand-d`, `riot-stand-small`, `riot-alley-wall` (superseded; nothing references them).

**Tooling.** `./tools/defold cut-probe --track razorline_riot` (13 jump scenarios in the real engine, expectations in `tools/validation/cut_probe.py`),
`tests/razorline_cut.lua` (in `./tools/validate`), `racing.review_route=<route>:<metres>` and `capture.py --route name=route:metres[:speed[:delay]]` to review any shortcut deck,
`ai_min_speed` on a route (`game/core/ai/driver.lua`).

## Round 5: final polish, validation and freeze (2026-10-10)

Not a rebuild and not a new feature. The V2.1 / Polish 3 / pit-lane state was audited in the real engine (chase camera at 60 nodes, five side / below / overview views, the
whole shortcut, every pit-lane station), then only what the audit proved weak was fixed. Everything else stayed.

| Finding | Evidence | Fix |
| --- | --- | --- |
| **The Catwalk Cut was announced to every kart that merely drove the safe loop.** The mouth is flared (9 m) and its first 14 m lie on the main road, so each bot on the loop crossed the entry gate, got a shortcut attempt in the telemetry and 1 s later a `deck` failure (16 failures in each of the two foundation races). The same `special_route_enter` / `special_route_failed` events drive the `solo_entry` cue and the solo music hook in `core/audio/feedback.lua`, so a human who drives the loop would have triggered them too (not listened to, read from the code). | `foundation-smoke` logs `FOUNDATION_ROUTE_FAILED ... reason=deck` at x = 451.5, z = 204.5 (5 m from the route axis) for 7-8 karts per lap. | `CUT['confirm_gate'] = 3` in `razorline_cut.py`: a route with `confirm_gate` keeps a *pending* entry (no event, no route state, no cue) until the kart crosses that route gate on the narrow deck (the second kink, 14 m along the chord); leaving the deck first drops it silently. `routes.step` only; routes without the key behave as before. After: 0 route failures in both races; 27 of 27 attempts completed in the 12-kart race. |
| Pit-lane floor flickered at the mouth, the merge and the apron edge (z-fighting). | Zoomed captures of `pit00`, `pit335`. The lane slabs share the top (y = 0) with the racing road (collision contract), so the painted floor was coplanar with the road where they overlap. | `circuit_features.PIT_LIFT` = 25 mm: the painted lane floor stands above the road (visual only, no collision change). Re-captured: clean. |
| `cut-probe` failed 4 of 13 on a label (`failed:recovery`). | Round 4 evidence; `runtime.respawn` now reports `failed:recovery`. | The expectation accepts `failed:recovery` (a lost kart is still a recovered failed jump). No physics value changed. |
| The cost of a deliberate fall was only argued, not measured; the pit-lane gate contract only tested by pilots. | - | `cut-probe` timed scenarios, `tests/razorline_exploit.lua`, `cut_gamepad_probe.py` (below). |

**What stayed untouched because the audit found nothing:** layout, gates, hazards, pads, collision, pace bands, the arena, Knife Alley, the bridge (silhouette, arches, stays, parapets, under-deck views),
the Core Pit (roof rig, presses, chains, telegraph lamps, readable floor), the shortcut gate / ramp / pit / crane / landing, the ring, the finale, the pit lane's dressing and the crowd (individual people, 14 poses).
No sight of a primitive cube, a floating object or an unfinished transition in the chase camera, the below views of the bridge and the ramp, or the overviews.

**Shortcut, measured** (`./tools/defold cut-probe --track razorline_riot`, real engine, 17 scenarios, all as expected): the same start 36 m before the mouth until the next mandatory gate is credited:
safe loop **9.43 s**, clean jump **7.27 s** (gain 2.16 s, the contract is 1-6 s), a deliberate fall at 10 m/s recovered at once **13.90 s** (loss 4.47 s), at 14 m/s **11.70 s** (loss 2.27 s): falling on purpose is
never faster than the safe loop. 18 / 22 / 25 m/s and a boosted 25 m/s land, 10 and 14 m/s do not, a heading error of 0.12 rad misses, 0.04 rad is forgiven; the deck, the ramp and the platform are `road` for the whole run
(`deck_offroad` = 0 on every completed run). A kart that falls short is `offroad` in the walled pit (the watchdog and the recover key apply) and returns to the safe loop without credit.
**Controller** (`cut_gamepad_probe.py`, uinput virtual Xbox pad, the game's own deadzone and curve): Knife Alley without and with the drift button and with an imprecise-stick weave, the shortcut entry and
the jump at 22 m/s, with and without a weave of 0.05: all 5 pass (0 walls, 0 recoveries, the jump lands with an impact of 10.4). The pit lane passes the same way (`pit-gamepad-probe`, 21.4 s through the lane).
**Pit lane anti-exploit, gate level** (`tests/razorline_exploit.lua`, 37 assertions, mutation-checked): forward / backward / back-and-forth passes of the finish line, the gates 23 and 24 and the span edges in the lane
and on the road count once; outside the span nothing counts; lane and road mixed at the line count one lap; a finished racer cannot finish again. Engine side: `pit-probe` 11 of 11 with the twelve-bay lane (lane 22.63 s against 12.90 s on the racing line, loss 9.73 s).

**Pace (final, real engine, parked field, flying lap):** normal 78.26 s, novice 85.63 s, expert 72.18 s (3 of 3 shortcuts), route-only 75.71 s, a lap that takes the lane 83.95 s (against 78.28 s the same lap: +5.7 s; both laps
of `pit:010` together +7.4 s). Inside the 1:00-1:30 band and in the 1:10-1:20 target for a normal driver. Pure-Lua pace bands unchanged (85.6 / 78.3 / 72.2).
**AI (real engine, `foundation-smoke`):** 8 karts (headliner, 5 laps) and 12 karts (legendary set, 7 laps) all finish, 0 recoveries, 0 hard resets, 0 route failures, 0 ticks on lane-only ground; in the 12-kart race 27 of 27 shortcut
attempts completed and 46 of 46 jumps landed, in the 8-kart race the bots (shortcut competence 0.57) stay on the safe loop. Stability over show: nothing was tuned for the AI.
**Performance (software rasterizer, Xvfb, not a GPU result):** engine profile of the review nodes of all eight areas (3.4-4.8 ms simulation, 50-116 draw calls, 196 model components, 1.8 M triangles, 1.0 GB, nothing near a budget):
the arena, the core pit and the pit lane are the busiest (94 / 110 / 116 draw calls), Iron Chorus has 74 at its review node. A hardware measurement was tried on the desktop session (`render_audit/benchmark.py`, Vulkan and OpenGL on the Radeon 780M)
and returned 1 frame per second for every scene including Iron Chorus: the session was idle / screen-blanked and vsync-throttled, so it is **not a measurement**. Nothing was reduced.

**Freeze.** See the banner at the top. After this pass the track changes only for a bug, a collision / AI / performance / gameplay problem, the real pit-stop task or an engine compatibility issue, never for taste.

## Final polish (2026-10-12)

The freeze above was lifted for the final pass over all five tracks ([../final-track-polish.md](../final-track-polish.md)); the layout, gates, hazards, the Catwalk Cut, the pit lane and pace are untouched
(`cut-probe` 17 scenarios, `pit-probe` 11, `lap-probe` unchanged). What changed: the pit lane floor in the racing asphalt, **road wear** along the whole ring, four **animated riot terraces** (punks with neon
mohawks, flares and phones) on the finale straight, at the detour and on the ring, collision for the press frame legs and the bridge burner pylons that stand inside the barrier line.

## Surfaces, weather and readability (Sprint 6 R02-T14, 2026-12-17)

Razorline Riot has no `grip_zones`. What changes grip under a kart: the weather road (rain ladder clear to heavy rain, the storm scenario; no snow, no night), standing water
(8 puddles, aquaplaning above 17 m/s), the two Gravel & Dust fields (H2) and the two Deck Rivets fields (H4) while they are live, the pit lane pace and the tyre set
([grip contract](../grip-contract.md)). Steel decks, the bridge, ramps, the cuts, pads and the shutters/sliders (solid bodies) change sound and look, not grip.
Material classes of the track (`track/material.lua`): asphalt, pit, route and metal (the two shortcuts), kerb, deck (shoulder on the bridge and ramps), ground. Pinned by `tests/razorline_surfaces.lua`.

Three findings, all measured:

* **Two pairs of puddles on opposite sides of the road, 18.5 m (nodes 248/252) and 22.5 m (351/356) apart**, planner minimum is 50 m: together they cover the whole width, no dry line at
  aquaplaning speed. Node 356 was hand-moved in R02-T12 (from 367, out of the Deck Rivets window) and also ran 0.86 m over the road edge. Neither pair has a legal place left
  (planner rules, spacing, hazard gap of 10 m): nodes 252 and 356 were dropped (R02-T14), node 79 (R02-T15) nodes 91, 108, 330 and 351 (R02-T16) and nodes 56, 163 and 196 (2026-12-30, below), 8 puddles remain, none within 4 nodes or 10 m of road of a hazard footprint, none within 16 nodes behind a boost pad.
* **A puddle was only a faint patch on the dark asphalt** in heavy rain (eye pictures `REPORTS/R02_T14_evidence/before/`). The road shader adds the reflection of a light pool to standing
  water nearly three times as strongly as to wet asphalt (`lowpoly.fp` `pool_spec`, factor .9 + 1.8 puddle), so every puddle now has one cold-steel light pool of its own
  (`razorline_dress.py` `puddle_light_pools()`, read from `weather.json`: radius 9 m, intensity 0.40, priority 1.4 under every authored pool, static, no music entry, 0.5 m over the road).
  The glint shows on MEDIUM and above (checked on HIGH and MEDIUM). Each pool carries `puddle` (its node): `lighting.lua` ties it to the fill of that puddle, so a dry road keeps its colour, a pool without light is never picked, and LOW and PERFORMANCE never pick one. (R02-T14 had them 3.2 m up at intensity 0.85, tied to the road wetness by a field `wet_only`; by the shader formula such a light is mirrored about 8 m in front of its puddle. Since the rework of 2026-12-23 they follow the Cathedral rule and `wet_only` no longer exists.) LOW and PERFORMANCE have no pool reflections; there the road shader lifts the puddle itself with the flat horizon colour (all rain tracks, see `docs/weather.md`).
* **Hazard warnings in rain**: see `warnings-rain/` against `warnings-dry/` in the evidence.

The grip numbers and the weather model are unchanged. Evidence: `REPORTS/R02_T14_evidence/`.

## Twelve-kart navigation (Sprint 6 R02-T15, 2026-12-17)

Nothing in the lap data changed for this package. Against the lap before the Sprint 6 track work (`07d06912`) the road has 380 nodes (372 + the eight of the pose-neutral Cutline Alley loop, R02-T05), the
Razor Bridge heights were eased (R02-T01), eight gates moved on purpose (`gate_17` 256 -> 218, `gate_18` 272 -> 265, `gate_19` 288 -> 275, `gate_20` 304 -> 308, `gate_21` 320 -> 328, `gate_22` 335 -> 343, `gate_23` 350 -> 358, `gate_24` 365 -> 373; all pinned in
`tools/validation/nav_ids.json`) and 15 respawns were re-planned around route and hazard windows (none missing). Since the T14 baseline (`3dd4f63e`) no node, gate, respawn, route or pit point moved.
`python3 tools/validation/nav_graph.py` passes.

| Package name | Repo id | Fork -> rejoin (entry gate) | AI decision |
|---|---|---|---|
| Overdrive Deck | `catwalk_cut` (bridge, route jump `cut_kicker` = Riot Gap) | 221 -> 263 (18) | `shortcut_usage`, `ai_min_speed` 16 |
| Cutline Alley | `cutline_alley` (corridor) | 279 -> 306 (20) | `drift_skill`, `ai_line_mistakes` 2.0 |
| Container Kick | `kicker_normal` / `kicker_risk` (road jump site) | node 25 | lane choice |
| Pit lane | `riot_pit` | 341 -> 22, 12 bays | pit strategy (`slot_ai`) |

Hazards (16): Core Presses (3 pairs), Alley Jets (2), Razorline Shutters (2), Gravel & Dust (2), Cargo Sliders (2), Deck Rivets (2); none needs AI code, they use the shared `hazard_lane`.

Twelve-driver census races (all five difficulties, dry, storm, wet day) and three long races with pit stops: 12/12 finish every time, no gate skipped or credited twice, no wrong lap, no route left open, no
pit deadlock, merge forecasts inside the window. Both routes are used by all 12 drivers on every difficulty but warm_up (Overdrive Deck 9 of 12 there; take rates 28-89 %); the Cutline Alley wall failures
are 2 of 848 entries. Six recoveries in twelve races: **five were one reproducible weather defect of the Razor Bridge approach** (nodes 80-91, rain only, fixed below), one a wet slide at the ring (node ~302).

**Weather defect found and fixed (puddle 79; two more puddles in R02-T16, see the acceptance section).** Five of the six recoveries were one rain-only defect: the Alley Exit boost pad (`alley_exit_boost`, node 68) feeds a 100 degree left bend (nodes 68-81, about 37 m radius,
authored speed 20-21 m/s) at 27-30 m/s, and the puddle on node 79 lay in that bend (aquaplaning above 17 m/s). On a wet road (`storm`, `wet_day`) the AI slid over the outer edge at nodes 80-82, drove on the ground
beside the climbing bridge and was put back by the "fell below road" rule once the deck was more than 4 m above it (nodes 88-91, 1.2 s grace). Dry: 0 in 6 races; weather: 5 in 6. The first suspect, the pad, was
wrong: moving it to node 84 (behind the bend) left 4 recoveries in the same four wet races (probably because the boost then fed puddle 91, not proven); removing only puddle 79 left **0 in the same four races**. Puddle 79 is removed,
not moved (no replacement place was searched), then 15 puddles remained, the pad and every other number stayed. `tests/razorline_surfaces.lua` now forbids a puddle in a bend (mean turn 4 degrees a node or more) within 16 nodes
behind a pad; on the old data it fails on exactly node 79. R02-T16 replaced it by the plainer rule "no puddle within 16 nodes behind a pad" and pinned nodes 79, 91, 108, 330 and 351.

`tools/validation/track_elements_engine.py` already trialled both routes; `tests/test_nav_contract_table.py` now keeps the table in `docs/nav-contract.md` equal to the track files (the Iron Chorus and Razorline
rows had drifted). Evidence: `REPORTS/R02_T15_evidence/`.

## Track acceptance (Sprint 6 R02-T16, 2026-12-17)

Acceptance of the whole Sprint 6 Razorline work (R02-T00..T15): every mandatory module is in the track data and passes its probes (Cutline Alley and Overdrive Deck, Riot Gap J1, Container Kick J2, Razorline Shutters H1,
Gravel & Dust H2, Cargo Sliders H3, Deck Rivets H4, the 12 container garages, the stage, the crowds, the light pools), all five race lengths run with twelve karts (long races with damage and pit stops, the census
with routes, jumps and hazards), engine probes pass (collision 361, laps, 12-kart races dry and in heavy rain, pit lane 11, J1 and J2 ramps, both routes). Pictures at 1280x720 (dry and heavy rain) and 1280x800
(dry) of every module with two camera kinds, and a top view of the whole lap, are in the evidence folder.

**Five wet crash places removed.** In the 12-kart rain races a kart aquaplaned at pad speed (27-35 m/s, limit 17) on five places: node 79 (R02-T15), node 330 (8 nodes behind `ring_boost`, three nodes before the
finale chicane: wall at 30 m/s, impact 15-19, 3 of 6 engine races), node 91 (bridge climb, 23 nodes behind `alley_exit_boost`: wall at 30 m/s, impact up to 15, 5 of 11 engine races) and node 108 (8 nodes behind
`bridge_boost`: a kart left the 8 m high bridge deck there and fell, wet census race headliner 733). 330 and 91 were each removed on its own and the same engine races rerun: 0 of 6 wall hits at that place without
puddle 330, 0 of 6 without puddle 91 (dry races never did). 108 is a measured fall in the analytic census (trace in the evidence folder), not an isolated A/B. The puddles were removed, not moved (no replacement place
was searched); 11 remain. `tests/razorline_surfaces.lua` pins nodes 79, 91, 108, 330 and 351 and keeps the rule "no puddle within 16 nodes behind a boost pad".
Node 351 (finale chicane entry, 29 nodes behind `ring_boost`): wall contacts at node 352-353 at 18-25 m/s (impact mostly <= 10, once 16.7) in 6 of 24 engine rain races, 0 of 12 without the puddle (seeds 731-742, `no351/`).
Evidence: `REPORTS/R02_T16_evidence/` (`no330/`, `no91/`, `rampseries/`, `final/`, `trace/`).

## Rework after the track packages (2026-12-23)

* **Pit lane funnel** (`taper` in `razorline_pit.py`): the apron opens over 16 m before bay 01 and closes over 12 m behind bay 12 instead of a step ([pitstop.md](../pitstop.md)).
* **Marks on the road.** Boost pads and landing zones are now painted on the surface of the road (`circuit_features.boost_pad`, `landing_strips`, `road_under`); until then plain pads and landing zones had a fixed height of 1-9 cm and lay invisible under every raised road. Here that was `bridge_boost` on the bridge, 8 m up.
* **Puddle lights** hang 0.5 m over the road at intensity 0.40 instead of 3.2 m at 0.85 and follow the fill of their own puddle (see "Surfaces, weather and readability").
* **Pit cost of the AI** 21.5 s instead of 15.0 s ([pit-strategy.md](../pit-strategy.md)), measured.

## AI

Route chances come from the track's `ai_trait` (`shortcut_usage`); hazard dodging uses the shared `hazard_lane`. Normal and novice bots enter
the Catwalk mouth but rarely hold it (their lateral error at the fork exceeds the 3.3 m half-width of the deck and the attempt is dropped without
penalty); expert and route bots complete it. No Razorline-specific code exists in the AI or the runtime. (Round 5: the entry of the route is only announced at `confirm_gate`, so the bots that decline the
shortcut no longer produce the attempt and the `deck` failure described above; the numbers in the earlier text were measured with the older entry rule.)

## Audio

Ambience profile `game/content/audio/worlds/razorline_riot.json` (zones `arena`, `alley`, `bridge`, `core`, `detour`, `ring`, `finale`, `pit`;
emitters on every `press_frame`; route `catwalk_cut`). Music ids and the 176 BPM clock are unchanged.

## Smooth road slabs (2026-12-30)

Road slabs in a bend on a slope lay too flat (the pitch was taken from the slab's chord, not from the road): two neighbours met in a step, a dark bar across the asphalt. `true_slope` (Frostfire has it since F05-T01) is set now.
Largest step before and after, on the centre line: 6.5 to 1.1 cm; five metres beside it: 9.9 to 4.9 cm. What is left beside the centre is what flat boxes cost on a twisted road. `tests/test_road_clear.py` pins both numbers.
Heights of the centre line, walls, pads, paint and the lap stay as they were.

## Wall hits of the AI in rain (2026-12-30)

The AI planned wet bends at or above the speed the road holds, so a boost pad, a drift boost or a puddle was enough to put a kart into the wall. The slab steps were not the cause (same races on the corrected
road: no fewer hits). Now it keeps 20 % of the limit back ([weather.md](../weather.md), "What the AI plans with"), and three puddles are gone where boosted karts still slid off: nodes 56, 163 and 196. Eight are left; the one at node 248 fills in light rain already (threshold 0.26 instead of 0.65), because 163 did that before.
Same seeds, twelve karts, three laps, rain and heavy rain in turn, crashes per race (knocks of one kart at one place count once): 7.0 before, 1.2 after; six new seeds: 1.3. Median lap 79.1 s before, 77.8 s after. No recovery, every kart finishes.
Left over: nodes 70 to 73, the bend behind the boost pad `alley_exit_boost` (7 crashes in 12 races, mostly while overtaking).
