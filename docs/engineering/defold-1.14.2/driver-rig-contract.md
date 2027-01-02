# Driver and kart rig contract, version 2 (Sprint 6.5, packages 6.5.11 and 6.5.12, 2027-01-01)

What every driver and kart model promises to the game, and what Defold 1.14.2 animation layers may do with it. The numbers live in `assets/driver-rig.json`;
`tools/validation/driver_rig.py` and `tests/test_driver_rig.py` check all twelve pairs in every `./tools/validate`. No model was changed for it; two faults found on the way are corrected (see below).
How the models get into the game: [forma-racers.md](../../forma-racers.md). The code that plays the layers: [animation-layers.md](animation-layers.md).
Version 2 gives the three layers an order and names the base clips a gesture of the head may play over; skeletons and clips are those of version 1.

## Space

Metres, +Y up, +Z forward, +X is the driver's left. Driver and kart share one origin on the ground under the kart, so a driver sits in the kart without an offset
(`seat` is 0, 0, 0). No bone is scaled. The rest pose is the **standing** A-pose; the seat is part of every seated clip. 30 samples a second.

## Skeleton

- **42 common bones**, the same names and parents in all twelve drivers: `root`, `pelvis`, `spine`, `chest`, `neck`, `head`, and left and right `clavicle`, `upper_arm`, `forearm`,
  `hand`, five fingers with two joints, `thigh`, `shin`, `foot`, `toe`. 0 to 18 more for hair, coats and jewellery; what hangs where is in `extra_bones`.
- **5 kart bones**: `root` > `chassis` > `steering_column`, and `steer_fl`, `steer_fr` on the root. The steering wheel turns about the column's Y axis.
- **Same name does not mean same axes.** The rest axes of arms, fingers and legs differ by up to 180° between drivers (head, spine and chest by up to 10°, neck 20°).
  A clip belongs to one driver. Copying rotations from one driver to another does not work.
- The rest pose in the game is exactly that of the approved exports, for all twelve.
- The approved exports have 11 to 13 more bones for posing (IK targets, poles, face controls). The import leaves them out; their effect is baked into the clips.

| Group | Root of the subtree | Used as |
| --- | --- | --- |
| base pose, steering, body tilt | `root` | the base clip: whole body, hands on the wheel, face |
| head | `neck` | animation layer, allowed |
| body | `spine` | animation layer, **not allowed** |
| arms | `clavicle.L`, `clavicle.R` | animation layer, **not allowed** |

## Clips

Every driver has the same 24 seated clips (17 with a kart clip of the same name and length, 7 reactions) and 15 standing ones; the lists are in the contract. Driver and kart start a clip in the same
frame; under a reaction the kart keeps `drive_idle`. Which clip plays when, blend times and priorities stay in `game/core/racers/driver_motion.lua`:
driving pose < reaction < accelerating and braking < outburst < landing < hit.

**Tracks.** Every clip has a track for every bone that any clip of the same model moves, with two equal keys if the bone rests. Without it the bone jumps at the end of a cross-fade
([skinning-and-sync.md](skinning-and-sync.md)). The importer writes them, the check below finds a missing one.

**Hands.** In a clip that holds the wheel, the finger joint nearest to the rim is at most 36 mm away from its centre line. Where a hand lets go it is at least 111 mm. The limit is 60 mm;
the clips where a hand lets go on purpose are listed per driver (`hands_leave_the_wheel`). Show one driver: `python3 tools/validation/driver_rig.py --contact jax_monroe`.

## What animation layers do in 1.14.2

Read in the engine source and measured with all twelve drivers: 2,040 bone positions, the same on the Radeon and the RTX with Vulkan and OpenGL,
and within 0.25 mm of what the files give when they are posed by calculation (as `driver_rig.py` does).

1. A layer takes a bone **with everything below it**. `spine` always includes arms and head.
2. Layers replace, they do not add. Each bone is blended on its own, so two poses that both hold the wheel do not hold it half way between.
3. **The face stays with the base clip.** A reaction on a layer moves the head, not the eyebrows.
4. The weight is fixed when the layer is created. It fades in with `blend_duration`. It does **not** fade out: `model.cancel` with a layer turned Mika's head by 47° in one picture. First play the base clip
   on the layer with a blend (3.9° per picture at most), then cancel.
5. A bone name the model does not have, or two layers with the same order, raise a Lua error. **An unknown clip does not:** the engine writes an error line and goes on. Check the list of clips first.
6. Reading a property of a layer the model does not have raises an error.

Distance of the grip from the rim with the head layer and without (calculated for all drivers, the same way the engine blends):

| | median | worst |
| --- | --- | --- |
| Reaction as a whole clip, before the correction | 14 mm | 41 mm |
| Reaction as a whole clip, as in the game today | 1 mm | 4 mm |
| Reaction on the head layer, driving straight | 1 mm | 4 mm |
| Body layer, braking or accelerating at half weight over steering | 18 mm | 59 mm |
| Arm layer, full lock over a calm clip | 67 mm | 188 mm |

## Rules for the game

1. The base clip always plays, as a loop. **After a clip played once, and after `model.cancel` without a layer, the picture shows the standing rest pose**, still in 1.14.2. The bone objects keep the seated pose, so a
   test that only reads bones does not notice; look at the picture. On a layer a clip may be played once as long as the base is running.
2. Pause: `playback_rate` 0 on base and layers, never `cancel`. Restart: cancel each layer by its handle, then `drive_idle`.
3. Missing clip: the base falls back to `drive_idle`, a layer does not start. One line in the log, no retry every frame.
4. Overlap: one head layer, one request at a time, the higher priority wins. The head layer may play over `drive_idle`, `steer_left`, `steer_right` and `boost`. Over hits, landings, results, the outburst, `reverse`, drifts and
   `seated_pre_race` the base clip has its own head, so the layer fades out. Built and looked at with three drivers in 6.5.12, and with all twelve in the race in 6.5.14 ([animation-layers.md](animation-layers.md)).
5. Layer handles are made once and shared by all models; each model keeps its own progress. Deleting a game object ends its layers.
6. Animation only reads: speed, steering, phase of the race, on the ground, drift, boost, contact events. It never writes to the race.

## Mika Blaze and the Hard Rock Kart

| Field | Value |
| --- | --- |
| Driver, kart | `mika_blaze`, `hard_rock_kart`, package state of 2026-12-22 |
| Reference sheet v2, SHA-256 | `86b2b07c4a75847575bbb36abd29a741eb2bb743e43a035c82e76aa65cd32c5c` |
| Blender master, SHA-256 | `744fcb3e92547fa95104649501d5d8e6208df22c20bfb03a64d86598d9798342` |
| Approved exports, SHA-256 | driver `be99c7f9…dff194`, kart `4b9ae9c6…d94426`, in full in `assets/forma-racers.json` |
| In the game | `assets/processed/drivers/mika-blaze.glb` and `…/mika-blaze-animations/`, `assets/processed/karts/hard-rock-kart.glb`, `game/content/drivers/mika-blaze.model` |
| Rest pose | identical to the export (45 of 57 bones, largest difference 0) |
| Seat: pelvis, head in `drive_idle` | 0.000, 0.440, −0.042 and 0.000, 0.958, 0.007 |
| Steering wheel | column at 0.000, 0.710, 0.290; rim radius 0.136; 3° for 1° of the front wheels |
| Extra bones | `ponytail_01` to `ponytail_03`, on the head |
| Lets go of the wheel | right hand in `seated_victory`, `seated_defeat`, `seated_frustration` |
| Skinning | on the GPU, `mika_skinned.material` and `driver_face.material`, local vertex space, 4 influences |

The same fields for the other eleven are in `assets/driver-rig.json`.

## Template for a new or changed driver

1. Import with `tools/asset_import/forma_racers.py` and `reaction_clips.py`.
2. `python3 tools/validation/driver_rig.py --write` and read the difference in `assets/driver-rig.json`. An entry looks like this:

```json
"driver_id": {
 "kart": "kart_id",
 "bones": 45,
 "extra_bones": {"hair_01": "head"},
 "seat_pelvis": [0.0, 0.44, -0.042],
 "seat_head": [0.0, 0.958, 0.007],
 "steering_column": [0.0, 0.71, 0.29],
 "rim_radius": 0.136,
 "wheel_degrees_per_lock_degree": 3.0,
 "hands_leave_the_wheel": {"seated_victory": "R"}
}
```

3. A clip under `hands_leave_the_wheel` that should hold the wheel is a fault of the clip, not a new entry.
4. Other names in the source: rename them in the importer. The names in the game do not change.
5. Note the SHA-256 of reference sheet and master as in the table above, then look at the driver in the engine from the front, the side and behind.

A change to the common bones, the clip names, the space or the layers raises `version`.

## Found on the way and corrected

- **Reactions took the hands off the wheel**, because the chest turns and the arms hung on it. Measured in the engine: 12 mm (median), 34 mm at worst (Leo Cruz, disappointed). `hold_hands` in `reaction_clips.py` now bends the
  elbow and swings the upper arm until hand and wrist are where `drive_idle` has them: 0.1 mm at most, for all 84 clips. Head, chest and face move as before, the elbow moves by 15 mm at most.
- **Daniel Stormforge's front wheels stood up to 0.8° off.** His steering clips last 0.45 s, which is not a whole number of samples, and the importer counted samples instead of time. `steer_table` in `forma_racers.py` now reads
  the time of each key: 0.002°. The other eleven tables did not change.

`tests/test_reactions.py` and `tests/test_driver_rig.py` check both for all twelve drivers.

## Not tested

Windows, macOS. The Blender master was not opened: the safe mode of the Blender connection does not load foreign `.blend` files. Skeletons were compared with the approved exports instead.
