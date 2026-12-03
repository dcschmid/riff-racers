# Sprint 5 — Offene Punkte, Risiken, Freigaben (`11-open-issues.md`)

Stand: 2026-12-01, nach S5-04. Jede Zeile hat eine Fundstelle im Repository oder im Sprint-5-Paket. Nichts wurde bereinigt; wo ein Konflikt liegt, steht ein `BLOCKED`- oder `OPEN`-Vermerk statt einer Änderung. Statuswörter: `OPEN` (Entscheidung des Inhabers), `BLOCKED` (Voraussetzung fehlt), `NOT TESTED`, `NOT MEASURED`.

Übergabeformat nach `00_START_HIER/04_Handover_und_Sprintgrenzen.md`: Issue-ID, Paket, System, Beleg, erwartet/tatsächlich, Zuständigkeit, Status.

## 1. Konflikte mit den Sprint-5-Regeln

| ID | Befund | Beleg | Erwartet / tatsächlich | Zuständig | Status |
|---|---|---|---|---|---|
| O-01 | **Streckenname.** Das Paket nennt „Into the Cathedral“. Im Repository heißt die Strecke `cathedral_of_ash`, Anzeigename **Cathedral Circuit**; „Into the Cathedral“ ist nur ihr Musiktitel. | `game/content/tracks.json` (Eintrag `cathedral_of_ash`), Projektnotiz UI-Paket 06 | Die Testmatrix `S5-MX-03xx` muss auf `cathedral_of_ash` zeigen. Keine Umbenennung. | S5-04 und S5-20..26 verwenden die Repository-ID | **GEKLÄRT** 2026-12-01: der Inhaber bestätigt, dass es dieselbe Strecke ist |
| O-02 | **Pack-Pace-Kopplung (Rubberband-ähnlich) in der geschützten KI.** `ai/pace.lua` lässt einen Fahrer weit hinter dem Vordermann näher ans Limit fahren (Eigenschaften Richtung „fehlerfrei“, weniger Fehler) und den Führenden bis zu 12 % Gas wegnehmen; Stärke = `rubber_band`, ausgeliefert `1.0` in **allen** fünf Stufen, `pace_lift` `1.0` bzw. `0.5` bei `legendary_set`. Die Sprint-5-Regel verbietet „Rubberband-/Speed-Boni“. | `game/core/ai/pace.lua` Zeilen 1–4, 36–52, 87–88; `game/content/foundation/difficulties.json`; `docs/ai-difficulty.md` Abschnitt Pace, `docs/difficulty.md` Zeile 6, `docs/ai-pressure.md` Abschnitt 7; seit 2026-10-20 | Laut Doku wird kein Kart schneller als ein fehlerfreier Fahrer desselben Karts und nichts an ein Kart geschrieben; ob das für die Sprint-5-Regel genügt, ist **nicht entschieden**. P1-Bereich: keine Änderung in Sprint 5 ohne belegten Defekt und Freigabe. | Messung in S5-27 bis S5-30 (`pace_lab.lua`, `race_pace_report.lua` vorhanden) | **ENTSCHIEDEN** 2026-12-01 (Inhaber delegiert, siehe Abschnitt 1a) |
| O-03 | **Sprint-Nummern.** Im Repository ist `docs/engineering/sprint-6/` der Entwickler-Werkzeugsprint (`./tools/dev`, gemergt in `406a0d0`). Das Sprint-5-Paket nennt „Sprint 6 = Track Engineering“, „7 = Rivalitäten/Reaktionen“, „8 = Pitstop-Overhaul“, „9 = Riff Rewind“. | `docs/engineering/sprint-6/README.md`; `00_START_HIER/02_Verbindliche_Regeln…md` | Doppelte Bedeutung der Zahl 6. Übergaben in diesem Ordner schreiben Name und Nummer („Sprint 6 Track Engineering“). | alle Übergaben | **ENTSCHIEDEN** 2026-12-01 (Abschnitt 1a) |
| O-04 | **Strecken-Sollzahl.** Das Paket plant je Strecke zwei riskante Abkürzungen und zwei Sprünge. `track.json` führt `shortcuts`/`ramps`: Iron Chorus 2/2, Razorline Riot **1**/3, Cathedral Circuit 2/**5**, Thunderforge **3**/3, Frostfire Run **3**/3 (Rampen enthalten `normal`- und `risk`-Varianten). Das ist nur die Rohzahl der Datenzeilen. | `game/worlds/metal/**/track.json` | Ob die Spielobjekte der Zahl entsprechen, ist nicht geprüft. Nichts wird neu angelegt (Track-Geometrie gehört Sprint 6 Track Engineering). | S5-20 bis S5-26 prüfen im Spiel | **ENTSCHIEDEN** 2026-12-01 (Abschnitt 1a); Spielprüfung `NOT TESTED` |

## 1a. Entscheidungen vom 2026-12-01 (der Inhaber hat O-02 bis O-04 an mich delegiert)

**O-02 Pack-Pace (`rubber_band`): unverändert lassen, offen messen und benennen.**
- Begründung: Die Kopplung ist seit 2026-10-20 ausgeliefert, liegt im P1-Schutzbereich und es gibt keinen belegten Defekt. Sie schreibt nichts an ein Kart, macht kein Kart schneller als einen fehlerfreien Fahrer desselben Karts und teleportiert nicht (`ai/pace.lua` Kopfkommentar, `docs/ai-pressure.md` Abschnitt 7). Die Sprint-5-Regel („keine Rubberband-/Speed-Boni“) verbietet, **neue** Boni einzubauen; sie verlangt nicht, ein geschütztes, geprüftes System abzubauen.
- Auslegung für alle Pakete: Sprint 5 fügt nichts hinzu, was ein Kart über sein Limit hebt, und ändert `pace.lua`, `rubber_band` und `pace_lift` nicht. Das Gas-Wegnehmen des Führenden (bis 12 %) ist ein Eingriff in den Rennverlauf und wird in den Balance-Berichten **offen als „vorhandene Pack-Pace-Kopplung“ ausgewiesen**, nicht verschwiegen.
- Messauftrag für S5-27 bis S5-30: je Strecke und Stufe mehrere Seeds mit der Kopplung wie ausgeliefert; ergänzend, soweit `tests/pace_lab.lua` es zulässt (Schalter `cap:`/`set:`), ein Vergleichslauf mit Stärke 0 nur als Messung, nie als Änderung der Daten. Ergebnisse als Zahlen mit Seeds. Zeigt die Messung einen Defekt (z. B. der Führende wird spürbar künstlich eingeholt), geht er als Freigabeantrag an den Inhaber, nicht als stiller Fix.

**O-03 Sprint-Nummern: Name vor Nummer.**
- In allen Sprint-5-Dokumenten und Übergaben stehen die Sprints mit Namen: „Track Engineering (Sprint 6 laut Sprint-5-Paket)“, „Character Reactions & Rivalries (Sprint 7)“, „Tactical Pitstop (Sprint 8)“, „Riff Rewind (Sprint 9)“. Die bestehenden Repository-Ordner (`docs/engineering/sprint-6/` = Entwicklerwerkzeuge) werden nicht umbenannt. „Sprint 6“ allein steht nie in einer Übergabe.

**O-04 Strecken-Sollzahl: nur prüfen, nichts anlegen.**
- Die Rohzahlen aus `track.json` sind kein Defekt. S5-20 bis S5-26 prüfen im Spiel, welche Abkürzungen und Sprünge je Strecke tatsächlich fahrbar sind, und berichten die Ist-Zahl. Weicht sie von „zwei und zwei“ ab (Razorline Riot: 1 Abkürzung laut Daten; Cathedral Circuit: 5 Rampen laut Daten), geht das als Übergabe an Track Engineering. Sprint 5 legt keine Abkürzung, keinen Sprung und keine Geometrie neu an.

## 2. Freigaben und Entscheidungen

| ID | Frage | Empfehlung | Status |
|---|---|---|---|
| O-05 | **Branch für die Sprint-5-Änderungen.** Der Inhaber hat `0.2.0-alpha.1` (liegt auf `main` = `4a6bfc69`) eigens für dieses Arbeitspaket angelegt; das ist der Arbeitsbranch von Sprint 5. Kein weiterer Branch, kein Worktree. Die Dokumente dieses Pakets sind **nicht committet** (Commit erst auf Wort des Inhabers). | Keine Aktion. | **GEKLÄRT** 2026-12-01 |
| O-06 | **`game.project`:** Anzeige `1280×720`, `fullscreen = 1`; `[model] max_count = 400`, `[factory] max_count = 256`. Die Sprint-5-Auflösungen 1280×800 und 1280×720 lassen sich mit `--config=display.*` zur Laufzeit setzen. | Keine Änderung nötig; jede Änderung nur mit ausdrücklicher Freigabe. Der Kapazitätsprüfer läuft in `./tools/defold build` (T-01 ohne Fehler). | Kein Antrag |
| O-07 | Zuordnung der 25 Matrixzeilen (Strecke × Stufe × 3/5/7/9/11 Runden): Rundenzahlen stimmen mit `difficulties.json` überein, die Strecken-ID `cathedral_of_ash` ist durch O-01 geklärt. | Matrix als gültig behandeln. | **GEKLÄRT** (durch O-01) |

## 3. Risiken für die folgenden Pakete

| ID | Risiko | Beleg | Folge für |
|---|---|---|---|
| R-01 | **Telemetrie existiert schon** (`game/core/race/telemetry.lua`, opt-in, 239 Zeilen). Ein neues Telemetriesystem wäre ein Verstoß gegen „kein zweites System“. | Datei, `tests/` | S5-03 erweitert diese Datei oder liest sie nur |
| R-02 | **Rewind-Daten** (`game/core/rewind/*`) und KI-Ereignisse (`game/core/reactions/detect.lua`) lesen dieselben Bus-Ereignisse wie die Wertung. Eine Umbenennung eines Ereignisses bricht mehrere Verbraucher. | Abschnitt 4 in `01-baseline.md` | S5-02 (Ereignisvertrag), S5-31..33 |
| R-03 | **Wandzeit der Validierung.** `./tools/validate --quick` brauchte 265 s (Projektnotiz: 39 s). Der volle Lauf ist länger; Smoke-Läufe brauchen eine entsperrte Anzeige (gesperrter Bildschirm = 1 fps im verschachtelten Xwayland). | T-02; Projektnotiz „Screen lock throttles nested Xwayland“ | Zeitplanung ab S5-04; vor Messläufen Sperre prüfen |
| R-04 | **NVIDIA-Treiber-Hänger** (05:51-Neustart am 2026-11-22) mit Radeon-only-Vulkan-Lader als Maßnahme; Messungen laufen auf der Radeon 890M, nicht auf der RTX 5070. | Projektnotiz Sprint 3 | S5-04, S5-35: Grafikkarte im Protokoll nennen |
| R-05 | **Messreferenz.** Das Paket nennt Radeon 890M/64 GB RAM. Hier sichtbar: Radeon 890M, 46 GiB RAM. Keine Messung wurde gemacht. | `lscpu`, `free`, `lspci` | S5-04: `NOT MEASURED` bis zum Lauf; abweichende RAM-Größe angeben |
| R-06 | **Voller Schutzlauf fehlt.** Nur fünf der Schutztests liefen einzeln (T-03..T-07); `ai_race`, `ai_calibration`, `competitive_ai`, `weather_ai` u. a. sind `NOT TESTED` und laufen erst im vollen Gate. | `01-baseline.md` Abschnitt 7 | vor jedem Abschluss: voller `./tools/validate` auf Wunsch des Inhabers (Regel: nur einmal am Ende) |
| R-07 | **Gemeinsame Dateien.** `game/core/{audio,environment,feedback,rewind}` und `game/ui` gehören laufenden oder abgeschlossenen Sprints. Eine Änderung dort braucht Abstimmung. | `01-baseline.md` Abschnitt 2 | alle Pakete |

## 4. Fehlende Voraussetzungen

| ID | Was fehlt | Status |
|---|---|---|
| B-01 | Der **Originalauftrag** `99_QUELLE` liegt im Paketordner, wurde aber für S5-01 nicht gebraucht; die Abnahmekriterien des gesamten Sprints 5 sind in den Paketdateien verteilt, es gibt keine eigene Kriterienliste (anders als bei Sprint 4). | `NOT TESTED`; erst bei S5-37 relevant |
| B-02 | Menschlicher Eingabelauf und Controller: keine Eingabegeräte-Läufe in diesem Paket. | `NOT TESTED` |
| B-03 | Fahrzeug-/Fahrer-/Reifen-/Wetter-Läufe: kein Rennen gestartet. | `NOT TESTED` |

## 4a. Ungelöste Schnittstellen aus S5-02 (Belege in `02-driving-feel.md` Abschnitt 6)

Keiner dieser Punkte ist ein belegter Defekt; es sind uneindeutige oder fehlende Verträge. Keine Änderung in Sprint 5 ohne Auftrag.

| ID | Schnittstelle | Folge / Zuständigkeit | Status |
|---|---|---|---|
| I-01 | Drei Namensräume (Bus, Rewind-Arten, Reaktions-Cues) mit gleichen Wörtern | Alle Pakete nennen Raum und Datei; dauerhafte Klärung bei Sprint 7 und Riff Rewind (9) | `OPEN` (Regel gilt ab jetzt) |
| I-02 | `jump` = Hüpfen (ohne `ramp_id`) und Rampenabsprung | S5-09 (Landung) prüft beide; Entscheidung über Trennung gehört zu Track Engineering (6) | `NOT TESTED` |
| I-03 | `significant_collision`: drei Sendestellen, zwei Nutzlastformen (Kart, Wand) | Empfänger prüfen `kind`; nur beobachten | `NOT TESTED` |
| I-04 | Kein zentrales Nutzlast-Schema; Verträge verteilt (Audio, VFX, Rivalität, Pit-Strategie) | `02-driving-feel.md` ist die Gesamtkarte; ein Schema wäre eine Architekturänderung, nicht Sprint 5 | `OPEN` |
| I-05 | Neun Musik-Trigger-Ereignisse (`*_approach`, `*_start`) ohne Abonnent gefunden | Prüfung, ob Audio sie anders erreicht: Sprint 4 (Audio) | `NOT VERIFIED` |
| I-06 | Rennstart/Runde/Ziel nur als Zustand, nicht als Ereignis | Lesen statt senden (S5-31..33); neues Ereignis wäre Sprint-9-Thema | Empfehlung |
| I-07 | Boxenzustände ohne Ereignisse; alle Leser lesen `p.state` | Tactical Pitstop (8): jeden neuen Zustand mit allen Lesern abstimmen | `OPEN` für Sprint 8 |
| I-08 | `events.emit` ohne `pcall`; alle Abonnenten teilen eine Tabelle | Neue Abonnenten defensiv und lesend; Review-Punkt für S5-03 | Regel |
| I-09 | `weather_change`, `tyres_fitted` u. a. ohne oder mit wenig Test | S5-11..19 prüfen den Wetterwechsel selbst | `NOT TESTED` |
| I-10 | `strategy_races` braucht mehr als 400 s | Lauf mit größerem Limit im vollen Gate oder in S5-14..19 | `NOT TESTED` |

## 4b. Offene Punkte aus S5-03 (Belege in `07-telemetry.md`)

| ID | Punkt | Folge | Status |
|---|---|---|---|
| O-08 | **Freigabe für eine rein additive Erweiterung von `game/main/devcap.lua`** (nur mit `racing.cap_log=1` aktiv): `LOGGED` um `pit_release`, `pit_stop_done`, `tyres_fitted`, `tyre_damage`, `weather_change`, `drift_charge`; `CAPINFO` um das Wetter; `CAP` um Lenkeingang, Gas, Bremse und `has_tyres` (G-01, G-02, G-05, G-06). Kein KI-, Gameplay- oder `game.project`-Eingriff, aber eine Änderung an Spielcode, den die Release-Engine mitführt (ausgeschaltet). | Ohne Freigabe bleiben Lenkwert und Boxen-/Reifenereignisse im Strom `NOT MEASURED` beziehungsweise `DERIVED`; S5-05 (Fahrverhalten) und S5-14..19 (Boxen) arbeiten damit weiter | **TEILWEISE ERLEDIGT (S5-05, Freigabe des Inhabers):** `CAP` hat jetzt `throttle` und `brake` (Spalten 19 und 20, angehängt); offen bleiben Lenkwert, `has_tyres`, Boxen-/Reifenereignisse, Wetter | `PARTIAL` |
| O-09 | `lap-probe` hat keinen Sitzungs-Seed; `racing.race_seed` wirkt dort nicht (G-04). Läufe mit dem Fixture brauchen `--seed` als Angabe oder die Foundation-Probe | dokumentiert, kein Eingriff | Regel |
| O-10 | Im Foundation-Lauf (Seed 731, 1 Runde, Iron Chorus, Headliner) beendet **Fahrer 4** die erste Runde in beiden Läufen nicht (Platz 12, keine Zielzeit). Nicht untersucht; kann ein Rennverlauf sein (KI-Schutzbereich), kein Befund gegen ein Paket | S5-27..30 beobachten (mehrere Seeds) | `NOT TESTED` |
| O-11 | Läufe in der Engine nur unter Xvfb (CPU-Rasterung), Auflösung 320×180 bis 640×360; **1280×800 und 1280×720** mit der echten GPU stehen aus | S5-04 (Baseline) und S5-35 (Leistung) | `NOT TESTED` |
| O-12 | Boxenstopp mit Service in der echten Engine ist nicht abgedeckt: `lap-probe pit:010` fährt die Lane ohne Zustandsmaschine, `pit-probe` prüft die Geometrie | S5-14..19 | `NOT TESTED` |

## 4c. Offene Punkte aus S5-04 (Belege in `09-performance.md` und `01-baseline.md` §9)

| ID | Punkt | Folge | Status |
|---|---|---|---|
| O-13 | **Die Leistungs-Baseline entstand nicht auf einem vollständig ruhigen Rechner.** Reihe 1: voller Swap, `llama-server` (≈ 3,4 Kerne, 9 bis 12 GiB). **Reihe 2 (auf Ihr Wort, `llama-server`-Worker beendet):** Swap weiterhin voll, Desktop lief weiter; 1280×800 65,4 fps (Reihe 1: 73,0), 1280×720 72,5 (72,7), Regen 51,1 / 58,2 (66,7 / 66,1). Der Fremdprozess war damit **nicht** die erkennbare Bremse; Ursache der Abweichung nicht bestimmt. Beide Reihen zusammen sind der Vergleichsstand (`09-performance.md` §5.2). **Reihe 3 (Energieprofil `performance`, eigener Messpunkt, danach `power-saver` wiederhergestellt):** 1280×800 135,3 fps, 1280×720 140,6, Regen 800 132,9 (Regen 720 in Reihe 4 nachgeholt: 118,6); **Reihe 4 (`balanced`):** 110,2 / 111,7 fps im Rennen, Regen 103,2 / 105,4, CPU nur 58 bis 62 °C; rund das 1,9-Fache, die CPU-Obergrenze von 2,0 GHz bestimmt die Bildrate unter `low-power`. **Reihe 5 (Swap aus, vom Inhaber):** `low-power` 72,7 / 77,4 fps ungestört, `performance` 135,5 / 122,3; ein Swap-Einfluss ist nicht belegt. Rest: 46 statt 64 GiB RAM bleibt Gerätezustand | Nur noch auf Ihr Wort: Reihe mit anderem Energieprofil (eigener Messpunkt, nicht Ersatz) oder nach Neustart mit leerem Swap | `DONE` (Reihen 1 bis 5 erledigt: drei Energieprofile und Swap aus gemessen; Reihe 5 `low-power` ist ungestört; Rest nur Gerätezustand 46 statt 64 GiB RAM) |
| O-14 | Messregel: Messläufe **nie mit `nice`** starten (Eigenstörung, 49,2 statt 73 fps) und mit absolutem Skriptpfad (sonst zählt sich das Werkzeug als Fremdlauf) | steht in `09-performance.md` §4 und §5.1 | Regel |
| O-15 | **Kein Boxenstopp mit Service in der Engine gemessen**, keine enge Kurve, kein Drift mit Bahn und keine Regenfahrt in der Engine; nur analytisch (Regler) und als Ereignisse (12-Fahrer-Lauf) | S5-05 (Fahrgefühl), S5-09 (Landung), S5-14 bis S5-19 (Boxen), S5-11/12 (Wetter) füllen die Engine-Szenen | `NOT TESTED` |
| O-16 | Lange Rennphase und Last eines Boxenstopps mit zwölf Fahrern: `NOT MEASURED` | S5-36 und S5-35 | `NOT MEASURED` |
| O-17 | Beobachtungen der Strategie-Läufe ohne Wertung: kein Besuch in Warm-Up und unbeständigem Opening Act (`dry_warmup`, `changeable`); in `frost` bis zu **10 Karts gleichzeitig in der Lane bei 9 Buchten**; in `legendary` ein Besuch, den die Warteschlange aufgab (`1 unserved`) | Hinweise für S5-14..19, Track Engineering (6, Lane-Kapazität) und Tactical Pitstop (8); kein Eingriff | Beobachtung |
| O-18 | Alle zwölf Karts haben dieselben Handlingwerte (alle 1,0 in `racers.json`); die Kartwahl ändert das Fahrverhalten nicht (so wie in `docs/ai-difficulty.md` beschrieben) | Prüfpakete müssen Karts nicht unterscheiden; ein späterer Kartunterschied bräche die Baseline | Beobachtung |
| O-19 | Antwort auf O-04 (Datenseite): **16 Rampen** in den fünf Strecken (2 / 3 / 5 / 3 / 3), Abkürzungen laut Daten 2 / 1 / 2 / 3 / 3 | Fahrbarkeit im Spiel prüfen S5-20..26 | teilweise beantwortet |

## 4d. Offene Punkte aus S5-05 (Belege in `02-driving-feel.md` §9)

| ID | Punkt | Folge | Status |
|---|---|---|---|
| O-20 | **Bremse wirkte doppelt über der eigenen Obergrenze** (`controller.lua`, `if forward > maximum`) | **Behoben auf Wunsch des Inhabers (2026-12-02), mit vorab festgelegten Abbruchkriterien:** das Abklingen ist eine Verzögerung von höchstens `braking_force` und addiert sich nicht mehr auf die Bremse. Abgefahrene Reifen bremsen aus 25 m/s jetzt länger (13,5 m) als neue (11,1 m), vorher kürzer als halb abgefahrene (11,6 m). A/B: 20 gepaarte KI-Rennen Rundenzeit −0,2 % und alle Kennzahlen unter 2 Standardfehlern, 70 Strategie-Läufe Regeln gehalten, 13 Schutztests, `validate --quick`, Smokes PASS (`02-driving-feel.md` §11). Überholungen −18 % (|z| 1,6) nicht belegt, nicht auszuschließen. Rücknahme: eine Zeile | `DONE` |
| O-21 | Bremse überwiegt Gas und schiebt nach dem Stopp rückwärts (beide Pedale aus dem Stand: −7 m/s) | **Geändert auf Wunsch des Inhabers:** mit beiden Pedalen hält die Bremse (kein Rückwärtsfahren), die Bremse allein reversiert weiter; ohne Wirkung auf KI-Rennen (die KI setzt nie beide Pedale) | `DONE` |
| O-22 | Reifenverschleiß verlängert den Bremsweg nicht, ein frischer Satz bremst nicht besser | **Geändert auf Wunsch des Inhabers:** `kart.tyre_brake` aus `pitstop.json` `tyres.fresh_brake` 0,06 und `tyres.pace_brake` 0,5: neuer Satz +6 % Bremskraft (Bremsweg −6 %), bis Zustand 0,7 abklingend, abgefahren bis −17 % (Bremsweg +21 % aus 20 m/s). Beide Werte 0 = alter Zustand. Bremsweg-Messung über B-1 verfälscht (O-20) | `DONE` |
| O-23 | Harte Kante an der Höchstgeschwindigkeit (13,3 → 7,0 → 0 m/s² in zwei Schritten) | **Geändert auf Wunsch des Inhabers:** `tuning.lua` `top_speed_taper` 1,2 m/s (0 = alte Kante); Rundenzeit der KI +0,5 % (0,35 s) | `DONE` |
| O-24 | **Nicht in der Engine mit dem Spieler gefahren:** Gamepad-Vollgas, Bremsen in der Kurve, Landung und Wandkontakt, Regenrennen | `NOT TESTED`; Gas und Bremse stehen jetzt in der Telemetrie (O-08 teilweise), der Lenkwert nicht | `NOT TESTED` |
| O-25 | Zwei Sprint-4-Audio-Tests wurden durch die Änderungen rot (`tests/audio_slide.lua`, `tests/audio_air.lua`: knappe Zählwerte einer einzelnen abgetasteten KI-Rennspur) | **Behoben auf Anweisung des Inhabers** („entscheide du“): die Einzelspur-Schwellen sind minimal robust gemacht (Drift auf mindestens drei von fünf Strecken, Sprünge und Landungen als Summe beider Strecken, ein gehörter Rivalenton auf einer der beiden, Stopp-Pegel der echten Runden 0,015); die Prüfabsicht ist gleich; beide Tests bestehen auf dem neuen und dem alten Stand. `./tools/validate --quick` grün. Das volle Gate lief nicht (`NOT TESTED`) | `DONE` (volles Gate `NOT TESTED`) |
| O-26 | Strategie-Rennen verschieben sich unter dem Endstand von S5-05 (Boxenbesuche gesamt 50 → 40, Schadensereignisse 117 → 116, ein Seed je Szenario) | **Geprüft (2026-12-02):** zehn Seeds × sieben Szenarien × zwei Stände (`12ac83b6` gegen Arbeitsbaum, 140 Läufe, `baseline/S5-06-strategy-multiseed.txt`). Alle Regeln halten (alle 140 Läufe Exit 0). Boxenbesuche gesamt je Seed 44,7 → 43,3 (−1,4 ± 1,5, −3 % ± 3 %, 3 Seeds mehr, 7 weniger): **nicht belegt**; Schadensereignisse 109,8 → 109,1 (−0,7 ± 4,4). Einzelne Szenarien schwanken in beide Richtungen (encore +1,9 ± 0,7 Besuche, 9 von 10 Seeds mehr; frost −1,3 ± 0,6; damage −1,1 ± 0,5; headliner, legendary im Rauschen); die Ursache ist nicht zugeordnet. Der Rückgang 50 → 40 bei Seed 731 war überwiegend Zufall. Keine Korrektur nötig | `DONE` |

## 4e. Offene Punkte aus S5-06 (Belege in `02-driving-feel.md` §10)

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-27 | **Pad lenkte unterhalb des Totbereichs nicht und sprang an seiner Kante** (`input_preferences.lua`: Totbereich 0,2 nicht auf den Restweg umgerechnet; Stickwert 0,21 → Lenkwert 0,21 LINEAR, 0,335 QUICK; 7 bis 37 % der Streckenlänge brauchen einen Lenkwert zwischen 0,01 und 0,2) | **Geändert auf Wunsch des Inhabers:** `x = sign × (|x|-dz)/(1-dz)` wie bei Gas und Bremse; 0,21 → 0,012, Vollausschlag 1,0. Kostenpunkt: LINEAR lenkt bei 0,5 jetzt 0,375 statt 0,5, QUICK bei 0,5 mit 0,503 (fast der alte Wert). `02-driving-feel.md` 10.7. Echte Pad-Hardware `NOT TESTED` (O-29) | `DONE` |
| O-28 | Tastatur und D-Pad lenken digital (Vollausschlag im ersten Lesen) | nicht geändert (eine Rampe wäre eine neue Verzögerung); bei Bedarf eigener Auftrag mit Spieltest | `OPEN` (keine Aktion) |
| O-29 | Photon-Latenz (Gerät bis Bild), echte Sticks, Pad-Hardware; Engine-Szenen mit dem Spieler und festen Stickprofilen, Pit-Eingang mit gehaltenem Stick in der Engine | `NOT MEASURED` / `NOT TESTED`; die neue CAP-Spalte `steer` erlaubt später die Kennlinie im Rennen | `NOT TESTED` |

## 4f. Offene Punkte aus S5-07 (Belege in `02-driving-feel.md` §12)

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-30 | **Der Straßenzustand ändert sich am Rand eines 45-m-Abschnitts in einer Stufe** (`lines.lua` `section`, längs nicht gemischt): Haftungsstufe bis 0,117 am Dach von Cathedral of Ash, bis 0,296 an den Eisflecken von Frostfire Run, 0 auf den offenen Strecken. Der Fahrzustand bleibt stetig (Querbewegung höchstens 2,5 m/s² je Sekunde), die Stufen sind gewollte Gefahrenstellen | **Entscheidung des Inhabers (2026-12-02): vorerst belassen.** Offen bleibt nur der Sichtvergleich in der Engine (O-32): fallen die sichtbare Kante (Eisfleck, Dacheingang) und die Haftungskante zusammen (Abschnittsraster, bis etwa 22 m Versatz möglich; Frostfire Run bei 361 m)? Bei einem Versatz die Stufe auf die sichtbare Kante ausrichten, nicht weicher machen; eine kurze Rampe von etwa 5 m wäre die kleine Alternative | `DONE` (belassen; Sichtvergleich in O-32) |
| O-31 | Abseits der Straße fällt die Obergrenze sofort auf 0,62 und das Kart wird mit der Bremskraft (26 m/s²) heruntergeführt: von 24 auf 15,5 m/s in 0,4 s | gewollte Strafe, stetig, nicht geändert; ein weicheres Auslaufen wäre ein eigener Auftrag mit Spieltest | `OPEN` (keine Aktion) |
| O-32 | Native Engine-Fahrten im Regen und Schnee und der Sichtvergleich der Abschnittsränder | **Erledigt (2026-12-02):** 8 native Wetterrennen (zwölf KI) ohne Rücksetzung und ohne Fehler; die Eisflecken von Frostfire Run waren weder gezeichnet noch angesagt → die HUD-Straßenzeile sagt jetzt `ICE` (gleiches Raster wie die Haftung, `02-driving-feel.md` §12.6, Engine-Bild `baseline/S5-07-ice-hud-sheet.jpg`). Die gebaute Dachkante von Cathedral of Ash gegen die Haftungskante (bis etwa 22 m) ist nicht in der Engine vermessen | `DONE` (Dachkante `NOT MEASURED`) |
| O-33 | Volles Gate lief rot: `iron_chorus_pit` hing an einem Zehntelmeter (Boxenlinien-Bot 7,0 m Abwurfgrenze) und war auch vor S5-05 für drei von sechs Paces rot | **Behoben im Test** (und den zwei gleichen Tests der anderen Strecken); `./tools/validate` PASS, 584 s | `DONE` |

## 4g. Offene Punkte aus S5-08 (Belege in `02-driving-feel.md` §13)

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-34 | **Ein Drift lädt auch bei mittigem Stick weiter** (Tipp 0,1 s, Stick mittig, Taste 3,2 s: Boost der Stufe 3 von einem Drift, der nie gelenkt hat) | Nicht geändert: die KI fährt 28,4 % ihrer Drift-Schritte auf Razorline Riot (4,4 % auf Iron Chorus) mit Stick unter der Schwelle; jede Bedingung der Ladung an Stick oder Winkel verschiebt die Boosts der KI und die geschützten Rennen. Entscheidung des Inhabers: belassen (empfohlen) oder die Ladung an den Winkel binden (A/B mit mehreren Seeds und vollem Schutzlauf, Abbruchkriterien wie bei O-20) | `DONE` (Entscheidung des Inhabers 2026-12-02: belassen) |
| O-35 | **Die Ausleitung richtet den Pfad in wenigen Schritten aus** (12,5° → 6,5° im ersten Schritt, unter 2° nach 3 bis 6 Schritten, bis 133 m/s²; stetig in Lage und Geschwindigkeit) | Gewollter Snap-out (`drift_exit_grip` 19, 0,22 s); nicht geändert. Ein weicherer Wert wäre eine Tuning-Änderung für alle Fahrer samt KI (A/B mit mehreren Seeds). Entscheidung des Inhabers: belassen (empfohlen) oder weicher | `DONE` (Entscheidung des Inhabers 2026-12-02: belassen) |
| O-36 | Kein `drift_end` auf dem Bus; ein Drift, der abseits oder in der Luft endet, verliert seine Ladung ohne Ereignis | Verbraucher leiten das Ende aus `kart.drifting` ab (Audio, Entwicklerwerkzeuge); kein Duplikat gemessen; nicht geändert | `DONE` (keine Aktion) |
| O-37 | Engine-Fahrten mit dem Spieler im Drift (echtes Pad, Regen, verschlissene Reifen), Reifenqualm und Drift-Ton in der Engine bei Wetter | `NOT TESTED` (analytische Messung, Engine-Smoke trocken mit Tastatur) | `NOT TESTED` |

## 4h. Offene Punkte aus S5-09 (Belege in `02-driving-feel.md` §14)

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-38 | **Die Wand hält ein streifendes Kart fest** (jeder Kontaktschritt multipliziert die Geschwindigkeit längs der Wand mit 0,9, solange die Nase in die Wand zeigt: Streifen 10° bei 25 m/s, Stick mittig: dauerhaft 2,5 m/s; 0,25 s Gegenlenken befreien das Kart) | Nicht geändert: die Wandkontakte der KI (0 bis 8 je Rennen) würden sich ändern. Entscheidung des Inhabers: belassen (empfohlen) oder die Längsgeschwindigkeit nicht mehr dämpfen (nur die Annäherung entfernen; A/B mit mehreren Seeds und Schutzlauf) | `DONE` (Entscheidung des Inhabers 2026-12-02: belassen) |
| O-39 | **Die Kartkontakt-Auflösung rechnet mit der eigenen statt der relativen Geschwindigkeit** (das auffahrende Kart verliert sein ganzes Tempo, 25 → 0, auch bei 1 m/s Annäherung; das vordere nichts). In KI-Feldern selten (6 % und 0 % sanfte Kontakte), für einen Menschen im Windschatten spürbar | Liegt im Schutzbereich (Zweikampf, Verkehr, Rivalität) und ist in diesem Paket ausdrücklich ausgeschlossen. Entscheidung des Inhabers mit Freigabe: belassen oder Impulsaustausch nach relativer Annäherung (A/B über 10 Seeds mit Abbruchkriterien wie bei O-20, voller Schutzlauf) | `DONE` (Entscheidung des Inhabers 2026-12-02: belassen) |
| O-41 | **Boost-Versuch von außen `wallout_438` (Iron Chorus) flackert in `collision_probe.py --abuse --boost`** (36 m/s, 60°, Gas): `max_s` −0,00 oder +0,01 m an der Mittelebene der Barriere, der Wächter setzt das Kart nach 1 s zurück, der Richter wertet das als Hineinkommen; 4 von 6 Läufen FAIL auf dem Stand von Sprint 5, 3 von 6 auf `12ac83b6` | Kein Befund von Sprint 5 (alt wie neu), im Gate nicht enthalten; nicht geändert (Barrierendicke gehört zu Sprint 6, der Richter wurde nicht aufgeweicht). Vorschlag für Sprint 6: dickere Barrierenstücke an der Stelle oder 0,05 m Toleranz bei einer Wächter-Recovery | `OPEN` (an Sprint 6 übergeben) |
| O-40 | Recovery „Boden unter der Straße 4 m für 1,2 s“ (Brücke, Deck) und Kontakte und Landungen im Engine-Rennen mit dem Spieler und echtem Pad | `NOT TESTED` | `NOT TESTED` |

## 4i. Offene Punkte aus S5-10 (Belege in `02-driving-feel.md` §15)

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-42 | **Keine Landekompression; das Modell wird in der Landung in einem Schritt um bis zu 0,76 m auf die Fahrhöhe gesetzt** (`ground_snap` 0,65 fängt das Kart bis 0,93 m über dem Boden; die Kamera glättet, das Modell nicht) | Auf Wunsch des Inhabers umgesetzt (2026-12-02): kosmetische Landefederung im Modell (`view.lua`, `bootstrap.script`, 60 % des Fangens, höchstens 0,45 m, gedämpfte Feder, aus bei REDUCED MOTION); `02-driving-feel.md` §15.5. | `DONE` |
| O-43 | **REDUCED MOTION erreicht die Rennkamera nicht** (laut Einstellungstext nur Menüs, Ergebnisse, Renn-HUD); es gibt keinen Regler für den seitlichen Nachlauf (3,8 bis 4,8 m in harten Kurven) und den Drift-Versatz (0,49 m); SPEED CAMERA deckt nur das Sichtfeld ab | Auf Wunsch des Inhabers umgesetzt (2026-12-02): REDUCED MOTION lässt eine FULL-Geschwindigkeitskamera als LOW laufen (`chase.lua`, Schematext angepasst); `02-driving-feel.md` §15.5. | `DONE` |
| O-44 | Bild der Neigung und des Modellsprungs, Kamera mit echtem Pad und Ton der Landung/Drift in der Engine mit Wetter | `NOT TESTED` (analytisch mit Platzhaltern; Ereignisströme und `audio-smoke` in der Engine belegt) | `NOT TESTED` |

## 4j. Offene Punkte aus S5-11 (Belege in `03-tire-and-pitstop-strategy.md`)

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-45 | **Das Strategiemodell der KI rechnet mit einer älteren Reifenkurve:** `lap_time × 0,92 × L²` (`pace_quadratic`) sagt bei Zustand 0,60 / 0,45 / 0,30 / 0,15 0,2 / 1,5 / 3,8 / 9,1 s je Runde voraus, gemessen sind 1,15 / 3,4 / 6,7 / 12,7 s (Iron Chorus), 1,3- bis 5-fach; der Verschleiß je Runde ist 0,148 statt der dokumentierten 0,079. Gilt auch auf `12ac83b6`: vor Sprint 5 entstanden (die frische Runde ist 73,5 statt 86,4 s, die KI driftet und bremst anders) | Nicht geändert (Schutzbereich KI, Sprint 8, Reifenparameter nicht wegen eines Laufs). Wer die Kurve oder das Modell anfasst, eicht beides zusammen und prüft mit mehreren Seeds (`strategy_ab.py`). Entscheidung des Inhabers: belassen (empfohlen bis Sprint 8) oder das Modell auf die Messwerte nachführen (`docs/pit-strategy.md` mitziehen) | `DONE` (Entscheidung des Inhabers 2026-12-02: belassen bis Sprint 8) |
| O-46 | **Plateau der Pace unter Zustand 0,15** (`pace_loss_cap` 0,34 = Verlust bei 0,15): ein abgefahrener Satz ist so langsam wie einer bei 0,15; die Haftung sinkt weiter (Schräglauf 19,9° → 24,4°). Es gibt keinen Pace-Anreiz, zwischen 0,15 und 0 zu wechseln | Gewollt (Deckel: „ein Fahrer, der nie stoppt, ist langsam, nie gestrandet“), nicht geändert, im Test festgenagelt | `DONE` (keine Aktion) |
| O-47 | `docs/pit-strategy.md` nennt 0,079 Verschleiß je Runde und die ältere Pace-Tabelle | Doku-Abweichung (Abschnitt 5 der neuen Datei); die alte Datei wurde nicht umgeschrieben (Sprint 8 überarbeitet sie) | `OPEN` (an Sprint 8) |
| O-48 | Verschleiß und Pace mit einem Menschen, in der Engine und auf der GPU; die Strecken Cathedral of Ash und Thunderforge im Stint | `NOT TESTED` (solo fahrende KI im Ersatz-Prüfstand auf Iron Chorus, Razorline Riot, Machine Reign, Frostfire Run) | `NOT TESTED` |

## 4k. Offene Punkte aus S5-12 (Belege in `03-tire-and-pitstop-strategy.md` §8)

Behoben in diesem Paket: D-1 (Schleichschaden verschluckte echte Treffer) und D-2 (Wand auf einer Abkürzung kostete nur den Fehlschlag), siehe §8.3. Die Regeln, die bleiben und die der Inhaber kennen soll:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-49 | **Eine Lücke von 1,5 s je Satz zählt eine Berührung als einen Vorfall:** ein Landen nach einem Wandtreffer (oder ein zweiter Wandtreffer, auch ein stärkerer) innerhalb der Lücke kostet nichts mehr; nur eine gravierendere *Art* (FAILED SHORTCUT < Kart, Landung, Hindernis < WALL HIT) legt die Differenz nach | Gewollt (ein Vorfall, ein Schaden, keine Summe), nicht geändert; die Rangfolge steht im Test | `DONE` (keine Aktion) |
| O-50 | Reihenfolge `wall_contact` (Abkürzung scheitert) vor `significant_collision` (Wand): **in der Engine belegt** (`./tools/defold collision-probe`, 263 Wandtrials, Defold 1.14.1: in keinem Trial kommt `significant_collision` vor `wall_contact`; ein Wandtreffer mit 17,2 m/s kostet 0,335 mit Ursache WALL HIT, wie die Formel). Nicht in der Engine gefahren: ein Wandtreffer mit einer *aktiven* Abkürzung (der Fehlschlag hängt synchron an `wall_contact` und kommt dadurch zwangsläufig davor; beide Reihenfolgen sind im Prüfstand geprüft) | `baseline/S5-12-engine-wall-order.txt`; die Probe `game/main/collision_probe.lua` schreibt dafür eine Zeile `COLLISION_DAMAGE` (nur Probe) | `DONE` |
| O-51 | Auf einer Abkürzung kostet eine Wand von 6 bis 11 m/s 0,1 (FAILED SHORTCUT), dieselbe Wand daneben nichts (die Wandwirkung beginnt bei 11 m/s) | So gestaltet (die Abkürzung ist ein Risiko), nicht geändert; Entscheidung des Inhabers falls gewünscht | `OPEN` (nur Hinweis) |
| O-52 | LuaJIT-Lauf der geänderten Tests: `tyre_damage` (53), `tyre_model` (1473) und `pitstop` (174) bestehen auf LuaJIT 2.1 (`run_luajit.py` mit `lupa` im Scratch-venv). Der Wegfall von Lua 5.4 durch das Systemupdate war eine Umgebungsfrage, kein Spielfehler: `tools/validation/lua.py` nutzt jetzt Lua 5.5 (siehe `packages/S5-12.md`) | `DONE` |

## 4l. Offene Punkte aus S5-13 (Belege in `03-tire-and-pitstop-strategy.md` §9)

Behoben in diesem Paket: W-1 (zwei Schwellen für „nass“ im HUD und im Bandwort, §9.5). Alles Übrige war bereits erfüllt; was bleibt:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-53 | **Gischt und die Trockenprüfung des Reifenqualms lasen die globale Straße, der Grip die lokale Linie:** 60 s nach Regenende steht die globale Straße bei 0,33, die Ideallinie bei 0,01 (Grip 0,999) | Auf Auftrag des Inhabers vom Agenten entschieden und behoben: `weather_spray.lua` und `racers/tyres.dry(session,kart)` lesen `k.road_local` (ohne lokale Straße die globale); Straßen-Shader und Farbe der Gischtwolke bleiben global (ein Wert fürs Bild). Gate in `tests/weather_gpu.lua` und `tests/racers_tyres.lua`. Bildvergleich in der Engine: `NOT TESTED` | `DONE` |
| O-54 | Die Spuren der nassen Art begannen bei 0,22 Nässe, das Bandwort `DAMP` bei 0,25 | Beide Schwellen in `render/weather_marks.lua` auf 0,25 | `DONE` |
| O-55 | Mit `weather_change` hören nur `app/devtools_events.lua` und das Banner; Rewind, Audio und HUD reagieren auf ihre eigenen Zahlen, nicht auf das Ereignis (kein zweiter Weg, gewollt) | Hinweis zu I-09 (das Ereignis ist jetzt durch `tests/wet_line.lua` gezählt: ein Ereignis je Keyframe) | `DONE` |
| O-56 | Schnee, Tauwetter und Eisflecken (`snow_*`-Szenarien auf Frostfire Run) wurden nicht neu vermessen (S5-07 hat Grip und Eis geprüft); auch Wetter mit Dach (Abschnitte unter Dach) und das Wetter in der Engine mit echter GPU und einem Menschen: `NOT TESTED` | | `NOT TESTED` |

## 4m. Offene Punkte aus S5-14 (Belege in `03-tire-and-pitstop-strategy.md` §10)

S5-14 hat keinen Spielcode geändert: die fünf Profile (3 / 5 / 7 / 9 / 11 Runden, zwölf Fahrer), das Fehlen jeder Stoppflicht, die bedarfsgetriebenen Stopps und die Sonderfälle waren bereits erfüllt. Was bleibt:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-57 | `pitstop.json` `strategy.two_stop_laps` (16) wird nirgends im Spiel gelesen, nur vom Validator auf 6..20 geprüft; aus ihm folgt kein Zwei-Stopp-Zwang. Auch `pit_lane_time` (14,0) liest nur der Validator | Toter Wert; nicht entfernt, weil `pitstop.json`/`.lua` die Quelle des Prüfers und anderer Pakete sind. Entscheidung für Sprint 8 (Tactical Pitstop Overhaul): entfernen oder anschließen | `OPEN` (an Sprint 8) |
| O-58 | Der alte feste Stintplan `ai/pit.lua` `think` (stoppt zur geplanten Runde auch mit gutem Satz) lebt weiter als Rückfall für Sitzungen ohne Stoppprotokoll (numerische Eichkonfigurationen, Vertragstests). In der Produktion ruft ihn nichts auf (0 Aufrufe in 23 Feldrennen, Gate `tests/race_length.lua` Abschnitt 4) | Nicht geändert; das Gate fällt, sobald eine Sitzung mit Stoppprotokoll ihn aufruft | `DONE` (abgesichert) |
| O-59 | Machine Reign, Encore, Saat 732: 11 von 12 Fahrern stoppen innerhalb der Runden 3 bis 5 (7 `UNDERCUT`, 4 `DAMAGE`, Satz beim Stopp 0,00 bis 0,48). Jeder Stopp hat einen benannten Grund, aber der Unterschneiden-Ablauf (einer stoppt, der Hintermann zieht nach) bündelt die Stopps stark | Beobachtung, kein Befund gegen die Abnahme (kein Zwang, nachvollziehbarer Grund); die Eichung der Strategie gehört in Sprint 8 (siehe O-45), die Verteilung der Stopps auf der Strecke in S5-27 | `OPEN` (Beobachtung, an Sprint 8) |
| O-60 | Der Stopp in der Engine mit Service und der Weg über die Taste eines Menschen (selbst einbiegen, dritte Runde, nahe der Ziellinie) sind nicht gemessen; die Probe bildet die Handanfrage über das Anfrage-Flag der KI nach. Frostfire Run (Schnee) ist nicht in der Matrix | Siehe O-12/O-15 | `NOT TESTED` |

## 4n. Offene Punkte aus S5-15 (Belege in `03-tire-and-pitstop-strategy.md` §11)

S5-15 hat die Zustandsmaschine der Gasse mit zwölf Fahrern auf den fünf echten Gassen und mit Störfällen gemessen: kein Hängen, kein doppelter Service, kein doppelt gehaltenes Bay. Ein echter Fehler (der Eintrag eines von der Gasse verlorenen Besuchs blieb offen) ist behoben (S5-15-1, drei Zeilen in `manager.lua`). Was bleibt:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-61 | Nach dem Merge folgt die KI der Route der Gasse noch 2,6 bis 9,0 s und fährt 4 bis 8 s lang mit 0,55 bis 0,9 des Feldtempos | Die Routen der KI sind geschützt (Auftrag S5-15: keine Änderung der allgemeinen KI-Routenalgorithmen); an Sprint 6 (Gassen- und Streckeninfrastruktur) übergeben | `OPEN` |
| O-62 | Verliert die Gasse einen Fahrer im `SERVICING`, läuft der Service auf seiner Uhr weiter und wechselt den Satz, auch wenn das Kart nicht mehr am Bay steht | Nicht geändert: selten (Wiederherstellung während des Service), begrenzt auf `hold_time` 6 s, kein Hängen; die Entscheidung (Satz erst bei Anwesenheit?) ist eine Spielregel | `OPEN` (Inhaber) |
| O-63 | Bei einem bedienten, aber verlorenen Besuch zählt die KI den Stopp nicht (`ai.pit_lap/pit_done` nur beim Merge) | Nicht geändert: die KI hat einen frischen Satz und bittet nicht; `strategy.lua` liest `pit_lap` nur für den Mindestabstand von zwei Runden | `OPEN` (gering) |
| O-64 | Der menschliche Handstopp in der Engine (Bullet-Kart, Taste, Gamepad, `./tools/defold pit-probe`) und der Stopp mit Service in der echten Engine sind in diesem Paket nicht gemessen (Engine-`pit-probe` Iron Chorus und Smoke laufen PASS, sie fahren die Gasse, nicht die Maschine mit Service) | Siehe O-12/O-15/O-60 | `NOT TESTED` |
| O-65 | Anfahrt in den Spitzen 15 bis 25 s (6-Bay-Gassen: `approach_timeout` erreicht), obwohl der Weg 3 bis 17 s braucht; Wartezeit hinter Vordermännern auf dem Bay-Pfad nicht weiter zerlegt, Kontakte zwischen Karts im Bay-Pfad der Engine nicht gemessen | An Sprint 6 (Gassenkonflikte) übergeben | `OPEN` |

## 4o. Offene Punkte aus S5-16 (Belege in `03-tire-and-pitstop-strategy.md` §12)

S5-16 hat keinen Spielcode geändert: Servicebeginn, Materialwechsel, Timerende und Freigabe sind eine Kette der Maschine, die Crew und der Ton lesen sie; Wechsel und Wear-Reset geschehen einmal; die Rennzeit bleibt unberührt. Was bleibt:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-66 | Der Moment des Satzes (`0,74` des Service) steht als Zahl in `manager.lua` und in `service_motion.lua` (`fitted=t>=.74`); verbunden nur durch das Gate `tests/pit_service.lua` | Nicht geändert (zwei Zeilen, jede Änderung an einer Stelle macht das Gate rot); eine gemeinsame Konstante wäre ein Umbau zweier Module von Sprint 4 und 5 | `OPEN` (gering) |
| O-67 | Das Bild der Crew am Bay in der Engine ist nicht belegt: `./tools/defold pit-shots` (PASS, 9 von 9 Zuständen) nimmt die Bilder `05-service` und `06-release` mit Verzug unter Xvfb auf, das Kart fährt dort noch mit 83 km/h | Nicht nachgeprüft (Sprint 4 hat Bild und Ton mit eigenen Probes gesichert); ein Bild genau im Service bräuchte eine Aufnahme, die an den Tick des Zustands gebunden ist | `NOT VERIFIED` |
| O-62 | siehe §4n: der Service läuft auf seiner Uhr weiter, wenn die Gasse den Fahrer verlor | unverändert | `OPEN` (Inhaber) |
| O-64 | Handstopp eines Menschen und Gamepad in der Engine | unverändert; `pit-shots` zeigt einen Stopp mit Service in der Engine, aber über die Autoplay-Eingabe | `NOT TESTED` |

## 4p. Offene Punkte aus S5-17 (Belege in `03-tire-and-pitstop-strategy.md` §13)

S5-17 hat vier Fehler an der Grenze zwischen Berater, Gasse und HUD behoben (S5-17-1 bis -4) und den Berater in seiner Regel nicht verändert. Was bleibt:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-68 | Der Aufruf des Fahrers für den Satz (`pick_compound` → `strategy.compound`, geglaubtes Wetter) wechselt von Sekunde zu Sekunde: 3 bis 17 Mal in 260 s Rennen, 25 von 36 Rennen (PA3). Er ist die Entscheidung der KI, die der Mensch in der Gasse nur als Rückfall bekommt | Nicht geändert (geschützte KI-Rechnung); für den Menschen gemildert: der Standard wird einmal je Besuch gerechnet. Eine Beruhigung im Aufruf selbst gehört in die Überarbeitung des taktischen Boxenmodells | `OPEN` (an Sprint 8) |
| O-69 | Der Berater sagt nichts über den **Wettertrend**: er liest nur die Straße jetzt. „Regen kommt in zwei Runden“ steht in keiner Meldung | Nicht gebaut: eine vorausschauende Meldung wäre eine neue Regel (Sprint 8, taktisches Boxenmodell); die Vorrennen-Tafel zeigt die Prognose | `OPEN` (an Sprint 8) |
| O-70 | Das Bild der Meldung in der Engine und eine Prüfung ohne Farbe (Simulation) sind nicht gelaufen; geprüft ist der Text, den das HUD-Modell liefert (`tests/hud_tactics.lua`). Ein Gamepad-Lauf der Vorrennwahl in der Engine fehlt | Nicht nachgeprüft; die Vorschau-Szenarien des HUD (`assist_rain`, `assist_damage`) sind vorhanden | `NOT TESTED` (Sprint 2) |
| O-71 | **Spielregel:** der Standard der Gasse folgt der Straßenmeldung (wer „RAIN TYRES RECOMMENDED“ liest, bekommt als NEXT SET RAIN), vorher dem geglaubten Wetter des Fahrers. Der Mensch kann ihn mit der Taste ändern | **Entschieden am 2026-12-03 (der Inhaber hat an mich delegiert): beibehalten.** Begründung: Meldung und Gasse widersprechen sich nicht mehr (vorher 16,6 % der gemessenen Zeit); der alte Standard sprang bis 17 Mal in 260 s (O-68); keine Pflichtregel, Zeit oder KI berührt; Rücknahme eine Zeile in `manager.default_pick` (`return pick_compound(session,id,kart)`). Sprint 8 (O-69, Wettertrend) darf den Standard neu mit der Prognose verbinden | `DECIDED` |
| O-62, O-64 | siehe §4n und §4o | unverändert | `OPEN` / `NOT TESTED` |

## 4q. Offene Punkte aus S5-18 (Belege in `03-tire-and-pitstop-strategy.md` §14)

S5-18 hat die veraltete Gassenzeit der Strategie (S5-18-1) und das fehlende Entscheidungsprotokoll (S5-18-2) behoben; die allgemeine KI blieb unberührt. Was bleibt:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-72 | Der **Overcut-Zweig** von `strategy.evaluate` (Rivale vor dem Fahrer in der Gasse) wird nie erreicht: `rejoin.neighbours` gibt nur Fahrer auf der Straße zurück. Dieselbe Wirkung steckt schon in `rejoin.gaps` (die Restschuld des Fahrers in der Gasse; gemessen: Vorteil des Stopps −2,0 s bei einem Rivalen in der Bucht, Gate Abschnitt 4). Dazu: `overcut_out_lap`, `undercut_window`, `undercut_min_gain`, `rejoin_min_gain` in `pitstop.json` werden nicht gelesen | Nicht belebt (der Zweig würde die Zeit doppelt zählen) und nicht entfernt (tote Zeile, kein Fehler im Rennen). Empfehlung: in Sprint 8 beim taktischen Boxenmodell den Zweig und die vier Daten entfernen oder mit eigener Messung beleben; `docs/pit-strategy.md` sagt jetzt, wie der Overcut wirkt | **Entschieden am 2026-12-03 (Lead Entwickler, Auftrag des Inhabers):** nicht belebt, nicht entfernt; Aufräumen in Sprint 8 beim taktischen Boxenmodell (der Zweig doppelt zählen würde die Zeit, tot zu lassen kostet nichts) | `ENTSCHIEDEN` (Sprint 8 räumt auf) |
| O-73 | **Spielregel:** die Gassenzeit der Strategie ist 14 bis 15 s statt 24 bis 30 s. Folge in ganzen Rennen: Stoppvorhersage genauer (Fehler ≥ 3 Plätze 25 → 19 von 178 Stopps), Zielzeit im Mittel 0,8 s besser, aber **mehr verschleißbedingte Stopps in kurzen Rennen** (7 Runden: 8 → 18 `TYRES`, 5 Runden: 0 → 2); lange Rennen und die Streuung der Stopprunden unverändert | **Empfehlung: beibehalten** (die alten Werte waren geschätzt und nachweislich 10 bis 15 s zu hoch). Rücknahme: sechs Zahlen in `pitstop.json` (`pit_loss_default` 24, `pit_loss` 24 / 29 / 30 / 28 / 28) und `pitstop.lua` neu erzeugen; die angepassten Schranken in `tests/race_length.lua` (Abschnitt „fünf Runden“), `tests/strategy.lua` (Abschnitt 8) und `tests/hud_tactics.lua` (P5-6) gehen dann mit zurück | **Entschieden am 2026-12-03 (Lead Entwickler, Auftrag des Inhabers): beibehalten.** Gründe: die alten Werte waren geschätzt und 10 bis 15 s zu hoch, die Vorhersage der Plätze wurde genauer, die Zielzeit nicht schlechter (−0,8 s), die Streuung der Stopprunden blieb; die zusätzlichen Stopps in kurzen Rennen sind verschleißbedingt, nicht erzwungen | `ENTSCHIEDEN` |
| O-74 | **Nicht gemessen:** die Gassenzeit bei Andrang (Warteschlange; die Einzelstopps der Messung hatten 0 s Wartezeit), ganze Rennen unter Regen/Schnee mit den neuen Werten (A/B nur `stable_clear`), der Wettersprung in der Engine, ein Mensch in der Gasse hinter einem Gegner | `NOT MEASURED`; die Kosten der Warteschlange bleiben die von S5-15/S5-16 (`queue_cost`), der Wettersprung ist nur konstruiert im Gate | `NOT MEASURED` |
| O-62, O-64 | siehe §4n und §4o | unverändert | `OPEN` / `NOT TESTED` |

## 4r. Offene Punkte aus S5-19 (Belege in `03-tire-and-pitstop-strategy.md` §15)

S5-19 hat keinen Fehler gefunden und nichts am Spiel geändert; Gate und Probe halten die Aussagen fest. Was bleibt:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-75 | **Bündel an der Einfahrt:** 45 % der Stopps liegen in Bündeln von mindestens vier Fahrern (größtes 11) innerhalb einer Runde; die Anfrage wird erst nahe der Einfahrt gestellt (`request_distance`), der Pulk erreicht sie zusammen. Die Gasse verarbeitet das mit 1 bis 2 s Mehraufenthalt | Kein Fehler (verschiedene Vorteile, Temperamente und Gründe im Bündel), nicht geändert; ob Bündel gewollt sind, ist eine Frage des Boxenmodells (Sprint 8) | `OPEN` (Sprint 8) |
| O-76 | **Wette auf die Prognose:** 3,2 % der Wetterstopps (14 von 443, alle `rain_front`) montieren Regenreifen bei trockener Straße, die in den folgenden 130 s nicht gebraucht werden; die Wahl nach der Prognose ist insgesamt nicht schlechter als die nach der Straße jetzt (0,016 gegen 0,018) | Gewollte Wette (`docs/pit-strategy.md`), nicht geändert; die Meldung des Beraters folgt der Straße (S5-17, O-71) | `OPEN` (Sprint 8) |
| O-77 | **Nicht geprüft:** ein Mensch im Feld, ein Gamepad und die Engine (alle Läufe sind Autoplay ohne Engine); der Zeitpunkt der Anfrage (`asked_before_entry` leer: die Anfrage wird beim Stellen verbraucht); Rennen mit mehr als zwei Saaten je Zeile | `NOT TESTED` / `NOT MEASURED` | `NOT TESTED` |
| O-62, O-64 | siehe §4n und §4o | unverändert | `OPEN` / `NOT TESTED` |

## 4s. Offene Punkte aus S5-20 (Belege in `04-shortcuts-and-jumps.md` §6)

S5-20 hat das Register der Abkürzungen und Sprünge gebaut und nichts am Spiel geändert. Was bleibt:

| Nr. | Punkt | Entscheidung / Stand | Status |
|---|---|---|---|
| O-78 | **Maintenance Tunnel (Thunderforge): die KI fährt fast nie hinein** (7 von 552 Durchfahrten, 1 %; alle anderen zehn Routen 63 bis 83 %), obwohl sie ihn plant (45 von 48). Ursache: Race-Gate 16 liegt am Knoten 195, genau am Mundloch; die KI legt sich erst fest, wenn `driver.next_gate == route.entry_gate` (17), das trifft nur 6 m vor dem Mundloch zu (andere Routen 18 bis 39 m) | **ENTSCHIEDEN 2026-12-03 (Lead Entwickler, im Auftrag des Inhabers): schmale Schnittstellenkorrektur in `ai/special.lua`, umgesetzt in S5-24, nicht die Streckendaten.** Begründung unten (§4s.1). Keine Änderung in S5-20 | `ENTSCHIEDEN` (Umsetzung S5-24) |
| O-79 | **High Road (Frostfire Run): kein Zeitvorteil für die KI** (−0,26 s im Rennen, 458 abgeschlossene Routen; Entwurf +0,6 s, Hinweis +1,1 s; Engine-Pilot +1,05 s), obwohl 83 % der Durchfahrten sie wählen | Entwurf: Brücke mit Risiko 0,40 ohne Sprung, also eine Stilroute; **keine Änderung**, Eingabe für S5-25 und S5-26 (kein „unverhältnismäßiger Bonus“, eher keiner). Ob die Hohe Straße einen Vorteil haben soll, ist eine Entwurfsfrage (Track Engineering) | `ENTSCHIEDEN` (beibehalten) |
| O-80 | **Wetter an den Sprüngen:** Hellfire Leap im Schnee 9 Stürze in 60 Einfahrten (15 %, +8,8 s Sektor), Broken Gallery im Regen 8 in 61 (13 %); klar je unter 2 % | Gewollt (Risiko wächst mit nasser Fahrbahn, Verlust bleibt begrenzt, absichtlicher Sturz schlägt die Straße nie); keine Änderung. S5-23, S5-25, S5-26 prüfen Regen und Verschleiß an diesen Punkten mit mehr Seeds | `ENTSCHIEDEN` (beibehalten; mehr Seeds in S5-23/25/26) |
| O-81 | **Fehlbestand:** Razorline Riot ohne Abkürzung B, Iron Chorus ohne Sprung B | Kein Neubau (Designfreigabe nötig, Regel); Übergabe an Track Engineering; Register und Gate zeigen die Lücke | `ENTSCHIEDEN` (Übergabe, kein Neubau in Sprint 5) |
| O-82 | **Nicht geprüft:** ein Mensch (Lenkrad, Gamepad) auf den Routen; die fünf Rampenpaare außer `speaker` in der Engine (`speaker` und Iron Chorus: S5-21 erledigt); Regen/Verschleiß in der Engine; Bildbelege für Start und Ende; Rennen mit mehr als zwei Saaten je Profil | `NOT TESTED` / `NOT MEASURED`; Iron Chorus erledigt in S5-21 (Pad, Rennen, Bilder 1280 × 720 und 1280 × 800); die übrigen vier Strecken in S5-22 bis S5-25 (`04-shortcuts-and-jumps.md` §7) | `NOT TESTED` |
| O-62, O-64 | siehe §4n und §4o | unverändert | `OPEN` / `NOT TESTED` |

### 4s.1 Entscheidungen vom 2026-12-03 zu O-78 bis O-81 (der Inhaber hat sie an mich delegiert: „entscheide du, was am besten für das Spielergebnis wäre“)

**O-78: die KI-Schnittstelle schmal korrigieren, die Streckendaten nicht anfassen.**
- Warum nicht die Streckendaten: Gate 16 muss vor dem Mundloch liegen (eine Route darf kein Gate überspringen) und mindestens 10 m Anlauf lassen, also auf Knoten 191 oder davor. Dort liegen die Rampe und der Landestreifen der Hammer-Sprungstelle (Marke `hammer_ramp` Knoten 188, `hammer_end` 193, Landestreifen von rund Knoten 190 bis 194, 88 m von Knoten 186 bis 195) und der Wiedereinstiegspunkt `respawn_195` (Art `gate`) gehört zu diesem Gate. Ein Gate in den Landestreifen oder ein zweites zehn Meter hinter Gate 15 verschiebt Wiedereinstieg, Teilzeiten und Reihenfolge der Gates auf der ganzen Strecke und braucht einen Neubau der Daten und Tests; das Mundloch zu verschieben hieße das Portal-Modell der Landmarke neu zu bauen. Beides ist baulich (Track Engineering) und von der Strecke mit Rampen und Tunnel in fünf Metern Abstand nicht sauber zu trennen.
- Warum die Schnittstelle: In `game/core/ai/special.lua` steht genau **eine** Stelle (`think`, Zeile 181), die `driver.next_gate == r.entry_gate` verlangt. Die Korrektur ist eine Zeile: das Gate **vor** dem Entry-Gate gilt als bereit, wenn dieses Gate selbst am Mundloch der Route liegt (Knoten höchstens 1 vom Routenknoten entfernt). Gilt nur für Routen, bei denen ein Gate am Mundloch liegt, und das ist heute allein `maintenance_cut` (das Gate `tests/track_elements.lua` hält das fest). Der Mensch ist nicht betroffen (`routes.step` bleibt unverändert, er kreuzt Gate 16 vor dem Routen-Gate).
- Warum das für das Spielergebnis besser ist: die KI nutzt dann den Tunnel wie die anderen Routen (rund 60 bis 80 % statt 1 %); der Mensch hat auf dieser Strecke keinen Vorteil mehr, den kein Gegner nutzt (jede genommene Durchfahrt spart rund 1,4 s, über 7 Runden gut 9 s); und die Rennbalance der Strecke wird **vor** den Balance-Paketen S5-27 bis S5-30 richtig, nicht erst danach.
- Freigabe: Der Auftrag des Inhabers („entscheide du“) ist die Freigabe nach den Sprint-5-Regeln für **diese eine** eng begrenzte Schnittstellenkorrektur nach belegtem Defekt und für nichts darüber hinaus (keine Änderung an Planung, Wahrscheinlichkeiten, Fahrlinie, Überholen, Duellen, Grudges, Rivalitäten). Wenn der Inhaber das anders sieht, bleibt die Korrektur aus und der Fehler als bekannt stehen.
- Umsetzung in **S5-24** (Thunderforge), nicht in S5-20 und nicht früher. Vertrag für S5-24: (1) die Änderung ist die eine Bedingung in `special.think`, ein Test dafür in `tests/track_elements.lua` oder `tests/thunderforge_cuts.lua`; (2) vorher/nachher je Strecke dieselben Rennen (Saat 731/741, Headliner, Legendary Set): die Rennen der **vier anderen Strecken müssen Bit für Bit gleich bleiben** (die Rennen sind deterministisch; das ist der Beweis, dass die geschützte KI sonst unberührt ist), auf Thunderforge steigt die Quote des Tunnels in den Bereich der anderen Korridore; (3) Nachbar-Gates `thunderforge_circuit`, `thunderforge_cuts`, `competitive_ai`, `ai_random`, `rivalry`, `tracks` bleiben grün; (4) der Eintrag `game/core/ai/special.lua` im Manifest `protected-paths.sha256` wird mit dem neuen Hash und dem Vermerk „freigegeben O-78, S5-24“ nachgeführt, jede andere Abweichung bleibt ein Fehler; (5) Rollback: ein Commit, `git revert`. Wenn die Bit-Gleichheit der anderen Strecken nicht hält, wird die Korrektur nicht eingebaut und O-78 geht mit dem Befund an Track Engineering zurück.

**O-79: High Road beibehalten.** Eine Brücke ohne Sprung mit Risiko 0,40, die die KI im Rennen nicht schneller macht (−0,26 s) und dem Spieler bei vollem Tempo höchstens rund 0,6 bis 1 s bringt, ist keine Gefahr für die Fairness (kein unverhältnismäßiger Bonus) und lässt die Strecke abwechslungsreich. Ob sie einen echten Vorteil bekommen soll, ist eine Entwurfsfrage für Track Engineering; S5-25 misst sie mit einem Piloten bei vollem Tempo (25 m/s) nach und nennt die Zahl.

**O-80: Wetterstürze beibehalten.** Die Stürze der Hellfire Leap im Schnee (15 %) und der Broken Gallery im Regen (13 %) sind der Preis einer nassen Fahrbahn an einer Lücke und bleiben begrenzt (der absichtliche Sturz schlägt die Straße nie); die Quote bei klarem Wetter liegt unter 2 %. Keine Änderung der Sprünge oder des Wetters in Sprint 5. S5-23, S5-25 und S5-26 messen Regen und Verschleiß mit mehr Seeds; erst wenn mehrere Seeds eine Quote über rund 25 % an einem Sprung zeigen, geht das als Freigabeantrag an den Inhaber (Anpassung der Landezone oder des Mindesttempos).

**O-81: Fehlbestand nicht in Sprint 5 bauen.** Razorline Riot hat eine Abkürzung, aber zwei Sprünge (eine Sprungstelle und die Catwalk-Cut-Rampe), Iron Chorus zwei Abkürzungen und eine Sprungstelle. Beide Strecken tragen das Rennen mit dem, was sie haben; ein neuer Abschnitt braucht Designfreigabe, Geometrie, Kollision, Wiedereinstiegspunkte und KI-Daten, also Track Engineering. Priorität dort: niedrig (nach O-78 und den Strecken-Überarbeitungen). Sprint 5 legt nichts neu an.

## 4t. Offene Punkte aus S5-21 (Belege in `04-shortcuts-and-jumps.md` §10)

| ID | Befund | Maßnahme / Empfehlung | Status |
|---|---|---|---|
| O-83 | **HUD, aktive Route: zwei Zeilen mit demselben Routennamen** (`<NAME> / HOLD THE LINE`, `<NAME> / FOLLOW THE ROUTE`), rund 11 px hoch bei 1280 × 800, genau über dem Kart | **ERLEDIGT 2026-12-03 auf Auftrag des Inhabers (S5-21 Nachtrag):** eine Zeile `<NAME>  /  HOLD THE LINE`, 22 statt 18 Einheiten, 84 Einheiten über dem Pfeil (der Pfeil steht am Kopf des Karts), Breite bis 340. Geändert: `game/ui/hud/w_guidance.lua`, `present.lua` (Feld `guidance.route` entfällt), `tokens.lua` (`follow` entfällt), `layout.lua` (Ausdehnung BC bis 386), `tests/hud_model.lua`. Bilder bei 1280 × 720 und 1280 × 800: die Zeile liegt über dem Kart | `DONE` |
| O-84 | **Zwei Sprungstellen-Befunde zur Bewertung in S5-26:** (a) die gemessenen Fenster des `speaker`-Paars sind 18,5 / 21,0 m/s (Reserve zum Höchsttempo 6,5 / 4,0 m/s, nicht 5,4 wie in der Rechnung); (b) die 5 m breite Risiko-Rampe im Starkregen endet bei schräger Diagonale aus der Mitte in 4 von 4 Läufen im Wiedereinstieg `stationary` | **Empfehlung: beibehalten.** (a) die Belohnung (0,2 s) ist klein und nur bei 84 % des Höchsttempos zu holen; (b) die Strafe ist die dokumentierte Wiedereinstiegsregel und die Rampe soll schmal sein. S5-22 bis S5-25 messen die übrigen Paare in der Engine, S5-26 vergleicht | `OPEN` (Entscheidung nach S5-26) |
| O-85 | **KI-Regen an `backstage_cut`: 8 von 182 Durchfahrten (4,4 %) enden an einer Wand und liegen trotzdem rund 1 s vor der Straße** | **Empfehlung: nicht eingreifen** (geschützte KI, kein Defekt der Schnittstelle, die Route bleibt im Regen vorteilhaft); S5-26 vergleicht die Fehlerkosten über alle Strecken | `OPEN` (Daten für S5-26) |

## 4u. Offene Punkte aus S5-22 (Belege in `04-shortcuts-and-jumps.md` §11)

| ID | Befund | Maßnahme / Empfehlung | Status |
|---|---|---|---|
| O-86 | **HUD, aktive Route: der Hinweis `<NAME>  /  HOLD THE LINE` (aus O-83) überdeckte bei 1280 × 800 den Helm des Karts** | **ERLEDIGT 2026-12-03 auf Auftrag des Inhabers:** `HOLD_Y` 84 → 110, `BC` bis 404; Bilder beider Größen; Prüfungen hud_* PASS | erledigt |
| O-87 | **Fallkosten der Catwalk Cut:** zwei Bezüge (S5-20: 2,32 / 4,54 s gegen die Sicherheitsrunde der KI 9,43 s; S5-22 zuerst: Straße mit dem Tempo des Sturzes) | **ERLEDIGT 2026-12-03:** auf der Basis von S5-20 (Start mit 14 / 10 m/s, danach Straße 22 m/s) kostet der Sturz **3,70 / 5,62 s** gegen die Straße des Piloten (8,85 s); gleiche Reihenfolge wie S5-20, Abweichung 1,1 bis 1,4 s durch Pilot und Referenz, nicht getrennt (Rest NOT MEASURED); der erste Befund „kostet bei 10 m/s nichts“ war ein Basisfehler und ist korrigiert (`04` §11.2) | erledigt (Rest NOT MEASURED) |
| O-88 | **Bilder aus S5-21:** die Probe nahm mehrere Bilder je Lauf auf; ein Bild stoppt den Piloten | **ERLEDIGT 2026-12-03:** 26 Bilder neu aufgenommen, ein Bild je Lauf, beide Größen; alle Aussagen aus `08` §2 bestätigt (der HUD-Hinweis steht seit O-86 über dem Helm) | erledigt |
| O-89 | **Mindesttempo der Catwalk Cut** | **ERLEDIGT 2026-12-03:** Pad: 17,0 m/s am Absprung gelingt (Flug 1,28 s), 16,5 m/s fällt zu kurz (`failed:deck`), 15 und 14 m/s Sturz in die Grube; Reserve zum Höchsttempo 8 m/s. Das Fenster des Kicker-Paars ist mit Feinläufen eingegrenzt: normal ab 15 (14 nicht), risk ab 19 m/s (18 nicht) | erledigt |
| O-81 | Razorline Riot: **Abkürzung B fehlt** (weiterhin) | Track Engineering, Designfreigabe; kein Neubau | offen |

## 4v. Offene Punkte aus S5-23 (Belege in `04-shortcuts-and-jumps.md` §12)

| ID | Befund | Maßnahme / Empfehlung | Status |
|---|---|---|---|
| O-90 | **KI-Regen an `broken_gallery`: 24 von 176 Einfahrten (13,6 %) enden in `failed:deck`, alle vor dem Absprung;** das Pad bleibt im Regen auf dem Deck (0 von 5), die gescheiterte Durchfahrt kostet 1,4 bis 2,2 s gegen die Straße | **Empfehlung: nicht eingreifen** (geschützte KI, kein Defekt der Schnittstelle, die Strafe der Strecke ist angemessen); Ursache (Linie, Tempo oder Griff der KI auf dem 5,8-m-Deck) mit O-85 in S5-26 vergleichen; Eingriff nur nach Freigabe | offen (S5-26) |
| O-91 | **Risiko-Rampe des Gap zahlt ±0,0 s**, Bell −0,3 s (Iron Chorus und Razorline −0,2 s); Reserve beider Risiko-Rampen 5,0 bis 6,0 m/s (an der Regel TE-T2) | Belohnungen der Risiko-Rampen vergleichen (S5-26, Streckenentwurf Sprint 6); keine Änderung | offen (S5-26 / Sprint 6) |
| O-92 | **Der Kreuzgang hat fast kein Risiko** (Pad ohne Fehlermöglichkeit, Wandstrafe 0,29 s, Gewinn +0,8 bis +1,2 s KI, rund 1 % einer Runde) | Entwurfsfrage für Sprint 6 (engerer Gang oder höhere Wandstrafe); kein Eingriff in Sprint 5 | offen (Sprint 6) |
| O-93 | **Pendel vor dem Bell und Gargoyles vor dem Kreuzgang:** gemessen am 2026-12-03 (04 §12.8): Pendel trifft das Pad auf der Spur der normalen Rampe in 4 von 9 Phasen (+0,1 bis +0,8 s, Sprung sauber), die KI in 1 von 276 Absprüngen; die Gargoyles erreichen die Spuren 0 und −1 nie (0 von 18) | keine Änderung | **erledigt** (gemessen; Rest: Spuren dazwischen, Mensch) |
| O-94 | **HUD, Hinweiszeile auf hellen Decks dünn und kontrastarm, Aufschrift `CLOISTER` am Bogen klein** | Zeile: Unterlegung + hellere Farbe eingebaut am 2026-12-03 (`w_guidance.lua`), HUD-Tests PASS. Aufschrift am Portal: Teil der Strecken-Grafik, nicht angefasst | Zeile **erledigt**; Aufschrift offen (Track-Art, Freigabe nötig) |
| O-95 | **Das Pendel macht die normale Bell-Rampe bei früher Spur etwas teurer** (4 von 9 Phasen, +0,1 bis +0,8 s) | Entwurfsfrage: Pendel versetzen oder Spur freigeben; keine Änderung | offen (Sprint 6 / S5-26) |
| O-96 | **Messpilot: die Spur +6,0 m ist 75 m vor den Gargoyles nicht befahrbar** (Pad bleibt bei x=60,6 z=315,2 hängen, 19 bis 20 Rückholungen) | **Ursache gefunden (04 §12.8):** die Kollisionsbox des Schutthaufens `debris_2` ragt 1,4 m in die Fahrbahn (Spur +6,1 bei Hälfte 7,5); ebenso `debris_3` (1,1 m) und `debris_4` (1,6 m), entgegen dem Kommentar in `dress_debris` („stays on the shoulder“). Messaufbau auf Spur +5,0 umgestellt, gültig. Keine Änderung am Spiel | Ursache **erledigt**; Verschiebung der drei Haufen offen (Streckendaten und Grafik, Freigabe nötig, Empfehlung: lassen oder in einem Streckenpaket mit O-81 und der `CLOISTER`-Aufschrift bündeln) |
| O-81 | Fehlbestand: Razorline Riot ohne Abkürzung B, Iron Chorus ohne Sprung B | Cathedral Circuit ist vollständig (zwei Abkürzungen, zwei Sprungstellen, ein Routensprung); Track Engineering später | offen (Streckenpaket, Inhaber: warten) |

## 5. Nächste Schritte (nicht automatisch)

Es ist nichts offen, was S5-24 blockiert (S5-23 ist am 2026-12-03 erledigt: O-90 bis O-94 offen, keine blockiert; S5-22 ist am 2026-12-03 erledigt: O-86 bis O-89 offen, keine blockiert; S5-21: O-83 erledigt, O-84 und O-85 offen; O-78 ist entschieden und wird in S5-24 umgesetzt; bis dahin prüft S5-24 den Maintenance Tunnel zuerst mit dem Piloten); Entscheidungen des Inhabers stehen aus, blockieren aber nichts (O-45 bis Sprint 8 belassen; O-62 Service nach Verlust der Gasse); O-71 ist am 2026-12-03 entschieden (beibehalten); O-73 (kürzere Gassenzeit der Strategie) ist am 2026-12-03 entschieden (beibehalten), O-72, O-74, O-75 und O-76 gehen an Sprint 8; O-79 und O-81 gehen als Entwurfsfragen an Track Engineering (Sprint 6 laut Sprint-5-Paket), O-78 wird in S5-24 umgesetzt; offen sind der Engine-Befund O-41 (an Sprint 6), die Gassenfragen O-61 und O-65 (an Sprint 6) und die Prüfungen mit echter Pad-Hardware (O-24, O-29, O-37) und der Engine-Handstopp (O-64). Auf Auftrag des Inhabers startet **S5-24** (Thunderforge; hier wird O-78 umgesetzt). Dieses Paket startet kein weiteres Paket.
