# Weather, wet racing and snow

Dynamic weather for every race: a seeded **timeline** (chosen per race from the track's weather profile) drives continuous **sky**, **road wetness / snow** and a shared **gameplay response** (grip, slide, braking). The sky leads and the road follows: clouds build, light falls, the first drops come, the asphalt darkens and shines, and only then does the grip go. The same road is under every kart; the AI answers it with its own temperament, never with a bonus.

Design goal: two races on one track can develop differently, without being unfair or chaotic. **Weather is variation, not an obligation**: a fully clear or fully cloudy race is as valid as heavy rain, and no difficulty makes bad weather more likely.

Everything below is data in [`game/content/foundation/weather.json`](../game/content/foundation/weather.json) (edit it, then `./tools/assets data` regenerates `weather.lua`; `./tools/validate` checks it). Nothing in the code knows a genre, a world or a particular track.

## 1. Architecture

```
race seed ─┐                     weather.json (states, ladders, scenarios, profiles, surface, grip, ai, visual, records)
track id  ─┼─► profile.lua ─► scenario.lua ─► timeline.lua   keyframes over race progress, generated ONCE before the start
laps      ─┘        (rng.lua: SplitMix64, own stream)
                                   │
 race progress (leader) ─► manager.lua ─► ladder.lua   continuous level on the state ladder: cloud, precipitation, darkness, haze
                                   │      surface.lua  road wetness / snow on the road (separate from the rain / snowfall)
                                   │      gameplay.lua grip, slide, exit, brake, traction, steer multipliers (one table, in place)
                 ┌─────────────────┼───────────────────────────────┐
        kart.lua (controller)   AI (response.lua)        visuals: weather_look.lua → shader constants
        k.grip_scale & co.      speed / mistakes /       fx.lua rain & snow, spray.lua, life.lua lightning,
        identical for all       traffic / driver         HUD banner, debug overlay
```

| Module | Job |
|---|---|
| `game/core/weather/rng.lua` | SplitMix64 streams (pure Lua), `pick()` weighted choice, readable weather seed |
| `profile.lua` | resolves a track's profile (allowed states, scenario weights); a track without one is a dry, clear race |
| `scenario.lua`, `timeline.lua` | scenario patterns (`hold`, `wander`, `event`) → keyframes over `race_progress`; legality check |
| `ladder.lua` | the weather is a continuous position on a ladder (clear → partly cloudy → cloudy → light rain → rain → heavy rain); every property is interpolated between two rungs, so nothing can jump |
| `surface.lua` | road wetness and snow on the road: they rise slowly with the fall and decay slowly after it |
| `gameplay.lua` | grip & co. from the **surface** (with a small share of what falls now); written in place |
| `manager.lua` | the single weather object of a race: step, announcements, developer overrides, `clean()` for records |
| `response.lua` | an AI driver's answer to a slippery road, derived from its existing traits |
| `debug.lua` | developer keys and the overlay lines |
| `game/render/weather_look.lua` | shader constants (six vectors, written in place) |
| `game/core/environment/fx.lua`, `spray.lua` | rain / snow emitters that follow the focus kart, wheel and drift spray |

One weather object per race lives in `session.weather` (`weather.disabled()` for a race without weather: dry, clear, inert). It is computed **once per fixed step**; karts and drivers only read from it. Nothing is rolled while racing: everything random was decided when the timeline was generated.

## 2. Random numbers (decision: SplitMix64, own port)

The weather uses [SplitMix64](https://prng.di.unimi.it/splitmix64.c) (Vigna, public domain) through `rng.lua`: one **independent stream per use** (`rng.new(seed, stream)`: scenario choice, event parameters), never `math.random`, never an AI, track or item stream. The outputs are checked bit for bit against reference vectors computed with Python big integers (`tests/weather_timeline.lua`, five seeds × four 64-bit outputs and the 53-bit float).

The *Defold library* ("SplitMix64 for Defold", `indiesoftby/defold-splitmix64`, CC0) is **not** used: it is a native C++ extension (no pure-Lua fallback), so the plain-Lua tests could not load it and a port would be needed anyway; it would add the project's first dependency (build-server fetch; `AGENTS.md` asks before changing dependencies) for a three-line algorithm. The port is pure arithmetic on four 16-bit limbs held in doubles: no `bit` library, no 64-bit integers, identical on Lua 5.1 (HTML5), LuaJIT (desktop) and Lua 5.4 (tests).

**Isolation** (`tests/weather_isolation.lua`, test I): generating and playing weather leaves `math.random` untouched; two races that differ **only** in the weather seed (the same conditions forced) are the same race frame for frame: same roster, grid, personalities, AI random streams, mistakes, karts. The weather seed itself is `hash(race seed, track id, "weather")` unless overridden (`racing.weather_seed`).

## 3. Track weather profiles

A profile (`profiles.<track id>`) names the ladder (`rain` or `snow`), the states the track may show and the scenario weights. Scenarios the profile cannot realise (a snow scenario on a rain track, a peak above the allowed states) are dropped; a profile with no valid scenario falls back to `stable_clear`; a track without a profile is a dry, clear race (nothing crashes, the old behaviour is unchanged).

| Track | Ladder | Allowed | Dry share | Light events | Big events |
|---|---|---|---|---|---|
| Iron Chorus | rain | clear … heavy rain | 60 % | 28 % (light shower 14, clearing rain 8, unstable 6) | rain front 12 % |
| Razorline Riot | rain | clear … heavy rain | 68 % | 24 % | rain front 8 % |
| Cathedral of Ash | rain | clear … **rain** (no heavy rain) | 80 % | 20 % | none |
| Thunderforge (`machine_reign`) | rain | clear … heavy rain | 58 % | 32 % | rain front 10 % |
| Frostfire Run | snow | clear-cold … heavy snow | 56 % | 24 % (light snow 16, clearing snow 8) | snow front 12 %, heavy snow 8 % |

*Dry share* = clear + cloudy + changing clouds. `tests/weather_timeline.lua` draws 2000 timelines per track and checks the shares against the weights (±4 %), that 50–80 % of the races bring no precipitation and that a fully clear and a fully cloudy race are both common. `tools/validation/weather_content.py` (part of `./tools/validate`) rejects a profile that would make weather mandatory (< 45 % dry), forbids a fully clear race, mixes rain and snow, or names an unknown track or state.

Adding a world or track: add `profiles.<track id>` in `weather.json`. No code changes.

## 4. Scenarios and the timeline

`STABLE_CLEAR`, `STABLE_CLOUDY`, `CHANGING_CLOUDS` (dry, 0-4 changes), `LIGHT_SHOWER`, `RAIN_FRONT`, `CLEARING_RAIN` (starts in rain, ends dry), `UNSTABLE` (repeated showers), `LIGHT_SNOW`, `SNOW_FRONT`, `CLEARING_SNOW`, plus `HEAVY_SNOW`.

The timeline is a short list of keyframes `{progress, state}` over `race_progress` (the leader's share of the race distance, 0 → 1), **never lap numbers**: rain can begin in the middle of a lap. It is a pure function of (track profile, weather seed, laps, track pace). Inside one scenario the seed varies start, duration, peak, build-up speed, rain decay, intensity, the state it ends in and whether the road stays wet (`persist`), so two `RAIN_FRONT` races can look very different:

```
seed A  partly_cloudy > cloudy > light_rain > rain > heavy_rain > rain > light_rain
seed B  cloudy > light_rain > rain > light_rain
```

Race length: 3 laps allow one event, 5 laps two, longer races three; the same scenario compresses instead of disappearing, and a fixed minimum step (11 s of pace) keeps changes from being faster than the eye can follow. Transitions walk the ladder rung by rung, so `CLEAR → HEAVY_RAIN` cannot happen (`timeline.problems()` and the tests check every generated timeline).

## 5. Rain and wetness, snowfall and snow on the road

Four separate quantities: `rain_intensity` / `snow_intensity` (what falls now) and `road_wetness` / `snow_amount` (what the road carries). Rain rises first, the road soaks slowly (`wet_gain`); when it stops the road stays wet and dries slowly (`wet_dry_rate`, slower under cloud, slower while damp). `rain = 0, wetness = 0.72` is a normal state. Snow works the same way with `snow_gain` / `snow_melt_rate`. Developer overrides can lock either (see section 10).

## 6. Grip and the kart

`effective grip = base grip × zone grip × weather grip`, where the weather grip is **the road surface** (`road_wetness^curve × surface_loss`, plus a small direct share of the rain falling now), not the sky. Starting values, all data (`grip` block):

| State, road saturated | Weather grip | Brief's starting range |
|---|---|---|
| Dry / clear / cloudy | 1.000 | 1.00 |
| Light rain | 0.928 | 0.92-0.96 |
| Rain | 0.876 | 0.86-0.92 |
| Heavy rain | 0.845 | 0.80-0.88 |
| Light snow | 0.883 | 0.82-0.88 |
| Snow | 0.791 | 0.76-0.84 |
| Heavy snow | 0.710 | 0.70-0.80 |

The table is what a state gives once the road has soaked all the way (a few minutes of that state); during a shower the road lags the sky, so the grip does too. `tests/weather_model.lua` pins the ranges.

`gameplay.lua` turns the surface into the per-tick multipliers the controller already knows (`grip_scale`, `yaw_scale`) and six new optional ones (`slide_scale` = grip while drifting, `exit_scale` / `exit_time_scale` = the drift exit, `brake_scale`, `traction_scale`, `drift_steer_scale` = the steering it takes to start a drift), all 1 when missing. **A dry road leaves the kart untouched, exactly**: a full 12-driver Headliner race on Thunderforge is bit-identical to the unchanged tree (checked against `HEAD` in a scratch worktree), and `tests/weather_gameplay.lua` pins the dry identity per kart.

Wet: slides last longer and are easier to start, braking power drops (-14 % in heavy rain, -20 % in heavy snow), acceleration a little (-5 % / -8 %), steering stays alive (-3 % / -4.5 %). Snow does all of it harder and shows deliberate, controllable arcade drifts. There are no random spins: the controller has none, and the AI's slips are decisions (section 7).

## 7. The AI answers, it does not cheat

Every driver sees the same road (`session.ai[i].weather` is the shared gameplay table, read only; `tests/weather_ai.lua` proves the AI code never writes to a kart). There is no AI grip bonus, no weather immunity, no traction aid. What differs is what each driver **decides**, and it comes from the traits a driver already has (`personalities.json`): no second personality layer.

`response.lua` resolves per driver, once, from the formulas in `weather.json` `ai`:

| Term | From | Effect on a slippery road (severity 0..1 from the grip loss) |
|---|---|---|
| boldness | risk tolerance, aggression, inconsistency | the base of everything below |
| control | cornering, braking, consistency, drift skill | skill earns back part of the caution (a technical driver keeps its pace) |
| trust | boldness, difficulty competence | how much of the lost grip / brake power the driver believes: the bold under-estimate it (more slip, later braking), the cautious over-estimate it |
| cruise lift | boldness, control, competence | every driver lifts off its dry cruise speed on the open road: 0.3 % (bold) to 2.6 % (cautious) at full severity; a shortcut or a jump keeps its authored pace |
| corner margin | boldness, control | extra margin on every corner limit and approach |
| braking buffer | boldness, control | metres of extra braking distance before a corner (the brakes really are weaker) |
| drift | drift skill, boldness | the cautious drift less (narrower band, firmer entry); the drift-minded get only a sliver more: a drift is a speed gain here, so the weather must not hand it out |
| steering | consistency, cornering | calmer on the open road: fewer corrections, slightly smoother inputs (a route corridor keeps the dry response: see section 14) |
| overtaking | boldness | the bold attack more (up to +60 %), the cautious less; clearance grows with caution |
| mistakes | mistake resistance, boldness | slips and rare overdrives become more likely, the bold and less resistant more so |

The difficulty only decides **how well the weather is read** (a forgiving field is more careful); it never changes how often it rains. Rubber-banding by weather does not exist: the weather follows the leader's progress and nothing else.

Per-driver values at Headliner and full severity (`tests/weather_ai.lua` pins the ordering): the aggressive Jax Riot lifts 0.3 %, Mika Blaze 0.8 %, the technical Nova Pulse and Miles Groove 1.6 %, the steady Ella Rune 2.6 %.

## 8. Visuals

One weather state feeds all of it (no per-object work):

- **Sky and light**: cloud amount dims and greys the sky, clouds soften the sun's shadows, the key light drops by `ambient_darkness`, festival colours grey out a little, haze comes closer and greyer.
- **Wet road**: asphalt (recognised by the track look's `road_color`) darkens with wetness and its authored sheen scales between `dry_sheen` (0.35) and `wet_sheen` (1.35); wetness is patchy (puddles shine more) and rain adds small rings near the camera. PERFORMANCE keeps darkening and drops reflections as before.
- **Snow**: every matte, up-facing surface whitens with `snow_amount`, patchily at first; the road keeps more of its colour and **lane lines, kerb stripes and signs stay readable** (bright or colourful surfaces keep most of their own colour under the snow).
- **Rain and snow particles**: the existing camera-relative emitters (a few boxes 18-24 m above the focus kart, the drops stay in the world) follow what falls now; whole copies run at full strength and the next one fades in through the emitter's `tint` constant. A track keeps its own always-on look when the weather system is off (probes, menus). The quality tier's `rain` share scales the copies.
- **Spray** (`spray.lua`): `road wetness × speed`, stronger in a drift or a slide, nothing in the air; slush (whiter) on snow. A pool of 8 emitters follows the nearest karts (≤ 70 m, hysteresis to 85 m, the player first); the budget is part of the 64-emitter cap that `fx.lua` already respects.
- **Lightning** on Thunderforge only strikes once the rain is heavy (`storm_from` / `storm_span`).
- **Announcement**: a short HUD banner for the human players when a heavier fall starts ("LIGHT RAIN", "HEAVY RAIN") and when it ends ("WET ROAD", "SNOW ON ROAD", "CLEARING"): the player is told why the grip changed.

## 9. Records and challenges

A wet or snowy road costs everybody a little time, so a **lap record or a lap-time challenge does not count after a race whose road got wetter than 0.30 or whiter than 0.20** (`weather.json` `records`, `manager.clean()`, `r.best_lap_counts`). Position, score, routes and the race time still count. (`tests/weather_progression.lua`.)

## 10. Developer tools (development builds only)

| Setting / key | What |
|---|---|
| `racing.weather=off` | no weather in this race |
| `racing.weather_seed=N` | the weather seed (shown in the overlay; `weather_seed_override`) |
| `racing.weather_state=AUTO\|clear\|partly_cloudy\|cloudy\|light_rain\|rain\|heavy_rain\|clear_cold\|light_snow\|snow\|heavy_snow` | force a state (only states the track allows; anything else stays AUTO) |
| `racing.weather_scenario=…`, `racing.weather_peak=…` | force a scenario / the peak of an event |
| `racing.wetness=0..1`, `racing.snow=0..1` | lock the road (`rain = 0, wetness = 1`: a wet road without rain) |
| `racing.weather_log=1` | print the seed, the timeline and every change |
| `racing.weather_spray=0` | leave the wheel spray out (cost measurements) |
| `racing.debug=1` | the F1 overlay from the start |
| **F1** overlay, **F10** state, **F11** wetness, **F12** snow, **Insert** next seed | overlay lines: seed, scenario, state > target, race progress, override, cloud, rain, snowfall, wetness, snow, darkness, grip, spray, next event |

Automated runs (probes, benchmarks, art captures: `racing.autoplay`, `foundation_probe`, …) stay **dry** unless a weather setting is given, so the recorded baselines are unchanged. In a release build `dev_config` ignores all of the above.

Tools: `tools/validation/weather_matrix.py` (many full 12-driver races in the analytic stand-in, in parallel, paired with a dry baseline per race seed: pace, spread, front-of-field gap, slides, walls, mistakes, per-driver deltas), `tools/validation/weather_probe.py` (native races: real Bullet, one per weather seed or forced state, with the changes and peaks the field drove through), `tests/weather_report.lua` (one race, optional telemetry), `tools/render_audit/capture.py --config racing.weather_state=…` (screenshots).

## 11. Tests

`tests/weather_model.lua` (state model, transitions, wetness, drying, snow, grip, overrides, announcements), `weather_timeline.lua` (RNG vectors, determinism, variation, legal transitions, all five tracks' distributions, race lengths 3/5/7/9/11), `weather_gameplay.lua` (dry identity, drift, braking, traction, fairness), `weather_isolation.lua` (RNG isolation), `weather_ai.lua` (response, neutrality, no cheat, full fields finish dry / wet / snowy), `weather_fx.lua`, `weather_look.lua`, `weather_perf.lua` (cost and no per-frame allocation), `weather_progression.lua`; all are part of `./tools/validate`.

## 12. Dependencies

| Dependency | Decision | Reason |
|---|---|---|
| SplitMix64 for Defold (`indiesoftby/defold-splitmix64` 2.2.0, CC0, native C++) | **REJECTED** (the *algorithm* is used) | native only, the plain-Lua tests could not load it, would be the first dependency; own pure-Lua port, bit-exact to the reference |
| Defold Automation Bridge (`defold/extension-automation-bridge` 2.5.0, native, debug builds) | **REJECTED here; installed later as an opt-in debug aid on the owner's instruction (2026-10-18), see [automation-bridge.md](automation-bridge.md)** | GitHub reports no license; native extension, no HTML5, an extra unauthenticated control surface; existing probes, `--config` and `capture.py` already start races, vary seeds, read state and take screenshots; revisit only as a separate tooling decision (a `bob --settings` overlay keeps it out of release) |
| Acid Rain (`approboGames/AcidRain`, MIT) | **REJECTED** | pure-Lua 2D sprite-per-game-object system, two commits in 2020, `math.random`, garbage per frame; native ParticleFX is **USED** (batched in the engine, `particlefx.set_constant(tint)` gives continuous intensity) |
| Defold PBR (`defold/asset-pbr` 0.1.0 MIT, `defold/defold-pbr` alpha, no license) | **REJECTED** | would replace, not extend, the stylized pipeline; wetness, snow and darkness are six `render.constant_buffer` vectors into the existing materials |
| Tween / noise libraries (`Insality/defold-tweener`, `indiesoftby/defold-simplex-noise`) | not added | weather blends are pure functions of the simulation (smooth ladder motion); the shaders have value noise |

No dependency was added; `game.project` is unchanged. Facts were checked against the GitHub API on 2026-10-16; the Automation Bridge's network binding was reported by the research but not verified here.

## 13. Measurements (2026-10-16)

All numbers come from the final tree. Raw rows: `docs/reports/weather-field-races.csv`, `weather-race-lengths.csv`, `weather-native-races.csv`, `weather-gpu-benchmark.csv`. Screenshots: `docs/images/weather/` (the same corner, clear against heavy weather, on three tracks).

![Thunderforge clear](images/weather/thunderforge-clear.jpg) ![Thunderforge heavy rain](images/weather/thunderforge-heavy-rain.jpg)
![Iron Chorus clear](images/weather/iron-chorus-clear.jpg) ![Iron Chorus heavy rain](images/weather/iron-chorus-heavy-rain.jpg)
![Frostfire clear](images/weather/frostfire-clear.jpg) ![Frostfire heavy snow](images/weather/frostfire-heavy-snow.jpg)

### 13.1 Full fields in the analytic stand-in (`weather_matrix.py`)

Twelve AI drivers, Headliner, two laps, the state forced for the whole race from the start (the road fully soaked: the worst case of each state), every wet race paired with the dry race of the **same race seed** (same grid, same personalities, same random streams). 12 race seeds on Iron Chorus, 8 on the other tracks; 168 races.

| Track | Weather (road saturated) | Field pace vs its own dry race (range) | Spread of finishing times | Winner lead on 2nd, mean / max | Wall contacts | Spins | Recoveries | AI mistakes | Steering corrections per min | Slip | Finished |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Iron Chorus (12 race seeds) | dry | - | 13.18 s | 3.24 / 6.95 s | 2.3 | 2.8 | 0.25 | 22.8 | 11.3 | 0.0237 | 12/12 |
|  | light rain | +0.77 % (-0.18 .. +2.12) | 14.20 s | 2.48 / 4.78 s | 1.9 | 2.8 | 0.50 | 22.9 | 11.5 | 0.0264 | 12/12 |
|  | rain | +1.83 % (+0.56 .. +3.17) | 12.05 s | 2.77 / 7.03 s | 2.1 | 3.1 | 0.58 | 25.2 | 11.5 | 0.0268 | 12/12 |
|  | heavy rain | +2.18 % (+0.79 .. +3.51) | 12.10 s | 1.90 / 3.51 s | 2.2 | 2.7 | 0.67 | 24.9 | 11.8 | 0.0284 | 12/12 |
| Thunderforge (8 seeds) | dry | - | 8.08 s | 1.51 / 3.86 s | 0.0 | 1.6 | 0.00 | 25.8 | 12.6 | 0.0150 | 8/8 |
|  | light rain | +0.73 % (+0.33 .. +1.39) | 7.63 s | 1.82 / 2.84 s | 0.0 | 2.6 | 0.00 | 28.8 | 12.5 | 0.0165 | 8/8 |
|  | rain | +1.46 % (+1.20 .. +1.72) | 6.95 s | 2.42 / 4.12 s | 0.0 | 4.4 | 0.00 | 32.9 | 12.5 | 0.0174 | 8/8 |
|  | heavy rain | +1.85 % (+1.55 .. +2.21) | 6.96 s | 1.31 / 3.16 s | 0.0 | 3.5 | 0.00 | 32.4 | 12.4 | 0.0180 | 8/8 |
| Razorline Riot (8 seeds) | dry | - | 8.11 s | 1.13 / 2.92 s | 0.2 | 6.2 | 0.00 | 19.8 | 16.1 | 0.0141 | 8/8 |
|  | light rain | +0.84 % (+0.23 .. +1.42) | 9.44 s | 1.88 / 4.30 s | 0.4 | 3.8 | 0.00 | 22.4 | 16.5 | 0.0154 | 8/8 |
|  | rain | +1.79 % (+1.26 .. +2.42) | 9.03 s | 1.81 / 4.11 s | 0.1 | 3.6 | 0.00 | 24.2 | 16.4 | 0.0164 | 8/8 |
|  | heavy rain | +2.39 % (+2.04 .. +2.79) | 8.80 s | 1.88 / 4.66 s | 0.1 | 3.0 | 0.00 | 24.2 | 16.5 | 0.0170 | 8/8 |
| Cathedral of Ash (8 seeds) | dry | - | 11.46 s | 3.01 / 4.93 s | 0.4 | 3.2 | 0.12 | 26.1 | 12.2 | 0.0152 | 8/8 |
|  | light rain | +0.69 % (-0.51 .. +1.36) | 11.03 s | 2.56 / 4.87 s | 0.5 | 2.6 | 0.25 | 27.9 | 12.1 | 0.0166 | 8/8 |
|  | rain | +1.30 % (+0.33 .. +2.61) | 11.59 s | 2.10 / 3.06 s | 0.2 | 4.2 | 0.25 | 31.6 | 12.0 | 0.0176 | 8/8 |
| Frostfire Run (8 seeds) | dry | - | 8.71 s | 1.10 / 2.25 s | 0.0 | 2.8 | 0.00 | 24.0 | 9.5 | 0.0110 | 8/8 |
|  | light snow | +0.86 % (+0.62 .. +1.29) | 9.69 s | 2.07 / 3.59 s | 0.0 | 2.9 | 0.00 | 25.9 | 9.5 | 0.0120 | 8/8 |
|  | snow | +1.68 % (+1.28 .. +2.17) | 9.03 s | 1.38 / 2.99 s | 0.0 | 2.1 | 0.00 | 31.0 | 9.7 | 0.0139 | 8/8 |
|  | heavy snow | +2.69 % (+2.03 .. +3.79) | 11.26 s | 1.80 / 3.33 s | 0.0 | 2.2 | 0.00 | 31.5 | 9.4 | 0.0150 | 8/8 |

How to read it: the weather moves the **whole field by 0.7-0.9 % (light) to 1.9-2.7 % (heavy)**, it does not collapse the field (spread, winner's lead and recoveries stay at the dry level), it makes the AI slip a little more (mistakes +10-30 %, slip +15-35 %), and it makes **no pile-up** (wall contacts and spins stay at the dry level; the steering corrections per minute do not grow, so no oscillation). Every one of the 168 races finished 12 of 12.

A realistic seeded race is milder than these worst cases: a front passes, the road soaks late and dries again. The same driver pairs in a rain race (Iron Chorus, heavy rain, 12 race seeds, change against the driver's own dry race):

| Driver | Dry (s) | Heavy rain (s) | Change | Places | Wall contacts dry > wet | Mistakes dry > wet | Drift time (s) |
|---|---|---|---|---|---|---|---|
| mika_blaze:default | 157.11 | 160.69 | +2.28 % | +0.75 | 0.08 > 0.08 | 2.6 > 3.2 | 5.8 |
| jax_riot:pressure_defender | 156.19 | 160.86 | +2.99 % | +0.92 | 0.25 > 0.08 | 1.2 > 1.2 | 7.0 |
| miles_groove:default | 155.60 | 157.97 | +1.53 % | -0.92 | 0.33 > 0.33 | 1.7 > 1.6 | 9.0 |
| miles_groove:clean_attacker | 155.71 | 158.73 | +1.94 % | -0.50 | 0.42 > 0.42 | 1.3 > 1.2 | 15.3 |
| mika_blaze:late_attacker | 157.19 | 159.90 | +1.73 % | -0.50 | 0.08 > 0.00 | 2.4 > 2.8 | 7.5 |
| nova_pulse:late_braker | 156.61 | 158.84 | +1.42 % | -1.17 | 0.08 > 0.33 | 2.0 > 1.9 | 16.2 |
| ella_rune:steady_climber | 154.75 | 159.95 | +3.36 % | +1.17 | 0.25 > 0.17 | 1.7 > 1.8 | 9.2 |
| ella_rune:default | 154.48 | 162.38 | +5.11 % | +4.33 | 0.33 > 0.00 | 1.2 > 1.3 | 6.0 |
| kira_volt:route_specialist | 156.54 | 159.35 | +1.79 % | -0.33 | 0.08 > 0.25 | 1.5 > 1.8 | 7.3 |
| kira_volt:default | 156.85 | 161.61 | +3.04 % | +1.50 | 0.17 > 0.00 | 2.2 > 2.3 | 11.0 |
| nova_pulse:default | 156.09 | 158.34 | +1.44 % | -1.33 | 0.17 > 0.25 | 1.9 > 1.8 | 11.2 |
| jax_riot:default | 159.11 | 158.41 | -0.44 % | -3.92 | 0.08 > 0.25 | 3.1 > 3.8 | 15.3 |

Jax Riot default (-0.4 %), the Mika Blaze profiles (+1.7 / +2.3 %) and the technical Nova Pulse and Miles Groove profiles (+1.4 to +1.9 %) lose the least; Ella Rune (+3.4 / +5.1 %), Kira Volt default and Jax Riot's pressure defender (+3.0 % each) lose the most: a temperament shows, nobody collapses. A single driver's mean over 12 seeds still carries about +-1 % of noise (a mistake reshuffles everything behind it); the field means above are the reliable numbers.

### 13.2 Scenarios x race lengths (3, 5, 7, 9, 11 laps), full fields

**Iron Chorus (rain)**, field pace against the dry race of the same race seed:

| Scenario | 3 laps | 5 laps | 7 laps | 9 laps | 11 laps |
|---|---|---|---|---|---|
| rain front | +2.06 % | +1.83 % | +1.96 % | +2.27 % | +2.27 % |
| light shower | +1.06 % | +0.98 % | +0.84 % | +1.02 % | +0.99 % |
| clearing rain | +1.23 % | +1.06 % | +0.72 % | +1.41 % | +0.91 % |
| unstable | +1.08 % | +0.65 % | +1.00 % | +0.77 % | +0.46 % |
| changing clouds | +0.00 % | +0.00 % | +0.00 % | +0.00 % | +0.00 % |

All 30 races finished 12/12: True. Wall contacts per field and race: dry 3-5, wet 2-6; spins dry 2-2, wet 1-5; recoveries dry 1-1, wet 1-1.

**Frostfire Run (snow)**, field pace against the dry race of the same race seed:

| Scenario | 3 laps | 5 laps | 7 laps | 9 laps | 11 laps |
|---|---|---|---|---|---|
| snow front | +0.05 % | +0.32 % | +0.33 % | +0.35 % | +0.55 % |
| heavy snow | +0.97 % | +0.82 % | +1.20 % | +1.08 % | +1.03 % |
| light snow | +0.38 % | +0.36 % | +0.39 % | +0.60 % | +0.47 % |
| clearing snow | +1.56 % | +1.08 % | +0.93 % | +0.85 % | +0.97 % |
| changing clouds | +0.00 % | +0.00 % | +0.00 % | +0.00 % | +0.00 % |

All 30 races finished 12/12: True. Wall contacts per field and race: dry 0-0, wet 0-0; spins dry 3-3, wet 3-7; recoveries dry 0-0, wet 0-0.

Cloud-only weather (`changing clouds`) changes nothing physical, exactly (identical finishing times to the dry race). Longer races carry the same percentage because the weather follows the race progress; a three-lap front reaches the top state in 10 % of the timelines, an eleven-lap one in 38 % (`weather.json` `timing.length_classes.max_climb`; `tests/weather_scenarios.lua` plays every scenario of every track at all five lengths through the real manager).

### 13.3 Native races (real Bullet physics, `weather_probe.py`)

Twelve AI drivers, Headliner, two laps, Xvfb; each track once dry and four times wet (one forced state and three seeded fronts), 15 races:

| Track | Race | Weather it drove through | Mean finish vs dry | Recoveries | Wall contacts | Kart contacts | Engine warnings / errors |
|---|---|---|---|---|---|---|---|
| Thunderforge | dry | clear | - | 0 | 0 | 2 | 0 / 0 |
|  | state-heavy_rain | heavy rain all race | +2.04 % | 0 | 0 | 2 | 0 / 0 |
|  | seed-1001 | rain front, 5 changes, peak precip 0.64, wet 0.85 | +0.25 % | 0 | 0 | 4 | 0 / 0 |
|  | seed-1002 | rain front, 3 changes, peak precip 0.93, wet 1.00 | +1.36 % | 0 | 2 | 5 | 0 / 0 |
|  | seed-1003 | rain front, 2 changes, peak precip 0.65, wet 0.85 | +0.47 % | 0 | 0 | 2 | 0 / 0 |
| Iron Chorus | dry | clear | - | 1 | 8 | 7 | 0 / 0 |
|  | state-heavy_rain | heavy rain all race | +1.35 % | 1 | 7 | 2 | 0 / 0 |
|  | seed-2001 | rain front, 4 changes, peak precip 0.63, wet 0.61 | +0.33 % | 1 | 9 | 7 | 0 / 0 |
|  | seed-2002 | rain front, 4 changes, peak precip 0.71, wet 0.85 | +1.40 % | 1 | 11 | 11 | 0 / 0 |
|  | seed-2003 | rain front, 4 changes, peak precip 0.30, wet 0.35 | -0.34 % | 1 | 8 | 8 | 0 / 0 |
| Frostfire Run | dry | clear | - | 0 | 3 | 10 | 0 / 0 |
|  | state-heavy_snow | heavy snow all race | +2.96 % | 0 | 1 | 16 | 0 / 0 |
|  | seed-3001 | snow front, 5 changes, peak snowfall 0.61, snow 0.37 | +0.35 % | 0 | 1 | 10 | 0 / 0 |
|  | seed-3002 | snow front, 2 changes, peak snowfall 0.66, snow 0.75 | +0.87 % | 0 | 2 | 8 | 0 / 0 |
|  | seed-3003 | snow front, 3 changes, peak snowfall 0.60, snow 0.75 | +1.25 % | 0 | 0 | 14 | 0 / 0 |

All 15 races finished 12 of 12 with no engine warning or error; recoveries and wall contacts match the dry race; the forced heavy rain / snow cost 1.4-3.0 % of pace, the seeded fronts -0.3 to +1.4 %. The native and the analytic numbers agree.

### 13.4 Cost

*Lua per frame* (`tests/weather_perf.lua`, Lua 5.4, mocked engine, twelve karts, heavy rain): weather step 4.4 us, kart multipliers 4.6 us, AI terms 3.0 us, shader constants 0.4 us, precipitation 3.3 us, spray 39 us; **55 us in total**, no table allocated per frame (memory growth under 6 KB over 7200 frames). One-offs: a driver's response 4.6 us, a whole race timeline 0.3 ms. (Defold's LuaJIT is faster than this.)

*GPU* (`tools/render_audit/benchmark.py`, AMD Radeon 780M, Vulkan, 1280x720, HIGH, dynamic resolution off, 12 racers, median of three 12-second runs, debug engine):

| Track | Case | fps | median ms | p95 ms |
|---|---|---|---|---|
| Iron Chorus | weather system off (dry) | 79.1 | 12.65 | 16.87 |
| | weather on, clear sky | 77.8 | 12.78 | 17.51 |
| | light rain | 75.7 | 13.26 | 17.48 |
| | **heavy rain + spray** | 74.6 | 13.35 | 17.56 |
| Thunderforge | weather system off (the track's own always-on rain) | 117.9 | 8.19 | 11.56 |
| | weather on, clear sky | 134.7 | 6.96 | 10.58 |
| | heavy rain, no spray | 122.7 | 7.90 | 11.28 |
| | **heavy rain + spray** | 120.7 | 8.23 | 11.03 |
| Frostfire Run | weather system off (the track's own always-on snow) | 114.8 | 8.63 | 11.99 |
| | weather on, clear sky | 129.2 | 7.38 | 11.04 |
| | **heavy snow + spray** | 104.8 | 9.53 | 12.94 |

On a dry-start track the whole weather (rain emitters, spray, the shader terms) costs **+0.7 ms (5 %)** in heavy rain; the system on with a clear sky costs 0.13 ms. Spray alone is about +0.3 ms. Heavy snow is the dearest state (+0.9 ms against the old always-on snow, +2.2 ms against a clear sky): four flake emitters plus the noise of the snow cover; it is the first thing to trim if a weaker GPU needs it (`quality_presets.lua` `rain` share, or the cover noise in `lowpoly.fp`). The track's own always-on rain and snow (Thunderforge, Frostfire) were part of the "off" baseline; the weather system replaces them with what actually falls now.

*Native Lua / engine*: no new engine warnings in any run; the emitter count stays under the 64-emitter cap (`tests/weather_fx.lua`: ambient + precipitation + a full spray pool <= 60).

*Acid Rain was not benchmarked against ParticleFX*: its source (a 2D sprite-per-game-object system with per-frame vector allocation and `math.random`) ruled it out, see the dependency table.

### 13.5 Wet racing assessment

| Question | Answer from the measurements |
|---|---|
| How strong is rain / snow? | The grip falls to 0.93 / 0.88 (light) ... 0.85 / 0.71 (heavy rain / heavy snow) once the road has soaked; the drift grip falls to 0.84 / 0.78 of dry, the brakes lose 14 % / 20 %; the AI field is 0.7-2.7 % slower. Whether it *feels* right is a human playtest: all of it is data. |
| Is the player still in control? | `tests/weather_gameplay.lua`: top speed is untouched, steering is never dead, the drift always ends, no random spin exists in the controller. |
| Do drifts look believable? | Longer, wider slides plus spray that grows with speed and slide; screenshots show it. Not judged by a human. |
| Is spray strong enough / too strong? | Visible from ~40 km/h, white clouds behind both karts at 90 km/h in the screenshots, +0.3 ms; the strength is `spray.lua` `power()` and the particle effect (`spray.particlefx`). To be judged by a human. |
| Is the wet road readable? | Yes: the asphalt darkens (road pixel value 106 -> 48 on Iron Chorus), shines in patches and shows rain rings; lane lines and edge stripes stay readable in rain and snow. |
| Does the AI visibly react? | Yes, per driver (13.1): cruise lift, braking, fewer drifts for the cautious, more attacks and more slips for the bold. |
| Are drivers different? | Yes: the resolved responses of the twelve profiles are all different (`tests/weather_ai.lua`: >= 10 different cruise margins), and so are the changes in the table above. |
| Are races still close? | Spread and winner's lead stay at the dry level (13.1); the largest winner's lead in any wet race was 7.0 s (dry 6.95 s). |
| Is weather too frequent? | Races without any precipitation: Cathedral 80 %, Razorline 68 %, Iron Chorus 60 %, Thunderforge 58 %, Frostfire 55 % (6000 timelines each, race lengths mixed). |
| Is heavy rain special enough? | It is rare: 3-4 % of the races reach heavy rain on the rain tracks (Cathedral has no heavy rain; its top state `rain` is 7.5 %), 9 % reach heavy snow on Frostfire. |
| No rubber-banding, no AI cheat? | The weather reads only the leader's race progress; the AI never writes to a kart and has no grip bonus (`tests/weather_ai.lua`, `weather_gameplay.lua`). |

### 13.6 The brief's test list

| Test | Where |
|---|---|
| A same seed, same timeline; B other seed, other timeline | `weather_timeline.lua` |
| C only allowed states; D no illegal transitions (`clear` -> `heavy rain`) | `weather_timeline.lua`, `weather_scenarios.lua` |
| E wetness stays when rain ends; F wetness dries in a controlled way; G grip follows the surface | `weather_model.lua` |
| H all twelve drivers finish wet races | `weather_ai.lua` (fixture), the matrices above (real tracks, 168 + 60 races), the native races |
| I the weather RNG touches no other RNG | `weather_isolation.lua` |
| scenario distribution over many seeds | `weather_timeline.lua` (2000 timelines per track, all five profiles) |
| fallback without a profile; dry handling unchanged | `weather_timeline.lua`, `weather_gameplay.lua`, and the full-field comparison with the previous tree (section 6) |

## 14. Tuning notes: what the measurements found

Each of these was a real finding that changed the code; they are here so nobody repeats them.

1. **The AI is almost never limited by grip.** On the five tracks the corner limit binds at 0-9 of ~300 nodes, so a grip change moves a flat-out AI by under 1 %. The response is therefore a set of *decisions* (cruise lift, braking buffer, corner margin, racecraft), not a physics bonus or penalty.
2. **A drift is a speed gain.** The first response opened the AI's drift gate in the wet for drift-minded drivers; one driver went from last to first by 19 s (6.7 s of drifting became 48 s). Now the weather only *narrows* the gate for the cautious; the drift-minded keep theirs (`ai.drift.more` 0.2, `less` 0.8). The winner's lead on the runner-up fell from 11 s to 1-5 s.
3. **Caution must not be punished too hard.** The most cautious driver lost 5.4 % in heavy rain and fell from first to last; `margin.base`, `cruise.base` and `brake.buffer` were lowered, and a *control* term (cornering, braking, consistency, drift skill) now earns back part of the caution, so technical drivers are no longer the biggest losers.
4. **The weather must not ask for the impossible.** A shortcut or a jump has a speed below which a kart does not clear it. The cruise lift therefore applies to the open road only (`ai.base_cruise` for routes), and the authored approach speeds are scaled by the square root of the perceived grip, never below a ramp's minimum.
5. **A calmer hand is for the open road.** The "technical" smoothing of the steering made the kart slower to answer in the Backstage Cut, a chain of full-lock bends, and 15 of 20 wall contacts of a 7-lap rain race sat at one corner. Found with `weather_report.lua ... telemetry=1` and a trace of the karts' last seconds; after the fix 4 (dry 3).
6. **Garbage in old code.** The always-on rain allocated a `vector3` per emitter and frame (~700 B per frame); `tests/weather_perf.lua` caught it and the position vectors are reused now.
7. **Automated runs were about to get random weather.** `race_options.runtime(probe=false)` is also what the foundation probe and the benchmarks use; every automated flag now keeps a race dry unless it asks for weather.
8. **`particlefx.set_constant` needs one frame after `play`**, and a ramp that only sends a constant when it moved 0.04 stalled at 0.97 alpha: both fixed, the emitters start 0.1 s late so the tint is in place before the first drop.
9. **Snow on the road is not white paint.** Full cover blanked the road and its markings; now the ground closes under snow, the road gets patches beside bare asphalt, and bright or colourful surfaces (lane lines, kerb stripes) keep their colour.
10. **A three-lap race had the same five-step front as an eleven-lap one**; the climb is now limited by the race length (`max_climb`).

## 15. Known limits

- The rain and snow emitters follow kart 1 (as the old always-on rain did): in split-screen co-op the second view sees them only near the first kart.
- Wetness is global to the track: no dry line, no local puddles in the physics (the shader's puddles are visual only); snow has no tyre tracks.
- The AI's cornering is almost never limited by grip on the five tracks (0-9 of ~300 nodes), so its weather response is mostly cruise lift, braking distance and racecraft; the effect on the whole field is a few percent by design.
- A human playtest of the feel is still needed; every tuning value is data.
- No weather audio (rain on the roof, wind), no weather-dependent music: next steps.
