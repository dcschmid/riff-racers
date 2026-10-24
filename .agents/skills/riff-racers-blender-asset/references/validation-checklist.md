# Blender Asset Validation Checklist

Run the relevant checks before calling an asset done.
Apply `docs/3d-asset-pipeline.md` and the `riff-racers-3d` coordinator first.
Target: Defold 1.14.0. A structural pass does not replace visual/reference review.

## Scene
- [ ] Source originals were not modified.
- [ ] Candidate saved in `build/scratch`; approved editable master under `assets/blender/`.
- [ ] Object names are clear.
- [ ] No accidental duplicate objects.
- [ ] No irrelevant hidden objects exported.
- [ ] No unsupported procedural material dependency remains.

## Geometry
- [ ] Scale is plausible.
- [ ] Required transforms prepared on export copies; master transforms preserved.
- [ ] Normals preserve smooth round forms and intentionally sharp structural edges.
- [ ] Silhouette reads from gameplay distance.
- [ ] No unnecessary micro-geometry.
- [ ] Collision geometry is simpler than visual geometry when appropriate.

## Materials
- [ ] Material count is intentionally small.
- [ ] Palette fits Riff Racers.
- [ ] No real-world protected logos.
- [ ] Emissive details are restrained.
- [ ] Materials survive GLB export.
- [ ] COLOR_0 response survives round-trip: 0 emissive / .25 hair / .375 brake disc (wheels) / .5 metal / .625 skin / .75 satin / 1 matte; GLB stays OPAQUE.

## Track modules
- [ ] Road width matches project convention.
- [ ] Entry/exit snaps align.
- [ ] Collision surface is continuous.
- [ ] Barrier joins are clean.
- [ ] Kart will not snag on decorative details.

## Kart
- [ ] Wheels and body are correctly placed.
- [ ] Pivot/origin matches runtime expectations.
- [ ] Front/rear orientation verified against a working kart.
- [ ] Exhaust/FX anchors are correct if used.

## Export
- [ ] Candidate GLB in `build/scratch`; approved requested delivery in `assets/processed/`.
- [ ] Export file exists and is non-zero.
- [ ] Only intended objects were exported.
- [ ] Orientation verified.
- [ ] Dimensions verified.
- [ ] Material count verified.
- [ ] Asset registry updated if external material was used.

## Visual review
- [ ] Supplied reference design retained, with analysis and iterative screenshot/compare/fix evidence at major phases.
- [ ] Front view reviewed.
- [ ] Side view reviewed.
- [ ] Back view reviewed; Front/Side/Back proportions and measurements agree.
- [ ] 3/4 view reviewed.
- [ ] Hero view, identity, colors, materials and volume match the reference.
- [ ] Gameplay-distance read reviewed when relevant.
- [ ] Gameplay paths, boundaries, pitlane, hazards and sightlines preserved in visual reworks.

## Animation and engine
- [ ] Required rig, weights, joint deformation, clips and expressions reviewed; driver fits kart/seat/wheels.
- [ ] Defold model/material/animation bindings verified in the engine.
- [ ] Performance assessed for the full 12-driver + 12-kart scene; no imported external quota.
- [ ] Required validate/build and applicable smoke checks passed, with limitations reported.
