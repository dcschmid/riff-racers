# Sprint 3 (Particle FX and living tracks): rollback (AP-24)

State: 2026-11-22, evidence taken at repository state `b9e0073` (125 commits since `f4e953f`; the commits after it only add documents or replace a path string); base `f4e953f` (`main`, `demo` and `origin/main` all stand there). **Nothing is merged into `main`/`demo`; there is nothing that would have to be rolled back before the owner integrates.** Every statement of this document was **tried**: `python3 tools/vfx_integration_report.py rollback` performs each revert in a **separate scratch clone** (no branch and no worktree is added to this repository) and compares the resulting tree with the expected one (evidence: [`integration/rollback.json`](integration/rollback.json)). The package documents are written in German; this document is in English.

## 1. Summary

* **Everything back at once: tried, exact.** All 125 commits, newest first, give **exactly the tree of `f4e953f`** (`full.equals_base_tree = True`).
* **Integrated as a merge commit: tried, exact.** `git merge --no-ff` into `f4e953f`, then `git revert -m 1` gives exactly the tree of `f4e953f` (`True`).
* **A package together with everything built after it (stack ladder): tried, exact for 26 of 26 package groups**: the tree equals exactly the state directly before the package.
* **A single commit or a single package alone: only partly, the package stack is real.** 25 of 125 commits revert cleanly on their own (code commits: 22 of 89). The **runtime parts** (`game/`, `assets/`) alone revert for only 5 of 21 package groups with a game part (AP-04, AP-15-FU, AP-20, AP-22, AP-23): for all the others later packages carried on in the same game files (mostly `vfx.json`/`vfx.lua`, `devcap.lua`, `effects.lua`). The tried way for a single package is the ladder (section 3). Whether a reverted state passes the tests is **not checked** (`NOT TESTED`, section 6).
* **The development switches (`racing.cap_*`) are no rollback for players**: `dev_config` returns the default in a release (`game/core/build_info.lua`).

## 2. Complete rollback

### 2.1 Before integration

The branch `sprint3-particle-fx-living-tracks` is on `origin` (pushed on the owner's order). `main` and `demo` are unchanged (`f4e953f`). Discarding means: do not integrate the branch; `main` stays as it is. What arose outside the repository (`build/`, videos, memory) is not part of it.

### 2.2 After an integration without a merge commit (fast-forward)

`main` is an ancestor of the branch, a fast-forward is possible. Back to the state `f4e953f` (tried, gives exactly its tree):

```
git revert --no-commit $(git rev-list f4e953f..HEAD)     # newest first, as tested
git commit -m "Revert Sprint 3 (AP-01 to AP-24)"
```

### 2.3 After an integration with a merge commit (`--no-ff`)

One single revert point (tried, gives exactly the tree of `f4e953f`):

```
git revert -m 1 <merge commit>
```

Which of the two forms is chosen is the owner's decision; the merge commit makes the complete rollback **one** command.

## 3. Rollback ladder: a package together with everything after it

For each package group: all commits from the head down to the first commit of the package, newest first (documentation commits included). Tried: the revert applies **without a conflict** and the tree equals **exactly** the state directly before the package.

```
git revert --no-commit $(git rev-list <first commit>^..HEAD)
git commit -m "Revert Sprint 3 from <package>"
```

| Package (group) | first commit | commits to revert | tree = state before | state before |
|---|---|---|---|---|
| AP-01 | `9a365d7` | 125 | yes | `f4e953f` |
| AP-02 | `f251d59` | 124 | yes | `9a365d7` |
| AP-03 | `230e8d5` | 123 | yes | `f251d59` |
| AP-04 | `ccc18da` | 120 | yes | `ac8b7e5` |
| AP-05 | `df5fb6d` | 117 | yes | `b7c4456` |
| AP-06 | `97cf8e9` | 112 | yes | `2f8da7d` |
| AP-07 | `758cbae` | 107 | yes | `cd2cbc5` |
| AP-08 | `913cfb2` | 103 | yes | `9093a1c` |
| AP-09 | `74e255d` | 94 | yes | `2ff765c` |
| AP-10 | `fdb30f4` | 81 | yes | `316b50a` |
| AP-11 | `75540cd` | 77 | yes | `18e92e3` |
| AP-12 | `744438c` | 73 | yes | `264210e` |
| AP-13 | `6793342` | 69 | yes | `f6f19e6` |
| AP-14 | `65c423f` | 65 | yes | `b97423f` |
| AP-15 | `d3ce638` | 61 | yes | `546965a` |
| AP-16 | `414e98a` | 57 | yes | `87414e8` |
| AP-15-FU | `75316ac` | 53 | yes | `b06d232` |
| AP-16-FU | `5370c1f` | 51 | yes | `9ec5c0b` |
| AP-17 | `6f3faf4` | 44 | yes | `4e6f89f` |
| AP-18 | `ad2e0c3` | 40 | yes | `68a0004` |
| AP-19 | `d6607c4` | 35 | yes | `cea8641` |
| AP-20 | `426d91e` | 30 | yes | `9c4c252` |
| AP-21 | `9d9eb50` | 25 | yes | `dda3dcc` |
| AP-22 | `7fd56fc` | 22 | yes | `0f7c292` |
| AP-23 | `fcd3315` | 18 | yes | `22bdc7d` |
| AP-24 | `899e0f6` | 3 | yes | `314fa50` |

(`-FU` marks the follow-ups that completed a package later: `AP-15-FU` the softer steam jet model, `AP-16-FU` steam puff and fall-block dust.)

## 4. One package alone (only its non-documentation commits)

Two questions per package, both on the final state and without the documentation commits:

1. **All files** (`alone`): can the code, test and tool commits of the package be reverted together cleanly with `git revert`? `git revert` stops at the **first** conflict; the column names only its files, not all that would collide.
2. **Runtime files only** (`runtime`): can the parts of these commits in `game/`, `assets/` and `game.project` (what the running game is made of) be reverse-applied alone while tests and tools stay? That is the revert a player would notice. A patch that no longer fits counts as a conflict (no 3-way merge); the first failing commit and the files of its patch are named. The tests and tools of the package would then point at nothing (section 6).

| Package | Code commits (newest first) | all files alone | first conflict (files) | runtime files alone | runtime: failing commit and files | to take along so that all files revert |
|---|---|---|---|---|---|---|
| AP-03 | `0f2c73e`, `230e8d5` | no | `tools/vfx_baseline.py` | no game file | – | 1 packages (1 commits) |
| AP-04 | `8035585`, `ccc18da` | yes | – | yes (1 patches) | – | – |
| AP-05 | `c62a707`, `ea3c5ad`, `dbb8a76`, `df5fb6d` | no | `game/main/render_benchmark.lua` | no | `dbb8a76`: `game/main/render_benchmark.lua` | 19 packages (47 commits) |
| AP-06 | `537ddcc`, `2fd1c98`, `b8f7dbf`, `97cf8e9` | no | `tests/vfx_events.lua` | no | `b8f7dbf`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/feedback/gate.lua` | 19 packages (64 commits) |
| AP-07 | `7656b21`, `09c8f1f`, `758cbae` | no | `tools/vfx_drift_capture.py` | no | `09c8f1f`: `game/render/tyre_smoke.lua`, `game/render/wx_smoke.material`, `game/render/wx_smoke.vp` | 14 packages (24 commits) |
| AP-08 | `2ff765c`, `575dea3`, `3cb2d45`, `fd99b43`, `91bd202`, `8753f41`, `c7aa3f0`, `913cfb2` | no | `tools/vfx_surface_capture.py` | no | `575dea3`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/racers/tyres.lua`, `game/core/track/material.lua` | 15 packages (40 commits) |
| AP-09 | `d5f5aa6`, `358958d`, `e7a1e0b`, `0f933bb`, `2f1736a`, `73398f6`, `84c5fce`, `2450157`, `1a9c0f6`, `74e255d` | no | `tools/vfx_rewind_capture.py`, `tools/vfx_surface_capture.py` | no | `e7a1e0b`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/feedback/effects.lua`, `game/core/feedback/hits.lua`, `game/main/bootstrap.script`, `game/main/devcap.lua` | 16 packages (49 commits) |
| AP-10 | `0063318`, `3c774a3`, `fdb30f4` | no | `tools/vfx_surface_bench.lua` | no | `fdb30f4`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/feedback/effects.lua`, `game/core/feedback/hits.lua`, `game/core/feedback/jumps.lua`, `game/core/racers/tyres.lua`, `game/main/devcap.lua`, `game/render/tyre_smoke.lua` | 14 packages (38 commits) |
| AP-11 | `2bebe85`, `aa3ad3e`, `75540cd` | no | `tools/vfx_surface_bench.lua` | no | `75540cd`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/feedback/effects.lua`, `game/core/feedback/gate.lua`, `game/core/feedback/hits.lua`, `game/core/feedback/jumps.lua`, `game/main/devcap.lua`, `game/render/tyre_smoke.lua` | 13 packages (35 commits) |
| AP-12 | `2981f55`, `2f511f8`, `744438c` | no | `tools/vfx_surface_bench.lua` | no | `744438c`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/audio/presentation.lua`, `game/core/environment/cheer.lua`, `game/core/environment/life.lua`, `game/core/feedback/effects.lua`, `game/main/devcap.lua` | 12 packages (32 commits) |
| AP-13 | `eb997a1`, `07301a4`, `6793342` | no | `tools/vfx_razor_ab.py`, `tools/vfx_razor_look.py`, `tools/vfx_surface_bench.lua` | no | `6793342`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/cheer.lua`, `game/core/feedback/effects.lua`, `game/core/feedback/strikes.lua`, `game/main/devcap.lua` | 11 packages (29 commits) |
| AP-14 | `925b21c`, `4975cfc`, `65c423f` | no | `tools/vfx_surface_bench.lua` | no | `65c423f`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/depth.lua`, `game/core/environment/fx.lua`, `game/core/environment/life.lua`, `game/main/bootstrap.script`, `game/main/devcap.lua`, `game/render/lighting.lua` | 10 packages (26 commits) |
| AP-15 | `852ccda`, `e090a32`, `d3ce638` | no | `tools/vfx_razor_ab.py`, `tools/vfx_surface_bench.lua` | no | `d3ce638`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/fx.lua`, `game/core/environment/steam.lua`, `game/core/feedback/strikes.lua`, `game/main/bootstrap.script`, `game/main/devcap.lua` | 9 packages (22 commits) |
| AP-15-FU | `75316ac` | yes | – | yes (1 patches) | – | – |
| AP-16 | `11bc098`, `0a82422`, `414e98a` | no | `tools/vfx_razor_ab.py`, `tools/vfx_surface_bench.lua` | no | `414e98a`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/steam.lua`, `game/core/feedback/strikes.lua` | 8 packages (20 commits) |
| AP-16-FU | `abde257`, `51ba098`, `7b7abfc`, `3a20f63`, `5370c1f` | no | `tools/vfx_razor_ab.py` | no | `5370c1f`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/fx.lua` | 7 packages (15 commits) |
| AP-17 | `2a8527e`, `ca7acbb`, `6f3faf4` | no | `tools/vfx_razor_ab.py`, `tools/vfx_surface_bench.lua` | no | `6f3faf4`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/audio/presentation.lua`, `game/core/environment/cheer.lua`, `game/core/environment/crowd.lua`, `game/core/environment/life.lua`, `game/main/devcap.lua` | 6 packages (12 commits) |
| AP-18 | `c471c2d`, `9a041b8`, `aff9723`, `ad2e0c3` | no | `tests/test_validate_suite.py`, `tests/test_vfx_stage.py`, `tools/validation/lua_modules.py` | no | `aff9723`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/cheer.lua`, `game/core/environment/crowd.lua`, `game/core/environment/life.lua`, `game/core/environment/passes.lua`, `game/main/devcap.lua` | 5 packages (9 commits) |
| AP-19 | `364b7b1`, `b182392`, `e61d457`, `d6607c4` | no | `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | no | `e61d457`: `game/main/devcap.lua`, `game/main/render_benchmark.lua` | 4 packages (6 commits) |
| AP-20 | `fa1993f`, `b11e5ba`, `9d0c8c9`, `426d91e` | no | `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | yes (2 patches) | – | 3 packages (3 commits) |
| AP-21 | `fb25982`, `9d9eb50` | no | `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | no game file | – | 2 packages (2 commits) |
| AP-22 | `31579f3`, `7fa91b4`, `7fd56fc` | no | `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | yes (1 patches) | – | 1 packages (1 commits) |
| AP-23 | `3725629`, `c0fb25f`, `8844e08`, `43e7af2`, `149353a`, `fcd3315` | no | `tests/test_vfx_soak.py` | yes (2 patches) | – | 1 packages (3 commits) |
| AP-24 | `b9e0073`, `193d86d`, `899e0f6` | yes | – | no game file | – | – |

**All files:** reverting cleanly on its own are AP-04, AP-15-FU, AP-24.

**Runtime files only:** 21 of the 24 package groups change files in `game/`, `assets/` or `game.project`. The runtime parts of **5** of them can be reverted alone (AP-04, AP-15-FU, AP-20, AP-22, AP-23). For **16** later packages **carried on in the same game files**, so the revert alone no longer fits (AP-05, AP-06, AP-07, AP-08, AP-09, AP-10, AP-11, AP-12, AP-13, AP-14, AP-15, AP-16, AP-16-FU, AP-17, AP-18, AP-19). The packages therefore build on each other in the **game files**, most often in `game/content/foundation/vfx.json` and the `vfx.lua` generated from it (every package appended profiles), `game/main/devcap.lua` and `game/core/feedback/effects.lua`.

The game files that collide most often (number of packages whose revert fails there): `game/content/foundation/vfx.json` (13), `game/content/foundation/vfx.lua` (13), `game/main/devcap.lua` (10), `game/core/feedback/effects.lua` (5), `game/core/environment/cheer.lua` (4), `game/core/environment/life.lua` (4), `game/render/tyre_smoke.lua` (3), `game/core/feedback/hits.lua` (3).

**Consequence:** for a package the **ladder** (section 3) is the tried way; pulling single packages out of the middle needs manual work in these files (remove the package's lines, check everything). I did **not** try that manual way (`NOT TESTED`).

### Single commits

Of 125 commits, **25** revert cleanly on their own (code: 22, documentation: 3); with a conflict: **100** (code: 67, documentation: 33). The list per commit is in `integration/rollback.json` (`single.commits`) and in Appendix A.

## 5. What a rollback touches besides code

| Subject | Effect of the revert |
|---|---|
| `assets/processed/metal/tf-steam-jet.glb`, `assets/licenses/registry.json`, `assets/blender/metal/README.md` | return to the state before Sprint 3 with the revert of `75316ac` (AP-15-FU); the metal assets of Sprint 1 are not touched otherwise |
| Race collections, generator (`presentation_assets.py`) | unchanged: nothing has to be regenerated |
| `game.project`, limits | unchanged: nothing to take back |
| `game/core/track/material.lua` (new), `game/core/audio/presentation.lua`, `game/core/kart/body.script` | the complete rollback removes the file or restores the lines (the tree is exactly that of `f4e953f`); a partial rollback of AP-08 or AP-09 concerns them |
| Development switches `racing.cap_*`, line `FX_BUS` in `render_benchmark.lua` | effective in development builds only; no effect in a release |
| Save games, settings | no new setting and no new save field (approval F-06 of the AP-01 list was never triggered) |
| `build/`, memory, videos | not part of the repository; stay where they are |

## 6. What is not checked

* **Behaviour after a partial rollback** (`./tools/validate`, build, smoke on the reverted state): `NOT TESTED`. With the **complete rollback** the tree is identical to `f4e953f`, the state that was built and run in several engine runs in AP-22 and AP-23 (`build/ap22/before`: long-run plans `same`, `repeat`, `snow`, audio smoke).
* **The manual way** to pull a package out of the middle (section 4): `NOT TESTED`.
* **Rollback after further commits of other sprints** on `main`: not checkable as long as there are none (`main` stands at `f4e953f`); then the probe (`tools/vfx_integration_report.py rollback --base main --head <branch>`) has to be repeated.

## 7. Commands (to repeat the probe)

```
python3 tools/vfx_integration_report.py commits   --out build/ap24/commits.json
python3 tools/vfx_integration_report.py ownership --out build/ap24/ownership.json
python3 tools/vfx_integration_report.py rollback  --out build/ap24/rollback.json     # about two minutes, scratch clone in /tmp
python3 -m unittest tests.test_vfx_integration                                       # 20 tests, 20 mutations caught
```

## Appendix A: commit list (all 125 commits, oldest first)

"reverts alone" = `git revert` of this one commit on the final state without a conflict (the probe runs over `b9e0073`; every later commit is therefore missing in this column: `–`).

| Commit | Package | Kind | Files | reverts alone | Subject (shortened) |
|---|---|---|---|---|---|
| `9a365d7` | AP-01 | docs | 1 | yes | Sprint 3 AP-01: repository check and guardrails (docs only) |
| `f251d59` | AP-02 | docs | 1 | no | Sprint 3 AP-02: VFX and render inventory (docs only) |
| `230e8d5` | AP-03 | code | 1 | no | Sprint 3 AP-03: baseline runner for stills, profiler frames, load time and frame times |
| `0f2c73e` | AP-03 | code | 1 | no | Sprint 3 AP-03: baseline runner fixes found while measuring |
| `ac8b7e5` | AP-03 | docs | 105 | yes | Sprint 3 AP-03: performance baseline, image references and capacity overview |
| `ccc18da` | AP-04 | code | 2 | yes | Sprint 3 AP-04: compact colour vertex attribute for the particle materials |
| `8035585` | AP-04 | code | 9 | yes | Sprint 3 AP-04: particle material A/B probe |
| `b7c4456` | AP-04 | docs | 20 | no | Sprint 3 AP-04: particle material matrix, findings and probe results |
| `df5fb6d` | AP-05 | code | 1 | no | Sprint 3 AP-05: world particle effects: no second instance over a dying one, clear on a focus cut |
| `dbb8a76` | AP-05 | code | 1 | no | Sprint 3 AP-05: opt-in FX census for the development profiler |
| `ea3c5ad` | AP-05 | code | 2 | yes | Sprint 3 AP-05: regression tests for the particle lifecycle |
| `c62a707` | AP-05 | code | 13 | yes | Sprint 3 AP-05: lifecycle probe, engine run driver, report and simulation tools |
| `2f8da7d` | AP-05 | docs | 11 | no | Sprint 3 AP-05: lifecycle table, findings, measurements and regression test list |
| `97cf8e9` | AP-06 | code | 1 | no | Sprint 3 AP-06: effects feedback binds one listener set per bus |
| `b8f7dbf` | AP-06 | code | 3 | no | Sprint 3 AP-06: VFX event profiles and the cue gate over the existing race bus |
| `2fd1c98` | AP-06 | code | 2 | no | Sprint 3 AP-06: tests for event duplicates, missing data, listener sets and decoupling |
| `537ddcc` | AP-06 | code | 3 | yes | Sprint 3 AP-06: race bus census tool and its 200 s results on five tracks |
| `cd2cbc5` | AP-06 | docs | 2 | no | Sprint 3 AP-06: VFX event architecture document and regression test list |
| `758cbae` | AP-07 | code | 2 | no | Sprint 3 AP-07: drift smoke follows the slide and the boost tier, with a trail of its own smoke |
| `09c8f1f` | AP-07 | code | 3 | no | Sprint 3 AP-07: a smoke puff takes the smoke its wheel made when the puff was emitted |
| `7656b21` | AP-07 | code | 5 | no | Sprint 3 AP-07: drift census, shader simulation, CPU bench and engine drift capture tools |
| `9093a1c` | AP-07 | docs | 6 | no | Sprint 3 AP-07: driving effects document (drift section), before/after images, regression list |
| `913cfb2` | AP-08 | code | 3 | no | Sprint 3 AP-08: shared trail module, generic dust beside the road, ground height trail |
| `c7aa3f0` | AP-08 | code | 8 | no | Sprint 3 AP-08: tan dust in the smoke field, spray and smoke born with the value and the ground of their emission |
| `8753f41` | AP-08 | code | 4 | no | Sprint 3 AP-08: surface census, local weather census, CPU bench and engine surface capture tools |
| `4159aea` | AP-08 | docs | 10 | no | Sprint 3 AP-08: surfaces and tyre particles section, before/after images, regression list |
| `91bd202` | AP-08 | code | 6 | no | Sprint 3 AP-08: track material (asphalt, pit, route, metal, kerb, deck, ground), read-only |
| `fd99b43` | AP-08 | code | 5 | no | Sprint 3 AP-08: dust only on the ground material, in the colour of the track's floor |
| `3cb2d45` | AP-08 | code | 8 | no | Sprint 3 AP-08: material section, material probes before/after, doc corrections |
| `575dea3` | AP-08 | code | 7 | no | Sprint 3 AP-08: shoulder deck throws a light grit (45 %), dust design data in vfx.json |
| `2ff765c` | AP-08 | code | 6 | no | Sprint 3 AP-08: material decisions documented, Frostfire/deck/Cathedral probe images, capture tool labels |
| `74e255d` | AP-09 | code | 6 | no | Sprint 3 AP-09: contact sparks for hard hits, scrapes and hard landings from the existing spark pool |
| `1a9c0f6` | AP-09 | code | 5 | no | Sprint 3 AP-09: spark tests against the real contact resolver, tracks and pool, plus the race-unchanged proof |
| `2450157` | AP-09 | code | 4 | no | Sprint 3 AP-09: spark census, spark capture scenarios with two-point clock calibration, CPU bench cases |
| `c949d8a` | AP-09 | docs | 7 | no | Sprint 3 AP-09: sparks section (triggers, fallbacks, measurements), contact images, regression list |
| `84c5fce` | AP-09 | code | 1 | yes | Sprint 3 AP-09: wall events carry the contact point and the normal (additive payload fields only) |
| `73398f6` | AP-09 | code | 6 | no | Sprint 3 AP-09: real contact data, wall material (chips of stone and ice), metal-route colour at walls, sparks in the  |
| `2f1736a` | AP-09 | code | 2 | no | Sprint 3 AP-09: tests for the real contact, wall materials, chips and the playback derivation |
| `0f933bb` | AP-09 | code | 1 | yes | Sprint 3 AP-09: capture scenarios for the ice and stone walls |
| `1a66500` | AP-09 | docs | 6 | no | Sprint 3 AP-09: follow-up documented: contact data, wall materials, chips, playback, physics-unchanged evidence |
| `e7a1e0b` | AP-09 | code | 6 | no | Sprint 3 AP-09: contact sparks that glow, stretch and cool; tumbling chips; fix false wall contacts in the Riff Rewind |
| `358958d` | AP-09 | code | 2 | yes | Sprint 3 AP-09: tests for the spark look, walls without a roadside barrier, a four-kart pile-up and the playback false |
| `d5f5aa6` | AP-09 | code | 4 | no | Sprint 3 AP-09: tools: wall captures on all five tracks, co-op and OpenGL, the Riff Rewind playback in the engine, GPU |
| `316b50a` | AP-09 | docs | 12 | no | Sprint 3 AP-09: documentation of the new look, the closed open points, the playback in the engine, GPU cost and the co |
| `fdb30f4` | AP-10 | code | 8 | no | Sprint 3 AP-10: take-off kick and touch-down puff of the ramp jumps, in the tyre smoke field |
| `3c774a3` | AP-10 | code | 6 | no | Sprint 3 AP-10: tests for the jump puffs, the silent squeal, the clean flight and the unchanged flight path |
| `0063318` | AP-10 | code | 5 | no | Sprint 3 AP-10: tools: jump census, controlled jump captures on all five tracks, puff benchmark |
| `18e92e3` | AP-10 | docs | 12 | no | Sprint 3 AP-10: documentation: jump events and sites per track, the puffs, before/after pictures, tests |
| `75540cd` | AP-11 | code | 8 | no | Sprint 3 AP-11: twelve-driver effect priorities: a rank per kart, room held back in the gate, a pool that respects the |
| `aa3ad3e` | AP-11 | code | 6 | no | Sprint 3 AP-11: tests for the rank, the reserved room, the rank-aware pool, the continuous twelve-kart smoke picture a |
| `2bebe85` | AP-11 | code | 2 | no | Sprint 3 AP-11: tools: dense-field census in the real engine, CPU benchmark of the rank |
| `264210e` | AP-11 | docs | 8 | no | Sprint 3 AP-11: documentation: priorities and capacity report, before/after, visibility and leak checks, raw census da |
| `744438c` | AP-12 | code | 7 | no | Sprint 3 AP-12: Iron Chorus arena atmosphere: a swell on GO, last lap and flag that crowd, flame towers and emissive a |
| `2f511f8` | AP-12 | code | 4 | no | Sprint 3 AP-12: tests for the arena swell, the confetti, the unchanged beat pulse and a real twelve-kart race with and |
| `2981f55` | AP-12 | code | 4 | no | Sprint 3 AP-12: tools: same-build A/B films of start and finish, stills of all moments, music tempo against the visual |
| `f6f19e6` | AP-12 | docs | 8 | no | Sprint 3 AP-12: documentation: Iron Chorus effect profile and report, tempo measurement, A/B pictures, tests, limits a |
| `6793342` | AP-13 | code | 6 | no | Sprint 3 AP-13: Razorline Riot controlled intensity: sparks where a press ram lands (race-clock cycle, spark pool, cue |
| `07301a4` | AP-13 | code | 7 | no | Sprint 3 AP-13: tests for the press strikes, the route landing swell, the polled gate source and a real twelve-kart ra |
| `eb997a1` | AP-13 | code | 3 | no | Sprint 3 AP-13: tools: same-build A/B films of press strikes and the swell, stills at the problem spots by lap metre,  |
| `b97423f` | AP-13 | docs | 9 | no | Sprint 3 AP-13: documentation: Razorline Riot profile and report, problem spots, A/B pictures, measured first version  |
| `65c423f` | AP-14 | code | 10 | no | Sprint 3 AP-14: Into the Cathedral monumental depth: warm ember motes high over the road (existing ember effect, same  |
| `4975cfc` | AP-14 | code | 6 | no | Sprint 3 AP-14: tests for the Cathedral motes and light pools: data, clearance to hazards and ramps, resolving, extra  |
| `925b21c` | AP-14 | code | 3 | no | Sprint 3 AP-14: tools: same-build off/on stills by lap metre for any track and both target sizes, off/on montage with  |
| `546965a` | AP-14 | docs | 10 | no | Sprint 3 AP-14: documentation: Into the Cathedral profile and report, off/on pictures in 1280x720 and 1280x800, depth  |
| `d3ce638` | AP-15 | code | 9 | no | Sprint 3 AP-15: Thunderforge forge, sparks, steam: sparks where a steel hammer lands (strikes with hazard ids) and one |
| `e090a32` | AP-15 | code | 8 | no | Sprint 3 AP-15: tests for the hammer sparks and the vent puffs: data, hazard cycle edge, resolving, clearance to reada |
| `852ccda` | AP-15 | code | 3 | no | Sprint 3 AP-15: tools: same-build films of the hammer and the vents in both target sizes, aligned by the HUD clock, pa |
| `87414e8` | AP-15 | docs | 9 | no | Sprint 3 AP-15: documentation: Thunderforge profile and report, hammer and vent films in 1280x720 and 1280x800, census |
| `414e98a` | AP-16 | code | 5 | no | Sprint 3 AP-16: Frostfire Run, ice meets fire without a new limit: chips of ice where a falling shelf lands (strikes w |
| `0a82422` | AP-16 | code | 8 | no | Sprint 3 AP-16: tests for the ice chips and the ash puffs: data, hazard cycle, own stack on the hazard's side, clearan |
| `11bc098` | AP-16 | code | 2 | no | Sprint 3 AP-16: tools: same-build films of the ice fall and the lava vents in both target sizes and with the weather s |
| `b06d232` | AP-16 | docs | 17 | no | Sprint 3 AP-16: documentation: Frostfire Run profile and report, limit table before and after with Imani and twelve dr |
| `75316ac` | AP-15-FU | code | 3 | yes | Sprint 3 follow-up to AP-15/AP-16 (owner approval): softer steam jet model tf-steam-jet shared by Thunderforge and Fro |
| `9ec5c0b` | AP-15-FU | docs | 6 | no | Sprint 3 follow-up to AP-15/AP-16: documentation: section 4.12 on the softer steam jet model, before and after picture |
| `5370c1f` | AP-16-FU | code | 3 | no | Sprint 3 follow-up to AP-16 (owner: "ja mach das"): the pale steam puff is back on Frostfire Run, and every puff objec |
| `3a20f63` | AP-16-FU | code | 4 | no | Sprint 3 follow-up to AP-16: tests for the four Frostfire puffs and for the turn to face the kart before the play (Lua |
| `8ac1d06` | AP-16-FU | docs | 11 | no | Sprint 3 follow-up to AP-16: documentation: the steam puff back with its real cause (sprite orientation) corrected in  |
| `7b7abfc` | AP-16-FU | code | 1 | yes | Sprint 3 follow-up 2 to AP-16 (owner: "ja mach das"): the dust of the falling blocks (Cathedral, Thunderforge, Frostfi |
| `51ba098` | AP-16-FU | code | 6 | no | Sprint 3 follow-up 2 to AP-16: tests for the turned fall dust (real life.lua, three tracks, mutation-checked) and for  |
| `abde257` | AP-16-FU | code | 1 | no | Sprint 3 follow-up 2 to AP-16: tools: film scenes fall_ice, fall_rock and fall_ruin with a same-build off column (raci |
| `4e6f89f` | AP-16-FU | docs | 7 | no | Sprint 3 follow-up 2 to AP-16: documentation: section 5.12 on the steam puff in snow (AUTO pressure sheds it, fixed ME |
| `6f3faf4` | AP-17 | code | 7 | no | Sprint 3 AP-17: group reactions of the crowd: the tribunes answer start, last lap, flag, pass and landing by group (ar |
| `ca7acbb` | AP-17 | code | 11 | no | Sprint 3 AP-17: tests for the group reactions of the crowd (2005 checks against the real life.step and the real blocks |
| `2a8527e` | AP-17 | code | 3 | no | Sprint 3 AP-17: tools: crowd lift probe in pixels, CPU bench block, film scenes crowd_go, crowd_pass and crowd_finish  |
| `68a0004` | AP-17 | docs | 16 | no | Sprint 3 AP-17: documentation: 05-crowd-and-event-reactions.md (group control, triggers, interval and load limits, evi |
| `ad2e0c3` | AP-18 | code | 2 | no | Sprint 3 AP-18: fix: a native animation without music_gain is no longer cancelled and restarted whenever the quantized |
| `aff9723` | AP-18 | code | 7 | no | Sprint 3 AP-18: stage light and banners answer the race: the swell on all five tracks, a small swell for a pass, the b |
| `9a041b8` | AP-18 | code | 14 | no | Sprint 3 AP-18: tests for the stage light and banners (766 checks against the real cheer, passes, life and the real ba |
| `c471c2d` | AP-18 | code | 4 | yes | Sprint 3 AP-18: tools: banner sway analysis from the engine's CAPSWAY lines (flags a jump), luminance with against wit |
| `cea8641` | AP-18 | docs | 33 | no | Sprint 3 AP-18: documentation: chapter 13 of 05-crowd-and-event-reactions.md (inventory of the stage light and banners |
| `d6607c4` | AP-19 | code | 3 | no | Sprint 3 AP-19: visibility LOD of the scenery: the props no longer pop out at the edge of their reach (a 30 m band wit |
| `e61d457` | AP-19 | code | 2 | no | Sprint 3 AP-19: development-only switches: racing.profile_static (the frozen start grid), racing.profile_at (profile d |
| `b182392` | AP-19 | code | 4 | no | Sprint 3 AP-19: tests for the visibility LOD (274 checks against the real life.step, the real entries of the five trac |
| `364b7b1` | AP-19 | code | 3 | yes | Sprint 3 AP-19: tools: the cost of every effect group from the engine's own profiler (arms: one group off in the same  |
| `9c4c252` | AP-19 | docs | 8 | no | Sprint 3 AP-19: documentation: 08-lod-and-budgets.md (the measured cost of every effect group, the existing LOD, the A |
| `426d91e` | AP-20 | code | 10 | yes | Sprint 3 AP-20: the effects follow the accessibility settings of Sprint 2 through one adapter (no new option, no menu, |
| `9d0c8c9` | AP-20 | code | 1 | yes | Sprint 3 AP-20: development-only probe CAPCOMFORT (racing.cap_comfort=1): what the settings really do to the bolts, th |
| `b11e5ba` | AP-20 | code | 9 | no | Sprint 3 AP-20: tests for the accessibility adapter (210 checks against the real adapter, preferences, gate profiles a |
| `fa1993f` | AP-20 | code | 1 | yes | Sprint 3 AP-20: tools: tools/vfx_comfort_probe.py reads the CAPCOMFORT lines of standard and reduced engine runs side  |
| `dda3dcc` | AP-20 | docs | 10 | no | Sprint 3 AP-20: documentation: 07-accessibility.md (settings inventory of Sprint 2, adapter API with defaults and fall |
| `9d9eb50` | AP-21 | code | 4 | yes | Sprint 3 AP-21: tools: the census of the track data against the places a player has to read (pit mouth and exit, jumps |
| `fb25982` | AP-21 | code | 4 | no | Sprint 3 AP-21: tests for the visibility of the five tracks (227 checks against the real track and life data: nothing  |
| `0f7c292` | AP-21 | docs | 38 | no | Sprint 3 AP-21: documentation: 07-accessibility.md part 2 (the visibility matrix of the five tracks at 1280x720 and 12 |
| `7fd56fc` | AP-22 | code | 1 | yes | Sprint 3 AP-22: development module render_benchmark.lua: additive result fields (frames over 20/25/33.4 ms, p99.9, the |
| `7fa91b4` | AP-22 | code | 2 | yes | Sprint 3 AP-22: tools: before/after A/B on two game trees with the same engine (interleaved, paired, Radeon proof, Rad |
| `31579f3` | AP-22 | code | 4 | no | Sprint 3 AP-22: tests: the benchmark result fields (26 checks against the real module, 11 mutations caught) and the be |
| `22bdc7d` | AP-22 | docs | 37 | no | Sprint 3 AP-22: documentation: 09-performance.md (before f4e953f against after, eleven scenarios, 239 accepted runs on |
| `fcd3315` | AP-23 | code | 4 | yes | Sprint 3 AP-23: fix: the arena swell (cheer.lua) no longer reads laps in a Riff Rewind playback |
| `149353a` | AP-23 | code | 7 | no | Sprint 3 AP-23: tools and tests: the gameplay freeze (hash of the whole race state, engine A/B against an A/A control) |
| `08659f8` | AP-23 | docs | 42 | no | Sprint 3 AP-23: documentation: 10-regression-tests.md part A (the long run and the full VFX regression: method and rul |
| `59c0b40` | AP-23 | docs | 9 | no | Sprint 3 AP-23: documentation: F-02 classified by the replicate runs (five `same` runs: baseline x3, HEAD x2; the spre |
| `e18db5b` | AP-23 | docs | 8 | no | Sprint 3 AP-23: documentation: the complete standard plan (10 of 10 cycles, two full races with podium, RETRY from the |
| `43e7af2` | AP-23 | code | 2 | no | Sprint 3 AP-23: tools and tests: rule R8b of the soak report (inside ONE pause the effects of two census samples never |
| `ae514f8` | AP-23 | docs | 43 | no | Sprint 3 AP-23: documentation: the twelve single-driver sessions (11 PASS, 1 R8 failure explained as a measurement art |
| `8844e08` | AP-23 | code | 2 | no | Sprint 3 AP-23: tools: the Riff Rewind capture restricts the Vulkan loader to the Radeon driver like the soak and free |
| `97e68ae` | AP-23 | docs | 3 | no | Sprint 3 AP-23: documentation: third HEAD replicate of the ten-visit run (same-3b PASS): baseline and HEAD now three r |
| `e266062` | AP-23 | docs | 3 | no | Sprint 3 AP-23: documentation: the Riff Rewind playback confirmed in the engine after the fix F-01 (Razorline Riot 0 i |
| `57c1d67` | AP-23 | docs | 3 | no | Sprint 3 AP-23: documentation: the gameplay freeze repeated at the final state after the fix F-01 (10 of 10 hash compa |
| `b5a88b3` | AP-23 | docs | 3 | no | Sprint 3 AP-23: documentation: final state of 10-regression-tests.md part A (31 engine runs, 255 race starts, 1008 sna |
| `c0fb25f` | AP-23 | code | 2 | yes | Sprint 3 AP-23: tools: the soak driver waits for the first view of the track stage and lets it settle before its first |
| `3725629` | AP-23 | code | 2 | yes | Sprint 3 AP-23: tools: the soak driver takes the engine counters of the restart snapshot before the picture (a picture |
| `314fa50` | AP-23 | docs | 17 | yes | Sprint 3 AP-23: documentation: the replicates after the reboot (snow baseline FAIL / HEAD WARN+PASS, repeat four runs: |
| `899e0f6` | AP-24 | code | 4 | no | Sprint 3 AP-24: tools and tests: the integration report (commits per package, ownership of every changed file against  |
| `193d86d` | AP-24 | code | 2 | no | Sprint 3 AP-24: tools and tests: the ownership report lists every changed file with owner, matrix row and commit count |
| `b9e0073` | AP-24 | code | 2 | yes | Sprint 3 AP-24: tools and tests: the rollback probe also tries the runtime part of each package on its own (the parts  |
