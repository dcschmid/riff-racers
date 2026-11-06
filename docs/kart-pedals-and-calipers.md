# Optional kart parts: animated pedals and steering brake calipers

Two optional kart fields in `game/content/racers.json`, both read by `game/core/racers/view.lua`. A kart without them behaves exactly as before
(`tests/racers_view.lua` pins this). No registered kart uses them yet: the first one to ship them is Leo Cruz's Latin Pop Kart, whose Blender
export (`~/Downloads/Drivers/leo-cruz/exports/kart/pedals-racers-fragment.json`) already carries the data.

## Why

* **Pedals.** The driver clips press gas and brake with a foot angle of up to about 22 degrees. If the pedal plate stands still in the kart body,
  the sole sinks into it (measured on Leo: 5 cm on gas, 11 cm on a hard brake). With `pedals` each pedal is its own model that tips with the clip.
* **Front brake calipers.** A front wheel object both steers and spins. A caliper must only steer, so it is its own object on the hub.

## Data

```json
"pedals": {
  "factory": "#wheels_<kart>_pedal",
  "fps": 30,
  "brake": {"position": [0.09, 0.186, 0.65]},
  "gas":   {"position": [-0.09, 0.186, 0.65]},
  "curves": {
    "drive_accel":        {"gas": [0, 2.9, 5.8, 8.7, 11.7, 11.7, 8, 4, 0]},
    "drive_brake_hard":   {"brake": [0, 6.5, 13, 21.7, 21.7, 18, 9, 0]},
    "start_anticipation": {"gas": [0, 4, 8, 4], "loop": true}
  }
},
"front_calipers": [
  {"factory": "#wheels_<kart>_caliper_front_left",  "wheel": 1},
  {"factory": "#wheels_<kart>_caliper_front_right", "wheel": 2}
]
```

(The numbers above only show the shape; the real curves come from the Blender export.)

* `pedals.factory` is one pedal model with the **origin on the hinge** at rest (the same file is used for both pedals, so it must be symmetric
  about the hinge). `brake` / `gas` give each hinge in the model's space; like every kart anchor they are multiplied by the kart `scale` and the
  ground offset `-.28` is applied (same as `handbrake_lever`).
* `pedals.curves[clip]` holds, per driver clip name, the angle in **degrees per frame** of that clip at `fps` for `brake` and/or `gas`.
  Positive tips the pedal forward and down (a positive rotation about X, the kart faces +Z). `loop = true` marks the clips `driver_motion.LOOPING` plays in a loop. A clip or pedal without an entry stays at rest.
* `front_calipers[n].wheel` is the index (1 or 2) into `wheels`: the caliper sits on that wheel's hub anchor and turns about Y by the same lock as
  the wheels (`FRONT_STEER`, 0.32 rad at full `visual_steer`). It never spins.

## Behaviour (view.lua)

* The pedals follow the clip the driver plays, from the frame it (re)starts: `animate` resets the pedal time when `driver_motion` says the clip
  restarted, `step` advances it. A non-looping curve holds its last value after the end (so a pedal does not jump back before the clip hands over).
  Pause freezes them with the clip. The opt-in review loop (`racing.review_loop`) repeats the curve with the clip.
* A pedal is only written when its angle changes; `view.reset` puts pedals and calipers back.
* `game/core/racers/pedal_curve.lua` is the pure curve lookup (no engine calls), covered by `tests/racers_view.lua`.

## Not verified

The Lua logic is unit-tested against the stub engine (including mutation checks that the tests fail when the code is broken). **Not verified in the
running game:** the visual timing against the clip blend (`driver_motion.BLEND` is 0.06 to 0.30 s and the foot cross-fades while a pedal switches at
the clip start), and the caliper model on a real kart. Check both in a Defold run before relying on them.
