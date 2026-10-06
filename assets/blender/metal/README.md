> Historical kit measurements and reconstruction recipes. New art follows
> [docs/art-style.md](../../../docs/art-style.md); recorded counts are not limits.

# Iron Chorus reusable production kit

Original project-authored CC0 geometry. Created through the connected Blender MCP
in isolated named scenes; the existing Wall of Sound was preserved.

Charcoal cabinets, faceted drivers, steel ribs/trusses, weighted supports and
restrained orange/amber accents repeat a consistent concert/industrial language.
Magenta waveform gates identify the separate elevated Solo Route. The fan is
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
