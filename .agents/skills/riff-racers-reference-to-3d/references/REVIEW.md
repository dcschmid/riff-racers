# QA and human-reviewed fidelity contract (schema 2)

Quality scores are *reasoned aesthetic assessments*, not pixels-measurements or guaranteed recognition percentages.

## Rubrics

General: silhouette/proportions 25%, distinctive details 25%, geometry 20%, materials/colors 20%, exact identity 10%.

Neutral face: head volume 25%, eyes/brows 20%, nose/mouth 20%, hair/hairline 20%, skin/surface 15%.

Minimum driver/kart overall >=90; every required view >=80; driver face >=90 separately. Major track/environment >=90 target. Minor environment >=80. Additional hard blockers include missing identity landmarks, wrong viewing direction, broken road topology, unplayable kart pose, intersecting gear and clearly wrong facial anatomy. A score cannot compensate for a hard blocker.

## Review stage results

- `NOT_READY`: missing/invalid QA evidence, scores or hard blockers.
- `PRELIMINARY_VISUAL`: score and evidence checks pass but the reviewer is an **AI**, not a human. Safe to continue work; not final sign-off.
- `VISUAL_READY`: a human explicitly reviewed the real comparison views and assigned the scores. Not exported/validated yet.
- `DELIVERY_READY`: human visual review + documented geometry QA + documented clean-scene GLB reimport success (tracks also validated topology and collisions).
- `ENGINE_VALIDATED`: all above + actual Defold runtime validation evidence.

**The validator checks files and the claimed evidence/report structure, not whether reports are truthful.** It cannot verify a person really reviewed them or judge a 3D face. Never mechanically set scores to 90 to obtain a PASS.

## Per view

Each view in `quality-manifest.json` records `reference`, `render`, `overlay`, `score`, `rationale`, `camera_match_confirmed` and `orientation_confirmed`. The original source must be auditable; use a registered camera, matching pose, and same final image dimensions. For driver face use isolated neutral `face_front` and `face_threequarter` regardless of helmet occlusion (add face_side if possible). Other key views follow SKILL.md.

Optional `measure_masks.py` computes IoU/centroid/ten-band widths *only from explicitly provided binary silhouette masks* (white subject/black background with registered viewpoint), and `compare_landmarks.py` computes normalized landmark differences *only from points you actually annotate*. Neither provides a defensible face likeness score.

## Phase evidence

Use JSON template in `examples/quality-manifest-template.json`. For a technical phase mark `passed=true` **only after real execution** and supply a non-empty evidence report file. All QA paths resolve relative to the manifest file. Do not overwrite existing working Defold assets while generating intermediate deliverables.
