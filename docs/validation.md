# Validation: `./tools/validate`

One command, three speeds. Nothing is skipped in the default run except the length of the AI field race (see "Track depth").

| Command | Use | Wall time (24-core dev machine) |
|---|---|---|
| `./tools/validate --quick` | everyday loop while editing | 39 s |
| `./tools/validate` | before a commit that touches gameplay, content or tools; what a release runs | 379 s (cold GLB cache) |
| `./tools/validate --deep` | after changing AI, physics, tyres, pit or race rules | not measured end to end; each track needs about 3.6 times the CPU time of the default |

Options: `--jobs N` (parallel workers; default `RIFF_VALIDATE_JOBS` or a third of the cores, at most 8; `1` runs everything one after another),
`--no-cache` (inspect every GLB again). `RIFF_QA_LUA='luajit -joff'` still selects the other Lua interpreter.

## What runs

1. **Content stage** (`tools/validation/validate.py`): track JSON and registry, licences and source hashes, audio manifest, Defold capacity gate,
   every processed GLB (`art_quality.inspect`), build freshness.
2. **Lua suite** (`tools/validation/lua_suite.py`, lists in `lua_modules.py`): one Lua state per test module, several modules at a time. The
   modules are independent (each passes on its own); the old gate concatenated them into two long chunks and ran them one after another.
3. **Python tests** (`tools/validation/run_unittests.py`): one process per `tests/test_*.py`, four at a time, alongside the stages above.

## Track geometry and navigation contract

Source of truth is `game/worlds/metal[/<id>]/track.json` (written from the layout spec `tools/asset_import/tracks/<id>.py`); `track.lua` and
`circuit.collection` are generated from it. There is no separate schema file: the rules are the code in `tools/validation/validate.py`,
`expanded.py`, `pitlane.py` and `track_contract.py`.

`track_contract.py` runs per registered track in the content stage (also with `--quick`): closed centre line, road width and shoulder, barrier
joints and holes in the raised road, and a walk of the racing line, every shortcut and the pit lane over the generated colliders (steps beyond
`ride_height` / `ground_snap`, walls closer than the kart `radius`, pit lane ends on the road). Existing findings are listed with their measured
value in `track_contract_known.json`; fix the data and remove the entry together. `python3 tools/validation/track_contract.py [track_id]` prints
the report. It is a static check: engine behaviour is still proven by `collision-probe`, `pit-probe`, `cut-probe` and `lap-probe`.

## What is faster and why nothing is lost

* **Parallel.** Lua modules, track checks, GLB inspection and Python test files run in process pools. The longest modules start first.
* **GLB cache.** An inspection result is stored under `build/validate-cache/assets/`, keyed by the sha256 of the GLB (and of the clips it is
  checked against), the check parameters and the sha256 of the checker code itself. An unchanged asset is only inspected again after the checker
  changed. Only passes are cached: a failing asset is re-checked on every run.
* **`tests/tracks.lua` is sharded.** It alone was 2903 s of simulation (five tracks, a 12-kart AI race and about a dozen bot laps each).
  `RIFF_TRACKS_ONLY=<track id>` runs one track; `lua_modules.TRACK_SHARDS` lists the shards plus `cups` (the championship configuration
  checks). The shards' assertion counts add up to exactly the old total. `tests/test_validate_suite.py` fails when a registered track has no shard.
* **Guards.** `tests/test_validate_suite.py` pins the module lists, the quick set and the shards.

## Track depth

The AI field race (all 12 karts, Legendary grid) was 79 % of a track's time (527 of 668 s on `cathedral_of_ash`). The default run lets the field
drive **one lap**: the whole grid still leaves, uses the road and gates, finishes and needs few recoveries. `--deep` runs the production length
(three laps on most tracks), as the gate did before. The bot laps (pace bands, route laps, recovery) are unchanged in both modes.

Cost grows with the number of tracks: a track is about 184 s of CPU in the default run (about 668 s with `--deep`). With many more tracks the
next levers are listed in "Scaling".

## Navigation contract

`tools/validation/nav_graph.py` (content stage, also with `--quick`) holds branches, rejoins, pit markers and the pinned waypoint ids; `tests/step_guard.lua` fails
the track and pit simulations on an unannounced move of a kart. Elements, rules and the twelve-kart test plan: [nav-contract](nav-contract.md).

## Grip contract

`tests/grip_contract.lua` reads, in the real race step on all five tracks, what grip reaches a kart; `tests/test_grip_contract.py` keeps the list of modules that
may write it. Rules, owners and the wet, cold and hot paths: [grip-contract](grip-contract.md).

## Hazard contract

`tests/hazard_contract.lua` holds every timed hazard of the five tracks to the same rules. It uses the game's own functions only
(`gimmicks.extent`/`collide`, `environment/life.lua`), so it is not a second hazard model.

* **Warning**: from the start of the telegraph until the hazard can first hurt, at least 1.0 s, shown by a lamp that lights or a shadow that grows.
  It must show without sound: the audio cues are an extra, because cooldowns drop some of them and pistons have none before the strike.
* **Active**: the time the hazard can hurt. **Cooldown**: the harmless rest until the next telegraph, at least 0.5 s.
* **Safe line**: each row (hazards less than 40 m apart) leaves at least 1.0 m of kart-centre positions that are never hit at any time.
* A hot grate (kind `grate`, Iron Chorus Hot Grates) is a surface and never a hit: its safe line is where `zones.grates` takes no grip or traction, at any time. A forge grate (kind `grate`, `cue` "forge", Sprint 6 I01-T12) is the same surface with a steering lock and a drag instead (`expanded.py`: grip, traction and charge 1, no lateral limit, steer .3-.7).
* A scaffold sweep (kind `sweep`, Iron Chorus Scaffold Sweeps) turns through a quarter circle: its safe line is tried at every metre along the arc, from the tip of the parked truss to the hub.
  The parked truss on the shoulder is a fixture (contact, never a hit). `expanded.py check_sweep` adds: telegraph >= 1 s, idle >= 0.5 s, angle 30-90 degrees, a creep that never reaches the asphalt,
  hub and parked truss on the shoulder with room for a kart at the wall, `reach`/`length` equal to the swept arc, at least 4.4 m of road free, a hit penalty.
* A stage fog field (kind `grate`, `cue` "fog", the Cathedral's Stage Fog, Sprint 6 C03-T10) is a surface like the other grates (`expanded.py`: grip .5-<1, traction .5-1, steering .8-1.25, lateral limit 5-12, top speed .8-1, live 0.6-2.0 s, telegraph at least 1.0 s, quiet at least 1.2 s). **Warning** is the 3-beat telegraph (2.62 s measured: the beacon is lit and the patch gathers), **active** the live window (1.57 s), **cooldown** the rest (5.53 s); the safe line (10.0 m for the Cathedral's two fields) is where `zones.grates` takes no grip. Both cues are required (`no lamp and shadow`); `tests/cathedral_fog.lua` proves the window with the real `zones.grates`.
* A pit lane that meets a rising road at a step above the kart limit gets a merge ramp (`track_geometry.pit_merge_ramps`, Sprint 6 C03-T13): wedge slabs at 7.5 % in front of the road or deck edge, part of `pit_road`, so collision, painted lane and the navigation contract agree. `tests/test_track_contract.py` keeps both halves: without a ramp the contract reports `step` on the pit line, with it none; `tests/test_cathedral_pitlane.py` pins the twelve slots, the gable end module and the ramp geometry. `track_contract_known.json` is empty.
* A stone drips field (kind `grate`, `cue` "drips", the Cathedral's Stone Drips, Sprint 6 C03-T12) is the same surface with the same validator ranges and a different profile: a slick (grip .62, traction .72, no drag) on the INSIDE of the last bend. Warning 2.62 s (beacon lit, rings gather), active 1.57 s (the flagstones stand 2 cm over the deck), cooldown 3.91 s; safe line 14.5 m. The hazard is silent (`ambience.lua`, `world_mix.py`, `content.py` and `tests/audio_hazard_cues.lua` skip `cue` "drips" like "fog"); `tests/cathedral_drips.lua` proves the window, the hardware and the four-family combination (H1-H4 live at the same moment while no two share a stretch of road), `tests/test_stone_drips.py` the data, placement and registration.
* The Icefall Signals (kind `grate`, `cue` "icefall", Frostfire Run's H3, Sprint 6 F05-T11) are the one grate that hits: `expanded.py` `check_icefall` asks for `brittle` (the first kart smashes the ice), a `penalty` of .3-.8, no push, no carry and no surface change; a practice zone (`verge`) must stay on the shoulder, half a kart radius away from the asphalt. **Warning** is the 4-beat telegraph (1.71 s: the crack grows a quarter a beat, ring, beacon, creak), **active** 1.22 s, **cooldown** 3.07 s; safe line: at least 14 m of the road, always. `tests/test_icefall_signals.py` shows the refusals, `tests/frostfire_icefall.lua` that no kart meets both real zones.
* The Cinder Drifts (kind `grate`, `cue` "cinder", Frostfire Run's H4, Sprint 6 F05-T12) are ash that changes the hold of the road: `expanded.py` `check_cinder` asks for the outside of a real bend, a lateral limit and a `charge` above 1, no drag, no lost traction and no steering tax, a warning that stays on the shoulder, at least 12 m of road always free, and 50 m between a jump's merge and the field. **Warning** is the 4-beat telegraph (1.71 s: ash on the shoulder, beacon, gust), **active** 1.68 s, **cooldown** 1.08 s plus the strike and the thinning out; safe line: the middle and the inside, 12.75 m, always. `tests/test_cinder_drifts.py` shows the refusals and that the painted bed lies on the asphalt, `tests/frostfire_cinder.lua` the free way through H1 to H4.
* The Ice Bridge Winds (kind `grate`, `cue` "icewind", Frostfire Run's H2, Sprint 6 F05-T10) are a wind on a route: `expanded.py` `check_icewind` asks for its own frame, `carry` 1-6 m/s, grip at least .6, traction at least .7, no steering, drag, lateral limit or drift tax, at least 4 m of the deck calm on the side away from the open edge, 10 m to the next turn of the deck and none of it on the main road. **Warning** is the 4-beat telegraph (1.71 s: kerb and arrows pulse, streamers lift, snow creeps), **active** 2.0 s with build-up and fade, **cooldown** 2.29 s; safe line: the right half of the deck, always, and the Low Road. `tests/test_bridge_winds.py` shows the refusals.
* The organ shutters (kind `gate`, `cue` "organ", the Cathedral's H3, Sprint 6 C03-T11) are two solid `gate` leaves that close on one node from both sides and keep one corridor open: the validator's own rule is that the pair may close together only if at least 4.4 m of road stay free (the Cathedral's: 10.5 m; `tests/test_organ_shutters.py` shows the refusal at `reach` 11). **Warning** is the 3-beat telegraph (2.55 s measured: the beacons are lit and the pipes creep 1.5 m over the shoulder, nothing is solid before the leaf has travelled 1.65 m, `creep / reach + .02` of the slide), **active** the closing, closed and opening time (3.53 s), **cooldown** the rest (6.90 s); the safe line is 8.8 m of kart-centre positions (lateral -4.3..4.3). `cue` "organ" only marks the pair as silent (`ambience.lua`, `world_mix.py`, `content.py`, `tests/audio_hazard_cues.lua`). `tests/cathedral_shutters.lua` proves the real contact window and that the picture is where the solid is.
* A swinging bell (a free `swing`, no telegraph; the Cathedral's Bell Pendulum, Sprint 6 C03-T09) is a rhythm, not a one-off: the moving bell is its first warning, and it carries a beacon and a footprint patch on top.
  **Warning** is the `lead` (at least 0.35 s, the Cathedral's is half a beat, 0.405 s) before the bell hangs low enough to hit: the beacon is lit from then on and the patch under the bell has grown to the footprint (the reach of the bell plus the radius of a kart).
  **Active** is the low pass (about 0.56 s), **cooldown** the rest of the pause between two passes (at least 0.5 s with the lead taken off: 0.66 s). Both cues are required (`no lamp and shadow`), and so is `lead`.
  The visible bell must hang where the hazard puts it: `tests/hazard_orientation.lua` turns the model with the real scene module and real quaternions and compares it with `gimmicks.swing_state` for every swinging hazard of the five tracks
  (a positive angle moves the head forward; a model that faces forward needs `sign` -1). A held hammer (a `swing` with a `telegraph`, Iron Chorus Resonance Hammers) keeps the full contract: lamp, at least 1 s of warning, cooldown.
* **Music**: lamps, shadows and movement are the same in any musical state, and a lit lamp stays four times brighter than a dark one ([av-contract](av-contract.md)).

A broken rule is reported as `track/hazard:rule`. Open gaps are listed in `KNOWN` in the test and must be removed once fixed.
Hazards are checked in Lua geometry; they have no Bullet collision object. At run time a hit emits `hazard_hit` once per contact.

## Spectator contract

`tools/validation/crowd_contract.py` keeps every crowd block and stand, with the surface of its real model, out of the road up to the barrier line, the
shortcut routes and the pit lane, and holds each track to the triangle budgets of [crowd-lod](crowd-lod.md). Run it alone to see all five tracks.

## Ice announcement

`tests/test_ice_signs.py` requires a warning sign on both sides of the road, 25 to 70 m before every ice zone of every track. The whole standard for warnings,
flashing and the low-poly look is in [visibility](visibility.md).

## `--quick` is not a release gate

It skips what takes 30 s or more per module (`lua_modules.SLOW`: the track simulations and a few soak tests), the GLB pass and the two long Python
test files (`QUICK_SKIP` in `run_unittests.py`). It says so in its last lines and ends with `VALIDATION PASS (QUICK, not a release gate)`.

## Releases validate once per tree

`tools/release/build.py` always runs the full gate (never `--quick`) and records `build/validation-stamp.json` after a pass. The key is the
sha256 over the path and content of every tracked or untracked, not ignored file of the tree. A second invocation for another platform of the same
tree (Linux, then Windows) reuses the stamp and copies the log of the passing run into its `reports/validation.log` with a
`VALIDATION REUSED` header. Any changed file changes the key. `--revalidate` forces a new run.

## Scaling

* Raise `--jobs` on a bigger machine (the default stops at 8).
* Per track the remaining cost is the bot laps (about 13 s per lap): the clean, expert and novice runs and one run per route. A stricter smoke
  tier could drop the novice/expert band checks for tracks that did not change.
* A per-shard result cache keyed by the hash of `game/` and the track's data would make adding a track cost one shard; any change to shared game
  code correctly invalidates every shard.

## Measured

2026-11-12, 24-core Radeon 890M dev machine, 8 workers, cold GLB cache:

| Run | Result | Wall time |
|---|---|---|
| `./tools/validate` | `VALIDATION PASS`; 112 Lua jobs (2547 s of CPU time), 1380 GLBs inspected (31 s), 394 Python tests (99 s) | 379 s |
| `./tools/validate --quick` | `VALIDATION PASS (QUICK ...)`; 90 Lua jobs (30 s), 343 Python tests (39 s) | 39 s |

The old serial gate was not re-timed end to end. Its 106 Lua modules sum to 4612 s when run in isolation (2903 s of that `tests/tracks.lua`),
and the Python tests alone took 249 s. The PASS lines of the serial and of the parallel full run were compared: the same lines appear except
`TRACKS PASS` (one line of 2163 assertions before, six shard lines of 425+427+432+434+434+11 = 2163 now) and the lines Python tests print from
the Lua subprocesses they start, which the new runner shows only when a test fails. 380 Python tests plus the 14 new ones are 394, all OK.
