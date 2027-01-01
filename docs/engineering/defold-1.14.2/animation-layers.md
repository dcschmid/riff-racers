# Animation layers: the controller (Sprint 6.5, package 6.5.12, 2027-01-01)

`game/core/racers/animation_layers.lua` plays the clips of one driver: the base clip on the whole body and gestures of the head on a layer over it. **The game uses it since 2027-01-01** (owner's order after the
pilot of package 6.5.14, [In the game](#in-the-game)). Skeleton, clips and what layers do in 1.14.2: [driver-rig-contract.md](driver-rig-contract.md).

It carries out and does not decide. Which clip fits the driving stays in `driver_motion.lua`, which reaction fits the race in `game/core/reactions/`. It gets no race data and gives none back.

## Interface

```lua
local layers=require "game.core.racers.animation_layers"
local s=layers.new(url,layers.clips(definitions.driver(id)),id)      -- one per model; id only for the log
layers.base(s,"drive_idle")                                          -- whole body, always a loop
layers.base(s,"steer_left",nil,nil,.4); layers.cursor(s,.6)          -- a guided clip follows the cursor
layers.request(s,"head",{clip="react_nod",priority=2})               -- true, seconds | false, reason
layers.step(s,dt)                                                    -- once a picture
```

| Call | Does |
| --- | --- |
| `clips(driver)` | The clips of a driver (entry of `racers.json`) under general names. This is the place for clips only one driver has: `motion_clips` may say `"react_nod": "luca_nod"`, its length goes into `clip_seconds`. |
| `base(s, clip, rate, blend, cursor)` | Starts a base clip. Returns the clip that runs and whether it is the one asked for. |
| `request(s, layer, req)` | `clip`, `priority` (1), `rate` (1, limited to 0.5 to 1.6 like in `driver_motion`), `blend` (0.2 s), `offset` (0 to 1), `hold` (repeat until `release`), `cursor` (0 to 1: the gesture stands there and only `seek` moves it, until `release`). Refusals: `gone`, `layer`, `paused`, `base`, `clip`, `busy`. |
| `seek(s, layer, cursor)` | Moves a gesture that was asked for with a `cursor`, also while it still waits. |
| `release(s, layer, blend)` | Lets the gesture fade out. |
| `cancel(s, layer)` | Takes this one layer off at once; the head jumps (45° in one picture measured). |
| `pause(s, on)`, `close(s)` | Pause, end of the model (before or after `go.delete`; every later call does nothing). |
| `clear(s)`, `reset(s)` | Race restart: every layer off and no pause. `reset` also starts the idle loop. |
| `state(s, layer)` | The gesture and `in`, `on` or `out`. |
| `shown(s, layer)` | For the recorder: general name of the gesture and its cursor; nothing once it leaves. |

## Rules

1. **The layers.** `head` from the neck up. `body` and `arms` are defined and switched off (`allowed=false`): with today's clips the hands would leave the wheel. Steering is part of the base clip, because hands,
   steering wheel and front wheels are one motion. Reactions have no layer of their own: they would need the same bones as the head, and only within one layer can the engine cross over from one gesture to the next.
2. **Priority.** One gesture per layer, and none on two layers that share bones. The higher priority wins, at the same priority the one that came first. The order of the calls does not change the result.
3. **Over which base clip.** `drive_idle`, `steer_left`, `steer_right`, `boost`. When another one starts (a hit, a landing, a drift), the gesture leaves with the blend of that clip, and new ones are refused.
4. **Leaving.** The engine cannot fade a layer out. The layer crosses over to the base clip, runs along with it and is then taken off. If the base changes meanwhile, it crosses over once more.
5. **A cross-fade is never cut short**, because the engine would drop the rest of the outgoing clip in one picture. A more important gesture or a hit waits for it, 0.2 s at most with the default. One request can wait.
6. **End of a gesture.** The engine reports it (`PLAYBACK_ONCE_FORWARD` with a callback). It holds the last pose until the layer has left.
7. **Pause** sets the speed of base and layers to 0. A cross-fade that is running finishes in the pause, as it does for the base clips today.
8. **Missing clip.** Base: the idle loop. Gesture: refused, a running one stays. One line in the log for each driver and clip. The engine reports nothing to Lua, so the first start of every clip is checked.
   A skeleton without the bone: that layer stays off.
9. **Handles.** One per layer, for all drivers together, made at the first use. They survive the loading and unloading of a race. `shutdown` exists for tests.

The layers stand in `M.LAYERS` and in `assets/driver-rig.json` (version 2); `tests/test_driver_rig.py` compares the two and checks with the real skeleton which layers share bones.

## Measured in the engine

`tools/driver_layers.py` builds a small project outside the game with the shipped drivers and the game's own code. Its checks passed on Linux with Radeon 890M and RTX 5070, Vulkan and OpenGL, each twice with the scene unloaded in between.

| | |
| --- | --- |
| All twelve drivers, gesture over idling and over a moving steering wheel | pelvis, chest, hands and feet do not differ from a driver without the gesture (0.000 mm) |
| Fastest turn of the head against the base, per picture | 6.2° within a gesture, 4.0° while fading out, 9.4° when a more important gesture takes over, 12.7° when a hit ends it (that clip blends in 0.06 s), 45° with `cancel` |
| Four times Mika at once | the same gesture is the same picture by picture, whatever the others do |
| Twelve drivers at random, two minutes of driving with pauses, restarts and uneven pictures | hands 0.000 mm off, no layer left over |
| 60 restarts out of the pause, in every stage of a gesture | nothing left over |
| 4,800 drivers created and deleted, gestures still running | the same number of handles; memory grows as much as without gestures: 22 against 22 MB on the Radeon, 29 against 30 MB on the RTX after two rounds |
| 240,000 times a layer on and off | 0.0 MB |
| Cost of the controller for twelve drivers | 0.002 to 0.005 ms a picture, no garbage of its own |
| Cost of twelve head layers in the engine | not measurable (differences between -0.06 and +0.05 ms at 0.6 to 1.2 ms a picture) |

The engine keeps about 3 KB for every deleted driver and gives it back in steps, with or without gestures (`layers.gestures=0` shows it). In the game drivers are created once per race.

`tests/animation_layers.lua` runs in every `./tools/validate`: states, priorities and 12 drivers at random against a copy of the engine's rules that stops at every cut cross-fade, unknown layer and lost handle.

## The pilot in the race (package 6.5.14, 2027-01-01)

In a throwaway copy of the game the driver's half of `view.lua` went through the controller, and a reaction that the game refuses while the driver steers or boosts was played on the head layer. Radeon 890M, Vulkan, Linux.

| | |
| --- | --- |
| Each of the twelve drivers alone: looking, nodding, shaking the head and surprise at three quarters of the lock, looking aside during a boost, a hit in the middle of a nod, a reset in the middle of a nod | 108 of 108 gestures shown, no layer left over, no error |
| Hands to the centre line of the rim during the gestures | at most 31.6 mm (Daniel, when the hit comes), as without the layer |
| Steering wheel, knuckles, front wheels | 0.00° apart, driver and kart in the same clip in every picture |
| Two races with twelve AI karts on Iron Chorus, 60 s each | 26 and 28 gestures asked for over steering or boost, all shown, no layer left over at the end |
| By eye, twelve drivers | a look to the right in a left-hand bend looks natural, the face of the base clip does not disturb. Nodding is a small movement |

The recommendation was to switch it on for reactions during steering and boost and to keep the whole clip when driving straight. The owner agreed on 2027-01-01.

## In the game

`game/core/racers/view.lua` holds one controller per driver; the kart's half is played as before.

- **Steering or boost:** a reaction goes to the head layer. **Driving straight:** the whole clip, as before, because only that moves the face. While a gesture of the layer is still running when the wheel comes back to the middle,
  the next one goes to the layer too. Everything else (drift, jump, hit, braking) refuses reactions as before.
- **Which reaction, and how often,** is still decided in `game/core/reactions/`. Nothing there changed; fewer of its requests are refused now.
- **REDUCED MOTION** shows no gesture while steering or boosting, which is what the game did before the layer. Driving straight the reactions stay, as before.
- **Riff Rewind:** the recorder notes the gesture and its place in the clip with every recorded picture (20 a second), only while there is one. The playback shows it as a guided gesture: the same fades, and between two recorded pictures it
  follows the time. Recordings without these notes play as before, the format version stays.
- `racing.head_layer=0` (development only) switches it off for comparisons.

Measured in the real game, 2027-01-01, twelve AI karts, 60 s each, counted over steering or boost (Radeon 890M, Vulkan; Frostfire Run on the RTX 5070):

| Track | Reactions in all | of these over steering or boost | shown on the head layer |
| --- | --- | --- | --- |
| Iron Chorus | 48 | 28 | 28 |
| Razorline Riot | 29 | 8 | 8 |
| Cathedral of Ash | 48 | 32 | 32 |
| Thunderforge | 31 | 21 | 21 |
| Frostfire Run | 36 | 17 | 17 |

- **Cost:** the whole view step of twelve karts takes 0.23 to 0.29 ms with the layer (five runs) and 0.23 to 0.26 ms without it (four runs, Iron Chorus and Thunderforge). On average that is 0.02 ms more, less than two equal runs
  differ from each other. Frame rate 60 with and without (the hidden window does not go higher).
- **REDUCED MOTION:** two requests in a bend, no layer in 253 pictures.
- **Riff Rewind:** three recordings (Mika, Tex twice), every picture compared with the live one of the same race second: 1,169 of 1,250 name the same gesture, the others lie within 0.12 s of its beginning or
  end (the recorder takes a note every 0.05 s). Direction of the head: half of the pictures within 1.4°, 95 % within 13°.

The track id of Thunderforge is `machine_reign`. An unknown id in `racing.track` starts Iron Chorus without a message: look for `"track":` in the log.

## Thoughts before the pilot

- **Straight ahead, keep the reaction as a whole clip.** It holds the wheel since 6.5.11 and also moves the face; a layer moves only the head.
- **The layer is for what is not possible today:** looking and nodding while steering and with boost. Today a reaction is refused or ends there.
- `offset` lets a reaction that began as a whole clip go on as a layer when the player starts to steer. Possible, not tried with the eye.
- A gaze counts from the chest, and the chest turns along in a bend. Looking right in a left-hand bend looks natural in the pictures; to be judged in the race.

## Not tested

Windows and macOS.
