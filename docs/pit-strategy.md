# Tactical pit stop and racing strategy system

Seven features on top of the existing pit lane, tyre, weather, AI and Riff Rewind systems (see
[pitstop.md](pitstop.md) for the lane machine, [weather.md](weather.md) for the sky and road).
Nothing here replaces a working system: the lane machine, the tyre condition curve, the weather
timeline, the AI layers and the replay recorder were extended. One central data file drives everything:
`game/content/foundation/pitstop.json` (generated to `pitstop.lua` by `./tools/assets data`, validated in
`tools/validation/foundation.py`).

Compound ids stay `dry` / `wet` / `snow` everywhere in code and saves; the player reads them as
**SPEED / RAIN / FROST** (`tyres.labels`, `tyres.label()`).

## One shared state

```
weather timeline ──► forecast (belief per observer) ──► recommendation ─┬─► grid panel (human)  / start compound (12 AI)
        │                                                               └─► service compound + strategy costs
        ▼
 road (global) ──► weather/lines.lua: racing line / side bands per 45 m section ──► gameplay table under each kart ──► grip, pace, marks, puddles, HUD words
                                                                                         │
 kart.tyres {condition, compound, damage, set} ◄── pit/tyres.lua (wear) ◄── pit/damage.lua (events with causes)
        │                                                               
        ├─► pit/strategy.lua (AI cost model, slow clock) ──► ai.pit request ──► pit/manager.lua (the ONE lane machine) ──► service (the ONE reset)
        ├─► pit/rejoin.lua (gaps, measured lane loss) ──► AI model + HUD estimate
        ├─► pit/advisor.lua ──► HUD assistant
        └─► session.pit_log + bus events (pit_stop_done, tyres_fitted, tyre_damage) ──► rewind/tactics.lua (highlights)
```

Reset of rubber or damage happens in exactly one place (`manager.service` → `tyres.reset`, guarded by
`p.fitted`), so there is no free repair, no double change, no reset by respawn or by the AI.

## Feature 1 – tyre choice before the race

`pit/forecast.lua`, `pit/choice.lua`, HUD `w_tyres.lua` (clusters `GL` and `GR`, the two bottom corners; until UI sprint 2 package 07 one band `GP` across the middle that hid the player's own kart).

- The panel is shown on the grid (the HUD is covered during the opening cinematic) with the recommendation already selected, so doing nothing is a valid choice. **Since the package 07 follow-up the grid also waits** when the forecast asks for a weather call (the recommendation is not SPEED or a stretch is not DRY, `choice.needs_call`): up to 10 s (`choice.HOLD`, game time; a pause does not count it), then the countdown starts by itself; Enter / A / Start or a click on START RACE ends the wait at once. A plainly dry forecast and co-op do not wait; `racing.grid_hold=0` (development) keeps the old automatic start. A compound card can be clicked, and a retry of the same race (same seed) keeps the pick (`race_options.remember_tyres`). Co-op draws a slim strip per viewport instead (`ui/coop/tyres.lua`).
  The human changes it by steering left/right (one step per push; keyboard, D-pad or left stick - since package 07 the input router hands the steering of the one event to the choice before the countdown clears the devices). The choice locks at GO. Each compound row also says what it is for (DRY / WET / SNOW ROAD) and what the forecast makes of its grip next to the best compound on offer (`BEST GRIP` / `-N% GRIP`, the tyre model's own fit, `forecast.recommend` scores).
- Content: sky and track condition now (exact), a three-stretch forecast EARLY/MID/LATE with a believed chance in percent,
  marked `(EST.)`, `UNSURE` when the error is large, and the compounds the track offers (rain tracks: SPEED/RAIN, snow track:
  SPEED/FROST) with exactly one RECOMMENDED.
- The forecast is the real seeded timeline plus an error that grows with lead time and shrinks with the observer's weather skill
  (`forecast.error`). The error is a pure function of (race seed, observer, progress bucket): stable between looks, converging
  on the truth as the moment gets closer. Nobody, including the AI, sees the exact future.
- AI: each of the twelve drivers picks its start compound with its own forecast, its own skill and its temperament (`risk` sets how far it
  trusts the forecast over the road it sees), with a reason string (`session.tyre_reason[i]`).
- No panel without weather or without a pit lane (no rubber exists there). Co-op: both humans start on the recommendation (no panel
  in the co-op HUD yet).

## Feature 2 – local road state (dynamic racing line)

`weather/lines.lua`, `puddles.lua`, `weather_marks.lua`, HUD `present.lua` (road word).

- The road is cut into sections of ~45 m (`surface.section_length`). Each section keeps water, snow and packed snow for two lateral
  bands: **the racing line** (the AI path's own lane offset) and **the side**, blended smoothly across the edge (no grip step).
- Evolved at 4 Hz with the *same* rain/melt/dry formulas as the global surface, with band rules: the line collects less standing water
  (`line_gain`), dries faster the more karts drove it (`traffic_dry`), the side dries slower (`off_dry`), roofed sections get no rain and dry slowly.
  Dry sun (low cloud) speeds drying through the existing cloud term.
- Snow track: traffic clears the line slowly (`snow_clear`) and packs what stays (`pack_gain`); the side keeps loose snow. Shaded ice spots
  (`surface.ice.spots`, a list per track, fractions of the lap, one 45 m section each; only where that track paints ice on the road) freeze when the track is cold and wet/snowy and melt in a thaw or under traffic.
- The grip a kart feels is the weather's own `gameplay.update` computed from its band's numbers into a per-kart scratch table, then applied by the
  unchanged `weather_gameplay.apply`. A locked road (developer override) is the global table. Dry weather and lane-less sessions are untouched.
- Tyres read the same table: the fit of a compound is computed against the local road, so a dried line favours SPEED while the wet side
  favours RAIN; overtaking off-line on a damp road costs real grip.
- On the ice of a Frostfire frost zone the fitted set fits as its compound's `ice` value says, under any sky ([grip-contract](grip-contract.md)).
- The forecast error blurs how much snow is coming, never invents it: a sky that leaves no snow is read as such.
- Visual = grip: puddles fill and empty with the wetness of their own section/lateral place, the tyre-mark ribbons are decided from the kart's
  local numbers, the HUD road line reads `LINE DRY/SIDE DAMP` from the same section. **Not done:** a dedicated shader layer that paints the dry
  line itself (the world shader still draws the global wetness; the existing ribbon marks show where karts dried the road).

## Feature 3 – strategy model for twelve drivers

`pit/strategy.lua` (decisions), `pit/rejoin.lua` (arithmetic), `ai/pit.lua` (entry point `decide`, the old `think` stays as baseline).

Per decision a driver computes, with noisy beliefs:

- `stay` and `pit` cost in seconds over the remaining laps from the grip curve, damage, the compound's fit to the believed road, the lane loss,
  queue (`queue_cost` above `queue_free` busy bays) and traffic at the rejoin point;
- an **undercut** bonus (a rival ahead within `undercut_gap` seconds on a worse set), a **cover** bonus (a rival behind could do it), an **overcut** discount
  (a rival ahead is in the lane: it works through the gap table, where a racer in the lane still owes its share of the stop - `rejoin.gaps`; the explicit `OVERCUT` branch of `strategy.evaluate` is not reached, see `docs/engineering/gameplay-sprint-5/11-open-issues.md` O-72), a **track position** penalty (a stop would cost `track_position_places`+ places on a set that still carries),
  a **weather gamble** (the believed forecast changes the best compound; bold drivers trust it more);
- rivalry (`rival_boost` when the other car is a rival with a grudge), patience/risk/stubbornness in the decision margin plus a seeded margin noise.

It runs on a slow clock: a new lap, a weather keyframe, new damage, somebody else's stop, every 10 s. No per-frame work
(`tests/strategy.lua` counts evaluations). It never writes a kart field (`tests/strategy.lua`), so drivers differ only in what they decide.
Warm-Up runs on one set unless the damage is serious; the last lap belongs to the track; there is no forced stop anywhere.

The lane loss is **measured**: every finished stop updates `session.pit_stats.loss` (lane time minus the racing time of the same distance);
before the first stop the per-track estimate in `tactics.pit_loss` is used. These are measured values, last taken on 2026-12-23 (17.0 / 21.5 / 22.0 / 18.0 / 18.0 s for Iron Chorus,
Razorline Riot, Cathedral of Ash, Machine Reign, Frostfire Run; `tools/validation/pit_tactics_probe.lua loss`: 30 stops, 16.4 to 22.8 s). Measure again whenever a pit lane, the
service or the racing pace of a track changes: the values of Sprint 5 S5-18 (14.0 to 15.0 s) had become 3 to 7 s too low, the estimates before that (24 to 30 s) were 10 to 15 s too high.

## Feature 4 – pit crew

Gameplay: the **crew chief's release check** in the lane machine (`manager.release_clear`). After the service the chief looks for `release_check` seconds and lets the racer go only when no one
is rolling through the lane within `release_clear_behind` m behind or `release_clear_ahead` m ahead of the bay; a busy lane holds the racer for at most `release_hold_max` s (no softlock). The HUD says
`CHIEF CHECK` / `HOLD - LANE BUSY`. Rubber is fitted at 74 % of the service exactly as before; the wheel swap, tool/wrench sounds and the pit camera from [pitstop.md](pitstop.md) are unchanged.

Figures (2026-11-09, live Blender MCP, editable scene `assets/blender/pit-crew-chief.blend`; the earlier `pit-service.blend` is kept unchanged):

- **Technician rebuilt** (`assets/processed/pit/pit-technician.glb`): rounded forms instead of boxes - helmet shell with visor, comm pods and mic boom, a simple face (eyes, brows, nose, mouth), neck, shoulder pads, chest stripes and zipper, belt, tapered arms and legs with joint spheres, elbow and knee pads, gloves, boots with soles and ankle stripes. Same 16-bone skeleton, same rest pose and joint positions,
  same material contract (`Surface`, vertex colours), the three baked service clips unchanged (the old file is kept at `build/scratch/pit/backup/` only locally). The impact wrench is the original mesh.
- **Crew chief added** (`pit-chief.glb`, `chief.model/.go/.factory`, generated `pit_chief` factory): white suit, hi-vis bib, white helmet, the same face and comm kit, an original signal board (green face to the kart, red away) weighted to the right hand, impact wrench removed,
  arm chain parented for posing, three baked clips `chief_ready`, `chief_check` (looks along the lane, points at the kart), `chief_release` (sign up, free arm pointing down the lane). `racers/service_motion.chief_clip` maps the service state to the clip
  (ready while the kart arrives and is served, check after the step-back or while held, release once). One chief per nearby service (the existing limit of two services applies); position and heading are fixed per service.
- Registered in `assets/licenses/registry.json` (`riff-pit-service` now points at the shared editable scene, new `riff-pit-chief`), CC0, hashes recorded.

Checked: Blender renders of both figures (front, side, back, three-quarter and several frames of the crouched service clip), GLB structure (16 joints, `COLOR_0`, material `Surface`, expected clip names), `./tools/defold build`, and a real engine recording of a full pit stop
(`tools/devlog/capture_pit.py`, `--lossless-rgb`, pit camera, 1280 x 720): `docs/images/pit-strategy/pit-crew-service-v2.png` (service) and `pit-crew-release-v2.png` (the chief with the sign beside the garage wall, wheels changed).
The GLBs use the project's surface response codes in `COLOR_0` alpha (skin .625, hair .25, satin suit .75, matte pants/boots/gloves 1, metal visor/comm/pole .5, emissive sign faces 0) and pass `tools/validation/art_quality.inspect` (no warnings, 3687 / 3607 triangles).
**Not claimed:** the 90/100 reference score (no approved reference art for the crew exists, so no reference comparison was made); the figures are rigid-skinned sections, so deformation at joints is that of the existing rig; technicians still slide to their wheels (no walk clip);
the chief stands at a fixed spot beside the bay and may overlap the pit-wall dressing; a systematic clipping / floating-tool / foot-contact review of the full 10-step sequence was not done; no front/side/back QA pass against the Mika/Riff Runner bar.

## Feature 5 – pit assistant

`pit/advisor.lua` (`advise` for the message, `assist` adds the entry notice and the estimate), HUD `present.lua` + `w_pit.lua`.

Messages: `TYRE DAMAGE - PIT ADVISED`, `RAIN|FROST|SPEED TYRES RECOMMENDED`, `PIT RECOMMENDED`, `TYRES WORN`, `PIT ENTRY APPROACHING`
(with metres), `STAY OUT - FINAL LAP`. Second line: `EST. REJOIN P7-8` and, since UI sprint 2, package 10, the rubber as a gauge (six segments and the percentage) at its left end. The rejoin range comes from `rejoin.estimate` (real gaps,
measured lane loss ±15 %, racers already in the lane counted with the time they still owe). A message is shown for `assistant.hold`
seconds, then the plain rubber line returns; it comes back once per lap while it holds. Text is at least 18 px (HUD token floor).
**A message is a recommendation, never an obligation**: the game has no mandatory stop. Since package 10 the HUD says so in words: a kicker row above every message that is about a stop reads `OPTIONAL` and names the button that
answers it in the person's own binding (`T: PIT`, `LEFT FACE: PIT`); `STAY OUT - FINAL LAP` is `ADVICE` and names no button. A stop that was asked for (`PIT_REQUESTED`) shows `PIT ENTRY APPROACHING` with the metres and the estimate (the assistant computed this
state all along, but the corner never read it) and `T: CANCEL`. Details: `docs/engineering/ui-ux-sprint-2/08-hud-improvements.md` Teil C.

## Feature 6 – tyre damage

`pit/damage.lua`, `tyres.lua`. Causes (all event-driven, no dice): hard wall or kart collision (closing speed above `collision_min`),
a very heavy landing (above the strongest risk ramps' own landings, `landing_min`), a trackside hazard hit, a failed shortcut, rough ground
(only outside authorised shortcut routes, after a grace time, capped per set at `scrub_cap` which is below the pit threshold),
overload on a nearly spent set. Effects: grip, slide stability, steering and wear (capped by data, the kart stays controllable); repaired only by the
service. The AI sees `kart.tyres.damage` and pits at `pit_threshold`; nothing is different for the AI.

### Next set chosen by a human (added after the first report)

Once the lane has the racer (before the stop) a press of the existing pit button no longer cancels: it picks the **next compound the track offers** (`manager.cycle_pick`, rain track
SPEED -> RAIN, snow track SPEED -> FROST). The HUD second line reads `NEXT SET RAIN` and the kicker row above the lane line names the person's own button (`T: CHANGE SET`, `LEFT FACE: CHANGE SET` on a controller; since UI sprint 2, package 10 - it said the placeholder `(PIT KEY)` before) (default: the call the service would make, refreshed once a second); the service fits
the pick (`p.pick`), otherwise the racer's own call. Before the lane mouth the second press still cancels. AI drivers have no such button. `tests/pitstop.lua` (165) covers cancel-before-lane,
cycling, the fitted compound and the AI case; the HUD line was not captured in an engine run.

## Pace coupling (why a stop can pay at all)

Measured with the lap harness on Iron Chorus (solo AI, pinned set): before this work a completely spent set (−34 % grip) changed the lap
time by **+0.3 s** of 87 s, i.e. wear was free and no strategy could exist. `tyres.pace()` now also turns the loss of a set into a top-speed and a traction
multiplier (`pace_speed`, `pace_traction`), identical for every kart. Measured afterwards (second lap, pinned condition, fresh = 86.4 s):

| condition | +s / lap |
|---|---|
| 0.60 | +0.25 |
| 0.45 | +1.4 |
| 0.30 | +3.9 |
| 0.15 | +9.0 |

The strategy model uses the fitted curve `lap_time × 0.92 × L²` (L = total grip loss), which reproduces these rows.

## Feature 7 – Riff Rewind strategy highlights

`rewind/tactics.lua` (+ labels/scores in `rewind/config.lua`, hook in `detect.lua`). It records nothing of its own: events and a few scalars
choose the scene, the existing bounded recorder (ring buffer, ≤ 6 clips, 16 MiB budget) keeps it, storage stays opt-in. Kinds: `undercut`,
`overcut`, `gamble` (weather call that gained places 30 s after the rejoin), `bad_stop`, `damage_loss`, `tyre_pass` (last-lap pass on fresher
rubber), `rival_split`. Another author's `rewind/strategy.lua` (fast-service and position-gain marks on the `pit` clip) works next to it.

## Balancing values (all in `pitstop.json`)

| area | value |
|---|---|
| tyre wear | `base_wear` 0.0008 / s (was 0.0011), grip loss curve 0 / 0.10 / 0.22 / 0.34 / 0.46 at condition 0.70 / 0.50 / 0.30 / 0.15 / 0 |
| compound fit | `fit_slack` 0.15, `fit_loss` 0.22; ideals SPEED wet 0.15 snow 0.00, RAIN wet 0.70 snow 0.15, FROST wet 0.35 snow 0.55; SPEED has no tread: `snow_rate` 0.48 per unit of snow, no slack, up to `snow_cap` 0.14; on a frost zone's ice `ice` SPEED 0.67, RAIN 0.75, FROST 0.93 |
| pace coupling | `pace_speed` 0.55, `pace_traction` 0.85 (top speed / traction multipliers from the total grip loss) |
| strategy model | `pace_quadratic` 0.92, `position_value` 2.2 s, `undercut_gap` 4 s, `decision_margin` 1.5 s, `delay_hysteresis` 1.0 s (x 0.3..2.5 by temperament), `eval_spacing` 0.05 s, lane loss estimates 24 / 29 / 30 / 28 / 28 s (Iron Chorus / Razorline / Cathedral / Thunderforge / Frostfire), learned per race |
| damage | collision >= 11 m/s (full at 22), landing >= 17.5 m/s (full at 24; authored landings measured 9.2-15.9 m/s), hazard 0.20, failed shortcut 0.10, scrub cap 0.12 per set, overload below 12 % condition; grip -22 %, slide -16 %, steer -10 %, wear +120 % at full damage; warn 0.18, serious 0.40, AI pit threshold 0.30 |
| lane | `request_distance` 100 m (AI commits near the mouth; 150 m until Sprint 6 P01, see pitstop.md), `queue_wait_max` 20 s while the bays are served, `release_check` 0.5 s, `release_hold_max` 3 s |
| surface | sections 45 m, 4 Hz; line gain 0.8, side drying 0.8, traffic drying x1.8, roofed drying 0.5, traffic +0.04 / s on the line (decay 0.004 / s), snow clear 0.0035 / s, ice on six sections of the lap, all on Frostfire's painted ice (four on the lake, one on the shelf, one on the glaze; until Sprint 6 F05-T14 at 17 / 52 / 81 % of the lap) |

Race length vs wear (Iron Chorus, 0.108 -> 0.079 spent per lap after the change): Warm-Up (3) and Opening Act (5) never need a set, Headliner (7) is the first race where a stop can pay,
Encore (9) and Legendary Set (11) run the rubber down to the steep part of the curve.

## Test results (what was actually run)

Pure Lua (`RIFF_QA_LUA='luajit -joff'`, standalone, this repository state):

| suite | result |
|---|---|
| `tests/surface_lines.lua` | 61 assertions (line vs side wetness, smooth edge, traffic drying, roofs, snow clearing/packing, ice, locked road) |
| `tests/forecast.lua` | 21 (determinism, error grows with lead / shrinks with skill, convergence, hit rate 87.5-97 % of 200 seeds per track, no FROST on a rain track) |
| `tests/tyre_choice.lua` | 2221 (panel content, pre-selected recommendation, one step per push, lock at start, 12 AI choices with reasons) |
| `tests/tyre_damage.lua` | 22 (causes, thresholds above authored landings, cap, repair only by a new set, shortcuts never scrub) |
| `tests/strategy.lua` | 33 (worn/fresh, last laps, Warm-Up, measured loss, rejoin arithmetic, track position, undercut, believed rain, temperament spread over >= 3 laps, one evaluation per stamp and per clock slice, no writes to karts) |
| `tests/tactics_highlights.lua` | 24 |
| `tests/pitstop.lua` | 156 (existing machine + chief check, moving queue, unserved visits) |
| `tests/hud_ui.lua`, `weather_gameplay`, `weather_dry_identity`, `weather_ai`, `weather_isolation`, `weather_puddle_ai` | pass (dry road is bit-identical, fairness holds) |

Full-field races through the real runtime on analytic ground (`tests/strategy_races.lua`, seed 731; stops 0/1/2+ = drivers with that many served stops):

| scenario | race | result |
|---|---|---|
| 1 dry Warm-Up | Iron Chorus 3 laps | 0 stops, all 12 finish |
| 2 changeable | Razorline 5 laps, two showers (peak wet 0.85) | 0 stops (a 29 s stop does not pay over 5 laps), all finish - **no AI reacted to the weather here; this is the result, not a proof of the weather logic** |
| 3 Headliner | Cathedral 7 laps | 6 stops (6 none / 6 one / 0 two), reasons DAMAGE 3, TYRES 2, UNDERCUT 1; first stops in laps 1-3, max 3 in the lane |
| 4 Encore | Thunderforge 9 laps, wet day | 12 lane visits: 11 served + 1 unserved (approach/queue timeout); 1 / 11 / 0 stops; 6 drivers in the lane at once, all 12 finish |
| 5 Legendary | Razorline 11 laps, rain front | 13 served stops (1 / 9 / 2), 10 of them weather-driven, 8 drivers in the lane for 6 bays, 0 unserved, all 12 finish |
| 5b snow | Frostfire 9 laps, heavy snow | 12 stops (1 / 10 / 1), all served, a `damage_loss` highlight kept |
| 6 damage | Iron Chorus 9 laps, scripted 22 m/s wall hit on driver 7 | damage 0.50, repaired by the stop (`damage_repaired`), final damage 0.00; 6 stops in total |
| 7 simultaneous stops | Legendary / Frost | up to 8 (Legendary, 6 bays) and 10 (Frost, 8 bays) racers in the lane at once, no deadlock, lane loss learned 15-20 s |
| 9 Rewind highlight | all races | `tyre_pass` clips kept in the races with stops (headliner, encore, legendary, damage; frost kept `damage_loss`); `damage_loss` appeared in an earlier run; undercut / overcut / gamble / bad stop are covered by `tactics_highlights` and **did not appear among the kept clips of these races** |
| 10 performance | `weather_perf`, micro-benchmark | local surface 0.023 ms per tick for 12 karts (0.14 % of a 16.7 ms frame); one full strategy evaluation 0.26 ms, served one per 0.05 s |

Full-field Rewind matrix on all five tracks (3 and 11 laps, weather on, `tests/rewind_matrix.lua`): every race finished, replay buffers peaked at 7.2 MiB (budget 16 MiB).

Engine: `./tools/defold build` OK; `./tools/defold smoke` -> `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`;
HUD screenshots with a real engine at 1280 x 800 (`./tools/defold hud-shots --sizes 1280x800 --cases tactics`, `build/evidence/hud/1280x800/tyres-*.png`): the grid panel renders
(SPEED/RAIN cards, RAIN pre-selected on Iron Chorus in heavy rain, SPEED on Razorline in clear weather with `EARLY RAIN? 25 % ... (EST.)`), and the in-race tyre line reads `RAIN 100 %` / `FROST 99 %`.
One of five capture attempts crashed inside the engine with a swapchain error on the nested Xwayland display (`vkWaitForPresentKHR failed`, then `__assert_fail`); the identical run passed on retry.

## Open items and not verified

- Feature 4 visuals: see the *Feature 4* section for what is and is not claimed (no 90/100 score, no systematic clipping review, no walk clips, no IK).
- The dry racing line is not painted by the world shader (grip, puddles, tyre marks and HUD words follow the local numbers; the road surface itself is still shaded by the global wetness).
- AI cornering speeds still read the race-wide road (`ai.weather`), not the local one; off-line passes on a wet side therefore cost grip but are not planned around.
- The co-op HUD has no tyre panel or tyre line at all (both humans start on the recommendation); the in-lane next-set choice below is solo-HUD only.
- AI stops in Headliner on Cathedral cluster in laps 1-3 (flat cost curve + damage + undercut bonuses): plausible but earlier than a human would plan; a "no voluntary stop in lap 1" rule was not added.
- Stop clusters occur (11 drivers in one lap in the Encore run): covers and undercuts chain. Unserved queue visits are rare (1 in 18 in the Legendary run) and retried after `retry_wait`.
- Pace-per-grip, the lane-loss estimates and `pace_quadratic` come from a solo-AI lap harness on Iron Chorus and the earlier documentation; they were not measured on a human, on a GPU build or on the other four tracks.
- The Steam Deck was not available, only the 1280 x 800 window size was checked.

## Final verification

After the last code change: `RIFF_QA_LUA='luajit -joff' ./tools/validate` finished with exit 0 (all Lua suites including `tests/tracks.lua` over five tracks, 288 Python tests OK), and the scenario
script was re-run on that code for Headliner, Encore (Thunderforge: all 12 finish, 11 served stops + 1 unserved visit) and Legendary, plus the dry Legendary field race on Thunderforge
(the non-stopping driver now finishes in 1124 s). The last fixes were: `pace_loss_cap` / `overload_cap` / `damage_urgency` (a driver who never stops is slow, never stranded), the lane
`approach_timeout` (a kart had stood in `PIT_APPROACH` for ~170 s) and finished karts no longer colliding with racing karts (`race/contact.lua`).
Also re-run on that final code: `./tools/defold build` (exit 0), `./tools/defold smoke` (`RUNTIME PASS`) and the grid-panel captures at 1280 x 800:
![RAIN recommended, Iron Chorus heavy rain](images/pit-strategy/tyres-rain-grid.png)
![SPEED recommended, Razorline clear](images/pit-strategy/tyres-dry-grid.png)
![FROST recommended, Frostfire heavy snow](images/pit-strategy/tyres-snow-grid.png)

Not re-run on that final code: Dry Warm-Up, Changeable, Frost and the damage scenario (their last runs were one code revision earlier) and the Rewind matrix (earlier code).

## UI check (2026-11-09, real engine at 1280 x 800, `./tools/defold hud-shots --sizes 1280x800 --cases assist,tactics`)

What was looked at, and what it found (all fixed):

- **Grid tyre panel** - plain and small at first; now: coloured forecast chips (`EARLY DRY ~..%`, `MID RAIN? ~25%` ... the `~` marks the estimate), cards in compound colours (SPEED amber, RAIN blue, FROST ice) with the selected one filled, a gold underline and `RECOMMENDED` under the recommended one,
  hint `~ ESTIMATE - STEER < >` (or `~ UNSURE`). Hidden together with the Groove meter and speed numeral (exclusive clusters), so it never overlaps them. Screenshots: `docs/images/pit-strategy/tyres-*-grid.png` (frozen scripted grid sessions `grid_rain|dry|snow`, deterministic).
- **Pit assistant** - the first real-race look showed **no message at all**: the 5 s hold started on the grid (where the corner is hidden) and later ran on the session clock, which jumps at the start (it follows the music). Now the hold starts at GO and runs on the HUD's own steady clock;
  a message that flickers away keeps its remaining hold. The text also stood outside the dark backing of the corner (unreadable over a bright road): the corner now gets its own, larger backing while the assistant speaks (`layout.scrim` BR, extent 240 x 140), PLAN is amber instead of red, the second line carries only the estimate (`EST. REJOIN P6-12`). Screenshots: `hud-assist-rain.png`, `hud-assist-dry.png` (scripted racing sessions `assist_*`; the real-race path is logged by the new `HUD_PIT` marker).
- **Lane lines** (real stop with the HUD on, `pit-service-hud.png`, `pit-approach-hud.png`): `BOX 01 / SERVICE 44%` with `FITTING SPEED` below, `BOX 01 / MIKA BLAZE` with `NEXT SET SPEED (PIT KEY)` on the approach (since package 10: `NEXT SET SPEED` and the kicker `T: CHANGE SET`). The long `SERVICE .. / SPEED 100%` line was split into two short lines.
- **HUD node budget**: the probe's budget of < 200 GUI nodes was exceeded (200) by the extra lines; the shadow duplicates were removed (the backing gives the contrast). Later the owner lifted the GUI node budgets altogether: `hud.gui` `max_nodes` is now 1024 and the probes assert < 1000 (a safety net, not a design limit); the shadow duplicates were not brought back. Other budgets (FX particles, replay memory, crew cap) are untouched.
- **Replay labels**: `TYRE DAMAGE COST PLACES` (23 characters) was longer than every existing label (max 19) and is now `DAMAGE COST PLACES`; a test keeps all new labels at 19 characters or fewer.
- **Game-like HUD pass (2026-11-09, owner: "not hidden in boxes, really game-like")**: the navy corner plates are gone. Instead (all in `game/ui/hud`, documented in `docs/hud.md`): big italic numerals with a dark outline and a stack of accent-coloured layers behind them (position, race time, speed, riff score; `ui.text` `depth` + `ui.extrude`), **leaning tags, stripes and segments** (the `LAP` tag, three accent stripes under the position and the times, the 16 speed segments that rise and glow when lit, the ten Groove segments with a halo), a **mini-map ribbon** with round dots and a pulsing player ring, a **very soft pool of shadow** instead of a plate (`tokens.pool_alpha` .34) and a **leaning dark band** only where information must stay readable (the tyre choice panel, the assistant and lane lines). New `game/ui/hud/shapes.lua` generates the textures at runtime (no assets, nothing to register); `tests/hud_shapes.lua` (53 assertions) checks borders, premultiplication, coverage and the lean. Captures: `build/evidence/hud/1280x800/{weather-*,assist-*,tyres-*-grid}.png`. Found while doing it: the first soft pool read as a grey box on bright snow (alpha .58 and a narrow feather) - it is now much fainter and wider; the probe's `HUD_NODES` check raced the engine's log (`SHELL_STATE RACE` also matches `RACE_LOADING`) and now waits for `HUD_NODES` itself.
- **Not checked visually:** the Rewind replay screen with the new labels, the in-race tyre line when damaged (`SPEED 64% / DAMAGED`), the local road line (`LINE DRY/SIDE DAMP`) on a drying road, 1920 x 1080 / 4:3 windows (layout tests cover them), a controller, and the Steam Deck.

## Files

New: `game/core/pit/{forecast,choice,rejoin,strategy,damage}.lua`, `game/core/weather/lines.lua`, `game/core/rewind/tactics.lua`,
`game/ui/hud/{w_tyres,w_map}.lua`, `tests/{hud_map,surface_lines,forecast,tyre_damage,tyre_choice,strategy,tactics_highlights,strategy_races}.lua`.
Changed: `game/content/foundation/pitstop.json` (+ generated lua), `pit/{manager,tyres,advisor}.lua`, `ai/pit.lua`, `main/runtime.lua`,
`weather/{gameplay,puddles}.lua`, `render/weather_marks.lua`, `rewind/{config,detect}.lua`, `ui/hud/{hud,layout,present,preview,w_pit,w_speed}.lua`, `ui/hud.gui`,
`tools/validation/{foundation,validate}.py`, `tests/pitstop.lua`.
