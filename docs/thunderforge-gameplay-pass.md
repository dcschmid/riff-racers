# Thunderforge gameplay, collision and world-life pass (2026-10-13)

The track was **not rebuilt**: layout, gates, the three shortcuts' route data, the Hammer ramps' data, the pit lane's authored numbers and the pace are the ones of [worlds/machine-reign.md](worlds/machine-reign.md) (the lap probe reproduces the
calibrated times to within 0.3 s, see the end). This pass drove, captured and audited the track section by section and fixed what was not solid, not fair, not readable or not alive. It reuses the machinery of the Cathedral pass
([handover-track-3.md](handover-track-3.md) section 12): the static collision audit, the real-engine `collision-probe`, the opt-in corner mitre, the steel variant of `tools/blender/circuit_masonry.py`, the shared hazard runtime. Where the
brief asked for something the existing systems already did, they were extended, not duplicated (one new hazard kind, `burst`, is the only new runtime concept).

How it was done: the baseline of the old data was measured first (static audit, `collision-probe`, 6 chase-camera and 5 top-down captures of the mouths, the Hammer and the pit lane), then the track was changed in four rebakes and driven again by the real
engine after each (`collision-probe` 311 trials, `pit-probe` 11 scenarios, `cut-probe` 17, `lap-probe` three difficulties, a 12-kart field race, 22 chase-camera audit captures at fixed nodes). Everything is generated (`tools/asset_import/tracks/machine_reign*.py`
and the shared builders); no generated file was edited by hand.

## 1. Collision problems found and fixed

The static audit (`python3 tools/asset_import/collision_audit.py machine_reign`) found on the old data **142 gaps in the barrier** (0.6-2.35 m: one box per node on the outside of a bend left a gap a 1.7 m kart slips through), **199 nodes with wedge-shaped holes in the raised
road** (125,557 samples) and **145 ghost footprints** (solid-looking props in the drivable area without a collider). It now reports 0 / 0 (123,368 samples) / 0, and the real engine agrees (`collision-probe`, 311 trials, including 105 aimed at the joints between two barrier pieces).

| Found | Cause | Fix |
| --- | --- | --- |
| 142 barrier gaps up to 2.35 m | one box per node, each rotated to its own segment | `corner_miter` (opt-in, shared `track_geometry.mitre`): wall, route-wall, road and deck pieces of a kink reach to the mitre line. The probe now has *corner trials* that drive a kart 22 m/s at the joint of two pieces (every third corner joint of the road barrier; the corridor walls have no joint that turns by 3 degrees) |
| 199 nodes with holes in the raised road | the slabs of the road leave a wedge on the outside of a bend | the same mitre for the slabs; deck-only collision slabs under raised runs (colliders **1103 -> 906** of 1400) |
| **The pit wall was a comb of fins** (62 footprints) | the `tf-pit-wall-a/b/c` and `tf-pit-wall-nose` modules have their long axis along local Z; every other kit has it along X, and the shared rule `d -+ pi / 2` stood the pieces **across** the wall line: 6 m fins that reached 3 m into the lane while the collision was one continuous wall behind them (an invisible wall) | placed along the wall (`yaw = d`); the wall noses lie on the wall 2 m from its end. `tests/test_collision_audit.py` pins every `pit_wall_*` piece to its wall line |
| **The hall's wall panels were fins** (24) | `tf-forge-wall-a` is 1.7 m thick and 12 m long; `face='road'` stood it across the road and 3.6 m into the shoulder (0.4 m from the asphalt), with no collider | `face='forward'`: the panels run along the road at the hall's skin; the rotating gears sit on their road-facing face |
| a **rib of the forge hall stood inside the Furnace Cut** | ribs are placed along the loop's frames, the cut passes through the loop | ribs whose legs fall within 2.2 m of a corridor are not placed |
| the **Furnace Cut gate** had a leg 3.2 m inside the main road | fixed station on the chord | placed at the first spot where both legs are 5.5 m clear of the road (`clear_route_spot`) |
| the first **bridge truss** stood on the shoulder of the main road | fixed station near the fork | the first station where all posts are 4.8 m clear (`machine_reign_dress_cuts.clear_station`); posts 0.35 m clear of the deck edge |
| 24 pit crew, the broken bridge ends | decoration against the counter wall, structures in the 22 m gap below the ramp lip | documented as `GHOST_OK` with the reason (the crew is held 0.2 m off the counter wall by it; `cut-probe` drives the gap) |
| `hammer_risk` at 28 and 30 m/s touched a wall (the old probe: 191 of 193) | no body under the ramp | the steel ramp bodies have solid cheeks inside the plank edges (`ramp_supports`): the jumps pass at 12-30 m/s |
| `collision-probe` crashed on a track without ramp cheeks | the cheek trials indexed an empty list | skipped when the track has none; wall trials skip the 1.6 m connectors (a kart that slides past a connector along its neighbour says nothing about the wall) |

## 2. Hazards (four spots, seven mechanisms, none an obstacle course)

`tools/asset_import/tracks/machine_reign_hazards.py`; all on the 120 BPM beat grid (0.5 s), none on a gate or within two nodes of a respawn, none on a shortcut (the steam vents stand on the loop that the Furnace Cut bypasses), each telegraphed for at least a second,
each with more than 4.4 m of road free at all times, none an instant loss. The footprint of each is painted on the road (dark field, red-orange hatch) before anything moves, the same shared clock drives gameplay, visuals and audio, and the AI dodges to the free lane only when the hazard
will be live on arrival (`navigation.hazard_lane`).

| Hazard | Where | Cycle | What it does |
| --- | --- | --- | --- |
| **Lightning arc** (`burst`, new kind) x1 | Lightning Climb, the straight between the first S-bends, over the gorge edge | 5 s: quiet, 1.5 s telegraph (the lamp blinks, a small bolt crackles), live about 0.8 s | a coil on a mast over the outer edge of the road strikes a plate in the road edge; a hit costs a quarter of the speed |
| **Rockfall** (`press`) x2 | Cliff Run, inside of the sweeper, under the rock wall, half a cycle apart | 6 s: 1.5 s telegraph (the cluster shakes and sheds dust, a shadow patch grows), drop, 1 s on the road, crumbles | a cluster of eight rocks drops on the 8 m next to the wall; solid |
| **Steam vents** (`burst`) x2 | The Forge, the big arc of the loop, outside | 4 s: 1 s telegraph (the grate and the beacon light up, a short puff and a hiss), a column of steam about a second | not solid: a hit costs 15 % of the speed and kicks the kart 3 m/s toward the middle of the road; the Furnace Cut never meets them |
| **The Hammer press** (`press`) x2 | the straight before the left U-turn of The Hammer, one press on each side, half a cycle apart | 4 s: 1 s telegraph (the head hangs high, the beacon blinks), strike, 0.8 s down, hauled up | the hammer head (8 m across the road) comes down on the outer 8 m of its side; each side leaves more than 4.4 m, the two are down together under 12 % of the cycle, so the pair forces a gentle S |

`burst` is the only new runtime concept: the press cycle without a solid. A kart in the footprint of a live burst loses a speed factor and is kicked sideways, once per episode; a kart in the air above it is not touched; nothing stops it. Where it lives: `game/core/track/gimmicks.lua`
(`burst_collide`), `game/core/environment/life.lua` (`up` columns), `game/core/audio/ambience.lua` (steam hiss and spark crackle cues from the existing sounds), `tools/validation/expanded.py` (fairness: a telegraph of at least 1.0 s, live 0.6-2.0 s, 1.2 s of quiet, a speed cost and a push of 0-6 m/s),
`tests/hazards.lua` (the burst assertions), `tests/thunderforge_circuit.lua` (the track's four spots).

Colour language of the track, used consistently by the road paint, the lamps and the ramps: **red-orange = danger** (hazard fields, beacons, the risky ramp, the hammer's die), **yellow and black = a shortcut or a warning** (the lane markings of the mouths, the barrier terminals, the hazard bands),
**blue = the safe, technical route** (the safe Hammer ramp and its lane). Decoration never uses the beacon and the painted field: a flare, a lava lake or a spark shower is not a hazard.

## 3. Shortcut and ramp transitions

The old mouths were **a dark rectangle drawn on top of the main road** (the corridor floor was drawn over the part of the road it shares) and the Hammer ramps were **flat wedges on the asphalt**. Both are fixed in the steel variant of `tools/blender/circuit_masonry.py` (opt-in through
`palette.masonry = 'steel'`; the stone path of the Cathedral is untouched, and the four other tracks bake byte-identical chunks):

* **Mouths and exits** (Furnace Cut, Maintenance Tunnel, Broken Bridge): where a route still lies on the road its floor is **not drawn**, the road is painted instead: two dashed yellow edge lines and a yellow arrow every 8 m that point along the route, so the road visibly splits into a second lane that carries on as the shortcut;
  where the route leaves the road its floor starts with a **bolted threshold plate** (lighter steel, a weld seam, an amber edge) and continues as steel plate with hazard-striped kerbs and bolt heads. The barrier ends in a **yellow and black terminal with an amber lamp** either side of every opening (a raw cut end of a modular barrier read as a hole).
  The exit uses the same marks, pointing away from the corridor: the shortcut merges in at nearly the same heading and the same width, without a collision trap (the gap and corner trials pass).
* **The Hammer:** the two ramps now stand on a **steel body** (a welded wedge between two solid cheeks, a base frame with bolts) with their own colour code (**blue edge: the safe ramp, red-orange edge: the risky one**, matching the SAFE / RISK signs of the gantry), the road before them is repaved in **steel plates with weld seams and bolts**, and both ramps share it: each has its own coloured lane
  with chevrons, and a **hatched yellow and black gore** fills the strip between the planks and narrows away from them over 14 m. The AI keeps to the free strip when it does not line up for a ramp (`navigation.ramp_lane`, which every masonry track uses).
* **Furnace Cut gate, bridge trusses:** see section 1 (they stand where they do not touch the road). The Maintenance Tunnel keeps its portal with the hazard frame and the MAINTENANCE sign; its mouth now has the terminals and the painted lane.
* Not done: widening the main road before a fork (the dashed lane painted into the road does that job without touching nodes, gates or pads), a narrowing of the tunnel mouth, a landing in front of the bridge.

## 4. Pit lane

* **The fins** (section 1) were the main defect: the wall read as a row of fins across the lane edge while the real collision was an invisible wall behind them. Fixed for the walls and the noses.
* **Entry and exit:** the lane's shape is bound by the anti-shortcut rule of `tools/validation/pitlane.py` (the lane must be at least 110 % as long as the racing line it replaces). A shallower swing was tried (30 degrees on 75 m: 1.05) and would make the pit lane a shortcut, so the rule was not loosened. What is gentler instead: the mouth is
  a **long widening of the road** (eight nodes, 9 m either side of the line narrowing to 4.8 m, it was four nodes) and the lane **merges back over 80 m on a 50 m radius** (it was 74 m on 45 m; 92 m on 60 m was tried and ended the lane on the plane of the gate 3, so the lane no longer credited it).
* **Collision:** the pit wall pieces and noses are solid-looking and lie on their collision line; `collision-probe` drives into the pit walls at 18 places and the pit-probe's `pocket`, `garage`, `corner` and `recover` scenarios put a kart into the equipment: all pass.
* **Life:** the mechanic at each bay turns slowly toward the lane and back (twelve life entries; the second mechanic of each bay is a still landmark), roof ventilators turn over every third bay. Blinking service displays and tool carts were not added (the model budget is 256 components per race).

## 5. Background life (a few large motions)

`tools/asset_import/tracks/machine_reign_dress_life.py`, `machine_reign_dress_far.py`: **four far cranes slew their jibs** (a yaw sweep, one swing every 30-60 s), a **push-pull cargo train shuttles on a rail line** in the far valley, **two ingot carts with glowing ingots shuttle on short rails** beside the works, roof fans turn, the pit crew turns. On top of the earlier rotating gears, robot arms, flares, cooling-tower steam, lightning and windsocks.
Each carries a `deco_rank` that the quality tier's `deco` share compares with: the cranes run from LOW, the train and the pit life from MEDIUM, the carts and the fans from HIGH, ULTRA's longer prop distance adds the farthest cranes; the hazards are identical on every tier. 13 new CC0 modules ([assets/blender/metal/README.md](../assets/blender/metal/README.md)).
The brief's waterfalls, wind gusts in the cliff cables, a maintenance vehicle, a crane platform and sector numbers were **not built** (see the end).

## 6. Graphical glitches found and fixed

The comb of fins at the pit wall and the hall's wall fins (section 1), the dark patch on the road at every mouth (section 3), ramps that looked pasted on (section 3), a gate leg and a rib inside the road and the corridor, a truss on the shoulder, the pit wall noses that stood across the lane, and a **latent bug of `life.lua`**: a decorative prop that was thinned out by the quality tier or went out of reach got its scale set to 0.001 and never got it back (native animations never set the scale), so a gear, a crane or a fan that left the 280 m radius once stayed invisible; it comes back at its own size now, and animated props keep their size at creation.
The 22 audit captures (chase camera at fixed nodes all round the lap, before the last bake) show no z-fighting, floating prop, open seam or black hole; the new paint stands 3-4 cm above the road like the markings it joins.

## 7. AI, checkpoints and respawns

* The hazards keep two nodes clear of every gate and every respawn, the interval respawns near a hazard are dropped (`respawn_avoid`), so nothing respawns into a live hazard; the recovery tests of `tests/thunderforge_circuit.lua` and the pit-probe's `recover` still pass.
* The AI uses the shared `hazard_lane` for the new kind and the shared `ramp_lane` for the steel ramps (the Thunderforge twin ramps now have cheeks). The baseline bot of the Lua lap and the three probe difficulties take **no hit and need no recovery**, and take the three shortcuts (expert 3/3 each).
* Gates, spans and the exploit rules are unchanged: the pit lane crosses the same gates (spans on 1 and 2), the exploit test (29 assertions) and the pit test (77) pass; the routes' `confirm_gate` rules are untouched.

## 8. Performance

Baked chunks 558,872 -> 564,044 triangles (+0.9 %, 4,176 -> 4,466 objects: bolts, plates and the lane paint); the 13 new modules add 5,662 triangles, 2,108 of them the train far away. **Colliders 1103 -> 906** (budget 1400). Life entries 99 -> 115, model components 220 -> 236 of the race collection's 256
(`presentation_assets.py` enforces it; the first version of the life layer exceeded it by three and was cut back: one beacon per hazard instead of two, one animated mechanic per bay, four cranes and four fans). Native animations only (`rotate`, `sweep`, `oscillate`, `timed`), no new particle effect, no new script.
Frame time: see the verification table (software-render counters and, where measured, the real GPU).

## Evidence images

Before (left) and after (right), the same node, speed and camera, 1280 x 720 each (`docs/thunderforge-gameplay/`; the chase camera sits 8 m behind and 5 m above the kart, "top" is the high overview of `racing.showcase=11`):

| Image | What it shows |
| --- | --- |
| `tf-furnace-mouth-before.jpg` / `-after.jpg` | the Furnace Cut mouth: a dark rectangle laid over the road, then the road with its dashed yellow lane lines, the striped barrier terminals and the cut's gate where its legs clear the road |
| `tf-bridge-mouth-before.jpg` / `-after.jpg` | the Broken Bridge fork: yellow lane lines and arrows leading into the shortcut |
| `tf-tunnel-mouth-before.jpg` / `-after.jpg` | the Maintenance Tunnel mouth: a dark patch, then the terminals and the painted lane in front of the portal |
| `tf-hammer-ramps-before.jpg` / `-after.jpg` | the Hammer ramps: flat wedges on the asphalt, then steel bodies, blue (safe, right) and red-orange (risky, left) lanes and edges, repaved approach and gore |
| `tf-hammer-top-before.jpg` / `-after.jpg` | the same from above: the shared approach, the coloured lanes, the hatched gore, the press frames beyond |
| `tf-pit-fins-before.jpg` / `-after.jpg` | the pit lane's exit from above: the row of fins across the lane edge, then the continuous wall |
| `tf-pit-entry-before.jpg` / `-after.jpg` | the pit lane's entry from above: the fins, then the wall, the widened mouth and the swing |
| `tf-hammer-press.jpg` (after only) | the pair of hammers before the U-turn: one head down on its footprint, the frames with their guide sleeves, the painted danger fields |
| `tf-steam-column.jpg` (after only) | a steam vent live: the pale column (6 m) over the road edge, the lit beacon and grate, the Furnace hall behind |
| `tf-bridge-merge.jpg` (after only) | the merge of the Broken Bridge: dashed yellow lines and arrows that point along the route, the same heading and width as the road |

## What was not done, and why

* No human playtest, no physical gamepad (everything above is scripted bots, captures and counters).
* From the brief and **not built**: a widening of the road before each fork and a narrowing of the tunnel mouth, waterfalls and wind in the cliff cables, a maintenance vehicle and a crane platform, sector numbers and more environment signage, a second electric hazard, spectators on a Forge observation deck, blinking service displays and tool carts in the pit lane,
  a gust hazard on the cliff. Each is a placement or a module, not a system, and the model budget of the race collection (256 components) is the constraint that decides what fits.
* The AI's pit-stop behaviour is unchanged (the lane is still infrastructure only).
* The new hardware (hammer, vents, coil, ledge) was checked on captures and by the shared hazard tests, not by ear; the steam, spark and thud cues use the existing sounds.

## Where things live

| What | Where |
| --- | --- |
| Hazards (sites, parameters, hardware) | `tools/asset_import/tracks/machine_reign_hazards.py`; runtime `game/core/track/gimmicks.lua` (`burst`), `life.lua`, `ambience.lua`; fairness `tools/validation/expanded.py`; tests `tests/hazards.lua`, `tests/thunderforge_circuit.lua` |
| Steel architecture | `tools/blender/circuit_masonry.py` (`steel_*`, `fork_marks`, `terminals`), hooks in `tools/blender/build.py`, palette keys in `machine_reign.py` (`masonry='steel'`, `kerb_a`, `ramp_safe`, ...) |
| Collision audit and probe | `tools/asset_import/collision_audit.py`, `tools/validation/collision_probe.py` (`joint_trials`), `tests/test_collision_audit.py` (`ThunderforgeAuditTest`) |
| Dressing fixes | `machine_reign_dress_forge.py` (ribs, walls, gate), `machine_reign_dress_pit.py` (walls, noses, crew), `machine_reign_dress_cuts.py` (trusses) |
| Pit lane shape | `machine_reign_pit.py` (the comment explains the 110 % rule) |
| Background life | `machine_reign_dress_life.py`, `machine_reign_dress_far.py`, `life.lua` (`deco_rank`) |
| Kit | `assets/blender/metal/README.md`, "Thunderforge gameplay kit"; licence entry `thunderforge-gameplay-kit` |
