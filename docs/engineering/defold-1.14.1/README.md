# Defold 1.14.1 Migration — Doku-Index

Stand: 2026-11-11 (zweiter, unabhängiger Validierungsdurchlauf). Die Migration 1.14.0 → 1.14.1 ist seit `8b5f8d9`/`f476e51`/`b97f5db` auf `main`; diese Dokumente belegen sie
mit Messungen auf der Zielhardware (Radeon 890M) und listen, was **nicht** geprüft wurde. Branch dieser Validierung: `migration/defold-1.14.1-validation`.

| Dokument | Inhalt |
|---|---|
| `01-baseline.md` | Ausgangszustand, Commits, Toolchain, Hardware/Messumgebung, Korrekturen am ersten Durchlauf |
| `02-migration.md` | die (kleine) Änderungsmenge, Isolierung, Verweise auf die Belege |
| `03-feature-review.md` | D1–D9: neue Engine-Funktionen, **getestet** in einem Probe-Projekt (Vektor-Fonts, Audio pro Play-ID, DAP-Debugger, Ressourcenprofil, MP4) |
| `04-compatibility.md` | Plattformen, Shader-Analyse, Breaking Changes, Automation-Bridge, Java |
| `05-regression-tests.md` | A/B-Funktionstests, deterministische Rundenzeiten, Bildvergleich (17 Szenen) |
| `06-performance-report.md` | Level-1-Vergleich (30 Läufe, 1280×800), CPU/GPU-Limitierung, Ladezeit |
| `07-memory-analysis.md` | RSS/PSS, Treiberkategorien (nicht addiert), nicht Gemessenes |
| `08-limits-report.md` | Kapazitäten pro Strecke, Imani/Frostfire, Empfehlung (kein `game.project`-Diff) |
| `09-open-issues.md` | Freigabeliste, vorbestehende Fehler, Messgrenzen, nicht ausgeführte Tests |
| `10-rollback.md` | belegter Rückbau (Baseline-Worktree) |
| `11-final-report.md` | kompakter Abschlussbericht |

Artefakte: `benchmarks/defold-1.14.1/` (Werkzeuge: `run-benchmark.py`, `run-series.py`, `aggregate.py`, `collect-environment.py`, `inventory-assets.py`, `load-time.py`,
`visual-regression.py`, `rss-watch.py`, `probes/`; Ergebnisse: `results/level1-1280x800/`, `results/visual/`, `results/load-time/`, `results/regression/`, `probes/results/`;
veraltet: `results/first-pass-superseded/`).

Lesereihenfolge: 11 → 09 → 06 → 05 → 03.
`game.project`: 0 Änderungen durch die Migration und durch diese Validierung.
