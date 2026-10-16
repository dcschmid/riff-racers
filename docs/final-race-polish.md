# Final race polish — 15 October 2026

This report distinguishes implemented polish, measured native-engine behavior, and acceptance criteria that this checkout cannot satisfy. This is not a release approval.

**Follow-up:** a second pass on 16 October re-measured this result, found that kart top speed rather than the driver decided the AI order, and changed the roster pairing, shortcut appetite, launches, ramp and corridor handling. Its numbers supersede the win/contact tables below; see [final-race-polish-2.md](final-race-polish-2.md).

## Scope and implementation audit

The supplied task assumes twelve named drivers, Kart Condition, repair/service stops and AI pit strategy. The actual checkout contains **six character definitions**: Kira Volt, Jax Riot, Nova Pulse, Miles Groove, Ella Rune and Mika Blaze. Its previous full grid recycled five identical personality definitions; Kira was selectable but absent from that AI roster. It contains prepared pit roads, pit recovery and pit-route validation, but **no condition/damage resource, repair service or AI pit strategy**. The existing native field probe explicitly checks that AI does not enter the pit lane. These missing systems were not invented during a polish pass.

The competitive grid now uses twelve distinct driving profiles of those six existing characters. They remain labelled with the existing duplicate-name suffixes. This supplies behavioral variety, not twelve new fictional people or new character art. The requirement for twelve separately recognizable named characters remains open.

The before-change trait audit is in [final-race-driver-audit.csv](reports/final-race-driver-audit.csv); final configured traits are in [final-race-driver-traits.csv](reports/final-race-driver-traits.csv). These are configuration audits, not evidence of observed driving.

## Final difficulty configuration

| Difficulty | Racers | Laps |
|---|---:|---:|
| Warm-Up | 12 | 3 |
| Opening Act | 12 | 5 |
| Headliner | 12 | 7 |
| Encore | 12 | 9 |
| Legendary Set | 12 | 11 |

`game/content/foundation/difficulties.json` is the editable authority. Generated Lua, solo/co-op AI counts, setup/HUD previews and results consume it. Regression assertions protect all five formats. All current tracks have twelve starting slots. Legacy five-kart handling calibration fixtures remain deliberately separate from selected-difficulty races; their field size does not set production difficulty. Historical verification documents are explicitly marked as superseded.

## Polish changes and their reasons

- Replaced repeated AI entries with twelve unique profile identities, including Kira and six bounded variants. Human character selection clears an inherited AI variant.
- Kept individual trait contribution at every difficulty. The previous Legendary formula compressed cornering into approximately 0.986–0.999 and assigned most consistency to difficulty. Personality now retains 65% of consistency; braking, cornering, attack, defense, risk, jump and recovery keep individual weights. Shared kart capabilities remain unchanged.
- Gave Nova's base technical profile a pace/risk/attack trade-off instead of near-universal high values. Added attacking Mika, defensive Jax, braking Nova, clean attacking Miles, steady Ella and route-specialist Kira variants. Final values are in the traits CSV.
- The first 35-race cohort exposed a kart-pairing imbalance: default Jax won all five Encore cases, and both Jax profiles together won all ten Legendary cases. Attacking Mika now uses Road Howler; late-braking Nova and clean-attacking Miles use Ironclad. These existing selectable karts introduce faster challengers with their normal acceleration/steering trade-offs. No physical kart setting or position-dependent pace penalty was introduced. This prompted another full-distance cohort rather than accepting the misleading overall win-rate average.
- Corrected defensive action probability to account for decision interval. It previously rolled a large chance eight to twelve times per second, undermining the intended Warm-Up restraint.
- Required a rear opponent to remain sensed for the configured reaction delay before a new defense. No human-input prediction is used.
- Rejected lane changes that would cross an overlapping kart even when the destination lane was clear. Applied the same occupied-space rule to attack, defense and the final chosen lane.
- Interpolated checkpoint/sector/lap/finish crossings inside the fixed tick and sorted same-tick finishes by crossing time. Equal-progress running karts retain their established order instead of swapping by entrant ID.
- Confirmed a flared shortcut only at the first authored gate wholly beyond the main road. A normal road line previously entered Backstage's wide mouth and incurred a false failed-route/wall penalty. Explicit authored confirmation gates remain authoritative; track geometry and art were not changed.
- Extended opt-in telemetry with profile identities, kart/wall contact separation, major-impact counts, lap incident flags, leading/battle time and late position changes. Added repeatable native matrix tooling and throughout-race profiler sampling. Bulk null-graphics tests can skip draw submission behind a development-only flag; rendered performance runs retain all drawing.
- Fixed a native Iron Chorus Warm-Up seed `731` recovery loop: backing away from a ramp was counted as successful driving, repeatedly erasing the fallback timeout. The reset now clears only after sustained forward driving; the original checkpoint-safe reset and its real time loss remain. A regression reproduces the erroneous reverse-speed success check before the fix.
- Moved the keyboard smoke test's drift placement from an elevated bend to the long starting straight. The original placement released drift off-road and intermittently missed boost; game controls were not altered.
- Removed a remaining eight-racer Headliner assumption from the co-op results regression. It now reads the configured field size; the runtime already returned all twelve standings rows.

## Evidence and interpretation

Native Defold **1.14.0** and the real Bullet collision resources are authoritative for the full-distance matrix. Analytic Lua races were used for narrow reproductions and tuning comparisons, not substituted for native collision/race acceptance. Official 1.14.0 script/fixed-update, contact, raycast and profiler references were consulted through the project MCP.

Seed `731` is the main matrix seed; `1907` repeats Warm-Up and Legendary; rendered Legendary observations use `1907` and `5501`. Completed tuning races from superseded builds are kept separate from the final-build matrix. Unfinished/cancelled batches do not count as completed races.

Position gains include checkpoint/route progress changes and are **not equivalent to completed passing maneuvers**. Battle time means another sensed kart within 18 m longitudinally, not proof of prolonged wheel-to-wheel contact. Contact counters are per-driver debounced events until the field finishes; they can include contact with an already-finished kart, and a two-kart contact may appear in both drivers' rows. Major impacts use impact speed, not persistent kart damage. Clean lap statistics exclude standing starts and any lap with a recorded mistake, major impact, failed route or recovery; this is a telemetry definition, not a video review of every lap.

Native matrix evidence and measured driver/difficulty tables are recorded below. Raw logs remain under `build/evidence/final-polish`; the portable CSV reports retain the measurements without checking engine binaries or temporary captures into source control.

## Observed driver behavior

These are **twelve driving profiles of six existing playable characters**. Each profile has a strength and trade-off, but recognizing all twelve by feel without reading telemetry still needs human playtesting. Pit tendency is **unavailable for every row** because there is no serviced pit strategy in this checkout. Contact counts include walls; they are not a direct aggression score.

| Driver/profile | Observed strength and common behavior | Weakness/trade-off | Aggression and consistency observations | Shortcut/jump behavior | Distinct in testing? |
|---|---|---|---|---|---|
| Mika Blaze — default | Active midfield racer; repeatedly starts passing moves and uses alternative routes | Many attempts are abandoned rather than converted | Assertive, with fewer mistakes than attacking Mika | Uses both routes and risky launches when available | Yes in telemetry; visual identity shared with variant |
| Mika Blaze — late attacker | One of the busiest attackers; keeps trying to regain positions | Highest mistake burden; extra attacks do not reliably improve finish | More volatile than base Mika; deliberate pace/risk trade-off appears in races | Frequent route use, with imperfect execution | Strongest measured risk/consistency distinction |
| Jax Riot — default | Strongest overall pace/results; repeatedly leads long races | More mistakes and contacts than the clean technical profiles; little passing required while leading | Assertive, fast, less clean than Nova; top-speed kart contributes | Frequent alternatives; route decisions do not all succeed | Strong front-runner identity; roster balance needs continued review |
| Jax Riot — pressure defender | Repeated podiums and several wins; defensive actions are present, but totals are close to base Jax | Front-running limits opportunities to demonstrate prolonged defense | Fewer mistakes than base Jax in the sampled field; a stronger defensive identity is not established by action totals | Less route use than shortcut-hunting base Jax | Consistency/results differ; prolonged defensive identity needs direct observation |
| Nova Pulse — default | Among the lowest-contact and lowest-mistake racers | Usually finishes near the back; technical cleanliness does not overcome the slower kart on every track | Clean and restrained in the measured races | Completes most attempted alternatives without using every opportunity | Clean profile visible; pace weakness is substantial |
| Nova Pulse — late braker | More passing and route attempts than base Nova | Extra commitment has not produced podiums in the sampled races | More assertive than base Nova, while remaining relatively low-contact | More route attempts than base Nova | Numerical behavior differs; the pair is still visually similar |
| Miles Groove — default | Wins some races despite a weak overall average; route choices can produce large gains | Results vary considerably with traffic and seed | More contacts than clean attacking Miles | Frequent successful alternatives | Clear high/low-result trade-off |
| Miles Groove — clean attacker | Much less contact than base Miles, with repeated attack attempts | Clean racing has not translated into many wins | Cleaner traffic behavior; actual mistakes still depend on pressure/context | Frequent alternatives, usually completed | Contact/attack distinction appears in telemetry |
| Ella Rune — default | Regular upper-midfield finishes and some podiums | Fewer wins than steady Ella; does not convert every attempted pass | Restrained style; mistake counts are lower than several aggressive racers | Chooses fewer alternatives than the hunters | Distinct results and route restraint |
| Ella Rune — steady climber | Repeated wins and podiums; remains competitive with both Jax profiles | Still has real mistakes and contacts; configured consistency is not immunity | Strong overall results; low variance must be assessed within each track/difficulty, not from pooled lap times | Conservative route preference remains measurable | Strong results distinction; calm driving feel needs human review |
| Kira Volt — default | Active midfield pressure and repeated attack decisions | Low conversion of attempted passes | Moderate aggression; pressure often becomes another attempt rather than a gain | Uses alternatives, with fewer attempts than route-specialist Kira | Measured midfield/route distinction |
| Kira Volt — route specialist | More route attempts/completions and passing activity than base Kira | More mistakes and contact; risk does not reliably earn a podium | More eventful than base Kira, with a clear cost | Stronger alternative-route commitment; imperfect choices remain | Route preference appears in actual decisions |

The labels above describe the sampled races, not guarantees of a finishing order. Base pairings are Jax/Road Howler, Ella/Ironclad, Nova/Static Spark, Miles/Groove Machine and Mika or Kira/Riff Runner. Attacking Mika uses Road Howler; late-braking Nova and clean-attacking Miles use Ironclad. Kart choice contributes to pace and traffic behavior. Road Howler trades its 1.04 speed multiplier for 0.97 acceleration and steering; Ironclad has 1.03 speed/grip, 0.96 acceleration, 0.97 steering and 1.08 weight. Those are ordinary selectable handling values shared with humans.

<!-- MEASURED_RESULTS_START -->
## Final native matrix results

**35 distinct full-distance cases passed on the final recovery build: 420 driver starts and 2,940 completed driver laps.** Every case finished all twelve entrants with the selected lap count. Seed `731` covers all five difficulties on all five tracks; seed `1907` repeats Warm-Up and Legendary on each track. The earlier Iron Chorus Warm-Up failure is preserved as a resolved historical failure, with a focused native trace replay and the successful final matrix case.

| Track | Warm-Up | Opening Act | Headliner | Encore | Legendary Set |
|---|---:|---:|---:|---:|---:|
| Iron Chorus | 2 passed | 1 passed | 1 passed | 1 passed | 2 passed |
| Razorline Riot | 2 passed | 1 passed | 1 passed | 1 passed | 2 passed |
| Machine Reign / Thunderforge Circuit | 2 passed | 1 passed | 1 passed | 1 passed | 2 passed |
| Frostfire Run | 2 passed | 1 passed | 1 passed | 1 passed | 2 passed |
| Cathedral of Ash | 2 passed | 1 passed | 1 passed | 1 passed | 2 passed |

Portable case results are in [final-race-cases.csv](reports/final-race-cases.csv); raw per-driver events and every lap are in [final-race-native-drivers.csv](reports/final-race-native-drivers.csv). The win/lap tables below use only these final-build cases. Earlier comparison builds and separate rendered observations are not mixed into this balanced cohort.

## Difficulty behavior measured

The pace column compares **Iron Chorus only**, including standing starts and incidents. Contact/mistake rates use the balanced all-track cohort and are per driver lap. Counts are observed decisions/events, not a subjective difficulty score.

| Difficulty | Races | Iron mean lap | Passes / attempts | Defenses | Kart contacts/lap | Wall contacts/lap | Mistakes/lap |
|---|---:|---:|---:|---:|---:|---:|---:|
| Warm-Up | 10 | 91.27 s | 6 / 324 | 31 | 1.094 | 0.708 | 1.783 |
| Opening Act | 5 | 77.50 s | 17 / 393 | 47 | 0.733 | 0.263 | 1.200 |
| Headliner | 5 | 73.12 s | 63 / 775 | 76 | 0.988 | 0.340 | 0.952 |
| Encore | 5 | 71.60 s | 60 / 868 | 97 | 0.963 | 0.465 | 0.483 |
| Legendary Set | 10 | 70.22 s | 177 / 2160 | 282 | 0.743 | 0.455 | 0.248 |

- **Warm-Up:** slower laps, restrained attacks/defense and frequent small contextual errors. The full field finishes, including the repaired recovery scenario. Very low AI pass conversion can look processional; giving a human clear opportunities remains a direct-playtest question.
- **Opening Act:** pace and racecraft activity increase over Warm-Up. Passing exists but some races convert few attempts. Suitable casual challenge is a candidate judgment, not a measured human win rate.
- **Headliner:** active attacks, routes and defensive actions over seven laps, with changes after lap two. This is the intended baseline; enjoyable sustained midfield battles still need personal evaluation.
- **Encore:** faster pace and fewer errors per lap, with more confident passing. Contact remains a real physical consequence; no condition-based strategic cost exists to judge yet.
- **Legendary Set:** strongest pace, lowest contextual mistake frequency and the most passing activity in the measured cohort. Different winners and finishing orders occur, but large gaps and long-held leads also occur. Shared physical limits and zero catch-up support fairness; full-field human P1/P2/P3 attainability remains unverified.

Pit relevance is **unavailable on every difficulty**: prepared roads are not repair/service strategy. Difficulty changes competence while the per-driver trait contributions remain. Telemetry supports several personality differences across modes, but does not establish that every profile is recognizable without labels.

## Wins, podiums and observed event distribution

| Profile | Starts | Wins | Podiums | Mean finish | Passes / attempts | Mistakes |
|---|---:|---:|---:|---:|---:|---:|
| Ella — default | 35 | 0 | 7 | 4.83 | 34 / 405 | 102 |
| Ella — steady climber | 35 | 6 | 26 | 3.20 | 23 / 275 | 131 |
| Jax — default | 35 | 19 | 29 | 2.46 | 27 / 262 | 213 |
| Jax — pressure defender | 35 | 6 | 27 | 2.77 | 31 / 318 | 176 |
| Kira — default | 35 | 0 | 1 | 7.83 | 29 / 482 | 115 |
| Kira — route specialist | 35 | 0 | 2 | 6.86 | 38 / 470 | 181 |
| Mika — default | 35 | 0 | 1 | 6.86 | 28 / 430 | 172 |
| Mika — late attacker | 35 | 0 | 2 | 7.23 | 33 / 475 | 411 |
| Miles — clean attacker | 35 | 0 | 5 | 7.69 | 29 / 423 | 124 |
| Miles — default | 35 | 4 | 4 | 7.74 | 22 / 339 | 163 |
| Nova — default | 35 | 0 | 1 | 10.06 | 14 / 305 | 112 |
| Nova — late braker | 35 | 0 | 0 | 10.49 | 15 / 336 | 90 |

The strongest individual profile is Jax — default with 19/35 wins (54.3%). That is below the specified 80–90% failure case, but it is a substantial advantage and remains a balance concern. The ordinary selectable kart differences contribute; no scripted leader penalty was added. Full defenses, contact categories, major impacts, recoveries, shortcuts and risky jumps are in [final-race-win-distribution.csv](reports/final-race-win-distribution.csv). Major-impact counts are not a count of unique crashes or persistent damage.

The two preserved seeds produced different full finishing orders in 10/10 track/difficulty pairs. That demonstrates variation, not a guarantee that every race tells a compelling story. Position gains after lap two are recorded separately from strict passes.

## Lap-time statistics

Representative **Iron Chorus / Legendary** values combine both final-build seeds, 22 laps per profile. Variance is in seconds squared and includes starts/incidents. “Worst clean” excludes the standing start and laps marked with a mistake, major impact, failed route or recovery. Incident counts are driver laps with one or more such flags, not separate incident events.

| Profile | Mean | Median | Variance | Best | Worst clean | Incident laps |
|---|---:|---:|---:|---:|---:|---:|
| Ella — default | 68.86 | 67.98 | 6.80 | 65.75 | 70.85 | 17 |
| Ella — steady climber | 69.50 | 68.91 | 11.41 | 65.56 | 71.80 | 12 |
| Jax — default | 68.27 | 67.97 | 2.44 | 66.15 | 70.45 | 19 |
| Jax — pressure defender | 68.30 | 67.98 | 1.17 | 66.46 | 69.61 | 15 |
| Kira — default | 71.23 | 70.55 | 7.53 | 68.23 | 75.67 | 14 |
| Kira — route specialist | 70.37 | 69.57 | 8.31 | 67.18 | 72.73 | 15 |
| Mika — default | 70.81 | 69.53 | 14.34 | 67.70 | 74.09 | 12 |
| Mika — late attacker | 70.51 | 69.97 | 8.11 | 67.39 | 70.12 | 14 |
| Miles — clean attacker | 70.99 | 70.19 | 9.30 | 67.53 | 73.60 | 11 |
| Miles — default | 70.07 | 69.60 | 4.90 | 67.91 | 71.95 | 10 |
| Nova — default | 71.86 | 71.04 | 8.11 | 68.76 | 77.25 | 8 |
| Nova — late braker | 71.84 | 70.73 | 10.88 | 68.74 | 73.95 | 8 |

The complete per-track, per-difficulty, per-profile mean, median, variance, best, worst, clean mean/variance and incident counts are in [final-race-lap-statistics.csv](reports/final-race-lap-statistics.csv). Mixing all tracks into a single variance would obscure consistency, so that is not used to rank personalities. Small clean-lap samples, traffic, kart choice and route decisions still affect these comparisons.

<!-- MEASURED_RESULTS_END -->

## Fairness audit

Catch-up maximum is **0% in every difficulty**. Quality configuration forces rubber banding to zero. No leader penalties, scripted incidents, forced late-race catches, fatigue or hidden acceleration/grip/boost changes were added. AI supplies ordinary controller inputs through the shared kart controller; speed, braking, grip, boost limits and collision response use the same kart tuning as human driving. Recovery resets speed to zero; AI recovery also has a hold before driving resumes.

The solo strong-driving reference completed Iron Chorus in 70.10 / 68.72 / 68.23 s with no recorded hits or recoveries. This demonstrates a useful shared-physics pace reference. It does **not** establish that a strong human wins a full-field eleven-lap Legendary race. That remains a personal playtest requirement.

Pit time, repair fairness, condition degradation and condition-aware shortcut/strategy decisions cannot be certified: those runtime systems are absent. No test-only forced damage or fake pit-stop evidence was introduced.

## Performance measurements

Defold's own profiler was used with twelve active Legendary racers. Native Vulkan logs identify **AMD Radeon 780M Graphics (RADV PHOENIX)**. The following bounded rendered starts use the final balanced build, a development engine, solo view, AUTO quality at MEDIUM tier and a 60 FPS cap. The larger requested window was resized by the desktop; its actual dimensions and automatic scale changes are reported below. The machine was also running other work; our own bulk race engines were paused for these samples. These are absolute observations, not an isolated before/after regression comparison.

| Window | Actual scene target | Frames measured | Mean FPS | Median frame | 95th percentile | Maximum |
|---|---|---:|---:|---:|---:|---:|
| 1280×720 | 1152×648 (0.9 scale) | 1020 | 59.92 | 16.66 ms | 17.64 ms | 27.54 ms |
| 3072×1776 actual | 2458×1421 (0.8 scale after two AUTO changes) | 637 | 37.41 | 26.72 ms | 33.64 ms | 44.45 ms |

The second row is **not a 2560×1440 benchmark**. It shows that this larger actual window did not sustain 60 FPS on the active host, even after AUTO reduced scene resolution. No controlled before/after regression conclusion is drawn from it.

Four separate rendered profiler frames at race times 10.02–14.50 s measured the fixed gameplay script at **1.234–2.485 ms per tick** and the Bullet world at **0.264–0.337 ms per tick**. Each had twelve gameplay ground raycasts (0.094–0.123 ms together) plus one render/update raycast. Collision callback scope duration was 0.001 ms in those frames. These sample frames do not cover every worst-contact incident. Process memory was approximately 371–372 MiB and Lua memory 15.2–16.6 MiB; four samples do not establish an allocation rate or a leak-free long session.

Full eleven-lap native races additionally cover race-time progression, contacts, AI decisions and late laps. There are sixty null-graphics profiler samples across the five tracks, twelve per track from approximately 20 to 746 race seconds. This reaches late Iron Chorus laps but does not sample every other track's final lap. Null-graphics samples retain the actual fixed gameplay/Bullet workload but skip draw submission; their frame times are not GPU performance evidence. Dividing each accumulated scope by its fixed-tick count gives the following observations under concurrent host load:

| Track | Median gameplay / tick | Highest sampled gameplay / tick | Median Bullet / tick | Highest sampled Bullet / tick |
|---|---:|---:|---:|---:|
| Iron Chorus | 2.063 ms | 6.201 ms | 0.386 ms | 0.961 ms |
| Razorline Riot | 1.366 ms | 6.534 ms | 0.315 ms | 2.043 ms |
| Machine Reign | 1.314 ms | 5.242 ms | 0.299 ms | 2.279 ms |
| Frostfire Run | 1.408 ms | 12.675 ms | 0.399 ms | 3.864 ms |
| Cathedral of Ash | 1.266 ms | 2.098 ms | 0.280 ms | 0.467 ms |

These sparse samples include scheduling spikes and are not a continuous worst-frame bound. AI sensing remains staggered; no per-tick all-track search or new release telemetry listener was introduced by the polish. Telemetry is opt-in and returns before attaching listeners or sampling when disabled; its separate incremental cost was not isolated experimentally.

The first attempted rendered `5501` Iron Chorus run ended before the field finished and is retained as incomplete evidence, not a completed race or a proved script fault. A separate full rendered Frostfire Legendary run on the final recovery build **passed all twelve entrants over eleven laps**. Jax's default profile won in 1030.385 s, 9.773 s ahead of defensive Jax; the last finisher arrived at 1095.712 s. It recorded 39 completed passes and no hard resets. This separate rendered observation is excluded from the balanced 35-case statistics. No condition/pit-strategy performance workload can be measured while those systems are absent. Portable benchmark and scope values are in [final-race-performance.json](reports/final-race-performance.json).

## Regression checks and limitations

The required normal build, runtime smoke and keyboard input smoke have passed during this pass. The input probe initially failed under crowded host load and at its previous bend placement; the corrected straight placement completed the real keyboard sequence. The previously stale Cathedral GLB signature cleared after the pre-existing asset rebuild finished; the current full validation has passed asset/source checks and is running gameplay regressions. The gameplay changes did not modify `assets/source` or alter track layouts/art.

The Python regression suite passed 217 tests. Targeted final-format, personality, occupied-space, route-mouth and photo-finish tests pass; a new equal-progress ordering regression failed before its fix and passes afterward. Complete final validation results are recorded after the last checks below.

Semgrep ran 151 applicable Python rules over the changed Python tools. Its subprocess warning refers to an explicit argument-list invocation of the intentionally user-selected local Defold engine in a development harness; it does not use a shell. It was reviewed as an intentional local test runner. The attempted `p/lua` registry ruleset was unavailable, so this is not a claim of a Lua Semgrep scan.

## AI racing, traffic and long-race observations

The field runs independently of the player in the native matrix. It attempts passes, performs defensive moves, chooses alternative routes, makes mistakes and changes positions after lap two. Passing conversion remains modest, especially in Warm-Up. An attempted move is not counted as completed until the target is more than four metres behind; abandoned attacks and route-based position changes do not inflate that counter. Analytic abort diagnostics predominantly found loss of speed advantage and occupied/narrow lanes. The safety checks were retained rather than loosening overlap protection to improve a statistic.

On Legendary, some races have close finishes and others develop a substantial lead. The original seed-731 samples included a 0.192 s Machine Reign margin and a 23.506 s Frostfire margin; the seed-1907 Frostfire margin was 9.055 s. Those are examples from the pre-recovery-fix comparison cohort, not prescribed outcomes. Long-race position changes continue, particularly on Machine Reign and Frostfire, but repeated leading time also shows that a leader can remain unchallenged. Late position gains alone do not establish sustained midfield battles. The report does not certify that all eleven-lap races meet the desired entertainment bar.

Defense uses sensed positions/velocities, a reaction delay, one committed line and a cooldown. Crossing an overlapping kart is rejected. Regression tests cover occupied space and delayed defense; native races show defensive actions and real contact. They cannot establish that every squeeze looks legal or that every prolonged side-by-side encounter feels good. No aggression increase was introduced to manufacture collisions. Light rubbing and major impacts are counted separately; contact does not cause a persistent condition value because that system is absent.

Shortcut and risky-jump attempts vary by profile and difficulty. They use the existing contextual decision system. Failed alternatives remain possible. The flared-mouth correction prevents a safe main-road line from being punished as a failed shortcut; it does not add special AI-only handling. The native probe checks route checkpoint accounting, route completion and the absence of pit-lane intrusion. It does not validate serviced pit strategy.

Repeated starts use the complete twelve-slot grid and two preserved seeds. Grid separation, occupied-space rules and completion are checked. Rendered Frostfire captures showed three karts abreast with available space during the starting sequence, then cars following at intervals on a town straight and a later stretch with no nearby rival visible. These are limited observations, not proof of continuous close fighting. Hundreds of individual starts and every side-by-side encounter were not manually video-reviewed. Seeded AI decisions are reproducible; Bullet results on a busy host are not claimed to be bit-for-bit identical across frame scheduling.

Existing shortcut decisions consider race stage and position: a chasing driver can become more willing to take an alternative later in the race. Ordinary attack/defense continues through the finish. No dedicated final-corner attack policy or strategic pit finish decision is implemented or certified here. No lap-triggered drama, leader slowdown, fatigue, mandatory incident or scripted winning percentage was added.

## Conceptual pass record

| Pass | Result and verification |
|---|---|
| 1. Driver differentiation | Audited the untouched roster first; replaced repeated profiles, retained trait contributions and measured per-profile decisions/results. Six character identities remain a presentation limitation. |
| 2. Warm-Up accessibility | Corrected over-frequent defense; full twelve-kart three-lap races, both seeds, small contextual mistakes and generous spacing. Human accessibility still requires driving. |
| 3. Headliner balance | Full seven-lap races on all tracks; passing, defensive actions, routes, incidents and late changes measured. Treated as the baseline rather than independently rebuilding each mode. |
| 4. Encore challenge | Full nine-lap field completion and event/pace comparison. No new physical advantage. |
| 5. Legendary fairness | Multiple full eleven-lap races, zero catch-up, shared controller limits, recovery consequences and native profiling. Human P1/P2/P3 outcomes remain unverified. |
| 6. AI versus AI | All twelve entrants drive autonomously; win/podium, passing and late-position distributions recorded. Modest passing conversion and sometimes static leaders remain concerns. |
| 7. Pit/condition | Audited actual runtime; roads and recovery exist, condition/service/strategy do not. Associated acceptance criteria remain open. |
| 8. Track edge cases | Corrected false flared-mouth route entry and the native ramp recovery loop; replayed the failing seed and ran all five tracks. |
| 9. Performance | Real Defold profiler, repeated rendered benchmark, throughout-race native samples. No isolated before/after regression or missing-system workload claim. |
| 10. Regression/cleanup | Final-format/physics/ranking/route/recovery assertions, authoritative build and smoke, keyboard input smoke, Python regression and security review. Temporary probes remain outside release assets; useful tools require development flags. |

## Reproducible developer testing

The preserved scenarios are `731` (main matrix and the Iron Chorus Warm-Up ramp recovery), `1907` (repeat Warm-Up/Legendary) and `5501` (rendered observations). The pre-fix ramp trace and successful replay are retained under `build/evidence/final-polish/stall-repro-native` and `stall-fixed`. The recovery test is meaningful: the analytic race alone did not reproduce the native wall trap. Normal new races already derive a varying seed from launch time; developer overrides and restart seed preservation remain available. No test seed was hardcoded into normal race startup.

After a normal archived development build, the developer matrix can run as follows, using a real **Defold 1.14.0 headless engine** that provides the null graphics adapter:

```sh
RIFF_GRAPHICS_ADAPTER=null RIFF_PROJECT_FILE=build/default/game.projectc \
python3 tools/validation/race_polish.py /path/to/1.14.0-headless-dmengine \
  --workers 3 --seeds 731 --profile --output build/evidence/final-polish/replay
```

Omit the null adapter and use a normal engine for rendered observation. Do not treat null-graphics frame times as rendered FPS. The runner verifies that a requested null adapter was actually selected. `foundation_probe.run` also supports a bounded driver trace with `trace`, `trace_start` and `trace_interval`; those diagnostics do not change driver controls. Normal release startup does not enable the matrix, trace, telemetry dump, profiler dump or headless draw-skip flags.

## Acceptance limits

The format, unique driving profiles, shared physical limits, zero catch-up, focused fairness fixes, all-track automated completion and reproducible evidence are concrete deliverables. The following requirements remain open:

- Twelve separately named/presented characters: the checkout has six characters represented by twelve profiles.
- Kart Condition, damage-aware decisions, real pit repair cost and varied AI pit strategy: the runtime implementations are absent.
- A human-confirmed accessible Warm-Up, enjoyable Headliner, demanding Encore and beatable full-field Legendary.
- Visually recognizable personalities for all twelve profiles, sustained legal side-by-side pressure and consistently engaging long-race midfield battles.
- A controlled performance regression comparison and target-hardware/gamepad sign-off.

These are not waived acceptance criteria. No fake condition metrics, pit counts or player win-rate claims are used to close them.

## Daniel's final playtest

1. Drive Warm-Up from the back: judge whether the full field leaves useful passing room without constant squeezing.
2. Drive Headliner on every track: judge attack commitment, side-by-side space and whether repeated rivals feel different without reading profile numbers.
3. Run several full Legendary races, including an excellent race and a race with one significant incident. Check that P1 is possible and the loss of positions has understandable causes.
4. Watch P4–P10 after lap two and through the final lap. Decide whether the measured activity produces enjoyable battles rather than a stretched train.
5. Compare base Mika with attacking Mika, base Jax with defensive Jax, and both Kira profiles. Decide whether the duplicate character presentation is acceptable or twelve distinct named drivers are required before release.
6. Recheck Backstage/Amp entries and close finish-line crossings. Report a track, difficulty, seed and approximate lap/time for any repeatable wall hit or ranking problem.
7. Evaluate actual gamepad feel and long-session comfort on the intended controller and target hardware. Keyboard injection and model tests cannot replace that judgment.
8. Resolve the checkout mismatch for Kart Condition and serviced pit stops before accepting their associated criteria. Existing pit roads alone do not provide that gameplay.
