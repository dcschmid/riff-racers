# Sprint 3 (Particle FX and living tracks): final report (AP-24)

State: 2026-11-22, evidence taken at repository state `b9e0073` (125 commits since `f4e953f`; the commits after it only add documents or replace a path string); base `f4e953f`. The report summarises the packages AP-01 to AP-24. Every number comes from a package document (named) or from the evidence in [`integration/`](integration/); nothing here is newly estimated. Missing things are called `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` or `BLOCKED`. The package documents are written in German; the three closing documents (this one, `11-open-issues.md`, `12-rollback.md`) are in English.

## 1. Verdict

**Sprint 3 is not `DONE`. Status: `PARTIAL`.** The binding gates that could be checked are met; two obstacles remain:

1. **The 18 source acceptance criteria were not checked** (`BLOCKED`, B-01 in `11-open-issues.md`): their wording was in no package brief and is not in the repository. Without them the sprint cannot count as `DONE` by its own rule.
2. **8 of 24 packages are `PARTIAL`** (AP-03, AP-05, AP-09, AP-10, AP-17, AP-22, AP-23, AP-24), with named reasons (section 3); in addition there are the `NOT TESTED` entries (OpenGL with the effects in the picture, co-op, player pit stop, release engine, other hardware) in `11-open-issues.md` §3.

**Binding rules of the package briefs, checked at the final state:**

| Rule | Result | Evidence |
|---|---|---|
| `game.project` read-only | **met**: unchanged, no request | `git diff f4e953f b9e0073 -- game.project` empty; `integration/ownership.json` |
| Gameplay freeze (physics, drift, jumps, collisions, AI, pit, wear/weather, results, rewind, audio/music) | **met**, proven three ways; three named exceptions in protected directories (additive or read-only); audio: no sound call added, **but** RMS 0.12 dB lower (F-13, open) | `10-regression-tests.md` A.4 (static: 0 unexplained files; hash of the race state 32/32 and 10/10 at the final state; engine old/new 5/5), A.5.4 |
| Sprint 1 protected (Blender, assets, models) | **met with one approved exception**: three files of the softer steam jet model (approval of the owner) | `11-open-issues.md` §2.3, §2.4 |
| Sprint 2 protected (UI, HUD, menus, controller) | **met**: no file under `game/ui`, `game/app`, `native`, `game/core/preferences` | `integration/ownership.json` (rows 10, 11: 0 files) |
| Only proven engine APIs and real events | **met**; missing events are `BLOCKED`/`NOT IMPLEMENTED` (overtake, end of drift) | `06-vfx-architecture.md` §2, §9 |
| Twelve drivers, five tracks of Metal World 1 | **met**: every race with twelve drivers; all twelve drivers driven once as the human in the engine (AP-23); no track reinterpreted | `10-regression-tests.md` RT-18; `git diff` empty for the `game/worlds` models and collections |
| Resolutions 1280×800 and 1280×720 | **partly**: AP-21 (visibility) and AP-22 (measurement) in both; some packages only 1280×720 | `11-open-issues.md` T-04 |
| Performance reference Radeon 890M, GPU use verified | **met**: in all 239 accepted runs the engine chose "AMD Radeon 890M Graphics (RADV STRIX1)" over Vulkan; the RTX 5070 was not involved | `09-performance.md` §4 |
| Important game signals not covered | **met, with decisions**: AP-21 checked all five tracks (S-01 to S-09), no effect confirmed as a defect | `07-accessibility.md` §14 to §25 |
| Steam Deck preset not anticipated | **met** | `09-performance.md` §12 |
| No invented assets, measurements, events, limit values | **met**; gaps are named | all documents |
| `./tools/validate`, `./tools/defold build`, `./tools/defold smoke` | **PASS** (numbers in section 6) | `10-regression-tests.md` RT-23 and this report |

## 2. Results by topic

| Topic | Packages | Status | Result | Document |
|---|---|---|---|---|
| Material optimisation | AP-04, AP-05 | PASS / PARTIAL | compact vertex format in `fx.material` and `fx_smoke.material` (−30% particle vertex buffer, measured), two lifecycle bugs fixed; the `tint` correction is **not** applied | 02-defold-particle-optimizations.md |
| Drift | AP-07 | PASS | drift smoke follows the lateral slide and the boost stage; largest per-frame density change −83% (start) and −77% (end), trail length 0.1 s after the start 29 m → 0.5 m; never denser than before | 03-driving-effects.md |
| Ground contact | AP-08 | PASS | dust and spray by the material under the kart (asphalt, pit, shortcut, metal, kerb, shoulder deck, ground); read-only (`game/core/track/material.lua`, named exception E-3) | 03-driving-effects.md |
| Sparks | AP-09 | PARTIAL | contact sparks at wall and kart, metal sparks; wall position derived from the geometry because Bullet only reports a point inside the wall thickness | 03-driving-effects.md |
| Jump and landing | AP-10 | PARTIAL | calm take-off and touch-down puffs; flight path unchanged; `jump_landing` deliberately without an effect of its own | 03-driving-effects.md |
| Crowd | AP-11, AP-17 | PASS / PARTIAL | twelve-driver priorities (emitters 26 of 26, pool 18 of 18) and group reactions of the spectators; effect only near the kart | 06-vfx-architecture.md, 05-crowd-and-event-reactions.md |
| Stage | AP-18 | PASS | stage light and banners follow start, last lap, finish and overtakes; effect small (about +1 to +3% brightness, flags up to 11°) | 05-crowd-and-event-reactions.md |
| Five tracks | AP-12 to AP-16 | PASS | two to three effects per track at real sources; details in the track table | 04-metal-world-effects.md |
| Accessibility | AP-20, AP-21 | PASS | one adapter over the three Sprint 2 settings (decoration only, signals are never dimmed); lightning peak in the engine 1.0 → 0.4 (dimmed, not removed); all five tracks checked in 1280×720 and 1280×800 | 07-accessibility.md |
| LOD | AP-19 | PASS | soft LOD edge, nearest human karts as viewers; engine comparison: with the hard edge every track has a pop in 49 to 98 of 125 race seconds, with the soft edge in none; no decoration group clearly burdens the picture | 08-lod-and-budgets.md |
| 890M performance | AP-03, AP-22 | PARTIAL | 239 accepted runs on the Radeon 890M; **one confirmed regression** (Iron Chorus, median +7.4%), cause spread out | 09-performance.md, 09-performance-baseline.md |
| Stability | AP-23 | PARTIAL | 35 long runs, 326 race starts, 0 messages of the kinds shader, factory, particle, script, graphics; gameplay freeze proven three ways; one bug (F-01) found and fixed | 10-regression-tests.md |

## 3. Package status

16 `PASS`, 8 `PARTIAL`, 0 `BLOCKED`, 0 `FAIL` (status per package as in the final answer and in the document of the package; AP-24 is `PARTIAL` because of the acceptance criteria that could not be supplied).

| Package | Title | Status | Commits | Remark | Document |
|---|---|---|---|---|---|
| AP-01 | Repository check and protection boundaries | **PASS** | 1 (0 code, 1 docs) | no runtime file, no `game.project`; conflict matrix and approval list | `01-repository-guardrails.md` |
| AP-02 | VFX and render inventory | **PASS** | 1 (0 code, 1 docs) | pure inventory; runtime values `NOT MEASURED` (no engine run) | `01-vfx-audit.md` |
| AP-03 | Reference pictures and baseline | **PARTIAL** | 3 (2 code, 1 docs) | two scene groups missing; the source template VFX-01..11 is not in the repository (`BLOCKED`) | `09-performance-baseline.md` |
| AP-04 | Particle materials (Defold 1.14.1) | **PASS** | 3 (2 code, 1 docs) | compact vertex format added (−30% particle vertex buffer); the `tint` correction was prepared but **not** applied | `02-defold-particle-optimizations.md` |
| AP-05 | Particle lifecycle and cleanup | **PARTIAL** | 5 (4 code, 1 docs) | two lifecycle bugs fixed; part of the Riff Rewind playback checked only in a mock and in simulation | `02-defold-particle-optimizations.md (part B)` |
| AP-06 | Event hook-up and effect profiles | **PASS** | 5 (4 code, 1 docs) | overtake as a bus event `BLOCKED`, end of drift `NOT IMPLEMENTED` | `06-vfx-architecture.md` |
| AP-07 | Drift smoke and transitions | **PASS** | 4 (3 code, 1 docs) | soft start and fade-out, never denser than before; OpenGL, co-op, rewind `NOT TESTED` | `03-driving-effects.md` |
| AP-08 | Surface contact and tyre particles | **PASS** | 9 (8 code, 1 docs) | dust by material (with a follow-up); grass, gravel, sand and concrete do not exist in these tracks | `03-driving-effects.md` |
| AP-09 | Collision and metal sparks | **PARTIAL** | 13 (10 code, 3 docs) | sparks proven in the picture; the real contact point of the barrier is not available (`BLOCKED`), wall position derived from geometry; two follow-ups | `03-driving-effects.md` |
| AP-10 | Jump, flight and landing VFX | **PARTIAL** | 4 (3 code, 1 docs) | puffs work, flight path unchanged; puff in the rewind playback, GPU time, OpenGL, co-op, snow still open | `03-driving-effects.md` |
| AP-11 | Twelve-driver priorities | **PASS** | 4 (3 code, 1 docs) | ranking by visibility in the picture `NOT IMPLEMENTED` | `06-vfx-architecture.md (§15 to 20)` |
| AP-12 | Iron Chorus: arena atmosphere | **PASS** | 4 (3 code, 1 docs) | no beat signal that matches the music (148 against 110 BPM): note to the owner | `04-metal-world-effects.md (§1)` |
| AP-13 | Razorline Riot: controlled intensity | **PASS** | 4 (3 code, 1 docs) | restriction on the second effect (stand response is small) | `04-metal-world-effects.md (§2)` |
| AP-14 | Into the Cathedral: monumental depth | **PASS** | 4 (3 code, 1 docs) | with documented limits | `04-metal-world-effects.md (§3)` |
| AP-15 | Thunderforge: forge, sparks, steam | **PASS** | 6 (4 code, 2 docs) | with documented limits; follow-up softer steam jet model (approved by the owner) | `04-metal-world-effects.md (§4)` |
| AP-16 | Frostfire Run: frost without exceeding limits | **PASS** | 11 (8 code, 3 docs) | two follow-ups; the picture gain of the fall-block dust is small and proven on Frostfire only | `04-metal-world-effects.md (§5)` |
| AP-17 | Crowd: group reactions | **PARTIAL** | 4 (3 code, 1 docs) | stands 170 to 234 m from the line on three tracks: effect only near the kart | `05-crowd-and-event-reactions.md` |
| AP-18 | Stage light and banners | **PASS** | 5 (4 code, 1 docs) | effect is small (brightness about +1 to +3%), gaps named; restart kink found and fixed | `05-crowd-and-event-reactions.md (§13)` |
| AP-19 | Visibility LOD and effect budgets | **PASS** | 5 (4 code, 1 docs) | no decoration group clearly burdens the picture; GPU time `NOT MEASURED` | `08-lod-and-budgets.md` |
| AP-20 | Accessibility of the effects | **PASS** | 5 (4 code, 1 docs) | the brightness setting does not reach the particle shaders (already so before, not touched); co-op `NOT TESTED` | `07-accessibility.md` |
| AP-21 | Visibility and accessibility per track | **PASS** | 3 (2 code, 1 docs) | all five tracks in 1280×720 and 1280×800; findings S-01 to S-09, gaps in §24 | `07-accessibility.md (part 2)` |
| AP-22 | Radeon 890M benchmarks before/after | **PARTIAL** | 4 (3 code, 1 docs) | Iron Chorus regression +7.4% median confirmed; the cause is not at the level of one effect group (`BLOCKED`) | `09-performance.md` |
| AP-23 | Long run and complete VFX regression | **PARTIAL** | 15 (6 code, 9 docs) | bug F-01 found and fixed; player pit stop, co-op, release engine `NOT TESTED`; audio level 0.12 dB lower (F-13) | `10-regression-tests.md (part A)` |
| AP-24 | Closing, rollback and controlled integration | **PARTIAL** | 3 (3 code, 0 docs) | reports, rollback probe and ownership check delivered; the 18 source acceptance criteria cannot be checked (`BLOCKED`) | `11-open-issues.md, 12-rollback.md, SPRINT-3-ABSCHLUSSBERICHT.md` |

## 4. Track status (Metal World 1)

| Track | Packages | built | Evidence (load, picture) | Status | open / limits |
|---|---|---|---|---|---|
| Iron Chorus | AP-12 (+ AP-17, AP-18, AP-19, AP-20, AP-21) | Arena response to GO, last lap and finish of a human kart (light, crowd, flames), confetti at the finish from the existing spark pool | no emitter, no shader, no new object; 0.5 µs per frame; pool 14 of 18 | PASS | beat effect `NOT IMPLEMENTED` (148 BPM against 110 BPM, note); OpenGL, co-op, rain, 1280×800 `NOT TESTED`; **regression VFX-01 +7.4% median** (AP-22) |
| Razorline Riot | AP-13 (+ AP-17, AP-18, AP-19, AP-20, AP-21) | Sparks where a press stamp strikes (six presses), response of the stands to GO, last lap, flag, landing on the shortcut | spark streaks still visible 25 m ahead of the kart; picture brightness +1 to +3.6%; no red area added | PASS | second effect small; OpenGL, co-op, rain and snow, 1280×800 `NOT TESTED` |
| Into the Cathedral | AP-14 (+ AP-17, AP-18, AP-19, AP-20, AP-21) | warm ember motes (14 sources) and light pools of the glass windows, no fog wall, no geometry | road +8 to +23% only where light falls; game objects 2,107 → 2,121 of 4,096 | PASS | light cones, fog islands, ash particles `NOT IMPLEMENTED` (sprint rules); OpenGL, co-op, rain `NOT TESTED` |
| Thunderforge | AP-15 + follow-up (+ AP-17, AP-18, AP-19, AP-20, AP-21) | Sparks at the hammer heads (two hammers), steam pulse of the vents, softer steam jet model (approved by the owner) | sparks 0.22 to 0.27% of the picture area; game objects 1,821 → 1,823; particle components 32 → 34 | PASS | music 120 BPM (periodicity 0.854), phase `NOT MEASURED`; S-01 and S-09 (signals, unchanged); OpenGL, co-op, dynamic weather `NOT TESTED` |
| Frostfire Run | AP-16 + two follow-ups (+ AP-17, AP-18, AP-19, AP-20, AP-21) | Ice splinters where the falling ice shelf lands, ash puff at the lava vent, steam puff (back after a follow-up), turned fall-block dust | game objects 2,119 → 2,123, particle components 95 → 99; no limit above 78% | PASS | in snowfall splinters and ash puff are not visible at a distance; OpenGL, co-op `NOT TESTED` |

All five tracks: layout, obstacles, traps, ramps, shortcuts, pit lane, models and `game.project` unchanged; `git diff` is empty for `game/worlds/**/*.model`, `*.collection` and the race collections. No effect is bound to the music (beat: no matching signal).

## 5. Acceptance criteria

### 5.1 The 18 source acceptance criteria: **BLOCKED**

The wording of these 18 criteria is in none of the 24 package briefs, in no file of the repository and in no memory entry about Sprint 3 (file memory and TinyContext searched). It was not reconstructed. As soon as it is available, every criterion can be mapped to an evidence item of this report (sections 2, 4, 6 and `11-open-issues.md`); until then the gate "all binding gates met" counts as **not proven**.

### 5.2 Acceptance of this package (AP-24)

| Acceptance point | Result | Evidence |
|---|---|---|
| Every relevant commit is traceable | **met**: all 125 commits carry the package reference in the subject (`Sprint 3 AP-NN` or `follow-up to AP-NN`) and are separated by kind (code, tests, tools, documentation); the documentation commit of this report comes on top | `integration/commits.json`: 0 commits without a package |
| ... and individually revertible | **partly**: complete rollback and merge rollback exact; every package together with the later ones exact (ladder, 26 of 26); a single commit alone only for 25 of 125 without a conflict; a package alone (all files) only for AP-04, AP-15-FU, AP-24, the runtime parts alone for 5 of 21 packages with a game part (`12-rollback.md` §4) | `12-rollback.md` §1 to §4 |
| No foreign sprints overwritten; outstanding approvals left open | **met**: 13 files outside the sprint's own areas, each explained (3 approved assets, 3 named exceptions, 7 allowed hooks); the approvals F-2, F-3, F-4 and D-01 to D-08 stay open | `11-open-issues.md` §2 |
| `DONE` only with proven acceptance criteria | **not `DONE`** (section 1) | this report |

## 6. Test status

| Check | State / environment | Result |
|---|---|---|
| `./tools/validate` (full) | `899e0f6` (state after the first tool and test changes of AP-24; the file list, the tests of the reports and the runtime probe of the integration tool came after it) | **PASS**: 548 s, 141 Lua modules, 494 Lua files, 617 Python tests |
| `./tools/validate --quick` | `db882e6`, after the closing documents were committed (the 17 slow simulation modules and two long test files are left out, and said so) | **PASS**: 226 s, 572 Python tests |
| `./tools/defold build` | normal environment after the reboot, 09:38; since then no file under `game/`, `assets/` or `game.project` has changed (last game change: development line `FX_BUS`, `149353a`) | **PASS**: 0 errors, 208 s |
| `./tools/defold smoke` | same | **PASS**: `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`, 438 s |
| `./tools/defold audio-smoke --mode race` | HEAD, normal environment | **PASS** (264.5 s, peak −12.07 dB, 0 clipped samples); level against the base: **−0.12 dB RMS** (F-13) |
| Gameplay freeze | static check, hash of the race state (3 arms, 49 keys), engine old/new with two A/A controls; repeated at the final state | **PASS** (32/32 and 10/10 comparisons; 0 unexplained files in protected directories) |
| Long run (AP-23) | 35 engine runs on the Radeon 890M, 326 race starts, 1,261 snapshots | **PASS**: 0 messages shader/factory/particle/script/graphics, scene graph and listeners constant; **PARTIAL** because of the points named in `11-open-issues.md` |
| Riff Rewind playback in the engine | three tracks, Vulkan and OpenGL | **PASS** (0 script errors, before 152 on Razorline) |
| Rollback probe (AP-24) | scratch clone, all 125 commits | **PASS** for complete rollback, merge rollback and ladder; single revert 25/125 (`12-rollback.md`) |
| Ownership check (AP-24) | all 609 changed files against the matrix of AP-01 | **PASS**: 0 unexplained files in foreign areas (13 explained); the third named exception `game/core/track/material.lua` was found (a gap in the AP-23 static check, fixed) |
| Tool tests | `tests/test_vfx_soak.py` (68), `tests/test_vfx_integration.py` (20) | **PASS**; deliberate faults in the tools all caught: 54 (freeze and long run: 52 in AP-23, 2 for the extended protection list) and 20 (integration tool) |

Not run: release engine, player pit stop, co-op, OpenGL with the effects in the picture, hardware other than the Radeon 890M, behaviour after a partial rollback (`11-open-issues.md` §3.3).

## 7. Performance comparison (Radeon 890M, Vulkan, before `f4e953f` against after)

From `09-performance.md` §5 (AP-22; series 1 and 2 of the table; 239 accepted runs in all eight series; twelve drivers, 30 s warm-up and 60 s measuring window, VSync off, HIGH). V = before, N = after; "paired" = median over the repeats of (N − V)/V. **Warning threshold:** median > 5%, P99 > 10%; confirmed only with the same direction in the pairs.

| ID | Scene | Runs V/N | Median ms V → N | Δ | paired | P99 ms V → N | Δ | FPS V → N | Warning |
|---|---|---|---|---|---|---|---|---|---|
| VFX-01 | Iron Chorus dry, 1280×800 (reference) | 10/10 | 12.78 → 13.38 | +4.8% | +7.0% | 26.3 → 28.1 | +7.1% | 78.7 → 74.2 | median **confirmed** |
| VFX-02 | Razorline Riot dry, 1280×800 | 3/3 | 12.68 → 13.17 | +3.9% | +3.9% | 26.0 → 27.3 | +4.9% | 79.5 → 76.1 | – |
| VFX-03 | Into the Cathedral dry, 1280×800 | 8/8 | 9.04 → 9.42 | +4.2% | +4.5% | 19.7 → 20.4 | +3.3% | 106.3 → 102.7 | – |
| VFX-04 | Thunderforge dry, 1280×800 | 3/3 | 10.14 → 10.30 | +1.5% | +1.5% | 21.6 → 20.9 | −3.2% | 94.5 → 94.3 | – |
| VFX-05 | Frostfire Run dry, 1280×800, twelve drivers | 3/3 | 10.69 → 10.82 | +1.2% | −1.5% | 20.3 → 22.0 | +8.1% | 92.5 → 90.5 | – |
| VFX-06 | Iron Chorus dry, 1280×720 | 3/3 | 9.51 → 9.52 | +0.1% | +10.9% | 21.2 → 21.8 | +2.9% | 103.5 → 102.8 | median unconfirmed |
| VFX-07 | Frostfire Run dry, 1280×720 | 3/3 | 10.72 → 10.53 | −1.8% | −1.8% | 20.6 → 21.2 | +2.8% | 91.9 → 94.0 | – |
| VFX-08 | Frostfire Run `heavy_snow`, 1280×800 | 3/3 | 12.62 → 12.65 | +0.2% | +4.8% | 26.1 → 26.7 | +2.1% | 78.2 → 79.9 | – |
| VFX-09 | Thunderforge `heavy_rain`, 1280×800 | 3/3 | 12.51 → 11.96 | −4.4% | +5.4% | 24.3 → 23.5 | −2.9% | 80.2 → 83.5 | median unconfirmed |
| VFX-10 | Iron Chorus `heavy_rain`, 1280×800 | 3/3 | 16.09 → 16.52 | +2.6% | +5.6% | 33.6 → 35.6 | +6.0% | 60.4 → 57.7 | median unconfirmed |
| VFX-11 | Iron Chorus start grid, static, 1280×800 | 3/3 | 10.53 → 10.60 | +0.7% | −0.3% | 17.5 → 17.7 | +0.8% | 94.0 → 93.4 | – |

* **One confirmed regression: Iron Chorus (VFX-01).** Pooled over 31 paired runs: median **+7.4%** (95% interval +6.2 to +11.6%), P99 **+9.4%**; main-thread CPU 102%, GPU time 35 → 32%, memory +4 MiB: the game stays main-thread bound. The cause is **spread out** (staircase over AP-06 to AP-18, every step inside the noise); the Lua micro measurements of all new per-frame costs add up to about 0.07 ms (Lua 5.4, upper bound). `BLOCKED` at group level (B-04), decision D-01.
* **All other ten scenes: no confirmed regression**; three warnings above 5% (VFX-06, -09, -10) are unconfirmed; VFX-03 (Cathedral) +4.5% (+0.7 to +15.4%) lies below the threshold, but is not secured below it.
* **Measurement accuracy:** the same configuration measured twice (A/A control) differs by 2.0% in the median, the runs of one arm spread by 18 to 30%; single steps below about 3% cannot be attributed with the frame time.
* **Memory (AP-23):** process memory rises in steps from visit to visit, **equally on the base and on HEAD** (six runs of ten visits: mean +0.81 against +0.82 MiB per visit); no growth after the tenth visit measured; GPU memory is equal from visit to visit (±0.5%).
* **Not measured:** GPU time per effect group (no counter), release engine, 1920×1080, co-op, other hardware, Steam Deck.

## 8. Branch and commit overview

Branch `sprint3-particle-fx-living-tracks`, branched from `demo` (`f4e953f`) on 2026-11-18, **125 commits** at the evidence state (0 merge commits), pushed to `origin` on the owner's order after the evidence was taken. `main`, `demo`, `origin/main` and `origin/demo` stand unchanged at `f4e953f`: **no conflict with Sprint 1 or 2 is possible, a fast-forward is possible** (`git merge-base --is-ancestor main HEAD`). Changed files: 609 (documentation and evidence 462, game 36, tests 44, tools 64, assets 3).

| Package group | Commits | of which code/tests/tools | of which documentation | Files | Commit range (first–last) |
|---|---|---|---|---|---|
| AP-01 | 1 | 0 | 1 | 1 | `9a365d7–9a365d7` |
| AP-02 | 1 | 0 | 1 | 1 | `f251d59–f251d59` |
| AP-03 | 3 | 2 | 1 | 106 | `230e8d5–ac8b7e5` |
| AP-04 | 3 | 2 | 1 | 31 | `ccc18da–b7c4456` |
| AP-05 | 5 | 4 | 1 | 28 | `df5fb6d–2f8da7d` |
| AP-06 | 5 | 4 | 1 | 11 | `97cf8e9–cd2cbc5` |
| AP-07 | 4 | 3 | 1 | 16 | `758cbae–9093a1c` |
| AP-08 | 9 | 8 | 1 | 38 | `913cfb2–2ff765c` |
| AP-09 | 13 | 10 | 3 | 35 | `74e255d–316b50a` |
| AP-10 | 4 | 3 | 1 | 31 | `fdb30f4–18e92e3` |
| AP-11 | 4 | 3 | 1 | 24 | `75540cd–264210e` |
| AP-12 | 4 | 3 | 1 | 23 | `744438c–f6f19e6` |
| AP-13 | 4 | 3 | 1 | 25 | `6793342–b97423f` |
| AP-14 | 4 | 3 | 1 | 29 | `65c423f–546965a` |
| AP-15 | 4 | 3 | 1 | 29 | `d3ce638–87414e8` |
| AP-15-FU | 2 | 1 | 1 | 9 | `75316ac–9ec5c0b` |
| AP-16 | 4 | 3 | 1 | 32 | `414e98a–b06d232` |
| AP-16-FU | 7 | 5 | 2 | 29 | `5370c1f–4e6f89f` |
| AP-17 | 4 | 3 | 1 | 37 | `6f3faf4–68a0004` |
| AP-18 | 5 | 4 | 1 | 60 | `ad2e0c3–cea8641` |
| AP-19 | 5 | 4 | 1 | 20 | `d6607c4–9c4c252` |
| AP-20 | 5 | 4 | 1 | 31 | `426d91e–dda3dcc` |
| AP-21 | 3 | 2 | 1 | 46 | `9d9eb50–0f7c292` |
| AP-22 | 4 | 3 | 1 | 44 | `7fd56fc–22bdc7d` |
| AP-23 | 15 | 6 | 9 | 112 | `fcd3315–314fa50` |
| AP-24 | 3 | 3 | 0 | 4 | `899e0f6–b9e0073` |

Files by owner (matrix of AP-01): GAMEPLAY-FREEZE (row 13): 3, S1 (row 8): 3, S3 (row 15): 460, S3 (row 16): 2, S3 (row 2): 2, S3 (row 3): 9, S3+S1 (row 5): 3, S3-OTHER: 123, SHARED (row 14): 2, SHARED (row 4): 1, SHARED (row 6): 1.

## 9. Approval list (outstanding)

The complete list, separated by kind, is in `11-open-issues.md` §2. In short:

| Kind | outstanding |
|---|---|
| `game.project`, limits, capacity | **nothing** requested, nothing needed |
| Global shaders and materials | F-2 (premultiply `tint`), F-3 (brightness of the particle shaders), F-4 (a true alpha blend for smoke): **open** |
| Assets | none outstanding (the steam jet model is approved and applied) |
| Cross-sprint files | none outstanding; 13 explained (3 named exceptions E-1 to E-3 in protected directories, for information) |
| Decisions | D-01 to D-08 (Iron Chorus regression, beat, overtakes, strength of the effects, Cathedral LOD, dust, Thunderforge signals, audio level) |
| Hand-overs | Sprint 2: S-02, S-08, texts of the settings; Sprint 1: S-03, S-07, the three assets |

## 10. Rollback

See `12-rollback.md`: complete rollback `git revert --no-commit $(git rev-list f4e953f..HEAD)` (exactly the tree of `f4e953f`), with a merge commit `git revert -m 1`, the ladder per package; a package alone only partly (later packages build on the same game files).

## 11. Next steps (a proposal, not commissioned)

1. Supply the wording of the 18 source acceptance criteria; then a short pass over the evidence.
2. Take the decisions D-01 to D-08 and the approvals F-2 to F-4.
3. Choose the form of integration (fast-forward or a `--no-ff` merge) and only then integrate into `demo`/`main`; **until then nothing is merged**.
4. Optional: one run of the audio smoke with all effects off (about 8 minutes) clarifies F-13.
