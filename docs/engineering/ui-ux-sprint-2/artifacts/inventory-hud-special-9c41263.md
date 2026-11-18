<!-- Paket 00, Rohinventar (Stand main @ 9c41263, 2026-11-12). Entstanden durch reines Code-Lesen (keine Engine, kein Build). Die Kernaussagen wurden stichprobenhaft am Code gegengeprüft (siehe 01-ui-audit.md Abschnitt 2); alles, was nicht aus dem Code beweisbar ist, steht als UNVERIFIED im Text. Sprache des Rohtexts: Englisch. -->

# Inventory: in-race HUD, overlays, non-shell GUIs, special states, scaling, node budgets

Checkout: `main @ 9c41263` (HEAD is the local branch `ui-ux-sprint-2-package-00-baseline`, same commit; `git rev-parse main` = `HEAD` = 9c41263).
Method: read-only (Read/Grep, `sed`, `wc`, `unzip -p` on a cached extension archive, existing logs under `build/`). No engine, no build, no `./tools/*`, no repo edits.
Paths are relative to `<repo>`. "UNVERIFIED" = could not be confirmed read-only. "Derived" = computed from source, not run.
Node counts: measured values come from existing engine logs in `build/` (dated up to 2026-11-12); an exact per-widget recount from source reproduces the measured 535.

---------------------------------------------------------------------------------------------------

## 1. In-race HUD (`game/ui/hud.gui`, `hud.gui_script`, `game/ui/hud/*.lua`)

### 1.1 Architecture facts (verified)

* `hud.gui` is a skeleton: 3 fonts (`display`, `label`, `display_vec`), gui material, `adjust_reference: PARENT`, `max_nodes: 1024` (`game/ui/hud.gui:2-7`), plus ONE static disabled template text node `tpl_display_vec` (`hud.gui:8-25`) used only for the vector-font pilot clones. Compiled `build/default/game/ui/hud.guic` is 397 bytes.
* Every other node is created at runtime by `hud.new()` (`hud/hud.lua:31-52`): 9 anchor groups (`layout.GROUPS`, `hud/layout.lua:12`: TL TR BL BR TC BC MM GP C), 4 soft shadow pools (`hud.lua:29,35-42`), then 14 widget modules in `SPECS` (`hud.lua:12-27`).
* `hud.gui` is a component of each of the 5 race collections (`game/main/race_*.collection`, `main.collection`; generator `tools/asset_import/presentation_assets.py:51`). Only one race collection is loaded at a time (`game/app/loader.lua`), so there is one HUD scene at a time. `shell.gui` lives in the persistent `app.collection` (the only GUI component there).
* Model / presenter split: `hud/model.lua` (reset + step) -> `triggers.lua` (edge detectors) / `callouts.lua` (2-lane queue) / `derive.lua` -> `present.lua:273 build` fills one reused view table `v`; widgets only draw. The wall clock (`socket.gettime`, clamped 0.1 s) drives animation (`hud.gui_script:20-26`).
* The solo HUD scene is ALWAYS built, also in co-op where it stays disabled: `hud.gui_script:14` (`hud.new()` in `init`), and the co-op branch builds a second scene (`:44-47`).
* Visibility (`hud.gui_script:9,42`): hidden when `session.shell_reveal`, `state.pause_ui`, or the screen is one of `REWIND_OFFER/PLAY/SAVE/LIBRARY, PAUSE, HELP, RECONNECT, RESULTS, RACE_LOADING, RACE_INTRO`; co-op additionally hides it in `RACE_FINISH`. Solo stays visible in `RACE_FINISH` (the HUD owns the finish card; `game/ui/race/screen.lua:30` draws nothing for solo). Disabled outright by `racing.showcase!=0` or `racing.preview_capture=1` (`hud.gui_script:13`).
* `racing.hud_preview=<scenario>` replaces the live session with a synthetic one (`hud.gui_script:16-34`, `hud/preview.lua`); `racing.hud_detail=FULL|COMPACT` overrides the preference (`hud.lua:48-50`); `racing.hud_vector_font=1` switches the place numeral and ordinal to the runtime vector font (`w_position.lua:18`). All three go through `build_info.dev_config` (inert outside a dev/debug engine, `game/core/build_info.lua:9-19`). `racing.hud_vector_font` is only ever passed via `RIFF_EXTRA_CONFIG` (`tools/validation/engine_args.py:21-22`) or perf group `AV` (`tools/dev_lib/perf_groups.py:42`).
* HUD module files in `game/ui/hud/`: 28 (callouts, derive, detail, hud, layout, model, present, preview, sample, shapes, tokens, triggers, ui, weather + 14 `w_*`).

### 1.2 Widget table (node counts are exact; proof below)

| Group | Module (build / apply) | Shows | Visible when | Data source | User options that alter it | Nodes |
|---|---|---|---|---|---|---|
| all | `hud.lua:34` groups | 9 size-0 anchor groups (alpha-inheriting) | always | - | HUD SCALE multiplies every group (`hud.lua:67-69`) | 9 |
| TL TR BL BR | `hud.lua:29,35-42` soft pools | shadow behind each corner cluster; size follows content (`layout.scrim`, `layout.lua:59-66`) | with the cluster | `v` (weather.show, pit advice, feed, drift) | COMPACT shrinks the TR / BR pool | 4 |
| TL | `w_position.lua:14/38` | place numeral (accent extrusion, bump + colour pulse on change), ordinal, "/ N", 3 accent stripes, 6-bar equalizer stub, LAP tag + lap number or FINAL | always; dims during the finish card | `race.drivers[id].position` debounced 0.12 s (`triggers.lua` `position`), `derive.lap_state` | HUD SCALE; REDUCED MOTION collapses the bump via `motion.seg`; `racing.hud_vector_font` (dev) | 25 |
| TL | `w_rivals.lua:15/25` | rival ahead / behind: name + approximate gap (`~1.8s`, `FIN`) | `phase=="racing"`, not finished, neighbour exists (`present.lua:87-95`) | `derive.neighbors/gap`, `session.entries` | HUD SCALE | 8 |
| TL | `w_debug.lua:8/24` | F1 overlay: project title, checkpoint/surface/velocity/section line, key help, 6 weather debug lines | only `session.debug` (F1 in a development engine: `input_router.lua:139,144`; `racing.debug=1`: `bootstrap.script:44`) | `present.lua:297-300` | none | 9 |
| TR | `w_times.lua:16/46` | TIME (hero) / LAP / BEST, `.cc` pinned, NEW tag, 3 stripes | always while the HUD is visible | `derive.race_time`, `m.lap_hold`, `m.baseline` (records snapshot at session start) | COMPACT hides the BEST row unless a new best lap was set (`detail.lua:14,20`, `w_times.lua:53-57`); fresh profile shows `-:--` `.--` (`present.lua:69`) | 18 |
| TR | `w_weather.lua:19/36` | 5 flat icons (26 boxes) + sky words + road note; brightens for 3.2 s after a state change | `weather.enabled and current_state` (`hud/weather.lua:7`) | `session.weather`, `core/weather/lines.lua` ("LINE x/SIDE y" road text, `present.lua:78-83`) | COMPACT hides it unless pulse>0 or the road note is non-empty, which includes "LINE .../SIDE ..." (`detail.lua:17`) | 28 |
| BL | `w_groove.lua:15/38` | 10-segment Groove meter + halos, Amplify cost marker, time bar, state text, RIFF score + STYLE, drift pips + label, feed line | always, but hidden while the GP tyre panel is up (`hud.lua:88-91`) | `kart.groove/remix_time/boost_time`, `world.groove/remix`, `scoring`, `triggers.feedback_of` | HUD SCALE; REDUCED MOTION does NOT stop the 2 Hz READY pulse, beat bounce or full-meter pulse (7.D3) | 39 |
| BR | `w_speed.lua:11/27` | speed numeral, KM/H, 16-segment bar + halos, OFF TRACK | always, hidden while the GP tyre panel is up | `kart.speed*3.6`, `kart.surface` | HUD SCALE | 39 |
| BR | `w_pit.lua:8/20` | one rubber line ("SPEED 84%", "/ DAMAGED"), pit-machine words (PIT IN, BOX nn, SERVICE n% ...), assistant PLAN / NOW + estimate on a dark band | track has a pit lane (`present.lua:195`) | `core/pit/manager.readout`, `core/pit/advisor.assist` (held `assistant.hold` s), `k.tyres` | COMPACT hides the plain rubber line, keeps machine / advice / warn / hot (`detail.lua:19`) | 3 |
| TC | `w_callouts.lua:12/72` | main lane (tag, title, sub, progress bar, 2 flank bars + 6 equalizer ticks) and info lane | per callout queue | `triggers.lua`: lap, final lap, NEW BEST LAP, position gained / lost, amplify ready, wrong way, stuck / recovered, rivalry, section, checkpoint | track_guidance (checkpoint), auto_recovery (STUCK); REDUCED MOTION via `seg` | 17 |
| TC | `w_start.lua` start card (6 of its 16) | world, track, "STARTING n / N, k LAPS" | first ~1.4 s of the race, yields to any main callout (`w_start.lua:52`) | `present.lua:132-152` | - | 6 |
| BC | `w_guidance.lua:10/23` | next-checkpoint arrow (box-built), metres, route caption, "hold the line" | `assists.track_guidance and racing and not finished` (`present.lua:124`); hold line when a special route is active | `derive.guidance` | track_guidance assist | 8 |
| MM | `w_map.lua:11/33` | mini-map: 120 under-stroke + 120 core segments, start bar, 12 rival dots (+rims), player ring / halo / disc, soft pool | `track.points>=3` (`present.lua:24`) | `track.points`, `session.karts` | HUD SCALE; the halo pulse `math.sin(t*5)` (`w_map.lua:41`) is not gated by REDUCED MOTION | 270 |
| GP | `w_tyres.lua:13/42` | grid tyre choice: title, 3 forecast chips, up to 3 compound cards, RECOMMENDED / SELECTED tags, hint "STEER < >" | only `phase in {ready,countdown}` AND `session.tyre_panel[id]` (pit lane + weather enabled; `core/pit/choice.lua:19-30,74-77`) | `core/pit/choice.view`, forecast | - | 23 |
| C | `w_start.lua` (10 of 16) | countdown digit, GO!, 3 start lights, ready / paused prompt | countdown, first 0.8 s of racing, `phase=="ready"`, paused | `present.lua:132-152` | REDUCED MOTION shortens the punch-in | 10 |
| C | `w_finish.lua:17/38` | finish card: FINISH kicker + flanks, place (gold / silver / bronze), trophy line, NEW BEST / TROPHY UPGRADED chip, crowd line, TIME, NEW BEST TIME / LAP chips | after the human finishes (`triggers.lua` `finish`), through `RACE_FINISH` (coast 1.9 s, `game/content/foundation/results.json:179`) | `campaign.judge` against the record snapshotted at race start | REDUCED MOTION via `seg` | 18 |
| | **Total** | | | | | **534 (+1 root = 535 in `HUD_NODES`)** |

Recount: 9 + 4 + (25+8+9) + (18+28) + 39 + (39+3) + (17+6) + 8 + 270 + 23 + (10+18) = 534. `HUD_NODES` prints `#scene.nodes+1` (`hud.lua:84`) = 535, which matches 40+ engine logs in `build/` (latest `build/evidence/rewind/iron_chorus-3/engine.log`, 2026-11-12 20:47) and `docs/engineering/ui-ux-sprint-2/10-performance.md` (Renn-HUD 535).

### 1.3 Options that alter the HUD (verified by grep of every preference read in the HUD)

| Option | Where read | Effect |
|---|---|---|
| `accessibility.hud_scale` 90/100/110/120 (`core/preferences/schema.lua:31`) | `hud.lua:67-69` (per frame); `coop/hud.lua:66,74` | `gui.set_scale` on every group + re-anchoring; above 100 % TC / GP / C shift by `24*grow` / `-40*grow` (`layout.lua:32-35`) |
| `accessibility.hud_detail` FULL / COMPACT (`schema.lua:37`) | `hud.lua:71` -> `present.lua:296` -> `detail.lua:10-21` | hides weather line, plain rubber line, BEST row unless they carry news. Solo HUD only; the co-op HUD never calls `detail` |
| `accessibility.reduced_motion` (`schema.lua:36`) | `app/preferences.lua:14` -> `motion.set_reduced` (`ui/common/motion.lua:9`) | every `motion.seg()` window collapses to 0.08 s linear (`motion.lua:31-37`); `motion.travel` = 0. NOT applied to `motion.pulse`, `math.sin` loops, `damp` |
| `accessibility.reduced_flashing` | not read by the HUD (`ui/common/calm.lua` is used by menus, podium, credits only) | no effect on the HUD |
| `accessibility.high_contrast` (STRONG UI FOCUS) | not read by the HUD | no effect |
| Assists `track_guidance`, `auto_recovery` | `session.assists` (`present.lua:124`, `triggers.lua` `recovery`) | arrow / captions / checkpoint callouts; STUCK callout |
| Track data | weather enabled, pit lane | weather widget, rubber / pit line, GP tyre panel |
| Dev only | `racing.hud_detail`, `racing.hud_preview`, `racing.hud_vector_font`, `racing.showcase`, `racing.preview_capture`, `racing.menu_probe` (markers), `racing.debug` / F1 | see 1.1 |

### 1.4 Node budget enforcement

* Hard: `hud.gui:7 max_nodes: 1024` (raised from 256 by the owner; history in `docs/pit-strategy.md:241`). The engine refuses node creation beyond it (capacity analyzer rule for "Could not create the node since the buffer is full", `tools/riff_capacity/errors.py:21`).
* Measured: solo 535 nodes (+1 template not in the marker). Headroom about 489.
* Soft, engine probes, post-hoc: `tools/validation/hud_shots_probe.py:44` asserts `max(HUD_NODES)<1000`; `tools/validation/theme_probe.py:62` asserts `<1000` ("GUI limit in hud.gui is 1024").
* Co-op (solo scene stays built): derived 534 (solo) + 44 (co-op scene: per slot 5 groups + 4 panels + 12 texts = 21, x2, + divider + shared text) + 2 roots = 580, +1 template = 581 of 1024. `HUD_COMBINED_NODES` prints it (`hud.gui_script:49`, only with `racing.menu_probe=1`, only once a co-op session creates the co-op scene). Earlier measurements 218 / 220 (`build/evidence/shell/coop-*.log`, 2026-11-08) correspond to the old 174-node solo HUD plus the same 44.
* Not enforced headlessly: `tests/hud_ui.lua` is pure geometry (no `gui`), `./tools/validate` starts no engine (`tools/validate`, `tools/validation/validate.py`: no engine call), `./tools/defold smoke` (`runtime_probe.py`) does not read `HUD_NODES`.
* STALE probe assertion: `tools/validation/settings_hud_probe.py:70` still asserts `max(HUD_COMBINED_NODES)<=256`. The HUD grew from 175 to 535 nodes on 2026-11-09 (commit 708562d changed `w_map.lua`, pit/tyre widgets); this probe last logged 2026-11-04 / 2026-11-08 and is not part of `./tools/validate`. With the derived 580 it would fail if `./tools/defold settings-hud-smoke` ran today (derived, not run).

---------------------------------------------------------------------------------------------------

## 2. Overlays drawn during / after a race (not the main-menu shell)

| Overlay | Where / file:line | Visible when | Notes (options, data, nodes) | Screenshot probe |
|---|---|---|---|---|
| Pit assistant + pit machine line | HUD `w_pit.lua`; text built in `present.lua:187-244` | racing on a pit-lane track; assistant text held `assistant.hold` s, then the rubber line returns | PLAN (amber) warns, NOW (cyan) asks, "EST." marks estimates; COMPACT keeps it (`detail.lua:19`) | `hud_shots_probe.py` case `assist` (assist_dry / rain / snow) and PREVIEWS `assist_dry`, `assist_rain` (`:129-133`); `pit_shots_probe.py` (real service). COMPACT frames exist only via `RIFF_EXTRA_CONFIG=racing.hud_detail=COMPACT` (comment `hud_shots_probe.py:129`) |
| Tyre / weather grid choice (GP) | `w_tyres.lua`, `present.lua:246-272`, `core/pit/choice.lua` | grid + countdown, humans on pit tracks with weather; hides BL / BR (`hud.lua:88-91`) | 23 nodes; the choice is made with steering ("STEER < >"); no co-op equivalent in `coop/hud.lua` | `hud_shots_probe.py` case `tactics` (grid_rain / dry / snow) + PREVIEWS `grid_dry` |
| Callouts (2 lanes) | `w_callouts.lua`, `callouts.lua`, `triggers.lua` | see 1.2; `callouts.lock` at finish | priority + staleness rules `callouts.lua:13-15,36-47` | PREVIEWS `callouts`, `rivalry`, `wrongway`, `stuck` |
| Start / countdown / ready prompt | `w_start.lua` | countdown, GO window 0.8 s, `phase=="ready"` ("PRESS ENTER / START TO RACE" is the `racing.boot_mode=race` case) | the "PAUSED / ENTER TO RESUME" prompt (`present.lua:151`) needs `race.paused` while `state.current=="RACE"`; the shell hides the HUD on `PAUSE`, so reachability outside direct-boot is UNVERIFIED | `live`, PREVIEWS `start` |
| Finish card (solo) | `w_finish.lua` | from the finish through `RACE_FINISH` (coast 1.9 s) | The only "photo finish / finish banner" in the race is this card. "Photo finish" exists only as a driver-reaction input (`core/reactions/finish.lua:15`, `ctx.photo`), no GUI | `live`, `finish` case, PREVIEWS `finish*` |
| Finish overlay (co-op) | `game/ui/race/screen.lua:27-28` ("FINISH / n PLACE", "THE CROWD GOES WILD" for every place) + `coop/hud.lua:101` banner | `RACE_FINISH`, co-op | static text, ignores the place tier | UNVERIFIED (no co-op finish shot found) |
| Progression banner (NEW TRACK UNLOCKED / WORLD COMPLETE / PERFECT SET) | `game/ui/results/banner.lua` | RESULTS "PERFORMANCE" page, not during the race | the "finish banner" of the older docs | `results_shots_probe.py` |
| Pause overlay | `game/ui/pause/screen.lua`, `pause/model.lua`, `app/pause_flow.lua` | `PAUSE`; HUD hidden; Settings / Assists opened from it keep `state.pause_ui` (HUD stays hidden) | 77 nodes max; RETRY / TRACK SELECT / MAIN MENU confirm with NO default (`pause/model.lua:10-17`, `pause/screen.lua:45-46`); Esc = cancel | `shell_shots_probe.py` case `pause`, `pause_probe.py` |
| Riff Rewind pieces | `game/ui/rewind/screen.lua` (OFFER, PLAY, SAVE, LIBRARY), `rewind/pause.lua` (REPLAY PAUSED), `app/rewind_flow.lua` | after the finish, before RESULTS, if clips exist (`rewind_flow.lua:22-27`); HUD hidden | PLAY: letterbox bars + title card + caption + "ESC / B SKIP HIGHLIGHTS" (`screen.lua:8-22,64-80`); SAVE default focus = DISCARD (`screen.lua:51-52`); LIBRARY DELETE has no confirmation (`rewind_flow.lua:88-89`); max nodes 14 / 19 / 18 / 20 | `rewind_probe.py` (offer, intro, play, save, podium), `rewind_library_probe.py` (library, saved-play, pause, deleted), `rewind_service_probe.py` |
| Reconnect overlay | `game/ui/reconnect.lua`, routed by `race/screen.lua:10`, `app/input_router.lua:15-19,70-90` | a lost device with a slot (`devices.missing()`) pauses and enters `RECONNECT`; HUD hidden | exit-confirm dialog (Back) with KEEP RACE default (`reconnect.lua:18-20`, router `:73,88`); 61 nodes max | `coop_probe.py:147-153,193` (shot `coop-reconnect-keep-default`); `./tools/defold coop-smoke` |
| Loading | `race/screen.lua:12-18`; 20 s soft error `app/controller.script:114-116` | `RACE_LOADING` | animated dots from `self.time` (not reduced-motion aware); no real progress | no screenshot probe found |
| Race intro overlay | `game/ui/race/intro.lua` ("Skip Intro / ENTER / A" fixed text `:15`, bar with world / track / driver) | `RACE_INTRO`; bounded by `session.intro` | hint is a fixed combined string, not device-aware | `hud_shots_probe.py` (`live-intro-covered`) |
| Co-op HUD | `game/ui/coop/hud.lua`, `coop/hud_layout.lua` | co-op sessions, per real viewport | 44 nodes, boxes + text only; shows position / lap, time, weather + road (shared `hud/weather.lua`, `:38-39,86`), Groove text, score / feed, speed, guidance text, banner, shared countdown. NO map, no callouts, no pit / tyre panel, no HUD DETAIL; HUD SCALE applies | `coop_shots_probe.py` (lobby / select), `settings_hud_probe.py` (`hud-coop-120`) |
| Software-GPU banner | `game/ui/graphics_panel.lua:62-69`, created in the `shell.gui` scene (`shell.gui_script:49`) | `diagnostics.hardware=="software"`, 15 s, NOT dev-gated | the only shipped error overlay besides screens | `graphics_probe.py --software-diagnostic` (`software-warning`) |

---------------------------------------------------------------------------------------------------

## 3. GUIs / overlays not reachable from the main menu

General gate: `build_info.is_development()` = `release.channel=="dev"` AND `sys.get_engine_info().is_debug` (`game/core/build_info.lua:9-14`); `dev_config()` returns the default otherwise (`:15-18`). Release flow: `variant = 'debug' if channel=='dev' else 'release'` (`tools/release/build.py:33`); `game/core/version.lua:5` is currently `BUILD_CHANNEL = "dev"`, so a build from this checkout is a debug build with every dev switch live. `tests/releases.lua:12-18` pins "public channels resist developer flags".
Defold bundles `require`d Lua modules, so the dev Lua files are in every archive and only inert in beta / stable (not stripped; which `*_probe.lua` bob actually packs is UNVERIFIED).

| Item | How reached | Files | In a release build? |
|---|---|---|---|
| F1 debug overlay (HUD + shell + graphics panel) | F1 (`game/main/controls.input_binding:13`) in a dev engine; `racing.debug=1` | `hud/w_debug.lua`, `ui/graphics_panel.lua:39-60`, `input_router.lua:139,144`, `bootstrap.script:44,263`, `shell.gui_script:40` | The key binding exists in all builds; handlers are gated by `is_development()`. The panel adds ~22 nodes to `shell.gui` (not counted by `SHELL_NODES`) |
| Weather debug keys F10-F12 / Home / Insert | F1 overlay on + dev engine | `core/weather/debug.lua:23` | inert in release |
| `racing.devtools=1` (recorder End, marker Delete, DAP, perf) | dev engine + flag | `app/devtools.lua:29-30` (`new()` returns nil otherwise), `devtools_recorder.lua`, `devtools_events.lua`, `devtools_perf.lua`; bindings `controls.input_binding:94-95` | No GUI at all (no `gui.` calls in these files; output is `RR_*` log lines and an MP4 via the engine HTTP service). Release engines lack the `recorder` / `debugger` modules (`devtools.lua:3-4`) |
| `racing.hud_preview=<scenario>` | dev engine + `racing.boot_mode=race` | `hud/preview.lua`, `hud/sample.lua`, `hud.gui_script:16-34` | inert. 16 scenario names: race, groove, start, finish, finish_silver, finish_back, wrongway, stuck, callouts, rivalry, grid_rain, grid_dry, grid_snow, assist_dry, assist_rain, assist_snow; an unknown name falls back to `race` (`preview.lua` `M.new`) |
| `racing.hud_vector_font`, `racing.hud_detail` | dev engine; `RIFF_EXTRA_CONFIG` | `w_position.lua:18`, `hud.lua:48-50` | inert (the `display_vec` font and the template node still ship in `hud.gui`) |
| `game/ui/showcase/` + `app/showcase_metal.collectionproxy` | NOT dev-only: the shipped 3D backdrop of Title / Main Menu / Track Select (`app/flow.lua:45-56`, `content/worlds.json:6-7`, proxy in `app.collection`) | `metal.collection`, `stage.script`, `pose.lua`, models | yes, normal game content (not the `racing.showcase` art-review camera, which is `game/main/showcase.lua`) |
| `game/ui/presentation/` + `app/presentation.collectionproxy` | shipped 3D scenes for championship hub, driver select, podium, career, ceremony (`flow.lua:51,61`, `controller.script:121`) | `show.collection`, `scene.script`, `podium*.lua`, `select_*.lua`, per-driver `.go/.model/.factory` | yes, normal content |
| Show-review fixture | `racing.show_review=<mode>` + `racing.menu_probe=1` + isolated `racing.preferences=show-review-*` | `app/show_review_probe.lua:7-9`, `controller.script:66-67`; helpers `racing.show_champion/player/pos/write/hold/clip/tables` | inert (asserts an isolated profile; read-only unless `show_write`) |
| Results fixture | `racing.boot_mode=results` + `racing.menu_probe=1` (+ `racing.menu_results`, `racing.menu_campaign`, `racing.menu_coop_tour`) | `app/results_probe.lua`, `app/campaign_probe.lua`, `controller.script:46-51,70` | inert |
| Other `game/app/*_probe.lua` | each a `racing.*_probe=1` switch | `championship_probe`, `championship_format_probe`, `championship_save_probe`, `coop_probe`, `music_probe`, `music_menu_probe`, `pit_audio_probe`, `soundtrack_probe`, `settings_probe`, `results_probe`, `show_review_probe`, `campaign_probe` (12 files; none builds a GUI of its own, they drive the real screens) | inert |
| `coop_debug.lua` | `racing.input_debug=1` | `app/coop_debug.lua`, `controller.script:41,100` | no GUI; prints `RIFF_INPUT` / `COOP_TRACE` once per second; inert |
| `ui/theme_probe.lua` | `racing.ui_theme_probe=alternate|invalid|metal` | `ui/theme_probe.lua:19-33` (fake themes), `UI_THEME` marker; called from `shell.gui_script:30,33` and `hud.lua:82`, `hud.gui_script:15` | inert |
| Art-review cameras (`racing.showcase=1..21`, `racing.photo`, `racing.review_*`) | dev engine | `game/main/showcase.lua`, `photo.lua`, `review.lua`, `roster_review.lua` | inert; HUD disabled while active |
| `benchmarks/defold-1.14.1/probes/feature-probe/probe.gui` (+ `.gui_script`, `probe.collection`) | `benchmarks/defold-1.14.1/probes/driver.py` stages it and builds with `bob --root <work>` (`driver.py:65-84`) | own `game.project` (`title = Riff Racers Defold 1.14.1 feature probes`), `max_nodes: 128` (`probe.gui:22`), tracked in git | NOT in the game: main `[bootstrap] main_collection = /game/app/app.collectionc`, nothing references `/benchmarks` |
| Automation-bridge "popups" | `./tools/defold build --bridge` (separate bridge engine + archive, `docs/automation-bridge.md`) | the extension's `main/win_popup.gui(+_script)` exists only in the extension's own example app, NOT in its runtime include dir (`[library] include_dirs = automation_bridge`, from `.internal/lib/b654b48...zip`). Riff Racers side: `app/automation.lua:16-31`, `main/automation.lua`: read-only state channel, no GUI | Not in any Riff Racers build. The channel is gated by `is_development()` + `racing.automation` (default "1") + the `automation_bridge` global |
| Stale copy `.delta/worktrees/hjwsznnf9as4/riff-racers/` | external tool checkout (bare clone in `.delta/clones/hjwsznnf9as4/riff-racers.git`), 774 MB under `.delta/` | full older tree at commit 021da78 (2026-10-29): `game/ui/hud` has 22 files (no `w_map`, `w_pit`, `w_tyres`, `detail`, `shapes`), `hud.gui max_nodes: 256`, `shell.gui max_nodes: 1024` | NOT tracked (`git ls-files .delta` is empty) and NOT in `.gitignore`; excluded only by the local `.git/info/exclude` (`/.delta/settings.json`, `/.delta/worktrees/`, `/.delta/clones/`), so a fresh clone has no such entry. Not a git worktree of this repo (`git worktree list` shows only the main tree). Not part of the build: no `.delta` entry in `build/default` (checked); `.defignore` does not list it but nothing references it; release file lists use `git ls-files -co --exclude-standard` (`tools/release/validation.py:18`), which honours `info/exclude` |
| Ungated config reads (note) | `racing.preferences` (save-file name, `core/progression/profile.lua:76`), `racing.graphics_status_file` (`render/diagnostics.lua:33`), `racing.display_applied`, `racing.toon/surface_detail/native_lights/skybox/post_processing/r2_disable` (`render/racing.render_script:41-65`), `racing.native_animation` (`core/environment/life.lua:41`) | engine `--config` | active in release (real runtime keys, several defined in `game.project [racing]`) |

---------------------------------------------------------------------------------------------------

## 4. Special / edge states

Last column: PROBE = an existing `tools/validation/*` probe screenshots it; PARTIAL = indirect; NONE = nothing found.

### 4.1 Empty data

| State | Trigger / evidence | How to force in QA | Screenshot coverage |
|---|---|---|---|
| Fresh profile, no records (HUD BEST) | `present.lua:68-69` shows `-:--` `.--`; `m.baseline` nil (`model.lua` `reset`) | any isolated profile (`racing.preferences=<name>`, the probes' `Run()` helper does this) | `hud_shots_probe.py` `live` (fresh profile). PREVIEWS use a stored best (41 s, `preview.lua:10`), so they do NOT show the placeholder |
| Fresh profile: locked tracks, no trophies | `track_select/track.lua:28-36,47-54` (LOCKED chip, disabled button) | `racing.menu_campaign=...` seeds through the real rules (`app/campaign_probe.lua`); fresh profile is the default | PROBE `select_shots_probe.py` (states fresh / mixed / perfect; asserts a locked confirm never leaves TRACK_SELECT) |
| No championship / no career trophies | hub with no run (`championship/setup.lua:22-24` default branch -> `hub.lua`); career screens `ui/career/*` | fresh profile; `racing.show_review=hub|selection|...` | PROBE `championship_ui_probe.py` shots `hub`, `career`, `records` (whether `career` is on an empty profile: UNVERIFIED) |
| No installed worlds | `championship/setup.lua:11-12` ("NO INSTALLED WORLDS") | cannot be forced with the one registered world | NONE |
| Empty Saved Highlights | `ui/rewind/screen.lua:29` "No saved highlights yet."; entry `TRACK_SELECT` Down, Down, Enter (`rewind_library_probe.py:15-17`) | profile without `*-rewind-v1-*.json` | PARTIAL: shot `deleted` in `rewind_library_probe.py:29` (library after the only entry is deleted; text not asserted) |
| No gamepad connected | Settings > Controls "NO CONTROLLER" / "Connect a controller to test input" (`ui/settings/controller.lua:34,42`); co-op lobby "NOT CONNECTED" (`ui/coop/model.lua:71`); Controls screen keyboard-first | run without a virtual pad (default for probes) | PROBE `settings_probe.py:54` (`controls-general`), `coop_shots_probe.py` (lobby `empty`) |
| Race without weather / pit lane / guidance / neighbours | `present.lua:195` (no `s.pit` -> pit.show false), `hud/weather.lua:7`, `present.lua:88` | choose track / assist combination | implicit in `live`; no dedicated shot |

### 4.2 Error states

| State | Code | Trigger / QA forcing | Screenshot coverage |
|---|---|---|---|
| Save write failure in Settings | `flow.lua:191-194` (`state.error` "Settings apply now; saving is unavailable."), `ui/common/status.lua:8` "NOT SAVED", `ui/settings/screen.lua:42` RETRY SAVE | replace the save file by a directory (`settings_failures_probe.py:39-63`) | PROBE `settings_failures_probe.py` `recoverable` (`save-write-failed`, `save-failure-after-reentry`, `save-retry-success`). Not wired into `./tools/defold` subcommands (run directly with `xvfb-run python3`; `docs/world-championship-delivery.md:128`) |
| Save pending after a race | `ui/results/model.lua:14-16`, `results/reveal.lua:62-65` (marker `SHELL_RESULT_SAVE_PENDING`), `results/screen.lua:70`; retried when leaving results (`flow.lua:119,173`) | results fixture with a failing save | PROBE `results_shots_probe.py:222` (`save-pending`) |
| Corrupt / unreadable / future-schema / migration-failed profile | `core/progression/profile.lua:82-105` `protect()` -> `read_only`; surfaced only in Settings: `status.lua:7` "PROFILE PROTECTED / Changes work for this session." (`settings/screen.lua:65`); main menu etc. stay silent | directory in place of the save file (`settings_failures_probe.py:66-86`); `tests/releases.lua` (corrupt / future / failure) | PROBE `settings_failures_probe.py` `protected` (`profile-protected`) |
| Preferences missing | `profile.lua:87-90` (backup copy used; `protect` only if the backup is unreadable) | delete the save | NONE (no UI by design) |
| Controller disconnected in a race | `input_router.lua:30-46,15-19` -> `RECONNECT` overlay (`ui/reconnect.lua`) | uinput virtual pad close (`virtual_gamepad.py`) | PROBE `coop_probe.py:147-153,193` (co-op). The solo path is UNVERIFIED |
| Controller unmapped | `input_router.lua:37-56`: `state.controller_error` only on a deliberate button press (A-04 fix), cleared by a mapped device (`:56`); footer text `status.lua:3-5`; Settings > Controls "NO CONTROLLER MAPPING" (`settings/controller.lua:42`) | press a button on an unmapped HID | headless only: `tests/lobby_router.lua:135-149`; no screenshot probe |
| Audio device missing | no UI path (grep for audio-device copy: none). Every QA run uses the null device (`engine_args.py:5,19`: `ALSOFT_DRIVERS=null`, `sound.device=null`) | any probe | n/a (silent) |
| Window / display-mode failure | `core/preferences/display.lua:104-121` retries the WM request 20 x 0.3 s then falls back to `fit_fullscreen`; failures are only logged (`RIFF_DISPLAY ...`, dev only); the user-visible part is the restart dialog `RESTART FOR <MODE>?` (`settings/dialog_copy.lua:14`, default LATER) | `racing.wm_probe=1` (`display.lua:126`) | PROBE `settings_failures_probe.py` `display` (`display-restart-later`, resize check). No screenshot of a failed WM request (no UI exists) |
| No hardware GPU driver | `graphics_panel.lua:62-69` red banner for 15 s (not dev-gated) | `graphics_probe.py --software-diagnostic` | PROBE (`software-warning`) |
| Race collection load failure / slow load | only a soft timer: `controller.script:114-116` sets `state.error` after 20 s in `RACE_LOADING`; the screen shows a fixed line "Loading is taking longer than expected." (`race/screen.lua:18`; the longer error text is not shown). `loader.lua` handles only `proxy_loaded` / `proxy_unloaded`, so a hard failure has no UI beyond that line | hold CPU load (observed, documented in `docs/handover-track-5.md:78`) | NONE |
| Replay damaged / roster incompatible | `rewind_flow.lua:48` ("This replay roster is incompatible."), `:76` ("Replay is damaged or its track is unavailable."); shown via `state.rewind_error` (`rewind/screen.lua:62`) | edit a saved set | NONE found |
| Unknown shell state fallback | `race/screen.lua:34` "COMING SOON / GARAGE" for any state not in `shell.gui_script`'s `screens` | no code enters such a state (all `flow.enter` names checked): dead code | NONE |
| Championship notice | `championship_flow.lua:7` (`state.error`), shown `championship/common.lua:15`, `presentation.lua:85` | save failure during a championship commit | UNVERIFIED |

### 4.3 Dialogs / confirmations and default focus

| Dialog | File:line | Default focus | Probe screenshot |
|---|---|---|---|
| Pause: RETRY / TRACK SELECT / MAIN MENU confirm | `pause/model.lua:19-23`, `pause/screen.lua:43-46` | NO ("KEEP RACE") | `shell_shots_probe.py`: `confirm-retry`, `confirm-track-select`, `confirm-main-menu`, `confirm-main-menu-yes-focus` |
| Reconnect exit confirm | `reconnect.lua:18-20`, `input_router.lua:73,88` | NO (KEEP RACE) | `coop_probe.py:150` |
| Settings: bind capture, swap, display restart, reset bindings / category / all | `settings/dialogs.lua:34,36` (`SHELL_SETTINGS_DIALOG <kind> default=dialog_no`), copy `dialog_copy.lua:9-30` | NO (CANCEL / KEEP / LATER) | `settings_probe.py` (`binding-capture`, `binding-conflict`, `reset-confirm`), `settings_gamepad_probe.py` (`binding-swap`, `mouse-reset-dialog`), `settings_failures_probe.py` (`display-restart-later`) |
| Championship: replace active progress | `championship/setup.lua:15-21` ("Keep Progress" / "Start New"), `focus=1` | Keep Progress | `championship_ui_probe.py:94` (`restart-confirm`; whether this is the same dialog: UNVERIFIED) |
| Rewind SAVE prompt | `rewind/screen.lua:51-52` | DISCARD (first button) | `rewind_probe.py` (`save`) |
| Rewind library DELETE | `rewind_flow.lua:88-89` | no dialog: immediate `storage.delete` | `rewind_library_probe.py` (`deleted`) |
| Main menu QUIT | `app/flow.lua:143` `sys.exit(0)` | no dialog | `menu_shots_probe.py` shows only the menu |

### 4.4 Loading states

| State | File:line | Notes | Screenshot |
|---|---|---|---|
| Boot (before the first view) | `shell.gui_script:27` returns without a view for `BOOT` / `RACE` | blank until INTRO / TITLE | `title_shots_probe.py` |
| `RACE_LOADING` | `race/screen.lua:12-18`, `controller.script:114-116`, 20 nodes | dots animate from `self.time` (ignores reduced motion), BACK TO TRACK SELECT button | NONE |
| `RACE_INTRO` | `race/intro.lua`; `controller.script:107` auto `skip_reveal` after 1.2 s without `session.intro` | | `hud_shots_probe.py` (`live-intro-covered`) |
| Showcase / presentation scene not ready | `state.scene_ready` (`controller.script:121`); title falls back after 1.2 s per `docs/ui-ux-audit-inventory.md` I02 (not re-verified) | | `title_shots_probe.py` |
| Replay load | `RACE_LOADING` (`rewind_flow.lua:84`) then `REWIND_PLAY` once the proxy is loaded (`rewind_flow.lua:42-53`) | | `rewind_library_probe.py` |

---------------------------------------------------------------------------------------------------

## 5. Scaling and text

* Reference canvas 1280 x 720 (`game.project [display] width=1280 height=720`, `fullscreen=1`). The GUI is drawn full-window with an ortho projection in window pixels (`game/render/racing.render_script:159-161`); `hud.gui` / `shell.gui` use `adjust_reference: PARENT`, and the root of every `view` / HUD scene is a size-0 `ADJUST_FIT` node at (640,360) (`ui/common/view.lua:11-15`). Net scale `u = min(w/1280, h/720)`, canvas centred.
* `ui/common/frame.lua:7-23` computes the visible bounds (`x0,x1,y0,y1,vw,vh,u`) per window size; cached, `rev` increments only when the size changes. 16:10 1280x800 gives `u=1` with 40 extra units above and below; 1920x1080 gives `u=1.5`; ultrawide 2560x1080 reaches about x = -213..1493 (`tests/hud_ui.lua:143-144` asserts `wide.l<0 and wide.r>1280`).
* HUD placement: corner clusters pin to the real window edges plus safe margins `SAFE_X=52`, `SAFE_Y=38` (`hud/layout.lua:11,29-31`); TC / BC / GP / C stay on the canvas centre line (`cx=640`). Cluster extents are pure data (`layout.extent`, `:18-28`) with exclusive pairs BC/C, BC/GP, GP/BL, GP/BR (`:16`). Re-layout happens only on a window or scale change (`hud.lua:59-63,68`).
* Safe areas are defined three times and not reconciled: HUD 52 / 38 (`hud/layout.lua:11`), `frame.safe` 70 left / 44 right / 34 bottom / 40 top (`frame.lua:25-27`, used by intro, title, main menu only), and `tokens.space.safe=52` (`ui/common/tokens.lua:12`, no reference found in `game/`).
* Tested sizes (headless, pure geometry): `tests/hud_ui.lua:122` = 1280x720, 1920x1080, 2560x1440, 2560x1080, 1024x768, 1280x800, 980x650, each at scale 0.9, 1.0, 1.2 (110 % is not in the loop); clusters stay inside the window and are disjoint (`:127-134`), co-op panels stay inside their half (`:188-197`). Engine screenshots: `hud-shots --sizes` default sizes 1280x720, 1920x1080, 2560x1440 (`hud_shots_probe.py:2`); the 01-audit baseline used 1280x800 / 1280x720 / 1920x1080.
* Minimum text: `tokens.type.min = 18` (`ui/common/tokens.lua:11`). Shell: `view.text` raises any size to 18 (`view.lua:33,36`), `controls.fit` truncates instead of shrinking below it. HUD: labels are authored as `18/22`; `ui.put` shrink-to-fit floors at `MIN_PX/(scale*base)` then truncates with `...` (`hud/ui.lua:114-128`); there is no clamp at node creation. Below 18 units in code: only the dev overlay `w_debug.lua` (scale `.7` / `.72`). At HUD SCALE 90 % the smallest label is 16.2 units (11.7 px cap height at 1280 wide, per 01-ui-audit section 3 "Gemessene Lesbarkeit").
* Static guard: `tests/test_ui_type_scale.py:19-23` scans `game/ui/**` for literal sizes < 18 but explicitly SKIPS `/hud/` and files named `*debug*`; `tests/ui_accessibility.lua:10-12` checks only the token table. The HUD minimum is therefore protected only by convention + the `ui.put` floor.
* Fonts (`game/ui/fonts/`): `hud_display.font` (Lato-BlackItalic.ttf, distance field, size 56, outline 3, ASCII + `●○×Ł—•`), `hud_label.font` (Lato-Bold.ttf, DF, size 22, ASCII + `●○×Ł—•–“”§©™`), `hud_display_vector.font` (Lato-BlackItalic, `TYPE_BITMAP`, `VECTOR_FONT_MODE_VECTOR`, characters `" 0123456789STNDRH"` only; used by `tpl_display_vec` in `hud.gui` and, with the pilot flag, only for the `w_position` numeral + ordinal). `shell.gui` declares `display` + `label` only (no vector font). `view.text` picks `display` for sizes > 30 else `label` (`view.lua:37`); `display` lacks `–“”§©™` (no current use in `game/ui`; grep clean). The Lato licence file `/assets/licenses/lato-ofl-1.1.txt` is a `custom_resources` entry in `game.project`.
* Text columns: `ui.text{maxw=}` (rivals 130, groove label 276, callout title 260 / sub 340, tyre labels, weather 188 ...).
* Reduced-motion plumbing: preference -> `app/preferences.lua:14` `motion.set_reduced` (applied at boot and on `save_settings`) -> `motion.seg` collapses every window to 0.08 s and `motion.travel` returns 0 (`ui/common/motion.lua:9-10,31-37`). `core/racers/view.lua:291` also reads it (3D). The HUD has no separate reduced-motion code, and `reduced_flashing` is not consulted (7.D3).
* HUD scale option: `accessibility.hud_scale` selector 90 / 100 / 110 / 120 (`schema.lua:31`), applied by scaling the groups about their anchors.

---------------------------------------------------------------------------------------------------

## 6. GUI node budgets

| Scene | Limit | Where | Measured max | Enforcement |
|---|---|---|---|---|
| `hud.gui` (solo) | `max_nodes: 1024` | `game/ui/hud.gui:7` | 535 (`HUD_NODES`) | probes `<1000`: `hud_shots_probe.py:44`, `theme_probe.py:62` |
| `hud.gui` (co-op: solo + co-op scene) | same 1024 | | derived 580 (+1 template) | `settings_hud_probe.py:70` asserts `<=256` (STALE, see 1.4) |
| `shell.gui` | `max_nodes: 1024` | `game/ui/shell.gui:11` | 433 CHAMPIONSHIP_CEREMONY, 403 RESULTS, 312 SETTINGS, 234 CHAMPIONSHIP_SETUP, 193 CREDITS, 186 COOP_LOBBY, 175 TRACK_SELECT, 168 DIFFICULTY, 160 STANDINGS, 149 HELP / CAREER, 130 ASSISTS, 117 MAIN_MENU, 111 TITLE, 102 INTRO, 77 PAUSE, 61 RECONNECT, <= 20 rewind / loading / finish (max over all `build/**/*.log`; the log set also holds a historical `GARAGE` 397 from a removed screen) | per-probe budgets, below |
| feature probe `probe.gui` | `max_nodes: 128` | `benchmarks/defold-1.14.1/probes/feature-probe/probe.gui:22` | n/a | separate project |
| stale `.delta` copy | `hud.gui` 256, `shell.gui` 1024 | | n/a | not built |
| `game.project` | no `[gui]` / `[graphics]` section (grep) | | | engine defaults apply (e.g. `gui.max_instance_count`, `graphics.max_characters`); never measured in the repo (UNVERIFIED) |

Per-probe shell budgets (no single constant): `menu_probe.py:138` `<400` (see bug below), `settings_probe.py:38` `<=380`, `shell_shots_probe.py:20` `BUDGET=380`, `setup_shots_probe.py:15` `BUDGET=240`, `pre_race_probe.py:135` `<=1000`, `select_shots_probe.py:52` `<=1000`, `results_shots_probe.py:85,120` `<=1000`, `coop_shots_probe.py:22` `BUDGET=1000`. `credits_probe.py:115` prints the max only. `docs/engineering/ui-ux-sprint-2/10-performance.md:43` states "Richtwert je View ~240, Stage-Screens < 500" (CEREMONY 433 and RESULTS 403 are near the second figure; neither is asserted to it).

Probe-side bug: `tools/validation/menu_probe.py:138` filters `line.startswith('SHELL_NODES')`, but engine log lines read `DEBUG:SCRIPT: SHELL_NODES MAIN_MENU 96` (`build/evidence/shell/champ-ui-keyboard-1280x720.log`), so the filter never matches and `all(... <400)` is vacuously true. The other probes use `'SHELL_NODES X' in l` and work.

Markers that print node counts (all need `racing.menu_probe=1`):
* `SHELL_NODES <STATE> <n>` = `#view.nodes+1` on every shell rebuild (`shell.gui_script:37`); excludes the nodes of `graphics_panel`'s own views.
* `HUD_NODES <n>` once per HUD instance (`hud.lua:84`, flag `h.counted`).
* `HUD_COMBINED_NODES <n>` when a co-op session builds its scene (`hud.gui_script:49`).
* Related: `SHELL_VIEW`, `HUD_RESET`, `UI_THEME` (with `racing.ui_theme_probe`).
* The capacity analyzer (`tools/riff_capacity`) has no GUI node measurement; its rule maps the node-buffer error to the game.project key `gui.max_instance_count` (`errors.py:20-21`) although the scene limit is the `.gui` file's `max_nodes` (possible mislabel; UNVERIFIED against Defold docs).

---------------------------------------------------------------------------------------------------

## 7. Discrepancies against the older docs

Docs checked: `docs/hud.md`, `docs/ui-ux-audit-inventory.md` (3 Nov 2026), `docs/engineering/ui-ux-sprint-2/01-ui-audit.md`, `08-hud-improvements.md`. "Fixed" = was true then, code changed since.

### D1. `docs/hud.md`
1. Line 34 "`max_nodes: 1024`" vs line 173 "Both roots coexist under the existing 256-node GUI limit": internal contradiction. Code is 1024 (`hud.gui:7`); the derived combined count is 580.
2. "Seven size-0 anchor groups" (Layout section, also the header comment of `hud.lua:1-3`): code has NINE (`layout.lua:12` adds MM and GP). The doc's layout table has no GP row; GP appears only in `layout.exclusive`.
3. Limitations, line 159: "There is no minimap ..." contradicts the same doc's intro (line 7) and layout table (MM mini-map) and the code (`w_map.lua`, 270 nodes, half of the HUD).
4. The architecture tree omits `w_weather` (only `weather.lua` words are named) and `detail.lua`, `preview.lua`, `sample.lua`.
5. The visibility list omits `REWIND_OFFER/PLAY/SAVE/LIBRARY` (`hud.gui_script:9`).
6. Preview scenarios are documented as `race|start|callouts|wrongway|stuck|groove|finish`; code has 16 (adds `rivalry`, `finish_silver`, `finish_back`, `grid_rain/dry/snow`, `assist_dry/rain/snow`). `hud-shots` cases are documented as live, preview, drive, finish, weather; code has 7 (adds `tactics`, `assist`, `hud_shots_probe.py:212`).
7. Co-op "responsive 90/100/120 % scaling": selector values are 90 / 100 / 110 / 120 (`schema.lua:31`).
8. The probe-marker list omits `HUD_PIT` (`hud.lua:105`).
9. HUD DETAIL, the `tpl_display_vec` vector-font pilot and the `racing.hud_detail` / `racing.hud_vector_font` switches are not in `docs/hud.md` at all (only in the sprint docs).

### D2. `docs/ui-ux-audit-inventory.md` (HUD / overlay entries; menu entries belong to the other inventory)
1. I13 "Sieben Ankergruppen" -> 9; "HUD maximal 256 Nodes" -> 1024 (measured 535); the layout summary lacks MM (mini-map) and GP.
2. Section 3 table: "Minimap: Kein Minimapwidget" -> `w_map.lua` exists (code-drawn, no atlas). "Pit Stop UI: ... ohne Stop/Service/Speedlimit" -> a full pit system with HUD (`w_pit`, `w_tyres`, `core/pit/*`). "Championship UI ... kein Solo-Tournament-Screen", "Driver Selection / Kart Selection ... kein Screenmodul" -> `CHAMPIONSHIP_SETUP/STANDINGS/CEREMONY`, `CAREER` and `championship/driver_select.lua` exist now.
3. I14 weather: "Co-op zeigt aktuell keine gleichwertige Wetteranzeige" -> `coop/hud.lua:38-39,86` shows weather and road lines via the shared `hud/weather.lua`; "zwei Zeilen nominal nur 11 bzw. 8,8 Canvas-Einheiten" -> 18 units (`layout.lua:6`, `w_weather.lua:9`); "TR-Gruppenextent/Scrim endet oberhalb der neuen Anzeige" -> `layout.scrim` accounts for it (`layout.lua:59-66`) and `weather_bounds` is shared (`layout.lua:7-10`).
4. I16 co-op: "H02 gespiegelter Richtungstext" fixed (`derive.direction_label`, `coop/hud.lua:99`); "Kein gleichwertiger Timer-/Wetter-/Callout-Aufbau" is now only partly right (timer + weather exist; callouts and map still do not).
5. I17 pause: "Settings liegt weit unten" fixed (SETTINGS is item 2, `pause/model.lua:9`).
6. I19 reconnect: "Back sendet derzeit unmittelbar Main Menu" fixed: Back opens an exit confirm with KEEP RACE default (`input_router.lua:88`, `reconnect.lua:18-20`, marker `SHELL_RECONNECT_DIALOG`).
7. I27: "Solo-Save-Pending fehlt im neuen Pfad" fixed (`results/model.lua:14-16`, `reveal.lua:62-65`, shot `save-pending`); "Persistenter Controllerfehler" now only after a deliberate button press of an unmapped device (A-04, `input_router.lua:37-56`).
8. I10: the 20 s message still exists, but the screen shows only the fixed line, not the controller's longer text (`race/screen.lua:18` vs `controller.script:115`).
9. I20 finish: matches the code (HUD finish card; co-op keeps the old overlay).

### D3. `docs/engineering/ui-ux-sprint-2/08-hud-improvements.md`
1. Header: "in diesem Sprint wurde nichts am sichtbaren HUD geändert, außer der ausgeschalteten Vector-Font-Pilotierung" vs the same file's section 4 / 4a (HUD DETAIL, added in 2b) and `detail.lua`: the header was not updated.
2. Section 2 and the `w_pit.lua:1-2` header comment say "DRY 84 %"; the shipped text is "SPEED 84%" (`present.lua:187-191`, `core/pit/tyres.lua:37`: SPEED / RAIN / FROST). Section 4a of the same doc already says "SPEED 99%".
3. Section 1 table row "Reifenzustand und Boxenassistent ... unten rechts ... `w_pit.lua`, `w_tyres.lua`": `w_tyres.lua` is the grid tyre-choice panel in group GP, below the centre cluster (`layout.lua:26`), not the bottom-right corner.
4. Section 4 "Reduzierte HUD-Animationen ... vorhanden (Callouts, Positionspuls, Finish, Countdown)" holds only for `motion.seg`-driven effects. Still running under REDUCED MOTION and REDUCED STAGE FLASHES: equalizer stub (`w_position.lua:55`), map halo pulse (`w_map.lua:41`), Groove READY pulse 2 Hz (`w_groove.lua:74`), full-meter pulse (`:48`), beat bounce (`:51`), callout flank ticks (`w_callouts.lua:62`); the HUD never reads `reduced_flashing`. The option copy (`schema.lua:36`) promises "shakes ... in the race HUD": the Amplify shake (`w_groove.lua:41`) is shortened to 0.08 s, not removed.
5. Section 4a COMPACT table: the weather line also appears for the "LINE x/SIDE y" road note (`present.lua:78-83`, `detail.lua:17`), a fourth trigger not listed; the rest matches `detail.lua`. "Gilt für das Solo-HUD" and the `racing.hud_detail` switch are confirmed (`hud.lua:48-50`; co-op never calls `detail`).
6. Test counts "1304 Prüfungen" (hud_ui), "180" (hud_model), "23" (hud_detail) were not re-run (UNVERIFIED). Static `check(` call sites: hud_ui 102, hud_model 151, hud_detail 24, hud_map 11, hud_shapes 16. `tests/hud_ui.lua` loops scales 0.9 / 1 / 1.2 only (no 110 %).
7. "27 HUD-Module" (also 01 section 2 row 15) is 28 now (`detail.lua`).
8. The node figure "535" in `10-performance.md` matches logs and recount.

### D4. `docs/engineering/ui-ux-sprint-2/01-ui-audit.md`
1. Section 1 `hud-shots ... preview (14 Szenarien)`: PREVIEWS now has 17 entries over 16 scenario names (3 added in 2b, `hud_shots_probe.py:112-134`).
2. A-04 (permanent "UNMAPPED INPUT DEVICE" footer) is fixed in this checkout (`input_router.lua:37-56`, `tests/lobby_router.lua:135-149`); A-06 contrast fixed (`ui/common/tokens.lua:6`).
3. Section 4 "Dialoge mit NO als Standard": true for pause, reconnect, settings and the championship dialog. Exceptions: Rewind SAVE defaults to DISCARD, Rewind library DELETE and main-menu QUIT have no confirmation (`rewind_flow.lua:88-89`, `flow.lua:143`).
4. Section 4 "Mindest-Textgröße 18 Einheiten zentral erzwungen": true for the shell; for the HUD it is convention + the `ui.put` floor, exempt from the static guard (`tests/test_ui_type_scale.py:19-23`), and at HUD SCALE 90 % labels render at 16.2 units.
5. Section 2 row 22 (photo finish = reaction system, no UI screen) is confirmed (`core/reactions/finish.lua`).
6. Menu / championship rows of section 2 were not re-verified here.

### D5. Doc-independent findings for the baseline
1. `tools/validation/settings_hud_probe.py:70` `<=256` combined-node assertion is stale (derived 580).
2. `tools/validation/menu_probe.py:138` node-budget assertion is vacuous (log prefix).
3. In co-op the HUD GUI scene is built twice (solo 534 nodes kept disabled + co-op 44).
4. `.delta/` (774 MB, stale checkout at 021da78) is local-only via `.git/info/exclude`, not in `.gitignore`.
5. The mini-map is 270 of 534 HUD nodes (51 %).
6. The co-op HUD lacks map, callouts, tyre / pit panel and HUD DETAIL.
7. Continuous HUD loops ignore REDUCED MOTION and REDUCED STAGE FLASHES (list in D3.4).
