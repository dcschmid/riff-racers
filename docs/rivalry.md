# Dynamic rivalry and revenge (18 October 2026)

> Slot 2 was Kira Pulse when this was measured. Daniel Stormforge took over the slot on 2026-12-30 with the same driving profile ([forma-racers.md](forma-racers.md)).

Racers remember what other racers did to them **inside the current race** and, when the situation allows, race the offender a little differently. It is a
bias on decisions the AI already takes — when to attack, how firmly to defend, how long to stay alongside — never a new way of moving a kart. It applies
between every pair of racers: AI against AI exactly as AI against the person at the controls. Nothing carries over to the next race.

This document is the design and the rules. The measurements are in [section 13](#13-measured-behaviour); what has *not* been measured (a human playing
against it) is in [section 15](#15-limits-and-open-decisions) and the playtest list in [section 16](#16-daniels-playtest-checklist).

## 1. Scope

* Defold 1.14.0 stays locked; `game.project`, track data, meshes and every kart statistic are untouched. The Automation Bridge (opt-in overlay, [automation-bridge.md](automation-bridge.md)) gained one read-only state.
* Racing AI, personality, rivalry, fairness and tooling only. No pit stops, Kart Condition, damage, fuel or tyres were added; none exist in this checkout.
* The AI still has **no physical advantage of any kind** and **no catch-up**: the rivalry code never writes a kart field (a test scans for it, section 12). **Update, 20 October 2026:** the rule changed on the owner's decision; `rubber_band` is now the strength (0..1, shipped 1.0) of a bounded pack pace that never goes beyond a flawless driver and writes no kart field ([ai-pressure.md](ai-pressure.md) section 7).
* A race without any incident is **bit-identical** to the race before this work: with the rivalry and the hazard rule switched off (`rv:enabled=0`, `set:hazard_wait_time=0`)
  the analytic harness reproduces the previous commit's race field for field (checked on Iron Chorus, Headliner, seed 731: 0 differing fields over 12 drivers).

## 2. How it fits together

```text
contact.lua ── significant_collision (every tick, once per kart, now with other_id)
      │
race/incidents.lua ── folds the callbacks into ONE episode per kart pair, judges it after an aftermath window
      │                      └─ race/blame.lua  (pure: who moved into whom, conservative)
      ▼  race_incident {offender | nil, victim, class, confidence, places lost, speed lost, wall/recovery/hazard, ...}
ai/rivalry.lua ── directed memory rivalry[holder][target], gain, cooldown, escalation, decay, resolution
      │
      ▼  ai.rivals (read only)
ai/revenge.lua ── the twelve retaliation styles + hazard-side line + safety priorities
      │
ai/traffic.lua ── the existing attack / defend / follow decisions, biased (no new steering)
ai/driver.lua  ── hazard gate (every driver): never drive into a hazard you cannot leave in time
```

| File | Role |
| --- | --- |
| `game/core/race/blame.lua` | pure conservative attribution from track-local motion |
| `game/core/race/incidents.lua` | episodes, classes, consequences, `race_incident` event, bounded log |
| `game/core/ai/rivalry.lua` | the memory: levels, gain, decay, resolution, per-pair history |
| `game/core/ai/revenge.lua` | style table, `read / attack / relief / defend / clearance / alongside / jitter / setup / hazard` |
| `game/content/foundation/rivalry.json` | every number below (validated by `tools/validation/foundation.py`) |
| `game/content/foundation/personalities.json` | per driver: `grudge`, `revenge`, `forgive`, `style` |

Hooks into existing code: `race/contact.lua` (adds `other_id` to the payload), `main/runtime.lua` (creates and steps the two trackers when the layered AI is in use),
`ai/quality.lua` (hands the four traits to each driver), `ai/traffic.lua` (the biases), `ai/mistakes.lua` (a small error-pressure term for impulsive styles),
`ai/driver.lua` and `ai/navigation.lua` (the hazard gate), `race/telemetry.lua` (evidence).

## 3. Incident detection

A kart pair in contact emits `significant_collision` on **every physics tick**, once per kart. Those callbacks are folded into an *episode*:

* an episode opens at the first contact tick and closes after `episode_gap` = 1.2 s without contact (a scrape, however long, is one episode);
* it is judged `aftermath` = 3 s after it opened, so its consequences are known;
* a kart that has finished is ignored (contacts after the flag are not racing);
* **class** from the peak closing speed: **brush** < 2.5 m/s (harmless side brushing, worth nothing), **ordinary** < 5.5, **meaningful** < 9, **severe** ≥ 9.

Track-local motion of every kart is sampled at 10 Hz (a ring of 12 samples, lateral position, track distance, speed, race position) so the half second *before* the first touch is known.

## 4. Who is to blame (conservative)

A collision event does not say who caused the touch. `blame.evaluate` uses only the motion in the 0.5 s before it. When the evidence is thin the answer is **nobody**, and a contact
without an offender is an ordinary racing incident that never creates a strong grudge.

| Situation | Answer |
| --- | --- |
| Either kart was in a contact with a *third* kart in the last 1.5 s | nobody ("pile-up"): only the first contact of a chain is anyone's fault; the same pair touching again later is a new incident |
| Nose into tail, in line | the kart behind, confidence 0.90 |
| Nose into the rear quarter | the kart behind, confidence 0.75 |
| …but the kart in front moved ≥ 1.5 m across the other's path (3 m/s sideways, more than the AI's own lane change) and the one behind held its line | the kart in front, 0.50 |
| …a cut of 1.2–1.5 m, or both converged | nobody ("converging") |
| Side by side, neither moved sideways (< 0.3 m together) | nobody ("held lines") |
| Side by side, both moved similarly (difference < 35 % of the total) or the mover's rate < 0.8 m/s | nobody ("mutual") |
| Side by side, one kart clearly moved toward the other | that kart, confidence = share of the movement |
| Behind but already alongside half a second before | treated as side by side (the mover decides, not the position) |

**Calibration.** The thresholds were checked against labelled synthetic incident families (a fixed pseudo-random sequence in `tests/rivalry.lua`, 1000 incidents per family: one kart swerves into the other, both hold their lines, both drift toward each other, rear-end in line and in the quarter, the front kart cuts across, the front kart cuts and the rear also swerves, a pile-up). The right kart is blamed, or nobody when nobody is clearly at fault, in 97–100 % of every family except the cut-in (the rule was loosened from 2.0 m to 1.5 m after the first measurement: recall of a cut-in 41 % → 80 %, wrong blame unchanged) and the wrong kart in 0.5 % over all families (3–8 % only where two karts drift toward each other by similar amounts, which is a shared incident anyway).

## 5. What it cost the victim, and what that is worth

After the aftermath window the incident is measured: places the victim lost, whether the offender now holds the place (*swapped*), speed lost (fraction), a wall hit / recovery / hazard strike
within the window, and whether the victim was closing before the touch (an interrupted pass). The value to the victim:

| Part | Value |
| --- | --- |
| class: brush / ordinary / meaningful / severe | 0 / 3 / 12 / 30 |
| each place lost (cap 3) | + 5 |
| the offender now holds the place | + 6 |
| speed lost | + 20 × fraction (fraction capped at 0.5) |
| wall / recovery | + 18 |
| a hazard strike | + 10 |
| an interrupted pass | + 4 |
| × the confidence of the blame (floor 0.35); an ambiguous contact of class ordinary or lower is worth **0**, a worse one × 0.12 (× 0.4 when the two racers are already at odds: a feud stays warm) | |
| × the difficulty's gain × (0.6 + 0.8 × the victim's `grudge` trait) | |

So an ordinary nudge is nothing, a push that costs one place makes the victim *irritated*, a severe contact that ends in the wall with three places lost is a *strong grudge* at once (the per-incident cap is 70),
and a second blamed incident between the same two within 150 s escalates the first. Examples on Headliner (a driver with `grudge` 0.6): ordinary nudge 2.6, ordinary nudge + a place 14.7, meaningful push + a place 27, meaningful push + three places 39, severe + wall + three places 70.

## 6. The memory

`rivalry[holder][target]` is one small record per **directed** pair: value 0..100, incident count, last incident, last interaction, class and severity of the last incident, blame confidence, the passing side, a cooldown
and a per-pair history (peak, first and last time) for evidence. Jax pushing Kira wide irritates Kira; Jax holds nothing against Kira.

| Value | State | What it means |
| ---: | --- | --- |
| 0–15 | neutral | normal racing |
| 16–35 | irritated | slightly firmer defence |
| 36–65 | rival | more assertive tactical behaviour |
| 66–85 | strong grudge | increased pressure and commitment |
| 86–100 | heated | rare, intense, still fair |

* **Bound**: a holder keeps at most `max_active` = 3 relationships (the weakest is replaced); a value never exceeds the difficulty's cap (55 / 70 / 90 / 100 / 100).
* **Cooldown**: a second incident within 4 s of the first adds only 35 % of its worth. **Escalation**: each earlier incident of the same pair in the last 150 s adds 50 % (at most three). A single incident adds at most 70.
* **Decay**: `0.06` points per second, × (0.5 + the holder's `forgive` trait); × 0.4 while the two are within 120 m of each other, × 2.5 beyond 600 m, × 4 once either has finished; nothing for 8 s after an incident.
  A 36-point grudge therefore lasts about 10 minutes at average `forgive` while the two keep racing close, about 4 minutes at a distance of a few hundred metres, and about 100 s when far apart.
* **Resolution**: when the holder passes the offender cleanly (≥ 6 m ahead, after being behind) the grudge falls by half and the holder's revenge bias is halved for 20 s: a good overtake resolves a battle, and it cannot loop for ever.
* The memory belongs to the race: a new race starts neutral. Nothing is saved.

## 7. The twelve retaliation styles

A grudge never becomes a command. `revenge.read` returns, for a rival the AI's existing sensing already finds **ahead or behind**, a *strength* `s = value/100 × difficulty effect × (0.4 + 0.9 × revenge trait)` (0..1),
and the style decides what that strength is used for. The style is a **gate** as well as a set of multipliers:

| Driver | Style | What the style does with a grudge |
| --- | --- | --- |
| Mika Blaze | impulsive | attacks a rival at once, at almost any chance; smaller side margin; stays alongside longer; **overcommits**: a small error-pressure term; may use a hazard (from strength 0.55, appetite 0.6) |
| Kira Pulse | technical | retaliates only on a good chance (quality² gate), with a *wider* margin than usual: clean line choice, never contact |
| Tex Rivers | stubborn | defends the rival behind far harder and longer (×3 odds, defends before a gentle bend that nobody else defends), hardly attacks |
| Nia Solara | momentum | uses a rival only with a speed advantage over it (closing speed), no margin cut, no pressure |
| Rhythm Kaur | strategic | waits: below a good place (corner, boost in hand) it attacks the rival *less* than normal; commits fully on a good place or in the closing laps |
| Zoe Volt | passionate | irritated fastest (`grudge` 0.9), strong attack bias, stays alongside, some error-pressure; may use a hazard (0.6, appetite 0.65) |
| Jax Monroe | reckless | the most impulsive retaliator: attacks at once whatever the chance, smallest margin, the most error-pressure; the readiest hazard user (from 0.4, appetite 1) |
| Luca Moretti | tactical | *prepares*: shades his follow lane toward the side with more room, defends before gentler bends, presses harder once set up |
| Leo Cruz | balanced | modest everywhere, `grudge` 0.3: does not escalate minor incidents |
| Sage Chen | analytical | retaliates only for a real positional gain: below a closing speed of 1.2 m/s the bias *reduces* his attacks on that rival |
| Valen Koa | persistent | forgives slowest (`forgive` 0.15), stays alongside the longest (×2.2 at full strength), no lane excursions, no error-pressure; may use a hazard only at a strong grudge (0.7, appetite 0.3) |
| Imani Reed | composed | no reaction for 10 s after an incident, then decisive on a good chance or in the closing laps, never impulsive |

The bias has a **delay** per style (1–10 s after the last incident), so a grudge is a bias for later, not an instant reaction.

### Priorities (a grudge is the last thing a kart consults)

1. An imminent hazard, a route, a jump approach, a ramp approach, a kart in the air, a recovery, a mistake in progress: the grudge is ignored.
2. A valid path: pass lanes still go through the same occupied-space and ramp-body checks as any pass; the bias only changes the odds and the margin, and never below 1.85 m (a kart is 1.7 m wide).
3. Race position: there is no chase. A grudge only acts on a rival the sensing already finds within the attack or defence window. A leader cannot throw its race away for revenge on someone far behind.
4. Attack and defend as usual.
5. Apply the grudge where it is relevant.

## 8. Hazard-side pressure, and why it is avoidable

The track's hazards (presses, bursts, swings, pistons) close one side of the road on a deterministic clock, always leaving a free lane. A bold driver with a strong grudge may, **rarely**, hold the free lane *beside*
a rival who is alongside on the closing side instead of backing off. It is not a push: the held lane is a full clearance away (never a steering command toward the rival, never contact).

Every condition below must hold at once, and each is a test:

| Condition | Value |
| --- | --- |
| difficulty allows it | Warm-Up 0, Opening Act 0, Headliner 0.15, Encore 0.5, Legendary 1 (× the style's appetite) |
| style and strength | only impulsive, passionate, reckless, persistent styles, from their strength (0.4–0.7) |
| the rival is alongside (±6 m), 1 clearance..4.5 m away, and moving (at least 10 m/s, facing the way of the track: a stalled or reversing kart is never a target) | |
| a single-sided hazard is 12–90 m ahead and the rival is on its closing side | |
| the hazard will be live when the rival arrives | |
| the rival has at least **1.4 s** to react | |
| the held lane is at least **0.8 m** clear of the footprint: the holder never endangers itself | |
| the rival has not fallen, been recovered (8 s) or been struck by a hazard (120 s) | |
| a draw: 0.3 × difficulty × appetite × (0.5 + strength), once per 0.5 s | |
| at most 3 per driver per race; the plan lasts until the hazard has gone by (at most 3 s) and ends when the rival is no longer alongside | |

The line is taken on the free road **and inside a committed pass** alongside the rival (the most common moment to be alongside): the holder keeps its own side of the rival, the pass stays committed while the hazard goes by, and a held line is not given up for the holder's own usual dodge toward the free lane.

**The escape rule (every driver, every opponent).** Whether or not anyone is pressing, an AI kart that cannot leave a hazard's footprint in time — a kart beside it blocks the lane change, or the free lane is too
far for the lane change to finish — no longer drives into it. `hazard_gate` finds the end of the live window around its arrival, holds one arrival time (so it does not slow down, see the threat vanish, speed up
and arrive as the next cycle goes live) and arrives 0.3 s after the hazard has retracted; the leading edge of the footprint, not its centre, is what counts. A hazard dodge also uses the quick lane rate (2.8 m/s) instead of the
slow return-to-line rate (1.6 m/s). A person at the controls has the lamp, which lights 1–1.7 s before a strike, and the brakes.

**Update, 19 October 2026 ([ai-pressure.md](ai-pressure.md) section 3.4):** the hazard-side line no longer needs a grudge. A driver of enough aggression also holds the free lane beside whoever is abreast of it, with the strength taken from its
temperament (`contest_strength`, `contest_threshold`, `contest_appetite`) and a per-difficulty scale `contest` (Warm-Up 0, Opening Act .25, Headliner .6, Encore .9, Legendary 1; set all to 0 to get the grudge-only behaviour back, bit for bit).
Every rule of this section still applies: the rival keeps 1.4 s to react, can brake and slot in behind, and a kart that has just fallen is never a target. It stays rare (0.05–0.5 a race): the funnel needs the rival on the closing side of a hazard that will be live on arrival.

## 9. Difficulty

| Difficulty | gain × | effect × | hazard × | cap | What you see |
| --- | ---: | ---: | ---: | ---: | --- |
| Warm-Up | 0.70 | 0.35 | 0 | 55 | light irritation, mild defensive determination; no hazard pressure; the personalities are all there |
| Opening Act | 0.85 | 0.55 | 0 | 70 | occasional reactions, forgiving margins |
| Headliner | 1.00 | 0.80 | 0.15 | 90 | full rivalry behaviour, balanced |
| Encore | 1.10 | 0.95 | 0.5 | 100 | more assertive, occasional higher-risk fair moves |
| Legendary Set | 1.15 | 1.00 | 1.0 | 100 | capable, firm, decisive; very occasional high-risk confrontations |

The difficulty only scales *intensity*. The four traits and the style belong to the driver, so Warm-Up Mika is still bolder than Warm-Up Kira, and Legendary does not
turn everybody into the same angry driver.

## 10. Determinism

Rivalry draws no random number of its own except the hazard-pressure draw, and that comes from the driver's own SplitMix64 stream ([competitive-calibration.md](competitive-calibration.md) section 8), at most twice per second and only
when every geometric condition already holds. A race in which nobody holds a grudge therefore draws exactly the numbers it drew before. The attack and defence draws that already existed keep their position in the stream: a grudge changes the *threshold* they are
compared with, never how often they are drawn (except the defence before a gentle bend, which is only evaluated for a rival). Seeds reproduce the same races on the same code: the 60 Legendary races of 13.6 were run twice, a day's edits apart, and came out identical to the finish time of every driver (60 of 60). Frame-perfect replay of the *native* physics is not claimed and not verified.

## 11. Telemetry

With `racing.ai_telemetry=1` (development engines) the race report adds `RIFF_INCIDENTS` (episodes by class), one `RIFF_RIVALRY` line per racer (grudges formed, escalations, heated, resolved, attacks and defences on a rival,
incidents caused and suffered, mutual quarrels, peak, hazard pressure, hazard waits), `RIFF_RIVAL` (the directed pairs that fell out, strongest first), `RIFF_INCIDENT_KART` (meaningful and severe incidents with blame and cost),
`RIFF_HAZARD_PRESSURE` and `RIFF_RIVALRY_EVENT` (escalations and resolutions). Nothing is sampled or logged with telemetry off. The Automation Bridge adds the read-only state `riff_racers.rivalry` and command `riff_racers.rivalry.report`.
The analytic race runner (`tests/ai_race.lua`) carries the same fields in its JSON and `ai_matrix.py` prints them (`rv:KEY=VALUE` overrides a rivalry parameter, `rv:enabled=0` switches the system off).

## 12. Tests

| File | Assertions | What it pins |
| --- | ---: | --- |
| `tests/rivalry.lua` | see the file | blame cases, one incident per continuous contact, brush/ordinary/meaningful/severe, ambiguity, directional memory, escalation, mutual quarrels, resolution, decay (near outlasts far), bounds, symmetry between a person's racer and an AI racer, no special-casing in any module |
| `tests/revenge.lua` | see the file | the twelve styles (gates and orderings), priorities, delay, difficulty scaling, attack/defence rates through `traffic.think`, every hazard-side limit, the hazard gate, the staged confrontation on a real session |
| `tests/automation_bridge.lua` | 152 | the new state and command are read-only, JSON-clean and bounded |

## 13. Measured behaviour

Everything below is a measurement made in this checkout on the final code (analytic harness on LuaJIT unless it says *native*); "race" means a full-distance race of twelve AI racers. Evidence lives in
`build/evidence/rivalry/` and `build/evidence/rivalry-native/` (not release content). **No human played any of these races**: a person's racer is covered by rules and tests ([section 12](#12-tests)), not by play.
Grids are seeded, one grid per seed shared by all five tracks, so grid-dependent numbers (wins, first-lap gains) rest on the number of *seeds*, not of races.

### 13.1 Does the rivalry change the race for the worse? (old behaviour / hazard rule only / everything on)

Headliner and Legendary, five tracks, four seeds, full distance, 40 races per arm. Arm A is the previous commit's AI (verified field for field, section 1). The arms ran on the code of that moment, before the pile-up rule of section 4 and the escalation factor 0.5 (neither touches pace or the hazard rule); the final code is measured in 13.5–13.7.

| Per race / per driver-lap | A: before | B: hazard rule only | C: everything on |
| --- | ---: | ---: | ---: |
| front AI mean flying lap (s) | 85.695 | 85.709 | 85.669 |
| field mean flying lap (s) | 86.944 | 86.925 | 86.897 |
| kart contacts per driver-lap | 0.169 | 0.178 | 0.170 |
| mistakes per driver-lap | 0.459 | 0.451 | 0.457 |
| hard resets per race | 0.175 | 0.075 | 0.075 |
| **hazard strikes per race (all twelve karts)** | **4.18** | **1.28** | **1.55** |
| position gains per race | 278 | 269 | 261 |
| lead changes per race | 8.5 | 7.2 | 7.2 |

Pace, contacts and mistakes do not move. The hazard rule removes about two thirds of the hazard strikes of the whole field (this is the AI's own old weakness: a kart that could not leave the closing
side in time drove into the press) and costs no pace. Position changes fall by about 6 %, mostly the strikes that used to knock karts back.

### 13.2 Retaliation on purpose (a preset grudge, 20 Headliner + 20 Legendary races per arm)

Four pairs start with a grudge (`preset=holder:target:value`) in one arm and with none in the control arm (code before the pile-up rule, which does not touch retaliation). Per race (Headliner / Legendary):

| Pair | Holder's attacks on the rival, control → grudge | Contacts between the two, control → grudge | Quarrels settled by a clean pass |
| --- | --- | --- | --- |
| Jax → Mika (60) | 0.40 → 2.75 / 0.65 → 3.00 | 0.10 → 0.30 / 0.25 → 0.15 | 0.85 / 0.75 |
| Tex → Zoe (55) | 0.45 → 2.45 / 0.30 → 2.20 | 0.35 → 0.20 / 0.15 → 0.20 | 0.85 / 0.75 |
| Valen → Leo (55) | 0.40 → 1.15 / 1.50 → 2.60 | 0.15 → 0.05 / 0.05 → 0.15 | 0.60 / 1.15 |
| Kira → Imani (50) | 0.30 → 1.45 / 0.65 → 2.25 | 0.25 → 0.15 / 0.30 → 0.30 | 1.05 / 0.95 |
| **whole field** | contacts per race 14.8 → 14.4 / 21.3 → 20.9, mistakes 60.5 → 60.5 / 25.4 → 26.0, hazard strikes 1.6 → 1.3 / 1.55 → 1.7 | | |

A grudge makes the holder attack the rival about four times as often and settle the quarrel with a clean pass about once per race; it does not make the pair touch more. Jax is blamed for a meaningful contact with Mika
in about one Headliner race in five (0.20 per race against 0.05): the "bold but overcommits" retaliator, by observation and not by assertion.

### 13.3 The styles are different behaviours (same situation, 200 seeded trials each)

A grudge of 70 against the kart ahead, which drives at the same speed (so a normal driver has no reason to attack); share of trials in which the holder started an attack within one second:

| Mika | Jax | Zoe | Valen | Luca | Tex | Nia | Imani | Kira | Sage | Rhythm |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 91 % | 94 % | 89 % | 71 % | 35 % | 25 % | 20 % | 18 % | 17 % | 8 % | 8 % |

Without a grudge it is 0 % for everybody. Against a rival behind, before a bend a driver would not defend in (curvature 0.005): Tex 0 → 75 % of trials within 0.4 s, every other driver 0 %. In a corner (0.02) a grudge multiplies
Tex's defence by 2.4, Mika's by 2, Kira's by 1.5. With a *real* speed advantage (the rival 2.5 m/s slower) Kira and Sage also attack sooner (27 → 47 % in a second): the grudge removes the wait, it does not make them reckless.

### 13.4 Hazard-side pressure: avoidable by construction, measured on a staged confrontation

Two AI karts alongside on a straight toward a live press (Jax with a grudge of 90 beside Leo, the hazard phase varied over the seeds, every other kart parked), 40 seeds, seven simulated seconds:

| Difficulty | Pressure applied | Rival struck by the hazard | Holder struck | Kart contacts |
| --- | ---: | ---: | ---: | ---: |
| Legendary Set | 10 / 40 | **0 / 40** | 0 | 0 |
| Legendary Set, escape rule switched off | 10 / 40 | 12 / 40 (7 of the 10 pressed runs) | 0 | 0 |
| Headliner | 2 / 40 | 0 / 40 | 0 | 0 |
| Warm-Up, Opening Act | 0 / 40 | 0 / 40 | 0 | 0 |

**Why it is almost never seen in a real race — an upper bound, measured.** In 20 full Legendary races Mika, Zoe, Jax and Valen *each held a grudge of 70 against every other driver for the whole race* (the most favourable case there can be). The decision then ran 13 178 times
(every half second per holder); the rival was alongside 1 015 times; a single-sided hazard was in range 126 times; **the rival was on the closing side of that hazard 7 times**; 3 of those had the reaction time and the safe lane for the holder, in none of them was the hazard live on arrival, and nothing was applied.
So even with grudges everywhere the geometric chance is below 0.15 per race, and the limit is not the grudge but the AI's own hazard avoidance: an AI kart leaves the closing side of a hazard 2–3 seconds early, so it is almost never *in* the band when a rival could use it. Making the line also work inside a committed pass
(the usual way of being alongside) raised the alongside moments from 616 to 1 015 and changed nothing else. The conclusion is that against an AI rival the move is nearly unreachable on purpose, and that it is reachable against a *person* who sits in the hazard's band when it comes down — the case the rule is for.
In the 973 organic races of this work (688 of them Legendary) the number of applied moves is 0. It is tested on a staged confrontation, on the committed-pass path and on every limit, and can be watched on purpose (`./tools/defold run --boot race --rival jax_monroe:mika_blaze:80`, `preset=` in `tests/ai_race.lua`).

### 13.5 Race shape per difficulty (final code, 100 races on fresh seeds)

| Difficulty | races | front AI lap | field lap | P1-P2 gap | win margin | position gains | lead changes | kart ct / driver-lap | mistakes / lap | incidents | ambiguous | grudges | attacks on a rival | resolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Warm-Up | 10 | 96.85 | 98.16 | 1.6 | 2.5 | 129 | 4.9 | 0.100 | 1.76 | 1.8 | 0.4 | 0.50 | 0.3 | 0.4 |
| Opening Act | 10 | 91.12 | 92.53 | 3.7 | 5.1 | 168 | 5.2 | 0.167 | 1.08 | 5.8 | 2.9 | 0.90 | 0.6 | 0.5 |
| Headliner | 10 | 87.27 | 88.72 | 4.1 | 5.9 | 238 | 6.8 | 0.149 | 0.62 | 6.4 | 2.2 | 2.10 | 5.3 | 1.3 |
| Encore | 10 | 84.91 | 86.29 | 4.5 | 7.2 | 262 | 4.9 | 0.167 | 0.33 | 9.1 | 3.1 | 2.50 | 5.6 | 1.4 |
| Legendary Set | 60 | 83.87 | 84.99 | 4.4 | 6.2 | 263 | 6.5 | 0.129 | 0.18 | 9.0 | 3.2 | 2.58 | 4.8 | 1.8 |

Rivalry intensity rises with the difficulty as designed (grudges per race 0.5 → 2.6) while the pace ladder keeps its shape. In the 60 Legendary races **2 had a *strong grudge* (66–85: three pairs) or a *heated* one (one pair)**; before the tuning round of section 13.10 none did in 60 races
(one in 100 in the first sample), and 47–62 % of the Legendary races have a pair at *rival* level. *Mutual* quarrels (both holding a grudge) happened once in 60. Per track (Legendary, 12 races each, front AI lap / kart contacts per driver-lap, the earlier sample of the same code family): Iron Chorus 70.95 / 0.121, Razorline Riot 72.75 / 0.084,
Machine Reign 89.90 / 0.086, Cathedral of Ash 91.71 / 0.101, Frostfire Run 94.04 / 0.266 (the contact-heavy track on every difficulty).

### 13.6 The twelve drivers (final code; 100 races, 60 of them Legendary on twelve fresh seeds)

Per lap unless noted. "Clean lap" is the median clean lap against the field mean.

| Driver | mean finish | wins | podiums | clean lap | attacks | defences | mistakes | severe | kart contacts | grudges formed / race | attacks on a rival / race |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Jax Monroe | 5.4 | 17 % | 39 % | −0.20 % | 1.98 | 0.17 | 0.85 | 0.051 | 0.139 | 0.17 | 0.44 |
| Kira Pulse | 5.7 | 14 % | 36 % | −0.51 % | 1.62 | 0.11 | 0.36 | 0.012 | 0.146 | 0.22 | 0.33 |
| Zoe Volt | 6.0 | 10 % | 30 % | −0.18 % | 2.10 | 0.22 | 0.61 | 0.031 | 0.134 | 0.23 | 0.59 |
| Rhythm Kaur | 6.5 | 8 % | 26 % | +0.16 % | 1.42 | 0.16 | 0.38 | 0.017 | 0.143 | 0.11 | 0.23 |
| Leo Cruz | 6.5 | 8 % | 24 % | −0.11 % | 1.92 | 0.19 | 0.40 | 0.017 | 0.122 | 0.15 | 0.23 |
| Valen Koa | 6.5 | 5 % | 18 % | +0.13 % | 1.94 | 0.26 | 0.46 | 0.044 | 0.103 | 0.20 | 0.38 |
| Nia Solara | 6.5 | 6 % | 25 % | +0.02 % | 1.83 | 0.11 | 0.34 | 0.041 | 0.140 | 0.12 | 0.11 |
| Mika Blaze | 6.5 | 13 % | 28 % | −0.05 % | 2.33 | 0.21 | 0.69 | 0.046 | 0.159 | 0.24 | 0.59 |
| Luca Moretti | 6.7 | 7 % | 23 % | 0.00 % | 1.76 | 0.21 | 0.49 | 0.009 | 0.139 | 0.13 | 0.19 |
| Sage Chen | 6.7 | 7 % | 22 % | +0.30 % | 1.47 | 0.13 | 0.43 | 0.004 | 0.117 | 0.14 | 0.22 |
| Imani Reed | 7.1 | 4 % | 17 % | +0.19 % | 1.79 | 0.20 | 0.33 | 0.028 | 0.133 | 0.23 | 0.34 |
| Tex Rivers | 7.9 | 1 % | 12 % | +0.24 % | 2.02 | 0.28 | 0.46 | 0.016 | 0.151 | 0.21 | 0.38 |

All twelve drivers win races across independent samples; Legendary winners over two independent seed sets (40 + 60 races): Jax 17, Kira 15, Rhythm 12, Mika 10, Nia 10, Sage 9, Leo 7, Zoe 6, Luca 5, Imani 4, Valen 3, Tex 2.
The leader of one sample is not the leader of the next (Mika took 24 % of one mixed sample and 5 % of the Legendary races of another; Jax the reverse). What is stable is the *character*: Jax, Mika and Valen make the most severe errors (0.051, 0.046, 0.044) and Jax, Mika and Zoe the most mistakes;
Imani, Nia, Kira and Rhythm the fewest; Tex defends the most (0.28) with Valen (0.26), Kira and Nia the least (0.11); Mika and Zoe attack most (2.33 and 2.10 per lap), Rhythm and Sage least (1.42, 1.47); against a *rival* Mika and Zoe attack most (0.59), then Jax, Valen, Tex and Imani, and Nia hardly at all (0.11).
Clean pace differs by about ±0.4 % between drivers, so the order of the finish is decided by racecraft, the opening lap, traffic and mistakes, not by speed.
**Tex Rivers wins least on purpose.** His clean lap is the second slowest and his deficit is the *cost of defending* (the corner limit in the defend and overtake states, `speed.lua`), the trade-off written into his profile, not a skill number: raising his drift and raw skill (0.80 → 0.86, 0.88 → 0.90) left his clean lap at +0.39 % (60 races) and was taken back.

### 13.7 The competitiveness ladder with rivalry on (the reference ghost)

The ghost is the same AI code at maximum capability on the starter kart, no random errors, every shortcut, with its top speed lowered by 0, 1.5 or 3 % (a clean lap 0, 1.4 or 2.7 % longer): a bracket for a strong player, **not a recording of one**. 30 races per cell, Encore pooled over two independent seed sets.

| Difficulty | H = 0 % | H = 1.4 % | H = 2.7 % |
| --- | --- | --- | --- |
| Headliner | | P1.7, wins 83 %, podium 87 %, lead 28 s | |
| Encore | | P3.1, wins 50 %, podium 67 %, lead 17 s (60 races) | |
| Legendary Set | P2.2, wins 77 %, podium 83 %, lead 21 s | P5.5, wins 33 %, podium 37 %, lead 21 s (final code; the earlier 30 races: P5.0, 33 %) | P7.9, wins 17 %, podium 23 %, lead 13 s |

The ladder is monotonic and unchanged by this work: Headliner 83 %, **Encore 50 %** (the first 30 races read 60 %, the next 30 read 40 %: seed noise, no retuning needed), Legendary 33 % for a near-flawless player; the calibration pass measured Legendary P1.9 / 66 %, P4.5 / 30 %, P7.6 / 13 %.
**What this says about "winning by 10–15 s":** a near-flawless player who wins Legendary does so by about 18–21 s on average, so a lead of 10–15 s *when he wins* is what the AI field allows; what the ladder controls is how often he wins (one race in three at H = 1.4 %, one in six at 2.7 %).
Whether Daniel's own pace is nearer 0 %, 1.4 % or 2.7 % is **unknown**: no recording of his driving exists (the recorder is ready, [competitive-calibration.md](competitive-calibration.md) section 9).

### 13.8 Performance

Analytic (`tests/ai_perf.lua`, LuaJIT, twelve racers, Legendary, 90 simulated seconds, measured while the machine was busy with matrices, so absolute values are inflated by about a third): the incident tracker costs **4.6 µs per 60 Hz tick**, the rivalry memory **2.5–3.4 µs**,
together **7–8 µs (0.05 % of the 16.7 ms budget)**; the worst single call is a judged incident at 0.29–0.45 ms. The previous commit and this one are indistinguishable at the whole-tick level under the same load (1.3–1.5 ms against 1.4–1.6 ms; Lua heap growth 1.5–2.4 MB in both).
Contact callbacks: 4–70 per 90 s, folded into 2–9 incidents. Nothing runs per physics tick except the 10 Hz motion sampling and a constant-time check; the memory is stepped at 4 Hz and holds at most 36 relationships; no allocation outside an incident.
*Native* (engine profiler through the whole race, Frostfire Run, Legendary, twelve racers, eleven laps, rivalry and telemetry on, Xvfb with CPU rasterisation, so the frame times are not GPU times): the gameplay fixed step for the whole field (twelve kart controllers, AI, incidents, rivalry, telemetry) averaged **0.92 ms (maximum 1.55 ms)** of the 16.7 ms
budget, 12 ground raycasts per step (all from the kart controller; the AI makes none), the physics step 0.1–0.25 ms, the Lua heap oscillated between 9.6 and 20.5 MB with no growth (first sample 20.5, last 17.5) and the process grew by 5 MB in 18 minutes. The profile was taken on the earlier build (before the pile-up rule); everything added since runs only at contact time, not per tick. Evidence: `build/evidence/rivalry-native/profile/` (local, not release content).

### 13.9 Fairness audit (every difficulty)

| Question | Answer |
| --- | --- |
| Physical advantage of the AI? | None. Every AI driver performs like the starter kart whatever kart it is shown on (`tests/race_polish.lua`); this pass changed no kart, grip, braking, steering, boost or collision number. |
| Do the rivalry modules touch a kart? | No: a test scans all four for kart writes, controller calls, speed or grip multipliers, rubber-band terms and `maximum_speed`. |
| Catch-up / rubber banding? | `rubber_band` is 0 on all five difficulties (validated and asserted). The only position-dependent *decisions* are those of the calibration pass (trailing drivers gamble a little more on shortcuts, grit after losing places, closer/opener appetite, final-lap urgency) plus the grudge bias of this pass (a decision odds multiplier toward one particular rival, never toward "whoever is leading"). None changes speed. **Update, 20 October 2026:** the rule changed on the owner's decision; `rubber_band` is now the strength (0..1, shipped 1.0) of a bounded pack pace that never goes beyond a flawless driver and writes no kart field ([ai-pressure.md](ai-pressure.md) section 7). |
| Does the AI treat the person differently? | No: the incident, blame and rivalry code and the AI see racers as indices; tests assert the same incident gives the same grudge for a person's racer and an AI racer, and that no AI module mentions participants, the human type or a player slot. |
| Collision response, recovery, shortcut rules, track boundaries? | Shared and unchanged: `controller.contact`, the off-track watchdog and recovery (never grants checkpoint credit), `routes.step`, the walls. |
| Does a hazard rule favour the AI? | It makes *AI* karts safer around hazards (strikes of the field 4.2 → 1.6 per race); a person at the controls keeps the lamp (1–1.7 s of warning), the brakes and the free lane. Hazard-side pressure never leaves a rival without a second and a half to react and is never aimed at a rival that has fallen or been struck. |
| Is anything player-specific hidden? | No. The only person-aware code of the AI side is none; the person-aware code elsewhere (cameras, HUD, input) is untouched. |

### 13.10 The second round: what was tried, what was kept

Every change followed hypothesis → small change → repeatable test → measurement → accept or revert, on 40–60 full Legendary races per arm.

| Question | Change | Result | Decision |
| --- | --- | --- | --- |
| Why does the order freeze after lap 1? | measured: the rank after lap 1 correlates **0.69** with the final position (40 of 60 winners led after lap 1), the grid slot only 0.22; 84 % of attacks end without a pass (36 % the kart ahead pulled away, 19 % the lane was taken, 14 % timeout, 13 % target lost) | — | the opening lap decides, not the grid |
| Do futile attacks freeze it? | wait longer after a failed attack against the same kart (×2, ×3) | passes 21.3 → 21.8 → 22.1 per race, correlation 0.69 → 0.68 → 0.66, 10 % fewer attacks | **rejected** (removed) |
| Do attacks lack a speed source? | attacks with a Remix in hand succeed 26 %, on closing speed 8.6 %, diving into a corner 5.9 % (92 % of attacks have no boost); attack odds × 3 / × 6 when a Remix is ready on a straight | passes 21.8 → 22.4 → 22.1, correlation 0.70 → 0.69 → 0.69, attempts unchanged | **rejected** (removed): the odds are not the limit; equal karts have no closing speed except boost and drift |
| Strong grudges unreachable | per-incident cap 45 → 70, escalation window 90 → 150 s, severe 24 → 30, a feud stays warm on unclear contacts (× 0.4 instead of × 0.12) | strong or heated grudge in 2 of 60 Legendary races (4 pairs), 0 before; grudges per race 2.60 → 2.58, pace and contacts unchanged | **kept** |
| Cut-in blame too timid | cut-in threshold 2.0 → 1.5 m | recall of a cut-in on the labelled families 41 % → 80 %, wrong blame 0.4 % → 0.5 % | **kept** |
| Hazard pressure never seen | also inside a committed pass, range 70 → 90 m, alongside ±5 → ±6 m, the plan lasts until the hazard has gone by | with a grudge of 70 held against everybody: alongside moments 616 → 1 015, closing-side exposure unchanged (7 of 126) | **kept**; the limit is the AI's own hazard avoidance (section 13.4) |
| Encore easier than the calibration pass? | 30 more Encore ghost races | pooled 60: P3.1, 50 % wins, between Headliner 83 % and Legendary 33 % | **no change needed** |
| Tex Rivers wins least | raise his drift and raw skill | clean lap +0.38 % → +0.39 %, wins 0 → 1 of 60 | **reverted**: the deficit is the cost of defending, his designed trade-off |

### 13.11 Relationship seeds (the six authored pairs; Living Rivals pass)

Six named pairs (`rivalry.json -> seeds`, `rivalry.bond`) open every race with a small symmetric
regard: mika_blaze/jax_monroe 1.35, kira_pulse/zoe_volt 1.20, rhythm_kaur/leo_cruz 1.25,
nia_solara/imani_reed 1.10, tex_rivers/valen_koa 1.05, luca_moretti/sage_chen 1.15. The bond is
the same memory, not a second one: rows open neutral (no decision changes while nobody has
touched), an *ambiguous* contact between a bonded pair is worth more (the feud starts warm, still
under the irritated threshold), and a clean pass that settles a quarrel drops it deeper
(`resolve_drop × bond`, clamped at 0.9) — a personal duel cools faster and the race result keeps
priority. Grudges stay directed, decay, caps and the 150 s window are untouched.
Tests: `tests/rivalry.lua` (162 assertions) holds symmetry, "a bond is not a grudge", the warmer
ambiguous contact and the deeper resolution; `tools/validation/foundation.py` holds six pairs,
known drivers, bond 1..2, each driver at most one pair. Balance after the change
(`ai_matrix.py`, tag `seeds-check`, Legendary, seeds 731/1907, iron_chorus+frostfire_run): four
races, four winners (valen_koa, jax_monroe, sage_chen, imani_reed) — no bonded pair dominates.
Parameters and consumers: [ai/LIVING_RIVALS_AI.md](ai/LIVING_RIVALS_AI.md).

## 14. Native races (real engine, real Bullet)

`./tools/defold build --output build/qa-final2` on the **final code**, then `race_polish.py` under Xvfb with the debug engine, **all five tracks × all five difficulties at the full race distance** (3 / 5 / 7 / 9 / 11 laps), twelve racers, seed 731, telemetry on:
**25 of 25 races finished with the right lap count and twelve racers, zero script errors, zero hard resets**, 0.0–1.0 recoveries per race. Evidence: `build/evidence/rivalry-native-final2/` (local, not release content). (Two earlier 25-race native matrices on earlier code gave the same picture.)

| Difficulty (laps) | races | kart contacts / race | wall contacts / race | recoveries / race | incident episodes | ambiguous | grudges formed | directed pairs that fell out |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Warm-Up (3) | 5 | 2.6 | 0.2 | 0.00 | 1.4 | 0.4 | 0.2 | 1.0 |
| Opening Act (5) | 5 | 7.8 | 0.2 | 0.00 | 4.0 | 1.4 | 1.0 | 3.8 |
| Headliner (7) | 5 | 15.6 | 3.6 | 0.40 | 8.4 | 3.4 | 1.8 | 7.2 |
| Encore (9) | 5 | 15.6 | 3.4 | 1.00 | 7.6 | 2.8 | 1.8 | 5.0 |
| Legendary Set (11) | 5 | 19.6 | 3.8 | 0.40 | 10.8 | 4.6 | 3.4 | 10.4 |

Per track (five races each, kart contacts / wall contacts per race): Iron Chorus 10.4 / 0.0, Razorline Riot 6.0 / 2.8 (0.6 recoveries), Machine Reign 7.6 / 0.4, Cathedral of Ash 16.8 / 6.0 (1.0 recoveries), Frostfire Run 20.4 / 2.0. Eight different drivers won the 25 races. Hazard-side pressure: 0 (as in the analytic races).
Why the incidents were blamed as they were, natively (85 incidents of class meaningful or worse): rear quarter 17, rear end 18, moved across 10, cut in front 4 — **49 blamed**; pile-up 19, converging 17 — **36 not**; 19 grudges were settled by a clean pass.
The native evidence also includes the Automation Bridge check (`./tools/defold automation-smoke`: 14 `riff_racers.*` names each with a contract, 5 states, 5 commands, events, an atomic screenshot), a plain `./tools/defold smoke` (three valid laps, five drivers) on the bridge-free engine,
a native check that the development preset reaches a real race and that `riff_racers.rivalry` reports it (`tools/validation/automation_probe.py` starts its race with `racing.rivalry_preset=jax_monroe:mika_blaze:80`), and an independent bob 1.14.0 build through the Defold MCP;
the ordinary engines contain no `automation-bridge` string and `game.project` is unchanged.

**A native story** (Frostfire Run, Legendary Set, seed 731): at 48.9 s Rhythm Kaur and Imani Reed touch at 13 m/s in the first-lap crowd and Imani loses 74 % of her speed — but one of the two had just been in another contact, so it is a pile-up and nobody is blamed;
at 134.0 s Rhythm hits her rear quarter (meaningful, confidence 0.75): Imani is irritated at him (21.7) at 137.0 s and settles it with a pass at 264.0 s (9.3). At 810 s the roles reverse: Imani, now the one coming from behind, hits him (rear end, confidence 0.9): his grudge against her starts from there.
**An analytic story** (Iron Chorus, Legendary Set, seed 1907): Rhythm taps Zoe at 122.8 s (Zoe irritated, 17.3), a six-kart chain crash at 182–184 s is blamed on nobody (pile-up rule), Zoe passes Rhythm at 200.4 s and the grudge is settled.

## 15. Limits and open decisions

* **No human has played any of this.** Everything about how it *feels* — whether a grudge is noticeable, whether a defence feels fair, whether Legendary is hard or too hard for you — is untested. The checklist below is how to find out. Rivalry between a person's racer and the AI is covered by rules and tests
  (the same incident gives the same grudge whoever is controlling the racer; a person's racer is blamed and holds grudges exactly like an AI racer), not by play; a person causes more contacts than the AI and will therefore meet more grudges than the numbers above suggest.
* **Daniel's pace is unknown.** The reference ghost brackets a strong player (section 13.7). No recording of Daniel exists; `./tools/defold run --boot race --record-pace` and `tools/validation/human_vs_ai.py` are ready ([competitive-calibration.md](competitive-calibration.md) section 9).
  The report "wins Legendary by 10–15 s" is consistent with a strong player's *winning* lead (18–21 s on average at H = 1.4 %); it does not say how often he wins.
* **Strong and heated grudges are rare** (2 of 60 Legendary races after the tuning round, none before). They need a clearly blamed, costly incident or a repeated one. Raise `gain.severe` or `escalation` for more.
* **Hazard-side pressure is almost unreachable against an AI rival** (0 in 973 organic races; at most about 0.15 geometric opportunities per race even with grudges everywhere), because the AI leaves a hazard's closing side early. It exists, is bounded and tested, and is meant for a person who sits in the band;
  to see it on purpose use `--rival`. The geometric safety limits (1.4 s to react, 0.8 m for the holder itself, never a recovering or struck rival) should stay whatever else is tuned.
* **The opening lap decides the race** (rank after lap 1 against the final position: correlation 0.69; the grid slot alone 0.22) because the drivers' clean pace differs by only about ±0.4 % by design ([competitive-calibration.md](competitive-calibration.md) section 7) and equal karts have no closing speed except boost and drift.
  Two cheap remedies were measured and rejected (section 13.10). What would move it is a wider pace spread between drivers, which makes the order less frozen and the strongest driver stronger (the calibration pass narrowed it on purpose to stop four drivers winning everything): a design decision, not a bug.
* **Tex Rivers wins least** (1 of 100, 2 of 100 Legendary) and Imani Reed next: Tex because defending costs him pace (his trade-off), Imani because a closer who holds back early cannot make the places up when passing is this rare. All twelve drivers win across independent samples.
* **Blame is deliberately conservative**: between a third (analytic races) and a half (native races, where the first-lap crowd produces chains) of the incidents of class meaningful or worse are ambiguous (held lines, mutual convergence, pile-ups). On labelled synthetic families the right kart is blamed, or nobody, in 97–100 % and the wrong kart in 0.5 %; on real races there is no ground truth.
* **The hazard rule changes how every AI kart meets a hazard** (it now arrives after the hazard has retracted when it cannot leave in time). It cost no pace in 40 races and removed two thirds of the strikes, but it is a change in the baseline AI behaviour, not only in the rivalry.
* **The analytic harness has no solid walls**: contact and wall numbers there are indicative; the native matrix (one seed, 25 races) is the evidence for walls and Bullet.
* **Kart table, per-track balance, weather and the Frostfire Run difficulty** are unchanged open points of the calibration pass.
* No pit stops, Kart Condition, damage, fuel or tyres were touched; none exist in this checkout.

## 16. Daniel's playtest checklist

1. Warm-Up: still approachable? Do you see AI racers brush and race each other (about two incidents per race)?
2. Opening Act: casual but real? Do the AI fight each other?
3. Headliner: a proper race? About two grudges a race will form somewhere in the field; do the drivers feel different (Mika and Jax bold, Kira clean, Tex hard to pass, Sage patient)?
4. Encore: does it demand real driving? Is it too easy for a flawless run (the ghost says 60 % wins at 1.4 %)?
5. Legendary: genuinely challenging but beatable? Record three races on Iron Chorus and three elsewhere with `--record-pace` and read your H.
6. Hit an AI racer clearly (a push that costs it a place) and race on: does it defend a little harder and attack you sooner over the next laps (it should, not instantly, and not by ramming)? Does a clean pass seem to settle it?
7. Watch the AI against the AI around P4–P10 on lap 5: do grudges between AI racers show as firmer defence and earlier attacks, never as ramming?
8. Is any retaliation unfair or does anything feel like cheating (a squeeze toward a hazard you could not avoid, a kart that dives across the track at you, a driver that throws its race away)? Report track, difficulty and seed.
9. To watch a rivalry on purpose: `./tools/defold run --boot race --difficulty legendary_set --track iron_chorus --race-seed 918273 --rival jax_monroe:mika_blaze:80` (any two driver ids), and `riff_racers.rivalry` over the Automation Bridge (`./tools/defold run --bridge ...`).
10. Do repeated races on the same track feel different? Do you understand why you won or lost?

## 17. Reproducing

```sh
# unit and behaviour tests (also part of ./tools/validate)
python3 tools/validation/run_lua.py tests/rivalry.lua
python3 tools/validation/run_lua.py tests/revenge.lua
# one full race with its rivalry story, a preset grudge, and the system switched off (the previous behaviour)
python3 tools/validation/run_luajit.py tests/ai_race.lua iron_chorus legendary_set 1907 - report
python3 tools/validation/run_luajit.py tests/ai_race.lua iron_chorus legendary_set 731 - preset=jax_monroe:mika_blaze:60
python3 tools/validation/run_luajit.py tests/ai_race.lua iron_chorus legendary_set 731 - rv:enabled=0,set:hazard_wait_time=0
# matrices and tables
CAL_OUT=build/evidence/rivalry python3 tools/validation/ai_matrix.py run --tag mine --tracks all --difficulties headliner,legendary_set --seeds 1000,1001,1002 --options "preset=tex_rivers:zoe_volt:55"
CAL_OUT=build/evidence/rivalry python3 tools/validation/ai_matrix.py summary mine --by-track
# native, full distance, with the profiler
./tools/defold build --output build/qa-rivalry
RIFF_PROJECT_FILE=$PWD/build/qa-rivalry/game.projectc xvfb-run -a python3 tools/validation/race_polish.py build/qa-rivalry/engine/x86_64-linux/dmengine --seeds 731 --workers 5 --output build/evidence/rivalry-native/full
```

## Visual reactions (read only)

[Character reactions](character-reactions.md) read this module's output (`race_incident` with its conservative blame, and the grudge level of a pair) to choose a gesture for a driver: a blamed contact, a hard collision, a duel. They never write a grudge value, a bond, a decision parameter or a kart state. The six reaction relationships are the same six pairs as `rivalry.json -> seeds` (a validator keeps them identical) and are creative drafts.
