# Task Report: G01 — Geometrie-Validator, Navigations- und Collider-Vertrag

**Worktree/Branch:** `~/dev/github/riff-racers`, Branch `0.3.0-alpha.1` (lokal, kein Upstream)
**Start/End:** 2026-12-07 / 2026-12-07
**Status:** `PASS` (statischer Vertrag; sichtbares Verhalten im Spiel nur teilweise geprüft, siehe Abschnitt 3)
**Baseline commit:** `7c4adb63b2b22a4fb8e7a47116c832a2da795b19`
**Final commit:** `27c529178d15d42acfc793a5ede95b80c4251e5c` (auf `0.3.0-alpha.1`, nach `origin` gepusht, kein Pull Request)

## 1. Ist-Zustand und Beleg

### Verbindliches Geometrieformat (Source of Truth)
`tools/asset_import/tracks/<id>*.py` (Layout-Spec) → `./tools/assets layout --track <id> --write` →
`game/worlds/metal[/<id>]/track.json` (+ `life.json`) → `./tools/assets data` (`generate.py`: `track.lua`, Collider in `circuit.collection`)
→ `./tools/assets build` (Blender-Chunks). Beleg: `docs/architecture.md` (`track.json` is content authority).

Es gibt **kein JSON-Schema** und ich habe keines erfunden. Der Vertrag ist der Prüfcode.

| Datenfeld | Inhalt |
|---|---|
| `points[]` | `x`, `z`, `speed`, optional `y`, `width`, `shoulder`, `drift`; geschlossene Runde, letzter Knoten verbindet implizit zu Knoten 1 |
| `shortcuts[]` | `node`, `exit_node`, `width`, `points[]` (mit `air`), `openings` |
| `pitlane` | `entry_node`, `exit_node`, `points[]` (`left`, `right`, `speed`, ohne `y`), `walls`, `openings`, `bays` |
| `checkpoints`, `respawns`, `ramps`, `landmarks[].collision_boxes` | Gates, Rückkehrpunkte, Sprünge, feste Kollisionsboxen |

### Vorhandene Prüfungen vor G01
- `tools/validation/validate.py` `validate()`: Pflichtfelder, `width>0`, doppelte Nachbarknoten, Gates, Spawns, Routen-Anschlüsse (Position, Höhe, Steigung).
- `tools/validation/expanded.py`: Rundenlänge, Respawns, Hazards, Steigung, Ebenen-Überlappung, `layout_sync`.
- `tools/validation/pitlane.py`: Gate-Reihenfolge, Länge, Breite der Boxengasse.
- `tools/asset_import/collision_audit.py`: Barrierenlücken, Löcher, Geister-Collider — nur über `tests/test_collision_audit.py` (alle fünf Strecken, je eigene Klasse; von `--quick` übersprungen).

### Lücken
1. Das Segment vom letzten zum ersten Knoten wurde nicht auf Doppelpunkt oder Länge geprüft (`validate.py:32`, Bedingung `i+1<len(points)`); Knicke gar nicht.
2. `shoulder` pro Knoten und Breitensprünge wurden nicht geprüft (`validate.py:26` prüft nur den Streckenwert).
3. Das Collision-Audit lief nicht im Validator; eine neue Strecke bekäme es nur mit handgeschriebener Testklasse.
4. Nichts prüfte, ob Rennlinie, Abkürzungen und Boxengasse über den erzeugten Collidern durchgängig befahrbar sind, oder ob die Enden der Boxengasse auf der Straße liegen.
5. Nebenbefund, **nicht** behoben: `layout_sync` vergleicht nur `track.json`, nicht `life.json` (erklärt die G00-Abweichung bei Frostfire).

## 2. Genaue Änderungen

### Abgegrenzter Änderungsvorschlag (umgesetzt, nur Werkzeuge/Test/Doku)
| Datei | Änderung |
|---|---|
| `tools/validation/track_contract.py` (neu, 113 Z.) | Mittellinie, Breite, Segmentkontakte, Bekannt-Liste, CLI-Bericht |
| `tools/validation/track_navigation.py` (neu, 169 Z.) | Abfahren aller Fahrlinien über die erzeugten Boxen, Boxengassen-Anschlüsse |
| `tools/validation/track_contract_known.json` (neu) | 3 Befunde im Bestand mit Messwert |
| `tools/validation/validate.py` | `check_track` ruft den Vertrag auf (+7/−1 Zeilen), auch bei `--quick` |
| `tests/test_track_contract.py` (neu) | 12 Tests, Negativfälle auf echten Razorline-Daten |
| `docs/validation.md` | ein Abschnitt zum Vertrag |

SHA-256: `track_contract.py` `e7e96e08ea211067…`, `track_navigation.py` `fe8ba5f29488ec4b…`, `track_contract_known.json` `6e2c6b430962d0ba…`,
`test_track_contract.py` `2d2536d54e518790…`, `validate.py` `01b1d96b78408c47…`, `docs/validation.md` `4f248c71e548a967…`.

### Regeln und Herkunft der Grenzwerte
| Regel | Grenze | Herkunft |
|---|---|---|
| Segmentlänge inkl. Schlusssegment | 1–20 m | gewählt, gemessen 2,0–15,0 m |
| Richtungsänderung pro Knoten | ≤ 25° | gewählt, gemessen ≤ 17,5° |
| Breitenänderung / Schultersprung | ≤ 0,5 m je m / ≤ 1,0 m | gewählt, gemessen ≤ 0,445 / ≤ 0,6 |
| Barrierenlücke / Loch in Hochstraße | keine | `collision_audit.py` |
| Bodenstufe auf jeder Fahrlinie | +0,28 / −0,65 m | `tuning.lua` `ride_height`, `ground_snap` |
| Wandabstand zur Fahrlinie | ≥ 0,85 m | `tuning.lua` `radius` |
| Boden-Suchfenster | +1,8 / −4 m | `game/core/track/bullet.lua` |
| Boxengassen-Ende | auf der Fahrbahn, ≤ 10° | gewählt, gemessen ≤ 3,6° |

Die mit „gewählt" markierten Werte sind Setzungen von mir mit Abstand zum Bestand, keine Vorgaben aus dem Spiel.

- Geometrie-/Collider-/Nav-Quellen synchron: unverändert; SHA-256 aller fünf `track.json` und von `game.project` gleich der G00-Baseline.
- Importierte Assets: keine.
- Blender-/Forma-Skill-Aufruf: nicht verwendet (kein 3D-Auftrag).

### Befunde im Bestand (gemeldet, nicht repariert)
| Strecke / Linie | Ort (x, z) | Wert | Ursache |
|---|---|---|---|
| Cathedral, Boxenausfahrt | (−15,3, 56,5) | Stufe **+0,32 m** | Deck-Collider der ansteigenden Hauptgeraden ragt über die ebene Boxengasse |
| Cathedral, Boxenausfahrt | (−19,7, 45,6) | Wand 0,76 m von der Linie | Kollisionsbox der Landmarke `pit_nose_2` |
| Iron Chorus, Rennlinie | (135,3, −22,9) | Wand 0,25 m von der Linie | Steinwange der Rampe `speaker_normal` (Speaker Jump) |

Diese drei werden als Hinweis ausgegeben. Ein schlechterer Wert, ein neuer Befund oder ein verschwundener, aber noch gelisteter Befund lässt die Validierung scheitern.

## 3. Tests (nie erfinden)

### Mini-Checks (Input → Expected → Actual, echte Razorline-Daten, nur im Speicher verändert)
| Input | Expected | Actual |
|---|---|---|
| unverändert | 0 Befunde | 0 |
| Kopie von Knoten 1 angehängt | `segment` | Segment 373→1 ist 0,00 m |
| letzte 5 Knoten entfernt | `segment` | Segment 367→1 ist 36,00 m |
| Knoten 51 x+4 | `turn` | 27,9° bei Knoten 50 |
| Knoten 41 Breite +6 | `width` | 1,32 m je m |
| `corner_miter` aus | `wall_gap` | 37 Befunde, erster 0,78 m |
| Straße an der Boxenausfahrt auf y=0,5 | `step` | +0,50 m |
| 1-m-Box auf Knoten 61 | `blocked` | 0,00 m |
| Boxengassen-Ende x+25 | `joint` | Ende nicht auf der Straße |

### Läufe
| Test | Laufbefehl/Szene | Ergebnis | Beleg |
|---|---|---|---|
| Vertrag, fünf Strecken | `python3 tools/validation/track_contract.py` (≈8 s) | PASS: 0 Fehler, 3 bekannte | Ausgabe oben in Abschnitt 2 |
| Neue Tests | `tests/test_track_contract.py` | PASS 12/12 | — |
| Volle Validierung (Endstand) | `./tools/validate` | PASS: 1537 Python-Tests (1525 Baseline + 12 neue), 517 Lua-Dateien, 583 s | `g01-validate-final.log` (Scratchpad, flüchtig) |
| Build + Kapazitäts-Gate | `./tools/defold build` | PASS | vor der Modulaufteilung; sie betrifft keine Spieldateien |
| Engine, Cathedral-Boxengasse | `./tools/defold pit-probe --track cathedral_of_ash --display xvfb --scenarios lane,main` | PASS: 0 Wandkontakte, 0 Recoveries, Boxenweg 22,07 s gegen 12,43 s | `build/evidence/cathedral_of_ash/pit-probe.json` |
| Sichtbarer Ruck an der 0,32-m-Stufe | — | `NOT_RUN` | Probe loggt keine Höhe |
| Iron-Rampenwange in der Engine | — | `NOT_RUN` | — |
| Smoke, 12-Kart-Rennen, Performance, Screenshots | — | `NOT_RUN` | keine Änderung an Spiel oder Bild |

## 4. Regessions-/Release-Schutz
- Unveränderte Systeme: allgemeine KI, Rivalitäten, Physik, Audio, Wetter, `game.project`, alle Streckendaten und Assets.
- FPS/Frametime, Tris/Drawcalls: `NOT_RUN` (nur Werkzeugcode). Laufzeit des Vertrags ≈8 s je Validierung.
- 12-Kart-/Pit-Fälle: nur die zwei Pit-Szenarien oben (ein Kart).
- Rollback (nicht ausgeführt): `git revert 27c52917`.

## 5. Offene Punkte und Entscheidung

### Grenzen des Vertrags
- Statisch: bewegte Hazards, Rampen-Flugbahnen (Rampenplanken ausgenommen, `air`-Abschnitte übersprungen) und Fahrverhalten prüft er nicht.
- Er läuft die Mittellinien ab, nicht die ganze Breite. Seitliche Hindernisse deckt weiter nur `ghost_solids` im Unit-Test ab.
- `wall_gaps` prüft nur die Barrieren der Hauptstrecke, nicht Korridor- und Boxenwände, und überspringt Paare mit mehr als 12 m Abstand.

### Risiken
- Die Bekannt-Liste vergleicht Orte mit 6 m Toleranz; verschiebt ein Streckenpaket diese Stellen, schlägt die Validierung fehl und die Liste muss mitgepflegt werden.
- Die gewählten Datengrenzen könnten ein geplantes, absichtlich engeres Design blockieren; dann bewusst anpassen.

### Offen
- BLOCKER: keine. UNKNOWN: `track-briefs/World-01/*.md` weiterhin nicht auffindbar (G00).
- Akzeptanzkriterien: reproduzierbare Validierung **JA** · kein fiktiver JSON-Schema-Vertrag **JA** · Beispiel mit echten Daten **JA**.
- Folgetask (nur Empfehlung): die Cathedral-Boxenausfahrt im Cathedral-Streckenpaket beheben; G02 nicht gestartet.
