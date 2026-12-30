# Navigation contract (Sprint 6, G07)

The drivable graph of the five tracks, as the existing `track.json` formats already describe it. No new format and no new AI.

## Elements

| Package name | In the data | Fields that define it |
|---|---|---|
| Main line | `points`, `checkpoints`, `respawns` | closed ring; a waypoint is its number |
| Shortcut (S1, S2) | `shortcuts[]` | `id`, `kind` (`corridor` or `bridge`), `points`, `node` (branch), `exit_node` (rejoin), `entry_gate`, `timeout` |
| Jump on the road (J1, J2) | `ramps[]` with `node`, `landing_zones[]` | a safe and a risk ramp, each with its landing strip |
| Jump on a route (J1, J2) | `ramps[]` with `route`, `point` | on a `bridge` route with `air` points |
| Pit-in, pit-out | `pitlane` | `entry_node`, `exit_node`, `points`, `markers` (`entry`, `speed_start`, `bay`, `speed_end`, `exit`) |
| Merge | `exit_node` of a shortcut or the pit lane | no separate object: the last point lies on the road, heading along it |

The Sprint 6 package names two shortcuts (S1, S2), two jumps (J1, J2) and four hazards (H1 to H4) per track. The track packages T05 to T12 decided which object that is;
`tests/test_nav_contract_table.py` checks that every id below exists in the track data. In code and data the ids count, the names are what the player reads. Everything else on the tracks (older hazards,
the third and fourth routes) is extra and stays.

| Track | S1 | S2 | J1 | J2 | H1 | H2 | H3 | H4 |
|---|---|---|---|---|---|---|---|---|
| Iron Chorus `iron_chorus` | Foundry Lane `amp_cut` | Backstage Bridge `backstage_cut` | Iron Leap `speaker_risk` | Backstage Step `step_kicker` | Resonance Hammers `resonance_hammer_1` `resonance_hammer_2` | Hot Grates `hot_grate_1` `hot_grate_2` | Scaffold Sweeps `scaffold_sweep_1` `scaffold_sweep_2` | Forge Grates `forge_grate` |
| Razorline Riot `razorline_riot` | Cutline Alley `cutline_alley` | Overdrive Deck `catwalk_cut` | Riot Gap `cut_kicker` | Container Kick `kicker_risk` | Razorline Shutters `razor_shutter_1` `razor_shutter_2` | Gravel & Dust `gravel_dust_1` `gravel_dust_2` | Cargo Sliders `cargo_slider_1` `cargo_slider_2` | Deck Rivets `deck_rivets_1` `deck_rivets_2` |
| Cathedral Circuit `cathedral_of_ash` | Crypt Passage `cloister_cut` | Choir Gallery `broken_gallery` | Vault Leap `gap_risk` | Gallery Step `bell_risk` | Bell Pendulum `bell_pendulum` | Stage Fog `stage_fog_1` `stage_fog_2` | Organ Shutters `organ_shutter_1` `organ_shutter_2` | Stone Drips `stone_drips` |
| Thunderforge `machine_reign` | Anvil Passage `furnace_cut` | Stormwalk Connector `broken_bridge` | Thunder Drop `bridge_kicker` | Anvil Hop `hammer_risk` | Thunder Coils `arc_climb` `arc_climb_2` `arc_run` | Steam Vents `steam_vent_1` `steam_vent_2` | Hammer Sweepers `hammer_sweeper_1` `hammer_sweeper_2` | Storm Crosswind `stormwalk_wind` |
| Frostfire Run `frostfire_run` | Glacier Cut `glacier_cut` | Lava Vent Bypass `lava_vent_bypass` | Frostfire Leap `leap_kicker` | Glacier Shelf Hop `valhalla_risk` | Thermal Vents `lava_vent_1` `lava_vent_2` `lava_vent_3` `lava_vent_4` `lava_vent_5` `lava_vent_6` `lava_vent_7` `lava_vent_8` | Ice Bridge Winds `bridge_wind` | Icefall Signals `ice_fall_v` `ice_fall_1` `ice_fall_2` | Cinder Drifts `cinder_drift_1` `cinder_drift_2` |

Two hazards act on a route, not on the main road: `stormwalk_wind` on `broken_bridge` and `bridge_wind` on `high_road`.

## The graph today

| Track | Main nodes / gates | Shortcuts (branch → rejoin node, entry gate) | Road jump sites (node) | Route jumps | Pit lane (in → out, bays) |
|---|---|---|---|---|---|
| `iron_chorus` | 376 / 18 | `amp_cut` 93→125 (7); `backstage_cut` 276→308 (15), bridge; `backstage_step` 241→258 (14), bridge | 337 | `step_kicker` on `backstage_step` | `iron_pit` 355→22, 12 |
| `razorline_riot` | 380 / 24 | `catwalk_cut` 221→263 (18), bridge (Overdrive Deck); `cutline_alley` 279→306 (20) | 25 (Container Kick) | `cut_kicker` on `catwalk_cut` (Riot Gap) | `riot_pit` 341→22, 12 |
| `cathedral_of_ash` | 394 / 25 | `cloister_cut` 122→145 (12), `broken_gallery` 188→226 (15), bridge | 274, 305 | `gallery_kicker` on `broken_gallery` | `cathedral_pit` 355→15, 12 |
| `machine_reign` | 282 / 23 | `broken_bridge` 54→81 (7), bridge; `furnace_cut` 111→130 (10); `maintenance_cut` 195→210 (17) | 188 | `bridge_kicker` on `broken_bridge` | `forge_pit` 273→14, 12 |
| `frostfire_run` | 344 / 23 | `high_road` 67→105 (9), bridge; `hellfire_leap` 143→184 (13), bridge; `glacier_cut` 215→251 (16); `lava_vent_bypass` 153→175 (13) | 283 | `leap_kicker` on `hellfire_leap` | `frostfire_pit` 330→14, 12 |

Current numbers: `python3 tools/validation/nav_graph.py`.

## Rules and where they are checked

| Rule | Check |
|---|---|
| A branch and a rejoin lie on the road, within 20 degrees and 1 m of its direction and height, at the named node (±2) | `tools/validation/nav_graph.py` |
| The rejoin is further along the lap, at most half a lap | same |
| Legs 1 to 40 m, no corner over 40 degrees; only a bridge route with a kicker leaves the ground, never at its ends | same |
| Pit markers in driving order, pit-in and pit-out at the two ends | same |
| **Pit entry (P01):** the lane starts on the racing line at its entry node, leaves it within 10 degrees and never turns more than 30 degrees between two points (nobody reverses or turns round to pit); it never enters faster than the road it leaves and never speeds up before the first bay | `tools/validation/pitlane.py` `entry_rules`, called from `expanded.py`; counter-cases in `tests/test_pitlane.py` |
| **Pit limit (P01):** the speed the lane enforces (the authored profile since P01) is reached at the entry gantry (the authored profile reaches it up to 20.2 m earlier on three tracks; `manager.cap` eases down to the gantry, see pitstop.md), the gantry standing on the `pit_speed_start` marker. The gantry cannot stand earlier: its pylons would be inside the racing road (they clear it only from the marker on) | same |
| **Pit separation (P01):** from 10 m behind the gantry to the `pit_speed_end` marker a straight line from the lane centre to the nearest racing-line node always meets a pit wall; one entry gantry on the marker and one `pit_sign_entry` close to the mouth | same |
| **Pit slots (P02):** twelve bays per lane named `pit_bay_01`..`pit_bay_12` in lane order, one marker each, even pitch; the pocket is deeper than a kart is wide, two karts stopping off their bays leave a gap, 8.1 m of lane stay free beside a stopped kart, the lane's radius to the last bay is at least 25 m and the run-in holds three queue gaps; a bay is held by one racer at a time | same |
| **Pit stop pose (P03):** the pose the service needs (heading within 10 degrees of the lane, centred within 0.35 m across and 1.0 m along, below 0.8 m/s) leaves the kart's body inside the garage (0.5 m clear of its back wall, at most 0.5 m into the lane, inside the pocket's length), two karts at the along edges of neighbouring bays 1.0 m apart and the kart's centre 2.05 m from every pit wall | `tools/validation/pitlane.py` `pose_rules`; counter-cases in `tests/test_pitlane.py`; the machine's gate in `tests/pitstop.lua` |
| Waypoint ids and positions are the pinned ones (`tools/validation/nav_ids.json`) | same |
| No hole or wall on a line, both pit ends on the road | `tools/validation/track_contract.py` |
| Jumps, landings, route kickers | `tests/track_elements.lua` |
| Every way round credits every gate; recovery spots | `tests/lap_integrity.lua`, `recovery_zones.lua` |
| **No hidden teleport:** a game step moves a kart at most 1 m unless it announces a `recovery`; one contact pushes a kart by at most 0.3 m a step (`race/contact.lua`), also when a kart lands on another | `tests/step_guard.lua`, in `tracks.lua` and the five `*_pit.lua` |
| Only driving, belts and recovery write a kart position | `tests/test_nav_graph.py` |

All of it runs in `./tools/validate`.

## Protected waypoint ids

Hazards, zones, ramps, gates and the AI address the track by node number and by id. The pins hold, per track: the number and positions of the main nodes, gate
nodes, each shortcut (branch, rejoin, entry gate, points), ramp places, the pit lane, its markers and the respawns. Inserting, removing or moving a waypoint fails the
check. If the change is intended: `python3 tools/validation/nav_graph.py --pin`, and the commit says why.

## Twelve-kart test plan

For every change of a line, in this order:

| Step | Command | Covers |
|---|---|---|
| 1 | `./tools/validate` | the table above; twelve AI karts one lap per track, every shortcut driven to its end |
| 2 | `./tools/defold cut-probe --track <id>` (tracks with a route jump) | Bullet: takeoff, landing, fall and recovery |
| 3 | `./tools/defold pit-probe --track <id>` | Bullet: pit-in, service, pit-out |
| 4 | `tools/validation/track_elements_engine.py <engine> [route]` (under `xvfb-run`) | Bullet: every shortcut, clean, slow and at an angle |
| 5 | `python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua stress <id> 731 [N]` (`RIFF_QA_LUA='luajit -joff'` makes it about 10 times faster) | N AI drivers (default all twelve) ask for a stop in lap 1 and reach the lane together (analytic); P01 ran N = 1, 2, 6, 12 |
| 5b | `... pit_lane_probe.lua entry <id> 731 26` | one racer put at the mouth at 26 m/s with a request: its speed against the lane's cap at 0, 10, 20, 30, 37, 50 m |
| 5c | `... pit_lane_probe.lua bays <id> 731 [k]` | one racer drives to each of the twelve bays in turn (the earlier ones held by others): bay and slot id given, stop distance, one service, merge, pace against the cap, distance to the pit walls (at least the 1.30 m wall sensor) |
| 5d | `... pit_lane_probe.lua bays <id> 731 [k]` (same run) | P03: the pose at the halt in the bay's own frame (along, across, heading) against the window, the speed the service starts at, and what the kart does during it (moves, turns) |
| 5e | `... pit_service_probe.lua timeline <id> 731 [N]` for N = 1, 2, 6, 11 AI racers (plus the human kart: 12) | P04: the service as the events alone tell it - slot id on `tyres_fitted` / `pit_release`, the stop's record against the machine (stopped, service, fitted, released, merged), one slot never held by two visits at once, one `pit_stop_done` per merged served visit |
| 5f | `... pit_lane_probe.lua stress <id> 731 <N>` for N = 1, 2, 6, 12 | P05: every asking racer is served, no state outlasts its limit (the approach: stall limit 25 s, cap 120 s), bodies in the lane (racers closer than 1.7 m, AI recovery ticks) reported |
| 5g | `... pit_lane_probe.lua merge <id> 731` (and `blind`), `stress` V7 | P06: at the merge line a racer in `PIT_EXIT` yields to racing traffic arriving from `merge_ahead` 1.2 s before to `merge_guard` 2.0 s after it (hold at most `merge_hold_max`, looked for again until `merge_commit`); forecast to the lane end within +-0.8 s of reality in 25 injected cases, closest approach 8.3 m with the look and 3.9 m without; no racer in the lane is set down (V7); exit geometry in `pitlane.exit_rules` |
| 5h | `... pit_lane_probe.lua p07 <id> 731 <dry/wet/dark> <together/stagger/reentry> [N]` | P07: twelve askers (`slot_ai`), twelve different bays, every ask served and merged, V1-V7, slot id consistent with the events, replay hash identical on rerun; no recovery reverse in the lane (`kart.stuck` held in the approach), dock floor from `dock_hold` before the bay point; `dark` is a weather proxy (no night in the repository) |
| 5i | `python3 -m unittest tests.test_pit_collision`, `... pit_lane_probe.lua p07 <id> 731 dry together <N>` (`PL-P08` line) | P08: collision matrix of the five collections (kart masks `wall` only; road, lane and deck slabs are `ground`; crew and decor have no collider; one collider per authored box), bay zone closed towards the road, no prop box nearer than 1.0 m to the lane's centre line (ghost_colliders trims to it), respawns 1.15 m clear of every solid and facing along the lane. Probe counts contacts of racers in the lane with pit walls and prop boxes (informational, not a verdict): bay-01 corner and Iron Chorus apron props are touched with 12 racers (open) |
| 5j | `... long_race_probe.lua <warm_up..legendary_set> <id> <seed> 11 stable_clear damage` (5 x 5), `... pit_perf_probe.lua <id> 731 <0/1/6/12> [spikes]`, `lua tests/pit_bay_route.lua` | P09: 12 karts over the five race distances on the five tracks (25 races), the cost of `manager.step` per tick with 0/1/6/12 racers in the lane (CPU time of the reference Lua, not a frame time), bay routes built when the session is made, not at the first stop; the dock aim and the route keep clear of wall boxes and of the kart in the bay in front (`bay_path.DOCK_CLEAR`, `NEIGHBOUR_CLEAR`), `pit_lane_probe.lua p07 <id> 731 dry together 12 log` (PL-P08/PL-P08D/PL-P09O), `pit_lane_probe.lua merge <id> 731 slow` (measurement only) |
| 6 | A race on the changed track with a controller | feel, sight lines, traffic at the rejoin (not automated) |

Engine probes start a debug engine whose service listens on every interface: run them under `unshare -rn`.

## Known open findings

`tools/validation/track_contract_known.json` is **empty** since Sprint 6 C03-T13. It held the 0.32 m step at the Cathedral pit exit (the flat lane met the outer edge of the rising
deck of the nave straight); `track_geometry.pit_merge_ramps` now lays wedge slabs in front of that edge (see docs/worlds/cathedral-of-ash.md, "Pit lane pass"). The stone cheek beside the Iron Chorus
speaker ramp and the `pit_nose_2` landmark box beside the Cathedral lane were fixed earlier. A new finding belongs to its track package.
