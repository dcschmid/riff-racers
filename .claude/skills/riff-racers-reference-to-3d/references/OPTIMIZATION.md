# Premium high-quality low-poly for Defold and integrated GPUs

## Optimize for perceived quality, not minimum polygons
Keep polygon density for face/jaw/eyelid silhouette, distinctive hair curls, kart front nose, cockpit and major track landmarks. Spend fewer triangles on planar cloth areas, hidden undersides, internal engine meshes, distant speakers, crowd hands and unseen terrain.

## Provisional budgets (starting hypotheses, not hard engine limits)
- LOD0 driver: 7k–14k triangles including eyes/hair/clothes where feasible; LOD0 kart: 5k–12k triangles. Combined high-priority driver+kart 12k–26k at close range.
- LOD1 at normal racing distance: aim 40–60% of LOD0 triangle count; LOD2 far away 15–30%, adjusted by screenshot and device profiling.
- Signature face topology should not be decimated blindly; design explicit face LODs preserving eye/mouth silhouette and hair read.
- Major asset and world budgets must be measured in the actual scene, including 12 drivers, effects, weather, spectators and background; no blanket fixed triangle target for the whole track.

## Process
1. Capture target view at actual gameplay screen size. Select perceptually important details from that view.
2. Before decimation, bake normal/AO where portable; remove hidden faces, overlaps and unnecessary modifiers. Preserve sharp-feature and silhouette normals.
3. Prefer material atlas/trim sheet and shared textures where appropriate, but do not inadvertently merge unrelated rigs or animated objects. Record separate materials and draw calls.
4. For track crowds use simplified unique silhouette variants/instancing and animation at appropriate distances; avoid identical massive objects and expensive per-individual rigs when not visible.
5. LOD transitions must not pop in silhouettes, helmets, hair or wheels. Texture resolution and alpha-overdraw can dominate performance more than triangle count (especially hair/vegetation).
6. Keep separated colliders (track surface, walls, dynamic obstacles); never use the same highly detailed render mesh everywhere as collision.
7. Verify with FPS/frame-time, draw calls, overdraw and VRAM/resource measurements on the target machine and lowest intended tier. No claim of high performance without measured build results.
