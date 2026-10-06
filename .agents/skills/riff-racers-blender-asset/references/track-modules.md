# Riff Racers Track Module Rules

Track modules are reusable building blocks. Seam quality and driveability matter more than decoration.

## Default design targets

Use the repository's current road width and snap grid if already established.

If no convention exists yet, establish one deliberately and document it before creating a library.

Recommended starting targets for an arcade kart prototype:
- main road width: 8 m
- straight module length: 20 m
- track surface height: 0 m local reference
- barrier height: approximately 1.0–1.4 m
- generous corner radii suitable for drifting

These are starting values, not universal laws.

## Standard module families

Prefer reusable families such as:
- straight
- 15-degree curve
- 30-degree curve
- 45-degree curve
- wide sweeper
- chicane entry/exit
- ramp
- landing
- bridge
- tunnel
- split
- merge
- Solo Route gate
- boost-pad mounting section

## Snap requirements

Adjacent modules must:
- meet without visible road gaps
- keep compatible road elevation
- preserve collision continuity
- preserve barrier continuity where intended
- avoid sudden normal changes that launch or snag karts

Use clear snap empties or documented endpoints if the project uses them.

Suggested names:
- `SNAP_IN`
- `SNAP_OUT`
- `SNAP_ALT_IN`
- `SNAP_ALT_OUT`

## Gameplay readability

Decoration must not hide:
- road edge
- upcoming corner direction
- jump lip
- merge point
- shortcut entrance
- collision barrier

## Solo Route

The Solo Route is:
- optional
- visually unmistakable
- harder
- potentially faster
- safe enough that failure is understandable, not random

Build the geometry so the normal route still works even if genre-specific effects are disabled.
