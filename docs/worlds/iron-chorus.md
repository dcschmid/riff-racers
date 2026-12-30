# Iron Chorus / Metal Circuit

A 1.94 km heavy-metal festival circuit, with 3–11 laps and 12 racers on every difficulty, laid out as a ring around one central landmark: the
**Main Stage** at the end of the start straight. Racers compete over 376 racing-line nodes and 18 ordered
checkpoints through seven named sections that all circle the stage, so the LED wall, the horned skull and the flame towers
stay in view from almost everywhere. The look is *Premium Stylized Low-Poly Anime Racing* in bright daylight: red, orange
and anthracite with electric blue and violet accents, a bright sky, large readable shapes and a road that always separates
from its background.

The lap geometry is authored in `tools/asset_import/tracks/iron_chorus.py` (layout, gates, pads, ramps, hazards, shortcuts)
and `tools/asset_import/tracks/iron_chorus_dress.py` (scenery and ambient life). The Festival Service Lane (pit lane) is data in
`tools/asset_import/tracks/iron_chorus_pit.py` and dressing in `iron_chorus_dress_pit.py`. `track.json` / `life.json` are their
checked-in output; never hand-edit generated arrays (see "Authoring").

> **FINAL / FROZEN BENCHMARK TRACK (V6, 2026-10-10).** Iron Chorus is the quality bar for the other four tracks. V6 re-aligned the racing line with
> the concept card and added the pit lane (see "Layout V6" and "Festival Service Lane"); the layout, sections, Main
> Stage, amp canyon, forge, backstage, elevations, crowd and art direction are final. Change it only for a real bug, collision fault, AI or
> gameplay problem, regression, balance or performance problem or technical incompatibility, never for another look pass. After such a fix
> run `./tools/validate`, `./tools/defold smoke` and `lap-probe`; a layout change also raises `record_layout` (see below). What the other
> tracks should take from it is in "Benchmark for the other tracks".

> **Node numbers.** The lap has had 376 nodes (1942 m) since 2026-12-15 (Sprint 6 I01-T16, two corners that tighten at their exit); before it had 368 (1949 m). Against the older numbering the nodes from about 55 on moved by
> +5 and the nodes from about 156 on (end of the loading spiral) by +8. The hazard bullets below, "Lap structure", "Festival Service Lane", "Gameplay features" and the shortcut table give today's numbers; the dated sections of single
> work packages (I01-T01 to I01-T15) and all probe readings keep the numbers of their day. The data is always `game/worlds/metal/track.json`.

## Gameplay, collision and world-life pass (2026-10-13)

Full report: [../iron-chorus-gameplay-pass.md](../iron-chorus-gameplay-pass.md). Layout, sections, gates, routes, ramp data, the pit lane's authored numbers and the pace are unchanged (`record_layout` stays 5; the normal bot flies 78.5 s). What changed:

- **Collision.** `corner_miter` is on (no gap in the barrier of a bend, no hole in the raised road except the declared Iron Leap pit, `deck_gaps`), the landing deck behind the Speaker Jump widens over 30 m instead of in one step, the apron props and crew of the pit lane are flush against the counter wall with a box each, a pit wall nose lies on its wall,
  the guitar monolith's flame towers stand clear of every road. Static audit 0 / 0 / 0, `collision-probe` 373 of 373.
- **Traps.** Next to the five forge presses: **stage pyro** (`stage_jet_1`, `stage_jet_2`: `burst`, cue `flame`, ten beats, on the inside of the arena sweep) and **two lifting road barriers** (`canyon_lift_1`, `canyon_lift_2`: `press`, eight beats, the Amp Canyon straight before the S). Hardware: `iron-flame-grate`, `iron-pyro-rack`, `iron-lift-barrier`, `iron-lift-pump`
  (`tools/asset_import/tracks/iron_chorus_hazards.py`).
- **Resonance Hammers (Sprint 6 I01-T09, H1).** `resonance_hammer_1` (node 314, outside) and `resonance_hammer_2` (node 320, inside, half a cycle later) in the right sweep behind
  the Backstage Bridge merge: a `swing` with a telegraph (a held hammer, `gimmicks.swing_angle`). Sixteen beats: cocked forward 3.4 m above the road (cooldown, 2.0 s), beacon lit and a
  wind-up of 7 degrees (1.2 s), then one full swing along the road through the outer lane (3.2 s; solid only while its head is below 1.4 m, 1.2 s of the cycle). The head (4.0 m wide,
  collider radius 1.75 m) hangs 3.45 m inside the barrier face: it covers the shoulder and 2 m of asphalt and leaves no gap at the wall; the middle 11.4 m with the `backstage_boost`
  pad are never touched (`tests/hazard_contract.lua` safe line). Hardware: `iron-hammer-boom` (gallows behind the barrier), `iron-resonance-hammer`, `iron-beacon`; cues of the press set
  (creak while it winds up, thud at the low point). The interval recovery point of the sweep moved behind the second hammer (`hammer_exit`, node 323).
- **Hot Grates (Sprint 6 I01-T10, H2): the heat slalom.** `hot_grate_1` (node 202, apex of the first bend, side -1) and `hot_grate_2` (node 212, apex of the second bend, side +1,
  5 beats later) in the gentle S of the guitar descent on piers, right after the two fire fret pads (the left pad lines a kart up for the first apex, the right one for its cold outside).
  Kind `grate`, a surface and never a hit. Twelve beats: dark (cooldown, 2.1 s), beacon on the barrier lit and the slots pulsing dull red (warning, 1.4 s until it can act), full
  orange glow (live, 1.4 s). Footprint 12.375 m from the inner barrier face (the kart's centre is on it from 1.05 m past the middle) and 16.5 m along the road, so each grate covers
  its apex and the middle; the outside of each bend stays cold (6.2 m of kart positions, `tests/hazard_contract.lua`; the grates are 47 m apart, two rows of the contract, room
  to change sides). The second grate runs 5 beats (2.03 s, about the time between them at racing speed) behind the first: the heat runs down the S with the pack. Dark means cut
  both apexes, glowing means slalom round them. While live a grounded kart on it has grip x0.55, traction x0.65, steering x1.08, at most 6 m/s^2 of lateral acceleration (`lat`,
  the wet road's `lat_limit` slot), 85 % of its top speed (`speed`, the slush slot: the slide scrubs speed) and a drift that charges 1.5 times as fast (`charge`, the slot of the
  grip zones: the reward for drifting across a glowing apex), applied by `zones.grates` in the grip window after the road ([grip-contract](../grip-contract.md), row 3b). Nothing
  is reset or pushed. Line probe (`REPORTS/I01_T10_evidence/probe/slalom_probe.lua`, behind the pads, real runtime): cold the apex line takes 4.20 s from node 192 to 214 (old numbers; today 200 to 222), through
  the heat wave 4.48 s, the tight dodge round both plates 4.45 s, no wall contact; owner 2026-12-13 ("stärker ... spannend"), the first placement on the outside lanes cost the
  AI nothing and a player 0.03 s. Hardware: two plates of the A07 kit per grate (`iron-hot-grate` + `iron-hot-grate-glow` at scale 2.0625, each tipped to the 9 % grade with the
  life entry's `pitch`, the glow with `lamp` + `glow`; two, not more, because the race collection has room for 256 model components), beacon `iron-beacon` on the inner barrier
  (26 m ahead of the first grate, on the flat headstock where it shows from the neck, 8 m ahead of the second). No painted footprint (`circuit_masonry.hazard_marks` skips
  grates, flat paint would float on the grade) and the barrier stays closed (`metal_props.piston_mouths`).
  Sound: its own sizzle from one CC0 field recording (Freesound 436470, a hot shovel in water; L38): `grate_warm` crackles while it warns, `grate_hiss` hisses as it goes live
  (ambience cue set `grate`, not the steam vent, which the stage jets play cue-free on a 10-beat cycle: rule R11), and the player's tyres hiss (`grate_sizzle`, `feedback.lua`
  on `grate_enter`) when the kart drives onto a glowing grate. Heard and approved by the owner on 2026-12-23.
- **Scaffold Sweeps (Sprint 6 I01-T11, H3): a light wave down the guitar body.** `scaffold_sweep_1` (node 172, at the first light mast of the body) and `scaffold_sweep_2`
  (node 182, at the third mast, 57 m on, where the neck starts to rise) on side +1, the outside of the loading spiral's exit (owner 2026-12-14: the body straight, both on one side).
  New kind `sweep` (`gimmicks.sweep_angle/sweep_state`, `sweep_collide`): a low light truss (the A07 `iron-scaffold-sweeper`, 0.41-1.1 m above the road) turns about a hub on the
  shoulder, 2.6 m from the barrier face, 2.35 m before its mast. Sixteen beats: parked along the barrier, pointing back up the road (cooldown, 2.6 s; hub and truss on the shoulder only,
  2.2 m free at the wall, so a kart on the wall passes behind it); its beacon on the barrier lights and the amber light fan `iron-sweeper-warn` grows from the hub over the lane
  while the truss creeps 6 degrees (1.2 s, still on the shoulder); then it swings 85 degrees out across the shoulder and 6 m of asphalt (0.6 s), stands there (1.2 s) and swings
  back (0.8 s). Collider: the hub column (radius 0.55) and a capsule along the truss (radius 0.4, 6.75 m), always solid; the parked or creeping truss only pushes (a fixture like the
  barrier), a moving or standing truss hits once per contact (`penalty` .7, `hazard_hit`). The AI sees its reach (9.72 m from the wall) while it is out (`gimmicks.extent`).
  The second truss runs six beats (2.43 s, the time a kart at the 24 m/s pace needs between them) behind the first: the wave runs down the straight with the pack. The other
  10 m of the road (8.4 m of kart positions, `tests/hazard_contract.lua`, one row) are never touched. Hardware: two trusses (`swing` + `axis y`, `sign` = side, the second tipped
  to the 3 % neck with the new life `roll`), two fans (`shadow`), a beacon each on the barrier (owner 2026-12-14: the second fan lies on the painted fretboard and read only
  faintly from 30 m; that took the hand count of the race collection to 256, and the test budget was raised to 320 the same day, engine limit 400); painted footprint
  (`circuit_masonry.hazard_marks`, on the grade for a sweep) and a closed barrier (`metal_props.piston_mouths`). The A07 ring `iron-sweeper-base` is not used (half of it would hang
  beside the deck). Cues of the press set (creak while it warns, clank as it stands out). Recovery: `respawn_158` and `respawn_174` fell inside the hazard windows
  (`respawn_avoid`); `respawn_157` (extra point `scaffold_entry`, the spiral exit) and `respawn_178` (`scaffold_exit`, behind the second truss) replace them (names of that day; today `respawn_163` and `respawn_186`).
- **Forge Grates (Sprint 6 I01-T12, H4): the closing hazard.** `forge_grate` (node 361, side +1) on the apex of the Main Stage finale U's first arc, between the pit lane mouth and the
  `finale_boost` pad (owner 2026-12-14: the inside of the finale, a steering lock; then the apex, with the gate moved). Kind `grate` with `cue` "forge": the Hot Grates' cycle,
  footprint and grip window (`zones.grates`), other numbers and another look. Ten beats: still (cooldown, 0.9 s), beacon on the inside barrier lit, an outline grows round each
  plate, pulsing dull red, and the lattice trembles (warning, 1.2 s), then the outlines turn full amber and the plates shake hard (live, about 1.5 s) and settle. Footprint 16.25 m from the inside barrier face and 16.25 m along the road:
  it covers the inside, the middle and the AI's apex line (-2.6 m, `REPORTS/I01_T12_evidence/probe/finale_lines.txt`; a kart's centre is on it from 3.93 m left of the centre line);
  the outside 5.5 m of asphalt are never shaken. The marked pit lane covers the middle of the road from node 353 to 357 and has left it by node 359, so the plates lie behind it,
  and they end 7 m before the boost pad. While live a grounded kart on it keeps 40 % of its steering (`steer` .4, `yaw_scale`) and 85 % of its top speed (`speed`); grip, traction,
  drift charge and the cornering limit stay, so it is a lock and a drag, not the Hot Grates' slide. Never a hit, never a push, no reset (`tests/iron_chorus.lua`,
  `tests/hazard_contract.lua`; validator `expanded.py`: a forge grate keeps grip, traction and charge 1 and steer .3-.7).
  Gate (old node numbers; today the last gate stands at node 368): the last gate stood at node 352, and `tests/iron_chorus.lua` forbids a recovery point in or right before a footprint; `gate_nodes` now keeps gates out of nodes 346-356 like
  the press rows, so it stands at node 356 (respawns `respawn_352`/`respawn_361` became `respawn_356`/`respawn_364`, `pit_respawn_02` now belongs to gate 17, nav pin renewed).
  The landing zones of the Speaker Jump end 66-74 m before the first plate. Hardware: six `iron-forge-grate` plates of the A07 kit (2 across x 3 along, scale 1.35417, GLB unchanged)
  with the new life `judder` (position only, upward only, 2 cm while warning, 5 cm live), six `iron-forge-grate-warn` outlines (`shadow` + `lamp` + `glow`, unlit: a still picture shows no shake, so warning and live differ in colour like the Hot Grates) and an `iron-beacon` (13 model
  components). Sound: the press set (creak while it starts to tremble, thud as it shakes; `ambience.lua` set_name and its twins in `world_mix.py` / `content.py`); the
  player's tyres do not hiss on it (`feedback.lua` plays `grate_sizzle` only for a grate without `cue`).
  Measured cost (2026-12-14): 0.07 s on the AI line, 0.14-0.15 s through the middle or the inside per live pass (line probe, 24 m/s, no wall contact); engine lap probe
  86.19 / 78.47 / 69.00 s for novice / normal / expert (I01-T11: 86.08 / 78.07 / 68.71 s), 0 hits, 0 recoveries.
- **Shortcuts and ramps.** `palette.masonry = 'steel'`: the mouths of the Foundry Lane and the Backstage Bridge are a painted lane that splits off the road (no dark patch), the barrier ends in striped terminals, the Speaker Jump ramps stand on steel bodies with solid cheeks and a repaved, painted approach. Since 2026-12-26 the steel floor and the kerbs of the Foundry Lane end at the edge of the asphalt and the cheeks no longer stop a kart at the plank edge, see [Ramp edges, shortcut lanes and bay numbers](metal-world-1.md#ramp-edges-shortcut-lanes-and-bay-numbers-2026-12-26).
- **Life.** The gantry crane and the ladle gantry roll on their rails, four pit mechanics turn, the forge gear turns (a negative animation speed used to stand still).

## Flow pass: grade and width transitions (Sprint 6 I01-T01, 2026-12-11)

Plan view, node numbers, gates, routes, hazards, ramps and the lap length (1948.6 m) are unchanged; only two transitions were smoothed in `iron_chorus.py`:

- **Descent off the headstock (nodes 190-223).** The height used to fall at one constant grade per piece, so the grade jumped 0 % -> -8.3 % at node 191 and -8.2 % -> 0 % at node 223, twice the largest step anywhere else.
  `ease_grade()` now re-profiles only the heights: the grade ramps in over `DESCENT_EASE` (24 m), holds at about 9.3 % (steepest segment 9.7 %, under the 12 % limit) and ramps out onto the forge straight. The largest grade step of the lap is now 4.0 percentage points (the Speaker Jump climb and descent, by design), the descent's is 2.6. The `descent_pier_*` scales and `descent_banner_*` heights follow the new heights.
- **Canyon exit -> guitar run-up (nodes 125-130).** The road was 14 m wide at node 124 and 16 m at node 125 (a 2 m step in one segment); it now widens over the run-up (14 -> 16 m).
- Measured, not changed: the loading spiral (R 27 m, constant, entered in two nodes) and the authored speed caps. The engine lap probe drives the spiral without a hit or a recovery; a human drive is still `NOT_RUN`.
- `tools/validation/nav_ids.json`: only the `main` digest of `iron_chorus` was re-pinned (heights and widths are part of the digest); node counts, gate, route, ramp and pit ids are the old ones.

## Concert light pass (Sprint 6 I01-T02, 2026-12-11)

Five warm light pools were added to `light_pools()` in `tools/asset_import/tracks/iron_chorus_dress.py` (generated into `track.json` / `track.lua`; shader-only pools of the existing rig, no geometry, no new code, no beat logic):

- **Entrance:** two gold pools either side of the start straight, 46 m past the line, outside the barrier (the two axes of a double-guitar rig pointing at the stage).
- **Setpiece (Guitar Bridge):** gold pool on the fretboard neck (`neck_start` + 8) and an amber pool over the crest (`headstock` + 3), where the descent brake point is.
- **Finish:** one warm gold pool on the closing sweep (`finale_end` - 8).

Intensity 1.3-1.8, radius 14-18 m, music entry energy .1-.3 / pulse .1-.15 (the existing data switch, lower than the older pools). They are static glows, no strobe, and they sit away from the blue jump-landing pool, the hazard lamps and the pit signage, which are untouched. The effect is subtle by day and shows most on the road and the fretboard; there is no night mode in this build (heavy rain is the darkest weather). Evidence: `REPORTS/I01_T02_evidence/`.

## Main Stage PA wings (Sprint 6 I01-T03, 2026-12-11)

The prepared modules `iron-pa-truss` (hung PA array with two amber blinders, 3,408 tris) and `iron-pa-stack` (two bass cabinets and two columns, 4,942 tris) are placed for the first time, in `dress()` of `tools/asset_import/tracks/iron_chorus_dress.py` (`PA_WING`, `PA_SCALE` 1.6): at each end of the Main Stage front one hung array at x = +-84, z = 241 and two stacks beside it, angled toward the start straight. Both modules are original geometry recoloured from the CC0 `LowPoly Concert Props` pack already listed in `assets/licenses/ASSETS.md` (no new import, no register change). Six props in total (2 trusses, 4 stacks): the stage, its burners, the skull and the grandstands are unchanged. Clearance: the nearest PA prop is 16.7 m from the road edge plus shoulder (one road width is 16 m), so it needs no collider beyond the default prop footprint and never hides the stage from the grid (`REPORTS/I01_T03_evidence/`).

## Twelve-kart navigation (Sprint 6 I01-T15, 2026-12-14)

No waypoint was lost in the Sprint 6 track work: 368 nodes unmoved since I01-T03, 18 gates (gate_13 236 -> 231 in I01-T08, gate_18 352 -> 356 in I01-T12, both pinned),
46 respawns (seven moved off hazard and route windows), the pit lane unchanged. Three shortcuts (`amp_cut` Foundry Lane, `backstage_cut` Backstage Bridge,
`backstage_step` Backstage Step with `step_kicker`), the Speaker Jump pair and the 12 bays are all reached through the existing AI route decisions.
Twelve-driver census races (all five difficulties, dry, storm, wet day) and three long races with pit stops: 12/12 finish every time, no gate skipped or credited
twice, no wrong lap, no route left open, no pit deadlock, merge forecasts within the window. Five recoveries in fifteen races: two are the designed route risks
(a fall off the Backstage Bridge deck, a Foundry Lane failure), one a wet slide in the hairpin, two a general-AI gap: in lap-one traffic a kart pushed past the
road edge yields with `target_lane = ai.lateral` (`game/core/ai/traffic.lua`, the only target not clamped to the road) and stays on the shoulder until the
3 s off-road watchdog recovers it (nodes 72-80 and 155-161). Not changed here (general AI, all tracks). `track_elements_engine.py` now trials the Backstage Step
too (`tests/test_track_elements_engine_routes.py`). Evidence: `REPORTS/I01_T15_evidence/`.

## Surfaces, weather and readability (Sprint 6 I01-T14, 2026-12-14)

Iron Chorus has no `grip_zones`. What changes grip under a kart: the weather road (rain ladder: clear to heavy rain, the storm scenario; no snow, no night),
standing water (8 puddles, aquaplaning above 17 m/s), the Hot Grates (`hot_grate_1/2`) and the Forge Grate (`forge_grate`) while they are live, the pit lane pace and the tyre set
([grip contract](../grip-contract.md)). Steel decks, ramps, bridges, conveyors and pads change sound and look, not grip.

Two puddles stood where the puddle planner keeps the road clear, because later packages put hazards on them: node 160 in the Scaffold Sweep window (I01-T11) and node 315 in the
Resonance Hammer window (I01-T09), aquaplaning on top of a hazard. Node 315 moved to node 319 (straight after the hammers, planner rules, same fill threshold 0.26); node 160 was
dropped (no other node of the lap passes the planner's rules). `weather_content.py` now fails on a puddle on a kept-clear node (`tests/test_puddle_places.py`).
The puddle at node 153 is gone too (Sprint 6 T04-T01 follow-up, 2026-12-24): it lay in the bend of the ramp on a 7.9 % slope, the planner allows 7 %. Nine rain races in the engine (twelve karts, four laps): 13 hard
wall hits and four recoveries behind it, none without it. The one legal place left (node 166, before the Scaffold Sweeps) still cost a hit and a recovery, so it was dropped, not moved. `weather_content.py` now checks the slope as well.
The puddle at node 72 is gone too (Sprint 6 F02, 2026-12-29): it filled in heavy rain only and lay on the outside of a bend the field takes at 26 m/s. The same fifteen races in the engine (twelve karts, 3 to 11 laps, dry, rain,
heavy rain): 61 hard wall hits at nodes 72-76 with it, none without it. All hard hits of the track fell from 140 to 103, those of 12 m/s and more from 72 to 29. The bends at nodes 228-233, 300-311 and 330-335 counted 41 instead of
19 in the same races (rain; no change there, open).
In heavy rain the hazard warnings change at least as many pixels as on a dry road (`warning_shots.py --weather heavy_rain`); a filled puddle reads as a mirror (HIGH) or a lighter
patch (LOW) about 25 m ahead. Evidence: `REPORTS/I01_T14_evidence/`.

## Stands, spectators and fan groups (Sprint 6 I01-T04, 2026-12-12)

All 18 stands (the main grandstand along the east side of the start straight, the pair west of it, the sweep, landing and finale stands) are now the Iron Chorus
module `grandstand-iron` with its spectators as a second landmark at the same origin: `STAND`, `STAND_CROWDS`, `fill_stands()` in `iron_chorus_dress.py`. The module
keeps the footprint of the old `grandstand-lite-a/-b` and `grandstand-tall-a`, so every stand stands where it stood (same 119 skipped placements apart from the
new fan groups). The spectators come in three layers with the same 103 people in the Iron Chorus clothing family: as built, mirrored, and recoloured; a stand never
shows the layer of a stand within 24 m (`NEIGHBOUR`). Stand triangles 244,618 -> 232,524 (the detailed `grandstand-tall-a` at the line is gone).

Eight standing fan groups (`crowd-iron-group`, six fans, moving crowd blocks) stand on the inside of bends 5.5 m behind the barrier line, at ground level only, at
least 30 m apart (`FAN_ZONES`, `FAN_SPACING`, `fan_groups()`, placed after every other prop so nothing else moves): two in the stage sweep, two in Amp Canyon,
three around the backstage and Speaker Jump loop, one in the finale U-turn. They bob with the beat and join the group reactions; with the 11 stage pit blocks the
track has 19 of the 20 allowed crowd blocks in 7 reaction areas. The groups alternate between `crowd-iron-group` and its mirrored variant
`crowd-iron-group-b` (`FAN_GROUPS`). The stage pit blocks (`crowd-block-a/-b`) wear the Iron Chorus clothing family since the same follow-up (teal, blue, violet and pink
tops recoloured, geometry unchanged). Counters and pictures:
`REPORTS/I01_T04_evidence/` of the Sprint 6 package.

## Competitive AI calibration update (2026-10-09)

The historical V4/V5 measurements below predate the shared boost correction.
All karts now respect the existing 38 m/s boost ceiling, and braking suppresses
boost acceleration. The old expert proxy benefited from overspeed acceleration;
its current analytic flying lap is 68.2 s (band 65–72 s), versus novice 85.7 s and
normal 78.1 s. Clean Amp/Backstage savings remain 1.90/2.23 s. Production Legendary
uses the new layered AI rather than the legacy proxy. Its clean/crowded pace,
seven-lap fields and real-Bullet evidence are recorded in
[competitive-ai-worklog.md](../competitive-ai-worklog.md). These bots do not replace
Daniel's personal Legendary balancing review. Earlier tables remain historical.

## Rendering 2.0 look (2026-10-10)

The track was art-directed again on the new renderer (details: [../RENDERING_2_0.md](../RENDERING_2_0.md)); layout, gates, pads, hazards, routes, AI,
collision and pace are untouched. `environment.look` in `iron_chorus_overlay.lua` sets the festival finish (warm sun, blue sky light, strong sun
shadows, soft warm bloom, violet shadow tint), the stylized asphalt (recognised by `road_color`) and one **painted zone**: the Guitar Bridge neck
(`x -7, z 387.4, 100 x 18 m, y 9.4-14.5 m`) is drawn as a rosewood fretboard with gold frets at true twelve-tone spacing, pearl inlays and six strings.
The Main Stage carries the 85 m tall horned **Skull Titan** (`main-stage-titan.glb`, see the kit README) and RIFFCHARGED on its LED wall; embers and smoke rise above the 40 flame
towers, the forge smoke plumes and the forge spark emitters. Retune the zone if the guitar moves.

**Guitar monolith (2026-10-11).** The guitar of the Guitar Bridge is the deck itself, so from the road nothing said "guitar". `guitar-monolith.glb` (1,792 triangles, scaled 1.5, 71 m)
is an upright red electric guitar on a stage plinth with four flame towers, standing in the infield beside the S-bend 9 nodes after the headstock; from the loading ramp the whole
guitar rises over the neck pylons and on the neck it stays on the left of the road, facing the driver. Layout, gates, pads, routes, collision and AI are untouched; two speaker towers
of the bridge's tower rule no longer stand where the plinth is. Constants and reasoning: `guitar_monolith()` in `iron_chorus_dress.py`, [../RENDERING_2_0.md](../RENDERING_2_0.md#landmark-pass-2026-10-11).

**Gateway gantry under the overpass (2026-10-10).** After V6 the Guitar Bridge deck crosses the Amp Canyon exit, and the canyon's exit gateway (`amp-gantry`,
22.7 m tall, 38.6 m wide, at ground level) stood through the deck, so its upper part appeared as a scaffold on the bridge road. The overlap was invisible to the
generator because clearance checks work in plan view. `gateway_node()` in `iron_chorus_dress.py` now walks the gantry back along the lap until no road surface
more than 3 m above it lies within its beam reach; today that is node 122 (was 125). Any new tall spanning prop should use the same check.

## Lap structure

The lap runs FAST ARENA -> RHYTHMIC CANYON -> ELEVATION AND VIEW -> TELEGRAPHED MACHINES -> ROUTE CHOICE -> SPECTACLE JUMP ->
FINAL SPRINT. Section names appear briefly in the HUD when the player enters them.

| # | Section | Nodes | Length | Peak height | Character |
| --- | --- | --- | ---: | ---: | --- |
| 1 | FESTIVAL ARENA | 1-55 | 273 m | 0 m | 155 m start straight between tall packed stands, banners, light masts and flame towers, straight at the Main Stage, then a wide left sweep (R50, 165 degrees, tightening to R13 at its exit since I01-T16) in front of its LED wall; fan pit, boost pad |
| 2 | AMP CANYON | 56-129 | 381 m | 0 m | West bank: the amp hairpin (R32, 174 degrees) out of the sweep, a 70 m run north, a big rhythmic S (R31, drift) between walls of giant amplifiers, **Amp Cut** corridor through the S, alternating pulse lanes; the canyon exit runs north **under** the guitar deck |
| 3 | GUITAR BRIDGE | 130-231 | 518 m | 13 m | NW corner: 27 m run-up, then the **loading spiral** (R27, 280 degrees, tightening to R13 at the top since I01-T16, +9 m) winds around the guitar body and crosses **over** the canyon exit; flat body (40 m), 100 m neck that rises 2.5 m (strings and frets on the road), flat headstock with fire pads, then a descent on piers (two bends and the north-east corner) |
| 4 | STEELWORKS | 232-267 | 193 m | 0 m | The long diagonal south-west across the infield: two press rows, the slag belt, the forge twist, a gauntlet of three presses; industrial walls, furnaces, crane, lava; **Backstage Step**: a service route right of the forge twist with a small jump over a cable trench (Sprint 6 I01-T08) |
| 5 | BACKSTAGE | 268-312 | 225 m | 0 m | A left turn at the centre of the map (R26), then a loop around the crew compound (containers, flight cases, banners); **Backstage Bridge**: walled ramps up to an open steel deck through the backstage hall, over a closed pit (Sprint 6 I01-T06) |
| 6 | SPEAKER JUMP | 313-353 | 232 m | 4 m | The outer sweep (R30), the long diagonal back south-west, a climb to a plateau, jump arch, two ramps between speaker monoliths with fire jets, long landing deck between stands; the pit lane leaves the road here |
| 7 | MAIN STAGE FINALE | 354-370 | 83 m | 0 m | The U-turn at the bottom of the map (R35) and the closing sweep (R50) back onto the start straight, stands on both sides |
| 0 | START GRID | 371-376 | 36 m | 0 m | Grid in front of the stands, the Main Stage ahead |

The lap closes at ground level (finish at y = 0, steepest grade 11.5 %). Exactly one place has overlapping roads in plan view: the
Guitar Bridge overpass (see below), declared in `track.crossings`; everywhere else the validator rejects overlaps. The road is 16-18 m
wide with 4 m shoulders and walls; the corridors are 6.0-6.4 m. The ring spans about 390 x 520 m. The placed landmarks, animated life entries, respawns and chunks are generated from the spec
(`python3 tools/asset_import/layout.py` prints the counts).

## Layout V6 (2026-10-10)

The racing line is aligned with the track map of the Iron Chorus concept card (reference: the minimap, top right of the card, markers 1 Start / Arena,
2 Amp Canyon, 3 Guitar Bridge, 4 Steelworks / presses, 5 Backstage (shortcut), 6 Speaker Jump, 7 Finale / Main Stage; target lap 1:00-1:30).

**Audit of V5.** Section order and direction were right (arena, canyon, guitar, steelworks, backstage, jump, finale, clockwise on the plan), the shape was
not: V5 was a rounded rectangle of 492 x 520 m. The map is an angular figure with a long diagonal across the infield on both sides of the stage, a
hairpin at the west bank and a return leg back onto the start straight. Digitised reference vertices (51 + 13, scale 0.527 m/px, 0 = finish line) lie
on average 55 m from the V5 centre line (median 53 m).

**What V6 does.** Only the *connecting* geometry between the feature kernels changed: `LAYOUT` in `iron_chorus.py` (straight, sweep, hairpin, run,
descent, corner, left, outer, finale) was fitted against the digitised map (Powell fits with penalties for lap length, road clearance, the stage footprint,
stand clearance and grade), and the closure solver closes the ring with three free values (east run, south run, closing angle). The kernels are untouched: the
loading spiral and overpass, the neck and headstock, the Amp Cut S, the forge twist and presses, the Backstage loop and crates, the Speaker Jump ramps. The
lap is 1949 m (V5: 1955), ring about 390 x 520 m, steepest grade 11.5 %, one declared crossing. The digitised reference vertices now lie on average 31 m
(median 27 m, worst single vertex 94 m) from the centre line; order, direction, the diagonals and the return leg follow the map. The minimap is a schematic, so this is an
approximation measure, not a survey.

**Deviations that stay, and why.**
- *Hero kernels keep their size.* The guitar model is 182 m long (body 40, neck 100, headstock 24 m), the jump needs its 54 m climb, 20 m flat, 12 m ramp, 30 m landing
  strip and 52 m descent (grade limit 12 %), the overpass needs 8 m of clearance, and the twist and the Backstage loop keep their radii. The map shows these only
  schematically; the gameplay-bearing metres win over the picture.
- *Scale.* The minimap has no scale. 0.527 m/px gives the 1.95 km that the kart (maximum speed 25 m/s) needs for the 1:10-1:20 normal lap; the bands 1:00-1:30 are 1500-2250 m.
- *Clearances.* Roads stay apart by the same clearance rules as before (the validator rejects overlaps except the declared overpass), and the Main Stage and the
  stands keep their footprint; where the schematic map puts roads nearer than that they are pushed apart (the worst single vertex is 94 m off).
- *Marker 5* (the Backstage shortcut) stays a real corridor through the crew compound with the crate slalom; it is not a second road beside the main one.

Everything else that is frozen stays: Main Stage, crowd and stands, the overpass, the Speaker Jump hero moment, the Backstage shortcut (narrower, harder, a little faster),
the art direction and all other tracks.

## Festival Service Lane (pit lane, 2026-10-10)

Infrastructure for later pit stops; **no pit-stop mechanics, speed limit or AI use yet.** Data: `iron_chorus_pit.py` (`PIT`, `SPEEDS`), shared builder
`tools/asset_import/pit_data.py`, runtime `game/core/track/pitlane.lua` (generic, shared with Razorline Riot), dressing `iron_chorus_dress_pit.py`.

- **Entry.** The lane leaves the racing line on the ground, 2 nodes after the Speaker Jump landing deck has come down (node 355, x 47.6 z -81.2), before the finale U-turn.
  The mouth is flared; an entry board stands in the pocket behind the fork facing the oncoming road, a `PIT LANE` board at the mouth, the `PIT ENTRY` gantry on
  `pit_speed_start` and marker posts along the flare.
- **Route.** It runs around the *outside* of the finale U-turn and up the west side of the start straight and never crosses the racing line. It is 296 m long and 8 m wide
  (the straight is 18 m); the racing line it replaces is 237 m, so the lane is 1.25 times as long and can never be the shortcut (`PIT['min_ratio']` 1.1, validator rule).
  A 0.9 m pit wall with a barrier separates it from the road.
- **Bays.** Twelve service bays (`pit_bay_01` ... `pit_bay_12`, pitch 10 m, 6 x 3.8 m stop zones, a 5.2 m apron, garages 10 x 5.2 m) on the outer (west) side, numbered on the
  asphalt and on signs. Bay 1 sits at z -61, bay 12 at z 49, on the lane axis x -27.2. Modular kit: `iron-pit-*` assets (32 GLBs, see `assets/blender/metal/README.md`).
- **Merge.** After the bay row and an 8 m merge gap a 62 m merge eases the lane into the left edge of the start straight before the arena sweep (`pit_merge`, `pit_exit`, node 22);
  the `PIT EXIT` gantry stands on `pit_speed_end` and a `MERGE` board before the tail.
- **Hooks (`track.pitlane.markers`, `track.pitlane.bays`, `track.pitlane.ai_route`; nothing reads them yet).** Brief name -> data: `PIT_ENTRY` = `pit_entry` (s 0), `PIT_SPEED_LIMIT_START` = `pit_speed_start`
  (under the entry gantry), `PIT_LANE_BEGIN` = `pit_lane_begin`, `PIT_STALL_01..12` = `pit_bay_01..12` (twelve stalls since 2026-12-08; the bay count is `PIT['bays']` and the generator
  raises if the loop no longer fits before the bay row), `SERVICE_POINT` = per bay the `lane` point beside the stop and its `zone` (6 x 3.8 m) and `garage` box, `PIT_LANE_END` = `pit_lane_end`,
  `PIT_SPEED_LIMIT_END` = `pit_speed_end` (under the exit gantry), `PIT_MERGE` = `pit_merge`, `PIT_EXIT` = `pit_exit`; `pit_timing` is the finish line seen from the lane.
  The AI pit line is `pitlane.ai_route` (authored speeds 19 / 15 / 12.5 / 16 / 21 m/s); the race AI does not use it (only the `lap-probe` profile `pit:<laps>` and the `convoy` pit probe do); 8 pit respawns.
- **Checkpoints.** The lane is a second way through the same gates (`18 -> 1 -> 2`): the gates it crosses carry a lateral `span` (`gate_1` and `gate_18` are wider than their road), there is
  no second finish line and no way to count a lap twice. Respawns inside the lane belong to the gate before them and grant nothing.
- **Collision.** Closed walls on both sides, with the entry and the merge as the only openings (`track_mouths` seals the barrier on both sides of the openings); lane
  respawns and the barrier flood-fill in `tests/test_containment.py` prove no way in or out.
- **Dressing.** The main grandstand stays on the east side; crew, tool carts, tyre racks, screens, masts and gantries
  are kit instances (platforms at bays 1, 3, 5 and 9). Emissive parts keep the Surface alpha codes. (The `pit_back_stand` row named here before never placed a stand: its node range wrapped
  past the finish line and was empty. Removed in I01-T13.)
- **Steel grandstand behind the bays (Sprint 6 I01-T13, 2026-12-14).** The twelve bays now stand along a steel grandstand: seven `grandstand-iron` (with their spectator layers A/B/C,
  `fill_stands`) on raised steel decks `iron-pit-stand-deck` (new, 732 triangles, own geometry, live Blender MCP), the deck plate 5.0 m up so the lowest terrace clears the garage roofs
  and the stand reads over the garage row from the start straight and from the lane. Fronts 0.4 m behind the garages (x -47.8 origin, z -57.6 ... 45.6, pitch 17.2 m), a giant speaker
  tower at each end; the yard racks, masts, banners and towers that stood there are gone (`behind()` in `iron_chorus_dress_pit.py`). Purely visual: no collider, the stand fronts are
  8.6 m behind the bay counter wall (the collision line); lane, bays, markers, walls, pit state and nav are unchanged. Stand triangles 232,524 -> 322,950 (budget 800,000).

## Gameplay features

### Guitar Bridge overpass
The canyon exit (ground) runs north; the loading spiral comes back over it (nodes 154-182 over 117-145) with at least 8 m of free
height, so the driver sees the road below and later drives under the deck they raced over. This is the only crossing and the only
place where the runtime has to tell two levels apart:

- `track.crossings` (generated by `tracklayout.find_crossings`, never hand-edited) lists the `upper` and `lower` node ranges and
  the clearance; flat overlaps and clearances under 7 m (plus the 0.6 m deck slab) fail layout generation and `./tools/validate`.
- `query.nearest(track, x, z, y)` ranks segments of those ranges by plan distance plus a penalty for the height gap, so a kart is
  always matched to the deck it is on. Progress, ranking, recovery, scoring and AI pass the kart height; `query.crossed` rejects a
  gate crossing made on the other level. Without `y` (and on every other track) behaviour is unchanged.
- No gate or respawn sits inside the overlap, recovery places the kart on the level of its last gate, and a kart that falls
  onto the canyon exit simply drives the spiral again (no checkpoint credit is ever granted by changing level).

### Speaker Jump and the Iron Leap
Two ramps share one flat approach at node 337 on the +4 m plateau. **Normal**: 8.5 m wide on the right (offset -5.75 m), 2.6 m high,
impulse 8, landing strip 26-50 m after the ramp centre, a clean landing without bonus. **Risk, the IRON LEAP** (Sprint 6 I01-T07, the
track's jump J1): 6 m wide on the left (offset +7 m, from 4 m beside the centre line to the road edge), 4.0 m high, impulse 10.8,
landing strip 38-58 m; a landing inside it pays a *perfect landing* (14 Groove and a 9 m/s, 1 s boost). Seen from the kart the
narrow red ramp has the IRON LEAP name board beside it (`iron-leap-board`, on the funnel wall and the barrier).

**The pit.** Behind the lip of the risk ramp the inside of the plateau is a sunken concert pit, 24 m long (nodes 338-342, 6-30 m
after the ramp centre) and 4 m deep, from 4 m beside the centre line to the infield barrier (`track.deck_gaps`, generator
`track_geometry.deck_gap`: the deck and road slabs of those segments end at `inner`). The rest of the plateau is the safe bridge:
the normal ramp and the free lane between the ramps (-1.5 to +4.0 m, 5.5 m wide) continue on it; a steel rail with a hazard cap and
a red glow strip stands at its edge. Nothing passes beside the risk ramp into the pit: its outer edge is the road edge, and the
infield barrier comes in from the shoulder to the road edge over the 13 m before the ramp (the funnel). The pit is closed by a wall
under the barrier and an end wall under each end of the deck; its floor is a dark plate with yellow lines and amber floor lights,
the end wall the jump flies at is striped, and both deck ends carry a hazard band.

**The risk.** Engine-measured with the virtual gamepad (`ramp_probe.py`, Sprint 6 I01-T07): at 12-14 m/s the kart touches down
28-29 m after the ramp centre, in the pit; at 15 m/s it reaches the far deck edge (29.9 m), at 16 / 18 / 20 m/s 30.9 / 34.2 / 37.0 m,
the perfect strip from 22 m/s (air time 1.57 s). A kart that drops in counts as off the road (4 m below the deck, `query.surface`),
the off-track watchdog puts it back on the plateau before the ramps and it drives on over the bridge: the fall costs
about 9 s (`fall12`: 17.4 s against 8.1 s on the road centre). The AI takes the risk ramp only at 19 m/s or more
(`ai_hint.min_speed`; below that it chooses the normal ramp). The normal ramp moved 0.75 m outward: its cheek used to stand
0.25 m beside the centre line (Sprint 6 G01 finding), so a kart on the road centre clipped it; now the centre line keeps 1.5 m.
In the analytical census (7 races of 12 AI drivers, `track_elements_probe.lua census`, Sprint 6 I01-T07) the AI took the risk ramp
9-34 times per race and never dropped into the pit (`GAP iron_leap_pit falls=0`): it only chooses the ramp at 19 m/s, well above the
15 m/s it needs. The analytical lap model (`tests/lap_harness.lua`) knows the pit: the deck beyond `inner` is a hole, the rail, the end
walls and the funnel act only inside the pit section.

### Backstage Step (jump J2)
The track's second jump (Sprint 6 I01-T08) is independent of the Speaker Jump: a short optional service route on the right of the
forge twist (`backstage_step`, a `kind='bridge'` route with its own kicker `step_kicker`, data in `iron_chorus.BACKSTAGE_STEP`). The
twist bulges 9.6 m to the left; the route forks at node 241 (`twist_start`, leaving the road at 10 degrees) and merges at node 258
(`press_b`, at 7 degrees, before the second press row). Along the chord it has: a flat mouth, a 6 m kicker straight from the ground
(1.4 m, lip 27.5 m after the fork), a 7.5 m gap over the **cable trench**, a 3 m landing platform at the lip's height, a 22 % descent
and a long flat S back onto the road (no kink over 10 degrees). The trench is a closed pit (`deck_pit`, offset 1.0 m, walls 1.4 m):
ground walls beside the airborne legs and an end wall across the trench under the platform's face (`track_geometry.route_walls`:
the karts' ground model does not stop a kart under a deck more than 1 m above it, so the face is a wall). The main barrier opens
on the right along nodes 243-247 and 250-254; the route's walls are the run-off edge of the twist's first bend there. A BACKSTAGE STEP name
board (`backstage-step-board`) spans the route 1 m up the kicker (posts on the route walls, 7 m over the deck: the chase camera follows 4.9 m above the kart and passes under it), and two SHORTCUT
boards stand before the fork.

Gate 13 used to stand inside the twist; it moved to a place 12.6 m before the fork (node 239 today), so every other gate and the 18
checkpoints stay (the route's entry gate is gate 14; from gate 13 to the mouth the AI has the 10 m it needs to commit). Respawn
`respawn_239` follows the gate; `respawn_247` is a new interval point beside the route.

**The risk.** Engine-measured with the virtual gamepad (`ramp_probe.py route backstage_step`, Sprint 6 I01-T08): from 15 m/s the
kart lands cleanly on the platform (0 wall contacts; air 0.53 s at 15 m/s, 0.38 s at 22 m/s, 0.35 s at 25 m/s); at 14 m/s and below
it drops into the trench, stops at the end wall and the off-track watchdog recovers it (route failed, about 3-10 s lost). The road
beside it stays free (`road`, `road18`: 0 wall contacts). Clean, the route saves about 0.4 s at 22 m/s (7.60 s against 7.97 s on the
road to the next gate). In four whole 12-driver races the gain was only 0.13 s per pass on average (0.06-0.29), too little
for the risk, so on 2026-12-23 the exit boost went from 6 m/s for 0.6 s to 9 m/s for 1.1 s, the strength of the two Cathedral cuts: 0.40 s per pass on average (0.18 s in the
11-lap legendary race, 0.51-0.62 s in the three shorter ones), 250 passes, no AI failure. The AI takes it from
18 m/s (`ai_min_speed`, trait `jump_confidence`) and sometimes backs out at the mouth (the existing launch-fault roll for jump routes).
The slag conveyor beside the route (`forge_set_2`) stands 5 m further out than the other forge conveyors so its posts clear the
trench; its belt head still reaches over the route's outer edge, 6 m above the deck line.
Completing it pays the results bonus "Backstage Step" (200) and 10 Groove per lap (`groove.routes.step`).

### Shortcuts
The Foundry Lane is a ground-level walled corridor, the Backstage Bridge a bridge with walled ramps and an open deck (Sprint 6
I01-T06), the Backstage Step a jump route (I01-T08, see above). All lie between mandatory gates and never span a checkpoint (the validator rejects that). Signboards stand before the
forks, the routes are narrower and harder than the main line, and a hard wall hit costs speed (`wall_penalty`), so a sloppy run
is slower than the main road.

| Route | Nodes | Width | Main line | Route | Exit boost | Reward |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| `amp_cut` FOUNDRY LANE (the old Amp Cut; S between walls, Sprint 6 I01-T05) | 93 -> 125 | 6.4 m | 151 m | 119 m | 5 m/s, 0.5 s | 8 Groove per lap |
| `backstage_cut` BACKSTAGE BRIDGE (the old Backstage Cut; open deck over a pit, Sprint 6 I01-T06) | 276 -> 308 | 5.6 m | 157 m | 100 m | 6 m/s, 0.6 s | 16 Groove per lap |
| `backstage_step` BACKSTAGE STEP (jump J2 over a cable trench, Sprint 6 I01-T08; see above) | 241 -> 258 | 5.6 m | 82 m | 80 m | 9 m/s, 1.1 s | 10 Groove per lap |

**BACKSTAGE BRIDGE: the Backstage Cut became an open service bridge (Sprint 6 I01-T06)**: before, the route was a walled
ground corridor with four stage crates as a slalom. The package asked for a second shortcut with its own risk, an elevated
service bridge with care at the re-entry, unlike the walled S of the Foundry Lane. The route keeps its id `backstage_cut`, its
gates, entry gate 15 and the barrier openings (nodes 278-281 / 302-304). It is now:

- **Line.** `BACKSTAGE_BRIDGE_M` in `iron_chorus.py` (metres along the 100.2 m chord): the walled mouth at road level (0-26 m),
  a solid ramp up at no more than 14 % (26-36 m), the OPEN deck over the crew yard (36-66 m: at least 1.1 m high, crest 2.3 m at
  51 m, a gentle 0.7 m bend), a solid ramp down (66-76 m) and 24 m of walled road into the merge. 5.6 m wide (was 6.0). The
  deck runs through the backstage hall (ceiling 8.8 m; the chase camera stays about 1.6 m below it). Kind `bridge`.
- **Pit, not infield.** `deck_pit=dict(offset=2.6, height=1.6)` (generator `route_walls` / `route_geometry`, opt-in): every leg
  that is not `open` is walled like a corridor, the raised ones are solid blocks down to the ground; under the open legs the
  walls stand on the ground 2.6 m beyond the deck edge, and a cross piece at each end of the span joins them to the ramp walls.
  A kart that drops off the deck lands in this closed pit: the route fails (`routes.lua` reason `deck`) and the kart is
  recovered; it can never drive across the infield toward the pit lane. `tests/lap_harness.lua` models the ramp walls and
  the pit too, so the analytic census and the validation see the same rule as Bullet.
- **Risk.** No gap, no launch: `ai_hint.risk=.5` keeps the route in the "safe shortcut" class the AI takes when it is competent
  (`tests/ai_calibration.lua`). The risk lies in the line: the route opts in to `ai_line_mistakes=2.0` (the Foundry Lane
  mechanism, now also for a bridge in `special.lua`), so a missed apex or an overdrive can carry an AI kart off the deck.
  The AI decides by the `shortcut_usage` trait (the Foundry Lane by `drift_skill`). `wall_penalty` (from 6.5 m/s) stays for the ramp walls. `confirm_gate=3`: a kart that only passes the mouth on the road
  never starts the route.
- **Look.** The crates left the lane (no route of the five tracks carries a solid obstacle now; the detour logic stays tested on
  a copy in `tests/race_polish.lua`). The hall stands on the ground, the crew yard (wagons, flight-case stacks, two truss
  lights) lines its walls outside the pit. On the open legs the deck edge is a flat yellow and black hazard band, a striped
  orange girder hangs under each edge, steel piers carry it, and the pit floor is a dark plate with yellow lines
  (`circuit_masonry.open_deck`, only for `deck_pit`). Route name and HUD label `BACKSTAGE BRIDGE`, results entry
  "Backstage Bridge".

Measured (analytic census, 12 karts, the seven races of I01-T05, 438 entries): the AI drops off the deck 2 times (opening act 1,
rain front seed 741 1), before 0. A clean run gains 1.9-2.2 s (3.2 s on worn tyres), as the old corridor did (2.0 s); a fall
costs 1.7-3.0 s against the main road. Merge contacts route vs. road (5 races): 8 before, 8 after. The lap-budget bot saves
2.70 s (was 2.68 s). Before, 5 of 413 entries failed too (crate hits in rain), but such a run was still faster than the road;
now a failure costs time. Engine (Bullet): four 12-kart races (headliner and legendary set, a dry and a heavy-rain race) completed
145 of 145 shortcut runs, no route failure; the expert lap probe takes the bridge 3 of 3 (69.81 s with the old corridor at 2/1, now
68.73 s); the gamepad pilot completes it at 18, 22 and 25 m/s and with a noisy hand, gaining 3.0 s at 22 m/s, and in heavy rain a
9 m sideways jink before the mouth ends in a wall hit and a recovery. The scripted AI pilot gains 2.2-2.4 s. A precise driver risks
little; the deck punishes a sloppy line.

**FOUNDRY LANE: the Amp Cut became an S (Sprint 6 I01-T05 and its follow-up)**: before, the corridor simply continued the
straight at node 88, so every line got in and out without steering (gamepad pilot: a 9 m sideways jink 14 m before the mouth
still completed it; the AI never failed it in any race; Sprint 5 O-110). T05 first put two rack towers into the lane. The owner
asked for a curvy corridor instead, more AI risk, the in-game name and better looking towers, so now:

- **Line.** `FOUNDRY_LANE` in `iron_chorus.py`: the 29 m mouth leg is unchanged (the flared entry gate stays put). Then an S of
  5-8 m legs swings 4.5 m east (away from the road) and 3 m west, with kinks up to about 21 degrees, and runs straight on the chord
  for the last 25 m into the merge. A single 24 degree kink at the end of the west swing threw the engine's expert bot into the wall in
  every lap (4.3-4.7 m/s); it is now two kinks of 13 degrees. The walls and the deck follow the points. Nothing solid stands in the lane (`ai_obstacles` empty).
- **Risk.** `wall_penalty` reacts from 4.0 m/s (was 7.0): a real hit fails the route and takes 45 % of the speed, light scraping
  stays free. The route opts in to `ai_line_mistakes=3.0` (`game/core/ai/special.lua`): the driver's own mistakes from
  `ai/mistakes.lua` (a missed apex, a severe overdrive, more often in rain and for bold drivers) now reach the corridor line,
  scaled by 3 because a slip compounds in a chain of bends. An overdrive runs toward the outside of the bend ahead. Every other route keeps the
  exact line. No new AI: the same mistakes, only no longer swallowed by the route follower.
- **Name and look.** Route name and HUD label `FOUNDRY LANE`, results entry "Foundry Lane". A `foundry-lane-board` (new master,
  made from `shortcut-board`) spans the corridor at the first kink, its posts on the wall joints (7 m clear since F03: at 3 m the chase camera ran through the board and lost the kart for a third of a second). An `amp-rack-tower` stands
  behind the outside wall of each S bend with its lit front to the lane (`foundry_lane()` in `iron_chorus_dress.py`, no
  collision boxes), and a forge-orange light pool hangs over the middle of the S.

Measured (final line). Analytic census, 12 karts, seeds 731/741, headliner, opening act, legendary set, rain front, worn tyres, 418
entries: the AI fails the route 2 times (headliner 1, opening act 1; rain 0 of 119, legendary set 0 of 97); on the straight corridor it
never failed. Engine (Bullet), two 12-kart races: 0 of 88 shortcut runs failed; the expert lap probe completes it 3 of 3 (69.81 s).
The AI pays mostly in time: a clean run gains 0.6-1.0 s on the main line (1.7 s on worn tyres), was 1.6-2.6 s, and a failed run is no
faster than the road. Players carry the bigger risk: the gamepad pilot gains 1.9 s at 22 m/s and 2.1 s at 18 m/s, but fails at 25 m/s
flat out, with a noisy hand, and in heavy rain already at 22 m/s. The lap-budget bot saves 1.82 s (`tests/lap_budget.lua`, band
0.7-2.4 s), the Backstage Cut 2.68 s (the Backstage Bridge 2.70 s, I01-T06).
`tests/test_validation.py` pins the S, the towers behind the walls and the board; `tests/race_polish.lua` pins the opt-in.
A respawn on an active shortcut now picks its point by the road distance the running order counts for that kart, not by the road node
nearest to where it stands (`race/manager.lua` `recovery_spawn`): inside the road loop the nearest node can lie up to 38 m further along
than the score (`tests/fairness_audit.lua`, limit 10 m).

### Timed machines (`game/core/track/gimmicks.lua`)
The five forge presses below are joined by the stage pyro and the two canyon lifts of the gameplay pass above (ten and eight beats; a `burst` and two `press` hazards).
- **Presses** (five, kind `press`): 3.24 s cycle (exactly eight beats at 148 BPM), 0.9 s telegraph with lit lamps and a slow
  creep, 0.18 s strike, 0.55 s hold, 0.45 s retract. A press reaches 6.5 m from the wall and always leaves at least 4.4 m of
  free road. Contact is a soft push (<= 0.35 m per step), not a knockback. The cycle is a pure function of the race clock, so
  it is learnable, restart-safe and identical for visuals, AI and collision. Respawns never sit inside or right before a
  press footprint (`respawn_avoid`).
- **Slag belt**: 26 m conveyor on the left of the twist (push 7 m/s), the free lane stays open.
- **Pulse lanes** after the Amp Canyon S: left/right boost lanes alternate on the beat (10 m/s, 0.9 s boost per entry); a
  missed lane costs nothing.
- **Fire fret pads** (2) on the flat headstock crest and **boost pads** at arena, canyon, forge exit, backstage and finale.

### Music-driven environment
Section energy drives the existing `concert` shader constant for every chunk. Emissive lamps, the LED lettering and the
flames avoid the shader's amber accent colour so they stay bright in daylight. Nothing in the race depends on the beat.

## Groove

Maximum 100. Every source has a **per-lap budget** (it refreshes when the driver completes a validated lap), so stopping and
repeating a trigger cannot farm Groove.

| Event | Gain | Budget |
| --- | --- | --- |
| Reaching drift tiers 1 / 2 / 3 | 3 / 5 / 7 | drift: 30 per section per lap (tiers and releases share it) |
| Releasing drift boosts 1 / 2 / 3 | 4 / 7 / 10 | same budget |
| Landing a ramp jump (>= 0.45 s air) | 8 | once per ramp per lap |
| Perfect landing in the strip | 14 | once per zone per lap, plus a short boost |
| Foundry Lane (Amp Cut) / Backstage Bridge (Backstage Cut) | 8 / 16 | once per route per lap |
| Boost chains | 3 / 5 / 8 | second, third, fourth *different* boost within 1.8 s; 16 per section per lap |

At 60 Groove, Q spends it on AMPLIFY (4.5 s), unchanged.

## Respawn

`track.respawns` lists a recovery point at every gate plus roughly every 40 m, with extras after the jump landing, in the
corridors, before the press rows and on the guitar deck. Recovery picks the latest point at or behind the kart *inside its
current validated gate interval*, so a long lap never sends a driver far backwards, a kart behind its gate resets to the
gate, and recovery never grants checkpoint credit. A kart that falls off the guitar neck is placed back on the deck, not on
the ground below. Recovery points keep clear of the press footprints (`respawn_avoid`) and of walls and obstacles;
`tests/iron_chorus.lua` replays all of them.

### Keeping karts on the track

Three layers, outermost last:

1. **Closed geometry.** Both barrier lines are continuous colliders; the only gaps are the four shortcut openings. A corridor
   opening removes whole 5 m barrier segments, which used to leave a ~2 m pocket beside the corridor mouth. The Iron Chorus
   dressing (`seal_mouths`, using `tools/asset_import/track_mouths.py`) puts back every part of a removed segment that lies outside
   the corridor interior as `mouth_wall` barrier landmarks with a collision box, so each opening is exactly as wide as its
   corridor. They are ordinary landmarks, so the shared geometry generator and Blender builder (hashed into every track's build
   manifest) stay unchanged. `tests/test_containment.py` flood-fills the plan view from the start line (walls inflated by the kart
   radius) and fails if anything outside the road, shoulders and corridors is reachable, and it proves the seals are what closes it.
2. **Off-track watchdog** (`game/core/track/offtrack.lua`, `tests/offtrack.lua`). A grounded racer on the terrain for 3 s, or
   beyond the barrier line plus 3 m for 1 s, is put back by the normal recovery (latest respawn point inside its validated gate
   interval, no checkpoint credit) and a human driver sees BACK ON TRACK. It applies to humans and AI regardless of the assist
   settings; airborne time pauses the timers and time on the road drains them, so short excursions never add up. Corridor decks and
   the lower road under the overpass count as road.
3. **Existing fall recovery:** below -8 m, below the deck of an elevated road (guitar, spiral), and the stuck timer.

The camera snaps (`camera.snap_distance` 25 m in the Iron Chorus overlay) instead of gliding across the map on a recovery.

## AI

`ai/driver.lua` reads `world.ai.personalities`; Iron Chorus routes are `amp_cut`, `backstage_cut` and `backstage_step` (I01-T08). Personalities: balanced
(1.12, drifts, Backstage 25 %), safe (1.0, rarely Backstage), technical (1.08, drifts, Amp 80 %, Backstage 20 %), aggressive
(1.18, drifts, Backstage 85 %, Amp 30 %), steady (1.04). Route choice is deterministic per driver, route and lap; a missed
route falls back to the main line. Drift is used only on nodes with the `drift` flag (the sweeps, hairpin, S and descent).
Presses are predicted from the race clock and only dodged when extended on arrival. Lane and width allow several karts side by
side; no straight is longer than the 160 m start straight, the 100 m neck or the 255 m jump leg.

## Timed laps

Measured with calibrated bots built from the same AI module (pure-Lua harness for iteration, real Bullet in the engine lap
probe). They are proxies for skill, **not human playtests**; no human handling or comfort test was possible in the authoring
environment. See `docs/verification.md` for the recorded numbers and evidence.

Real-engine lap probe on **V6 (1949 m, re-aligned layout, with the pit lane)**, `./tools/defold lap-probe --track iron_chorus` (Bullet ground, ramps, walls, crates, presses;
three laps each, the other karts parked), 2026-10-10. "Flying lap" is the mean of laps 2 and 3 (lap 1 includes the standing start). Same bots as V4/V5; the expert bot
runs with the boost cap of 2026-10-09 (see the calibration update above), which is why its time is not comparable with the V4 table below.

| Profile (bot) | Flying lap | Laps | Target band | Notes |
| --- | ---: | --- | --- | --- |
| **Novice** (slow, no shortcuts, no drift) | 85.83 s | 86.72 / 85.82 / 85.83 | beginner 1:20-1:30 | main line only, no accidental Backstage entry, no recovery |
| **Normal** (no shortcuts, no drift) | 78.19 s | 79.13 / 78.13 / 78.25 | normal 1:10-1:20 | Riff 852, no accidental Backstage entry |
| **Amp Cut** only | 76.34 s | 77.42 / 76.37 / 76.32 | -1.85 s against Normal | 3/3 clean runs |
| **Backstage Cut** only | 75.74 s | 76.78 / 75.75 / 75.73 | -2.45 s against Normal | 3/3 clean runs through the crate slalom; the larger saving of the two |
| **Sloppy Backstage** (steering .9, look-ahead 3, speed 1.7) | 84.40 s | 85.55 / 84.42 / 84.38 | +6.2 s against Normal | never lines up with the corridor mouth, drives the main line too fast, no crate hit, no recovery (V5 entered the corridor and was reset five times) |
| **Expert** (both shortcuts, drifts every flagged sweeper, Groove 100) | 68.48 s | 69.63 / 68.73 / 68.22 | proxy band 65-72 s (the boost-capped expert); the older "very good" 0:58-1:08 is 0.5 s away | 24 drifts, 15 boosts, 3 landings, Riff Score 32331; Amp Cut 3/3, Backstage Cut 2/3 clean (one hit on crate 2) |
| **Pit lap** (`pit:010`: the normal bot takes the pit lane on lap 2) | laps 79.13 / 83.37 / 80.23 | | lane costs about 7 s in total | lap 2 is +5.2 s and lap 3 +2.0 s against Normal, because the finish line is crossed inside the lane; 0 recoveries, 0 wall hits, 3 laps counted |

No profile needed a recovery and none hit a press. The sloppy Backstage run in V6 does not reproduce the V5 failure (it never enters the corridor), so the
crates are only evidenced by the expert's one hit on crate 2 and by the geometry tests; the clean corridor stays the harder, riskier line.

Historical: real-engine lap probe on **V4 (1955 m, overpass layout)**, 2026-10-08.

| Profile (bot) | Flying lap | Laps | Target band | Notes |
| --- | ---: | --- | --- | --- |
| **Novice** (slow, no shortcuts, no drift) | 85.23 s | 86.27 / 85.27 / 85.20 | beginner 1:20-1:30 (human beginners are slower than this bot) | main line only; twice entered the Backstage mouth by accident and left it |
| **Normal** (no shortcuts, no drift) | 77.99 s | 79.02 / 77.98 / 78.00 | normal 1:10-1:20 | Riff 852 |
| **Amp Cut** only | 76.18 s | 77.25 / 76.13 / 76.23 | -1.81 s against Normal | 3/3 clean runs |
| **Backstage Cut** only | 75.70 s | 76.58 / 75.77 / 75.63 | -2.29 s against Normal | 3/3 clean runs through the crate slalom |
| **Sloppy Backstage Cut** (late steering, too fast) | 92.48 s | 87.93 / 97.67 / 87.30 | +14.5 s against Normal | drives full speed into the face of crate 2, the route fails every lap (0/4) and the bot, which never reverses, is reset by the stuck rule after 3 s (4 recoveries, 0 watchdog resets) |
| **Sloppy Amp Cut** | 79.51 s | 82.43 / 79.32 / 79.70 | +1.5 s against Normal | completes the corridor (3/3) but clips the walls (2 hits) |
| **Expert** (both shortcuts, drifts every flagged sweeper, Groove 100) | 63.75 s | 66.28 / 63.78 / 63.72 | very good 0:58-1:08 | 24 drifts, 15 boosts, 3 landings, Riff Score 31138; Amp Cut 3/3, Backstage Cut 2/3 clean |

V5 (2026-10-08) repeated the whole table on the final build: normal, novice, expert, Amp Cut and Backstage Cut reproduce V4 to the hundredth
(77.99 / 85.23 / 63.75 / 76.18 / 75.70 s flying lap, no recovery, no press hit); only the sloppy Backstage run varies between runs (91.7-95.5 s,
4-5 stuck-rule resets in front of crate 2, it never reverses).

No profile except the sloppy Backstage run needed a recovery, and none hit a press. The pure-Lua harness (`tests/lap_budget.lua`, kart
model on the same AI) agrees within 0.3 s: novice 85.2, normal 78.0, expert 63.7, safe AI 85.2, aggressive AI 71.6, Amp Cut -1.5 s,
Backstage Cut -2.2 s. The bands asserted are novice 78-92 s, normal 70-80 s, expert 57-67 s. The Backstage Cut is the shortcut with a
real payoff: 58 m shorter than the main line plus a boost, but only a clean line through the crates keeps it, and a head-on hit is
expensive for a bot that cannot steer out of it. A human steers 1.3 m into the free lane (or reverses); the crates are bright orange and
red, stand 14 m apart and leave a 4 m lane. The Amp Cut is the smaller, wider second risk/reward line. The V3 table (1836 m, normal 73.2 s,
expert 59.0 s, sloppy Backstage 75.5 s) is superseded by the V4 numbers above.

Calibration derived from the V6 runs (`game/content/foundation/tracks.json`, `record_layout` 5): Sound Barrier (best lap below 70 s; the expert bot is at 68.5 s, so it needs clean
shortcuts and drifting), Keep the Groove 24200 Riff Score (75 % of the 32331 measured by the expert bot over three laps, rounded down to 100), pace target
76 s, lap bands novice 78-92, normal 70-80, expert 65-72 s (unchanged). These are bot measurements; **no human playtest was possible**, so human comfort, the learnability of the presses and
the crate slalom and the real beginner time remain to be confirmed by playtesting.

## Authoring

- `tools/asset_import/tracks/iron_chorus.py` (spec): sections of straights/arcs -> racing line, gates, respawns, pads,
  ramps, landing zones, presses, belt, pulse lanes and both shortcuts. The closure solver finds the run-up behind the stage,
  the steelworks straight and the closing angle. `tools/asset_import/tracks/iron_chorus_dress.py` places scenery and ambient
  life from node-relative rules with clearance checks, never from hand coordinates (only the stage, the Ferris wheel and the
  far-field rocks are anchored).
- `./tools/assets build --track iron_chorus` writes `track.json`/`life.json`, the generated Lua and the frustum-culled chunk
  GLBs; validation fails if checked-in output differs. `python3 tools/asset_import/layout.py --plot out.svg` draws the annotated
  map and prints the section report.
- Kit modules (57 new assets, listed in `assets/blender/metal/README.md`) were modelled interactively through the
  Blender MCP; masters live in `assets/blender/metal/*.blend`, runtime GLBs in `assets/processed/metal/`. All share the one
  `Surface` / COLOR_0 vertex-colour material contract (no textures, no extra materials). Remember the shader's alpha codes:
  emissive parts must not use the amber accent colour (r > .75, g > .28, b < .15) or the music breathing dims them.
- Lighting: `game/worlds/metal/iron_chorus_overlay.lua` (bright daylight key, violet shade, warm haze, practical light pools on
  the stage, presses, furnaces, jump arch and backstage hall); sky: `sky-iron-chorus` cubemap (`game/render/iron-day.cubemap`).

## Rework after the track packages (2026-12-23)

* **Marks on the road.** Boost pads and landing zones are now painted on the surface of the road (`circuit_features.boost_pad`, `landing_strips`, `road_under`); until then plain pads and landing zones had a fixed height of 1-9 cm and lay invisible under every raised road. Here that was the landing zone of the Iron Leap; nobody had seen it although it always paid its boost.
* **Backstage Step** pays 9 m/s for 1.1 s instead of 6 m/s for 0.6 s after a clean run (see "Backstage Step"). The 5 % rule for route lengths in `tools/validation/validate.py` has one named exception, this route.
* **Pit wall.** Where the wall line turns a corner the 6 m module lies on the chord (`pit_dress.wall_modules`); one module stood 0.72 m beside its collision wall.
* **AI.** A kart that yields to a neighbour holds its own place, now clamped to the road (`game/core/ai/driver.lua`, `traffic.lua`). Pushed wide it used to run along the shoulder and was set back after 3 s (nodes 43 to 56 in rain).

## Performance

Measured with the engine's own profiler (`--config=racing.profile_dump=1`, opt-in, prints four profiled frames and the process
memory) in the chase view at seven nodes, under Xvfb/llvmpipe (software GL). Frame time in software rendering is not
representative of a GPU, so the table lists structural counters rather than milliseconds.

| Node | Section | Draw calls | Vertices submitted |
| ---: | --- | ---: | ---: |
| 1 | Arena at the line (stands, stage ahead) | 48 | 0.69 M |
| 40 | Amp Canyon | 76 | 1.73 M |
| 110 | NW corner / run-up behind the stage | 70 | 1.22 M |
| 155 | Guitar neck | 78 | 1.50 M |
| 215 | Steelworks | 43 | 0.78 M |
| 296 | Speaker Jump ramp (maximum) | 111 | 2.87 M |
| 335 | Finale | 44 | 1.21 M |

- Visual: 13 frustum-culled node chunks (24-30 nodes each, largest about 190k triangles), the ground plane and four far-field
  quadrants, all in one vertex-colour `Surface` material. The whole lap is 1.06 M triangles; only the chunks in view are drawn.
  The stands dominate: the two detailed pairs nearest the line carry 17.6k-triangle fans, every other stand uses the lite
  variant (6.9k triangles, no arms). 92 animated life entries; 159 model components in use of the 256 allowed
  (`game.project`, was 192).
- Collision: 901 static boxes plus 5 karts = 906 live collision objects (budget 1400, engine cap 1536). The profiler counter
  `rmtp_CollisionObjectBullet3D` reads 906 per fixed step, so frames that catch up several steps show multiples of it; it is
  not a live count. Straight boxes are merged (<= 30 m), curves keep one box per node, corridor walls are plain boxes, the four
  crates are the only decorative-looking bodies and they are real obstacles.
- Memory: 610-670 MB process memory in the debug engine under software GL (Razorline: 455 MB with the same counters); Lua heap
  7-9 MB. No dynamic lights, no decorative physics, no additional materials. Measured CPU work (`Sim`/`Update`) stays at
  2.4-12 ms per frame under software rendering.
- Optimisation from measurement: the first dense version (all stands detailed) reached 1.35 M triangles and 3.5-3.8 M submitted
  vertices at several nodes and made the software-rendered probes noticeably slower; the lite stand variant cut the circuit to
  1.06 M triangles. Material changes: one `Surface` material for every chunk and kit asset, so there is no material switching
  beyond the sky and HUD.

**V6 (2026-10-10, 1949 m layout with the pit lane).** Same method (`racing.profile_dump=1`, software GL, autoplay field of 12 racers, so the HUD and twelve karts are in
every number; the camera has driven on 100-150 m by the time the four frames are dumped, so a value describes the stretch around its node, not one frame):

| Review node | Area | Draw calls (min-max of 4 frames) | Sim |
| ---: | --- | ---: | ---: |
| 1 | Grid and start straight | 116-180 | 5.1 ms |
| 25 | Arena, stands | 50-73 | 4.3 ms |
| 90 | Amp Canyon S | 50-161 | 4.9 ms |
| 160 | Overpass | 119-127 | 5.4 ms |
| 200 | Guitar neck | 140-155 | 4.6 ms |
| 240 | Forge | 90-99 | 5.9 ms |
| 285 | Backstage | 73-77 | 4.9 ms |
| 322 | Speaker Jump | 47-70 | 4.0 ms |
| 352 | Finale | 130-155 | 4.2 ms |
| pit lane 20 / 100 / 180 m | Entry / lane / bays | 123-200 / 124-133 / 168-174 | 4.1 / 4.0 / 4.9 ms |

- Peak 200 draw calls (pit entry with the finale chunk, the arena stands and twelve karts in view), median 56-172; 1572 game objects; 866-898 MB process memory in the debug engine, Lua heap 9-11 MB.
- Triangles 1.494 M (V5 1.392 M, +7 %): 15 node chunks (largest 316k, the arena chunk with the pit-side stands and bays; the finale chunk 247k), ground and four far quadrants 10.9k.
- Collision: 1108 static colliders (V5 1015) plus 12 karts = 1120 live objects (`rmtp_CollisionObjectBullet3D` reads 2240 = two fixed steps), budget 1400, engine cap 1536. The lane adds the pit walls, the bay counters and the mouth seals.
- Model components 229 of 256 (111 animated entries + 20 chunks + 98 reserved), unchanged. Not measured: a GPU frame time (software rasteriser only).

## V5 final polish (2026-10-08)

Release polish on the V4 circuit: no layout, section, stage, kit or collision change (1015 static colliders, 17 gates, 45 respawns, 1955 m).
Found by reviewing chase-camera captures along the whole lap (fixed review nodes, not a human drive) and by measuring the generated data:

- **Chevron boards pointed away from the bend.** The rule picked the mirrored glyph for every board (the board on the outside of a left bend
  showed an arrow to the right). `chevron(side)` in `iron_chorus_dress.py` now picks the glyph that points into the bend (canyon 5, twist 2,
  finale 4 boards). The twist boards need a real bend now (more than 0.1 rad per node), which drops the one at the weak entry and the one at
  the S inflection of the forge, where a board stood on the inside of the bend.
- **Every flame has a visible emitter and the same layered flame.** The 12 baked static torch-tower flames (headstock, jump, finale) and the two
  ground jets at the ramp lips (a flame out of the floor) are now brazier towers (`fire_tower`) with the animated outer flame and its lighter
  core; the core is 1.35x the outer scale so it reads as an inner flame. The flame towers at the lips stand beside the flight path.
- **Nothing floats.** Four jump monoliths and four landing stands were lifted to deck height although they stand on the terrain (up to 4 m above
  the ground); they now stand on the terrain (`ground=True`). The plateau of the Speaker Jump (65 m of deck 4 m high, plus its climb and
  descent) had nothing under it: five `bridge-pier` supports, the asset of the guitar piers, now carry it.
- **Less copy-paste.** Bridge, finale, backstage, jump and north-east speaker towers vary 0.9-1.2x in size and +-0.1 rad in heading from their
  own generator (`var`), so no other rule's random draws moved. The start straight keeps its formal symmetry.
- **Light.** The blue practical light at the finale sweep (intensity 2.0) washed the road out to near white; it is 1.25 now. The unused torch-tower
  light rule is removed from the overlay.
- **Personal bests.** A save from before V2 shows `BEST 0:39.80` on a 78 s lap, and `NEW BEST` and the `personal_best` bonus could never trigger.
  Times are now tied to a track layout revision (`record_layout` 4 in `foundation/tracks.json`; see progression.md): old times are parked, the
  first race sets new ones, scores, ratings and finishing places are kept.
- **A bump on a gate line cost a whole lap.** The 8-kart field of `foundation-smoke` found it: one kart, rear-ended by a faster one exactly on the
  Speaker Jump gate (node 339), was pushed 0.18 m over the gate plane by `separate_karts` between two steps. `race_manager.progress` only looked
  at the segment of one step, never saw the crossing, and the kart had to drive a full extra lap (+72 s, no recovery). The segment of a step now
  starts where the previous one ended (`kart.end_x/z`), so a contact push is bridged; moves over 1.5 m (placement) never are, and
  `controller.reset` (every respawn) clears the mark, so a recovery still earns no credit. `tests/iron_chorus.lua` pins all 17 gates: push credited,
  6 m teleport not, respawn not (the test fails on the old runtime). This is core race code and applies to every track.
- **Validation.** The presentation validator's default model limit was still 192 (game.project says 256, and validate.py passes the real value);
  the circuit uses 229 of 256 model components (111 animated entries + 20 chunks + the 98 reserved for karts, feedback and presentation).

Measured and deliberately left alone: the crowd (every fan a person, two stand variants alternating, no flat colour blocks), the stands, the Main
Stage, the amp canyon, the forge, the backstage compound, the jump arch and ramps, the overpass, all collision, the routes and the AI.

**Boost speed (global, not changed).** `maximum_boost_speed = 38` in `kart/tuning.lua` does not hold while a boost is active (the boost
adds 1.5x acceleration, the clamp brakes less than that): the pure-Lua kart model, which runs the same controller, peaks at 43 m/s on an
arena pad, 49 on a fret pad, 53 with a tier-3 drift boost and about 78 m/s while Amplify runs. An Amplify run through the Speaker Jump lands
15-21 nodes (90-120 m) past the lip, at the foot of the descent or on the start of the finale sweep, at 57-74 m/s (the test does not steer after
the landing, so it ends against the sweep wall). Pad, drift and landing boosts land on the plateau or the descent. That is a handling decision for
every track, so it belongs to the owner of `controller.lua`, not to this freeze.

## Benchmark for the other tracks

What a finished track should reach, measured on this circuit:

- **Crowd.** Stands, not colour blocks: terraces with benches, aisle, rails, side cheeks, advertising board, roof truss, floodlights and hanging
  speakers; every fan a person (head with hair or cap, torso, arms, legs, nine poses). Near field 33k-triangle stands, far field 12k lite
  stands, two variants alternating; the pit crowd moves subtly on the beat (`oscillate`, amplitude 0.09 m). Never a flat block.
- **Landmark size.** A hero landmark per section that reads from 150 m or more (Main Stage 127 x 84 x 52 m model placed at 1.3x, in view from most of the
  lap; guitar 54 x 182 m; jump arch; forge gantry with its sign). Prefer one large readable element to ten small ones.
- **Detail and density.** Kit modules from under 0.5k to about 33k triangles in one `Surface` vertex-colour material, no textures. Whole circuit 1.39 M triangles in
  15 frustum-culled node chunks (largest 294k) plus the ground and four far-field quadrants, 408 landmarks and 111 animated entries, 180 model components in use of 256, 1015 static colliders of a
  1400 budget, no dynamic lights, no decorative physics. Fill only where a stretch of road has nothing within 45 m (checked per node); none is empty.
- **Vertical.** 13 m peak, one overpass with 8 m clearance, every raised deck on piers, towers on the terrain. A raised road needs supports.
- **Lighting.** Warm key, violet shade, warm haze; practical light pools are shader-only accents ranked by importance. Warm pools may be strong
  (up to about 2.8); a blue accent of 2.0 whitened the road, 1.25 keeps the markings readable. Emissive parts avoid the shader's amber code.
- **VFX.** A flame always stands on a visible emitter (tower burner, stage burner, nozzle): opaque outer tongues with a flicker, a lighter core
  that swirls on its own clock, unlit. No particles and no transparency, so there is no overdraw.
- **Signs.** Chevrons only on the outside of a real bend, pointing into it; shortcut boards before the fork; no sign on a straight.
- **Gameplay.** 1.9-2.0 km, 1:10-1:20 for a normal driver (78 s measured), 1:25 for a beginner, about 1:04 for an expert with both shortcuts; a
  shortcut worth about 2 s whose sloppy line costs 14 s; one jump with a wide safe ramp and a narrow rewarded one; every kart that leaves the road
  is put back by the watchdog without checkpoint credit.
- **Method.** Generator rules with clearance checks, never hand coordinates; re-run `layout.py` and the full asset build after every change; judge
  the chase camera, not the editor viewport; measure before reducing anything.

## Final polish (2026-10-12)

The freeze above was lifted for the final pass over all five tracks ([../final-track-polish.md](../final-track-polish.md)); the layout, gates, routes, hazards and pace are untouched (`record_layout` stays 5, `lap-probe`
numbers unchanged). What changed: the Festival Service Lane floor is painted in the racing asphalt (no seam at the mouth), **road wear** (tyre marks in the bends, repair patches, stains, cracks, dirt and gravel; none on the
guitar neck, which the look paints as a fretboard), the headstock **crest towers** are scale 1.0 and stand on the shoulder with **collision** (like the 12 bridge masts, the 5 press frames and the monolith torch: the
ghost-object pass), the Backstage hall gear keeps off the main road. The 12-kart AI field found a real, pre-existing fault (16 recoveries): a kart that hit a Backstage Cut crate lost its route and was then steered
at the main line through the corridor wall until the stuck rule reset it; the AI now drives out along the corridor after a failed route (`game/core/ai/special.lua`): 16 recoveries -> 0; the crates, the layout and the
single-bot lap times are unchanged.

## Controls, handling, camera, Amplify

Unchanged. See `docs/gameplay.md` and `game/core/kart/tuning.lua`.

## Smooth road slabs (2026-12-30)

Road slabs in a bend on a slope lay too flat (the pitch was taken from the slab's chord, not from the road): two neighbours met in a step, a dark bar across the asphalt. `true_slope` (Frostfire has it since F05-T01) is set now.
Largest step before and after, on the centre line: 17.8 to 2.3 cm; five metres beside it: 24.6 to 11.5 cm. What is left beside the centre is what flat boxes cost on a twisted road. `tests/test_road_clear.py` pins both numbers.
Heights of the centre line, walls, pads, paint and the lap stay as they were. The place where it showed most is the bend at nodes 138 to 150.

## Wall hits of the AI in rain (2026-12-30)

The AI planned wet bends at or above the speed the road holds, so a boost pad, a drift boost or a puddle was enough to put a kart into the wall. The slab steps were not the cause (same races on the corrected
road: no fewer hits). Now it keeps 20 % of the limit back ([weather.md](../weather.md), "What the AI plans with"), and two puddles are gone where boosted karts still slid off: nodes 106 and 327. Eight are left; the one at node 138 fills in light rain already (threshold 0.26 instead of 0.61), because 327 did that before.
Same seeds, twelve karts, three laps, rain and heavy rain in turn, crashes per race (knocks of one kart at one place count once): 4.5 before, 1.2 after; six new seeds: 1.2. Median lap 79.8 s before, 79.5 s after. Every kart finishes; one recovery in twelve races.
Left over: single crashes in the Foundry Lane (nodes 115 to 120) and at the mouth of the Backstage Bridge (nodes 275 to 280).
