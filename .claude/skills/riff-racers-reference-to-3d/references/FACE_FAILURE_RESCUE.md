# Face failure rescue: when the render looks like the wrong person

A typical failure is a generic anime avatar whose hair and colors match, but whose face does NOT. Do not continue styling a wrong neutral head.

## Diagnostic order — FIX IN THIS ORDER

1. **Head volume**: skull width, forehead tilt, brow ridge, cheek volume and placement, jaw taper, chin shape, temple depth; check front/profile/3/4 neutral clay.
2. **Eyes/eyelids**: outer/inner corners, eye spacing and tilt, iris scale and depth, actual upper/lower eyelid wrapping the globe, eyebrow height and curve; no eyes pasted on a flat skull, no protruding cartoon spheres unless source explicitly demands them.
3. **Nose**: front width AND profile bridge/tip/nostrils; a thin triangular prism with a texture cannot substitute for the reference nose.
4. **Mouth/lips**: actual upper/lower lip volume, corners, philtrum, lower-lip/chin gap, rest expression. No permanent fixed smile unless clearly depicted.
5. **Hairline & curls**: recover recognizable curl masses and silhouette *from the reference*. Vary clump scales and flow; avoid identical balls, a single helmet-shaped afro cap, or huge polygon spikes unrelated to the source.
6. **Helmet and goggles**: verify physical fit and occlusion; helmet must not erase hairline, push brows into eyes or alter skull to accommodate it. Inspect without helmet as temporary QA diagnostic.
7. **Lighting/material**: match tone and roughness with the same calibrated light rig only AFTER anatomical forms are fixed.

## Deliberate corrective loop

- Render clay front, profile, threequarter **at fixed dimensions**. Crop matching reference face without labels. Mark eye corners, upper/lower eyelid, nose, mouth corners, jaw, cheek maxima and hairline in normalized coordinates. Compute per-landmark deviations with `scripts/compare_landmarks.py` (only if landmark pairs were actually annotated).
- Log the **three largest visible mistakes** and only change corresponding mesh components. Report ref units and world-unit deltas separately. Render again.
- Review at **gameplay size**: if the eyes/face occupy too few pixels, spend triangles on hair/helmet and skin silhouette instead of invisible pores. At face close-up, spend polygons to keep eyelid/nose/lip topology smooth and accurate.
- If Hero Art and blueprints disagree about neutral facial anatomy, trust the canonical Hero for identity, inspect more views, note uncertainty. Never assert a numerical likeness from a low-resolution sheet.
- If two correction passes show no improvement, STOP random tweaks. Re-register camera and references; return to clean head mass and local facial topology. Keep existing viable branch/mesh checkpoint.

## Pass/fail checklist

- Distinct identity is recognizable even with flat gray clay material and hair hidden, where the source provides enough anatomy.
- Face frontal and perspective 3/4 close-up have independent reviewer scores, no obvious misaligned eyes or false nose/profile.
- No geometry intersects eyeballs, goggles, helmet or hair scalp. Neutral expression rig-deformation test only after likeness.
- Quality manifest: face-specific >=90/100; any unresolved *core* face feature is a blocker, regardless of score.
