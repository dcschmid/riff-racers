# Competitive race AI overhaul

Historical overhaul log. Its earlier grid/lap formats are superseded by the final
12-racer, 3/5/7/9/11-lap configuration in [difficulty.md](difficulty.md).
Current polish evidence and limitations are in [final-race-polish.md](final-race-polish.md).

## Audit and implementation contract

The existing game has a shared scalar arcade vehicle controller, 60 Hz gameplay in
`bootstrap.fixed_update`, fixed-step Bullet ground queries and kinematic wall
contacts. Kart pairs are separated by the runtime's shared circle response.
Checkpoint crossings are ordered, finite and directional; contact pushes are
bridged, recovery never grants gate credit, and finish results are immutable.
These contracts and the player input/assists remain intact.

The old AI follows a polyline look-ahead target, brakes against authored node
speeds and heading error, shifts a fixed amount around nearby karts, and chooses
routes with per-lap hash chances. Production quality adjusts prediction, wobble,
drift probability and a player-relative 0–3% pace correction. It has no committed
attack, defense, contextual error or staged driving recovery. All tracks declare
three laps, and menus/results read track metadata rather than race difficulty.

Existing JSON-to-Lua foundation generation, race entry IDs, roster sidegrades,
scoring event bus, routes, ramps/landing zones and development probes will be
extended. Track art/layouts, input bindings, rendering and asset masters are out
of scope. Pre-existing edits to driver/routes/bootstrap/tooling are preserved.

Ordered implementation:

1. Centralize racer/lap/reward and compound AI parameters in foundation difficulty
   JSON. Derive compatibility aliases. Use a session-local track view for race
   laps; synchronize difficulty preview, track select, pause and results.
2. Derive track curvature/racing-line/braking information once, then use shared
   vehicle capabilities for speed planning and stable 60 Hz actuation.
3. Add staggered track-space proximity, committed passes, aborts, one-choice
   defense, occupied-lane safety and symmetric AI-vs-AI behavior.
4. Resolve normalized driver traits per session; add seeded contextual mistakes,
   route/jump risk decisions, earned boost timing and staged recovery.
5. Add opt-in event/lap/sector/racecraft telemetry and repeatable crowded races
   using the existing Lua and real-Bullet probes.
6. Compare against the audit build, run multiple tuning rounds on all five
   tracks, profile 12 racers, run validation/build/smoke/input/menu/results checks.

Official documentation reviewed: [physics](https://defold.com/manuals/physics/),
[scripts](https://defold.com/manuals/script/),
[collision objects](https://defold.com/manuals/physics-objects/),
[groups](https://defold.com/manuals/physics-groups/),
[messages/filtering](https://defold.com/manuals/physics-messages/),
[events](https://defold.com/manuals/physics-events/),
[ray casts](https://defold.com/manuals/physics-ray-casts/),
[kinematic resolution](https://defold.com/manuals/physics-resolving-collisions/),
[script properties](https://defold.com/manuals/script-properties/),
[factory](https://defold.com/manuals/factory/),
[collection factory](https://defold.com/manuals/collection-factory/),
[profiler](https://defold.com/manuals/profiling/),
[1.13.2 physics API](https://defold.com/ref/physics-lua/).

Keep the current timestep and message-based wall resolver. A world event listener
would replace those messages, so introducing one is unnecessary. Traffic uses
scalar proximity and logical track progress. It adds zero physics queries and
no detailed kart physics events.

## Implementation and changed-file inventory

Difficulty changes execution quality, reaction time, traffic margins, decisions,
mistakes, routes and resources rather than physical kart statistics. Headliner is
the default. AI roster order varies by seed; retry preserves that seed. All races
own a shallow track view, so catalog geometry and authored lap metadata stay reusable.
Total-time records are separated by lap count, including legacy three-lap saves.

| Difficulty | Racers | Laps | Fans | Character |
|---|---:|---:|---:|---|
| Warm-Up | 5 | 3 | ×0.75 | FORGIVING |
| Opening Act | 6 | 4 | ×1.00 | CASUAL |
| Headliner | 8 | 5 | ×1.25 | RECOMMENDED |
| Encore | 10 | 6 | ×1.50 | SHARP |
| Legendary Set | 12 | 7 | ×2.00 | RELENTLESS |

Two shared controller bugs also mattered: active boosts could keep accelerating
above the declared 38 m/s ceiling, and boost acceleration nearly canceled full
braking. Both are corrected for every kart, including the player. No kart gains
stronger braking, grip, acceleration or collision immunity. Legacy expert timing
bands now reflect the corrected shared controller rather than the overspeed bug.

Files changed by this overhaul (pre-existing art, credits, audio, input and tooling
changes in the shared workspace are separate):

- Data: `game/content/foundation/{ai,difficulties,personalities,tracks}.{json,lua}`.
  The tracks data change is the Iron Chorus expert calibration band, not geometry.
- AI: `game/core/ai/{driver,quality,navigation,path,speed,traffic,mistakes,random,
  special,route_cost,recovery}.lua`. New concerns stay behind the existing driver API;
  numeric world AI configurations remain compatible with established lap probes.
- Race/track: `game/core/race/{difficulty,participants,manager,contact,telemetry}.lua`,
  `game/core/track/{query,routes,offtrack,debug,bullet}.lua`.
- Shared/runtime: `game/core/kart/controller.lua`, `game/core/audio/events.lua`,
  `game/main/{runtime.lua,bootstrap.script,foundation_probe.lua,polish_probe.lua,
  render_benchmark.lua}`.
- App/results/saves: `game/app/controller.script`, `game/app/{race_options,flow,results_probe,results_flow}.lua`,
  `game/core/results/{complete,bonuses}.lua`,
  `game/core/progression/{records,profile}.lua`.
- UI: `game/ui/difficulty/{model,cards,detail,screen}.lua`,
  `game/ui/common/setup/skin.lua`, `game/ui/track_select/track.lua`,
  `game/ui/assists/screen.lua`, `game/ui/race/screen.lua`,
  `game/ui/pause/model.lua`, `game/ui/hud/{model,sample,preview}.lua`,
  `game/ui/hud.gui_script`,
  `game/ui/results/{model,pages}.lua`. These synchronize text/data without redesign.
- Tests: `tests/{competitive_ai,competitive_report,foundation,lap_budget,
  lap_harness,pause_model,setup_model,tracks,coop,results_model,hud_model,elevation}.lua`.
- Validation: `tools/defold`, `tools/validation/{foundation.py,foundation_probe.py,
  menu_finish_probe.py,coop_probe.py,validate.py}`. Existing probes now allow full difficulty
  distances, optional bounded native reproductions and isolated evidence; no new
  runtime dependency or standalone helper.
- Documentation: `docs/{architecture,ai-difficulty,difficulty,competitive-ai-worklog}.md`
  and the calibration/current-format notes in `docs/worlds/iron-chorus.md`.

Passes evaluate closing speed, local inside/outside, track width, upcoming corners,
occupancy and skill; they hold one target/side, then complete after clearance or
abort when space, advantage, jump alignment or time makes the attempt unsafe.
Defense makes one inside-lane choice, holds it briefly and yields to overlap.
Aggressive margins remain wider than the kart diameter, and every opponent uses
the same traffic logic. There is no steering target at another kart or human bias.

Physical grid slots are seeded for all entrants, including humans; driver and
logical player IDs stay stable. Initial ranking ties respect these slots. Retry
preserves the seed. This removes the player's permanent pole-position advantage
without changing vehicle performance or introducing a player-specific handicap.

Six driver profiles cover technical, aggressive, defensive, opportunist and wild
behavior. The five default demo driver/kart pairs repeat in larger fields with
distinct entrant IDs and random streams. Adding the planned twelve distinct
drivers is a data/content task, not a controller rewrite. Contextual seeded errors
mostly produce brief hesitation, early braking or apex misses; rare late braking
and cooldowns provide variance without deliberate wrecking.

Routes evaluate expected gain, risk, traffic, speed, checkpoint, position and race
stage. Cached main/alternate travel times account for authored corner speeds within
normal kart limits and actual earned resources. Exclusive route pads and the exit
boost add value; shared pads and overlapping durations are not credited twice.
Explicit time-gain hints remain authoritative. Validated route entry also
synchronizes the AI follower. A committed route
stays active over layered airborne sections until the actual route exit. Ordered
route state constrains projection to the next validated leg; steering can preview
the following bend within the corridor width. Tight corridor bends use the shared
speed planner. An incidental flared-mouth entry does
not force an unprepared AI off the main road. Ramp impulse/gravity, the actual ramp
exit and the complete consecutive air chain derive launch speed, and the AI
reserves earned Remix for planned long gaps. Valid
lower decks remain road for the fall watchdog. Optional ramp/route hints refine
speed, skill, lateral alignment and risk; normal/risk ramp
choices are stable through approach, and landing zones guide restrained airborne
steering. Recovery tries correction/reverse/rejoin before a checkpoint-safe reset
and a one-second hold. Resets grant no checkpoint or shortcut progress.

The player-relative 0–3% catch-up correction is removed from production; every
difficulty config and resolved profile now has zero rubber-band assistance.

Verified Defold features retained: 60 Hz `fixed_update(self, dt)`, built-in Bullet
3D, `physics.raycast()` with the existing ground filter, factory-created racers
and existing instance properties, kinematic `contact_point_response` wall
resolution, and the built-in profiler. Global physics/timestep settings and
collision groups/masks are preserved. No async raycast or replacement physics
event listener was introduced.

## Evidence and tuning rounds

The audit used an isolated debug archive. Tuning proceeded through line/braking,
traffic/commitment, recovery/checkpoint safety, controller boost limits, route
projection, jump entry and final technical-section passes. Problems were reproduced
with seed 731 and event/position traces rather than tuning top-speed multipliers.
In particular, lower-deck false resets, a too-slow Crypt launch, tight Catwalk bends,
incidental flared-mouth entries and nearby route legs skipping ordered markers
were corrected and regression-tested. Technical execution headroom is constrained
by real yaw/grip limits. A final comparison found that fading it on every slope
over-braked Frostfire's moderate switchbacks. The fade now begins at a 5.5% grade
and ends at 7%; Cathedral's 7.6–7.7% descent keeps its original conservative hint.
This improved the bounded Frostfire field's best lap from 52.52 to 50.12 seconds
with no reset. Wider technical drifting, aggressive grip-limit estimates and
pad-seeking lane experiments were rejected because their field gains were less
consistent. No physical grip or speed statistics were changed by those experiments.

A final route-value experiment found that length-only estimates undervalued the
Frostfire high road: its exclusive FIRE pads, exit boost and faster approach were
missing from the estimate. A full seven-lap analytic field using the corrected
value finished with a 353.28-second winner and no reset; this is a tuning
aid, not native-engine evidence. The generic cached travel/resource estimate has
six regression assertions covering real/shared/overlapping pads, slower short
routes, explicit hints and exit boosts. Full native fields are rerun on all five
tracks because the corrected estimate also changes other route decisions.

An additional mixed-field expert-reference probe still exposed 16–22-second
winning gaps on Machine/Frostfire. It also exposed permanent human pole position
and frequent omissions of valuable safe routes by competent drivers. Physical
grid slots now vary for everyone, and shortcut confidence combines squared skill
with gain and safe-route risk. Higher technical-speed ceilings (.55/.65 execution
gain) produced negligible bounded-field gains and were rejected; .4 is retained.
The reference is a scripted calibration driver, not Daniel or a human win-rate
measurement. Final mixed-field/native comparisons follow below.

The final driving pass solves the shared controller's stronger low-speed steering
curve instead of applying its high-speed yaw limit in every corner. Two assertions
bound planned yaw demand to actual steering capability. The route speed planner
also permits skill-based execution headroom on level road legs, bounded by actual
normal or already earned boost speed and the same curvature/braking envelope.
Steep legs and airborne entries retain their authored approach safety hints; five
regression assertions distinguish unearned/earned speed, steep slopes and air entry.
The two-lap twelve-car comparison improved Machine's best lap from 42.85 to 42.18
seconds and Frostfire from 49.30 to 48.87 without a reset on either track. A wider
technical racing-line experiment and broader drift eligibility did not consistently
improve field pace and were rejected. No physical kart statistic was changed.

A further native pass exposed a real regression that the analytic two-lap fields
had missed: flat-route execution headroom over-drove Iron's densely alternating
Backstage legs, and Razorline's late Catwalk entry could miss its finite fourth
gate. Recovery traces captured the failed pose before reset, revealing repeated
locations instead of hiding them at the checkpoint spawn. The 12/31-reset
Iron/Razor diagnostic races were rejected. Route headroom now fades between
0.008 and 0.020 curvature; ordered progress still requires every gate, while
steering preview can extend half a corridor width beyond a tiny leg. Minimum
preview is 3.5 m, and commitment starts at max(18 m, speed × 1.1 s). Jump planning
uses the actual ramp exit and the whole air chain, rather than its first marker.
The intermediate full native Iron race finished with zero resets and a 470.583 s
winner; Razor finished with one reset. The final earlier-entry native reproduction
finished all twelve racers over one bounded lap, including the formerly failing
entrant's Catwalk and jump, with zero resets. Bounded analytic checks retained
Machine/Frostfire best laps of 42.083/48.850 s and zero resets. The complete final
five-track native production-distance matrix follows below.

Final code review found that route speed planning overwrote an active contextual
timing error. Line variance now applies before spatial targeting; timing variance
applies after both main/route speed plans, before immediate traffic safety. Two
actual-controller assertions cover a committed route's early brake and the fact
that late braking cannot override occupied-space deceleration. The focused suite
now has 122 assertions. The native production-distance matrix and aggregate checks
were restarted against this final source rather than attributing older runs to it.

The mixed-field scripted expert reference, with the same shared vehicle ceiling
and zero catch-up, wins seven-lap Machine/Frostfire trials (seeds 731 and 1907)
by 10.77–16.52 seconds. This improves on the preceding 16–22-second gaps, but
does not prove human podium distribution or that Daniel cannot still win cleanly.
It is a repeatable calibration reference, not an observed human driver.

Concurrent controller QA revealed that uinput devices broadcast to every engine.
Contaminated automatic fields were discarded; the explicit foundation fixture now
consumes external input before the app router, while regular gameplay/input probes
remain unchanged. Its 320×180 capture reduces software-rendering cost without
changing physics. The Co-op probe now checks actual owner focus after D-pad repeats
and restores its isolated Xvfb window focus before releasing a resize key. The
original full native Co-op journey passes, including keyboard+pad, reverse two-pad
joins, analog/deadzone, hot-plug, owned nested pause, reconnect, resize, fullscreen,
five-track tour, restart/progression, results and subsequent Solo. The synthetic
Lua finish fixture now maintains unique places after randomizing grid slots; its
117 assertions pass. This is a test-fixture correction, not a forced race result.

The first complete Bullet matrix passed all entrants finishing: Warm-Up, Headliner
and Legendary on all five tracks, plus Opening Act and Encore on Iron Chorus.
Every run used its full production 3/4/5/6/7 laps, not a shortened test format.
That matrix established format/finish coverage; later Cathedral/Razorline findings
triggered another complete Legendary pass rather than accepting those incidents.

The final Legendary matrix uses seed 731, twelve entrants and seven production
laps. Cathedral includes the final landing, safe-entry, resource and launch corrections;
the other four tracks' paths do not trigger those boost-dependent gap changes:

| Track | Winner (s) | Best lap (s) | Completed passes | Defenses | Hard resets |
|---|---:|---:|---:|---:|---:|
| Cathedral of Ash | 349.533 | 46.467 | 5 | 41 | 0 |
| Machine Reign | 297.583 | 41.600 | 12 | 88 | 0 |
| Frostfire Run | 347.267 | 48.550 | 11 | 30 | 0 |
| Iron Chorus | 472.433 | 65.817 | 17 | 55 | 0 |
| Razorline Riot | 513.667 | 71.583 | 15 | 82 | 0 |

Against the rejected native diagnostic, Iron's winner improved by 37.02 seconds
(509.45 to 472.43) and hard resets fell from twelve to zero. Razorline's resets
fell from thirty-one to zero. Every racer finished all seven laps on all five tracks.
Any reset remains a physical failure with consequences, never invisible progress
or free checkpoint credit. Full Frostfire Warm-Up/Headliner repeats finished
in 192.850/265.417 seconds, with five/three and eight/five racers/laps and zero resets.

Leader flying laps on Iron Chorus span 66.10–67.77 seconds and Razorline spans
71.58–74.97; their opening laps are 70.43/76.23. Route, boost, traffic and incident
telemetry help distinguish execution variance from failures. These races are not
seven identical scripted laps. The five completed fields have 60 passes and 296
defensive actions. Every car, including the autoplay human slot, is controlled by
the shared AI; these are genuine AI-vs-AI races.

Final Cathedral inspection found another integration issue: the Bullet environment
retained the catalog track while runtime prepared a shallow race-local view. The
source's elevation flag could therefore remain unset, classifying terrain below
an elevated deck as road. The environment now prepares its captured source before
the lap view is derived, matching the existing analytic environment contract.
Landing telemetry independently rejects ground below the actual deck even if its
surface classification is stale. No collider, geometry or physics setting changed.

Crypt's route exit also lies beyond its physical landing strip. Treating that exit
as the landing demanded 39.06 m/s, above the shared 38 m/s ceiling. Launch planning
now uses an existing landing strip and its actual road height, retaining complete
air-chain inference when no strip exists. Incidental drop entries no longer override
an aborted approach. A diagnostic without adequate safe-route alignment caused 23
resets and was rejected. Declined jumps at the route entrance now reserve a free
main-road lane through the mouth/lip, with the positive kart-clearance margin.
A bounded native approach trace then exposed an unsafe 8 m/s creep: a blocked kart
reached the ramp before its lane became available and launched without enough speed.
The stop-only diagnostic caused excessive waiting and was rejected too. Safe-line
selection now spans the existing strategic horizon, before upstream ramps restrict
lane changes. An insufficient transient boost cannot sustain Crypt's required
32.08 m/s; absent paid Remix, that launch plan is declined early. The driver searches
additional free lanes inside the safe corridor, retains a clear choice and checks
that reaching a free lane does not cross a kart already alongside. Only immediate occupied merge
space causes waiting, so a distant car in the target lane cannot deadlock the queue.
Blocked bypasses brake toward a stop before the entrance, using ordinary kart
brakes; racers already in the safe corridor continue following traffic. The opt-in
per-entrant trace is bounded to 120 lines and remains useful development tooling.
Nineteen new assertions bring the focused suite to 141, covering source/view metadata,
valid/invalid landings, possible Crypt launch, incidental drop veto, early safe-route
alignment, occupied approach space, actual stop/continue controls, queue deadlock prevention,
expiring approach boosts, alternative safe lanes, lateral crossing safety and early
resource reservation, actual launch controls and pre-launch flight alignment.
The free-corridor two-lap Bullet field finished all twelve entrants with zero resets,
a 104.517-second winner and 51.283-second best lap. The subsequent complete Cathedral
Warm-Up/Headliner/Legendary fields all finished with zero resets: winners
176.233/265.667/361.200 seconds and best laps 58.200/50.150/50.617. Legendary had
six completed passes and 42 defenses, but no Crypt attempts across 84 kart-laps:
paid Remix was being spent before the 120 m approach horizon. That clean baseline
therefore prompted another resource-planning pass. Boost-dependent gaps are now
selected in the preceding half lap, retaining actually earned Remix; readiness is
checked again at the normal approach horizon. This grants no resource, speed or
physics advantage. This repeat finished all racers with zero resets; Headliner
completed two of two Crypt attempts, while Legendary completed three of seven.
An actual-engine approach trace revealed that a slower authored air marker in the
backward envelope caused braking before launch, and the close steering preview
caused a late yaw change. Required launch speed now participates in the air-marker
envelope within the existing earned-speed ceiling. A boost-dependent grounded
approach previews the flight direction earlier; grounded narrow bends retain their
gate-constrained preview. The final production-distance Cathedral results are:

| Difficulty | Racers/laps | Winner (s) | Best lap (s) | Passes/defenses | Crypt successes/attempts | Hard resets |
|---|---|---:|---:|---|---|---:|
| Warm-Up | 5/3 | 176.233 | 58.200 | 1/6 | 0/0 | 0 |
| Headliner | 8/5 | 264.950 | 49.217 | 7/27 | 2/2 | 0 |
| Legendary Set | 12/7 | 349.533 | 46.467 | 5/41 | 9/9 | 0 |

All entrants finished. Legendary recorded ten of ten successful risky jumps,
including nine Crypt shortcuts, 23 contextual mistakes, 92 contacts and twelve
significant impacts across 84 kart-laps. Five staged recoveries required no hard
reset, and there were no route failures. The winner's laps were 53.900 / 52.483 /
46.500 / 51.900 / 51.633 / 46.467 / 46.650 seconds; the three faster laps used
Crypt, explaining that spread. The full-field winner improved by 11.667 seconds
against the clean no-Crypt baseline without changing any vehicle statistic.
Warm-Up's complete repeat predates the last launch-control change; no driver planned
or entered a shortcut, so neither corrected air-marker control branch is exercised.

### Twelve-racer CPU profiling

The old wall-clock dump window sometimes captured only countdown frames under
software rendering. Those idle dumps are excluded. `render_benchmark` now waits
for `race.phase == "racing"` and at least two simulated seconds, then records phase,
race time and entrant count with each dump. A test-only `sound.use_thread=0` makes
Defold's dumps consistently select the main thread. Production audio configuration
and physics settings are unchanged.

The final production-setting capture, including the corridor, landing and safe-entry revisions,
confirms twelve driving karts at race times 2.40–2.63 seconds, two 60 Hz ticks per
sampled render frame:

| Defold scope | Four measured frame costs (ms) |
|---|---|
| Race `RunScript`, 52 callbacks | 5.017 / 3.512 / 2.753 / 3.778 |
| `bootstrap.fixed_update`, whole vehicle/race simulation | 3.655 / 2.515 / 1.850 / 2.547 |
| Bullet `StepSimulation`, two steps | 1.479 / 0.484 / 0.465 / 0.485 |

The fixed script scope therefore costs 0.93–1.83 ms per tick for the entire field,
including AI, shared actuation, ground queries, race logic and audio updates. Each
sample contains exactly 24 vehicle ground raycasts plus the existing one camera
raycast. Traffic adds zero raycasts; strategy remains staggered at 8–12 Hz.
The sampled Bullet collision-callback scope has two calls and costs 0.001–0.003 ms
per rendered frame; its message-dispatch scope has two calls. These opening frames
do not measure contact volume during a later crowded corner.

A driving audit-build/current comparison also used the same test-only maximum of
eight catch-up ticks and 0.2-second frame clamp, normalizing by actual tick count.
Audit fixed-script samples were 0.53 / 0.48 / 1.17 / 0.74 ms per tick; current samples
were 0.69 / 0.87 / 1.12 / 0.68. These short samples establish bounded CPU costs, not
an exact regression percentage: track presentation changed concurrently and sampled
race sections differ. This final capture shared the host with full field probes
and normal runtime QA. Final production-setting Lua samples were 10.91 / 11.22 /
11.53 / 11.99 MiB. Earlier longer-spaced captures showed collection (9.58 / 6.44 /
7.21 / 7.98 MiB); these four latest frames alone do not establish a memory trend.
Nearby-racer tables are reused rather than rebuilt every physics tick.
Long races finish without CPU timeouts. No GPU-FPS, mobile or long-run leak claim is
made from Xvfb or these short allocation samples.

The earlier complete route-refinement checks compiled 305 Lua/script modules,
passed both existing Lua suites and all 134 Python tests. A fresh Python run again
passed all 134 tests. The latest aggregate `./tools/validate` stops in asset provenance:
the concurrent visual work changed `tools/blender/circuit_features.py` after the
non-Razorline manifests were built. Its Razorline rebuild has updated that track;
the other manifests still need their owner's intended asset rebuild. The current
two Lua suites also passed separately using the exact existing validator calls
at the 138-assertion safe-entry revision. After the three final Crypt strategy/control
corrections, foundation data and syntax checks again passed for 305 modules, the
focused suite passed all 141 assertions, and complete native fields/build/smoke
passed. The final aggregate validator still stops at the same four asset manifests.
The focused competitive regression has 141
assertions, including deterministic traffic/grid, pass/defense, records, shared boost
limits, ballistic launch/abort, resource reservation, ordered route projection,
incidental entry, moderate/steeper descent behavior, complete air chains,
curvature-limited corridor pace, early entry, original-pose recovery diagnostics,
legacy numeric telemetry and actual route timing/safety controls. Elevation has 19 assertions
including the actual runtime's lower deck watchdog. The normal and isolated Bob
builds pass. Final `./tools/defold build` and `smoke` pass after the launch correction.
`input-smoke` and `polish-smoke` passed the preceding safe-entry/racecraft revision,
with the shared player/input controller unchanged by the subsequent Crypt corrections:
actual keyboard start/acceleration,
charged-drift release boost, frozen-world pause/resume, recovery/restart, and
real-Bullet route/Groove/paid Amplify traversal.

Earlier aggregate checks stopped on stale asset provenance during the concurrent
visual rebuild. An intended rebuild resolved that phase and the complete validator
passed at the timing-order revision. The later visual-tool change made provenance
stale again; this is recorded as a current unresolved aggregate check, not a green gate.
This overhaul does not overwrite those files, rebuild Blender masters or replace
their manifest hashes to force a green result.

Actual-engine menu checks already passed all five difficulty previews/commitments,
assist independence, 12-racer grid creation, keyboard and virtual Linux gamepad
navigation, analog controls and disconnect behavior. A complete Headliner race
finished P5, yielded eight result rows and 2,063 Fans, traversed all three result
pages, retried into countdown, returned through pause to track select, restarted
the engine and verified saved Fans/campaign state and locked non-podium rewards.
This was an actual finish, not a synthetic finish message. Virtual gamepads do not
establish compatibility with every physical controller model.

Semgrep's 151 Python rules found no issues in the five touched validation modules.
A final repeat also found no issue after fixing the native field probe's HTTP port:
Defold 1.13.2 reads `DM_SERVICE_PORT` before project configuration, so
`engine.webserver_port` cannot isolate that service. This is verified in the
[official engine service source](https://github.com/defold/defold/blob/1.13.2/engine/engine/src/engine_service.cpp#L441)
and [debug ports documentation](https://github.com/defold/defold/blob/1.13.2/engine/docs/DEBUG_PORTS_AND_SERVICES.md).
Two concurrent one-lap native reproductions verify distinct actual service ports
and zero mDNS conflicts; the Remotery ports remain independent. Lua behavior is covered by the
project's own assertions and native engine runs, not by Semgrep.

## Limits and Daniel's next tuning pass

- Automated races establish behavior, safety, pacing and finish handling. They do
  not establish Daniel's personal win rate or prove the requested human P1/P2/P3
  distribution. Drive Headliner and Legendary on every track before calling human
  difficulty calibration final. Warm-Up remains substantially slower by execution.
- The six profiles prepare the architecture for twelve unique drivers; the demo's
  five unlocked driver/kart pairs repeat in larger fields with independent seeds.
- Gaps are measured at shared validated checkpoints; they are not a continuously
  interpolated broadcast-quality live timing system. Bullet contact scheduling and
  render-frame grouping can vary between hosts even with deterministic AI decisions.
- Route hints support known ramps/gaps. Arbitrary newly authored obstacles or gaps
  need suitable speed, landing and safe-route metadata. Narrow route mouths can
  register incidental physical entries/failures in telemetry even when the AI stays
  safely on the main road; inspect state/reason and incidents when interpreting totals.
- Xvfb uses software rendering here. CPU scopes are measured with the Defold
  profiler, but these tests do not certify target-GPU FPS or mobile performance.
  Total render/asset memory changed during concurrent visual work and is not an AI
  memory win. Sampling showed Lua collection, not evidence of a long-run memory leak.
- Tune `technical_execution_gain`, corner/braking execution, pass/defend commitment,
  positive clearance margins, contextual error rates, route gain/risk and jump-speed
  margin using lap/sector/incident telemetry. Machine Reign/Frostfire pace and
  Cathedral/Razorline risk sections deserve particular human feedback. Never adjust
  the Fans multiplier or add player-relative catch-up to compensate for skill.

Track art/layouts, assets/source, licenses and Blender masters were untouched by
this overhaul. No new dependency or third-party content was added. Temporary audit
archives/logs/screenshots are removed from the project after the evidence is recorded;
intentional existing probes and the bounded telemetry remain.
