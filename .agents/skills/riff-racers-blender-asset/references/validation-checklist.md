# Blender Asset Validation Checklist

Run the relevant checks before calling an asset done.

## Scene
- [ ] Source originals were not modified.
- [ ] Working file saved under `assets/blender/`.
- [ ] Object names are clear.
- [ ] No accidental duplicate objects.
- [ ] No irrelevant hidden objects exported.
- [ ] No unsupported procedural material dependency remains.

## Geometry
- [ ] Scale is plausible.
- [ ] Intended transforms are applied.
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
- [ ] COLOR_0 surface response survives round-trip: 0 emissive / .5 metal / .75 satin / 1 matte; GLB stays OPAQUE.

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
- [ ] GLB written to `assets/processed/`.
- [ ] Export file exists and is non-zero.
- [ ] Only intended objects were exported.
- [ ] Orientation verified.
- [ ] Dimensions verified.
- [ ] Material count verified.
- [ ] Asset registry updated if external material was used.

## Visual review
- [ ] Front view reviewed.
- [ ] Side view reviewed.
- [ ] 3/4 view reviewed.
- [ ] Gameplay-distance read reviewed when relevant.
