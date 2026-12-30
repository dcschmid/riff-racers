# Weather, wet racing and snow (Dynamic Weather 2.0)

Dynamic Weather 3.0 extends this same manager with a separate seeded atmosphere
layer, distance/height fog, local banks, wind and reduced-fog accessibility.
See [weather-3.0.md](weather-3.0.md) for its architecture, profiles and evidence.

Dynamic weather for every race: a seeded **timeline** (chosen per race from the track's climate) drives continuous **sky**, **road wetness / snow**, **puddles**, a **GPU rain and snow volume**, **wheel spray and splashes for all twelve karts**, **tyre marks** on the road and a shared **gameplay response** (grip, slide, braking). The sky leads and the road follows: clouds build, the first drops come, the asphalt darkens and shines, and only then does the grip go. The same road is under every kart; the AI answers it with its own temperament, never with a bonus.

Design goal: two races on one track can develop differently, without being unfair or chaotic. **Weather is variation, not an obligation**: a fully clear race stays possible and common, and no difficulty makes bad weather more likely.

Everything below is data in [`game/content/foundation/weather.json`](../game/content/foundation/weather.json) (edit it, then regenerate `weather.lua`; `./tools/validate` checks it). Nothing in the code knows a genre, a world or a particular track.

## 0. Why the races stayed dry (the 2.0 diagnosis)

The first implementation worked, and the player still saw dry races. Two findings, one real cause each (the brief's four possibilities, in its numbering):

| Finding | Evidence | Fix |
|---|---|---|
| **1. The draw was mostly dry** | The profiles gave 55-80 % dry scenarios (Iron Chorus 60, Razorline 68, Cathedral 80, Thunderforge 58, Frostfire 56). Measured through the real path (race seed > weather seed > scenario > timeline > manager steps, 2000 seeds per track): precipitation fell in only **39 / 32 / 21 / 41 / 46 %** of the races (Iron Chorus / Razorline / Cathedral / Thunderforge / Frostfire); in 2000 consecutive draws a run of 13 to 22 dry races in a row occurs on every track (9 to 20 within the first 1000), and the road was wet or white at the finish in only 0.6-26 % of the races. | New climates (section 3): 35 / 30 / 25 / 10 % dry / light / front / intense on rain tracks, 25 / 35 / 30 / 10 on snow tracks, each track tuned on its own; events begin earlier (section 4). |
| **3. The weather ran, but was hardly visible** | The old rain was one box emitter of 160 particles per second over 56 x 56 m (about 0.05 drops per m2, the 4-copy trick); a light shower showed two or three specks (screenshots in `docs/images/weather/compare`), a heavy rain a few thin strokes, and the road only got darker, with no reflection that read as water. | Rain and snow became a GPU volume around the camera, the road got a wet-road shading with puddles, ripples and reflections, karts throw spray and leave marks (sections 8-9). |

Checked and **not** the cause: seed reuse (consecutive and time-spaced race seeds were tested; the weather seed is `hash(race seed, track, "weather")` and a retry keeps the race seed on purpose: the same race), a clear fallback (all five profiles are valid, `weather_content.py`), a reset by a restart (a new session builds a new weather), the timeline standing still (native logs show the progress and every change), the wrong race state or progress (the leader's checkpoint share, tested in `weather_scenarios.lua` and native), particles outside the view, material and grip parameters that reach nothing (`tests/weather_gpu.lua`, `weather_gameplay.lua`). Automated runs (probes, captures, benchmarks) intentionally stay dry unless they ask for weather: that is why the old screenshot tooling never showed it by itself.

## 1. Architecture

```
race seed ─┐                     weather.json (states, ladders, scenarios, profiles, surface, grip, ai, visual, puddles, shelter)
track id  ─┼─► profile.lua ─► scenario.lua ─► timeline.lua   keyframes over race progress, generated ONCE before the start
laps      ─┘        (rng.lua: SplitMix64, own stream)
                                   │
 race progress (leader) ─► manager.lua ─► ladder.lua   continuous level on the state ladder: cloud, precipitation, darkness, haze
                                   │      surface.lua  road wetness / snow on the road (separate from the rain / snowfall)
                                   │      puddles.lua  standing water at planned places, fills with the wetness
                                   │      shelter.lua  roofed places (no rain, a drier road)
                                   │      gameplay.lua grip, slide, exit, brake, traction, steer multipliers (one table, in place)
                 ┌─────────────────┼────────────────────────────────────┐
        kart.lua (controller)   AI (response.lua)         render script (game/render): everything below is drawn on the GPU
        k.grip_scale & co.      speed / mistakes /        weather_look   shader constants: wetness, puddles, snow, haze
        identical for all       traffic / driver          weather_fx     rain + snow volumes (wx_rain, wx_snow)
                                                          weather_spray  wheel spray, powder, splashes of 12 karts (wx_spray, wx_burst)
                                                          marks_pass     road-marks map read by the world shader (wx_marks ribbons)
                                                          HUD indicator, debug overlay, audio (core/audio/weather.lua)
```

| Module | Job |
|---|---|
| `game/core/weather/rng.lua` | SplitMix64 streams (pure Lua), `pick()` weighted choice, readable weather seed |
| `profile.lua` | resolves a track's profile (allowed states, scenario weights); a track without one is a dry, clear race |
| `scenario.lua`, `timeline.lua` | scenario patterns (`hold`, `wander`, `event`) > keyframes over `race_progress`; legality check |
| `ladder.lua` | the weather is a continuous position on a ladder (rain: clear > partly cloudy > cloudy > **drizzle** > light rain > rain > heavy rain; snow: clear cold > cloudy > **flurries** > light snow > snow > heavy snow); every property is interpolated between two rungs, so nothing can jump |
| `surface.lua` | road wetness and snow on the road: they rise slowly with the fall and decay slowly after it |
| `puddles.lua`, `shelter.lua` | puddles (data `puddles`, planned by `tools/asset_import/puddle_plan.py`) and roofed boxes (data `shelter`) |
| `gameplay.lua` | grip & co. from the **surface** (with a small share of what falls now); written in place |
| `manager.lua` | the single weather object of a race: step, announcements, developer overrides, `clean()` for records |
| `response.lua` | an AI driver's answer to a slippery road, derived from its existing traits |
| `debug.lua` | developer keys, presets and the overlay lines |
| `game/render/weather_look.lua`, `weather_fx.lua`, `weather_spray.lua`, `weather_marks.lua`, `marks_pass.lua` | the GPU side: constants, volumes, spray, tyre marks (section 8) |
| `game/core/audio/weather.lua` | rain, wet tyres, snow swish, splash, wind (section 9) |

One weather object per race lives in `session.weather` (`weather.disabled()` for a race without weather: dry, clear, inert). It is computed **once per fixed step**; karts and drivers only read from it. Nothing is rolled while racing: everything random was decided when the timeline was generated. The animation clock of the volumes stops with the pause and runs during the countdown.

## 2. Random numbers (decision: SplitMix64, own port)

Unchanged from the first pass. The weather uses [SplitMix64](https://prng.di.unimi.it/splitmix64.c) (Vigna, public domain) through `rng.lua`: one **independent stream per use**, never `math.random`, never an AI, track or item stream, checked bit for bit against reference vectors (`tests/weather_timeline.lua`). The *Defold library* ("SplitMix64 for Defold", `indiesoftby/defold-splitmix64`) is **not** used: a native C++ extension without a pure-Lua fallback, so the plain-Lua tests could not load it. The port is pure arithmetic on four 16-bit limbs held in doubles, identical on Lua 5.1 (HTML5), LuaJIT and Lua 5.4.

**Isolation** (`tests/weather_isolation.lua`): generating and playing weather leaves `math.random` untouched; two races that differ only in the weather seed are the same race frame for frame. The distribution sample (`tests/weather_distribution.lua`) asserts the same. **Dry identity** (`tests/weather_dry_identity.lua`): a full twelve-driver field on Iron Chorus, Cathedral, Thunderforge and Frostfire plays **bit for bit** the same race with the weather system on (clear sky, dry road, its puddles, roofs and bookkeeping) as with none.

## 3. Track climates

A profile (`profiles.<track id>`) names the ladder (`rain` or `snow`), the states the track may show, the scenario weights and the `targets` of the four scenario groups (`dry`, `light`, `front`, `intense`). Scenarios the profile cannot realise are dropped; a profile with no valid scenario falls back to `stable_clear`; a track without a profile is a dry, clear race. The brief's starting distribution is the Iron Chorus climate; the other tracks tune around it and keep their own character (the data validator checks that the weights add up to the targets and that a fully clear race stays at 6 % or more):

| Track | Ladder | Dry (clear / cloudy / changing) | Light (shower, unstable) | Front (rain front, clearing, wet day) | Intense (storm, heavy snow) | Character |
|---|---|---|---|---|---|---|
| Iron Chorus | rain | **35 %** (13 / 11 / 11) | **30 %** (20 + 10) | **25 %** (15 + 5 + 5) | **10 %** (10) | the open festival arena: the brief's distribution |
| Razorline Riot | rain | **38 %** | **32 %** | **23 %** | **7 %** | a neon city: showers rather than storms |
| Cathedral of Ash | rain, up to rain | **42 %** | **36 %** | **22 %** | **0 %** | gloom and drizzle, never a downpour |
| Thunderforge | rain | **30 %** | **28 %** | **27 %** | **15 %** | an industrial storm track |
| Frostfire Run | snow | **25 %** (10 / 9 / 6) | **35 %** (light snow 20, flurry 15) | **30 %** (snow front 20, clearing snow 10) | **10 %** (heavy snow) | winter: snow most of the time |

*Measured* (`tools/validation/weather_distribution.py`, 400 race seeds per track through the game's own path, [docs/reports/weather-distribution.md](reports/weather-distribution.md) and `.csv`): precipitation at some point in **58 / 61 / 65 / 70 / 75 %** of the races (Cathedral / Razorline / Iron Chorus / Thunderforge / Frostfire; it was 21 / 32 / 39 / 41 / 46 % in the first pass), the group shares land within 2 points of the targets and every scenario within 2.3 sigma of its weight. A wet or white road at the finish: 12-41 %. The dry-share validation (`weather_content.py`) now asks for at least 20 % dry and at most 70 %: weather is a tuning value.

Adding a world or track: add `profiles.<track id>` in `weather.json` (and `puddles` / `shelter` if wanted). No code changes.

## 4. Scenarios and the timeline

Dry: `STABLE_CLEAR`, `STABLE_CLOUDY`, `CHANGING_CLOUDS` (0-4 changes). Rain: `LIGHT_SHOWER` (clouds, a drizzle or light rain, then clearing), `UNSTABLE` (repeated showers in longer races), `RAIN_FRONT` (clouds > drizzle > light rain > rain > heavy rain and back, the road may stay wet), `CLEARING_RAIN` (starts in rain, ends dry), `WET_DAY` (starts in rain, builds to heavy rain, then eases and clears), `STORM` (the long, heavy event). Snow: `LIGHT_SNOW` (clear, snowfall, snow stays on the road), `SNOW_FLURRY`, `SNOW_FRONT`, `CLEARING_SNOW`, `HEAVY_SNOW`.

The timeline is a short list of keyframes `{progress, state}` over `race_progress` (the leader's share of the race distance), **never lap numbers**: rain can begin in the middle of a lap. It is a pure function of (profile, weather seed, laps, track pace). The first rung of precipitation (`drizzle`, `flurries`) is a phase of its own: the dwell on it is lengthened (`first_drops`), so the first drops are seen as the first drops before light rain follows; transitions walk the ladder rung by rung, so `CLEAR > HEAVY_RAIN` cannot happen. Events begin earlier (`begin` 6-50 % of the race) and climb more slowly than in the first pass (`rise` shares, `min_step_seconds` 14, a short race may climb four rungs); `timing.length_classes` still limits the climb by race length (3 laps: one event, 5: two, longer: three). A scenario with a single fixed peak (a storm) starts close enough to it for the race length.

**A thaw** (snow tracks only): after a snow front or clearing snow the timeline may plan a warm spell (`scenarios.*.thaw`: 40 % after a snow front, 55 % after clearing snow, never on a rain track) that starts part of the way between the event's peak and its end, while the snow is still on the road, and lasts 28-50 % of the race. It is a second, optional track in the timeline (`timeline.warm`: progress and warmth 0.75-1, then 0 again), drawn from **its own random stream** after the event, so the keyframes, the cloud bias and the first surface of every scenario are exactly what they were (asserted for 300 seeds in `tests/weather_snow_kinds.lua`) and the starting distribution of section 3 does not move. `racing.weather_thaw=1` makes it certain whenever the snow event ends dry and in time.

```
seed A  partly_cloudy > cloudy > drizzle > light_rain > rain > heavy_rain > rain > light_rain
seed B  cloudy > drizzle > light_rain > rain > light_rain
seed C  light_rain > rain > heavy_rain > rain > light_rain > drizzle > cloudy          (WET DAY)
```

## 5. Rain and wetness, snowfall and snow on the road

Four separate quantities: `rain_intensity` / `snow_intensity` (what falls now) and `road_wetness` / `snow_amount` (what the road carries). Rain rises first, the road soaks slowly (`wet_gain`); when it stops the road stays wet and dries slowly (`wet_dry_rate` 0.0068, slower under cloud, slower while damp) so a road is still clearly wet minutes after a shower. Snow works the same way. Developer overrides can lock either.

**Puddles** (`puddles.lua`): the tool `puddle_plan.py` plans 12-20 puddles per rain track from the geometry: on the outside of corners (where the water runs off the crown), in a dip on a long straight, sometimes right across the racing line; never on the grid or the finish, a boost pad, a ramp or its landing, a hazard, a shortcut mouth, the pit lane, a grip zone, a steep slope, or the painted fretboard of the Guitar Bridge; at least 50 m apart. `weather_content.py` keeps it that way: a puddle on a node the planner keeps clear, or on a slope above its 7 %, fails `./tools/validate` (Sprint 6 I01-T14 and T04-T01, `tests/test_puddle_places.py`), so a hazard, a ramp or a new height profile added later cannot spoil an old puddle. Where a fast bend ends in a wall, a puddle belongs on the very edge of the road: karts that graze its inner edge are pulled to the wetter side, outward (Thunderforge, T04-T14: 159 hard wall hits in thirteen heavy-rain races, then 20); the risk belongs where a slide can be caught, like its puddle 178 on the line of a slower bend. Each has a fill threshold (`thr` 0.26-0.86): the first puddles show in light rain, the last ones only when the road is soaked, and they empty as it dries. The data are `{node, lateral, radius, aspect, thr}` in a node's road frame, so a regenerated track moves them with it; `weather_content.py` checks that they lie on the road. A puddle costs a little grip (`puddle.grip_loss` 0.10, slide 0.14, brake 0.10, scaled by its depth under the kart) **for every kart alike** (`tests/weather_gpu.lua`); the world shader shows the nearest eight as mirror-like patches and a kart that enters one fast enough throws a splash (the `puddle_splash` event: the splash particles and the sound). A puddle that reads poorly on a dark road can be lit like any other place: the shader adds a light pool's reflection to standing water about three times as strongly as to wet asphalt, so a track may give each puddle a small static pool (Razorline Riot, R02-T14: `puddle_light_pools()`, pinned by `tests/razorline_surfaces.lua`; Cathedral of Ash, C03-T14: `tests/cathedral_surfaces.lua`; Thunderforge, T04-T14: `tests/thunderforge_surfaces.lua`); the pool needs MEDIUM or higher (reflections), and `lighting.lua` gives it only the light its water has: the field `puddle` (the node) ties it to the fill of that puddle; the light hangs 0.5 m over the road, 0.3 m on Thunderforge (a higher one is mirrored metres in front of its puddle). A pool without light takes none of the few light slots. A track whose ladder ends below `heavy_rain` never fills the last puddles (Cathedral: wettest road .85, the three with `thr` >= .80 stay empty or a film). Without reflections (PERFORMANCE, LOW) the road shader (`lowpoly.fp`) lifts the puddle itself with a capped share of the flat horizon colour, so standing water is a lighter patch on every rain track and tier.

**Kinds of snow cover** (`surface.lua`, `gameplay.lua`): the snow on the road is one of three things, never a new weather state. *Loose* snow is what falls. *Packed* snow (`snow_packed` 0..1, one value for the whole road) is what is left of it once it has been driven on: while it is not snowing it rises slowly (`pack_gain`, about 200 s to full), a fall buries it again faster than traffic packs it (`pack_buried`), a dusting (`pack_min`) is not enough to pack, and without snow the layer thins out. *Slush* is snow and water together: it is not stored, it follows from the two quantities that exist already (`smoothstep(0.12, 0.50, road_wetness)` of the snow on the road), so a locked wet road with snow on it is slush too (the developer preset). Water comes from a **thaw**: while the warmth (`w.warm`, smoothed toward the timeline's value) is up, the cover melts faster and the melt wets the road (`thaw_melt`, `thaw_water`; the melt water raises the wetness to `thaw_cap` 0.75 at most, it does not flood the road), so for a while there is snow and water together, then a wet road, then the usual drying. A race on Frostfire can therefore run: snow falls, the front clears, it warms up, the road goes white > packed > grey slush > wet > dry.

**Shelter** (`shelter.lua`): roofed places are oriented boxes (`shelter`): the nave of the Cathedral of Ash, the Iron Chorus backstage hall and the ice tunnel of the Glacier Cut on Frostfire Run (three boxes along its bend). Rain and snow do not fall there (the volume empties over `fade` metres, eased over a couple of seconds), the road is drier, the rain on the roof is quieter.

## 6. Grip and the kart

Unchanged from the first pass. `effective grip = base grip x zone grip x weather grip`, where the weather grip is **the road surface** (`road_wetness^curve x surface_loss`, plus a small direct share of the rain falling now), not the sky:

| State, road saturated | Weather grip |
|---|---|
| Dry / clear / cloudy | 1.000 |
| Drizzle | 0.968 |
| Light rain | 0.928 |
| Rain | 0.876 |
| Heavy rain | 0.845 |
| Flurries | 0.952 |
| Light snow | 0.883 |
| Snow | 0.791 |
| Heavy snow | 0.710 |

**The kinds of snow in the grip table** (`grip.packed`, `grip.slush`, blended by `grip.wet_snow`): the eight numbers of the snow table exist three times and the road mixes them by how packed and how wet its snow is: *packed* snow is slipperier (more loss, more slide, worse braking) but does not dig in (better traction than deep loose snow); *slush* grips better than loose snow but digs in (the worst traction of the three), and its water is part of it (the wet-road loss is reduced by the share slush replaces, never counted twice, and snow is never better than the wet road alone). With neither packed nor wet snow the numbers are the loose snow's to the last digit (asserted). Measured through `gameplay.update`:

| Road | grip | slide | brake | traction | steer |
|---|---:|---:|---:|---:|---:|
| loose snow, 0.75 on the road | 0.811 | 0.854 | 0.869 | 0.949 | 0.971 |
| packed snow, 0.75 on the road | 0.774 | 0.811 | 0.847 | 0.967 | 0.967 |
| slush, snow 0.75 and water 0.65 | 0.847 | 0.876 | 0.883 | 0.891 | 0.956 |
| slush, snow 0.30 and water 0.60 (the end of a thaw) | 0.927 | 0.924 | 0.935 | 0.960 | 0.984 |

**Cornering limit** (`k.lat_limit`, from `gameplay.update`, `grip.cornering`): a kart cannot turn harder than the surface lets it. The yaw rate is capped at `lat_limit / speed`, so a kart that turns in faster than the road allows does not turn any harder, it runs wide (understeer). `lat_limit` blends from what a dry kart can pull (steering x top speed, about 35 m/s2) to the AI's own corner model times the road's grip (27 m/s2 x 1.05 x grip) over the first 8 % of lost grip, so the first drops of rain do not take a quarter of it at once. Dry: absent (`nil`), the controller is untouched (asserted by the dry identity). **Top-speed drag** (`k.speed_scale`, `grip.*.speed_loss`): only slush drags on the top speed (10 % at full cover), loose and packed snow and rain do not.

**What the AI plans with** (`ai/speed.lua` `held`, `ai.corner.reserve`, since 2026-12-30): on a wet or snowy road no driver plans a bend faster than `sqrt(lat_limit x 0.80 / curvature)`, on the lap and on every route, for every difficulty alike. Before that a driver planned with what it believed (its boldness, a wide line, a drift bonus) and could sit right at or above the limit, with nothing left for a splash, a boost pad or a drift that ends: the wall hits of the wet races. The controller and the player are untouched, and a dry road has no limit, so nothing changes there. `weather_content.py` keeps the value between 0.5 and 1; `tests/weather_ai.lua` checks every bend of every track.

**Aquaplaning** (`puddles.apply`, `puddle.hydro`): below 17 m/s a puddle is the little grip loss it always was. Faster than that through deep water the tyres ride up on it: grip, steering (`yaw_scale`), brakes and the cornering limit fall away with **speed x depth** (complete at 29 m/s: grip and slide -50 %, steering -55 %, brakes -65 %, cornering limit -60 %), and with one side of the kart in the water and the other out of it the water pulls the kart toward its wetter side (`yaw_kick` in the controller: the difference of the depths under the two sides x speed x `kick` 4.5, at least 45 % of it for a kart that merely grazes the edge). **No dice**: the same entry gives the same result, mirrored entries are mirrored in every digit, the same for the player and every driver (`tests/weather_hydro.lua`, 24 assertions). Through the middle of a puddle the kart floats straight (no turn at all), at the edge at 26 m/s it turns about 0.45 rad and slides, a kick and not a spin of its own: it takes a second mistake to spin. A `hydroplane` event (once per entry, above `hydro` 0.35) draws a full-strength burst, plays the splash at full strength and is logged (`RIFF_HYDRO` with `racing.weather_log=1`). `racing.aquaplaning=0` and `racing.lat_cap=0` switch the two off in a development build (A/B). The first values (kick 9.0, 6.0) threw karts into the barrier (21-24 wall contacts in a three-lap Thunderforge storm, 0 without aquaplaning, measured with the switch); at 4.5 it is 9.

**What each surface does to a kart** (`tests/weather_handling_report.lua`, the same scripted manoeuvres through the real controller on every surface, `python3 tools/validation/run_lua.py tests/weather_handling_report.lua report`; t15 / t20 / t24: seconds to that speed from standstill, stop: metres from 25 m/s, r: turn radius at full lock at that speed):

| Surface | t15 | t20 | t24 | stop | r15 | r20 | r25 |
|---|---:|---:|---:|---:|---:|---:|---:|
| dry | 0.95 | 1.30 | 1.60 | 11.8 m | 9.3 | 13.2 | 17.8 |
| wet road (0.85) | 0.98 | 1.35 | 1.65 | 13.1 | 9.5 | 15.7 | 24.6 |
| heavy rain road | 1.00 | 1.35 | 1.65 | 13.5 | 9.5 | 16.1 | 25.3 |
| loose snow (0.75) | 1.00 | 1.37 | 1.68 | 13.6 | 9.6 | 17.2 | 27.0 |
| **packed snow** (0.75) | 0.98 | 1.33 | 1.63 | **15.8** | 11.0 | 19.7 | **30.9** |
| **slush** (0.75 / 0.65) | **1.22** | **1.67** | never | 12.7 | 9.7 | 16.4 | 22.4 |
| heavy snow | 1.02 | 1.40 | 1.72 | 14.4 | 10.5 | 18.9 | 29.6 |

Packed snow is the icy one: the longest braking, the widest bends, the least drift turning (1.64 rad in 1.5 s against 1.98 dry); slush is the heavy one: it holds the kart back (slow acceleration, a lower top speed: 24 m/s is never reached) but turns and brakes better than packed snow. Every kart gets the same numbers; the AI reads the same `severity` (packed snow is rougher than loose snow, so the field slows a little more on it, as it does on any slippery road).

`gameplay.lua` turns the surface into the per-tick multipliers the controller already knows (`grip_scale`, `yaw_scale`) and six optional ones (`slide_scale` = grip while drifting, `exit_scale` / `exit_time_scale` = the drift exit, `brake_scale`, `traction_scale`, `drift_steer_scale` = the steering it takes to start a drift), all 1 when missing. **A dry road leaves the kart untouched, exactly.** Wet: slides last longer and are easier to start, braking power drops (-14 % in heavy rain, -20 % in heavy snow), acceleration a little, steering stays alive. Snow does all of it harder and shows deliberate, controllable arcade drifts. There are no random spins: the controller has none, and the AI's slips are decisions.

## 7. The AI answers, it does not cheat

Unchanged from the first pass: `response.lua` derives, once per driver, a boldness / control / trust / cruise lift / corner margin / braking buffer / drift / steering / overtaking / mistakes response from the traits a driver already has (`personalities.json`), from the shared road (`session.ai[i].weather` is the read-only gameplay table). No AI grip bonus, no weather immunity, no traction aid, and the AI code never writes to a kart (`tests/weather_ai.lua`). **Standing water** (`response.puddle_lane` and `puddle_speed`, two decisions in `ai/driver.lua`, after the lane is chosen and before hazards, ramps, walls and traffic get their say, so every safety rule still wins; the physics of a puddle are the same for everybody, section 6). *Steering round it*: a driver sees only water that is really there (`fill` >= 0.30) within about 2.1 s of road. If the line through it can be left within the driver's own limit (`puddle_shift`: 3.8 m x (1 - 0.65 x boldness), from 1.7 m for Jax Monroe to 3.0 m for Sage Chen, twelve values; asserted) it makes **one** decision: a lane just outside the nearer edge of the water, with room for the kart's own swing (`hold` 0.45 m), planned around a whole **chain** of puddles within 45 m (bands that touch are one band, so the way round the first never leads into the next), and **holds** it until the water is behind the kart (`hold_reach` 130 m). The kart's lag behind its lane (median 1.2 m, up to 4 m, measured on 105 encounters) is made up for by a smoothed `lead` share, and only **away** from the water. It gives up nothing it must not: no decision in a pass or a defence, on a route or a jump approach, in a bend (`corner_curve`), or from a lane the kart is not holding (`max_bias`). *Lifting for water it cannot avoid*: if the lane it will run lies in the water, the driver brakes before it to a speed between the aquaplaning threshold and the speed at which the water takes everything, by temperament (`puddle_pace`: the share of that span, 0.15 for the most cautious to 0.60 for the boldest, shifted by the weather skill below). Nothing is written to a kart and nobody gets grip (`tests/weather_puddle_ai.lua`, 193 assertions). The first two designs (re-deciding every tick; a lane judged from the racing line alone) made it worse on some tracks, because the racing line swings from apex to apex and a lane that comes and goes never moves a kart; the held decision works on all four rain tracks (`ai.puddle.tracks`, all on; a new track starts off and is measured first, section 14). `racing.ai_puddles=0` turns it off in a development build.

**Weather skill** (`rain_skill`, `snow_skill` in `personalities.json`, neutral 0.5, validated 0..1): some drivers read a wet or a snowy road better than others, and since the dry order is not the wet order, the field changes. A *master* (0.9-0.95) perceives the road for what it is (the bias of the temperament, over- or under-confidence, shrinks toward the truth), keeps more pace (less lift, a smaller margin, earlier trust in the brakes), slips up less (`mistake` and `severe` scale), drifts with more control and carries less speed into water it cannot avoid; a driver **without the touch** (0.05-0.20) exaggerates its temperament, slips up more and loses pace to its own corrections (`unsure` 0.10 x the gap, on straights and in corners), the neutral driver is exactly what it was (asserted to the last digit). Which skill counts follows the road: `gameplay.snow_share` (0 rain, 1 snow, slush 60 % snow / 40 % rain). It is all **decisions**: the road, the kart and the physics are the same table for everybody (asserted). The roster, picked among the drivers who rarely win a dry race (every specialist's `raw_skill` is at or below the field's median; asserted): **rain**: Tex Rivers (0.95) and Luca Moretti (0.90); **snow**: Rhythm Kaur (0.95) and Valen Koa (0.95); **no touch for the wet**: Jax Monroe (0.05 / 0.10), Mika Blaze (0.10 / 0.15) and Zoe Volt (0.20 / 0.20), the three hard attackers, who lose their edge when the road lets go; the other five are neutral. Measured effect: section 14. Why it is a pace term and not a physical penalty: the AI plans its corners well inside what the kart can do (27 m/s2 against about 35), so an over-optimistic perception never reaches the physics (measured: the cornering limit of section 6 binds in only 2-6 % of the cornering ticks, equally for everybody), and the cost of misjudging has to be modelled where it arises in this game, in the decisions.

The difficulty only decides **how well the weather is read**; nothing rubber-bands by weather. The measured per-driver differences of the first pass (the aggressive Jax lifts 0.3 %, the steady Ella 2.6 %) still hold; section 14 lists what a wet field costs.

## 8. Visuals

One weather state feeds all of it (no per-object work):

- **Sky and light** (a cloudy sky is now a visibly different mood: `sky_dim` 0.95, `sky_grey` 0.85, `overcast_desaturate` 0.5; on Iron Chorus the sky's saturation falls from 0.73 sunny to 0.44 cloudy to 0.38 light rain to 0.26 heavy rain while the brightness stays readable): cloud amount dims and greys the sky, clouds soften the sun's shadows, the key light drops by `ambient_darkness`, festival colours grey out a little, haze comes closer and greyer: never a dark or unreadable track.
- **Rain and snow volume** (`weather_fx.lua`, `wx_rain.vp/fp`, `wx_snow.vp/fp`): one static cloud of 6144 streak quads and 5120 flake quads (`tools/asset_import/weather_volumes.py`, in every race collection); the vertex program places, falls, winds and fades every drop **around the camera of each view** (wrapped volumes of 10-48 m, near-fade at 1.4-4.5 m for rain and 1.0-3.2 m for snow: no curtain in front of the lens). Layers give depth, speed and wind lean the streaks (a drop's velocity relative to the camera projected on the image: a fast kart leans the rain backwards), flakes sway and spin and stretch with the relative speed, every drop has its own appearance threshold so the density rises without popping. Intensity maps to density with a power curve: drizzle is a few drops, light rain a visible sprinkle, heavy rain a dense, readable streak field; the quality tier thins it (`rain` share, never below 0.4). No emitter, no per-frame work in Lua beyond a handful of vectors.
- **Wet road** (`lowpoly.fp`): wetness is patchy while it starts and while the road dries (a noise-threshold of the road, so wet and dry patches are visible), asphalt darkens and gets richer (`pow(albedo, 1 + 0.75 w)`, never a blue film: the road keeps its colour and grain), a Fresnel-weighted mirror of the track's own sky, horizon and light glows is added on top (wet roads reflect the festival), practical lights glint, a puddle is a mirror, and rain makes rings spread on the surface (cell-based, fading with distance). The full mirror (zenith, glints, rain rings) needs the quality tier's reflection level (MEDIUM and up); PERFORMANCE and LOW keep the darkening, the volume and a flat horizon sheen, so the road reads wet, not black (measured at PERFORMANCE in heavy rain: the road was about a quarter of its dry brightness without the sheen, about 60 % with it). Non-road matte surfaces get a faint cool darkening.
- **Puddles**: eight nearest, drawn as soft-edged noisy ellipses with their own fill, in the road shader (no decal geometry, no z-fighting).
- **Packed snow and slush** (`lowpoly.fp`, `weather_f.w` carries `snow_packed`): packed snow is a calmer, bluer, even sheet (the patchy cover smooths out by up to 60 %) with the road's sheen shining through; slush is the same snow turned dark grey-blue (`vec3(.38, .42, .49)`) with the wet sheen kept (the same `smoothstep(.12, .50, wetness)` as the grip). The wheel spray reads the same quantities (`weather_spray.lua`, `wx_cfg.w`): a packed cover throws less powder, slush a heavier, lower, grey spray (more droplets, stronger gravity, a grey tint). The HUD names the road ("SNOW ON ROAD", "PACKED SNOW", "SLUSH", "WET ROAD") and says "SLUSH ON THE TRACK" / "PACKED SNOW" once when it gets there. Screenshots: `docs/images/weather/snow-kinds.jpg`.
- **Snow on the road**: every matte, up-facing surface whitens with `snow_amount`, patchily at first; the road keeps more of its colour and **lane lines, kerb stripes and signs stay readable**; the road's own frost-blended and apron paint counts as road for the snow (a wider colour tolerance than the dry road's grain and tone, `road_wide` in `lowpoly.fp`: the start apron of Frostfire used to whiten like open ground and ended in a straight seam); the tyre marks open it again (below).
- **Wheel spray and powder** (`weather_spray.lua`, `wx_spray.*`, 12 karts x 4 wheels x 40 quads, one draw call): emitted steadily and aged in the vertex program from each kart's own state, with the spray power and the ground height of the moment each puff was thrown (Sprint 3 / AP-08: a landing, a take-off or the edge of the road starts or ends the cloud at the wheels, `docs/engineering/vfx-sprint-3/03-driving-effects.md`): it trails behind the wheel at the kart's speed (a rooster tail), is thrown out sideways by a drift on the loaded side, grows with speed and wetness, and a puddle under the kart adds to it; slow karts throw almost nothing. Water is a fine mist plus thin fast droplets, snow a fuller, slower, longer-lived powder with round chunks: it does not read as white water spray. Karts far from the followed one get a thinner effect, karts behind the camera or off the road none (`FADE_NEAR/FAR`), and the quality tier scales the density.
- **Puddle splashes** (`wx_burst.*`): a ring of eight events, each a fan of droplets leaving the kart's line sideways and forward (a bow wave) with a few mist puffs; strength from speed and depth.
- **Tyre marks** (`weather_marks.lua`, `marks_pass.lua`, `wx_marks.*`): the wheels extend ribbons (the rear pair in a drift, on a wet road and in snow; on a dry road also all four wheels while they are locked, black skids: `docs/tyre-smoke-and-brakes.md`) in a fixed ring of 6144 segments (a mesh component whose vertex buffer is replaced at run time); a map of the road around the followed kart (72 m, 512-2048 texels by tier, snapped to texels) is drawn from them each frame, and the world shader reads it **before lighting**: rubber darkens the asphalt (a hard slide or a locked wheel leaves a dark mark, also on a dry road), on a wet road the tyre pushes the water aside (a drier, lighter strip, wider in a drift), in snow it packs the snow and the asphalt shows through with a ridge beside it (wider and longer lasting in a drift). Marks fade by age in the vertex program (7 s wet, 18 s rubber, 26 s snow) and are weaker while it snows; never more than the ring, never a render object per mark.
- **Lightning** on Thunderforge only strikes once the rain is heavy (`storm_from` / `storm_span`).
- **Announcement and indicator**: a short HUD banner for the human players ("RAIN STARTING", "LIGHT RAIN", "HEAVY RAIN", "TRACK GETTING WET", "WET ROAD", "SNOW STARTING", "SNOW ON THE TRACK", "CLEARING"), and a small flat indicator under the lap times (icon + state, a second line "WET ROAD" / "SNOW ON ROAD") that brightens for a moment when the state changes; the world carries the weather, the HUD never replaces it.
- **Quality tiers** (`quality_presets.lua`): `rain` (density share), `particles` (spray density, never below 0.45), `marks_size` (512 / 512 / 1024 / 1024 / 2048), `reflections` (mirror terms from MEDIUM). PERFORMANCE and LOW keep a clearly visible rain and snow (screenshots of both tiers in `docs/images/weather/tiers.jpg`), the darkened wet road with its horizon sheen and puddles as brighter patches; physics and the weather timeline are identical on every tier.

## 9. Audio

`game/core/audio/weather.lua`; five sounds in the race bank (synthesized by the audio pipeline's own noise recipes, `assets/audio/recipes.json`, no external source): `wx_rain_light` and `wx_rain_heavy` (loops that crossfade with the rain intensity, quieter under a roof), `wx_tire_wet` (a hiss that follows speed and wetness, louder in a drift), `wx_snow_swish` (a kart in snow), `wx_splash` (one-shot: the player's own at full strength by speed and depth, other karts by distance and side). The existing wind layers of the tracks that have them (`mw_wind_high` / `mw_wind_gust`, Frostfire and Thunderforge among others) grow in a snowfall or a storm (`ambience.lua`). Every loop starts at zero and fades; none plays in the dry. The music system is untouched. Verified in plain Lua (`tests/weather_audio.lua`) and as an engine run without audio errors; not listened to by a person.

## 10. Developer tools (development builds only)

| Setting / key | What |
|---|---|
| `racing.weather=off` | no weather in this race |
| `racing.weather_seed=N` | the weather seed (shown in the overlay) |
| `racing.weather_state=AUTO\|clear\|partly_cloudy\|cloudy\|drizzle\|light_rain\|rain\|heavy_rain\|clear_cold\|flurries\|light_snow\|snow\|heavy_snow` | force a state (only states the track allows; anything else stays AUTO) |
| `racing.weather_preset=clear\|light_rain\|heavy_rain\|snow\|heavy_snow\|wet_road\|snow_road\|slush_road\|packed_road` | the overlay's presets from the start |
| `racing.weather_scenario=...`, `racing.weather_peak=...` | force a scenario / the peak of an event |
| `racing.wetness=0..1`, `racing.snow=0..1`, `racing.snow_packed=0..1` | lock the road (`rain = 0, wetness = 1`: a wet road without rain; wetness and snow together are slush) |
| `racing.weather_thaw=1` | the warm spell after a snow event is certain (when the event ends dry and in time) |
| `racing.ai_puddles=0` | the drivers ignore puddles (an A/B of the same race) |
| `racing.aquaplaning=0`, `racing.lat_cap=0` | no aquaplaning / no cornering limit (A/B) |
| `racing.weather_log=1` | print the seed, the timeline, every change and every splash |
| `racing.debug=1` | the F1 overlay from the start |
| **F1** overlay | seed, scenario, race progress, state > target, cloud, rain, snowfall, wetness, snow, darkness, **grip**, next event, and a line of what is drawn: rain / snow elements, karts with spray, live splashes, puddles holding water, tyre-mark segments |
| **Home** preset | AUTO > FORCE CLEAR > FORCE LIGHT RAIN > FORCE HEAVY RAIN > FORCE SNOW > FORCE HEAVY SNOW > FORCE WET ROAD > FORCE SNOW-COVERED ROAD > FORCE SLUSH ROAD > FORCE PACKED SNOW ROAD (only those the track can show) > AUTO |
| **F10** state, **F11** wetness, **F12** snow, **Insert** next seed | the single steps |

None of them changes a race seed, and a release build ignores all of them. Automated runs stay **dry** unless a weather setting is given.

Tools: `tools/validation/weather_distribution.py` (the seed sample, section 3), `weather_matrix.py` (many full fields in the analytic stand-in, paired with a dry baseline), `weather_probe.py` (native races: real Bullet, a seeded scenario or a forced state), `tests/weather_report.lua` (one race), `tools/render_audit/weather_shots.py` (a screenshot series from a full race), `weather_evidence.py` (the brief's weather states at a fixed place, optionally paired with an older build), `capture.py --config racing.weather_state=...`.

## 11. Assets (the Blender pass)

The brief asked for Blender where 3D assets are needed. Audit result: **rain tracks need none** (puddles are shader patches on the road itself, spray and marks are GPU effects, the roads and materials hold the wet look), and Frostfire Run's roadside is already dressed with 100 snow banks (`ff-snow-bank-a/b`, 115 triangles each, 5.5 m beyond the road edge). What the snow track gained is a **second row of wind-sculpted drifts** behind the barrier line and the existing banks, modelled in the live Blender session (MCP for Blender, skills `riff-racers-3d` > `blender-director` > `environment-artist` + `lowpoly-style` + `stylized-style` > asset-optimization > qa-review > export-pipeline): three parametric module types (a crest drift with a cornice step, a long swell, a corner heap; 110-210 triangles each, flat-shaded, hand-painted colour blocking in the `Surface` / `COLOR_0` palette with alpha 1 = matte, a cool blue-white palette that continues the existing snow props) assembled by `tools/asset_import/snowdrift_plan.py` into **20 placements on three strips** (`ff-snowdrift-fang` 5, `-split` 3, `-valhalla` 12; 1840 triangles in all) and exported in world coordinates with the project's glTF options, registered like the other environment assets (`assets/presentation.json`, three life entries at the origin: three model components). They are **visual only and have no collider**, so they may only stand where no kart can reach: `tests/test_frostfire_snowdrifts.py` proves that every vertex lies at least 7 m beyond the road edge (the barriers stand at 4.2 m), 8 m from every route, 12 m from the pit lane, with a bounded height, one `Surface` material and alpha 1. Placement plan: [reports/frostfire-snowdrift-plan.json](reports/frostfire-snowdrift-plan.json). **The editable master** is `assets/blender/metal/ff-snowdrift-kit.blend` (164 KB, saved 2026-10-19 from the live session through MCP for Blender): collection `COL_ff-snowdrift-kit` with `EXPORT_ff-snowdrift-fang` (5), `-split` (3) and `-valhalla` (12), every drift its **own object** (named `ff-drift-<strip>-n<node>-<variant>`, origin on its planned placement, custom properties for node, side, variant, length, seed and yaw), one `Surface` material with the `Color` attribute, and `REVIEW_not_exported` with a review camera and light; the exact export recipe is stored as the `readme` property of the kit collection. It was rebuilt from the shipped GLBs (import, weld, split by connected piece, 20 pieces matched to the 20 planned placements within 14 cm, triangle counts 72 / 110 / 158 per variant) and **proved against them**: exporting it again with the project's glTF options (joined export copies, origin at the world origin, written to `build/scratch`) reproduces all 1840 triangles of the three GLBs to **0.07 mm** (colours differ by one 8-bit step, which is the glTF import's own precision), so the GLBs were not replaced. Safe mode forbids text datablocks, so the README lives in the collection property and here. No other asset and no track collision was touched.

## 12. Tests

`tests/weather_model.lua` (state model, transitions, wetness, drying, snow, grip, overrides, announcements), `weather_timeline.lua` (RNG vectors, determinism, variation, legal transitions, the climates of all five tracks, race lengths 3/5/7/9/11), `weather_scenarios.lua` (every scenario of every track at every length through the real manager, 3.6 million assertions), `weather_gameplay.lua`, `weather_isolation.lua`, `weather_dry_identity.lua` (above), `weather_ai.lua`, `weather_fx.lua` (the emitter path of a track's own weather), `weather_gpu.lua` (rain/snow volume constants, wheel spray of twelve karts, splashes, puddles, shelter, tyre marks), `weather_audio.lua`, `weather_puddle_ai.lua` (steering round standing water: one held decision, chains, limits, states, bends, road edge, offset, lifting before water, switches, temperament), `weather_hydro.lua` (aquaplaning through the real controller: threshold, symmetry, determinism, events), `weather_snow_kinds.lua` (packed snow, slush, thaw, the grip blend, the planning of the thaw from its own stream), `weather_look.lua`, `weather_perf.lua` (cost and no per-frame allocation), `weather_progression.lua`, `weather_debug.lua`; Python: `test_weather_assets.py` (generated meshes, shader / material / constant agreement, components in every race collection, predicates), `test_weather_distribution.py`, `test_frostfire_snowdrifts.py`; all are part of `./tools/validate`.

## 13. Dependencies

| Dependency | Decision | Reason |
|---|---|---|
| SplitMix64 for Defold (`indiesoftby/defold-splitmix64`, native) | **REJECTED** (the *algorithm* is used) | native only, the plain-Lua tests could not load it, would be the first dependency; own pure-Lua port, bit-exact |
| Defold Automation Bridge (`defold/extension-automation-bridge` 2.5.0) | **not used for these tests** (installed separately as an opt-in debug engine, [automation-bridge.md](automation-bridge.md)) | the existing probes, `--config` and the capture tools start races, vary seeds, read state and take screenshots; its network binding and missing licence remain reasons to keep it out of the weather work |
| Acid Rain (`approboGames/AcidRain`, MIT) | **REJECTED** | pure-Lua 2D sprite-per-game-object system, `math.random`, garbage per frame; the GPU volume costs no CPU at all |
| Native ParticleFX | **no longer used for the dynamic weather** (still for a track's own always-on weather, fire, smoke, sparks) | particles are flat world-space quads without billboarding, capped at 4096, and cannot lean with the camera's speed; the vertex-program volumes are billboarded, unbounded by that cap and one draw call each |
| Defold PBR (`defold/asset-pbr`, `defold/defold-pbr`) | **REJECTED** | would replace, not extend, the stylized pipeline; a stylized wet look is wetness, darkening, a Fresnel sky mirror and glints in the existing world shader |
| Cubemap render targets (1.14) for reflections | **not used** | the track's own sky colours, horizon and light glows give the stylized mirror at no cost; a render-target cubemap would add a pass per frame for little gain |
| Tween / noise libraries | not added | the shaders have value noise, the blends are pure functions of the simulation |

No dependency was added; `game.project` is unchanged.

## 14. Measurements

Final numbers of the Dynamic Weather 2.0 pass; raw data under `docs/reports/`.

**Seed distribution** (400 seeds per track, section 3; `tools/validation/weather_distribution.py`): precipitation in 58-75 % of the races (was 21-46 %), every scenario within 2.3 sigma of its weight, identical seeds give identical weather, no gameplay RNG touched (`tests/weather_isolation.lua`, `weather_distribution.lua`).

**Native races, twelve drivers, real Bullet physics** (`weather_probe.py`, debug engine, software GL under Xvfb: this proves the logic, the physics and the stability, not the frame rate; every race finished 12 of 12 with **0 engine warnings and 0 errors**; `build/evidence/weather-native/`, the timeline of each race is printed from the live manager):

| Race | Laps | Weather (seed) | Changes | Peak rain / wet / snow | Events seen | Mean race time vs the dry race of the same seed |
|---|---:|---|---:|---|---|---|
| Iron Chorus, Headliner | 3 | rain front (7001) | 5 | 0.63 / 0.85 / 0 | cloudy > drizzle > light rain > rain > light rain; 142 splashes | 240.5 s vs 236.6 s (+1.6 %) |
| Iron Chorus, Headliner | 3 | forced heavy rain | 0 | 1.0 / 1.0 / 0 | 280 splashes | 243.8 s vs 236.6 s (+3.1 %), 1 recovery |
| Thunderforge, Headliner | 5 | storm (7002) | 6 | 1.0 / 1.0 / 0 | cloudy > drizzle > light rain > rain > heavy rain > ... > light rain; 220 splashes | 501.6 s vs 492.2 s (+1.9 %) |
| Razorline Riot, Headliner | 7 | wet day (7003) | 4 | 1.0 / 1.0 / 0 | rain > heavy rain > light rain; 332 splashes | 571.3 s |
| Cathedral of Ash, Headliner | 7 | clearing rain (7004) | 4 | 0.67 / 0.85 / 0 | partly cloudy > cloudy > drizzle > light rain > rain > ... > partly cloudy; 125 splashes | 685.8 s |
| Cathedral of Ash, Encore | 9 | clearing rain (7004) | 4 | 0.67 / 0.85 / 0 | the same; 138 splashes | 861.2 s |
| Frostfire Run, Headliner | 7 | snow front (7005) | 3 | 0.73 / 0 / 0.75 | cloudy > flurries > light snow > snow | 694.7 s |
| Frostfire Run, Legendary Set | 11 | snow front (7005) | 3 | 0.73 / 0 / 0.75 | the same | 1070.3 s |

The race lengths of the brief are covered as 3 (Iron Chorus), 5 (Thunderforge), 7 (Razorline, Cathedral, Frostfire), 9 (Cathedral, Encore) and 11 laps (Frostfire, Legendary Set). The 3- and 5-lap races are Headliner races bounded to that length (`racing.foundation_laps`); the weather timeline depends only on the lap count, not on the difficulty. Where a dry race of the same seed exists (Iron Chorus, Thunderforge) the wet race costs the field 1.6-3.1 % of its time (every driver slows by its own response) with 0-1 recoveries and no wall hit; the other races have no dry baseline in this series (Cathedral is a wall-heavy track: 6 and 9 wall contacts in 12-car races of 7 and 9 laps, Razorline 1, Frostfire 0-4), so they show stability, not a wet-versus-dry cost.

**Frame time on a real GPU** (AMD Radeon 780M, Vulkan, debug engine, 1920 x 1080, 12 s per run with the kart driving, `benchmark.py` + `racing.review_node`, dynamic resolution off; the old weather system is the `HEAD` tree built in a scratch worktree, runs alternated; median frame time, mean over the runs; raw JSON in `build/evidence/weather-bench/`):

| Case (HIGH) | Old weather | Weather 2.0 | Runs |
|---|---:|---:|---:|
| Iron Chorus, dry (the weather system off) | 7.53 ms (130 fps) | 7.66 ms (127 fps) | 5 + 5 |
| Iron Chorus, heavy rain | 8.42 ms (118 fps) | 8.44 ms (117 fps) | 2 + 2 |
| Iron Chorus, light rain, road at 0.45 | - | 8.46 ms (117 fps) | 2 |
| Frostfire Run, dry | 7.01 ms (139 fps) | 7.08 ms (136 fps) | 2 + 2 |
| Frostfire Run, heavy snow | 7.33 ms (133 fps) | 7.09 ms (140 fps) | 2 + 2 |

The dry difference (+0.13 ms on Iron Chorus, +0.07 ms on Frostfire) lies within the spread of the runs (Iron Chorus dry, Weather 2.0: 7.40-8.00 ms). Weather 2.0 costs **+0.8 ms (+10 %)** on Iron Chorus in light or heavy rain and nothing measurable in heavy snow on Frostfire, the same as the old always-on rain emitters did while being far more visible; p95 11.5 ms, worst frame 18-20 ms. Quality tiers, Iron Chorus, heavy rain, one run each: PERFORMANCE 4.30 ms (219 fps), LOW 5.36 ms (178 fps), HIGH 8.44 ms (117 fps), ULTRA 10.34 ms (94.5 fps). Software-GL screenshots and the Xvfb races say nothing about frame rate; these numbers come from the real GPU session.

**Lua cost per frame** (`tests/weather_perf.lua`, twelve karts, two minutes of heavy rain, a plain-Lua stand-in): weather step 1.1 us, kart multipliers x12 1.0 us, AI terms 0.9 us, shader constants 0.9 us, puddles (fill, 12 karts, events) 15.8 us, rain / snow / spray sample 7.5 us, per-view constants 2.5 us, tyre marks x24 wheels 16.5 us: **46 us per frame in all**, memory growth below 11 KB over 7200 frames (no per-frame allocation, asserted).

**Dry identity**: `tests/weather_dry_identity.lua`, 204 assertions over a full twelve-driver field on four tracks: bit for bit the same race with the weather system on (clear sky, dry road) as with none.

**Visual evidence** (real race camera, same place, same camera, old build beside the new one): `docs/images/weather/compare/*.jpg`, twelve states (sunny, cloudy, light rain, heavy rain, the rain has stopped, drying, light snow, heavy snow, snow on the road, a kart in snow, a kart in a puddle, a wet trail), made by `tools/render_audit/weather_evidence.py --label before / after` and `--pair`. They are software-GL screenshots: shape and colour are exact, the frame time is not.

**Follow-up measurements (2026-10-19).**

*A cloudy sky* (Iron Chorus, same place and camera, `weather_evidence.py`, mean HSL of the sky strip): saturation 0.73 sunny > **0.44 cloudy** (it was 0.57) > 0.38 light rain > 0.26 heavy rain, sky lightness 0.73 > 0.67 > 0.65 > 0.52: a clearly overcast sky that stays bright, and the ladder sunny > cloudy > light rain > heavy rain reads in that order.

*Steering round puddles* (AI, `tests/weather_puddle_report.lua` and the per-pass comparison, one driver alone on the road so that nothing else moves, the same seed with and without the decision, forced heavy rain (rain on Cathedral), two laps, all twelve drivers). A run is chaotic (a different line changes everything after it), so the comparison is **per puddle pass**: the depth x time under the kart on the very same pass, with and without the decision, over every pass of every driver:

| Track | passes where the driver dodged | water depth x time without -> with | better / same / worse |
|---|---:|---|---|
| Iron Chorus | 79 | 21.9 s -> 12.4 s (**-44 %**) | 47 / 12 / 11 |
| Razorline Riot | 100 | 7.5 s -> 1.1 s (**-85 %**) | 44 / 5 / 2 |
| Cathedral of Ash | 82 | 13.0 s -> 3.8 s (**-71 %**) | 50 / 5 / 4 |
| Thunderforge | 35 | 7.5 s -> 5.7 s (**-25 %**) | 23 / 1 / 9 |

Over **all** passes (also those where no dodge was decided) the water falls by 39 / 79 / 57 / 11 %. The first version (re-deciding every tick) worked on two tracks only (-36 / -69 %, +/-0 on Thunderforge and Cathedral), and a held lane without the release range made Cathedral worse (+43 %): the hold lasted for "almost a lap ahead", a puddle behind the kart. Variants dropped on the way: latching the side only (the same sum), making up for the kart's lag in both directions (it steered the lane into the water), judging the lane from the racing line alone (the dodge flickered). **Real engine** (Bullet, twelve drivers, three laps, Thunderforge storm, `racing.ai_puddles=0` against the default, one race each): 63 against 58 aquaplaning events, 21 against 24 wall contacts: the stand-in's -25 % is not visible in a single native race (the field is too chaotic for one race, the native numbers of the first version, -17 % / -30 % on two tracks, were from the earlier decision); a native re-measure of the final decision over several seeds is open.

*Aquaplaning in the real engine* (Bullet, twelve AI drivers, Headliner, three laps, forced heavy rain / the storm / the wet day / the rain front, 0 warnings, 0 errors, `build/evidence/weather-native/final4/`): `hydroplane` events per race Iron Chorus 62, Thunderforge 52, Cathedral 27, Razorline 36 (of 265 / 142 / 77 / 139 splashes), wall contacts 2 / 9 / 4 / 2-6 (Razorline, three race seeds), recoveries 0, the field loses 3.8 % (Iron Chorus: 245.5 s against 236.6 s dry) and 2.4 % (Thunderforge: 305.3 s against 298.2 s dry) of its time. With `racing.aquaplaning=0` the Thunderforge storm took 303.3 s and had **0** wall contacts, so aquaplaning costs about 1.5 % and 9 contacts there (21-24 contacts with the first kick of 6.0 and a bolder pace into water; found by this switch, not by looking at the code). A real **video** of the running game (ffmpeg on the Xvfb display, 12 fps, `docs/images/weather/video-hydro-frames.jpg`): a kart at 90-110 km/h through the puddles of Iron Chorus throws a full-strength fountain at every entry.

*Weather skill* (`tests/weather_handling_report.lua` for the surfaces; `solo_time.lua`-style runs for the drivers: each driver alone for three laps, dry and wet, the shipped values; the numbers are the pace relative to the field, **negative = the weather cost this driver less than the field**; rain: Iron Chorus and Razorline Riot, snow: Frostfire Run; a lone driver has no traffic and no collisions, so the comparison is clean, the sd between the two tracks is 1-2 %):

| Driver (skill rain / snow) | rain | snow |
|---|---:|---:|
| **Tex Rivers** (0.95 / 0.55) | **-1.7 %** | +0.5 % |
| **Luca Moretti** (0.90 / 0.50) | **-1.1 %** | +0.3 % |
| **Rhythm Kaur** (0.55 / 0.95) | -1.1 % | **-2.7 %** |
| **Valen Koa** (0.50 / 0.95) | -1.1 % | **-0.9 %** |
| the five neutral drivers (Kira, Nia, Sage, Leo, Imani) | -0.6 .. +0.8 % | -0.9 .. +0.0 % |
| Jax Monroe (0.05 / 0.10) | +0.6 % | **+1.9 %** |
| Zoe Volt (0.20 / 0.20) | **+1.6 %** | **+3.2 %** |
| Mika Blaze (0.10 / 0.15) | **+2.1 %** | +0.7 % |

Honest reading: Tex in the rain and Rhythm in the snow stand clearly apart from the field (-1.7 and -2.7 %, about 4 and 8 s over a three-lap race); Luca and Valen do about as well as the best neutral drivers, not better than them; the three hard attackers lose 0.6-3.2 %. The cautious neutral drivers (Imani, Leo) lose more in the rain than the field (+0.8 / +1.0 %): their temperament lifts. In **field races** (twelve drivers, three tracks, three seeds) the finishing order moves by one to three places toward the specialists and away from the attackers, but those races are too chaotic for a single number (an sd of 2 % between races); the first design (a perception bias only) was measured and **failed**: the bold attackers gained places in the wet because misjudging the grip costs nothing physically (the AI plans corners at 27 m/s2 against about 35), which is why the unskilled now lose pace explicitly.

*A thaw in the real engine* (Frostfire Run, Headliner, five laps, `racing.weather_scenario=snow_front`, `racing.weather_seed=7011`, `racing.weather_thaw=1`, twelve drivers, 0 warnings, 0 errors, `build/evidence/weather-native/thaw2/`): clear cold > cloudy > flurries > light snow > heavy snow (snow on the road 1.00) > **warm 0.82 from 32 % of the race**: the road wets (0.22 > 0.69 > 0.75, capped at 0.75) while the cover melts (1.00 > 0.91 > 0.70 > 0.51), slush the whole time; the warm spell ends and the road dries slowly (0.74 > 0.31) while the rest of the snow is packed (0.13 > 1.00 over the last 35 % of the race). The field takes **+1.4 %** (498.6 s against 491.7 s dry, the same race seed), 0 recoveries, 4 wall contacts (the dry race had 7).

*The kinds of snow in the picture* (`docs/images/weather/snow-kinds.jpg`: loose, packed, slush, a kart in slush, real camera, Frostfire Run).

## 15. Known limits

- Snow has three kinds (loose, packed, slush), but slush comes only from a thaw (or a locked wet road): there is no *wet snow falling* state, and packed snow is one value for the whole road (the tyre marks show where it has been driven, the physics do not care where on the road a kart is). Only Frostfire has snow.
- Puddles are visual patches, not a water simulation: a little grip below 17 m/s, aquaplaning above it (section 6). The AI steers round them and lifts before the ones it cannot avoid, on all four rain tracks (section 14); a native re-measure of the final decision over several seeds is open, and in a bend, a pass or on a route it never leaves its line for a puddle.
- In split-screen co-op each view has its own rain, spray and marks map (the second view follows kart 2), but the HUD indicator is part of the single-player HUD only.
- The tyre-mark map is planar: a road that lies over another road shows the marks of the followed kart's level only (marks of another level, 1.8-4.2 m away in height, fade out).
- The full sky mirror, the glints and the rain rings of the wet road need the MEDIUM tier or higher; PERFORMANCE and LOW show the rain, the darkening, a flat horizon sheen, the puddles as brighter patches and the spray.
- The weather sounds are synthesized noise: honest rain and hiss, no recorded rain on a roof, and the wind layers exist only on the tracks whose bank has them.
- A human playtest of the feel is still needed; every tuning value is data.
- A kart that has crossed the line is on its cool-down lap and may follow the jump approach beside the Razorline pit exit, which the pit-lane check of the native probe flagged in 3 of 8 wet races (always a finished kart, at node 12-13, with no aquaplaning; also without the cornering limit). The probe now counts finished karts apart (`FOUNDATION_PIT ... after_finish=`) and keeps the rule for karts that are racing. Why a finished kart leaves the road there is not examined: it is the cool-down, not the race.
- The weather skills decide pace and mistakes; a human player in the same wet race is not helped by any of it. A "wet specialist" does not spin less or slide less visibly: the kart's grip is the kart's, which is why the effect is measured in time, not in spins.
- The slush spray is darker, lower and denser than the powder (a video of the real game, `docs/images/weather/video-slush-frames.jpg`) but stays subtle at speed 80 km/h on a straight; it is judged from a recording of the running game, not on a human's screen.
