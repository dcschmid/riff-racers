# Camera capture — make the view direction a recorded fact, not a checkbox

The review manifest (`examples/quality-manifest-template.json`, schema 2) used to rely on two self-declared booleans per view. They cannot catch a "back" render
that was really taken from the front, a side reference that is mirrored against the render, or a file called `front.png` that holds the back. Since 2026-11-11
each view can carry the **actual render camera**; `scripts/validate_review.py` then judges it with `scripts/view_geometry.py` (pure arithmetic, no image analysis,
no likeness claim). File names stay a hint only (reported as a note).

## Conventions (Blender world axes)

| Item | Convention |
|---|---|
| Asset front / up / right-hand side | front faces **-Y**, up **+Z**, the asset's right-hand side is **-X** (glTF Y-up / +Z-forward is produced at export) |
| Camera | looks along its local **-Z** (`forward`), local **+Y** is `up`, `right = forward × up` |
| `front` | camera at -Y looking +Y (forward `[0, 1, 0]`) — front pointing **toward_camera** |
| `back` | camera at +Y looking -Y (forward `[0, -1, 0]`) — front **away_from_camera** |
| `side` | forward `[±1, 0, 0]` (either profile; the result says which side is shown); camera at +X → front points **left** in the image, camera at -X → **right** |
| `top` | forward `[0, 0, -1]`, asset front **up** or **down** in the image |
| `threequarter` | camera on the front hemisphere, 25–65° azimuth off the front axis, −5…40° elevation |
| Tolerance | 5° for front/back/side/top; `face_*` views use the same directions |

## 1. Record the camera in the live session (`execute_blender_code`, Safe Mode compatible — tested on 5.2.4 and 5.3.0)

```python
import bpy, json
names = ['REVIEW_CAM_front', 'REVIEW_CAM_side', 'REVIEW_CAM_back', 'REVIEW_CAM_3q']   # the cameras you rendered the review views with
for name in names:
    cam = bpy.data.objects[name]
    m = cam.matrix_world
    rec = {'type': 'ORTHO' if cam.data.type == 'ORTHO' else 'PERSP',
           'matrix_world': [[round(m[r][c], 6) for c in range(4)] for r in range(4)],
           'ortho_scale': round(cam.data.ortho_scale, 4), 'lens_mm': round(cam.data.lens, 3),
           'resolution': [bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y]}
    print('CAMERA_RECORD ' + name + ' ' + json.dumps(rec))
```

Scripts cannot write files in Safe Mode: copy each printed JSON object into the manifest as the view's `camera`. If you use `look(mode="camera")`, the scene camera is the
one to record. Record it **after** the final framing, from the same camera object that produced the render.

## 2. Declare how the reference faces

For every view add `reference_front_in_image`: where the asset's front points **in the reference image** — `left`, `right`, `up`, `down`, `toward_camera` or `away_from_camera`.
Look at the reference, not at the file name. A side reference whose character faces left must be rendered from the camera that also puts the front on the left (camera at +X).

```json
{"name": "side", "reference": "ref/side.png", "render": "review/side_render.png", "overlay": "review/side_compare.png", "score": 92,
 "camera_match_confirmed": true, "orientation_confirmed": true, "rationale": "…",
 "reference_front_in_image": "left",
 "camera": {"type": "ORTHO", "matrix_world": [[-0.0, 0.0, 1.0, 6.0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, -0.0, 1.0], [0.0, 0.0, 0.0, 1.0]]}}
```

## 3. Validate

```bash
python3 .agents/skills/riff-racers-reference-to-3d/scripts/validate_review.py --manifest review/manifest.json --require-camera-data
python3 .agents/skills/riff-racers-reference-to-3d/scripts/view_geometry.py side camera.json --reference-front-in-image left     # one view, standalone
```

Without `--require-camera-data` a view without a record still evaluates (old manifests keep working) but gets the note *"camera direction NOT objectively verified"*;
the result lists `camera_verified_views`. **Use `--require-camera-data` for the final driver and kart gates.**

What it catches (all covered by `tests/test_review_views.py`): a view rendered from the wrong side (the message names the view the camera really shows), a camera 5° or more off the
canonical direction, a mirrored or rotated reference/render pair, a three-quarter view that is really a front or side view or too steep, malformed or non-perpendicular camera data.
What it does **not** do: judge likeness, proportions or colour, and it cannot tell whether the reference image itself is the right view — that stays a human/AI review against the cropped blueprint.
