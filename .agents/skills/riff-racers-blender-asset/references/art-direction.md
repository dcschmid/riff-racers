# Riff Racers art direction

Read `docs/art-style.md`, the sole visual authority: **Premium Stylized Low-Poly
Anime Racing**. Read `docs/3d-asset-standard.md` for delivery, soft category/LOD
ranges, non-destructive sources and actual Defold constraints.
Production is coordinated by `.claude/skills/riff-racers-3d/SKILL.md` and
`docs/3d-asset-pipeline.md`: supplied references define the design, Front/Side/Back
guide proportions, 3/4/Hero validate identity/style, and live MCP comparison/fix
loops continue throughout modeling. Metal examples below are world-specific.

Low-poly is a deliberate style, not aggressive reduction. Establish silhouette,
proportions, anime eye/simple nose design, large hair clumps, clothing shapes,
deformation and materials first. Keep enough geometry for round wheels and hero
presentation. Optimize only after in-game visual review and measured scene need.
Count ranges never reject assets and never trigger automatic decimation.

Build chunky graphic karts, readable stylized environments and bold color blocks.
Metal uses oversized concert/industrial forms, dramatic arches and rock shapes
with readable lighting. All five tracks retain their identity; global branding
stays genre-neutral. No photoreal grunge, delicate strands or tiny clutter.

The first new benchmarks are Mika Blaze, Riff Runner and representative Metal
assets. `benchmark_*.py` and old pass reports reconstruct historical results;
they do not establish current fidelity. Review front/side/rear/three-quarter,
race/garage and deformed poses in Blender and Defold. No roster-wide rebuild
until these establish the standard.
