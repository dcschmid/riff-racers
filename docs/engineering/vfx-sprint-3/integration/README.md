# Evidence for AP-24 (closing, rollback, integration)

Description and results: [`../SPRINT-3-ABSCHLUSSBERICHT.md`](../SPRINT-3-ABSCHLUSSBERICHT.md), [`../11-open-issues.md`](../11-open-issues.md), [`../12-rollback.md`](../12-rollback.md).

| File | Content | Command |
|---|---|---|
| `commits.json` | all commits from `main` to the head with package, file count and a docs-only flag | `python3 tools/vfx_integration_report.py commits --out FILE` |
| `ownership.json` | every changed file against the conflict matrix of AP-01 (rows 1 to 16), the list of all files and, apart, the files outside the sprint's own areas with their commits | `... ownership --out FILE` |
| `rollback.json` | rollback probe in a scratch clone: complete, merge, single commits, packages (all files and runtime files), stack ladder | `... rollback --out FILE` |
| `freeze-static.json` | the static check of the gameplay freeze at the final state (protected areas, three named exceptions) | `python3 tools/vfx_freeze.py static --out FILE` |

State of the evidence: head `b9e0073`, base `f4e953f`. The probe only reads git; it writes nothing except the output file and adds no branch and no worktree.
