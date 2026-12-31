# Riff Racers handoff

## New drivers and karts (2026-12-30)

Read [forma-racers.md](forma-racers.md): all twelve drivers and karts were replaced by the approved models of the Forma package, slot 2 is Daniel Stormforge on the Iron Valkyrie now. Every driver plays the
same 25 clips, faces move with morph weights, the kart plays the clip of its driver. Physics, AI and rules are unchanged. Safe tasks: re-running the importer, a `short_name`, reaction numbers in
`reactions.json`. Needs judgment: the clip rules in `driver_motion.lua` and a change of the clip contract.

## Pack pace, drifting and the Remix (2026-10-20)

Read [ai-pressure.md](ai-pressure.md) sections 7 and 8. The owner chose rubber banding ("ja bitte") after section 6 showed that a fixed-pace field cannot finish within 1–2 s, so **`rubber_band` (0..1, 1.0 on every row) is now the strength of pack pace** (`ai/pace.lua`, driven from `ai/driver.lua`; two published fields in `main/runtime.lua`): a driver more than 0.4 s behind the kart in front *chases* (execution, line precision, shortcut and jump competence, reaction time, slip rate move toward a flawless driver of the same kart, never beyond), the head of the race *lifts* its throttle target by up to 12 % when the pack behind it is far away. Data: `pace_*` and `drift_take_floor`, `drift_follow_gap`, `boost_gate`, `boost_follow_gap`, `boost_latency` in `ai.json`, `rubber_band` per row in `difficulties.json`. Tests: `tests/ai_calibration.lua` (pack pace: metres, sensing, chase, lift, the bound), `tests/race_polish.lua` (the module writes no kart field, only `quality.lua` reads the data row), `tools/validation/foundation.py` (strength inside [0,1]). **Still true: no kart is faster than another, nothing is written to a kart, no AI module mentions the human player; every new switch has a neutral value that reproduces the previous race bit for bit (five full races, with and without the reference driver).** Measured on more than 1,000 analytic races and 25 native races (section 11 of ai-pressure.md).

**Round 4 (the owner's answers, same day):** contacts on the upper rows accepted, Warm-Up livelier (`ai_aggression_modifier` 0.75, `risk_tolerance` 0.5), **Legendary harder** (`pace_lift` 0.5 on that row, execution `t` 0.6: a player 1.5 % behind the reference wins 5 % instead of 20 %), Headliner's execution a half notch up to compensate for the competence changes, and **shortcuts and jumps used more on every difficulty** (competence and risk rows up, `route_entry_ahead/behind` 8/0 m; the two Warm-Up route design tests were rewritten). Details: ai-pressure.md sections 7.6 and 8.1; `tests/ai_race.lua` has `diff:LEVEL.KEY=VALUE` for row experiments.

**Open decisions for the owner:** (1) *The tail of the finish*: the mean margin is 1.2–2.2 s, but with a player 1.5 % behind the reference 6 in 10 Warm-Up races, 4 in 10 Opening Act races and 25–35 % of the others end more than 2 s apart because the gap opens in the first lap and a chase can win back only about 2 s a lap; a shorter tail would need a tamer first lap or a pace above a flawless driver's (section 10). (2) *(moot: the Garage was removed on 2026-10-23)* (3) Jumps on Warm-Up are still 0.4 a lap against the reference's 0.9 (slower entry speed, 15 % misjudged launches); the bold ramp variant (`jump skill × risk × 0.45` in `ai/special.lua`) was not touched. Safe Qwen tasks: tuning the numbers named above with `ai_feel.py` before/after tables. Needs Codex: what a chase moves, who lifts, and anything that touches the "no kart is faster, nothing is written to a kart" rule.

## AI pressure, position battles and equal karts (2026-10-19)

Read [ai-pressure.md](ai-pressure.md) first (what was measured, what changed, results, why 1–2 s finishes are out of reach, limits, playtest list). **The AI is harder on every difficulty, sits closer behind, fights longer, makes usable errors under pressure, and no longer drives on rails; all karts are identical.** Data: the ladder in `difficulties.json`, `pass_cooldown` 1.8 s / `defend_cooldown` 3.2 s, the `pressure_*`, `impatience_*`, `weave*`, `squeeze*` and `attack_boost_*` keys in `ai.json`, `contest*` in `rivalry.json`, and **every kart's handling factors = 1.00 in `racers.json`** (owner decision; `tests/racers.lua` enforces it; the Garage bars read 1.00x). Code: `ai/traffic.lua` (pressure sensing, impatience, shaded line, closing the door), `ai/mistakes.lua` (pressure makes slips more frequent, bigger and wider), `ai/revenge.lua` (hazard pressure without a grudge), `ai/driver.lua` (Remix in the attack). **No physical bonus, still no mention of the human player (the no-catch-up rule was lifted the next day: see the section above); every new switch has a neutral value that reproduces the previous race bit for bit (checked on three full races).** Measured on about 900 analytic races (a mistake-free ghost, AI only, ablations) and 25 native full-distance races (25 of 25 finished, 0 script errors, 1 recovery); `tools/validation/ai_feel.py` and the `ghost_feel`/`squeezes` telemetry in `tests/ai_race.lua` are the measuring tools. The temporary media-capture helpers (`capture_director.lua`, two lines in `bootstrap.script`) are removed; the captured media stays under `~/Downloads/Riff Racers/devlog-race-action/` (the raw `_work` masters are about 13 GB). **No human has played it.**

**Open decisions for the owner:** (1) *Winner within 1–2 s of the runner-up* could not be reached with a fixed-pace field (measured, section 6): **resolved on 20 October, the owner chose rubber banding; see the section above.** (2) The Garage still shows four stat bars that read 1.00x for every kart; replace or hide them? (3) A tidy player in the pack is now fought hard (Headliner wins 70 → 33 % at 1.5 % behind); for a 3 % player Headliner and Legendary are about as hard as after the first round. If the easy tiers feel like bullying, lower `squeeze_per_race` or `impatience_gain` (section 7). Safe Qwen tasks: tuning numbers in `ai.json` / `difficulties.json` with `ai_feel.py` before/after tables. Needs Codex: any change to who slips or when (`ai/mistakes.lua`), the pressure sensing, door-closing, or the "all karts equal / no catch-up" rules.

## Dynamic rivalry and revenge (2026-10-18)

Read [rivalry.md](rivalry.md) first (design, rules, measurements, limits, playtest list). **Racers remember incidents inside the current race and race the offender a little differently**, between every pair of racers, AI against AI as well as against a person. `race/incidents.lua` folds contact callbacks into one episode per kart pair, `race/blame.lua` blames conservatively (a held line, a mutual convergence or a pile-up blames nobody), `ai/rivalry.lua` keeps a directed, bounded, decaying memory and `ai/revenge.lua` expresses it through the *existing* attack and defence decisions in twelve retaliation styles (one per driver). **Never a steering command, a push or a chase**; ignored on routes, jumps, ramps, in the air and in recovery; intensity (not personality) scales with the difficulty. **Tuning lives in `foundation/rivalry.json` and the four new traits of `personalities.json`.** Hazard-side pressure is rare (Legendary 1, Encore 0.5, Headliner 0.15, never below) and avoidable by construction; **every AI kart now also waits for a hazard it cannot leave in time** (`nav.hazard_gate`): hazard strikes of the field 4.2 -> 1.6 per race, pace unchanged. With rivalry and the hazard rule switched off (`rv:enabled=0`, `set:hazard_wait_time=0`) the analytic harness reproduces the previous commit's races field for field. **No human has played it**: see the playtest list in rivalry.md. Development: `./tools/defold run --boot race --rival jax_monroe:mika_blaze:80`, `tests/ai_race.lua` options `preset=`, `rv:`, `report`, Automation Bridge state `riff_racers.rivalry`. New tests `tests/rivalry.lua`, `tests/revenge.lua` (in `./tools/validate`).

**Second round (same day):** a clearly blamed, costly incident can make a strong grudge alone (per-incident cap 70, `severe` 30, escalation window 150 s, an existing feud stays warm on unclear contacts); cut-in blame threshold 1.5 m, calibrated on labelled synthetic families in `tests/rivalry.lua`; the hazard-side line also works inside a committed pass. **Measured and rejected, removed:** a longer wait after a failed attack and higher attack odds with a Remix ready (neither moves the order: the opening lap decides the race, lap-1 rank vs final position correlation 0.69). Hazard-side pressure is almost unreachable against an AI rival (0 in 973 races; the AI leaves a hazard's closing side early), see rivalry.md 13.4 and 13.10. Encore needed no change (pooled 60 races: 50 % wins at 1.4 %).

## Automation Bridge (2026-10-18)

Read [automation-bridge.md](automation-bridge.md). Installed as an **opt-in debug engine**: `./tools/defold build --bridge` / `run --bridge` / `automation-smoke` (build/bridge). The dependency lives only in `tools/automation-bridge.settings` (a `bob --settings` overlay applied by `tools/defold_build.py` when `bridge=True`); `game.project` and every release, bundle, web or ordinary debug build stay free of it (`tests/test_automation_bridge.py`). The project's Lua channel is `game/main/automation.lua` (names `riff_racers.*`, read-only, parameterless, no Lua evaluation; `tests/automation_bridge.lua`). **The engine service listens on all interfaces**: never leave a bridge engine running on an untrusted network; probes run in `unshare -rn`. The extension's repository has **no licence**: do not ship it. Safe Qwen tasks: new read-only states/commands in `automation.lua` with a test. Needs Codex / Claude: anything that touches the overlay, the build helper or exposes a write.

## Competitive calibration pass (2026-10-17/18)

Read [competitive-calibration.md](competitive-calibration.md) first (finding, mechanisms, ladder, tools, limits, playtest list). **Why the AI lost 10-15 s:** it was top-speed bound and left speed above the top speed on the table: it drifted only on authored `drift` nodes (Machine Reign and Frostfire Run have none), never while boosting, and took 40-70 % of the valuable shortcuts. Fixed in `ai/path.lua` (`ai_path[i].drift/run`), `ai/driver.lua`, `ai/special.lua`; tuning in `ai.json` (`drift_*`, `route_safe_floor`, `launch_fault`, `fault_cost`, `boost_*`) and the difficulty rows (`drift_execution`, `corner_execution`, `braking_execution`, `line_accuracy`). **Six new personality traits** (composure, patience, grit, closer, stubborn, boost_sense; add one only with `tools/validation/foundation.py` and the doc). **AI karts perform like the starter kart** (`definitions.performance_kart`, `runtime.new`): do not give the AI real kart performance again without reading section 5 (the field split into classes). **Measure with** `tools/validation/ai_matrix.py` (races, ghost, handicaps), `tests/pace_lab.lua` (one cause at a time) and `tools/validation/human_vs_ai.py` on a `./tools/defold run --boot race --record-pace` log (note: `racing.benchmark=1` is the older *render* benchmark; the pace recorder is `racing.record_pace=1`); never edit `game/` or `tests/` while an older `ai_matrix` run is going without the snapshot (it copies the tree). **Stone ramps:** `ai/special.lua` (commitment, `ramp_late_margin`) was tuned natively on Frostfire Run and Machine Reign; the analytic harness has no cheeks, so any change there needs `tools/validation/race_polish.py` full-distance races (count `RIFF_WALL_HIT ... rampbody`). **Legendary** execution is 0.85 / 0.85 / 0.82 / 0.84 (eased from 0.88 once; see the ladder tables). **Open decisions for Daniel:** which kart you race Legendary on (a human on Road Howler or Ironclad is 2-2.5 % faster than the field's reference kart: rebalance `racers.json` karts or accept), your own H from a recorded race (the ladder is centred on a player about 1.5-3 % behind the reference), the Automation Bridge (native extension: needs `game.project` and a custom engine rebuild, not installed). Safe Qwen tasks: ladder values within +-0.05 after a recorded race, doc updates. Needs Codex / Claude: anything in `ai/*.lua`, the trait semantics, `definitions.profile`, the recorder.

## Reference-based 3D production (2026-10-17)

Read [3d-asset-pipeline.md](3d-asset-pipeline.md) and load
[`riff-racers-3d`](../.claude/skills/riff-racers-3d/SKILL.md) before new 3D work.
The project skill governs `blender-director` and the installed Blender specialists.
Claude models directly in the existing live Blender MCP from the owner's reference
art: Front/Side/Back govern geometry and proportions; 3/4/Hero validate visual
identity and style through repeated comparison and correction. Target Defold 1.14.2.
Do not use Local 3D Forge or TripoSR unless the owner explicitly requests them again.
The integration itself authorizes no driver, kart, environment or track rework.

## Official driver roster (2026-10-17)

Read [roster.md](roster.md) first. **The field is exactly twelve drivers with permanent ids** (`mika_blaze`, `kira_pulse`, `tex_rivers`, `nia_solara`, `rhythm_kaur`, `zoe_volt`, `jax_monroe`, `luca_moretti`, `leo_cruz`, `sage_chen`, `valen_koa`, `imani_reed`; slots 01-12), defined once in `game/content/racers.json` `drivers` (identity only: id, `roster_index`, `display_name`, `available`, optional `driver_asset` / `kart_asset` / `portrait_asset`). Figures live in `driver_assets`; a driver without its own figure shows a placeholder from `placeholders.driver_assets`, so missing final art never crashes a race. **Identity is the id, never the array position.** A race fields every driver at most once and the player's driver leaves the AI pool (`roster.lua`). AI profiles are `personalities.json[id]`, one flat profile per driver: the twelve calibrated profiles of the race-polish passes, assigned slot by slot as **inherited calibration, not character design** (with the default player, the karts, grid slots, tuning and AI parameters of the field are identical to the old field; only the figures of slots 1 and 7 swapped). Safe Qwen tasks: display strings, `available`, wiring a finished `driver_asset` / `kart_asset`, docs. Needs Codex / Claude: new identity fields (extend the validator list and roster.md together), changing the AI profile mapping or the kart pairing, anything that changes who is on the grid. **Stone ramps:** `ai/special.lua` (commitment, `ramp_late_margin`) was tuned natively on Frostfire Run and Machine Reign; the analytic harness has no cheeks, so any change there needs `tools/validation/race_polish.py` full-distance races (count `RIFF_WALL_HIT ... rampbody`). **Legendary** execution is 0.85 / 0.85 / 0.82 / 0.84 (eased from 0.88 once; see the ladder tables). **Open decisions for Daniel:** which official driver the `driver_01` figure belongs to (it is only a placeholder figure now, assigned to nobody), and the real AI profiles per driver. Do not re-introduce `personality_variant` or per-role copies of a driver.

## Driver 01 (2026-10-17)

> Superseded in part by the official roster above: `driver_01` is no longer a roster id or a grid slot. It remains a `driver_assets` entry (model, 18 clips) in the placeholder pool; Mika Blaze is slot 01.

Read [driver-01.md](driver-01.md) first (decisions, rig, clip table, runtime thresholds, evidence, known deviations, the recipe for drivers 02-12). **`driver_01` is a new roster id that owns the first grid slot**; Mika Blaze stays a defined driver (second race slot). Its display name is the placeholder "Driver 01" (the sheet says "Nova", which collides with Nova Pulse): one string in `racers.json`. Its AI personality is an exact copy of Mika's so the calibrated field is unchanged. **Optional clips are data-driven**: `motion_clips` in `racers.json` enables `left_hard`, `right_hard`, `spin`, `recover` (and `start`, `boost`, `airborne`, `land`) per driver; `driver_motion.lua` stays pure logic and drivers without a mapping behave exactly as before. Built in the live Blender session (never a script file), from Mika's topology and shared cockpit pose; the seated base pose and the foot / hand targets live on `RIG_driver01` as custom properties. **Do not rename shared bones; add hair or accessory chains instead** (73 bones, single root, one `Surface` material, four influences). Safe Qwen tasks: display name, accent, personality values, the thresholds at the top of `driver_motion.lua` (run `tests/driver_motion.lua`). Needs Codex / Claude: skeleton, skinned shader or clip contract changes, a BVH contact sweep of every clip against every kart, GPU measurement with twelve drivers. **Mesh-only changes (face, hair, clothes, accessories) need only a re-export of `driver-01.glb`**: as long as the rig, the rest pose and the bone names stay as they are, the 18 clip GLBs stay valid (the 2026-10-17 likeness passes did exactly that, twice; see the second- and third-pass sections of driver-01.md). `racing.showcase=13` / `14` are face close-up review views (straight / 3/4) for likeness work. **Likeness work starts from the blueprint, not from memory**: the sheet is mapped onto locked planes in the disabled collection `REF_KIRA` of the master (with 30 landmark empties and fixed cameras `CAM_FRONT/SIDE/PROF/3Q`); build, overlay on the sheet crop, correct, and only then export (fourth-pass section of driver-01.md).

## Dynamic Weather 3.0 atmosphere (2026-11-06)

Read [weather-3.0.md](weather-3.0.md) for fog, wind, track zones, shader contracts
and measured acceptance. Atmosphere extends the existing weather manager on RNG
stream 4; precipitation/thaw retain streams 1–3 and all previous probabilities.
Fog uses shared elapsed race seconds, never individual driver progress. Keep it
out of grip, AI speed and surface accumulation. Profile tuning lives in the same
weather JSON; local zones must pass `atmosphere_content.py` against jumps,
landings, hazards, shortcuts and the grid. There are two authored zones per demo.
`atmosphere_evidence.py`, `atmosphere_performance.py` and `atmosphere_races.py`
retain the real-engine QA paths. Use Encore for nine laps and Legendary Set for
eleven; verify the native log's actual distance. Capture launchers request a
dynamic engine service port because TinyContext occupies localhost:8001 here.
No external fog library, new fullscreen pass or Blender asset was needed.

## Dynamic weather, wet racing and snow (2026-10-16, Weather 2.0 on 2026-10-18)

Read [weather.md](weather.md) first (the diagnosis of the dry races, architecture, climates, RNG decision, AI response, GPU visuals, audio, developer tools, tests, measurements, limits). **Tuning lives in `game/content/foundation/weather.json`** (`states`, `ladders`, `scenarios`, `profiles` with `targets`, `surface`, `grip`, `ai`, `visual`, `puddles`, `shelter`, `puddle`, `records`); regenerate the Lua with `./tools/assets data`, then `./tools/validate` (it checks the data: `tools/validation/weather_content.py`, and the climates: `weather_distribution.py`, `tests/test_weather_distribution.py`). **Measure the starting distribution after every profile change** with `python3 tools/validation/weather_distribution.py` (400 seeds per track through the game's own path; writes `docs/reports/weather-distribution.csv/.md`), the fields with `weather_matrix.py` (analytic, paired with a dry baseline) and confirm natively with `weather_probe.py`; look at it with `tools/render_audit/weather_evidence.py` (the brief's twelve weather states from the real camera, `--label before/after` and `--pair` for side-by-side sheets), `weather_shots.py`, `capture.py --config racing.weather_state=heavy_rain` and the F1 overlay (`racing.debug=1`; Home cycles the force presets, F10 / F11 / F12 / Insert step them). **Rules that must hold**: a dry road leaves every kart and every AI term untouched to the bit (`tests/weather_gameplay.lua`, `weather_ai.lua`, `weather_dry_identity.lua`), the AI gets no grip bonus and its code never writes to a kart, the weather seed and stream touch no other random stream (`tests/weather_isolation.lua`), automated runs stay dry unless they ask for weather, no per-frame allocation (`tests/weather_perf.lua`, `weather_gpu.lua`), a puddle costs every kart the same grip. **The visuals are on the GPU**: rain, snow, spray, powder, splashes and tyre marks are vertex-program animations of static quad meshes (`tools/asset_import/weather_volumes.py` builds them; `game/render/weather_fx.lua`, `weather_spray.lua`, `weather_marks.lua`, `marks_pass.lua`, `wx_*.vp/.fp`), the wet / puddle / snow terms live in `lowpoly.fp`; the old emitter rain only remains for a track's own always-on weather and `spray.lua` and its particlefx are gone. A new track needs a `profiles.<id>` entry (and optionally `puddles` from `puddle_plan.py` and `shelter` boxes) and the `wx_*` components in its race collection (`presentation_assets.py` writes them). **A drift is a speed gain in this game**: the first AI response let wet weather open more drift opportunities and one driver went from last to first by 19 s, so wet weather only *narrows* the drift band of cautious drivers (`ai.drift.less`) and gives the drift-minded a sliver (`ai.drift.more`). **Blender**: the Frostfire snowdrift layer (`ff-snowdrift-*.glb`, visual only, no collider) was modelled in the live session and is placed by `snowdrift_plan.py`; `tests/test_frostfire_snowdrifts.py` keeps every vertex out of reach of a kart; the editable master is `assets/blender/metal/ff-snowdrift-kit.blend` (20 separate drifts, the export recipe in the kit collection's `readme` property; re-export reproduces the shipped GLBs to 0.07 mm, weather.md section 11). **Snow comes in three kinds** (loose, packed by traffic over time, slush from a thaw; `surface.lua`, `gameplay.lua`, `grip.packed` / `grip.slush` / `grip.wet_snow`, the thaw in `scenarios.*.thaw`, tested in `tests/weather_snow_kinds.lua`); the thaw has its own random stream, so a scenario's keyframes never depend on it. **The AI steers round puddles** only on the tracks where `ai.puddle.tracks` says so (Iron Chorus, Razorline; measured with `tests/weather_puddle_report.lua` and the per-pass A/B in weather.md section 14): a new track starts switched off, measure it before switching it on. A cloudy sky now reads as overcast (`visual.sky_dim` / `sky_grey` / `overcast_desaturate`). **Aquaplaning** (`puddle.hydro`, `puddles.apply`, `k.yaw_kick`) and the **cornering limit** (`k.lat_limit`, `grip.cornering`) are physics in `controller.lua`: change them only with `tests/weather_hydro.lua`, `weather_gameplay.lua` and a native wet race (`weather_probe.py`: wall contacts and `RIFF_HYDRO` events; `racing.aquaplaning=0` / `racing.lat_cap=0` are the A/B switches: the first kick put 21-24 contacts into a Thunderforge storm). **Weather skill** (`rain_skill` / `snow_skill`, `ai.skill`): decisions only; measure with one driver alone, dry and wet, against the field, never with a field race (an sd of 2 % between races); `tests/weather_ai.lua` pins the roster. The AI's puddle decision is on for all four rain tracks, a new track is measured first. `tests/weather_handling_report.lua` prints what every surface does to a kart. Safe Qwen tasks: profile weights and scenario values (then re-measure), `visual` tuning, puddle thresholds, quality-tier numbers, doc and evidence updates, a profile for a new track. Needs Codex / Claude: `response.lua`, the shader terms in `lowpoly.fp` and the `wx_*` programs, the marks pass in `racing.render_script`, anything that changes `controller.lua`, the records guard (`manager.clean`, `best_lap_counts`), new Blender scenery near a road (it must stay out of reach of a kart).

## Final race polish, second pass (2026-10-16)

Read [final-race-polish-2.md](final-race-polish-2.md) first (findings, changes, per-driver and per-difficulty tables, limits, playtest list) and the "Second race-polish pass" section of [ai-difficulty.md](ai-difficulty.md). **Tuning lives in `game/content/foundation/ai.json` (`kart_speed_share`, `route_*`, `launch_*`, `severe_*`, `final_*`, `ramp_*`, `corridor_kink_*`), `personalities.json` and the kart pairing in `racers.json` `race_entries`; regenerate the Lua with `./tools/assets data`.** Do not re-pair karts by hand: the pairing came from `tests/race_pace_report.lua solo` over every profile and kart. Measure with `tests/competitive_report.lua` (analytic, fast) and confirm with `tools/validation/race_polish.py` (native, real Bullet) on an archived build; `tools/validation/race_balance.py` turns the logs into tables. The analytic harness cannot see crate or ramp-body collisions, so contact work must be verified natively (`RIFF_CONTACT_MAP`, `RIFF_WALL_HIT`). **Stone ramps:** `ai/special.lua` (commitment, `ramp_late_margin`) was tuned natively on Frostfire Run and Machine Reign; the analytic harness has no cheeks, so any change there needs `tools/validation/race_polish.py` full-distance races (count `RIFF_WALL_HIT ... rampbody`). **Legendary** execution is 0.85 / 0.85 / 0.82 / 0.84 (eased from 0.88 once; see the ladder tables). **Open decisions for Daniel:** how much of a fast kart's top speed the AI may use (`kart_speed_share`, 0 today: the benchmark driver wins every Legendary race on Road Howler and none on the neutral Riff Runner; at 0.5 the fast kart tiers decide 46 of 50 AI-only races, so it is a real trade-off, see sections 11 and 13a), whether six characters in twelve profiles is acceptable, and the remaining Cathedral outside-pass wall hits at node 125. Dropped experiments (do not repeat without a new idea): share 0.5, a pass reachability filter, a 3/3/3/3 pairing, a pass-corner margin. Kart Condition, serviced pit stops and AI pit strategy still do not exist.

## Frostfire Run rescue pass (2026-10-15)

Read [frostfire-rescue-pass.md](frostfire-rescue-pass.md) and [worlds/frostfire-run.md](worlds/frostfire-run.md) first. **Run `collision_audit.py` (it now ends with `route_intruders`), `collision-probe` and `foundation-smoke --difficulties legendary_set --laps 3` after every route, lane, landmark or AI change; run `lap-probe --profiles expert,route:high_road,route:hellfire_leap,route:glacier_cut` after anything that moves a route's first points** (the legacy bot drops a route that is farther from its polyline than the mouth is wide plus the lane's offset, `game/core/ai/driver.lua`). The lane of a route is the side of the *outside* of the bend it cuts off (`frostfire_run_cuts.py`: +8 / -8 / -7); the High Road's flush rows take the height of the road under them (`road_height`). Safe Qwen tasks: prop placement through `Placer`, life entries, doc and evidence updates, new kit modules with the README table. Needs Codex / Claude: anything in `frostfire_run_cuts.py` (the lane sign, the profile rows), `collision_audit.py`, `circuit_masonry.py` (`deck_lift`, `deck_nosing`), `driver.lua`, the pit lane numbers and the model budget of the race collection (256; Frostfire uses 250). The other four tracks' manifests were rebaked after the shared builder edit; their GLBs are unchanged. **`collision_probe.py --abuse`** adds side launches and barrier-from-outside trials for every track (run it with the normal probe, `COLLISION_KINDS=launch,wallout` runs them alone). **The two pockets that the Thunderforge integration pass found on Razorline Riot (2) and the Cathedral Circuit (3) are fixed (2026-10-15 night): `iron_chorus_dress.seal_mouths` takes `kinds` and `connectors` (Razorline asks for bridge routes and the connectors), `cathedral_dress.seal_mouths` is new; every track passes the end trials and the abuse trials.** **The Frostfire pit lane lay under the world's ground plates and a peak (props are placed by their centre): `collision_audit.pit_intruders` now guards it, `racing.review_pit=<metres>` puts the kart in the lane for captures.** `collision_audit.py <track>` also lists `route_intruders` for the other tracks as information (Cathedral 5, Thunderforge 8, Razorline 6, Iron Chorus 3: most are gates and trusses that stand astride their route on purpose, `speaker-tower-giant-b` in the Iron Chorus Amp Cut and `tf-forge-wall-a` in the Furnace Cut are worth a look).

## Thunderforge integration pass (2026-10-14)

Read [thunderforge-integration-pass.md](thunderforge-integration-pass.md) and section 9 of [handover-track-4.md](handover-track-4.md) first. The track was audited a second time and held up (static audit 0 / 0 / 0, every probe on the old numbers); its new destructive `--boost` variant of `collision_probe.py` found one real hole, **the pocket beside every shortcut mouth and merge (a kart fell off the Furnace Cut's mouth)**, closed now by 17 seals and 13 connectors (`track_mouths.py`, `machine_reign_dress_cuts.seal_mouths`; measured with the same trials on the other tracks: Iron Chorus passes (it seals its openings), **Frostfire Run falls off its road at 11 of 24 openings**, Cathedral 5 of 18 and Razorline 2 of 12 end 0.1-0.4 m beyond the barrier: fix with `track_mouths` in their dressing and a rebake, see the report); the pass also fixed the stepped orange edge of the pit lane's mouth (opt-in `palette.pit_edge_smooth`, shared builder), filled and lit the twelve service bays, gave the Hammer ramps a loading yard (two raised docks on trestles: the plateau is a viaduct), added `cheer` to every crowd, two observation decks, eight SECTOR boards and a cableway with a gondola. **The model-component budget is 239 of 256** (118 life entries + 23 chunks + 98); colliders 906 -> 936 of 1400. **`circuit_features.py` is hashed into every track's manifest: rebake all five tracks after any change to it** (the GLBs of the other four come out byte-identical, only their manifests change). Safe Qwen tasks: placements through `Placer` (`BAY_PROPS`, `sector_signs`, the deck sites), doc and evidence updates, new kit modules through the Blender MCP with the README table. Needs Codex / Claude: `life.lua` (`DECO`), the pit lane numbers (the 110 % rule), the hazards' parameters, anything in `circuit_features.py` or `circuit_masonry.py`, the cableway scan (`machine_reign_dress_life.cableway`).

## Cathedral Circuit integration pass (2026-10-14)

Read [cathedral-integration-pass.md](cathedral-integration-pass.md) and [handover-track-3.md](handover-track-3.md) section 13 first. The track was audited again and held up (static audit 0 / 0 / 0, `collision_probe.py` 407 of 407, a destructive boost-speed variant, the 12-kart field race with 0 recoveries); the pass replaced the cone crowds of the start / finish stands by animated people, made the twin ramps the stone of the road, filled the pit bays and added `cheer`
(crowds jump and flames flare when the player's kart is near, `environment_animation.cheer` / `cheer_gain`, `motion.cheer`). **Never use `defold_run` for QA: it plays sound** (`sound.device=null` does not mute; `ALSOFT_DRIVERS=null` does). **The model-component budget is 244 of 256** (122 life entries + 24 chunks + 98): a new animated entry needs a slot. Safe Qwen tasks: placements through `Placer` and `put`, evidence and docs. Needs Codex / Claude: `life.lua` and `motion.lua`, the stand crowd asset names (`crowd-` prefix keeps them in the crowd class), the shared AI hazard rule, `collision_audit.GHOST_OK`.

## Razorline Riot corrective gameplay pass (2026-10-13)

Read [razorline-riot-corrective-pass.md](razorline-riot-corrective-pass.md) first. Razorline Riot got the same treatment as Cathedral, Thunderforge and Iron Chorus: collision audit and probe (0 / 0 / 0, 308 trials), the corner mitre, the steel variant of the road features (`palette.masonry = 'steel'`), two riot pyro jets,
and a few background motions. The freeze of Round 5 stays in force for taste; this pass was a collision / gameplay / technical-quality problem. **The model-component budget is 251 of 256** (life entries + chunks + 98): any new life entry needs a slot, and `model.max_count` in `game.project` was deliberately not raised (a `game.project` decision for the owner).
Safe Qwen tasks: prop placements through `Placer` (check them with `crowded()` and the audit), doc and evidence updates. Needs Codex / Claude: `razorline_hazards.py` parameters (fairness window of the validator), `collision_audit.GHOST_OK`, the route data of the Catwalk Cut (`confirm_gate` is the fourth route gate), `soften()` in the track spec,
the ramp offsets of the Riot Kicker (the strip between the two bodies is 4.6 m: a narrower one clips the racing line), anything in `circuit_masonry.py` (every masonry track must then be rebaked).

## Iron Chorus gameplay pass (2026-10-13)

Read [iron-chorus-gameplay-pass.md](iron-chorus-gameplay-pass.md) first. The benchmark track got the same treatment as Cathedral and Thunderforge: collision audit and probe (0 / 0 / 0, 373 trials), the steel variant of the architecture (`palette.masonry = 'steel'`), four new traps with their hardware, moving props. **The default
`./tools/defold smoke --track iron_chorus` is green again** (a negative animation speed was clamped; the pass of 2026-10-13 fixes `native_animation.lua`). Probes that depend on a ramp near the pit entry (lap probe `pit:<laps>`, the pit probe's convoy) were adapted to the solid ramp bodies. `cut-probe` does not apply to Iron Chorus (ground corridors). Safe Qwen tasks: new prop
placements through `Placer.spot` / `moving()`, doc and evidence updates, new kit modules through the Blender MCP with the README table. Needs Codex / Claude: anything in `iron_chorus_hazards.py` parameters (fairness window of the validator), `ghost_colliders.SOLID`, `collision_audit.surfaces_at`, the model-component budget (231 of 256).

## Defold 1.14.0 compatibility upgrade (2026-10-13)

Use Defold **1.14.0** and the single pin in `tools/defold-version.json` for editor,
Bob and engine builds. Java 25 is required by Bob. Read the
[migration evidence and limitations](verification.md#defold-1140-compatibility-pass-2026-10-13)
before treating this as a clean upgrade PASS: today's HTML5 resources already
failed under 1.13.2, the Iron Chorus fan-motion smoke assertion and one torch
collision trial fail with both engines, Vulkan/fullscreen startup logs a missing
render socket, and the existing display-mode reboot logs two navigation Lua errors
with both Release engines. The default input fixture
also fails on its curve; the existing straight-node override passes unchanged.
This pass keeps those unrelated fixes separate. Existing gameplay, tracks, physics and rendering architecture are
retained; no 1.14.0 performance or visual enhancement is implemented.

## Cathedral Circuit gameplay pass (2026-10-12)

Read [handover-track-3.md](handover-track-3.md) section 12 first. The Cathedral has a collision audit (`tools/asset_import/collision_audit.py`), a real-engine `collision-probe`, five hazards (a new `swing` kind), stone masonry for
its shortcuts and jumps (`tools/blender/circuit_masonry.py`, opt-in through `palette.masonry`) and AI changes (`navigation.ramp_lane`, a speed-scaled jump plan distance on masonry tracks). **Run `foundation-smoke --difficulties
legendary_set --laps 3` after every collider, landmark or AI change on any track**: `lap-probe` and `smoke` use the legacy AI on fixed lanes and do not see a solid on the road. Safe Qwen tasks: prop placement through `Placer`, doc and
evidence updates, new kit modules through the Blender MCP with the README table. Needs Codex / Claude: anything in `track_geometry.py`, `ghost_colliders.py`, `gimmicks.lua`, `special.lua`, `navigation.lua`, the collider budget
(1400 is the owner's number), and running the audit on the other four tracks.

## Final track polish (2026-10-12)

All five tracks got a last pass: road wear, the pit lane floor in the racing asphalt, animated people terraces, flags and windsocks, the Thunderforge works, the Cathedral ruin fields, marshal posts and collision for the big
solid props that stood in the way. Read [final-track-polish.md](final-track-polish.md) first. **Any change to `tools/blender/circuit_*.py`, `build.py`, `ghost_colliders.py` or a track spec needs every affected track rebaked**
(`./tools/assets build --track <id>`, 7-10 min each, three can run in parallel; the build manifest hashes the builder and the landmark data) before `./tools/validate`. QA runs are silent; keep them silent
(`./tools/defold run --mute`). Safe Qwen tasks: new people / prop placements through `Placer.spot` / `flag_at_node`, doc and evidence updates. Needs Codex / Claude: changes to `ghost_colliders.SOLID`, new colliders on or near the
asphalt, anything that changes the gate, route or pit data.

## Release engineering continuation

Start with [releases.md](releases.md), then the [checklist](release-checklist.md)
and [platform matrix](platform-test-matrix.md). The source version is
`game/core/version.lua`; the historical save schema is 4. All three demo platforms
are built from Linux. Public Windows QA remains a real-device requirement.

Safe Qwen tasks: update human release notes/QA rows from actual evidence, run the
documented build/checksum/dry-run commands, and add bounded packaging/configuration
fixtures without changing security or save behavior. Do not mark untested checks PASS.

Codex / optional Claude review: schema changes and save recovery, public channel
gates, cross-platform engine/runtime failures, updater trust/signatures/rollback,
Live Update compatibility and macOS signing. Publishing, credentials and Git tags
remain explicit developer actions. The separate Rust/Slint launcher now implements
signed standalone updates; see [launcher.md](launcher.md) and
[update-testing.md](update-testing.md). Safe Qwen launcher tasks are copy/spacing,
plain release notes, documented QA commands and evidence updates. Trust roots,
signatures, archive validation, atomic installation, process locks, save compatibility
and self-update need Codex / optional Claude review. Current implementation evidence
and remaining release gates are in [launcher-verification.md](launcher-verification.md).

The current scoring/results/difficulty/progression foundation is documented in
[foundation-verification.md](foundation-verification.md). It supersedes the older
five-racer, main-route-only AI, thin finish overlay and Coming Soon Garage notes below.

The existing architecture is retained after the Defold 1.14.0 compatibility upgrade. The slice now has a varied
1.96 km Iron Chorus circuit (V4, a ring around the Main Stage: seven sections, a guitar bridge that crosses over the canyon exit,
forge presses, speaker jump, two walled shortcut corridors, an off-track watchdog), variable-width road, event-based Groove and paid timed Amplify. The kart has stronger arcade response,
latched drift/exit grip and three readable charge tiers; chase framing/FOV is eased.
Giant amps, speaker towers, the Main Stage skull, flame towers, forge presses and the jump arch
establish an original Metal festival setting. Concert accents react to sections/beats
and Amplify without dynamic lights. Normal HUD hides developer controls; F1 retains
telemetry/geometry, and finish shows position/time/best lap.

Read `worlds/iron-chorus.md` for exact rewards, route schema and configuration.
`architecture.md` documents APIs and ownership. `verification.md` records evidence.

## Validation commands

```sh
BLENDER=/path/to/blender ./tools/assets build
./tools/validate
./tools/defold build --cache /path/to/cache
./tools/defold smoke --cache /path/to/cache
./tools/defold input-smoke --cache /path/to/cache
./tools/defold polish-smoke --cache /path/to/cache
```

Use `--probe-timeout 600` with smoke on CPU-contended software-rendering hosts (it is also the default
since Iron Chorus V2, whose three-lap race is about 225 s of race clock).
Headless probes permit additional fixed-step catch-up and a larger frame time clamp;
normal play keeps the project defaults. No gameplay/race assertions are weakened.
The build wrapper refreshes the archive so an old bundle cannot mask new resources.

## Known limitations

- Human handling/Solo balance and camera comfort need playtesting; automated control
  and route tests verify mechanics, not fun or accessibility.
- Physical gamepads and target-GPU frame rate remain unverified. Software-rendering
  wall time on a heavily loaded workstation is not a representative GPU benchmark.
- Five original drivers and karts now replace the identical race visuals. Wheels spin/steer
  and drivers lean visually. The original Kenney asset remains a registered legacy resource.
- Native SFX/ambience and original soundtrack playback are implemented; see
  `audio.md`, `sfx.md` and `music.md`. Musical excerpt/loop/mix acceptance remains
  pending the agreed listening review. The synthesized riff remains opt-in.
- AI has ordinary steering, configured speed variation, avoidance and common recovery.
  It takes the main route; no tactical drifting, shortcut strategy or rubber banding.
- Solo failure drops to off-road terrain; there is no bottomless hazard or route
  teleport. Route completion never bypasses mandatory checkpoints.
- Effects are opaque stylized shards rather than smoke/fire simulations. One combined
  static scene trades fine-grained culling for simple batching. No prop physics.
- Platform evidence is maintained in [platform-test-matrix.md](platform-test-matrix.md).
- This foundation creates no commits, tags or public releases automatically.

## SAFE QWEN TASKS

1. Tune a few documented values in `kart/tuning.lua` or world camera/AI/Groove config;
   record the intended effect and run the relevant probes.
2. Adjust HUD spacing, text and colors in `game/ui/hud/layout.lua`, `tokens.lua` and the `w_*.lua` constants (see `docs/hud.md`); preserve debug availability.
3. Adjust section intensities or add a session listener using explicit event payloads.
4. Reposition a few existing modular props through `track.json.landmarks`, off the
   racing line; preserve the corridor walls, the guitar deck clearance and the Main Stage placement.
   Rebuild full assets, validate source hashes and inspect chase-camera screenshots.
5. Refine node speeds/widths and pad strength/duration without moving mandatory gates.
6. Add negative schema/resource tests using established fixtures.

## STRONG MODEL TASKS

- Changes to checkpoint/recovery/finish invariants or route topology/gate skipping.
- New elevation/overpass physics, Bullet collision response or renderer migrations.
- Profiling-driven scene partitioning, physics budgets or platform/hardware problems.
- Tactical AI drifting/route choice or rubber-band balancing across race systems.
- Music-clock synchronization, layered original audio and cross-genre Remix design.

Core APIs remain explicit; world-specific values belong in content, never genre
branches inside controller/race/route modules. Preserve source/license separation.

## Production art continuation

57 new reusable Iron Chorus modules live under `assets/blender/metal` and
`assets/processed/metal` (kit table in `assets/blender/metal/README.md`). Iron Chorus has eight
art zones (seven sections and the grid): giant amps and speaker towers, the LED-wall Main Stage with its horned skull,
the guitar bridge, forge presses and industrial walls, the backstage hall and crate slalom, the jump arch, banners, packed
stands, light masts, flame towers, a Ferris wheel and rock mesas. It is the quality benchmark for the other four
tracks. New art uses one vertex-color material and no dynamic lights; track collision is simple
boxes only (901 static boxes).

Safe content work: small placement/spacing adjustments to this kit, neutral reflector
colors, documented section/solo energy tuning, and evidence/documentation updates.
Run the full asset build, validation and graphical smoke after visual edits; run
polish-smoke after Solo clearance or Amplify presentation edits. Do not rerun kit
creation to replace approved assets. New route geometry, checkpoint changes,
camera architecture and profiling-driven batching require stronger-model judgment.

## World life and starter roster continuation

See [the world-life handoff](iron-chorus-world-life.md) for authoritative JSON,
historical asset measurements, original driver/kart defaults, animation modes, validation evidence and
safe content tasks. It supersedes the earlier static-world/identical-kart limitations.

### Iron Chorus V4 handoff (2026-10-08)

Layout, art and fail-safes are described in `worlds/iron-chorus.md`; evidence in `verification.md`. Things a future change must know:
`track.crossings` makes `query.nearest(track,x,z,y)`, `query.crossed(...,y)` and recovery height-aware (new overpasses are declared
by the generator, never by hand, and flat overlaps stay invalid); `game/core/track/offtrack.lua` resets a lost racer without checkpoint
credit; challenge thresholds (Sound Barrier 70 s, Keep the Groove 23300) and two test fixtures follow the measured laps, so a layout change
means re-running `./tools/defold lap-probe` and updating `game/content/foundation/tracks.json`. `./tools/validate` stops at the first
failing Lua test, so a green rerun is needed after every fix. Safe Qwen tasks: spacing and variety of canyon modules, backstage and forge
dressing through `iron_chorus_dress.py`, crowd pose weights, flame tuning (`flicker` amplitude/speed). Codex / Claude: anything that adds a
second crossing, changes gate order near the overpass, retunes the watchdog timers, or reduces geometry after GPU profiling.

### Iron Chorus V5 freeze handoff (2026-10-08)

Iron Chorus is **FINAL / FROZEN BENCHMARK TRACK**: the banner in `worlds/iron-chorus.md` lists what may still change (a bug, collision, AI, gameplay,
balance or performance problem, a regression, a technical incompatibility) and what the other tracks should take from it. Rerun
`./tools/validate`, `./tools/defold smoke` and `lap-probe` after any such fix. What a change must know: chevrons, flames, piers and tower variation
are generator rules in `iron_chorus_dress.py` (`chevron()`, `fire_tower()`, `vary()`, `ground=True`), never hand placements; a rebuilt layout raises
`record_layout` in `foundation/tracks.json` (old times are parked, see progression.md); `runtime.step` bridges contact pushes for the gate check
(`kart.end_x/z`, `PUSH_LIMIT` 1.5 m, cleared by `controller.reset`), and the 8-kart field of `foundation-smoke` is the check for gate integrity in traffic
(finish spread about 16 s; a lost gate shows as a +70 s straggler). Open for the owner of kart handling: `maximum_boost_speed` is not enforced
(numbers in iron-chorus.md). Codex / Claude: all of the above; Qwen: evidence and docs only.

### Iron Chorus V6 handoff: layout alignment and the Festival Service Lane (2026-10-10)

Read "Layout V6" and "Festival Service Lane" in `worlds/iron-chorus.md` first. **Layout:** only the connecting geometry changed: `LAYOUT` in `tracks/iron_chorus.py` (fitted to the
concept-card minimap; the feature kernels, marks and gates are untouched); a change must keep the closure solver feasible (`GUESS`, `BOUNDS`; zero-length straights are skipped, an
integer-rounded table does not close, use the one-decimal values), keep the grade <= 12 % (the jump ramps 54 / 52 m) and keep `lap-probe` normal inside 1:10-1:20. The Backstage Cut
fork has its gate 15 m behind it on purpose (`backstage_cut` route profile and `entry_u`): at 10 m a normal bot drifted into the corridor mouth on every lap. **Pit lane:** one
description (`tracks/iron_chorus_pit.py`: `PIT`, `SPEEDS`), derived from the lap (`pit_data.build`, the shared generic builder that Razorline's wrapper also uses; Razorline's
`track.json`/`life.json` stayed byte-identical through the refactor), dressed by `iron_chorus_dress_pit.py` (32 `iron-pit-*` kit GLBs, README section "Iron Chorus pit lane kit"),
walls and openings sealed by `track_mouths` (so the barrier is closed around the mouth and the merge), gates 18 / 1 carry a `span`. `circuit_features.py` (hashed into every
track's build manifest) got multi-digit bay numbers; single digits render as before. Verify with `./tools/defold pit-probe --track iron_chorus` (eleven scenarios incl. `convoy`: four
legacy-AI karts through the lane, every one inside it for >= 8 s, none recovered), `pit-gamepad-probe`, `tests/iron_chorus_pit.lua`, `tests/iron_chorus_exploit.lua`, `tests/test_pitlane.py`,
`tests/test_containment.py` (all in `./tools/validate`), and `racing.review_route=iron_pit:<metres>` / `capture.py --showcase 8` (top-down) for screenshots. Same rules as Razorline: no
speed limit, stop, service or AI use of the lane yet; the race AI never offers it (`ai_route` is only used by the `pit:<laps>` lap-probe profile and the convoy probe, with the
*legacy* AI config; the competitive race AI ignores a hand-assigned route). The pit-stop task may extend `pitlane.markers`, `bays[].zone` and `respawns`. Codex / Claude: any change to
`PIT`, `LAYOUT`, the gate spans, `pitlane.lua`, `track_mouths.py`, the recovery rule or the wall / opening geometry; Qwen: crew, props and sign spacing in `iron_chorus_dress_pit.py`.

### Razorline Riot V2 handoff (2026-10-08)

Razorline Riot was rebuilt from scratch (layout, kit, VFX, sky); read `worlds/razorline-riot.md` first. Things a future change must know:
the lap is `tools/asset_import/tracks/razorline_riot.py` (three free closure parameters: `core_run`, `bottom_run`, `closing`; `ARENA_RUN` and
`BRIDGE_RUNS` are the retune knobs; a change must re-close the loop with `bottom_run` >= 10 m and no overlapping roads, which `layout.py` reports) plus `razorline_dress.py`; after a layout
change run `layout.py --track razorline_riot --write`, `./tools/assets data`, the single-track asset build, `./tools/validate` and
`./tools/defold lap-probe --track razorline_riot` and refresh the pace bands in `foundation/tracks.json` (`record_layout` 2 must then be raised).
The Catwalk Cut is a `bridge` route; its entry flare (`entry_width` 10 m) and the flat 25 m approach are what lets bots hold the line, and a
slope per route leg above 0.3 fails validation. `presentation.json` items may carry a `track` so only that race collection loads them (flame, embers,
press ram). The kit masters (`assets/blender/metal/riot-*.blend`, `razor-*.blend`, `flame-riot*.blend`, `ember-riot.blend`) were built in the live Blender
session; the README of that folder lists them. `tools/validation/input_probe.py` takes `RIFF_INPUT_NODE` (the default 154 is tuned for Iron Chorus; 12 is
the Razorline start straight). Safe Qwen tasks: pylon/banner/chevron spacing and offsets in `dress()`, press beat offsets, pad strengths and node speeds
inside the documented bands, ambience gains. Codex / Claude: new route geometry, a second crossing, press timing changes, anything that changes gate
order near the catwalk window or reduces geometry after GPU profiling.

### Razorline Riot V2.1 polish handoff (2026-10-09)

Art-only pass over the V2 lap (layout, gates, pads, hazards, routes, collision and pace are unchanged); read the "Polish pass V2.1" section of
`worlds/razorline-riot.md` first. Things a future change must know: the dressing is split into `razorline_dress.py` (orchestration),
`razorline_dress_bridge.py`, `razorline_dress_core.py` and `razorline_dress_outer.py`; animated machine parts (fan rotors, the hoist load)
are life entries created next to the landmark they belong to (`machines()`, registered in `assets/presentation.json`); spanning props in the
outer ring must go through `route_clear` so they never narrow the Catwalk Cut; the 36 new modules plus the rebuilt presses, portal,
driftwall, flame and Core Pit walls were modelled in the live Blender session (masters in `assets/blender/metal`, table in its README), the
V2 grandstands `riot-stand-a/-b` were removed (replaced by `-c/-d`); the dusk cubemap has three mixed skyline layers
(`tools/render_audit/skyboxes.py`, `mixed_layer`); `racing.showcase=5/6/7` are opt-in track-review cameras. After a dressing change run
`layout.py --track razorline_riot --write`, `./tools/assets data`, `./tools/assets build --track razorline_riot`, `./tools/validate` and a
chase-camera capture (`tools/render_audit/capture.py --track razorline_riot --node name=NODE:SPEED`). Safe Qwen tasks: spacing, gaps and
scale ranges in `PLANS`, `SKYLINE` weights and the trackside counts in `razorline_dress_outer.py`, wall order in `WALLS`, crowd wardrobe is
a Blender task. Codex / Claude: anything that adds collision to the new modules, a second crossing, or changes the light rules/shader
constants.

### Razorline Riot pit lane handoff (Round 4, 2026-10-09)

The pit lane is infrastructure only (read "Pit lane" in `worlds/razorline-riot.md` first). It is described once, in `tools/asset_import/tracks/razorline_pit.py` (`PIT`: entry, offset, widths, bay count and pitch,
the loop and merge radii; the centre line is built with the usual `layout_path` primitives) and derived from the lap: `razorline_pit_data.py` makes the `pitlane` block of `track.json` (centre line with drivable
extents and AI speeds, wall polylines, barrier openings, bays, markers, respawns) and the checkpoint `span`s, `razorline_dress_pit.py` places the 29-module `pit-*` kit from that block, `circuit_features.pit_lane`
paints the floor. Things a future change must know: the lane crosses gates 22, 23, 24, 1 and 2 (gates 23, 24 and 1 carry a span) and the validator (`tools/validation/pitlane.py`) requires exactly that set, once each, inside the gate spans,
and a lane length of at least 110 % of the racing line it replaces (this is what keeps it from becoming a shortcut); do not shorten the lane or move its entry/exit without re-running `./tools/defold pit-probe`.
The Placer reserves the lane footprint (`layout_props.Placer.free`), which removed the arena's pit-side stands and pylons on purpose. The collision budget is 1155 of 1400 (the lane adds about 145 slabs and walls;
merge or thin them before adding more). The race AI never offers the lane (`track.pitlane.ai_route` is prepared like a route but `ai.special` only looks at `track.shortcuts`); the future AI pit line uses that route.
Hooks for the pit gameplay task: `pitlane.markers` (`pit_entry`, `pit_speed_start`, `pit_bay_01..06`, `pit_timing`, `pit_speed_end`, `pit_exit`), `pitlane.bays[].zone`, `pitlane.respawns`, `pitlane.locate/contains/progress` in `game/core/track/pitlane.lua`.
Not done on purpose: a speed limit, stops, service, crew animation, tyre / damage state, mandatory stops, AI pit stops, network or co-op rules. Verify with `./tools/defold pit-probe --track razorline_riot` (10 engine scenarios: lane lap, slow, noisy stick,
racing line, late braking, reverse, three wall cuts, recovery; expectations in `tools/validation/pit_probe.py`), `tests/razorline_pit.lua` and `tests/test_pitlane.py` (in `./tools/validate`), the lap probe profile `pit:<laps>`
and `racing.review_route=riot_pit:<metres>`. Safe Qwen tasks: the apron props and crew per bay and the scaffold / banner / mast spacing in `razorline_dress_pit.py`, the painted floor in `circuit_features.pit_markings`.
Codex / Claude: any change to `PIT`, the gate spans, `pitlane.lua`, the recovery rule in `race_manager.recovery_spawn`, or the wall / opening geometry.

### Razorline Riot Polish 3 handoff (2026-10-09)

The Catwalk Cut became a risk / reward shortcut with a jump; read "Shortcut: OVERDRIVE DECK" and "Polish pass 3" in `worlds/razorline-riot.md` first. Things a future
change must know: the shortcut is described once, in `tools/asset_import/tracks/razorline_cut.py` (`CUT`: stretch positions along the chord from the fork to the merge, deck
height, ramp, gap, platform, `ai_min_speed`); `razorline_dress_cut.py` places the seven `razor-cut-*` kit modules from the same numbers, so a retune of `CUT` moves deck, ramp and
dressing together. The safe loop (`DETOUR`, three arcs in `razorline_riot.py`) bulges outward on purpose: the elevated part of the chord must stay 5.7 m clear of the road, and the
loop's chord and length equal the V2.1 loop so no later node, gate or pace value moves. The jump is a *route ramp* (`ramp.route` + `ramp.point`) on a `bridge` route with an
airborne leg; `expanded.py` accepts that combination (and rejects an airborne leg without a route ramp). `routes.on_deck` lets a kart that is still in the air over the landing deck
stay on the route. A route may declare `ai_min_speed`; a bot slower than that at the fork stays on the safe loop. Re-verify with `./tools/defold cut-probe --track razorline_riot`
(13 jump scenarios in the real engine; the expectations are in `tools/validation/cut_probe.py`), `tests/razorline_cut.lua` (in `./tools/validate`), `./tools/defold polish-smoke`
(its Groove expectation includes the AIRTIME reward of a route ramp) and `lap-probe` (`--profiles novice,normal,expert,route:catwalk_cut`; it prints `LAP_PROBE_GATE` lines).
`racing.review_route=<route>:<metres>` (and `capture.py --route name=route:metres[:speed[:delay]]`) starts a review run on any shortcut deck. The model budget has 5 components left (251
of 256: 134 life entries + 19 chunks + 98), mostly the flames in the pit; a new animated life entry needs one removed. The new crowd is built by one function in the live Blender
session (14 poses, 8 headwear styles, a weighted wardrobe); the masters in `assets/blender/metal` are the source. Safe Qwen tasks: the apron and light-pool spacing in
`razorline_dress_cut.py`, the chain-rig placement in `razorline_dress_core.py`, crowd wardrobe weights as a Blender task. Codex / Claude: any change to `CUT` numbers that moves the
take-off speed, the pit walls (collision boxes on `razor-cut-pit`), the loop shape, or the AI route rule.

### Razorline Riot Round 5 freeze handoff (2026-10-10)

Razorline Riot is **FINAL / FROZEN** (banner and "Round 5" section in `worlds/razorline-riot.md`): it changes only for a bug, collision, AI, performance or gameplay problem, the real pit-stop task, or an engine compatibility issue; no more art passes. Things a
future change must know: a route may declare `confirm_gate` (`CUT['confirm_gate']`, route gate number): the entry is then *pending* and silent in `routes.step` until the kart crosses that gate on the narrow deck, which is what keeps the flared shared mouth of the Catwalk Cut from
announcing the route to every kart on the safe loop; a retune that moves the second kink or the safe loop's offset needs `tests/razorline_cut.lua` (it sweeps lanes -5..4.5 m and requires zero entries) and a `foundation-smoke` check for `FOUNDATION_ROUTE_FAILED`. The painted pit floor stands
`PIT_LIFT` (25 mm) above the road in `circuit_features.pit_lane` because the collision slabs share the road's top; `circuit_features.py` is a hashed shared module, so changing it makes the manifest of every track stale (rebuild the other tracks, check with the GLB reader that
positions / normals / colours / indices are identical and restore their committed GLB bytes, as Round 4 and Round 5 did; headless Blender writes `roughnessFactor` 0.65 where the committed files have 0.5; whether the game's material reads it was not checked, so the committed bytes were kept). New probes: `cut-probe` has timed scenarios (`safe_loop`, `timed_jump`,
`timed_fall_10/14`: the jump must gain 1-6 s and a recovered fall must lose at least 1 s) and a `deck_offroad` counter (the deck must be `road` for a completed run); `tools/validation/cut_gamepad_probe.py` (`alley`, `alley_drift`, `alley_noisy`, `cut`, `cut_noisy`; needs `/dev/uinput`);
`tests/razorline_exploit.lua` (gate-level pit-lane contract, in `./tools/validate`). The real pit-stop task may extend `pitlane.markers`, `bays[].zone` and `respawns` (read "Pit lane" in the world doc) without touching the lane geometry; a speed limit between `pit_speed_start` and `pit_speed_end`
must keep the lane at least 110 % of the line it replaces. Open and not measurable here: GPU frame time (the desktop session returned 1 fps for every scene, an idle / vsync-throttled session, not a result), a physical gamepad, human laps and jumps, audio. Safe Qwen tasks: evidence and docs only.
Codex / Claude: everything above.

### Track 4 redesign handover (2026-10-11)

**Done on 2026-10-11:** track 4 was rebuilt in place as Thunderforge (`machine_reign`; see [handover-track-4.md](handover-track-4.md) and [worlds/machine-reign.md](worlds/machine-reign.md)). Things worth knowing before touching
it: the layout and everything placed along it is generated (`tools/asset_import/tracks/machine_reign*.py`, never hand-edit `track.json`, `life.json`, the collections or the chunk GLBs); the three shortcut routes and the pit lane
are described once (`machine_reign_cuts.py`, `machine_reign_pit.py`); a particle effect needs RED/GREEN/BLUE/SCALE/ALPHA curves or it is invisible; rain is weather (`environment.weather`), not a life entry; Blender work is MCP-only.

### Track 3 redesign handover (2026-10-11)

**Done on 2026-10-11:** track 3 was rebuilt in place as the Cathedral Circuit (see the closing section of [handover-track-3.md](handover-track-3.md) and [worlds/cathedral-of-ash.md](worlds/cathedral-of-ash.md)). The text below is the brief that was used.

The owner redesigns track 3 (Cathedral of Ash) completely. Everything a person or session needs, what to read, the ripple map of files, the Rendering 2.0 rules, the Blender MCP workflow, commands and the done-checklist, is in [handover-track-3.md](handover-track-3.md).

### Rendering 2.0 handoff (2026-10-10)

Read [RENDERING_2_0.md](RENDERING_2_0.md) first. The renderer is no longer the 2026-10-02 audit state: the world draws into a scene render target (HDR, MSAA per
tier), emissives bloom, one sun shadow map, AUTO / Performance ... Ultra quality, fullscreen first start, per-track `environment.look` tables. Things a future change
must know: every quality number lives in `game/render/quality_presets.lua` (nothing else may define one); `quality.current()` is the only reader; AUTO is pure Lua in
`auto_quality.lua` with unit tests (`tests/graphics_quality.lua`), a change to its timing constants must re-run them and a soak on a real GPU
(`tools/render_audit/benchmark.py --quality AUTO --config racing.benchmark_seconds=150 --config racing.vsync=1`); a depth-only render target crashes RADV, always attach a
colour buffer; `reboot` forwards only six engine arguments (`display.lua`, `arguments()`); automated runs must use their own `racing.preferences` profile
(`capture.py` and `benchmark.py` do) and never write `graphics.auto_level`; `racing.display_sync=0` and `engine_args.track_config()` keep probes windowed. A track
gets its look through `environment.look` only (see "Migrating a track"). Safe Qwen tasks: look numbers, `zones`, quality tier numbers after a measured run, particle
sprites. Codex / Claude: the pipeline, shadow pass, shaders, `display.lua`, the AUTO controller, anything touching the pause / native animation contract in `life.lua`
(thinned or distant entries must still reach `native.step` while paused: `input-smoke` checks it).
Tracks 3-5 have no look and are untouched art-wise. Open: no human playtest, no non-iGPU measurement, Windows / macOS fullscreen untested, the master `.blend`
of `main-stage-titan` was not written (safe mode blocks library writes).

**Landmark pass (2026-10-11).** `guitar-monolith.glb` (Iron Chorus, `guitar_monolith()` in `iron_chorus_dress.py`) and `riot-citadel.glb` (Razorline, `riot_citadel()` in
`razorline_dress.py`), both placed before the filler rules; scales, positions and the reason for them are constants at the top of those functions and explained in
[RENDERING_2_0.md](RENDERING_2_0.md#landmark-pass-2026-10-11). The chase camera sees only about 12 degrees above the horizon and 300 m ahead, so a hero asset must be sized
for its first appearance. Re-baking after a change: `tracklayout --write`, `./tools/assets build --track <id>` (about 4 min), `./tools/assets data`, `./tools/defold build`.
When exporting from the live Blender session use `use_active_scene=True` (it also holds unrelated work; without it the exporter writes every selected object of every scene).
No `.blend` master exists for either asset (safe mode); the GLBs re-import losslessly.

### Rendering audit handoff (2026-10-02)

Read `docs/rendering-audit-1.13.2.md` before changing lighting/materials. The native
cubemap sky and go.animate environment backend are active; native illumination,
PBR migration and the optional single-sample halo are **not** accepted defaults.
Preserve the camera, controller and original processed meshes. PBR experiments
are isolated under build and use the pinned/checksummed official MIT shader only.
Safe bounded Qwen work: existing palette/animation config tuning and documented
Bob/editor compile/run automation (`docs/defold-editor-automation.md`), followed by
validate/build/smoke and input-smoke when input changes. Keep real GPU, physical
controller and live editor verification explicitly pending until exercised.

### Anime-arcade continuation

`docs/art-style.md` and `docs/anime-arcade-pass.md` supersede the older requirement
for visibly faceted surfaces. Preserve the soft toon response, separate lit paint
from emissive accents, and keep one Surface material. Safe Qwen tasks: bounded palette
or existing event-intensity tuning, existing prop spacing, evidence capture and docs.
New character silhouette work, shader changes or render architecture still require
stronger-model judgment. Rebuild assets after art/content changes and inspect the
actual chase camera. Keep native lights, PBR and full-screen post-processing opt-in.

### Current art direction (2026-10-06)

Use `docs/art-style.md`: **Premium Stylized Low-Poly Anime Racing**. Low-poly is
a deliberate style, not aggressive polygon reduction. Driver 15k–30k and kart
20k–40k LOD0 guidance is soft; wheels need roundness and hero presentation.
Read `docs/3d-asset-standard.md` and the quality-gate inventory in
`docs/art-direction-migration.md`. Never overwrite masters from validation,
implicitly rebuild a roster, or decimate LOD0 to a counter. Prior pass reports
are historical evidence, not active art instructions.

Mika Blaze, Riff Runner and Metal environment samples establish the new bar
([Mika](mika-blaze-premium-rebuild.md), [Riff Runner](riff-runner-premium-rebuild.md)).
Review anime eyes/simple nose, hair clumps, clothing, chunky body/wheels and track
readability in Blender and Defold. Do not rebuild the full roster or tracks yet.
Safe bounded tasks include metric collection and existing-system content tuning;
character/rig authoring and renderer changes require stronger-model judgment and
visual review. Software-renderer FPS is not desktop GPU performance evidence.

## Results flow (2026-10-04, three pages 2026-10-05)

Solo results are three staged pages: RESULTS (place, trophy, best finish, standings), PERFORMANCE & REWARDS (difficulty, score, rating, Fans,
challenges, rewards, unlock / WORLD COMPLETE / PERFECT SET banner) and WHAT'S NEXT (Fans total, next track, NEXT TRACK or CONTINUE, RETRY,
TRACK SELECT, MAIN MENU). The finish itself is announced once, by the HUD finish card. Read `results.md` and `progression.md` (campaign, world flags) first.
Safe Qwen tasks: copy, spacing and colours in `ui/results/*`, swapping sound ids in `ui/results/cues.lua`, adding result fixtures to
`tools/validation/results_shots_probe.py`. Stronger-model tasks: changing the single commit path (`results_flow.lua` / `complete.commit`),
campaign unlock or world-flag semantics, or the input gate. Real GPU, physical controller and playtested pacing remain unverified.

## First game shell (2026-10-03)

Read `game-flow.md`, `ui-architecture.md`, `content-registry.md` before changing
application flow. Worlds/tracks are ordered JSON registries; static Lua imports,
proxies, preview atlas and credits are generated by `./tools/assets data`. Credits are structured by `tools/asset_import/credits_parse.py`
(chapters, entry cards, verbatim license bodies) and guarded by `credits_audit.audit`; never hand-edit
`game/content/credits.lua`, and never shorten a license text to make a page fit (the runtime paginator splits instead).
Safe Qwen tasks: registered world/track entries with real content, original preview
art, menu copy, established panels, bounded settings content, and docs. Do not edit
generated app collection/registry/credits directly.

Codex/Claude tasks: asynchronous collection lifecycle, input ownership across
proxies, renderer/camera adapters, applying driver/kart selection to the roster,
results telemetry, progression and changes to race invariants. Driver/Kart Select,
Results, Championship and Time Trial are integration hooks; Garage is Coming Soon.
Normal launch is the shell; `./tools/defold run --boot race|track_select` preserves
rapid development. Run `menu-smoke` plus existing relevant engine probes.
`menu-gamepad-smoke` exercises the real Linux controller driver through uinput;
physical controller feel/platform hardware still needs human review.
See `game-shell-verification.md` for shell captures and current validation results.

## Scoring / results / progression foundation

Safe Qwen tasks: add a challenge using an existing condition; add a cosmetic reward using an existing presentation type; tune difficulty/personality values; change position/championship points; adjust Fans coefficients or calibrated score/rating thresholds. Edit foundation JSON, regenerate data, run validate/build and the relevant probe. Keep track capacity and difficulty IDs stable; do not grant power upgrades.

Codex / Claude judgment: new condition or reward presentation types, save migrations, checkpoint/anti-farming changes, physics/route integration, AI behavior changes, additional starting slots, selection/unlock gates, competitive assist restrictions and future championship mode/UI. Preserve finished standings and atomic result commit behavior.

Campaign (track unlocks, best finish, trophies): safe Qwen tasks are adding a track to `tracks.json` (it joins the world's unlock chain by registry order), changing `campaign.unlock_position` or the trophy table in `progression.json`, and copy changes in `ui/track_select/model.lua`. Run `./tools/assets data`, `./tools/validate`, `./tools/defold build` and `select-shots`. Codex / Claude judgment: save-schema changes to `profile.campaign`, world-level locks, per-difficulty trophies and changing what feeds `campaign.apply`.

Verification and remaining limits are recorded in foundation-verification.md. Do not describe AI-controlled player probes as human playtests. Starter drivers, karts and cosmetics remain available; tracks unlock one by one per world through the campaign (see progression.md). Steering/drift/camera assists and championship mode are deferred.

## Core SFX and CC0 audio pipeline

Read [audio.md](audio.md), [sfx.md](sfx.md) and the generated
[audio provenance registry](../assets/audio/licenses/AUDIO_ASSETS.md). Source files
are immutable, SHA256-pinned CC0 assets. Edit recipes and JSON authoring inputs,
then process, regenerate data, validate and build. Use audio-smoke for actual
native playback captures; human critical audition remains necessary.

Safe Qwen tasks: add verified CC0 collision variants, tune kart engine profiles,
change drift-charge cue references, or add ambience profiles using existing zone
and emitter rules. Preserve category/voice budgets and run the prescribed checks.

Codex / Claude tasks: new audio allocation or lifecycle behavior, sound backend
diagnosis, collision/landing event semantics, world bank ownership, performance
budget changes, or future Mureka playback and synchronization. The prepared music
hooks remain separate from kart feedback; no soundtrack system is implemented.

## Metal World 1 track pack continuation

Five tracks ship in world `metal` (see [worlds/metal-world-1.md](worlds/metal-world-1.md) and the per-track pages).
Iron Chorus keeps its legacy paths and generated outputs byte-for-byte; the others use per-track folders and race
collections. Edit `tools/asset_import/tracks/<id>.py` or the registry/foundation JSON, never generated Lua/collections.

### SAFE QWEN TASKS (Metal World 1)

1. Retune pad strength/duration, node speeds/widths and hazard timings inside the documented ranges (gates 4.0 s, machine
   beats 0.5 s, doom 14 s); keep >= 4.4 m free lane; run `tests/track_report.lua <id>` then the track's `lap-probe`.
2. Move or add dressing through `dress()` node-relative rules (`P.line`, `P.at_node`) off the racing line; rebuild that track
   (`./tools/assets build --track <id>`) and inspect chase-camera screenshots.
3. Tune per-track lighting rules, light pools, section energy and ambience layer gains in `overlay.lua` and
   `game/content/audio/worlds/<id>.json`; run `audio-smoke --track <id>`.
4. Fill in Mureka `music_id`/`status` and hook names in `tracks.json` when real music exists (no playback code change).
5. Update challenge targets, pace bands and calibration in `foundation/tracks.json` from `lap-probe` evidence.
6. Capture previews with `tools/validation/menu_preview.py --track <id>`; add negative tests using the existing fixtures.

### CODEX / CLAUDE TASKS (stronger-model judgment)

- New route topologies, drop/air legs, checkpoint/recovery/finish invariants and anything touching elevation physics or
  Bullet collision shapes (`track_geometry.py`, `query.lua`, `routes.lua`, `controller.lua` zone scales).
- Real music playback, per-track stems and Groove/Remix synchronisation to the Mureka tracks.
- Championship UI/flow built on `championships.json`, cup scoring and unlock rules.
- Rubber-banding and tactical AI beyond the trait-based route chances and the shared hazard lane rule.
- GPU profiling, human handling/feel and gamepad playtests of the five tracks; collider/model budget changes.
- Review of the Blender kit for the new silhouettes (the Frostfire Run, Thunderforge and Cathedral landmarks) against the chase camera; the Maw ribs and the Glacier corridor are the two places with the strongest bloom and the closest walls (see docs/handover-track-5.md).

## Thunderforge gameplay pass (2026-10-13)

Read [thunderforge-gameplay-pass.md](thunderforge-gameplay-pass.md) and section 8 of [handover-track-4.md](handover-track-4.md) first. Thunderforge now has the Cathedral's tools: the static collision audit (0 gaps, 0 holes, 0 ghosts), the real-engine `collision-probe` with corner trials (311), the opt-in corner mitre, the steel variant of the masonry builder
(shortcut mouths painted into the road, steel ramp bodies with a blue / red-orange colour code) and a new non-solid hazard kind, `burst` (steam, arc). **Run `collision-probe --track machine_reign` and `foundation-smoke --difficulties legendary_set --laps 3` after every collider, landmark or AI change; run `collision_audit.py` on the
other three tracks that have no mitre yet (Razorline Riot, Frostfire Run, Iron Chorus): they very probably have the barrier gaps and road holes this track and the Cathedral had.** Safe Qwen tasks: prop placement through `Placer`, life entries, doc and evidence updates, new kit modules with the README table. Needs Codex / Claude: anything in
`track_geometry.py`, `ghost_colliders.py`, `circuit_masonry.py`, `gimmicks.lua`, `life.lua`, `navigation.lua`, the pit lane numbers (the 110 % rule) and the model budget of the race collection (256).
