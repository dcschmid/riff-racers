# Optional kart parts: animated pedals and steering brake calipers

> **History.** These models were replaced on 2026-12-30: [forma-racers.md](forma-racers.md). This page describes how the earlier ones were made.

Two optional kart fields in `game/content/racers.json`, both read by `game/core/racers/view.lua`. A kart without them behaves exactly as before
(`tests/racers_view.lua` pins this). The Pulse Kart (Kira Pulse, 2026-11-09) ships `pedals` without followers or calipers. The Hard Rock Kart (Mika Blaze, 2026-11-08) is the first kart that ships both (`pedals` with brake and gas curves, `front_calipers` on wheels 1 and 2); the Latin Pop Kart's export (`~/Downloads/Drivers/leo-cruz/exports/kart/pedals-racers-fragment.json`) can use the same fields.
`game/core/racers/view.lua` reads them (pedals follow the clip through `pedal_curve.lua`, calipers steer with the front wheels and never spin), `tools/asset_import/presentation_assets.py` validates them and counts their models (2 pedals + the calipers) in the model-component budget.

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

### Followers (optional, inside `pedals`)

```json
"followers": [{"factory": "#wheels_<kart>_pushrod", "position": [0.222, 0.167, 0.407], "pedal": "brake", "rotate": 0.5},
              {"factory": "#wheels_<kart>_spring_brake", "position": [0.044, 0.104, 0.477], "pedal": "brake", "compress": 0.0072}]
```

A follower is a small part (push rod, spring) with its own model, the origin on its pivot, that moves with one pedal: it rotates about X by `rotate` times the pedal's angle and/or is squashed along its Y axis by `1 - compress * angle` (angle in degrees). Each follower counts as one model component in the validator's budget.

## Behaviour (view.lua)

* The pedals follow the clip the driver plays, from the frame it (re)starts: `animate` resets the pedal time when `driver_motion` says the clip
  restarted, `step` advances it. A non-looping curve holds its last value after the end (so a pedal does not jump back before the clip hands over).
  Pause freezes them with the clip. The opt-in review loop (`racing.review_loop`) repeats the curve with the clip.
* A pedal is only written when its angle changes; `view.reset` puts pedals and calipers back.
* `game/core/racers/pedal_curve.lua` is the pure curve lookup (no engine calls), covered by `tests/racers_view.lua`.

## Not verified

The wiring in `view.lua` is covered by the project test run and the engine smoke, but a pedal's visual timing against the driver clip's cross-fade and the foot's contact with the plate were **not** checked frame by frame in the engine.


The Lua logic is unit-tested against the stub engine (including mutation checks that the tests fail when the code is broken). **Not verified in the
running game:** the visual timing against the clip blend (`driver_motion.BLEND` is 0.06 to 0.30 s and the foot cross-fades while a pedal switches at
the clip start), and the caliper model on a real kart. Check both in a Defold run before relying on them.
