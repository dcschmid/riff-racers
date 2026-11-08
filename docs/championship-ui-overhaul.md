# Championship show presentation

> **Superseded in part by [ui-rework-2-0.md](ui-rework-2-0.md) (2026-11-07):** the setup, race results and ceremony screens described below were replaced by the hub, the 3D podium finish and the three-act finale; the 3D stage, rig and trophy foundations here still apply.

## Audit (2026-11-05)

Baseline native captures: `~/Downloads/Riff Racers/Championship-UI-Review/before/1280x720/keyboard/`.
World/track selection already have real registered course imagery, lock-aware view models and shared setup cards. Championship setup has a 4×3 portrait grid and five tiers with a visible Start, but its hero is a still image and its world branch has a missing `buttons` import. Standings use twelve narrow text rows. Ceremony is entirely flat GUI. Career has a rendered trophy shelf without selectable trophy detail. Results have a reusable, skippable clock-driven reveal and finalized immutable data; extend that rather than awarding anything from animation.

Native GUI is a 1280×720 FIT canvas, Lato display/label fonts, 1024 node budget with deferred deletion. Existing `view`, `setup/skin`, `motion`, `glow`, `theme`, navigation and registry-backed audio are reusable. One collection proxy at a time owns race or showcase. The renderer draws 3D through the existing camera/world pass, then GUI; a model is never a GUI node. Presentation must use this lifetime and lighting bridge.

Driver audit: six identities have their own registered model (Mika, Kira, Tex, Nia, Rhythm, Zoe). Jax's existing GLB and animation set are present but the gameplay registry has no own assignment. Luca, Leo, Sage, Valen and Imani have no approved own 3D asset in the repository or Downloads driver production folders. Their existing game mappings use generic placeholders. The presentation must not impersonate those identities with these models. Seven real production rigs have named upper-arm/forearm/hand bones and stand/victory clips, with differing finger and spine hierarchies: new clips are baked per original skeleton, never retargeted by blindly sharing an incompatible skeleton. No driver mesh, source master, roster registration or race asset is changed.

## Production brief

Original reusable stage/podium and universal trophy, stylized game-ready geometry in live Blender MCP. Metres, glTF Y-up/+Z front, opaque vertex-color `Surface`. Three broad podium steps (winner center, second left, third right), gold trophy with a grip-origin stem and open handles. Preserve driver geometry/proportions. Supplement the original rigs with in-place sampled trophy lift/hold, ground planted; use the real hand bone at runtime. No texture dependency and no polygon reduction. Review front/side/hero and engine lift/hold for clearance. New prop masters live in `assets/blender`; exported meshes and per-rig clips in `assets/processed/presentation`. Original design, no third-party prop source.

## Execution contract

1. Extend shared presentation, world/track cards and input-compatible selection; verify native screenshots.
2. Add a disposable native 3D presentation proxy and reusable driver-preview controller; preserve one-scene lifetime and render pipeline.
3. Extend results/standings using finalized rows and actual movement/points; verify navigation and replay.
4. Author stage, trophy and per-rig lift/hold in live Blender MCP; real result IDs, skippable camera and honest missing-asset treatment.
5. Add selectable career trophy detail using existing records; verify earned and locked states.
6. Validate, build, smoke, input-smoke and native presentation journeys; retain screenshots/video and document limitations.

## Delivered design and technical implementation

The show system uses dark indigo surfaces, bright cyan navigation, warm gold achievement accents, magenta concert edges, licensed Lato display type, explicit focus/check/status marks and short clock-driven transitions. The existing `ui/common` input/skin/theme stack remains authoritative. The optional world route opens a panoramic world card and five registered course photographs without adding a forced step before Start. Quick Race's existing world/track cards retain unlock guards and gain course captions / live championship progress. Driver cards, five compact tier cards and Start share one screen. The hero is a real animated model for seven available production identities. Missing own models show an explicit neutral missing-asset card, never another character's face. Jax's supplementary portrait is rendered from his actual existing mesh, without changing the gameplay roster registration.

Race Results use the finalized classification: personal place and appropriate outcome copy, all twelve names/portraits/times/DSQ/DNF, per-race championship points and a short count-up. The points component only reads `rules.movements(run)` and never calls an award/save function. Championship Standings use twelve broadcast rows, last-race gains, real position deltas and the next-course photograph. The Next Race command still resolves `manager.next(run)` and saves before launching the locked difficulty/driver. No track card can launch or skip a series race.

Career retains the existing totals, best sets, records and five difficulty awards. Its trophy shelf now opens earned or locked trophy inspection, with the real slowly rotating 3D cup, world/difficulty, points, champion and completion/title counts. Locked trophies explicitly explain their requirement. No scoring or career calculation was introduced.

### Native 3D

`flow.showcase` chooses the presentation proxy only for driver setup, ceremony and trophy inspection. The existing loader unloads/finalizes the previous proxy; the presentation cleans up spawned actors/props. At most one selected actor, or the real top three, is instantiated. Seven mesh/animation prototypes share the proxy resource cache, and the proxy is released on return to ordinary menus/races. The collection contains the existing postprocessing quad: omitting this produces a black composite even when the 3D world itself is drawn. The native camera matches the GUI FIT canvas, including narrow and ultrawide windows. No GUI node is used as a 3D model, and no global render-pipeline change or project setting/dependency was needed.

The original stage/podium and cup are GLB `Surface` / vertex-color meshes. Center/left/right podium positions correspond to classification places 1/2/3. Original character meshes, proportions, original animations and source files retain their hashes. Supplementary `trophy_raise` (180 sampled frames, ~6 s) and `trophy_hold` (90 frames, ~3 s loop) are baked separately for each original skeleton. Analytic two-link arm posing follows a controlled lift arc over the planted original stand pose; the original hierarchy and the differing finger/spine layouts are retained. No runtime retargeting, new skeleton, mesh decimation or full-character rebuild is involved.

The trophy grip is parented synchronously with `go.set_parent` to the real `model.get_go(actor.url,"hand.R")` bone. A palm offset maintains contact; inverse parent rotation keeps the cup upright while following the animated hand. The native log records hand/cup world positions. Second/third reuse the original standing idle/proud poses. The camera eases toward the champion; restrained 44-piece GUI confetti and existing practical light-pool breathing provide celebration. Confetti is a GUI overlay, not a claim of 3D particle simulation. Skip and classification/career actions are immediately accessible. Seen ceremonies open in the hold presentation.

Semantic audio hooks (`ui_navigate`, `ui_confirm`, `driver_selected`, `race_results`, `championship_points`, `trophy_unlocked`, `championship_victory`) map to existing licensed bank events. No music or external asset was downloaded. `presentation/theme.lua` exposes stage/trophy bindings, palette and lighting; original world artwork and the existing UI theme resolver remain world data. The universal stage is genre-neutral concert/racing imagery, with Metal's accent override.

### Asset limits

Own 3D geometry and references are missing for **Luca Moretti, Leo Cruz, Sage Chen, Valen Koa and Imani Reed**. Their canonical IDs, names, points and podium positions work, but these podium slots remain explicitly empty/missing. An unproduced champion cannot perform a real trophy lift until its approved own model and compatible arm/hand rig exist. This is an open acceptance gap, not a completed placeholder. The existing approved six models plus Jax have been reused without remodelling; no new numeric 90/100 reference-fidelity certification is claimed.

Owner follow-up: all twelve drivers and karts will be overhauled in a later asset-production pass. The current seven model bindings are an interim integration state; the five missing identities are planned asset deliveries. Integrating the replacements will require checking preview framing, skeleton compatibility, hand attachments and trophy clips against the new models. This UI delivery does not include a roster rebuild.

### Verification and evidence

`tools/defold show-review` renders actual game screens and records native GPU ceremony video from isolated, explicitly synthetic series fixtures. `show-input` uses real XTest keyboard/mouse or Linux uinput controller events; its ledger compares the complete standings and career totals across skip, classification, replay, earned/locked trophies and next-race launch. Synthetic UI fixtures are not presented as proof of racing five real races. The separate existing native championship probe drives ordinary controls through all five full tracks, restart/save/reload and real classification; its ceremony residence now allows a complete lift and its Python runner records the real result ceremony.

Native visual coverage: 1280×720, 1024×768 and 2560×1080. Every available own model has been rendered as champion; a Kira AI champion with Imani outside the podium and an explicitly missing Imani model case are retained. The logs identify the actual Vulkan adapter as NVIDIA GeForce RTX 5070 Laptop GPU. This identifies the renderer used; it is not a target-platform performance certification or an FPS claim. Existing node budgets and model/material contracts remain unchanged.

Screenshots/video: `~/Downloads/Riff Racers/Championship-UI-Review/` (`before`, `after`, native journey copy). Logs and validator reports: `build/show-*.log`; Semgrep results: `build/show-semgrep.json`. Python Semgrep scans the helper scripts; Lua is not claimed as scanned. Its four subprocess warnings concern explicit argument-vector calls with `shell=False` (including existing wrapper calls), reviewed as false positives; no shell interpolation is used.

Observed native node maxima in the review logs: driver setup 237, ceremony 139, results 140, standings 165 and career 149. Even deferred old/new setup views stay below the unchanged 1024-node GUI limit. The new processed presentation directory is approximately 4.3 MB plus the two small Jax portraits; the `.blend` master is not a runtime resource. These are measured resource/layout facts, not an inferred framerate guarantee.

Complete changed/new file inventory: [championship-ui-files.txt](championship-ui-files.txt). The main implementation files are `game/ui/presentation/{scene.script,driver_preview.lua,camera.lua,theme.lua,catalog.lua}`, `game/ui/championship/{presentation,world_cards,track_card,race_results,points_gain,standings,ceremony}.lua`, and `game/ui/career/trophy_preview.lua`. Generated `.model`, `.animationset`, `.factory`, `.go`, collection and proxy resources are reproducible through the existing shell generator plus `tools/asset_import/show_presentation.py`.

The **new real five-race journey** passed with twelve finalized results per race, restart after race two and identical completion data after reload. In this run **Valen Koa (AI)** won; the player Mika finished third with **63 career points**, two podiums, zero race wins and no world-title trophy. The native podium correctly logs Valen as place 1 with `model=false`, Nia place 2 and Mika place 3 with their real models. This is a concrete missing-asset limit: the real winning Valen cannot lift a trophy until his approved model exists. The seven available rigs' complete trophy lifts and the outside-podium player case are separately exercised through the explicitly synthetic, native-rendered visual fixtures. Actual native journey evidence and video are copied to `~/Downloads/Riff Racers/Championship-UI-Review/native-championship/`.

The ceremony now reveals a twelve-driver final classification overlay after the trophy moment (7 s), or immediately on Skip; the full standings and career actions remain immediately usable throughout.

Driver-preview framing now uses measured deformed standing bounds for all seven original models (1.696–2.255 m including their original scales); it adjusts camera distance/target instead of resizing characters. Every identity is reviewed separately at all three window formats.

`championship/row.lua` is the common identity-row component for race results, series standings and the ceremony classification, including real portraits, pending-asset treatment, rank and player emphasis. Difficulty selection also has a physical check mark, independent of its color highlight. Result headers use the player's actual finished/DNF/DSQ state; zero-point results do not play a points-celebration cue. Standings animate from the real previous row toward the final position, with the previous-points baseline and already finalized gain.

## Final verification results

| Check | Result |
| --- | --- |
| Defold MCP archive build | Passed, pinned Bob 1.14.0 |
| Final `./tools/defold build` | Passed (current source/resources) |
| Complete Lua/gameplay validation phase | Passed: all five tracks, AI, pitlane/exploit, championship, career/save, weather, controls and UI models |
| Current source syntax | Passed, 378 Lua/script files |
| Complete Python suite | Passed, 251 tests; includes the three new source/rig/lift/prop checks |
| Fresh content/legal verification | Passed for all five tracks, generated resources, original input hashes, new GLBs, source master and credits |
| Final native `smoke` | Passed: three valid laps, Bullet, five-driver fixture |
| Final native `input-smoke` | Passed: keyboard start/acceleration/drift/boost/pause/recovery/restart |
| Native championship navigation | Keyboard/mouse and virtual controller passed, five tiers, Start, independent Quick Race, Continue, career/filter/back/restart cancellation |
| New show input journey | Keyboard/mouse and virtual controller passed: Skip, classification, replay, earned/locked trophies, back, details/reopen and immediate locked race four; unchanged complete standings and career totals |
| Real championship journey | Passed: five full races × twelve classifications, restart after race two, completion reload; player 63 points, AI champion Valen Koa |
| Visual QA | All seven available models as champion; all seven driver previews in all three formats; world/route, results including DNF/DSQ, standings/movement, ceremony/classification, career and trophy inspection |
| Graphics adapters | Actual native scene rendered with Vulkan and OpenGL; logs identify NVIDIA hardware |
| Semgrep | 151 Python rules over seven helper files; four explicit argument-vector subprocess calls reviewed as false positives, no shell interpolation; no Lua scan claimed |
| Worktree checks | `git diff --check` passed; original character meshes/clips/source assets preserved |

Validation chronology is explicit: the original full `./tools/validate` run completed its entire Lua/gameplay phase, then two Python tests rejected the new asset entry's registration category. The original project-authored art was moved into the existing `local_assets` section with its CC0 declaration; no allowlist or negative validation case was weakened. Fresh content/license checks and the entire 251-test Python suite then passed. An intervening run also hit the existing graphics-start fixture during a concurrent build; its standalone eight tests and the complete suite passed without concurrent builds. The hour-long unchanged Lua gameplay suite was not repeated for this metadata-only correction. The report does not label the initial failed wrapper invocation as an exit-zero run.

Final screenshots and videos are indexed in `~/Downloads/Riff Racers/Championship-UI-Review/README.md`. `after/championship-victory-h264.mp4` is an 8-second native-rendered, synthetic-result visual fixture with real models and real skeletal trophy motion. `native-championship/resume-final-ceremony-h264.mp4` records the actual five-race outcome, including Valen's explicit missing-model slot. Earlier failed/framing iterations are separated under `iterations/`; they are not presented as the final implementation.

Remaining acceptance gap: five approved own driver models/rigs and associated animation delivery (Luca Moretti, Leo Cruz, Sage Chen, Valen Koa, Imani Reed). No generic replacement is presented as one of those drivers. The real Valen AI-champion run demonstrates the exact limitation. The seven available production identities, native podium/trophy/camera, ranking/results, route selection and trophy-room flows are implemented and exercised. Physical-controller certification and a new numeric 90/100 reference score are not claimed.
