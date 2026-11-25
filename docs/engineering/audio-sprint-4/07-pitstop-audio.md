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
| Der zweite Mensch im Co-op | immer zu hören | nur, wo seine Mannschaft im Bild steht (in der Engine: 12 m vom ersten Kart 6 Klänge, 179 m keiner). **Überholt durch S4-E5 (§18): seine Mannschaft steht auf seinem Bild, wo auch sein Kart ist; in der Engine 6 Klänge auch 150 m vom ersten Kart** |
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
* **Co-op:** die Mannschaft des zweiten Menschen entstand nur nahe dem ersten Kart (`pit_service.lua`); dann war auch der Ton stumm. **Überholt: A-18 ist mit S4-E5 entschieden (§18).**
* **Mehrere gleichzeitige Gegner-Services:** die Regel „nur die sichtbare Mannschaft“ ist an der Sitzung getestet (vier Services), in der Engine nur mit **einer** fremden Mannschaft gemessen.
* **Die Regel des Bildes steht zweimal** (`pit_service.lua` und `pit.lua`); der Test `PictureRules` hält die Zahlen beider Dateien gleich, eine gemeinsame Funktion wäre sauberer (Anforderung in Vertrag §7).
* **`groove_ready` bei der Freigabe** bleibt (Bestand): ein Belohnungston als Signal „los“. **A-17 ist entschieden: er bleibt (§18.2).**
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

## S4-21 — Boxenstopp: Synchronität, Raum & Mix

Stand: 2026-11-25, Basis `55e1ed1`. Änderungen: `game/core/audio/pit.lua` (Stimmen-Vorrang, Reihenfolge, ehrliche Zähler), `game/core/audio/session.lua` (`AUDIO_PIT` trägt jetzt, ob der Stimmendienst den Klang angenommen hat); Werkzeuge `tools/audio_pipeline/pit_sync.py` (neu), `pit_stop_run.py`, Entwicklungsprobe `game/main/contact_probe.lua` (Modi `stops`, `abort`, der Abtaster `PIT_SYNC`); Tests `tests/audio_pit.lua` (4392 Prüfungen), `tests/test_audio_pit_events.py` (26). **Kein neues Asset, keine Änderung an `game.project`, an der Boxenlogik, der Strategie oder der Dauer.**

### 9. Kurzfassung

1. **Befund:** Die Synchronität selbst war schon richtig (die Marken werden aus der Funktion gelesen, die das Bild bewegt). Was nicht stimmte, war die **Mischung**: der Stimmendienst erlaubt den drei Radklängen **eine** Stimme (`max_voices` 1). Der Engine-Lauf mit vier gleichzeitigen Mannschaften (S4-20, Nachtrag) hatte **12 Klänge gezählt, aber 3 waren vom Dienst abgelehnt** (`same_sound:pit_wheel_off/laydown/fit=1` in `AUDIO_DEBUG`): meine Zähler zählten, was ich **gefragt** hatte, nicht was zu **hören** war. Schlimmer: war eine fremde Mannschaft knapp vorher dran, wurde der Klang **des Spielers** abgelehnt.
2. **Änderung:** der Spieler hat Vorrang (er geht in jedem Bild zuerst und **nimmt** einer fremden Mannschaft die Stimme, wenn sie sie noch hat); fremde Mannschaften gehen nach Entfernung, fragen nicht, wenn die Stimme belegt ist (`masked`, nichts wird gefragt, was abgelehnt würde), und fragen mit niedrigerer Priorität (50 gegen 70); die Zähler trennen **gefragt / gehört / abgelehnt / verdrängt / genommen**.
3. **Gemessen (echte Engine):** **30 Klänge von fünf Services** (ein ganzer Spielerstopp, die Mannschaft eines anderen Fahrers, drei Stopps in Folge): das **Bild erreicht den Bruchteil des Services im selben Bild wie der Klang** (28 von 30) **oder im folgenden** (2 von 30), nie später als einen Bild; die Objekte der Mannschaft weichen von der Funktion der Marken **um weniger als 0,1 mm** ab. **Musik:** −3 dB (nie ausgeblendet), in der Pause gehalten, nach dem Abbruch **1,000**. **Pause** von 2 s mitten im Service: der Service steht bei 0,300 und der Ton wiederholt nichts. **Abbruch** mitten im Service (der `retry` der Schale): kein Boxenzustand, kein Zähler, keine Absenkung, keine Stimme im nächsten Rennen. **Drei Stopps in Folge:** 18 von 18 Klängen gehört, 0 abgelehnt, nach jedem **nichts** übrig. **Dauer:** unverändert, durch einen Differenztest über 1680 Zeilen **mit und ohne Ton gleich**, im Spielerstopp der Engine genau `Dauer + 0,5 s` Prüfung des Chefs.
4. **Offen / nicht belegt:** der **Weg zum Ohr** (die Latenz des Ausgabegeräts und des Mischers) ist `NOT MEASURED`: es gibt keine gemeinsame Uhr zwischen Bild, Protokoll und Aufnahme; **keine Videoaufnahme** (der Recorder des Projekts schafft 5 bis 15 Bilder je Sekunde, zu grob für 1/60 s: die Messung steht stattdessen an den Objekten der Szene); **nicht gehört**; kein natürlicher KI-Stopp (S4-20 §5.6, §16.3); für **Boxeneinfahrt, Motor in der Gasse und Ausfahrt** gibt es **keine freigegebenen Klänge**; die Motorschleifen tragen sie.
5. **Freigaben:** keine nötig. Offen A-17, A-18 (S4-20). **Rollback:** §15.

### 10. Die drei Befunde im Einzelnen (VERIFIED)

| Befund | Beleg | Folge |
|---|---|---|
| Die Zähler logen: `cues` zählte gefragte, nicht gehörte Klänge | S4-20-Nachtrag, vier Mannschaften: 12 gefragt, `AUDIO_DEBUG denied_top=same_sound:pit_wheel_laydown=1,same_sound:pit_wheel_off=1,same_sound:pit_wheel_fit=1`: 3 vom Dienst abgelehnt, 9 gehört | `AUDIO_PIT` und `AUDIO_PIT_COUNTS` tragen jetzt `granted`, `heard`, `refused`, `masked`, `taken` |
| Die drei Radklänge haben **eine** Stimme (`sounds.json` `max_voices` 1; die Stimmen sind **Komponenten** im Spielobjekt, jede weitere brächte neue `.sound`-Komponenten in `game/main/*.collection`: eine Kapazitätsänderung, die ich nicht angefasst habe); die zweite Anfrage wird abgelehnt, **ohne auf die Priorität zu sehen** (`voices.allocate`: `same>=max_voices` kommt vor der Verdrängung) | Quelltext, `voices.lua`; Engine | die Reihenfolge der Anfragen **ist** die Entscheidung |
| Der Spieler konnte abgelehnt werden: eine Mannschaft 0,1 s vorher, ihr Klang (0,10 bis 0,67 s) lief noch | Test mit dem **echten** Stimmendienst: AI-Mannschaft 0,1 s voraus, der Spieler nimmt ihr an drei Radmarken die Stimme | der Spieler **nimmt** die Stimme (`voices.stop` der fremden), nichts von ihm wird abgelehnt |

### 11. Die Regeln der Mischung (`pit.lua`)

* **Reihenfolge in einem Bild:** zuerst die Mannschaft des Spielers, dann die anderen **nach Entfernung** (nicht nach der Nummer des Karts: Test mit dem näheren Kart bei der größeren Nummer).
* **Stimmenzahl je Klang** aus dem Register: `pit_wrench` und `pit_mount` zwei (der Spieler und eine fremde Mannschaft zugleich), die Radklänge eine. Ist die Stimme belegt: der **Spieler nimmt sie** (fremde Mannschaft), eine **fremde Mannschaft wartet** (`masked`, nicht gefragt, nicht abgelehnt).
* **Priorität:** fremde Mannschaft 50 (`M.AI_PRIORITY`), der Spieler der des Klangs (70): ist die Kategorie voll, weichen die fremden zuerst. Das Register hat 70 für beide; ein Test hält die Ungleichheit.
* **Pegel und Schwenk** unverändert (S4-20 §3.2): Spieler 0,75, fremde `0,45 × (1 − d/32)`, Schwenk aus dem Hörer, nur sichtbare Mannschaften.
* **Musik:** `duck` `pit_service` **−3 dB** (`10^(−3/20) = 0,708`, Zeitkonstante 0,12 s) nur für den **Menschen** im Service; **nie ausgeblendet**; ein zweiter Mensch im Co-op wirkt gleich, mit beiden gleichzeitig bleibt es −3 dB (ein Wert, keine Summe).

### 12. Nachweise

**12.1 Synchronität (echte Engine, Bild für Bild).** Der Abtaster `PIT_SYNC` (`contact_probe.lua`, hängt sich hinter `pit_service.step` und liest nach **jedem gezeichneten Bild** eines Services die Objekte der Mannschaft: das alte Rad, das Ersatzrad, den Cursor des Technikers) und `AUDIO_PIT` (das **feste** Schritt, in dem der Klang gespielt wurde) werden in `tools/audio_pipeline/pit_sync.py` Zeile für Zeile verglichen: ein Klang ist **im Takt**, wenn das erste Bild, das den Marker erreicht (`cursor ≥ Marke`), im selben oder im folgenden Bild liegt (Grenze 3 Bilder = 50 ms: **meine** Festlegung, nicht eine Norm).

| Lauf | Services | gezeichnete Bilder (je Service) | Abweichung der Objekte | Klänge | Bilder hinter dem Klang |
|---|---:|---|---:|---:|---|
| ganzer Spielerstopp (3,4 s) | 1 | 331 | < 0,1 mm | 6 | 0, 0, **1**, 0, 0, 0 |
| Mannschaft eines anderen Fahrers (4,0 s, 7 m) | 1 | 436 | < 0,1 mm | 6 | alle 0 |
| drei Stopps in Folge (2,2 / 3,0 / 2,6 s) | 3 | 191 / 250 / 269 | < 0,1 mm | 18 | 0 außer **1** bei `old_down` des ersten Stopps |
| **zusammen** | **5** | **1477** | **< 0,1 mm** | **30** | **28 × 0, 2 × 1, nie später als ein Bild** |

Die Klänge liegen also **nie nach dem Bild** (Grenze −0,5 Bilder), höchstens ein Bild davor; die Objekte der Mannschaft (altes Rad, Ersatzrad) **sind** da, wo `service_motion.sample` sie hinstellt, die Funktion, aus der der Ton seine Marken liest. Die 28 von 30 gleichen Bilder haben einen Grund: der feste Schritt des Tons (`fixed_update`) und die Szene (`update`) laufen im selben Durchgang der Schleife, das Bild wird nach dem Ton gezeichnet, aber mit demselben Bruchteil. Die Aufnahme lief mit 0,69 bis 0,85 festen Schritten je gezeichnetem Bild (die Szene zeichnet etwas öfter, als sie tickt). **Nicht gemessen** (§9.4): was zwischen dem Abspielen im Spiel und dem Ohr liegt.

**Die Marke am Clip selbst:** die Skalierung des Werkzeug-Knochens (`pit-technician.glb`, 4,033 s) steigt von 0,001 auf 1 **zwischen zwei Schlüsseln**; der erste Schlüssel der Rampe liegt bei **0,1405** und **0,7603** des Clips, die Marken `tool_on_1` 0,14 und `tool_on_2` 0,76: der Klang beginnt **mit dem Erscheinen** des Werkzeugs (Abweichung unter 0,002 des Services, 7 ms bei 3,4 s). Test `TechnicianClip.test_the_tool_starts_to_appear_exactly_at_the_markers`.

**12.2 Mehrere Stopps.** Kart 3 wird dreimal hintereinander im selben Platz bedient (2,2 / 3,0 / 2,6 s), der Spieler 8 m daneben; nach jedem Stopp (Engine, `contact_probe.lua` Modus `stops`): `services=1/2/3 cues=6/12/18 heard=6/12/18 refused=0 masked=0 taken=0 late=0`, `pit voices 0`, `ducks=[]`, `duck=1.000`. Im Lua-Test (drei Stopps von zwei Karts, mit Freigabe zwischen den Stopps): 36 von 36 Klängen, 6 Services, die Musik gibt für jeden der drei Spielerstopps nach und kommt wieder (6 Aufrufe), und nach jedem Stopp ist **nichts** von ihm im Zustand (`fired` leer, `t` −1).

**12.3 Pause.** Engine, Modus `abort`: das Kart des Spielers wird in einem Platz bedient (4,0 s); bei Service **0,300** hält die Schale das Rennen an (`shell_control pause` und `audio.session.pause(true)`, so wie der App-Ablauf es tut), 2 s später geht es weiter: der Service **steht bei 0,300**, `cues=2` vorher und nachher (nichts wiederholt), die Musik bleibt **0,708** (nicht ausgeblendet), eine Boxenstimme im Flug wurde mit angehalten (`pit voices 1`) und läuft weiter. Lua: zehn Sekunden eines eingefrorenen Services bei 0,5 fügen **keinen** Klang hinzu, danach laufen die sechs Klänge vollständig zu Ende.

**12.4 Abbruch mitten im Service.** Dasselbe Rennen, bei Service **0,550** der `retry` der Schale (so startet das Pausenmenü neu): 1,5 s im nächsten Rennen: **neue Sitzung**, Kart 1 im Zustand `RACING`, `services=0 cues=0 heard=0` (ein frischer Zustand), `ducks=[]`, `duck=1.000`, `pit voices 0`. Lua: der Abbruch (`audio.detach("race")`, was `session.lua M.stop` tut) lässt **keine** Boxenstimme zurück; der Zustand des nächsten Rennens kennt den Service nicht.

**12.5 Keine Wirkung auf die Dauer.** Differenztest in `tests/audio_pit.lua` (die **echte** Laufzeit, `runtime.new` auf Razorline Riot, zwei Services in Plätzen gestellt, der Spieler und ein Fahrer, 14 s Rennzeit je Lauf): einmal mit dem Ton, der neben der Laufzeit steppt, einmal ohne; **1680 Zeilen** (Bild, Kart, Zustand, Servicebruchteil, Fälligkeit, Position, `fitted`) sind **gleich**, ebenso das Bild der Freigabe (Spieler 222, Fahrer 270 in beiden Läufen). In der Engine: `PIT_SERVICING` 10,70 s → `PIT_RELEASE` 14,60 s = **3,90 s = 3,40 s Dauer + 0,5 s Prüfung des Chefs** (`pitstop.json release_check`); das Ergebnis des Tons: nichts davon verschoben.

**12.6 Motor, Einfahrt, Gasse (Schritt 1 des Auftrags: „freigegebene … Motor-/Boxeneinfahrt-Sounds“).** Freigegeben und angebunden sind die sechs Mannschaftsklänge (S4-09) und die UI-Klänge des Wunsches. Für **Einfahrt, Tempolimit, Halt, Ausfahrt, Motor in der Gasse** gibt es **keinen** freigegebenen Klang und das Bild zeigt dort keine Handlung (Vertrag §4). **Der Motor trägt den Stopp** (Engine, Spielerstopp): `engine_starts=2 engine_lost=0 engine_failed=0` vom Start bis zum Einfädeln, die Schichten folgen dem Tempo (`speed` 0,57 → 0,12 → 0,20 → 0,50), `voice_audit=ok`, `stale_callbacks=0`, `stop_unconfirmed=0`, `denied=0/0/0/0/0`. Wer einen Boxenlimiter-Klang oder einen Druckluftton will, braucht ein **neues Asset** (offen: A-19, optional).

**12.7 Tests.**

| | |
|---|---|
| `tests/audio_pit.lua` | **4392 Prüfungen**, beide Lua-Spuren; neu: Stimmen-Vorrang (zwei fremde Mannschaften am selben Marker: die nähere hat die Stimme, die andere ist `masked`, nichts `refused`; Wrench hat zwei Stimmen: beide gehört; die Priorität der fremden ist 50), der Spieler nimmt die Stimme (3 von 3 Radmarken), der Spieler zuerst im selben Bild, der Dienst, der ablehnt (`refused`), drei Stopps in Folge, eingefrorener Service, Abbruch, Differenztest ohne/mit Ton |
| Gegenproben | **24 von 24 fallen** (die 19 von S4-20 und fünf neue: keine Vorrangregel, der Spieler nimmt nie eine Stimme, keine Reihenfolge nach Entfernung, jede Frage als gehört gezählt, fremde Mannschaft ohne eigene Priorität) |
| `tests/test_audio_pit_events.py` | **26 Prüfungen**: neu die Synchronität an fünf Services (30 Klänge), drei Stopps, Pause/Abbruch, Musik, Dauer, der Beginn des Werkzeugs im Clip |
| `./tools/validate --quick` | PASS, 823 Tests |

### 13. Prüfungen am Ende des Pakets

`./tools/validate --quick` **PASS (823 Tests, 249 s)**; ein volles Rennen mit dem endgültigen Code (Iron Chorus, 3 Runden, Headliner, Seed 731): `AUDIO PLAYBACK PASS`, 0 Skriptfehler (`AUDIO_PIT_COUNTS services=0`: im Rennen hat keine KI gestoppt); die Engine-Läufe des Kapitels 12 wurden mit demselben Quelltext gebaut wie dieser Stand (nach ihnen ist nur noch Dokumentation und Test geändert); Freeze-Nachweise: nur die bekannten Ausnahmen (`game.project` A-13, `game/core/rewind/audio.lua` S4-E4, die erzeugten Dateien von S4-E2).

### 14. Risiken und offene Punkte

* **Der Weg zum Ohr ist nicht gemessen** (`NOT MEASURED`): Bild und Ton sind im Spiel im selben Bild; was der Ausgabepfad (Mischer, Treiber, Gerät) hinzufügt, kann ich ohne gemeinsame Uhr (Aufnahme am Ausgang plus Zeitmarke im Bild) nicht angeben. Ein Video mit Ton wäre die Prüfung; der vorhandene Recorder (`./tools/dev record`) schafft 5 bis 15 Bilder je Sekunde und hat keinen Ton.
* **Nicht gehört** (A-17 bleibt: `groove_ready` bei der Freigabe).
* **Die Radklänge haben eine Stimme.** Der Vorrang löst das Treffen zweier Mannschaften, aber ein **anderer** Klang aus einer fremden Mannschaft **verliert** gegen den Spieler (er wird 0,1 bis 0,67 s abgeschnitten: in der Engine als `taken` gezählt, in den Läufen bisher 0, im Test 3 von 3 bei 0,1 s Vorsprung). Eine zweite Stimme je Radklang wäre sauberer, kostet aber neue Klang-Komponenten in den Sammlungen (Kapazität: nur mit deiner Freigabe und mit `./tools/riff-capacity`).
* **Natürliche KI-Stopps:** weiter nicht in der Engine gemessen (§16.3). Der **Co-op-Stopp mit eigener Fahrt** und der Weg **„zurück ins Menü“ mitten im Service** sind im Nachtrag §16 gemessen.

### 15. Befehle und Rollback

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_pit tests.test_audio_pit_events                                       # beide Lua-Spuren, Clips, Fixtures
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s421/pit                                        # ein ganzer Spielerstopp
.cache/ui-qa/bin/python tools/audio_pipeline/pit_sync.py check build/s421/pit/engine.log --kart 1                            # Bild für Bild: Klang gegen Bild
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s421/stops --scenario none --probe stops       # drei Stopps in Folge
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s421/abort --scenario none --probe abort       # Pause, Fortsetzen, Abbruch
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py run --out build/s421/ab10 --only AB-10 --reps 1                     # die Musik im echten Menschen-Stopp (AUDIO_PIT_NATIVE_PASS)
```

**Rollback:** `git revert` der S4-21-Commits stellt die Reihenfolge nach Kartnummer, die gefragten statt gehörten Zähler und den Wegfall des Vorrangs her; Spielstände, Assets, Boxenlogik und Konfiguration sind nicht betroffen. Nur der Vorrang aus: in `pit.lua` `M.play` auf `audio.play_world` mit den Optionen ohne `priority` und ohne Prüfung der Stimmen kürzen.

### 16. Nachtrag (Auftrag des Inhabers: „kannst du da noch was machen“)

**16.1 Ein Co-op-Stopp mit eigener Fahrt (Engine).** Neuer Modus `coop_drive` der Entwicklungsprobe: ein **echtes Co-op-Rennen** (zwei Menschen, „START RACE“), in dem der **zweite Mensch selbst fährt**: der Pilot des QA-Fixtures (`pit_probe.controls`, derselbe wie beim Spielerstopp) wird über die Tabelle `player_inputs` an den Platz des zweiten Menschen gegeben (die Laufzeit wird dafür in der Probe umhüllt, der erste Mensch steht untätig 10 m neben dem ersten Platz, damit die Mannschaft im Bild ist: A-18); der Wunsch ist der Aufruf der Taste (`M.request`), die Einfahrt, das Anhalten, der Service und das Einfädeln sind die der echten Maschine. Ergebnis: die **ganze Kette** `PIT_REQUESTED → … → RACING` für den zweiten Menschen, **sechs Klänge zu 0,75** (alle gehört, 0 abgelehnt, `unseen=0`), der Wunsch als `confirm`, Bild und Ton **im selben Bild** (alle sechs 0 Bilder, Abweichung der Objekte < 0,1 mm), 0 Skriptfehler. Damit ist der Fall „der zweite Mensch fährt und hört seinen Stopp“ in der Engine belegt, nicht nur der gestellte Service von §5.5.

**16.2 „Zurück ins Menü“ mitten im Service (Engine).** Neuer Modus `menu` und zwei Entwickler-Zeilen im Audio-Code (nur mit `racing.audio_state=1`): `AUDIO_STOP` im Abbau der Audio-Sitzung (`session.lua M.stop`) und `MUSIC_RESET` beim Zurücksetzen des Musikkontexts (`music.lua reset_context`). Das Kart des Spielers wird bedient; bei Service **0,500** bekommt die Schale den Befehl des Pausenmenüs „Hauptmenü“ (`ui_command main_menu`, der Weg, den ein Spieler nimmt): das Rennen wird entladen. Gemessen: **vor dem Befehl** eine Boxenstimme im Flug (`pit voices 1`), die Musik bei **0,708** mit `ducks=[pit_service]`; **beim Abbau** `AUDIO_STOP pit_voices before=1 after=0`; **beim Übernehmen der Menümusik** `MUSIC_RESET ducks_before=[pit_service] duck_before=0.708 ducks_after=[] duck_after=1.000`. Das ist genau der Rest, den ein Abbruch hinterlassen **kann** (die Absenkung wird beim Abbau des Rennens nicht freigegeben: `pit_music_duck` liegt im Zustand der Sitzung, der mit ihr verschwindet): der Neustart des Musikkontexts löscht ihn, und zwar **bevor** die Menümusik klingt. Keine Skriptfehler.

**16.3 Natürliche KI-Stopps: weiter nicht gemessen, jetzt mit mehr Belegen.** Vier natürliche Rennen der Engine ohne einen KI-Stopp (`RIFF_PIT`-Zeilen 0): Iron Chorus trocken (541 s), Razorline Riot trocken (504 s) und unter Regenfront (504 s), Razorline Riot mit `racing.foundation_laps=12` bis 550 s (etwa 6 von 12 Runden; die Engine lief dabei mit 0,42-facher Echtzeit, der Lauf wurde vom Läufer beendet); dazu das QA-Fixture `ai_pitstop` (Kart 2 am Eingang der Gasse in der fünften Runde, „fällige“ Strategie von Seed 731) in meinem Aufbau mit und ohne Autoplay: **kein Stopp** in 75 und in 200 s. Warum die Strategie in diesem Aufbau nicht auslöst, habe ich nicht untersucht (`tools/qa --case ai_pitstop` ist der Weg des Projekts dafür); **ein natürlicher KI-Stopp bleibt `NOT MEASURED`**, die gestellten Services (§5.5) und der selbst gefahrene Co-op-Stopp (§16.1) stehen dafür.

**16.4 Boxeneinfahrt, Motor in der Gasse, Ausfahrt: die Antwort bleibt, und es gibt eine Entscheidung (A-19).** Was ich dafür **nicht** tun kann, ist ein Klang, den es nicht gibt und den das Bild nicht zeigt; ihn zu erfinden widerspräche dem Abnahmekriterium. Was ich getan habe: (a) **belegt**, dass der Motor die Gasse trägt (Engine-Spielerstopp: `engine_starts=2 engine_lost=0 engine_failed=0` vom Start bis zum Einfädeln, `denied=0/0/0/0/0`, Tempo 15 → 0,8 → 0 → 16,2 m/s ohne Neustart einer Schicht; das Bremsen vor dem Platz bis 36 m/s², in der Gasse sichtbar, hört der Motor am Tempo); (b) die Frage **konkret** gestellt: **A-19** in `00-scope-and-safety.md`: ein **Fahrzeug**-Klang für den Boxenlimiter (einrasten bei `PIT_SPEED_LIMITED`, lösen bei `PIT_MERGE`: beide Zustände sind belegt, das Bild zeigt nur das Abbremsen), wenn du ihn willst; er bräuchte ein **neues Asset** (zuerst freie CC0-Pakete, die Erzeugung mit GAF erst nach A-10) und dein Gehör; ohne dein Wort bleibt es still.

| | Engine-Beleg |
|---|---|
| Co-op, zweiter Mensch fährt selbst | `tests/fixtures/pit_stop_engine_1_14_1.json` `coop_drive`; Test `test_the_second_human_drives_itself_through_the_lane_and_hears_its_stop` |
| Hauptmenü mitten im Service | `menu`; Test `test_the_main_menu_in_the_middle_of_a_service_leaves_no_pit_voice_and_no_duck` |
| keine natürlichen KI-Stopps | `natural`; Test `test_the_natural_races_made_no_stop_so_the_natural_case_is_not_measured` |

```bash
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s421c/coopdrive --scenario none --probe coop_drive --timeout 300
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s421d/menu --scenario none --probe menu --timeout 120
.cache/ui-qa/bin/python tools/audio_pipeline/pit_sync.py check build/s421c/coopdrive/engine.log --kart 2
```

### 17. A-19: der Boxenlimiter (Auftrag des Inhabers: „ja mach das bitte“, 2026-11-25)

Gemeint war: zuerst freie CC0-Pakete suchen, dann das, was ohne dein Gehör möglich ist, vorbereiten. **Nichts davon ist im Spiel hörbar.** Es gibt jetzt vier ungehörte Kandidaten und einen Auslöser, der stumm bleibt, bis ein Klang registriert ist.

**17.1 Der Auslöser (`game/core/audio/pit.lua`, `limiter_step`; VERIFIED in der Engine).** Der Limiter ist die Geschwindigkeitsgrenze der Gasse (`pit/manager.lua M.cap`). Das **eigene** Kart eines Menschen (Co-op: beide) rastet ein beim **ersten Schritt in einem Einfahrtszustand** (`PIT_SPEED_LIMITED` oder, wenn dieser Schritt nicht gesehen wurde, der nächste: `PIT_APPROACH`, `PIT_WAITING`) und löst sich beim **ersten Schritt von `PIT_MERGE`** (oder, wenn die Gasse anders verlassen wird, beim Verlassen der begrenzten Zustände). Ein Kart, das zuerst **tief in der Gasse** gesehen wird (`PIT_STOPPED`, `PIT_SERVICING`, `PIT_RELEASE`, `PIT_EXIT`: eine gestellte Probe, ein wiederhergestellter Zustand), ist an die Grenze gebunden, **ohne** sie gerade eingerastet zu haben: kein Einrast-Klang (Zähler `joined`), aber das Lösen am Ende; ein Kart, das zuerst in `PIT_MERGE` gesehen wird, rastet nichts ein und löst nichts; eine zurückgenommene Anfrage vor der Gasse macht keine Kante; der zweite Stopp rastet wieder ein. Gegner machen nichts. **`PIT_SPEED_LIMITED` ist in der Engine nur einen Schritt lang** (2,47 s, `PIT_APPROACH` 0,01 s später); deshalb ist die Kante „der erste begrenzte Zustand“ und nicht der Zustand selbst.

| Engine-Spielerstopp (`pit_stop_run.py run --scenario pitstop`, Defold 1.14.1, Seed 731) | Zeit | Zustand, den das Audio sah |
|---|---|---|
| Einrasten (`on`) | 2,467 s | `PIT_SPEED_LIMITED` (Zeitleiste des Spiels: 2,47 s) |
| Lösen (`off`) | 24,750 s | `PIT_MERGE` (Zeitleiste: 24,75 s; `RACING` folgt bei 24,87 s, also 0,12 s später) |

Beide Kanten sind in der Engine **stumm** (`registered=false`): das Spiel kennt keinen Klang `pit_limiter_on` / `pit_limiter_off`. Zähler (`AUDIO_LIMITER_COUNTS`): `on=0 off=0 silent=2 refused=0 joined=0`. **Der zweite Mensch im Co-op** (Lauf `coop_drive`, er fährt selbst): `on` bei 2,767 s in `PIT_SPEED_LIMITED`, `off` bei 24,517 s in `PIT_MERGE`, ebenfalls stumm (Fixture `coop_drive.limiter`). Sobald S4-09 einen Klang unter diesen Namen registriert, spielt der Auslöser ihn beim Spielerkart mit dem Pegel der eigenen Mannschaft (0,75), ohne Pan, mit dem Kart als Besitzer; ein abgewiesener Aufruf wird als `refused` gezählt. Entwicklerzeilen (nur mit `racing.audio_state=1`): `AUDIO_LIMITER t,kart,event,sound,zustand,registered,granted` und `AUDIO_LIMITER_COUNTS` (`on off silent refused joined`). Die Mannschaftszähler (`AUDIO_PIT_COUNTS`) und die sechs Klänge des Service bleiben unverändert (Test: ein Stopp mit Limiter spielt `on`, die sechs Klänge in der Reihenfolge des Bildes, `off`).

**17.2 Die Kandidaten (CC0, ungehört).** Quellen in `recorded-sources/sources.json` (Lizenz auf der Seite gelesen 2026-11-25, Herkunft mit `provenance_risk` je Quelle), Schnitte nur mit Ausschnitt, Blenden und Pegel (der vorhandene S4-07-Weg), im Kandidatenspeicher außerhalb des Repositorys: `~/dev/github/game-audio-forge/output/riff-racers-s4/listening/pit-limiter-1/`.

| Datei | Quelle | Fenster | Länge | LUFS | Spitze | was die Zahlen sagen |
|---|---|---|---|---|---|---|
| `pit_limiter_on_1.wav` | 369797 t33kno „subaru impreza … launch limiter“ (risk low-medium) | 20,30 s | 1,30 s | −16,0 | −6,5 dBTP | Hochdrehen aus einem leisen Punkt (−31 dB) bis an die Grenze; Anstieg in 70 ms |
| `pit_limiter_on_2.wav` | dieselbe | 21,85 s | 1,20 s | −16,0 | −1,5 dBTP | am Limit, drei Zündungsunterbrechungen (Einbrüche ≥ 6 dB bei 21,95 / 22,27 / 22,66 s), kein Anstieg |
| `pit_limiter_off_1.wav` | dieselbe | 24,40 s | 1,00 s | −16,5 | −1,0 dBTP | die letzten Unterbrechungen (24,48 bis 24,81 s), dann fällt die Drehzahl auf Leerlauf (um 25,0 s) |
| `pit_limiter_off_2.wav` | 651534 overmedium „v8 engine rev“ (risk low) | 3,00 s | 1,20 s | −16,0 | −7,6 dBTP | ein Gasstoß mit Spitze bei 3,4 bis 3,6 s, fällt ab; **ein anderer Motor** (V8, binaural, vom Hochladenden hochpassgefiltert) |

**Was ich nicht sagen kann:** wie sie klingen. Ich habe sie nicht gehört. Die Fenster sind aus Zahlen gewählt (Pegel, Tonhöhenverlauf, Einbrüche der Hüllkurve), nicht nach Gehör; „Limiter“ steht in der Beschreibung der Quelle (369797), nicht in meiner Messung. Die Umrechnung der Zündfrequenz (140 bis 150 Hz) in 4200 bis 4500 U/min nimmt einen Vierzylinder-Viertakter an. Ob ein Auto-Limiter in ein Kart-Spiel passt, ob `on_1` oder `on_2` und ob `off_1` (gleicher Motor) oder `off_2` (anderer Motor) besser zu den Motorschleifen des Spiels passt, entscheidest du. Die Pegelanpassung an die Gruppen (`level_match.py`) steht aus, bis ein Schnitt gewählt ist.

**17.3 Was nach deinem Wort passiert (und nur dann).** (1) dein Hörergebnis je Datei in `recorded_sources.py` festhalten (heute `owner_heard: null`); (2) in `asset_gate.py` je Stück einen Eintrag `MOMENTS` (Klang `pit_limiter_on` / `pit_limiter_off`, Ordner `gameplay`, nicht positional, 1 Stimme, Priorität 70; Zahlen sind mein Vorschlag) und `apply-sfx` (der Schritt überspringt Stücke ohne gehörten Schnitt noch nicht und muss dafür angepasst werden); (3) `./tools/audio process`, Pegelgruppe, Lizenzzeile (L-Nummer; heute stehen die zwei Quellen nur im Register der Kandidaten, nicht in der Lizenzliste, weil nichts davon ausgeliefert wird); (4) Engine-Lauf mit `AUDIO_LIMITER … registered=true granted=true`. **Stand 2026-11-25 (§18.3):** Schritt (2) ist vorbereitet: `MOMENTS` kennt `pit-limiter-on/off` schon, und `apply_sfx` überspringt ein Stück ohne gehörten Schnitt, statt abzustürzen (und schreibt `registry.json` jetzt an Ort und Stelle um, statt die Packs ans Ende zu hängen). Es fehlen nur dein Hörergebnis, die Pegelgruppe und die Lizenzzeile.

**17.4 Nachweise und Befehle.**

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/recorded_sources.py build      # 25 Schnitte, verify PASS (die 21 alten unverändert)
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_pit.lua     # 4254 Prüfungen, Abschnitt 6 der Limiter (der Differenztest hat durch S4-E5 andere Szenen: die Zahl ist nicht mit 4392 vergleichbar)
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/a19/stop --scenario pitstop
```

Der Test `tests/audio_pit.lua` Abschnitt 6 prüft: kein Klang registriert und trotzdem zwei gezählte Kanten; Einrasten auf dem einen Schritt von `PIT_SPEED_LIMITED` und nicht früher (`PIT_ENTRY`); Lösen beim ersten Schritt von `PIT_MERGE`, nicht bei `PIT_EXIT`, nicht noch einmal bei `RACING`; ein zweiter Stopp; eine Abweisung wird gezählt; ein verpasstes `PIT_SPEED_LIMITED`; Verlassen ohne `PIT_MERGE`; zuerst in `PIT_MERGE` gesehen; zurückgenommene Anfrage; Gegner stumm, zweiter Mensch eigen; der Service daneben unverändert. **Gegenprobe:** zwölf gezielte Fehler im Auslöser (zu früh einrasten, bei `PIT_EXIT` lösen, Beitreten mit Klang, Einrasten aus `PIT_MERGE`, Beitreten ohne Bindung, Spielen ohne Registrierung, Gegner, kein Zurücksetzen, falscher Pegel, kein Besitzer, Abweisung nicht gezählt, Lösen nur bei `PIT_MERGE`) werden **12 von 12** erkannt. `test_audio_pit_events.py` bindet die Engine-Kanten an die Zeitleiste (±1 Bild) und prüft die Zeilen im Rekorder; `test_recorded_sources.py` prüft, dass die vier Kandidaten ungehört, nicht freigegeben und nicht im Spiel (`sounds.json` ohne `pit_limiter`) sind und dass das Tor sie nicht nimmt.

**Nicht gemessen / nicht getestet:** wie ein Limiter-Klang neben der Motorschleife des Spiels wirkt (es gibt keinen Klang); die Tonhöhe der Motorschleife beim Einrasten.

**Rollback:** den Commit zurücknehmen (Auslöser, Zähler, Kandidatenregister, Tests, Dokumente). Außerhalb des Repositorys: `listening/pit-limiter-1/` und die Quellordner `freesound-369797`, `freesound-651534` im Kandidatenspeicher löschen; das Spiel ändert sich dadurch nicht.

### 18. A-18, A-17 und die Vorbereitung nach deinem Ja (Auftrag des Inhabers: „überlasse ich dir die entscheidung“, 2026-11-25)

Du hast die drei offenen Punkte (der Schutz im Qualitätstor samt Folgeschritten, A-17, A-18) an mich übergeben. Hier steht, was ich entschieden habe und warum; jede Entscheidung lässt sich mit einem Wort von dir umkehren.

**18.1 A-18: entschieden und umgesetzt. Die Mannschaft des zweiten Menschen steht auf seinem Bild (benannte Ausnahme S4-E5).**

*Der Befund.* `pit_service.lua` zeigte eine Mannschaft nur für die zwei nächsten Services innerhalb 90 m vom **ersten** Kart (`session.karts[session.devcap_target or 1]`). Im Co-op sieht jeder Mensch ein eigenes Bild (`game/main/cameras.lua`: eine Kamera je `session.humans`), also hatte der zweite Mensch bei einem Stopp mehr als 90 m vom ersten Kart weg **keine Mannschaft auf seinem Bild**: Techniker und Chef fehlten, der Ton blieb (richtig) stumm. Das war ein Fehler der Anzeige, nicht der Regeln: Sprint 3 hat dieselbe Lücke für die Umgebung in AP-19 behoben und dafür `game/core/environment/viewers.lua` geschrieben („in co-op split screen the second player's surroundings were judged by the FIRST player's position“).

*Die Änderung (8 Zeilen in `pit_service.lua`; in `pit.lua` die Funktion `M.visible`).* Beide Dateien messen die Nähe jetzt von den Karts, die eine Kamera ansieht (`viewers.list`: Aufnahmeziel, sonst jeder Mensch, sonst Kart 1), nach dem **nächsten** davon (`viewers.d2`). Allein oder mit Aufnahmeziel ist das Verhalten **dasselbe** wie vorher (ein Kart). Das Budget bleibt: höchstens **zwei** Services mit Mannschaft (acht Techniker, acht Ersatzräder). Die Entfernung für den **Pegel** einer fremden Mannschaft und das Panning bleiben die zum Hörer (`session.devcap_target or 1`, das erste Kart); eine Mannschaft auf dem Bild des zweiten Menschen, aber weit vom ersten Kart, ist also „im Bild, zu weit zum Hören“ (`far`), nicht „nicht im Bild“ (`unseen`). Das **eigene** Kart eines Menschen klingt immer mit 0,75 und ohne Pan, wessen Mannschaft es ist. Gameplay, Strategie, Dauer, Boxenregeln, `game/core/pit`: **nicht berührt**.

*Belege.*

| | Vorher (S4-20/21) | Nachher (Engine 1.14.1, echte Co-op-Sitzung, „START RACE“) |
|---|---|---|
| zweiter Mensch im letzten Platz, der erste 12 m entfernt (`coop_near`) | 6 Klänge zu 0,75 | 6 Klänge zu 0,75 (unverändert) |
| zweiter Mensch, der erste **179 m** entfernt (`coop_far`) | **0 Klänge**, 6 Marken `unseen` | **6 Klänge zu 0,75**, `unseen 0`, `far 0` |
| zweiter Mensch fährt selbst (`coop_drive`) | 6 Klänge, Synchronität im Rahmen | 6 Klänge, dazu seine Limiter-Kanten (§17.1) |

* `tests/audio_pit.lua` 4b: `pit_service.lua M.step` **ausgeführt** auf 600 Zufallsszenen, davon die Hälfte Co-op mit zwei Menschen (entrant-Ids wie in der echten Sitzung): die Mannschaft steht genau bei den Services, die `pit.visible` nennt (gleiche Regel in beiden Dateien, ein Beweis, nicht zwei). Dazu fünf Einzelfälle: der zweite Mensch 500 m entfernt hört seinen Service; ein **KI**-Service 500 m vom einzigen Zuschauer nicht (kein Mensch sieht dorthin); mit Aufnahmeziel auf Kart 1 nicht; eine KI-Mannschaft auf dem Bild des zweiten Menschen, aber 405 m vom Hörer: im Bild, nicht zu hören.
* **Gegenprobe:** sechs gezielte Fehler (alte Regel in der Bilddatei, alte Regel in der Tondatei, der **fernste** statt des nächsten Zuschauers, drei statt zwei Services, Reichweite 120 m, Entfernung zum Zuschauer statt zum Hörer) werden **6 von 6** erkannt.
* `test_audio_pit_events.py`: der Quelltext beider Dateien benutzt denselben Helfer; der Test `test_the_second_human_hears_its_service_wherever_its_own_kart_is` prüft beide Läufe (12 m und 179 m) gegen das Fixture.

*Was ich nicht gemessen habe.* Das Bild selbst: ich habe **keine Aufnahme** vom zweiten Bildschirm angesehen, nur gemessen, dass die Mannschaft angelegt wird (`unseen 0` ist die Zählung des Tons nach der Regel des Bildes; der Differenztest bindet beide Regeln aneinander, aber er sieht keine Pixel). Die Leistung (Bildzeit mit zwei Services bei einem zweiten Menschen weit vom ersten): `NOT MEASURED`; das Budget ist dasselbe wie vorher, die Regel pro Frame ist ein Durchlauf über die Menschen statt über ein Kart.

**18.2 A-17: entschieden. `groove_ready` bleibt bei der Freigabe.** Der Ton (0,6) kommt im selben Zustandswechsel wie der Clip `chief_release` (das Schild geht hoch): `pit_release` wird gesendet, wenn `PIT_SERVICING` zu `PIT_RELEASE` wird (`pit/manager.lua:294`), im selben Schritt beginnt der Clip. Ein eigener Klang bräuchte ein neues Asset und dein Gehör; ich habe keine freie Aufnahme, die ich besser begründen könnte als den vorhandenen Ton, und die Regel „nichts erfinden, was das Bild nicht zeigt“ spricht nicht gegen einen Signalton an der Stelle, an der das Signal im Bild steht. Wenn er dich stört, sag es: dann suche ich frei, wie beim Limiter.

**18.3 Das Tor und die Folgeschritte für A-19 (vorbereitet, nichts freigegeben).**

* `asset_gate.py`: `MOMENTS` kennt `pit-limiter-on` und `pit-limiter-off` (Klang `pit_limiter_on/off`, Ordner `gameplay`, nicht positional, 1 Stimme, Priorität 70, Abklingzeit 0,5 s; **die Zahlen sind mein Vorschlag**). `apply_sfx` nimmt nur Stücke mit gehörtem Schnitt (`heard`): ein Stück ohne Hörergebnis bekommt **keinen** Eintrag in `sounds.json` (vorher wäre `sound_entry` bei `variants[0]` abgestürzt), und `registry.json` wird an Ort und Stelle umgeschrieben (**ein gefundener Fehler**: das Tor hängte die `audio-fs-*`-Packs ans Ende und verschob dadurch `audio-kerb-62652` bei jedem Lauf, ohne dass sich etwas geändert hätte; ein zweiter Lauf ändert jetzt keine Datei). Test `test_the_gate_is_idempotent_and_skips_a_moment_nobody_has_heard`.
* Der Auslöser bekam die Regel „tief in der Gasse beigetreten“ (§17.1), weil die gestellten Co-op-Läufe zeigten, dass ein Kart, das in `PIT_SERVICING` auftaucht, sonst einen Einrast-Klang hätte, ohne gerade eingefahren zu sein.
* **Bewusst nicht getan:** die Pegelgruppe (`level_match.py`), die Lizenzzeile (L-Nummer) und der Engine-Lauf mit registriertem Klang. Sie setzen einen **gewählten** Schnitt voraus, und gewählt wird nach dem Anhören.

**18.4 Nachweise und Befehle.**

```bash
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_pit.lua
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s422/pit --scenario pitstop
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s422/far  --scenario none --probe coop_far  --timeout 300
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s422/near --scenario none --probe coop_near --timeout 300
.cache/ui-qa/bin/python tools/audio_pipeline/pit_stop_run.py run --out build/s422/drive --scenario none --probe coop_drive --timeout 300
```

**Rollback:** den Commit zurücknehmen (`pit_service.lua` und `pit.lua M.visible` gehen gemeinsam zurück; der Differenztest hält sie ohnehin gleich). Das Tor: `asset_gate.py` zurücksetzen.
