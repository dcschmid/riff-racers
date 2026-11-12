# Rollback Sprint 6

Stand: 2026-11-12. Alles liegt auf dem Branch `sprint-6/dev-tools` (Worktree `.claude/worktrees/sprint-6`), ausgehend von `main @ a228c5e`. Nichts wurde gemergt oder gepusht.
`game.project`, Assets, Modelle, Strecken, KI, Rivalitäten, Fahrphysik, Riff Rewind und Audio sind **nicht** verändert (`git diff a228c5e --stat` zeigt es).

## Ganz zurück

```sh
git worktree remove .claude/worktrees/sprint-6        # nur der Worktree
git branch -D sprint-6/dev-tools                       # erst nach Entscheidung des Besitzers
```

`main` bleibt dabei unberührt. Erzeugte Daten (`build/dev/`, `bugreports/`, `captures/`) sind per `.gitignore` ausgeschlossen und können gelöscht werden; die Lua-Aufnahmetests schreiben
nur in `build/dev/…/lua-captures` (`racing.devtools_dir`), nicht in den Speicherstand-Ordner. Es entstanden keine Profil-/Save-Dateien außerhalb des Repositorys (geprüft).

## Pro Arbeitspaket (jedes einzeln rückbaubar)

| Paket | Dateien | Rückbau |
|---|---|---|
| 1 Audit/Baseline | `docs/engineering/sprint-6/01-baseline.md` | Datei löschen |
| 2 Lua-DAP | `tools/dev_lib/dap.py`, `dap_scenarios.py`; CLI `dap-test` | nur Werkzeug, kein Spielcode: löschen |
| 3 Native MP4-Aufnahme (Lua) | `game/app/devtools.lua`, `devtools_recorder.lua`, `devtools_events.lua`, `devtools_perf.lua`; **4 Hook-Zeilen** in `game/app/controller.script` (`init`, `update`, `on_input`, `final`); **2 Tasten-Trigger** (`KEY_END`, `KEY_DEL`) in `game/main/controls.input_binding`; `tests/devtools.lua` + 1 Zeile in `tools/validation/validate.py` | Siehe unten „Spielcode entfernen“ |
| 4 HTTP-Automation | `tools/dev_lib/recording.py`, `capture.py`, `media.py`; CLI `record`, `verify-mp4` | löschen |
| 5 Bugreport | `tools/dev_lib/bugreport.py`; CLI `bugreport`, `verify-bugreport`; Marker in `devtools_events.lua` | löschen |
| 6 Capture-Studio | `tools/dev_lib/capture_studio.py`; CLI `capture` | löschen |
| 7 QA/Release | `tools/dev_lib/perf.py`, `perf_groups.py`, `release_check.py`, `lua_scenarios.py`, `xkeys.py`, `common.py`; `tests/test_dev_tools.py`; `.gitignore` (+`/bugreports/`, `/captures/`) | löschen |

## Spielcode entfernen (nur Paket 3 berührt das Spiel)

1. In `game/app/controller.script` die vier Zeilen mit `self.devtools` bzw. `require("game.app.devtools")` entfernen (`git diff a228c5e -- game/app/controller.script` zeigt genau 4 Hunks).
2. In `game/main/controls.input_binding` den Kommentar und die zwei `dev_record` / `dev_marker`-Zeilen am Dateiende entfernen.
3. `game/app/devtools*.lua`, `tests/devtools.lua` löschen und `require 'tests.devtools'` in `tools/validation/validate.py` entfernen.
4. `./tools/defold build` und `./tools/validate` laufen lassen.

Auch **ohne** diesen Rückbau ist das Spiel in Release-Builds und in Debug-Builds ohne `racing.devtools=1` inaktiv (`10-release-verification.md`): `new()` liefert dann `nil`, der Controller hält keinen Zustand
und tut pro Bild nichts. Zwei zusätzliche, unbelegte Tastentriggerereignisse laufen in Release ins Leere (wie die bestehenden F-Tasten-Trigger).

## Freigaben

Es wurde **keine** Freigabe benötigt oder verbraucht: `game.project` blieb unberührt, es wurden keine Limits, Abhängigkeiten oder Render-/Input-Projektsettings geändert.
Debugger-Parameter (`debugger.*`) und `racing.*`-Schalter werden nur als **Start-Argumente** einer Debug-Engine übergeben.
