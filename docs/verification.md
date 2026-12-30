# Iron Chorus vertical-slice verification

Historical validation record: earlier field-size and lap-distance claims below
describe their test builds. The current format is twelve racers at every level
and 3/5/7/9/11 laps; see [final-race-polish.md](final-race-polish.md).

The later first-game-shell pass and its complete player-flow/controller evidence
are recorded in [game-shell-verification.md](game-shell-verification.md). The in-race HUD
tests, probes (`./tools/defold hud-shots`) and markers are described in [hud.md](hud.md).
The expanded Settings system, current options, migration and native layout/input
evidence are described in [settings.md](settings.md).

## Dynamic Weather 2.0 (2026-10-18)

Design, data and all measurements in [weather.md](weather.md) (sections 0, 3 and 14). What was **implemented**, what was **built** and what was **verified in the running game**, kept apart:

- **Built**: `./tools/defold build` exit 0 on the final tree. On the final tree (after the last shader change) `./tools/validate` **exit 0** (32 min; 237 Python tests; 341 Lua files; `weather_model` 674,473, `weather_timeline` 139,363, `weather_gameplay` 1,568, `weather_isolation` 409, `weather_ai` 170, `weather_fx` 8, `weather_gpu` 672, `weather_audio` 20, `weather_dry_identity` 204, `weather_look` 10, `weather_perf` 11, `weather_progression` 27, `weather_scenarios` 3,601,562, `weather_debug` 58 assertions), then `./tools/defold build` exit 0, `./tools/defold smoke` **PASS** (five drivers, Bullet ground / ramp queries, three valid laps) and `./tools/defold input-smoke` **PASS** (keyboard start, acceleration, charged drift and release boost, pause / resume, recovery, restart); all four run one after another, never alongside an MCP build.
- **Verified by tests (plain Lua / Python, part of `./tools/validate`)**: the weather files `weather_model`, `weather_timeline`, `weather_gameplay`, `weather_isolation`, `weather_ai`, `weather_fx`, `weather_gpu` (672 volume, spray, puddle, shelter and tyre-mark assertions), `weather_audio` (20), `weather_dry_identity` (204: a full twelve-driver field on four tracks is bit for bit the same race with the weather system on a clear, dry day as with none), `weather_look`, `weather_perf` (46 us of Lua per frame, no per-frame allocation), `weather_progression`, `weather_scenarios` (3.6 million scenario x race-length assertions), `weather_debug`; Python `test_weather_assets`, `test_weather_distribution`, `test_frostfire_snowdrifts`; the weather data validation `weather_content.py`. The weather GLBs (`assets/processed/weather/`) carry per-quad random numbers in COLOR_0 and indices in TEXCOORD_0, not the opaque `Surface` contract, so the art gate in `validate.py` skips that one directory (their layout is pinned by `test_weather_assets.py`).
- **Verified in the running game (engine, software GL under Xvfb, not a GPU test)**: eight native twelve-driver races over the lengths of the brief (3, 3, 5, 7, 7, 7, 9 and 11 laps; five tracks; seeded scenarios and a forced heavy rain), all 12 of 12 finished with 0 engine warnings and 0 errors, every race printing the live manager's timeline (cloudy > drizzle > light rain > rain > heavy rain and back; flurries > light snow > snow) and 125-332 splash events in the wet races; the wet races cost the field 1.6-3.1 % of its time where a dry race of the same seed exists. Twelve weather states from the real race camera, the old build beside the new one (`docs/images/weather/compare/`), plus both low tiers and ULTRA (`docs/images/weather/tiers.jpg`). Raw logs and CSVs in `build/evidence/weather-native/`, `build/evidence/weather-states/`.
- **Measured on a real GPU** (Radeon 780M, Vulkan, 1920 x 1080, HIGH, 12 s per run, old tree built from `HEAD` in a scratch worktree): dry Iron Chorus 7.53 ms old / 7.66 ms new (5 + 5 runs, inside the spread), heavy rain 8.42 / 8.44 ms, Frostfire heavy snow 7.33 / 7.09 ms; Weather 2.0 costs +0.8 ms (+10 %) in rain on Iron Chorus and nothing measurable in snow; tiers in heavy rain: PERFORMANCE 4.3, LOW 5.4, HIGH 8.4, ULTRA 10.3 ms. The benchmark opens real windows on the desktop for 15-20 s each.
- **Found and fixed while verifying with screenshots** (they are the reason the evidence is real frames and not logs): the first evidence series was invalid (three parallel captures shared one Xvfb root and overwrote each other: identical files for different states; each capture now starts its own Xvfb); the "kart in a puddle" frame was taken 8 s into the race, long after the puddle (the HUD race time exposed it; now 2.6 s after the start); the start apron of Frostfire (frost-blended road paint outside the asphalt tolerance) whitened like open ground in light snow and ended in a straight seam (the snow now uses a wider road tolerance); the wet road on PERFORMANCE and LOW was nearly black (22 % of the dry brightness; the horizon sheen now stays on every tier, about 60 %); the "before" numbers of the dry-race diagnosis in the first draft of weather.md were corrected against a 2000-seed measurement of the old tree (21-46 % precipitation, not 20-44 %).
- **Not verified, said plainly**: no human playtest of the handling and the weather feel (every tuning value is data); the weather sounds were synthesized and checked as loop and event logic, not listened to; the editable Blender scene of the snowdrifts is an unsaved scene in the open session (no `.blend` master was saved: it would have dragged the open `driver-01` production scene into the file); AI drivers do not steer around puddles (they are shared physics); HTML5 and the other platforms were not built; software-GL screenshots show shape and colour, not frame time; the 3- and 5-lap races were Headliner races bounded to that length, not the Warm-Up / Opening Act menu path; every build and run went through the `./tools/defold` wrapper, the Defold MCP server was not used (so `defold_hot_reload`, the profiler and `defold_screenshot` were not exercised).

### Second follow-up, 2026-10-19: puddles, aquaplaning, weather specialists, surfaces

Design and numbers in [weather.md](weather.md) (sections 6, 7, 14, 15). **Implemented**: the held puddle decision on all four rain tracks and the lift before unavoidable water; aquaplaning with a cornering limit and top-speed drag; `rain_skill` / `snow_skill` with seven drivers off neutral; handling measured per surface; a denser slush spray. **Built**: `./tools/defold build` exit 0 on the final tree. **Gate on the final tree** (after the last change): `./tools/validate` **exit 0** (34 min; 237 Python tests; 342 Lua files; `weather_model` 674,473, `weather_timeline` 139,363, `weather_gameplay` 1,568, `weather_isolation` 409, `weather_ai` 229, `weather_fx` 8, `weather_gpu` 676, `weather_audio` 20, `weather_dry_identity` 204, `weather_puddle_ai` 193, `weather_snow_kinds` 2,821, `weather_hydro` 24, `weather_look` 10, `weather_perf` 11, `weather_progression` 27, `weather_scenarios` 3,601,562, `weather_debug` 58 assertions), then `./tools/defold build` exit 0, `./tools/defold smoke` **PASS** and `./tools/defold input-smoke` **PASS**, one after another.

- **Tested in plain Lua**: `weather_puddle_ai` (193), `weather_hydro` (24, new), `weather_ai` (229: the skill: neutral to the last digit, master / unskilled ordering, which skill counts on which road, the shared road is untouched, the roster and its pins), `weather_gpu` (676: a puddle below the aquaplaning speed costs everybody the same, above it the same at the same speed), `weather_gameplay` (1,568, dry identity), `weather_snow_kinds` (2,821), `weather_dry_identity` (204: a dry field is still bit for bit the old race).
- **Measured**: per puddle pass (96 solo runs per variant): the water under the kart falls 25-85 % on the passes where a driver dodges; one driver alone, dry and wet, against the field (72 runs per variant): the specialists and the attackers move 1-3 % in the expected direction (weather.md section 14, the table). Handling of seven surfaces through the real controller (the table in section 6).
- **Verified in the running game (engine, software GL, not a GPU test)**: native twelve-driver races (3 laps, heavy rain / storm / wet day / rain front) 12 of 12 finished, 0 warnings, 0 errors, 62 / 52 / 36 / 27 `hydroplane` events; a real video of the game (ffmpeg on Xvfb, 12 fps, 9 s) of a kart in slush, in snow and a fast kart through rain puddles, frame sheets in `docs/images/weather/video-*.jpg`.
- **Found by measuring, not by reading**: (a) the first perception-only design made the attackers *gain* places in the wet; (b) the first kick of the aquaplaning put 21-24 wall contacts into one storm (0 without it, found with the A/B switch); (c) the first held puddle lane made Cathedral worse (+43 % water) because it was held for "almost a lap ahead"; (d) the cornering limit binds in 2-6 % of the cornering ticks for everybody, so it could not separate drivers (the AI plans at 27 m/s2 against a physical 35); (e) the native pit-lane check failed in 3 of 8 wet Razorline races, always for a kart that had finished and was on its cool-down lap, with and without the new physics (counted apart now, not hidden); (f) the first slush spray was too timid, seen only in a video, not in a still.
- **Not verified, said plainly**: no human has driven any of it (aquaplaning, the packed-snow and slush feel, the specialists are measurements and tuning data); a native re-measure of the final puddle decision over several seeds (the stand-in says -25 .. -85 %; one native Thunderforge race shows no effect); Luca and Valen do about as well as the best neutral drivers, not clearly better; the slush spray is subtle; the HTML5 build was not made; the Defold MCP server was not used for the builds, every build and run went through `./tools/defold` (`defold_api_search` found no API for friction or camera shake in 1.14.0, the physics namespace has no per-surface friction to use).

### Follow-up, 2026-10-19: the four known weaknesses

Design and numbers in [weather.md](weather.md) (sections 4-8, 11, 14, 15). **Implemented**: the editable Blender master of the snowdrifts; the AI's steering round puddles (data switch per track); a cloudy sky that reads as overcast; packed snow and slush (a thaw). **Built**: `./tools/defold build` exit 0 on the final tree. **Gate on the final tree**: `./tools/validate` **exit 0** (34 min; 237 Python tests; the weather Lua files `weather_model` 674,473, `weather_timeline` 139,363, `weather_gameplay` 1,568, `weather_isolation` 409, `weather_ai` 170, `weather_fx` 8, `weather_gpu` 675, `weather_audio` 20, `weather_dry_identity` 204, `weather_puddle_ai` **66 (new)**, `weather_snow_kinds` **2,819 (new)**, `weather_look` 10, `weather_perf` 11, `weather_progression` 27, `weather_scenarios` 3,601,562, `weather_debug` 58 assertions), `./tools/defold smoke` **PASS**, `./tools/defold input-smoke` **PASS**.

- **Blender master**: saved from the live session through MCP for Blender (`assets/blender/metal/ff-snowdrift-kit.blend`, 20 separate drifts); the session had been restarted (a default scene), so the master was **rebuilt from the shipped GLBs** (import, weld, split, 20 pieces matched to the 20 planned placements within 14 cm) and then **re-exported and compared with the shipped GLBs: all 1840 triangles match to 0.07 mm** (colours to one 8-bit step), so no runtime asset was replaced; `tests/test_frostfire_snowdrifts.py` still passes. Not verified: the saved `.blend` was not reopened in a second Blender (no headless run: project rule).
- **Steering round puddles**: tested in plain Lua (`weather_puddle_ai.lua`: limits, states, bends, road edge, offset, per-track switch, temperament) and measured twice. Stand-in, one driver alone, same seed with and without, compared **per puddle pass**: Iron Chorus -36 %, Razorline Riot -69 %, Thunderforge +/-0 %, Cathedral +/-0 % water depth x time on the passes where a driver dodged (the driver's lap time moves -1.9 % .. +2.7 % either way: line chaos, mean -0.5 % / +0.6 %). Real engine, twelve drivers, three laps, heavy rain, the dev switch `racing.ai_puddles=0` against the default: splash depth sum Iron Chorus -17 %, Razorline -30 %, Thunderforge +9 % (off there), no engine warning in six races. Four variants of the decision were measured and three dropped (deciding from the lane alone, from a corner threshold that flagged every puddle as a bend, latching the side). Not verified: it was not watched in a driven race by a person, and why Thunderforge and Cathedral do not profit is explained (the AI weaves by up to 3 m around its lane there) but not fixed.
- **Cloudy sky**: measured on the same frame (sky saturation 0.73 sunny > 0.44 cloudy > 0.38 light rain > 0.26 heavy rain) and looked at in all four quality tiers (`docs/images/weather/tiers.jpg`, compare sheets in `docs/images/weather/compare/`).
- **Packed snow and slush**: plain Lua (`weather_snow_kinds.lua`: the surface evolves as designed, the grip table is blended and bit-identical to loose snow when nothing is packed or wet, snow is never better than the wet road alone, the thaw is planned from its own stream and changes **no existing keyframe** for 300 seeds each, `weather_content.py` knows the new data), the render side (`weather_gpu.lua`: spray factor, slush flag, packed throws less), real camera (`docs/images/weather/snow-kinds.jpg`: loose, packed, slush, a kart in slush) and a **native race**: Frostfire Run, five laps, twelve drivers, forced thaw: clear > cloudy > flurries > light snow > heavy snow (snow 1.00) > warm 0.82 (road wet 0.22 > 0.69 > 0.75 capped, cover 1.00 > 0.51, slush) > cold again (wet 0.74 > 0.31, packed 0.13 > 1.00), 0 warnings, +1.4 % against the dry race of the same seed. Found by the checks: a first thaw start lay after the snow had already melted (no slush: the warm-up now starts during the clearing), melt water flooded the road to wetness 1.0 (now capped at 0.75), a thin cover bought back the water it replaced (snow is now never better than the wet road alone), `packed` is a reserved word in GLSL, and the new boolean switch in the AI block broke the weather data validation (`weather_content.validate()` returns its errors to `./tools/validate`, its own command line prints nothing, so it was found by calling it directly; it now accepts switches and per-track tables and checks every new block). Not verified: no human drove it, the packed-versus-loose handling difference is data (an arcade tuning), the slush spray is judged from still frames, and the HTML5 build was not made.

## Dynamic weather, wet racing and snow (2026-10-16)

Full design, data, measurements and tuning notes in [weather.md](weather.md). On the final tree: `./tools/validate` **exit 0** (31 min; 217 Python tests; the twelve weather Lua files `weather_model` 674,557, `weather_timeline` 90,975, `weather_gameplay` 1,568, `weather_isolation` 409, `weather_ai` 170, `weather_fx` 230, `weather_look` 10, `weather_perf` 9, `weather_progression` 27, `weather_scenarios` 2,961,242, `weather_debug` 58 assertions, plus the weather data validation `tools/validation/weather_content.py` with nine negative cases checked by hand); `./tools/defold build` exit 0; `./tools/defold smoke` PASS (4 min 42 s); `./tools/defold input-smoke` PASS. **Dry identity**: a full 12-driver dry field on Thunderforge (Headliner, seed 731), Iron Chorus (Legendary Set, seed 17) and Frostfire Run (Encore, seed 99), three laps each, in the analytic stand-in, is **bit-identical** (every lap time of every driver and every telemetry line) to the unchanged `HEAD` tree run from a scratch worktree. **Wet fields**: 168 analytic full-field races (five tracks, light / medium / heavy, 8-12 race seeds each, every race paired with the dry race of the same seed) and 60 scenario x race-length races (3 / 5 / 7 / 9 / 11 laps) all finished 12 of 12; 15 native races (real Bullet physics, three tracks, forced and seeded weather) finished 12 of 12 with no engine warning. **Cost**: 55 us of Lua per frame for twelve karts in heavy rain with no per-frame allocation; on the Radeon 780M (Vulkan, 1280x720, HIGH) heavy rain with spray costs +0.7 ms (5 %) on Iron Chorus, heavy snow +0.9 ms against the old always-on snow. **Not done and why**: no human playtest of the handling feel (every value is data); Acid Rain and the Automation Bridge were not run (source review only, see the dependency table); the Defold MCP server was not reachable in this session (`ECONNREFUSED`), so every build and run went through `./tools/defold`; the HTML5 and the other platforms were not built.

## Thunderforge integration pass (2026-10-14)

Full evidence in [thunderforge-integration-pass.md](thunderforge-integration-pass.md), section 5. Silent runs only (`ALSOFT_DRIVERS=null`), one at a time, on the final tree: static collision audit **0 / 0 / 0**; the real-engine `collision_probe.py` **365 of 365** (new: 24 `opening` trials judged by the kart's whole trace, 30 seal and link boxes) and its new destructive `--boost` variant **359 of 359** (11 plane-only crossings excused and listed; the old tree had 13 failures, two of them real: a fall off the plateau at the Furnace Cut's mouth); `lap-probe` novice 105.56 / normal 99.11 / expert 92.33 s (unchanged to the hundredth) with 0 hits and 0 recoveries, the expert takes all three cuts 3 / 3; `cut-probe` 17 scenarios (loop 10.47 s, jump 8.73 s); `pit-probe` 11 scenarios (the lane loses 3.44 s); the 12-kart field race finishes in 276.8-298.2 s with 0 recoveries and 0 hazard hits in 252 passes; `smoke` PASS; `./tools/validate` **exit 0** (202 Python tests, every Lua suite); both graphics paths ran a complete three-lap race on the real GPU (Vulkan: only the known `@render` socket line, OpenGL: 0 errors, 0 warnings); frame time on the Radeon 780M (HIGH, 1080p, old tree and new interleaved) within the +-0.4 ms noise of the APU except possibly the finale (+0.2 to +0.7 ms, 115-196 fps everywhere); model components 236 -> 239 of 256, colliders 906 -> 936 of 1400, baked triangles +6.4 %. The shared probe, run on the other four tracks, finds the same pocket beside their shortcut mouths (Frostfire Run falls off its road at 11 of 24 openings, Cathedral 5 of 18 and Razorline 2 of 12 end just beyond the barrier, Iron Chorus 18 of 18 pass): found, not fixed. Scripted bots, not human playtests.

## Cathedral Circuit integration pass (2026-10-14)

Full evidence in [cathedral-integration-pass.md](cathedral-integration-pass.md), section 6. Silent runs only (`ALSOFT_DRIVERS=null`), isolated archive `build/qa-final`, one probe at a time: static collision audit 0 / 0 / 0; `collision_probe.py` 407 of 407 PASS; destructive variant (364 trials at boost speed and steep angles) drove through nothing; Lua subset and 194 Python tests PASS; `foundation-smoke --difficulties legendary_set --laps 3` PASS (12 finish, 0 recoveries); `smoke`, `pit-probe` (11), `cut-probe` (17) PASS.

## Razorline Riot corrective gameplay pass (2026-10-13)

Full evidence, numbers and captures in [razorline-riot-corrective-pass.md](razorline-riot-corrective-pass.md) (section 8). On the final tree, from isolated archives, one run at a time: static collision audit 28 / 14 / 43 -> **0 / 0 / 0**; `collision-probe` **305 of 305** (old 286 of 286 with 25 props);
`./tools/validate` **exit 0** (194 Python tests, `RAZORLINE CIRCUIT PASS` 976 assertions); `smoke`, `input-smoke`, `polish-smoke` PASS; `cut-probe` 17 scenarios (safe loop 9.43 s, jump 7.27 s), `pit-probe` 11 scenarios (+8.93 s for the lane), `cut_gamepad_probe` 5, `pit-gamepad-probe` PASS;
`lap-probe` novice 85.62 / normal 78.23 / expert 72.17 s with 0 hits and 0 recoveries; the 12-kart field finishes three laps with 0 recoveries (11 hazard hits in 288 passes). OpenGL through the Defold MCP (`version: "1.14.0"`): a complete 5-lap race, no warning or error in the log; Vulkan (the project's engine,
RADV): 400 s of race, only the known `@render` socket message. GPU frame time (Radeon 780M, 1080p, HIGH): 91-182 fps, +-0-4 % at three of four nodes, +0.45-0.75 ms at the Core Pit exit. Scripted bots and captures; no human playtest, no physical gamepad.

## Defold 1.14.0 compatibility pass (2026-10-13)

The repository now uses Defold **1.14.0**, engine SHA
`a81dbb0478e8b73931dc2d671563204f6ac0ef82`. The previous baseline was **1.13.2**,
SHA `20692b3a510a29dde4df99401f0881bfcec1d9fb`. This is an engine compatibility
pass only. Its acceptance status is **DEFOLD_1_14_UPGRADE_BLOCKED**: the existing
HTML5 shader failure, failing native fixtures and existing Release startup errors
prevent a completely green baseline. They reproduce with the old engine and were
deliberately left outside this upgrade's scope.

### Toolchain, scope and dependencies

`tools/defold-version.json` is the single Bob/engine pin used by `tools/defold`,
`tools/defold_build.py`, packaging and the shell release scripts. Bob 1.14.0's
SHA-256 is `90da834167c21be956af2be5a2a64b2ee1e16ad980dfa99f35a6b26516958d0f`;
the downloaded `.cache/defold/bob.jar` was checked against the official archive.
Both Bob versions require Java 25; the old README's Java 21 advice was corrected.
Actual engine logs report `Defold Engine 1.14.0 (a81dbb0)`.

The repository inventory covered project/app manifests, shell/Python build and
packaging scripts, itch.io deployment, desktop/web settings, the separate
Rust/Slint launcher, render scripts, materials/shaders, input/physics settings,
documentation and handover notes. There is no checked-in CI workflow, Docker
toolchain, Defold library dependency, native extension, precompiled dmSDK library
or custom editor plugin. Bob `resolve` succeeds with zero dependency archives.
The custom desktop engine is rebuilt by Defold's build service for the existing
graphics app manifest; that is not an additional native extension. Launcher,
desktop runtime, asset and other third-party dependency versions are unchanged.

The official [1.14.0 release and breaking changes](https://forum.defold.com/t/defold-1-14-0-has-been-released/83348),
[tagged engine release](https://github.com/defold/defold/releases/tag/1.14.0) and
[shared-state/Windows migration announcement](https://forum.defold.com/t/removing-32-bit-windows-support-and-separate-lua-states/83211)
were read before the upgrade. The existing manifest also matches the
[1.14.0 editor graphics choices](https://github.com/defold/defold/blob/1.14.0/editor/src/clj/editor/app_manifest.clj).

| Breaking change | Applicability and action |
| --- | --- |
| Shared Lua state required | Already `script.shared_state = 1`; retained. GUI, GO and render scripts/modules unchanged. |
| Generational game-object handles | No native code or opaque-handle assumptions. Normal Lua left unchanged; matching native engines rebuilt. |
| Native extensions / dmSDK ABI | No project extensions or prebuilt SDK libraries to migrate. No unrelated dependency updates. |
| 32-bit Windows removal | No `x86-win32` references. Existing `x86_64-win32` packaging/configuration retained. |
| Accelerometer disabled by default | No accelerometer bindings/events; remains disabled. |
| Editor plugin resource API | No custom resource-type editor plugins; no action. |
| Native `SetRenderTarget()` API | No native graphics code; existing Lua renderer/materials/shaders retained. |
| IAC / iOS links | No IAC, URL schemes, universal links or iOS link handling; no action. |

Metal is now the engine's macOS default. The existing Metal + OpenGL manifest
compiled for both Mac architectures without edits; actual macOS device/shader QA
remains required. This pass introduces no new rendering features.

The engine's official Basis Universal and LZ4 notices changed. Their exact
1.14.0 texts and checksums were updated, with engine source URLs in the notice
registry and credits. Other notices were compared against the tagged sources and
retain their bytes. `credits.lua` and `THIRD_PARTY_NOTICES.txt` were regenerated
through the existing credits generator. The legal reader's existing label font
needed only three additional characters (`§©™`) for the new official notice;
the credits glyph audit and actual-engine legal-resource navigation then passed.
Font face, sizes, layout, artwork and game visuals were not redesigned.

### Builds and baseline comparison

All builds used fresh isolated data outputs. Evidence is ignored under
`build/evidence/defold-upgrade/{baseline,upgraded}`; archives/native engines are
under `build/defold-upgrade`. Linux/Windows packaging additionally validated the
bundle inventory, required licenses and ZIP contents. Local packages are in
`dist/defold-upgrade-1.14.0`; nothing was published.

| Existing configured target | 1.13.2 baseline | 1.14.0 result |
| --- | --- | --- |
| Linux `x86_64-linux` | Debug and Release clean builds PASS | Debug clean build PASS; Release build/bundle/ZIP PASS, including the separate OpenGL rescue engine |
| Windows `x86_64-win32` | Debug cross-build PASS | Release cross-build/bundle/ZIP PASS |
| macOS `x86_64-macos` | Debug cross-build PASS | Debug cross-build PASS, existing manifest |
| macOS `arm64-macos` | Debug cross-build PASS | Debug cross-build PASS, existing manifest |
| HTML5 `wasm-web` | Debug build FAIL | Release build FAIL: same existing GLES2 shader incompatibility |

The HTML5 error is `textureSize is not supported in ESSL 100` when compiling
`riff_stylized.fp` / `stylized_r2.glsl` in the `mika_skinned.vp` material pipeline.
The existing release settings do not exclude GLES SM100. Both engines reproduce
it; the web engine itself builds successfully, but game-resource compilation
fails. No shader rewrite or change to the supported web graphics configuration
was made. Historical successful web builds predate the current rendering pass
and do not prove that today's resources build.

`./tools/validate` passed both before and after the upgrade: 175 Python tests,
313 Lua files, the existing gameplay/track/UI/audio suites, content/license checks
and immutable source hashes. The final `./tools/defold build` also passed with
the 1.14.0 pin.

### Runtime verification

The old and new archives were executed on Linux with the existing probes. Xvfb
OpenGL selected llvmpipe; these are functional checks, not GPU performance data.
Private save profiles, null sound devices and the audio probe's isolated
PipeWire sink preserved normal user saves and silent QA. Concurrent probes used
unique Remotery ports in temporary launch wrappers; diagnostics were not disabled.

| Actual execution | Baseline and upgraded outcome |
| --- | --- |
| Intro/title/main menu, world/track selection, race spawn/countdown, pause/settings, retry, repeated collection unload/load, persistence and quit | Existing `menu_probe.py` PASS |
| Iron Chorus full race | Existing `foundation_probe.py` PASS: eight normal AI participants on Headliner, all five laps/checkpoints and finish; no production AI changes |
| Razorline Riot, Cathedral of Ash, Thunderforge (`machine_reign`), Frostfire Run | Existing `runtime_smoke.py` PASS on each: five participants, three validated laps, track loading, Bullet ground/ramp/landing checks and finish |
| Keyboard controls | `./tools/defold input-smoke`, `RIFF_INPUT_NODE=325`, PASS: start, throttle, steering, charged drift/boost, paused scenery, resume, recovery and restart |
| Finish/results lifecycle | Existing `menu_finish_probe.py` PASS: actual finished race, all three result pages, reward persistence, retry/countdown and return to track selection |
| Music, effects and engines | Existing `audio_probe.py` fixture, menu-music and full race-music modes PASS; isolated sink PCM is nonzero, zero clipped samples, lifecycle/voice checks pass |
| Credits/legal resources | Upgraded existing `shell_shots_probe.py` credits mode PASS: six sections, ten entries, every referenced legal resource, scrolling and Back |
| Switching tracks within one process | Temporary input harness PASS on both: Iron Chorus → track selection → Razorline Riot race → main menu; real collection destruction/recreation |
| Acceleration/braking | Temporary keyboard harness and inspected HUD screenshots: upgraded throttle reaches 67 km/h, then brake reduces to 2 km/h; baseline braking also slows to near standstill |
| Existing Linux OpenGL/Vulkan renderer on hardware | Both versions PASS the existing graphics probe's backend, resize and minimize/restore assertions on Radeon 780M / RADV PHOENIX; F1 and fullscreen were not retested |
| Linux Release startup | Both versions stay running on hardware. Vulkan/default fullscreen logs the same missing `@render` socket; an OpenGL display-mode reboot logs the same two Lua exceptions before reaching the title. Neither is a clean runtime PASS |
| Detailed Iron Chorus collision probe | Same failure set: 351/352 PASS; `prop_monolith_torch_2_solid0` fails in both versions |
| Default Iron Chorus smoke command | Same existing `bootstrap.script:159` assertion, `Fan did not move`; no successful smoke-command claim |

### Existing failures, warnings and limits

The failing torch trial reports the kart centre inside the solid by 1.46 m
(baseline) / 1.47 m (upgrade). Wall, other prop and jump trials pass. This fixture
contains **zero kart-versus-kart body trials**; do not infer a separate controlled
body-collision test from its name. Ordinary racers/traffic execute in the full
race probes. The identical failed trial is not a new engine regression.

The temporary desktop graphics harness captures the root window instead of an
ImageMagick client-window capture that timed out, and permits 90 seconds for
loading on the contended host. Engine/backend/resize assertions and error checks
are retained. Baseline and upgraded main-menu, race and result screenshots were
inspected; animation timing and random grid slots differ between captures. The
existing Xvfb result captures are partly clipped in both versions, so they do not
provide full result-layout acceptance; the result navigation assertions pass.

The default input fixture at node 154 also timed out before upgrading: on that
curve it loses its drift charge off-road. The existing node override selects the
long straight at node 325 and passes on both engines without changing handling,
AI, track data or assertions. The default fixture failure remains documented.
The old parallel races also reported `ERROR:PROFILER: Remotery ... 5` from a port
collision. Unique launch ports remove that harness conflict in the upgrade runs.
The audio recording tools print `Invalid non-ASCII character: 0xffffffc3` in both
versions; their recordings and assertions pass. Protected-save messages in Lua
tests are expected failure-fixture diagnostics. Normal engine menu/race/audio
probe logs contain no new Lua, shader, rendering, resource, input or physics errors.

The standalone upgraded Linux Release package was also launched on hardware with
Vulkan at its normal fullscreen setting and with OpenGL and a private profile.
The Vulkan startup in both versions logs `Could not find '@render' socket` before
loading the archive; both engines remain alive for the 20-second observation.
Desktop windows obscured those captures, so no Vulkan Release title-screen visual
acceptance is claimed. Those unrelated desktop captures were removed. The engine
error was not suppressed.
Forcing the OpenGL initial window mode to differ from the
saved/default setting exercises the existing display synchronization/reboot path.
Before that restart, `input_router.lua:113` indexes missing `nav`, and
`navigation.lua:83` indexes missing `self` (called by `controller.script:88`).
The unchanged controller `init()` returns after requesting the reboot, before
creating navigation state. An isolated **1.13.2 Release** build reproduces the
same two exceptions at the same lines and subsequently reaches the same title.
The existing probes disable display synchronization, so their successful results
do not cover this failure. It remains an unresolved production lifecycle issue,
not a new 1.14.0 compatibility change. Release engine logs are written to
`log.txt`; empty stdout alone is not evidence of a clean console. The fullscreen
launch was observed, but active-monitor coverage was not measured by this pass.

Windows/macOS runtime, HTML5 browser runtime, physical controllers, human audio
listening/handling acceptance and the editor UI were not tested. macOS cross-build
success does not verify Metal on a Mac. Full gameplay/visual equivalence is not a
claim of pixel-identical animated frames or representative frame-rate performance.
No gameplay parameters, renderer/shader code, physics/input configuration, track
geometry or source assets were changed by this pass. Pre-existing uncommitted
track work was preserved and excluded from the upgrade diff review.

### Changed files and diff review

The complete diff was reviewed. A SHA-256 snapshot taken before the upgrade
confirms that only the following 26 files changed; all other captured files retain
their bytes. Generated build/evidence/package/cache files are ignored. Temporary
input and capture harnesses stayed outside the repository. `git diff --check`
passes. Concurrently committed pre-existing track work was preserved.

| Files | Required change |
| --- | --- |
| `tools/defold-version.json` | Single 1.14.0 version, engine SHA and verified Bob SHA-256. |
| `tools/release/build.py` | Comment identifies 1.14.0's unchanged fixed HTML5 template path. No packaging logic changed. |
| `assets/licenses/defold/sources.json` | Tagged 1.14.0 notice provenance; only Basis/LZ4 notice hashes changed. |
| `assets/licenses/defold/NOTICE-basisuniversal.txt`, `NOTICE-lz4.txt` | Exact notices shipped by the new engine. |
| `game/content/credits.json` | Defold legal-guidance URL points to the new tag. |
| `game/content/credits.lua`, `THIRD_PARTY_NOTICES.txt` | Existing generator updates only engine provenance and notice hashes. |
| `game/ui/fonts/hud_label.font` | Three glyphs needed to display the new official notice. |
| `AGENTS.md`, `docs/qwen-rules.md` | Current engine instructions use the single new version. |
| `README.md` | Editor/Bob version, Java 25 requirement and migration evidence link. |
| `docs/3d-asset-standard.md`, `docs/architecture.md`, `docs/defold-editor-automation.md`, `docs/live-update.md`, `docs/releases.md`, `docs/repository-guide.md` | Existing development/build guidance names the current engine. |
| `docs/audio.md`, `docs/music.md`, `docs/save-migrations.md` | Current audio engine updated; old source/probe evidence explicitly retained as historical. |
| `docs/ci-release.md` | Current Bob version in the existing HTML5 path documentation. |
| `docs/graphics-backends.md`, `docs/graphics-verification.md` | Current pin and macOS default; original hardware evidence remains dated and links to this pass. |
| `docs/handoff.md`, `docs/verification.md` | Migration decisions, real evidence, existing blockers and untested limits. |

For a later dedicated pass only: evaluate cubemap render targets/environment
reflections, the new dmSDK SSBO rendering possibilities, and Bullet body-ID debug
access. None is implemented here.

## Original vertical-slice baseline

Verified on 2026-10-02: Linux x86_64, Defold 1.13.2
(`20692b3a510a29dde4df99401f0881bfcec1d9fb`), Java 25, Blender 4.5.3 LTS,
Lua 5.4 shared-library test runner, OpenGL/Bullet under a private Xvfb display.

## Final checks

- Full Blender asset rebuild passed. Mesh and Bullet scene derive from the same
  revised track JSON. Processed GLBs retain vertex colors and `Surface` material.
- `./tools/validate` passed: 31 original gameplay/input assertions, 27 polish
  assertions, five Python validation tests, 28 runtime Lua files, world/track schema,
  asset manifest, licenses and immutable source checksums. The deterministic fixture
  finishes all five AI-controlled racers in 62.07 simulated seconds.
- `./tools/defold build --cache /tmp/kart-tools` passed. All final engine probes also
  rebuild the archive before execution, covering Lua, models, shaders, GUI and collision.
- `./tools/defold smoke --cache /tmp/kart-tools --probe-timeout 600` passed on the
  actual engine: five racers completed three validated laps in 62.1833 simulated
  seconds, with 30 boost-pad entries, 15 ramp launches and 15 landings.
  See `../build/evidence/runtime.log`; the finish screenshot shows position, time
  and best lap. All four opponents finish the main circuit.
- `./tools/defold input-smoke --cache /tmp/kart-tools` passed actual keyboard
  injection: race start, acceleration, charged drift/release boost, pause/resume,
  recovery with preserved checkpoint state, and restart. See `../build/evidence/input.log`.
- `./tools/defold polish-smoke --cache /tmp/kart-tools` passed: the probe physically
  drives the raised Solo with ordinary controller inputs in 3.0833 simulated seconds,
  verifies its 22 Groove reward without checkpoint credit, then verifies paid Amplify
  activation and expiry. See `../build/evidence/polish.log`. Its resource supply and
  placement are explicit opt-in test fixtures, disabled in normal play.
- Screenshots in `../build/evidence` were inspected for current resources,
  silhouettes, road readability, camera, effects and HUD. Evidence/build artifacts are
  ignored. The wrapper now uses fresh archives: an old bundled `game.dmanifest`
  previously masked newly built loose resources.
- Semgrep passed three repository-specific rules on 89 files with zero findings.
  Rules cover unsafe Python deserialization/shell invocation and gameplay shell calls.
  This bounded lane does not replace resource, physics or license validation.

## Regression coverage

Checkpoint tests reject skipped finish, reverse/out-of-order/out-of-width crossings
and require every gate for three laps. Recovery cannot grant checkpoint credit.
Controller tests cover acceleration/max speed, all drift tiers, airborne/off-road
release cancellation, reverse, surface slowdown, jump/gravity/landing and contacts.
Polish tests cover capped Groove, tiny-hop rejection, paid Remix state/resource checks,
pause/expiry/restart, ordered Solo traversal, reverse/skipped gates, falling, timeout,
once-per-lap rewards and off-road terrain beneath its elevated deck.

Schema tests reject invalid routes and checkpoint bypasses. License checks reject
changed source hashes and unknown/missing metadata. Asset fingerprints detect stale
track geometry or Blender builder/prop changes.

## Historical rendering measurements and limitations

At the original pass, the combined static environment was 15,652 triangles (1.05 MB GLB); each adapted kart
is 3,052 triangles. The 18-object opaque effect pool adds at most 360 triangles,
no physics or dynamic lights. There are five moving kart bodies; route/road/barrier
colliders were static. These are historical measurements, not artistic quotas or a
measured target-GPU frame rate. Current policy is in [art-style.md](art-style.md).

This workstation was heavily CPU-contended during software rendering. Headless probes
use bounded extra fixed-step catch-up and a larger frame-time clamp; normal play
keeps the project defaults. The longer timeout changes only the probe's wall-time
allowance. Do not infer production frame rate from this host's test duration.

Human handling/Solo balance, camera comfort, physical gamepads, target-GPU performance,
other platforms and the Defold editor workflow remain unverified. The original looping
riff demonstrates music hooks; it is not a finished layered soundtrack. Current Linux
runtime/build checks do not update the older `dist/bundle` distribution automatically.
See `handoff.md` for safe tuning work and stronger-model tasks.

## Iron Chorus track production pass — 2026-10-02

This later pass preserves the existing 96-node racing layout, eight ordered gates,
AI line, ramp, pads, Solo traversal, handling and camera. Blender 5.2.0 LTS and the
connected Blender MCP authored ten original reusable modules; the Wall of Sound
was reused without rebuilding. Each module passed the skill scene validator and
asset report, closed-topology/transforms/origin checks, GLB structure/bounds checks
and import round-trip. Front, side, three-quarter and gameplay-distance views are
regenerated under `build/evidence/art-quality/metal/<asset>/`; historical measurements
remain in the kit README. Old source-directory review output was removed during cleanup.

The production environment has 124,212 triangles, 293,491 exported vertices and
one mesh/primitive/Surface material in a 10,883,828-byte GLB. Static bodies total
281, including four new simple Solo support boxes; five moving kart bodies and
the existing 18-object opaque effect pool are unchanged. No decorative machinery
physics, textures, transparent effects or dynamic lights were added. One static
primitive limits environment submissions, but draw calls and target-GPU frame
rate were not profiled. The larger scene needs hardware performance playtesting.

Validation passed 31 gameplay assertions, 27 polish assertions and 12 Python tests.
New coverage includes Lua serialization of hyphenated kit keys, art-zone/kit/skyline
schema, Solo support box separation from both driving surfaces, and configurable
Solo/Amplify presentation channels. Full asset rebuild and actual Defold archive
build passed. Graphical smoke completed all five racers over three validated laps
in 62.1833 simulated seconds, with 30 boosts, 15 jumps and 15 landings. The real
Bullet Solo probe completed in 3.0833 seconds, awarded 22 Groove without checkpoint
credit, and verified paid Amplify activation and expiry. Input code was unchanged;
the earlier keyboard probe remains the input evidence.

Chase-camera screenshots were inspected for the grid, Furnace Run, stage launch,
backstage, Solo approach, Amplifier Straight, Final Riff and finish approach.
Checkpoint-based smoke capture is opt-in and does not add labels to normal play.
`build/evidence/solo.png` shows the waveform gates and clear deck, while
`amplify.png` shows the existing paid effect. Amber fixtures react to chorus energy;
magenta fixtures emphasize SOLO and Amplify. Cool sky/fog, service silhouettes,
paneled barriers and continuous road-edge ribbons replace the empty prototype look.

Evidence: `build/evidence/runtime.log`, `polish.log`, zone PNGs and
`iron-chorus-production-report.json`. Sources remain hash-verified and no external
assets were introduced. Human driving comfort, target hardware performance and a
finished section-synchronized soundtrack remain open checks.

The final barrier review removes coplanar orange/steel cap faces while preserving
their 1.5 m silhouette and collision envelope. Both sources were saved through
Blender MCP, revalidated, re-exported and baked into the circuit. The targeted
Semgrep lane passed three rules on 12 changed authoring/validation/bootstrap files
with zero findings.

## Iron Chorus rebuild — 2026-10-07

Iron Chorus was rebuilt from scratch twice in one day (layout, kit, lighting, routes, tests) and then reworked into a ring around
the Main Stage with dense stands, an LED-wall stage and a crate-slalom shortcut; see [worlds/iron-chorus.md](worlds/iron-chorus.md)
for the design, the measured lap table and the performance counters. Evidence below was produced on this Linux host under
Xvfb/llvmpipe (software rendering, not a GPU test) with bots, not humans.

- `./tools/validate`: PASS (134 Python tests, 266 Lua files, registry-wide `tests/tracks.lua` with 1175 assertions over five
  tracks, `tests/iron_chorus.lua` with 448 press/shortcut/guitar/jump/recovery assertions, `tests/lap_budget.lua`: novice 79.6 /
  normal 73.3 / expert 59.1 s, Amp Cut -1.92 s, Backstage Cut -2.23 s). Old limits were adapted, not removed: lap length
  900-2600 m (was 900-1500), model capacity 256 (was 192), collider budget 1400 retained (the circuit uses 901 static boxes plus
  five karts), smoke timeout 600 s (was 180 s) because a three-lap race is about 220 s of race clock.
- `./tools/defold build`, `smoke` (five drivers, three valid laps, first-lap screenshot per section), `input-smoke` (keyboard
  drive, charged drift, pause/resume, recovery, restart), `polish-smoke` (real-Bullet Amp Cut traversal and paid Amplify),
  `coop-smoke`, `menu-smoke`, `menu-gamepad-smoke` and `foundation-smoke` (5/6/8/10/12 racers, zero recoveries) and
  `hud-shots --cases live` (intro, countdown, race HUD) all PASS. A `smoke --track razorline_riot` confirms the other tracks.
- Real-engine lap probe (3 laps, parked field): novice 79.70 s, normal 73.23 s, expert 59.01 s (Riff Score 29834), Amp Cut
  71.38 s, Backstage Cut 70.98 s, sloppy Backstage Cut 75.46 s (hits a crate, route fails), sloppy Amp Cut 75.35 s, all with
  zero press hits and zero recoveries. Evidence in `build/evidence/lap-probe.json`.
  The probe found two real defects the pure-Lua harness cannot see: a crate placed relative to the weaving route line instead of
  the corridor centre (the bot drove into it) and a Backstage Cut mouth so wide that ordinary main-road traffic started and
  failed the route every lap. Both are fixed (`tests/test_validation.py` now pins the crate geometry against the corridor centre).
- Profiler (`racing.profile_dump=1`): see the performance section of the track doc. Not verified: human lap times, controller
  feel on physical hardware, GPU frame time.

## Iron Chorus V4 (2026-10-08)

Quality, art, layout and gameplay pass on Iron Chorus only (the four other tracks are unchanged; their data and build manifests are
byte-identical apart from the shared component registration of the new `flame-core` model). Evidence was produced on this Linux
host under Xvfb/llvmpipe (software rendering) with bots and a virtual gamepad, never with a human, and was repeated after the clean-up
with identical results.

- `./tools/validate`: PASS (137 Python tests including `tests/test_containment.py`; 274 Lua files; `tests/iron_chorus.lua` 484
  assertions with the overpass; `tests/offtrack.lua` 14; registry-wide `tests/tracks.lua` 1175; `tests/lap_budget.lua`: novice 85.2 /
  normal 78.0 / expert 63.7 s). The V4 challenge calibration moved two test fixtures (`tests/foundation.lua`,
  `tests/garage_model.lua`: Riff 23000 -> 24000, above the new 23300 threshold).
- `./tools/defold build`, `smoke` (five drivers, three valid laps, 0 script/resource errors in the engine log), `input-smoke`,
  `polish-smoke`, `menu-gamepad-smoke` (real Linux driver through uinput) all PASS.
- Real-engine lap probe (3 laps, parked field): normal 77.99 s, expert 63.75 s, Amp Cut only 76.18 s, Backstage Cut only 75.70 s,
  novice 85.23 s, sloppy Amp Cut 79.51 s, sloppy Backstage Cut 92.48 s. No press hits and no recoveries except the sloppy Backstage
  bot, which has no reverse logic and sits against the face of crate 2 until the stuck rule resets it (4 recoveries; `stuck=3.0`,
  `off=0.0`, `outside=0.0` in `LAP_PROBE_RECOVERY`, so it is the stuck rule, not the off-track watchdog). Table: `worlds/iron-chorus.md`.
- Containment: `tests/test_containment.py` (flood fill from the start line, walls inflated by the kart radius, zero reachable cells
  outside the road band, and a negative case that finds the leaks when the corridor-mouth seals are left out) and `tests/offtrack.lua`
  for the runtime fail-safe.
- Visual review from the chase camera (`tools/render_audit/capture.py`, 15 final shots in `build/evidence/art-benchmark/v4-final`;
  shortcut interiors in `build/evidence/route-shots` via `./tools/defold lap-probe --profiles route:backstage_cut --shots`). Found
  and fixed: z-fighting speaker membranes, a pocket beside the corridor mouths, a featureless black Main Stage rear, hall equipment
  intersecting the corridor wall. Master check: `validate_anime_assets.py` re-exports all 27 changed or new masters, 27/27 match
  their runtime GLB, no warnings.
- Probe additions (opt-in, not used in normal play): `lap-probe --shots` takes screenshots inside every route the bot enters, and the
  lap probe prints `LAP_PROBE_ROUTE_ENTER` and `LAP_PROBE_RECOVERY` (position, stuck time and off-track timers of the previous frame).
- Not verified: human lap times and handling, physical gamepad feel, GPU frame time (the draw-call and triangle counters in
  `worlds/iron-chorus.md` are V3 numbers; the V4 chunks are heavier, see below), and audio.

Heavier scene, not yet profiled: the V4 stands carry about 33k triangles each in the near field, the Main Stage 31k and the chunks
more props than V3; the old rule applies (measure with `racing.profile_dump=1` on a GPU before reducing anything).

## Iron Chorus V5 final polish and freeze (2026-10-08)

Release polish on the V4 layout, then frozen (see `worlds/iron-chorus.md`, "V5 final polish" and "Benchmark for the other tracks"). Evidence on this
Linux host under Xvfb/llvmpipe (software rendering) with bots and a virtual gamepad, never a human; the final chain ran once after the last code change.

- `./tools/validate`: PASS (137 Python tests; `tests/iron_chorus.lua` 552 assertions including the new gate-integrity set for all 17 gates;
  `tests/foundation.lua` 94 including the record layout revision; registry-wide `tests/tracks.lua` 1175). The presentation validator's default model
  limit (192) was stale against `game.project` (256) and failed two Python tests once the circuit grew past 192; it follows the project now.
- `./tools/defold build`, `smoke` (five drivers, three valid laps, 255.2 s race clock, 0 script/resource errors), `polish-smoke`, `input-smoke`,
  `menu-gamepad-smoke`, `coop-smoke` and `foundation-smoke` (grids of 5, 6, 8, 10 and 12, every racer finishes, 0 recoveries) all PASS.
- Real-engine lap probe, parked field, 3 laps: normal 77.99 s, novice 85.23 s, expert 63.75 s, Amp Cut 76.18 s, Backstage Cut 75.70 s, sloppy Amp Cut
  not rerun, sloppy Backstage Cut 95.7 s (5 stuck-rule resets). Identical to V4 to the hundredth for every clean profile.
- **Real defect found by the 8-kart field and fixed:** one kart finished 72 s behind the field because it was bumped across the Speaker Jump gate plane
  between two steps and the gate check never saw the crossing, so it drove a full extra lap. After the fix the grid-of-8 spread is 11.2 s, like the other
  grids (10.7-16.1 s). The earlier probe numbers were not affected (parked field). See the V5 section of the track page.
- Profiler (`racing.profile_dump=1`, chase view, software GL): 111 draw calls at the grid, 153 at node 110, 140 at node 335 (HUD included; the V4 numbers
  in the same run were 105 / 138 / 140, within what the four dumped frames vary by); 180 model components, 1287 game objects, 875-894 MB process
  memory, Lua heap 6-9 MB, `Sim` 9.5-11.5 ms per frame. Circuit 1.392 M triangles (V4 1.382 M, +0.78 %), 1015 static colliders (unchanged).
  Frame time and FPS on a real GPU are **not measured**; nothing was reduced because nothing was measured to be too slow.
- Visual review: 12 chase-camera captures from grid to finale at fixed review nodes (`tools/render_audit/capture.py --node`), before and after. Checked:
  stage, arena, canyon, overpass, deck, forge, backstage, ramp, flight, landing, finale; flames, chevrons, floating props, supports, repetition, light.
  Crowd, stands, Main Stage, amp canyon, forge and backstage needed nothing and were not touched.
- Jump: pure-Lua kart model sweep over 14-30 m/s, three lanes, +-0.06 rad entry error, pad, drift and Amplify boosts. Both ramps launch from every
  speed and lane; a 0.06 rad error on the 5 m wide risk ramp misses it (the intended risk); no run recovers or hits a wall unless boosted past the
  plateau. Not a substitute for a human run.
- Not verified: a human lap, camera comfort over the overpass and the jump from a human hand, physical gamepad feel, GPU frame time, audio, Windows.
  Crowd animation, controller and co-op were exercised by the suites above only; the crowd is a measured design (every fan a person), not a measured
  readability test with players.

## Iron Chorus V6: layout alignment and pit lane (2026-10-10)

Evidence on this Linux host under Xvfb/llvmpipe (software rendering) with bots and a virtual gamepad, never a human. `validate`, `build`, the pit probes, `smoke`, `input-smoke` and the lap probe ran before and again after the final cleanup (obsolete chunk files,
test exports) with identical results; `polish-smoke`, `foundation-smoke` and `coop-smoke` ran once, before it, on the same generated data.

- `./tools/validate`: PASS (149 Python tests; `tests/iron_chorus.lua`, the new `tests/iron_chorus_pit.lua` and `tests/iron_chorus_exploit.lua`, `tests/foundation.lua`, `tests/tracks.lua`; the pace check reads novice 85.8 / normal 78.1 / expert 68.2 s).
  `./tools/defold build`, `smoke` (five drivers, three valid laps), `input-smoke`, `polish-smoke`, `coop-smoke` and `foundation-smoke` (headliner field of 8, three laps) PASS.
- Real-engine lap probe, parked field, 3 laps (`./tools/defold lap-probe --track iron_chorus`): normal 78.19 s, novice 85.83 s, expert 68.48 s, Amp Cut 76.34 s, Backstage Cut 75.74 s,
  sloppy Backstage 84.40 s (never enters the corridor), pit lap (`pit:010`) 79.13 / 83.37 / 80.23 s; 0 recoveries and 0 wall hits in every profile; 0 accidental Backstage entries by the normal and the novice bot.
- Pit lane, `./tools/defold pit-probe --track iron_chorus`: 11 of 11 scenarios (full lane at 22 and at 14 m/s, an imprecise analog stick, the racing line past the entry, a late-braking driver, reverse driving, a cut into
  the pocket, a cut into the bay counter, straight on out of the last corner, a recovery in the lane, and a **four-kart convoy** on the AI pit line: all four inside the lane for 16.3 s, 0 recoveries, 2 kart contacts);
  lane 15.98 s against 7.87 s on the racing line over the same gates (+8.1 s). `pit-gamepad-probe` (virtual pad through the real input path): 15.5 s through the lane, 0 walls, 0 recoveries.
- Checkpoints: the lane credits gates 18, 1 and 2 exactly once, a reverse lane run credits nothing, a skipped gate or a wall cut earns nothing; the pit respawns return to the lane without credit.
  `tests/test_containment.py` flood-fills the plan view and proves the pit walls and mouth seals close the lane (without them it leaks).
- Profiler (software GL, field of 12, `racing.profile_dump=1`): peak 200 draw calls at the pit entry, median 56-172, `Sim` 4.0-5.9 ms, 866-898 MB, 1.494 M triangles (V5 1.392 M), 1108 static colliders (V5 1015) + 12 karts,
  229 of 256 model components (details in `worlds/iron-chorus.md`, "Performance").
- In-engine screenshots (`build/evidence/art-benchmark/ic-final`, not tracked): top-down (`showcase-8.png`), start grid, entry, lane, bays (two), speed-limit end, merge, exit straight, arena, finale, Amp Canyon, Guitar Bridge overpass and neck, forge, backstage, Speaker Jump.

**Defects found by this work and fixed:** the normal bot drifted into the Backstage Cut on every lap because the fork gate stood 10 m behind the corridor mouth (a latent V5 issue; gate now 15 m ahead); the jump ramps shortened to fit the first layout
broke the 12 % grade limit (restored 54 / 52 m); the lane tail leaked into the infield (barrier sealing now covers pit openings); the pit-probe start stood under a raised deck (it starts at road height now);
a first convoy run passed although no kart used the lane (the competitive race AI ignores a hand-assigned route; the probe now uses the legacy route-following AI and requires every kart to be inside the lane); and the shared
`seal_mouths` change leaked into Razorline Riot's generated data (found by `./tools/validate` as a stale `track.json`; the pit sealing is opt-in now and Razorline's data is byte-identical again).

**Not verified:** human play (lap feel, pit entry from a human hand), a physical gamepad, GPU frame time, audio; the layout match is a measure against a schematic minimap, not a survey; the expert bot is 0.5 s above the old 1:08 "very good" mark
(its band since the boost cap of 2026-10-09 is 65-72 s); the pit lane has no speed limit, stops, service or AI use, a bay count of 12 was not tried, and the other four tracks were not re-driven (their generated data is unchanged except for the
hash of the shared builder file `circuit_features.py` in their build manifests).

## Iron Chorus gameplay pass (2026-10-13)

The collision, trap, shortcut, ramp, pit lane and world-life pass over `iron_chorus` ([iron-chorus-gameplay-pass.md](iron-chorus-gameplay-pass.md), section 8 has the full table). Evidence on this Linux host: scripted bots under Xvfb (software rendering), a Defold-MCP OpenGL session, the debug engine on Vulkan on the real GPU (AMD Radeon 780M) and a release-variant build; never a human hand or a physical controller.
Only the Iron Chorus data changed (the other four tracks' generated files are untouched); shared code that changed: `native_animation.lua` (a negative `speed` turns the right way, which also fixes one prop of the Cathedral and three of Thunderforge), `life.lua` (`local_axis`, hazard-bound entries), `fx.lua` (emitter budget), the hazard `flame` cue, and the validators and probes named in the pass document. Run on the final tree after the cleanup, from a clean isolated build.

| Check | Result |
| --- | --- |
| `./tools/validate` | PASS (exit 0): 313 Lua files, 185 Python tests (`IronChorusAuditTest` 9), `tests/iron_chorus.lua` 781 assertions, pit 77 and pit-exploit 29, `tests/fx_budget.lua` (mutation-checked: fails with the old module and with a zero tail) |
| static collision audit | before: 134 barrier gaps, 40 nodes with holes in the raised road, 37 ghost footprints; **after: 0 / 0 (37,941 samples) / 0** |
| real-engine `collision-probe` | before 351 of 352 (a torch); **after: PASS, 373 trials** (263 wall incl. joints, 70 prop, 4 body, 36 jump) |
| `smoke --track iron_chorus` | PASS: five drivers, three valid laps, `WORLD_MOTION_PASS`, `WORLD_TRAVEL_PASS` |
| `foundation-smoke --difficulties legendary_set --laps 3` | PASS: 12 racers, 0 recoveries, `FOUNDATION_HAZARDS total_hits=0` of 9 hazards |
| `lap-probe` normal / Amp Cut / Backstage Cut / pit:010 / expert | 78.53 / 76.49 / 76.08 / 82.22 / 68.48 s, 0 hits, 0 recoveries (old tree 78.19 / 76.34 / 75.74 / 81.80 / 68.48; the figure is the mean of laps 2 and 3) |
| `pit-probe`, `pit-gamepad-probe`, `polish-smoke`, `input-smoke` | PASS (11 pit scenarios: lane 15.98 s against 7.87 s on the racing line) |
| frame time, real GPU, 4 nodes, Vulkan and OpenGL, 1920x1080 HIGH | old tree 6.3-9.7 ms median, new tree 6.0-10.0 ms: within the noise of a 12 s window (table in the pass document) |
| emitter warnings, full-grid Vulkan race, HIGH | before 26 in 150 s, **after 0 in 200 s and in 330 s** |
| release variant | builds, starts on Vulkan, stays on the title (release ignores the `racing.*` developer options); the race itself ran on the debug engine |
| Not verified | Windows, macOS, HTML5; physical gamepads; human laps; GPUs other than the Radeon 780M |

## Thunderforge gameplay pass (2026-10-13)

The collision, hazard, shortcut, pit lane and world-life pass over `machine_reign` ([thunderforge-gameplay-pass.md](thunderforge-gameplay-pass.md), [handover-track-4.md](handover-track-4.md) section 8). Evidence on this Linux host under Xvfb (software rendering, scripted bots, silent) and, for frame time, on the real GPU; never a
human hand or a physical controller. Layout, gates, the routes' and ramps' numbers did not change; the shared builder (`build.py`, `circuit_masonry.py`) did, so all five tracks were rebaked and the chunk GLBs of the four others came out byte-identical (only their build manifests changed).

| Check | Result |
| --- | --- |
| `./tools/validate` | PASS (exit 0): all Lua suites, 175 Python tests (`ThunderforgeAuditTest` 6 of them, the mutation check that the audit finds the old defects included). `tests/thunderforge_circuit.lua` 920 assertions (the hazard block: seven hazards at four spots, on the beat grid, clear of every gate and respawn, a telegraph of a second or more, more than 4.4 m free, the burst never solid, the hammer pair down together under 12 %; the steel ramp lanes), `tests/hazards.lua` 1450 (the `burst` kind: live only at its threshold, the hiss harmless, a hit costs speed once and kicks sideways, a kart in the air is not hit) |
| static collision audit (`collision_audit.py`) | before: 142 barrier gaps over 0.6 m (max 2.35 m), 199 nodes with holes in the raised road (125,557 samples), 145 ghost footprints; **after: 0 / 0 (123,368 samples) / 0** |
| real-engine `collision-probe` | before: 191 of 193 (the risky Hammer ramp at 28 and 30 m/s touched a wall); **after: PASS, 311 trials**: 129 wall, 105 corner joints (a kart at 22 m/s aimed at the joint of two barrier pieces), 18 pit wall, 9 corridor wall, 4 prop, 4 ramp body (cheek), 12 jump runs, 30 shoulder runs. The probe itself had to be fixed twice (it crashed on a track without cheeks; a 1.6 m connector is not a wall) |
| real-engine `lap-probe` (parked field, three laps, legacy calibration driver) | novice 105.56 s, normal 99.11 s, expert 92.33 s (documented before: 105.48 / 98.83 / 92.16, so +0.08 / +0.28 / +0.17 s: the mitre, the cheeks and the AI's lane changes around live hazards); **0 hits, 0 recoveries**; the expert takes all three routes 3/0 each. The calibration in `foundation/tracks.json` is updated |
| real-engine `foundation-smoke` (12 racers, `legendary_set`, modern AI, 3 laps) | PASS: all 12 finish in 276.8-299.9 s (spread 23.1 s), **0 recoveries for every driver**, ten of the twelve take a route (nine the Furnace Cut, one the Broken Bridge); 0 AI ticks on lane-only ground. Wall contacts were not counted |
| real-engine `smoke` (five drivers, three valid laps) | PASS |
| real-engine `cut-probe` | PASS, 17 scenarios (the Broken Bridge: clean jump, a deliberate fall at 10 and 14 m/s recovered, the AI) |
| real-engine `pit-probe` | PASS, 11 scenarios (lane, slow, noisy driver, late braking, reverse, pocket, garage, corner, AI convoy, recovery); the lane loses 3.44 s against the racing line (expected 3-14 s, as before); no wall contact in the driving scenarios |
| budgets | colliders 1103 -> 906 of 1400; model components 220 -> 236 of 256 (life 99 -> 115); baked chunk triangles 558,872 -> 564,044 (+0.9 %), objects 4,176 -> 4,466 |
| frame time, A/B (real GPU: Radeon 780M, Vulkan, debug engine, 1920 x 1080, HIGH, 12 s per spot with the kart driving, `benchmark.py` + `racing.review_node`; the old tree built from `HEAD` in an isolated directory, runs alternated) | start 121.7 -> 116.4 fps (median 8.12 -> 8.57 ms), bridge 118.3 -> 114.4, cliff 112.1 -> 109.2, forge 115.0 -> 114.2, hammer 115.7 -> 111.5, pit 120.1 -> 118.4 fps; p95 11.5-13.3 ms on both. **-0.7 to -4.4 % fps, +0.2 to +0.45 ms median**: about the noise of the method, no spot slower than 109 fps |
| captures | the mouths, the Hammer ramps, the steam column, the hammer in two phases, the arc, the rockfall, the pit lane from above and the merge markings (`docs/thunderforge-gameplay/`; before and after at the same nodes), 22 audit captures at fixed nodes round the lap (`build/evidence/art-benchmark/audit1/`) |

**What the captures found** that no probe could: the pit wall and the hall's wall panels stood across their lines (the collision was a separate, continuous wall behind them); the mouths were a dark rectangle laid over the road; the ramps were flat wedges; the steam jet is a thin pale pillar from the chase camera (a full 6 m column, see `docs/thunderforge-gameplay/tf-steam-column.jpg`); and the review kart ignores `racing.review_speed` when the autoplay AI drives it, so hazard phases have to be caught with several captures.

**Errors of my own along the way** (kept here because they cost time): a `pkill -f` pattern that also matched my own shell (killed my command; use pids), `git stash` around a capture that did not need it (the capture reads the built archive, not the tree; the stash was popped intact), a first pit lane with a shallow swing that the 110 % rule rejected (scanned and reverted instead of loosening the
rule), a merge that ended on the plane of the gate 3 and cost the lane its credit (caught by `tests/thunderforge_pit.lua`), a Python comment character in a Lua file (caught by the build), and a model budget exceeded by three components (cut back, see the report).

**Not verified:** a human lap (the 4.4 m free beside each hazard, the S the hammer pair forces, the steam kick), a physical gamepad, audio by ear (the steam, spark and thud cues use existing sounds and were checked as events), the frame time at every spot of the lap (six spots), Windows and macOS.

## Cathedral Circuit gameplay pass (2026-10-12)

The collision, trap and world-life pass over `cathedral_of_ash` ([worlds/cathedral-of-ash.md](worlds/cathedral-of-ash.md), [handover-track-3.md](handover-track-3.md) section 12). Evidence on this Linux host under Xvfb / llvmpipe (software
rendering), scripted bots, silent; never a human hand or a physical controller. Frame time was measured on the real GPU (below). The layout, gates, routes, ramp data and the pit lane did not change; the four other tracks were rebaked
(the shared builder and `track_geometry.py` changed) and their 87 chunk GLBs came out **byte-identical** from the rebake (compared by checksum).

| Check | Result |
| --- | --- |
| `./tools/validate` | PASS: 313 Lua files, all Lua suites, 169 Python tests (`tests/test_collision_audit.py` 8, `tests/test_polish.py` 12). `tests/cathedral_circuit.lua` 1278 assertions (traps, beat grid, gates and respawns, ramp lanes, bot lap 98.1 s), `tests/hazards.lua` 836, `tests/competitive_ai.lua` 153 |
| static collision audit (`collision_audit.py`) | 0 barrier gaps over 0.6 m, 0 nodes with holes in the raised road (134,885 samples), 0 ghost solids. The same audit with the mitre switched off finds 83 gaps (max 1.42 m) and 217 nodes with holes; without the debris boxes it finds 4-6 ghosts (the mutation check of the test) |
| real-engine `collision-probe` | PASS, 249 trials: 161 wall (a kart driven into the barrier at every kind of spot, none gets through), 24 prop, 8 ramp-cheek (from outside, aimed at the cheek), 56 jump |
| real-engine `lap-probe` (parked field, three laps, legacy calibration driver) | novice 109.98 s, normal 100.64 s, expert 92.21 s (documented before the pass: 109.9 / 100.6 / 92.7); **0 hits, 0 recoveries, 0 wall impacts** over 4 m/s in all three; the expert takes the Cloister Cut and the Broken Gallery 3/3; the driver now takes the Ruin Gap and Bell Tower normal ramps by itself |
| real-engine `smoke` (five drivers, three valid laps) | PASS, 6 jumps and 7 landings, 93 boost pads |
| real-engine `foundation-smoke` (12 racers, `legendary_set`, modern AI, 3 laps) | PASS: all 12 finish in 271.7-298.1 s (spread 26.4 s; 41.5 s in the polish pass), **0 recoveries**, 8 wall contacts in the whole race (5 on the Ruin Gap cheeks by two drivers, 3 on the barrier at the finish line, none costing a recovery), 12 of 12 take the Cloister Cut |
| real-engine `cut-probe` | PASS, 17 scenarios, unchanged: clean jump 8.50 s against the safe loop 10.25 s (gain 1.75 s), a deliberate fall at 10 / 14 m/s costs 4.70 / 3.22 s |
| real-engine `pit-probe` | PASS, 11 scenarios; the lane loses 9.62 s against the racing line (as before) |
| frame time (real GPU: Radeon 780M, Vulkan, debug engine, 1920 x 1080, HIGH, 12 s per spot with the kart driving, `benchmark.py` + `racing.review_node`) | nave start 159.7 fps (median 6.25 ms, worst frame 25 ms), apse 150.9, cloister 150.5, rubble falls 168.7, gargoyle jets 160.6, Bell Tower approach 178.6 fps (worst frames 12-21 ms). The pass before (2026-10-11) measured 152 / 143 / 145 / 136 fps at the start, apse, cloister and Bell Tower; the spots are not identical, so read this as "no regression", not as a delta |
| captures | Ruin Gap and Bell Tower approaches with the repaved road, the warning bands, the stone ramp bodies and the jump gate with its lanterns (`build/evidence/art-benchmark/final2/`) |

**What the field race found** (the lap-probe and smoke are blind to it, they run the legacy AI on fixed lanes): with the first version of the pass 4 of 12 drivers lost about 100 s a race wedged against the box over the fallen
blocks of an arch gate, and almost every driver brushed a ramp cheek end at 25-35 m/s. Fixes: the blocks were cut from `cath-arch-gate-b` (a box there was right for the model and wrong for the road), and the AI plans its
lane change for a stone ramp 3.4 x speed ahead instead of a fixed 55 m (`special.lua`); a driver that does not take a ramp keeps to the strip beside the planks (`navigation.ramp_lane`).

**Errors of my own along the way** (kept here because they cost time): the first ramp cheeks sat on the lane of the legacy calibration driver and cost it 4 s a lap; a `git checkout` of `special.lua` to remove debug prints also threw away the
uncommitted corridor recovery of the earlier pass (restored from the diff that was on screen, verified line by line against it); `test_polish.py` asserted a bobbing-only crowd and was updated to the three bounded kinds
(bob, jump up to 20 cm, rock up to 3.4 degrees) because the new terraces jump and rock on purpose.

**Not verified:** a human lap (the 2.3 m of centre line between the cheeks of a twin ramp in particular), a gamepad, the Windows and macOS builds, the sound of the bell, the rubble and the jets by ear
(events and asset checksums only), the other four tracks against `collision_audit.py` (the same defects very probably exist there), and a rebuild of the sources in `assets/source` (never touched).

## Final track polish (2026-10-12)

The last pass over all five tracks ([final-track-polish.md](final-track-polish.md)). Evidence on this Linux host under Xvfb / llvmpipe (software rendering), scripted bots, **silent** (`sound.device=null` and `ALSOFT_DRIVERS=null`; the
sink-input count of PulseAudio did not change while the engine ran); never a human hand, a physical controller or a GPU. All five tracks were rebaked (`./tools/assets build --track <id>`, the builder and the landmark data changed).

| Check | Result |
| --- | --- |
| `./tools/validate` | PASS on the rebaked data (312 Lua files, all Lua suites, 161 Python tests incl. the 12 of `tests/test_polish.py`). Run again after the last AI change (`tests/competitive_ai.lua` with the three new corridor assertions): all Lua suites PASS, and the Python suite passes (161) on an idle machine; during that second run `test_graphics.test_software_rescues_once_then_warns_nonfatally` failed once (`unknown` instead of `software`) while profile runs and Xvfb engines were running in parallel; it passes alone, in the first full run and in a re-run of the whole suite, so it is load-dependent, not a regression |
| `tests/test_polish.py` | wear deterministic and on the asphalt; blocked nodes (pads, ramps, route mouths, pit mouth) stay clean; the pit floor uses the racing asphalt; crowds, flags and windsocks stand clear of the road, every route and the pit lane; the crowd animation is a bounded bob; model-component budget; **no big solid prop stands in the way without collision and none stands on the asphalt** |
| mutation check | the new AI assertions fail on the old `special.lua` |
| real-engine `smoke` (five drivers, three valid laps) | PASS on all five tracks |
| real-engine `pit-probe` | PASS, 11 scenarios, on all five tracks (the lane loses 3.4-9.6 s against the racing line: Iron Chorus 8.11, Cathedral Circuit 9.62, Thunderforge 3.44, Razorline Riot 7.26, Frostfire Run 8.93) |
| real-engine `cut-probe` | PASS, 17 scenarios, on Razorline Riot, Cathedral Circuit, Thunderforge and Frostfire Run |
| real-engine `lap-probe` (parked field, three laps) | the documented times reproduce to the hundredth, 0 hits, 0 recoveries: Iron Chorus 85.83 / 78.19 / 68.48 s (novice / normal / expert), Razorline Riot 85.63 / 78.26 / 72.18, Cathedral Circuit 109.88 / 100.61 / 92.73, Thunderforge 105.48 / 98.83 / 92.16, Frostfire Run 106.00 / 99.79 / 91.42; every route taken by the expert (Frostfire: High Road, Hellfire Leap and Glacier Cut 3/0 each) |
| real-engine `foundation-smoke`, 12 racers (`legendary_set`, 7 laps) | all 12 finish on all five tracks with **0 recoveries** (Iron Chorus: 16 before the corridor fix, 0 after; finish spread 73.7 -> 43.8 s); finish spread Razorline Riot 27.9 s, Cathedral Circuit 41.5, Thunderforge 44.7, Frostfire Run 44.6; 12 of 12 take a route on every track (the Razorline field ran before the AI fix, it has no corridor) |
| `input-smoke` (Iron Chorus, keyboard) | PASS |
| captures | chase camera at 14-17 nodes per track before and after, Xvfb software rendering at 1280 x 720; the pairs in `docs/final-polish/` |

**Chunk geometry** (the baked static triangles, `circuit-report.json`, before -> after): Iron Chorus 1.490 -> 1.493 M, Razorline Riot 1.805 -> 1.814 M, Cathedral Circuit 0.391 -> 0.425 M (+8.8 %), Thunderforge 0.493 -> 0.531 M, Frostfire Run 0.491 -> 0.497 M. The animated terraces are
life entries (8.0-9.7k triangles each: Cathedral Circuit 14, Thunderforge 8, Frostfire Run 14, Razorline Riot 4; thinned and slowed by the `crowd` quality share and the 280 m prop reach). New colliders (static boxes of 1400, engine cap 1536): Iron Chorus +37 (1128 -> 1165), Razorline Riot +17 (1155 -> 1172), Cathedral Circuit +5 (1382 -> 1387),
Frostfire Run +3 (1042 -> 1045), Thunderforge 0 (1103).

**Engine counters, before -> after** (`racing.profile_dump=1`, four frames at one crowd-heavy review node per track with five karts driving, software rendering, a baseline archive built from the commit before this pass and run
with the same engine; the camera moves 100-200 m during the four frames, so read ranges, not single values): Iron Chorus finale (node 350) draw calls 151-193 -> 156-193, memory 854 -> 853 MB (no crowd was added there);
Razorline Riot finale (340) 102-132 -> 123-154, memory 1051 -> 1060 MB; Cathedral Circuit gallery (252) 50-68 -> 60-95, 567 -> 604 MB; Thunderforge start (4) 50-72 -> 50-86, 595 -> 630 MB; Frostfire Run start (6) 69-73 -> 74-97,
590 -> 619 MB. Submitted model vertices at the same nodes grow by up to 0.5-0.6 M where a terrace is in view and are unchanged elsewhere. So the people cost about 10-40 draw calls and 15-35 MB where they are on screen;
the `crowd` quality share and the 280 m prop reach thin them on the lower tiers. A GPU frame time was **not** measured.

**Found by the audits and fixed** (details in the polish doc): the pit floor seam; big solid props in the way without collision and props standing on the asphalt (the High Road merge portal, the Glacier Cut mouth crystals, the
backstage gear, the crest towers); the empty surroundings of Thunderforge; spectators that did not read as people; and **the AI pinned in the Backstage Cut** (16 recoveries in the 12-kart race, pre-existing, found only because the
field race counts recoveries by position).

**Not verified:** a human lap, a physical gamepad, GPU frame time (the numbers above are not a GPU result), the Windows and macOS builds, and the crowd animation on screen in motion (the captures are single frames; the
bob is a 7.5 cm vertical oscillation covered by the shared `world_life` test). The grandstands of Iron Chorus and Razorline Riot were not rebuilt.

## Razorline Riot V2.1 polish (2026-10-09)

Art-only pass over the V2 lap (see `worlds/razorline-riot.md`, "Polish pass V2.1"). Evidence on this Linux host under Xvfb/llvmpipe (software rendering) with
bots and a virtual keyboard, never a human. The chain below ran once on the final state, in a clean `git worktree` of `HEAD` plus only the Razorline files, so
the unrelated working-tree changes of another session (Garage UI) could not influence it.

- `./tools/validate`: PASS (137 Python tests; registry-wide `tests/tracks.lua` 1186 assertions, Razorline pace bands unchanged: novice 85.0, normal 78.0, expert 69.5).
  The presentation validator's model budget holds: 114 life entries + 19 chunks + 98 = 231 of 256 model components (V2: 200).
- `./tools/assets build --track razorline_riot` (headless Flatpak Blender, rebuild only, no modelling), `./tools/defold build`: PASS.
- `smoke --track razorline_riot` (five drivers, three valid laps, 0 script/resource errors, `WORLD_LIFE_READY 114 visuals`, `WORLD_MOTION_PASS mounted fan rotation
  changed in engine`), `input-smoke` (keyboard, start node 12) and `polish-smoke` (Solo traversal and paid Amplify on the Catwalk) PASS;
  `foundation-smoke --difficulties headliner,legendary_set` (8 and 12 AI karts, three laps) PASS.
- Real-engine lap probe, parked field, flying lap 2 of 2: normal 77.95 s, expert 69.47 s; **identical to the V2 numbers to the hundredth**, 0 hazard hits, 0 recoveries,
  Catwalk 2/0 for the expert and 0/2 (entry missed, no penalty) for the normal bot, as in V2. The pit presses, the shortcut and the gates were not touched.
- Visual review: 20 chase-camera captures per round (`tools/render_audit/capture.py --track razorline_riot --node name=NODE:SPEED`) over six rounds: grid, arena, three in
  the alley, breakneck, three on the bridge, the descent, four in the pit, catwalk, two on the ring, two in the finale, finish. Rounds fixed: the bridge parapet blocked the
  sightline (lowered 3.4 -> 2.7 m), a black gothic factory dominated the bridge exit (module removed), crowd colours read as confetti (calmer wardrobe), flat red panels on the
  light span (slim pennants), the speaker towers never got placed because the start straight wraps over the finish line, the portal was a black mass (rebuilt) and
  spanning props near the Catwalk mouth were routed through `route_clear`.
- Geometry: 1.541 M triangles in 14 node chunks plus ground and four far quadrants (V2: 1.484 M, +3.8 %); the arena chunk went down 24 %, the bridge chunks up 95-237 %
  (the point of the pass), the far quadrants up 36-209 % (skyline variety). 630 landmarks (V2: 342), 114 life entries (V2: 83). 0 new colliders (decorations carry none).
- **Software-render frame time, measured, not explained:** with `racing.benchmark=1` at fixed review nodes (1280x720, llvmpipe, host load average 8-14 from other
  processes, so absolute numbers are inflated and noisy) V2 vs V2.1 median frame time: arena nodes 6 / 22 / 62 +29 % / +38 % / +25 %, node 110 +14 %, node 186 +6 %,
  Catwalk 232 -3 %, ring 295 -11 %. The arena result reproduced three times in repeated and interleaved runs, although that chunk has 24 % *fewer* triangles; reverting
  the far quadrants or the arena chunk to V2 did not change it. The cause is not identified (not vertex count; estimated, not profiled: the per-frame light-pool sort over about 90 anchors is far too small to account for it).
  This is a CPU-rasterizer number, not a GPU result: frame time on a real GPU is **not measured**, and nothing was reduced because nothing was measured to be too slow there.
  First thing to check on a GPU: the arena start straight.
- Not verified: a human lap, camera comfort at the new bridge portals, a physical gamepad (the keyboard and the virtual-gamepad menu probes ran; no gamepad drove a lap),
  GPU frame time, audio (`audio-smoke` was not rerun: no sound ids or ambience zones changed), Windows. Crowd readability is judged from captures, not tested with players.

## Razorline Riot Round 4: pit lane (2026-10-09)

Pit lane infrastructure (see `worlds/razorline-riot.md`, "Pit lane"). Evidence on this Linux host under Xvfb/llvmpipe (software rendering), scripted bots, a virtual uinput gamepad and a virtual keyboard, never a human
hand or a physical controller. The tree also carries another session's uncommitted AI, UI and credits work (see the cut-probe note below); the engine probes below ran sequentially on a quiet host, after the last asset rebuild.

- `./tools/validate`: PASS (305 Lua files, 134 Python tests, both Lua bundles incl. the registry-wide `tests/tracks.lua` 1186 assertions over five tracks, the new `tests/razorline_pit.lua` 77 assertions and the new
  `tests/test_pitlane.py` 10 negative / positive validator cases). Mutating the data makes the tests fail as intended (a gate span removed: "credits gates ..."; a span shrunk to the road: gate 1 not credited).
  The shared builder files changed (`build.py`, `generate.py`, `circuit_features.py`, `track_geometry.py`), so every track's build manifest was stale: the other four tracks were rebuilt
  (`./tools/assets build --track iron_chorus --track cathedral_of_ash --track machine_reign --track frostfire_run`); their chunk meshes came out **bit-identical in content** (positions, normals, colours, indices of
  all 47 changed GLBs equal the committed ones; only the container bytes differed), so their committed GLB bytes were restored and only their `build-manifest.json` files changed.
- `./tools/defold build`, `smoke --track razorline_riot` (five drivers, three valid laps, 0 script/resource errors), `input-smoke` (keyboard), `polish-smoke`: PASS. Model budget 128 life entries + 19 chunks + 98 = 245 of 256 components
  (the removed pit-side arena pylons freed six animated flames).
- **Pit probe, real engine, 10 scenarios** (`./tools/defold pit-probe --track razorline_riot`, each expectation in `tools/validation/pit_probe.py`), all PASS: the lane lap credits gates 22-23-24-1-2 exactly once with one lap, 0 recoveries and 0 wall
  contacts (22 m/s and 14 m/s, and with a steering weave imitating an imprecise analog stick); the racing line credits the same gates; a late-braking pass of the entry at 26 m/s on the racing line touches nothing; the lane driven backwards
  credits nothing; a kart aimed across the road-side pit wall into the pocket, into the counter wall of the bay row, or straight on out of the last corner is stopped by the wall (and ends in the lane / on the road, without credit); a crash in the lane
  followed by the recover key returns to the lane without credit. **The lane is slower by geometry alone:** the same pilot at the same speed cap needs 21.83 s between gates 22 and 2 on the lane against 12.90 s on the racing line (loss 8.93 s;
  the brief's rough target is 5-10 s); no braking fields, timers or speed hacks.
- **Controller probe** (`./tools/defold pit-gamepad-probe`): a uinput virtual Xbox pad is the only input (Defold's real joystick driver and the game's own deadzone / curve); a Python pilot drives the racing line to the entry, the whole lane and the racing line after the exit
  with left-stick X and the two triggers at about 25 Hz: PASS (gates 22-23-24-1-2 credited once, 1 lap, 0 recoveries, 0 wall contacts, 21.4 s through the lane). This is a virtual pad, not a physical controller or a human hand.
- Lap probes (engine, parked field, three laps, normal wall time 223-262 s each): normal 78.26 s (laps 79.35 / 78.28 / 78.23, unchanged by the lane: the baseline in the Polish 3 notes is 78.08 s), expert 72.18 s, catwalk route-only 75.71 s (3/3 completions),
  and the AI on the pit line: `pit:010` (lane on lap 2 only) laps 79.35 / 83.95 / 80.03 s, `pit:111` (lane on every lap) 85.02 / 85.70 / 85.70 s, 0 recoveries, 0 hazard hits, three laps counted and finished. Lap 2 of `pit:010` ends on the timing line inside the lane,
  so the lane's tail (after the line) is part of lap 3: both laps together cost +7.4 s against the racing line. The expert figure is **not** a regression of this work: the pure-Lua pace printed by the very first `./tools/validate` run of the session, before any change, was already expert 72.2 s
  (the tree has another session's uncommitted AI changes; the Polish 3 note's 68.92 s predates them).
- AI separation: `tests/razorline_pit.lua` records 0 ticks of a flying lap on lane-only ground; `./tools/defold foundation-smoke --difficulties headliner,legendary_set` (8 and 12 AI karts, three laps, real engine): both PASS and a new counter in `game/main/foundation_probe.lua` (now an assertion) records **0 ticks of any AI kart on lane-only ground** in both races: the AI never turned into the lane.
- Visual review (`tools/render_audit/capture.py`, chase camera and `racing.showcase` 7 overviews, 30 captures in five rounds): blockout (collision and floor only), the first dressing, the polish round, and two final rounds. Rounds fixed: the entry board stood behind the ring's
  driftwall (moved into the pit wall pocket behind the fork, past the gantry's pylon), the painted bay numbers read mirrored (the engine shows data-right on screen-left), a crew platform overlapped the start gantry's speaker tower (moved clear), the lane floor had no
  guidance (centre dashes, numbered service boxes, chevrons), the south run was an empty field (scaffold crowd towers, banners, masts), the crew figures were blocks (rounded limbs, pads, helmets, headsets), the garages had flat roofs and plain backs (roof furniture, ribs, louvres, door, pipe), a sign had overlapping text.
- Geometry: 1.802 M triangles in 14 node chunks plus ground and four far quadrants (the Polish 3 note: 1.794 M, net +0.4 %: the 167 placed pit modules add about 177,000 triangles, the lane footprint removed the arena's pit-side stands and pylons, about 170,000);
  the largest chunk is now `c14_finale` with 284 k (it was about 167 k before the lane; the arena chunk is 268 k). 785 landmarks (167 pit); 1155 static colliders of the 1400 budget (+145: pit walls, floor slabs, four gantry boxes).
- **Software-render frame time (CPU rasterizer under Xvfb, one autoplay kart for 15 s per run, `racing.benchmark=1`, 1280x720, two runs, median of medians; not a GPU result, noise up to 25 %, no A/B against a pre-lane build because the
  Polish 3 state exists only in the working tree):** pit mouth and south run 128 ms, pit bays and tail 117 ms, start straight / arena 106 ms, knife alley 115 ms, razor bridge 149 ms, core pit 108 ms, riot finale 152 ms. Driving the pit lane lies in the same band as the other busy
  parts of the lap and is not the heaviest. The measured cost of the lane is geometry, not draw calls: the dressing is baked into the existing node chunks (no new model component), and the net triangle count is +0.4 % against the Polish 3 note. Frame time on a real GPU is **not measured**; nothing was reduced
  because nothing was measured to be too slow there. First things to check on a GPU: chunk `c14_finale` (284 k triangles, start straight with the garage row) and the arena chunk (268 k).
- **`cut-probe` (existing Catwalk Cut jump probe): 9 of 13 pass, 4 fail on a label, not on physics, and not because of the pit lane.** `slow`, `too_slow`, `offset_l` and `offset_r` end with the outcome `failed:recovery` where `tools/validation/cut_probe.py` expects `failed:deck` or `recovery`.
  Cause: an uncommitted edit of `game/main/runtime.lua` from another session (`runtime.respawn` now emits `special_route_failed{reason="recovery"}`; it is not in HEAD). Proof: with that single line neutralised, the same four scenarios pass with identical numbers
  (take-off 10.1 / 14.0 m/s, landing, air time, impact, end position and wall counts equal to the failing run) and only the label changes to `recovery`. The line was restored afterwards; `cut_probe.py` was not changed (it belongs to that change: its expectation should also accept `failed:recovery`).


- Not verified: a human lap through the lane, camera comfort in the narrow part from a human hand, a physical gamepad, GPU frame time, audio (no lane-specific audio exists), Windows / HTML5, split-screen co-op in the lane (the lane is 8 m wide, four karts fit abreast, but no co-op race was driven through it).

## Razorline Riot Round 5: final polish, validation and freeze (2026-10-10)

Audit, two fixes, new probes and the freeze (see `worlds/razorline-riot.md`, "Round 5"). Evidence on this Linux host under Xvfb/llvmpipe, scripted bots and a uinput virtual gamepad, never a human hand or a physical controller.
The tree also carries other sessions' uncommitted AI, UI and credits work; every number below is from the whole working tree.

- **Audit** (`tools/render_audit/capture.py`, chase camera at 60 review nodes over all seven sections, the pit lane from entry to exit, every stage of the shortcut by `--route`, `racing.showcase` 5 / 6 / 7 from the side, from below and from above): no placeholder, no floating or
  clipping object, no unfinished transition. Two real defects: the shortcut mouth announcing the route to every kart on the safe loop (found in `foundation-smoke`, not on a picture) and the pit-lane floor z-fighting with the road. Both fixed (below).
- `./tools/validate`: PASS (13 min; 134 Python tests, `tests/tracks.lua` 1186 assertions over five tracks, `tests/razorline_cut.lua` 71 (was 49; adds the safe-loop and entry assertions, mutation-checked: removing `confirm_gate` fails it), `tests/razorline_pit.lua` 77,
  the new `tests/razorline_exploit.lua` 37 (mutation-checked: a bidirectional gate crossing fails it), `tests/iron_chorus.lua` 552). Razorline pace bands 85.6 / 78.3 / 72.2.
- Shared modules: `circuit_features.py` is hashed into every track manifest, so the four other tracks were rebuilt headless; all 47 changed GLBs have identical positions, normals, colours and indices to the committed ones (checked with a GLB reader, only the material's
  `roughnessFactor` 0.5 / 0.65 differs, a headless-Blender default) and their committed bytes were restored: only the five `build-manifest.json` files changed. Iron Chorus' meshes are untouched.
- Clean build: `./tools/defold build --output build/clean-r5` (an isolated QA archive, built from nothing): PASS, and the final probes ran against that archive.
- **Final probes, real engine, clean archive:** `cut-probe` 17 of 17 (adds the timed scenarios: safe loop 9.43 s, clean jump 7.27 s, a deliberate fall 13.90 s / 11.70 s), `pit-probe` 10 of 10, `smoke --track razorline_riot` (five drivers, three valid laps), `input-smoke` (keyboard),
  `polish-smoke`, `coop-smoke` (its five-track tour included; it passes with the lane and the shortcut in place, but no co-op race was driven through the lane or the jump). Before the last rebuild, on the same code: lap probes (normal 78.26 s, novice 85.63 s, expert 72.18 s with 3 of 3 shortcuts, route-only 75.71 s, `pit:010` laps 79.35 / 83.95 / 80.03 s, no recovery, no hazard hit),
  `pit-gamepad-probe` (21.38 s through the lane, 0 walls), `cut_gamepad_probe.py` 5 of 5 (Knife Alley plain / drift / imprecise stick, the jump plain / imprecise stick: 0 walls, 0 recoveries, `deck_offroad` 0), `foundation-smoke` (8 karts headliner, 5 laps, and 12 karts legendary set, 7 laps: all finish,
  0 recoveries, 0 hard resets, **0 route failures** (16 before the fix, in each race), 0 ticks on lane-only ground, 27 of 27 shortcut attempts completed and 46 of 46 jumps landed in the 12-kart race, finish spreads 25 s and 28 s with no straggler).
- Iron Chorus (frozen, shared runtime path `routes.step` changed): `smoke` on the clean archive PASS (five drivers, three valid laps), `tests/iron_chorus.lua` 552 assertions in `./tools/validate`.
- Pure-Lua check of the fix over ten fields (seeds 731 and 17, five difficulties): route failures 0 in all, attempts and completions only where the bots' shortcut competence allows (warm-up and opening act: none, legendary set: 7 of 36 opportunities per race, all completed).
- **Profile (software rasterizer; `racing.profile_dump=1` at the review node of each area, median of four dumps):** simulation 3.4-4.8 ms, draw calls 50 (finale) - 116 (pit), 196 model components, 1.8 M triangles in 14 node chunks plus ground and four far quadrants, 1155 colliders of 1400,
  about 1.0 GB; Iron Chorus at its review node: 3.3 ms, 74 draw calls, 810 MB. Software frame times (50-102 ms against 53 ms at Iron Chorus' node) are not a GPU result.
- **Not measured:** GPU frame time (`benchmark.py` on the desktop session, Vulkan and OpenGL, reported 1 fps for every scene including Iron Chorus: an idle / vsync-throttled session; discarded), a physical gamepad, a human lap or jump, camera comfort from a human hand, audio, Windows / HTML5.

## Razorline Riot Polish 3 (2026-10-09)

Shortcut with a risk jump, new crowd and grandstands, Core Pit chains, material lift (see `worlds/razorline-riot.md`, "Shortcut: OVERDRIVE DECK" and "Polish pass 3"). Evidence on this Linux
host under Xvfb/llvmpipe (software rendering), bots and a virtual keyboard, never a human. The final chain ran in a clean `git worktree` of `HEAD` plus only the Razorline Polish 3 files
(another session had uncommitted AI, UI and credits work in the main tree; its files were not part of the evidence). The host load average was 11-17 from other processes.

- `./tools/validate`: PASS (138 Python tests incl. the new route-ramp validator cases; registry-wide `tests/tracks.lua` 1186 assertions, Razorline pace bands 85.2 / 78.1 / 68.9; the new
  `tests/razorline_cut.lua`: 49 route structure, jump, speed, angle, checkpoint-credit and AI assertions). Model budget: 134 life entries + 19 chunks + 98 = 251 of 256 components.
- `./tools/assets build --track razorline_riot` (headless Flatpak Blender, rebuild only), `./tools/defold build`: PASS. The twelve new modules and the re-lit V2 / V2.1 modules were modelled / re-exported
  in the live Blender session through the MCP (no generator scripts); validated by `./tools/validate` (licence registry, build manifest, GLB geometry freshness).
- Real-engine jump trials, `./tools/defold cut-probe --track razorline_riot` (13 scenarios, each expectation in `tools/validation/cut_probe.py`): 10 and 14 m/s fall short into the pit and
  are recovered; 18, 22, 25 m/s and a boosted 25 m/s clear the gap (flight 1.2-1.3 s, landing impact 10.4-11.5, no wall contact on a completed route); a heading error of 0.12 rad misses the deck
  (`failed:deck`), 0.04 rad and a late steer input are forgiven; a lateral error of 2.5 m at the fork loses the mouth. All 13 PASS.
- `smoke --track razorline_riot` (five drivers, three valid laps, `WORLD_LIFE_READY 134 visuals`, 0 script/resource errors), `input-smoke` (keyboard), `polish-smoke` (Solo traversal incl. the jump,
  paid Amplify; its Groove expectation now adds the AIRTIME reward of a route ramp), `foundation-smoke --difficulties headliner,legendary_set` (8 and 12 AI karts, three laps; 8/8 and 11/12 take the shortcut,
  1 recovery in the 12-kart race) PASS.
- Lap probes (engine, parked field, flying lap 2 of 2): novice 85.17 s, normal 78.08 s, expert 68.92 s (catwalk 2/0), route-only 75.43 s (2/0; reproduced to the hundredth in a repeat run). One earlier
  route-bot run reported flying laps of 54.9 / 56.1 s with one recovery and no route entry, about 20 s faster than every other run, which would mean a skipped stretch. It took **788 s wall
  clock** for the lap against 150-210 s for every other profile and rerun (another session was running its own probes on the host), and it did not reproduce in three reruns (75.43 s each time; the
  pure-Lua harness gives 76.85 / 75.60 s with all 24 gates credited in order, and the `LAP_PROBE_GATE` lines of a rerun show every gate of the lap in order). The most likely cause is
  tunnelling through a thin barrier at a very low frame rate (the headless probes allow up to 8 fixed steps, about 3 m at 25 m/s, between contact checks); that is a property of the software-render probe on
  an overloaded host and was not proven here. Rule for these numbers: a lap probe counts only with a normal wall time. `lap-probe` now prints one `LAP_PROBE_GATE` line per credited gate so a skipped stretch shows up at once.
- Visual review (`tools/render_audit/capture.py --track razorline_riot --node ...` / `--route name=route:metres`, chase camera, plus `racing.showcase` 5 / 6 / 7 from the side, from below and from above):
  arena, alley (three views), bridge (three), the descent, core pit (four), the fork, every stage of the shortcut (mouth, climb, ramp, flight, landing, descent, from above, from the side, from below), the ring (two),
  the finale (two) and the grid, in four rounds. Rounds fixed: the first shortcut had no gate, aprons or clear mouth (SHORTCUT gate, steel aprons, a keep-out cone for chevrons, pylons and Core Pit walls),
  the loop hid the deck from the road (the loop bulges outward), the ramp and climb floated (trestles), the landing was a plain slab (torn rim), the crowd read as confetti (weighted wardrobe), the V2.1
  kit was near-black (material lift: 26 % to 4 % near-black vertices), the Core Pit had no hanging machinery (chain rigs), the gate mast stood on the barrier (moved 11.5 m out).
- Colour fix after user feedback ("the surroundings look emptier than before"): measured, the new stands had 95 % near-black metal against 22 % in V2.1 and a paint brightness of 0.31 against 0.57. Cause: bmesh colour layers are sRGB bytes decoded by the exporter (kit README, "Colour pitfall"). All 12 new modules were re-encoded and re-exported, terraces made warm sand and the crowd wardrobe brightened; old / new were captured from identical chase-camera and overview positions (arena, alley, ring, finale, fork, shortcut) and the new build now reads brighter than V2.1. Only colours changed: geometry, collision and every probe result above are unaffected; a game build and 4 capture runs loaded the new GLBs without errors.
- Geometry: 1.794 M triangles in 14 node chunks plus ground and four far quadrants (V2.1: 1.541 M, +16 %); 641 landmarks (V2.1: 630), 134 life entries (V2.1: 114); 1043 static colliders of the 1400
  budget (V2.1: 1029; +14: the four pit wall boxes, the route ramp and the extra route deck segments).
- **Software-render frame time (CPU rasterizer under load, not a GPU result):** A/B against the V2.1 build at nine fixed review nodes (`racing.benchmark=1`, 1280x720, two repetitions, median of medians):
  node 8 +20 %, 24 +3 %, 56 +3 %, 108 +33 %, 190 -3 %, 296 +7 %, 358 +13 %, the two jump views (route 40 / 70) -12 % / -9 %. The numbers are noisy (repetitions of the same node differ by up to 25 %), the
  trend follows the +16 % triangles and the denser crowd (stand-e/-f carry 14 k triangles against 11 k). Frame time on a real GPU is **not measured**; nothing was reduced because nothing was measured
  to be too slow there. First things to check on a GPU: the arena start straight (stands e / f, 29 + 27 instances) and the bridge (node 108).
- Not verified: a human lap or a human jump, camera comfort over the ramp and the landing from a human hand, a physical gamepad, GPU frame time, audio, Windows. Crowd readability and the "does the shortcut read at
  a glance" question are judged from captures, not tested with players.

## World life and starter roster (2026-10-02)

See `docs/iron-chorus-world-life.md` for the implemented sky/background, ambient motion,
separate driver/kart configuration, new validated assets and final game evidence.
At that historical pass: 150,016 triangles; 83 model components; 281 static + five kart bodies.
This pass adds no decorative collision or dynamic lights.

## Rendering audit — Defold 1.13.2 (2026-10-02)

- `./tools/validate`: PASS, 34 gameplay assertions, 27 polish assertions,
  motion/roster checks, original source/license hashes, 24 Python tests including
  native pause/resume/range lifecycle and bounded editor HTTP failure cases.
- `./tools/defold build`: PASS on the pinned Bob/engine; legacy/native/PBR subset
  projects also compile and run. No main-project library dependency was added.
- `./tools/defold smoke --probe-timeout 600`: PASS; five drivers finish three
  validated laps in 62.05 simulation seconds, 30 boost hits, 15 jumps/landings;
  mounted fan rotation changes in engine. Chase-camera screenshots reviewed at
  Furnace, Stage and Final Riff with the new cubemap; road edges remain readable.
- `./tools/defold input-smoke`: PASS, actual keyboard start/acceleration/drift boost,
  pause/resume including frozen native scenery, recovery/restart. The probe now
  releases steering after drift initiation instead of holding full lock until
  charge telemetry arrives, which could collide with a barrier on software hosts.
  Kart-controller behavior was not changed to accommodate the test.
- Opt-in single-sample postprocessing/halo: built, ran and screenshot inspected;
  remains disabled because it sacrifices normal MSAA. Native lighting remains
  opt-in. GPU adoption/performance acceptance is still pending.
- Frame JSON/log/screenshot evidence: `build/evidence/render-audit/`; methodology,
  measurements and reversible switches: `docs/rendering-audit-1.13.2.md`.
- No physical gamepad or running Defold editor was available. Adapter behavior and
  editor-client mock tests passed; live hardware/API certification is not claimed.

## Startup resource budget — 2026-10-03

- Reproduced startup exhaustion at 1024 resource slots; the build graph has 1081
  nodes. `game.project` now sets `resource.max_resources=2048`.
- `./tools/defold build --cache /tmp/kart-tools`: PASS.
- `./tools/defold run --cache /tmp/kart-tools`: reached the ready screen under Xvfb,
  remained running without resource/script errors, and was stopped after capture.
  Screenshot/log: `build/evidence/resource-fix-normal-run.{png,log}`.
- `./tools/defold smoke --cache /tmp/kart-tools --probe-timeout 600`: PASS; five
  drivers completed three validated laps in 165.8500 simulation seconds, with 91
  boost events and 14 jumps/landings. Runtime screenshots were inspected.
- `./tools/validate`: FAIL on an existing track/layout mismatch at
  `solo_production_gate_1` and `solo_production_gate_2`. Separately, 34/35 Python
  tests passed; collision clearance fails for `solo_production_gate_1_right`.
  Track geometry and generated assets were not changed by this configuration fix.
- The engine web-server error still occurs during successful startup and smoke;
  it is separate from the resource exhaustion.


## Rendering 2.0 (2026-10-10)

| Check | Result |
|---|---|
| `./tools/validate` | PASS: 312 Lua files, 149 Python tests; new `tests/graphics_quality.lua` (232 assertions), `tests/display_mode.lua` (21), `tests/look.lua` (37), `tests/settings_model.lua` (44), `tests/test_graphics.py`; re-run after the last generator and shader changes: PASS |
| `./tools/defold smoke --probe-timeout 600` | PASS (five drivers, three valid laps, software rendering) |
| `input-smoke`, `polish-smoke`, `menu-smoke`, `settings-smoke`, `settings-hud-smoke`, `coop-smoke` | PASS (the first `input-smoke` failed on a real defect, native scenery moving while paused, fixed in `life.lua`) |
| first launch fullscreen, windowed choice persists, no second restart | PASS end-to-end in the real engine (Xvfb with real key input); real X11 desktop: window 3072x1920 at 0,0 on a RandR-scaled panel |
| AUTO on a real GPU | PASS: 147 s soak, 3 changes, no oscillation; overloaded ULTRA run settles at the tier minimum |
| Tracks 3-5 | load, race, render (real GPU captures and the co-op five-track tour); no art changes |
| Not verified | Windows, macOS, HTML5 fullscreen; physical gamepads; human laps; GPUs other than the Radeon 780M |

Screenshots: `docs/rendering-2-0/` (`iron-before-*` / `iron-after-*`, `riot-before-*` / `riot-after-*`).

### Shortcut / glitch pass (2026-10-10, after the first owner review)

Both tracks were driven node by node (every 15th racing-line node, all three shortcuts in five to six positions) on the real GPU and compared with
the original renderer built from `00479aa`. Findings: the Iron Chorus shortcut corridors were flat black wedges and the Backstage hall a pale pink
box (already so in the original, not improved by the first Rendering 2.0 pass) -> corridor asphalt is now diamond plate and the hall an interior
(darker, warmer); the Core Pit road showed a bright reflection blob of the light pool (new in Rendering 2.0) -> reflection reduced and clamped; the
big cyan landing fields are identical to the original (intended Groove landing zones). The dark band at the top of the Razorline bridge entry is the
underside of the bridge arch cross beam passing the chase camera (also in the original). A first grating style also matched the dark infield floor and
was removed again for Razorline (`tests/look.lua` guards the look tables; a broken look once disabled both upgraded tracks at runtime).
Screenshots: `docs/rendering-2-0/iron-*-08/09/10-*-cut.jpg`.

Second owner review: a scaffold stood on the Guitar Bridge approach. Cause: the Amp Canyon exit gateway gantry (ground level, 22.7 m tall) was left under the
overpass deck by the V6 layout. A plan-view audit of all props of both tracks against elevated road (`tools/` ad-hoc script, not kept) found only this one
case (Razorline's `descent_wall_*` stand beside the descending bridge by design). Fixed by `gateway_node()` (node 125 -> 122) and an asset rebuild.
