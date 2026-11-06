# Dynamic Weather 3.0

## Visibility correction after visual feedback (2026-11-06)

The first visual acceptance was too lenient: starting fog at 100 m and reaching
its nominal density at 300–480 m made even Dense Fog resemble light distant haze.
Fog now starts inside the visible race scene. Dense Fog uses an 18–100 m gradient;
Morning Mist 24–170 m, rain mist 24–165 m and snow fog 20–150 m. Light Haze keeps
a gentler 60–300 m gradient. Scenario probabilities, wind, surfaces and gameplay
are unchanged.

The sky cubemap's distant landscape now receives broad atmospheric extinction;
dense fog also veils the upper sky, while light haze retains sunny colour.
Emissive objects retain more contrast nearby, but distant luminous scenery now
recedes into the fog. Local bank extinction is 0.16/m instead of 0.055/m.
Real, matched-camera before/after captures are under the Downloads evidence
folder's `Sichtbarkeitskorrektur/` directory.

## Architecture before implementation

The clean starting tree is extended in place. `app/race_options.lua` feeds one
`core/weather/manager.lua` per session. `profile.lua` resolves the editable
`content/foundation/weather.json`; `timeline.lua` chooses precipitation with
SplitMix64 streams 1/2 and optional thaw with stream 3. `ladder.lua` smoothly
interpolates clouds, precipitation and legacy haze. `surface.lua` independently
accumulates/dries wetness, snow, packed snow and slush. Shared gameplay values
feed all twelve controllers and the existing AI response. No fog grip term is
needed.

`main/runtime.lua` steps weather at 60 Hz only while racing and unpaused. The
existing precipitation timeline uses monotone leader distance. The new atmosphere
uses elapsed simulation seconds, shared by all entrants, scaled by configured lap
count and calibrated lap duration. It never reads an individual kart's position.

Rendering 2.0 draws a sky, opaque world/characters, depth-tested transparent
particles and GPU precipitation/spray, then post processing and native-resolution
HUD. `weather_look.lua` supplies reused per-view constant buffers. Both world and
hero shaders already have world position and camera position, practical light
pools, authored distance haze and wet-road shading. Marks are sampled into the
road material. Rain/snow are static quad clouds animated in vertex shaders;
native ParticleFX serve scenery fire/smoke. The chase camera is perspective,
metres, Y-up; Solo and co-op use independent camera constants.

## Implementation contract

Extend the manager with one atmosphere record and a stream-4 plan. Preserve all
precipitation weights/streams/keyframes and all surface/gameplay APIs. Author
family-specific atmosphere weights, palette and safe local zones per track in
weather JSON. Add shared radial-distance/height/soft-ellipsoid shader helpers;
no fullscreen pass, new dependency, asset source edit or track geometry change.
Use the same atmosphere uniforms for models and transparent effects, outside HUD.
Quality controls presentation only. Extend existing debug presets and validation.

## Library decision (2026-11-06)

Both [Illumination](https://github.com/astrochili/defold-illumination) and
[Light and Shadows](https://github.com/Dragosha/defold-light-and-shadows) use MIT.
Inspected upstream README, license, shader tree and commit metadata. Illumination
master `7bf05fcbf150` was last committed 2025-02-02; its linear/radial fog has
min/max distance, colour and level but its materials require a lighting-data
texture and replacement lighting bindings. Light and Shadows main `caf35d2fc017`
was last committed 2026-08-26; it has model/particle fog and view-space min/max,
but integrating the whole package requires its constants, shadow resources and
render integration. Neither inspection establishes a tested 1.14.0 compatibility
guarantee. Neither is installed. The existing project shaders already own the
required positions and lighting; an original small shader helper preserves
wet-road/snow shading and avoids replacing the lighting pipeline. No upstream
code or assets are copied. The upstream shader inspection also confirms that
Illumination chooses between view-Z and radial distance in `model.fp` and reads
fog settings from its lighting-data texture; Dragosha's `materials/fog_fun.glsl`
uses a clamped min/max distance blend. These concepts fit the existing shader
inputs without adopting either library's material system.

## Atmosphere data and timing

`weather.atmosphere` contains `scenario`, `type`, shared `elapsed`/`duration`,
`fog_density`, `fog_start_distance`, `fog_end_distance`, `fog_height`,
`fog_height_falloff`, `fog_color` (RGB array), `haze_amount`,
`ground_fog_amount`, derived `visibility_factor`, unit `wind_x`/`wind_z`,
`wind_strength` (m/s), `wind_gust_intensity` and `wind_gust_duration` (seconds).
Plain scalars/arrays keep logic portable between Defold LuaJIT and test Lua.
The renderer reuses vectors for these values. No kart owns a second fog state.

After precipitation is chosen, the atmosphere planner inspects the complete
timeline's precipitation family and draws from the track's corresponding
`atmosphere.scenarios.dry/rain/snow` table. Stream 4 cannot consume streams 1–3.
All pre-existing weather JSON fields, scenario weights, surface/AI tuning and
timing are structurally identical to the starting revision. Clear atmosphere
weighs 50% on Iron Chorus, Razorline and Cathedral (both families), 53% on
Thunderforge, 50% of Frostfire dry races and 38% of its snow races. Dense fog weighs only 2% where offered.

The existing distribution probe passes 400 seeds per track (2,000 races): every
precipitation scenario/group stays within 3.5 sigma of its configured weight.
Replaying the identical sample with the pre-extension manager from commit `cad6212`
produces exactly the same 2,000 rows, including precipitation timing and final
wet/snow surface values. Raw samples and the baseline comparison are in the
Downloads acceptance reports.

The atmosphere is evaluated from shared elapsed simulation time, at the existing
60 Hz weather step. Render frames do not advance it. Pause freezes it; it starts
with the race and follows the race duration estimated from lap count and the
track's calibrated lap pace. Respawns, driver laps and rank changes cannot drive
it backward or forward. This deliberately leaves the existing precipitation
timeline's leader-distance API intact. Smoothstep envelopes support stable haze,
dissolving morning mist, rolling fog, clearing fog, temporary banks and lingering
mist. Gusts are analytic pulses with a seeded phase/duration, without runtime RNG.

GPU weather reads the deterministic wind record when it is present. Legacy
callers supplying weather without an atmosphere retain their original seeded,
time-varying, precipitation-dependent wind, including stronger wind in heavier
rain. All 683 existing GPU weather contracts pass in both LuaJIT and portable
PUC Lua (with the suite's usual `atan2` compatibility shim).

## Rendering and readability

The existing world and hero fragment shaders include `atmosphere.glsl`, using
the actual per-view camera-to-fragment distance. This also covers tyre marks
because they are shaded as part of the road. Height falloff reduces global fog
above the low layer; local zones follow the authored road elevation instead.
Fog banks analytically integrate a smooth ellipsoid density along the view ray.
They need no fog mesh, alpha card, depth texture or raymarching pass. Their value
and slope approach zero at the boundary. Bounded slow wind drift stays inside
the safety envelope validated in `atmosphere_content.py`.

All material families receive the same constants, including skinned heroes.
Scenery particles, rain, snow, spray, splashes and tyre smoke carry their world
position into the same fog calculation. Their premultiplied alpha and depth
testing are preserved. The sky receives a world-direction horizon tint. Fog
reduces the old authored haze contribution as density rises; practical light
and emissive accents retain more contrast. The HUD is drawn afterwards and does
not receive atmosphere uniforms.

Fog onset and reaction visibility are separate. The first 18 m remain clear.
The global speed/reaction envelope is still 100 m: maximum boost speed 38 m/s ×
2 seconds + 24 m camera allowance. Inside it, the combined global/local fog blend
is capped at 62%, preserving at least 38% of incoming luminance contrast. Beyond
100 m that cap rises smoothly to 96% at 180 m. This permits visible dense fog
without hiding approaching track geometry. A shared `atm_safety` constant binds
the authored safety values in all participating materials and both views.
Local low fog itself remains capped at 52%. Critical jumps, their landing areas, hazards, shortcuts and the grid
have additional exclusion areas; these are validated against the actual track
JSON. The system adds no fog-based speed restriction or dynamic obstacle
information to the AI, and no wind force or grip change to any kart.

`PERFORMANCE` retains distance fog and skips local/height detail. `LOW`/`MEDIUM`
evaluate two local banks; `HIGH`/`ULTRA` support four (currently two authored per
track). No new draw or render target is added. The existing saved Accessibility
settings now include **REDUCED FOG**, reducing visual density to 45% without
changing weather, seeds, physics or results. It receives a default automatically
when an older profile is sanitized.

## Track art direction

| Track (runtime ID) | Atmosphere | Local-bank nodes | Base wind |
| --- | --- | --- | --- |
| Iron Chorus (`iron_chorus`) | Warm industrial grey; bright sunny material colours preserved | 70, 316 | 0.5–2.7 m/s |
| Razorline Riot (`razorline_riot`) | Mauve distance haze with low drifting patches | 80, 282 | 1–3.5 m/s |
| Into the Cathedral / Cathedral Circuit (`cathedral_of_ash`) | Cool slate mist in the transepts, architectural light accents retained | 31, 106 | 0.3–1.7 m/s |
| Thunderforge (`machine_reign`) | Slate storm mist, stronger wind; moving-bank scenario excluded near its hazardous layout | 104, 246 | 2–5 m/s |
| Frostfire Run (`frostfire_run`) | Cold blue mist, ground fog, snow gusts with warm lamps retained | 40, 262 | 1.5–4 m/s |

The core contains no track or music-genre branches. New worlds supply the same
profile data. No Blender pass was needed: existing approved geometry, collision,
masters, source assets and licensing records are unchanged.

## Developer controls

Home cycles the existing weather preset list, now including `NO_FOG`,
`LIGHT_HAZE`, `MORNING_MIST`, `GROUND_FOG`, `DENSE_FOG`, `FOG_BANKS`,
`RAIN_WITH_FOG` and `SNOW_WITH_FOG` where the track allows them. AUTO restores
the seeded atmosphere. Existing precipitation/road locks still work. F1 adds
fog on/type/density/start/end/height/colour/visibility and wind direction,
strength/gust/duration/time alongside the existing seed/scenario and FX counters.
Native foundation logs sample these values every 15 simulation seconds.

For reproducible development captures, use `racing.atmosphere=<lowercase id>`
and `racing.weather_seed=<seed>`, optionally `racing.weather_state=rain|snow|...`.
`racing.atmosphere_force=1` is a separate development-only technical bypass of
track atmosphere selection. `racing.fog_scale=0..1` changes presentation only.
Forced event presets show the event immediately; AUTO uses the natural envelope.
Morning mist still dissolves. No shipping configuration is fixed to a test state.

## Evidence tools

`tools/render_audit/atmosphere_evidence.py` uses the existing real GPU capture
workflow for the six required comparisons, reduced fog and all five tracks.
`tools/render_audit/weather_shots.py` captures a separate active twelve-kart field.
Images go to the actual `xdg-user-dir DOWNLOAD` path under
`Riff Racers/Dynamic Weather 3.0/{Screenshots,Vergleiche,Testberichte}`.
Review starts park the other karts and compare authored positions; they establish
appearance. Field screenshots and native race reports establish active gameplay.

`tools/validation/atmosphere_races.py` extends the existing native foundation probe
with six races across all five tracks, 3/5/7/9/11 laps and twelve drivers. It disables draw submission and tests the real engine/Bullet/race logic, not
rendering or GPU speed. The installed engine has Vulkan/OpenGL adapters; its
unavailable null adapter must not be assumed from a command-line request. Separate hardware-rendered captures and benchmarks cover those.

## Visual polish and HDR stability

The split-screen weather acceptance run exposed black bloom tiles even with fog
disabled. Bloom-off captures isolated them to the existing bloom chain. The
bright pass now rejects invalid input, treats accumulated alpha as a bounded
mask, keeps radiance nonnegative and caps extreme input with a hue-preserving
scale. HDR downsample, blur and composite arithmetic use explicit high precision.
The existing passes and targets are retained. Follow-up captures with bloom,
rain, twelve karts and both cameras are clean.

The analytic bank integral uses normalized chord coordinates, avoiding large
fifth-power intermediates. Transparent FX skip invisible/invalid alpha and the
existing GPU particle age is clamped to its lifetime range. Premultiplied alpha,
depth testing, spray, snow powder and road marks remain in place.

## Visibility-corrected performance and runtime checks

Defold 1.14.0 debug, AMD Radeon 890M / Vulkan, 1920×1080 HIGH, dynamic resolution
off, twelve active racers. Two 15-second runs, each with three seconds warm-up
and approximately twelve measured seconds. Values average each run's median/p95
and FPS. Full repository validation ran in the background; these are wall frame
times, not isolated GPU timers or a thermal soak.

| Case | Median ms | p95 ms | FPS |
| --- | ---: | ---: | ---: |
| clear | 10.761 | 13.938 | 97.337 |
| dense | 11.137 | 14.886 | 93.796 |
| rain | 12.565 | 15.898 | 82.345 |
| rain-fog | 12.348 | 15.771 | 83.726 |
| snow | 8.232 | 11.799 | 118.994 |
| snow-fog-wind | 7.723 | 11.618 | 123.976 |
| razor-ground | 12.168 | 17.143 | 84.52 |
| cathedral-dense | 8.404 | 12.854 | 116.269 |
| thunder-rain-fog | 8.157 | 16.483 | 111.514 |

Dense Fog adds about 0.38 ms in this sample (94 vs 97 FPS). Opposite-sign rain
and snow differences are run variation, not evidence of a speed-up. Controlled
same-pose profiling records 184 draw calls in all four frames for both Clear and
Dense Fog. Mean process RSS: 443.81 / 443.49 MiB, including driver and Lua/GC
variation; this does not isolate fog VRAM. One snow/fog benchmark launch produced
no result; its log is archived separately and the identical rerun passed. The
final matrix contains eighteen complete hardware-verified samples.

All sixteen standard captures, the active twelve-racer dense/winter/co-op scenes,
and the graphical three-lap smoke pass. Targeted tests pass: 17,087 atmosphere
logic assertions, ten presentation contracts, eighteen content/material tests.
The complete `RIFF_QA_LUA='luajit -joff' ./tools/validate` run exits 0: 381 Lua/script
sources, the full race/weather/UI suites and all 262 Python tests pass. The revised
Downloads report retains the final logs and verified source/archive checksums.

## Original measurements before the visibility correction

The following measurements describe the first, visually weak fog tuning.
They are retained as history; updated captures and measurements belong to the
`Sichtbarkeitskorrektur/` evidence directory. The corrected version's complete
validation and graphical smoke run have also passed.

Defold **1.14.0**, native debug engine, AMD Radeon **890M** (RADV STRIX1), Vulkan,
1920×1080, HIGH, fixed scale 1, dynamic resolution off, twelve active drivers.
Two 15-second runs per case, each with three seconds of warm-up and approximately
twelve measured seconds; the table averages each run's median/p95 and FPS.
These are wall frame times, not isolated GPU timestamp measurements or a thermal
soak. Raw native device verification accompanies every run.

| Case | Median ms | p95 ms | Mean FPS |
| --- | ---: | ---: | ---: |
| Clear | 11.695 | 15.519 | 88.7 |
| Dense fog | 11.818 | 15.082 | 88.5 |
| Heavy rain | 12.830 | 16.206 | 80.1 |
| Heavy rain + fog | 12.939 | 16.448 | 79.8 |
| Heavy snow | 7.973 | 11.213 | 122.2 |
| Heavy snow + fog + gusts | 7.859 | 11.964 | 119.2 |
| Razorline ground fog | 12.362 | 16.223 | 82.7 |
| Cathedral dense fog | 8.698 | 12.576 | 114.5 |
| Thunderforge heavy rain + fog | 7.313 | 11.823 | 127.3 |

The clear/dense and rain/rain+fog differences are about 0.12 ms and 0.11 ms;
two short runs do not support attributing small opposite-sign snow differences
to the shader. Fog adds no render target or fullscreen pass. A controlled
same-pose profiler capture (normal shadow alternation disabled for measurement)
records **184 draw calls in all four frames in both cases**. Active-race counters
vary with camera culling and the existing shadow refresh cadence; they are retained
separately. Repeated fixed-pose process RSS is **448.27 MiB clear / 449.15 MiB
dense** in the frozen archive; it includes driver,
texture and Lua/GC memory and must not be mistaken for isolated fog VRAM.

[Original performance CSV](reports/weather-3.0-performance-initial.csv) and
[native race CSV](reports/weather-3.0-native.csv) retain the numerical results.
All six native races finish **12/12**, with **zero engine errors**. Their actual
engine-reported distances are 3, 3, 5, 7, 9 and 11 laps. Encore and Legendary Set
are used for 9/11: the bounded Headliner probe cannot increase its seven-lap
limit. Clear and dense fog have identical per-driver finish times in the matched
three-lap race. The initial unavailable-null-adapter and short-distance attempts
are excluded from final acceptance and preserved as diagnostics.

Build, graphical smoke (three laps), native settings persistence/reset including
Reduced Fog, 674,473 portable weather-model assertions, 17,087 new atmosphere
logic assertions, eight render-state contracts and all 260 Python tests (including
nine atmosphere content/shader and seven weather-asset tests) pass. The complete
`RIFF_QA_LUA='luajit -joff' ./tools/validate` run exits **0**, covering **381**
Lua/script sources, all race simulations and the full Python suite. The explicit
LuaJIT lane keeps every assertion active; default PUC Lua selection is unchanged.
Portable PUC weather-model, atmosphere and 683 GPU weather contracts also pass.
The established first two
weather log lines retain their original order, with atmosphere details appended.

## Delivery limits

All requested atmosphere variants and combinations are implemented in the shared
weather system; there is no separate prototype weather renderer. Local fog has
two authored safe areas per demo track, rather than automatic placement anywhere
on the circuit. The effect is analytic stylized fog, with no volumetric light
raymarching, weather shadows or simulated wind forces. Wind moves precipitation
and local atmosphere; it does not add vegetation or kart physics. Morning mist
does not introduce a day/night system. Upstream fog libraries were inspected,
not installed or certified by a 1.14.0 integration build. GPU measurements cover
this device and the listed short scenes; other hardware and long thermal runs
remain outside this evidence.

The existing debug engine can emit optional web-server / `@render` startup
diagnostics (also documented before this weather change). Two supplementary
field-capture launches with a dynamic service port stalled before readiness and
were excluded. The repeated frozen-archive field capture with the original
service-port setting passed; TinyContext's existing port owner was preserved.
The diagnostic logs are retained separately. Accepted captures have no script or
resource errors; the six final native completion logs have no engine errors.
