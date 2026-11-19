# Sprint 3 — Regressionstests der VFX-Arbeit

Stand: 2026-11-19 (bis AP-05). Diese Datei wächst mit den Paketen; AP-23 fasst sie zur vollständigen VFX-Regression zusammen. Hier steht, **was gegen welchen Fehler absichert**, wie es läuft und was es gemessen hat. Messwerte stehen in den Paketdokumenten.

## Automatisch in `./tools/validate`

| Test | Datei | Sichert ab | Läuft als |
|---|---|---|---|
| Emitter-Budget | `tests/fx_budget.lua` | Welt-Effekte überschreiten 52 von 64 Emittern nie; nächste Quellen zuerst; sterbende Effekte zählen; keine Glut an ruhenden Gefahren | `tests/test_presentation.py` |
| **Effekt-Lebenszyklus (AP-05)** | `tests/fx_lifecycle.lua` | 20 Neustarts erzeugen nichts und lassen nichts stehen; ein Fokus-Sprung (> 60 m) leert den alten Ort und füllt den neuen innerhalb einer Auswertung, Fahrt leert nichts; **nie `play` über einer sterbenden Instanz**; drei Runden auf den echten Lebensdaten aller fünf Strecken (≤ 52 Emitter); Startrauch wird bei jedem Stopp geleert. Die Defold-API ist mit der in 1.14.1 **gemessenen** Semantik nachgebildet (`02-defold-particle-optimizations.md` B1). **Scheitert auf dem Stand vor AP-05** | `tests/test_fx_lifecycle.py` |
| **Quelltext-Wächter (AP-05)** | `tests/test_fx_lifecycle.py` | kein `particlefx.play` in den drei Zeilen nach einem `factory.create` in Dateien mit ParticleFX (Geister-Emitter, B1 F3/F4); der Wächter sieht die sechs echten Stellen in `fx.lua`, `life.lua`, `start_fx.lua` | `tools/validation/run_unittests.py` |
| GPU-Wetter und Gischt | `tests/weather_fx.lua`, `tests/weather_gpu.lua` | Wetter-Konstanten, Emitter-Annahmen des Wetters | Lua-Suite |
| Welt-Leben | `tests/world_life.lua` | Bewegungsarten, Inhalt der Lebensdaten | Lua-Suite |
| Capacity-Gate | `tests/test_riff_capacity.py`, `./tools/defold build` | neue `factory.create` ohne Modell, Überlauf von `game.project`-Grenzen | Python-Tests, Build |

## Handwerkzeuge (Engine, nicht in der Validierung)

| Werkzeug | Sichert ab / beantwortet | Dauer | Voraussetzung |
|---|---|---|---|
| `tools/vfx_material_probe.py` (AP-04) | Blend-Modus, Alpha, Tiefe, Vertexfarbe, Tint, Vertexpuffergröße der Partikelmaterialien, A/B plain gegen kompakt, Vulkan und OpenGL | ≈ 3 Min | `bob.jar`, privates Xwayland |
| `tools/vfx_lifecycle_probe.py` (AP-05) | Verhalten von `play`, `stop`, `stop{clear}`, `go.delete`, `create`-Muster, Rückrufe in der gepinnten Engine (`--mode all/delete/create`) | ≈ 1 Min je Modus | wie oben |
| `tools/vfx_lifecycle_run.py` + `vfx_lifecycle_report.py` (AP-05) | echte Spielfolge Start → Drift → Pause → Neustart → Streckenwechsel auf allen fünf Strecken mit Engine-Zählern | ≈ 9 Min | **entsperrtes Display**, `racing.profile_census` |
| `tools/vfx_lifecycle_sim.lua` (AP-05) | drei Runden und Fokus-Sprung auf den echten Daten, alt gegen neu (`git stash` von `fx.lua`) | ≈ 1 Min | — |
| `tools/vfx_baseline.py` (AP-03) | Bilder, Profilzähler, Ladezeit, Frame-Zeiten | Stunden | Ruhe, entsperrtes Display |

## Ergebnisse

| Stand | Prüfung | Ergebnis |
|---|---|---|
| AP-04 | `./tools/defold build`, `smoke`, `./tools/validate` | **PASS** (344 s, 124 Lua-Module, 409 Python-Tests) |
| AP-05 | `tests/fx_lifecycle.lua` auf dem alten `fx.lua` | **FAIL** (erwartet: „the effects of the place left behind are cleared“) |
| AP-05 | `tests/fx_lifecycle.lua` und `tests/test_fx_lifecycle.py` mit der Korrektur | **PASS** (3 Python-Tests) |
| AP-05 | `fx_budget`, `world_life`, `weather_fx`, `racers_view`, `graphics_quality` | **PASS** |
| AP-05 | `./tools/defold build`, `./tools/defold smoke` | **PASS** (`RUNTIME PASS`, drei gültige Runden, fünf Fahrer) |
| AP-05 | `./tools/validate` | **PASS** (348 s, 124 Lua-Module, 412 Python-Tests) |
| AP-05 | Engine-Folge Start → Drift → Pause → 3× Neustart → Wechsel, 5 Strecken, alt und neu | **PASS**: 0 Fehler, Zähler konstant, Mediane der Effekte am Gitter gleich (`02-defold-particle-optimizations.md` B4) |

## Nicht abgedeckt (offen)

* Fokus-Sprung **in der Engine** (Riff-Rewind-Wiedergabe): `NOT TESTED`, nur Mock-Test und Simulation.
* Rennende, Podium, Rückkehr ins Menü nach dem Zieleinlauf in der Engine: `NOT TESTED`.
* Spitzen der Effekte über volle Runden in der Engine: `NOT MEASURED`.
* Bildvergleich in der echten HDR-Pipeline (Bloom, Nebel): `NOT TESTED` (AP-04, B).
