# Physics and collisions (Sprint 6.5, package 6.5.15, 2027-01-01)

Handling: `docs/architecture.md`, kart section. Pit lane and routes: `docs/nav-contract.md`.

## What the game uses

| Part | How | Where |
| --- | --- | --- |
| Physics engine | Bullet 3.25 (`[physics] type = 3D`), the same version in Defold 1.14.1 and 1.14.2 | `game.project` |
| Walls | 5,867 static bodies on the five tracks together, one kinematic sphere per kart (radius 0.85 m), message `contact_point_response` | `game/core/kart/body.script` |
| Ground, ramps, decks | rays, answered at once (`physics.raycast`) | `game/core/track/bullet.lua` |
| Camera and rewind against walls | rays | `game/core/camera/chase.lua`, `game/main/cameras.lua`, `game/core/rewind/director.lua` |
| Kart against kart | own Lua code, circles | `game/core/race/contact.lua` |
| Checkpoints, laps, boost pads, ramps, hazards, pit lane, shortcuts, recovery | own Lua code, positions compared once per step | `game/main/runtime.lua` and the modules it calls |

Not used, found by a search through every script and every collision object: **Box2D** (`b2d.*`, joints), trigger objects,
physics listeners and rays answered later. The engine contains Box2D, but creates only the Bullet world. So the new
Box2D 3.2, its worker threads and its changed joints do not concern this game, and there is nothing to measure.

The release notes of 1.14.2 name only Box2D under physics. The compiled physics settings of both versions are equal.

## The order of calls

Measured in both engines, every step and every picture written down:

1. `fixed_update` of `bootstrap.script`: the whole race moves on by 1/60 s (`runtime.step`).
2. `fixed_update` of `body.script`.
3. The physics step, then the contact messages **of this step**.
4. Steps 1 to 3 again if the picture has to catch up. At most two steps: `engine.max_time_step = 0.033` cuts off the rest, so below 30 pictures a second
   the race runs slower instead of jumping. (`physics.max_fixed_timesteps = 2` does **not** limit this: with a longer `max_time_step` the engine called
   `fixed_update` three times a picture, each with its own contacts.)
5. `update`, once a picture.

Rules that follow from it:

- **Anything that counts contacts belongs to the step, not to the picture**: clear it in `fixed_update`, never in `update`.
- A contact arrives after the race step that caused it. Lua code sees the pushed position in the next step; `runtime.step` therefore starts its segment for gates where the last one ended (`kart.end_x`).
- One wall can send several messages in a step. `significant_collision` is sent for the part that pushes the kart out; listeners that act once (damage, sound, reactions) have their own pause.

## Fault found and corrected

`body.script` adds up how far a kart was already pushed out, so that two wall pieces do not push twice. It cleared this
sum in `update`, once a picture. With two or more steps in a picture the push of the first step was taken off the second one:

| Wall trials on Iron Chorus | Contacts | Corrected too little | Most |
| --- | --- | --- | --- |
| 30 Hz, before | 1,482 | 625 | 13.7 cm |
| 30 Hz, after | 1,474 | 0 | 0 |

No kart came through a wall because of it, it stood in the wall for a moment. The fault is as old as the script and has
nothing to do with 1.14.2. Now the sum is cleared in `fixed_update`. With one step per picture nothing changes.
Test: `tests/body_correction.lua` (60, 30, 20 Hz and uneven pictures; fails with the old line).

Because of this fault a race depended on the frame rate as soon as a kart touched a wall. Trials repeated at 30 and 60 Hz, every pair of runs compared:

| Same to the last digit | Before | After |
| --- | --- | --- |
| Razorline Riot, 11 trials | 37 of 165 | 165 of 165 |
| Frostfire Run, 25 trials | 150 of 375 | 304 of 375 |

The rest on Frostfire differs by millimetres to centimetres, mostly in height; the cause was not looked into.

## Old engine against new engine

Two throwaway copies: the state of the tag `baseline/defold-1.14.1`, built and run with 1.14.1, and the branch, built and run with 1.14.2. The collision data of both are equal.

**Single trials** (`tools/validation/collision_probe.py`: walls, joints, props, ramps from the side, jumps, openings, launches, walls from outside), 2,786 on five tracks:

| | 1.14.1 | 1.14.2 | 1.14.2 with the correction |
| --- | --- | --- | --- |
| Through a wall | 0 | 0 | 0 |
| Jumps / landings | 160 / 240 | 160 / 240 | 160 / 240 |
| Recoveries | 946 | 946 | 946 |
| Wall hits above 1 m/s | 7,891 | 7,889 | 7,877 |
| Most contacts of one kart in a step | 5 | 5 | 5 |

Jumps, landings, recoveries and gates were the same in every single trial of the old and the new engine. 95 trials differed in small things (one light touch
more or less). Repeated, the old engine differed from itself just as often (15 of 84) as from the new one (9 to 17).

**Jumps, pit lane, recovery** (`cut_probe.py`, `pit_probe.py`): 78 and 55 scenarios, all passed in both engines, the same gates and laps in every one.

**Whole races**, twelve karts, five laps, five tracks, dry and in heavy rain, 30 races: all 360 karts finished with the right number of gates and laps
(40,680 gates, 1,800 laps). Checked after every step: no gate left out, twice or out of order, no lap without the line, no pad, jump or recovery reported twice in
a step. At most 5 contact messages in a step, the engine allows 128. Races in which nobody touched a wall were equal to 0.1 mm over the whole race.

**Frame rates**, 87 trials at 20, 30, 60, 120 and 240 pictures a second, and at 20, 30 and 60 with the settings of the shipped game: no kart through a wall,
jumps, landings and recoveries the same at every rate. With the correction the number of contact messages is the same too (4,888 each time, one run 4,889; before 4,888 to 4,934).

## Open

**A quarter of the hard wall hits does nothing to the tyres.** If a kart only touches the wall in the step of the impact (penetration 0), `body.script` takes its
speed away and sends `wall_contact`, but not `significant_collision`; a step later the kart is slow. 505 of 1,807 first hits from 11 m/s (28 %), the same in both
engines and older than Sprint 6.5. Those hits cause no tyre damage and do not count as a collision for the AI, score, reactions and highlights. Reporting
them would mean up to 40 % more wall hits with damage, so it is a question of balance for the owner and not changed here.

## Repeat it

```
RIFF_TRACK=razorline_riot python3 tools/validation/collision_probe.py <dmengine> --abuse      # all trials of a track
gamescope --backend headless -r 30 -- <the command above>                                     # the same at 30 pictures a second
python3 tools/validation/run_lua.py tests/body_correction.lua
```

`display.update_frequency` has no effect here: the game sets the rate itself (`game/core/preferences/runtime.lua`). If a setting is given twice with
`--config`, the engine takes the first one.
