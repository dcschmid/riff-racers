> Historical kit measurements and reconstruction recipes. New art follows
> [docs/art-style.md](../../../docs/art-style.md); recorded counts are not limits.

# Metal world reusable production kits

## Iron Chorus kit (2026-10-07)

57 original, project-authored CC0 modules for the rebuilt track, modelled interactively through the Blender
MCP in isolated `IC_<asset>` scenes and published (master `.blend` plus runtime GLB). Every asset has one
`Surface` material with COLOR_0 vertex colours, no textures and no animations; motion (rotating fans and wheel,
animated crowd, press rams, flames) is done by the engine's life entries. The palette is red / orange /
anthracite / near black with electric blue and violet accents and warm yellow-black hazard stripes. Emissive
parts avoid the shader's amber accent colour (r > .75, g > .28, b < .15) so they are not dimmed by the music
breathing. Dimensions are measured from the exported GLBs (Y-up, +Z front, origin on the ground). Triangle
counts are measurements, not limits. The daylight sky master is `sky-iron-day.blend`.

| Asset | Size W × H × D (m) | Triangles | Use |
| --- | --- | ---: | --- |
| amp-rack-tower | 3.3 × 7.4 × 2.7 | 588 | canyon, forge |
| amp-wall-a | 16.5 × 22.9 × 7.8 | 5,228 | Amp Canyon wall |
| amp-wall-b | 16.5 × 20.2 × 8.0 | 4,308 | Amp Canyon wall |
| amp-wall-c | 8.5 × 28.2 × 6.8 | 3,880 | Amp Canyon wall |
| backstage-hall | 16.5 × 14.1 × 46.0 | 3,160 | Backstage Cut hall |
| blimp | 21.8 × 21.8 × 44.0 | 2,352 | sky life (orbit) |
| bridge-pier | 24.3 × 10.1 × 5.2 | 204 | piers under the guitar descent |
| chevron-board-l | 9.0 × 4.9 × 0.6 | 452 | corner boards |
| chevron-board-r | 9.0 × 4.9 × 0.6 | 452 | corner boards |
| container-stack-a | 16.6 × 7.7 × 3.9 | 1,112 | backstage freight |
| container-stack-b | 16.6 × 7.7 × 3.9 | 1,112 | backstage freight |
| crowd-block-a | 15.9 × 5.1 × 5.8 | 8,872 | animated fan pit |
| crowd-block-b | 15.8 × 5.1 × 5.8 | 8,888 | animated fan pit |
| ferris-base | 36.3 × 31.4 × 15.7 | 428 | infield landmark |
| ferris-wheel | 57.8 × 57.8 × 5.1 | 3,648 | rotating wheel |
| festival-tent-a | 18.4 × 11.6 × 18.4 | 88 | infield |
| festival-tent-b | 18.4 × 11.6 × 18.4 | 88 | infield |
| festival-tent-c | 18.4 × 11.6 × 18.4 | 88 | infield |
| flame-big | 6.8 × 6.5 × 5.9 | 480 | animated fire |
| flame-brazier-tower | 3.9 × 10.3 × 3.7 | 424 | flame tower |
| flame-torch-tower | 6.3 × 16.7 × 6.0 | 904 | flame tower |
| flight-case-stack-a | 3.3 × 4.6 × 2.3 | 1,272 | backstage |
| flight-case-stack-b | 5.5 × 4.1 × 2.3 | 1,692 | backstage |
| forge-crane | 33.4 × 25.8 × 8.7 | 4,728 | Steelworks landmark |
| forge-furnace | 19.6 × 27.0 × 15.0 | 1,320 | Steelworks landmark |
| forge-gantry | 32.2 × 16.1 × 4.0 | 4,048 | Steelworks portal |
| forge-gear | 12.1 × 12.2 × 2.1 | 1,016 | Steelworks gear |
| forge-press-frame | 9.4 × 20.3 × 9.3 | 964 | press frame (static) |
| forge-press-head | 4.6 × 10.6 × 6.2 | 352 | press ram (animated) |
| forge-wall-a | 16.6 × 21.9 × 9.6 | 888 | industrial wall with furnace mouth |
| forge-wall-b | 16.6 × 20.0 × 9.6 | 1,212 | industrial wall with tanks |
| giant-guitar | 57.0 × 9.8 × 236.6 | 5,324 | Guitar Bridge |
| grandstand-lite-a | 16.6 × 10.6 × 14.5 | 6,868 | packed stands, far field |
| grandstand-lite-b | 16.6 × 10.6 × 14.5 | 7,060 | packed stands, far field |
| grandstand-tall-a | 16.6 × 10.9 × 14.5 | 17,656 | packed stands, near field |
| grandstand-tall-b | 16.6 × 10.9 × 14.5 | 17,380 | packed stands, near field |
| ground-dirt | 54.8 × 0.1 × 43.4 | 104 | infield ground |
| ground-yard | 67.5 × 0.1 × 44.1 | 200 | infield ground |
| iron-barrier-a | 0.7 × 1.3 × 4.5 | 376 | road wall kit |
| iron-barrier-b | 0.7 × 1.6 × 4.5 | 392 | road wall kit |
| jump-arch | 44.2 × 26.1 × 5.1 | 6,268 | Speaker Jump |
| lava-pool | 17.0 × 0.3 × 16.6 | 272 | Steelworks |
| light-mast | 7.2 × 19.3 × 2.4 | 1,476 | floodlight masts |
| main-stage-led | 104.0 × 53.0 × 26.2 | 12,288 | Main Stage |
| metal-banner-c | 4.6 × 15.1 × 1.0 | 444 | skull banners |
| metal-banner-d | 4.6 × 15.1 × 0.6 | 164 | bolt banners |
| rock-butte | 38.0 × 29.8 × 29.2 | 94 | far field |
| rock-mesa-a | 67.2 × 25.4 × 48.5 | 141 | far field |
| rock-spire-cluster | 32.2 × 35.2 × 23.6 | 188 | far field |
| shortcut-board | 8.4 × 5.6 × 0.7 | 476 | shortcut signs |
| speaker-tower-giant-a | 6.7 × 17.6 × 5.6 | 3,888 | towers |
| speaker-tower-giant-b | 8.9 × 23.4 × 4.5 | 8,376 | towers |
| speaker-tower-giant-c | 13.5 × 32.7 × 6.4 | 6,672 | towers |
| stage-crate | 3.5 × 3.7 × 2.8 | 616 | Backstage Cut obstacle |
| start-grid | 12.0 × 0.1 × 19.5 | 624 | grid markings |
| tour-bus | 3.8 × 5.4 × 12.3 | 376 | infield |
| vent-rotor | 3.4 × 2.7 × 3.4 | 168 | rotating fans |

## Iron Chorus V4 pass (2026-10-08)

Rebuilt or added interactively through the Blender MCP (primitives, extrusions and lofted profiles built in the live scene; no
generator scripts are kept in the repository). Each module is an `IC_<asset>` scene saved as `<asset>.blend`, with the
`Surface` / COLOR_0 contract, exported through `tools/blender/anime_polish.py`. `tools/blender/validate_anime_assets.py` re-exports every
master into a scratch folder and checks it against the runtime GLB (27 of 27 match, no warnings). Size is W x H x D in metres as exported,
triangles are measurements, not limits.

| Asset | Size (m) | Triangles | What changed / why |
| --- | --- | ---: | --- |
| amp-gantry | 38.6 × 22.7 × 4.9 | 2,924 | new: truss gateway over the Amp Canyon road, hanging line arrays, skull banner |
| amp-wall-a | 16.6 × 22.2 × 7.4 | 9,024 | rebuilt: three guitar-amp stacks of different heights, slanted bass cab, heads with knobs and pilot lights |
| amp-wall-b | 16.7 × 20.9 × 8.4 | 3,936 | rebuilt: subwoofer wall with bass ports, hanging line arrays |
| amp-wall-c | 8.6 × 29.6 × 7.4 | 2,908 | rebuilt: slim bass tower with horn crown |
| speaker-tower-giant-a | 6.7 × 17.1 × 7.0 | 2,340 | rebuilt: PA tower with horns and floodlights |
| speaker-tower-giant-b | 8.9 × 23.0 × 8.0 | 3,928 | rebuilt: leaning stack with line array |
| speaker-tower-giant-c | 13.5 × 35.2 × 7.0 | 8,760 | rebuilt: stepped three-column monolith with crown and skull plate |
| grandstand-tall-a / -b | 17.0 × 13.1 × 15.6 | 33,376 / 33,180 | rebuilt: terraces with benches, aisle and rails, side cheeks, advertising board, roof truss, floodlights, hanging speakers; every fan is a person (head with hair or cap, torso, arms, legs, nine poses) |
| grandstand-lite-a / -b | 16.8 × 13.0 × 15.6 | 12,534 / 12,228 | rebuilt: same stand with simpler fans for the far field |
| crowd-block-a / -b | 16.2 × 4.4 × 4.8 | 5,658 each | rebuilt: standing mosh-pit fans on stepped risers, raised banners, crowd barrier; animated by the engine |
| flame-big | 3.2 × 6.1 × 4.3 | 376 | rebuilt: four lofted tongues (red to orange to tip), flickered by the `flicker` motion |
| flame-core | 1.2 × 4.4 × 1.8 | 282 | new: lighter core inside the flame, swirls on its own clock |
| flame-brazier-tower | 3.7 × 10.3 × 3.7 | 1,536 | rebuilt: braced tower, gas riser with valve, tank, guarded burner platform and nozzle crown |
| main-stage-led | 127 × 84.3 × 52.0 | 31,532 | rebuilt: wider deck with apron, two speaker tiers, LED wall with equaliser, roof truss grid with par cans and moving heads, burners, skull on a roof pedestal, banners, detailed rear wall |
| finish-gantry | 41.0 × 19.0 × 5.9 | 4,696 | new: finish line gantry with chequered beam, start lights, speakers and burner crowns |
| giant-guitar | 53.6 × 15.5 × 182.4 | 5,776 | rebuilt: sunburst body, pickups, bridge, knobs, rosewood neck with frets and strings on the road, pylons, headstock with tuners; everything above the deck stays outside the road width |
| forge-silo | 22.0 × 28.3 × 11.2 | 1,772 | new: three silos with catwalk, cage ladder, hoppers |
| forge-pipe-bridge | 32.4 × 15.3 × 4.8 | 1,720 | new: pipe rack with walkway spanning the road (9 m clearance) |
| forge-conveyor | 5.2 × 11.2 × 30.2 | 816 | new: inclined bucket conveyor with glowing slag |
| forge-ladle | 21.6 × 22.9 × 8.0 | 1,768 | new: gantry crane carrying a ladle, molten stream into a mould trough |
| backstage-cases | 6.7 × 2.9 × 4.0 | 1,108 | new: flight cases, a rack and a cable tray on a pallet |
| backstage-rack-wall | 6.8 × 4.3 × 3.8 | 1,584 | new: three equipment racks, console desk with monitors, cable bridge |
| backstage-truss-lights | 7.8 × 9.9 × 3.4 | 580 | new: free-standing truss tree with par cans and speakers |
| backstage-wagon | 3.8 × 2.8 × 2.3 | 556 | new: transport dolly with loaded cases |

Motion: `flicker` (new, `game/core/environment/motion.lua`) stretches and thins the flame with three incommensurate waves and deepens
with the music; the core uses the existing `rotate`. The coplanar cap faces of the speaker rim frustum (they lay on the steel can's front cap and under the cone's back cap and
flickered as z-fighting in the engine) were removed from every module that carries speakers. The skull of the Main Stage is the V3 geometry scaled 1.35 and lifted onto the roof.

The legacy kit table below is historical and still applies to the other tracks.

# Legacy Iron Chorus kit (historical)

Original project-authored CC0 geometry. Created through the connected Blender MCP
in isolated named scenes; the existing Wall of Sound was preserved.

Charcoal cabinets, faceted drivers, steel ribs/trusses, weighted supports and
restrained orange/amber accents repeat a consistent concert/industrial language.
Magenta waveform gates identified the former elevated Solo Route (removed in V2). The fan is
integrated into the furnace, and existing cyan pads retain boost guidance.

## Recorded measurements

Dimensions are width × height × depth, in metres. Each source has zero non-manifold
edges, identity visual transforms and origin (0, 0, 0) on the ground. Blender is
Z-up/-Y-front; exported GLBs are Y-up/+Z-front. One Surface material uses Color
exported as COLOR_0. No textures, animations or external dependencies.

| Asset | Dimensions (m) | Visual triangles | Materials |
| --- | --- | ---: | ---: |
| equipment-case-stack | 2.80 × 2.25 × 1.50 | 324 | 1 |
| final-riff-arch | 24.20 × 10.16 × 1.68 | 3,100 | 1 |
| furnace-module | 5.30 × 7.60 × 4.02 | 740 | 1 |
| metal-barrier-a | 0.65 × 1.50 × 4.50 | 376 | 1 |
| metal-barrier-b | 0.65 × 1.50 × 4.50 | 400 | 1 |
| pipe-module | 5.75 × 3.82 × 1.30 | 376 | 1 |
| solo-route-gate | 7.20 × 5.92 × 1.30 | 416 | 1 |
| speaker-tower | 2.80 × 6.40 × 2.40 | 1,024 | 1 |
| stage-truss | 6.18 × 1.00 × 1.00 | 344 | 1 |
| track-light | 1.10 × 5.75 × 1.15 | 140 | 1 |

Working files: `assets/blender/metal/<asset>.blend`.
Verified exports: `assets/processed/metal/<asset>.glb`.
Front, side, three-quarter and gameplay-distance reviews, plus machine-readable
reports are regenerated under `build/evidence/art-quality/metal/<asset>/`;
old source-directory previews have been removed.

## Authoring and integration

`tools/blender/metal_kit_geometry.py` provides closed-solid low-poly helpers.
`metal_kit.py` and `metal_kit_industrial.py` contain the ten original module briefs.
Creation deliberately rejects existing approved sources. Edit an approved working
file through Blender MCP; do not recreate it to adjust placement or palette.

Run the following background review with the names of edited modules:

```sh
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh --background \
  --python tools/blender/review_metal_kit.py -- speaker-tower stage-truss
```

The review reads the source and runtime export, checks topology/transforms/materials,
exports a scratch copy and verifies its GLB round trip. Add `--render` to generate
views under `build/evidence/art-quality`. It requires an isolated background process
and never saves a master or replaces a runtime export.

Place approved exports in `game/worlds/metal/track.json.landmarks`. Reuse `visual_kit`
barriers on existing wall boxes; do not replace collision with decorative meshes.
Only the four reachable Solo supports add simple collision boxes in this pass.
Track data and source GLB hashes are fingerprinted by the existing asset pipeline.

```sh
BLENDER=.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh ./tools/assets build
./tools/validate
./tools/defold smoke --cache /tmp/kart-tools --probe-timeout 600
./tools/defold polish-smoke --cache /tmp/kart-tools
```

Judge the chase-camera evidence in `build/evidence` after every meaningful visual
change. Blender views verify individual modules; gameplay wins for composition.
`assets/source` remains immutable. Provenance is in `assets/licenses/ASSETS.md`.

## World life and starter roster (2026-10-02)

See `docs/iron-chorus-world-life.md` for the implemented sky/background, ambient motion,
separate driver/kart configuration, new validated assets and final game evidence.
Current circuit: 150,016 triangles; 83 model components; 281 static + five kart bodies.
This pass adds no decorative collision or dynamic lights.

## Expanded circuit modules (2026-10-03)

Authored through background Blender (`tools/blender/make_kit.py` then `review_metal_kit.py`);
front is +Z, ground origin, one Surface material. Piston modules use a **front-plane origin**
(z=0 is the road-facing face; the body extends toward -z) so housing and head share one
placement and the head translates +Z by 0..reach (7.5 m).

| Asset | Dimensions w x h x d (m) | Triangles |
| --- | --- | ---: |
| piston-housing | 4.40 x 3.60 x 8.40 | 1,428 |
| piston-head | 3.00 x 2.55 x 8.20 | 428 |
| furnace-gantry | 32.00 x 11.50 x 2.40 | 2,400 |
| amp-tunnel-segment | 19.00 x 8.00 x 8.00 (tiles every 8 m) | 1,104 |
| amp-tunnel-portal | 19.00 x 9.80 x 2.40 | 2,172 |
| maintenance-door | 12.60 x 6.40 x 1.80 | 872 |
| maintenance-block | 14.00 x 7.40 x 22.00 | 1,636 |
| main-stage | 34.00 x 17.00 x 22.00 | 6,644 |
| stage-portal | 32.00 x 14.00 x 3.00 | 2,740 |
| led-screen | 13.00 x 8.40 x 1.80 | 1,364 |
| spotlight-tower | 2.60 x 11.00 x 2.60 | 860 |
| crowd-silhouettes | 8.00 x 2.30 x 3.60 | 1,996 |
| lane-lamp | 3.00 x 0.08 x 5.80 | 24 |

Placement is generated by `tools/asset_import/layout_scenery.py` (node-relative rules with
clearance checks); do not hand-place these in `track.json`. New emissive part names
(`piston-warning`, `screen-cell`, `tunnel-light`, `amp-glow`, `door-hazard`, `spot-lens`,
`portal-light`, `furnace-glow`, `stage-glow`) are registered in `anime_style.EMISSIVE`.
