# Handover: Track 5 (Frostfire Run) — full redesign

**Status 2026-10-12: the redesign is done.** Track 5 (registry id `frostfire_run`, unchanged) was rebuilt in place as **Frostfire Run**, the ICE MEETS FIRE finale of the first demo, to the level of the rebuilt tracks 1-4.
**Update 2026-10-15: the rescue pass** ([frostfire-rescue-pass.md](frostfire-rescue-pass.md)): the track was driven and audited again and rebuilt where the audit found structure that did not hold (forks that start on the outside of their bend and never cross the road, a High Road that is level with the road wherever it lies over it, the Hellfire Leap as the remains of a destroyed bridge, six hazards on the beat grid, background life, a 30 m pit straight, the Valhalla arches, the audit that no prop reaches into a route). The numbers below that changed are marked.
This file is what was built, how it was verified, what to know before touching it and what is left. The per-track page is [worlds/frostfire-run.md](worlds/frostfire-run.md);
read [RENDERING_2_0.md](RENDERING_2_0.md), [art-style.md](art-style.md) and [blender-mcp.md](blender-mcp.md) first for the renderer, the look rules and the only Blender surface.

The brief: one concept map (`docs/handover-track-5/concept-map.jpg`) and a list of requirements: seven sections (Frostfire Gate with a real pit lane, Frozen Fang, Split Rune Pass with a High Road and a Low Road, Dragon's Maw,
Inferno Rift with the Hellfire Leap, Frostfire Collapse with the Glacier Cut, Valhalla Descent), AI that chooses routes by difficulty / personality / risk / position without cheats, a fair Hellfire Leap (visible ramp, large
landing, minimum speed, reset on failure), dual blue / orange lighting (never black, the road always readable), composed props, crowds only at event places, sparse snow / sparks / fire / smoke / steam, quality tiers that only scale visuals,
audio zones, and priorities drivability > readability > gameplay > AI / checkpoints / respawn > performance > visual identity > detail.

| Image | What it shows |
| --- | --- |
| `concept-map.jpg` | the concept map the layout follows (the game's plan view is mirrored) |
| `frostfire-plan.png` | the generated lap (`tools/render_audit/track_plan.py`): sections, marks, the three routes (pink bridges, green corridor), the pit lane beside the start straight |
| `01-frostfire-gate.jpg` | the Frostfire Gate from the final straight: frost tower (blue) left, fire tower (orange) right, the emblem and FROST / FIRE lettering, bunting, stands, the pit entry at the right edge |
| `02-pit-complex.jpg` | the gate and the pit complex (numbered garages on the right) from the pit entry |
| `02b-pit-exit.jpg` | the pit lane merging back onto the start straight (the flared exit with its orange edge lines) |
| `03-frozen-fang.jpg` | the Frozen Fang's icefall and the Split Rune Pass sign ahead, snow in the air, the fire-red glow on the horizon |
| `03b-fang-crystals.jpg` | crystal clusters on both sides of the Fang's wide road, a route board far ahead |
| `04-fang-exit.jpg` | the end of the Frozen Fang: crystal clusters, snow in the air, the LOW ROAD board at the right of the fork |
| `05-split-rune-pass.jpg` | the Split Rune Pass: the High Road portal (horns, "HIGH ROAD") and the rune posts at the fork, the Low Road sweeping away to the right, the fire-red sky |
| `06-high-road.jpg` | the High Road portal from the fork, bunting, lanterns, the ledge rising beyond it |
| `07-dragons-maw.jpg` | inside the skull: the bone ribs fade from frost-blue to ember-orange, the Hellfire sign at the far end |
| `08-inferno-rift.jpg` | the road beyond the Maw: dark basalt walls, the lava-orange glow above the rim, chevron boards on the bend |
| `09-hellfire-leap.jpg` | the Leap's run-up with its torches and rune posts, the lava rift and the landing platform to the right |
| `10-hellfire-landing.jpg` | the landing platform behind the gap, flush with the road, with torches and rune posts |
| `11-glacier-cut.jpg` | the Glacier Cut's first kink between ice walls with glowing fire windows, the open end ahead |
| `12-frostfire-collapse.jpg` | the Collapse with the Glacier gate ahead, glowing ice, crystals and the lava glow behind |
| `12b-glacier-gate.jpg` | the Glacier gate at the end of the road, framed by crystal flanks with glowing fire windows, the chevron board at the fork |
| `13-valhalla-summit.jpg` | the summit plateau at 27 m: banners, stands, bunting, the road bending down |
| `14-valhalla-descent.jpg` | the great descent: pines, snow, the Frostfire Gate with its bunting visible far ahead, the pit entry on the right |

## What was built

* **The lap** (`tools/asset_import/tracks/frostfire_run.py`): 2516 m, 269 nodes, five levels (0 / 7 / 4-6 / 13 / 27 m), steepest grade 8.8 % (validator limit 12 %), 22 gates, 54 respawns, 12 spawn slots, 1039 colliders (budget 1400). **Since the rescue pass: 2571 m, 344 nodes, steepest grade 9.6 %, 23 gates, 54 respawns, 1169 colliders; the road widens to 32 / 28 / 24 m before each fork and the pit straight is 30 m wide.**
  The layout was solved with the generator's closure on three free parameters (the descent straight, the straight along the west flank, a closing angle) and then tuned with the Lua pace harness and the real engine.
* **Three routes** (`frostfire_run_cuts.py`): High Road and Hellfire Leap (`bridge`, the Leap with a route ramp and an `air` leg over the lava), Glacier Cut (`corridor`). Gains in the pure-Lua harness: High Road 1.7 s, Hellfire Leap 3.8 s, Glacier Cut 1.4 s; real engine:
  a clean Hellfire jump 4.0 s faster than the loop, a deliberate fall 5.5-9.7 s slower. Choice by the shared AI (`special.lua`: trait x value x chase x risk), no cheats.
* **Valhalla kickers**: twin ramps with landing zones on the summit plateau.
* **Pit lane** (`frostfire_run_pit.py`, shared builder `pit_data.py`): twelve bays, entry and exit gantries, lane spans on the gates it crosses, AI pit line; no pit-stop gameplay (later hooks only).
* **Dressing**: 127 new CC0 modules (Blender MCP), dressed by the `frostfire_run_dress_*.py` modules, node-relative, by climate (frost to fire).
* **Look and atmosphere**: dusk look (`overlay.lua`), the generated `frostfire-dual` cubemap, **snow** as the second weather (`environment.weather`, `game/core/environment/fx.lua` generalised from the rain), light pools for gate / braziers / Maw / Leap / glacier / lava / crystals.
* **Audio**: eight zones, thirteen emitters, accents per section, a Leap route cue; the existing Viking / Folk Metal music at 140 BPM.
* **Data**: challenges, results bonuses, calibration, `record_layout` 2 (**3 since the rescue pass: expert 94.5 s, normal 102.4 s, novice 108.5 s; `frostfire_pace` under 99 s**); the menu preview `assets/processed/ui/frostfire-run.png` is a fresh native-engine capture (`tools/validation/menu_preview.py --track frostfire_run --node 252`).
* **Removed**: the old kit (8 GLBs and their `.blend` masters), the old chunks and models, the old `frostfire-night` sky.

## Verification (2026-10-12)

| Check | Result |
| --- | --- |
| `./tools/validate` | passes: all Lua suites (the four Frostfire suites included, `tracks.lua` with the 12-kart AI field over all five tracks) and the 149 Python tests (`validate.py` 29 min wall time on this machine) |
| real-engine `smoke --track frostfire_run` | pass: five drivers, Bullet ground / ramp queries, three valid laps (twice: before and after the last rebake) |
| real-engine `smoke` on tracks 1-4 (shared snow / weather code and the race collections changed) | Iron Chorus, Razorline Riot, Cathedral Circuit and Thunderforge pass: five drivers, Bullet ground / ramp queries, three valid laps |
| real-engine `pit-probe` | 11 scenarios pass: lane, slow lane, noisy driver, late braking, reverse, pocket wall, garage wall, last-corner barrier, four-kart AI convoy (4/4 arrive, no recovery, 1 contact), recovery in the lane; the lane loses 7.3 s to the racing line |
| real-engine `pit-gamepad-probe` | pass: the lane driven with analog steering credits the gates once |
| real-engine `cut-probe` (`hellfire_leap`) | 17 scenarios pass: 22.5 m/s completes, 18 m/s and 10 m/s drop into the rift and recover, wrong angles fail, the safe loop stays open; clean jump 8.47 s vs. loop 12.43 s, a deliberate fall at 16 m/s (the `timed_fall_14` scenario runs at 16 m/s on this track, the Leap needs more speed than the other jumps) 5.5 s and at 10 m/s 9.7 s slower |
| real-engine `audio-smoke` | pass (clock, no clipping) |
| real-engine `foundation-smoke` | pass on the final build: the AI field at all five difficulty tiers (5, 6, 8, 10 and 12 racers) finishes the race (690 s wall time for the 12-racer field) |
| real-engine `lap-probe` (parked field, AI, 3 laps, flying lap) | novice 106.00 s, normal 99.79 s, expert 91.42 s (takes all three routes every lap, 3/0 each), route bots High Road 98.09 s, Hellfire Leap 96.00 s, Glacier Cut 98.42 s (3/0 each); no hits, no recoveries; the pure-Lua harness agrees within 0.04 s |
| Lua suites `frostfire_circuit` (203), `frostfire_cuts` (72), `frostfire_pit` (78), `frostfire_exploit` (29), `look` (87), `foundation` (94) and the AI field race of `tracks.lua` | pass; the 12-kart AI field makes 0 recoveries in three laps |
| captures | real GPU (AMD Radeon 780M), HIGH, 2560 x 1440, the images in `docs/handover-track-5/` |
| GPU frame time (`tier_matrix.py`, 1920 x 1080, solo, benchmark spot) | HIGH 6.7 ms median / 8.6 ms p95 (150 fps), MEDIUM 4.9 / 7.1 ms, PERFORMANCE 2.7 / 4.4 ms; Thunderforge for comparison HIGH 5.7 / 7.8 ms |

## Things worth knowing (found while building it)

* **A route deck that is still above the road where the two overlap in plan view is a ceiling.** The first High Road came down onto the road over its last 40 m and the Hellfire chord left the road at 14 degrees, so for the last 25-40 m
  the deck covered the inner half of the road; a kart on the Low Road's inside lane ran under a deck 1-3 m above it. The lone lap bots never touched it (they drive the centre line); the 12-kart AI field of `tests/tracks.lua` did (62 recoveries instead of at most 18). The fix:
  the High Road is flush with the road from s = 140, the Hellfire deck is flush the whole way (the 2.6 m deck of the first version is gone; the jump keeps its 2.6 m drop from the lip to the landing). Rule for the next route: compute the distance from the chord to the road
  and keep the deck at road level wherever it is closer than road half width plus deck half width.
* **A fall must cost time.** The recovery picks the latest respawn at or behind the *nearest road node* of the kart. A kart that fell late into the Leap's gap is nearest to the end of the bulge, so it was put back there and the fall cost nothing (-0.05 s in `cut-probe`).
  `respawn_avoid` (generator feature) keeps interval recovery points out of the second half of both bulges and `high_mid` / `leap_mid` sit near the forks.
* **The field AI cannot follow big kinks.** The first Glacier Cut had five kinks of 2.4-2.6 m (30 degrees) in a 5.6 m corridor; the lone expert bot passed it but seven of twelve field karts hit a wall at the first or second kink (a hard wall hit forfeits the cut and the kart ends in the crevasse).
  Four kinks of about 2 m (23 degrees) in 6 m work; the 12-kart field test is the gate for any corridor.
* **Pit probe, gentle last corner**: the Frostfire closing arc is a wide, shallow bend, so a kart that runs straight on scrapes along the barrier at a shallow angle and ends on the shoulder instead of bouncing back onto the asphalt. The `corner` scenario of the pit probe now asks for `end_held` (still inside
  the barrier line, not in the lane) instead of `end_road`; a kart that got through the barrier would still fail it.
* **Captures and loading**: the race loads in the background and the loading screen stays up while another engine probe saturates the CPU (the screenshot then shows "Loading is taking longer than expected"). Capture on an idle machine. A review start also needs a delay of about 8 s to be past the countdown; with 5 s the "GO!" is still on screen.
* **Cameras and solid pieces**: the chase camera sits about 8 m behind and 5 m above the kart. The Glacier corridor is the one place with walls close to the camera (the kart stays visible); the Maw has a dark-rock roof with openings between the ribs that the camera stays inside.
* **Particles**: an emitter needs RED / GREEN / BLUE / SCALE / ALPHA curves; `snow` has them. The weather follows the kart; the quality tier decides how many emitters run.
* **Limits**: lap 900-2600 m, grade at most 12 %, ramps at most 3 % on the approach, pads at most 5 %, 1400 colliders (engine cap 1536), 256 model components, at least 10 gates, 12 grid slots; no flat plan-view overlaps without a declared crossing.
* **Blender**: only through the MCP in the live session (safe mode: no callables as parameters, no state between calls, scenes `Frostfire Kit - <name>`, GLB export with `export_vertex_color='NAME'`); the headless bake in `tools/assets build` only joins the chunk GLBs. The 127 kit scenes are still open in the live session
  (the file in that session is `assets/blender/drivers/kira-volt.blend`, unsaved and not touched); only two stray duplicate scenes of `ff-peak-a` were removed.

## Known limits and what is left

* The human feel and the GPU speed around the whole lap were not measured: the probes are scripted bots (Xvfb software rendering for the engine probes), the frame times above are one real-GPU benchmark spot, the captures are single frames.
* The Dragon's Maw ribs and the Hellfire gate bloom strongly (the ribs are emissive and fill the screen); the Maw light was toned down and the bloom reduced a little, the emissive of the rib module itself was not touched.
* The High Road and the Glacier Cut have no dedicated real-engine probe (the Hellfire Leap has `cut-probe`); they are covered by the expert `lap-probe`, the route profiles and the pure-Lua suites.
* The crowds are static models; the Valhalla longship and the far towers are scenery only.
* No pit-stop gameplay (by design); the lane geometry, gates and AI line are ready for it.
* `select-shots`, `results-shots` and `shell-shots` (cross-track screenshot probes) were not re-run.

## Commands

```bash
./tools/assets layout --track frostfire_run [--plot out.svg] [--write]          # layout (no Blender)
./tools/assets data                                                              # registry / foundation Lua
BLENDER=$PWD/.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh ./tools/assets build --track frostfire_run    # chunk GLBs, about 10 min
./tools/defold build
./tools/defold lap-probe --track frostfire_run [--profiles expert,route:high_road] | cut-probe | pit-probe | smoke
python3 tools/render_audit/capture.py --real --track frostfire_run --label x --views none --node name=NODE:SPEED:LANE:DELAY --route name=ROUTE:METRES:SPEED:DELAY
python3 tools/render_audit/track_plan.py game/worlds/metal/frostfire_run/track.json out.png
python3 tools/validation/run_lua.py tests/track_report.lua frostfire_run         # pure-Lua pace report with routes and personas
```
