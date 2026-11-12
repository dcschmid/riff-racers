# Testergebnisse Sprint 6

Stand: 2026-11-12. Status: **PASS**, **FAIL**, **PARTIAL**, **NOT TESTED**, **BLOCKED**, **NOT MEASURED**. „Echte Engine“ = Defold 1.14.1 Debug-Engine mit dem Spiel (nicht Probe-Projekt, nicht simuliert).
Logs/Rohdaten: `build/dev/…` (ignoriert); jedes Kommando steht in der Spalte „Aufruf“.

## 1. Automatisierte Tests der neuen Werkzeuge (L1–L3)

| Test | Aufruf | Art | Ergebnis |
|---|---|---|---|
| Recorder-Zustandsmaschine, Marker, Perf-Sampler, Fassaden-Schranke | `luajit -e 'package.path="./?.lua;"..package.path require "tests.devtools"'` (und in `tools/validate` eingebunden) | Pure Lua mit simuliertem `recorder` | **PASS**, 54 Prüfungen — beweist Zustandslogik, **nicht** das MP4 |
| Bugreport-Paket (vollständig, bereinigt, Prüfsummen, Manipulation, Platzhalter), MP4-Prüfung, HTTP-Recording-Client, DAP-Framing, Hilfsfunktionen | `python3 -m unittest tests.test_dev_tools` | Python; der Recording-Dienst ist ein **Nachbau** des dokumentierten Vertrags | **PASS**, 21 Tests |
| DAP: Race-Start, bedingter Breakpoint, Step Over/Into/Out, Evaluate, Disconnect, Reconnect | `./tools/dev dap-test --case race` | echte Engine | **PASS** (`02` §3) |
| DAP: Spätstart `debugger.start` | `--case late-start` | echte Engine | **PASS** |
| DAP: KI-Entscheidung (nur lesen) | `--case ai` | echte Engine | **PASS** |
| DAP: Boxen-Zustand | `--case pit-state` | echte Engine | **PASS** |
| DAP: Riff-Rewind-Bewertung (nur lesen) | `--case rewind` | echte Engine | **PASS** |
| DAP: echter Boxenstopp unter dem Debugger | `--case pit-stop` | echte Engine | **NOT TESTED** (kein Stopp tritt auf, `03`) |
| Lua-Recorder: Start/Marker/Stop, zweite Aufnahme, Quick-Stop | `./tools/dev lua-record --case basic` | echte Engine, XTest-Tasten im privaten Display | **PASS** (Zustände, Dateien, Dekodierung); Bildrate FAIL gegen 30 fps (`04`) |
| Lua-Recorder: Fenstergröße während der Aufnahme | `--case resize` | echte Engine | **PASS** (extern beendet, Datei gültig, nächste Aufnahme in neuer Größe) |
| Lua-Recorder: Verzeichnis nicht beschreibbar | `--case unwritable` | echte Engine | **PASS** (ERROR vor dem Engine-Aufruf, keine Datei) |
| Lua gegen HTTP-Aufnahme (ein Recorder) | `--case conflict` | echte Engine | **PASS**: Engine lehnt den Lua-Start ab (`a recording operation is already active`), HTTP-Aufnahme unberührt (gleiche `operation_id`), Download verifiziert, danach Lua-Aufnahme möglich |
| Aufnahme über Rennende/Szenenwechsel | `--case race-end` | echte Engine, 247 s | **PASS**: Recorder lief über Ziel/Ergebnis (Zustand `RECORDING` am Ende des Rennens), 1280×720, 2190 Bilder, 73,8 MB, dekodierbar; effektive Rate 8,85 fps |
| HTTP-Aufnahme: voller Zyklus mit Verifikation | `./tools/dev record` | echte Engine | **PASS** (Größe + SHA-256 gegen Beleg, Finalisierung 0,11 s); Bildrate FAIL gegen 30 fps |
| Bugreport-Paket aus echtem Lauf | `./tools/dev bugreport …` + `verify-bugreport` | echte Engine | **PASS** (`06` §4) |
| Release-Absicherung | `./tools/dev release-check` | Binary-Strings + echte Release-Engine + inerte Debug-Engine | **PASS** (`10`) |
| Performance-Gruppen A0/A/B30/B60/C0/C1/S0/D, Frostfire A/B30 | `./tools/dev perf …` | echte Engine | **gemessen** (`09`); C2 **nicht messbar** (Rennstart nicht erreicht) |
| Capture-Szenarien | `./tools/dev capture …` | echte Engine, ffmpeg | CAP-01…05 **PASS** (60,0 fps), CAP-06 **BLOCKED**, CAP-07 **NOT CAPTURED**, CAP-08 **PARTIAL** (`07`) |
| Audio-Capture | `./tools/dev capture CAP-01 --audio` | echte Engine, PipeWire, ffmpeg | **PASS** für Aufnahme/Pegel/Gerät unverändert, Synchronität **PARTIAL** (`08`) |

## 2. Regression: Spiel unverändert (L4)

Änderungen am Spiel: **nur** `game/app/controller.script` (4 Hook-Zeilen), `game/main/controls.input_binding` (+2 Triggerzeilen) und neue Dateien `game/app/devtools*.lua`. `git diff a228c5e --stat -- game/core` und `-- game.project`
sind leer: KI, Rivalitäten, Fahrphysik, Reifen, Boxenstrategie, Wetter, Balance, Riff Rewind, Audio, Modelle und Strecken sind **nicht angefasst**.

| Bereich | Beleg | Status |
|---|---|---|
| Spielstart, Rennstart, 12 Fahrer | `./tools/defold smoke` (Debug-Engine mit den neuen Dateien): „RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps“; `RR_EV session racers=12` in allen Läufen | **PASS** |
| Tastatureingabe: Start, Gas, Drift/Boost, Pause/Fortsetzen, Recovery, Restart | `./tools/defold input-smoke`: „INPUT PASS …“ (mit den zusätzlichen Tasten `End`/`Entf` in der Bindung) | **PASS** |
| Zieleinlauf | `RR_EV finish` im 247-s-Lauf; Aufnahme über das Ende hinaus | **PASS** (Beobachtung) |
| Riff Rewind (Erkennung/Puffer) | 6 `rewind_highlight`-Ereignisse im Lauf; DAP-Lesezugriff; keine Rewind-Datei geändert | **PASS** (Beobachtung); Wiedergabe/Speichern **NOT TESTED** |
| Boxenstopp, Reifenstrategie (Logik) | in `./tools/validate` enthalten (`tests.pitstop`, `tests.strategy`, `tests.tyre_*`) | siehe §3 |
| Meisterschaftsfortschritt | in `./tools/validate` (`tests.championship*`) | siehe §3; Laufzeit **NOT TESTED** |
| Fahrerwahl (Menü) | `menu-smoke` nicht ausgeführt | **NOT TESTED** |
| Controllerbedienung | keine Controller-Datei geändert; `*-gamepad-*`-Probes nicht ausgeführt | **NOT TESTED** |

## 3. `./tools/validate` (AGENTS.md: nach Code-/Inhaltsänderungen)

Aufruf: `RIFF_QA_PYTHON=<main>/.cache/ui-qa/bin/python nice -n 10 ./tools/validate` im Worktree (der erste Versuch mit dem System-Python scheiterte an `ModuleNotFoundError: soundfile` — fehlende Umgebung, kein Projektfehler; das
Repository erwartet seine QA-Virtualenv aus dem ignorierten `.cache/ui-qa`).

| Stufe | Ergebnis |
|---|---|
| Inhalts-/Gameplay-Validator (Lua, alle Strecken, Boxen, Strategie, Meisterschaft, Rewind, Reaktionen …) | **PASS**: „VALIDATION PASS: track, licenses, source hashes, 461 Lua files, world config and gameplay“ |
| darin: neue Dev-Tools-Tests | `DEVTOOLS PASS 54 assertions` |
| darin: Eingabe-/Controls-Modell (Bindings dokumentiert = gebunden) | `CONTROLS MODEL PASS: 100 assertions` (die zwei neuen Trigger stören nichts) |
| darin: Automation Bridge (unverändert) | `AUTOMATION BRIDGE PASS: 152 …` |
| Python-Unit-Tests (`unittest discover -s tests -p 'test_*.py'`) | **OK, 370 Tests in 210 s** (inkl. 22 neue in `tests/test_dev_tools.py`) |
| Exit-Code | **0** (Gesamtdauer ≈ 82 min unter `nice` auf der Maschine mit CPU-Deckel) |

Die in `09-open-issues.md` (1.14.1) als PRE-1 geführte Meldung (`atmosphere: iron_chorus: bank overlaps …`) trat in diesem Lauf **nicht** auf. Die Zusammenfassung der Boxen-/Strategie-/Meisterschafts-/Rewind-Logik in Abschnitt 2
(„siehe §3“) ist damit durch die Lua-Tests des Validators belegt; ihr **Laufzeitverhalten in der Engine** bleibt, wie dort vermerkt, teilweise **NOT TESTED**.
