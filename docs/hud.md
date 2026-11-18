# In-race HUD

Solo and Co-op race HUDs for Riff Racers. Both use the pure Core colour roles and cached native drawing helpers.

Look (arcade, not boxes): big Lato Black Italic numerals with a dark outline and a stack of
world-accent layers behind them, leaning tags and bars that follow the italic font, glowing
speed and Groove segments, a continuous mini-map ribbon with round dots, and only a very soft
pool of shadow (no plate, no hard edge) behind each corner. White/cyan readability, the world
accent as decoration only (extrusions, stripes, tags, the equalizer stub, kickers), small
music motifs. State colours are fixed across worlds so a state always reads the same
(warm = Groove building, cyan = Amplify ready, magenta = Amplify active, coral = lost
place / wrong way / final lap, gold = first place / new best).

The Solo model resolves its decorative theme once per session reset. Core status roles and the existing HUD scrims stay fixed.
`tokens.accent` keeps its compatibility API and shares the shell colour derivation; see [World-Theming](ui-fourth-iteration.md).

## Architecture

```
session (game.core.session.current)      read-only polling, shared_state=1
   └─ game/ui/hud/model.lua   step(m,session,ctx) -> v     pure Lua, headless-tested
        ├─ triggers.lua       edge detectors diff the session against m.prev, push callouts
        ├─ callouts.lua       two-lane priority queue (main + info), clock driven
        ├─ derive.lua         ordinal, clock text, lap state, rival gaps, guidance, wrong-way
        └─ present.lua        builds the per-frame view table v (allocated once, reused)
   └─ game/ui/hud/hud.lua     scene controller: anchor groups, soft shadow pools, intro slide, widget loop
        ├─ ui.lua             item wrappers: set text/colour/position/scale only when changed;
        │                     `ui.shape` boxes with generated textures, `depth`/`extrude` stacked text layers
        ├─ shapes.lua         runtime textures (soft pool, leaning slant/tag/bar/seg, disc, ring, halo); no assets
        └─ w_*.lua            widgets (draw only): position, rivals, debug, times, groove,
                              speed, map, pit, tyres, callouts, guidance, start, finish
```

`game/ui/hud.gui` is only a skeleton (fonts, material, `max_nodes: 1024`); every node is
built at runtime. The race collections still reference `/game/ui/hud.gui`, so the generator
(`tools/asset_import/presentation_assets.py`) is unchanged. `game/ui/hud.gui_script`
decides visibility and feeds the live session. It reports the combined Solo/Co-op node count in development probes.

Rules the design relies on:

* **No gameplay logic is duplicated and none is written.** The model only reads
  `race.drivers[i]`, `karts[i]`, `track`, `world`, `assists`, `routes`, `scoring`, `entries`
  and the session bus. `game/core/**` is untouched.
* **Everything is derived from the session and one clock.** Widgets keep no animation
  state; there are no `gui.animate` calls or timers, so a reset leaves nothing running.
* **The clock is wall time**, not the race `dt`: the race proxy time step is 0 while
  results are classified, and the finish card must still animate. Frame `dt` is clamped to
  0.1 s, so under very low frame rates the HUD clock runs slower than real time.
* **Session identity.** A new session table (retry, R restart, next track) or a race clock
  that ran backwards resets the model: callouts, the finish card, the intro clock and the
  personal-best baseline are all re-initialised, and nothing fires on the first frame.
* **Entrant id.** `model.step` takes `ctx.entrant` (default: the first human) so a future
  co-op HUD can reuse the model per player.

## Visibility

`hud.gui_script` hides the HUD while `session.shell_reveal` is set and on the screens
PAUSE, HELP, RECONNECT, RESULTS, RACE_LOADING and RACE_INTRO, and whenever `state.pause_ui` is set (Settings and
Driving Assists opened from Pause). **Solo stays visible in
RACE_FINISH**: the HUD owns the finish card and `game/ui/race/screen.lua` draws nothing for
solo there. Co-op still hides the HUD in RACE_FINISH and keeps the old shell overlay.
Returning to the same session after a pause only re-fades for 0.15 s; a new session plays
the full staggered intro. `racing.showcase` / `racing.preview_capture` still disable the HUD.

## Layout

All nodes live under one `ADJUST_FIT` root in the 1280×720 canvas. Seven size-0 anchor
groups are re-placed from `game/ui/hud/layout.lua` when the window changes, so corner
clusters pin to the real window edges (ultrawide and 4:3 included) and centre clusters stay
on the canvas centre. Safe margins are 52 (x) and 38 (y). Layout bounds are computed with the actual 90/100/120 % scale.
At enlarged scale, centre callouts and the finish card shift slightly apart to retain their safe separation.

| Group | Contents |
|---|---|
| TL top-left | Position numeral (big, accent extrusion, scale spring + colour pulse on a change), ordinal, "/ N", three leaning accent stripes with a small equalizer stub, **LAP n / N** (a leaning LAP tag, FINAL in warn on the last lap), rival strip (name + approximate gap ahead/behind) |
| MM right, middle | Mini-map (105 units; at the left edge and 140 units until UI sprint 2, package 09; on the grid it stands above the tyre panel (`layout.map_grid_dy`) or is hidden until GO where there is no room, 110 % and more in 16:9 windows): the track as a ribbon with a dark under-stroke, start bar, rivals as round dots, the player as an accent ring with a pulsing halo (north-up, outline sampled once per track) |
| TR top-right | Weather and road state, plus **TIME / LAP / BEST**: the race time is the hero (accent extrusion), whole part right-aligned, ".cc" pinned so the decimal point never moves; from 10:00 on the label column (TIME / LAP / BEST) slides left by what the extra digit needs (`layout.times_label_x`, at most to `layout.TIMES.reach`; the numerals keep their size); NEW tag on a new best; three leaning stripes |
| BL bottom-left | Groove meter (ten ascending, leaning segments that glow while lit, Amplify cost marker at `cost/max`, time bar for Amplify or boost), RIFF score in big numerals + STYLE, drift pips + label, Groove feed |
| BR bottom-right | Speed numeral (accent extrusion, cyan while boosting), unit beside a 16-segment rising speed bar (accent, amber, red; cyan when boosted; lit segments glow), OFF TRACK (left of the numerals, `layout.OFF_GAP` = 8 units away, so it stays inside the cluster at 100 km/h and more), the pit/assistant lines on a leaning dark band: up to three rows (UI sprint 2, package 10) - a kicker row (`OPTIONAL` / `ADVICE` and the pit button's own word, only while a recommendation or a request is up), the message (or the rubber line `SPEED 84%` with a six-segment gauge beside it), and the second line (the rejoin estimate with the rubber gauge and percentage at its left end); the plain rubber line stands on its own one-row dark backing (`layout.PIT_ROW_BAND`) |
| TC top-centre | Main callout lane (tag, title, sub, optional progress bar, flank bars with equalizer ticks), info lane (sections, checkpoints), the start card |
| BC | Guidance arrow + distance (only with the track-guidance assist), route captions; sits just above the player's kart |
| C centre | Countdown digit, GO!, three start lights, ready/paused prompt, finish card |

Contrast uses the thick text outlines and drop shadows plus one very soft pool of shadow (`shapes` "soft",
no hard edge, `tokens.pool_alpha`) behind each corner; only information-heavy parts (the tyre choice
panel, the assistant lines) get a firm leaning band. The pool follows the cluster size, so the timer/weather and
Groove areas shrink when their optional lines are absent. Weather and road labels use 18 canvas units, and their geometry is shared with the
layout checks. `hud/weather.lua` supplies the same state/road words to Solo and Co-op.
Callout titles, subtitles and flank decorations have explicit width limits.

## Data sources

| Shown | Source |
|---|---|
| Position, N | `race.drivers[id].position`, `#race.drivers` (debounced 0.12 s) |
| Lap / laps, FINAL | `d.laps`, `track.laps` (same predicate as the audio final-lap cue) |
| TIME | `race.elapsed`, frozen at `d.finish_time` |
| LAP | `race.elapsed - d.lap_start`; holds the completed lap time for 2 s |
| BEST | `min(stored best lap, d.best_lap)` |
| Stored best | `state.settings.records[track_id].overall.{best_lap,best_total}`, **snapshotted when the session first appears** (results can commit in the same frame as the finish) |
| Rivals | `race.drivers` at position ±1, `session.entries[i].display_name`, gap from gate distances (`derive.meters`) divided by the chaser's speed |
| Groove / Amplify / boost | `kart.groove`, `kart.remix_time`, `kart.boost_time`, `world.groove.maximum`, `world.remix.{cost,duration,name,enabled}` |
| Drift pips | `kart.drifting`, `kart.charge`, `tuning.drift_tiers` |
| Guidance | next gate position vs `kart.yaw`; positive bearing = target to the left (steer left increases yaw); arrow rotates counter-clockwise for a positive bearing |
| Wrong way | forward velocity against `track.points[d.node].yaw`, the same test as `score.valid` |
| Recovery | `recovery` event on the session bus (counter per entrant), `kart.stuck` for the auto-recovery countdown |
| Rubber (gauge, percentage, DAMAGED / SERIOUS) | `kart.tyres.condition` (1 = new, 0 = spent), `kart.tyres.damage`; the gauge changes colour at `pitstop.assistant.plan_condition` (amber) and `recommend_condition` (red), the lit count and the number carry it without the colour |
| Pit recommendation (OPTIONAL / ADVICE, the button) | `core/pit/advisor.lua` `assist`; the button word is the person's own binding for the device in use (`hud/keys.lua`, `ctx.pit_key` from `kart.input_preferences.binding_map()` and the first racer's device slot) |
| Weather change | `session.banners` (`weather.announcement`: `RAIN STARTING`, `SNOW STARTING`, `CLEARING`, ...) in the info lane, the weather line's state word and a short pulse; unchanged by package 10 |
| Accent | Shared `common/theme.lua` profile by `session.world.id`; existing per-track `environment.accent` only when the profile enables `track_accents` |

## Callouts

Two lanes, one visible per lane, queue of three. Higher priority preempts; queued news
older than 1.2 s (2.5 s at priority ≥ 70) is dropped; a cleared callout yields to anything;
a displaced sticky returns when the interrupter leaves; the finish locks both lanes.

| Callout | Lane | Priority | Shown |
|---|---|---|---|
| FINAL LAP (+ NEW BEST LAP tag, lap time and delta) | main | 80 | 2.0 s |
| LAP n / N (+ NEW BEST LAP) | main | 60 / 70 | 1.8 / 2.2 s |
| WRONG WAY / TURN AROUND | main | 65 | sticky, at least 1 s |
| BACK ON TRACK | main | 55 | 1.3 s |
| POSITION GAINED / LOST (+ rival name) | main | 50 | 1.5 s, after a 0.35 s stable change, never in the first 3 s, never after the finish |
| AMPLIFY READY | main | 45 | 1.4 s, 3 s cooldown |
| RIVALRY (`<NAME>` + `IS NOW A RIVAL` / `HOLDS A GRUDGE` / `WANTS PAYBACK`) | main | 48 | 2.2 s, 3 s cooldown; only when an AI racer's memory of the player escalates to level 3-5 (`rivalry_change` on the race bus, read-only) |
| TYRE DAMAGE (tag `TYRES`, title = the cause: `WALL HIT`, `COLLISION`, `HEAVY LANDING`, `TRACK HAZARD`, `FAILED SHORTCUT`, `ROUGH GROUND`, `WORN OUT`; sub = `DAMAGED` / `SERIOUS`) | main | 58 | 2.0 s, once when the set crosses the DAMAGED or the SERIOUS level (`tyre_damage` event of `core/pit/damage.lua`, this racer only); never for a hit below DAMAGED, never twice for a level, never while paused or after the finish. It says what happened, with none of the assistant's words; the state and the advice (`TYRE DAMAGE`, `TYRE DAMAGE - PIT ADVISED`) stay in the pit corner |
| STUCK / AUTO RECOVERY (progress bar) | main | 40 | sticky, only with the auto-recovery assist |
| Section name | info | 20 | up to 2.2 s |
| `<NAME> CALMS DOWN` | info | 18 | 1.8 s; a quarrel with the player ended (`rivalry_resolved`) |
| CHECKPOINT n / N | info | 10 | 0.8 s, 2.5 s cooldown, only with the guidance assist |

Wrong way needs 0.8 s of sustained wrong-direction travel to show and 0.35 s of correct
travel to clear (hysteresis), and is ignored when paused, airborne, finished or on a
special route.

## Start and finish

* **Start:** groups slide in and fade (staggered 0.08 s); the start card (world, track,
  "STARTING 1ST / 8, 3 LAPS") sits at the top centre and yields to any callout; the
  countdown digit punches in and settles; start lights fill amber and turn cyan on GO!.
  Direct-boot mode (`racing.boot_mode=race`) keeps "PRESS ENTER / START TO RACE".
* **Finish:** the one authoritative finish reveal for solo (the shell draws nothing over it; co-op keeps its
  "FINISH / n PLACE" overlay). Other widgets dim, FINISH punches in with accent flanks, then the place at hero size (`2ND`,
  display font, impact scale-in, tinted gold / silver / bronze on the podium), its trophy line (`SILVER TROPHY`, 1st to 3rd only),
  a chip when the stored best changes (`NEW BEST`, or `TROPHY UPGRADED` when an owned trophy is replaced; never for a worse
  podium and never for 4th or lower), a crowd line (`THE CROWD GOES WILD` / `IS ROARING` / `IS WITH YOU`, `KEEP THE RIFF GOING` below the
  podium), the time, and the NEW BEST TIME / NEW BEST LAP chips. Rows stack under the place and only the rows that apply take space; each lands
  one beat after the one above, so a podium finish is complete after ~1.4 s (4th place ~1.0 s). The app spends `coast_seconds` = 1.9 in
  RACE_FINISH before RESULTS, which hides the HUD; the RESULTS page then only settles the place instead of repeating the slam.
  The trophy and chips come from `campaign.judge(best_position, position)`, the same pure verdict `campaign.apply` stores, against the best
  finish snapshotted at race start (`ctx.profile`, the commit can land in the same frame as the finish). NEW BEST TIME / LAP mirror
  `results_flow.lua` (`record_broken`): no chip without a stored record. The centre cluster extent is 420 x 330 (`layout.extent.C`).

## Limitations (data the game does not track)

* Rival gaps are approximate (nearest-node resolution) and shown as `~1.8s`; core exposes
  no exact gap.
* No sector/split times, no lap-complete / overtake / checkpoint events on the bus (the
  HUD diffs state instead), and no accurate boost fraction (only the remaining
  `boost_time`; the bar normalises against the largest value seen since it last rose).
* The recovery event carries no reason, so its copy is neutral.
* The game computes no stop window and has no mandatory stop (a recommendation comes from the rubber, the damage and the road; `docs/pit-strategy.md`), so the HUD shows none: `OPTIONAL` is the truth, not a softening. There is no side or blind-spot warning for opponents in the game, so the HUD has none either.
* The mini-map (MM, `w_map.lua`) is north-up and static, with the track as a ribbon and the karts as dots; guidance (the arrow and the distance) is separate. Where the map stands relative to the road
  ahead is measured, not assumed: `./tools/defold hud-line-audit` (below) found its old place (left edge, 140 units) under the centre line of the next 70 m in 8-9 % of the sampled frames at 1280 x 800 and its present one in 1.8 %
  (docs/engineering/ui-ux-sprint-2/08-hud-improvements.md Teil B).
* HUD labels never render below 18 units: `hud/ui.put` floors the shrink-to-fit factor and truncates with `...` (see [ui-design-system.md](ui-design-system.md)).
* Co-op uses `derive.guidance` and `derive.direction_label`; positive bearing reads `< LEFT`, matching the solo arrow.

## Co-op

`hud.gui_script` disables the Solo root in Co-op and drives `coop/hud.lua` through the same
`new` / `visible` / `step` contract. Co-op reuses `hud/ui.lua`, Core colours, `derive` and shared
`hud/weather.lua` words. It has independent corner groups in each actual viewport, from the pure
`coop/hud_layout.lua`, with responsive 90/100/120 % scaling. Position/lap lead; time/weather,
Groove, score, feedback, guidance and speed retain their existing session sources.
Both views use `derive.race_time`: each player's time freezes at their authoritative finish time
while the remaining field keeps racing.
The weather/feedback backing shrinks when optional lines are empty. No extra Solo models, listeners,
queues or reward logic are created. Both roots coexist under the existing 256-node GUI limit;
development runs print `HUD_COMBINED_NODES` for their actual total.

## Tuning

* Positions and sizes: `layout.lua` (clusters, extents, scrim boxes) and the constants at
  the top of each `w_*.lua`.
* Colours and copy: `tokens.lua`. Timings and thresholds: `triggers.cfg` (`model.cfg`).
* The F1 debug overlay (`w_debug.lua`) must stay available.

## Tests and verification

Headless (in `./tools/validate`): `tests/hud_ui.lua` (tokens, layout at seven window sizes,
callout queue, derivations) and `tests/hud_model.lua` (every trigger, debounce, restart
and pause safety, the preview scenarios, and real AI races on every registered track: no
false WRONG WAY, FINAL LAP exactly once, finish card shown, no callout survives the
finish). These do not prove rendering.

Engine (`./tools/defold hud-shots [--sizes 1280x720,1920x1080,2560x1440] [--cases live,preview,drive,finish,weather]`,
screenshots in `build/evidence/hud/<size>/`):

* `live`: real shell route into a race: covered intro, countdown, GO, racing, pause/resume,
  retry (asserts `HUD_RESET` twice and the node budget).
* `preview`: scripted sessions (`racing.hud_preview=<race|start|callouts|wrongway|stuck|groove|finish>`,
  `game/ui/hud/preview.lua`) so every callout, the start sequence and the finish card can be
  captured, including the bright frostfire track and the red razorline accent.
* `weather`: actual sessions with forced clear, heavy rain, heavy snow and dark-world conditions,
  using the existing development weather API. Labels are checked against `HUD_WEATHER` markers.
* `drive`: autoplay laps with a shot every ~3 HUD seconds (guidance arrow vs the corner).
* `finish`: a full autoplay race; asserts one RACE_FINISH, the HUD finish card before
  RESULTS and no script error.

Development switches of package 09 (UI sprint 2): `racing.hud_preview=core_long | core_final | core_first` (twelve racers, up to eleven laps, a clock past ten minutes, a three-digit
speed with the OFF TRACK hint: the widest values the core HUD can show, from the live model and widgets, `hud/preview.lua` `CORE`), `racing.hud_off=1` (the HUD is built and never stepped or drawn: the
frame-time A/B of `docs/engineering/ui-ux-sprint-2/artifacts/hud-core/hud_ab.py`), `racing.hud_cost=1` (prints `HUD_COST frames=… mean_us=… max_us=…` every 5 s: the Lua time of model and widgets per frame, not the GUI drawing), `racing.hud_line_audit=1` with `racing.menu_probe=1` (`hud/line_audit.lua`: the road ahead of the player is projected through the real
race camera into the HUD canvas and counted against the content boxes of the corner clusters and the map; `./tools/defold hud-line-audit [--sizes ...] [--tracks ...] [--seconds N]` runs autoplay laps on
every track and prints the share of frames in which the centre line or either road edge of the next 70 m lies under each box, overall and in curves; marker `HUD_LINE t=... centre=... edge=... kart=x,y`,
the last field is the projected position of the player's own kart, the control of the projection; `RIFF_LINE_DRIVER=lap:novice|normal|main_fast|expert` drives the player with the lap-probe AI profiles instead of autoplay). `./tools/defold layout-shots --cases hud_core_long,hud_core_final,hud_core_first` audits the widest values in
the engine (text rectangles, overlaps, glyph heights).

Probe markers (printed when `racing.menu_probe=1`): `HUD_NODES n`, `HUD_RESET`, `HUD_CLOCK s`,
`HUD_START`, `HUD_DIGIT n`, `HUD_GO`, `HUD_CALLOUT kind`, `HUD_HOLD kind`, `HUD_FINISH`,
`HUD_WEATHER sky|road`, `HUD_COMBINED_NODES n`, `HUD_FINISH_HOLD` (the card is complete, age 1.6 s). Probes wait on these in HUD time: under Xvfb the engine slows down once
screenshots start, so wall-clock sleeps capture the wrong animation state.

Also run `./tools/validate`, `./tools/defold build`, `smoke`, `input-smoke`, `coop-smoke`,
`menu-smoke` and `menu-finish-smoke` after HUD changes (AGENTS.md).
