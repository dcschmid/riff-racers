# Example Brief: Wall of Sound

Name: Wall of Sound
Category: Landmark / Trackside Prop
World/Genre: Iron Chorus / Heavy Metal
Gameplay purpose: Memorable landmark framing a fast section of the circuit.

## Dimensions
Target width: approximately 18 m
Target depth: approximately 3 m
Target height: approximately 8 m

## Visual
Primary silhouette: huge stacked speaker wall held by industrial truss frames
Key details: asymmetrical speaker stacks, oversized circular drivers, steel bracing, equipment cases near base
Material palette: charcoal, steel grey, warm white, orange/red accent
Emissive accents: sparse strips around the central opening

## Technical
Static
Origin: ground center
Collision: simple boxes or low-complexity hulls; kart should not collide with speaker cones
Geometry guidance: landmark category, soft range from docs/art-style.md
Material mapping: current runtime Surface palette; preserve all master slots

## Provenance
Prefer approved CC0 speaker/industrial sources if available; otherwise build new.

## Delivery
`assets/blender/metal/wall-of-sound.blend`
`assets/processed/metal/wall-of-sound.glb`
Validation views: front, side, 3/4, gameplay-distance
