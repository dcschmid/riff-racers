# Track Engineering Sprint 6: integration, artifacts, rollback (G11)

How a work package reaches the branch and how it is taken back. Facts as of `867fd949` on `0.3.0-alpha.1` (2026-12-08).
(`docs/engineering/sprint-6/` is a different sprint, the developer tools.)

## One package

1. One order, one package. Record the baseline commit; the tree is clean.
2. Commit on `0.3.0-alpha.1` only when the owner says so, subject `Sprint 6 <ID>: <what changed>`. A follow-up is its own commit.
3. Sources, generated files and tests of one change go into the **same** commit; `./tools/validate` fails on stale generated files.
4. `game.project` and dependencies only with the owner's approval (no commit of this sprint touched it).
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
Two traps when regenerating:

* Frostfire Run: `layout --write` drops the three hand-added `snowdrift_*` entries of `life.json`; put them back (`tests/test_frostfire_snowdrifts.py` fails otherwise).
* Iron Chorus: `layout --write` rewrites all of `track.json` with another indentation (same data, checked with `git diff -w`). Keep the committed file unless its data changed.

The other three tracks and `./tools/assets data` reproduce the committed files exactly.

## Rollback

```sh
git revert -n <commit> [<later commits it needs>]   # newest first
./tools/validate && ./tools/defold build && ./tools/defold smoke
git commit            # or: git revert --abort
```

Whether it applies can be asked without touching the tree: `git merge-tree --write-tree --name-only --merge-base=<commit> HEAD <commit>^` (exit 1 = conflict).

Tested on `867fd949` in a throwaway clone: revert, then `./tools/validate --quick` (not the release gate; no engine run).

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
| `track-briefs/World-01/*.md` not found; performance and draw call limits; target hardware | project owner | G00 and G02 reports |
| Frame times on the player's hardware, controller feel, the real monitor not tested | F02, F03; project owner | G09 and G10 reports |
| Version number for this branch | F04, project owner | G00 report, R-08 |
| The two regeneration traps above | next package that regenerates those tracks | this file |
