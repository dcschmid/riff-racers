# Competitive race AI

Difficulty capabilities live in `foundation/difficulties.json`, normalized driver
traits in `personalities.json`, and shared tuning in `ai.json`. `ai/quality.lua`
resolves them once per session. Difficulty changes braking execution, corner
execution, throttle timing, line accuracy, reaction/decision timing, attack,
defense, safety distances, consistency, shortcut/jump competence and recovery.
The Fans multiplier never changes physical performance. No kart is faster than the starter kart. Since 20 October 2026 the order of the field couples to the pace (`ai/pace.lua`, strength `rubber_band` per row, 0..1, shipped 1.0): a driver far behind the kart in front drives nearer to a flawless driver of the same kart, the leader of the race lifts a little when the pack is far behind it; nothing goes beyond a flawless driver and nothing is written to a kart (ai-pressure.md section 7).

The existing `ai/driver.lua` API orchestrates small modules:

- `path`: derive smoothed targets, curvature, road width and approach/apex/exit lanes;
  speed and corner severity determine look-ahead. No authored geometry changes.
- `speed`: the shared kart's speed-dependent steering curve, grip limits and a
  backward braking-distance envelope;
  low authored technical speeds remain safety hints, with skill-based execution
  headroom only where slope/curvature allow it. Moderate descents retain execution
  headroom; the steeper descent threshold preserves conservative safety hints.
  Continuous throttle/braking
   and controlled earned drifts improve exits. Flat route legs permit skill-based
   execution headroom within actual normal/earned-boost limits; dense alternating
   bends, steep legs and airborne entries keep their safety hints. Shared boost
   limits apply to everyone.
- `pace`: the gaps to the nearest unfinished kart ahead and behind in the running order (from the published standings, in seconds at a nominal 26 m/s); a chase moves the driver's execution traits toward a flawless driver, the head of the race lifts its throttle target by at most 12 %. Strength: `rubber_band`; 0 is the plain driver.
- `traffic`: reusable nearby-racer records at staggered 8–12 Hz, including humans
  and every AI. Track-local inside/outside and occupancy determine passing space.
- `special`: expected shortcut gain, risk, entry checkpoint, alignment, speed,
  traffic, position, race stage and seeded route choice. Normal/risk ramps choose
  once per approach; authored landing zones guide airborne steering. Existing ramp
   impulse, gravity, actual ramp exit and the complete air-gap chain derive required
    launch speed. An existing physical landing strip takes precedence over a later
    route-exit marker; its actual road height determines flight time. Planned large gaps
   plan boost-dependent gaps in the preceding half lap and reserve earned Remix
   rather than spending it on an earlier straight. Within the existing 120 m
   approach horizon, an unavailable or expiring boost vetoes the risky entry.
   The speed envelope includes required launch speed at authored air markers;
   a boost-dependent grounded approach previews the flight direction early.
   Narrow grounded corridor bends keep their constrained steering preview.
- `route_cost`: cache expected main/alternate travel times using authored speeds
  within normal kart limits. Exclusive physical pads and earned exit boosts add
  value; pads shared with the main route and overlapping durations are not counted
  twice. An explicit `ai_hint.time_gain` overrides the estimate.
- `mistakes`: seeded situation-weighted hazards under cornering, traffic, pressure,
  contact and route/jump risk. Most errors are brief hesitation, early braking or
  small apex misses; late braking is rarer. Cooldowns prevent cascades.
- `recovery`: heading correction, reverse/rejoin, then checkpoint-safe hard reset
  only when stuck. The shared safety watchdog remains active. AI hard resets incur
  a one-second actuation hold and never award checkpoint credit. Recovery clears
  only after sustained forward driving; reversing or briefly accelerating into the
  same obstacle does not erase the fallback timeout.

An attack commits to one side and target, holds a lane for a minimum interval,
and completes only after clearing the opponent. Occupied space, narrowing,
lost advantage, jump entry or timeout abort it. Defense selects an inside lane
before braking and holds one choice; overlap makes it yield rather than weave.
A yielding kart holds its own place across the road, clamped to the drivable edge
(2026-12-23). Pushed wide it used to hold a place beside the road, ran along the
shoulder and was set back after three seconds. The clamp sits in two places:
`traffic.lua` (each decision) and `driver.lua` (every tick, this one steers).
`tests/race_polish.lua` holds it.
Aggression reduces margins within a positive minimum wider than kart diameter,
holds position and attacks more often. There is no steering command toward an
opponent and no human-specific strategy.

The seeded grid varies physical spawn slots for every entrant, including humans.
Logical player/entrant IDs remain stable for input, cameras, HUD and rewards;
initial rank ties use the actual grid slot. Retry keeps the same seed and grid.

Technical Nova/Miles, aggressive Jax, defensive Ella, opportunist Kira and wild
Mika retain their personalities across difficulties. The full grid resolves twelve
distinct profiles: each existing character has a default and a trade-off variant.
Since the official roster ([roster.md](roster.md)) the twelve profiles are keyed by driver id in `personalities.json`
(one flat profile per driver; no variants) and carry over the calibration of the former default/variant pairs.
Trait weights retain differences at Legendary rather than converging on maximum
values. Production uses race seed + entrant identity, never
frame-rate randomness or repeated reseeding. `racing.race_seed=731` reproduces a race.
The old numeric world AI API remains supported for existing calibrated lap probes;
production difficulty races use the layered controller.

Routes continue to require ordered on-deck traversal and once-per-lap rewards;
alternate progress maps into the main track without granting gates. The AI follows
its next validated route leg while steering previews the next bend within the
corridor width. Speed-dependent entry commitment starts early enough to align before
the fork; the minimum steering preview avoids chasing tiny legs. It slows for tight corridor bends and does not mistake
a flared-mouth crossing for an intentional shortcut. Declined jumps at an overlapping
entrance reserve a free main-road lane before the mouth and launch lip; occupied
safe space makes an unaligned kart brake toward a stop before the entrance; a kart
already on the safe line continues following traffic. It first looks for another
free lane within that safe corridor, keeps a clear committed lane, and checks the
lateral crossing for cars already alongside. Launch decisions reject a transient
boost that will expire before a gap requiring earned speed, unless paid Remix is available.
This selects the safe line before an upstream ramp limits lane changes. Valid lower decks are exempt
from the main-road fall watchdog; terrain under air legs remains a fall. Optional route
`ai_hint` accepts `time_gain`, `risk`, `min_speed`, `skill_requirement`. Ramp hints
accept `preferred_position`, `min_speed`, `skill_requirement`, `required`.
Existing route/normal/risk/landing metadata already supports the five demo tracks.
A new mandatory gap still needs authored speed/landing/safe-route information;
AI cannot infer an unseen obstacle or guarantee an unauthored landing.
Shortcut confidence combines driver preferences with difficulty competence:
experienced drivers exploit clearly valuable safe routes more reliably, while
risk retains a stronger veto on narrow airborne routes. Low competence adds little
confidence, so Warm-Up still favors the main road.

Development-only `racing.ai_telemetry=1` enables 4 Hz rows and scoped event counters.
The existing F3 track debug draws state, target, passing side, speed and line.
`race/telemetry.report(session)` emits one explicit summary per racer. Rows include
lap/sector times, checkpoint-based gaps, position, passes/defenses, contacts/impacts,
mistakes, off-track, routes, jumps, boosts, recovery/reset and stuck duration.
The latest sixteen failure/recovery incidents retain position, speed, lap and reason,
plus route/node, AI state, ramp, airtime and surface. Recovery records capture the
failed pose before the reset, preserving the cause rather than the reset location.
Risky-jump success checks actual road/deck height, including stale surface flags.
The opt-in native fixture prints at most sixteen immediate recovery diagnostics.
With `racing.foundation_trace=<entrant ID>`, it also records that racer's special-section
approach every 0.25 simulated seconds, capped at 120 lines. This native trace is
disabled by default and exposes lane occupancy, target position/speed and decision reason.
`racing.foundation_trace_start` and `racing.foundation_trace_interval` can move
that bounded capture to a later lap without filling the log during the start.
Disabled telemetry installs no
listeners and performs no sampling or logging. `boost_uses` counts paid Remix;
drift and route boosts remain separate gameplay/scoring events.

## Second race-polish pass (16 October 2026)

Measured against native 1.14.0 races and the analytic harness; evidence, method and numbers are in
[final-race-polish-2.md](final-race-polish-2.md). The behaviours below are AI decisions only: they never raise
the AI above the shared kart limits, and the Fans multiplier still changes nothing physical.

- **Kart pace.** The kart table, not the driver, used to decide the field (a 5% lap-time spread by kart against
  about 0.1% by personality). `ai.json` `kart_speed_share` (0) makes an AI driver cruise at the baseline top speed
  even on a faster kart; a slower kart is simply slower. The roster pairing in `racers.json` `race_entries` is chosen
  from measured pace (cautious drivers on grippy karts, route hunters on neutral ones) so effective pace differs by
  about 1%. Static Spark stays a garage kart.
- **Shortcut appetite.** `special.think` multiplies the driver's own trait for the route (`want`) by competence
  (`ability`, saturating at Headliner), so a hunter stays a hunter in Warm-Up and a cautious driver stays cautious in
  Legendary. Position-aware willingness (`chase`, +15..35% when behind P3, -10% when leading) remains and is the only
  position-dependent decision in the controller.
- **Launch.** Every entrant reacts to the green light after a seeded delay (`launch_*`, scaled by difficulty reaction
  and aggression). A human holding the throttle through the countdown still launches first.
- **Lines.** Each entrant keeps a small seeded lane preference on open road (`line_variety`, faded in bends), so the
  field does not follow one line into the first corner.
- **Errors.** A rare `overdrive` (`severe_*`, share driven by the risk trait, scaled by `mistake_severity`) carries
  too much speed and runs wide to the outside of the corner. It is the only error that costs real time.
- **Final lap.** `final_lap`/`last_stretch` raise the appetite to attack and defend (`final_attack`, `final_defend`)
  and shave the side margin (`final_clearance`) by the risk trait. Occupied-space rules are unchanged.
- **Solid scenery.** Corridor routes detour around authored collision boxes inside the corridor (Backstage Cut's stage
  crates; `route_obstacles`), and aim to the inside of sharp corridor kinks (`corridor_kink_*`). On stone-ramp tracks a
  driver commits to a ramp plank only if the lane change still fits in the time left (`ramp_lane_share`, steering lag
  `ramp_lag`, counted only when there is a lane to change: a kart already on the plank stays committed up to the ramp, and a busy plank does not end the commitment, the driver holds its lane while the target is occupied); otherwise it declines for the lap and passes beside the ramp (`navigation.ramp_lane`, margin 1.7 m). A
  kart beside a ramp's flank leaves on its own side (never across the ramp), a kart between the cheeks goes up the plank, and both may never go faster than they can still stop from
  (`ramp_stop_decel`); pass lanes are tested against ramp bodies (`navigation.ramp_free`). Ramps are planned `ramp_plan_time` = 7 s of travel ahead.

Development telemetry (`racing.ai_telemetry=1` or `telemetry=true` in the harness) additionally prints
`RIFF_LAP_CONTACTS`, `RIFF_ROUTE_LAPS`, `RIFF_CONTACT_MAP` (track-node buckets), `RIFF_WALL_OBJECT` and `RIFF_WALL_HIT`
(first 40 hits with state). Contacts after the finish flag are not counted. `tools/validation/race_balance.py` turns
race logs into per-profile, per-difficulty, per-track and per-race tables.

Repeatable tuning uses existing infrastructure:

```sh
python3 tools/validation/run_lua.py tests/competitive_report.lua iron_chorus legendary_set 731
# Optional: bounded laps, solo/main/forced-routes/trace, then traced racer ID.
python3 tools/validation/run_lua.py tests/competitive_report.lua cathedral_of_ash legendary_set 731 2 trace 8
./tools/defold foundation-smoke --difficulties legendary_set --backend opengl
# Optional short native reproduction; production and default probes retain eleven laps for Legendary.
./tools/defold foundation-smoke --track razorline_riot --difficulties legendary_set --laps 1 --backend opengl
```

The analytic harness is a tuning aid; the engine field probe validates Bullet,
resources, checkpoints and complete production-length races. Its opt-in input
filter prevents external virtual/physical controllers from pausing automated races;
320×180 software capture is used because this probe tests gameplay, not UI or FPS.
The final full-field format and measured tuning results are in
[final-race-polish.md](final-race-polish.md). Earlier overhaul evidence is retained
in [competitive-ai-worklog.md](competitive-ai-worklog.md).

## Calibration pass (17 October 2026)

Measured and documented in [competitive-calibration.md](competitive-calibration.md); this section is the mechanism summary. **It supersedes the kart
and shortcut notes of the second race-polish pass above** (`kart_speed_share` 0, "personality-driven shortcut appetite").

- **Drift.** A drift opportunity is any sustained bend (>= `drift_run_min` 24 m of road inside the drift curvature band `drift_curve_min..drift_curve_max`, node
  speed >= 18) plus any authored `drift` hint (`path.prepare` writes `ai_path[i].drift` and one `run` id per bend). Machine Reign and Frostfire Run have no
  authored hint, so the AI never drifted there before. Each bend is **one decision per driver**: `drift_execution` (a difficulty capability) scaled by the driver's drift
  skill decides whether it drifts the bend at all, and `drift_delay` (up to `drift_delay_max`) how late it commits, which sets the boost tier it can reach. A
  drift may start while a boost is running (`drift_while_boosting`).
- **Remix.** A driver spends an available Remix at once on a straight (`boost_curve_max`); a driver with low boost skill (difficulty `boost_timing` plus the
  driver's `boost_sense`, +/- `boost_sense_range`/2) sits on it for up to `boost_latency` seconds, re-rolled each stretch.
- **Shortcuts.** A clear safe corridor is chosen by every competent driver (`route_safe_floor` 0.8 of the chance regardless of taste, then competence and gain).
  A route over a gap is an expected-value decision (`launch_fault` x (1 - jump skill) = miss odds, `fault_cost` seconds weighed by (1.6 - risk)); a miss
  means the driver backs out before committing. Position only matters through the old "trailing drivers gamble a little" bonus; the leader is no longer penalised.
- **Temperament** (`personalities.json`, all 0..1, a missing one is neutral): `composure` (pressure and contact scale the error odds by 1.3 - composure, severe errors by
  1 + pressure x (1 - composure)), `patience` (an attack's odds are scaled by 1 - patience x (1 - chance), chance = closing speed / `patience_opportunity` +
  0.5 with a boost in hand + 0.35 in a corner), `grit` (attack odds x (1 + 0.8 x grit x ground lost); ground lost = places behind the best recent position / 3,
  `grit_memory` 25 s), `closer` (-1 opener .. 1 closer: attack appetite 1 - 0.35 x closer x (1 - race stage); final-lap urgency x (1 + max(0, closer))), `stubborn` (defence odds x (0.6 + 0.8 x
  stubborn), hold x (0.8 + 0.5 x stubborn), defence also rises with the pressure behind for aggressive drivers), `boost_sense`.
- **Weather skill** (`rain_skill`, `snow_skill`, 0..1, neutral 0.5; [weather.md](weather.md) section 7): how well a driver reads and handles a wet or a snowy road. A master (0.9-0.95) perceives the lost grip truly, lifts less, leaves a smaller margin and slips up less; a driver without the touch (0.05-0.20) exaggerates its temperament, slips up more and loses pace to its own corrections; 0.5 is exactly the behaviour before the skill existed. Decisions only: the kart and the road are the same for everybody. Specialists: Tex Rivers and Luca Moretti (rain), Rhythm Kaur and Valen Koa (snow); no touch for the wet: Jax Monroe, Mika Blaze and Zoe Volt. On a dry road the skill does nothing. Tune it in `weather.json` `ai.skill` (the size of each effect) and `personalities.json` (who is good at what; `tests/weather_ai.lua` pins the roster), and measure with one driver alone on the track, dry and wet, against the field.
- **Karts.** AI drivers perform like the starter kart (`definitions.performance_kart`), whatever kart they are shown on. Reason and consequences in section 6 of the
  calibration document.
- **Randomness.** SplitMix64 per driver identity (`ai/random.lua` over `weather/rng.lua`); see section 8 of the calibration document.
- **Ladder.** The difficulty rows now differ mostly in `corner_execution`, `braking_execution`, `line_accuracy` and `drift_execution` (about 1 % of a lap per 0.1 of
  execution), plus the older competence terms; see section 11 of the calibration document. Legendary was eased once to 0.85 / 0.85 / 0.82 / 0.84 after the final code moved a 1.4 % player from P4.3 to P6.8.
- **Stone ramps.** A kart on the plank has no lane change left, so it stays committed up to the ramp whatever the traffic on it; a lane change that only just fits eases off for a
  `ramp_late_margin` (1.3) time margin. Measured natively (the analytic harness has no cheeks): Frostfire Run ramp-body hits 4.6-5.5 -> 0.2 per race, none above 12 m/s in 25 final races.
- **Development tools.** `tests/pace_lab.lua` (`cap:`, `set:` toggles), `tests/ai_race.lua` with the ghost, `tools/validation/ai_matrix.py`, the human recorder
  (`./tools/defold run --boot race --record-pace`) and `tools/validation/human_vs_ai.py`.

## Rivalry pass (18 October 2026)

Mechanism summary; the design, rules, measurements and limits are in [rivalry.md](rivalry.md).

- **Incidents.** `race/incidents.lua` folds the per-tick `significant_collision` callbacks into one episode per kart pair (a scrape of any length is one), classifies it by peak closing speed (brush / ordinary / meaningful / severe), judges its cost after a
  3 s aftermath (places lost, speed lost, wall / recovery / hazard) and publishes `race_incident` once. `race/blame.lua` attributes fault from the motion in the 0.5 s before the touch, conservatively: a held line, a mutual convergence, a pile-up (a kart
  that was just in another contact) or thin evidence blames nobody.
- **Memory.** `ai/rivalry.lua`: directed, bounded (three relationships per racer, 0..100), per race only; gain from the cost of the incident, a cooldown, escalation, decay (slower while the two race close together, faster when far apart) and resolution by a clean
  pass. `rivalry.json` holds every number; `personalities.json` gives each driver `grudge`, `revenge`, `forgive` and a retaliation `style`.
- **Retaliation.** `ai/revenge.lua`: twelve styles, each with its own gate (who attacks at any chance, who needs a good place, who needs a real speed advantage, who waits ten seconds), applied as a bias on the attack and defence decisions of `ai/traffic.lua` against a rival the
  sensing already finds ahead or behind. A grudge never steers, never pushes, never chases, and is ignored on a route, a jump or ramp approach, in the air, in recovery or during a mistake. Intensity scales with the difficulty, personality does not.
- **Hazards.** Hazard-side pressure (boldest styles, strongest grudge, Headliner 0.15 / Encore 0.5 / Legendary 1 of a base chance of 0.3 per half second, never on Warm-Up or Opening Act) holds the free lane *beside* a rival, never toward it; the rival keeps at least 1.4 s to react, a rival that has fallen or been struck is
  left alone, and every AI kart now arrives at a hazard it cannot leave in time after the hazard has retracted (`nav.hazard_gate`), with a quick lane rate for the dodge. Hazard strikes of the whole field fell from 4.2 to 1.6 per race at no cost in pace.
- **Fairness.** No physical modifier and no catch-up were added; the rivalry code never writes a kart field (a test scans for it); an incident is judged by the same rules whoever is at the controls; a race without an incident is bit-identical to the one before this pass.
- **Tools.** `tests/ai_race.lua`: `preset=H:T:V`, `rv:KEY=VALUE`, `report`; telemetry lines `RIFF_INCIDENTS`, `RIFF_RIVALRY`, `RIFF_RIVAL`, `RIFF_INCIDENT_KART`, `RIFF_HAZARD_PRESSURE`, `RIFF_HAZARD_FUNNEL`, `RIFF_RIVALRY_EVENT`; `ai_matrix.py` prints the rivalry tables;
  `./tools/defold run --boot race --rival jax_monroe:mika_blaze:80` starts a race with a grudge (development engines only); Automation Bridge state `riff_racers.rivalry`.
- **Second round** ([rivalry.md](rivalry.md) section 13.10). Kept: a clearly blamed, costly incident can now make a *strong grudge* on its own (per-incident cap 70, `severe` 30, escalation window 150 s, an existing feud stays warm on unclear contacts), the cut-in blame threshold 1.5 m, calibrated on labelled synthetic incident
  families (`tests/rivalry.lua`), and the hazard-side line inside a committed pass. Measured and rejected (removed): a longer wait after a failed attack, and higher attack odds with a Remix ready: the opening lap decides the race (lap-1 rank against final position, correlation 0.69) because equal karts have no
  closing speed except boost and drift. Encore needed no change (pooled 60 ghost races: 50 % wins).

## Pressure pass (19 October 2026)

Mechanism summary; the design, measurements, limits and the open decisions are in [ai-pressure.md](ai-pressure.md). **The ladder numbers in section 11 of [competitive-calibration.md](competitive-calibration.md) describe the previous pass; the current values are in `difficulties.json` and in the table of ai-pressure.md section 3.1.**

- **Ladder.** The execution values (`corner_execution`, `braking_execution`, `line_accuracy`, `drift_execution`), `boost_timing`, `overtaking` and `ai_skill` of every row move 20 / 30 / 38 / 42 / 46 % of the way to 1.0 (Warm-Up … Legendary), `defending` half as far; `ai_aggression_modifier` is up on every row, `following_distance` and `reaction_delay` are tighter, `mistakes_per_minute` is higher on every row. Shortcut, jump and risk values rise only as far as `tests/race_polish.lua` allows (Warm-Up shortcut ≤ ~0.25, Headliner jump ≤ 0.65).
- **Fights.** `pass_cooldown` 2.5 → 1.8 s, `defend_cooldown` 4.0 → 3.2 s.
- **Pressure.** `ai/traffic.lua` measures it from the nearest same-heading kart behind within `pressure_band` (4.5 m) and `pressure_range` (22 m), weighted by its closing speed; `ai/mistakes.lua` turns it into more frequent (`pressure_demand`), bigger (`pressure_error_gain`) and wider (`pressure_lane_gain`) slips that are mostly a hesitation or a missed apex (`pressure_wide`) and may follow each other sooner (`pressure_cooldown`).
- **Racecraft** (ai-pressure.md section 3.4). *Impatience*: stuck behind the same kart, the attack odds grow with the wait, even with no closing speed (`impatience_*`; patient drivers wait longer). *Shading*: a follower shades its line off the leader's toward the inside of the next bend (`weave*`). *Closing the door* (`ai/traffic.lua`, state DEFEND, reason "close the door"): abreast of a kart on the outside of a bend, a bold driver edges toward it to a gap of 1.95 m, corners only, at most 6 per driver and race (`squeeze*`). *Hazard pressure without a grudge* (`ai/revenge.lua` `contest`, scale per difficulty in `rivalry.json`): the grudge version's rule, driven by temperament, with all its safety rules. *Remix in the attack* (`ai/driver.lua`, `attack_boost_*`): an attacker with the Remix ready spends it at once on a wider road.
- **Neutral values.** Range 12, band 2.55, demand 0.7 and the other pressure keys 0; `impatience_gain` 0, `weave` 0, `squeeze` 0, `contest` 0, `attack_boost_error` .2 / `curve` 1 / `latency` 1; cooldowns 2.5 / 4.0: with these and the previous ladder the previous race is reproduced bit for bit.
- **Karts.** Every kart's handling factors are 1.00 (`racers.json`, `tests/racers.lua`); `racers/definitions.lua` keeps its AI-performance-kart guard as a safety net.
- **Fairness.** No physical modifier: the code only changes who slips, how well the field drives and what an attacker or a bold driver decides; every rule applies to every kart with another kart near it, human or AI. (Round 3 adds the bounded pack pace below; until then this read "and no catch-up".)
- **Tools.** `tools/validation/ai_feel.py` (tail shares, usable errors, places traded), `ghost_feel` and `squeezes` telemetry in `tests/ai_race.lua`.

## Pack pace, drifting and the Remix (20 October 2026)

Design, measurements and limits are in [ai-pressure.md](ai-pressure.md) sections 7 and 8.

- **Pack pace** (`ai/pace.lua`). Each driver turns the published standings into the gaps to the nearest unfinished kart ahead and behind. More than 0.4 s behind the kart in front: a *chase* (full at 1.9 s) moves corner, brake, raw and throttle execution, boost timing, drift execution, line precision (and the look-ahead, steering gain and braking margin that follow it), shortcut and jump competence, reaction time, slip rate and the rare overdrive that share of the way to a flawless driver of the same kart. The kart at the head of the race with the nearest kart behind it more than 0.4 s away *lifts*: its throttle target is lowered by up to 12 % (the brakes keep the plan; no lift on a route, a jump approach or in the air). Final lap: the gap numbers times 0.6. Strength: `rubber_band` 1.0 on every row (data), keys `pace_*` in `ai.json`.
- **Drift and Remix decisions** (`ai/driver.lua`). `drift_take_floor` .85: every driver takes most drift bends sideways; `drift_follow_gap` 10 m: a follower more than 10 m behind may drift; `boost_gate` .1 (boost timing needed to fire a Remix at all); `boost_follow_gap` 12 m (a charged Remix may be spent with a kart more than 12 m ahead); `boost_latency` 2 s.
- **Neutral values.** `rubber_band` 0; `drift_take_floor` 0, `drift_follow_gap` 120, `boost_gate` .4, `boost_follow_gap` 120, `boost_latency` 5: with these the previous race is reproduced bit for bit (five full races, with and without the reference driver).
- **Fairness.** The module writes no kart field and reads no top speed, multiplier or participant type (a test scans it); only `quality.lua` reads the data row; the bound of a chase is a flawless driver, which is also the reference the calibration uses.
- **Tools.** `tests/ai_race.lua` options `rb=X` (strength on every row) and the `chased`/`lifted` telemetry; `tools/validation/ai_feel.py`.
- **Round 4 (same day, the owner's answers).** *Rows:* `pace_lift` (new per-row value, 0..1, scales `pace_lift_max`) is 0.5 on Legendary Set and 1.0 elsewhere; Legendary's `corner_execution`, `braking_execution`, `line_accuracy` and `drift_execution` are 0.94 / 0.94 / 0.928 / 0.936 (`t` = 0.6) and Headliner's 0.86 / 0.86 / 0.827 / 0.779 (`t` = 0.46); Warm-Up `ai_aggression_modifier` 0.75; `shortcut_competence` 0.55 / 0.7 / 0.82 / 0.9 / 0.968, `jump_competence` 0.7 / 0.78 / 0.85 / 0.92 / 0.984, `risk_tolerance` 0.5 / 0.6 / 0.72 / 0.826 / 0.923 (ai-pressure.md sections 7.6 and 8.1). *Code:* the route-entry clearance (`ai/special.lua`) reads `route_entry_ahead` (8 m) and `route_entry_behind` (0 m) from `ai.json` (the old numbers 20 and 5 are the neutral values); `ai/pace.lua` multiplies the lift by the row's `pace_lift` (`c.lift_scale`, 1 when absent). *Tests:* the two Warm-Up route assertions were rewritten for the new intent; the validator requires `pace_lift` in [0,1].
- **Neutral values (round 4).** `pace_lift` 1, `route_entry_ahead` 20, `route_entry_behind` 5 and the pre-round-3 row values give back the previous race bit for bit (five full races).
