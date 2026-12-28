# Grip contract (Sprint 6, G06)

How weather, track surface and tyres reach a kart. No physics of its own: this names what exists and what a further system has to keep.
Models and numbers: [weather](weather.md), [weather-3.0](weather-3.0.md), [pit-strategy](pit-strategy.md).

## One window per tick

`game/main/runtime.lua`, for every kart, before `controller.step`. All values are multipliers on the kart; a missing one counts as 1.

| Order | Source | Module | Writes |
|---|---|---|---|
| 1 | Track grip zones (`track.json` `grip_zones`) | `core/track/zones.lua` | resets and sets `grip_scale`, `yaw_scale`, `charge_scale`; `on_ice` in a frost zone |
| 2 | Road under this kart (global weather, or its band of the local surface) | `core/weather/gameplay.lua`, `lines.lua` | `grip_scale`, `yaw_scale`, `slide_scale`, `exit_scale`, `exit_time_scale`, `brake_scale`, `traction_scale`, `drift_steer_scale`, `lat_limit`, `speed_scale` |
| 3 | Standing water | `core/weather/puddles.lua` | further loss inside a puddle, `yaw_kick` |
| 3a | The ice floor of a shortcut (`ice` of a route in `track.json`: `id`, `from`, `to` (points of the route), `width`, `grip`, `steer`, `traction`, `charge`, `lat`; Sprint 6 F05-T05, Frostfire Run's Glacier Cut) | `core/track/zones.lua` (`zones.ice`) | multiplies `grip_scale`, `yaw_scale`, `traction_scale`, `charge_scale`, lowers `lat_limit`, sets `on_ice` (the tyre set is judged as in a frost zone), emits `zone_enter` of kind `frost` |
| 3b | Hot grates (Iron Chorus, Sprint 6 I01-T10): a live `timed_hazards` entry of kind `grate` under a grounded kart | `core/track/zones.lua` (`zones.grates`, footprint `gimmicks.on_grate`) | `grip_scale`, `yaw_scale`, `traction_scale`, `speed_scale`, `charge_scale` (multiplied, after the road so the weather's slots survive), `lat_limit` (the lower of the road's and the grate's `lat`). The Forge Grate (Sprint 6 I01-T12, `cue` "forge", the finale) uses the same row with `yaw_scale` .4 and `speed_scale` .85 only: a steering lock and a drag, grip and traction untouched. The Deck Rivets (Sprint 6 R02-T12, `cue` "rivets", Razorline Riot's finale bend) use it with `grip_scale` .85, `yaw_scale` .88 and `charge_scale` .30 only: a tax on the drift, speed and traction untouched (`tests/razorline_rivets.lua`). The Gravel & Dust fields (Sprint 6 R02-T10, `cue` "gravel", Razorline Riot's bridge S) use it with `grip_scale` .72, `traction_scale` .80, `lat_limit` 9 and `speed_scale` .93: a loose surface on the edge of the deck, steering and drift charge untouched (`tests/razorline_gravel.lua`). The Stage Fog fields (Sprint 6 C03-T10, `cue` "fog", the Cathedral Circuit's ruined gallery) use it with `grip_scale` .78, `traction_scale` .85, `yaw_scale` .95, `lat_limit` 9.5 and `speed_scale` .96: a damp film on the outside of a bend, drift charge untouched (`tests/cathedral_fog.lua`). The Steam Vents (Sprint 6 T04-T10, `cue` "steam", the outside of Thunderforge's Forge bend) use it with `grip_scale` .6 and `traction_scale` .75, no `lat_limit`, and with the wind's `carry` (5 m/s, away from the barrier the nozzles stand behind): a wet edge whose jet blows a kart off the wall it slides toward; steering, speed and drift charge untouched (`tests/thunderforge_steam.lua`). The Stone Drips field (Sprint 6 C03-T12, `cue` "drips", the last bend of the Cathedral Circuit, the inside edge) uses it with `grip_scale` .62, `traction_scale` .72, `yaw_scale` .92 and `lat_limit` 8: a slick of wet flagstones, the lowest grip of any grate, **top speed and drift charge untouched** (`speed_scale` 1, no drag; `tests/cathedral_drips.lua`). The Ice Bridge Winds (Sprint 6 F05-T10, `cue` "icewind", the lee half of the climb of Frostfire Run's High Road) use it with `grip_scale` .7, `traction_scale` .8 and a `carry` of 5 m/s toward the open edge: ice under a gust, steering, speed and drift charge untouched, the other half of the deck always calm (`tests/frostfire_winds.lua`). The heat fields (Sprint 6 F05-T06, `cue` "heat", Frostfire Run's Lava Vent Bypass) are the first grates with a `route`: they lie on one half of the lane of a shortcut, in their own frame, and use the row with `grip_scale` .5, `traction_scale` .25, `lat_limit` 3.5 and `speed_scale` .5: whoever drives through loses the time the shortcut saves; at least 3 m of the lane stay free beside each (`check_heat` in `tools/validation/expanded.py`, `tests/frostfire_vents.lua`) An icefall (`cue` "icefall", `brittle`, F05-T11) is no surface and is skipped here: `gimmicks.collide` smashes it. The Cinder Drifts (Sprint 6 F05-T12, `cue` "cinder", the basalt bend after Frostfire Run's leap) use the row with `grip_scale` .5, `lat_limit` 5 and `charge_scale` 2 only: side hold goes, a drift charges twice as fast, traction, steering and speed untouched (`check_cinder`, `tests/frostfire_cinder.lua`). |
| 4 | Pit lane pace, tyre set (wear, compound, damage) | `main/runtime.lua` with `core/pit/tyres.lua` | `grip_scale`, `speed_scale`, `traction_scale`, `tyre_brake`, `slide_scale`, `yaw_scale` |

## Rules

* Grip is zone x road x tyre set, each once. Nothing carries over from the tick before.
* Player and AI drivers get the same road. The AI's weather response (`core/weather/response.lua`) changes decisions only.
* Without weather, or on a dry road, the road slots stay empty and the handling is the dry handling.
* Missing data is neutral: no road table reads as dry, an unknown compound as the dry one.
* On the ice of a frost zone the tyre set fits as its compound's `ice` value says (`tyres.ICE`), under any sky: grip, traction and braking. The top speed follows
  the road only, so that driving onto the ice does not brake the kart. New sets: frost 0.69, rain 0.55, speed 0.50 grip on the ice under a clear sky.
* The speed set has no tread: it pays on any snow, so the frost set fits better from flurries on.
* A new road or tyre state multiplies the slots inside this window. It does not write grip anywhere else and does not add a second formula.

## Test paths

| Path | What it is in the game | Covered |
|---|---|---|
| Wet | Rain profiles of Iron Chorus, Razorline Riot, Cathedral of Ash (no heavy rain) and Machine Reign | composition, the wet set grips best, a rain track takes no snow |
| Cold | Frostfire's snow profile and its three ice zones | composition on snow and on ice, the snow set grips best in snow, the snow track takes no rain |
| Hot | No road or tyre temperature; brake disc glow is visual only. The one hot surface is the Hot Grates of Iron Chorus (row 3b): a fixed multiplier while the grate glows, the same for every kart and compound | burning places grip like any other road; `tests/iron_chorus.lua` (grate on/off, edge, air, middle, outside lane), `tests/hazard_contract.lua` (safe line) |

A race in the game always has weather, drawn from the track's profile. Automated runs stay dry unless they ask (`app/race_options.lua`).

## Known properties

* The ice does not change the recommendation: over a whole lap on the otherwise bare road the speed set stays fastest under a clear cold sky (twelve drivers,
  three laps, about 11 s ahead of the frost set), the way slicks are a fair gamble on a patchy road. The forecast, the AI's stops and the road call read the weather only.
* Ice zones and snow multiply: heavy snow on the ice lake brings a new speed set to about 0.35, the lowest value the contract measures.

## Check

`tests/grip_contract.lua` (`GRIP_TABLE=1` prints the values) and `tests/test_grip_contract.py`, both part of `./tools/validate`.
In the engine: `tools/validation/weather_probe.py <debug engine> --track <id> --state heavy_rain` (see its header).

## Later sprints

Neither has an interface yet; this is only where they connect.

* Sprint 14 (day and night, race day atmosphere): look only. If it ever changes the road, it goes through the weather's road table, not through a kart.
* Sprint 20 (new drift and physics, after the demo): a new controller has to keep reading the slots above, or move this contract with them.
