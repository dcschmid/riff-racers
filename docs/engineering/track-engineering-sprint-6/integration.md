# Track Engineering Sprint 6: integration, artifacts, rollback (G11)

How a work package reaches the branch and how it is taken back. Written by G11 on `867fd949` (2026-12-08); rollback, artifacts and open points brought up to date by F04 on `ee40af7e` (2026-12-30).
The state of the sprint, its open defects and the hand-over are in [release-gate.md](release-gate.md).
(`docs/engineering/sprint-6/` is a different sprint, the developer tools.)

## One package

1. One order, one package. Record the baseline commit; the tree is clean.
2. Commit on `0.3.0-alpha.1` only when the owner says so, subject `Sprint 6 <ID>: <what changed>`. A follow-up is its own commit.
3. Sources, generated files and tests of one change go into the **same** commit; `./tools/validate` fails on stale generated files.
4. `game.project` and dependencies only with the owner's approval. One commit touched it: `14f48aa2`, `model.max_count` 400 to 416, approved.
5. Report (`TEMPLATES/01_TASK_REPORT_TEMPLATE.md`) with commit, tests, open points, rollback. Then stop: no next package.

## Where artifacts live

| Artifact | Made by | In git |
|---|---|---|
| Layout and dressing rules `tools/asset_import/tracks/<id>*.py` | hand | yes (source) |
| `track.json`, `life.json` | `./tools/assets layout --track <id> --write` | yes |
| `track.lua`, collision scene, `.lua` content | `./tools/assets data` | yes |
| Circuit chunk GLB, `circuit-report.json`, `build-manifest.json` | `./tools/assets build --track <id>` | yes |
| Kit module GLB | live Blender through the MCP | yes, with a licence registry entry |
| `build/` (game build, evidence), `captures/`, `bugreports/` | tools | no |
| Package reports | agent | yes, a copy under [reports/](reports/README.md) |
| Pictures, logs and data of the reports | agent | yes up to G11, under `reports/G??_evidence/`; later packages: only when the owner asks |

After switching branches run `./tools/defold build`: `build/` does not follow the branch. Evidence does not belong in `/tmp`.

**Conflict in a generated or binary file** (GLB, `track.json`, `*.lua` content, manifest): never mix it by hand. Resolve the sources, then regenerate and rebuild.
`./tools/assets layout --track <id> --write` for all five tracks and `./tools/assets data` reproduce the committed files byte for byte (checked on `ee40af7e` in a fresh clone).
The two traps of December 8 are gone: Frostfire's snowdrifts come from the generator now, and Iron Chorus keeps its indentation.

## Rollback

Four ways, all rehearsed by F04 on `ee40af7e` in throwaway clones. After each of them: `./tools/validate && ./tools/defold build && ./tools/defold smoke`.

| Way | Command | Result |
|---|---|---|
| Whole sprint | `git revert --no-commit 7c4adb63..HEAD` | no conflict, tree equal to `7c4adb63` (`main`) |
| Everything after a package | `git revert --no-commit <last commit of that package>..HEAD` | no conflict and tree equal to the border at all 11 borders tried: `7c4adb63` `11f23fcc` `dafe8656` `23216452` `27caad75` `e50437e3` `1ec35d02` `1bdbfd26` `005e4499` `86a55296` `df85f7d9` |
| One track | `python3 docs/engineering/track-engineering-sprint-6/track_rollback.py <id>`, then `./tools/assets data` | see below |
| One commit | `git revert -n <commit>` | only 5 of 135 apply alone (`ee40af7e` `02f359a8` `0d4df70c` `5fc207bf` `fb504393`), 6 more conflict in documents only (`2e697c61` `c1f91938` `d749d1a5` `c2f08649` `11f23fcc` `1d557f1c`), 124 conflict in code or generated files |

Take the second way whenever the fault came with the last packages. A single older commit is not worth it: go back to the border before it, or fix forward.

### One track

The tracks share code, kits and tests, so a track cannot be reverted by its commits. The script restores the track's own files from the commit before its first package, leaves the other four as they are, never commits and
refuses to run on uncommitted changes. Each track was rolled back alone, built, and driven for one lap with twelve karts in the real engine (dry, seed 781).

| Track | Goes back to | What it loses | Engine lap | `./tools/validate --quick` afterwards |
|---|---|---|---|---|
| Iron Chorus `iron_chorus` | `23216452` | Backstage Step and its jump, 7 of 16 hazard objects, pit stands | PASS, 12 finish | red: 18 findings, 11 test files |
| Razorline Riot `razorline_riot` | `27caad75` | Cutline Alley, 8 of 16 hazard objects, container stage | PASS, 12 finish | red: 13 findings, 11 test files |
| Cathedral Circuit `cathedral_of_ash` | `e50437e3` | 5 of 10 hazard objects, choir stage, pit exit ramp | PASS, 12 finish | red: 26 findings, 15 test files |
| Thunderforge `machine_reign` | `1bdbfd26` | 5 of 12 hazard objects, Forge Stage, grandstand | PASS, 12 finish | red: 7 findings, 16 test files |
| Frostfire Run `frostfire_run` | `005e4499` | Lava Vent Bypass, 12 of 18 hazard objects, Twin Dragon Stage, Thermal Hall | PASS, 12 finish | red: 8 findings, 21 test files |

The untouched copy passes the same quick validation (1,875 tests), so every failure in the last column belongs to the rollback: the contracts and tests ask for what Sprint 6 built. **A rolled-back track is therefore playable, but not
releasable as it is.** The tests and documents that name its new objects have to go back with it in the same commit, on purpose, and `./tools/validate` has to be green again. The lists of failing files are in the F04 evidence.
The road pieces are the old ones, built with the tools of that time; the validation says so ("run ./tools/assets build"). `./tools/assets build --track <id>` builds them again with today's tools; that step was not rehearsed. The Lua
simulations did not run on the rolled-back tracks, the quick validation stops before them at its first finding.

Thunderforge needs one entry more than its own files: `assets/presentation.json` gives the old steam jets back their material. Without it the race stops at the start (`fog_color`), found in the rehearsal. Three test files of Frostfire Run stop as well, because they import
helpers of Thunderforge's generator; the data of Frostfire Run is not touched.

### One commit

```sh
git revert -n <commit> [<later commits it needs>]   # newest first
./tools/validate && ./tools/defold build && ./tools/defold smoke
git commit            # or: git revert --abort
```

Whether it applies can be asked without touching the tree: `git merge-tree --write-tree --name-only --merge-base=<commit> HEAD <commit>^` (exit 1 = conflict).

The table is history: tested on `867fd949` (2026-12-08) for the commits up to G10. On today's branch only the commits named above still apply alone.

| Commit | Content | Reverts alone | Needs first (textual) | Quick validation after the revert |
|---|---|---|---|---|
| `867fd949` | G10 ice signs | yes | | PASS |
| `337df841` | hidden props not drawn | yes | | PASS |
| `119e862b` | G09 crowd contract | no | `867fd949 337df841` | not run |
| `1d557f1c` | G08 asset gate | yes | | PASS |
| `b3d169c4` | G07 navigation | no | `867fd949 337df841 119e862b` | not run |
| `febfd025` | speed tyres on snow | yes | | PASS |
| `bdb937c7` | G06 grip contract | no | `867fd949 337df841 119e862b b3d169c4 febfd025` | not run |
| `2be66aa0` | ice counts as snow | no | `febfd025` | **FAIL**: `tests/grip_contract.lua` requires this behaviour |
| `24873b85` | falling stone beacons | yes | | PASS |
| `7cd5974b` | G05 av contract | no | `867fd949` | not run |
| `6c1dfd1f` | gargoyle beacons | no | `24873b85` | PASS (with `24873b85`) |
| `77d024df` | G04 hazard contract | no | `867fd949 337df841 119e862b b3d169c4 febfd025 bdb937c7 24873b85 7cd5974b 6c1dfd1f` | not run |
| `57129d95` | recovery spot | yes | | PASS |
| `f2b9f046` | G03 lap tests | no | the list of `77d024df`, `77d024df` and `57129d95` | not run |
| `fb504393` | G02 baseline tool | yes | | PASS |
| `27c52917` | G01 geometry contract | no | `867fd949 337df841 119e862b b3d169c4` | not run |

The list under "needs first" is sufficient, not proven minimal. Most of those conflicts are additions to the same lists (`lua_modules.py`, `validate.py`,
`docs/validation.md`) and are quick to resolve by hand instead. A contract test can hold a behaviour in place: reverting the behaviour then also means removing
or changing its rule, on purpose and in the same commit.

## Open points

Owner: who has to decide or do it. None of them blocks starting another package.

| Point | Owner | Evidence |
|---|---|---|
| ~~Cathedral pit exit: 0.32 m step and `pit_nose_2` close to the lane~~ fixed: `pit_nose_2` by P08, the step by the pit exit ramp of C03-T13 | done | `tools/validation/track_contract_known.json` is empty |
| ~~Iron Chorus ramp cheek 0.25 m beside the line~~ fixed by I01-T07 (1.5 m clear) and the ramp edges of 2026-12-26 | done | same file |
| ~~46 pit boxes, the package asks for 60~~ twelve bays on every track since A06 (2026-12-09) | done | `track.json` `pitlane.bays`: 12 / 12 / 12 / 12 / 12 |
| ~~Razorline shortcut B and Iron Chorus jump B do not exist~~ built: `cutline_alley` (R02-T05), `backstage_step` (I01-T08) | done | [nav-contract](../../nav-contract.md) |
| ~~Which route is S1/S2/J1/J2 is unknown~~ decided by the packages T05 to T12 of each track, table in the contract | done | [nav-contract](../../nav-contract.md) |
| ~~Weather ice in heavy snow is announced only once the kart is on it~~ fixed by F05-T14: it forms only on the painted ice | done | [visibility](../../visibility.md) |
| ~~Frame times and controller regression~~ measured by F02 and F03 on the reference laptop | done | [release-gate.md](release-gate.md) |
| ~~The two regeneration traps~~ gone, see above | done | this file |
| Everything still open | [release-gate.md](release-gate.md) | same file |
