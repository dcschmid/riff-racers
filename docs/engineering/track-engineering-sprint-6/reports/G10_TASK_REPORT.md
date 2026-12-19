# Task Report: G10, Sichtbarkeit / Accessibility / Low-Poly Qualitätsstandard

**Worktree/Branch:** `~/dev/github/riff-racers`, `0.3.0-alpha.1`
**Start/End:** 2026-12-08
**Status:** `PASS` (ein offener Punkt, siehe 5)
**Baseline commit:** `337df841d12159631c3319ad6e6b7266f7f5b93a` (Arbeitsbaum sauber)
**Final commit:** `867fd949387de57951198d2a6bf8d702ee1063e3` (gepusht zu `origin/0.3.0-alpha.1`)

## 1. Ist-Zustand und Beleg
- Geprüft: `docs/av-contract.md`, `tests/hazard_contract.lua`, `tests/vfx_visibility.lua`, `tests/ui_contrast.lua`, `game/core/environment/comfort.lua`, `tools/validation/warning_shots.py` und `colour_sim.py`, `game/ui/hud/`, `game/core/weather/`, alle `track.json`, alle von `.model` genutzten GLB.
- **Blinken:** schnellstes Blinken 0,9/s (Grenze 3), höchstens 5 Blitzstarts je Sekunde in Reichweite eines Straßenpunkts; keine erzwungenen Strobes.
- **Fallen-Warnungen:** 14 Bauarten bei 1280×720 und 1280×800, Frostfire zusätzlich bei Starkschnee; Zustände auch in Graustufen eindeutig (Helligkeit und Form).
- **HUD-Pit:** Wort, Zahl und Segmente; neu fotografiert bei 720p/800p (Empfehlung trocken/Regen). Ablauf in der Boxengasse: Nachweis aus Sprint 5 (S5-34, Abschnitt 7.3), hier **nicht** neu gefahren.
- **Tag/Nacht:** es gibt keinen Tageszyklus, je Strecke eine feste Lichtstimmung. Regen auf vier Strecken, Schnee nur Frostfire.
- **Low-Poly:** 295 Modelle, 74 bis 100 % facettiert je Gruppe, alle mit Vertexfarben, keine Texturen. 9 800 Dreiecke ohne Fläche und 13 doppelte Flächen (Razorline, 6 m über der Straße) bleiben.
- **Lücke:** die drei Eisflächen in Frostfire (Grip 0,70 bis 0,74) waren nicht erkennbar, weder auf der Straße noch durch Schild oder Meldung.

## 2. Genaue Änderungen
Entscheidung des Nutzers: Warnschilder am Rand.
- Neues Modul `assets/processed/metal/ff-sign-ice.glb` (rotes Dreieck mit Schneekristall, 4,0 × 5,66 m, 256 Dreiecke), im laufenden Blender 5.3.0 über das Blender-MCP modelliert; keine offenen Kanten. SHA-256 `2df0259269f9ed3d03525b044cc09bab2005b6061a4eed4b0a3b2db165185bc9`.
- `tools/asset_import/tracks/frostfire_run_dress.py` / `_dress_road.py`: je Eisfläche zwei Schilder etwa 45 m davor, mit Abstand zu Warnlampen, Bannern und Fackeln.
- `track.json`, `track.lua`, Abschnitte `c02_fang`, `c12_collapse`, `c16_valhalla`, `build-manifest.json`, `circuit-report.json` neu erzeugt. Genau 6 Objekte dazu (+1 536 Dreiecke), alle vorhandenen Platzierungen unverändert.
- `tests/test_ice_signs.py` (neu), `docs/visibility.md` (neu, der Standard), `docs/validation.md`, `assets/licenses/registry.json`, `assets/blender/metal/README.md`.
- `tools/validation/warning_shots.py`: neue Option `--weather`.
- Asset: Eigenarbeit (`LicenseRef-Project-Original`), kein externer Download. `game.project` unverändert.
- Skills: `riff-racers-3d` geladen; Forma nicht verwendet (Streckenobjekt).

## 3. Tests
| Test | Laufbefehl/Szene | Ergebnis | Beleg |
|---|---|---|---|
| Projekt-Validierung | `./tools/validate` | PASS (1559 Python-Tests) | `G10_evidence/validate.log` |
| Runtime-Smoke | `./tools/defold smoke` | PASS | `G10_evidence/smoke.log` |
| Eis angekündigt | `tests/test_ice_signs.py`; Eingabe Baseline-`track.json` | Erwartet 3 Zonen ohne Schild, Ist 3; neu 0 | Testdatei |
| Kollision | `collision_audit.py frostfire_run` | 0 Lücken, 0 durchfahrbare Objekte | Konsole |
| Vorher/Nachher | 3 Anfahrten, klar und Starkschnee, 720p | Schilder nur nachher | `sheet-before-after.png` |
| Nachher alle Lagen | klar, Starkschnee, Schneedecke; 720p und 800p | in allen sichtbar | `after-*.png`, `sheet-after-more.png` |
| Mit Feld | normales Rennen ab Startaufstellung, Autopilot, 12 Karts | beide Schilder im Bild; nicht alle 12 gleichzeitig im Bildausschnitt | `sheet-field.png` |
| Fallen-Warnungen | `warning_shots.py` 720p/800p/Schnee + `colour_sim.py` | eindeutig | `warnings-*.png`, `*-colour-sim.png` |

Die Bilder stammen aus Xvfb mit Software-Rendering, nicht von deinem Monitor.

## 4. Regressions-/Release-Schutz
- Unverändert: KI, Rivalitäten, Fahrphysik, Grip-Werte, Wetter, Audio, `game.project`.
- FPS/Frametime: `NOT_RUN` (1 536 Dreiecke zusätzlich in drei Abschnitten).
- Rollback: die drei Abschnitt-GLB und `track.lua` aus `HEAD` zurückgesetzt, gebaut, fotografiert (die Vorher-Bilder), danach per Prüfsumme wiederhergestellt. Vollständig: `git checkout` der geänderten Dateien und die drei neuen Dateien löschen.

## 5. Offene Punkte
- Eis, das das Wetter bei starkem Schneefall bildet (vorhandenes System), meldet das HUD erst, wenn man darauf fährt (`ICE`), nicht vorher. Nicht geändert.
- `./tools/assets layout --track frostfire_run --write` verliert die drei von Hand nachgetragenen Schneewehen-Einträge in `life.json` (bestehende Falle; hier wiederhergestellt).
- Das linke Schild kann aus größerer Entfernung hinter der Positionsanzeige liegen; das rechte bleibt frei.
- Nicht geprüft: echter Monitor, physisches Gamepad, Fahrgefühl beim Anfahren der Schilder.
- Akzeptanzkriterien: keine rein farbbasierte Warnung **JA**, keine erzwungenen Strobes **JA**, 720p/800p Screen-Checks **JA**.
- Folgetask: keiner gestartet.
