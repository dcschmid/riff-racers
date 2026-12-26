# Task Report: G09 — Crowd/Culling/LOD-Architektur

**Worktree/Branch:** `~/dev/github/riff-racers`, `0.3.0-alpha.1`
**Start/End:** 2026-12-07 / 2026-12-07
**Status:** `PASS` (Korridore, Plan, Zähler); Frametime auf echter Hardware `NOT_RUN`
**Baseline commit:** `1d557f1cef57e9726d62d1ab9a89ccce6532e955` (Baum war sauber)
**Final commit:** `119e862b6274d9b7343ef798c2e4886e7f8068e1` (gepusht nach `origin/0.3.0-alpha.1`)

## 1. Ist-Zustand und Beleg
- Gesuchte/verifizierte Projektdateien:
  - `game/core/environment/life.lua` (Reichweite 280 m × `prop_distance`, 30 m Schrumpfband, Anteil `crowd`, Animationsrate), `crowd.lua` (Gruppenreaktionen), `viewers.lua`
  - `game/render/quality_presets.lua` (Stufen, AUTO-Druckschritte 4/5), `world_pass.lua` (Frustum-Culling), `lowpoly.material`/`lowpoly.vp`
  - `life.json` (58 bewegte Crowd-Blöcke), `track.json` `landmarks` (feste Tribünen, in die Streckenstücke eingebacken)
  - Werkzeuge: `tools/vfx_lod_profile.py`, `racing.profile_dump=1`, `./tools/assets`, `./tools/defold`, `./tools/validate`
  - Vorhandener Test `tests/test_polish.py::test_terraces_and_flags_stand_clear` prüfte nur Mittelpunkte von drei Asset-Familien.
- Vorhandene Funktion: Distanz-/Anteils-Ausblendung, Reaktionen, Frustum-Culling. **Nur Konzept bzw. nicht vorhanden:** Mesh-LOD, Instancing; `lod_bias` wird gesetzt, aber nirgends gelesen.
- **Befund 1 (Korridor blockiert, behoben):** Razorline Riot, beide im Spiel bestätigt.
  - `crowd_4` (bewegter Block an der Abzweigung Catwalk Cut) ragte bis 3,14 m in den Korridor bis zur Barriere und bis rund 1 m auf den Asphalt.
  - `finale_stand_4` (feste Tribüne) stand mit Seitenwand und Stütze bis 1,55 m tief in der Boxengasse.
  - Ursache: Der Placer der Layout-Generatoren (`layout_props.py`) prüft nur den Mittelpunkt eines Objekts.
- **Befund 2 (nur dokumentiert):** Ausgeblendete Crowd-Blöcke werden weiter gezeichnet. `life.lua` setzt nur Maßstab 0,001. Cathedral, Node 262, `crowd=0`: Tribünen unsichtbar, Zähler identisch (193 Drawcalls, 1 996 230 Vertices).
- Bildreferenz/Hypothesen: Keine Originalbilder als Beweis verwendet. Nicht belegt: ob Instancing bei gleichen Konstanten pro Objekt noch bündelt; ob Befund 2 auch bei Feuer-/Deko-Requisiten messbar ist (gleicher Code, nicht gemessen).

## 2. Genaue Änderungen
- `tools/asset_import/tracks/razorline_dress.py`: `out_of_pit_lane` rückt Finaltribünen anhand ihres Umrisses aus der Boxengasse.
- `tools/asset_import/tracks/razorline_dress_crowd.py`: `behind_the_barrier` prüft den Umriss; ein Block rückt nur so weit wie nötig.
- Generiert: `game/worlds/metal/razorline_riot/{track.json,track.lua,life.json,life.lua}`, `assets/processed/metal/razorline_riot/{metal-circuit-c14_finale.glb,build-manifest.json}`
  - Genau zwei Objekte bewegt: `finale_stand_4` 3,5 m Richtung Strecke, `crowd_4` 6,0 m (462.2/216.9 → 466.7/212.9). Keine Objekte entfernt oder hinzugefügt.
- Neu: `tools/validation/crowd_contract.py` (Modelloberfläche gegen Fahrbahn bis Barriere, Abkürzungen, Boxengasse; Dreiecksbudgets), `tests/test_crowd_contract.py` (6 Tests mit Gegenproben), Einhängung in `tools/validation/validate.py`
- Doku: `docs/crowd-lod.md` (Plan, Budgets, Zähler, Nah-/Fern-Look), Abschnitt in `docs/validation.md`
- Geometrie-/Collider-/Nav-Quellen synchron: JSON, Lua und Streckenstück neu aus den Generatoren erzeugt; Zuschauer haben keine Kollision, Nav unverändert.
- Importierte Assets: keine.
- Blender-/Forma-Skill-Aufruf: nicht nötig; nur der vorhandene headless Asset-Build (Blender 5.3.0). Es wurde nichts modelliert.

## 3. Tests (nie erfinden)
| Test | Laufbefehl/Szene | Ergebnis | Beleg |
|---|---|---|---|
| Korridore, alte Daten | `crowd_contract.check` auf `1d557f1c` | FAIL wie erwartet (2 Meldungen) | `crowd_4 … into the road by 3.14 m`, `finale_stand_4 … into the pit lane` |
| Korridore, neue Daten | `python3 tools/validation/crowd_contract.py` | PASS, 156 Objekte auf 5 Strecken | Konsole |
| Gegenproben | `python3 -m unittest tests.test_crowd_contract` | PASS, 6/6 | |
| Generator-Reproduktion | Layout auf unverändertem Code | PASS, byte-identisch | Scratch-Kopie |
| In-Game vorher/nachher | Xvfb, llvmpipe, 1280×720 und 1280×800, HIGH, Seed 731, Razorline Node 218 und Pit 124 | PASS (sichtbar behoben) | `G09_evidence/{before,after}-{near,pit}{720,800}.png` |
| Nah-/Fern-Look | Cathedral Node 262 / 257 | dokumentiert | `look-near-cathedral.png`, `look-far-cathedral.png` |
| Engine-Zähler | 5 Strecken × Grid/Crowd × mit/ohne Crowd | gemessen | `counters.py`, `g09-counters.json`, Tabelle in `docs/crowd-lod.md` |
| `./tools/validate` | | PASS, Exit 0: 168 Lua-Module, 1557 Python-Tests, 618 s | `G09_evidence/validate.log` |
| `./tools/defold build` | | PASS, Exit 0 | `G09_evidence/build.log` |
| `./tools/defold smoke` | | PASS (`RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`), Xvfb + llvmpipe | `G09_evidence/smoke.log` |
| Frametime auf echter Hardware | | `NOT_RUN` | G02-Basis bleibt Referenz |
| Durchfahrt der geänderten Stellen mit KI-Pulk | | `NOT_RUN` | Zuschauer haben keine Kollision; Standbilder und Geometrieprüfung |

Hinweis zu den Bildern: Review-Kamera mit stehendem Spielerkart. Das Rennen läuft mit 12 Karts (HUD „/12"), die Gegner sind in diesen Ausschnitten nicht im Bild. Die Rennlinie ist als Fahrbahn und Navigationspfeil sichtbar.

## 4. Regressions-/Release-Schutz
- Unveränderte Systeme: allgemeine KI, Rivalitäten, Physik, Audio, Wetter, `game.project`, Laufzeit-Lua (nur generierte Streckendaten).
- Budgets (neu, im Validator): Block ≤ 12 000 Dreiecke in 1 Primitiv, ≤ 20 Blöcke, ≤ 200 000 Block-Dreiecke, ≤ 800 000 Tribünen-Dreiecke je Strecke.
- Drawcalls/Vertices: gemessen bei 1280×720, Software-Vulkan (Zählwerte GPU-unabhängig, Zeiten wertlos); Regel: > 10 % Zuwachs braucht Begründung (manuelles Gate).
- 12-Kart-/Pit-Fälle: Boxengasse an `finale_stand_4` frei (Bild und Prüfung).
- Rollback: vor dem Commit `git checkout -- assets/processed/metal/razorline_riot game/worlds/metal/razorline_riot tools/asset_import/tracks tools/validation/validate.py docs/validation.md` und die drei neuen Dateien löschen; danach `git revert` des G09-Commits.

## 5. Offene Punkte und Entscheidung
- Offen: Befund 2 (Modell ausgeblendeter Requisiten deaktivieren) ist Vorschlag, nicht gebaut. Der Placer selbst bleibt bei der Mittelpunktprüfung; der Validator fängt Verstöße, verhindert sie aber nicht beim Erzeugen.
- Die Engine-Zähler liefen auf dem Build mit dem Korridor-Fix.
- Akzeptanzkriterien: Crowd-/LOD-Plan plus Benchmarks: JA (Zähler; Frametime `NOT_RUN`). Keine blockierten Korridore: JA. Nah-/Fern-Look dokumentiert: JA.
- Folgetask (nur Empfehlung): Befund 2 als eigener kleiner Auftrag.

## Nachtrag (2026-12-08): Befund 2 behoben, auf Auftrag
**Status:** `PASS`. Baseline `119e862b6274d9b7343ef798c2e4886e7f8068e1`, Commit `337df841d12159631c3319ad6e6b7266f7f5b93a` (gepusht nach `origin/0.3.0-alpha.1`).

- Änderung: `game/core/environment/life.lua` deaktiviert das Modell einer ausgeblendeten Requisite und aktiviert es bei Rückkehr (alle vier Klassen: Crowd, Feuer, Deko, Sturm). Meldungen nur beim Wechsel.
- Tests angepasst: `tests/vfx_lod.lua` prüft Deaktivieren, Reaktivieren und Neustart; sieben Tests und fünf Werkzeugskripte haben `msg.post` in ihrer Engine-Nachbildung.
- Gemessen (vorher → nachher), Tabelle in `docs/crowd-lod.md`: PERFORMANCE bis −40 Drawcalls je Ansicht (Iron Chorus Grid 195 → 155), Vertices bis −23 % (Cathedral Crowd). HIGH 0 bis −24 Drawcalls.
- Im Spiel: Wiedereinblenden beim Heranfahren (`G09_evidence/nachtrag/reenable-series.png`, verkürzte Reichweite); nahe Ansicht bei HIGH unverändert (`near-before-after.png`).
- `./tools/validate`: zuerst FAIL (1 Datei: Nachbildung in `tools/vfx_freeze_hash.lua` ohne `msg.post`), nach der Korrektur PASS, 1557 Tests. `./tools/defold build` und `smoke`: PASS.
- `NOT_RUN`: Frametime auf echter Hardware; die Ersparnis ist in Zählwerten belegt, nicht in Bildzeiten.
- Unverändert: KI, Physik, Audio, `game.project`, Streckendaten.
- Rollback: `git revert 337df841`.

