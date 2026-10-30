# Premium stylized low-poly: high visual fidelity at manageable cost

## Style contract

- **Look:** curated large planar facets for fabric/metal/terrain, selective bevels, intentional edge loops, smooth shading where organic facial curvature demands it, high-quality color hierarchy/roughness, hand-crafted silhouette. Avoid default primitives and faceted potato-face geometry.
- Reserve geometry for silhouette: jaw, brows, lids, lips, important curls, helmet outline, kart nose/fenders and major scenic landmarks. Flat interior cloth, hidden mechanical parts, inaccessible rock backs and tiny distant crowd details get less.
- Favor readable face shape under neutral lighting. Use material transitions only for details too small to change silhouette; decals and bakes cannot fix incorrect 3D eyelid profile.
- For hair: low-poly *organized clumps* following head growth patterns, optimized against alpha overdraw. Prefer geometry for important near silhouette and baked geometry/simple meshes for distant curls.
- Use 3-value material variation (base, shadow-facing, highlight-facing) only where faithful to reference, with a controlled lookdev setup; do not inject arbitrary glossy neon.

## Asset scale tiers (starting hypotheses, NOT engine guarantees)

- Hero driver LOD0: ~7k–14k triangles; kart LOD0 ~5k–12k, unless reference/closeup requires justified exceptions. Face topological density is adaptive, not an arbitrary fixed count.
- LOD1 at typical race camera: measure whether ~40–60% of LOD0 triangles still preserves signature silhouette. LOD2 at distant camera: test ~15–30%, but don't turn curls/face into polygon flicker.
- Main render may exceed these hypotheses if screenshot and profiling demonstrate visual necessity and acceptable frame time; report numbers, do not make up performance.
- Material slots, actual unique materials, texture memory, transparent overdraw, animation skinning, shader cost and crowd draw calls often matter more than triangle counts. Instance compatible static props, share atlases/materials where safe.
- Benchmark a full 12-driver race with weather and spectators on the lowest intended graphics tier. Require recorded scene, resolution, quality profile, device, FPS, 95th percentile frame time, draw calls and VRAM where measurable. Never imply desktop RTX performance guarantees iGPU support.

## LOD verification

Render *all* LODs with same lighting/camera/pose at expected gameplay size and at silhouette-sensitive angles. Check for visible popping at transitions, lost eye sockets/hairline/helmet contour, disconnected kart wheels or unstable normals. Optimize with visible quality, not a decimate-percentage button.
