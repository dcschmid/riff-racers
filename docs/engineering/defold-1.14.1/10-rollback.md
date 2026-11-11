# Rollback (10)

Stand: 2026-11-11. Die Migrationscommits liegen **auf `main` und auf `origin/main`** (nicht mehr auf einem separaten
Zweig). Ein Rückbau ist deshalb ein *neuer* Commit auf Basis der Vorgänger-Dateistände, nie ein Zurücksetzen.

## Was die Migration an Dateien geändert hat (vollständig)

`git diff afc5510 70ed8cf -- . ':!docs' ':!benchmarks'` ergibt genau diese Nicht-Doku-Dateien:

| Datei | Änderung | Commit |
|---|---|---|
| `tools/defold-version.json` | Pin 1.14.0 → 1.14.1 (version, sha1, bob_sha256) | `8b5f8d9` |
| `game/render/lowpoly.fp` (Z. 296), `game/render/riff_stylized.fp` (Z. 115) | `diffuse_lambert(…, mtx_view)` – drittes Argument (neue Builtin-Signatur) | `8b5f8d9` |
| `assets/licenses/defold/sources.json` | Engine-Version/Tag-URLs auf 1.14.1 (Credits-Fidelity-Prüfung verlangt Pin-Konformität) | `f476e51` |
| `game/content/credits.lua` | aus `sources.json` regeneriert | `b97f5db` |
| `game.project` | `collection.max_instances` 2048 → 4096 – **kein Teil der Migration**, owner-approved, Commit `70ed8cf` | `70ed8cf` |

Gameplay, Assets, Physik, KI, Audio: 0 Änderungen.

## Rollback auf 1.14.0 (belegt, nicht nur beschrieben)

Der Baseline-Stand dieser Validierung ist exakt dieser Rückbau, und er wurde gebaut und gemessen:

```sh
git worktree add --detach ../riff-racers-140 70ed8cf
cd ../riff-racers-140
git checkout afc5510 -- tools/defold-version.json game/render/lowpoly.fp game/render/riff_stylized.fp \
                        assets/licenses/defold/sources.json game/content/credits.lua
./tools/defold setup      # lädt bob 1.14.0 und prüft SHA-256 90da8341…958d0f gegen den Pin
./tools/defold build      # Clean Build: Exit 0, 40 s (warmer Bob-Ressourcencache), Engine meldet 1.14.0
```

Für einen echten Rückbau auf `main` stattdessen in einem Worktree/Branch denselben `git checkout afc5510 -- <5 Dateien>`
ausführen, committen und mergen. `game.project` bleibt dabei unberührt (der 4096-Wert gehört zum Kapazitätsstand, nicht
zur Engine).

Hinweise:

* Die Engine-Binary wird beim Build über den Defold-Extender (Netz nötig) für den jeweiligen sha1 neu erzeugt (33 s);
  `build/migration/1.14.0/` im geteilten Baum enthält zusätzlich eine ältere 1.14.0-Engine als Notanker.
* Der geteilte Arbeitsbaum (`riff-racers/`) enthält ungebundene Änderungen anderer Arbeiten. Keine der fünf Dateien oben
  ist dort verändert; den Rückbau trotzdem **nur in einem eigenen Worktree** durchführen.
* 1.14.0-Daten und 1.14.1-Daten nicht mischen: Daten und Engine immer aus demselben Bob-Lauf verwenden (die Wrapper
  tun das automatisch).

## Rollback einzelner Schritte

| Schritt | Rückbau |
|---|---|
| Nur Shader-Signatur | drittes Argument `, mtx_view` aus beiden `diffuse_lambert(...)`-Aufrufen entfernen – nur mit Bob 1.14.0 baubar |
| Nur Credits | `git checkout afc5510 -- assets/licenses/defold/sources.json game/content/credits.lua` (nur zusammen mit Pin-Rückbau konsistent) |
| Benchmarks/Probes/Doku | `benchmarks/defold-1.14.1/`, `docs/engineering/defold-1.14.1/` löschen – Laufzeit unberührt |
| `tools/render_audit/benchmark.py` | eine Zeile: `1280x800` in `--resolution choices` (rein additiv) |

## Verifikation des Rückbaus

* Baseline-Worktree gebaut: Exit 0, 0 Fehler, Daten 1,2 GB, Engine meldet zur Laufzeit `engine: 1.14.0`.
* Benchmark-Läufe auf diesem Stand: gültig (siehe `06-performance-report.md`).
