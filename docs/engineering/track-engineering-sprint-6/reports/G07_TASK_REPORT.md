# Task Report: G07 — Navgraph-Erweiterung für Sonderrouten

**Worktree/Branch:** `~/dev/github/riff-racers`, `0.3.0-alpha.1`  
**Start/End:** 2026-12-07  
**Status:** `PASS`; die Zuordnung der Paketnamen S1/S2/J1/J2 ist `UNKNOWN`  
**Baseline commit:** `febfd0251139e2bfdda51ac5577112a3d865b062`  
**Final commit:** `b3d169c4225052003bee72296962656749757edb`; nach `origin` gepusht, kein Pull Request

## 1. Ist-Zustand und Beleg
- Formate in `track.json`: `points`, `checkpoints`, `respawns`, `shortcuts[]` (11), `ramps[]` + `landing_zones[]`, `pitlane` (5). Laufzeit: `game/core/track/routes.lua`, `pitlane.lua`, `game/core/ai/special.lua`.
- Bereits geprüft: Kollision entlang aller Linien (`track_contract.py`, G01), Gates und Recovery (G03), Sprünge und Abkürzungen (`tests/track_elements.lua`, Sprint 5).
- Es fehlten: eine Regel für Abzweig/Einmündung/Boxenmarken, ein Schutz der Wegpunkt-IDs, ein Nachweis gegen verstecktes Versetzen.
- Im Spiel setzt nur der Recovery eine Kart-Position (`game/main/runtime.lua`, `M.respawn`); sonst bewegen nur Fahren/Kontakte (`controller.lua`) und Förderbänder (`zones.lua`).
- S1/S2/J1/J2: Die Paketnamen entsprechen nicht den Repo-IDs; welche Abkürzung welcher Slot ist, entscheiden die T00-Pakete.

## 2. Genaue Änderungen
- Neu: `tools/validation/nav_graph.py` (Regeln, SHA-256 `5b8642fd97877464`), `tools/validation/nav_ids.json` (festgeschriebene IDs, `e49ccd25366a2801`).
- Neu: `tests/step_guard.lua` (`a817272f859f04dc`), eingebunden in `tests/tracks.lua` und die fünf `tests/*_pit.lua`.
- Neu: `tests/test_nav_graph.py` (Gegenproben, Schreiber der Kart-Position; `8dd7fcb34702af32`).
- Neu: `docs/nav-contract.md` (Vertrag, Netz je Strecke, 12-Kart-Testplan; `c7da7015b176074b`).
- Geändert: `tools/validation/validate.py` (Prüfer in der Content-Stufe), `docs/validation.md`.
- Keine Spiel-, Strecken- oder Geometriedaten geändert. Keine Assets, kein Blender.

## 3. Tests (nie erfinden)
| Test | Input / Expected | Actual | Beleg |
|---|---|---|---|
| Netzprüfer | 5 Strecken / keine Fehler | PASS | `python3 tools/validation/nav_graph.py` |
| Gegenproben Prüfer | Einmündung neben der Straße / hinter dem Abzweig, Loch in der Route, Korridor mit Luftpunkt, Boxenmarken vertauscht, Wegpunkt eingefügt, Route umbenannt / je ein Fehler | PASS (`tests/test_nav_graph.py`, 10 Tests) | – |
| Wächter-Gegenprobe | heimlicher 3-m-Sprung / Abbruch; angekündigter Recovery / durchgelassen | PASS | `G07_evidence/g07-negative.lua teleport|recovery` |
| Strecken- und Boxentests mit Wächter | kein Schritt über 1 m | PASS, längster Schritt 0,69 m | `./tools/validate` |
| 12 Karts, 3 Runden, 3 Boxenrufe, 5 Strecken (analytisch) | alle im Ziel, alle Routen gefahren, 3 Stopps | PASS: 60/60, 11/11, 15/15, 0 Recoveries, längster Schritt 0,71 m | `G07_evidence/field-12-karts.txt`, `g07-explore2.lua` |
| Engine: Sprungrouten | `cut-probe`, 4 Strecken | PASS 68/68 | `G07_evidence/cut-probe.log` |
| Engine: Boxengassen | `pit-probe`, 5 Strecken | PASS 55/55 | `G07_evidence/pit-probe.log` |
| Engine: alle Abkürzungen, je vier Fahrversuche | `track_elements_engine.py` | PASS 11/11 Routen | `G07_evidence/route-trials.log` |
| `./tools/validate`, Build | – | PASS: 1551 Python-Tests, 168 Lua-Module, Build | `G07_evidence/validate.log` |
| Fahrt am Controller | – | `NOT_RUN` | – |
| Screenshots | – | nicht nötig: keine sichtbare Änderung | – |

- Der Wächter misst in der Engine nicht; dort belegen die Proben Fahrbarkeit, nicht die Schrittweite.
- Ein Test mit eigenen Rennen war mit dem Referenz-Lua zu langsam (über 10 Minuten); deshalb der Wächter in vorhandenen Simulationen.

## 4. Regessions-/Release-Schutz
- Unverändert: allgemeine KI, Rivalitäten, Physik, Audio, `game.project`, alle Wegpunkt-IDs.
- Neue Pflicht für spätere Strecken-Pakete: geänderte Wegpunkte mit `nav_graph.py --pin` bewusst neu festschreiben.
- FPS/Frametime: nicht betroffen (nur Tests und Werkzeuge).
- Rollback (nicht ausgeführt): `git revert b3d169c4`.

## 5. Offene Punkte und Entscheidung
- `UNKNOWN`: Slot-Zuordnung S1/S2/J1/J2 je Strecke.
- Bekannte Befunde bleiben (`track_contract_known.json`): Iron-Chorus-Rampenwange; Cathedral-Boxenausfahrt (Stufe 0,3 m, Kollisionsbox).
- Akzeptanzkriterien: keine unsichtbaren Teleports JA (analytisch nachgewiesen); Wegpunkt-IDs geschützt JA; 12-Kart-Testplan JA.
- Folgetask (nur Empfehlung): keiner automatisch.
