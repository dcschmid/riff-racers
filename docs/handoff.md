# Riff Racers handoff

## Release engineering continuation

Start with [releases.md](releases.md), then the [checklist](release-checklist.md)
and [platform matrix](platform-test-matrix.md). The source version is
`game/core/version.lua`; the historical save schema is 4. All three demo platforms
are built from Linux. Public Windows QA remains a real-device requirement.

Safe Qwen tasks: update human release notes/QA rows from actual evidence, run the
documented build/checksum/dry-run commands, and add bounded packaging/configuration
fixtures without changing security or save behavior. Do not mark untested checks PASS.

Codex / optional Claude review: schema changes and save recovery, public channel
gates, cross-platform engine/runtime failures, updater trust/signatures/rollback,
Live Update compatibility and macOS signing. Publishing, credentials and Git tags
remain explicit developer actions. The separate Rust/Slint launcher now implements
signed standalone updates; see [launcher.md](launcher.md) and
[update-testing.md](update-testing.md). Safe Qwen launcher tasks are copy/spacing,
plain release notes, documented QA commands and evidence updates. Trust roots,
signatures, archive validation, atomic installation, process locks, save compatibility
and self-update need Codex / optional Claude review. Current implementation evidence
and remaining release gates are in [launcher-verification.md](launcher-verification.md).

The current scoring/results/difficulty/progression foundation is documented in
[foundation-verification.md](foundation-verification.md). It supersedes the older
five-racer, main-route-only AI, thin finish overlay and Coming Soon Garage notes below.

The existing Defold 1.13.2 architecture is retained. The slice now has a varied
417 m circuit, variable-width road, stage jump, functional raised Solo Route,
event-based Groove and paid timed Amplify. The kart has stronger arcade response,
latched drift/exit grip and three readable charge tiers; chase framing/FOV is eased.
Speaker walls, furnaces, stage portal, waveform gates and Final Riff arches
establish an original Metal festival setting. Concert accents react to sections/beats
and Amplify without dynamic lights. Normal HUD hides developer controls; F1 retains
telemetry/geometry, and finish shows position/time/best lap.

Read `worlds/iron-chorus.md` for exact rewards, route schema and configuration.
`architecture.md` documents APIs and ownership. `verification.md` records evidence.

## Validation commands

```sh
BLENDER=/path/to/blender ./tools/assets build
./tools/validate
./tools/defold build --cache /path/to/cache
./tools/defold smoke --cache /path/to/cache
./tools/defold input-smoke --cache /path/to/cache
./tools/defold polish-smoke --cache /path/to/cache
```

Use `--probe-timeout 600` with smoke on CPU-contended software-rendering hosts.
Headless probes permit additional fixed-step catch-up and a larger frame time clamp;
normal play keeps the project defaults. No gameplay/race assertions are weakened.
The build wrapper refreshes the archive so an old bundle cannot mask new resources.

## Known limitations

- Human handling/Solo balance and camera comfort need playtesting; automated control
  and route tests verify mechanics, not fun or accessibility.
- Physical gamepads and target-GPU frame rate remain unverified. Software-rendering
  wall time on a heavily loaded workstation is not a representative GPU benchmark.
- Five original drivers and karts now replace the identical race visuals. Wheels spin/steer
  and drivers lean visually. The original Kenney asset remains a registered legacy resource.
- Native SFX/ambience and original soundtrack playback are implemented; see
  `audio.md`, `sfx.md` and `music.md`. Musical excerpt/loop/mix acceptance remains
  pending the agreed listening review. The synthesized riff remains opt-in.
- AI has ordinary steering, configured speed variation, avoidance and common recovery.
  It takes the main route; no tactical drifting, shortcut strategy or rubber banding.
- Solo failure drops to off-road terrain; there is no bottomless hazard or route
  teleport. Route completion never bypasses mandatory checkpoints.
- Effects are opaque stylized shards rather than smoke/fire simulations. One combined
  static scene trades fine-grained culling for simple batching. No prop physics.
- Platform evidence is maintained in [platform-test-matrix.md](platform-test-matrix.md).
- This foundation creates no commits, tags or public releases automatically.

## SAFE QWEN TASKS

1. Tune a few documented values in `kart/tuning.lua` or world camera/AI/Groove config;
   record the intended effect and run the relevant probes.
2. Adjust HUD spacing, text and colors in `game/ui/hud/layout.lua`, `tokens.lua` and the `w_*.lua` constants (see `docs/hud.md`); preserve debug availability.
3. Adjust section intensities or add a session listener using explicit event payloads.
4. Reposition a few existing modular props through `track.json.landmarks`, off the
   racing line; preserve Solo support clearance and the Wall of Sound placement.
   Rebuild full assets, validate source hashes and inspect chase-camera screenshots.
5. Refine node speeds/widths and pad strength/duration without moving mandatory gates.
6. Add negative schema/resource tests using established fixtures.

## STRONG MODEL TASKS

- Changes to checkpoint/recovery/finish invariants or route topology/gate skipping.
- New elevation/overpass physics, Bullet collision response or renderer migrations.
- Profiling-driven scene partitioning, physics budgets or platform/hardware problems.
- Tactical AI drifting/route choice or rubber-band balancing across race systems.
- Music-clock synchronization, layered original audio and cross-genre Remix design.

Core APIs remain explicit; world-specific values belong in content, never genre
branches inside controller/race/route modules. Preserve source/license separation.

## Production art continuation

Ten validated reusable modules live under `assets/blender/metal` and
`assets/processed/metal`; see the kit README for historical measurements and workflow. The circuit
now has eight art zones, paneled barriers, concert rigs, industrial machinery,
waveform Solo gates and distant service compounds. The existing Wall of Sound is
unchanged. New art uses one vertex-color material and no dynamic lights. Four
simple Solo support boxes are the only added physics bodies.

Safe content work: small placement/spacing adjustments to this kit, neutral reflector
colors, documented section/solo energy tuning, and evidence/documentation updates.
Run the full asset build, validation and graphical smoke after visual edits; run
polish-smoke after Solo clearance or Amplify presentation edits. Do not rerun kit
creation to replace approved assets. New route geometry, checkpoint changes,
camera architecture and profiling-driven batching require stronger-model judgment.

## World life and starter roster continuation

See [the world-life handoff](iron-chorus-world-life.md) for authoritative JSON,
historical asset measurements, original driver/kart defaults, animation modes, validation evidence and
safe content tasks. It supersedes the earlier static-world/identical-kart limitations.

### Rendering audit handoff (2026-10-02)

Read `docs/rendering-audit-1.13.2.md` before changing lighting/materials. The native
cubemap sky and go.animate environment backend are active; native illumination,
PBR migration and the optional single-sample halo are **not** accepted defaults.
Preserve the camera, controller and original processed meshes. PBR experiments
are isolated under build and use the pinned/checksummed official MIT shader only.
Safe bounded Qwen work: existing palette/animation config tuning and documented
Bob/editor compile/run automation (`docs/defold-editor-automation.md`), followed by
validate/build/smoke and input-smoke when input changes. Keep real GPU, physical
controller and live editor verification explicitly pending until exercised.

### Anime-arcade continuation

`docs/art-style.md` and `docs/anime-arcade-pass.md` supersede the older requirement
for visibly faceted surfaces. Preserve the soft toon response, separate lit paint
from emissive accents, and keep one Surface material. Safe Qwen tasks: bounded palette
or existing event-intensity tuning, existing prop spacing, evidence capture and docs.
New character silhouette work, shader changes or render architecture still require
stronger-model judgment. Rebuild assets after art/content changes and inspect the
actual chase camera. Keep native lights, PBR and full-screen post-processing opt-in.

### Current art direction (2026-10-06)

Use `docs/art-style.md`: **Premium Stylized Low-Poly Anime Racing**. Low-poly is
a deliberate style, not aggressive polygon reduction. Driver 15k–30k and kart
20k–40k LOD0 guidance is soft; wheels need roundness and hero presentation.
Read `docs/3d-asset-standard.md` and the quality-gate inventory in
`docs/art-direction-migration.md`. Never overwrite masters from validation,
implicitly rebuild a roster, or decimate LOD0 to a counter. Prior pass reports
are historical evidence, not active art instructions.

Mika Blaze, Riff Runner and Metal environment samples establish the new bar
([Mika](mika-blaze-premium-rebuild.md), [Riff Runner](riff-runner-premium-rebuild.md)).
Review anime eyes/simple nose, hair clumps, clothing, chunky body/wheels and track
readability in Blender and Defold. Do not rebuild the full roster or tracks yet.
Safe bounded tasks include metric collection and existing-system content tuning;
character/rig authoring and renderer changes require stronger-model judgment and
visual review. Software-renderer FPS is not desktop GPU performance evidence.

## Results flow (2026-10-04, three pages 2026-10-05)

Solo results are three staged pages: RESULTS (place, trophy, best finish, standings), PERFORMANCE & REWARDS (difficulty, score, rating, Fans,
challenges, rewards, unlock / WORLD COMPLETE / PERFECT SET banner) and WHAT'S NEXT (Fans total, next track, NEXT TRACK or CONTINUE, RETRY,
TRACK SELECT, MAIN MENU). The finish itself is announced once, by the HUD finish card. Read `results.md` and `progression.md` (campaign, world flags) first.
Safe Qwen tasks: copy, spacing and colours in `ui/results/*`, swapping sound ids in `ui/results/cues.lua`, adding result fixtures to
`tools/validation/results_shots_probe.py`. Stronger-model tasks: changing the single commit path (`results_flow.lua` / `complete.commit`),
campaign unlock or world-flag semantics, or the input gate. Real GPU, physical controller and playtested pacing remain unverified.

## First game shell (2026-10-03)

Read `game-flow.md`, `ui-architecture.md`, `content-registry.md` before changing
application flow. Worlds/tracks are ordered JSON registries; static Lua imports,
proxies, preview atlas and credits are generated by `./tools/assets data`. Credits are structured by `tools/asset_import/credits_parse.py`
(chapters, entry cards, verbatim license bodies) and guarded by `credits_audit.audit`; never hand-edit
`game/content/credits.lua`, and never shorten a license text to make a page fit (the runtime paginator splits instead).
Safe Qwen tasks: registered world/track entries with real content, original preview
art, menu copy, established panels, bounded settings content, and docs. Do not edit
generated app collection/registry/credits directly.

Codex/Claude tasks: asynchronous collection lifecycle, input ownership across
proxies, renderer/camera adapters, applying driver/kart selection to the roster,
results telemetry, progression and changes to race invariants. Driver/Kart Select,
Results, Championship and Time Trial are integration hooks; Garage is Coming Soon.
Normal launch is the shell; `./tools/defold run --boot race|track_select` preserves
rapid development. Run `menu-smoke` plus existing relevant engine probes.
`menu-gamepad-smoke` exercises the real Linux controller driver through uinput;
physical controller feel/platform hardware still needs human review.
See `game-shell-verification.md` for shell captures and current validation results.

## Scoring / results / progression foundation

Safe Qwen tasks: add a challenge using an existing condition; add a cosmetic reward using an existing presentation type; tune difficulty/personality values; change position/championship points; adjust Fans coefficients or calibrated score/rating thresholds. Edit foundation JSON, regenerate data, run validate/build and the relevant probe. Keep track capacity and difficulty IDs stable; do not grant power upgrades.

Codex / Claude judgment: new condition or reward presentation types, save migrations, checkpoint/anti-farming changes, physics/route integration, AI behavior changes, additional starting slots, selection/unlock gates, competitive assist restrictions and future championship mode/UI. Preserve finished standings and atomic result commit behavior.

Campaign (track unlocks, best finish, trophies): safe Qwen tasks are adding a track to `tracks.json` (it joins the world's unlock chain by registry order), changing `campaign.unlock_position` or the trophy table in `progression.json`, and copy changes in `ui/track_select/model.lua`. Run `./tools/assets data`, `./tools/validate`, `./tools/defold build` and `select-shots`. Codex / Claude judgment: save-schema changes to `profile.campaign`, world-level locks, per-difficulty trophies and changing what feeds `campaign.apply`.

Verification and remaining limits are recorded in foundation-verification.md. Do not describe AI-controlled player probes as human playtests. Starter drivers, karts and cosmetics remain available; tracks unlock one by one per world through the campaign (see progression.md). Steering/drift/camera assists and championship mode are deferred.

## Core SFX and CC0 audio pipeline

Read [audio.md](audio.md), [sfx.md](sfx.md) and the generated
[audio provenance registry](../assets/audio/licenses/AUDIO_ASSETS.md). Source files
are immutable, SHA256-pinned CC0 assets. Edit recipes and JSON authoring inputs,
then process, regenerate data, validate and build. Use audio-smoke for actual
native playback captures; human critical audition remains necessary.

Safe Qwen tasks: add verified CC0 collision variants, tune kart engine profiles,
change drift-charge cue references, or add ambience profiles using existing zone
and emitter rules. Preserve category/voice budgets and run the prescribed checks.

Codex / Claude tasks: new audio allocation or lifecycle behavior, sound backend
diagnosis, collision/landing event semantics, world bank ownership, performance
budget changes, or future Mureka playback and synchronization. The prepared music
hooks remain separate from kart feedback; no soundtrack system is implemented.

## Metal World 1 track pack continuation

Five tracks ship in world `metal` (see [worlds/metal-world-1.md](worlds/metal-world-1.md) and the per-track pages).
Iron Chorus keeps its legacy paths and generated outputs byte-for-byte; the others use per-track folders and race
collections. Edit `tools/asset_import/tracks/<id>.py` or the registry/foundation JSON, never generated Lua/collections.

### SAFE QWEN TASKS (Metal World 1)

1. Retune pad strength/duration, node speeds/widths and hazard timings inside the documented ranges (gates 4.0 s, machine
   beats 0.5 s, doom 14 s); keep >= 4.4 m free lane; run `tests/track_report.lua <id>` then the track's `lap-probe`.
2. Move or add dressing through `dress()` node-relative rules (`P.line`, `P.at_node`) off the racing line; rebuild that track
   (`./tools/assets build --track <id>`) and inspect chase-camera screenshots.
3. Tune per-track lighting rules, light pools, section energy and ambience layer gains in `overlay.lua` and
   `game/content/audio/worlds/<id>.json`; run `audio-smoke --track <id>`.
4. Fill in Mureka `music_id`/`status` and hook names in `tracks.json` when real music exists (no playback code change).
5. Update challenge targets, pace bands and calibration in `foundation/tracks.json` from `lap-probe` evidence.
6. Capture previews with `tools/validation/menu_preview.py --track <id>`; add negative tests using the existing fixtures.

### CODEX / CLAUDE TASKS (stronger-model judgment)

- New route topologies, drop/air legs, checkpoint/recovery/finish invariants and anything touching elevation physics or
  Bullet collision shapes (`track_geometry.py`, `query.lua`, `routes.lua`, `controller.lua` zone scales).
- Real music playback, per-track stems and Groove/Remix synchronisation to the Mureka tracks.
- Championship UI/flow built on `championships.json`, cup scoring and unlock rules.
- Rubber-banding and tactical AI beyond the trait-based route chances and the shared hazard lane rule.
- GPU profiling, human handling/feel and gamepad playtests of the five tracks; collider/model budget changes.
- Review of the Blender kit for the new silhouettes (Frostfire landmarks, cathedral scale) against the chase camera.
