# Animation layers: the controller (Sprint 6.5, package 6.5.12, 2027-01-01)

`game/core/racers/animation_layers.lua` plays the clips of one driver: the base clip on the whole body and gestures of the head on a layer over it. **The game does not use it yet.** The pilot with Mika Blaze is
package 6.5.14; until then every driver looks exactly as before. Skeleton, clips and what layers do in 1.14.2: [driver-rig-contract.md](driver-rig-contract.md).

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
| `request(s, layer, req)` | `clip`, `priority` (1), `rate` (1, limited to 0.5 to 1.6 like in `driver_motion`), `blend` (0.2 s), `offset` (0 to 1), `hold` (repeat until `release`). Refusals: `gone`, `layer`, `paused`, `base`, `clip`, `busy`. |
| `release(s, layer, blend)` | Lets the gesture fade out. |
| `cancel(s, layer)` | Takes this one layer off at once; the head jumps (45° in one picture measured). |
| `pause(s, on)`, `reset(s)`, `close(s)` | Pause, race restart, end of the model (before or after `go.delete`; every later call does nothing). |
| `state(s, layer)` | The gesture and `in`, `on` or `out`. |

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

## For the pilot (6.5.14)

- **Straight ahead, keep the reaction as a whole clip.** It holds the wheel since 6.5.11 and also moves the face; a layer moves only the head.
- **The layer is for what is not possible today:** looking and nodding while steering and with boost. Today a reaction is refused or ends there.
- `offset` lets a reaction that began as a whole clip go on as a layer when the player starts to steer. Possible, not tried with the eye.
- A gaze counts from the chest, and the chest turns along in a bend. Looking right in a left-hand bend looks natural in the pictures; to be judged in the race.
- In `view.lua` the controller would take the place of the driver's half of `play` and `set_cursor`; the kart's half stays. Riff Rewind: `cancel`, then `base` with rate 0 and `cursor`.

## Not tested

Windows and macOS. The race itself, because the game does not use the controller yet.
