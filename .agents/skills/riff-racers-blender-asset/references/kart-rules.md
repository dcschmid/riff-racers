# Riff Racers Kart Asset Rules

Riff Racers karts are arcade vehicles, not realistic cars.

## Silhouette

Use:
- compact wheelbase
- exaggerated wheel/body relationship
- clear front and rear
- clean sculpted body shells, smooth oversized wheels and selective bevels
- large readable shapes
- distinctive rear exhaust/boost area
- stable center mass visually

Avoid:
- realistic road-car proportions
- fragile thin details
- tiny cockpit geometry that will never be seen
- trademarked automotive design cues

## Functional separation

When useful, separate:
- body
- front-left wheel
- front-right wheel
- rear-left wheel
- rear-right wheel
- steering wheel or driver anchor
- exhaust/boost anchors

Use project naming conventions if they already exist.

## Animation/placement hooks

Potential empties:
- `FX_EXHAUST_L`
- `FX_EXHAUST_R`
- `FX_DRIFT_L`
- `FX_DRIFT_R`
- `DRIVER_SEAT`
- `CAMERA_FOCUS`

Only create hooks the current runtime can actually use or clearly document them as future-facing.

## Materials

Keep material count small.
Prefer the shared `Surface`/`COLOR_0` palette contract. Vertex alpha stores response: 0 emissive, .5 metal, .75 satin/paint, 1 matte (drivers also use .25 hair, .625 skin).
Historical recipe: `tools/blender/benchmark_kart.py` (superseded for Riff Runner by the hand-authored master, see `docs/riff-runner-premium-rebuild.md`) — graphite lower band, one body hue, one cream accent,
slim arches that keep tyres readable, designed rear (wing, exhausts, tail light). Emissive only on boost lips, tail and headlights.
No transparency; colored body shells remain lit. Use sufficient geometry for body silhouette, cockpit and tire roundness.
See `docs/art-style.md` for soft kart/wheel guidance; never reduce LOD0 to a quota.

## Collision

Do not use individual visual wheel meshes as full vehicle physics.

The runtime uses arcade handling. Collision should remain simple and robust.
