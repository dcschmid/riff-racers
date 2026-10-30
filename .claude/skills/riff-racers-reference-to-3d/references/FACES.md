# Face Forge — character likeness rules (priority 1)

## Why the usual AI-modeling shortcut fails
A head shaped like a stretched sphere, stick-on eyes, cylinder nose and mouth decal may read as a stylized person but usually destroys identity. The solution is *a controlled face-specific geometric build* backed by a dedicated close-up comparison loop. A hero pose with dramatic lighting is insufficient evidence.

## Four separate identity layers
1. **Head mass / silhouette:** cranial width, forehead slope, cheekbones, jaw taper, chin depth, ear placement, neck fit; validate front and pure profile without helmet/hair blocking the view.
2. **Face landmark geometry:** eye corners, eyelid apex, eyelid crease, eye spacing, brow arches, nose bridge/tip/nostrils, philtrum, lip corners, upper/lower lip silhouette. Model lips and lids as real transitions where camera resolution requires them. Use textures for small details, not as replacement for silhouette-forming features.
3. **Hair and accessories:** hairline, overall curl mass, curl clumps, stray silhouettes, helmet shell fit, brim/visor and occlusion. Distinct hair silhouette is often half the recognizable design.
4. **Color/material/lighting:** source-matched skin undertone, eye white/iris/pupil contrast, eyebrow and hair values, controlled specular. Test in neutral light; avoid making darker skin unnaturally reflective, flat or over-exposed.

## Mandatory measurement protocol
- Crop **face_front**, **face_side**, **face_threequarter** (if available) from the actual artwork, not the full sheet. Hero art is identity authority; orthographic drawings guide geometry when consistent.
- Register and record normalized landmarks relative to head bounding box (`u` from left to right, `v` from forehead to chin), with source view. Minimum 12: top of head, forehead/hairline, left/right eye outer and inner corners, brow midpoints, nose tip, nose base width, left/right mouth corners, upper/lower lip center, cheek maxima, chin tip, ear centers. For eyes separately record opening height, upper/lower lid contour, iris size, gaze direction. Include neck width and jaw taper.
- Compare **relative distances**: eye separation / head width, eye width / head width, eye line / chin, nose length / face height, mouth width / head width, cheek width / jaw width. Work from references, no universal ideal ratios or ethnicity-based defaults.
- Start from a clean topology following eyelid, mouth and nose loops; use as many polygons as the required face contour needs, and fewer on flatter regions. Flat-shade garments/hard surface selectively; face may use carefully controlled smooth normals to avoid accidental angular jaws.
- Build eyes into sockets with eyelids wrapping the eyeballs; verify that front and profile views do not show floating bulging spheres. Model brow volume, not simply eyebrow strips pasted to forehead. Nose must have a recognizable bridge/tip/profile. Lips must have source-matched corner height and contour; do not use generic permanent smile.
- Hair clumps should vary in scale, orientation and density while respecting overall silhouette. Massive curl hair: avoid a single spherical afro and avoid identical bead-like curls. Use clump layers; keep space for helmet/visor without clamping or hiding signature hair volume.
- Separate reference/beauty camera from game camera. For a helmeted character render **neutral unhelmeted face QA** in isolated non-delivery test view when the final helmet occludes geometry; preserve the canonically approved helmeted appearance on the game model.

## Iteration acceptance
- First pass **clay head only**, close-up front and 3/4, profile. No rig, gloss or hair-detail rescue until head and landmarks are recognizable.
- Then facial features, followed by hair, helmet, palette; review at each stage.
- At each loop save current PNG refs/renders/overlays, specify at least 3 measured deviations, adjust actual vertices/control points, then render again.
- Preserve distinct appearance across all 12 drivers. Do not reuse the exact same base face unmodified; shared clean topology and rigs are fine, but each approved face must have independently fitted volume and landmarks.
- Facial QA: >=90/100 separately, front and 3/4 close-ups required, no single required view below 80/100, all critical landmarks checked. A high global body score must never mask a poor face.
- Only then add shape keys / facial expressions. Shape keys correct expression; they do not make a wrong neutral head resemble the source.

## Imani Reed specific worked checklist (example, not a universal character template)
- Maintain visible face proportions and expressive eye shape in approved Hero Art.
- Large individual black curls with a recognizable outline, partly protruding from the cream helmet; avoid a blocky rounded black helmet-hair mass.
- Cream helmet with plum stripe, dark visor/glasses and correct placement relative to forehead and brows.
- Preserve her own skin tone, copper/plum/deep-petrol palette and facial personality from the reference. Never substitute generic facial structure.
- Front/side/back design views establish silhouette and suit; use the Hero and 3/4 face close-ups to judge identity. Note if sheet views are too small to resolve eye/nose/lip geometry and label those dimensions **uncertain**, not invented.
