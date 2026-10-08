# Iron Chorus world life and starter roster

> Historical implementation record from 2026-10-02. Measurements and evidence below
> describe that pass. Current art, export and capacity rules are in
> [art-style.md](art-style.md), [3d-asset-standard.md](3d-asset-standard.md) and
> [art-direction-migration.md](art-direction-migration.md); old ambient/geometry
> quotas and source-mutating export behavior are superseded.
> Iron Chorus was rebuilt from scratch as V2 on 2026-10-07 (new layout, sections, routes and kit);
> track names, route ids, lap lengths and file lists below describe that earlier pass. See
> [worlds/iron-chorus.md](worlds/iron-chorus.md) for the current track.

The existing circuit, checkpoints, Solo topology, AI and kart controller are preserved.
The Wall of Sound geometry is unchanged. This pass adds the night festival background,
ambient activity and separately configurable original drivers/karts.

## Areas implemented

- Start/Pit: mechanics, equipment and a small crowd behind the existing barriers.
- Wall of Sound: its existing supports, cases and surrounding speaker kit remain dominant.
- Furnace Run: seven separately mounted animated fan rotors, three rising low-poly smoke
  groups, three gated spark groups and workers. Furnace housings keep their existing size.
- Main Stage: two original waveform light panels, three sweeping light batons, crew and
  audience groups around the existing stage, roof and jump.
- Solo Route: six amber string marks above the existing waveform gate opening. The two
  gates, narrow raised route, ramp, boost/reward and merge retain their clearance.
- Final Riff/finish: existing arch, crowd, warning accents and section-driven concert lighting.
- Background: blue/charcoal procedural gradient with a warm low horizon, eight distant
  industrial concert rigs and existing service compounds/pipes. No sky texture or volumetrics.

## Authoritative content and runtime ownership

`assets/presentation.json` registers model/factory resources. `game/content/racers.json`
contains separate driver/kart dictionaries and the five default race entries.
`game/worlds/metal/life.json` places visual-only animated instances. Generated Lua,
model/GO/factory resources and `main.collection` come from
`tools/asset_import/presentation_assets.py` through `./tools/assets data` or full build.
Edit JSON rather than generated resources. Static scenery remains in track JSON and
requires a full asset rebuild after placement/geometry changes.

`game/core/racers/definitions.lua` resolves any of the 25 driver/kart combinations and
copies tuning once per session. Driver metadata never affects kart handling.
`runtime.lua` passes cached per-entry tuning/handling into the existing controller API;
weight only changes the split of existing kart-to-kart contact correction.
`game/core/racers/view.lua` attaches the seated driver and four shared wheel meshes to
an existing kinematic kart root. Front wheels steer, all wheels spin, driver lean is
visual and boost lips brighten. No new physical wheel/suspension simulation.

| Default driver | Default kart | Driver triangles | Body triangles |
| --- | --- | ---: | ---: |
| Kira Volt | Riff Runner | 404 | 496 |
| Jax Riot | Road Howler | 452 | 508 |
| Nova Pulse | Static Spark | 472 | 476 |
| Miles Groove | Groove Machine | 404 | 496 |
| Ella Rune | Ironclad | 464 | 584 |

Shared wheel: 220 triangles, four instances per kart. Total five-racer visual geometry:
9,156 triangles. Driver origins sit at the seat base; body origins are ground centre;
wheel origins are axle pivots. Kart root ride height remains 0.28 m; authored model
component and seat/wheel offsets compensate it. Wheel order: front-left, front-right,
rear-left, rear-right. Kart collision shape/radius and existing recovery remain unchanged.
Starter handling multipliers range 0.94–1.08; Kira's default retains baseline handling.

## Motion configuration

One `game/core/environment/life.lua` manages all placed ambient objects.
`motion.lua` supplies ROTATE, OSCILLATE, PULSE, BLINK, SCROLL and SWEEP samples.
Example JSON entry:

```json
{
  "id": "example_fan",
  "asset": "fan-rotor",
  "position": [10, 2.5, 20],
  "yaw": 0,
  "environment_animation": {"type": "rotate", "axis": "z", "speed": 0.7, "music_gain": 0.25}
}
```

Rotation speed is radians/second, other speeds cycles/second; amplitudes/distances
are metres, sweep amplitudes radians. `bpm_sync` uses the shared clock's beat phase.
`phase`, `min`, `max`, `duty`, `scale_amplitude`, `minimum_energy` and `music_gain`
configure optional effects. Rotate integrates speed to avoid jumps on section changes.
All motion pauses and restarts with the existing session. Factory prototypes have
models only; no script or collision per animated prop.

Shared presentation values drive Intro/Verse/Chorus/Solo/Final Chorus/Amplify.
Chorus raises stage panel intensity and crowd bounce; Solo retains its stronger route
lighting; Amplify temporarily increases selected concert effects. Sparks are gated above
0.65 section energy. Fan speed has a restrained section response. Stage sweeps are
opaque light batons, smoke uses opaque faceted silhouettes. No real spotlights,
transparent beam stacks, particle simulation or audio-stem synchronization were added.

## Assets and historical measurements

New original CC0 Blender sources and GLBs:

- `assets/blender/metal` → `assets/processed/metal`: ambient-worker, crowd-row-a/b,
  fan-rotor, stage-panel, light-sweep, smoke-plume, ambient-sparks, distant-rig, night-sky.
- `assets/blender/drivers` → `assets/processed/drivers`: kira-volt, jax-riot, nova-pulse,
  miles-groove, ella-rune.
- `assets/blender/karts` → `assets/processed/karts`: riff-runner, ironclad, static-spark,
  groove-machine, road-howler, kart-wheel.
- Furnace housing and Solo gate are restrained updates to existing sources; Wall of Sound
  and the other production-kit sources are reused.

Each GLB has one Surface material, one visual mesh/primitive, vertex palette COLOR_0,
no textures and metre Y-up/+Z-front coordinates. Geometry is closed/manifold, transforms
identity. Mounted panels, sky, smoke, sparks and rotors have documented pivots.
The runtime shares lowpoly and sky shader materials; no dynamic lights were added.

Counts at that pass: circuit 150,016 triangles / 13,135,728 bytes, 34 ambient model instances,
30 racer models, 18 pooled effects, one circuit model = 83 model components. Worst-case
full visual geometry including repeated ambient meshes and effects is approximately
174,324 triangles before culling. Engine model capacity was 128. There were 281 static
collision objects and five kart bodies; this pass adds no decorative physics bodies.
Draw calls and target-GPU frame time are not measured. The combined static circuit
still trades fine-grained culling for one mesh; profile before substantially expanding it.

## Evidence and limitations

All 21 new sources and two updated sources were saved, run through the project scene
validator/asset report, exported and checked for dimensions, material/color/orientation
contracts and round-trip triangle equality. Five view PNGs and JSON reports were generated for that pass; these disposable
source-directory outputs were removed. Current read-only review writes to
`build/evidence/art-quality/<category>/<asset>/`. The exporter now restricts selection to its temporary
scene and drops unused UV attributes, preventing cross-scene object leaks.

Final local checks on 2026-10-02:

- `./tools/validate`: 31 gameplay assertions, 27 polish assertions, motion/roster checks,
  25 interchangeable combinations and 18 Python tests pass; source checksums match.
- Defold 1.13.2 build and actual graphical smoke: all five drivers finish three validated
  laps in 62.05 simulated seconds, 30 boost events, 15 jumps and 15 landings.
- Actual-engine mounted fan transform changes verified (`WORLD_MOTION_PASS`).
- Actual Bullet Solo traversal: 3.0833 s, 22 Groove; paid Amplify activation and expiry pass.
- Keyboard start/acceleration/charged drift/release, pause/resume/recovery/restart pass.
- Semgrep: three repository rules on 164 files, zero findings.

Chase-camera grid/racing/furnace/stage/Solo/finale and Amplify PNGs are in
`build/evidence`. Detailed mesh counts are in `iron-chorus-life-report.json` there.
This is a software-rendered Linux validation, not a hardware frame-rate claim.
Human handling/balance, physical gamepads and other platforms still need playtesting.
Crowds use two five-person pose rows with whole-row bounce, workers simple oscillation;
there is no skeletal crowd animation or NPC logic. Audio remains the original looping
synthesized riff and approximate section clock. Character selection is intentionally absent.
No unknown-license assets were introduced; `assets/source` stays untouched.

## Safe continuation

Qwen/YOLO can adjust documented life JSON positions, phases and bounded amplitudes,
roster default combinations or small handling multipliers within 0.9–1.1, and improve
HUD text/layout. Preserve driver/kart separation. Use actual configured model capacity
with chunks, racers and effects reserved; do not reinstate ambient or triangle quotas.
Use existing kit assets; do not rerun guarded creation scripts over approved sources.
Run full assets build for static track edits, then validate/build/smoke and review chase
screenshots. Run polish-smoke for Solo/Remix edits and input-smoke for input changes.
Collision/route topology, controller/race invariants, rendering changes and batching
require stronger-model review and profiling evidence.
