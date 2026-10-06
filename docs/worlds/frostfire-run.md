# Frostfire Run (Folk Metal, 140 BPM)

Registry id `frostfire_run` · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/frostfire_run.py`.
Counter-clockwise valley loop of about 1328 m, 253 nodes and 14 m of height. Cold-blue mountain night with an aurora,
ember-orange fire, steel-and-timber architecture (no horned-helmet stereotypes).

## Layout

Fire Pits (FAST, ember lanes) → Watchfire Ridge (CLIMB, S-bends up to +14 m) → Summit Split (ROUTE: High Road / Low
Road) → Timber Switchbacks (TECHNICAL hairpin pair, steady descent) → Frost Lake (FLOW, frozen S-bends) → Cliff Bridge
(SPECTACLE: twin jump ramps) → Hall Straight (FAST toward the great hall) → grid.

## Signature: HIGH ROAD / LOW ROAD, FROST and FIRE

* **Low Road**: the wide main line (18 m), a bulge of three arcs around the gorge that dips 2.4 m in its middle.
* **High Road**: a 5.6 m timber hump deck (`kind = "bridge"`) on the chord, 3.6 m above the road at its crest, no
  walls, two fire pads. The deck is flush with the road until the Low Road has swung 16.5 m away, then climbs on 18 m
  ramps, so no deck ever hangs low over the road. Saves about 2.5 s for the normal bot.
* **FROST** grip zones (3, on drift bends): grip ×0.5–0.55, steering ×1.15, drift charge ×1.4. Ice-blue plate/rail/slash
  decals. Frost makes the bend slippery but rewards a controlled drift.
* **FIRE** pads (rectangular, `kind = "fire"`): strength 12 for 1.4 s, ember decals; four staggered lanes on the Fire
  Pits plus two on the High Road deck.

## Art and audio

New Blender assets: `frostfire-arch` (start and cliff arch), `timber-bridge-span` (High Road portals),
`frost-crystal-cluster`, `pine-cluster`, `cliff-face`, `watchfire-hall`, `frost-barrier-a/b`. Reused: `fire-brazier`,
`track-light`, ambient sparks and smoke plumes. Bridge colours come from the track palette (`bridge_*`), so Iron
Chorus keeps its magenta solo deck. Ambience: wind, distant crowd, fire, structural creaks (`frostfire_run.json`).
Sky: generated aurora cubemap `frostfire-night`.
