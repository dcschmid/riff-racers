# Metal World 1: five-track demo world

World `metal` ships five selectable tracks. Track Select discovers them from `game/content/tracks.json`; there is no
per-track menu code, preview or loader branch. Per-track pages: [Razorline Riot](razorline-riot.md),
[Machine Reign](machine-reign.md), [Cathedral of Ash](cathedral-of-ash.md), [Frostfire Run](frostfire-run.md);
[Iron Chorus](iron-chorus.md) was rebuilt as V2 (the quality benchmark for the other four).

| Track (registry order) | Genre / BPM | Length | Height | Signature | Shortcut |
| --- | --- | --- | --- | --- | --- |
| Iron Chorus `iron_chorus` | Metal / 148 (world tempo) | 1949 m | 13 m (guitar bridge spiral and deck), 4 m (jump plateau) | LED-wall Main Stage, guitar bridge overpass, forge presses, speaker jump | Backstage Cut (crate slalom), Amp Cut (corridors) |
| Razorline Riot `razorline_riot` | Thrash / 176 | 1906 m (V2 rebuild, 2026-10-08) | 8 m (Razor Bridge) | Press rows (hanging presses in a roofed pit) | Catwalk Cut (raised bridge route) |
| Cathedral Circuit `cathedral_of_ash` | Doom / 74 | 2521 m (rebuilt 2026-10-11) | 15.4 m (gallery climb, gap plateau and bell tower) | Grand Apse, Ruin Gap and Bell Tower jumps, pit lane | Cloister Cut (corridor), Broken Gallery (raised deck over a collapsed bay) |
| Machine Reign `machine_reign` | Industrial / 120 | 1102 m | 2.6 m | Machine Rhythm (beat-locked pistons, gates, presses) | Conveyor Cut (belt corridor) |
| Frostfire Run `frostfire_run` | Folk Metal / 140 | 1328 m | 14 m | High Road / Low Road, Frost grip and Fire pads | High Road (timber hump deck) |

Each track has 3 laps, a 12-slot grid, the shared difficulty/AI/Groove/Amplify/scoring/results systems, one data-driven
route with its own `ai_trait`, 12 spawns and about 30 respawns (every checkpoint gate plus route extras).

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
| Machine Reign | 45-55 s | 46.13 s | 39.01 s | 43.96 s (Conveyor Cut 3/3) | 44.43 s (3/3) |
| Cathedral Circuit (rebuilt 2026-10-11, 2521 m) | 92-106 s | 100.61 s | 92.73 s (Cloister Cut 3/3, Broken Gallery 3/3) | not measured |
| Frostfire Run | 50-60 s | 55.33 s | 45.38 s | 52.83 s (High Road 3/3) | 52.76 s (3/3) |
| Iron Chorus (V6, 1949 m, three-lap flying lap) | 70-80 s | 78.19 s | 68.48 s (boost-capped expert) | 75.74 s (Backstage Cut 3/3; Amp Cut 76.34 s) | 84.40 s (never enters the corridor; V5: 92-96 s, head-on into crate 2) |

All normal bots finish with 0 recoveries. The pure-Lua harness (`tests/track_report.lua`) agrees within 0.1 s for
Frostfire (55.35 s) and Razorline (47.82 s), which is why it is used for tuning before an engine run.
The sloppy route bots (steering x0.9, short look-ahead, full speed) only fail the Crypt Drop in the engine; on the
straighter Frostfire/Machine/Razorline routes they complete and save little. The shortcuts therefore reward a clean line
and pads rather than punishing a good attempt.

Historical scene measurements (circuit chunks, generated collision scene, life entries): Razorline V1 270k triangles / 486 colliders / 31
life (V2: about 1.41M triangles, 278 landmarks, 71 life entries; see razorline-riot.md), Machine Reign 270k / 508 / 39, Cathedral (old layout) 298k / 726 / 18 (the Cathedral Circuit: 24 chunks, 1382 colliders, 28 life entries), Frostfire 233k / 761 / 16 (Iron Chorus 1.06M / 901 / 92;
the technical checks retain 1400 collider headroom and 256 configured models).
The former 72-life-entry quota has been replaced by actual model capacity including
chunks, racers and effects; these triangle counts are measurements, not artistic
ceilings. See [the migration audit](../art-direction-migration.md). Frostfire's
legacy kit adds 164-2052 triangles per asset (hall 1272, arch 2052).

Gates run on the final tree (2026-10-04): `./tools/validate` (60 Python tests plus the Lua chain, every registry track), `./tools/defold build`,
`menu-smoke`, `smoke --track <id>` for all five tracks (five drivers, three valid laps), `audio-smoke --track <id>` for all five
(no clipping), `input-smoke`, `polish-smoke`, `foundation-smoke` on Iron Chorus, Cathedral and Frostfire (5, 6, 8, 10 and 12
racers across the difficulty tiers) and the lap probes above. HUD-free engine screenshots of each track were reviewed.

## Known limitations

* Everything above is automated: real Bullet and the shared AI at skill profiles, software rendering under Xvfb. Human
  handling and comfort, physical gamepads and real GPU frame time are unverified.
* The Blender MCP server was unreachable during this work (`127.0.0.1:9876` timed out), so kit review used headless
  Blender 5.2 (flatpak) with the project's review script and four views per module; the README still says Blender 4.5.
* A full rebuild re-exported 40 shared/legacy GLBs with identical geometry bytes but different Blender datablock names
  (`.001` suffix counters). Iron Chorus's circuit, track, life and collision outputs are byte-identical.
* The AI route bots complete the straighter shortcuts (Machine, Frostfire, Razorline) even with degraded steering; only
  the Crypt Drop punishes them. Risk there is mostly speed, narrow decks and pads for human drivers.
* Razorline V2's Catwalk Cut saves 2.2 s on the normal bot (harness); the normal and novice bots enter its narrow mouth but cannot hold the deck, the expert bot completes it.
* Mureka entries are placeholders (`status: pending`); no soundtrack playback exists. The championship list is data only.
* Preview images are HUD-free engine captures at fixed nodes (no paintover); they should be re-shot if the art changes.
