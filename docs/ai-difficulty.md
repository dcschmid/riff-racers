# Competitive race AI

Difficulty capabilities live in `foundation/difficulties.json`, normalized driver
traits in `personalities.json`, and shared tuning in `ai.json`. `ai/quality.lua`
resolves them once per session. Difficulty changes braking execution, corner
execution, throttle timing, line accuracy, reaction/decision timing, attack,
defense, safety distances, consistency, shortcut/jump competence and recovery.
The Fans multiplier never changes physical performance. All catch-up is zero.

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
Aggression reduces margins within a positive minimum wider than kart diameter,
holds position and attacks more often. There is no steering command toward an
opponent and no human-specific strategy.

The seeded grid varies physical spawn slots for every entrant, including humans.
Logical player/entrant IDs remain stable for input, cameras, HUD and rewards;
initial rank ties use the actual grid slot. Retry keeps the same seed and grid.

Technical Nova/Miles, aggressive Jax, defensive Ella, opportunist Kira and wild
Mika retain their personalities across difficulties. The full grid resolves twelve
distinct profiles: each existing character has a default and a trade-off variant.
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
  `ramp_lag`); otherwise it declines for the lap and passes beside the ramp (`navigation.ramp_lane`, margin 1.7 m). A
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
