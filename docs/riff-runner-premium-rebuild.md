# Riff Runner — premium stylized rebuild (2026-10-07)

Status: **first production kart for the Premium Stylized Low-Poly Anime Racing direction.** Riff Runner was
rebuilt from scratch against the red/white/black/orange reference sheet stored as
[`assets/blender/references/riff-runner.png`](../assets/blender/references/riff-runner.png) (provenance and
SHA-256 in `golden-sample.json`). Art authority remains [art-style.md](art-style.md); delivery rules remain
[3d-asset-standard.md](3d-asset-standard.md). The earlier violet shark-nose kart and its generator
(`tools/blender/benchmark_kart.py`) are historical; that recipe must not be run against the current master.

## How it was built

Authored interactively in the live Blender 5.2 session through Blender MCP, exactly like the Mika Blaze
rebuild: no generator script, no AI/downloaded mesh, no kitbashed kart. The editable masters are

| Master | Runtime GLB | Triangles | Notes |
| --- | --- | ---: | --- |
| `assets/blender/karts/riff-runner.blend` | `assets/processed/karts/riff-runner.glb` | 14,336 | one joined mesh, one opaque `Surface`, ground origin |
| `assets/blender/karts/riff-runner-wheel.blend` | `assets/processed/karts/riff-runner-wheel.glb` | 4,624 | hero wheel, pivot origin, spin axis X |

The kart master keeps ~170 named `VIS_*` parts (hull panels, lathes, text decals) grouped by assembly plus 11
`ANCHORS_*` empties; they are joined only on the evaluated export copy by the project exporter
(`tools/blender/anime_polish.export`, called through MCP — no export script was written). Reference
alignment used matched-scale side/front/rear overlays (silhouette outlines composited over the sheet) and
side-by-side EEVEE renders against the hero panel, then real Defold captures.

Parts are faceted hulls with a controlled 5–15 mm chamfer, revolved tyres/rims/speakers/exhausts, and thin
extruded decal slabs (`01`, `RIFF`, crown, equalizer, LEDs). The lettering was generated from the bundled
Lato Black Italic (OFL-1.1, already registered) and then extruded to mesh; no texture is used.

Measured (game metres, Y up / +Z front, ground at y = 0): body x ±0.73, y 0.06–1.10 (wing top), z −1.23…+1.34
(2.57 m long). With wheels the kart is 1.98 m wide. Wheels: tyre Ø 0.71 m, 0.44 m wide.

## Design read vs the reference sheet

- **Front** — wedge nose with the hex white hood panel and big `01`, red nose tip with crown, angular red
  front-wing plates over dark housings with white LED strips, red shoulder armour and tall red intake ears.
- **Side** — compact, planted: big wheels, black pod with the irregular red/orange equalizer, white `01` panel,
  red `RIFF` sill wedge, speaker disc with orange ring and a gold damper behind the seat, sloped red wing
  end plate with `RIFF`.
- **Rear** — hex tail badge with the red trapezoid light and an orange brake bar, twin exhaust bells with
  emissive orange rings, red hatch, diffuser arches and a bumper, red wing on a black pylon.
- **Wheels** — wide, chunky tyres with a central tread groove, flat sidewalls with `RIFF` lettering on both faces,
  an orange metal rim lip, a dished black wheel face, five chunky spokes and an orange hex nut. All four
  instances use one mesh; lettering reads correctly from outside on either side.
- **Cockpit** — bucket seat with red stripe and crown, angular octagonal steering wheel (red grips and
  LEDs, crown hub), dash cowl with steel panel and LED corners, pedals in the footwell.

## Surface contract

Colours and `COLOR_0` alpha follow the Surface contract. `.75` paint is **only** the red body panels so the
Garage paint recolours the body while the white decals/numerals (matte 1), the black structure and trim
(metal .5) and every light (emissive 0) stay fixed. Emissive: front LEDs, tail light, brake bar, rear pod
lamps, steering LEDs, speaker and exhaust rings.

## Driver fit (Mika Blaze)

The cockpit keeps the shared seat interface (seat point (0, 0.66, −0.12), grips (±0.168, 0.92, 0.33), footwell
wall 0.5 m ahead). Final tuning from live checks of every driving clip against the kart surface
(vertex-in-solid test of 218 Mika parts against every kart part, frames `drive_idle` 1/31, `drive_left` 19,
`drive_right` 19, `drive_accel` 10, `drive_brake` 10, `drive_hit` 9):

- seat cushion top 0.58 (trousers rest on it), seat-back top 0.93 and hoop top 0.94 so the ponytail clears
  them, bolsters start at x = ±0.24 outside her hips, cockpit floor top 0.115 so soles do not sink;
- steering wheel centre on the grip line (0, 0.918, 0.33), 28° recline, octagon half-width 0.17 so both hands
  sit on the red grips; the only intentional contacts left are glove/palm/forearm wrapping the bars
  (≤ 1.8 cm), thumbs on the spokes (≤ 1.4 cm) and a belt carabiner into the cushion (3.5 cm, hidden);
- head, ponytail, elbows and knees have no contact in any clip.

The steering wheel is static in the body mesh (the runtime has no steering-wheel node); Mika's hands follow
the octagon rim within the stated tolerance.

## Runtime integration

- `assets/presentation.json`: new `riff-runner-wheel` (category `wheels`); generated factory/model/go
  `wheels_riff_runner_wheel` and the race collections come from `./tools/assets data`.
- `game/content/racers.json`: Riff Runner wheels (±0.77, 0.355, ±0.78), `wheel_factory`
  `#wheels_riff_runner_wheel`, `wheel_radius` 0.355. Both fields are optional per kart; the other four karts keep
  the shared `kart-wheel`.
- `game/core/racers/view.lua`: a kart's own wheel factory and radius (visual spin rate = speed / radius).
- `tools/asset_import/presentation_assets.py`: validates the optional kart wheel factory/radius.
- `game/ui/showcase/metal.collection`: the Garage kart uses the hero wheel at the new anchors.
- `tests/racers_view.lua`, `tests/test_presentation.py`: hero wheel contract.

Kart collision is unchanged (the existing 0.85 m kinematic sphere). The visual nose reaches 1.34 m and the wing
−1.23 m, so on a head-on wall hit the body can overlap the wall by about 0.4–0.5 m, comparable to other karts;
change the collision only after human handling review.

## Validation (final state)

| Check | Result |
| --- | --- |
| `validate_anime_assets.py -- karts/riff-runner karts/riff-runner-wheel` (read-only master/runtime/round trip) | `ART_SOURCE_VERIFIED karts/riff-runner 14336 triangles` and `karts/riff-runner-wheel 4624 triangles`; master and runtime unchanged |
| GLB structure | each GLB: one node with identity transform, one primitive, one OPAQUE `Surface`, `COLOR_0` present, no textures/skins/animations; kart bounds x ±0.73, y 0.06–1.10, z −1.23…+1.343; wheel Ø 0.71 × 0.436 centred on its axis (X) |
| `./tools/validate` | `VALIDATION PASS` (266 Lua files, incl. the new hero-wheel assertions in `racers_view.lua`) and 133 Python tests OK |
| `./tools/defold build` | pass |
| `./tools/defold smoke --probe-timeout 900` | `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps` |
| `render_audit/capture.py` (grid, racing, front/rear/side close views) and `./tools/defold garage-shots` | captured; the kart, Mika and the hero wheels render correctly in the race and the Garage; Garage paint recolours only the red panels |
| Driver-fit sweep | see "Driver fit"; no head/ponytail/knee/elbow contact in any driving clip |

No input or controller code changed, so `input-smoke` was not required. Xvfb renders on the CPU; nothing here is GPU
performance evidence.

## Anchors

`ANCHORS_riff-runner` documents `DRIVER_SEAT`, `WHEEL_FL/FR/RL/RR`, `STEERING_GRIP` (runtime-used or
documentation) and the future-facing `FX_EXHAUST_L/R` (exhaust ring centres), `FX_DRIFT_L/R` (rear contact
patches) and `CAMERA_FOCUS`. They are not exported and no runtime consumes the FX anchors yet.

## Operational notes

- The live Blender 5.2 session crashed once during a `bpy.data.libraries.write` call made from MCP while the masters
  were being written (cause not isolated). The final masters were therefore written by stripping a working
  session down to the clean scene and using `save_as_mainfile(copy=True)`; the working file stays outside the repository.
- LOD0 is the only delivered level; no LOD is claimed and no runtime distance switching exists.
- The triangle count (14.3k kart body, 4.6k per wheel instance) is below the soft 20k–40k kart guidance; it is
  a guideline, not a minimum, and the extra budget remains available for later facet work.

## Known gaps

- Facet density is below the reference sheet in a few spots (rear pods, front housings are simpler than
  the concept's stacked plates).
- The steering wheel does not turn; a rotating wheel would need a second model component per kart.
- Fit and in-engine review were done with software rendering (Xvfb); no desktop GPU timing exists.
