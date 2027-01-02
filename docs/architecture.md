# Architecture

## Release and persistence

`game/core/version.lua` owns game version, independent save schema and default
channel. `build_info` applies generated Bob metadata and central development gates.
Linux invokes the same `scripts/build-release.sh` for local and future CI builds
of Linux, Windows and HTML5. See [releases.md](releases.md).
`core/progression/profile.lua` remains the combined player/settings API; explicit
sequential migrations and a platform-aware storage adapter protect existing files.
Application bundles and updater installs never contain player data. See
[save-migrations.md](save-migrations.md), [updater-architecture.md](updater-architecture.md)
and [live-update.md](live-update.md) for the separate content-update contract.

The separate Rust/Slint `launcher/` consumes signed derivatives of the existing
release manifest, stages complete packages and atomically switches an installation
pointer. `game/core/launcher.lua` supplies a local readiness/update-check bridge only
for explicit standalone builds; it never downloads, installs or migrates saves.
See [launcher.md](launcher.md) and [standalone-distribution.md](standalone-distribution.md).

## Runtime and ownership

Development QA extends the existing runtime through read-only
`game/app/automation.lua` (shell) and `game/main/automation.lua` (race, vehicle,
weather, AI). Automation Bridge and DefTest use separate settings overlays and
build directories; production bootstrap and dependencies remain unchanged.
See [qa-workflow.md](qa-workflow.md) for the native tests and release boundary.
Startup-only development fixtures in `main/qa_fixture.lua` reuse the native pit
input pilot and ordinary AI for targeted service/passing checks. `qa_observe.lua`
records bounded transition evidence without steering AI or changing kart state;
its optional trace is read through the existing race snapshot. Normal sessions
do not create an observer and release engines ignore the fixture configuration.

Production starts in `game/app/app.collection`: a persistent native GUI shell and
one asynchronous scene proxy at a time. See `game-flow.md`, `ui-architecture.md`
and `content-registry.md` for application states, lifecycle, navigation, credits,
settings and content authoring. The existing generated race collection below is
loaded only when a player starts a race. Intro has no 3D dependency; Title uses a
bounded model-only stage showcase. Renderer scene selection is an additive
`active_camera` message for the showcase and `race_views` for Solo/co-op; shaders remain intact.

The Backstage Garage that once extended that showcase with a separate workshop was removed (see ui-architecture.md, "Garage (removed)").
Its centralized catalog reuses progression and campaign rules. Selected Solo
driver/kart IDs feed the existing race participants; cosmetics never change handling.

`game/main/main.collection` hosts the bootstrap, factory, GUI, looping sound,
chase camera and static circuit. `bootstrap.script` chooses the world/track from
`game/worlds/catalog.lua`, creates the configured race grid and owns fixed updates,
and forwards transforms to Defold. `session.lua` bridges components to the current
race; gameplay modules use explicit arguments instead of this shared bridge.
A restart replaces the session/bus and reuses existing kart objects.
The persistent app routes native input through `core/input/devices.lua` to logical
player slots. Normal race vehicles receive normalized controls; the direct-race
development entry retains the legacy input adapter.

`runtime.lua` orchestrates controller steps, AI controls, track interactions,
recovery, pair separation and race ranking. Logic runs at 60 Hz with fixed Bullet
updates; the camera follows during regular updates. Each kart owns scalar position,
velocity, yaw, drift, boost and surface state. Defold does not drive vehicle speed.

## Kart controller

`kart/controller.lua` exposes `new`, `step`, `boost`, `reset`, `contact`.
`step(kart, controls, tuning, handling, environment, dt, emit)` is engine-independent.
Controls contain throttle/brake in 0..1, steer in -1..1, drift and optional jump.
`kart/tuning.lua` contains handling parameters in metres/seconds/radians.
Environment functions return the current surface and ground height/slope.

Forward acceleration, braking/reverse, eased speed limits, exponential lateral
velocity damping and speed-dependent yaw form the arcade model. Drift reduces grip
and increases yaw; one of three charge thresholds grants a timed boost on release.
Gravity, ground snap and launch impulse support forgiving ramps. Pitch/roll are
visual stabilization, not suspension. World handling multiplies speed and grip.
No wheel, drivetrain, tyre or gearbox simulation exists.

`track/bullet.lua` raycasts static ground, road and tilted ramp boxes. Kinematic
sphere bodies receive wall contact responses in `kart/body.script`, which removes
inward velocity and resolves residual penetration (summed per physics step, not per
picture: `docs/engineering/defold-1.14.2/physics.md`). Kart pairs use lightweight
horizontal circle separation with a vertical tolerance. This is intentionally
scripted collision response, not physically simulated vehicle impacts.

## World Championships and personal career

See [world-championships.md](world-championships.md) for the installed-world adapter,
locked five-race series, atomic finalized-result integration, bounded personal
records, schema 5 migration and native validation commands. The persistent shell
reuses the existing race loader, roster, results commit and profile storage.

## Race flow and validation

`race/manager.lua`: ready (optional fly/grid/rev presentation) → countdown → racing → finished.
The manager advances the skippable opening on its fixed clock; see [race-intro.md](race-intro.md) for authored cameras, input/persistence and verification. Pause freezes gameplay
and music. Individual drivers can finish while the remaining drivers continue;
finished karts coast. The selected difficulty's 3–11 laps finish each racer; the global phase ends when the
field finishes. Co-op waits for both humans, then applies the existing 20-second AI
classification timeout from the last human finish. Restart returns to the grid.

Gate 1 is the finish. Drivers start behind it with gate 2 expected. Crossing the
finish initially grants nothing. Each gate is a finite, forward-facing plane;
segment crossing must occur in order and within width. Missing or backward gates
cannot complete a lap. Gates 2..N then gate 1 complete one lap. Recovery preserves
laps and the next gate and places the driver at the last validated gate. Recovery
never grants credit. Track length interpolation only ranks inside a validated
checkpoint interval. Best-lap times are recorded at validated finish crossings. Finish order remains ahead of unfinished drivers.

## AI and camera

`ai/driver.lua` produces ordinary shared kart controls at 60 Hz. Derived smoothed
targets, curvature and available width guide approach/apex/exit positions and a
backward braking envelope. Staggered 8–12 Hz decisions use cached track-space
traffic for committed passes, aborts, one-choice defense and occupied-lane safety.
Difficulty and driver traits resolve once per session; seeded contextual mistakes,
route risk, jump landing guidance and staged recovery retain distinct drivers.
There is no player targeting or rubber banding. Shared boosts obey their existing
speed ceiling and braking overrides their acceleration for every kart.
See [ai-difficulty.md](ai-difficulty.md) and [competitive-ai-worklog.md](competitive-ai-worklog.md).

`camera/chase.lua` provides exponential follow smoothing, speed-based distance/FOV,
forward look-ahead, wall raycast avoidance and stable height over jumps. Camera heading is smoothed independently of kart yaw, with subtle drift framing,
eased boost FOV and slower airborne height follow; no shake. World config owns tuning. The GLB shader uses vertex palette colors,
cheap diffuse lighting and distance fog. Render uses the current camera API, depth
and back-face culling, then screen-space GUI. There are no dynamic lights.
Solo renders one world pass. Co-op creates a second chase camera, draws the same
world through two horizontal viewports with `render.set_camera`/`set_viewport`, and
sets each camera's aspect from its actual viewport. Depth clears once before the
disjoint passes. One full-window GUI draws both player HUD regions and the global
overlays. Physics, AI, race timing, effects and audio each update once.

## Tracks and worlds

`track.json` is content authority. It contains ordered racing nodes/speeds, gate IDs,
finish ID, spawn lanes/nodes, pad/ramp definitions, music/remix markers, shortcuts
and required assets. Respawn locations are derived from each validated gate node.
`query.lua` derives lengths, gate planes, surface distance and spawn headings.
`generate.py` produces track Lua and Bullet boxes from the same JSON used by Blender.
All coordinate systems are Y-up, +Z forward, metres; Blender maps Z-up to glTF Y-up.

Core modules import no genre configuration. A world supplies ID/name, handling,
music sections/BPM, environment colors and Remix configuration. Register worlds in
the catalog. For a second world, supply world Lua, track JSON/generated Lua, GLB and
collision collection, add the catalog entry and a boot collection referencing that
scene. Reuse the bootstrap/race/controller/AI/HUD; set `racing.world` accordingly.
The Metal art generator is an explicit content example, not a universal art engine.

### Metal World 1 multi-track structure (2026-10-04)

`game/content/tracks.json` is the only list of tracks. `track_paths.py` derives every per-track path from it (Iron Chorus
keeps legacy paths), and the generators/validators loop over it. A track's optional `overlay` module is deep-merged over the
world config at boot (`game/core/overlay.lua`) for music tempo, sky, lighting, life, camera, Groove routes and the ambience
profile; `mureka` metadata is validated by `shell_assets` and reaches `audio.music_hook`. Engine data extensions (elevation,
hazard kinds, grip zones, fire pads, conveyors, route kinds) default to the old behaviour and are covered by
`tests/elevation.lua`, `hazards.lua`, `zones.lua` and the registry-driven `tests/tracks.lua`. See
[worlds/metal-world-1.md](worlds/metal-world-1.md).

## Music and Remix interfaces

A per-session event bus offers `on(bus, event, callback)` and `emit(bus,event,data)`.
`clock.lua` emits beat indices and section changes from elapsed simulation time.
The original sixteen-beat sound loop remains an exclusive opt-in mix test (`racing.test_music=1`). Normal play uses the supplied soundtrack through saved Music settings. `audio/music.lua` queues proxy-originating commands for the persistent shell; its player owns cue-local clocks and fades, and dynamic banks load on demand. See [music.md](music.md) for content and pending musical review.
Section events drive emissive concert palette intensity and beat pulses through
`audio/presentation.lua`; these are shader constants, not dynamic lights. The
six-section timeline is configured in the world. Synchronization is approximate,
not sample accurate; no section-specific music stems yet.

Runtime emits `drift_start`, `drift_charge` (tier), `drift_boost` (tier), `jump`,
`land` (airtime/impact_speed), `boost_pad`, `recovery` and authored marker events with driver IDs.
`groove/rewards.lua` binds per-session listeners and caps configurable rewards.
`remix/interface.lua` preserves `request` and adds validated paid activation/expiry.
`remix_activated`/`remix_ended` carry driver IDs; the active timer sustains the existing
boost API. Pause freezes timers; restart discards the bus and listeners.

`track/routes.lua` validates optional ordered on-deck traversal between mandatory
race gates. It emits `special_route_enter`, `special_route_failed` and
`special_route_complete` (driver_id/route_id). Route completion never changes
race checkpoint state. One route reward per lap is retained through recovery.
JSON route geometry is shared by Blender and Bullet; height-aware surface queries
penalize falling under the bridge. Main road width may vary per racing node.

`track/pitlane.lua` (Round 4) is the runtime side of an optional `track.pitlane` block (Razorline Riot): a second drivable surface beside the racing road, built from data
(`tools/asset_import/tracks/razorline_pit*.py`). It is not a route: a pit lane crosses mandatory gates, so checkpoints carry an optional lateral `span` (`query.prepare` turns it into
`gate.lo/hi`, `query.crossed` tests the plane against them) and the lane shares the checkpoints with the racing line. `query.surface` reports the lane polygon as road,
`race_manager.recovery_spawn` returns a racer that is in the lane and off the racing asphalt to a pit respawn tagged with its gate interval, and the collision generator adds slabs and
walls from the same data (`track_geometry.pit_road/pit_walls`, barrier openings through `wall_gap`). Tracks without the block are untouched (the track signature only includes it when present).
The lane exposes marker hooks, bays and an AI-route-shaped polyline for a later pit gameplay task; nothing in a race reads them yet. Rules and evidence: `worlds/razorline-riot.md`, "Pit lane".

`feedback/effects.lua` creates a fixed pool of 18 opaque model shards once and
reuses it across restarts. Player drift tiers, boost and landing/Remix bursts drive
this pool. No effect physics or unbounded particle allocations are introduced.
Normal HUD shows lap/place/speed, drift tier, Groove/Amplify and transient gains;
controls appear only on ready/pause/debug screens. Results show position, total
time and best lap. F1 retains the original geometry/velocity debugging.

## Asset and performance decisions

Original source ZIPs are immutable and hashed. The existing starter-pack importer
extracts into temporary storage and explicitly converts its legacy palette.
New/reference-based assets follow [3d-asset-pipeline.md](3d-asset-pipeline.md):
`riff-racers-3d → blender-director → selected specialists → live Blender MCP`,
direct modeling with iterative reference correction, then QA and Defold 1.14.2.
`Surface` / `COLOR_0` mapped to shader `color` are current import bindings, not
permission to bake arbitrary authored textures away. New runtime materials or
textures require explicit integration; see [3d-asset-standard.md](3d-asset-standard.md).

The environment is one static model; five karts are separate small models. Static
road/wall boxes support raycasts and collision; props have no dynamic physics.
AI tracking searches nearby segments during coherent motion, with full searches
for recovery and layered crossings. Twelve-racer traffic uses cached scalar proximity
at staggered 8–12 Hz and adds no physics queries.
Do not build a spatial index before measuring a larger track. A few small input/event
allocations remain; profile before complicating the interfaces. Scene-level batching
trades away fine-grained culling; split static zones only when measured necessary.

## Build and evidence

Desktop engines use `game/render/desktop.appmanifest`: Vulkan + OpenGL on Linux
and Windows x86-64, native Metal + OpenGL on macOS. Defold 1.14.2 is pinned;
Android/iOS/web defaults are retained. `tools/defold` executes the built custom
engine, rather than the stock cached OpenGL engine. Linux bundles include a
separate OpenGL engine with the same resource archive and a startup rescue launcher.
See [graphics-backends.md](graphics-backends.md) and [graphics-verification.md](graphics-verification.md).

`render/diagnostics.lua` caches adapter capabilities once, logs in Debug builds,
and publishes actual viewport dimensions through the existing shared Lua state.
The persistent shell owns the F1 graphics panel independently of its changing menu
view. Lua adapter family is never used to claim physical GPU detection. Linux
launcher warnings require native selected-device evidence. `render/quality.lua`
owns the real LOW/MEDIUM/HIGH preference presets used by Settings and the graphics panel.
They adjust scene resolution, surface accents and decorative trail rates without changing simulation.
`core/preferences/schema.lua` versions preferences independently of progression; `runtime.lua` applies
audio focus/pacing and posts renderer preferences. See [Settings](settings.md) for migration and capability limits.

Since Defold 1.14.2 `build` writes loose compiled files and only `bundle` packs an archive. Defold prefers an existing
`game.dmanifest` over loose resources, so the wrapper removes the archive of an earlier build before every Bob run
(`tools/defold_output.py`); otherwise it would hide new code/art, and one of 1.14.1 does not start in 1.14.2.
`polish-smoke` adds an opt-in actual-engine Solo/Amplify fixture. The three headless
probes bound Mesa software-renderer threads and capture evidence after startup/events.
No probe is enabled by normal `run` or editor play.

`resource.max_resources=8192` in `game.project` gives the circuit and roster enough
resource slots to load. The October 8 build graph has 5347 unique nodes; the old
2048-slot budget exhausted during menu-to-race loading and direct-race smoke.
This capacity is separate from collection instances, model components and collision bodies.

## World life and starter roster (2026-10-02)

See `docs/iron-chorus-world-life.md` for the implemented sky/background, ambient motion,
separate driver/kart configuration, new validated assets and final game evidence.
At that historical pass: 150,016 triangles; 83 model components; 281 static + five kart bodies.
This pass adds no decorative collision or dynamic lights.

### Defold 1.13.2 rendering audit (2026-10-02)

The current background uses an original native cubemap sampled by the existing
sky quad; midground geometry and the chase camera are preserved. Normal play uses
the established palette shader plus tiny shader-level grading. Ambient/directional
native lights are available through `racing.native_lights=1` (default **0** pending
GPU review); point/spot and official PBR are verified in isolated four-asset tests.
PBR is not a main-project dependency. Shader light capacity is four punctual lights,
with engine component capacity eight. Light orientation must be on the parent GO
in 1.13.2: component rotation offsets are ignored by its light updater.

`environment/native_animation.lua` drives rotate/pulse/blink/sweep through
`go.animate`, with local pivots for rotation, event-level updates and explicit
pause/reset cancellation. Oscillate/scroll keep the existing pure sampler. Set
`racing.native_animation=0` to use all six legacy sampled modes. The optional
single-sample render-target grading/halo pass is disabled by default because it
loses the normal backbuffer MSAA. Details, measurements and reversible switches:
`docs/rendering-audit-1.13.2.md`; editor automation: `docs/defold-editor-automation.md`.

### Anime-arcade presentation

The shared palette shader now supports soft toon bands, a world-stable key direction,
colored shadows and a subtle rim highlight. `racing.toon=1` is the production default;
`0` selects the previous lighting/emission response on current geometry. `toon_light`
is a render constant transformed into view space once per frame, not per fragment.
COLOR_0 RGB remains palette color; alpha stores opaque surface response (see below).
The fragment output stays opaque and normal 4× MSAA is preserved. Existing music
uniforms affect emissive surfaces; saturated driver clothing/kart paint stays lit.

The full asset builder re-exports annotated approved .blend files before combining
the circuit. Blender working files remain authoritative; procedural actor creation
uses the same refined component builder. No driver/kart configuration, handling,
collision, checkpoint, camera or event interface changed. See `anime-arcade-pass.md`
for historical measurements, evidence and guarded restoration.

The [2026-10-05 roster pass](roster-art-pass.md) extends those shared builders to
all five drivers/karts and trackside figures. Main kart panels reserve surface
code .75 for satin paint; fixed cockpit and trim retain matte/metal codes.
Approved Blender geometry revision 6 is exported without procedural regeneration.
Development-only `game/main/roster_review.lua` selects arbitrary assemblies and
the two-camera review fixture through `build_info.dev_config`.

### Premium Stylized Low-Poly Anime Racing

`docs/art-style.md` is the authoritative global direction. Low-poly is deliberate
visual style; geometry guidance never rejects quality assets. Blender masters and
hero LOD0 remain intact; exporters prepare independent copies and variants.
`tools/validation/art_quality.py` checks structural mesh/skin/clip validity and
reports geometry/material/texture metrics. See `docs/3d-asset-standard.md` for
bindings and `docs/art-direction-migration.md` for the complete gate inventory.
Mika Blaze, Riff Runner and Metal samples establish the new benchmark; earlier
pass sections above and `anime-realism-pass.md` record historical implementation.

The existing opaque palette shader remains useful: response codes are 0 emissive,
.25 hair, .375 brake disc (glows with the wheel's heat), .5 metal, .625 skin, .75 satin/repaintable paint, 1 matte. Smooth authored
normals, selected hard edges, intentional polygonal forms and useful bevels coexist.
This migration does not change gameplay, track JSON/collision or material programs.

### Stylized lighting rig (2026-10-03 visual benchmark)

`game/render/racing.render_script` calls `game/render/lighting.lua` every frame. It
reads the session bridge (read-only), builds pool anchors once per session from
`world.environment.lighting` (`game/worlds/metal/lighting.lua`: asset rules applied to
`track.landmarks`, explicit pools, boost pads), ranks them by distance ÷ priority
around a point ahead of the player, and uploads six pools, five kart contact-shadow
ellipses, camera position, key/shade/fill and haze colors as render constants. The
model shader (`lowpoly.vp/fp`) lights in world space; no Defold light components or
extra passes. Opt-in `racing.showcase=1..4` (`game/main/showcase.lua`) frames the
player's driver/kart for art review and hides the HUD; normal play never enables it.
The HUD uses Lato distance-field fonts (`game/ui/fonts/`). Its nodes are built at runtime
by `game/ui/hud/` from a pure view-model; `hud.gui` is only a skeleton (fonts, node budget).
See `docs/hud.md` and `docs/visual-benchmark.md`.

## Weather (2026-10-16)

The [Weather 3.0 atmosphere extension](weather-3.0.md) lives inside this same
manager. A separate seed stream plans fog and wind from each track's weather
profile; shared simulation seconds advance them independently of kart laps.
The existing render passes receive world-space fog constants for models and
transparent effects, with no extra draw pass or change to surface grip.

One weather per race (`session.weather`), generated before the start from the track's profile, a weather seed and the race length, advanced once per fixed step by the leader's race progress, and read by everything else: the kart controller (through the existing per-tick multipliers), the AI (decisions only), the shaders (six constant vectors, `render/weather_look.lua`), the particle systems and the HUD. Pure Lua under `game/core/weather/`, data in `foundation/weather.json`, an own SplitMix64 stream that no gameplay stream shares, no per-frame allocation. A race without weather options (probes, menus, old callers) is dry, clear and unchanged to the bit. See [weather.md](weather.md) for the design, the data, the AI response, the developer tools and the measurements.

## Pit stops, rubber and strategy (2026-11-06)

The pit lane was infrastructure (`core/track/pitlane.lua`: road, recovery, AI line); gameplay now rides on
top of it: `core/pit/manager.lua` (the per-racer machine: request, lane, bays, queue, service, release,
merge), `core/pit/tyres.lua` (one continuous, dt-based arcade rubber per racer plus the grip curve and the
DRY/WET/SNOW fit to the road) and `core/ai/pit.lua` (per-driver strategy from the resolved personality and
the race seed — stint length, weather call, no fixed box lap). Data lives in `foundation/pitstop.json`.
Player and AI obey one machine, one pace and one rule; drivers differ only in what they decide. The lane's
pace and the rubber reach the kart through the existing per-tick multiplier slots in the weather window
(`kart/controller.lua` contract); a dry road and a racing racer leave them at 1, so nothing that raced
before races differently. Bays are exclusive, booked once, with a queue that releases (no softlock). The
`pit` one-shot action (T / LEFT FACE, rebindable) requests and cancels a stop; the HUD shows the rubber and
the machine on one BR-cluster line. `foundation_probe` counts machine lane visits apart from racing
intrusions. The Linux startup loader (`tools/linux/riff-racers`) classifies the engine log after the process
exits, so a fast software driver still reaches the HUD as `software` and is rescued only once.
See [pitstop.md](pitstop.md) for the design, the balance table and the extension points.

## Scoring and progression foundation

The race runtime accepts optional difficulty/assists/seed options and resolves a dynamic roster before spawning models. Legacy three-argument runtime callers keep the five-entry field. Difficulty and driver personality only tune the existing AI decision layer. Kart physics and track/render architecture remain in place; contact shadows now cover the supported twelve-slot field.

Scoring subscribes to the existing event bus and validates the race manager's progress interval. `core/scoring` owns score/style/claims; `core/results` builds standings, bonuses and rating data; `core/progression` owns profile/challenges/rewards/records. Player telemetry freezes in the finish step. `app/results_flow` waits for field classification, commits once, then the persistent shell GUI presents standings/performance/rewards/actions. `app/result.snapshot` preserves its legacy API and accepts a profile for the complete result.

Editable JSON is under `game/content/foundation`; generated Lua is included in the existing shell data generator. `./tools/assets data` refreshes it and `./tools/validate` validates cross references. One version-5 profile backs preferences, Solo and co-op progression, with total-time records separated by race lap count. See scoring.md, results.md, difficulty.md, ai-difficulty.md, progression.md and challenges.md for module contracts. The pure championship adapter supplies the co-op tour points.

### Local co-op

`race/participants.lua` separates human identity, entrant and vehicle references
from physical devices. `app/input_router.lua` owns joins, global pause navigation
and explicit reconnect claims. Keyboard is one device, and native gamepad indices
are interpreted only in the input/navigation layer. A reused native index gets a
new device generation; reconnecting never silently takes another player's slot.
The pinned gamepad database has a zero native gate. `core/kart/input_preferences.lua` applies one
configurable radial gameplay gate (20 % by default, preserving the previous engine behaviour),
bounded analog response/sensitivity and trigger filtering. Keyboard and digital gamepad actions
read the validated preference bindings; fixed menu actions retain their existing bindings.

`core/coop/results.lua` combines the two existing Riff Scores and configured team
bonuses. Shared Fans apply one completion and one difficulty multiplier; challenge
and unlock grants are deduplicated. Solo records retain their original namespace.
`core/coop/tour.lua` references the existing five-track championship, saves between
legs and resumes after a fresh controller join. See [co-op-verification.md](co-op-verification.md)
for mappings, configuration, test evidence and the manual hardware matrix.

## Production SFX and audio provenance (2026-10-03)

See [audio.md](audio.md) and [sfx.md](sfx.md). Native independent voice components
are generated from the JSON audio registry. The persistent app owns UI; the race
proxy owns kart/race/gameplay and its current world's ambience. Existing events
and additive throttle/landing/contact telemetry drive audio without changing
handling, scoring or race invariants. Restart/finalization explicitly stop bank
voices; pause freezes race sound while UI stays active. Audio-only metal contact
does not replace gameplay road/offroad detection.

Master, SFX, Ambience, UI and Music settings share the existing version-4 profile.
Mureka integration uses a generic shell-owned player and data-driven native banks.
External SFX originals under assets/audio/source are CC0 only, pinned in the canonical
license registry, and processed by deterministic tools/audio recipes. New runtime
files remain exclusively under assets/audio/processed. Supplied original project
WAV music has a separate narrow provenance rule and immutable hashes; its stereo
Vorbis derivatives remain under assets/audio/processed/music.

## Riff Rewind

`core/rewind` observes the existing session bus and stable progress without changing
handling or AI. A three-second 20-Hz ring and at most six bounded clips record all
twelve karts, driver cursors, pit service and weather. Final selection is diverse,
limited to 36 source seconds and result-aware. `app/rewind_flow.lua` holds the race
proxy until Watch/Skip and the explicit Save/Discard choice are resolved, then
continues the existing committed result/podium flow. Playback uses a separate
visual facade (`core/session.presentation`), disables kart collision bodies and
never resimulates gameplay. Local saved sets are versioned, checksummed, bounded
and accessible from Track Select. See [riff-rewind.md](riff-rewind.md).
