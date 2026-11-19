# Sprint 3 — Regressionstests der VFX-Arbeit

Stand: 2026-11-19 (bis AP-09). Diese Datei wächst mit den Paketen; AP-23 fasst sie zur vollständigen VFX-Regression zusammen. Hier steht, **was gegen welchen Fehler absichert**, wie es läuft und was es gemessen hat. Messwerte stehen in den Paketdokumenten.

## Automatisch in `./tools/validate`

| Test | Datei | Sichert ab | Läuft als |
|---|---|---|---|
| Emitter-Budget | `tests/fx_budget.lua` | Welt-Effekte überschreiten 52 von 64 Emittern nie; nächste Quellen zuerst; sterbende Effekte zählen; keine Glut an ruhenden Gefahren | `tests/test_presentation.py` |
| **Effekt-Lebenszyklus (AP-05)** | `tests/fx_lifecycle.lua` | 20 Neustarts erzeugen nichts und lassen nichts stehen; ein Fokus-Sprung (> 60 m) leert den alten Ort und füllt den neuen innerhalb einer Auswertung, Fahrt leert nichts; **nie `play` über einer sterbenden Instanz**; drei Runden auf den echten Lebensdaten aller fünf Strecken (≤ 52 Emitter); Startrauch wird bei jedem Stopp geleert. Die Defold-API ist mit der in 1.14.1 **gemessenen** Semantik nachgebildet (`02-defold-particle-optimizations.md` B1). **Scheitert auf dem Stand vor AP-05** | `tests/test_fx_lifecycle.py` |
| **Quelltext-Wächter (AP-05)** | `tests/test_fx_lifecycle.py` | kein `particlefx.play` in den drei Zeilen nach einem `factory.create` in Dateien mit ParticleFX (Geister-Emitter, B1 F3/F4); der Wächter sieht die sechs echten Stellen in `fx.lua`, `life.lua`, `start_fx.lua` | `tools/validation/run_unittests.py` |
| **Ereignis-Anbindung (AP-06)** | `tests/vfx_events.lua` | 19 Effektprofile gültig und auf echte Zustandsfelder gestützt; der Helfer `gate.lua` gegen den **echten** `contact.step` (Dauerberührung → eine Wirkung je Episode, Fass-Berührung, `land`/`jump_landing` als zwei Arten, Raster gleich `landing_class`/`impact_class` des Audios); Vorrang und Budget (5/8/10 von 10); Qualität, reduzierte Darstellung, Oberfläche, Streckenfaktor; fehlende Daten werden abgewiesen; **ein Zuhörersatz je Bus** (scheitert auf dem Stand vor AP-06: „land: 2 listeners on the live bus“); **Entkopplung**: 12 Karts, Seed 731, 14 s Rennen mit und ohne lauschenden Helfer bit-gleich, Nutzlast unverändert | `tests/test_vfx_events.py` |
| **Ereignisquellen-Wächter (AP-06)** | `tests/test_vfx_events.py` | jedes Bus-Profil nennt ein Ereignis, das irgendwo gesendet wird (keine erfundene Quelle); `overtake`, `drift_end`, `final_lap`, `finish`, `race_start`, `lap` bleiben als fehlend markiert, bis Code sie sendet; die zwei Doppelquellen (`jump`, `significant_collision`) sind festgehalten; Effektmodule (`game/core/feedback`, `environment/fx.lua`, `game/render`) senden nie auf dem Rennbus und schreiben nie in `session.race`/Karts | `tools/validation/run_unittests.py` |
| **Driftqualm (AP-07)** | `tests/racers_tyres.lua` | weicher Start (kein Bild über 3 % der vollen Stärke, alt 20 %), Stufe und Schlupf als Intensität, Stufe 2 = alter Wert (nie dichter), Auslauf (nur abnehmend, ≤ 5 % je Bild), Flackern, Stillstand, Luft/Gras/nass, Verlauf auf ein Bild genau und bildratenunabhängig (30/60/144), Respawn und Restart löschen den Verlauf, zwölf Karts; die alten Sperr-, Hitze- und Hysteresefälle bleiben | Lua-Suite |
| **Staub, Bodenhöhe, Gischt-Verlauf (AP-08)** | `tests/racers_tyres.lua`, `tests/weather_gpu.lua` | Staub nur neben der Straße, trocken, am Boden, vorwärts, > 4 m/s (sonst 0); Anstieg als Rampe (≤ 8 % je Bild), Abfall ≤ 5 % je Bild; Respawn/Restart löschen; Stützstelle n der Bodenhöhe = Höhe vor n × 0,25 s; Gischt: Landung, Absprung, Straßenrand, Pause, Neustart, Respawn, Wetter aus, Bodenhöhe (mit und ohne Reifenzustand), Dauerzustand = Wert von jetzt, zwölf Karts | Lua-Suite |
| **Materialkennung (AP-08)** | `tests/track_material.lua`, `tests/test_track_material.py` | jeder Ort der fünf Strecken hat ein Material; die Familie folgt immer `query.surface`; Kerb-, Deck-, Boden-Bänder gleich den Builder-Zahlen (im Quelltext festgenagelt); Boxengasse, Abkürzungen, Metall-Zahl je Welt; Staubfarbe; **das Kart wird nie verändert**, ein Rennen ist mit und ohne Abfrage identisch; keine Namen für Kies/Sand/Gras in den Streckendaten | Lua-Suite, `tools/validation/run_unittests.py` |
| **Kollisions- und Metallfunken (AP-09)** | `tests/vfx_sparks.lua`, `tests/test_vfx_sparks.py` | `body.script` hat nur zusätzliche Nutzlastfelder; echter Kontaktpunkt und Normale; Wandmaterial (Stein/Eis: Splitter); Wiedergabe: aus aufgezeichneten Zuständen abgeleitet und gleich dem Live-Lauf; Wandstil und Wandpunkt auf fünf Strecken; Kart-Kontakt mit dem echten Auflöser (eine Garbe je Episode, Mittelpunkt, Gleitrichtung); Kleinkontakt, Überholen, Ziel, Ferne: nichts; Wand und Schleifen, Stein, Rückfall; harte Landung, Metall; Qualität, reduzierte Darstellung; Pool (kein neues Objekt, Bogen, liegt längs der Flugrichtung, Drift-Funken überschreiben keine Kontaktfunken); Pause, Neustart, Wiedergabe; **das Rennen ist mit den Funkenhörern identisch** | Lua-Suite, `tools/validation/run_unittests.py` |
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
| `tools/vfx_event_census.lua` (AP-06) | was der Bus wirklich sendet: Ereignisse je Minute, Dichte je Fahrer, Berührungen je Episode, Landungen, und was der Helfer daraus macht (roh → angenommen, Abweisungsgründe), zwölf KI-Karts, `[SEKUNDEN] [STRECKEN] [STUFE] [SEED]` | ≈ 1 Min je Strecke und 200 s | `python3 tools/validation/run_lua.py tools/vfx_event_census.lua` |
| `tools/vfx_drift_census.lua`, `tools/vfx_drift_sim.lua`, `tools/vfx_drift_bench.lua` (AP-07) | echte Drifts (Schlupf, Dauer, Stufen, Flackern), Vorher/Nachher des Shaders auf der CPU nachgerechnet (Start, Ende, Füllrate, Karts mit Qualm), CPU-Kosten für zwölf Karts | ≈ 2 Min je Strecke und 100 s (parallel), Bench 1 Min | `python3 tools/validation/run_lua.py tools/vfx_drift_*.lua`, Basis-Commit per Argument |
| `tools/vfx_drift_capture.py` (AP-07) | Standbilder aus dem echten Rennen zu exakten Drift-Zeitpunkten (Seed 731, zwölf Karts, Ausrichtung über `CAPEV drift_start` und einen Kameraschnitt), Vorher/Nachher-Tafel | ≈ 6 Min je Aufnahme (100 s + Auswertung) | **entsperrtes Display**, privates Xwayland, `x11grab` |
| `tools/vfx_surface_census.lua`, `tools/vfx_weather_local_census.lua`, `tools/vfx_surface_bench.lua` (AP-08) | Gischt an Kontaktkanten (Landung, Absprung, Straßenrand, Drift) und Spurfehler (Höhe, waagerecht), lokale gegen globale Wetterzahl, CPU-Kosten für zwölf Karts | ≈ 2 Min je Strecke, Bench 1 Min | `python3 tools/validation/run_lua.py tools/vfx_*census.lua / vfx_surface_bench.lua` |
| `tools/vfx_surface_capture.py` (AP-08) | Standbilder aus echten Rennen: trockene Bremse, Gischt nass/Schnee, Staub, Landung im vollen Feld (Seed 731, Ausrichtung über `CAPEV` und einen Kameraschnitt), Vorher/Nachher-Tafeln | ≈ 40 s je Szenario, Feld-Szenarien 3 Min | **entsperrtes Display**, privates Xwayland, `x11grab` |
| `tools/vfx_sparks_census.lua` (AP-09) | Kontakte, Landungen, Funkenanfragen, Pool-Spitze, Massenstart in KI-Rennen (keine Banden im analytischen Aufbau) | ≈ 2 Min je Strecke (parallel) | `python3 tools/validation/run_lua.py tools/vfx_sparks_census.lua 100 <strecke>` |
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
| AP-06 | `tests/vfx_events.lua` auf dem alten `effects.lua` (ohne Zuhörer-Wächter) | **FAIL** (erwartet: „land: 2 listeners on the live bus“) |
| AP-06 | `tests/vfx_events.lua`, `tests/test_vfx_events.py` mit der Korrektur | **PASS** (5 Python-Tests, Lua-Suite ≈ 15 s) |
| AP-06 | Ereignis-Zählung `tools/vfx_event_census.lua`, 5 Strecken × 200 s, 12 KI-Karts | **PASS**: 190 Berührungsmeldungen → 35 Wirkungen (+ 2 zu schwach = 37 unabhängig gezählte Berührungen) |
| AP-06 | `./tools/defold build`, `./tools/defold smoke` | **PASS** (`RUNTIME PASS`, drei gültige Runden, fünf Fahrer) |
| AP-06 | `./tools/validate` | **PASS** (347 s, 482 Lua-Dateien, 124 Lua-Module, 417 Python-Tests) |
| AP-07 | `tests/racers_tyres.lua`, `tests/racers_view.lua`, `tests/test_weather_assets.py`, `tests/test_atmosphere_content.py` | **PASS** (alle Driftqualm-Fälle, alte Sperr-/Hitzefälle unverändert, Shader ↔ Material). Die neuen Fälle gegen den alten `tyres.lua` laufen zu lassen wurde **nicht** getan |
| AP-07 | Zensus, Simulation, Bench (`tools/vfx_drift_*.lua`), 5 Strecken × 100 s, 12 Karts | **PASS** (läuft durch; Zahlen in `03-driving-effects.md` §4, §6, §8) |
| AP-07 | Engine-Aufnahmen alt und neu, Razorline Riot, 100 s, 1280×720, Vulkan (Radeon 890M) | **PASS**: je 6 000 von 6 000 Bildern einzigartig, 0 Duplikate, größte Lücke 16,67 ms |
| AP-07 | `./tools/defold build`, `./tools/defold smoke` | **PASS** (0 Fehler; `RUNTIME PASS`, drei gültige Runden, fünf Fahrer) |
| AP-07 | `./tools/validate` | **PASS** (350 s, 482 Lua-Dateien, 124 Lua-Module, 417 Python-Tests) |
| AP-08 | `tests/racers_tyres.lua` (Staub, Bodenhöhe, alle AP-07-Fälle), `tests/weather_gpu.lua` (727 Prüfungen, davon der Gischt-Verlauf), `tests/racers_view.lua`, `tests/test_weather_assets.py` | **PASS** |
| AP-08 | Kontaktkanten- und Spurfehler-Zählung (`tools/vfx_surface_census.lua`), 4 Läufe × 100 s, 12 Karts; CPU-Bench (`tools/vfx_surface_bench.lua`) | **PASS** (läuft durch; Zahlen in `03-driving-effects.md` §3, §7) |
| AP-08 | Engine-Aufnahmen alt und neu: trockene Bremse, Gischt nass und Schnee, Staub, Landung nass und Schnee im vollen Feld (zwölf Aufnahmen, Vulkan auf der Radeon 890M) | **PASS** (Bilder in `surface/`); die vier 90-s-Feldaufnahmen je 5 400 von 5 400 Bildern einzigartig, 0 Duplikate, größte Lücke 16,67 ms |
| AP-08 | Engine: Start → Drift → Pause → 2 × Neustart → Streckenwechsel (`tools/vfx_lifecycle_run.py`), Iron Chorus und Frostfire Run | **PASS** (0 Fehler, 0 Log-Probleme, 73 Zählerzeilen) |
| AP-08 | `./tools/defold build`, `./tools/defold smoke` | **PASS** (0 Fehler; `RUNTIME PASS`, drei gültige Runden, fünf Fahrer) |
| AP-08 | `./tools/validate` | **PASS** (345 s, 483 Lua-Dateien, 124 Lua-Module, 417 Python-Tests) |
| AP-08 (Material) | `tests/track_material.lua` (18 959 Prüfungen, Entkopplungs-Rennen), `tests/test_track_material.py` (6), Material-Fälle in `tests/racers_tyres.lua` und `tests/racers_view.lua` | **PASS** |
| AP-08 (Material) | Engine-Proben Boden / Deck / Frostfire Run alt gegen neu (Vulkan auf der Radeon 890M), `material.of` für zwölf Karts 2,3 µs (Lua 5.4) | **PASS** (Bilder `surface/surface-material-*.jpg`); Entscheidungen: Deck wirft 45 % des Staubs, Staubfarbe = angehobene Bodenfarbe (auch Frostfire Run, drei Farben verglichen, `03-driving-effects.md` §3a, §5) |
| AP-08 (Material, Entscheidungen Deck/Farbe) | `./tools/defold build`, `./tools/defold smoke`, `./tools/validate` | **PASS** (Build 0 Fehler, `RUNTIME PASS`; Validate 353 s, 484 Lua-Dateien, 125 Lua-Module, 423 Python-Tests) |

| AP-09 | `tests/vfx_sparks.lua` (1 587 Prüfungen), `tests/test_vfx_sparks.py` (8), angepasst `tests/vfx_events.lua`, `tests/test_validate_suite.py` | **PASS** |
| AP-09 | Funkenzählung (`tools/vfx_sparks_census.lua`), 5 Strecken × 100 s, 12 KI-Karts; CPU-Bench | **PASS** (läuft durch; Zahlen in `03-driving-effects.md` Funken §2, §7) |
| AP-09 | Engine-Aufnahmen mit dem überarbeiteten Aussehen: Wand auf **Iron Chorus, Razorline Riot, Thunderforge** (Funken), **Cathedral** (Steinsplitter), **Frostfire Run** (Eissplitter), **Co-op-Splitscreen**, **OpenGL 4.6**, Kart-Kontakt, harte Landung, Landung auf Metall (Vulkan, Radeon 890M, 1280×720) | **PASS** (Bilder in `sparks/`, Zeit je Bild an der HUD-Uhr geprüft); Co-op mit angenommener Aufnahmeverzögerung (`ASSUMED`); OpenGL-GPU `NOT VERIFIED` |
| AP-09 | Riff-Rewind-Wiedergabe **in der Engine** (`tools/vfx_rewind_capture.py`, Razorline Riot, sechs echte Höhepunkte): abgeleitete Funken gegen die echten des Rennens | **PASS** für die Landung (zwei abgeleitete Garben an denselben Orten wie live); die erste Wiedergabe zeigte zwei **Falschmeldungen** auf der Abkürzung (behoben, zwei neue Tests); Wand- und Kart-Ableitung in der Engine `NOT TESTED` (kein Kontakt im Ausschnitt) |
| AP-09 | GPU- und Bildzeit mit vollem Funken- und Splitterpool (`tools/vfx_spark_cost.py`, 3 Läufe je Variante) | **PASS** (kein Unterschied, der aus dem Rauschen von 0,14 ms GPU / 0,8 ms Bildzeit heraustritt; ein Lauf mit 1 fps durch die Bildschirmsperre verworfen) |
| AP-09 | `./tools/defold build`, `./tools/defold smoke`, `./tools/validate` | **PASS** (Build 0 Fehler; `RUNTIME PASS` mit echten Bullet-Banden, drei gültige Runden, fünf Fahrer; Validate 401 s, 485 Lua-Dateien, 126 Lua-Module, 431 Python-Tests; nach dem Aussehen und der Korrektur der Ableitung wiederholt) |
| AP-09 | `./tools/defold collision-probe` (echte Bullet-Szene, jeder feste Körper wird angefahren; **nach** der Änderung von `body.script`) | **PASS auf allen fünf Strecken** (Iron Chorus 391, Razorline Riot 327, Thunderforge 365, Cathedral 449, Frostfire Run 402 Versuche; 0 Durchfahrten). Cathedral und Frostfire Run überschreiten das Standardlimit von 900 s (Wanduhr 15 bis 17 Minuten) und liefen mit `collision_probe.py --timeout 2400` durch; mit dem Standardlimit meldet `./tools/defold collision-probe` dort **FAIL (Zeitlimit)**, unabhängig von dieser Änderung nicht geprüft |

## Nicht abgedeckt (offen)

* Fokus-Sprung **in der Engine** (Riff-Rewind-Wiedergabe): `NOT TESTED`, nur Mock-Test und Simulation.
* Rennende, Podium, Rückkehr ins Menü nach dem Zieleinlauf in der Engine: `NOT TESTED`.
* Spitzen der Effekte über volle Runden in der Engine: `NOT MEASURED`.
* Bildvergleich in der echten HDR-Pipeline (Bloom, Nebel): `NOT TESTED` (AP-04, B).
* Ereignisse der Riff-Rewind-Wiedergabe: der Bus ist dort leer (`playback.lua:15`), ereignisgetriebene Effekte erscheinen nicht; `NOT TESTED` in der Engine, nur aus dem Quelltext belegt (`06-vfx-architecture.md` §1).
* Überholen, Start, letzte Runde, Ziel, Gripverlust als **Ereignisse**: nicht vorhanden (`BLOCKED`/Zustand); Tests halten das fest, bis ein Paket sie liefert.
* Driftqualm (AP-07) auf **OpenGL**, im **Koop-Splitscreen** und in der **Riff-Rewind-Wiedergabe** in der Engine: `NOT TESTED`; GPU-Zeit in ms: `NOT MEASURED` (`03-driving-effects.md` §8, §9).
* Oberflächen (AP-08): Gras, Kies, Sand und Beton gibt es in den Streckendaten nicht (keine Klassen, der Wächter-Test meldet es, wenn sich das ändert); das Metall-Material hat noch keinen Effekt (`NOT IMPLEMENTED`, AP-09); Staub/Gischt nach einem Neustart als Bild, OpenGL, Koop-Splitscreen, Rewind-Wiedergabe in der Engine: `NOT TESTED`; GPU-Zeit: `NOT MEASURED`; Wetterzahl unter Dach und zwischen Ideallinie und Rand: `NOT MEASURED` (`03-driving-effects.md` Abschnitt 8).
* Funken (AP-09): Wand-/Kart-Ableitung der Riff-Rewind-Wiedergabe in der Engine, Wände ohne Straßenrand (Box, Abkürzung) in der Engine, ein gezieltes Vier-Kart-Bild, die GPU des OpenGL-Weges, Splitscreen mit Kontakt der zweiten Person, Schneefall auf Frostfire Run: `NOT TESTED`; Holz-Splitter: `NOT IMPLEMENTED` (`03-driving-effects.md` Abschnitt Funken §8).
