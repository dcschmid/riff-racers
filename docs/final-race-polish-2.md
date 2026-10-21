# Final race polish, second pass — 16 October 2026

> **Update 2026-10-17/18:** the kart and shortcut findings of this report were taken further in [competitive-calibration.md](competitive-calibration.md): the AI
> now drifts on any sustained bend (two tracks had no authored hint), takes safe shortcuts as a rational choice, performs like the starter kart whatever kart it
> is shown on (`kart_speed_share` stays 1.0 and is no longer a lever for production fields), uses SplitMix64 streams keyed by driver identity, and the
> difficulty ladder was recalibrated against a reference driver. The numbers below describe the state of 16 October.


This is the report of the second balancing pass over the competitive AI. It follows [final-race-polish.md](final-race-polish.md)
(15 October), which fixed the format, replaced the repeated roster with twelve distinct profiles and recorded the first native
matrix. This pass measured that result again, found that **kart top speed, not the driver, decided the field**, and tuned the
AI, the roster pairing and several track-specific failures accordingly. It is not a release approval, and it is not a human
playtest: every statement below is either a measurement or marked as a judgement that still needs Daniel's hands.

## 1. What this checkout does and does not contain

The task brief assumed Kart Condition, serviced pit stops and AI pit strategy. **They do not exist** in this checkout (prepared pit
lanes, pit routes and recovery do). Nothing was invented for this pass: all criteria that depend on them (Kart Condition polish,
pit strategy variety, pit-time fairness, condition-aware decisions) are **not testable and not claimed**. The brief also assumed
twelve drivers; the roster has **six characters, each with a default and a bounded variant profile**, i.e. twelve distinct driving
profiles that share six names (an AI "Jax Riot #2" can be the defensive variant). Twelve separately named and drawn characters
remain a content task, not a tuning task.

## 2. Final difficulty configuration

| Difficulty | Racers | Laps |
|---|---:|---:|
| Warm-Up | 12 | 3 |
| Opening Act | 12 | 5 |
| Headliner | 12 | 7 |
| Encore | 12 | 9 |
| Legendary Set | 12 | 11 |

`game/content/foundation/difficulties.json` is the single source (`racer_count`, `lap_count`); generated Lua, the HUD, setup,
pause, results, records and the AI counts derive from it. `tests/competitive_ai.lua`, `tests/final_polish.lua` and
`tools/validation/foundation.py` assert 12 racers and `2·rank+1` laps; `rubber_band` is validated to be exactly 0. A search for old **Update, 20 October 2026:** the rule changed on the owner's decision; `rubber_band` is now the strength (0..1, shipped 1.0) of a bounded pack pace that never goes beyond a flawless driver and writes no kart field ([ai-pressure.md](ai-pressure.md) section 7).
assumptions found only historical verification documents (`docs/verification.md`, `docs/handover-track-5.md`,
`docs/frostfire-rescue-pass.md`, `docs/competitive-ai-worklog.md`), which are marked or noted as superseded. No code, UI or test reads
a 5/6/8/10 field or a 3/4/5/6/7 lap ladder. Native full-distance races on all five tracks completed with the selected lap counts
and twelve finishers (section 9).

## 3. What the measurement showed (before this pass)

All "before" numbers use the previous pass's working tree (uncommitted) and the same harness as the "after" numbers.

* **Pace by kart.** Putting three very different personalities (technical Nova, opportunist Kira, steady Ella) on the same kart
  gave solo Headliner lap times within **0.05%** of each other. Changing only the kart moved the lap by up to **5.1%**:
  Road Howler 0.976, Ironclad 0.981, Riff Runner 1.003, Groove Machine 1.012, Static Spark 1.028. The AI drives flat out almost
  everywhere, so skill-dependent cornering and braking rarely bind; only top speed does.
* **Consequence in races.** 50 analytic races (5 tracks × 5 difficulties × seeds 731/1907): the AI-only finishing order was the kart
  order. Jax default won 34%, five profiles never won, mean finishing position ran from 2.6 to 11.4, and the same seven profiles
  (the ones on Road Howler/Ironclad) filled the front. The previous native matrix agreed (Jax profiles won 25 of 35).
* **Shortcuts.** A flat competence bonus meant every driver took about 0.3–0.5 shortcuts per lap at Headliner regardless of taste.
* **Contacts.** 0.7–1.1 kart contacts and 0.3–0.7 wall contacts per driver-lap in the previous native matrix (Warm-Up was the worst
  mode at 1.09 and 0.71).
* **Repeated wall hits** were not general clumsiness. Native contact maps (new telemetry) put them at a handful of objects:
  Backstage Cut's stage crates, the solid cheeks of the stone ramps (`rampbody` colliders; 21–29 m/s head-on impacts), the
  Glacier Cut zig-zag and the Razorline start kickers.

## 4. Changes and why

Everything is AI decision logic, data or dev tooling. No kart statistic, track art, layout or asset master was touched.

1. **Roster pairing and kart pace.** `ai.json` `kart_speed_share = 0` stops an AI driver from turning a fast kart's top-speed margin
   into pace (it can only lower the AI's target, never raise it; slow karts stay slow). The remaining effects of grip and boost handling
   (about 1%) are balanced by the pairing in `racers.json` `race_entries`, chosen by measuring all 12 profiles on all four usable karts
   (240 solo runs): cautious drivers on the grippy karts, route hunters on the neutral ones. Static Spark has no profile that can offset
   its 2.3% deficit and is no longer used by the AI roster; it remains a garage kart.
2. **Shortcut appetite belongs to the driver.** `special.think` now multiplies the driver's own trait for the route by competence
   (saturating at Headliner). A hunter keeps taking routes in Warm-Up, a cautious driver keeps declining them at Legendary
   ("Legendary improves execution, it does not erase preference"). This is the lever that gives personalities a real pace effect
   (about 7% of lap time per unit of route use) and the reason the pairing could be solved at all.
3. **Launch reaction.** Each entrant reacts to the green light after a seeded delay scaled by the difficulty's reaction time and the
   driver's aggression (Warm-Up 0.10–0.40 s, mean 0.24 s; Legendary 0.03–0.11 s, mean 0.06 s; measured over 40 seeds). A human who holds the throttle through the countdown launches
   first. Starts no longer begin with twelve identical launches.
4. **Lane preference.** A small seeded lateral preference on open road (≤0.9 m, faded in bends) stops the field from following one line
   into the first corner.
5. **Severe errors.** Rare "overdrive" errors (too much speed into a corner, running wide to the outside) are drawn from the existing
   mistake system. Their share follows the risk trait and is scaled by difficulty. They are the only errors that cost real time; the old
   hesitation/early-brake errors cost roughly a tenth of a second and could not throw a race away.
6. **Final lap.** `final_lap` and `last_stretch` (the last 120 m of the final lap) raise the appetite to attack and defend and trim the
   side margin by the risk trait. Occupied-space rules are unchanged.
7. **Solid scenery in corridors.** Backstage Cut has four authored solid stage crates; the route driver treated the corridor as empty and
   hit crates 3 and 4 over and over (at least 16 route failures in one 11-lap Legendary race — the probe stops logging at 16 — each costing half the speed and the route reward). Corridor
   routes now detour around authored collision boxes (`route_obstacles`, from the track's own collision data), and aim to the inside of
   sharp corridor kinks (Glacier Cut). Native 3-lap Legendary race: 10 route failures → 0, all 35 shortcut entries completed.
8. **Stone ramps.** A kart that reached a ramp far from its plank, or over its flanks, met the solid cheeks head-on. The driver now
   compares the time a lane change needs (lane rate plus a measured 1.1 s of steering lag) with the time left; it commits to the plank
   only if it fits, otherwise it declines for the lap and passes beside the ramp (clearance 1.7 m). A kart over a ramp's flanks leaves on the
   nearer side and may never go faster than it can still stop from, with a one-metre halo for neighbours pushing it in. Pass lanes are
   tested against ramp bodies. The planning window for stone ramps grew from 3.4 s to 7.0 s of travel (a later measurement, section 13a, showed 5 s was still too short), and a kart standing between a ramp's cheeks goes up the plank instead of aiming through the wall.
9. **Telemetry (development only).** New lines: `RIFF_LAP_CONTACTS`, `RIFF_ROUTE_LAPS`, `RIFF_CONTACT_MAP`, `RIFF_WALL_OBJECT`,
   `RIFF_WALL_HIT`; new fields `aborted`, `start_contacts`, `severe`, `declined`. Contacts after the finish flag are no longer counted
   (finished karts only coast, and the probe used to count them). `tools/validation/race_balance.py` turns logs into tables.
   `foundation_probe.lua` prints impact and collision object on route failures. Telemetry is off in normal play.
10. **Tests.** `tests/race_polish.lua` (127 assertions, registered in `validate.py`) pins pairing, launch variation, shortcut appetite at
    three difficulties, the crate detour, kink aim, ramp decline/escape/stop speed, ramp-aware pass lanes, pace compression, severe-error
    direction, final-lap attack rate and the absence of catch-up. `tests/competitive_ai.lua` fixtures for the paired Cathedral ramps now start
    inside the new planning window; `tools/validation/foundation.py` validates `mistake_severity`.

## 5. Method and limits of the evidence

* **Native** (real Defold 1.14.0 engine, Bullet): `foundation_probe.py` through a small matrix wrapper with `--laps`, immutable archived
  builds, seeds 731 and 1907. Native is authoritative for walls, ramps and contacts.
* **Analytic** (the pure-Lua harness `tests/competitive_report.lua` with an analytic ground and barrier clamp): the tuning loop. It has no
  wall contacts and cannot see ramp-body or crate collisions; those were verified natively only.
* **Solo pace**, a kart ladder and a profile × kart matrix isolated pace from traffic.
* The brief's "benchmark" driver is a mistake-free Legendary-level AI controller on the neutral kart. It is **not a human**.
* Position changes are order changes at the line; "passes" are completed overtakes (target more than 4 m behind).
* Contacts are debounced per driver (0.65 s). A two-kart contact appears in both rows. Contacts after the finish flag are excluded from every
  "after" number; the previous pass's tables include them, so they overstate the "before" side somewhat.

Raw data: `docs/reports/race-polish-2-*.csv` — analytic before/after (`-profiles-`, `-difficulties-`, `-tracks-`, `-races-`), native final build (`-native-final-*`), native previous build
(`-native-races`), lap statistics, the profiler samples, and the three benchmark sets — and `docs/reports/final-race-driver-traits.csv` (configured traits and the final kart pairing). Logs live under `build/evidence`
and the session scratch area, outside release content.

## 6. The twelve drivers

Analytic matrix on the final code: 50 full-distance races (5 tracks × 5 difficulties × seeds 731 and 1907, all 12 profiles every race, nobody driven by a
human). "Before" is the same matrix on the previous pass's tree. Sorted by mean finish after the pass.

| Driver profile | Kart | Archetype | Wins | Podiums | Mean finish (before) | Mean finish (after) | Mistakes /lap | Severe /lap | Route /lap | Jump /lap | Defences /race | Pass attempts /race | Kart contacts /lap |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Miles Groove (clean attacker) | Ironclad | clean_attacker | 20.0% | 54.0% | 3.84 | 4.22 | 0.55 | 0.04 | 0.46 | 0.23 | 1.16 | 15.14 | 0.1 |
| Ella Rune (steady climber) | Ironclad | steady_climber | 20.0% | 38.0% | 4.38 | 5.38 | 0.49 | 0.05 | 0.3 | 0.19 | 0.78 | 13.16 | 0.1 |
| Kira Volt | Road Howler | opportunist | 10.0% | 36.0% | 8.84 | 5.56 | 0.56 | 0.01 | 0.47 | 0.32 | 1.32 | 15.46 | 0.11 |
| Nova Pulse (late braker) | Road Howler | late_braker | 12.0% | 26.0% | 5.04 | 5.66 | 0.48 | 0.04 | 0.55 | 0.34 | 0.72 | 18.02 | 0.15 |
| Mika Blaze (late attacker) | Ironclad | late_attacker | 18.0% | 32.0% | 4.24 | 5.9 | 1.45 | 0.11 | 0.52 | 0.29 | 0.96 | 19.32 | 0.14 |
| Jax Riot (pressure defender) | Road Howler | pressure_defender | 2.0% | 22.0% | 4.06 | 6.02 | 0.69 | 0.03 | 0.43 | 0.33 | 1.28 | 19.6 | 0.15 |
| Jax Riot | Riff Runner | aggressive | 6.0% | 30.0% | 2.64 | 6.22 | 1.05 | 0.17 | 0.75 | 0.55 | 1.6 | 16.6 | 0.14 |
| Ella Rune | Ironclad | defensive | 4.0% | 20.0% | 6.7 | 6.98 | 0.47 | 0.01 | 0.34 | 0.31 | 0.82 | 17.82 | 0.13 |
| Miles Groove | Riff Runner | technical | 4.0% | 18.0% | 9.58 | 7.32 | 0.62 | 0.03 | 0.63 | 0.33 | 1.04 | 14.92 | 0.16 |
| Kira Volt (route specialist) | Riff Runner | route_specialist | 4.0% | 12.0% | 8.52 | 7.5 | 1.0 | 0.05 | 0.74 | 0.52 | 1.48 | 17.2 | 0.2 |
| Nova Pulse | Riff Runner | technical | 0.0% | 8.0% | 11.38 | 8.18 | 0.38 | 0.02 | 0.55 | 0.31 | 1.0 | 16.92 | 0.15 |
| Mika Blaze | Groove Machine | wild | 0.0% | 4.0% | 8.78 | 9.06 | 0.75 | 0.01 | 0.82 | 0.61 | 2.1 | 18.04 | 0.17 |

Observed (not just configured) behaviour, read from these figures and the native logs:

* **Miles Groove — clean attacker (Ironclad):** the quickest realized pace (0.993 of the field mean), moderate mistakes (0.55 per lap) and very few severe ones (0.04), moderate route use. Wins
  20% and reaches the podium in 54% of races — the strongest profile together with the steady Ella, and not dominant.
* **Ella Rune — steady climber (Ironclad):** the most conservative route and jump taker (0.30 and 0.19 per lap), calm (0.49 mistakes); wins 20% by pace and consistency, not by shortcuts.
* **Mika Blaze — late attacker (Ironclad):** the error-prone fast one: the most mistakes of the roster (1.45 per lap), severe errors 0.11 per lap and the longest time in the lead (19%), 18% wins. When it
  goes wrong it drops several places (mean finish 5.9).
* **Kira Volt (Road Howler):** the opportunist; 10% wins, mean finish 5.6, balanced route and jump use (0.47 / 0.32) and almost no severe errors (0.01).
* **Nova Pulse — late braker (Road Howler):** an attacker (18 attempts per race, the fewest defensive moves of the roster, 0.72), moderate errors, 12% wins.
* **Jax Riot — pressure defender (Road Howler):** the most pass attempts (19.6 per race) and the best conversion (8.3%), 1.3 defensive moves; wins only 2% — it fights a lot and rarely wins.
* **Jax Riot (Riff Runner):** the high-variance route hunter: 0.75 routes and 0.55 risky jumps per lap, 1.05 mistakes and the highest severe rate (0.17 per lap), 1.6 defensive moves. Wins 6%; its good races
  come from routes, its bad ones from the severe errors.
* **Kira Volt — route specialist (Riff Runner):** route and jump taste like Jax (0.74 / 0.52), 1.0 mistakes and a low severe rate; 4% wins, mean finish 7.5.
* **Ella Rune (Ironclad), Miles Groove (Riff Runner):** the middle: balanced route and jump use, low contact, no strong signature in these counters — the least distinct pair.
* **Nova Pulse (Riff Runner):** the quietest driver: the fewest mistakes (0.38 per lap) and almost no severe ones; no wins, mean finish 8.2.
* **Mika Blaze (Groove Machine):** the greediest line-taker (0.82 routes, 0.61 jumps per lap) and the most defensive actions (2.1 per race); the slowest realized pace (1.0067), no wins, mean finish 9.1 — the
  back-marker of the field. The default Mika is the human's grid slot in solo play, so this profile only appears as an opponent when the human picks someone else.

Recognizable-without-labels differences (measured, not watched): route use (about 2.7×) and jump use (3×), mistakes (about 4×) and severe errors (0.01 to 0.17 per lap), defensive moves (2.7×) and pass
attempts (1.5×). **Not** well separated: contact frequency, because overall contact is now low (0.10–0.20 kart contacts per lap), and lap-time variance, which is
dominated by whether a lap used a shortcut and by traffic (main-road clean-lap variation 0.76–2.4%, with no ordering by the consistency trait; consistency shows
in mistakes, not in lap spread). Twelve profiles that share six names and four bodies still need a human to judge whether they are *recognizable by feel*.

Drivers keep their identity across difficulties: the trait ordering (aggression, defence, consistency, route and jump taste) is asserted for every difficulty
in `tests/final_polish.lua`, and the route taste is re-asserted in `tests/race_polish.lua` (hunter vs cautious at Warm-Up, Headliner and Legendary).

## 7. Difficulty behaviour

Per-difficulty racecraft counters on the final code, 10 analytic races each (the analytic harness has no walls, so the native table below is the contact authority):

| Difficulty | Passes /driver | Attempts /driver | Defences /driver | Mistakes /lap | Severe /lap | Kart contacts /lap | Route /lap | Jump /lap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Warm-Up | 0.07 | 3.05 | 0.16 | 1.93 | 0.1 | 0.08 | 0.12 | 0.05 |
| Opening Act | 0.26 | 7.53 | 0.27 | 1.31 | 0.09 | 0.08 | 0.29 | 0.11 |
| Headliner | 1.07 | 18.5 | 1.12 | 0.81 | 0.08 | 0.13 | 0.54 | 0.31 |
| Encore | 1.64 | 25.95 | 1.87 | 0.47 | 0.02 | 0.17 | 0.62 | 0.44 |
| Legendary Set | 2.05 | 29.22 | 2.52 | 0.23 | 0.01 | 0.17 | 0.73 | 0.52 |

Native, real Bullet, full distance, **final build**: 30 races (all five tracks and difficulties at seed 731, plus Legendary at seed 1907), 0 failed. Contacts after the
finish flag are excluded. "Before" is the previous pass's native matrix (seed 731, with post-finish contacts counted, so its contact figures are somewhat overstated).
Per-race data: `docs/reports/race-polish-2-native-final2-races.csv`, aggregates `race-polish-2-native-final2-{difficulties,profiles,tracks}.csv`.

| Difficulty | Native races | Kart contacts /driver-lap | Wall contacts /driver-lap | Heavy impacts /driver-lap | Completed passes /race | Mistakes /lap | Severe /lap |
|---|---:|---:|---:|---:|---:|---:|---:|
| Warm-Up | 5 | 1.09 → **0.06** | 0.71 → **0.02** | 0.60 → **0.03** | 0.6 → **0.4** | 1.93 | 0.13 |
| Opening Act | 5 | 0.73 → **0.08** | 0.26 → **0.02** | 0.30 → **0.02** | 3.4 → **3.2** | 1.33 | 0.13 |
| Headliner | 5 | 0.99 → **0.12** | 0.34 → **0.07** | 0.32 → **0.06** | 12.6 → **12.4** | 0.96 | 0.11 |
| Encore | 5 | 0.96 → **0.13** | 0.47 → **0.08** | 0.28 → **0.11** | 12.0 → **19.2** | 0.55 | 0.05 |
| Legendary Set | 10 | 0.74 → **0.14** | 0.46 → **0.03** | 0.28 → **0.09** | 17.7 → **27.2** | 0.25 | 0.02 |

Contact is light and rare at every difficulty (0.06–0.14 kart contacts and 0.02–0.08 wall contacts per driver-lap, 0.03–0.11 heavy impacts) instead of roughly one kart
and half a wall contact every lap. Completed committed passes rose where racing is hard (Encore 12.0 → 19.2, Legendary 17.7 → 27.2 per race), stayed level at Headliner and
Opening Act (12.6 → 12.4, 3.4 → 3.2) and are rare in Warm-Up (0.6 → 0.4); the Warm-Up order still changes 3–8 times per lap through errors and shortcuts.
Two earlier matrices of this pass (the build before the ramp fixes) read 0.10–0.24 kart and 0.05–0.17 wall contacts per lap; the ramp work removed most of the rest.

Pace against the calibrated player bands (`tracks.json`, native clean flying laps, final build, seed 731):

| Difficulty | AI mean flying lap vs the player bands | Reading |
|---|---|---|
| Warm-Up | inside the **novice** band on all five tracks (Iron Chorus 87.1 s, band 78–92; Cathedral 111.2 s, band 102–118) | accessible; a normal player is clearly faster |
| Opening Act | upper **normal** band (Iron 78.2 s, band 70–80; Razorline 80.4 s, band 72–84) | a normal player is about level |
| Headliner | lower normal / upper expert boundary (Iron 73.3 s, normal 70–80, expert 65–72) | needs racing, not just driving |
| Encore | upper expert band (Iron 71.8 s) | pace almost equal to Legendary; the difference is racecraft |
| Legendary Set | slow end of the expert band, best laps mid-expert (Iron mean 71.0 s, best 66.4 s) | an expert lap is faster than the AI average, so winning means beating a full-pace field in traffic |

* **Warm-Up:** forgiving but alive. 1.9 small errors per lap, few committed passes among the AI (0.07 per driver) but the order changes 5.5 times per lap on average, little defending, few routes.
  Weakness: one clean driver can build a visible lead (Iron Chorus seed 731: +14 s, 10% spread).
* **Opening Act:** 0.26 passes per driver; routes and jumps appear (0.29 / 0.11 per lap). Fairness concern: none observed; challenge is unmeasured.
* **Headliner:** active (1.1 passes and 1.1 defensive moves per driver, 0.54 routes per lap), about 0.8 errors per lap. This is the baseline everything else was
  scaled from.
* **Encore:** about 0.5 errors per lap, 1.6 passes and 1.9 defences per driver, routes 0.62 per lap. Pace equals Legendary within 0.6%.
* **Legendary Set:** 0.23 errors per lap, the most passing (2.1 per driver, 27 per native race), defending (2.5) and routes (0.73) and the lowest error rate, with winning margins of 2.2–7.8 s
  over ten native races and six different winners in the analytic matrix. Fairness: no catch-up, no speed or grip advantage, no knowledge beyond sensed positions.

Pit relevance: **none** on any difficulty (no pit service exists). Player challenge beyond the benchmark below: not measured.

## 8. AI-only races: wins, podiums, variety

* Wins (analytic, 50 races on the final code): top profile 20% (before: 34%), ten of twelve profiles win at least once (Nova Pulse and the default Mika never do);
  mean finishing positions 4.2–9.1 (before: 2.6–11.4). The realized race-time index differs by 1.41% between the quickest and slowest profile (standard deviation across profiles
  0.40%) against about 1% race-to-race noise for one driver.
* Winners vary: 5–7 different winners in the ten races of each difficulty (analytic), six at Legendary; ten different winners in the 30 native races.
* Two seeds on the same track and difficulty gave a different winner in 20 of the 25 analytic pairs.
* **Kart tilt that remains:** the four profiles on Ironclad won 31 of the 50 analytic races (62%) with a third of the grid and 72 of the 150 podium places. Inside that kart family the
  personalities still separate (Miles clean attacker 20% against Ella default 4%), but the kart is not neutralised (section 13a: a 3/3/3/3 pairing gave the same 1.85× advantage per
  Ironclad profile; it is a property of the kart).
* Race shape (analytic, mean per difficulty, 10 races each): winning margin 2.3–4.0 s, the whole field within 2.7–4.7% of the winner's time, 5.5–7.1 order changes per
  lap, but only **0.0–1.1 lead changes per race** (native Legendary 2.2): the leader is rarely a runaway (P1–P2 gap of a few seconds) and is not often challenged
  into a change either. Whether the front feels contested is a playtest question.
* Starts: 80 Headliner starts (5 tracks × 16 seeds, earlier build), first 25 s: 0.0–2.4 kart contacts per start, maximum single impact 13–22 m/s, 12–15 different leaders in 16 starts per track.
  Razorline is the exception: the twin kicker ramps 120 m after the line form a bottleneck, and about six karts were slower than 8 m/s at the 8-second mark.
* Long races: positions keep changing after lap two (6.4 order changes per lap on average at Legendary, 12.4 in the busiest native race, and up to 50 completed passes in a single race, frostfire_run legendary_set).

## 9. Tracks and races tested

All five current tracks, every difficulty, real engine: **30 full-distance native races on the final build** (5 tracks × 5 difficulties at seed 731, plus Legendary at seed 1907) —
**0 failed, every race finished all twelve entrants with the selected lap count (3 / 5 / 7 / 9 / 11)** — after 80 further native full-distance races on three earlier builds of this pass and
about 500 analytic full-distance races across the tuning matrices. Hard resets in the 30 final races: **2** (Iron Chorus Headliner seed 731, Iron Chorus Legendary seed 1907; off-track recoveries).
Winners: ten different profiles in 30 races (Ella steady climber 6, Mika late attacker 6, Jax 4, Nova late braker 4, Miles clean attacker 4).
Raw data: `docs/reports/race-polish-2-native-final2-races.csv` (final), `race-polish-2-native-final-races.csv` and `race-polish-2-native-races.csv` (earlier builds).

## 10. Bugs found and fixed

| Finding | Cause | Fix | Evidence |
|---|---|---|---|
| The kart decided the field | AI used the kart's full top speed; personalities moved pace by ~0.1% | pace share 0, measured pairing, per-driver shortcut appetite | solo pace spread between profiles 6.0% → 1.8% after the first pairing (final pairing chosen from 240 solo runs, 0.85% predicted); top win share 34% → 24% |
| 16+ route failures per 11-lap Legendary race at Backstage Cut (probe log cap) | AI ignored the corridor's four solid crates | route obstacle detours from collision data | native 3-lap race: 10 → 0 failures, 35/35 routes completed |
| 20–29 m/s head-on hits into stone ramp cheeks on four tracks | AI committed to a ramp it could not line up with; steering lag 2 m; pass lanes through ramp bodies | time-budget commit, flank escape, stoppable-speed rule, ramp-aware pass lanes | native Legendary impacts 93 → 41 across five tracks (3 laps); in the 30 final races 32 ramp-body hits were logged, 2 of them ≥12 m/s |
| Speaker Jump jam on Iron Chorus Warm-Up; a kart pinned against a ramp cheek for 13 s | planning window too short for the far side of the road; a kart between the cheeks aimed through the solid wall | `ramp_plan_time` 5 → 7 s; between the cheeks go up the plank, beside the ramp leave on the own side | native 3-lap Warm-Up per race, 4 seeds × 4 tracks: wall contacts 8.8 → 1.4; Iron Chorus 17/20 → 2/2 kart/wall contacts |
| Wall scraping on Frostfire's Glacier Cut | pure pursuit swings wide through ±23° kinks | aim to the inside of sharp corridor kinks | 24 → 3 wall contacts in a Legendary race |
| Twelve identical launches | no launch reaction | seeded launch reaction | 80 starts, 12–15 leaders per 16 |
| Race tables counted contacts after the flag | finished karts coast and hit walls | excluded in telemetry | Iron Opening Act "141" was 13 racing contacts |
| Test fixtures used 20 m from a ramp | feasibility rule correctly declines | fixtures start ~110 m back | `tests/competitive_ai.lua` |

## 11. Fairness audit and the benchmark driver

**Catch-up:** `rubber_band` is 0 on every difficulty, validated by `tools/validation/foundation.py` and asserted in `tests/race_polish.lua`, which also
checks that no AI module reads a rubber-band value (only `quality.lua` forces it to 0). The only position-dependent decisions are the existing shortcut
willingness (`chase`: +15% to +35% when behind P3, −10% when leading, scaling the driver's own appetite, not replacing it) and the new final-lap urgency (a function of lap, not of
the player). There are no leader penalties and no scripted events. **Update, 20 October 2026:** the rule changed on the owner's decision; `rubber_band` is now the strength (0..1, shipped 1.0) of a bounded pack pace that never goes beyond a flawless driver and writes no kart field ([ai-pressure.md](ai-pressure.md) section 7).

**Same physics:** AI drivers write ordinary throttle, brake, steer and drift controls into the shared kart controller. Top speed, acceleration, braking, grip, boost and
collision response are the kart's. The one AI-side modifier this pass added only *lowers* the AI's target (`kart_speed_share = 0`: the AI paces to the baseline top speed
even on a faster kart); it is documented and does not apply to humans. The AI senses other karts by position and velocity at 8–12 Hz with a reaction delay and has no
human-specific code path (`tests/competitive_ai.lua`: an AI attacks another AI with no player bias).

**Recovery:** AI hard resets zero the speed, hold the controls for a second and never grant checkpoint credit. Two of the 30 final native races had one
hard reset each (an off-track recovery); none was a stuck loop.

**Pit stops, Kart Condition:** not testable; they do not exist in this checkout.

**Benchmark driver.** To bound whether Legendary is beatable I ran an AI controller as entrant 1: Legendary-quality Miles Groove capabilities, no random errors, aggression 0.7,
inside each difficulty's field, with and without one forced 4-second loss of control at 30% of the race. It is not a human and it does not use boosts as skilfully as a human
can; it is a bracket, not a verdict.

**Neutral kart (Riff Runner), current setting.** 60 runs: Iron Chorus, Machine Reign and Frostfire Run × seeds 731 and 1907 × the five difficulties, clean and with one
4-second loss of control at 30% of the race (`docs/reports/race-polish-2-benchmark-neutral-kart.csv`). Finishing positions, sorted:

| Difficulty | Clean | With one 4 s loss |
|---|---|---|
| Warm-Up | 1 1 1 1 1 1 | 1 1 1 1 1 1 |
| Opening Act | 1 1 1 2 2 2 | 1 1 2 2 2 2 |
| Headliner | 1 2 2 3 4 7 (median 2.5) | 1 3 4 7 8 12 (median 5.5) |
| Encore | 3 6 7 9 9 10 | 3 10 10 11 12 12 |
| Legendary Set | 3 6 10 10 11 12 | 3 6 8 11 11 11 |

Read: on the neutral kart the ladder behaves as intended up to Headliner — Warm-Up is won, Opening Act is won or second, Headliner is "race well and you win, lose four
seconds and you lose about three places". Encore and Legendary are beyond this driver: its best result is P3 and the median is P8 and P10. This driver is **not** a perfect
human: it is the Miles Groove default profile (mean finish 7 in the AI-only races) at Legendary quality with the errors removed, so it brackets what a mid-pack-quality
racer without mistakes can do, nothing more.

**Fastest kart (Road Howler, +4% top speed, used in full as a human can).** 36 runs (Headliner, Encore, Legendary × three tracks × two seeds, same method): Headliner 6 wins of 6
clean and 6 of 6 with the loss; Encore 5 of 6 and 4 of 6; Legendary **6 of 6 and 5 of 6**. Where the margin was recorded (Iron Chorus and Machine Reign, seed 731) the Legendary wins were by 22 s and 32 s.
This is the finding that matters: **the kart's top-speed margin is worth more than the whole step from Headliner to Legendary.** The AI deliberately does not turn its own
karts' top-speed margin into pace (`kart_speed_share = 0`, section 4), a human can, and all five karts are unlocked from the start.

**Sensitivity of that one setting** (Legendary, seed 731, two tracks, benchmark margin or deficit to the winner; 24 runs,
`docs/reports/race-polish-2-benchmark-share-sensitivity.csv`; four samples per cell, so read the pattern, not single cells):

| Benchmark kart | AI uses this share of a kart's top-speed margin | Iron Chorus, clean | Iron Chorus, one 4 s loss | Machine Reign, clean | Machine Reign, one 4 s loss |
|---|---:|---|---|---|---|
| Riff Runner (neutral) | 0 (current) | P6 (21 s behind) | P8 (26 s behind) | P11 (20 s behind) | P11 (23 s behind) |
| Riff Runner (neutral) | 0.5 | P7 (14 s behind) | P8 (23 s behind) | P11 (42 s behind) | P10 (41 s behind) |
| Riff Runner (neutral) | 1 | P10 (35 s behind) | P12 (41 s behind) | P12 (47 s behind) | P12 (52 s behind) |
| Road Howler (+4% top speed) | 0 (current) | P1 (+22 s) | P1 (+8 s) | P1 (+32 s) | P1 (+29 s) |
| Road Howler (+4% top speed) | 0.5 | P1 (+3 s) | P4 (14 s behind) | P1 (+14 s) | P1 (+9 s) |
| Road Howler (+4% top speed) | 1 | P1 (+11 s) | P2 (5 s behind) | P2 (4 s behind) | P2 (9 s behind) |

With the AI using half or all of its karts' top speed, a perfect fast-kart run still wins or finishes second, and one loss of control costs positions (P4 or P2) instead of nothing —
the Legendary behaviour the brief describes. The neutral kart then finishes P7–P12: with the speed margins used, Legendary on the neutral kart is out of reach for this
driver. Raising the share also lets kart choice order the AI field again (the original problem), which is why it stays 0 here. **This is the most important open decision of the pass
and it is a single number** (`ai.json` `kart_speed_share`, then re-check the pairing with `tests/race_pace_report.lua solo`); it should be settled by a human playing Legendary once on
Road Howler and once on Riff Runner. A per-difficulty value (0 below Headliner, rising to 0.5 at Legendary) is the natural next step and was not added without that playtest.


## 12. Performance

Full 11-lap Legendary races on Iron Chorus (12 racers, the worst-case AI workload that exists: sensing, passing, defending, routes, ramps, recovery), real Defold 1.14.0 profiler sampled 12 times through
the race, seed 731, Xvfb with software OpenGL, telemetry enabled by the probe (`docs/reports/race-polish-2-profile-legendary-iron-chorus.csv`). Frame times (90–330 ms) are software rasterisation, not a
GPU number; the fixed gameplay tick is the comparable figure. Two runs exist: one on the **final build on an idle host**, one on the build before the ramp changes while other jobs used the host.

| Measure | Final build, idle host | Earlier build, loaded host | Previous pass (Iron Chorus, loaded; last three rows from its rendered frames) |
|---|---:|---:|---:|
| `fixed_update` gameplay, median per tick | **0.93 ms** | 1.88 ms | 2.06 ms |
| `fixed_update` gameplay, highest sample | 1.54 ms | 3.58 ms | 6.20 ms |
| Bullet world step, median per tick | 0.10 ms | 0.24 ms | 0.39 ms |
| Bullet world step, highest sample | 0.20 ms | 0.51 ms | 0.96 ms |
| Ground raycasts | 12.2–13.0 per tick, 0.04–0.09 ms | 12.1 per tick, 0.08–0.13 ms | 12 per tick, 0.09–0.12 ms |
| Collision callbacks | 0.000–0.005 ms per frame | 0.004–0.013 ms | 0.001 ms |
| Lua heap | 9.3–19.4 MB, sawtooth (GC), no growth | 11.2–19.8 MB | 15.2–16.6 MB |

The three columns come from different host loads and are not a before/after comparison; the fixed gameplay tick budget is 16.7 ms and the worst sample of any run is 6.2 ms. The final build shows no regression, and
no improvement is claimed. The pure-Lua analytic harness (whole simulation, AI and harness) costs about **15% more CPU per simulated second** than at the start of the pass (0.46–0.48 → 0.52–0.55 CPU-s per
race-s), measured before the ramp changes; that is the new ramp, obstacle and launch logic plus telemetry, in a harness that runs about two times faster than real time on one core. Telemetry is off in normal play.
No allocation hot spot was identified; a leak-free long session is not claimed from twelve samples.

## 13. Known limitations

* **Kart Condition, serviced pit stops, pit strategy, pit-time fairness**: absent; every criterion that depends on them is open.
* **Six characters, twelve profiles.** Names repeat ("Jax Riot #2"). Twelve separately named and drawn drivers are a content task.
* **Kart tilt remains.** Ironclad profiles win 62% of AI-only races with a third of the grid. The pairing reduced the pace spread between profiles to about 1.25% but cannot
  remove effects of weight, acceleration and grip that act only in traffic.
* **Fast-kart asymmetry.** Because the AI does not use its karts' top-speed margin, a human on Road Howler (or Ironclad) has an advantage the field does not, and the benchmark
  driver wins every Legendary race with it (section 11). On the neutral kart Legendary is much harder. Kart choice is therefore the largest single factor for a human player.
* **Few lead changes.** 0.0–1.1 per analytic race (2.2 in the native Legendary races); the order changes often further back (5.5–7 per lap), the lead rarely.
* **Cathedral outside passes.** The wall at node 125 (a tight right-hander) is hit about twice per 3-lap race, mostly at 12–22 m/s by a kart that is mid-pass on the outside line, plus a few hits at
  the rubble beyond the barrier at nodes 100, 130 and 180: 9 hits at 20 m/s or more across the 30 final races, seven of them at Cathedral. A speed margin for pass corners (section 13a) did not remove it.
* **Low pass conversion.** About 6–7% of started attacks end in a completed pass from Headliner up (1.5% in Warm-Up, 3.9% in Opening Act); aborts are dominated by
  "lost the speed advantage", "lane occupied" and timeouts. This is deliberate safety, not tuned for statistics.
* **Ramp bunches.** The Speaker Jump hotspot was largely removed (section 13a); Razorline's two kickers still form a start bottleneck (about six karts under 8 m/s at the 8-second mark).
  Track geometry was not changed.
* **Warm-Up** is a quiet race: 0.05 completed committed AI passes per driver, but the order still changes 4.5–10 times per lap (errors, shortcuts). A human gets room and clear passing chances.
* **Lap-time consistency by personality** is not visible in lap-to-lap variance (0.8–2.4% on clean main-road laps, unordered by the consistency trait); it shows in
  mistakes and severe errors instead.
* **No human measurement.** Hard-but-fair, recognizability of the twelve profiles, the feel of side-by-side racing and gamepad comfort were not judged by a person.
* The previous pass's tables include post-finish contacts; this pass's do not. Compare ratios, not single cells.

## 13a. Follow-up experiments on the open items (same day, same method)

Each was run as a 50-race analytic matrix (and natively where contact is the point) in an isolated copy of the code, and kept or dropped on the data.
Raw evidence: `build/evidence/race-polish-2/` (`m-control`, `m-filter`, `m-pair3`, `combos-share05`).

| Experiment | Result | Decision |
|---|---|---|
| **`kart_speed_share` 0.5** with the pairing re-solved from 240 new solo runs | The best achievable solo spread between profiles rose from 0.85% to 2.4%; in races the realized spread was 2.7% and the Road Howler and Ironclad profiles won **46 of 50** races (134 of 150 podium places). The kart tiers swamp the personalities, which is the original problem. | **Dropped, stays 0.** The fast-kart asymmetry for humans is documented instead (section 11). |
| **Pass reachability filter** (start an attack only if the gap can close inside the commit window) | Attempts fell by a quarter to two thirds and conversion rose from 7.9% to 12.6% at Legendary with the same number of completed passes, but kart contacts rose **36%** (442 → 603 in 50 races; more contacts in 7–8 of 10 races at Opening Act, Encore and Legendary). | **Dropped.** A quieter attack count is not worth more contact. |
| **Pairing 3/3/3/3** (solo pace plus the measured race penalty per profile) | Realized spread 1.18% (was 1.25%), top win share 18% (was 24%), ten winners (was twelve). The Ironclad group still wins **1.85×** its share (46% with a quarter of the grid; before 62% with a third), so the effect belongs to the kart, not the count. The three shortcut hunters, now on the slowest kart, won once in 50 races. | **Not adopted**, current pairing kept: no gain that justifies a second validation, and it would make the "risk-takers" the permanent back-markers. |
| **Pass-corner speed margin** (take a bend 12% below the clean limit while passing or defending, scaled by risk) | The old factor `0.94+0.06×skill` is 1.0 for skilled drivers, so the margin looked like the cause of the Cathedral wall-125 hits. Twelve native 3-lap races per variant: hits on that wall unchanged (2.5 per race), hard hits unchanged, completed passes fell (6.3 → 5.0; Headliner 5.7 → 3.2). | **Dropped**, code restored (compiled output byte-identical to the verified build). The old factor is still a no-op for skilled drivers; that is documented, not changed. |
| **Warm-Up "no passes"** | Re-read: completed *committed* passes are rare (0.0–0.05 per driver) but the order changes **4.5–10 times per lap** in native Warm-Up races, through errors and shortcuts. Most attacks end with "lost the speed advantage": the AI follows at the front kart's speed, so a pass needs a closing speed it does not have. | Reported as a property of equal-pace fields; the earlier "processional" wording was too strong. |
| **Lead changes 0.2–0.7 per race** | The P1–P2 gap is a few seconds (not a runaway) and the pace spread is about 1.2%; a lead change needs a pace difference or an error at the front. No pressure or catch-up device was added. | Left as is. |

**Ramps (Speaker Jump and the stone-ramp tracks).** The Iron Chorus Speaker Jump twin ramps leave a 4.25 m free strip; at Headliner 17 of 36 driver-laps used it as a bypass (before the change) and the field
bunched up in it. Two causes were found and fixed: (1) the planning window for stone ramps was 5 s of travel, too short for a kart on the far side of the road to cross to the wide
plank, so about half the field declined late and funnelled into the strip (`ramp_plan_time` 5 → 7 s, 175 m at top speed); (2) a kart standing *between the cheeks* of a ramp it had
declined aimed for the strip, which is a solid wall: it pushed into it at 7 m/s for more than ten seconds (seen in Razorline seed 42). Between the cheeks a kart now straightens up
the plank; beside the ramp it leaves on its own side and never aims across the ramp (`tests/race_polish.lua`, 3 new assertions). Native, 3-lap Warm-Up, 4 seeds per track
(`ramp-A`, `ramp-C5`, `ramp-C7` in the evidence folder), per race on average:

| Variant | Kart contacts | Wall contacts | Heavy impacts | Hard hits ≥10 m/s | Iron Chorus (kart / wall) |
|---|---:|---:|---:|---:|---:|
| Before (5 s, no fix) | 8.1 | 8.8 | 5.4 | 1.00 | 17.0 / 20.2 |
| Fix only (5 s) | 8.8 | 5.3 | 5.0 | 0.69 | 25.0 / 16.0 |
| **Fix and 7 s (adopted)** | **2.9** | **1.4** | **1.8** | **0.38** | **2.0 / 2.2** |

The fix alone barely helps Iron Chorus; the longer window is what dissolves the bunch. The `declined` counter in the telemetry counts the early "too far from the plank" decision,
not the outcome: every driver-lap that launched was also marked declined (19 of 19 at Iron Chorus Headliner), so read it as "bypass decisions", not as "ramps not taken".
Real launches (analytic, 3 laps, 36 driver-laps), before → after: Iron Chorus Headliner normal ramp 19 → 26, risky ramp 0 → 5, bypass-only laps 17 → 5; Iron Chorus Legendary 17 → 21 and 0 → 7;
Iron Chorus Warm-Up 22 → 23 and 0 → 0 (13 bypass-only laps remain, which is the cautious behaviour wanted there); Razorline Headliner 25 normal, 9 risky and 5 route kicks.
The AI therefore takes the jumps more often than before, and the risky ramp only when it is skilled and bold enough.


## 14. What Daniel should evaluate in the playtest

1. **Legendary, strong lap, ten laps in a row:** can you hold P1–P3 on Ironclad/Road Howler, and does a clean mistake cost two to four places and not eight? Then once on
   the neutral Riff Runner (about 1.4% slower than the Ironclad field). If Road Howler is too easy, raise `kart_speed_share` towards 0.5 (section 11).
2. **Warm-Up from the back on Iron Chorus and Razorline:** are the crowd at the Speaker Jump / first kickers a nuisance or just traffic, and does the field leave you passing room?
3. **Headliner, seven laps, one track after the other:** attacks, defence, whether a driver feels like "the one that always dives" without reading names.
4. **P4–P10 on lap 5 and on the last lap of Encore:** battles or a train?
5. **Shortcuts:** do Jax/Kira take them visibly more than Ella, and does Ella stay on the road even at Legendary?
6. **Side-by-side squeeze:** any case where an AI steers into you or traps you on a wall (report track, difficulty, seed, lap).
7. **Final-lap and last-corner finishes.**
8. **Frostfire Glacier Cut and Backstage Cut:** no more repeated wall scraping or crate hits.
9. **Gamepad feel** on the intended controller and target hardware.
10. Decide whether six characters in twelve profiles is acceptable for the demo.

## 15. Reproducing

```sh
# analytic field (fast tuning loop), solo pace, benchmark driver
python3 tools/validation/run_lua.py tests/competitive_report.lua iron_chorus legendary_set 731
python3 tools/validation/run_lua.py tests/race_pace_report.lua solo iron_chorus headliner 1 4 3
python3 tools/validation/run_lua.py tests/race_pace_report.lua bench iron_chorus legendary_set 731 clean road_howler
# native full-distance matrix on an archived build (real Bullet), then tables
./tools/defold build --output build/qa-polish
RIFF_PROJECT_FILE=$PWD/build/qa-polish/game.projectc xvfb-run -a python3 tools/validation/race_polish.py \
  build/engines/debug/combined/x86_64-linux/dmengine --workers 6 --seeds 731 --output build/evidence/race-polish-2/final-731
python3 tools/validation/race_balance.py --by profile build/evidence/race-polish-2/final-731
```

The native logs of this pass are in `build/evidence/race-polish-2/` (not release content). Unit assertions: `tests/race_polish.lua` (127), `tests/final_polish.lua`,
`tests/competitive_ai.lua`.

