# Tracks, world landmarks and environment assets

- Preserve existing Metal World 1 identity: Iron Chorus, Razorline Riot, Into the Cathedral, Thunderforge and Frostfire Run are all Metal tracks. Other genres belong to later worlds; never retheme these five without explicit user request.
- Concept images communicate visual hierarchy; actual drivable track topology must be verified from Defold scenes and gameplay data. For each road section record predecessor/successor, lane width, driving direction, elevation, collider, shortcut entry/exit, jump takeoff/landing, hazard trigger, safety margin and pitlane entrance/exit.
- A beautiful image showing an impossible loop is not valid geometry. Validate full connected lap, collision, AI navigation and 12-driver pit capacity before stage/set dressing.
- Priority for visual reconstruction: iconic silhouettes and major landmark locations first, canyon mass and road second, stage/stands/speakers third, vegetation/crowds/festivals last.
- Build modular instances where visually plausible, unique hero meshes for signature landmarks; avoid one enormous scene mesh. Collisions must exist for all gameplay-relevant solids, but spectators/decor should use simplified collision or none when safely unreachable.
- Use constrained face counts, batching and instancing as relevant to Defold's rendering approach. Separate animated/hazard components, audio, trigger logic and emissives. Test no drive-through props, no self-intersection, bridge clearance and background silhouette at race-camera distance.
- `major_environment` target >=90 identity, `minor_environment` >=80; `track` additionally needs hard drivable/functional checks and cannot be visually approved with a topology failure.
