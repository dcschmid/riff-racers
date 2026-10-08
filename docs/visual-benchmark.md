# Iron Chorus visual benchmark (2026-10-03)

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.
> Iron Chorus was rebuilt from scratch as V2 on 2026-10-07 (new layout, sections, routes and kit);
> track names, route ids, lap lengths and file lists below describe that earlier pass. See
> [worlds/iron-chorus.md](worlds/iron-chorus.md) for the current track.

The [2026-10-05 roster pass](roster-art-pass.md) supersedes the actor models and
the earlier unfinished-roster status below. It brings all five drivers/karts and
the trackside figures up to a coherent modular style, with violet Factory Paint.
This document retains the original benchmark audit and rendering background.

Art-direction takeover pass toward **Stylized 2.5D Anime Realism**. It establishes one
benchmark driver (Kira Volt), one benchmark kart (Riff Runner) and the opening
section of Iron Chorus (grid → finish arch → Wall of Sound) as the quality bar.
It is a benchmark, not a finished roster: the other four drivers and karts are
still the earlier procedural foundation and now visibly lag behind.

Physics, AI, race rules, track topology, collision and camera are unchanged.

## Visual audit (ranked by visual impact)

| # | Area | Finding before this pass |
| ---: | --- | --- |
| 1 | Lighting | One fixed directional light at near-uniform intensity everywhere; no local light, no grounding. Every surface sat at the same mid value, which reads as an editor viewport. |
| 2 | Characters | Box torso, cylinder limbs, sphere head and helmet-like hair; from the chase camera the player driver was a dark blob with no silhouette or color identity. |
| 3 | Color/value | Blue-grey barriers were the brightest large surface in every shot; orange appeared at full saturation on kerbs, caps, ramp and karts (exactly "grey + orange"). |
| 4 | HUD | Opaque black boxes, monospace debug font, a Groove panel covering the player's kart. |
| 5 | Kart | Toy box shell with orange caps on the wheels; no rear design, which is the side the camera sees. |
| 6 | Sky/horizon | Low-contrast purple-grey gradient; constant grey fog flattened distance; no depth layers. |
| 7 | Buildings | Single boxes with black window rectangles. |
| 8 | Landmarks | Equal brightness; the Main Stage was a box arrangement; no focal light. |
| 9 | Road/materials | Flat grey road, emissive (glowing) kerbs, luminous orange ramp slab, flat viewport-like shading. |
| 10 | Depth | Nothing between the circuit and the sky gradient except fog. |
| 11 | Composition | Workable, but no light hierarchy guided the eye. |
| 12 | Motion | Adequate (fans, smoke, sweeps, crowd, music reactions); the world's light did not react. |

### Top prototype-look causes

1. Uniform, ungrounded lighting (no practical light, no contact shadow).
2. Characters built from primitives instead of designed anatomy, hair and costume.
3. Value hierarchy inverted: trackside barriers brighter than the race; orange everywhere.
4. Developer-styled HUD over the action.
5. Kart rear and wheels with no design intent.

## Changes implemented

### Benchmark driver — Kira Volt (`tools/blender/benchmark_driver.py`)

Lead-guitar racer, ~1:5.5 seated anime proportion (smaller, less chibi head than before).
Tapered V-jaw head with forward chin and nose ridge; projected anime eyes (sclera,
cyan-gradient iris, pupil, two emissive catchlights, thick upper lash line with an
outer flick, lower lash, brows), blush and mouth as conforming decals. Layered
silver-lavender hair: crown mass, seven bangs, four face-framing locks, eight back
locks, a wind-swept high ponytail and an ahoge, with root→mid→cyan-tip gradients and
the new hair surface code. Navy satin racing jacket with column-aligned orange
shoulder panels, cream sleeve stripes, flared hem, elbow folds, high collar and a
cream lightning emblem on the back (readable from the chase camera). Cyan
headphones resting on the collar, gloves gripping the yoke, knees visible behind
the cowl. 8,932 triangles, 79 parts, one Surface material. Anchors unchanged.

### Benchmark kart — Riff Runner + shared wheel (`tools/blender/benchmark_kart.py`)

Sculpted shark-nose hull with graphite lower chassis band, side pods with intakes,
orange airbox, slim wheel arches with graphite lining bridging into the pods,
wishbone suspension and hub carriers, rear wing on swan-neck struts with an
emissive tail bar, twin flared exhaust cans with emissive boost lips, diffuser fins,
tail light, front wing, dash cowl, bucket seat, yoke. Decals: cream centre stripe,
"volt" roundel, headlight eyes. 7,446 triangles. The shared wheel (all karts) is a
radiused tyre with a gunmetal dished rim, chrome lip, five spokes and cream hub,
1,072 triangles. Seat, wheel, yoke anchors and collision unchanged.

### Material / shader changes (`game/render/lowpoly.{vp,fp,material}`)

* World-space lighting (new `mtx_world`); the two view-space varyings were removed.
* Hybrid response: soft-edged cel terminator (`smoothstep .30-.40`) blended 42% with
  continuous wrap lighting, violet-navy colored shadows, hemisphere fill.
* Surface codes in `COLOR_0` alpha (opaque, constant per face):
  **0 emissive · .25 hair · .5 metal · .625 skin · .75 satin/paint · 1 matte**.
  Paint: crisp anime highlight + broad sheen. Metal: darker diffuse + cool sky
  reflection gradient + tight highlight. Hair: directional band highlight. Skin:
  wider wrap with warm shadow. Matte (road, cloth, rubber) skips highlight work.
* Selective cool rim on non-matte surfaces; vertical-face ground occlusion.
* Six practical light pools (flat centre, soft anime edge) and five oriented kart
  contact shadows, computed per pixel from per-frame uniforms.
* Layered haze: denser near the ground, warm toward the three painted festival
  glow azimuths (mirrors `skybox.py`).
* Hue-preserving highlight shoulder (no per-channel clipping: orange stays orange).
* `racing.toon=0` keeps the legacy cheap path; `racing.surface_detail=0` removes
  pools/shadows/highlights.

### Lighting changes

`game/worlds/metal/lighting.lua` is the Iron Chorus color script: cool moon key,
violet shade, fill, haze colors and practical pools. Pools come from landmark rules
(track lights throw onto the road; furnaces, finish/Final Riff arches, Solo gates,
Wall of Sound) plus explicit Main Stage/WOS pools and boost pads.
`game/render/lighting.lua` ranks pools by distance ÷ priority each frame (focal
landmarks win from farther away), fades the last slot to avoid pops, makes stage and
WOS pools breathe with music section energy/beat and furnaces flicker.
Hierarchy: Main Stage > Wall of Sound > furnaces > arches > Solo > lamps.

### Environment changes

* Sky (`tools/render_audit/skybox.py`, 1024² faces): deep navy-violet zenith,
  smoky warm festival glows, sparse stage beams, noise smoke banks lit from below,
  far hazy ridge, mid-far industrial skyline (blocks, chimneys, tanks, cranes) with
  sparse amber windows and red aviation lights, faint stars.
* Barriers (`tools/blender/benchmark_environment.py`): graphite body, recessed dark
  panels, steel frame (metal code), warm-white/safety-orange cap rhythm, amber
  cat-eye reflectors. Envelope and collision unchanged.
* Circuit (`build.py`): darker ash field, charcoal asphalt, dimmer centre dashes,
  kerbs lit instead of emissive, burnt-charcoal ramp deck (amber edges and white
  chevrons carry the launch read).
* Service halls (`metal_props.service_hall`): setback upper block, roof monitors
  with selectively lit clerestories, framed bays, selective lit windows, loading
  door, catwalk, pipes, rooftop plant, banded stacks, aviation light.
* Main Stage: footlights, violet/amber LED wall with dark cells, lighting truss with
  par cans, curved PA wings and subs, crowd barrier.
* Wall of Sound geometry is untouched (approved silhouette, test-locked); it gets
  warm focal and cyan kick pools instead.

### HUD (`game/ui/hud/`, Lato fonts; see [hud.md](hud.md))

Large ordinal position, lap and rival strip (top-left), TIME / LAP / BEST (top-right),
speed (bottom-right), ten-segment equalizer Groove meter with the Amplify threshold mark
and fixed state colors (bottom-left), a guidance arrow above the kart, short callouts at
the top centre, start lights, a finish card. World accent only decorates; no large opaque
boxes (a soft navy scrim backs the corner clusters). Controls appear only on the
ready/pause screens or with F1. Fonts: Lato Black Italic/Bold, OFL-1.1, vendored unmodified
under `game/ui/fonts/` and registered (the validator now accepts OFL-1.1).

## Screenshot / game-view observations

Evidence: `build/evidence/art-benchmark/` (`baseline/` vs `final/`; `before-close/`
vs `final/showcase-*`). Engine chase camera, Xvfb, 1280×720.

* Grid: warm pool under the finish arch grounds the karts; contact shadows visible;
  Kira's silver hair and back emblem read at chase distance; barriers recede.
* Corners/backstage/final riff: amber pools now mark the road ahead; furnaces glow.
* Stage: LED wall and wash identify the Main Stage; ramp reads by edges/chevrons.
* Close views: kart paint has highlights and color blocking; the face reads as
  premium anime at portrait distance, the old drivers beside her look primitive.
* Remaining weaknesses: the other four drivers/karts; the WOS face itself has no
  new geometry; far halls are still simple; no real cast shadows; static faces.

## Performance impact

| Item | Before | After |
| --- | ---: | ---: |
| Kira Volt triangles | 2,904 | 8,932 |
| Riff Runner triangles | 1,300 | 7,446 |
| Shared wheel triangles (×20 on grid) | 396 | 1,072 |
| Roster incl. 20 wheels | 29,276 | 54,970 |
| Static circuit triangles | 151,084 | 164,240 (+8.7%) |
| Sky cubemap | 6×512² | 6×1024² (~24 MB GPU RGBA) |
| Draw calls / components / passes | — | unchanged (no new passes or models) |

Frame benchmark (`tools/render_audit/benchmark.py`, stationary grid, Xvfb llvmpipe,
2 threads, vsync off, host under load; JSON in `build/evidence/art-benchmark/perf/`):

| Run | FPS | Median ms | p95 ms |
| --- | ---: | ---: | ---: |
| Before (3 runs) | 6.54 / 7.61 / 8.42 | 158 / 153 / 153 | 180 / 163 / 170 |
| After, final shader (2 runs) | 4.14 / 4.00 | 240 / 242 | 266 / 326 |
| After, `racing.toon=0` (legacy path, earlier build) | 6.43 | 155 | 168 |

On the software rasterizer the new per-pixel shading costs ~45% FPS; the legacy
toggle restores baseline, so geometry/sky are not the cost. This host has an AMD
Phoenix3 iGPU that was **not** measured (it would open a window on the desktop):

```sh
./tools/defold build && .cache/defold/dmengine --config=racing.benchmark=1 \
  --config=display.vsync=0 build/default/game.projectc | grep RENDER_BENCHMARK
```

## Current production authority

The style rules from this pass have been superseded. Follow `docs/art-style.md`
and `docs/3d-asset-standard.md`; old geometry quotas do not constrain new assets.
The following tasks and measurements describe the historical pass.

## Safe tasks for Qwen

* Tune values in `game/worlds/metal/lighting.lua` (colors, radii ≤ 20, intensities
  ≤ 4, priorities) and capture before/after with `capture.py`.
* Adjust HUD spacing/colors in `game/ui/hud/layout.lua`, `tokens.lua` and the `w_*.lua`
  widget constants (nodes are built at runtime; keep the F1 debug overlay working).
* Re-run `benchmark_kart.py` / `benchmark_driver.py` after small palette edits.
* Recolor existing kit pieces through `benchmark_environment.py`-style recolors
  that keep dimensions; then full asset build, validate, smoke.
* Capture evidence, run the GPU benchmark command above, update docs.

## Tasks that should remain with Claude / Codex

* Upgrading the remaining four drivers and karts to this benchmark (design work).
* Shader/render changes, new surface codes, shadow or post-processing work,
  performance optimization for low-end GPUs.
* Wall of Sound geometry changes (approved silhouette and test-locked counts).
* New landmark compositions, crowd/stage animation systems, facial expressions.

## Historical reproduction

```sh
B=.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh
$B --background --factory-startup --python-exit-code 1 --python tools/blender/benchmark_kart.py
$B --background --factory-startup --python-exit-code 1 --python tools/blender/benchmark_driver.py
python3 tools/render_audit/skybox.py
BLENDER=$PWD/$B ./tools/assets build && ./tools/validate && ./tools/defold build
xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/render_audit/capture.py --label check --showcase 1,2
```

`benchmark_environment.py` remains a guarded scratch-candidate recipe. Disposable
pass backups and the pass-restoration utility were removed; use version control for
historical revisions and the current asset standard for authoring.
