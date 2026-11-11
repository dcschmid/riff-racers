# Defold 1.14.1 Migration — Doku-Index

Migration 1.14.0 → 1.14.1 Stable, Branch `migration/defold-1.14.1`
(Worktree `../riff-racers-1141`, Baseline `main @ afc5510`, Engine-Kopie
`build/migration/1.14.0/`).

| Dokument | Inhalt |
|---|---|
| `01-baseline.md` | Startzustand main/1.14.0: Commits, Pin, Warnungen, Limits, Smoke |
| `02-migration.md` | durchgeführte Änderungen, Isolierung, Breaking-Change-Fakten |
| `03-feature-review.md` | 1.14.1-Features gegen Repo-Bedarf (keine Spekulation) |
| `04-compatibility.md` | Plattformen, Shader-Kompilation, Vulkan/OpenGL |
| `05-regression-tests.md` | F1–F4 Matrix |
| `06-performance-report.md` | Level-1-Vergleich 1.14.0 vs 1.14.1 + optionale Optimierungen |
| `08-limits-report.md` | Kapazitäten, Frostfire/Imani, Empfehlung |
| `09-open-issues.md` | vorbestehende Fehler, Messgrenzen, offene Testfälle |
| `10-rollback.md` | Rollback pro Schritt |

Mes artifacts: `benchmarks/defold-1.14.1/` (environment.json, run-benchmark.py,
aggregate.py, results/*_run{1..3}.json + baseline/candidate/comparison.csv).

Lesereihenfolge für Review: 02 → 04 → 05 → 06 → 08 → 10.
`game.project`: 0 Änderungen auf dem Migrationszweig (Freigaberegeln eingehalten).
