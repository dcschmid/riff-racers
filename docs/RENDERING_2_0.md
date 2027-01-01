# Riff Racers Rendering 2.0

Rendering 2.0 is the reusable visual and technical foundation on top of the existing Defold 1.13.2 game: better lighting, materials,
depth, atmosphere and landmarks, controlled effects, an automatic graphics quality system and a fullscreen first start. It is **not**
a rewrite, not photorealism, and it changes no gameplay: physics, AI, collision, race timing and handling never read any quality value.

Art authority stays [art-style.md](art-style.md) (Premium Stylized Low-Poly Anime Racing). Upgraded so far: **Iron Chorus** and
**Razorline Riot**. The other three Metal tracks only inherit the global technology (neutral look, see "Migrating a track").

## Architecture

```
game.project  display.fullscreen=1, samples=0
racing.render_script (init / update / on_message)
 ├─ quality.lua            central state: setting (AUTO / tier), dynamic resolution, scale override, AUTO pressure
 │   ├─ quality_presets.lua   every number of every tier (the only place), + the AUTO pressure steps
 │   └─ auto_quality.lua      frame-time controller with hysteresis (pure Lua, unit tested)
 ├─ look.lua               per-track art direction (post chain + world shading), read from world.environment.look
 ├─ shadow.lua             sun shadow map pass (orthographic, texel snapped, static casters)
 ├─ world_pass.lua         sky, opaque world, particles (additive / alpha), debug draw
 └─ pipeline.lua           scene render target (RGBA16F + MSAA) → bloom chain → final composite
HUD / GUI / text are drawn last, straight to the window at native resolution.
```

Frame order: `auto_step` → shadow pass (depth only, skipped frames reuse the map) → world into the **scene render target** at the
internal resolution → bright pass + separable blur at 1/8–1/2 resolution → **final composite** to the window (upscale, FXAA, sharpen,
bloom add, exposure, hue-preserving shoulder, saturation, contrast, split toning, vignette, dither) → GUI and text at window size.

### Render targets
| Target | Format | Size | Notes |
|---|---|---|---|
| `riff_scene` | RGBA16F (RGBA8 on LOW / PERFORMANCE or when the driver lacks it) + depth, `sample_count` 1 / 2 / 4 per tier | window size | allocated **once** per window size / format / sample count. Dynamic resolution only changes the viewport inside it, so a scale or quality change never reallocates. Falls back to direct rendering if it exceeds adapter limits. |
| `riff_bloom_a/b` | same colour format | 1/8, 1/4 or 1/2 of the scene viewport | recreated when the bloom level or the scene target changes. On Vulkan with an unused, readable depth buffer: without it every glow flickers on NVIDIA ([why](engineering/defold-1.14.2/render-pipeline.md#glow-flickered-on-nvidia-with-vulkan)) |
| shadow map | RGBA8 (transient) + depth texture | 1024–4096² | **needs a colour buffer: a depth-only target crashes RADV (Vulkan) in Defold 1.13.2** |

The alpha channel of the scene target is the **bloom mask**: the world shaders write `emissive * bloom_fade` there (faded with the haze
distance), particles add into it. Only emissive surfaces and HDR excess (> 1.0) bloom; ordinary lit surfaces do not, so bloom never
turns the image soft.

HDR source textures (`.hdr`, new in Defold 1.14.2) are not used: tested and measured, see [hdr-lighting.md](engineering/defold-1.14.2/hdr-lighting.md).

### Windows, scaling, HUD
`pipeline.prepare` receives the window size every frame; a resize or a fullscreen switch reallocates exactly once. The HUD is
never part of the scene target and gets no bloom, grading or upscaling (checked with the F1 panel and the settings HUD probe).
Co-op split screen uses two views of the same scene target and two shadow maps.

## Quality system

One source of truth: `game/render/quality_presets.lua`. Read it with `quality.current()`. Tiers:

| | PERFORMANCE | LOW | MEDIUM | HIGH | ULTRA |
|---|---|---|---|---|---|
| render scale (dynamic min) | .70 (.60) | .80 (.68) | .90 (.75) | 1.0 (.85) | 1.0 (.90) |
| shadows | contact only | map 1024, 30 m, every 3rd frame | 2048, 50 m, every 3rd | 2048, 80 m, every 2nd | 3072, 120 m, every 2nd |
| practical light pools | 2 | 3 | 4 | 6 | 6 |
| bloom (resolution of the chain) | off | 1/8 | 1/4 | 1/4, wider | 1/2, wider |
| scene format / MSAA / FXAA | RGBA8 / 1 / off | RGBA8 / 1 / lite | RGBA16F / 1 / full | RGBA16F / 2 / lite | RGBA16F / 4 / off |
| haze / reflections | distance haze / off | distance haze / off | + sun scatter / road sheen | + sun scatter / road sheen | 1.6x scatter / + sky reflection |
| crowd density / animation Hz | 35 % / 8 | 50 % / 12 | 70 % / 20 | 100 % / 30 | 100 % / 60 |
| flames, smoke, sparks | .5 / .3 / .35 | .7 / .45 / .5 | .85 / .65 / .7 | 1 / 1 / 1 | 1.25 |
| scenery distance | .6 | .75 | .9 | 1 | 1.25 |

Settings (`graphics.*`, `game/core/preferences/schema.lua`): `quality` (AUTO, PERFORMANCE … ULTRA), `display_mode`, `dynamic_resolution`
(AUTO / OFF), `render_scale` (PRESET or 50 … 100), `vsync`, `frame_limit`, `renderer` ([graphics-backends.md](graphics-backends.md)), and the hidden `auto_level`. Old profiles load with safe
defaults (retired `bloom`, `particles`, `surface_detail`, `color_grade` are dropped). The options are in the existing Graphics category.

Development switches (debug engine only): `racing.graphics_quality`, `racing.dynamic_resolution`, `racing.render_scale`,
`racing.quality_override=msaa=1,bloom=0` (any tier key), `racing.r2_disable=shadow`, `racing.vsync`, `racing.frame_limit`,
`racing.post_processing=0` (legacy direct path).

## AUTO quality

AUTO starts on MEDIUM (never picks ULTRA itself), measures **real frame times while racing** (menus, countdown, pause and loading
hitches > 250 ms are ignored), and moves a *pressure* level; it never swaps the preset's material systems.

* **Reacts** only when the last 3 s **and** the last 1.5 s are both slow (≥ 20 % of frames over 1.25× budget, or average over 1.25× budget) on three evaluations in a row.
* **Order of shedding** (`quality_presets.pressure`): render scale in 5 % steps down to the tier minimum → distant particles → shadow distance → light budget → crowd update rate → distant scenery. Each step is cumulative; only then, after 10 s more of trouble, the base tier drops one level.
* **Recovers** ten times slower: one step after 12 s without a single slow frame, then the next after another 12 s.
* **Hysteresis**: a recovery that had to be undone within 12 s is blocked for 90 s, 225 s, 560 s, … (back-off ×2.5, max 900 s); a tier raise needs 45 s of flawless frames and has the same back-off.
* A level held for **90 s of racing** is saved (`graphics.auto_level`, hidden) so the next launch starts there; automated runs (captures, smoke, benchmarks) never write it, so a short run under load cannot change a profile. Target: 60 FPS (budget 16.67 ms); a lower frame cap lowers the target.
* Tested in `tests/graphics_quality.lua` with synthetic frame sequences: hitches, bursts, V-Sync quantised GPUs of five cost levels (≤ 12 changes and ≤ 8 reversals in 15 minutes), a hopeless device, warm-up and frame-cap targets.

Hardware names are not used. `diagnostics` only records capability evidence.

## Fullscreen and display mode

Defold 1.13.2 has **no Lua call to switch fullscreen at run time** (the window API only moves and resizes). `game.project` therefore
starts desktop builds fullscreen (borderless, Defold >= 1.13.1), which makes the **first launch fullscreen with no restart**. The saved
`graphics.display_mode` is the source of truth: if it is `WINDOWED`, `core/preferences/display.lua` sends the documented `reboot` system
message **once** with `--config=display.fullscreen=0` plus a loop guard (`racing.display_applied=1`). `reboot` starts the engine with
*only* the six arguments it is given, so the guard, the graphics adapter, the launcher session, the status file, the save profile name and
the development project file are repeated in priority order. Changing the option in Settings asks once ("RESTART NOW / LATER"); LATER
applies on the next launch. HTML5 is never touched (browsers need a user gesture). Probes and captures run windowed through
`engine_args.track_config()`. Known cost: a player who saved Windowed sees the window open fullscreen for a moment before the restart.

**Really covering the screen (Linux / X11).** Defold's borderless fullscreen takes the size of the monitor's *video mode*. On desktops that scale
through RandR (Cinnamon / Mint fractional scaling: mode 1920x1200, desktop area 3072x1920) that is only the top-left part of the screen. At start-up
`display.fit_fullscreen()` reads `xrandr --current` (`io.popen`, best effort, Linux with `DISPLAY` only), finds the output whose current mode has the
window's size and, if its logical area is larger, calls `window.set_size / set_position` to cover exactly that monitor (other monitors stay untouched).
Because the raster the display really shows is smaller than the window, the **preset 3D resolution is capped to the mode size** (`quality.set_render_cap`,
here 0.625): HUD and menus are drawn at the full window size, 3D at the mode size. An explicit Render Scale ignores the cap. If `xrandr` is missing
or nothing matches, the engine's window is left as it is. Development switch: `racing.display_fit=0`.

Evidence: `tests/display_mode.lua` (21 assertions: first launch, old profile, saved windowed, no second restart, platform gate, argument forwarding,
xrandr parsing of the owner's real output, fit target, cap) and `tests/look.lua` (37 assertions: both track looks resolve to complete shader vectors); end-to-end in the real engine (first launch fullscreen with no restart; choosing Windowed
restarts once; the next launch applies it once); on the owner's 3072x1920 desktop the first-launch window measured 3072x1920 at 0,0.

## Lighting

* **Key / fill / haze** come from the track's `environment.lighting` (unchanged) and now also from `environment.look`: hemisphere sky
  light from above and bounce from below, rim light colour, sun scatter in the haze, road reflections of the nearest practical lights.
* **Practical light pools** (≤ 6, ranked each frame, fade in and out) are still shader-only accents on the track surface; the quality
  light budget lowers how many are evaluated. No dynamic light is attached to every lamp, no light per particle.
* **Fire** = flame models (emissive) + particle embers and smoke above them (`core/environment/fx.lua`, range- and density-limited) +
  flickering light pool. Flames are thinned by distance and `fire` density in `core/environment/life.lua`.
* Native Defold light components stay opt-in (`racing.native_lights=0`, see the 1.13.2 audit); they are not needed for this look.

## Shadows

A single **sun shadow map** per world view (orthographic, follows the camera focus, texel snapped against shimmer, normal-offset and
slope-scaled bias, 1/4/9 taps by tier, strength per track). Casters are the opaque world (tag `shadow`); karts and drivers keep the
analytic oriented contact shadows. Static casters allow `shadow_rate`: the map is redrawn every 2–3 frames on LOW … HIGH.
Cost measured on the real GPU (see "Measured results"): the pass is the single most expensive feature, which is why it is tiered.

## Materials

The existing one-material vertex-colour contract is kept (`Surface` / COLOR_0, alpha = surface code). Rendering 2.0 adds stylized
response without textures: **metal** reflects a sky/ground gradient (`sky_reflect`), **asphalt** is recognised by colour on up-facing
matte faces (`road_color`, tolerance) and gets large-scale tone drift, fine grain that fades with distance, a tint (`road_tone`), a
stylized wet sheen and reflections of nearby light pools; **flat ground** gets broad tone variation; **concrete / cloth / rubber** stay
diffuse. **Painted zones** (`look.zones`, at most four) work inside an oriented box: style 1 paints a rosewood **fretboard** with nickel-gold frets at true
12-TET spacing, pearl inlays and six strings (the Iron Chorus Guitar Bridge neck, geometry untouched), style 2 a steel grating, style 3 an
**interior** (everything inside gets darker and warmer: the Iron Chorus Backstage hall). **Shortcut surface** (`cut_color`, `cut_tolerance`,
`cut_style`, `cut_glow`): the shader recognises the shortcut asphalt by its colour on up-facing faces and draws diamond plate (style 1,
Iron Chorus corridors) or open grating with the furnace glow shining through (style 2, available, unused: the Catwalk Cut deck keeps its
authored colours); beyond 85 m it falls back to the plain colour so nothing shimmers. Emissives are the surfaces with code 0 (+ `emissive_gain` in the HDR target) — logos, arrows, warning
strips, stage LED, neon, windows. Kart and driver materials are unchanged and only react to the new light (rim, hemisphere).

## Post-processing

Bloom (emissive-only, tiered resolution), exposure and a hue-preserving highlight shoulder with slight white burn, saturation,
contrast, split toning (shadow tint, highlight tint), vignette (≤ .22), dither, FXAA lite / full on low tiers where MSAA is off,
sharpening when upscaling. No motion blur, chromatic aberration, lens distortion or depth of field. The HUD is excluded.

## Particles and crowd

`assets/processed/fx/*.png` (procedural, `tools/render_audit/fx_sprites.py`) → `game/content/fx` atlas, three hand-authored particle
effects (`embers`, `smoke`, `sparks`) with two crossed emitters (3D particles are not camera-facing). Additive particles write the HDR
scene and the bloom mask; smoke is alpha blended. Density scales with `fire` / `smoke` / `sparks`; sources outside
`110 m × prop_distance` of the player are stopped. Crowd life entries are thinned (`crowd`), culled beyond `280 m × prop_distance`
and animated at `crowd_rate` Hz. Gameplay machines (presses, gate lamps, fans) are never touched.

**Particle authoring rules** (found the hard way on Thunderforge, 2026-10-11): every emitter needs `PARTICLE_KEY_SCALE`, `PARTICLE_KEY_RED`, `PARTICLE_KEY_GREEN`, `PARTICLE_KEY_BLUE` and `PARTICLE_KEY_ALPHA`
curves. A missing curve is not "1": a missing scale draws nothing, missing colour curves give a black vertex colour (additive black is invisible). Defold emits a box emitter along its local +Y; with
`PARTICLE_ORIENTATION_MOVEMENT_DIRECTION` an emitter pointing exactly along the world's vertical axis leaves the sprite orientation undefined (nothing is drawn), so the rain emitter is tilted 8 degrees.

**Weather**: a track may declare `environment.weather={rain=1.0}`. `fx.lua` then keeps up to four copies of the box emitter `rain` (`game/content/fx/rain.particlefx`, yawed 0/45/90/135 degrees because particles are flat) 24 m above the
focus kart; the drops stay in the world. The quality key `rain` is the share of the copies that run (PERFORMANCE 0, LOW .34, MEDIUM .67, HIGH 1, ULTRA 1.34 = four). `deco` (rotating gears, fans, manipulator arms) and `storm`
(distant lightning bolts, `tf-bolt-*`) thin the matching life classes in `life.lua`. Visual only.

## LOD, culling, instancing

Defold frustum culling applies to every model (`render.draw` default). Scenery is already merged into 15–20 chunk models per track
(draw calls ≈ 130 in the measured start view); **LOD and instancing were not added**: the cost sits in fill rate and the shadow pass, not
in draw submission (profiler: `VulkanDrawElements` 6.7 ms of 8.2 ms for ~110 draws at 1080p). Distant detail is reduced through the
scenery distance and crowd/fire thinning above.

## Tracks

* **Iron Chorus** — bright outdoor festival: warm sun, blue sky, strong sun shadows, `emissive_gain` 2.0, warm bloom. New hero asset
  `main-stage-titan.glb` (Main Stage with an 85 m tall horned **Skull Titan** (82 m across the horns), glowing eyes, spiked crown, red-banded horns; the old
  small skull was cut out of the approved model, the stage itself is untouched). Guitar Bridge neck = fretboard zone. Look in
  `iron_chorus_overlay.lua`.
* **Razorline Riot** — thrash / punk industrial night: darker exposure, higher contrast, red-orange bloom, violet shadows, red rim light,
  stronger road sheen under the neon, vignette. Look in `razorline_riot/overlay.lua`. No new geometry.

### Landmark pass (2026-10-11)

Two silhouettes were added where the first pass left the brief's "hero landmark" unanswered. Both were checked against the **chase camera**, which sees only
about 12 degrees above the horizon and 300 m ahead (`game/main/chase.camera`, `far_z` 300): a landmark is fully visible only if its height is below roughly
0.2 x its distance, so a hero asset is sized for the moment it first appears, not for the moment the camera is beside it.

* **Iron Chorus, Guitar Bridge: `guitar-monolith.glb`** (1,792 triangles, scaled 1.5 in the track: 71 m). An upright red electric guitar on a stage plinth
  (cream-bound double-cutaway body with a lightning bolt, two pickups with glowing pole pieces, four chrome knobs with lit pointers, 17-fret neck with pearl inlays,
  six strings, headstock with a small skull plate and six tuning pegs, leaning 6 degrees), with four flame towers at the plinth corners. It stands in the infield beside
  the S-bend after the headstock (`MONOLITH_AFTER` 9 nodes past `headstock`, 14 m from the barrier line) and faces the neck. From the loading ramp (about 230 m)
  the whole guitar rises over the neck pylons; on the neck its body and the lower neck stay in frame. Before this pass the guitar was only visible
  from above (the deck itself is the guitar), so nothing told a driver on the road that this is the guitar bridge. Placed by `guitar_monolith()` in
  `iron_chorus_dress.py`; the two speaker towers that stood there are gone, nothing else moved.
* **Razorline Riot, Blade Line: `riot-citadel.glb`** (5,880 triangles, scaled .5: 61 m wide, 59 m tall). A gothic-industrial fortress: stepped bastion with a glowing
  gate, a keep and two spired towers with lit windows, a bone skull with red eyes between two razor blades, two crane jibs and two smokestacks that burn at the top
  (animated flame and embers). It stands in the infield 260 m from the start grid, a little left of the straight's axis, and faces down the straight: the
  Blade Line now has a destination. Its scale is the compromise above: at .5 the skull (34 to 48 m) is still inside the frame at the grid, at 1.0 only the towers were.
  Placed by `riot_citadel()` in `razorline_dress.py` before every filler rule, with a 36 m claim; no other prop was displaced.

Both assets use the one `Surface` material, COLOR_0 only, emissive parts avoid the shader's amber accent code. They were modelled interactively through the
Blender MCP (no `.blend` master was written, see the kit README) and exported with `use_active_scene` (the live session also holds unrelated work).
Evidence: `docs/rendering-2-0/iron-*-guitar-*.jpg`, `riot-*-citadel-*.jpg`.

Not done in this pass, on purpose: Speaker Jump, Backstage and Amp Canyon already read at race speed (towers, fire, ramps and arrows; the BACKSTAGE hall sign; amp walls
as architecture), so no new geometry was added there. Razorline's other sections keep their kit.

## Migrating a track

1. Add `environment.look={…}` to the track overlay (copy the Iron Chorus table, change numbers; every key is optional and neutral by default — see `game/render/look.lua`).
2. Set `road_color` to the track's `palette.asphalt` so the road is recognised; tune `road_sheen`, `hemi`, `sky_light`.
3. Tune `bloom_intensity/threshold` and `emissive_gain` against the track's emissive palette; keep `vignette` ≤ .25.
4. Optional painted zones, new landmark GLBs through the Blender MCP workflow (masters in `assets/blender/metal`).
5. Capture with `tools/render_audit/capture.py --real --node name=NODE:SPEED:LANE:DELAY --track <id>`, review at HIGH, then run the tier matrix and a smoke.

Track 3 (Cathedral Circuit, `cathedral_of_ash`) was rebuilt on this renderer on 2026-10-11 with its own `look` (moonlit stone road, torch pools, stained-glass bloom;
see `docs/worlds/cathedral-of-ash.md` and `docs/handover-track-3.md`). Track 4 (Thunderforge, `machine_reign`) was rebuilt the same day with a storm look (wet anthracite road, orange forge pools, rain, lightning; see `docs/worlds/machine-reign.md` and `docs/handover-track-4.md`). Track 5 (Frostfire Run, rebuilt 2026-10-12) has a dusk look of its own: a cold violet-blue twilight with an aurora and the glow of the volcanoes, a lit slate road with an icy sheen, a blue hemisphere from above and ember-orange from below, bloom that picks up cyan ice and orange fire alike (`game/worlds/metal/frostfire_run/overlay.lua`, `docs/worlds/frostfire-run.md`, `docs/handover-track-5.md`). It adds **snow** as the second precipitation (`environment.weather = {snow = 1.0}`; `game/core/environment/fx.lua` generalises the rain emitters, the quality tier decides how many run, PERFORMANCE has none) and the `frostfire-dual` sky (blue aurora to the north-west, fire glow to the south-east).

## Measured results

Real GPU: AMD Radeon 780M iGPU (RADV, Vulkan 1.4), Linux X11, V-Sync off, frame cap off, a race with 8 karts, 12 s, start of the track, debug engine
(release builds are faster). Baseline = commit `00479aa` (the original renderer). Run-to-run noise on this laptop is about +-10 %: read the table as
an order of magnitude, not as a benchmark. `tools/render_audit/tier_matrix.py` reproduces every row.

1080p, internal scale of the tier:

| Tier | Iron Chorus FPS (median ms) | Razorline Riot FPS (median ms) |
|---|---:|---:|
| original renderer, HIGH | 155 (6.2) | 162 (5.8) |
| PERFORMANCE | 143 (6.4) | 133 (7.2) |
| LOW | 103 (9.8) | 95 (10.4) |
| MEDIUM | 87 (11.5) | 94 (10.6) |
| HIGH | 73 (13.8) | 78 (12.3) |
| ULTRA | 65 (15.4) | 83 (11.9, noisy) |

The original renderer was CPU-bound at about 6 ms; the new pipeline is GPU-bound on this iGPU. Cost drivers measured by switching one feature off at
HIGH (Razorline, 1080p): 4x MSAA on the RGBA16F target about 10 FPS (hence 2x + FXAA lite on HIGH, 4x only on ULTRA), the sun shadow pass about 30 FPS
before `shadow_rate` (about 2 FPS after), bloom and the stylized road shading a few FPS each. Features that look expensive but are not: embers,
smoke, fire thinning.

On the owner's real desktop (fullscreen, 3072x1920 area, 3D capped to the 1920x1200 mode): AUTO started at MEDIUM and ran 95 FPS (1728x1080 3D),
HIGH 80 FPS (1920x1200 3D). AUTO soak at 3072x1776 with V-Sync on, 147 s: 58.6 FPS average, median 16.8 ms, p95 20.8 ms, **3 changes** (MEDIUM -> HIGH
after 45 s, one pressure step, one restore), no oscillation. A deliberately overloaded run (ULTRA, dynamic resolution AUTO, 3072x1776, Razorline, 117 s)
moved 0 -> 1 -> 2 steps down to the tier's minimum scale and stayed there (48 FPS: ULTRA is a fixed choice and never lowers its own tier).

## Performance rules

* Never add a per-pixel loop over scene lights or a second full-scene pass without a tier switch.
* New post effects belong in `post.fp` behind `look` constants; effects that exceed a 60 FPS budget on MEDIUM get a tier gate.
* Quality values only through `quality.current()`; nothing outside `quality_presets.lua` defines a number of a tier.
* Gameplay modules must not require `game.render.*` (the only reverse dependency is the render script reading the session).
* Particle and crowd density is a stable per-source rank, so changing density never reshuffles the scene.

## Not implemented (and why)

| Technique | Reason |
|---|---|
| Screen-space reflections, real planar reflections | cost far above the benefit for a stylized asphalt; the sheen + light-pool reflections cover the look |
| Cascaded shadow maps | one map with a camera-following range covers the chase camera; CSM adds a pass per cascade |
| Real dynamic point/spot lights per lamp, native Defold light components | the shader light pools are cheaper and already authored; native lights stay opt-in |
| Volumetric fog, light shafts as geometry | `atmosphere` 3 uses a cheap sun-scatter term in the haze; true volumes are a fill-rate sink |
| Instancing / LOD chains | draw calls are not the bottleneck (see above) |
| GPU brand → preset rules | forbidden by the brief; AUTO measures frame times |
| Runtime fullscreen toggle without restart | Defold 1.13.2 has no such API; a documented one-shot `reboot` is used |
