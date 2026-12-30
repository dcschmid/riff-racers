# Task Report: G00 — Repo-Zustand, Source-of-Truth und Freigabe-Audit

**Worktree/Branch:** `~/dev/github/riff-racers`, Branch `0.3.0-alpha.1` (lokal, ohne Upstream; ein Worktree)  
**Start/End:** 2026-12-07, Checks 07:26:47–07:37:21 (+01:00)  
**Status:** `PASS` (Audit), offene Punkte in Abschnitt 5  
**Baseline commit:** `7c4adb63b2b22a4fb8e7a47116c832a2da795b19` (= `main` = `origin/main`)  
**Final commit:** unverändert, kein Commit

## 1. Ist-Zustand und Beleg

### 1.1 Projekt und Werkzeuge
| Was | Beleg |
|---|---|
| Engine | Defold 1.14.1, `tools/defold-version.json` |
| Version | `game/core/version.lua`: `0.2.0-alpha.1`, Kanal `dev`, Save 5. Tags `v0.1.0-alpha.1`, `v0.2.0-alpha.1` |
| Checks | `./tools/validate` (`--quick`, `--deep`), `./tools/defold build|smoke|input-smoke` |
| Entwicklerwerkzeuge | `./tools/dev dap-test|record|capture|perf|bugreport|release-check` |
| Kapazität | `./tools/riff-capacity check|scan` |
| Messen | `tools/validation/perf_baseline.py`, `collision_probe.py`, `pit_probe.py`, `track_elements_engine.py` |
| Paket | 119 Pakete `NOT_STARTED`, 650 Testfälle `NOT_RUN`, alle Hashes aus `MANIFEST_SHA256.json` stimmen |

### 1.2 Source of Truth der Geometrie
1. `tools/asset_import/tracks/<id>*.py` (Generator-Spezifikation)
2. `./tools/assets layout --track <id> --write` schreibt `track.json` und `life.json`
3. `./tools/assets build --track <id>` (Blender) bzw. `data` erzeugt `track.lua`, Collections, Chunk-Modelle, GLBs

`docs/architecture.md` nennt `track.json` die Content-Autorität. Wer nur das JSON von Hand ändert, verliert die Änderung beim nächsten `layout --write`.

Trockenlauf der Generatoren gegen den Stand (ohne `--write`): 8 von 10 Dateien byte-identisch, Iron-Chorus-`track.json` nur anders formatiert, **Frostfire-`life.json` weicht ab**: die Einträge `snowdrift_fang`, `snowdrift_split`, `snowdrift_valhalla` stehen nur in der Datei (nachträglich eingetragen, `docs/weather.md` Abschnitt 11) und gingen bei `--write` verloren.

### 1.3 Strecken, Szenen, Datenbestand
Quellen unter `game/worlds/metal/`, Registry `game/content/tracks.json`.

| Paket-Name | Repo-ID / Anzeigename | Ordner | Szene (`game/main/`) | Boxen | Abkürzungen | Rampenpaare + Routensprünge | zeitgesteuerte Hazards |
|---|---|---|---|---|---|---|---|
| Iron Chorus | `iron_chorus` | `.` | `main.collection` | 10 | 2 | 1 + 0 | 9 |
| Razorline Riot | `razorline_riot` | `razorline_riot/` | `race_razorline_riot.collection` | 6 | 1 | 1 + 1 | 8 |
| Into the Cathedral | `cathedral_of_ash` / Cathedral Circuit | `cathedral_of_ash/` | `race_cathedral_of_ash.collection` | 6 | 2 | 2 + 1 | 5 |
| Thunderforge | `machine_reign` / Thunderforge | `machine_reign/` | `race_machine_reign.collection` | 12 | 3 | 1 + 1 | 7 |
| Frostfire Run | `frostfire_run` | `frostfire_run/` | `race_frostfire_run.collection` | 12 | 3 | 1 + 1 | 6 |
| **Summe** | | | | **46** | **11** | **16 Rampen** | **35** |

Register der Abkürzungen und Sprünge: `docs/engineering/gameplay-sprint-5/04-shortcuts-and-jumps.md`, festgeschrieben durch `tests/track_elements.lua` (297 Prüfungen PASS).

### 1.4 Track-Briefs
| Dokument | Rang |
|---|---|
| `docs/worlds/{iron-chorus,razorline-riot,cathedral-of-ash,machine-reign,frostfire-run,metal-world-1}.md` | beschreiben den gebauten Stand |
| `docs/handover-track-3.md` bis `-5.md` | Historie |
| `" audio-handoff/references/WORLD-01_metal-world-1_BIBLE_DE.md"` (Ordnername beginnt mit Leerzeichen; Stand 31.10.2026) | Entwurf, laut Dokument „neue Vorschläge, keine bestätigten Bestandstatsachen“ |
| `track-briefs/World-01/*.md` (von der Bibel als verbindlich genannt) | **UNKNOWN: nicht gefunden** (Repo, `~/dev`, `~/Downloads`, `~/Dokumente`) |

### 1.5 Freigegeben gegen nur entworfen
- **Vorhanden:** der Datenbestand aus 1.3. Das Fahrverhalten wurde in G00 nicht neu geprüft.
- **Freigegeben:** nur die harten Regeln des Pakets (fünf Strecken erhalten und verbessern). Ein ausgefülltes `03_DESIGN_APPROVAL.md` wurde nicht gefunden. Frühere Entscheidung O-81: die zwei fehlenden Plätze werden nicht in Sprint 5 gebaut, sondern im Streckenpaket.
- **Nur entworfen:** die Soll-Namen im Paket (10 Abkürzungen, 10 Sprünge, 20 Hazards). Namensgleich mit Repo-IDs sind nur Glacier Cut, Bell Pendulums (`bell_pendulum`) und Steam Vents (`steam_vent_*`). Namensgleichheit belegt keine gleiche Funktion; die Einstufung EXISTING/PARTIAL/MISSING ist Aufgabe der T00-Pakete.

| Strecke | Paket: S1, S2 / J1, J2 / H1–H4 | Repo-IDs |
|---|---|---|
| Iron Chorus | Foundry Lane, Backstage Bridge / Iron Leap, Backstage Step / Resonance Hammers, Hot Grates, Scaffold Sweeps, Forge Grates | `amp_cut`, `backstage_cut` / `speaker` / `forge_press_*`, `stage_jet_*`, `canyon_lift_*`, Förderband `slag_belt` |
| Razorline Riot | Cutline Alley, Overdrive Deck / Riot Gap, Container Kick / Razorline Shutters, Gravel & Dust, Cargo Sliders, Deck Rivets | `catwalk_cut` / `kicker`, `cut_kicker` / `core_press_*`, `alley_jet_*` |
| Cathedral | Crypt Passage, Choir Gallery / Vault Leap, Gallery Step / Bell Pendulums, Stage Fog, Organ Shutters, Stone Drips | `cloister_cut`, `broken_gallery` / `gap`, `bell`, `gallery_kicker` / `ruin_fall_*`, `gargoyle_*`, `bell_pendulum` |
| Thunderforge | Anvil Passage, Stormwalk Connector / Thunder Drop, Anvil Hop / Thunder Coils, Steam Vents, Hammer Sweepers, Storm Crosswind | `broken_bridge`, `furnace_cut`, `maintenance_cut` / `hammer`, `bridge_kicker` / `arc_climb`, `rockfall_*`, `steam_vent_*`, `hammer_*` |
| Frostfire Run | Glacier Cut, Lava Vent Bypass / Frostfire Leap, Glacier Shelf Hop / Thermal Vent Sequence, Ice Bridge Winds, Icefall Signals, Cinder Drifts | `high_road`, `hellfire_leap`, `glacier_cut` / `valhalla`, `leap_kicker` / `ice_fall_*`, `lava_vent_*`, `steam_vent_*`, Eis-Gripzonen |

### 1.6 Bildreferenzen
Die fünf Referenzbilder sind verkleinerte Kopien der Renderings vom 2026-12-02 20:02–20:07 in `~/Downloads/Tracks/` (mittlere Pixelabweichung 0,2–1,3 von 255). Danach wurde Cathedral Circuit geändert (`631937e1`, 2026-12-04, Schutt und Banner). Sie sind kein Funktionsbeweis.

## 2. Genaue Änderungen
- Repository: **keine** (`git status` vor und nach den Checks identisch und sauber).
- Neu ist nur dieser Bericht, außerhalb des Repos.
- Assets importiert: keine. Blender/Forma nicht aufgerufen.
- Blender 5.3.0 vorhanden. Forma-Skill liegt unter `~/dev/github/skillset/skills/forma-character-production` (nicht unter dem im Paket vermuteten Pfad) und schließt laut Beschreibung einzelne Props und Umgebungen aus. Forma selbst: nicht geprüft (G08).

## 3. Tests
| Test | Befehl | Ergebnis | Beleg |
|---|---|---|---|
| Paketintegrität | SHA-256 gegen `MANIFEST_SHA256.json` | PASS | alle gelisteten Dateien |
| Projektvalidierung | `./tools/validate` | PASS | Exit 0, 595 s; Content/Lua PASS, 1525 Python-Tests OK, KI-Feld nur eine Runde je Strecke |
| Debug-Build | `./tools/defold build` | PASS | Exit 0 |
| Generator-Abgleich | `tracklayout.assemble` im Speicher | FAIL (1 Datei) | Frostfire-`life.json`, siehe 1.2 |
| Schutzliste Sprint 5 | `sha256sum -c docs/engineering/gameplay-sprint-5/protected-paths.sha256` | PASS mit 1 erwarteter Abweichung | nur `game.project` (`[windows]`, `[osx]`, freigegeben in `b39af9e0`, `7e518f33`) |
| Kapazität | `./tools/riff-capacity check` | UNKNOWN | kein Überschreiten gemeldet; vier Limits ohne Nachweis |
| Smoke, Input-Smoke | `./tools/defold smoke`, `input-smoke` | NOT_RUN | keine Änderung |
| Fahrten mit 12 Karts, 720p/800p, Boxen, Leistung | – | NOT_RUN | G02 und spätere Pakete |

Log: `/tmp/claude-1000/s/990409388943/scratchpad/g00-checks.log` (flüchtig).

## 4. Regressions-/Release-Schutz
- KI, Rivalitäten, Physik, Audio, `game.project`: nicht angefasst.
- FPS/Frametime: nicht gemessen.
- Statische Belegung (höchster Wert je Strecke, Szenario Box, gegen `game.project`): Collision-Objekte 1160/1600, Modelle 310/400, Instanzen 2137/4096, Factories 140/256.
- Rollback: nichts zurückzunehmen; Ordner `REPORTS/` löschen.

### Baseline-Hashes (SHA-256)
```
552d076b9780cff2ec89502f06f2626d31a001b567fd644391bc6e140c6b20b3  game.project
6159e770449ea057a56043a6ab5fe795481124734229403d5d1a4d0f026264cd  game/content/tracks.json
ebb9ae5180fe414bd671bf639318f9f6cf154c0305996f2f4ce93eb0135077b0  game/content/foundation/pitstop.json
02914945a7b84a12437e89bf555eb67ebd0a8a7e767105df28fa63306b5524ff  game/content/foundation/difficulties.json
309589311793d2fd9f25815a67a4cbf29e1da7e6f123e1229889d31b89862b15  game/worlds/metal/track.json
59b7215e2f71ea6aa92a9a86c448cd148853448d66e52f1011ab7d039828f23c  game/worlds/metal/life.json
f7539b0d36b50bbb592b357745079e23a96f113e92e28e38c0e2bbf1ef221729  game/worlds/metal/razorline_riot/track.json
91f9988157f63bef9045bccdb300efb55ae588d0eb4dd070f4aee18e3cab91b1  game/worlds/metal/razorline_riot/life.json
bd9c3214f85d6897c22987357b36a8df0dbfd3330315aeedd4a084c1bc3ed6db  game/worlds/metal/cathedral_of_ash/track.json
4534207c26b8b23145e56d0bcaa56a04ac4f25a6551b7bbfe0fc24fb3e94439f  game/worlds/metal/cathedral_of_ash/life.json
bea22dd77c0a52eb023e039f3b4e446bf3ee6104fec28967785f7cb36c012b08  game/worlds/metal/machine_reign/track.json
fffafc88848424adc5579ac512d8a6bef25d47efd4923c6378d436e9bcb0cc0f  game/worlds/metal/machine_reign/life.json
77ded5b696499e0a5bfe59d4967adbd083dae41a21451cfc94b8e0ec9ab0b8bd  game/worlds/metal/frostfire_run/track.json
9fcb984c26d1dcca1061558655a105a7a07216f9e838c675ef55ff9261fa347a  game/worlds/metal/frostfire_run/life.json
```

## 5. Offene Punkte und Entscheidung

### 5.1 Risikoregister
| ID | Rang | Risiko / Konflikt | Folge | Vorschlag |
|---|---|---|---|---|
| R-01 | hoch | 46 statt 60 Boxen: Iron Chorus 10, Razorline 6, Cathedral 6. `tools/validation/pitlane.py` verlangt nur 4 | Gassen mit 6 Boxen brauchen Geometrieumbau; Sprint 5 maß dort 2–4 unbediente Besuche je Rennen | P01/P02 vor T13 |
| R-02 | **entschieden** | Musikgenre: Paket nennt für Thunderforge „Power/Epic“ und für Frostfire „Melodic Death/Symphonic“, im Spiel sind es „Industrial Metal 120“ und „Viking/Folk Metal 140“ | Genre-Angaben des Pakets gelten nicht | **Inhaber 2026-12-07: es bleibt beim Spielstand** (E-1) |
| R-03 | **entschieden** | „2 eigenständige Sprünge“ war nicht definiert | Es fehlt nur Iron Chorus Sprung B | **Inhaber 2026-12-07: Routensprünge auf Abkürzungen zählen** (E-2) |
| R-04 | mittel | Fehlbestand laut O-81: Razorline Abkürzung B, Iron Chorus Sprung B | Neubau mit Geometrie, Kollision, Wiedereinstieg, KI-Daten | R02-T06, I01-T08 |
| R-05 | hoch | Soll-Namen weichen vom Bestand ab; 11 Abkürzungen existieren schon, Thunderforge und Frostfire haben je 3 | Gefahr doppelter Routen; jede Änderung der Anzahl macht `tests/track_elements.lua` rot | Bestand erweitern, Register mitführen |
| R-06 | hoch | Frostfire-`life.json` ist nicht vollständig aus dem Generator erzeugbar | `layout --write` löscht die Schneewehen | vor jeder Frostfire-Geometrie in den Generator aufnehmen; nach Geometrieänderungen auch `snowdrift_plan.py`, `puddle_plan.py` und die Atmosphären-Zonen prüfen |
| R-07 | mittel | `docs/engineering/sprint-6/` ist der Entwicklerwerkzeug-Sprint (O-03) | Verwechslung, überschriebene Belege | neuer Ordner, z. B. `docs/engineering/track-engineering-sprint-6/` |
| R-08 | mittel | Branch heißt `0.3.0-alpha.1`, Spielversion ist `0.2.0-alpha.1`; kein Plan für 0.3.0 im Repo gefunden, das Paket nennt keine Version | Release-Umfang offen | Version erst beim Release-Paket (F04) setzen |
| R-09 | mittel | Das Paket nennt keine der Übergaben aus Sprint 5 (`11-open-issues.md` §5a, §6): O-41, O-61, O-65, O-81, O-110, O-113, O-114, O-142, O-149 | bekannte Befunde gehen verloren | den Paketen zuordnen (P05/P06, T05/T06, F05-T15) |
| R-10 | mittel | Storm Crosswind, Ice Bridge Winds, Grip-Hazards und Stage Fog berühren Fahrphysik, Wetter und Lesbarkeit | Konflikt mit „keine neue Physik/Wetter-Engine“ | G04/G06: nur vorhandene Hazard-, Grip- und Nebelmechanik |
| R-11 | mittel | Mehr Boxen, Tribünen, Crowd: Modelle haben 90 Plätze Reserve | `game.project`-Freigabe möglich | `riff-capacity` je Paket, G09 |
| R-12 | niedrig | World-Bibel (31.10.) will alle fünf Strecken neu planen, das Sprint-Paket (05.12.) erhalten und verbessern | falsche Vorlage | Sprint-Paket gilt |
| R-13 | niedrig | Asset-Register: im Repo ist `assets/licenses/registry.json` maßgeblich, das Paket führt eigene CSVs | doppelte, abweichende Nachweise | A01: beide führen, Repo ist verbindlich |
| R-14 | niedrig | Razorline-Schwierigkeit: Paket 3/5, Registry 4/5 | Anzeige/Balance | Registry nicht ändern |
| R-15 | niedrig | `riff-capacity` nennt sich auf 1.14.0 bezogen, Projekt ist 1.14.1 | Nachweise evtl. veraltet | in G09 prüfen |
| R-16 | niedrig | Ein Tag/Nacht-System wurde bei der Suche nicht gefunden (nur feste Himmel je Strecke) | „Nacht“-Testfälle nicht ausführbar | als `NOT_RUN` mit Grund führen |

### 5.1a Entscheidungen des Inhabers (2026-12-07), verbindlich für die Folgepakete
- **E-1 Musikgenre:** Der Spielstand bleibt. Wo Paket-Dateien (`ART_DIRECTION/`, T00–T16) für Thunderforge „Power/Epic Metal“ oder für Frostfire „Melodic Death/Symphonic Metal“ nennen, gilt Industrial Metal bzw. Viking/Folk Metal. Musik und `tracks.json` werden nicht geändert; T02/T03 richten die Optik am vorhandenen Genre aus.
- **E-2 Sprünge:** Es gilt die Sprint-5-Definition: ein Rampenpaar auf der Straße **oder** ein Routensprung auf einer Brückenroute zählt als Sprung. Zu bauen ist nur Iron Chorus Sprung B (I01-T08). Auf den anderen vier Strecken wird für die Sollzahl kein Sprung neu gebaut.

### 5.2 Abschluss
- BLOCKER für G01: keiner.
- UNKNOWN: `track-briefs/World-01/*.md`; Freigabestatus aller Soll-Elemente; Roadmap „Sprint 14/15/17/20/21“ (im Paket genannt, im Repo nicht belegt).
- Akzeptanzkriterien: Bestandsbericht mit Pfaden und Commit **JA**; genehmigt und entworfen getrennt **JA**; keine Änderungen **JA**.
- Folgetask (nur Empfehlung, nicht gestartet): **G01**.
