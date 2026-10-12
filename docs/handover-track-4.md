# Handover: Track 4 (Machine Reign → Thunderforge) — full redesign

**Status 2026-10-11: the redesign is done.** Track 4 (registry id `machine_reign`, unchanged) was rebuilt in place as **Thunderforge**, a thunderstorm over a mountain forge, to the level of the rebuilt tracks 1-3.
This file is what was built, how it was verified, what to know before touching it and what is left. The per-track page is [worlds/machine-reign.md](worlds/machine-reign.md);
read [RENDERING_2_0.md](RENDERING_2_0.md), [art-style.md](art-style.md) and [blender-mcp.md](blender-mcp.md) first for the renderer, the look rules and the only Blender surface.

The brief: one concept map (`docs/handover-track-4/concept-map.jpg`, "Track 04 THUNDERFORGE") and a list of requirements: eleven phases (start/finish with a massive steel gate and a pit lane beside it, Lightning Climb,
Risk Jump over a broken bridge, Cliff Run, the Forge hall, the Furnace Cut, the Forge Drop, the Hammer twin ramps, the Maintenance Tunnel, Thunder Run), difficulty about 4 of 5, cold storm blue + dark steel + warm forge orange,
anthracite wet-looking road that is never unreadable, thunderclouds, distant lightning, light rain, smoke / steam / sparks, quality tiers that only scale visuals, audio zones outside / forge interior / tunnel,
and priorities drivability > readability > gameplay > AI/checkpoints/respawn > performance > visual identity > detail.

| Image | What it shows |
| --- | --- |
| `concept-map.jpg` | the concept map the layout follows (mirrored / rotated: the game's plan view is mirrored) |
| `thunderforge-plan.png` | the generated lap (`tools/render_audit/track_plan.py`): sections, marks, the three routes (green corridors, pink bridge), the pit lane beside the grid straight |
| `01-start-gate.jpg` | the THUNDERFORGE gate 110 m before the line, the pit entry gantry on the right |
| `02-pit-lane.jpg` | the pit complex: garages, bay signs, lamps beside the start straight |
| `03-lightning-climb.jpg` | the climb: rock wall, guardrails, beacons, pylons |
| `04-broken-bridge-jump.jpg` | the jump from the ramp lip over the gorge, the platform and the loop beyond |
| `05-cliff-run.jpg` | the fast wide curves with the whole valley and the forge below |
| `06-forge.jpg` | the Forge hall: portal, ribs, slit walls, orange pools on the anthracite road |
| `07-furnace-cut.jpg` | the Furnace Cut gate and its slalom between machines |
| `08-forge-drop.jpg` | the steep descent with the lower track visible |
| `09-hammer.jpg` | the Hammer gantry with the twin ramps |
| `10-maintenance-tunnel.jpg` | the entrance portal with its hazard frame: MAINTENANCE - AUTHORIZED CREW ONLY |
| `10b-maintenance-gallery.jpg` | inside the roofed gallery: the kart, the lamp strips and the open exit ahead |
| `11-thunder-run.jpg` | Thunder Run |
| `12-rain.jpg` | the rain around the kart |

## What was built

* **The lap** (`tools/asset_import/tracks/machine_reign.py`): 2467 m, 282 nodes, three levels (0 / 22.4 / 30 m, the drop to 12 m), steepest grade 10.7 % (validator limit 12 %), 23 gates, 64 respawns, 12 spawn slots.
  The layout was solved with the generator's closure on a free parameter set and then tuned with the Lua pace harness and the real engine.
* **Three routes** (`machine_reign_cuts.py`): Furnace Cut and Maintenance Tunnel (`corridor`), Broken Bridge (`bridge` with a route ramp and an air leg over the gorge). Gains measured in the real engine: Broken Bridge clean jump 1.74 s faster than the loop
  (a deliberate fall costs 3.2-5.7 s); the corridors about 1.2 and 1.5 s.
* **Hammer**: twin ramps with landing zones (safe wide low / risky narrow high).
* **Pit lane** (`machine_reign_pit.py`, shared builder `pit_data.py`): twelve bays, entry and exit gantries, lane spans on the gates it crosses, AI pit line; no pit-stop gameplay (later hooks only).
* **Dressing**: 81 new CC0 modules (Blender MCP), dressed by the `machine_reign_dress_*.py` modules, node-relative.
* **Look and atmosphere**: storm look (`overlay.lua`), the generated `thunder-storm` cubemap, rain (`environment.weather`), 24 lightning bolt entries, flames, gears and arms; quality keys `rain`, `deco`, `storm`.
* **Audio**: ten zones (outside, forge interior, tunnel), emitters, accents; the existing Industrial Metal music.
* **Data**: challenges, results bonuses, calibration, `record_layout` 2.

## Verification (2026-10-11)

| Check | Result |
| --- | --- |
| `./tools/validate` | passes: all Lua suites (including the four Thunderforge suites) and 149 Python tests |
| real-engine `smoke --track machine_reign` | pass: five drivers, Bullet ground/ramp queries, three valid laps |
| real-engine `pit-gamepad-probe --track machine_reign` | pass: the lane driven with analog steering credits the gates once |
| Lua suites `thunderforge_circuit` (211), `thunderforge_cuts` (70), `thunderforge_pit` (77), `thunderforge_exploit` (29), `look` (87), `foundation` (94), gameplay (34) | pass |
| real-engine `lap-probe` (parked field, AI, 3 laps, flying lap) | novice 105.48 s, normal 98.83 s, expert 92.16 s; no hits, no recoveries; the expert takes all three cuts every lap (3/0 each) |
| real-engine `cut-probe` (`broken_bridge`) | 17 scenarios pass: minimum speed 18.2 m/s completes, 10 and 14 m/s fall and recover, wrong angles fail, the safe loop stays open; clean jump 8.73 s vs. loop 10.47 s |
| real-engine `pit-probe` | 11 scenarios pass: lane, slow lane, noisy driver, late braking on the racing line, reverse, pocket wall, garage wall, last-corner barrier, four-kart AI convoy (4/4 arrive, no recovery, 1 contact), recovery in the lane; the lane loses 3.4 s to the racing line |
| captures | real GPU (AMD Radeon 780M), HIGH, 2560 x 1440, the images in `docs/handover-track-4/` |

## Things worth knowing (found while building it)

* **Particles**: an emitter without `PARTICLE_KEY_SCALE` draws nothing and one without `PARTICLE_KEY_RED/GREEN/BLUE` has a black vertex colour (additive black is invisible). The embers, smoke and sparks effects of the earlier tracks lacked the
  colour curves, so they were not visible at all; they have them now (their look on the other tracks has not been re-reviewed). An emitter pointing exactly along the world's vertical axis with movement-direction orientation draws nothing either (undefined sprite
  orientation), which is why the rain is slanted by 8 degrees.
* **Pit lane merge** (`pit_data.merge`): with a tight radius the bisection saturated at 60 degrees and the straight between the two arcs got a negative length, so the lane doubled back on itself. The search is limited to the feasible range now;
  the real-engine probe found it (the Lua tests could not).
* **Cameras and solid pieces**: the chase camera sits about 8 m behind and 5 m above the kart. Anything solid that the camera can end up inside (a portal slab, a hill, a roof lower than 5.5 m) hides the kart: the first Maintenance Tunnel had a 17 m portal at each end and a hill over it and the camera disappeared in the rock at the exit. Check every enclosed piece with captures of the camera, not of the kart.
* **Corridors need aligned ends**: a corridor chord across a 180 degree hairpin cannot be entered (a 90 degree mouth); the Maintenance Tunnel is a switchback dogleg with a corridor for that reason.
* **Limits**: lap 900-2600 m, grade at most 12 %, ramps at most 3 % on the approach, pads at most 5 %, 1400 colliders (engine cap 1536), 256 model components, at least 10 gates, 12 grid slots; no flat plan-view overlaps without a declared crossing.
  The chase camera has `far_z` 300 m, so the far field is placed within about 260 m of the road (`band()` in `machine_reign_dress_mountain.py`).
* **Blender**: only through the MCP in the live session, never script files or headless probes for modelling (the headless bake in `tools/assets build` only joins the chunk GLBs). One scene per module, `use_selection=True, use_active_scene=True`,
  colours written through `color_attributes['Color']`.

## Known limits and what is left

* The human feel and GPU speed were not measured (the probes are scripted bots, Xvfb software rendering for the engine probes; the captures are real GPU).
* Embers, smoke and sparks are visible on every track now: check Iron Chorus, Razorline Riot and Cathedral Circuit at HIGH once and tone them with the particle files if needed.
* No pit-stop gameplay (by design); the lane geometry, gates and AI line are ready for it.
* The cross-track screenshot probes (`select-shots`, `results-shots`, `shell-shots`) were not re-run; the menu preview `assets/processed/ui/machine-reign.png` is a fresh native-engine capture (`tools/validation/menu_preview.py --track machine_reign --node 266`).

## Commands

```bash
./tools/assets layout --track machine_reign [--plot out.svg] [--write]          # layout (no Blender)
./tools/assets data                                                              # registry / foundation Lua
BLENDER=$PWD/.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh ./tools/assets build --track machine_reign    # chunk GLBs, about 5 min
./tools/defold build
./tools/defold lap-probe --track machine_reign | cut-probe | pit-probe | smoke
python3 tools/render_audit/capture.py --real --track machine_reign --label x --views none --node name=NODE:SPEED:LANE:DELAY --route name=ROUTE:METRES:SPEED:DELAY
python3 tools/render_audit/track_plan.py game/worlds/metal/machine_reign/track.json out.png
```
