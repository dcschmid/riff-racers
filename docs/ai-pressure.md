# AI pressure and position battles (19–20 October 2026)

**Round 1, the request:** *the AI is still too easy. It should be more aggressive on every difficulty, sit closer behind the player, and make mistakes so that the player has a
chance to pass it again. Exciting position battles.*

**Round 2, the owner's corrections the same day:** races should end *much* closer (at most 1–2 s between the winner and the runner-up); **all karts drive the same, no speed bonus**;
remove the temporary capture helpers; and the race must be exciting *among the AI karts too*: many position fights, shoving, luring a rival into the traps, **not driving behind each other
on rails**.

**Round 4, the owner's answers to the round-3 report (later the same day):** the contacts on the upper rows are fine and **Warm-Up may get livelier**; **Legendary should be harder**; **shortcuts and jumps should be used more on every difficulty**, Warm-Up included (sections 7.6 and 8.1).

**Round 3, the owner's answers the next day:** asked whether there should be rubber banding or an adaptive ladder, the answer was *"ja bitte"*: **pack pace** was built (section 7). And: *the AI opponents hardly drift and hardly use the charged boost*: **drifting and the Remix** (section 8).

This document is what was measured, what changed, what it did and did not do, the one thing that cannot be done with a fixed-pace field (section 6) and what was built when the owner lifted that rule (section 7). It builds on
[competitive-calibration.md](competitive-calibration.md) (the ladder, the ghost, the fairness rules) and [rivalry.md](rivalry.md); the mechanism summary is in [ai-difficulty.md](ai-difficulty.md).

| Round 2 request | Outcome |
| --- | --- |
| All karts equal, no speed bonus | **Done.** Every kart's handling factors are 1.00 (data), enforced by a test. Section 4. |
| Capture helpers out | **Done.** `capture_director.lua` and its two lines in `bootstrap.script` are gone. |
| Exciting AI-vs-AI racing, not on rails | **Done as far as it can be measured, modestly.** Impatience, a shaded follow line, "closing the door", hazard pressure without a grudge, an immediate Remix in an attack. Section 3.4. |
| Winner within 1–2 s of the runner-up | Round 2: **not reachable without catch-up** (section 6). Round 3: **built as pack pace** (section 7): the mean margin against a player 1.5 % behind the reference falls from 5–24 s to 1.2–2.2 s (1.0–1.3 s at 3 %), between AI karts to 0.6–1.1 s; 40–90 % of the races end within 2 s. |
| Contacts on the upper rows; Warm-Up livelier (round 4) | **Accepted for the upper rows; Warm-Up bolder**: aggression 0.54 → 0.75, risk 0.28 → 0.5; AI-only passes 4.8 → 6.7, contacts 8.5 → 11.8 per race (section 7.6). |
| Legendary harder (round 4) | **Done**: a player 1.5 % behind the reference wins 5 % (was 20 %), 3 % behind 0 %; the leader lifts half as much, the driving is one notch better (section 7.6). |
| Shortcuts and jumps more, on every difficulty (round 4) | **Done**: AI shortcuts per lap on Warm-Up 0.47 → 1.08, jumps 0.12 → 0.40; two design tests that pinned the old behaviour were rewritten (section 8.1). |
| AI hardly drifts and hardly spends the Remix (round 3) | **Done** (section 8): 0.8 → 2.6 drift boosts a lap on Warm-Up (5.6 → 6.6 on Legendary), Remix 0.6 → 1.2 a lap; a charged Remix waits 5 s instead of 18 s on Warm-Up. |

**No human has played this build.** Every number below comes from the analytic race harness (`tests/ai_race.lua`, LuaJIT) and, for the last section, 25 native races (sections 1–6: round 1 and 2 measurements; sections 7 and 8: round 3, 20 races per row). A *ghost* stands in for the
person at the controls: the same driving code with no random errors on the starter kart, a bracket for a strong, tidy human, not a recording of one. `ghost_scale` makes it slower (a player
1.5 % or 3 % behind the reference) or faster.

## 1. Scope and ground rules

* Defold 1.14.0 stays locked; `game.project`, track data and meshes are untouched. Racing AI and its data, the kart table (section 4) and the Garage text.
* **No physical advantage; no kart is faster than another** (section 4). Until round 2 this read "and no catch-up" with `rubber_band` validated to be 0. **Round 3 changed that one rule on the owner's decision:** `rubber_band` is now the strength (0 to 1) of *pack pace* (section 7),
  a gap-driven coupling that moves a driver's *execution* toward a flawless driver of the same kart (never beyond it) and makes the leader lift a little. It is not a speed bonus: nothing is written to a kart. No AI module mentions the human player (a test scans the modules).
* A kart in front of a chaser slips more, and a bold kart closes the door on one beside it. Both rules are symmetric: they apply to every kart, human or AI, and the AI cannot tell which.
* Every new decision has a neutral value in the data that gives back the previous race bit for bit (section 3.4).

## 2. What "too easy" measured as (round 1)

The race as the person at the controls would feel it (`tools/validation/ai_feel.py`, ghost 1.5 % behind the reference, 5 tracks × 2 seeds per difficulty, full race length):

* A kart was within **1.5 s behind** the ghost for only 11 % (Warm-Up), 20 % (Opening Act), 21 % (Headliner), 27 % (Encore) and 34 % (Legendary) of the race, and within 0.6 s for 8 / 13 / 14 / 18 / 17 %.
* **Usable errors** (a driver's slip, 4–60 m ahead of the ghost, so it can be reached) happened 0 / 1.6 / 2.0 / 2.0 / 1.6 times per race.
* The ghost lost only 1.2 / 5.7 / 8.1 places per race on Warm-Up, Opening Act and Headliner and won 100 / 100 / 90 % of them (Headliner 70 % with the 30 races of section 5): the order was largely settled after the start.
* The three fastest AI karts were 6.1 s per lap slower than the ghost; the winner's margin was 26.7 s on average, the gap between first and second 15.8 s.

## 3. What changed

### 3.1 The ladder (`difficulties.json`)

Every AI value that sets how well a driver drives is moved toward 1.0 by a fraction `t` of the remaining distance, with `t` = 0.20 / 0.30 / 0.38 / 0.42 / 0.46 on Warm-Up … Legendary
for `corner_execution`, `braking_execution`, `line_accuracy`, `drift_execution`, `boost_timing`, `overtaking` and `ai_skill` (half of `t` for `defending`). The steps between the rows stay
(Warm-Up is still forgiving) but the floor under every row rises. Shortcut, jump and risk values rise only as far as the existing race-polish tests allow (section 3.5).
`ai_aggression_modifier` is up on every row, `following_distance` is tighter, `reaction_delay` is a little shorter and `mistakes_per_minute` is **higher on every row** (the base rate of a slip,
before the pressure term below).

Before → after (a single number means unchanged):

| value | Warm-Up | Opening Act | Headliner | Encore | Legendary Set |
|---|---:|---:|---:|---:|---:|
| `corner_execution` | 0.6 → 0.68 | 0.68 → 0.776 | 0.74 → 0.839 | 0.82 → 0.896 | 0.85 → 0.919 |
| `braking_execution` | 0.62 → 0.696 | 0.69 → 0.783 | 0.74 → 0.839 | 0.82 → 0.896 | 0.85 → 0.919 |
| `line_accuracy` | 0.5 → 0.6 | 0.58 → 0.706 | 0.68 → 0.802 | 0.77 → 0.867 | 0.82 → 0.903 |
| `drift_execution` | 0.24 → 0.392 | 0.42 → 0.594 | 0.59 → 0.746 | 0.74 → 0.849 | 0.84 → 0.914 |
| `boost_timing` | 0.25 → 0.4 | 0.42 → 0.594 | 0.66 → 0.789 | 0.85 → 0.913 | 0.97 → 0.984 |
| `overtaking` | 0.18 → 0.344 | 0.38 → 0.566 | 0.66 → 0.789 | 0.84 → 0.907 | 0.97 → 0.984 |
| `defending` | 0.12 → 0.208 | 0.28 → 0.388 | 0.6 → 0.676 | 0.82 → 0.858 | 0.96 → 0.969 |
| `shortcut_competence` | 0.12 → 0.2 | 0.29 → 0.503 | 0.57 → 0.733 | 0.77 → 0.839 | 0.94 → 0.968 |
| `jump_competence` | 0.15 → 0.32 | 0.33 → 0.531 | 0.61 → 0.63 | 0.84 → 0.888 | 0.97 → 0.984 |
| `risk_tolerance` | 0.2 → 0.28 | 0.38 → 0.473 | 0.6 → 0.676 | 0.78 → 0.826 | 0.9 → 0.923 |
| `ai_skill` | 0.38 → 0.504 | 0.55 → 0.685 | 0.76 → 0.851 | 0.91 → 0.948 | 0.99 → 0.995 |
| `ai_aggression_modifier` | 0.36 → 0.54 | 0.58 → 0.76 | 0.86 → 0.98 | 1.06 → 1.12 | 1.2 → 1.22 |
| `mistakes_per_minute` | 1.4 → 1.5 | 1 → 1.3 | 0.65 → 1 | 0.36 → 0.65 | 0.2 → 0.45 |
| `following_distance` (m) | 6 → 5.2 | 4.9 → 4.3 | 4 → 3.7 | 3.5 → 3.3 | 3.1 |
| `reaction_delay` (s) | 0.34 → 0.32 | 0.26 → 0.24 | 0.19 → 0.17 | 0.14 → 0.13 | 0.1 → 0.09 |

The ordering of the rows is unchanged and monotonic (validated). The field's mean flying lap is 2.4 s (2.6 %) faster on the same tracks, all of it from driving quality.

### 3.2 Fighting for the position (`ai.json`)

* `pass_cooldown` 2.5 → **1.8 s** and `defend_cooldown` 4.0 → **3.2 s**: a driver that has just completed (or abandoned) a pass is ready to attack again sooner, and one that has just defended is
  ready to defend again sooner. Fights run for more than one corner.

### 3.3 Pressure makes the kart in front slip

This is the "make mistakes so that I can pass" part: the kart ahead of a chaser is the one that slips.

* `ai/traffic.lua` already computed a pressure value (0..1) from the kart behind. It only looked at the pass lane (±2.55 m) and 12 m back. It now looks at a **wider band
  (`pressure_band` 4.5 m) and a longer range (`pressure_range` 22 m)**, still weighing how fast the chaser is closing: `pressure = clamp((range − 2·closing − distance) / range, 0, 1)`.
* `ai/mistakes.lua` uses it in four ways; the first three are scaled by how composed the driver is (`calm = 1.3 − composure`):
  * the demand that produces a slip counts pressure 1.3× instead of 0.7× (`pressure_demand`), so a rattled driver of average composure slips about two and a half times as often;
  * the slip is **bigger** (`pressure_error_gain` 1.0: up to +80 % strength) and **wider** (`pressure_lane_gain` 1.6: up to +130 % lateral error);
  * the slip is mostly a **hesitation or a missed apex** (`pressure_wide` 0.35): it costs time and opens a gap that is passable, it does not throw the kart into a wall;
  * the next slip may come sooner (`pressure_cooldown` 0.5: half as long under full pressure, not scaled by composure).
* Weather scales a slip too (`mistake_scale`, `severe_scale`); the two multiply. **The pressure term has not been measured on a wet road.**

### 3.4 Racecraft: not on rails (round 2)

The measured picture (Headliner, AI only, before this round): about 200 pass attempts per race, **8 % completed**; 36 % end because the kart ahead "pulls away", 21 % because the pass lane is taken,
14 % on the time limit, 11 % because the target left the sensor. Fields on Warm-Up are a conga line (a chain of four or more karts within 0.8 s of each other at 91 % of the gates) with 3.8 passes
in a three-lap race. Five decisions were added, each with a neutral value:

| Decision | What it does | Keys (shipped, neutral) |
| --- | --- | --- |
| **Impatience** (`ai/traffic.lua`) | The longer a driver is stuck behind the same kart, the more it tries, even with no closing speed, no Remix and no corner: after `impatience_delay` s (patient drivers up to 3× longer) the attack odds grow over `impatience_ramp` s. | `impatience_gain` 1.5 (0), `impatience_delay` 6, `impatience_ramp` 8, `impatience_patience` 2 |
| **Shading the line** | Every follower shades its line off the leader's, toward the inside of the next bend (or the side with more room), re-drawn every few seconds: a pass can start from an open lane, and the field is not one line. | `weave` 1.6 m (0), `weave_hold` 3 s, `weave_curve_max` .012 |
| **Closing the door** ("abdrängen", `ai/traffic.lua`) | Abreast of a kart on the **outside** of a bend, a bold driver that holds the inside edges toward it, to a gap of 1.95 m (the karts are 1.7 m apart at contact). The other kart's own side check holds its lane; the road decides the rest: it is pushed wide, or the two touch and the usual blame rules judge it. Corners only, 14 m/s or faster, at most 6 per driver and race, never near a jump, a route or a slip. | `squeeze` .8 (0), `squeeze_gap` 1.95, `squeeze_per_race` 6, `squeeze_cooldown` 6 s |
| **Hazard pressure without a grudge** ("in die Fallen locken", `ai/revenge.lua`) | The rule of the grudge version (hold the free lane *beside* a rival whose side of the road a timed hazard is about to close) now also applies to whoever is abreast of a bold driver, by temperament instead of memory. Every safety rule is unchanged: the rival keeps 1.4 s to react, can always brake and slot in behind (hazard-wait rule), and a kart that has just fallen is never a target. | `rivalry.json`: `contest` per difficulty 0 / .25 / .6 / .9 / 1 (0), `contest_strength`, `contest_threshold`, `contest_appetite` |
| **Remix in the attack** (`ai/driver.lua`) | An attacker with the Remix ready spends it at once and on a wider road than a free-running driver would. In the baseline only 2 of 12 aborted boost attacks were boosting at all. | `attack_boost_latency` 0 (1), `attack_boost_error` .35 (.2), `attack_boost_curve` 2 (1) |

With the neutral values (and the previous ladder and pressure data) the previous race is reproduced bit for bit (the "AIRACE" result line of three full races (Iron Chorus Headliner seed 731, Frostfire Run Legendary Set seed 1907, Cathedral of Ash Opening Act seed 731) is identical in the previous tree and in the new code with the neutral values, and differs with the shipped values).

### 3.5 Measured and not kept

* **A catch-up push in round 1** (a chasing kart gets a fixed little more pace when it is behind the player): no measurable benefit. The pack pace of round 3 is a different thing: it follows the gap and stops at a flawless driver (section 7).
* **A harder first ladder ("candidate B")**: a player 1.5 % behind the reference won 20 % of Encore and 10 % of Legendary and finished P4.6 / P6.6. The shipped ladder keeps the lower rows at B's level and softens Headliner … Legendary.
* **Competence limits.** Raising `jump_competence` on Headliner above 0.65 breaks `tests/race_polish.lua` ("a risk-taker takes the bold line far more often than a careful driver on Headliner"); raising Warm-Up's
  `shortcut_competence` above about 0.25 breaks "Warm-Up still favours the main road". Both are design contracts and were left alone.
* **A braking-point attack** ("dive": an attacker plans closer to the kart's real braking and cornering limits for the pass): corner attacks 5.3 % → 5.5 % completed, passes +9 %. Not kept.
* **A "held up" trigger** (attack when the driver's own planned speed is clearly above the kart ahead's, because the follow limit hides the closing speed): attempts, completions and margins unchanged. Not kept.
* **A slipstream** (a symmetric tow for any kart close behind another, 1.2 m/s ≈ 5 % of top speed at the closest, 24 m reach, the AI attacking from the tow): see section 6. Not kept; it is a speed bonus.

## 4. All karts drive the same (owner decision)

The five karts used to differ in seven handling factors (Road Howler speed 1.04, Ironclad 1.03 with weight 1.08, Static Spark 0.97 …); a human on Road Howler or Ironclad was about 2–2.5 % faster than on the Riff Runner.
**Every factor of every kart is now 1.00** (`speed`, `acceleration`, `grip`, `drift`, `steering`, `weight`, `boost_retention`) in `game/content/racers.json`; `tests/racers.lua` fails if any kart differs from the starter kart again.
A kart is a look and a sound. The AI-performs-like-the-starter-kart guard in `racers/definitions.lua` stays as a safety net. Consequences:

* The Garage still shows the four stat bars; they read 1.00× for every kart (a text under the kart says so: "Every kart handles the same."). Whether they should be replaced is a UI decision that was not made.
* The "a player on a faster kart is not chased" caveat of the first round no longer exists. (The ghost can still be run 2 % faster than the reference, as a very strong player: the field cannot touch it, which is what a
  2 % lead means with a fixed-pace field.)
* `competitive-calibration.md` section 6 (the kart decision) is superseded; the numbers there stay as the record.

## 5. Results (rounds 1 and 2)

*Round 3 changed the field again (pack pace, drifting and the Remix); section 7.3 has the numbers of the shipped build, with the build before round 3 as the baseline. The tables of this section are the state at the end of round 2 against the state before round 1.*

Ghost 1.5 % slower than the reference (a strong, nearly flawless player). Before this work → after, 5 tracks × 2 seeds per difficulty (n = 10 per cell, about ±15 points on a win rate):

| Difficulty | finish (before → after) | wins | podium | someone within 1.5 s behind | within 0.6 s | usable errors / race | places lost / race |
|---|---|---|---|---|---|---|---|
| Warm-Up | P1.0 → P1.8 | 100 % → 90 % | 100 % → 90 % | 11 % → 23 % | 8 % → 17 % | 0.0 → 1.9 | 1.2 → 4.4 |
| Opening Act | P1.0 → P1.4 | 100 % → 80 % | 100 % → 100 % | 20 % → 24 % | 13 % → 16 % | 1.6 → 3.2 | 5.7 → 7.4 |
| Headliner | P1.3 → P3.8 | 90 % → 30 % | 90 % → 70 % | 21 % → 40 % | 14 % → 24 % | 2.0 → 8.7 | 8.1 → 20.3 |
| Encore | P2.0 → P3.5 | 70 % → 50 % | 80 % → 60 % | 27 % → 39 % | 18 % → 21 % | 2.0 → 7.0 | 16.1 → 21.6 |
| Legendary Set | P3.9 → P7.9 | 50 % → 10 % | 60 % → 10 % | 34 % → 40 % | 17 % → 25 % | 1.6 → 6.4 | 21.4 → 28.8 |

The two tiers most players start on got more samples (10 more races each from the seeds 17, 29, 43 and 61, so n = 30 per cell, about ±9 points on a win rate), same player: **Opening Act** (n = 30) wins 100 % → 80 %, podium 100 % → 93 %, finish P1.0 → P1.5, a kart within 1.5 s behind 25 % → 38 % of the race, usable errors 2.5 → 6.2 per race, places lost 7.9 → 12.4. **Headliner** (n = 30) wins 70 % → 33 %, podium 87 % → 63 %, finish P1.9 → P3.8, a kart within 1.5 s behind 31 % → 42 % of the race, usable errors 3.7 → 11.3 per race, places lost 14.5 → 21.7.

A player 3 % behind the reference (a decent player), same format:

| Difficulty | finish (before → after) | wins | podium | someone within 1.5 s behind | within 0.6 s | usable errors / race | places lost / race |
|---|---|---|---|---|---|---|---|
| Warm-Up | P1.0 → P1.3 | 100 % → 90 % | 100 % → 90 % | 18 % → 32 % | 14 % → 25 % | 1.1 → 3.5 | 3.1 → 6.2 |
| Opening Act | P1.1 → P2.3 | 90 % → 50 % | 100 % → 90 % | 28 % → 43 % | 19 % → 32 % | 2.7 → 9.3 | 8.9 → 14.3 |
| Headliner | P2.7 → P5.9 | 70 % → 30 % | 70 % → 40 % | 35 % → 42 % | 25 % → 29 % | 4.2 → 8.6 | 19.3 → 23.1 |
| Encore | P5.8 → P9.2 | 20 % → 10 % | 40 % → 10 % | 45 % → 36 % | 26 % → 23 % | 4.5 → 11.8 | 29.5 → 27.2 |
| Legendary Set | P7.5 → P9.0 | 30 % → 10 % | 30 % → 10 % | 29 % → 36 % | 19 % → 21 % | 3.9 → 8.5 | 27.7 → 28.5 |

A flawless player at the reference pace (no handicap):

| Difficulty | finish (before → after) | wins | podium | someone within 1.5 s behind | within 0.6 s | usable errors / race | places lost / race |
|---|---|---|---|---|---|---|---|
| Warm-Up | P1.0 → P1.0 | 100 % → 100 % | 100 % → 100 % | 10 % → 12 % | 6 % → 9 % | 0.0 → 0.0 | 0.1 → 0.3 |
| Opening Act | P1.0 → P1.0 | 100 % → 100 % | 100 % → 100 % | 12 % → 16 % | 8 % → 13 % | 1.2 → 1.3 | 3.4 → 4.1 |
| Headliner | P1.0 → P1.0 | 100 % → 100 % | 100 % → 100 % | 8 % → 23 % | 6 % → 15 % | 0.0 → 2.7 | 2.6 → 8.8 |
| Encore | P1.1 → P1.9 | 90 % → 60 % | 100 % → 90 % | 18 % → 23 % | 12 % → 13 % | 1.1 → 3.7 | 10.6 → 11.7 |
| Legendary Set | P1.1 → P2.0 | 90 % → 70 % | 100 % → 80 % | 14 % → 25 % | 9 % → 12 % | 1.1 → 2.0 | 9.3 → 14.5 |

What the whole field does (50 races, all difficulties pooled, ghost 1.5 % behind): the winner's margin falls from **26.7 s to 13.6 s**, the gap between first and second from 15.8 to 8.5 s, the three fastest AI karts are 2.7 s per lap behind the ghost instead of 6.1 s, places gained per race rise from 210 to 231 and lead changes from 4.7 to 5.4. Kart contacts per driver-lap 0.151 → 0.173, hard resets 0.06 → 0.06, hazard hits 1.36 → 1.34 per race. At the 3 % player contacts go from 0.143 to 0.193 per driver-lap, resets 0.02 → 0.06. (Wall contacts cannot be read from the analytic races: the harness has no walls; see the native check in section 11.)

**AI against AI** (no ghost, 5 tracks × 4 seeds per difficulty = 20 races per cell), after round 1 (ladder and pressure, sections 3.1–3.3) → with the racecraft of section 3.4 added:

| Difficulty | P1–P2 gap, mean (median) | races ≤ 2 s | P1–P4 gap | passes / race | lead changes / race | cars in a 4-car chain | kart contacts / race |
|---|---|---|---|---|---|---|---|
| Warm-Up | 3.0 (2.9) → 2.5 (1.7) s | 40 → 55 % | 6.6 → 6.1 s | 3.8 → 4.6 | 4.1 → 4.3 | 91 → 91 % | 7.2 → 6.5 |
| Opening Act | 3.4 (2.7) → 4.5 (3.8) s | 45 → 25 % | 8.5 → 10.4 s | 10.1 → 12.3 | 6.0 → 5.9 | 54 → 55 % | 14.9 → 14.3 |
| Headliner | 4.3 (3.0) → 4.9 (4.8) s | 25 → 5 % | 10.4 → 10.9 s | 15.9 → 21.1 | 7.0 → 7.4 | 30 → 36 % | 13.4 → 16.6 |
| Encore | 4.8 (4.0) → 4.7 (4.2) s | 0 → 15 % | 12.6 → 11.6 s | 19.5 → 20.8 | 5.9 → 7.5 | 26 → 24 % | 16.1 → 15.5 |
| Legendary Set | 5.8 (5.6) → 6.7 (6.1) s | 25 → 5 % | 14.2 → 14.6 s | 20.1 → 22.4 | 4.3 → 6.5 | 18 → 20 % | 17.9 → 15.9 |

And what the racecraft decisions did, per race (same races):

| Difficulty | door closed (squeezes) / race | hazard pressure without a grudge / race | hazard hits / race | meaningful+ contacts / race | slips / race (12 drivers) |
|---|---|---|---|---|---|
| Warm-Up | 0.0 → 11.8 | 0.00 → 0.00 | 0.25 → 0.50 | 2.1 → 1.8 | 83 → 83 |
| Opening Act | 0.0 → 21.2 | 0.00 → 0.00 | 1.00 → 1.45 | 4.3 → 4.2 | 106 → 104 |
| Headliner | 0.0 → 30.8 | 0.00 → 0.10 | 1.15 → 1.15 | 4.6 → 4.8 | 98 → 99 |
| Encore | 0.0 → 35.4 | 0.00 → 0.15 | 1.65 → 1.90 | 4.3 → 4.0 | 74 → 73 |
| Legendary Set | 0.0 → 38.0 | 0.00 → 0.40 | 1.20 → 1.35 | 5.0 → 4.3 | 58 → 60 |

## 6. Why a race does not end within 1–2 s, and what would

The owner asked for at most 1–2 s between the winner and the runner-up. **The AI cannot deliver that without catch-up**, and the measurements say why.

* **What the gap is.** Between the AI karts the winner's margin is 3.0–5.8 s on average before the racecraft and 2.5–6.7 s after (the difficulties in order, noise of about ±1 s per cell); between 0 and 45 % of the races end within 2 s before, between 5 and 55 % after. With a person in the field the gap is
  (the pace difference to the best AI) × (race length): one percent is 5–9 s over 7–11 laps. 1–2 s would need the AI within about 0.3 % of the player's pace. Nothing with a fixed pace can be that close to everybody.
* **Where the AI-only gap comes from.** A flawless solo driver (the ghost, alone on the track) laps 67.0–69.5 s on Iron Chorus: ±1 s, 1.4 %, from **how the 12–15 boosts of a lap chain** (pads and drift tiers +6 m/s,
  a Remix +10 m/s for 4.5 s). Twelve such drivers over seven laps are 3–5 s apart at the flag by arithmetic alone, and no amount of AI tuning removes that. Ablations on Headliner (AI only, 20 races each,
  mean gap between first and second; the noise of one cell is about ±1 s): baseline 4.3 s. *Driver traits made equal:* identical skills 5.3 s, plus identical route, jump, boost and risk traits 4.7 s, plus identical consistency and slip traits 3.7 s.
  *Random sources removed, cumulatively:* no slips 5.0 s, plus no line variety and lane wobble 5.4 s, plus drift always taken 4.7 s, plus no boost latency and launch spread 3.7 s. **Equal drivers, no errors and no dice leave the gap at 3.7–5.4 s, with no trend.**
* **A tow does not close it either.** A symmetric slipstream (a kart close behind another gets +1.2 m/s) with the AI attacking from the tow made the racing busier (Headliner, AI only: passes +36 %, lead changes +56 %, position changes +31 %) but
  not tighter: with a ghost 1.5 % behind the reference the share of the race with a kart within 1.5 s behind it went 39 % → 37 % on Headliner (38 % → 47 % on Encore), the winner's margin 8.0 → 8.5 s (both pooled), and it added 39 % more kart contacts.
  It is also a speed bonus. It was removed.
* **What would.** Only a coupling that pulls the field together: *rubber banding* (a kart that is behind drives nearer to its limit, or one that leads lifts) or
  an *adaptive ladder* that sets the AI to the player's pace between races (a menu feature, not a race rule; not built). The owner chose the first: section 7. The numbers above are the state of round 2, before it.

## 7. Pack pace: the 1–2 s finish (round 3)

Section 6 ended with a product decision. The owner took it: **"ja bitte"**, build rubber banding. So one rule of rounds 1 and 2 changed, and only that one: `rubber_band` used to be validated to be exactly 0 (*no catch-up*); it is now the **strength of pack pace, 0 to 1**, and
all five difficulties ship at 1.0. What did not change: **no kart is faster than another, nothing is written to a kart, and no AI value goes beyond what a flawless driver of the same kart does.** With the strength at 0 the previous race comes back bit for bit (section 11).

### 7.1 What it does (`game/core/ai/pace.lua`)

Every AI driver reads, at each of its decisions (about 10 per second), the standings that every kart publishes (gates passed plus the share of the next interval, and whether it has finished; two fields written by `runtime.lua`), turns them into metres of race distance and then into seconds at a nominal 26 m/s, and takes the gap to the **nearest unfinished kart ahead and behind in the running order**.
It does not know which kart is driven by a person (the module is part of the scan test that fails if an AI module looks at the participant type).

* **Chase.** A driver more than 0.4 s behind the kart in front ramps up to a full chase at 1.9 s (on the final lap the two numbers are multiplied by 0.6); the value follows the gap with a one-second lag. A chase of *f* moves the driver *f* of the way to a flawless driver **of the same kart**:
  corner, brake, raw and throttle execution, boost timing and drift execution, line precision (and with it look-ahead, steering gain, caution and braking margin), shortcut and jump competence (the appetite per route is kept), reaction time, the rate of ordinary slips (down by up to 80 %) and the rare overdrive (down to zero).
  Nothing goes beyond that bound. The kart is the same, the brakes are the same, and a Warm-Up driver in a full chase is the *reference driver* of the ghost, not a faster kart.
* **Lift.** Only the kart at the **head of the race** lifts: when the nearest kart behind it is more than 0.4 s away, it lowers its *throttle target* by up to 12 % (full at 1.9 s). The brakes keep their plan, so a lift is a coast and never a brake on a straight. No lift on a route, in a jump approach or in the air, and a lifting driver does not spend its Remix.
* **Inside the free gap (0.4 s) nothing applies:** the fight for the position is the drivers' own, exactly as in section 3.4.

| Key (`ai.json`) | Shipped | Neutral | Meaning |
| --- | ---: | --- | --- |
| `rubber_band` (`difficulties.json`, per row) | 1.0 | 0 | strength of chase and lift, 0..1; 0 switches pack pace off |
| `pace_chase_free` / `pace_chase_range` | 0.4 / 1.5 s | (off with the strength) | gap before a chase starts / gap from there to a full chase |
| `pace_lift_free` / `pace_lift_range` | 0.4 / 1.5 s | | the same for the head of the race |
| `pace_lift_max` | 0.12 | | largest cut of the throttle target |
| `pace_response` | 1.0 s | | lag of both values behind the gap |
| `pace_calm` | 0.8 | | how much of the slip rate and reaction time a full chase removes |
| `pace_final_scale` | 0.6 | 1 | multiplies both gap numbers on the final lap |
| `pace_speed` | 26 m/s | | nominal pace that turns metres into seconds |

### 7.2 Why only the head lifts (a bug found by tracing)

The first version let every kart lift for the kart behind it. Against the ghost, a Warm-Up race then ended 7–10 s apart *although every chaser was chasing at full strength*. A trace of the race (`tests/ai_race.lua` `trace` in a scratch copy) showed the cause: the best chaser had a kart of its own behind it, so it **chased and lifted at the same time**,
and the whole chain was held back from the kart in front, which does not take part in the coupling at all. With the lift restricted to the head of the race, the same five Warm-Up races (seed 731) ended 4.0 / 2.5 / 2.3 / 1.8 / 0.2 s apart instead of 7.1 / 10.0 / 8.5 / 7.4 / 2.3 s.

### 7.3 Results

The ghost 1.5 % behind the reference (a strong, nearly flawless player), 5 tracks × 4 seeds = 20 races per row; before is the tree without pack pace, drift and Remix changes (`r3_base_g15`), after is the data at the end of round 3 (`r3_g15`; round 4 retuned rows afterwards, section 7.6):

| Difficulty | n | winner margin mean / median (s) | races within 2 s / 1 s | 90th percentile | player wins | podium | passes | kart contacts |
|---|---:|---|---|---|---|---|---|---|
| Warm-Up | 20 | 23.8 / 26.4 → **2.0 / 1.8** | 10 / 10 % → **60 / 15 %** | 37.0 → 3.9 s | 85 % → 90 % | 90 % → 90 % | 5.0 → 3.0 | 8.1 → 6.0 |
| Opening Act | 20 | 15.6 / 15.8 → **2.2 / 2.2** | 0 / 0 % → **40 / 30 %** | 30.8 → 5.4 s | 80 % → 75 % | 100 % → 90 % | 11.1 → 8.1 | 12.5 → 10.6 |
| Headliner | 20 | 10.0 / 7.4 → **1.2 / 1.1** | 10 / 5 % → **85 / 50 %** | 22.3 → 2.9 s | 45 % → 30 % | 70 % → 35 % | 18.5 → 18.0 | 17.0 → 24.1 |
| Encore | 20 | 7.9 / 5.3 → **1.2 / 1.0** | 10 / 5 % → **90 / 50 %** | 17.8 → 2.9 s | 40 % → 30 % | 45 % → 40 % | 21.6 → 26.1 | 20.7 → 24.8 |
| Legendary Set | 20 | 5.1 / 3.5 → **1.6 / 1.3** | 10 / 5 % → **75 / 30 %** | 11.1 → 3.4 s | 5 % → 20 % | 35 % → 25 % | 20.6 → 35.2 | 16.0 → 30.9 |

A player 3 % behind the reference (a decent player):

| Difficulty | n | winner margin mean / median (s) | races within 2 s / 1 s | 90th percentile | player wins | podium | passes | kart contacts |
|---|---:|---|---|---|---|---|---|---|
| Warm-Up | 20 | 16.9 / 21.0 → **1.2 / 0.9** | 15 / 10 % → **80 / 55 %** | 34.0 → 2.7 s | 75 % → 75 % | 95 % → 90 % | 5.5 → 4.5 | 7.5 → 8.1 |
| Opening Act | 20 | 9.8 / 8.1 → **1.0 / 0.7** | 25 / 15 % → **90 / 65 %** | 27.0 → 2.2 s | 40 % → 30 % | 70 % → 40 % | 11.5 → 12.3 | 12.8 → 14.5 |
| Headliner | 20 | 6.3 / 4.3 → **1.1 / 1.1** | 20 / 10 % → **90 / 45 %** | 18.7 → 2.5 s | 20 % → 10 % | 30 % → 20 % | 16.8 → 19.4 | 17.1 → 22.5 |
| Encore | 20 | 4.8 / 3.9 → **1.3 / 1.2** | 25 / 10 % → **80 / 40 %** | 11.2 → 2.6 s | 5 % → 10 % | 10 % → 15 % | 21.9 → 27.7 | 20.6 → 26.2 |
| Legendary Set | 20 | 5.7 / 5.2 → **1.1 / 1.0** | 0 / 0 % → **80 / 50 %** | 9.6 → 2.3 s | 5 % → 0 % | 10 % → 0 % | 22.4 → 34.2 | 17.9 → 29.9 |

How it feels to the person at the controls (`ai_feel.py`, same races; "win lead" is the winner's margin when the ghost wins):

| difficulty    | pos        | win        | tail 1.5 s | tail 0.6 s | chances     | places lost  | win lead (s) |
|---------------|------------|------------|------------|------------|-------------|--------------|--------------|
| warm_up       | 1.6 -> 1.6 | 85% -> 90% | 32% -> 39% | 22% -> 21% | 4.5 -> 2.6  | 7.8 -> 6.5   | 27.7 -> 2.2  |
| opening_act   | 1.4 -> 2.1 | 80% -> 75% | 32% -> 52% | 21% -> 23% | 4.8 -> 4.3  | 9.9 -> 9.8   | 18.5 -> 2.6  |
| headliner     | 3.5 -> 5.2 | 45% -> 30% | 40% -> 63% | 24% -> 35% | 10.2 -> 8.7 | 20.1 -> 24.6 | 16.4 -> 1.9  |
| encore        | 4.1 -> 5.6 | 40% -> 30% | 41% -> 58% | 22% -> 29% | 7.3 -> 6.2  | 22.0 -> 27.9 | 10.5 -> 2.0  |
| legendary_set | 6.6 -> 6.3 | 5% -> 20%  | 36% -> 56% | 21% -> 28% | 6.3 -> 4.8  | 24.7 -> 31.1 | 8.0 -> 3.0   |

AI against AI (no ghost, 5 tracks × 4 seeds per row):

| Difficulty | n | winner margin mean / median (s) | within 2 s / 1 s | 90th percentile | P1–P2 gap over the race (s) | passes | lead changes | kart contacts |
|---|---:|---|---|---|---|---|---|---|
| Warm-Up | 20 | 2.5 / 1.7 → **0.6 / 0.6** | 55 / 25 % → **100 / 75 %** | 6.5 → 1.6 s | 2.0 → 0.7 | 4.6 → 4.8 | 4.3 → 7.5 | 6.5 → 8.5 |
| Opening Act | 20 | 4.5 / 3.8 → **0.9 / 0.9** | 25 / 10 % → **95 / 55 %** | 8.9 → 1.8 s | 3.7 → 0.9 | 12.3 → 12.2 | 5.9 → 11.7 | 14.3 → 15.2 |
| Headliner | 20 | 4.9 / 4.8 → **1.0 / 0.8** | 5 / 0 % → **90 / 65 %** | 7.8 → 2.0 s | 3.1 → 1.1 | 21.1 → 21.2 | 7.4 → 13.9 | 16.6 → 25.0 |
| Encore | 20 | 4.7 / 4.2 → **1.0 / 0.9** | 15 / 0 % → **90 / 55 %** | 10.0 → 2.6 s | 3.4 → 1.3 | 20.8 → 29.3 | 7.5 → 13.7 | 15.5 → 25.1 |
| Legendary Set | 20 | 6.7 / 6.1 → **1.1 / 1.1** | 5 / 5 % → **85 / 50 %** | 11.6 → 2.1 s | 4.9 → 1.2 | 22.4 → 37.1 | 6.5 → 17.8 | 15.9 → 31.1 |

* **The finish.** The winner's margin goes from 5–24 s to **1.2–2.2 s on average** with a player 1.5 % behind the reference and to 1.0–1.3 s with a player 3 % behind; between AI karts it is 0.6–1.1 s. **40–60 % of the Warm-Up and Opening Act races and 75–90 % of the rest end within 2 s** (80–90 % with the 3 % player).
  The mean is inside the owner's 1–2 s; the tail is not: with the 1.5 % player the 90th percentile is 2.9–5.4 s, with the 3 % player 2.2–2.7 s (section 10).
* **The ladder is kept.** The player's win rate hardly moved (1.5 %: 85 → 90, 80 → 75, 45 → 30, 40 → 30, 5 → 20 %; 3 %: 75 → 75, 40 → 30, 20 → 10, 5 → 10, 5 → 0 %, n = 20, about ±20 points). Pack pace decides *how close*, the difficulty still decides *who wins*.
  Legendary at a 1.5 % player went from 5 to 20 %: a leader that lifts for a person behind it gives that person a chance. Round 4 took that back (section 7.6: 5 %).
* **More racing.** Lead changes between AI karts roughly double (4.3 → 7.5, 5.9 → 11.7, 7.4 → 13.9, 7.5 → 13.7, 6.5 → 17.8), passes on Encore and Legendary rise by 41 % and 66 % (the other rows are unchanged), and a kart is within 1.5 s behind the ghost for 39 / 52 / 63 / 58 / 56 % of the race instead of 32 / 32 / 40 / 41 / 36 %.
* **The cost.** Kart contacts: with a tight pack there are more of them (AI only 6.5 / 14.3 / 16.6 / 15.5 / 15.9 → 8.5 / 15.2 / 25.0 / 25.1 / 31.1 per race). Most of it is pack pace (alone, the contacts are 9.9 / 16.0 / 24.8 / 24.0 / 25.9), the rest is drifting and boosting closer to each other (section 8). Native numbers: section 11.

### 7.4 What was measured on the way

* **The chaser is bound by the reference, not by the coupling.** With the chase held at its maximum for every kart behind the ghost, the three fastest AI karts were 0.5 / 1.7 / 1.0 % *faster* than a ghost 1.5 % behind the reference on Warm-Up, Opening Act and Headliner: they reach the reference and a little more, no more. So a gap that opens in the first lap closes by at most about 2 s per lap,
  and a three-lap Warm-Up cannot take back 5 s. The big margins that remain (Cathedral of Ash, Opening Act seed 1907: 7.5 s after the first lap, 6.5 s at the flag) are exactly that. A player who is *faster than the reference* is not caught; a slower one is passed.
* **Where the Warm-Up deficit sat.** The three fastest Warm-Up AI karts lap 13.0 % slower than a ghost 1.5 % behind the reference without pack pace. With the chase on the driving-execution traits alone they were still 6.4 % slower; the drift and Remix changes of section 8 brought that to 5.4 %,
  the line precision (look-ahead, steering gain) to 3.4 %, the shortcut and jump competence to 2.4 % and the head-only lift of section 7.2 to +0.1 %, level with the ghost.
* **Zone sizes.** Free gap 0.5 s / range 2.0 s against 0.4 s / 1.5 s with a faster lag, and a final-lap factor 0.6: all inside the noise of 10 races per cell (mean margins 1.0–2.4 s); the shipped values are the tightest of them because a tighter zone cost nothing.
* **Measured and not kept:** a chase for a driver who is stuck behind the same kart for long (the impatience of section 3.4 as a chase): passes on Warm-Up 4.5 → 5.0, a chain of four or more cars 87 → 82 %, but kart contacts 8.0 → 11.0 and 15.3 → 21.1 on Warm-Up and Opening Act. Not worth it.

### 7.5 Is it fair?

* The same module runs for every AI kart; the kart of the person at the controls is not touched, and the AI cannot tell which kart it is. The leader lifts for whoever is behind it, a person or an AI.
* Nothing a kart *can do* is changed: the maximum speed, acceleration, grip, boost strength and brakes are those of the starter kart for everyone (section 4). A test (`tests/race_polish.lua`) fails if `pace.lua` writes a kart field or mentions a top speed, a multiplier or a participant type, and if any other AI module reads the strength.
* What the person at the controls *will* notice: a rival that comes back after a mistake, and a leader that eases off when it is far ahead. That is what the owner asked for; it is also what the project had ruled out until this round, so it is written here in so many words.

### 7.6 Retuning the rows (round 4)

The owner's answers to the round-3 report (later on 20 October): contacts on the upper rows are fine, **Warm-Up may get livelier too**; **Legendary should be harder** (it is the hardest difficulty); shortcuts and jumps should be used more on every difficulty (section 8.1). Three row changes follow from that, all in `difficulties.json`:

* **Legendary: the leader lifts half as much, and the driving is one notch better.** `pace_lift` is a new per-row value (0..1, validated) that scales `pace_lift_max`: 1.0 on Warm-Up … Encore, **0.5 on Legendary Set**. The four execution values (`corner_execution`, `braking_execution`, `line_accuracy`, `drift_execution`)
  move 60 % of the way to 1.0 instead of 46 % (0.919 → 0.94, 0.919 → 0.94, 0.903 → 0.928, 0.914 → 0.936). Measured against the ghost on Legendary, 8 seeds × 5 tracks = 40 races per cell (ghost 1.5 % behind the reference / 3 % behind):

  | Legendary Set variant | player wins, 1.5 % behind | finish | winner margin (within 2 s) | player wins, 3 % behind | finish | winner margin (within 2 s) |
  |---|---|---|---|---|---|---|
  | round 3 build (lift 1.0, execution as before) | 15 % | P7.5 | 1.4 s (65 %) | 2 % | P9.9 | 1.2 s (85 %) |
  | no lift (`pace_lift` 0) | 5 % | P7.7 | 2.5 s (38 %) | 2 % | P9.9 | 2.6 s (42 %) |
  | half lift (0.5) | 12 % | P7.0 | 1.7 s (65 %) | 2 % | P9.7 | 1.5 s (72 %) |
  | **half lift and one notch better driving (shipped)** | 5 % | P7.8 | 1.8 s (65 %) | 0 % | P10.7 | 1.7 s (55 %) |

  The first row is the round-3 build (with the new route-entry check of section 8.1, so that only the Legendary change differs). Without any lift (`pace_lift` 0) the player wins 5 % but the winner's margin doubles to 2.5 s and only 38 % of the races end within 2 s: the lift is what keeps the finish close, so half of it and a better driver is the compromise.
* **Headliner: one half notch to take back what the new competence values gave away.** With the shortcut, jump and risk values of section 8.1 a player 1.5 % behind the reference won Headliner 42 % of the time instead of 30 % (3 %: 28 % instead of 12 %, 40 races per cell); the four execution values at `t` = 0.46 instead of 0.38
  (0.839 → 0.86, 0.839 → 0.86, 0.802 → 0.827, 0.746 → 0.779) bring it back to 30 % and 10 %.
* **Warm-Up: bolder.** `ai_aggression_modifier` 0.54 → 0.75 and `risk_tolerance` 0.28 → 0.5 (the second also feeds the shortcut and jump decisions). AI against AI on Warm-Up: passes 4.8 → 6.7 per race, kart contacts 8.5 → 11.8; the chain of four cars stays at 86–90 % (equal pace, the same cause as in section 10).

The player's win rates after all of it (ghost 1.5 % / 3 % behind the reference; 40 races per cell on Opening Act, Headliner and Encore and for Legendary now, 20 on Warm-Up and for Legendary in round 3; round 3 → now):

| Difficulty | player wins, 1.5 % behind (round 3 → now) | winner margin | player wins, 3 % behind | winner margin | kart contacts (1.5 %) | passes (1.5 %) |
|---|---|---|---|---|---|---|
| Warm-Up (n = 20) | 90 % → **95 %** | 2.0 → 2.1 s | 75 % → **70 %** | 1.2 → 1.3 s | 6.0 → 8.0 | 3.0 → 4.3 |
| Opening Act (n = 40) | 72 % → **58 %** | 2.1 → 1.7 s | 28 % → **32 %** | 1.1 → 1.1 s | 12.1 → 15.1 | 8.9 → 10.6 |
| Headliner (n = 40) | 30 % → **30 %** | 1.3 → 1.4 s | 12 % → **10 %** | 1.0 → 1.1 s | 23.4 → 21.7 | 19.1 → 20.9 |
| Encore (n = 40) | 25 % → **28 %** | 1.2 → 1.4 s | 10 % → **10 %** | 1.4 → 1.0 s | 23.6 → 30.0 | 26.8 → 28.3 |
| Legendary Set (n = 40) | 20 % → **5 %** | 1.6 → 1.8 s | 0 % → **0 %** | 1.1 → 1.7 s | 30.9 → 32.6 | 35.2 → 31.3 |

## 8. Drifting and the Remix (round 3)

The owner's second request: *the AI opponents hardly drift and hardly use the charged boost.* They are right. The reference driver drifts 6.1–6.9 times per lap (each drift that ends in a boost) and spends 2.4–2.6 Remix per lap on every difficulty; the AI did this:

AI against AI (no ghost, 20 races per row): before → the drift and Remix changes alone → shipped (with pack pace):

| Difficulty | drift boosts per lap and AI kart | Remix per lap and AI kart | mean speed of the AI karts (m/s) |
|---|---|---|---|
| Warm-Up | 0.8 → 3.2 → **2.6** | 0.61 → 1.14 → **1.17** | 24.10 → 24.36 → 24.59 |
| Opening Act | 2.5 → 4.9 → **5.0** | 1.31 → 1.86 → **1.91** | 25.08 → 25.42 → 25.65 |
| Headliner | 3.8 → 6.1 → **5.6** | 1.75 → 2.25 → **2.09** | 25.68 → 26.03 → 26.06 |
| Encore | 5.0 → 6.7 → **6.3** | 2.13 → 2.48 → **2.32** | 26.16 → 26.42 → 26.38 |
| Legendary Set | 5.6 → 7.0 → **6.6** | 2.31 → 2.61 → **2.40** | 26.36 → 26.61 → 26.49 |

The reason is the same on both: the Remix charge comes from drifts (and pads), so a driver who rarely drifts rarely has a Remix to spend. A funnel counter in a scratch copy of the driver (which condition stops it first, per 60 Hz step; AI only, three tracks × two seeds) showed:

| Difficulty | A bend where a drift is possible, first blocker | A charged Remix, first blocker |
| --- | --- | --- |
| Warm-Up | the driver did not take this bend sideways 63 %, following another kart 11 %, bend outside the band 8 %, late commit 5 %, **drifting 3 %** | another kart within 42 m ahead 40 %, heading error above 0.2 rad 25 %, boost timing below 0.4 15 %, bend too sharp 9 %, wait 5 %; a charged Remix waited **18 s per use** (the "timing" 15 % is one driver, see `boost_gate`) |
| Opening Act | no take 48 %, drifting 12 %, following 9 % | heading error 37 %, bend 26 %, kart ahead 21 % |
| Headliner | no take 37 %, drifting 19 %, route 9 %, overtaking 9 % | heading error 38 %, bend 26 %, kart ahead 18 % |
| Legendary Set | **drifting 30 %**, no take 24 %, route 14 % | heading error 38 %, bend 36 %, route 14 % |

Five decisions changed, each in `ai.json` with a neutral value that gives back the old behaviour:

| Key | Shipped | Neutral | Effect |
| --- | ---: | ---: | --- |
| `drift_take_floor` | 0.85 | 0 | chance that a driver takes a drift bend sideways is `floor + (1 − floor) · drift execution`: every driver takes most bends, the skill adds the rest (Warm-Up: 39 % → 91 %) |
| `drift_follow_gap` | 10 m | 120 | a follower more than 10 m behind the kart in front may drift too (it was only free-running drivers before) |
| `boost_gate` | 0.1 | 0.4 | the boost timing a driver needs before it fires a Remix at all (one of the twelve Warm-Up drivers sat exactly on the old gate of 0.4 and never fired a Remix: the 15 % "timing" blocker of the funnel) |
| `boost_follow_gap` | 12 m | 120 | a charged Remix may be spent with a kart more than 12 m ahead (the follow speed still stops a rear-end) |
| `boost_latency` | 2 s | 5 | the longest wait of a slow driver before it spends a Remix (a sharp driver has none) |

Next to the ghost (where the chasing AI karts are at their best) the AI drifts 5.1 / 5.9 / 5.9 / 6.4 / 6.7 times a lap and spends 1.9 / 2.3 / 2.2 / 2.4 / 2.5 Remix, against the ghost's 6.9 / 7.2 / 6.2 / 6.8 / 7.1 and 2.7 / 2.7 / 2.4 / 2.6 / 2.6.
A charged Remix on Warm-Up now waits 5 s per use instead of 18 s (Headliner was at 3 s already). **Warm-Up in a pack is still the lowest at 2.6 drifts a lap**: a dense pack holds a follower in its following state (18 % of the drift bends) or has four karts within 42 m (12 %).
The drift and Remix changes alone add little speed (mean AI speed +0.26 / +0.34 / +0.35 / +0.26 / +0.25 m/s, about 1 %), fewer passes on the three easiest rows when they stand alone (Warm-Up 4.6 → 3.5, Opening Act 12.3 → 10.2, Headliner 21.1 → 17.1: karts that all drift and boost more are closer in pace) and almost no more kart contacts (6.5 / 14.3 / 16.6 / 15.5 / 15.9 → 6.2 / 14.7 / 17.4 / 18.1 / 17.3).
Together with pack pace the passes are back (4.8 / 12.2 / 21.2 / 29.3 / 37.1). The ladder was not changed to compensate for the speed: the player's win rates held (section 7.3).
### 8.1 Shortcuts and jumps (round 4)

The owner: the AI should use shortcuts and jumps more, on every difficulty; it makes the race more varied. Until now they were tied to the difficulty on purpose, and two design tests pinned that ("Warm-Up still favours the main road", "Warm-Up rarely attempts the bold line").
The reference driver takes 1.6–1.9 shortcuts and 0.9–1.1 jumps per lap on every difficulty; the AI (AI-only races, per kart and lap) took:

| Difficulty | reference driver (shortcuts / jumps per lap) | AI before round 3 | after round 3 | now |
|---|---|---|---|---|
| Warm-Up | 1.85 / 0.87 | 0.47 / 0.12 | 0.69 / 0.24 | **1.08 / 0.40** |
| Opening Act | 1.59 / 0.86 | 0.98 / 0.34 | 1.12 / 0.47 | **1.31 / 0.56** |
| Headliner | 1.66 / 0.86 | 1.18 / 0.51 | 1.17 / 0.55 | **1.34 / 0.69** |
| Encore | 1.66 / 0.99 | 1.38 / 0.70 | 1.27 / 0.69 | **1.37 / 0.73** |
| Legendary Set | 1.65 / 1.14 | 1.47 / 0.78 | 1.33 / 0.73 | **1.50 / 0.81** |

**What held the Warm-Up AI back** (a funnel counter in a scratch copy of `ai/special.lua`, AI only, five tracks, seed 731, per kart and lap): 2.2 shortcut chances; the driver *decided* to take 1.35 of them (the rest failed the competence roll: Warm-Up's shortcut competence 0.2 gave an ability of 0.55); of those it entered 0.63. The others were turned away at the entry by another kart in the lane (0.32),
by a misjudged launch (0.06) or lost on the way. On Headliner the same funnel says: decided 2.16 of 2.2, entered 1.17 (traffic turned away 0.31; Legendary entered 1.31). So two things were in the way: the competence roll, and a dense pack that fills the entry lane.

Changes (all data; neutral values in brackets):

| Value | Warm-Up | Opening Act | Headliner | Encore | Legendary Set |
|---|---:|---:|---:|---:|---:|
| `shortcut_competence` | 0.2 → **0.55** | 0.503 → **0.7** | 0.733 → **0.82** | 0.839 → **0.9** | 0.968 |
| `jump_competence` | 0.32 → **0.7** | 0.531 → **0.78** | 0.63 → **0.85** | 0.888 → **0.92** | 0.984 |
| `risk_tolerance` | 0.28 → **0.5** | 0.473 → **0.6** | 0.676 → **0.72** | 0.826 | 0.923 |

and in `ai.json` `route_entry_ahead` 20 → **8** m and `route_entry_behind` 5 → **0** m (the entry check ignores a kart that is behind and a kart more than 8 m ahead: the route mouth is wide, a kart behind does not stop the entry and one far ahead has left it; the pack is no longer a wall).
The rows still rise strictly with the difficulty (a test checks that), and the competence is high enough on Warm-Up that the decision is taken nearly always on a clear road; what still sets the rows apart is the misjudged launch (0.5 × (1 − jump competence): 15 % on Warm-Up, 1 % on Legendary), the entry speed of a slower driver and the traffic at the entry.

The two pinned tests were rewritten for the new intent (`tests/race_polish.lua`): Warm-Up takes a clear safe shortcut and attempts the bold line (≥ 0.8), competence never lowers the odds, the competence rows rise with the difficulty and Warm-Up is competent enough (≥ 0.5) for both, a risk-taker takes the bold line at least as often as a careful driver (more often on Warm-Up).
Not changed: the bold *ramp variant* (`jump skill × risk × 0.45`, `ai/special.lua`); on Warm-Up it is taken in about 15 % of the approaches (Legendary about 40 %).


## 9. Knobs

* **The ladder** (`difficulties.json`): the shipped values are `old + t·(1 − old)` with `t` as in section 3.1. To ease or harden a difficulty, move `t` of that row and rewrite the seven values; the previous calibration
  found that one notch of 0.03 on Legendary's four execution values moved a 1.4 % player from P6.8 / 20 % wins to P4.5 / 30 % (not re-measured for this ladder). `./tools/assets data` regenerates the Lua; `./tools/validate` fails if it is stale.
* **How much the kart ahead slips under pressure** (`ai.json` `pressure_*`) and **how long a fight lasts** (`pass_cooldown`, `defend_cooldown`).
* **The racecraft** (section 3.4): `impatience_gain`, `weave`, `squeeze` and `attack_boost_*` in `ai.json`, `contest` per difficulty in `rivalry.json`. Set to their neutral values they give back the previous race exactly.
  If the door-closing feels like bullying on the easy tiers, lower `squeeze_per_race` or set `squeeze` to 0 there first.
* **Pack pace** (section 7): `rubber_band` per difficulty in `difficulties.json` (0 switches it off, 1.0 shipped) and `pace_*` in `ai.json`. A leader that lifts too much or too visibly: `pace_lift_max` (0.12; 0 = the leader never lifts). A looser finish: raise `pace_chase_free` and `pace_lift_free` (the gap, in seconds,
  at which nothing applies yet). `tests/ai_race.lua` takes `rb=X` to try a strength on every row without editing the data.
* **Drifting and the Remix** (section 8): `drift_take_floor`, `drift_follow_gap`, `boost_gate`, `boost_follow_gap`, `boost_latency` in `ai.json` (neutral 0 / 120 / 0.4 / 120 / 5). Raising `drift_take_floor` to 1 makes every driver take every bend sideways.
* **How close it follows**: `following_distance` per row, `ai_aggression_modifier`. **How many slips**: `mistakes_per_minute` per row.
* Legendary is hard now (round 4): 5 % wins for a player 1.5 % behind the reference, 0 % at 3 % behind. To ease or harden it: `pace_lift` of that row (0.5; 0 = the leader never lifts for the player, which doubles the winner's margin) and the four execution values (section 7.6).
* **Shortcuts, jumps, boldness** (section 8.1): `shortcut_competence`, `jump_competence`, `risk_tolerance` per row, `route_entry_ahead` / `route_entry_behind` (m) in `ai.json`. `tests/ai_race.lua` takes `diff:LEVEL.KEY=VALUE` to try a row value without regenerating the data.

## 10. Limits

* The ghost is a tidy reference, not a person. A real player loses time in places the ghost does not, which makes the AI relatively *more* of a threat than these tables show; but nobody has measured that.
* n = 10 per cell (n = 20–30 where stated): read a win rate to about ±15 points (±9 with 30 races), and trust the direction more than any single cell.
* The effects of section 3.4 are moderate in the AI-only races (passes +7 to +33 %, lead changes up on Encore and Legendary, door-closing 12–38 times a race, hazard pressure 0–0.4 a race). Against the ghost they are large (Headliner wins 57 % → 33 % at 1.5 % behind): **a tidy player who sits in the pack is now fought harder than a player who is alone in front.**
  The pass completion rate stayed near 8 %, because a pass between karts of equal pace needs a speed difference and only boosts supply one.
* Hazard pressure without a grudge is rare (none on Warm-Up and Opening Act, 0.1–0.4 per race above): the funnel is narrow by design (the rival must be on the closing side of a hazard that will be live when the pair arrives, with room left for the holder), and the AI leaves a hazard's closing side early.
* **The tail of the finish.** The mean margin is inside 1–2 s, but with a player 1.5 % behind the reference (shipped rows, section 7.6) 6 in 10 Warm-Up races, 4 in 10 Opening Act races and 25–35 % of the other rows end further apart than 2 s (90th percentile 3.0–3.7 s). The gap opens in the first lap (a clean start in a gap in the pack, a shortcut taken at once) and a chasing kart can win back only
  about 2 s a lap, because a full chase is a flawless driver and nothing more (section 7.4). A three-lap Warm-Up has no time for it. The number to ask for in the next round is not a smaller mean but a shorter tail, and that costs either more pace than a flawless driver has or a less tidy first lap.
* **A player faster than the reference is not caught, a slower one is passed**, as before; pack pace only decides how close the finish is for the player in between. The reference itself is a model (section 10, first bullet).
* **A tight pack is also a line of cars.** The share of gates with four or more karts within 0.8 s rose with the coupling on the three upper rows (Headliner 36 → 47 %, Encore 24 → 35 %, Legendary 20 → 31 %) and stayed at 86–91 % on Warm-Up. It is racing when they swap places (lead changes between AI karts doubled) and a train when they do not; this is for the playtest.
* **More contacts.** AI-only kart contacts per race 6.5 / 14.3 / 16.6 / 15.5 / 15.9 → 8.5 / 15.2 / 25.0 / 25.1 / 31.1; the native check is in section 11. If it is too rough, `squeeze_per_race` and `impatience_gain` (section 9) are the first knobs, `pace_lift_max` and the free gaps the second.
* **Warm-Up is easy by design and stays so**: a player 1.5 % behind the reference wins 95 % of Warm-Up, 70 % at 3 % behind; the AI there is closer and bolder than before, not faster. Jumps on Warm-Up are 0.4 a lap against the reference's 0.9: a slower driver reaches the entry speed less often, and 15 % of its launches are misjudged.
* Dry roads only. Wet and snow were not measured with the new decisions (pack pace changes only execution traits and the throttle target, which the weather response scales separately, but the combination has not been run).
* The analytic harness has no walls and no Bullet bodies; the native check (section 11) is the first look at walls.

## 11. Verification

* **Tests.** `./tools/validate` passes on the final tree (`VALIDATION PASS`, 237 Python tests; one graphics test, `test_software_rescues_once_then_warns_nonfatally`, failed once in the full run and passed three times alone and in a full rerun of the Python suite: it does not touch the AI): AI Calibration **391** assertions (130 more than before round 3: pack pace metres, sensing, chase, lift and the flawless-driver bound; the drift and Remix decisions through the driver), Race Polish **233** (the old
  "no catch-up" block became "pack pace writes no kart field, only `quality.lua` reads the data row"; the Warm-Up route assertions were rewritten, section 8.1), Competitive AI 160, Racers (the kart-parity contract), Rivalry 139, Revenge 541, Weather AI 229, Weather Dry Identity 204; the generated `ai.lua` and `difficulties.lua` match their JSON. `./tools/defold build` and `./tools/defold smoke` pass
  (five drivers, Bullet ground and ramp queries, three valid laps). A first validation run stopped on a nil comparison in `driver.lua` (a test sets `ai.front` by hand without its distance); the comparison got a nil-safe default, which changes no race.
* **Neutral = previous.** With `rubber_band` 0 and the five drift and Remix keys at their neutral values (section 8) the `AIRACE` result line of five full races (Iron Chorus Headliner 731; Razorline Riot Warm-Up 1907 and Machine Reign Opening Act 29, both with the ghost; Cathedral of Ash Legendary Set 17; Frostfire Run Encore 731)
  is identical to the tree before round 3's (ignoring the new `chased` and `lifted` telemetry); with the shipped values it differs. Round 4 repeated it with the pre-round-3 row values restored (`diff:` overrides), `pace_lift` 1 and `route_entry_ahead/behind` 20/5: the same five races are identical again. The same check for round 2's racecraft keys used three races (section 3.4).
* **Analytic races.** Round 3: 1,040 recorded races (the 20-race rows of section 7.3 for the build before and after, three kinds of field; pack pace alone and the drift and Remix changes alone; 60-race rows with the door-closing off, capped at 3, impatience off and a lift of 6 %), plus about 1,000 races in parameter sweeps, funnels and traces. Round 4: about 950 recorded races (the Legendary variants with 40 per cell, the new rows at three kinds of field, the extra seeds that separate a real shift from noise, the Headliner notch) and about 400 in quick sweeps and funnels. Rounds 1 and 2: about 900.
* **Native races** (real engine, real Bullet): `./tools/defold build --output build/qa-r4`, then `race_polish.py` under Xvfb with the debug engine, all five tracks × all five difficulties at the full race distance (3 / 5 / 7 / 9 / 11 laps), twelve racers, seed 731.
  **25 of 25 races finished with twelve racers, zero script errors, zero hard resets, 12 recoveries (the same number as in round 3; 8 of them in one Razorline Riot Encore race in which two karts wedged against the first stone ramp in lap 1, a start-pack crowd that round 3 already had and round 4 did not cause).**
  Per race, **before the rivalry pass → end of round 2 → end of round 3 → now (round 4)** (the wall column is recomputed from the per-driver telemetry for all four states; the first version of this table counted it differently):

  | Difficulty (laps) | kart contacts | hard impacts | wall contacts | passes | slips (12 drivers) | recoveries | winner margin, mean (largest) |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | Warm-Up (3) | 2.8 → 9.8 → 6.8 → **16.2** | 1.2 → 3.4 → 1.8 → **9.6** | 0.2 → 1.0 → 0.6 → **0.6** | 0.4 → 5.2 → 5.2 → **5.0** | 66 → 78 → 69 → **67** | 0.0 → 0.2 → 0.0 → **0.4** | 1.2 (1.9) → 3.4 (8.1) → 0.6 (1.2) → **0.8 (1.5)** |
  | Opening Act (5) | 8.0 → 14.8 → 20.0 → **17.8** | 3.8 → 7.6 → 10.4 → **9.4** | 0.2 → 2.4 → 1.2 → **1.0** | 6.8 → 12.0 → 16.0 → **14.0** | 64 → 93 → 72 → **76** | 0.0 → 0.4 → 0.0 → **0.0** | 2.7 (6.1) → 3.0 (5.8) → 0.8 (1.3) → **1.3 (4.2)** |
  | Headliner (7) | 19.2 → 22.6 → 23.6 → **24.4** | 10.4 → 9.6 → 15.2 → **12.8** | 3.6 → 3.2 → 2.8 → **1.4** | 22.6 → 20.6 → 22.0 → **28.6** | 59 → 102 → 73 → **79** | 0.4 → 0.2 → 0.0 → **0.0** | 2.8 (8.4) → 3.6 (6.2) → 0.7 (1.5) → **1.7 (3.2)** |
  | Encore (9) | 19.0 → 22.2 → 33.2 → **38.4** | 9.0 → 9.8 → 16.0 → **17.6** | 3.4 → 3.4 → 5.2 → **5.4** | 17.6 → 17.4 → 27.4 → **27.0** | 38 → 71 → 48 → **51** | 1.0 → 0.8 → 2.0 → **2.0** | 4.1 (8.5) → 4.4 (11.7) → 1.9 (2.3) → **0.8 (2.1)** |
  | Legendary Set (11) | 23.4 → 18.8 → 39.8 → **30.8** | 14.0 → 8.2 → 19.0 → **18.4** | 3.8 → 3.4 → 4.6 → **2.0** | 21.4 → 26.0 → 40.0 → **38.6** | 34 → 60 → 50 → **45** | 0.4 → 0.2 → 0.4 → **0.0** | 3.4 (5.7) → 4.3 (6.3) → 1.3 (3.3) → **2.5 (2.9)** |

  The honest reading (now against the end of round 3): **the finish holds.** The AI-only winner margin is 0.8 / 1.3 / 1.7 / 0.8 / 2.5 s on average (largest 4.2 s; 17 of the 25 races end within 2 s and 12 within 1 s, against 21 and 14 in round 3). Legendary is the widest, 2.5 s, because its leader now lifts half as much; against a person behind it the margin is shorter (section 7.6).
  **Warm-Up got rough, as asked:** kart contacts 6.8 → 16.2 and hard impacts 1.8 → 9.6 per race (aggression 0.75, risk 0.5, and more shortcut and jump attempts in the same pack); wall contacts did not move (0.6). The others: Opening Act 20.0 → 17.8, Headliner 23.6 → 24.4, Encore 33.2 → 38.4, Legendary Set 39.8 → 30.8 (wall contacts 4.6 → 2.0).
  **Shortcuts and jumps per kart and lap, native** (round 3 → now): Warm-Up 0.67 → 1.02 and 0.26 → 0.41, Opening Act 1.06 → 1.31 and 0.43 → 0.62, Headliner 1.19 → 1.33 and 0.56 → 0.69, Encore 1.28 → 1.43 and 0.73 → 0.80, Legendary Set 1.25 → 1.46 and 0.73 → 0.84. Stone-ramp body hits over the 25 races: 10 → 6 → 10 → 9 (round 2 was the low), of which 3 above 12 m/s (3, 3, 5, 3).
  Nine different drivers won (Sage Chen 8 of 25 on this one seed; in the analytic AI-only races no driver wins more than 16 %). All of it is AI against AI: nobody was at the controls.
* **What lowers the contacts, and what does not** (AI only, 20 races per row, Headliner / Encore / Legendary Set; shipped 25.0 / 25.1 / 31.1): closing the door switched off 24.6 / 23.9 / 30.4, capped at 3 a race 22.1 / 24.8 / 30.6, impatience off 25.4 / 25.1 / 31.4 (no change); `pace_lift_max` 0.06 instead of 0.12: 24.2 / 20.7 / 23.5, but passes 21.2 / 29.3 / 37.1 → 18.8 / 24.2 / 29.0 and lead changes 13.9 / 13.7 / 17.8 → 12.1 / 10.8 / 13.7.
  The contacts follow the fighting; the racecraft knobs of section 3.4 are not what drives them.

## 12. Daniel's playtest checklist

1. Headliner, a track you know: is a kart in your mirror for most of the race? Does a fight start in the first lap and last more than one corner?
2. Get on the bumper of a kart: does it slip within a few seconds, and is the slip something you can pass through (hesitation, wide line), not a crash?
3. Watch the karts around you in a bend: does one close the door on another? Does it look like racing, or like bullying? (If bullying: section 9.)
4. Are the AI karts still driving in a line one behind the other at some point? Where?
5. Legendary: too hard now? Encore: is it a fight for the lead?
6. The same race on every kart: does anything feel different? (It should not.)
7. Does the finish feel close enough? The mean is 1–2 s, but one race in five or ten is further apart (section 10); if that is too often, the first lap is the cause (the gap opens there), not the coupling.
8. Does the leader ease off in a way that looks odd (it coasts, it does not brake)? Does a kart that has dropped back come back at you too fast? (`pace_lift_max`, section 9.)
9. Do the AI karts drift and fire the Remix often enough to look like racers, on Warm-Up too? Too much? (`drift_take_floor`, `boost_gate`, section 9.)
10. Warm-Up: lively enough now (fights, shortcuts, jumps), or too rough for the level? (`ai_aggression_modifier` and `risk_tolerance` of that row, section 7.6.) Legendary: hard enough?

## 13. Reproducing

```bash
# the matrix (ghost = player stand-in; ghost_scale 0.985 = 1.5 % slower, 0.97 = 3 %); without "ghost" the AI races alone
python3 tools/validation/ai_matrix.py run --tag after_h14 --tracks all --difficulties all --seeds 731,1907 --options ghost,ghost_scale=0.985 --workers 12
python3 tools/validation/ai_matrix.py run --tag after_ai --tracks all --difficulties all --seeds 731,1907,17,29 --workers 12
# the race as the person at the controls would feel it
python3 tools/validation/ai_feel.py before_h14 after_h14            # tables; --by-track; --compare
python3 tools/validation/ai_matrix.py compare before_h14 after_h14  # pace, margins, contacts, resets, hazards
# the mechanism tests
python3 tools/validation/run_luajit.py tests/ai_calibration.lua      # pressure, impatience, shading, door-closing, hazard pressure
python3 tools/validation/run_luajit.py tests/competitive_ai.lua      # the Remix in the attack
python3 tools/validation/run_luajit.py tests/ai_calibration.lua      # also pack pace: metres, sensing, chase, lift, the bound at a flawless driver
python3 tools/validation/run_luajit.py tests/race_polish.lua         # pack pace writes no kart field, only quality.lua reads the data row
# round 3: the same matrix with the strength switched off (rb=0) or on a row (rb=0.5), and the trace of who chases whom needs a scratch copy of tests/ai_race.lua
python3 tools/validation/ai_matrix.py run --tag off_h14 --tracks all --difficulties all --seeds 731,1907 --options ghost,ghost_scale=0.985,rb=0 --workers 12
```

`tests/ai_race.lua` gained the `ghost_feel` telemetry (tail shares, usable errors, places lost and gained) that `ai_feel.py` reads, a `squeezes` counter, the `chased` and `lifted` counters of pack pace (seconds weighted by the chase and the lift) and the option `rb=X` (strength on every row); none of them changes a race.
