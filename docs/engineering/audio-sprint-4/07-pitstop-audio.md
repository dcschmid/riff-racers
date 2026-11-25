# Sprint 4 (Audio) — S4-20: Boxenstopp, Sound-Event-Vertrag (`07-pitstop-audio.md`)

Stand: 2026-11-25, Basis `bf3f368`, Branch `feat/sprint4-audio-forge`. Der Vertrag selbst steht in **`pitstop-audio-event-contract.md`** (Zeitleiste der Marken, ein Vertrag je Handlung, Fehlerfälle, fehlende Marken); dieses Dokument ist der Bericht des Pakets. **Strategie, Boxendauer und Gameplay sind unverändert** (`game/core/pit/` nicht angefasst; Freeze-Prüfung: nur die bekannten Ausnahmen).

## 1. Kurzfassung

1. **Befund:** Der Boxenstopp zeigt acht Handlungen auf einer Uhr (dem Bruchteil `p.service`, 2 bis 4 s): Werkzeuge an die Muttern (0,14), die alten Räder gehen ab (0,28) und werden weggetragen (0,44) und abgelegt (0,50), die neuen kommen an die Naben (0,56) und sitzen (0,74), die Werkzeuge ziehen an (0,76), die Mannschaft tritt zurück (0,88); dann das Schild (Freigabe). Sie werden alle durch **eine Funktion** bewegt, `service_motion.sample(t)`, und die Clips der Techniker werden auf denselben Bruchteil gestellt. Der Ton kannte **drei** dieser Augenblicke (zwei Schlüssel und die Montage) mit eigenen Zahlen; die Räder (ab, ablegen, ansetzen: die Klänge waren seit S4-09 freigegeben und registriert) blieben **stumm**; ein Service, der erst spät gesehen wurde, spielte alles in einem Bild; eine fremde Mannschaft war ohne Schwenk und auch dann zu hören, wenn das Bild sie nicht zeigt; ein Boxenwunsch machte keinen Ton.
2. **Änderung:** `pit.lua` liest die Marken **aus `service_motion.sample` selbst** (jede Kante eines Kanals; keine Zahl und kein Zeitgeber im Ton), spielt **sechs Klänge** an den Handlungen, die das Bild zeigt (Wrench, Räder ab, Räder abgelegt, Räder an den Naben, Räder sitzen, Wrench), und **keinen** für das, was das Bild nicht zeigt; Nachholen nur bis 0,25 s zurück; jede Mannschaft **nach Sicht** (die nächsten zwei, 90 m / 36 m wie `pit_service.lua`; auch die des zweiten Menschen im Co-op), die fremden nach Entfernung (**die Lautheit von früher**: linear bis 32 m, mal 0,45; Pegel unter 0,02 nicht gespielt) und **mit Schwenk**; der Wunsch des Spielers ist ein `confirm`, die Rücknahme ein `back`, die Satzwahl ein `navigate`. Die neun Varianten der drei Radklänge sind **auf eine Lautheit** gebracht (`−31,3 LU`, die des Wrenchs; vorher 4,3 / 6,2 / 6,4 LU Spreizung).
3. **Gemessen:** ein **vollständiger Spielerstopp in der echten Engine** (Zustandskette, Rennzeit, sechs Klänge je einmal, jeder höchstens ein Bild nach seiner Marke, der Reifenwechsel des Spiels im selben Augenblick wie der Sitz-Klang) und die **Mannschaft eines anderen Fahrers** aus 7 m (sechs Klänge, Pegel `0,6 × (1 − 7/32)²`, Schwenk 0,88); **4367 Prüfungen** in beiden Lua-Spuren (darunter ein **Differenztest gegen die echte `pit_service.lua`**: 600 zufällige Szenen, 7200 Karts, gleiche Entscheidungen), **19 von 19 Gegenproben**, die **Clips der Techniker** gegen die Marken (Werkzeug sichtbar 0,149 bis 0,289 und 0,769 bis 0,893, Hände am schnellsten bei 0,281 und 0,760).
4. **Offen / nicht belegt:** **nicht gehört**; Co-op-Stopp und mehrere gleichzeitige Gegner-Services in der Engine nur **gestellt** gemessen (§5.5); in drei natürlichen Rennen hat keine KI gestoppt (§5.6); `groove_ready` bei der Freigabe (unverändert) ist eine Hörfrage (A-17).
5. **Freigaben:** keine nötig (kein Gameplay-Pfad, kein `game.project`). **Rollback:** §8.

## 2. Ausgangslage (VERIFIED, aus dem Code und aus dem unveränderten `HEAD`)

| | vorher (`pit.lua` von `HEAD`, ausgeführt) | nachher |
|---|---|---|
| Klänge eines vollständigen Stopps (3,4 s) | **3**: `pit_wrench` 0,14, `pit_mount` 0,74, `pit_wrench` 0,76 (Zahlen im Ton) | **6** + der Wunsch: Wrench 0,14, Räder ab 0,28, Räder abgelegt 0,50, Räder an den Naben 0,56, Sitz 0,74, Wrench 0,76 (die Zahlen kommen aus dem Bild) |
| Räder (GM-PIT-05 / 06, seit S4-09 registriert) | stumm | `pit_wheel_off`, `pit_wheel_laydown`, `pit_wheel_fit` an ihren Marken |
| Ein Service, der erst bei 0,8 gesehen wird | **3 Klänge in einem Bild** (beide Schlüssel und die Montage) | 2 (nur was höchstens 0,25 s zurückliegt), 4 als `late` gezählt |
| Fremde Mannschaft bei 20 m | Pegel 0,17 (linear), **kein Schwenk**, auch wenn das Bild sie nicht zeigt | **0,17 (unverändert, linear)**, mit Schwenk, **nur wenn sie im Bild steht**, unter 0,02 stumm |
| Der zweite Mensch im Co-op | immer zu hören | nur, wo seine Mannschaft im Bild steht (in der Engine: 12 m vom ersten Kart 6 Klänge, 179 m keiner) |
| Boxenwunsch des Spielers | kein Ton | `confirm`; Rücknahme `back`; Satzwahl `navigate` |
| Freigabe der Musik beim ersten Bild | ein überflüssiger `duck`-Aufruf (`nil ~= false`) | keiner |
| Lautheit der Radklänge (Spreizung der Varianten) | 4,3 / 6,2 / 6,4 LU | unter 0,6 LU, alle bei −31,3 LU |

## 3. Änderungen

* **`game/core/audio/pit.lua`** (neu geschrieben, die Schnittstelle `M.step(state, session)` bleibt): Marken aus `service_motion.sample`, sechs Aktionen, Sichtbarkeit, Pegel und Schwenk, Spätstart-Schutz, Wunsch/Rücknahme/Satzwahl, Zähler, Entwicklerhaken `on_pit_cue`.
* **`game/core/audio/session.lua`:** `AUDIO_PIT`-Zeile je Klang (nur mit `racing.audio_state=1`) und `AUDIO_PIT_COUNTS` im Fünf-Sekunden-Debug.
* **Assets (Pegel, nicht Schnitt):** `assets/audio/recipes.json` (nur `peak_db` von neun Rezepten), die neun `pit_wheel_*`-Dateien (`.wav`, `.ogg`), `manifest.json`, `vorbis-manifest.json`, `approved-assets.csv`; Werkzeug `tools/audio_pipeline/level_match.py` auf die Radklänge erweitert (Daten `recorded-sources/levels.json`). Schnitt, Blenden und das Hören des Inhabers von 2026-11-23 bleiben.
* **Entwicklungsproben (nie im Spiel):** `game/main/contact_probe.lua` (Modi `pit`, `crew`, `watch`), Haken in `audio_probe.lua` (existierte), Runner `tools/audio_pipeline/pit_stop_run.py`, Hörproben `pit_reference.py`.
* **Tests:** `tests/audio_pit.lua`, `tests/test_audio_pit_events.py`, Fixtures `pit_stop_engine_1_14_1.json`; `test_asset_gate.py` (der Auslöser der Radklänge ist jetzt `pit.lua`), `test_level_match.py` (15 Varianten), `test_gaf_jobs`/`test_sfx_candidates` (unverändert grün).
* **Matrix:** GM-PIT-01 `COVERED`, 03 `DEFERRED` (kein Halt-Ton: erfunden), 05/06 `PARTIAL` (angebunden, ungehört), 08/10/12 `DEFERRED` mit verifizierter Begründung; die GAF-Voreinstellung `sfx-pit` plant GM-PIT-03 nicht mehr.

## 4. Die Zeitleiste der Marken

Siehe Vertrag §2 (Marke, Bruchteil, Sekunden bei 2,0 / 3,4 / 4,0 s, die sichtbare Kante). Die Kanten stehen bei **0,14 / 0,28 / 0,44 / 0,50 / 0,56 / 0,74 / 0,76 / 0,88 (0,89)**; der Clip bestätigt die Werkzeug-Fenster auf 0,008 genau.

## 5. Nachweise

### 5.1 Das Ereignisprotokoll eines vollständigen Stopps (echte Engine)

Defold 1.14.1 (Debug, Radeon 890M), Iron Chorus, Headliner, Seed 731, kein Wetter; `racing.qa_scenario=pitstop` (der Spieler an der Einfahrt der Boxengasse auf abgefahrenen Reifen, der Pilot der Pit-Probe fährt die echte Gasse) und der Wunsch, den die Probe mit **demselben Aufruf** stellt wie die Taste (`pit/manager.lua M.request`); Recorder `racing.audio_state=1`. Fixture `tests/fixtures/pit_stop_engine_1_14_1.json`, Dauer des Service 3,40 s.

| Rennzeit (s) | Ereignis |
|---:|---|
| 0,53 | `PIT_ENTRY` (der Wunsch: **`confirm`** 0,6) |
| 2,47 / 2,48 | `PIT_SPEED_LIMITED` / `PIT_APPROACH` (Platz 1; die Mannschaft erscheint) |
| 10,68 | `PIT_STOPPED` |
| 10,70 | `PIT_SERVICING` (`p.service` 0) |
| **11,183** | **`pit_wrench`** — Marke `tool_on_1`, Service 0,142 |
| **11,667** | **`pit_wheel_off`** — `wheels_off`, 0,284 |
| **12,400** | **`pit_wheel_laydown`** — `old_down`, 0,500 |
| **12,617** | **`pit_wheel_fit`** — `new_at_hub`, 0,564 |
| **13,217** | **`pit_mount`** — `new_seated`, 0,741 |
| 13,22 | `tyres_fitted` (der Reifenwechsel des Spiels: **derselbe Augenblick**) |
| **13,283** | **`pit_wrench`** — `tool_on_2`, 0,760 |
| 14,60 | `PIT_RELEASE` (Ende des Service 14,10 + 0,5 s Prüfung des Chefs; `pit_release`, der Spieler hört `groove_ready`) |
| 16,10 | `PIT_EXIT` |
| 24,75 / 24,87 | `PIT_MERGE` / `RACING` (`pit_stop_done`) |

Jeder Klang kommt **im ersten Bild nach seiner Marke** (höchstens 1/60 s nach dem Augenblick), alle sechs je **einmal**, alle zu 0,75 und nicht geschwenkt; die Zähler: `services=1 cues=6 late=0 unseen=0 far=0 requests=1`. Das Schweigen danach ist der Vertrag: keine Klänge für das Zurücktreten (0,88 → Rennzeit 13,70), das Abnehmen der Werkzeuge, die Ausfahrt.

### 5.2 Die Marker-Zeitleiste im Vergleich mit dem Clip

| Marke | Bruchteil des Services | Clip der Techniker (`pit-technician.glb`, 4,033 s) |
|---|---:|---|
| `tool_on_1` / `tool_off_1` | 0,14 / 0,28 | Werkzeug sichtbar **0,149 bis 0,289** |
| `wheels_off` | 0,28 | Hände am schnellsten bei **0,281** |
| `tool_on_2` / `tool_off_2` | 0,76 / 0,89 | Werkzeug sichtbar **0,769 bis 0,893**; Hände am schnellsten bei **0,760** |
| `old_down`, `new_at_hub`, `new_seated` | 0,50 / 0,56 / 0,74 | Räder und Flag von `service_motion.sample` (Test an den Kanten), nicht im Clip (die Räder sind eigene Objekte) |

### 5.3 Die Mannschaft eines anderen Fahrers (echte Engine)

`racing.qa_scenario=pit_queue` (Kart 3 wird in der letzten Box von einer echten Mannschaft bedient, Dauer 4,0 s), der Spieler 7 m neben dem Platz (`contact_probe.lua`, Modus `crew`): sechs Klänge, je an ihrer Marke (Service 0,142 / 0,283 / 0,500 / 0,562 / 0,742 / 0,762), Pegel **0,35** (`0,45 × (1 − 7/32) = 0,352`, die Lautheit von früher), Schwenk **+0,88**; `unseen=0 far=0`. Im ersten Versuch (Kart 3 bei 31,5 m) spielte der Maßstab zwei Klänge mit Pegel 0,0006: seither unter 0,02 nicht gespielt (`far`).

### 5.4 Tests

| | |
|---|---|
| `tests/audio_pit.lua` | **4367 Prüfungen** (davon 4300 im Differenztest); beide Lua-Spuren (`test_audio_pit_events.py`); Marken = Kanten der sichtbaren Funktion, die sechs Klänge in der Reihenfolge des Bildes bei 2 / 2,7 / 3,4 / 4 s, Spätstart, Ruckler, Wiederholung, gehaltene Freigabe, zweiter Service, ohne `pit`, AI-Crews nach Sicht und Entfernung und Schwenk, die Hörschwelle, Wunsch/Rücknahme/Satzwahl, Musik |
| Gegenproben | **19 von 19 fallen** (Regel des Bildes: 80 m, 30 m, kein Platz; Pegelkurve quadratisch; der zweite Mensch immer zu hören; Spätstart-Schutz weg, Marken ohne „einmal“, Sichtbarkeit weg, zehn statt zwei Services, falscher Klang, Pegel des Spielers, kein Schwenk, Wunsch nur aus `PIT_REQUESTED`, Wunsch der KI, Wrench nicht gedehnt, Musik für die KI, Reste eines alten Services, keine Hörschwelle, Marke verschoben) |
| `tests/test_audio_pit_events.py` | 19 Prüfungen: Clips der Techniker, Regeln von Bild und Ton, Register, der Engine-Stopp, die fremde Mannschaft, **vier Services gleichzeitig**, **der zweite Mensch nah und fern**, Wiring |
| `tests/test_audio_pit.py` | unverändert grün (die Musik-Haken) |
| `./tools/validate --quick` | PASS, 815 Tests |

### 5.5 Gestellte Services in der Engine: vier Mannschaften gleichzeitig, der zweite Mensch nah und fern

Die Services werden **so gestellt, wie das QA-Fixture `pit_queue` einen stellt** (ein Kart in `PIT_SERVICING` in einem Platz; der echte Manager, die echte Mannschaft und der Ton führen ihn aus), mit `game/main/contact_probe.lua` (Modi `crews`, `coop_near`, `coop_far`); gemessen in der echten Engine, 0 Skriptfehler (Fixture `tests/fixtures/pit_stop_engine_1_14_1.json`, Teil `staged`):

| Lauf | Aufbau | Ergebnis |
|---|---|---|
| `crews` | vier Fahrer in vier Plätzen (Dauer 4,0 s), der Spieler 8 m neben dem ersten: Abstände 8,0 / 12,8 / 21,5 / 31,0 m | **die zwei nächsten** (8 und 12,8 m) spielen je 6 Klänge (Pegel 0,34 und 0,27, Schwenk +1,00 und +0,62); **die zwei anderen stumm**, obwohl der dritte (21,5 m, Pegel hätte 0,15 betragen) in Hörweite steht: 12 Marken als `unseen` gezählt (das Bild zeigt nur zwei Mannschaften) |
| `coop_near` | echte Co-op-Sitzung (zwei Menschen, „START RACE“ gedrückt), der **zweite Mensch** im letzten Platz, der erste 12 m entfernt | 6 Klänge zu 0,75, ein `confirm` für den Wunsch des zweiten Menschen |
| `coop_far` | dasselbe, der erste Mensch 179 m entfernt | **kein** Klang (6 Marken `unseen`: die Mannschaft ist dort nicht im Bild), der Wunsch (`confirm`) kommt |

### 5.6 Das Rennen ohne Stopp und das natürliche Rennen

Ein volles Rennen (Iron Chorus, 3 Runden, Headliner, Seed 731, mit Aufnahme): `AUDIO PLAYBACK PASS`, `AUDIO_PIT_COUNTS services=0 …` (keine KI hat gestoppt), kein Skriptfehler.

**Drei natürliche Rennen in der Engine** (nichts gestellt, der Spieler von der KI gefahren, Headliner, Seed 731, `contact_probe.lua` Modus `race`, `RIFF_PIT`-Zeilen gezählt): Iron Chorus trocken (541 s), Razorline Riot trocken (504 s), Razorline Riot unter einer Regenfront (`rain_front`, Fahrbahnnässe 0,85; 504 s): in **keinem** hat ein KI-Fahrer gestoppt (0 `RIFF_PIT`-Zeilen, `services=0`, 0 Skriptfehler). Ein natürlicher KI-Stopp ist in diesen Rennen **selten** (die Stopps des Lua-Feldes aus S4-18/19 entstanden durch Reifenschaden bei Wandkontakten, die die Engine-KI nicht macht); **ein natürlicher Gegner-Stopp ist `NOT MEASURED`**, die gestellten Services (§5.3, §5.5) stehen dafür. Der Fixture hält die drei Läufe (`natural`).

### 5.7 Der A/B der Lautheit
`build/audio-evidence-s420/stop-new-unmatched.wav` spielt die sechs Klänge des echten Stopps mit den Radklängen **auf den alten Pegeln** (alle −12 dBFS Spitze), `stop-new.wav` mit den angeglichenen: derselbe Stopp, der einzige Unterschied ist der Pegel der drei Radklänge (die Spitze des Mixes −5,5 gegen −3,0 dBFS vor der gemeinsamen Anhebung); `stop-old.wav` ist der alte Stopp.

## 6. Vorher/Nachher und Prüfungen

Siehe §2; Hörproben `build/audio-evidence-s420/stop-old.wav` / `stop-new.wav` (der echte Stopp, drei gegen sechs Klänge; ein Modell, Motor und Mischer fehlen; beide Dateien um denselben Betrag angehoben). Prüfungen am Ende des Pakets: `./tools/validate --quick` **PASS (815 Tests, 278 s)**; der Spielerstopp mit dem endgültigen Code noch einmal in der Engine: **dieselben Zeiten, dieselben sechs Klänge** (deterministisch); ein volles Rennen mit dem endgültigen Code `AUDIO PLAYBACK PASS`.

## 7. Risiken und offene Punkte

* **Nicht gehört.** Lage und Pegel der sechs Klänge zusammen (der Sitz-Klang und das Anziehen liegen 0,04 bis 0,08 s auseinander; das Bild zeigt die Werkzeuge erst zwei Hundertstel nach dem Sitz), die neuen Pegel der Radklänge (+0,1 bis +6,5 dB, −1,6 und −2,2 dB bei zwei Ablege-Varianten), die tiefere Kurve fremder Mannschaften (ab 10 m leiser als vorher) sind `NOT TESTED` am Ohr.
* **Co-op:** die Mannschaft des zweiten Menschen entsteht nur nahe dem ersten Kart (`pit_service.lua`); dann ist auch der Ton stumm; ein Co-op-Stopp in der Engine `NOT TESTED`.
* **Mehrere gleichzeitige Gegner-Services:** die Regel „nur die sichtbare Mannschaft“ ist an der Sitzung getestet (vier Services), in der Engine nur mit **einer** fremden Mannschaft gemessen.
* **Die Regel des Bildes steht zweimal** (`pit_service.lua` und `pit.lua`); der Test `PictureRules` hält die Zahlen beider Dateien gleich, eine gemeinsame Funktion wäre sauberer (Anforderung in Vertrag §7).
* **`groove_ready` bei der Freigabe** bleibt (Bestand): ein Belohnungston als Signal „los“. Wenn er stört, ist eine Entscheidung (A-17) nötig.
* **Kein Nachweis über viele natürliche Stopps:** das Rennen der Probe enthielt keinen KI-Stopp; die KI-Stopps der Fixtures sind gestellt.

## 8. Befehle und Rollback

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_pit tests.test_audio_pit_events tests.test_level_match      # beide Lua-Spuren, Clips, Fixtures
./tools/defold build && .cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s420a                       # ein vollständiger Spielerstopp (Zustände, AUDIO_PIT)
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s420c --scenario pit_queue                        # die Mannschaft eines anderen Fahrers aus 7 m
.cache/ui-qa/bin/python tools/audio_pipeline/pit_reference.py                                                                     # Hörproben stop-old / stop-new
.cache/ui-qa/bin/python tools/audio_pipeline/level_match.py check                                                                 # die Lautheit der Variantengruppen (15 Dateien)
```

**Rollback:** `git revert` der S4-20-Commits stellt den alten `pit.lua` (drei Klänge, Zahlen im Ton, lineare Pegel ohne Schwenk) und die alten Pegel der Radklänge her; Spielstände, Strategie und Konfiguration sind nicht betroffen. Nur die Radklänge stumm: `ACTIONS` in `pit.lua` um die drei Einträge kürzen. Nur die Pegel zurück: `peak_db` der neun `pit_wheel_*`-Rezepte auf −12 und `./tools/audio process --only gameplay/pit_wheel_` (mit dem Python des Projekts, `.cache/ui-qa/bin/python tools/audio ...`).
