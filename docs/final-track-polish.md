# Final track polish (2026-10-12)

The last big pass over all five tracks before the next project phase. Not a redesign: layouts, gates, routes, jumps and pace of every track stay (the lap probes reproduce the documented times to the hundredth); what changed is what the audits of this pass
proved weak, and the AI got one shared fix for corridors. The audits were done on chase-camera captures at 14-17 nodes per track (`tools/render_audit/capture.py`), on measurements of the generated data (collision against props,
density along the road) and on the real-engine probes. Everything below is generated (the specs and the shared builders, `./tools/assets layout` / `build`); no generated file was edited by hand.

**Testing is silent.** Every probe, capture and benchmark runs with `sound.device=null` *and* `ALSOFT_DRIVERS=null` (set in `tools/defold`, `tools/validation/engine_args.py`, `capture.py`,
`benchmark.py`, `menu_preview.py`); `./tools/defold run --mute` is the silent interactive run. Only `audio-smoke` and an unmuted `run` can make a sound.

## What the audits found, and what was done

| # | Finding | Fix | Where |
| --- | --- | --- | --- |
| 1 | The pit lane floor was painted in its own, darker asphalt and lifted 25 mm over the road: at the mouth and the merge the lane showed as a dashed dark line with a visible step. | The slab is painted in the racing asphalt, flush; only markings stand above it. The `pit_asphalt` palette key is gone. | `tools/blender/circuit_features.py` |
| 2 | The asphalt was one clean colour from start to finish: no tyre marks, no braking zones, no patches, no dirt. "Looks like a menu, not a used track." | **Road wear**, derived from the lap: tyre marks on the approach, apex and exit of every bend, repair patches with a sealant frame, oil stains, cracks, dirt dragged onto the road at the outside of a bend's exit, loose gravel at the edge. Colours are the track's asphalt scaled by a factor, so the shader's road mask keeps its tone, grain and sheen. Never on pads, ramps, landing zones, route mouths, the pit lane, grip zones or painted zones (`palette.wear_skip`, the Guitar Bridge fretboard). Deterministic per track id. | `tools/blender/circuit_wear.py` |
| 3 | Big solid props stood where a kart can drive and had no collision (flame towers on the headstock crest, press frames, gate legs, the bridge masts, the backstage case stacks and wagon, burner pylons, the crystals at a corridor mouth). | **Ghost-object pass:** the footprint of every such kind is measured from its GLB (0.5 m cells between the road surface and kart height) and gets collision boxes, but only where it reaches a metre inside the barrier line, and never on the asphalt (that would be an obstacle in the racing line). Props that stood **on** the asphalt were moved: the Iron Chorus crest towers are 1.0 scale and fit the shoulder, the Backstage hall gear keeps off the main road, the Frostfire High Road merge portal moved back 30 m to where its legs are clear of the Low Road, the Glacier Cut mouth crystals stand beside the mouth instead of in it. | `tools/asset_import/ghost_colliders.py`, `tracklayout.assemble` |
| 4 | **Spectators.** The old crowd blocks were abstract: round heads on columns. Three of the five tracks had no crowd where something happens (the jumps, the gallery, the works). | Eight new animated terraces: three tiers, 43-47 people, each a head with hair or headwear, neck, torso, two-segment arms with hands, and (front row) legs and shoes, in eight arm poses and a theme wardrobe: **pilgrims** (hoods, robes, candles), **forge crews** (hi-vis, hard hats with head lamps, hand lamps), **clansfolk** (fur collars, horned helmets, beards, axes, shields), **punks** (leather, neon mohawks, flares, phones). They bob on the beat (speed and phase differ per terrace). They stand behind the barrier, on a stone balcony (Cathedral) or a rock plinth (Frostfire) where the road is raised, concentrated at the jumps, the gallery, the start, the Maw, the summit and the finale. | `assets/blender/metal/README.md`, `cathedral_dress_crowd.py`, `frostfire_run_dress_crowd.py`, `machine_reign_dress_yard.py`, `razorline_dress_crowd.py` |
| 5 | **Empty surroundings.** The density measure (props 6-60 m from the road, per node) showed Thunderforge nearly empty (7.6 within 60 m against 19-27 on the other tracks): bare mountain beside the start straight, the grid straight and the valley, and the world "ended" at the barrier. | The **Forge Works** (12 new modules): warehouses, container stacks, tank farms, floodlight towers with light pools, flare stacks with a flame, cooling towers with steam, pipe racks and slag / wet concrete ground plates, placed from the lap by zone and by metres. The Cathedral got the **ruined city on the paving** (broken walls, arcade fragments, piers, trees, braziers in groups 24-60 m from the road beside the raised stretches), ruin piers and two arch gates on the gallery plateau, and gothic banners. | `machine_reign_dress_yard.py`, `cathedral_dress_fields.py`, `cathedral_dress_crowd.py` |
| 6 | **Nothing moved** at the edge of the road. | Flags and windsocks sweep in the wind (a yaw animation about the pole, speed and phase differ per prop): Cathedral banners, Frostfire pennants, Thunderforge windsocks. The windsocks are how the storm is read. | `layout_life.flag_entries`, `Placer.flag_at_node` |
| 7 | No staff on the track. | Marshal posts (two marshals in orange coveralls, one waves a yellow flag, a fire box) behind the outside of bend exits at ground level. | `tools/asset_import/people.py` |
| 8 | The Cathedral night read slightly too dark on the road. | A little more hemisphere light, exposure and a lighter stone road (still darker than the festival, `tests/look.lua` guards it). | `cathedral_of_ash/overlay.lua`, `cathedral_of_ash.py` |
| 9 | **AI pinned in a corridor** (found by the 12-kart field race, pre-existing: 8 recoveries in the 10-kart race of the morning, 16 in the 12-kart race). A kart that hit a crate of the Backstage Cut lost its route, and the AI then steered at the main line *through the corridor wall* and sat pinned at the same spot (167.8, 102.9) until the stuck rule reset it, about 15 s each time. Not a layout fault: every other corridor of the game has no crates and never produced a recovery. | `special.route`: after a failed route the AI keeps driving out along a **corridor** (while the kart is still between its walls and short of the exit) instead of dropping to the main line. `tests/competitive_ai.lua` pins it (three assertions, mutation-checked against the old code). 12-kart field: **16 recoveries -> 0**, finish spread 73.7 s -> 43.8 s, 12 of 12 take the cut. | `game/core/ai/special.lua` |

## What was checked and found fine (and left alone)

Layouts, gates, hazards, jumps and landing zones (`cut-probe` for every route jump, `pit-probe` for every pit lane, `lap-probe` for the AI of every track), the shortcut mouths, the pit lanes'
collision and gate credit, recovery (the `recover` scenario of the pit probe, the off-track watchdog tests), the barrier lines (continuous), the telegraphing of the presses and pulse lanes, the start / finish
areas, the lighting of Iron Chorus, Razorline Riot and Frostfire Run, and the animated life of the earlier passes. Thin posts, torches, banners and snow drifts stay without collision on purpose
(the brief: small decoration may be a ghost; it only makes the barrier lumpy).

## What was not done, and why

- **No redesign of any layout or hazard.** The audits found no layout defect that a probe could show: no recovery in any AI lap, no hit on a hazard, every jump completes at its design speed.
- **No new traps.** The brief says not to add them for their own sake; the existing presses, pulse lanes, belts, jumps and the three Frostfire routes are each telegraphed and fair.
- **No human playtest, no physical gamepad, no GPU frame time.** Everything here is scripted bots, captures under Xvfb software rendering and counters; see the evidence below.
- **The grandstands of Iron Chorus and Razorline Riot** (individual fans since their own passes) were not rebuilt.

## Evidence images

Before (left) and after (right), the same review node and speed, chase camera, 1280 x 720 each (`docs/final-polish/`):

| Image | What it shows |
| --- | --- |
| `ic-072-amp-canyon-wear.jpg` | Iron Chorus, the Amp Canyon exit: tyre marks and a repair patch on the asphalt |
| `rr-020-knife-alley-wear.jpg` | Razorline Riot, Knife Alley: marks in the flicks |
| `rr-345-riot-finale-crowd.jpg` | Razorline Riot, the finale: tyre marks on the exit of the last bends (the stands there are the individual-fan stands of the earlier passes) |
| `ca-070-apse-ruin-fields.jpg` | Cathedral Circuit, the Grand Apse: the ruined city on the paving, marks and dirt |
| `ca-200-gallery-balconies.jpg` | Cathedral Circuit, the gallery plateau: tyre marks and a repair patch, a banner, a ruin gate on the plateau |
| `ca-275-ruin-gap-crowd.jpg` | Cathedral Circuit, after the Ruin Gap: ruin piers and walls on the paving, an arch gate, a banner, braziers |
| `ca-315-bell-tower-flags.jpg` | Cathedral Circuit, the Bell Tower: banner, ruins |
| `tf-002-forge-works-start.jpg` | Thunderforge, the start straight: warehouse, containers, tanks and a floodlight tower |
| `tf-165-forge-drop-works.jpg` | Thunderforge, the Forge Drop: containers and a warehouse in the valley |
| `ff-030-frozen-fang-pennants.jpg` | Frostfire Run, the Frozen Fang: pennants, marks |
| `ff-175-glacier-shelf-wear.jpg` | Frostfire Run, the glacier shelf: marks (none on the ice plates) |
| `ca-252-balcony-terrace-after.jpg` (after only) | Cathedral Circuit, before the Ruin Gap: a pilgrim terrace on its stone balcony beside the raised road, a banner, torches |
| `tf-270-crew-terrace-after.jpg` (after only) | Thunderforge, the grid straight: the work-crew terrace with hi-vis vests and the windsock poles |

The spectators are small in these frames (the chase camera sits 8 m behind and 5 m above the kart); the terraces read as people from the balconies and plinths, close up they are the figures of the kit README.

## Evidence

See "Final track polish" in [verification.md](verification.md).

## Where things live

| What | Where |
| --- | --- |
| Road wear | `tools/blender/circuit_wear.py` (hashed in every build manifest), called by `tools/blender/build.py` |
| Ghost colliders | `tools/asset_import/ghost_colliders.py`, `SOLID` is the list of kinds |
| Crowd and flag reservation, life entries | `Placer.spot` / `Placer.flag_at_node` in `layout_props.py`, `crowd_entries` / `flag_entries` in `layout_life.py` |
| Marshal posts | `tools/asset_import/people.py` |
| Kit (28 modules) | `assets/blender/metal/README.md`, "Final polish kit"; licence entry `final-polish-people-and-yards-kit` |
| Tests | `tests/test_polish.py` |
