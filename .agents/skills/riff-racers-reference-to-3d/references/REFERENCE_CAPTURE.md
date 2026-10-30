# Reference intake — essential multi-view discipline

1. Keep originals immutable in `ref/source/` and save SHA-256 plus sheet pixel dimensions.
2. For composite sheets use `scripts/crop_blueprints.py` and a JSON rectangle layout to produce traceable, tightly cropped PNGs. Example rectangles (`examples/imani-sheet-layout.json`) are **starting points for the supplied 2048×527 design overview**, not automatically approved orthographic masters. Inspect each resulting crop.
3. Audit each angle: a BACK crop must actually show back of character/kart; SIDE must be genuinely profile; FRONT cannot be 3/4; TOP kart must truly be overhead. If an illustration has perspective, label it correctly (`hero`/`threequarter`) and do not use it as an orthographic scale ground truth.
4. Compare body height and head-to-body ratio front vs side, shoulder width, waist, wheelbase, track width, wheel diameter; record units. Record if hero pose and blueprint neutral pose differ.
5. Crop facial closeups from original *high-resolution hero files when available*. A face that occupies 25-50 pixels in a combined poster does not contain enough information for a reliable 90/100 likeness verdict. Request/use the original individual hero image or mark eye/nose/mouth detail as unresolved. **Never manufacture detail**.
6. Register ortho cameras (not perspective) to appropriate blueprint views; add a separate perspective gameplay/hero camera. Keep focal length, object origin, orthoscale, render size, body pose and lighting stable across iterations.
7. Pair each viewport with the correct reference. Numeric silhouette masks require correctly aligned images and manually prepared subject masks; annotation for normalized landmarks must be compared in the same reference rectangle.
8. Differences should be physical descriptions: "jaw taper too wide by ~x% of head width"; "helmet crown too tall"; "kart front axle too far forward". Photometric metrics can be biased by lighting, skin tone or backdrop, so they are supporting evidence only.

Per-asset suggested structure:

```
assets/3d_work/<asset-id>/
  ref/source/  ref/crops/  ref/crop-provenance.json
  asset-brief.md  model/<asset-id>.blend
  review/01-blockout/  review/02-forms/  review/03-face/
  review/04-materials/  review/final/
  exports/  qa/quality-manifest.json  qa/gate-report.json
```
