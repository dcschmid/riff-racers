# Skinning, and driver and kart in step (Sprint 6.5, package 6.5.13, 2027-01-01)

Skeleton, clips and contact rules: [driver-rig-contract.md](driver-rig-contract.md). Animation layers: [animation-layers.md](animation-layers.md).

## How a driver is drawn

Read in the engine source (`comp_model.cpp`, `skinning.glsl`) and checked in the running engine.

| Part | Material | Way |
| --- | --- | --- |
| Body | `mika_skinned` | moved by the graphics card (`VERTEX_SPACE_LOCAL`, the bones come from a texture) |
| Face | `driver_face` | the same, plus the shapes of the face (up to 48) |
| Luca's lenses | `driver_glass` | the same, drawn after the solid parts |
| Kart body, steering wheel, wheels | `lowpoly` | not skinned: rigid meshes that hang on bones or game objects |

- **Instancing is not active for drivers and karts.** Their vertex programs have no attributes per instance (`mtx_world`, `animation_data`), so every model is a draw call of its own with its own constants.
- **No tangents and no normal maps** are used, so there is nothing to check about tangents.
- `VERTEX_SPACE_WORLD` would move the vertices on the processor. That way **ignores the shapes of the face**.

Twelve drivers in four poses, drawn as normals, against meshes posed from the files without the engine: outline within 0.01 %, direction of the normals equal except for single pixels at edges and where two
faces lie in one plane (the largest patch is 20 pixels; without the shapes of the face it is over 170). The same holds for the instanced and the processor way, on Radeon 890M and RTX 5070, Vulkan and OpenGL.

Milliseconds a picture, drivers only, median of five (empty scene included):

| | Radeon Vulkan | Radeon OpenGL | RTX Vulkan | RTX OpenGL |
| --- | --- | --- | --- | --- |
| 12 drivers, outside the picture | 0.68 | 0.57 | 1.32 | 0.46 |
| 12 drivers, as shipped | 1.19 | 1.32 | 3.01 | 0.71 |
| 12 drivers, instanced | 1.15 | 1.44 | 3.11 | 0.79 |
| 12 drivers, on the processor | 9.50 | 9.26 | 10.60 | 9.76 |
| 48 times Mika, as shipped | 1.66 | 2.70 | 6.36 | 1.41 |
| 48 times Mika, instanced | 1.50 | 2.13 | 6.36 | 1.31 |

**Decision: nothing changes.** A race has twelve different drivers, and for those instancing gains nothing. Forty-eight times the same driver gains at most a fifth, on one of four combinations, and no scene of the game shows that.
A material must never move drivers to the processor: it costs 8 to 9 ms a picture.

## Driver and kart in step

`game/core/racers/view.lua` reads the race and never writes to it, except for the notes for the rewind, `rewind_clip` and `rewind_cursor` and while there is one `rewind_gesture` and `rewind_gesture_cursor` (checked in `tests/racers_view.lua` and in a race). Nothing here touches physics.

| Signal of the kart | What it moves |
| --- | --- |
| `visual_steer` | cursor of `steer_left` / `steer_right` in both models: hands, steering wheel and knuckles; the front wheels follow the knuckle bone |
| `speed`, and the velocity against the heading | spin of the wheels by their own radius, weight transfer, reverse, accelerate, brake |
| `drifting`, `boost_time`, `grounded`, `vy` | the clip of that name in both models |
| `wall_contact`, `significant_collision` | hit to the side it came from; frustration after a rival's ram |

### Three faults, fixed in this package

1. **The steering wheel stuck and then jumped.** The importer left out the track of a bone that rests during a clip. While such a clip comes in, Defold 1.14.2 holds the bone in the pose of the clip before and drops
   it into the rest pose at the end of the cross-fade. On a jump with the wheel turned it stood at 40° for 0.12 s and was at 0° in the next picture; the hands were torn along by up to 141 mm in one picture. 307 tracks were missing in the
   karts, 2,617 in the drivers (collar bones, fingers, toes). **Rule: every clip of a model has a track for every bone that any clip of the model moves**, two equal keys if the bone rests. The importer does it,
   `tools/validation/driver_rig.py` checks it.
2. **The front wheels were one picture late**, up to 11° in a race. `update` can only read the bones of the picture before. They are now set in `late_update` (`view.late`), which runs after the engine has moved the bones and
   before it draws. A script that copies a bone of a model has to do it there.
3. **Luca's lenses vanished close to the camera.** Defold leaves out a mesh whose box *in the standing rest pose* is outside the picture, whatever the bones do. Seated, the box of the lenses hung half a metre above his head. The mesh
   now has two corners without a triangle that give it the box of the whole driver. **Rule: no small separate mesh in a skinned model without the same care.**

### A cross-fade that is cut short (fixed in package 6.5.14)

Defold keeps two clips of a model: the one that plays and the one it fades out. A third clip that starts before the fade is over drops what was left of the first one **in a single picture**. Between two poses at the wheel
nobody sees it. It was visible when the pose left behind was far away: Nia's hand went back to the wheel by 15 cm in one picture at every race start, Zoe's when braking out of a boost, and the head jumped by up to
58 mm when a drift began right after the steering and accelerating.

**Rule in `driver_motion.lua`:** while a fade away from any clip but `drive_idle`, `steer_left`, `steer_right` and the reactions runs (at most 0.30 s, the blend time of the clip), the next pose, the steering and the next one-shot
wait for its end. The steering wheel goes on turning meanwhile if a steering clip is showing. Hits and landings do not wait. `tests/driver_motion.lua` drives all twelve drivers at random through 24,000 pictures
each and stops at every fade that is cut otherwise. The handling of the kart does not know about any of this.

### Driving backwards was never shown (fixed in package 6.5.14)

`kart.speed` has no sign, it is the length of the velocity. The view took it as it was, so the clip `reverse` could not start in the game, the wheels turned forwards while the kart rolled back, and the body squatted the wrong
way. The fixture of 6.5.13 and the old test set a negative speed by hand and did not notice. `view.lua` now reads the direction from the velocity against the heading (`rolling_speed`), as the sound already did; forwards
the value is unchanged. `tests/racers_view.lua` uses a kart as the game makes it. In two races with twelve AI karts (60 s each) the clip did not appear once by mistake.

### Measured after the fixes

`python3 tools/driver_sync.py FOLDER` builds a small project outside the game with the shipped models, the real `view.lua` and a fixed drive (neutral, full lock both ways, drift, jump, landing, both while steering, boost, hits, braking,
reverse, ram). All checks pass on all four combinations.

| | Before | Now |
| --- | --- | --- |
| Finger joint to the centre line of the rim, all clips that hold it | 36.5 mm | 31.3 mm with the new grip (36.5 mm before it) |
| The same while clips cross over | 44.5 mm | 39.9 mm with the new grip (44.5 mm before it) |
| A hand along the rim, in one picture, jump while steering | 141 mm | 30 mm |
| Front wheel against knuckle in the same picture, fixture | 20.5° | 0.00° |
| The same in a race with twelve karts | 11.4° | 0.00° |
| The same in a Riff Rewind | not measured | 0.00° |
| Two drivers of the same kind against each alone | 0.00000 mm | 0.00000 mm |

The front wheels differ from the input by up to 0.51°, just before full lock, because the clip of Jax hardly turns there. Hands, steering wheel and wheels agree all the same. Until 2027-01-01 it was up to 1.12° beside the centre:
a kart had 17 cursors for its steering and the clips start gently between the first two. It has 65 now (`STEER_SAMPLES` in `forma_racers.py`). The fixture saw the old fault only when a picture fell on that moment, in two of four runs;
`tests/test_driver_rig.py` checks the whole way from the centre to full lock.

**Jax at full lock:** his upper arm went through the vest in the supplied clips. Closed on 2027-01-01 by a new grip for all twelve drivers ([forma-racers.md](../../forma-racers.md), "The grip on the wheel").

### Open

- Hands and feet reach out of the box of the standing pose (up to 0.8 m to the front). They could vanish only while the whole torso is outside the picture. Not
  seen in any picture so far, and not searched for with every camera of the game.
