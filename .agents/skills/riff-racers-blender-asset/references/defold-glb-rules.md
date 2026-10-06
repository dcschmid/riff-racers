# Defold GLB Delivery Rules

These are project defaults. If the existing Riff Racers repository already defines stricter conventions, the repository wins.

## Units and scale

- Model in meters.
- Keep real gameplay dimensions explicit.
- Avoid compensating for wrong scale inside Defold.
- Apply scale before final export unless the project intentionally relies on transforms.

## Orientation

Before export, compare against an already-working processed GLB from the project.

Do not guess axis conventions when a known-good asset is available.

The exported asset must arrive in Defold:
- upright
- facing the intended direction
- at the intended size
- with origin/pivot suitable for placement

## Origins

Static prop:
- usually ground-center

Barrier/module:
- use the project's snap convention

Kart:
- origin near vehicle center on the ground/physics reference plane, according to current kart implementation

Hanging/animated prop:
- origin at intended rotation/attachment pivot when meaningful

## Materials

Prefer:
- small material count
- simple PBR-compatible values
- base color
- roughness/metallic where useful
- emissive only where needed

Avoid unnecessary node complexity that will not transfer reliably to GLB.

The current palette contract uses one `Surface` material and `COLOR_0`: RGB is
authored color, alpha is **0 emissive / .25 hair / .5 metal / .625 skin / .75 satin / 1 matte**.
Old 0/1 assets remain compatible. Keep the GLB material OPAQUE;
this alpha is surface data, never transparency. Export authored smooth/sharp normals.

## Mesh

Before export:
- correct normals
- no accidental duplicate faces
- no irrelevant hidden meshes
- no helper objects unless explicitly included
- triangulation only when the pipeline requires it; otherwise ensure deterministic export
- use modifiers only if their exported result is intentional

## Collision

Visual and collision geometry should be separate when collision complexity matters.

Suggested naming:
- `VIS_<name>`
- `COL_<name>`

Collision meshes should be:
- simple
- convex where practical
- aligned with gameplay
- free of tiny decorative protrusions

Do not use detailed visual geometry as collision merely because it is convenient.

## File naming

Use lowercase kebab-case for delivered asset files unless the repository already uses another convention.

Examples:
- `wall-of-sound.glb`
- `solo-route-gate.glb`
- `metal-barrier-a.glb`

## Export verification

After export confirm:
- file exists
- non-zero size
- expected meshes were exported
- expected materials are present
- transforms are correct
- no unrelated scene objects were included
