# Sprint 3 (Particle FX and living tracks): open items and approvals (AP-24)

State: 2026-11-22, evidence taken at repository state `b9e0073` (125 commits since `f4e953f`; the commits after it only add documents or replace a path string). **This document consolidates what the package documents 01 to 10 left open; it contains no new measurement** beyond what is in [`integration/`](integration/) (commit overview, ownership check of all changed files, rollback probe). The package documents are written in German; the three closing documents (this one, `12-rollback.md`, `SPRINT-3-ABSCHLUSSBERICHT.md`) are in English. Status words: `PASS`, `FAIL`, `PARTIAL`, `BLOCKED`, `NOT IMPLEMENTED`, `NOT TESTED`, `NOT MEASURED`. An approval is something **only the owner** can grant; approvals are listed apart in section 2.

## 1. Summary

* **Open `FAIL`: none.** The only real Sprint 3 bug (F-01, `cheer.lua` in the Riff Rewind playback) is fixed and confirmed in the engine (`10-regression-tests.md`).
* **Approvals waiting for the owner: no change to `game.project`, to limits or to capacity files has been requested**; open are decisions about shaders and look (section 2.2) and eight design/priority questions (2.5).
* **`PARTIAL` packages: 8** (AP-03, AP-05, AP-09, AP-10, AP-17, AP-22, AP-23, AP-24). **`BLOCKED`: 5**, `NOT IMPLEMENTED`: 7, `NOT TESTED`: 11, `NOT MEASURED`: 7 entries.
* **The sprint is not `DONE`**: the 18 source acceptance criteria could not be supplied (B-01), and the packages AP-03, AP-05, AP-09, AP-10, AP-17, AP-22, AP-23 are `PARTIAL` (reasons in the final report); AP-24 itself is because of B-01.

## 2. Approvals and decisions of the owner (kept apart from the technical items)

### 2.1 `game.project`, limits, capacity: **no request**

| Item | Finding | Evidence |
|---|---|---|
| `game.project` | changed in **no** package, not even temporarily: `git diff f4e953f b9e0073 -- game.project` is empty (confirmed) | `integration/ownership.json`, `regression/freeze-static-*.json` |
| Limits (`tools/riff_capacity/limits.json`) | unchanged (not in the list of files outside the sprint's own areas, 2.4) | `integration/ownership.json` |
| Capacity | tightest value: `model.max_count` 310 of 400 on Frostfire Run (77.5%, WARN from 320); no limit above 78%; emitters 64 of 64 by design (CPU emitters in the game measured at 26 of 64 at most); `particle_fx.max_particle_count` `NOT MEASURED` | 01-repository-guardrails.md §4, 04-metal-world-effects.md §5.3 |
| Outlook | every further package that needs CPU emitters beyond the reserve or a new factory component needs an approval (template and diff tool: `./tools/riff-capacity propose`); **none is requested** | 01-repository-guardrails.md §6 |

### 2.2 Global shaders and materials

| ID | Subject | State | Decision needed |
|---|---|---|---|
| F-1 | `game/render/fx.material`, `fx_smoke.material`: compact vertex format (`color` as `TYPE_UNSIGNED_BYTE`, 13 lines each), −30% particle vertex buffer | **applied** in AP-04 (the files belong to S3 by the matrix, row 3), validated, 0 shader/material warnings in three Bob builds; acts on **all** particles | for information; rollback: AP-04 (12-rollback.md) |
| F-2 | `fx.fp`: premultiply `tint` (P-04): `tint` does not fade out so far, with `tint = (1,1,1,0.5)` the colour stays and gets brighter | **prepared and checked, not applied** (test project); changes the picture of all smoke and dust effects, touches the bloom mask in alpha | **approval open** (look and pipeline) |
| F-3 | Particle shaders (`fx.fp`, `wx_*`) do not read `comfort`: REDUCED BRIGHT EFFECTS does not act on track particles | so since before Sprint 3 (V-04 of the audit), **not touched** (`NOT IMPLEMENTED`) | **approval open** (a shader change that affects every particle) |
| F-4 | A true alpha blend for smoke and dust instead of the practically additive `fx_smoke` | not built; would falsify the bloom mask in the alpha of the HDR scene | a look and pipeline decision, **open** |

### 2.3 Assets

| File | Change | Approval |
|---|---|---|
| `assets/processed/metal/tf-steam-jet.glb` | softer steam jet model, shared by Thunderforge and Frostfire Run | **granted** ("owner approval", commit `75316ac`) |
| `assets/licenses/registry.json`, `assets/blender/metal/README.md` | hash and note for the model | together with the model (`75316ac`) |
| new textures, meshes, factories | none | none needed |

Note for Sprint 1: these three files lie in its area; a parallel branch that changes the same files has to reconcile them.

### 2.4 Files outside the sprint's own areas (ownership check against the conflict matrix of AP-01, all 609 changed files: `integration/ownership.json`)

| File | Owner (matrix) | Status | Commits | Reason / approval |
|---|---|---|---|---|
| `game/core/audio/presentation.lua` | GAMEPLAY-FREEZE (row 13) | M | `744438c`, `6f3faf4` | named exception E-1: despite the folder name the **shader palette** (emissive energy and pulse); no audio or music module reads it |
| `game/core/kart/body.script` | GAMEPLAY-FREEZE (row 13) | M | `84c5fce` | named exception E-2: **additive** payload fields `px,py,pz,nx,nz` on the two wall events; the response below does not read them (Bullet collision test on five tracks PASS); AP-09 follow-up, left to the agent by the owner |
| `game/core/track/material.lua` | GAMEPLAY-FREEZE (row 13) | A | `91bd202`, `575dea3`, `74e255d`, `73398f6` | named exception E-3 (found in AP-24): a **new**, read-only file in the `track` directory; AP-08 follow-up ("Mach das bitte auch"); no physics, AI, race-flow or pit module loads it |
| `assets/blender/metal/README.md` | S1 (row 8) | M | `75316ac` | approval of the owner (2.3) |
| `assets/licenses/registry.json` | S1 (row 8) | M | `75316ac` | approval of the owner (2.3) |
| `assets/processed/metal/tf-steam-jet.glb` | S1 (row 8) | M | `75316ac` | approval of the owner (2.3) |
| `game/core/feedback/effects.lua` | S3+S1 (row 5) | M | `97cf8e9`, `74e255d`, `73398f6`, `e7a1e0b`, `fdb30f4`, `75540cd`, `744438c`, `6793342`, `426d91e` | effect part, allowed (matrix row 5, "S3 (effect parts)"); the game's own feedback (sparks, boost) stays |
| `game/core/racers/tyres.lua` | S3+S1 (row 5) | M | `758cbae`, `913cfb2`, `fd99b43`, `575dea3`, `fdb30f4` | effect part, allowed (row 5); tyre smoke and dust |
| `game/core/racers/view.lua` | S3+S1 (row 5) | M | `fd99b43` | small publishing hook (row 5, +7/−1: loads `material` and passes the material under the kart to the tyres) |
| `game/main/bootstrap.script` | SHARED (row 6) | M | `e7a1e0b`, `65c423f`, `d3ce638` | additional `step` calls (row 6: allowed, no changed flow) |
| `game/render/lighting.lua` | SHARED (row 4) | M | `65c423f` | +5 lines, an additive hook for the Cathedral light pools (row 4: "only the most necessary additive hooks") |
| `tools/riff_capacity/demand.py` | SHARED (row 14) | M | `65c423f`, `d3ce638` | spawn model kept up to date (row 14, with a test) |
| `tools/riff_capacity/spawn.py` | SHARED (row 14) | M | `65c423f`, `d3ce638`, `414e98a` | spawn model kept up to date (row 14, with a test) |

`game/ui/**`, `game/app/**`, `native/**`, `game/core/preferences/**`, the race collections, `game/worlds/**/*.model` and `*.collection`, `game/content/{drivers,karts,wheels,environment,pit}/**`: **no change** (rows 8 to 11 of the matrix appear above only with the three assets). Number of files per area: GAMEPLAY-FREEZE (row 13): 3, S1 (row 8): 3, S3 (row 15): 460, S3 (row 16): 2, S3 (row 2): 2, S3 (row 3): 9, S3+S1 (row 5): 3, S3-OTHER: 123, SHARED (row 14): 2, SHARED (row 4): 1, SHARED (row 6): 1.

### 2.5 Decisions of the owner (not an approval of a change, nothing is blocked)

| ID | Package | Question | Evidence |
|---|---|---|---|
| D-01 | AP-22 | Accept the confirmed Iron Chorus regression (median +7.4%, P99 +9.4%, 31 paired runs), investigate it further, or reduce it by taking back single effects on purpose? (Main-thread bound, CPU 102%, GPU time unchanged.) | 09-performance.md §1, §8 |
| D-02 | AP-12 | The visible beat of 148 BPM (light pools, crowd, shader) does not run to the audible music of Iron Chorus (110 BPM). Existing beat effects were left untouched: deliberately not changed, a note. | 04-metal-world-effects.md §1.11 |
| D-03 | AP-17 | Overtakes: the spectators derive them from the rank (approval open); whoever does not want it sets `events.pass.gain` in the profile to 0. | 05-crowd-and-event-reactions.md §12 |
| D-04 | AP-13, AP-17, AP-18 | The effects of the stands, banners and the surge are small on purpose (+1 to +3% brightness, flags up to 11°): more visible would be one number per profile (`finish`, `go`, `banner`, `flame`, cap 1.6 energy). | 05-crowd-and-event-reactions.md §13.13, 04-metal-world-effects.md §2.11 |
| D-05 | AP-19 | Cathedral's unclassified flames and flags (101 entries) run without a distance level; a class for them would thin them out on low levels. | 08-lod-and-budgets.md §12 |
| D-06 | AP-08 | Strength and colour of the dust (`dust.share`, `DUST_PEAK`, `dust.blend`): a matter of taste in the picture. | 03-driving-effects.md (surfaces §8) |
| D-07 | AP-21 | S-01 Thunderforge: the steam cloud of the forge curve fills about 18% of the picture width (an intended hazard signal): lower opacity or size? S-09: should the arc bolt become paler with REDUCED STAGE FLASHES (without disappearing)? | 07-accessibility.md §22 |
| D-08 | AP-23 | Audio level (F-13): RMS on HEAD 0.11 to 0.13 dB below the base, no sound call added, cause open: investigate or accept? | 10-regression-tests.md A.5.4 |

### 2.6 Hand-overs to other sprints

| To | Item | Evidence |
|---|---|---|
| Sprint 2 (UI/HUD) | S-02: on all four shortcuts and in the backstage tunnel (Iron Chorus) the route text stands twice on top of itself (`game/ui/hud/tokens.lua`, `hold` and `follow`). | 07-accessibility.md §22 |
| Sprint 2 (UI/HUD) | S-08: the sky behind the hint text zone is bright on Iron Chorus; the contrast measurement and text with its own outline belong to Sprint 2. | 07-accessibility.md §22 |
| Sprint 2 (settings) | The texts of the settings do not mention the track effects (REDUCED FLASHING, REDUCED BRIGHTNESS and REDUCED MOTION now also act on them). | 07-accessibility.md §12 |
| Sprint 1 (track look) | S-03: Iron Chorus, start: the road is warmly brightened, the orange rival has little contrast; the surge is **not** the cause (lighting and haze of the arena). S-07: pennant chains stand behind the hint text (a prop). | 07-accessibility.md §22 |
| Sprint 1 (assets) | `assets/processed/metal/tf-steam-jet.glb`, `assets/licenses/registry.json` and `assets/blender/metal/README.md` were changed with the owner's approval for the softer steam jet model (commit `75316ac`); whoever changes the metal assets in parallel has to reconcile these three files. | 04-metal-world-effects.md §4.12 |

### 2.7 Approvals already granted (from the commit subjects)

| Commit | Package | Subject |
|---|---|---|
| 75316ac | AP-15-FU | Sprint 3 follow-up to AP-15/AP-16 (owner approval): softer steam jet model tf-steam-jet shared by Thunderforge and Frostfire Run: 19 faceted puffs in  |
| 5370c1f | AP-16-FU | Sprint 3 follow-up to AP-16 (owner: "ja mach das"): the pale steam puff is back on Frostfire Run, and every puff object is turned to face the kart bef |
| 7b7abfc | AP-16-FU | Sprint 3 follow-up 2 to AP-16 (owner: "ja mach das"): the dust of the falling blocks (Cathedral, Thunderforge, Frostfire Run) is turned to face the fo |

Further approvals the owner gave in conversation (AP-08: "Mach das bitte auch" for the material under the kart; AP-09: follow-ups where the decision was left to the agent) are recorded in the package documents and in the project memory, **not** in the commit subjects; they are not proven anew here.

## 3. Open technical items by status

**`FAIL`: none open.** Bugs found and fixed: F-01 (`cheer.lua`, commit `fcd3315`), the restart kink of the stage (AP-18, `ad2e0c3`), two lifecycle bugs (AP-05), measurement artefacts and tool bugs (AP-23: F-03 to F-07 and F-09 to F-11; environment: the machine's NVIDIA driver hung, F-08, and two runs stopped without a proven cause, F-12).

**`PARTIAL` packages:** AP-03 (two scene groups missing; the source template VFX-01..11 is not in the repository (`BLOCKED`)); AP-05 (two lifecycle bugs fixed; part of the Riff Rewind playback checked only in a mock and in simulation); AP-09 (sparks proven in the picture; the real contact point of the barrier is not available (`BLOCKED`), wall position derived from geometry; two follow-ups); AP-10 (puffs work, flight path unchanged; puff in the rewind playback, GPU time, OpenGL, co-op, snow still open); AP-17 (stands 170 to 234 m from the line on three tracks: effect only near the kart); AP-22 (Iron Chorus regression +7.4% median confirmed; the cause is not at the level of one effect group (`BLOCKED`)); AP-23 (bug F-01 found and fixed; player pit stop, co-op, release engine `NOT TESTED`; audio level 0.12 dB lower (F-13)); AP-24 (reports, rollback probe and ownership check delivered; the 18 source acceptance criteria cannot be checked (`BLOCKED`)).

### 3.1 BLOCKED

| ID | Packages | Area | Item | Evidence / next step |
|---|---|---|---|---|
| B-01 | AP-24 | Acceptance | The **18 source acceptance criteria** are in no package brief, in no file of the repository and in no memory entry about Sprint 3 (file memory and TinyContext searched). They were **not checked** here and not reconstructed. What was checked: the acceptance points of every single package (package status) and the binding rules of the package briefs. | The owner supplies the wording of the 18 criteria; mapping them to the evidence is then a short table (§5 of the final report). |
| B-02 | AP-06, AP-17 | Events | Overtake as a bus event: the only detection hangs on the reaction controller (not reliable); a reliable one belongs in the race flow (gameplay freeze). The spectators derive it from the rank themselves (`events.pass.gain` in the profile set to 0 switches that off). | 06-vfx-architecture.md §9, 05-crowd-and-event-reactions.md §12 |
| B-03 | AP-03, AP-22 | Measurement | The source template VFX-01 to VFX-11 is not in the repository; the mapping of the eleven scenes is the one of AP-03. | 09-performance.md §3, §13 |
| B-04 | AP-22 | Performance | The cause of the Iron Chorus regression at the level of **one** effect group: the bisection shows a staircase over AP-06 to AP-18, every step inside the noise, the A/B variants rule out the single groups as the main cause, a control experiment (the before state with the same three groups off) remains unclear. | 09-performance.md §8 |
| B-05 | AP-09 | Sparks | Real contact point and normal of the barrier: Bullet reports it inside the wall thickness (0.25 m behind the surface); the wall position is derived from the track geometry. | 03-driving-effects.md (sparks §8) |

### 3.2 NOT IMPLEMENTED

| ID | Packages | Area | Item | Evidence / next step |
|---|---|---|---|---|
| I-01 | AP-06 | Events | End of drift without boost as an event; collisions, box and hazard in the rewind playback (the recording does not keep them). | 06-vfx-architecture.md §9 |
| I-02 | AP-09 | Sparks | Wood splinters; an effect for the metal material. | 03-driving-effects.md (sparks §8) |
| I-03 | AP-10 | Jump | An effect for `jump_landing` (landing zone, deliberate) and a fan instead of the row of standing sparks when landing (proposal). | 03-driving-effects.md (jump §8) |
| I-04 | AP-11 | Priority | Ranking by **visibility in the picture** instead of distance (would need the camera matrix in the consumer). | 06-vfx-architecture.md §20 |
| I-05 | AP-12 to AP-16 | Tracks | Beat effect (no beat signal that matches the audible music); Cathedral: light cones as geometry, fog islands, own ash particles (sprint rules). | 04-metal-world-effects.md §1.11, §3.11 |
| I-06 | AP-17, AP-18 | Crowd | Championship: stands and banners in the championship pictures (they belong to the UI). | 05-crowd-and-event-reactions.md |
| I-07 | AP-20 | Accessibility | The particle shaders (`fx.fp`, `wx_*`) do not read `comfort`: the brightness setting does not act on track particles (already so before Sprint 3; shader change, see approval F-3). | 07-accessibility.md §12 |

### 3.3 NOT TESTED

| ID | Packages | Area | Item | Evidence / next step |
|---|---|---|---|---|
| T-01 | AP-07 to AP-21 | Graphics | OpenGL path **with the effects in the picture**: built, but only Vulkan seen at runtime. (AP-23: one long-run plan and the rewind playback on Cathedral ran on OpenGL without a message.) | per package document, 10-regression-tests.md RT-17 |
| T-02 | all | Co-op | Co-op split screen with two humans in the engine (only in the Lua test, each viewer alone). | per package document |
| T-03 | AP-07 to AP-18 | Rewind | The **effect** of the effects in the rewind playback in the engine (sparks, puffs: partly deliberately off). AP-23 ran the playback itself on three tracks in the engine without a script error (after the fix F-01). | 10-regression-tests.md RT-10 |
| T-04 | AP-12 to AP-16, AP-19, AP-20 | Resolution | 1280×800 in the packages that only recorded 1280×720 (AP-21 looked at all five tracks in both resolutions, AP-22 measured in 1280×800); 800p reduced/wet/snow/field/shortcut/pit lane `NOT MEASURED`. | 07-accessibility.md §24 |
| T-05 | AP-14 to AP-16 | Quality | Quality levels other than MEDIUM in the engine (proven in the test); HIGH is measured in AP-22. | per package document |
| T-06 | AP-14, AP-15 | Weather | Dynamic weather system (heavy rain, snow) with the effects: the runs were dry; Frostfire in snow: splinters and ash puff are not visible at a distance. | 04-metal-world-effects.md |
| T-07 | AP-12 to AP-16 | Races | A full three-lap race with the effects on **Razorline, Thunderforge and Frostfire** (Iron Chorus and Cathedral: AP-23, full races to the flag; Iron Chorus: one 9-lap race with weather and 13 pit stops). | 10-regression-tests.md RT-11, RT-16 |
| T-08 | AP-23 | Game cases | Pit stop of the **player** (in autoplay the AI requests none), driver change inside a running process (not provided in Quick Race). | 10-regression-tests.md RT-18, RT-19 |
| T-09 | AP-23 | Release | Release engine and the Linux ZIP (`22bdc7d`): built and checked by checksum, **never started**; all runs on the debug engine. | 10-regression-tests.md RT-24 |
| T-10 | AP-22 | Hardware | Hardware other than the Radeon 890M (Steam Deck: not to be anticipated); 1920×1080. | 09-performance.md §12 |
| T-11 | AP-24 | Rollback | Behaviour **after** a partial rollback (are the tests green?): only that the revert applies and the tree equals the state before is checked (stack ladder), not that the reverted state passes the tests. | 12-rollback.md §6 |

### 3.4 NOT MEASURED

| ID | Packages | Area | Item | Evidence / next step |
|---|---|---|---|---|
| M-01 | AP-07 to AP-22 | GPU | GPU time per effect group and per pass, overdraw per group (the engine provides no counter; the time comparisons lie in the noise of a loaded machine). | 08-lod-and-budgets.md §12, 09-performance.md §12 |
| M-02 | AP-12 to AP-16 | Frame time | Frame time around the events (GO, finish, presses) and the layers over one pixel; peaks over full laps and moving fields. | per package document |
| M-03 | AP-01, AP-16 | Limits | `particle_fx.max_particle_count`, `resource.max_resources`, `rig.max_instance_count`, `sound.max_sound_instances` at runtime (the capacity model calls them UNKNOWN; it reports no FAIL). | 01-repository-guardrails.md §4 |
| M-04 | AP-22 | Memory | VRAM/GTT are categories of the shared main memory of the APU; no prediction for other hardware. | 09-performance.md §9 |
| M-05 | AP-23 | Audio | The waveform base against HEAD sample by sample; the cause of the level difference of 0.12 dB RMS (F-13): a run with **all** effects off and a repeat of the arena-off measurement would clarify it. | 10-regression-tests.md A.5.4 |
| M-06 | AP-08 | Weather | Weather value under a roof and between the racing line and the edge. | 03-driving-effects.md (surfaces §8) |
| M-07 | AP-22 | Performance | Cause of the Iron Chorus steps per package (B-04) and the spread of the single runs (18 to 30% per arm). | 09-performance.md §6 |

## 4. Finding lists of the packages

* **S-01 to S-09** (AP-21, visibility): no finding was confirmed as a defect of an effect and changed; S-01 and S-09 are decisions (D-07), S-02 and S-08 go to Sprint 2, S-03 and S-07 to Sprint 1, S-04, S-05 and S-06 are pinned in the test or not a player path (`07-accessibility.md` §22).
* **F-01 to F-13** (AP-23): F-01 fixed; F-02 (memory steps) classified, equal on the base and on HEAD; F-03 to F-07, F-09, F-10, F-11 tool and measurement method, fixed; F-08 environment (NVIDIA driver); F-12 two stalls without a proven cause; **F-13 audio level open** (`10-regression-tests.md` A.6).
* **Findings V-xx** (AP-02, inventory, `01-vfx-audit.md` §8) and **P-xx** (AP-04, `02-defold-particle-optimizations.md`): no open defect except the approval F-2 (`tint`).

## 5. What could not be checked

The **18 source acceptance criteria** (B-01): not checked. Their wording was in no brief; reconstructing it from the package briefs would be an invention. Checked and proven in the final report instead are the acceptance points of each package and the binding rules of the package briefs (gameplay freeze, `game.project` read-only, protection of Sprints 1 and 2, twelve drivers, five tracks, 1280×800 and 1280×720, Radeon 890M).
