# Metal World 1: five-track demo world

World `metal` ships five selectable tracks. Track Select discovers them from `game/content/tracks.json`; there is no
per-track menu code, preview or loader branch. Per-track pages: [Razorline Riot](razorline-riot.md),
[Thunderforge (Machine Reign)](machine-reign.md), [Cathedral of Ash](cathedral-of-ash.md), [Frostfire Run](frostfire-run.md);
[Iron Chorus](iron-chorus.md) was rebuilt as V2 (the quality benchmark for the other four).

| Track (registry order) | Genre / BPM | Length | Height | Signature | Shortcut |
| --- | --- | --- | --- | --- | --- |
| Iron Chorus `iron_chorus` | Metal / 148 (world tempo) | 1942 m | 13 m (guitar bridge spiral and deck), 4 m (jump plateau) | LED-wall Main Stage, guitar bridge overpass, forge presses, speaker jump | Foundry Lane (`amp_cut`, corridor S), Backstage Bridge (`backstage_cut`, open deck over a pit, Sprint 6 I01-T06), Backstage Step (`backstage_step`, jump over a cable trench) |
| Razorline Riot `razorline_riot` | Thrash / 176 | 1940 m (V2 rebuild 2026-10-08, Sprint 6 R02-T05) | 8 m (Razor Bridge) | Press rows (hanging presses in a roofed pit) | Cutline Alley (`cutline_alley`, corridor between containers), Overdrive Deck (`catwalk_cut`, raised bridge route with the Riot Gap jump) |
| Cathedral Circuit `cathedral_of_ash` | Doom / 74 | 2521 m (rebuilt 2026-10-11) | 15.4 m (gallery climb, gap plateau and bell tower) | Grand Apse, Ruin Gap and Bell Tower jumps, pit lane | Crypt Passage (`cloister_cut`, corridor), Choir Gallery (`broken_gallery`, raised deck over a collapsed bay) |
| Thunderforge `machine_reign` | Industrial Metal (genre shown in the game; the race theme since 2026-12-23 is Power Metal) / 120 | 2467 m (rebuilt 2026-10-11, Sprint 6 T04-T01) | 30 m (climb plateau, cliff run and forge level; the drop to 12 m) | Thunderstorm over a mountain forge: start gate, Lightning Climb, the Forge hall, the Hammer twin ramps, rain and lightning, pit lane | Anvil Passage (`furnace_cut`) and Maintenance Tunnel (corridors), Stormwalk Connector (`broken_bridge`, crosswind and jump over the gorge) |
| Frostfire Run `frostfire_run` | Viking / Folk Metal / 140 | 2571 m (rebuilt 2026-10-12, Sprint 6 F05-T01) | 27 m (summit; glacier shelf at 13 m) | Ice meets fire: Frostfire Gate, Frozen Fang, Dragon's Maw, Inferno Rift, Valhalla Descent, pit lane, snow | High Road (ledge over the Split Rune Pass), Frostfire Leap (30 m jump over the lava), Glacier Cut (ice tunnel, brake for the ice), Lava Vent Bypass (service way beside the lava kettle, drive round two pulsing heat fields); on the summit the Glacier Shelf Hop, a ramp over a crevasse with a free lane beside it |

Each track has 3 laps, a 12-slot grid, the shared difficulty/AI/Groove/Amplify/scoring/results systems, two to four data-driven
routes, each with its own `ai_trait`, twelve pit bays, 12 spawns and 46 to 61 respawns (every checkpoint gate plus interval and route extras). The current numbers per track are in [the navigation contract](../nav-contract.md).

## What is shared (no engine rebuild)

All gameplay comes from the existing kart controller, race, AI, routes and scoring modules. The pack only added data
schemas with defaults identical to the old behaviour, each with Lua tests and validator rules:

* **Elevation**: optional `points[i].y`. Road/wall/deck geometry, spawn heights, pad/ramp/landing heights, off-deck
  recovery and the chase camera follow it. The validator enforces a 12 % grade, flat ramp/pad nodes, a y closure and
  non-overlapping plan-view footprints.
* **Hazard kinds**: `timed_hazards[].kind` = `piston | gate | doom | press` with the same pure phase function, OBB collision
  and 4.4 m free-lane rule; the AI `hazard_lane` takes the centre lane when both sides of a node are blocked.
* **Zones**: `grip_zones[]` (frost: grip and steering multipliers, drift-charge multiplier), rectangular and explicit-frame
  `boost_pads[]` (`kind = "fire"`), `conveyors[]` (along-belt push).
* **Routes**: `kind` = `bridge | corridor | drop`, `air` legs, `wall_penalty`, `entry_width`/`entry_u`/`entry_grace`,
  `label`, `ai_trait`, route ramps. Special routes never grant checkpoint credit.
* **Overlay**: `tracks.json:overlay` (module) is deep-merged over the world config (`game/core/overlay.lua`; arrays and
  `replace{}` replace). It carries music tempo, sky and lighting rules, life, camera, Groove route bonuses and the ambience
  profile per track.
* **Audio/Mureka**: one `metal_world_1` sound bank, a per-track ambience profile and a `mureka` block with hooks (see
  `docs/audio.md`). No soundtrack playback exists.
* **Championship config**: `foundation/championships.json` lists `metal_world_1` with all five tracks in registry order
  (`tests/tracks.lua` checks `championship.add` accepts every id). It is not wired to the UI.

Per-track files: `game/worlds/metal/<id>/{track.json,life.json,track.lua,life.lua,circuit.collection,circuit_*.model,
overlay.lua}`, `game/main/race_<id>.collection` (embeds only that track's sky and bank), `assets/processed/metal/<id>/*.glb`.
Iron Chorus keeps its legacy flat paths; `tools/asset_import/track_paths.py` maps an id to every path.

## Authoring a track

1. Write `tools/asset_import/tracks/<id>.py` (all five tracks, Iron Chorus included, use this spec: `META`, `SECTIONS`, `build(free)` using `layout_path.Path`, `features`,
   `dress`, `life`, `light_pools`, gate/respawn hooks). `layout_closure.py` solves the three closure unknowns (position and
   heading) so the loop closes whatever the sections do.
2. Add the registry entry (preview, description, difficulty, `overlay`, `mureka`) and run
   `python3 tools/asset_import/layout.py --track <id> --write [--plot out.svg]` then `./tools/assets data`.
3. Tune pace with `python3 tools/validation/run_lua.py tests/track_report.lua <id>` (pure Lua; `ZONES=1 NOTES=1` for detail).
4. `BLENDER=... ./tools/assets build --track <id>`, then `./tools/validate`, `./tools/defold build`, and the probes with
   `--track <id>` (`lap-probe`, `smoke`, `menu-smoke`, `audio-smoke`).

Keep spec helpers order-independent: import the shared footprint registry (`from tracks import w1_common`) in any `dress()`
that places new assets, otherwise placement depends on which spec ran first.

## Measured evidence (2026-10-04)

Real Bullet engine, AI-controlled player kart, parked field, 3 laps, flying lap = mean of laps 2 and 3
(`./tools/defold lap-probe --track <id> --profiles ...`). Human feel and GPU speed are **not** measured.

| Track | Target (normal) | normal | expert | route bot | sloppy route bot |
| --- | --- | --- | --- | --- | --- |
| Razorline Riot (V2, 1906 m) | 72-84 s | 77.95 s | 69.47 s | 75.77 s harness (Catwalk Cut 2/2 on the expert bot) | not measured |
| Thunderforge (rebuilt 2026-10-11, 2467 m) | 91-106 s | 98.83 s (novice 105.48 s) | 92.16 s (Furnace Cut 3/3, Maintenance Tunnel 3/3, Broken Bridge 3/3) | not measured | not measured |
| Cathedral Circuit (rebuilt 2026-10-11, 2521 m) | 92-106 s | 100.61 s | 92.73 s (Cloister Cut 3/3, Broken Gallery 3/3) | not measured |
| Frostfire Run (rebuilt 2026-10-12, 2516 m) | 92-107 s | 99.79 s (novice 106.00 s) | 91.42 s (Frostfire Leap 3/3, High Road 3/3, Glacier Cut 3/3; `cut-probe`: clean Leap 4.0 s faster than the loop, a deliberate fall 5.5-9.7 s slower) | 98.09 s High Road, 96.00 s Frostfire Leap, 98.42 s Glacier Cut (3/3 each, real engine) | pure-Lua harness: High Road 100.40 s (falls), Frostfire Leap 98.15 s, Glacier Cut 99.82 s |
| Iron Chorus (V6, 1949 m, three-lap flying lap) | 70-80 s | 78.19 s | 68.48 s (boost-capped expert) | 75.74 s (Backstage Cut 3/3; Amp Cut 76.34 s) | 84.40 s (never enters the corridor; V5: 92-96 s, head-on into crate 2) |

All normal bots finish with 0 recoveries. The pure-Lua harness (`tests/track_report.lua`) agrees within 0.1 s for
Frostfire (99.78 s against 99.79 s in the real engine; the route bots agree to 0.01 s) and Razorline (47.82 s), which is why it is used for tuning before an engine run.
The sloppy route bots (steering x0.9, short look-ahead, full speed) only fail the Crypt Drop in the engine; on the
straighter Machine/Razorline routes (and the Frostfire Leap) they complete and save little. The shortcuts therefore reward a clean line
and pads rather than punishing a good attempt.

Historical scene measurements (circuit chunks, generated collision scene, life entries): Razorline V1 270k triangles / 486 colliders / 31
life (V2: about 1.41M triangles, 278 landmarks, 71 life entries; see razorline-riot.md), Thunderforge (old Machine Reign 270k / 508 / 39; the rebuild: 23 chunks, 42 life entries), Cathedral (old layout) 298k / 726 / 18 (the Cathedral Circuit: 24 chunks, 1382 colliders, 28 life entries), Frostfire (old) 233k / 761 / 16 (the rebuilt Frostfire Run: 23 chunks with 490k triangles, 1039 colliders, 1021 landmarks, 59 life entries) (Iron Chorus 1.06M / 901 / 92;
the technical checks retain 1400 collider headroom and 256 configured models).
The former 72-life-entry quota has been replaced by actual model capacity including
chunks, racers and effects; these triangle counts are measurements, not artistic
ceilings. See [the migration audit](../art-direction-migration.md). The old Frostfire's
legacy kit (164-2052 triangles per asset) was replaced by the 127-module `ff-*` kit (71,434 triangles in total).

Gates run on the final tree (2026-10-04): `./tools/validate` (60 Python tests plus the Lua chain, every registry track), `./tools/defold build`,
`menu-smoke`, `smoke --track <id>` for all five tracks (five drivers, three valid laps), `audio-smoke --track <id>` for all five
(no clipping), `input-smoke`, `polish-smoke`, `foundation-smoke` on Iron Chorus, Cathedral and Frostfire (5, 6, 8, 10 and 12
racers across the difficulty tiers) and the lap probes above. HUD-free engine screenshots of each track were reviewed.

## Ramp edges, shortcut lanes and bay numbers (2026-12-26)

One pass over all five tracks, because each of these changes needs the same rebuild of every track.

* **Ramp edges.** The solid cheeks under a launch ramp (`track_geometry.ramp_supports`) began as an invisible, 1 m high end face where the plank was only 0.72 m high. A kart that rode within about a metre of
  the plank edge was stopped dead (22 m/s to 0.2 m/s), and so was a kart that passed close beside the ramp. The cheeks now stay `cheek_drop` below the plank, so the collision sphere of a kart whose centre is
  on the plank never reaches them, and each starts with an oblique front (2.4 m long, about 20 degrees) that leads a kart beside the ramp past it. Four boxes per ramp: left and right cheek, left and right
  front. The high end is still closed from the side.
* **Shortcut lanes.** Iron Chorus, Razorline Riot and Frostfire Run now set `palette.merge_paint`, as Thunderforge has done since T04-T15: the steel floor and the raised yellow and black kerbs of a corridor
  end at the edge of the asphalt, from there the lane is painted. The kerbs had no collider but looked like an obstacle on the road (27, 20 and 35 m).
* **Bay numbers.** A two-digit number moves toward the lane centre (`circuit_features.pit_markings`), so that it keeps 0.2 m of asphalt to the white lane line. The second digit of "11" was painted onto it.

**Measured in the engine** (`collision_probe.py`, new kinds `ride` and `beside`, all 17 ramps at 14, 22 and 30 m/s). On the plank, 0.6 m and 0.15 m inside each edge: before, all 189 runs hit a cheek; now none
does. Beside the plank (0.15, 0.4 and 0.7 m outside the edge, 198 runs): the blow across the wall was up to 1.5 times the entry speed, now it is at most 0.53 times. The kart still scrapes along the ramp and
loses speed there (10 % per contact, the rule for every wall): 4 of 198 runs ended below 3 m/s, before it was 77. Longer, shorter and steeper fronts were computed with the real kart controller and are no better.
`body` (24 side entries) and `jump` (214 runs) pass on every track. `tests/test_ramp_edges.py` keeps the three rules.

**Not driven:** the lines along the rail of the Backstage Step deck and along the wall of the Iron Leap pit. A kart touches those visible walls there, not the ramp.

## Models wound inside out (2026-12-29)

F05-T16 found holes in 25 Frostfire modules: closed parts whose faces look inward. The engine culls back faces, so such a part is not drawn from the front and shows its far wall from inside. The same check
on the whole kit found 90 more models on the other four tracks and tiny parts in eleven Frostfire crowd models (1,142 parts, 27,090 triangles in all).

* **Where it showed most** (share of the outline that was missing, worst of eight sides at eye height): the rock columns of Thunderforge 70 to 83 %, its floodlight towers 72 %, the pipe bridge 42 %, the flare stacks 22 %;
  the shutter gantry of Razorline 55 %; the marshals (Cathedral and Thunderforge) 37 %, they had no front; the vault beam of the Cathedral 19 %; the two lane boards of Iron Chorus 9 %. On the bay signs, gantries and most crowd
  models it was under 2 %.
* **Repair.** `tools/asset_import/wind_outward.py` turns exactly the wrong triangles; positions, colours, counts and bounds stay, so placement and colliders do too. The crowd and the statue were turned in their
  libraries (`crowd-figures`, `track-modules`) and written again by `crowd_build.py`. The 38 `.blend` masters of the affected models (both rounds) got the same turn in the live session, otherwise the next export would bring the fault back.
* **Rebuilt:** the chunks of all five tracks.
* **Second round, open bodies.** The first check only judged closed parts. The pictures afterwards still showed holes in the mountains of Thunderforge: a mountain without a floor is an open part. The rule now also
  covers open parts whose own triangles contradict each other (37 models more): the three peaks and rock walls had 67 to 84 % of their outline missing, the snout of the Dragon's Maw, the leap rails, the rim of the lava
  kettle and the digits 6, 8 and 9 of Thunderforge's bays had holes too.
* **Surfaces that are missing from the side a driver sees** cannot be told from an intended inside by a rule, so they stand in a table with a reason each, `tools/asset_import/skins.py` (22 models): the walls of the
  festival tents and the skull plaza looked the wrong way, the banners of Razorline, the sail of the longship and the flags of the lookouts had one side, the rock walls had no end faces, the garages of
  Razorline had no back, the teeth of the dragon were inside out. Once solid, the teeth came through the front of the jaw, so they stand 0.4 to 1.1 m further back. The sail and the blue lookout flag had
  the bands of a national flag; their middle band is dark red and ice blue now. `crowd_build.py` applies the table to the stands it writes. New triangles only for second sides and lids (4 to 258 per model), bounds unchanged.
* **Left on purpose:** rooms and niches seen from inside, the inside of the cooling tower, the backs of crests mounted on a gate or stand (`tf-forge-crest`, `tf-shield-arch`, `tf-stand-b`), the undersides of ice slabs,
  the open ends of cloister, nave and viaduct pieces where the next piece joins.
* `tests/test_module_winding.py` keeps both for every model of the kit, `tests/test_frostfire_winding.py` keeps the rules of the check.

## Bridge routes at the edge of the road (2026-12-29)

F01 measured 179 m of raised yellow kerbs (28 cm, no collider) of the steel bridge routes on the asphalt of the main road: Iron Chorus (Backstage Bridge, Backstage Step), Razorline Riot (Overdrive Deck),
Thunderforge (Stormwalk Connector) and Frostfire Run (High Road, Frostfire Leap). Karts drove through them. The corridors and the stone routes of the Cathedral had the rule already, the steel decks did not.

* **Deck and kerbs end at the edge of the asphalt** (`circuit_masonry.steel_deck`). The deck is cut along that edge (`deck_cells`), not straight across the lane: beside the road the outer half of the lane
  still needs its floor, the shoulder lies up to 13 cm lower than the surface the karts feel. From the edge on `fork_marks` paints the lane, as it does for corridors.
* **The paint lies on the surface.** Its height came from the average height of a leg of the route: on Thunderforge and Frostfire marks lay up to 0.39 m under the asphalt (nobody saw them) and up to 0.41 m
  over it. It now takes the height and the slope of the road slab, or of the deck, under each mark.
* **Every metre beside the road has its deck.** At the end of the Stormwalk Connector a piece was left out because the middle of its 29 m leg lies on the road.

Only what is drawn changed: route data, colliders, navigation and the Cathedral are the same. `tests/test_route_marks.py` keeps the rules on all five tracks.

## Known limitations

* Everything above is automated: real Bullet and the shared AI at skill profiles, software rendering under Xvfb. Human
  handling and comfort, physical gamepads and real GPU frame time are unverified.
* The Blender MCP server was unreachable during this work (`127.0.0.1:9876` timed out), so kit review used headless
  Blender 5.2 (flatpak) with the project's review script and four views per module; the README still says Blender 4.5.
* A full rebuild re-exported 40 shared/legacy GLBs with identical geometry bytes but different Blender datablock names
  (`.001` suffix counters). Iron Chorus's circuit, track, life and collision outputs are byte-identical.
* The AI route bots complete the straighter shortcuts (Machine, Razorline, the Frostfire Leap) even with degraded steering; only
  the Crypt Drop punishes them. Risk there is mostly speed, narrow decks and pads for human drivers.
* Razorline V2's Catwalk Cut saves 2.2 s on the normal bot (harness); the normal and novice bots enter its narrow mouth but cannot hold the deck, the expert bot completes it.
* Mureka entries are placeholders (`status: pending`); no soundtrack playback exists. The championship list is data only.
* Preview images are HUD-free engine captures at fixed nodes (no paintover); they should be re-shot if the art changes.
