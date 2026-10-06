# Kart and figure pass — 2026-10-05

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.

The five racers now share the refined seated anatomy, gloves, yoke anchors and
material vocabulary. Each has a distinct sculpted hairstyle, asymmetrical jacket
blocking and a large back graphic. The five existing kart archetypes use modular
open cockpits, compact side pods, split rear fairings, lower spoilers, stronger
five-spoke wheels and restrained equalizer vents. Riff Runner Factory Paint is
electric violet; Chorus Orange remains an unmistakable alternate paint.

| Racer | Hair / clothing signature | Default kart | Body triangles | Driver triangles |
| --- | --- | --- | ---: | ---: |
| Kira Volt | Silver lavender swept ponytail, navy / orange, lightning back | Riff Runner, violet | 6,620 | 8,932 |
| Jax Riot | Side-swept dark mohawk, burgundy bomber, cream slash | Road Howler, red wedge / low spine | 5,872 | 7,332 |
| Nova Pulse | Asymmetric purple bob, cyan headphones, pulse back | Static Spark, cyan / angular blades | 5,044 | 7,900 |
| Miles Groove | Dark waved quiff, teal jacket / gold panels | Groove Machine, ochre / broad low wing | 6,620 | 7,628 |
| Ella Rune | Copper side braid, navy / cream, geometric back | Ironclad, silver blue / burgundy armor | 5,044 | 7,728 |

The shared wheel is 1,072 triangles, radius 0.33 m and width 0.284 m. All five
assemblies together, including twenty wheels, total 90,160 triangles (previously
54,970). Riff Runner itself became lighter; most of the increase brings the other
four racers up to the established visual quality. Each exported actor remains
one mesh, one opaque `Surface` material and the existing model draw passes.

The service worker (624 triangles), crowd rows A/B (2,788 each) and baked crowd
silhouettes (2,276) also use cleaner tapered clothing, heads, hair and poses.
The static grandstand deliberately stays much simpler because it is instanced
throughout the track. No external art was added; original geometry is registered
under CC0 in `assets/licenses/registry.json`. `assets/source` stays immutable.

## Source and export workflow

Authoritative editable working files are the five files in
`assets/blender/drivers/`, the five bodies and `kart-wheel.blend` in
`assets/blender/karts/`, and the four figure `.blend` files listed above in
`assets/blender/metal/`. Their corresponding GLBs retain all existing paths in
`assets/processed/`. Full builds rebake the crowd into circuit chunks and refresh
geometry/source manifests, without editing track JSON or gameplay collision.

Changed source/export pairs (all names retain their existing paths):

| Blender source directory | Names (`.blend` → matching `.glb`) | Game export directory |
| --- | --- | --- |
| `assets/blender/drivers/` | `kira-volt`, `jax-riot`, `nova-pulse`, `miles-groove`, `ella-rune` | `assets/processed/drivers/` |
| `assets/blender/karts/` | `riff-runner`, `ironclad`, `static-spark`, `groove-machine`, `road-howler`, `kart-wheel` | `assets/processed/karts/` |
| `assets/blender/metal/` | `ambient-worker`, `crowd-row-a`, `crowd-row-b`, `crowd-silhouettes` | `assets/processed/metal/` |

Crowd-containing circuit chunks and their build manifests are rebaked for the
five existing tracks. No gameplay collider or track layout is replaced.

`tools/blender/racer_assets.py` remains the authoring entry API. It delegates to
the benchmark anatomy, shared form helpers and the modular hair/bodykit builders.
`racer_style.py` owns visual palettes and bodykit proportions; runtime wheel and
seat anchors come directly from `game/content/racers.json`. Approved geometry
revision 6 survives `anime_polish.py`; normal full builds export working files
instead of regenerating them. Explicit regeneration is an authoring operation:

```sh
B=.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh
$B --background --factory-startup --python-exit-code 1 --python tools/blender/refine_roster.py
$B --background --factory-startup --python-exit-code 1 --python tools/blender/validate_roster_assembly.py
# validate_anime_assets.py accepts category/name arguments; validates and normalizes working files.
BLENDER=$PWD/$B ./tools/assets build
./tools/validate
./tools/defold build
./tools/defold smoke
```

The asset builder generates audio bank metadata from the existing manifest.
Music DSP dependencies are imported only for audio processing/validation, so
Blender's embedded Python can rebuild visual content without SoundFile/SciPy.

## Garage and runtime contracts

`COLOR_0.a == .75` identifies the kart's main repaintable panels. Seat, grips,
chassis, cream nose stripe and contrasting trim use the existing matte/metal
codes, so equipping Chorus Orange preserves their separation. Drivers keep their
own satin/hair/skin responses because the paint uniform is applied to the kart
component. Chorus Cyan is a trail reward; existing drift/boost pools, trail
anchors, save IDs and unlock conditions are retained.

All 25 driver/kart pairings use the same seat and yoke. The assembly check tests
actual mesh intersections at front steering ±0.32 rad and driver lean ±0.065 rad,
and measures glove/grip proximity. Intentional seat nesting and mechanical
hub/suspension contact are excluded. The gameplay sphere, handling, camera,
factories, root offsets and roster/result IDs are unchanged.

Development captures can select any player assembly:

```sh
xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/render_audit/capture.py \
  --engine build/engines/debug/combined/x86_64-linux/dmengine \
  --label roster-nova --driver nova_pulse --kart static_spark --showcase 1,2
```

`racing.review_coop=1` is a development-only two-camera review fixture; use
`racing.difficulty=legendary_set` for the twelve-racer field. Shipping builds ignore
all review overrides. Existing visual driver lean and wheel steering/spin remain
in use. Skeletons, facial animation and production LODs are possible next steps;
this pass does not add systems whose cost would outweigh their visible benefit.

For the twelve-racer co-op camera review, use the normal difficulty-driven race
instead of the fixed five-racer smoke fixture:

```sh
xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/render_audit/capture.py \
  --engine build/engines/debug/combined/x86_64-linux/dmengine \
  --label roster-coop12 --views grid,racing \
  --config racing.smoke=0 --config racing.review_coop=1 \
  --config racing.difficulty=legendary_set --config racing.menu_probe=1 \
  --config racing.preferences=roster-coop12-review
```

The capture tool merges repeated configuration keys before invoking Defold
(which uses the first CLI occurrence), waits for movement in normal race views,
and accepts `--project-file` for isolated before/after archives.

## Verification evidence

Evidence lives under `build/evidence/roster-streetstyle/` (source checksums,
authoring/export reports, all 25 assembly checks, full build and validation logs,
GPU timings) and `build/evidence/art-benchmark/roster-*` (actual engine cameras).
Garage and co-op probes retain their standard evidence locations.

Completed checks include all fifteen Blender/GLB exports, all 25 seated
assemblies, material/triangle-budget tests, Garage at 720p and 1080p (fresh, mid,
full, including paint persistence), twelve-racer results, and the native co-op
journey through all five tracks. The GPU smoke completed three valid laps with
91 boosts, 14 jumps and 14 landings. The initial Xvfb software-rendered smoke
timed out while still progressing with no script/resource errors; the identical
hardware run passed on Radeon 780M Vulkan.

The final full Blender asset rebuild and `./tools/defold build` passed.
`./tools/validate` passed the Lua contracts and all 123 Python tests; the final
`git diff --check` was clean. SHA-256 comparison confirms the complete immutable
`assets/source` set is unchanged. Previously present user changes were preserved.
Pure mesh-name churn from unchanged GLBs was removed only after proving that
their binary buffers and all other GLB fields were identical.

### Performance measurements and limits

Radeon 780M Vulkan, Defold 1.13.2 debug, 1280×720 HIGH, vsync disabled, twelve
racers. The isolated baseline archive uses the same game code and the previous
actor/crowd exports. Each row summarizes three alternating before/after runs,
with three seconds warmup and twelve seconds sampling. Values below are medians
of the three per-run statistics, in milliseconds.

| Fixture | Median before | Median after | p95 before | p95 after |
| --- | ---: | ---: | ---: | ---: |
| Moving solo, one camera | 9.18 | 11.00 | 22.78 | 32.34 |
| Moving co-op, two cameras | 12.79 | 12.20 | 35.55 | 30.39 |
| Fixed grid solo, one camera | 10.13 | 10.77 | 42.94 | 30.02 |
| Fixed grid co-op, two cameras | 21.19 | 20.87 | 40.78 | 42.25 |

The moving co-op samples recorded 69.0–69.9 FPS after the pass. This is evidence
from this machine, not a minimum-FPS promise. Other GPU/CPU workloads were active:
the fixed-grid co-op baseline alone ranged from 43.2 to 150.0 FPS. Consequently
the moving solo increase cannot reliably be attributed to these assets, and a
strict ten-percent regression gate is **not established** by these measurements.
The fixed-grid diagnostic stayed within that target for median and p95 in both
modes, but its variance also prevents a precise asset-cost claim. Measure on a
quiet machine for a release-level performance decision.

`racing.benchmark_static=1` freezes the development benchmark at the settled
countdown grid to remove differences in race progress. It is a rendering
diagnostic; normal gameplay and moving benchmarks retain their existing behavior.
One initial static co-op invocation timed out without a script/resource error;
the diagnostic reproduction and all six subsequent paired co-op runs completed.
The initial failure log is retained alongside the successful measurements.

The geometry tradeoff is 90,160 versus 54,970 triangles across five complete
assemblies. Per-source budgets remain below 10,000 per driver, 8,000 per body and
1,200 per wheel; each racer still uses six model components. No material slots,
draw passes, skeletal updates, texture sampling or production lighting systems
were added. Trackside figures became lighter. See `performance/comparison.json`
and `performance/static-comparison-*.json` in the evidence directory for raw-run
labels and exclusions.

Review engine race views before accepting a model based on a Blender or Garage
side view. The next useful art options are expression detail in the existing
heads, extra modular hair/outfit sets and distant-racer geometry reduction; rigs
or additional archetypes should be justified by a visible gameplay benefit.
