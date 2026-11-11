# Abschlussbericht (11) — Deliverables

Migration 1.14.0 → 1.14.1 Stable, abgeschlossen auf `migration/defold-1.14.1`
(Worktree `../riff-racers-1141`).

## Struktur (docs/engineering/defold-1.14.1/)

README (Index) · 01-baseline (Ausgangszustand) · 02-migration (durchgeführte
Änderungen) · 03-feature-review · 04-compatibility · 05-regression-tests ·
06-performance-report · 08-limits-report · 09-open-issues · 10-rollback

Messartefakte: `benchmarks/defold-1.14.1/` (environment.json, Runner, Aggregator,
results/*.json + CSV).

## Code-Deltas auf dem Zweig

| Commit | Dateien | Art |
|---|---|---|
| `8b5f8d9` | tools/defold-version.json (Pin), game/render/lowpoly.fp:296, game/render/riff_stylized.fp:115, docs/, benchmarks/ | Engine-Pin + 2 Signaturzeilen + Doku/Runner |
| `f476e51` | assets/licenses/defold/sources.json, benchmarks/…/run-benchmark.py | Credits-Pin-Konformität, Runner-Fix |

`game.project`: **0 Änderungen** (Freigaberegeln eingehalten; keine stillen Overrides —
Benchmark nutzt dieselben Keys wie `tools/defold smoke`, nur Harness-seitig).
Bestehende APIs: unverändert. Assets/Gameplay: unverändert.

## Freigabe-/Entscheidungsliste (offen, bewusst nicht umgesetzt)

| # | Punkt | Status |
|---|---|---|
| A1 | `collection.max_instances=4096` committen (uncommitted aus Baseline) | Freigabe erforderlich |
| A2 | `[particle_fx] max_emitter_count = 64` pinsen | game.project-Edit, Freigabe erforderlich |
| A3 | `create_go_bones: false` für Fahrer-Modelle (553 Bone-GOs sparen) | Vorschlag, bräuchte Skin-Sichtprüfung |
| A4 | Vector-Font-Isolationstest als eigenes Fenster | nicht angeordnet |
| A5 | Merge `migration/defold-1.14.1` → main | nach Review |

## Ergebnis-Kurzstand

Build: Erfolg (beide Seiten). Smoke: RUNTIME PASS (beide). Input-Smoke: PASS (Kandidat).
Capacity: identisches UNKNOWN-Verdikt, keine neue Knappheit. Validate: ein vorbestehender
Content-FAIL (atmosphere iron_chorus) auf beiden Seiten identisch; Credits-Fidelity nach
sources-Pin wieder OK. Performance: 06-performance-report / comparison.csv.

## Rückbau

10-rollback.md; Baseline-Engine + kompilierter Datenbestand: `build/migration/1.14.0/`.
