# Competitive AI calibration pass (17–18 October 2026)

> Slot 2 was Kira Pulse when this was measured. Daniel Stormforge took over the slot on 2026-12-30 with the same driving profile ([forma-racers.md](forma-racers.md)).

This pass answers one complaint: **an experienced player still wins Legendary by 10–15 seconds.** It follows
[final-race-polish-2.md](final-race-polish-2.md) and measures the AI against the *real* toolbox of the game (drifts, boosts,
shortcuts) instead of against its own previous version. Everything below is either a measurement made in this checkout or is
marked as a judgement that still needs a human. **No human telemetry exists yet**: the tools to record it are part of this pass
([section 9](#9-measuring-a-human-the-recorder-and-the-comparison)), the data is not — and the whole difficulty ladder is centred on
an *assumed* player pace that your first recordings should replace ([section 11](#11-difficulty-ladder)).

## 1. Scope and ground rules

* Defold 1.14.0 stays locked (`tools/defold-version.json`); `game.project`, the release dependency set, track art, assets and kart statistics are untouched (the one addition is the opt-in debug Automation Bridge overlay, see below).
* Format: 12 racers on every difficulty, 3 / 5 / 7 / 9 / 11 laps, Fans multipliers 0.75 / 1.00 / 1.25 / 1.50 / 2.00 — already the single source of
  truth in `foundation/difficulties.json` (validated by `tools/validation/foundation.py`, asserted in `tests/final_polish.lua`); no 5/6/8/10 grid or
  3/4/5/6/7 lap ladder is left in code, UI or tests (historical documents are marked superseded).
* The AI never writes to a kart, has no speed or grip bonus, and `rubber_band` is 0 everywhere ([section 10](#10-fairness-audit)). **Update, 20 October 2026:** the rule changed on the owner's decision; `rubber_band` is now the strength (0..1, shipped 1.0) of a bounded pack pace that never goes beyond a flawless driver and writes no kart field ([ai-pressure.md](ai-pressure.md) section 7).
* Kart Condition, serviced pit stops and AI pit strategy still do not exist in this checkout; nothing was invented for them.
* The Automation Bridge is a separate, opt-in debug aid ([automation-bridge.md](automation-bridge.md), [section 13](#13-limits-and-open-decisions)).

## 2. The answer in one paragraph

The AI was **top-speed bound** and left *speed above the top speed* on the table. It drifted only on authored `drift` nodes (Machine Reign
and Frostfire Run have none, so it never drifted there), it never started a drift while a boost was running, and it took only 40–70 % of the
valuable shortcuts. On a clean lap a Legendary-quality driver gained 0–5.8 s per lap from drifting, 0.4–3 s from drifting through boosts and 0.7–5.4 s
from shortcut use, per track. The old winners lapped 2.3–9.9 % (mean 5.5 %, 4.5 s per lap) slower than what the same toolbox allows, so a player
only 1.0–1.4 s per lap ahead of them was not using the whole toolbox either. All three were AI *decisions*, fixed without any speed, grip or
catch-up change; the ladder was then recalibrated against a reference driver ([section 11](#11-difficulty-ladder)).

## 3. Method and tools

| Tool | What it is |
| --- | --- |
| `tests/pace_lab.lua` | one driver alone: lap times, drift boosts by tier, boost share, pads, Remix uses; toggles (`drift_all`, `routes_all`, `routes_none`, `set:KEY=VALUE`, `cap:KEY=VALUE`) isolate one cause at a time |
| `tests/ai_race.lua` | one full race → one JSON line (order, laps, 8 segment times, contacts, mistakes, shortcuts, trains, lead changes, gaps, first and last lap gains); optional **ghost** |
| `tools/validation/ai_matrix.py` | parallel matrix over tracks × difficulties × seeds, resumable, runs from an immutable snapshot of the code (editing `game/` during a run cannot leak in), tables for races, tracks and drivers, `compare` |
| `tools/validation/run_luajit.py` | the harness on LuaJIT (the engine's Lua) through `pip install --user lupa`: six times faster than Lua 5.4 and **bit-identical** (checked on a 12-kart race) |
| `tests/human_benchmark.lua`, `game/main/human_benchmark.lua`, `tools/validation/human_vs_ai.py` | the human pace recorder and its comparison ([section 9](#9-measuring-a-human-the-recorder-and-the-comparison)) |
| `tests/ai_perf.lua` | cost of the AI per step and per tick |
| native | `tools/validation/race_polish.py` (real engine, real Bullet, `race_balance.py` for the tables) |

**The ghost** is the reference "strong human": the same AI code with every capability at its maximum (fixed in `tests/ai_race.lua`, not read
from the Legendary row, so tuning the ladder never moves the yardstick), no random errors, every shortcut taken, on the starter kart. It is a
bracket, **not a recording of anyone**. `ghost_scale=0.985` lowers its top speed and boost ceiling by 1.5 % (a clean lap 1.4 % longer, checked),
`0.97` by 3 % (2.7 % longer): the stand-ins for a strong and a decent but imperfect player, written "H = 1.4 %" and "H = 2.7 %" below. H is the
percentage by which a player's clean flying lap is slower than the reference's on the same track.

Every race reports track, difficulty and seed; the same triple reproduces it exactly (`session.seed`; the recorder prints it; SplitMix64, [section 8](#8-determinism-splitmix64)).

## 4. Why the AI lost 10–15 seconds (measured)

Corners and braking did not decide a lap: changing `corner_lateral_acceleration` from 27 to 38, the braking buffer from 1 to 0, the yaw
margin to 1 or the line width by 40 % changed no lap by more than 0.5 %. What decided a lap was speed above the kart's top speed: drift
boosts, Remix and boost pads, and the length of the road driven (shortcuts).

Clean-air lap of one Legendary-quality driver (Nia, starter kart, no traffic) on the code before this pass, seconds per lap:

| Cause | Iron Chorus | Razorline Riot | Machine Reign | Cathedral | Frostfire Run |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Drifts only on authored `drift` nodes** (opened to any sustained bend) | 0.0 | −3.0 | −5.8 | −2.4 | −2.5 |
| **No drifting while a boost runs** (a human drifts through it) | −0.4 | −1.5 | −1.8 | −3.0 | −0.1 |
| **Shortcut use** (all valuable routes against none; the AI took 40–70 %) | 3.8 | 0.7 | 4.4 | 1.5 | 5.4 |
| Remix never used (for scale: what its use is worth) | 2.9 | 1.5 | 3.6 | 3.1 | 3.6 |

* **Drift gating was the largest single cause.** `track.points[node].drift` is an authored hint present on Iron Chorus, Razorline Riot and
  the Cathedral and missing on Machine Reign and Frostfire Run entirely (0 of 282 and 0 of 344 nodes, while 60 % and 45 % of their road is
  drift-capable). A drift is the game's main source of speed above the top speed (tier 3: +10.5 m/s for 1.65 s) and of Groove for Remix.
* Old AI winners (15 full Legendary races, five tracks) against the reference's solo lap on the same track: Iron Chorus +2.3 %, Razorline Riot
  +6.3 %, Machine Reign +9.9 %, Cathedral +5.8 %, Frostfire Run +3.1 % (mean +5.5 %, 4.5 s per lap). A player 1.0–1.4 s per lap ahead of those
  winners — your 10–15 s over 11 laps — was therefore not using the whole toolbox either; the margin said more about the AI's unused speed
  than about the player.
* Measured and **rejected as causes**: corner speed limits, braking, look-ahead (+0.5 % for 40 % more), a wider racing line (±0.5 %, noise),
  throttle execution (0.8 against 1.0 changed no lap), steering smoothing (14 → 30: 0.2–0.7 %), pad weaving across to the strong side "fire"
  pads (±0.3 s, noise, implemented and reverted), traffic for the *front* of the field (the front three lose about 0 %, the field mean about 1 %).
* The previous pass found a second asymmetry: a human on Road Howler uses its +4 % top speed and the AI did not. [Section 6](#6-karts-the-open-decision-with-numbers) keeps
  AI performance equal to the starter kart and gives the consequence in numbers.
* Anchors from your saved profile (`~/.local/share/riff_racers/preferences`, decoded read-only; provenance mixed with probe runs, layouts since
  changed — **indicative only**): best laps Cathedral 85.8 s, Machine Reign 85.9 s, Frostfire 90.8 s. The reference's best solo laps are 86.3 / 85.0 / 91.4 s:
  the reference now sits within ±1 % of the best laps in that profile on those three tracks (the old AI's best laps were 4–10 % slower).

## 5. What changed

All changes are AI *decisions* (plus data and tools). The shared kart controller, track data, assets and `game.project` are untouched.

| Area | Change | Files |
| --- | --- | --- |
| Drift | A drift opportunity is any sustained bend (≥ 24 m) inside the drift band, plus the authored hint; each bend is **one decision per driver** (`drift_execution` × the driver's drift skill decides whether it drifts and how late it commits, which sets the reachable boost tier); a drift may run while a boost is active | `ai/path.lua`, `ai/driver.lua`, `ai/speed.lua`, `ai/quality.lua`, `ai.json` |
| Remix | A driver without boost sense sits on an available Remix for a stretch (`boost_latency`) | `ai/driver.lua`, `ai/quality.lua` |
| Shortcuts | A clear safe corridor is taken by every competent driver (taste moves the odds a little: `route_safe_floor` 0.8); the bold line over a gap is an **expected-value call** (gain, the driver's miss odds `launch_fault` × (1 − jump skill), what a miss costs, how heavily this driver weighs it); a driver may back out before committing with the odds its jump skill implies; the leader is no longer penalised for leading | `ai/special.lua`, `ai.json` |
| Stone ramps | A kart already on the plank has no lane to change, so the steering lag no longer marks it declined inside the last 35 m (before, **every** kart was marked declined on **every** lap, lined up or not, and was sent toward the open-road line across the cheek until the cheek rule pulled it back); a committed kart stays committed through a busy plank (the driver holds its lane while the target is occupied, the speed follows the kart ahead) and the time budget is the only way out. Native effect on Frostfire's Valhalla ramps in [section 12](#12-results) | `ai/special.lua` |
| Temperament | Six new traits, each moving one decision: **composure**, **patience**, **grit**, **closer** (−1 opener … 1 closer), **stubborn**, **boost sense**; a clean driver (composed and consistent) leaves a little more room beside other karts | `ai/traffic.lua`, `ai/mistakes.lua`, `ai/driver.lua`, `ai/quality.lua` |
| Twelve identities | `personalities.json` rewritten for the official drivers ([section 7](#7-the-twelve-drivers)) | `personalities.json`, `tools/validation/foundation.py` |
| Determinism | AI streams are SplitMix64 keyed by **driver identity**, not grid slot | `ai/random.lua` |
| AI karts | AI performance equals the starter kart; the shown kart and its weight stay | `racers/definitions.lua`, `main/runtime.lua`, `racers.json` |
| Ladder | Execution quality and drift execution re-tuned per difficulty against the reference | `difficulties.json` |
| Tools | pace lab, race runner, matrix, recorder, comparison, perf, LuaJIT runner, `--record-pace` / `--race-seed` in `./tools/defold run` | `tests/`, `tools/` |

Tested and **dropped**: pad weaving (no gain), full kart parity for the AI (the four fast-kart drivers won 17 of 17 AI-only Legendary races), `drift_all` on
Iron Chorus (no gain), a faster steering filter (small, left), a wider line (noise).

New tests in `./tools/validate`: `tests/ai_random.lua` (24 107 assertions), `tests/ai_calibration.lua` (231: drift opportunities, drift execution by difficulty and
driver, every temperament trait in its direction, clean margin, launch fault, **no AI module mentions the human player**), `tests/human_benchmark.lua` (18) and 74 new
assertions in `tests/race_polish.lua` (kart neutrality, rational shortcuts on all twelve drivers, a committed kart keeps the plank when it is busy, a lined-up kart keeps it up to the ramp); `tests/final_polish.lua` pins the identity pairs of the
brief at every difficulty.

## 6. Karts: the open decision, with numbers

AI-only fields cannot use the kart table at full parity. With each AI driver on its real kart the two fast karts (Ironclad −1.9 %, Road Howler −2.5 % lap time
against the Riff Runner; Groove Machine +0.5 %, Static Spark +2.2 %) split the field into a fast and a slow class and four drivers won every race (17 of 17;
the previous pass saw the same at 46 of 50). So **every AI driver performs like the starter kart** (top speed, acceleration, steering, grip, drift, boost retention)
and keeps its own kart's look and weight (contacts). The field is calibrated against a player on the **starter kart**.

* A human on Road Howler or Ironclad is about **2–2.5 % faster than the same human on the Riff Runner** with the same driving: more than the step from Encore to
  Legendary. Kart choice is the largest single factor for a human, and all karts are unlocked from the start.
* That is a property of the kart table (two karts strictly faster for a top-speed-bound driver), not of the AI. If it is not intended, the fix is in `racers.json`
  `karts.*.handling` (for example Road Howler `speed` 1.04 → ~1.015 and Ironclad 1.03 → ~1.01, then the Garage bars and `tests/racers.lua`). I did not change player-facing kart numbers.
* **Which kart do you play Legendary on?** If it is not the Riff Runner, shift every H below by that kart's factor.

## 7. The twelve drivers

Identity is expressed as traits (`personalities.json`, all 0–1 except `closer`) and shown by decisions, not by pace: with every AI on the starter kart the clean-lap
spread between drivers is about ±0.25 % at Legendary, so who wins is decided by starts, traffic, mistakes, shortcut luck and racecraft. Strength / tendency / trade-off
as designed, then what the 90 AI-only races of the final code show (60 Legendary, 30 Headliner; 5 tracks, 12 and 6 seeds; each seed gives one grid, so grid-dependent
numbers such as first-lap gain rest on a few grids and are not reliable):

| Driver | Strength | Tendency | Trade-off | Observed (Legendary, 60 races / Headliner, 30 races) |
| --- | --- | --- | --- | --- |
| Mika Blaze | raw pace, initiative | aggressive front-runner, late braker, opener (`closer` −0.8) | overcommits; mistakes and severe errors above the field | the most Legendary wins (17 %) and podiums (45 %), best mean finish (5.4), second-fastest clean lap (−0.19 %), 0.056 severe errors per lap (2nd most); the most attacks per Headliner lap (3.43) with 0.96 mistakes |
| Kira Pulse | precision, consistency | calm, clean passer; patience 0.75 | waits for a clean chance | 0.14 mistakes per Legendary lap (joint fewest), 0.015 severe, 8 % wins; at Headliner the fewest defences (0.08), the fewest mistakes (0.48) and the 2nd fewest severe errors (0.019) |
| Tex Rivers | defending | stubborn (1.0), patient, side-by-side | over-defending costs a little time | the most defences at Legendary (0.34) and Headliner (0.26), the fewest attacks at Legendary (1.60), the slowest clean lap at Legendary (+0.24 %), the most completed passes per Headliner lap (0.24) |
| Nia Solara | corner exits, smooth drifting | highest drift skill, low steering waste, low mistakes | seldom forces a gap | the fewest defences at Legendary (0.12), the most drift boosts at Legendary (5.4, joint with Mika), 0.15 mistakes; at Headliner the 2nd fastest clean lap (−0.44 %) |
| Rhythm Kaur | decisions, shortcut judgement | attacks when the chance is good (patience 0.85), avoids incidents | no desperate moves | 0.14 mistakes per Legendary lap (joint fewest) but the worst mean finish (7.4), the slowest clean lap at Headliner (+0.56 %) and the fewest drift boosts at both (4.8 / 2.4); 0.090 severe per Headliner lap |
| Zoe Volt | straight-line attacks, boost timing | high energy, opener, boost sense 1.0 | occasionally over-aggressive | the most attacks at Legendary (2.25), the most kart contacts per battle time (0.53), 0.29 mistakes (2nd most); at Headliner 0.95 mistakes, 0.110 severe errors and the most drift boosts (3.2), 16 % wins |
| Jax Monroe | bold decisions | highest risk tolerance, loves shortcuts and gaps | the highest variance | the most mistakes at both (0.39 / 1.36 per lap), the most severe errors at both (0.079 / 0.195), the most risky jumps at Legendary (0.94 / lap), the fastest clean lap at Legendary (−0.23 %), 15 % Legendary wins (2nd), 20 % Headliner wins (the most) |
| Luca Moretti | racecraft in traffic | tactical, good defence, patient | little taste for extreme gambles | 0.22 defences at Legendary, 0.73 risky jumps (against Jax 0.94), the fewest podiums (15 %) and 3 % wins at Legendary, but 5.9 mean finish at Headliner |
| Leo Cruz | adaptability | balanced everywhere | not the best at anything | 5 % wins at Legendary and the fewest kart contacts per battle time (0.39); mid-table in every other column, no column where Leo leads or trails |
| Sage Chen | decisions, low contact | analytical, patience 0.90 | surrenders marginal attacks | the fewest Legendary wins (1 of 60), the 2nd fewest attacks (1.64) and the fewest risky jumps (0.68), 0.006 severe errors; the fewest attacks at Headliner (1.59) |
| Valen Koa | recovery, sustained pressure | grit 1.0, physical, stubborn 0.65 | fights instead of maximising clean pace | 13 % Legendary wins and 30 % podiums, the fewest severe errors (0.005), the 2nd most defences (0.30) |
| Imani Reed | composure, finishing | composure 1.0, closer 1.0 (holds back early) | less aggressive early | 0.14 mistakes per Legendary lap (joint fewest), 0.008 severe, 0.27 defences (3rd), clean lap −0.10 % (3rd fastest); the fastest clean lap at Headliner (−0.50 %) |

Full numbers (AI entrants only; per lap unless noted; "clean lap" = median clean lap against the field):

**Legendary Set** (60 races, 5 tracks × 12 seeds)

| Driver | mean finish | wins | podiums | clean lap vs field | attacks /lap | passes /lap | defences /lap | mistakes /lap | severe /lap | kart contacts /100 s battle | risky jumps /lap | drift boosts /lap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mika Blaze | 5.4 | 16 % | 45 % | -0.19 % | 2.05 | 0.18 | 0.24 | 0.26 | 0.056 | 0.45 | 0.86 | 5.4 |
| Kira Pulse | 6.6 | 8 % | 21 % | +0.10 % | 1.99 | 0.18 | 0.18 | 0.14 | 0.015 | 0.46 | 0.77 | 5.3 |
| Tex Rivers | 6.5 | 8 % | 28 % | +0.24 % | 1.60 | 0.16 | 0.34 | 0.16 | 0.008 | 0.45 | 0.71 | 5.3 |
| Nia Solara | 6.2 | 6 % | 28 % | -0.05 % | 1.87 | 0.16 | 0.12 | 0.15 | 0.011 | 0.43 | 0.75 | 5.4 |
| Rhythm Kaur | 7.4 | 6 % | 18 % | +0.20 % | 1.71 | 0.17 | 0.21 | 0.14 | 0.009 | 0.48 | 0.76 | 4.8 |
| Zoe Volt | 6.4 | 8 % | 26 % | -0.04 % | 2.25 | 0.17 | 0.23 | 0.29 | 0.044 | 0.53 | 0.85 | 5.1 |
| Jax Monroe | 5.8 | 15 % | 30 % | -0.23 % | 2.18 | 0.16 | 0.23 | 0.39 | 0.079 | 0.40 | 0.94 | 5.2 |
| Luca Moretti | 6.9 | 3 % | 15 % | +0.07 % | 1.89 | 0.16 | 0.22 | 0.16 | 0.008 | 0.43 | 0.73 | 4.9 |
| Leo Cruz | 6.9 | 5 % | 16 % | -0.01 % | 2.04 | 0.17 | 0.21 | 0.19 | 0.026 | 0.39 | 0.82 | 5.0 |
| Sage Chen | 7.3 | 1 % | 16 % | +0.04 % | 1.64 | 0.16 | 0.18 | 0.16 | 0.006 | 0.48 | 0.68 | 4.9 |
| Valen Koa | 5.8 | 13 % | 30 % | -0.02 % | 1.71 | 0.15 | 0.30 | 0.20 | 0.005 | 0.44 | 0.77 | 5.2 |
| Imani Reed | 6.8 | 6 % | 23 % | -0.10 % | 1.77 | 0.18 | 0.27 | 0.14 | 0.008 | 0.43 | 0.78 | 5.1 |

**Headliner** (30 races)

| Driver | mean finish | wins | podiums | clean lap vs field | attacks /lap | passes /lap | defences /lap | mistakes /lap | severe /lap | kart contacts /100 s battle | risky jumps /lap | drift boosts /lap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mika Blaze | 6.7 | 6 % | 26 % | +0.16 % | 3.43 | 0.19 | 0.22 | 0.96 | 0.090 | 0.25 | 0.40 | 2.8 |
| Kira Pulse | 6.7 | 3 % | 13 % | +0.11 % | 2.68 | 0.21 | 0.08 | 0.48 | 0.019 | 0.40 | 0.50 | 2.5 |
| Tex Rivers | 7.4 | 3 % | 6 % | +0.17 % | 2.70 | 0.24 | 0.26 | 0.72 | 0.014 | 0.30 | 0.34 | 2.7 |
| Nia Solara | 6.2 | 10 % | 36 % | -0.44 % | 2.13 | 0.14 | 0.15 | 0.58 | 0.062 | 0.20 | 0.43 | 2.9 |
| Rhythm Kaur | 7.2 | 10 % | 20 % | +0.56 % | 2.10 | 0.17 | 0.11 | 0.64 | 0.090 | 0.28 | 0.41 | 2.4 |
| Zoe Volt | 6.0 | 16 % | 33 % | -0.22 % | 2.64 | 0.18 | 0.15 | 0.95 | 0.110 | 0.42 | 0.44 | 3.2 |
| Jax Monroe | 5.6 | 20 % | 46 % | -0.33 % | 2.88 | 0.16 | 0.17 | 1.36 | 0.195 | 0.25 | 0.49 | 2.8 |
| Luca Moretti | 5.9 | 10 % | 30 % | +0.52 % | 2.16 | 0.23 | 0.18 | 0.69 | 0.029 | 0.30 | 0.37 | 2.9 |
| Leo Cruz | 7.0 | 3 % | 16 % | +0.06 % | 2.74 | 0.22 | 0.20 | 0.78 | 0.048 | 0.38 | 0.45 | 2.5 |
| Sage Chen | 6.1 | 3 % | 33 % | -0.23 % | 1.59 | 0.14 | 0.12 | 0.65 | 0.052 | 0.27 | 0.44 | 2.7 |
| Valen Koa | 6.8 | 10 % | 23 % | +0.16 % | 2.36 | 0.18 | 0.15 | 0.52 | 0.043 | 0.36 | 0.37 | 2.8 |
| Imani Reed | 6.3 | 3 % | 13 % | -0.50 % | 2.32 | 0.18 | 0.16 | 0.58 | 0.043 | 0.36 | 0.57 | 2.6 |

* No driver dominates: all twelve drivers won at least one of the 60 Legendary races (Mika 17 %, Jax 15 %, Valen 13 %, … Sage 2 %) and twelve different drivers won the 30 Headliner races (Jax 20 %). The first 30 Legendary races alone put Mika and Jax at 53 % of the wins; the next 30 gave them 10 %: thirty races are not enough to read a share.
* **Contact frequency is not separable by personality** at this sample size: kart contacts per 100 s of battle range 0.39–0.53 at Legendary and 0.20–0.42 at Headliner with no consistent order (the clean margin lowered the
  field mean, but not the order). Mistakes, severe errors, defences, attacks, risky jumps and drift boosts are separable.
* "Strong first laps" for Mika is **not demonstrated**: her first-lap gain is dominated by the six grids; see the playtest list.
* Does difficulty erase identity? No: the pairs the brief names (Mika bolder than Kira, Kira more precise than Jax, Tex harder to pass than Rhythm, Jax a bigger risk-taker than
  Sage, Imani more composed than Jax, Sage more patient than Zoe, Valen more persistent than Nia, Zoe a sharper boost user than Tex, Nia a smoother drifter than Rhythm) are asserted at every
  difficulty in `tests/final_polish.lua`.

## 8. Determinism (SplitMix64)

The project already contains a pure-Lua SplitMix64 (`game/core/weather/rng.lua`, bit-exact to the reference, checked against published vectors in `tests/weather_timeline.lua`; the
native "SplitMix64 for Defold" extension was evaluated and rejected there, see [weather.md](weather.md) section 2). The AI now uses it instead of its old Park–Miller generator:

* **One stream per driver, keyed by identity.** `random.seed(race_seed, driver_id)` = `rng.new(race_seed, hash("ai", driver_id))`. The stream no longer depends on the grid slot or on the
  order the field was built in (the old stream was `seed + 7919 × entrant number`, which made neighbouring drivers' draws linearly related). A driver makes the same decisions on the same
  seed wherever it starts.
* **Decisions, not frames.** Draws happen at decisions (at most 12 per second per driver: attack and defence rolls, mistakes, one draw per bend for the drift, one per boost stretch, launch
  reaction and lane preference once); nothing draws per physics frame.
* **Route and jump choices are pure functions** `random.choice(seed, driver, lap, route)`: they cannot be shifted by how many draws came before.
* One driver's draws never move another's; the weather has its own stream (`tests/weather_isolation.lua`); a seed reproduces a whole field.
* `tests/ai_random.lua`: reproducibility, another seed or driver → another stream, uniformity, |r| < 0.06 between neighbouring drivers' streams, consecutive seeds spread over the unit
  interval, isolation, purity of `choice`, identity keying of the real launch reaction on three seeds, two simulated seconds of a whole field identical.
* Reproduce a race: `racing.race_seed=N` (dev) or `./tools/defold run --race-seed N`.

## 9. Measuring a human: the recorder and the comparison

I cannot drive the game as you, and none of the saved data is a race recording, so the "player benchmark" of the brief could not be collected here. What exists is the tool that collects it
from your next races:

```sh
./tools/defold run --boot race --record-pace --difficulty legendary_set --track iron_chorus --race-seed 918273 2>&1 | tee legendary-iron.log
python3 tools/validation/human_vs_ai.py legendary-iron.log
```

* `--record-pace` (= `racing.record_pace=1`, honoured by development engines only like every `racing.*` flag; `build_info.dev_config` returns the default in release) makes
  `game/main/human_benchmark.lua` print **one `RIFF_HUMAN {json}` line per finished human**: track, difficulty, seed, driver, kart, position, finish time, every lap time, the eight equal
  gate-group **segment times** (they add up to the lap), drift boosts by tier, Remix uses, pads, shortcut laps, walls, resets, boosted and drifting share of the time, mean and top speed. It only counts; nothing in
  the game reads it back, so it cannot become an adaptive difficulty. It costs nothing when the flag is off (the module is never loaded).
* `human_vs_ai.py` runs the reference ghost on the same track and prints per race your mean flying lap against the ghost's solo lap — **your H** — your best lap, the per-segment deltas
  (where the time goes) and what the ghost does with the same kart that you did not (shortcut laps, drift boosts per lap, tier-3 drifts, Remix, boosted share).
* With three to five Legendary races per track the comparison replaces every assumption in section 11 by your own number.
* The recorder is covered by `tests/human_benchmark.lua` (one line, once, with every field; the eight segments add up to the flying lap) in the harness, and was run **natively end to end** on the final
  build (real engine, autoplay 2-lap Warm-Up on Iron Chorus, 12 racers, seed 731): exactly one `RIFF_HUMAN` line for the human slot (Mika Blaze, P6, laps 91.861 / 88.786 s, segments adding up to 88.786 s).
  Note: `racing.benchmark=1` is the older *render* benchmark (it quits after 15 s); the first version of this recorder shared that key and never recorded a race. The key is now `racing.record_pace`.

## 10. Fairness audit

| Question | Answer |
| --- | --- |
| Does the AI write to a kart? | No. It writes throttle, brake, steer and drift controls into the shared controller; Remix goes through the same `remix_requested` event as a human's button (cost 60 Groove, 4.5 s, +10 m/s). |
| Top speed, acceleration, braking, grip, boost? | The starter kart's, for every AI driver (`definitions.profile(..., neutral)`); only the weight of the kart shown is real. A human keeps the chosen kart. The one AI-side speed rule left lowers a target (`kart_speed_share`, 1.0 = no change, irrelevant to production fields). **Physical AI bonus: 0 %.** |
| Rubber banding / catch-up? | `rubber_band` is 0 on all five difficulties (validated by `tools/validation/foundation.py`, asserted in `tests/race_polish.lua`; no AI module reads a rubber-band value). Position-dependent *decisions* that remain, all small and believable: trailing drivers gamble a little more on shortcuts (+15 % to +35 % chance behind P3; **0 for the leader — the old −10 % penalty for leading was removed**), grit (attack odds up to +24 % after losing up to three places; 25 s memory), the final-lap urgency (a function of the lap), closer / opener (±35 % attack appetite early in the race). None changes speed, grip or acceleration. **Update, 20 October 2026:** the rule changed on the owner's decision; `rubber_band` is now the strength (0..1, shipped 1.0) of a bounded pack pace that never goes beyond a flawless driver and writes no kart field ([ai-pressure.md](ai-pressure.md) section 7). |
| Human-specific code? | None; `tests/ai_calibration.lua` fails if an AI module mentions participants, `player_slot` or a human check. The AI senses positions, speeds, lateral offsets and the road. It has **no raycasts** (zero physics queries from AI code; the engine's 12–13 ground raycasts per tick belong to the kart controller) and never reads a human's input. |
| Control path? | The same 60 Hz `fixed_update` step (`runtime.step`, `use_fixed_timestep=1`, `fixed_update_frequency=60`) for human and AI — the Defold 1.14 manual: `fixed_update` runs 0–N times per frame before `update` when the fixed timestep is on; the AI's strategic sensing runs at 8–12 Hz with a reaction delay and its actuation every tick. Steering smoothing 14 s⁻¹ (71 ms) was measured against 30: 0.2–0.7 % of a lap, left as is. |
| Recovery? | A heading error over 94° at low speed or a stuck kart starts recovery (turn, reverse, rejoin); a hard reset (after 6 s stuck) holds the controls for 1 s and never grants checkpoint credit. A minor error (hesitation, early brake, missed apex, late brake: 3–10 % of speed for 0.45–1.45 s) never triggers it. Measured: a lap with any incident (mistake, contact, route failure, reset) costs a median 0.6 s and a mean 1.1 s; 21 % cost more than 3 s, and those are contacts, route failures and resets, not the small mistakes. |
| Mistakes? | Legendary 0.2 per driver-lap, Encore 0.4, Headliner 0.7, Opening Act 1.1, Warm-Up 1.8: never zero, drawn from corner load, traffic, pressure, contact and route risk, never random wall steering. |
| Look-ahead and line? | `look = clamp((base + speed × k) / (1 + 14 |curvature|), 5.5, 19)` m: longer at speed, shorter in tight bends; entry / apex / exit offsets up to 2.3 m from the derived curvature (a wider line did not change a lap). |
| Pit, Kart Condition? | Do not exist; nothing to audit. |

## 11. Difficulty ladder

> **Superseded on 19 October 2026** by [ai-pressure.md](ai-pressure.md): every execution value, the aggression, the following distance and the base mistake rate were raised, and the kart ahead of a chaser now slips more. The table and verdicts below are the measurements of the *previous* ladder and stay as the record of how it was calibrated; the current values are in `difficulties.json`.

Design rule: the AI field's clean pace is stepped by *execution quality* (`corner_execution`, `braking_execution`, `line_accuracy`) and `drift_execution` (about 1 % of a lap per 0.1 of
execution; they step the visible behaviour: how late the braking, how wide the line, how many bends are drifted and how well), on top of the older competence terms (shortcuts, jumps,
reaction, mistakes). Mean clean flying lap of all twelve drivers against the reference's solo lap (starter kart, no traffic):

| Difficulty | Warm-Up | Opening Act | Headliner | Encore | Legendary Set |
| --- | ---: | ---: | ---: | ---: | ---: |
| AI behind the reference | +19.8 % | +12.0 % | +7.0 % | +4.1 % | +2.65 % |
| `corner_execution` / `braking_execution` | 0.60 / 0.62 | 0.68 / 0.69 | 0.74 / 0.74 | 0.82 / 0.82 | 0.85 / 0.85 |
| `line_accuracy` / `drift_execution` | 0.50 / 0.24 | 0.58 / 0.42 | 0.68 / 0.59 | 0.77 / 0.74 | 0.82 / 0.84 |

(Legendary was first set to 0.88 / 0.88 / 0.85 / 0.87. On the final code that row gave a 1.4 % player P6.8, 20 % wins and 30 % podiums — harder than the design target of about a third of the
wins and half of the podiums — so it was eased by one notch of 0.03, which moved the 1.4 % player to P4.5, 30 % wins, 50 % podiums. The step costs the solo AI 0.15 % of pace.)

How a player at H behind the reference fares (the ghost with its top speed and boost ceiling lowered; 5 tracks × 6 seeds for Headliner, Encore and Legendary, full race length; "lead" = mean lead when it wins).
These are the numbers of the **final code and data**; n = 30 per cell gives about ±8 points on a win rate and ±0.7 places on the mean finish:

| Difficulty | H = 0 % | H = 1.4 % | H = 2.7 % | other handicaps |
|---|---|---|---|---|
| Warm-Up | - | - | - | H = 8 %: P1.5, wins 70 % (n=10); H = 19 %: P10.2, wins 0 % (n=10) |
| Opening Act | - | - | - | H = 3.5 %: P2.0, wins 80 % (n=10); H = 8 %: P7.9, wins 20 % (n=10) |
| Headliner | P1.0, wins 100 %, podium 100 %, lead 34 s (n=30) | P1.7, wins 80 %, podium 90 %, lead 27 s (n=30) | P3.1, wins 46 %, podium 70 %, lead 21 s (n=30) | H = 3.5 %: P7.3, wins 20 % (n=10) |
| Encore | P1.7, wins 70 %, podium 93 %, lead 27 s (n=30) | P3.9, wins 46 %, podium 50 %, lead 16 s (n=30) | P6.9, wins 16 %, podium 20 %, lead 9 s (n=30) | - |
| Legendary Set | P1.9, wins 66 %, podium 86 %, lead 23 s (n=30) | P4.5, wins 30 %, podium 50 %, lead 15 s (n=30) | P7.6, wins 13 %, podium 20 %, lead 12 s (n=30) | - |

* **H is the number to find.** The ladder is centred so that a player 1.4 % behind the reference (a strong, nearly flawless run) wins Legendary three times in ten and stands on the podium
  half of the time (P4.5), a 2.7 % player wins about one race in eight (P7.6), Encore is a fight for a 1.4–2.7 % player and Headliner is comfortable for a strong player and honest work for a
  decent one (3.5 % behind: two wins in ten). If your recordings say you are at 1 % on Iron Chorus, Legendary there is your race; at 3 % it will feel too hard, and the knob is the four
  Legendary values: one step of 0.03 on all four moved a 1.4 % player from P6.8 / 20 % wins / 30 % podiums to P4.5 / 30 % / 50 % and a 2.7 % player from P9.5 / 0 % / 3 % to P7.6 / 13 % / 20 % (30 races each).
* Legendary: a perfect run (H = 0) wins two races in three and takes the podium in six of seven; **the typical result of a strong player is P4–5**, which is what "hard but fair" has to mean here;
  wins in the range of 10–18 s remain possible when a clean run meets a good start (the conditional lead of a winning ghost is 12–23 s) — they are no longer the normal outcome.
* Per-track spread is real. Legendary AI winners lap +3.3 % (Iron Chorus), +2.9 % (Razorline), +3.5 % (Machine Reign), +3.9 % (Cathedral) and +0.7 % (Frostfire) behind the reference. A perfect ghost
  wins 50–83 % of the races on every track, but a 2.7 % player finishes P4.5 (Razorline), P5.5 (Iron Chorus), P8.2 (Machine Reign), P9.2 (Cathedral) and P10.5 (Frostfire Run, no win in six races):
  **Frostfire Run is the hardest track for the same player and Iron Chorus / Razorline the friendliest** (six races per cell: a tendency, not a measurement). A per-track trim was not added:
  execution does not move Frostfire's pace (it is decided by its routes and jumps), and I have no per-track human data.
* Per-difficulty verdict (judged against an assumed 1.5–3 % player; **not** a human playtest):

| Difficulty | Verdict | Evidence |
| --- | --- | --- |
| Warm-Up | ABOUT RIGHT (forgiving) | a player 8 % behind the reference wins 70 %, one 19 % behind is P10; the field stays a pack (76 % of cars within 0.8 s of the car ahead, chain of 8) and gives room (1.8 mistakes per lap) |
| Opening Act | ABOUT RIGHT | 3.5 % behind: 80 % wins; 8 % behind: 20 % wins (P7.9); routes and jumps appear, 1.1 mistakes per lap |
| Headliner | ABOUT RIGHT for a strong player, honest for a decent one | 1.4 %: 80 % wins; 2.7 %: 46 %; 3.5 %: 20 %; 12 different winners in 30 AI-only races |
| Encore | ABOUT RIGHT | 1.4 %: 46 % wins; 2.7 %: 16 %; a significant mistake costs places |
| Legendary Set | HARD, deliberately; **TOO HARD if you are 3 % or more behind the reference** | 0 %: 66 % wins; 1.4 %: 30 % (P4.5); 2.7 %: 13 % (P7.6) |

## 12. Results

AI-only races (no player influence; final code and data; 5 tracks; Legendary twelve seeds, Headliner and Encore six, Opening Act and Warm-Up two):

| Difficulty | races | winner lap (mean flying) | field lap | P1-P2 gap | win margin | field spread | position gains /race | lead changes /race | kart contacts /driver-lap | tight (car within 0.8 s) | chain | mistakes /lap | shortcuts /lap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Warm-Up | 10 | 96.3 | 98.2 | 1.9 s | 1.8 s | 10 s | 121 | 4.8 | 0.094 | 76 % | 8.0 | 1.84 | 0.30 |
| Opening Act | 10 | 90.7 | 92.5 | 2.5 s | 2.8 s | 18 s | 175 | 7.6 | 0.167 | 56 % | 5.8 | 1.12 | 0.64 |
| Headliner | 30 | 86.8 | 89.0 | 3.7 s | 4.4 s | 27 s | 268 | 7.0 | 0.160 | 39 % | 4.1 | 0.74 | 1.10 |
| Encore | 30 | 84.7 | 86.5 | 4.3 s | 6.9 s | 30 s | 295 | 8.3 | 0.163 | 31 % | 3.4 | 0.38 | 1.32 |
| Legendary Set | 60 | 83.5 | 85.0 | 4.3 s | 6.3 s | 34 s | 278 | 6.5 | 0.137 | 22 % | 2.7 | 0.20 | 1.46 |

Before and after, Legendary, mean over the five tracks, AI-only races (20 old, 60 new), seconds per flying lap (winner / front three / whole field / best lap):

| Track | original winner / front 3 / field / best lap | final winner / front 3 / field / best lap | change of the winner |
|---|---|---|---|
| iron_chorus | 70.25 / 70.71 / 71.57 / 66.70 | 70.61 / 70.97 / 71.95 / 68.31 | +0.36 s (+0.5 %) |
| razorline_riot | 73.94 / 74.19 / 75.01 / 71.70 | 72.06 / 72.49 / 73.70 / 70.30 | -1.88 s (-2.5 %) |
| machine_reign | 95.35 / 95.64 / 96.40 / 91.66 | 89.49 / 89.91 / 91.21 / 86.89 | -5.85 s (-6.1 %) |
| cathedral_of_ash | 93.57 / 93.91 / 95.02 / 89.67 | 91.51 / 91.85 / 92.89 / 89.05 | -2.07 s (-2.2 %) |
| frostfire_run | 96.31 / 96.82 / 97.67 / 93.12 | 93.72 / 94.16 / 95.26 / 91.45 | -2.60 s (-2.7 %) |
| **mean** | 85.88 / 86.25 / 87.13 / 82.57 | 83.48 / 83.88 / 85.00 / 81.20 | -2.41 s (-2.8 %) |

* Iron Chorus did not get faster: it already had authored drift hints, so the unlocked headroom there is shortcuts (which it already used) — its Legendary field is as fast as before and
  the **ladder** is what keeps it competitive against a nearly flawless player.
* AI trains: the share of cars with another car within 0.8 s ahead fell from 36 % to 22 % at Legendary (chain of 3.4 cars to 2.7).
* Overtakes (position gains per race, sampled every 0.25 s): 377 → 278 at Legendary; lead changes 9.3 → 6.5; the field spreads more (25 → 34 s first to last) because shortcut luck no
  longer reshuffles it. Lap-time spread of a driver is 2–2.6 % and is traffic, not personality.
* Start: 0.64 kart contacts per race in the first 15 s of a 12-kart field (140 AI-only races on the final code: 0.4–1.0 per difficulty, at most 7 in one race).
* The calibrated AI also drifts in the wet, as a human does (a drift is a speed gain), so weather costs the field time only where it is heavy: on the test loop light rain −0.0 %, light snow −0.5 %,
  heavy rain +0.7 %, heavy snow +2.3 % (it was +0.4 / +1.2 / +2.3 / +7.3 % with the AI drifting switched off, and the weather document promises 0.7–2.7 % for the heavy states). `tests/weather_ai.lua`
  now requires a slowdown for the heavy states and "not faster than 1 %" for the light ones.

**Native** (real engine, real Bullet, development engine, 12 racers, **full race distance** 3 / 5 / 7 / 9 / 11 laps, seed 731, five tracks × five difficulties = 25 races on the final build; every
race finished with 12 racers). Legendary ran with the first Legendary row (0.88 / 0.88 / 0.85 / 0.87); the later easing is data-only and was not repeated natively. Per difficulty (all five tracks):

| Difficulty | kart contacts /driver-lap | wall hits /driver-lap | impacts /driver-lap | mistakes /lap | contacts in the first 15 s /driver |
|---|---|---|---|---|---|
| Warm-Up | 0.10 | 0.03 | 0.06 | 1.84 | 0.03 |
| Opening Act | 0.13 | 0.01 | 0.04 | 1.12 | 0.10 |
| Headliner | 0.21 | 0.03 | 0.13 | 0.71 | 0.30 |
| Encore | 0.17 | 0.04 | 0.12 | 0.38 | 0.08 |
| Legendary Set | 0.14 | 0.02 | 0.09 | 0.24 | 0.03 |

One hard reset in 25 races (Iron Chorus Headliner, not at a ramp), 13 recoveries in 300 racer-races, **no ramp-body hit at 12 m/s or more** (10 slow scrapes, 9 of them on Razorline's kicker).

**Stone ramps (Frostfire Run, Machine Reign, Razorline Riot, Cathedral): found natively, fixed, measured.** The analytic harness has no solid ramp cheeks, so the first native full-distance races after the
calibration showed what it could not: the faster field met the cheeks of Frostfire's Valhalla ramps 4.6–5.5 times per race (about 40 % at 12 m/s or more) against 1.2 per race (none above 12 m/s) before the pass.
Three causes, found by tracing one kart through the approach, each fixed in `ai/special.lua`: (1) a busy plank dropped the lane target to the open-road line, which crosses the cheek; (2) the
steering-lag term counted even for a kart already on the plank, so every kart on every stone-ramp track was marked "declined" inside the last 35 m and swerved toward the open-road line
(the `declined` counter was 1.0 per driver-lap on all stone-ramp tracks in the baseline and in the first calibrated build, 2.0 on Cathedral with its two ramps; it is 0.04–0.8 now); (3) a lane change that only just fits arrives late (karts 1–2 m short of the plank at 15–27 m/s on
Machine Reign). Now a kart on the plank keeps it, a committed kart stays committed through traffic, and a tight approach eases off for a 30 % time margin (`ramp_late_margin`).

| Ramp-body hits per race, full distance | Before the pass | Calibrated, first native run | After fix 1 | After fixes 1 and 2 | Final (fixes 1–3) |
|---|---|---|---|---|---|
| Frostfire Run (10 races) | 1.2 (4 races, none ≥ 12 m/s) | 4.6–5.5 (about 40 % ≥ 12 m/s) | 1.9 (8 of 19 hits ≥ 12 m/s) | 0.1 (1 hit, 26 m/s) | 0.2 (5 races: 1 hit, 7 m/s) |
| Machine Reign (final: 10 races, seeds 731 / 1907) | 1.0 (2 races, none ≥ 12 m/s) | 0 (5 races) – 7 (1 race) | – | 1.4 (5 races: 7 hits, 3 at ≥ 12 m/s) | **0** |
| Razorline Riot / Cathedral / Iron Chorus (5 races each) | 2.0 / 0 / 1.0 (2 races each) | 1.8 / 0.6 / 1.0 | – | 0.6 / 0 / 0 | 1.8 / 0 / 0 (Razorline: nine scrapes at 4.6–8.5 m/s, four of them in the lap-1 grid crowd) |

**Performance** (`tests/ai_perf.lua`, LuaJIT, 12 racers on Iron Chorus, Legendary, 90 simulated seconds): an AI step costs 31 µs (29 µs before), 0.36 ms per 60 Hz tick for the whole field
(2.2 % of the 16.7 ms budget), 1.04 ms for the whole simulated tick (0.97 ms before), worst tick 6.9 ms (4.3 ms; GC), residual heap 2.2 MB (2.1 MB). The AI makes no raycasts and no physics
queries; the new per-bend and per-stretch draws are a few per second. The development recorder and telemetry cost nothing when their flags are off.

## 13. Limits and open decisions

* **Automation Bridge 2.5.0 (official `defold/extension-automation-bridge`) is installed as an opt-in, debug-only aid** ([automation-bridge.md](automation-bridge.md)): `./tools/defold build --bridge` /
  `automation-smoke` / `run --bridge`, a `bob --settings` overlay that keeps it out of `game.project`, release, bundle and web builds, a read-only `riff_racers.race / ai / balance / telemetry` Lua
  channel (states, events, four parameterless commands; no Lua evaluation), and a native contract check that passes. Security: the engine service listens on all interfaces, so the
  bridge is its own engine and `automation-smoke` runs in a private network namespace. The extension's repository declares **no licence**: development use only. (The first version of this report said
  "not installed"; that changed on 2026-10-18 when you approved it.)
* **No human data.** H, the kart you play, whether five or fifty races of yours look like the ghost: all open. The recorder and the comparison are ready.
* **Kart table** (section 6): kart choice outweighs a difficulty step for a human.
* **Per-track balance** (section 11): for the same 2.7 % player Frostfire Run (P10.5), Cathedral (P9.2) and Machine Reign (P8.2) are the hardest and Razorline Riot (P4.5) and Iron Chorus (P5.5) the friendliest; six races per cell, no per-track trim.
* **Pace comes from the reference, not from real players**: the ghost never makes the small errors of a human; the 1.4 % and 2.7 % handicaps are a speed limit, not a human error model.
* **Contact identity** cannot be separated by personality in 60 races; first-lap strength of Mika is not demonstrated.
* **Your own H is unknown, and my guess is on the hard side for Legendary.** From the old winners' pace (they were about 1.0–1.4 s per lap behind you, an estimate from the 10–15 s gap) your clean pace is probably
  2–2.5 % behind the reference. A 2.7 % player finishes P7.6 and wins one race in eight at Legendary; if that is you, Legendary is TOO HARD for you today and Encore is your race. This is a guess
  from one number, not a measurement: the recorder exists to replace it.
* **Native Legendary** was measured with the first Legendary row (0.88 / 0.88 / 0.85 / 0.87); the final row is three hundredths softer (data only).
* **Stone ramps are not collision-free**: 0 hits at 12 m/s or more in 25 full races on the final build, but a kart can still scrape a cheek at the Razorline kicker in the lap-1 crowd (4.6–8.5 m/s) and
  Frostfire Run showed one 26 m/s hit in ten races before the last change. The analytic harness cannot see cheeks; the native matrix is the only evidence.
* **Weather**: the calibrated AI drifts in the wet like a human does; the field is slowed by heavy weather (0.7–2.3 % on the test loop) and not measurably by light weather.
* **Wall contacts** are measured natively only; the analytic harness has none.
* No Kart Condition, pit stops or pit strategy.

## 14. Daniel's playtest checklist

1. Record three Legendary races on Iron Chorus and three on another track (`--boot race --record-pace`), run `human_vs_ai.py`, and read your H and the segments you lose in.
2. Is Legendary now relentless but fair, or too hard? (3 % or more behind the reference → ease it by 0.03 per step of the execution values.)
3. Are the braking points believable? Do AI passes look like passes (no squeezing into walls)?
4. Do the AI fight each other? Watch P4–P10 on lap 5 and on the last lap of Encore.
5. Does any driver feel like a clone? Mika against Kira, Jax against Sage, Tex against Rhythm, Zoe against Nia, Valen against Imani.
6. Is one driver always dominant? (Over 60 AI-only Legendary races the most frequent winner takes 17 %, the least frequent 2 %.)
7. Does aggression feel like racing or ramming? Report track, difficulty and seed of any squeeze.
8. Are the 11-lap races interesting throughout, and do races develop differently on the same seed with a different start?
9. Are shortcuts believable (every driver takes safe corridors on Headliner and above; only the bold take gaps on Headliner)?
10. Which kart do you race Legendary on?

## 15. Reproducing

```sh
pip install --user lupa                                              # LuaJIT harness
python3 tools/validation/ai_matrix.py run --tag mine --tracks all --difficulties legendary_set --seeds 731,1907,2203 [--options ghost,ghost_scale=0.985]
python3 tools/validation/ai_matrix.py summary mine --by-track        # tables; --difficulty headliner for one row
python3 tools/validation/run_luajit.py tests/pace_lab.lua iron_chorus legendary_set 731 4 4 routes_all,set:drift_curve_min=0.005
python3 tools/validation/run_luajit.py tests/ai_race.lua frostfire_run legendary_set 731 - ghost,solo
RIFF_PROJECT_FILE=$PWD/build/qa/game.projectc xvfb-run -a python3 tools/validation/race_polish.py build/engines/debug/combined/x86_64-linux/dmengine --seeds 731 --output build/evidence/mine
```

Evidence of this pass lives in `build/evidence/calibration*/` (not release content). `./tools/validate` includes all new tests.
