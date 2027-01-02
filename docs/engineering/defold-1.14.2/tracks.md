# The five tracks with Defold 1.14.2 (Sprint 6.5, package 6.5.20, 2027-01-02)

All five tracks were driven through with the old engine (tag `baseline/defold-1.14.1`) and the new one
(`9bad1f69`) on the reference laptop under Linux. **No fault came with the upgrade; nothing in the game was changed.**
The signed sheets with every shortcut, jump, trap and pit bay are `6.5.20_TRACK_01.md` to `05` in the sprint's report folder.

## What is the same

- The data of the tracks: gates, shortcuts, ramps, traps and pit lanes have the same values. Only Iron Chorus and
  Razorline Riot use shared parts since 6.5.09.
- A whole race of twelve karts, dry, five laps. On the Cathedral and on Frostfire every kart is at the same place to
  0.1 mm from start to flag. On Razorline and Thunderforge the karts are never more than 6 mm apart; winner, times and places are the same.
- In bad weather, and on Iron Chorus always, two races part after 55 to 345 seconds and end with other places. What starts
  it between the versions is a wall contact (the correction of 6.5.15). Iron Chorus also parts between two runs of the **same** version.
- The picture rate does not decide a race: 30 and about 120 pictures a second give the same race to 0.1 mm on four of
  five tracks (Iron Chorus: see above). LOW and HIGH also give the same winner and places there.

## What is faster

On the Radeon 890M (Vulkan, HIGH, 1280×800, dry, twelve karts) the new version reaches 169 to 214 pictures a second where
the old one reached 99 to 126: 57 to 84 % more. The slowest hundredth of the pictures takes 9.5 to 12.5 ms instead of 13.3 to 18.2 ms. The
gain comes from the engine: the state right after its change (`f96d6223`) already ran at 157 and 202 on Iron Chorus and
Thunderforge. The RTX 5070 with Vulkan is not part of this and stays slow until Defold 1.14.3
([linux-backends.md](linux-backends.md)).

## Good to know when testing races

- The game waits **20 seconds** for the last karts after the player has finished (`classification_timeout` in
  `game/content/foundation/results.lua`), then it shows the result and the highlights, and the race stands still. A test that
  waits for all twelve karts must raise this limit in its own copy.
- Bad weather needs two switches: `racing.weather=on` and `racing.weather_preset=heavy_rain` (or `heavy_snow`). Rain on the
  Cathedral is a state instead, `racing.weather_state=rain`. A wrong name is ignored without a word and the race stays dry:
  set `racing.weather_log=1` and read the line `[WEATHER] scenario=`.
- A race log that stands still for all karts at once is a pause. A gamepad that appears or vanishes does that, also the
  virtual pad of another program. Hide `/dev/input` from the engine.
- `cut_probe.py` and `track_elements_engine.py` write their logs to one shared folder. Two runs of the same shortcut at
  the same time mix their counters and report a false `heat fields met`.
- In `track_elements_engine.py` the trials `slow` and `angle` of the Lava Vent Bypass start at no fixed moment of the
  race clock. One of ten runs met the heat and took 16.60 s instead of 11.35 s.
- `warning_shots.py --all` measures beside the lamp when it stands next to the camera (`organ_shutter_*`, `stone_drips`) and
  cannot see traps on a shortcut from the road (`vent_heat_*`, `bridge_wind`). Look at the picture before calling it a fault.

## Found, older than the upgrade, not changed

| Risk | Where | What |
|---|---|---|
| R55 | `cutline_alley`, `catwalk_cut`, `maintenance_cut` | An oblique run that counts as failed still wins 0.9 to 1.8 s against the road |
| R56 | `hammer_sweeper_1`, `hammer_sweeper_2` | The warning lamp is dark for 0.2 s when the hammer starts to move; the slow creep of 1.5 cm stays below the limit that keeps the lamp on |

D-04 to D-14 of the [release gate of Sprint 6](../track-engineering-sprint-6/release-gate.md) are unchanged.
