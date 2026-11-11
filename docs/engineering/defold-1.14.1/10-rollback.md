# Rollback-Anleitung (10)

Stufen — jede ohne Zerstörung laufender Arbeit:

## 1. Voll-Rollback (Engine 1.14.0)

```sh
# main-Zweig ist unberührt (nur Doku/Runner sind Migration-artig, Branch migration/defold-1.14.1)
cd ../riff-racers-1141
git checkout main -- tools/defold-version.json   # oder: Werte 1.14.0/a81dbb0…/90da834… zurückschreiben
```

`tools/defold_build.py` lädt Bob nach SHA-256 aus dem Pin — der 1.14.0-Cache bleibt
valid; `build/engines/` wird beim nächsten Build aus dem Remote-Service für den
zurückgesetzten sha1 neu bezogen. Kopierter Baseline-Bestand: `build/migration/1.14.0/`
(Engines + kompilierter Datenbestand, main).

## 2. Shader-Signatur zurück

`game/render/lowpoly.fp:296`, `game/render/riff_stylized.fp:115`: drittes Argument
`, mtx_view` in `diffuse_lambert(…)` entfernen. Nur mit 1.14.0-Bob bauen.

## 3. Teil-Rollback

- Doku: `docs/engineering/defold-1.14.1/` löschen (nur im Migrationszweig).
- Runner: `benchmarks/defold-1.14.1/` löschen; `tools/render_audit/benchmark.py` wurde nie geändert.
- wmctrl-Shim: `/tmp/benchbin/wmctrl` ist sessions-lokal, kein Repo-Artefakt.

## Commit-Kette (Migrationszweig)

| Commit | Inhalt | Rückbau |
|---|---|---|
| `pin 1.14.1` | tools/defold-version.json (3 Zeilen) | Pin zurück |
| `shader 1.14.1 lighting fix` | 2 Zeilen | Argument entfernen |
| `docs+runner` | nur neue Dateien | löschen |

`game.project`, Assets, Gameplay: 0 Änderungen — nothing to revert.
