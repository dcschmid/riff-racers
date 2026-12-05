# Sprint 5 – Abkürzungen und Sprünge: Elementregister (`04-shortcuts-and-jumps.md`)

Stand: 2026-12-03, Paket S5-20 (Streckeninventar und Elementkatalog). Start-Commit `f2eca270`, Branch `0.2.0-alpha.1`. Kein Spielcode geändert, `game.project` unverändert. Alle Zahlen kommen aus den echten Strecken (`game/worlds/metal/**/track.json` über `catalog`, `overlay`, `runtime.new`), echten Rennen (zwölf Fahrer, echte KI) und der echten Engine (Defold 1.14.1, Bullet). Nichts ist erfunden; wo eine Zahl fehlt, steht `-`, `NOT MEASURED` oder `NOT TESTED`.

Namen: Strecken stehen mit ihrer Repository-ID (O-01): `iron_chorus` (Iron Chorus), `razorline_riot` (Razorline Riot), `cathedral_of_ash` (Cathedral Circuit, Musiktitel „Into the Cathedral“), `machine_reign` (Thunderforge), `frostfire_run` (Frostfire Run). „Track Engineering“ ist der Sprint, der laut Sprint-5-Paket die Strecken baulich überarbeitet (O-03: nicht der Ordner `docs/engineering/sprint-6/`).

## 1. Umfang, Begriffe, Werkzeuge

- **Abkürzung (Shortcut)** = ein Eintrag in `track.shortcuts`: eine Nebenroute zwischen zwei Straßenknoten (`node` → `exit_node`), mit eigenem Gate-Satz, Zeitlimit, Ausfahrtsschub und KI-Zahlen. Art (`kind`): `corridor` (Bodenkorridor), `bridge` (Brücke; bei vier Strecken mit Sprung über eine Lücke). 
- **Sprung (Jump)** = (a) eine **Sprungstelle**: ein Rampenpaar `*_normal` / `*_risk` auf einem Straßenknoten, jede Rampe mit eigener Landezone (`landing_zones`), oder (b) ein **Routensprung**: eine Rampe mit `route=` am Eingang einer Brückenroute, deren Deck die Landung ist.
- **Elementkarte** = ein Eintrag mit Strecke, Typ, Start, Ende, Trigger, Risiken, erwarteter Fahrlinie, Rückkehr, KI-Anschluss und Messung.
- Werkzeuge (alle neu in S5-20, nur lesend oder ohne Eingriff ins Spiel): `tools/validation/track_elements_probe.lua` (`register`, `census`, `approach`), `tools/validation/track_elements_engine.py` (Engine, elf Routen), Gate `tests/track_elements.lua` (285 Assertions, 151. Modul). Vorhanden und wiederverwendet: `tools/validation/cut_probe.py` (`./tools/defold cut-probe --track <id>`), `tests/{razorline_cut,cathedral_cuts,thunderforge_cuts,frostfire_cuts,thunderforge_circuit,vfx_jumps}.lua`.
- Rohdaten: `baseline/S5-20-track-elements-register.txt`, `…-census.txt`, `…-approach.txt`, `…-engine.txt`.

## 2. Soll gegen Ist: zehn Abkürzungen, zehn Sprünge

Das Paket plant je Strecke Abkürzung A und B sowie Sprung A und B (O-04: nur prüfen, nichts anlegen). A und B sind die ersten zwei Einträge in der Reihenfolge der Daten; was darüber hinausgeht, steht als **Zusatz**.

| Strecke | Abkürzung A | Abkürzung B | Zusatz | Sprung A | Sprung B | Zusatz |
|---|---|---|---|---|---|---|
| `iron_chorus` | `amp_cut` (Korridor) | `backstage_cut` (Korridor) | – | `speaker` (Paar, Knoten 329) | **FEHLT** | – |
| `razorline_riot` | `catwalk_cut` (Brücke mit Sprung) | **FEHLT** | – | `kicker` (Paar, Knoten 21) | `cut_kicker` (Routensprung der Catwalk Cut) | – |
| `cathedral_of_ash` | `cloister_cut` (Korridor) | `broken_gallery` (Brücke mit Sprung) | – | `gap` (Paar, Knoten 274) | `bell` (Paar, Knoten 305) | `gallery_kicker` (Routensprung der Broken Gallery) |
| `machine_reign` | `broken_bridge` (Brücke mit Sprung) | `furnace_cut` (Korridor) | `maintenance_cut` (Korridor) | `hammer` (Paar, Knoten 188) | `bridge_kicker` (Routensprung der Broken Bridge) | – |
| `frostfire_run` | `high_road` (Brücke ohne Sprung) | `hellfire_leap` (Brücke mit Sprung) | `glacier_cut` (Korridor) | `valhalla` (Paar, Knoten 283) | `leap_kicker` (Routensprung der Hellfire Leap) | – |

**Abkürzungen:** 9 von 10 Plätzen belegt, **1 FEHLT** (Razorline Riot B); dazu 2 Zusätze. Die Daten führen 11 Abkürzungen. **Sprünge:** 9 von 10 Plätzen belegt, **1 FEHLT** (Iron Chorus B); dazu 1 Zusatz. Die Daten führen 16 Rampen: 6 Rampenpaare (12 Rampen) und 4 Routensprünge. Antwort auf O-04/O-19, jetzt aus den gebauten Strecken und mit dem Gate `tests/track_elements.lua` festgeschrieben: ändert jemand die Zahl, wird das Gate rot und dieses Register muss mit.

Nur zwei Abkürzungen haben keinen Sprung und sind trotzdem „riskant“ (`high_road`: Risiko 0,40 im Daten-Hinweis, kein Luftstück); die vier Brückenrouten mit Sprung haben Risiko 0,85 und fordern eine Mindestgeschwindigkeit (Abschnitt 3, Spalte KI).

## 3. Elementkarten je Strecke

Spalten der Abkürzungen: **Einstieg** = Straßenknoten `node` (Mundloch) und das Gate, auf das die Route wartet (`entry_gate`, die Route liegt zwischen Gate `entry_gate-1` und `entry_gate`); **Start / Ende** = erster und letzter Routenpunkt (x, z, Höhe in m); **Länge** = Route gegen die Hauptstraße zwischen `node` und `exit_node` (m); **Entwurfszeit** = Summe Leg/Punktgeschwindigkeit aus den Daten, **kein** Rundenzeit-Wert; **Mundloch** = Breite der Route / aufgeweitete Einfahrt. Messspalten siehe Abschnitt 5.

### 3.1 `iron_chorus` (Iron Chorus, 1949 m, 18 Gates, 46 Wiedereinstiegspunkte)

| Element | Typ / Einstieg | Start → Ende | Länge Route / Straße | Entwurfszeit Route / Straße | Breite / Mundloch | Risiken | Rückkehr | KI |
|---|---|---|---|---|---|---|---|---|
| **Abkürzung A** `amp_cut` (AMP CUT) | Korridor, Knoten 88 → 120, Gate 7, `entry_u` 0,8 | (-139, 238, 0,0) → (-120, 353, 0,0) | 117 / 151 m (spart 35 m) | 5,4 / 7,5 s (2,2 s) | 6,4 / 9,0 m | Wand: ab Aufprall 7,0 Tempo × 0,55 (1 s Pause) und Abbruch der Route; Zeitlimit 8 s; 2 Öffnungen; kein Luftstück | Ausgang Knoten 120, Schub 5 für 0,5 s (`amp`); 4 Wiedereinstiegspunkte auf der Strecke | Eigenschaft `drift_skill`, Risiko 0,25, Gewinn 2,25 |
| **Abkürzung B** `backstage_cut` (BACKSTAGE CUT) | Korridor, Knoten 268 → 300, Gate 15, `entry_u` 0,94 | (116, 150, 0,0) → (191, 84, 0,0) | 100 / 157 m (57 m) | 5,0 / 7,5 s (2,5 s) | 6,0 / 7,0 m | Wand ab 6,5 × 0,50; Zeitlimit 9 s; Bühnenkisten als feste Hindernisse im Korridor (die KI weicht ihnen aus, `route_obstacles`) | Ausgang 300, Schub 6 für 0,6 s; 5 Wiedereinstiegspunkte | `shortcut_usage`, 0,25, 2,57 |
| **Sprung A** `speaker` (Paar) | Straße, Knoten 329, Rampe Rahmen (134, -24, 4,0) | – | – | – | `speaker_normal`: Offset -5,0, 10 × 9,5 m, Höhe 2,6, Impuls 8,0; `speaker_risk`: Offset +6,5, 12 × 5,0 m, Höhe 4,0, Impuls 10,8 | Landestreifen `*_landing`: normal 26–50 m, sauber, Breite 10; Risiko 38–58 m, **perfekt** (Schub), Breite 8 | Landung auf der Straße; keine eigene Wiedereinstiegszone | beide Rampen werden von der KI gewählt (Abschnitt 4) |
| **Sprung B** | **FEHLT**: Iron Chorus führt genau eine Sprungstelle (2 Rampen, 2 Landezonen) und keinen Routensprung | | | | | | | |

### 3.2 `razorline_riot` (Razorline Riot, 1906 m, 24 Gates, 52 Wiedereinstiegspunkte)

| Element | Typ / Einstieg | Start → Ende | Länge Route / Straße | Entwurfszeit Route / Straße | Breite / Mundloch | Risiken | Rückkehr | KI |
|---|---|---|---|---|---|---|---|---|
| **Abkürzung A** `catwalk_cut` (CATWALK CUT) | Brücke mit Sprung, Knoten 221 → 254, Gate 17, `entry_u` 0,85, Bestätigungs-Gate 4 | (449, 219, 0,0) → (432, 96, 0,0); Brückendeck 3,0–4,7 m hoch | 124 / 154 m (30 m) | 5,4 / 8,7 s (3,3 s) | 5,8 / 9,0 m | Lücke: zwei Luftstücke (Punkt 6–7, von der Rampenmitte zur Kante); zu langsam oder schräg → Sturz in die Grube (`failed:deck`, Wiedereinstieg); Zeitlimit 10 s; keine Wandstrafe | Ausgang 254, Schub 9 für 1,0 s; 4 Wiedereinstiegspunkte | `shortcut_usage`, Risiko 0,85, Mindesttempo 18,2 m/s (Daten-Hinweis 16,0) |
| **Abkürzung B** | **FEHLT**: Razorline Riot führt genau eine Abkürzung | | | | | | | |
| **Sprung A** `kicker` (Paar) | Straße, Knoten 21, Rahmen (0, 119, 0,0) | – | – | – | `kicker_normal`: Offset -5,0, 8 × 6,2 m, Höhe 1,9, Impuls 7,0; `kicker_risk`: +4,9, 10 × 4,4 m, Höhe 3,2, Impuls 9,5 | Landestreifen normal 18–38 m (sauber), Risiko 30–48 m (perfekt) | Landung auf der Straße | KI wählt beide |
| **Sprung B** `cut_kicker` (Routensprung) | Rampe am Punkt 6 der Catwalk Cut, Rahmen (442, 171, 3,0), Offset 0, 8 × 5,0 m, Höhe 1,7, Impuls 9,0 | – | – | – | – | keine eigene Landezone: das Routendeck ist die Landung | Rückkehr wie Abkürzung A | 58 von 58 Einfahrten springen (Census) |

### 3.3 `cathedral_of_ash` (Cathedral Circuit, 2521 m, 25 Gates, 61 Wiedereinstiegspunkte)

| Element | Typ / Einstieg | Start → Ende | Länge Route / Straße | Entwurfszeit Route / Straße | Breite / Mundloch | Risiken | Rückkehr | KI |
|---|---|---|---|---|---|---|---|---|
| **Abkürzung A** `cloister_cut` (Kreuzgang) | Korridor auf der 4,9-m-Ebene, Knoten 122 → 147, Gate 12, Bestätigungs-Gate 3 | (106, 170, 4,9) → (102, 79, 4,9) | 92 / 120 m (28 m) | 4,8 / 6,0 s (1,2 s) | 6,0 / 9,0 m | Wand ab 6,5 × 0,50; Zeitlimit 9 s | Ausgang 147, Schub 5 für 0,5 s; 4 Punkte | `drift_skill`, 0,25, 1,25 |
| **Abkürzung B** `broken_gallery` (BROKEN GALLERY) | Brücke mit Sprung auf der 12,4-m-Ebene, Knoten 188 → 229, Gate 15 | (212, 183, 12,4) → (217, 325, 12,4) | 142 / 201 m (59 m) | 6,3 / 9,1 s (2,8 s) | 5,8 / 9,0 m | Lücke wie Catwalk Cut (Mindesttempo 17,7 m/s); Sturz auf den Hof darunter; Zeitlimit 10 s | Ausgang 229, Schub 7 für 0,8 s; 6 Punkte | `shortcut_usage`, 0,85, 3,02 |
| **Sprung A** `gap` (Paar) | Straße, Knoten 274, Rahmen (317, 317, 15,4) | – | – | – | normal: -5,0, 9 × 8,0, Höhe 2,4, Impuls 7,8; risk: +5,5, 11 × 5,0, Höhe 4,0, Impuls 10,8 | normal 22–44 m (sauber), risk 36–58 m (perfekt) | Straße | KI wählt beide |
| **Sprung B** `bell` (Paar) | Straße, Knoten 305, Rahmen (324, 73, 9,8) | – | – | – | normal: +5,0, 9 × 8,0, Höhe 2,5, Impuls 8,0; risk: -5,5, 12 × 5,0, Höhe 4,4, Impuls 11,2 | normal 24–46 m, risk 38–60 m | Straße | KI wählt beide |
| *Zusatz* `gallery_kicker` (Routensprung der Broken Gallery) | Punkt 6, Rahmen (214, 239, 16,4), 8 × 5,0, Höhe 1,9, Impuls 9,2 | – | – | – | – | Routendeck als Landung | wie Abkürzung B | 382 Sprünge = 382 abgeschlossene Routen |

### 3.4 `machine_reign` (Thunderforge, 2467 m, 23 Gates, 58 Wiedereinstiegspunkte)

| Element | Typ / Einstieg | Start → Ende | Länge Route / Straße | Entwurfszeit Route / Straße | Breite / Mundloch | Risiken | Rückkehr | KI |
|---|---|---|---|---|---|---|---|---|
| **Abkürzung A** `broken_bridge` (BROKEN BRIDGE) | Brücke mit Sprung auf 22,4 m, Knoten 56 → 81, Gate 7 | (-242, 259, 22,4) → (-343, 159, 22,4) | 142 / 201 m (59 m) | 6,3 / 9,1 s (2,8 s) | 5,8 / 9,0 m | Lücke über die Schlucht (Mindesttempo 17,7 m/s); ein Sturz fällt 22 m und wird wiederhergestellt; Zeitlimit 10 s | Ausgang 81, Schub 7 für 0,8 s; 5 Punkte | `shortcut_usage`, 0,85, 2,98 |
| **Abkürzung B** `furnace_cut` (FURNACE CUT) | Korridor auf 30 m, Knoten 111 → 131, Gate 10 | (-541, 31, 30,0) → (-541, -82, 30,0) | 114 / 146 m (33 m) | 6,0 / 7,3 s (1,2 s) | 6,2 / 9,5 m | Wand ab 6,5 × 0,50; Zeitlimit 9 s. Die zwei Dampfdüsen (`steam_vent_1/2`) stehen **nicht im Korridor**, sondern 32 m daneben am linken Rand der Straße, die der Korridor umgeht (Korrektur durch S5-24, 13.1 und 13.6) | Ausgang 131; 2 Punkte (am wenigsten aller Routen) | `drift_skill`, 0,25, 1,29 |
| *Zusatz* `maintenance_cut` (MAINTENANCE TUNNEL) | Korridor auf 12 m, Knoten 195 → 211, Gate 17, Bestätigungs-Gate 3 | (-297, -301, 12,0) → (-297, -380, 12,0) | 79 / 102 m (23 m) | 4,3 / 5,9 s (1,6 s) | 5,6 / 9,0 m | Wand ab 6,0 × 0,45; Zeitlimit 9 s. **Race-Gate 16 liegt am Mundloch (Knoten 195): die KI hat 0 m Anlauf (Befund F-1, O-78)** | Ausgang 211, Schub 5 für 0,5 s; 5 Punkte | `shortcut_usage`, 0,25, 1,71 |
| **Sprung A** `hammer` (Paar) | Straße, Knoten 188, Rahmen (-297, -233, 12,0) | – | – | – | normal: -5,5, 9 × 9,0, Höhe 2,6, Impuls 8,2; risk: +6,0, 12 × 5,0, Höhe 4,6, Impuls 11,6 | normal 22–46 m (sauber), risk 40–64 m (perfekt) | Straße | KI wählt beide |
| **Sprung B** `bridge_kicker` (Routensprung der Broken Bridge) | Punkt 6, Rahmen (-282, 220, 24,4), 8 × 5,0, Höhe 1,9, Impuls 9,2 | – | – | – | – | Routendeck als Landung | wie Abkürzung A | 349 Sprünge = 348 abgeschlossene Routen + 1 Einstieg ohne Abschluss |

### 3.5 `frostfire_run` (Frostfire Run, 2571 m, 23 Gates, 54 Wiedereinstiegspunkte)

| Element | Typ / Einstieg | Start → Ende | Länge Route / Straße | Entwurfszeit Route / Straße | Breite / Mundloch | Risiken | Rückkehr | KI |
|---|---|---|---|---|---|---|---|---|
| **Abkürzung A** `high_road` (HIGH ROAD) | Brücke ohne Luftstück, 25 Legs, Knoten 70 → 105, Gate 9 | (323, 220, 7,0) → (335, 38, 4,0) | 188 / 241 m (53 m) | 9,9 / 10,5 s (**0,6 s**) | 8,0 / 11,5 m | Kein Sprung; Zeitlimit 18 s; keine Wandstrafe | Ausgang 105, Schub 6 für 0,7 s; 2 Punkte | `risk_tolerance`, Risiko 0,40, Gewinn 1,10 (Daten-Hinweis) |
| **Abkürzung B** `hellfire_leap` (HELLFIRE LEAP) | Brücke mit dem längsten Sprung (32 m über Lava), Knoten 145 → 184, Gate 13 | (372, -257, 6,0) → (383, -408, 6,0) | 151 / 238 m (87 m) | 6,2 / 11,3 s (5,1 s) | 9,0 / 12,0 m | Lücke; Mindesttempo 22,2 m/s (Daten-Hinweis 21,5; langsamer fällt in die Lava); Fall kostet am meisten (Abschnitt 5.2) | Ausgang 184, Schub 7 für 0,8 s; 2 Punkte | `jump_confidence`, 0,85, 5,18 |
| *Zusatz* `glacier_cut` (GLACIER CUT) | Korridor auf 13 m, Knoten 220 → 251, Gate 16 | (222, -552, 13,0) → (120, -606, 13,0) | 117 / 157 m (40 m) | 6,3 / 7,8 s (1,6 s) | 6,0 / 9,5 m | Wand ab 6,0 × 0,45; Zeitlimit 10 s | Ausgang 251, Schub 5 für 0,5 s; 4 Punkte | `drift_skill`, 0,25, 1,64 |
| **Sprung A** `valhalla` (Paar) | Straße, Knoten 283, Rahmen (-10, -536, 27,0) | – | – | – | normal: -5,5, 9 × 9,0, Höhe 1,4, Impuls 7,0; risk: +6,0, 10 × 5,0, Höhe 2,6, Impuls 9,6 | normal 18–44 m (sauber), risk 28–58 m (perfekt) | Straße | KI wählt beide (Risiko selten, Abschnitt 5.3) |
| **Sprung B** `leap_kicker` (Routensprung der Hellfire Leap) | Punkt 4, Rahmen (377, -328, 6,0), 12 × 7,0, Höhe 2,6, Impuls 10,5 | – | – | – | – | Routendeck als Landung | wie Abkürzung B | 424 Sprünge = 408 abgeschlossene Routen + 16 Stürze |

### 3.6 Sprungstellen: Geschwindigkeitsfenster der Landestreifen

Analytische Schätzung aus Impuls, Rampenhöhe und `9,81 × gravity_multiplier` (1,65): Fluggeschwindigkeit, die nötig ist, um den **Anfang** und das **Ende** des Landestreifens zu erreichen (`speed_window`). Das Kart erreicht höchstens 25 m/s; die Engine bestätigt die Routensprünge (Abschnitt 5.2), die Rampenpaare sind **in der Engine nicht gefahren worden (NOT TESTED, S5-21 bis S5-25)**.

| Rampenpaar | Flugzeit normal / risk | Fenster normal (m/s) | Fenster risk (m/s) |
|---|---|---|---|
| `speaker` (Iron Chorus) | 1,25 / 1,64 s | 16,9 – 36,1 | 19,6 – 31,8 |
| `kicker` (Razorline Riot) | 1,08 / 1,45 s | 12,9 – 31,4 | 17,3 – 29,7 |
| `gap` (Cathedral Circuit) | 1,21 / 1,64 s | 14,5 – 32,7 | 18,6 – 32,1 |
| `bell` (Cathedral Circuit) | 1,24 / 1,70 s | 15,8 – 33,5 | 18,8 – 31,7 |
| `hammer` (Thunderforge) | 1,27 / 1,76 s | 13,8 – 32,8 | 19,4 – 33,0 |
| `valhalla` (Frostfire Run) | 1,03 / 1,41 s | 13,1 – 38,3 | 16,3 – 37,5 |

**Korrektur durch S5-21 (Engine, Iron Chorus, Abschnitt 10.3):** die gemessenen Flugzeiten des `speaker`-Paars sind 1,17 s (normal) und 1,57 s (risk), nicht 1,25 / 1,64 s; der Anfang des Landestreifens wird dadurch erst ab **18,5 m/s (normal)** und **21,0 m/s (risk)** erreicht (gemessen: normal 18 m/s ohne, 20 m/s mit sauberer Landung; risk 20 m/s ohne, 21 m/s mit perfekter Landung). **Korrektur durch S5-23 (Engine, Cathedral Circuit, Abschnitt 12.4):** gemessen erreicht `gap` den Streifen normal ab 16 m/s, Risiko ab 20 m/s; `bell` normal ab 18 m/s, Risiko ab 20 m/s (Flugzeiten 1,13 / 1,57 und 1,15 / 1,63 s statt 1,21 / 1,64 und 1,24 / 1,70 s). **Korrektur durch S5-22 (Engine, Razorline Riot, Abschnitt 11.3):** `kicker` fliegt 1,00 / 1,38 s (statt 1,08 / 1,45 s); gemessen erreicht normal den Streifen ab 15 m/s (14 m/s nicht), risk ab 19 m/s (18 m/s 0,3 m zu kurz). **Korrektur durch S5-24 (Engine, Thunderforge, Abschnitt 13.5):** `hammer` fliegt 1,18 / 1,70 s (statt 1,27 / 1,76 s); gemessen erreicht normal den Streifen ab 15 m/s (14 nicht), Risiko ab 21 m/s (20 nicht). Die Tabelle bleibt die analytische Schätzung; das letzte Paar (`valhalla`) ist noch nicht in der Engine gemessen (S5-25) und dürfte um 1 bis 2 m/s höher liegen.

**Bestätigung durch S5-25 (Engine, Frostfire Run, Abschnitt 14.3, 14.5):** `valhalla` landet normal ab **14 m/s** sauber (Rechnung 13,1; bei 12 m/s kurz, `none`) und risk ab **16 m/s** perfekt (Rechnung 16,3), Flugzeiten 1,07 / 1,48 s; die Rechnung stimmt hier auf 1 m/s. Die Routenbrücke `hellfire_leap` trägt ab **21 m/s** am Absprung (gemessen 20,5 bis 21,8 m/s; bei 20 m/s `failed:deck`), nicht erst ab dem Registerwert 22,2 m/s.

Lesart: der Anfang des Streifens liegt für jede Rampe unter dem Höchsttempo (das Gate verlangt mindestens 5 m/s Reserve); den perfekten Streifen weit hinten erreicht nur ein schneller, sauber angefahrener Sprung (das ist die Belohnungsstufe).

## 4. Wie die KI die Elemente benutzt (ohne Algorithmus zu ändern)

Quelle: `game/core/ai/special.lua` (`prepare`, `think`, `route`), `game/core/ai/route_cost.lua`, `game/core/ai/navigation.lua` (`legacy_route`, `safe_entry_lane`), Eigenschaften in `game/core/ai/quality.lua`, Daten `game/content/foundation/ai.json`. Alles geschützt (P1); S5-20 liest nur.

1. **Vorbereitung** (`special.prepare`, einmal je Strecke): je Route Länge, Krümmung, Luftstück, Risiko (Korridor 0,25, Brücke 0,55, Absturz 0,7, Luft 0,85, sonst `ai_hint.risk`), Gewinn (`ai_hint.time_gain` oder `route_cost.estimate`), Mindesttempo (`jump_speed` aus Rampe und Landestreifen, `ai_min_speed`), Fertigkeitsanforderung (`skill`, überall 0).
2. **Planung** (`think`): Liegt der Einstieg weniger als `jump_boost_reserve_distance` (120 m) bzw. bei Sprüngen über Höchsttempo eine halbe Runde voraus, entscheidet die KI **einmal je Route und Runde** (`ai.plan[route:lap]`) mit einem festen Würfel (`random.choice(seed, Fahrer, Runde, Index)`): sichere Korridore nach Gewinn, Geschmack (`p.routes[route]`, die Eigenschaft der Strecke), Können (`shortcut_skill`) und Aufholdrang; Sprünge nach erwartetem Wert (Fehlerquote `launch_fault × (1 - jump_skill)` gegen Gewinn und Kosten, kühne Fahrer wiegen den Fehler leichter).
3. **Festlegen**: erst wenn der Einstieg näher als `route_plan_distance` (40 m) liegt **und `driver.next_gate == route.entry_gate`** und die Einfahrtsspur frei ist (`traffic.clear`) und der Fahrer nicht überholt. Ein Sprung bricht bei zu wenig Tempo oder falschem Winkel ab (`route_abort_distance`, `jump_entry_angle`) und bleibt auf der Straße; ein Fehlstart wird vorher „gespürt“ (`unsure of the launch`, `stats.launch_faults`).
4. **Fahren und Aussteigen** (`special.route`): die KI folgt dem Routenpolygon, weicht Kisten im Korridor aus, hält vor Luftstücken das Tempo; nach dem Fehlschlag fährt sie im Korridor hinaus (`kind == corridor`) oder zurück auf die Hauptlinie; am Ende der Route (letzter Punkt, u ≥ 0,9) oder abseits des Decks gibt sie die Route frei.
5. **Spielregeln der Route** (`game/core/track/routes.lua`, für Mensch und KI gleich): Eintritt am ersten Routen-Gate (bei aufgeweitetem Mundloch erst am Bestätigungs-Gate, damit die Straße nie als Route zählt), `special_route_enter` / `special_route_complete` (Schub) / `special_route_failed` (Grund `deck`, `wall`, `gate`, `timeout`). Eine Route vergibt **keine** Race-Gates (die Gate-Reihenfolge der Straße bleibt: `tests/thunderforge_circuit.lua`). Landungen meldet `game/core/track/landings.lua` als `jump_landing` mit Zone und Güte (sauber/perfekt).
6. **Wiedereinstieg**: `runtime.respawn` setzt ein verlorenes Kart (Sturz, Grube, Lava, Stillstand, Abseits) über `race.manager.recovery_spawn` auf den letzten `respawns`-Punkt hinter ihm innerhalb des Gate-Intervalls zurück, also auf die Hauptstraße; eine laufende Route endet mit `special_route_failed` (Grund `recovery`), die KI verliert zusätzlich `recover_reset_penalty`. Die Zeitfolge ist der gemessene Verlust (Abschnitt 5.2).

Anschluss an die Boxengasse: `game/core/pit/manager.lua` setzt `ai.route` für die Boxenroute (`kind == pit`), unabhängig von den hier beschriebenen Abkürzungen.

## 5. Messgrößen und Messungen

**Größen** (festgelegt für S5-21 bis S5-26): (1) **Sektorzeit** = Zeit zwischen dem Gate vor dem Einstieg und dem Entry-Gate, getrennt nach „Route abgeschlossen“, „Route gescheitert“, „Straße“; (2) **Erfolgsquote** = abgeschlossen / (abgeschlossen + gescheitert) und **Nutzungsquote** = Einfahrten / Durchfahrten; (3) **Fehlerfolge** = Sektorzeit gescheitert minus Sektorzeit Straße (Engine: `loss`); (4) **sichere Rückkehr** = Ausgang erreicht oder Wiedereinstieg ohne Wand-Stau.

### 5.1 Rennen mit der echten KI (Census, 30 Rennen, kein Eingriff)

Echte Laufzeit, zwölf Fahrer, Autoplay, analytischer Boden (`tests/lap_harness.lua`), ohne Engine. Je Rennen alle Fahrer, Rennsaat 731/741, Profile Headliner (7 Runden), Legendary Set (11), Warm-Up (3), konstantes Klarwetter (Wettersaat 11); fünf Wetterrennen Headliner/731 (`rain_front` Saat 21 auf vier Strecken; Frostfire Run kennt kein `rain_front`, dort `snow_front` Saat 41). **30 von 30 Rennen beendet, zwölf Fahrer, Rundenzahl des Profils**; Wandkontakte 130, Wiederherstellungen 18 in 30 Rennen (Rohzeilen: `baseline/S5-20-track-elements-census.txt`).

Durchfahrten = 12 Fahrer × Runden je Rennen, summiert über 6 Rennen (Frostfire Run: 6 Rennen, ein Rennen Schnee). Die Straßen-Sektoren sind selektiv (wer auf der Straße bleibt, plant nicht oder ist langsamer): **Lesart nur als Größenordnung**.

| Strecke / Route | Durchfahrten | Eingefahren (Quote) | abgeschlossen / gescheitert | Sektor Straße | Sektor Route | Unterschied | Sektor gescheitert | Quote Warm-Up / Headliner / Legendary |
|---|---|---|---|---|---|---|---|---|
| `iron_chorus` / `amp_cut` | 552 | 385 (70 %) | 385 / 0 | 9,05 s | 7,28 s | **+1,76 s** | – | 56 / 69 / 73 % |
| `iron_chorus` / `backstage_cut` | 552 | 410 (74 %) | 409 / 1 | 8,73 s | 6,61 s | **+2,12 s** | 8,33 s (eine Wand im Regen) | 53 / 73 / 78 % |
| `razorline_riot` / `catwalk_cut` | 552 | 365 (66 %) | 365 / 0 | 9,94 s | 8,32 s | **+1,62 s** | – | 19 / 64 / 74 % |
| `cathedral_of_ash` / `cloister_cut` | 552 | 413 (75 %) | 413 / 0 | 7,63 s | 6,55 s | **+1,09 s** | – | 36 / 78 / 77 % |
| `cathedral_of_ash` / `broken_gallery` | 552 | 390 (71 %) | 382 / 8 | 11,29 s | 9,18 s | **+2,11 s** | 13,75 s (alle 8 im Regen) | 31 / 69 / 77 % |
| `machine_reign` / `broken_bridge` | 552 | 348 (63 %) | 348 / 0 | 11,54 s | 9,46 s | **+2,08 s** | – | 14 / 60 / 73 % |
| `machine_reign` / `furnace_cut` | 552 | 419 (76 %) | 419 / 0 | 9,81 s | 8,91 s | **+0,89 s** | – | 58 / 74 / 80 % |
| `machine_reign` / `maintenance_cut` | 552 | **7 (1 %)** | 7 / 0 | 5,41 s | 4,05 s (n=7) | +1,36 s | – | **0 / 0 / 2 %** |
| `frostfire_run` / `high_road` | 552 | 459 (83 %) | 458 / 1 | 10,63 s | 10,89 s | **−0,26 s** | 11,82 s (Schnee) | 72 / 85 / 83 % |
| `frostfire_run` / `hellfire_leap` | 552 | 424 (77 %) | 408 / **16** | 10,91 s | 7,23 s | **+3,68 s** | **19,68 s** (+8,8 s gegen die Straße) | 72 / 75 / 79 % |
| `frostfire_run` / `glacier_cut` | 552 | 442 (80 %) | 442 / 0 | 8,87 s | 8,39 s | **+0,48 s** | – | 89 / 78 / 81 % |

Die 16 Stürze der Hellfire Leap: 9 im Schnee (von 60 Einfahrten, 15 %), 6 in einem Klarwetterrennen (Saat 741, Headliner), 1 in Legendary Set; die 8 der Broken Gallery alle im Regen. Rampen (Summe über die 6 Rennen je Strecke):

| Rampe | Abflüge | Landungen | perfekt-/sauber-Quote |
|---|---|---|---|
| `speaker_normal` / `speaker_risk` | 431 / 121 | 431 sauber / 90 perfekt | 100 % / 74 % |
| `kicker_normal` / `kicker_risk` | 410 / 116 | 402 / 115 | 98 % / 99 % |
| `gap_normal` / `gap_risk` | 421 / 131 | 421 / 117 | 100 % / 89 % |
| `bell_normal` / `bell_risk` | 424 / 86 | 424 / 84 | 100 % / 98 % |
| `hammer_normal` / `hammer_risk` | 416 / 133 | 416 / 104 | 100 % / 78 % |
| `valhalla_normal` / `valhalla_risk` | 433 / 26 | 432 / 25 | 100 % / 96 % |
| Routensprünge `cut_kicker`, `gallery_kicker`, `bridge_kicker`, `leap_kicker` | 365, 382, 349, 424 | = abgeschlossene Routen (kein eigener Landestreifen) | – |

Das Risiko-Rampenpaar der Valhalla wird selten gewählt (26 von 459 Abflügen, 5,7 %; Speaker 22 %, Hammer 24 %). Das ist die Wahl der KI-Eigenschaften, kein Defekt (keine Änderung).

### 5.2 Engine (Bullet, gescriptete Bots, 11 Routen, kein Mensch)

Defold 1.14.1, Debug-Engine, Xvfb (CPU-Rasterizer, **keine** GPU-Aussage), `tools/validation/cut_probe.py` (vorhanden, vier Sprungrouten, je 17 Szenarien: **4 von 4 PASS, 68 von 68 Szenarien**) und `tools/validation/track_elements_engine.py` (neu, alle elf Routen, vier Läufe je Route). Start 36 m vor dem Mundloch (Cloister Cut: 20 m, F-4). `gewinn` = Torzeit der Sicherheitsrunde minus Torzeit des Laufs bis zum nächsten Pflicht-Gate.

| Route | sauber (22 m/s, Leap 24) | langsam (12 m/s gehalten) | schräg (0,12 rad, nicht korrigiert) | Sicherheitsrunde |
|---|---|---|---|---|
| `amp_cut` | abgeschlossen, **+1,19 s** | abgeschlossen, −4,63 s | `failed:deck`, −1,15 s | 10,27 s |
| `backstage_cut` | abgeschlossen, **+2,24 s** | abgeschlossen, −2,93 s | `failed:wall`, −5,98 s | 8,77 s |
| `catwalk_cut` | abgeschlossen, **+2,16 s** | `failed:recovery`, −3,25 s | `failed:deck`, +1,00 s (1 Wand) | 9,43 s |
| `cloister_cut` | abgeschlossen, **+0,91 s** | abgeschlossen, −3,35 s | abgeschlossen, −0,29 s (2 Wände) | 6,33 s |
| `broken_gallery` | abgeschlossen, **+1,78 s** | `failed:deck`, −4,27 s | `failed:recovery`, −6,00 s (1 Wand) | 10,28 s |
| `broken_bridge` | abgeschlossen, **+1,77 s** | `failed:deck`, −4,48 s | `failed:deck`, +0,25 s (1 Wand) | 10,50 s |
| `furnace_cut` | abgeschlossen, **+1,07 s** | abgeschlossen, −4,62 s | abgeschlossen, −0,92 s (3 Wände) | 8,45 s |
| `maintenance_cut` | abgeschlossen, **+1,50 s** | abgeschlossen, −2,90 s | abgeschlossen, +1,50 s | 7,17 s |
| `high_road` | abgeschlossen, **+1,05 s** | abgeschlossen, −7,39 s | `failed:deck`, −6,70 s | 11,53 s |
| `hellfire_leap` | abgeschlossen, **+3,29 s** | `failed:recovery`, −9,53 s | `failed:deck`, −6,93 s | 11,37 s |
| `glacier_cut` | abgeschlossen, **+1,45 s** | abgeschlossen, −4,33 s | `failed:wall`, −1,46 s (4 Wände) | 8,52 s |

Der langsame Lauf misst nur, dass ein Korridor auch langsam befahrbar bleibt und ein Sprung mit 12 m/s nicht trägt; seine Zeit ist die eines Piloten, der 12 m/s hält, kein Rennwert. **Fehlerfolge der vier Sprungrouten** (`cut_probe.py`, absichtlicher Sturz sofort wiederhergestellt, bester Fall): Catwalk Cut Verlust 4,54 s bei 10 m/s und 2,32 s bei 14 m/s (sauberer Sprung +2,16 s); Broken Gallery 4,84 / 3,37 s (+1,78 s); Broken Bridge 5,82 / 3,38 s (+1,77 s); Hellfire Leap **11,35 / 7,20 s** (+3,29 s). Ein absichtlicher Sturz schlägt die Sicherheitsrunde nie (Vertrag der Probe, 4 von 4 erfüllt). Die Zeiten stimmen mit den Messungen in `docs/worlds/*.md` überein.

**Vergleich der beiden Messarten** (Census = KI im Rennen, Engine = gescripteter Pilot mit fester Geschwindigkeit): gleiches Vorzeichen bei zehn von elf Routen; die Ausnahme ist die Hohe Straße: Engine **+1,05 s** (Pilot 22 m/s gegen die KI-Sicherheitsrunde), Census **−0,26 s** (KI gegen KI im Rennen). Die KI fährt die Straße schon fast so schnell wie die Route.

### 5.3 Nicht gemessen

`NOT TESTED`: ein Mensch am Lenkrad oder Gamepad auf den Routen (nur gescriptete Bots), die 6 Rampenpaare in der Engine (S5-21 bis S5-25 prüfen sie mit mehreren Anfahrtsgeschwindigkeiten), Lesbarkeit von Barrieren/Fallen/Orientierung bei 1280 × 800 und 1280 × 720 (S5-21 bis S5-25, Schritt 6), die Route im Regen und bei hohem Verschleiß in der Engine, Bildbelege für Start- und Endpunkt (keine Aufnahmen angelegt: S5-20 liefert das Register, nicht die Bilder), Verkehr aus 12 Fahrern in der Engine (die Engine-Läufe haben Karts nur als Pilot ohne Feld). `NOT MEASURED`: Wirkung der Elemente auf die Rennbalance und Platzierungen (S5-26).

## 6. Befunde

| ID | Befund | Beleg | Maßnahme |
|---|---|---|---|
| **F-1** | **Der Maintenance Tunnel (`maintenance_cut`) wird von der KI fast nie befahren (7 von 552 Durchfahrten, 1 %), obwohl sie ihn fast immer plant (45 von 48).** Das Race-Gate 16 liegt am Knoten 195, genau am Mundloch; die KI legt sich erst fest, wenn `driver.next_gate == route.entry_gate` (17) ist, und das ist erst 6 m vor dem Mundloch der Fall (alle anderen Routen 18 bis 39 m). Die Geometrie lässt auch einen Menschen hinein: Gate 16 liegt am Mundloch, das erste Routen-Gate 8,8 m dahinter (`entry_u` 0,8), also steht beim Routen-Gate `next_gate` 17 (Engine-Pilot: +1,50 s, 0 Wände; **der Fixture setzt `next_gate` voraus, die natürliche Reihenfolge belegt die Geometrie und die 7 Abschlüsse der KI im Census, ein Mensch ist NOT TESTED**). | `baseline/S5-20-track-elements-approach.txt` (Fenster 6 m gegen 18–39 m), Census (Quote 0 / 0 / 2 %), Gate `tests/track_elements.lua` (Fenster 0,0 m gegen ≥ 10 m), `docs/worlds/machine-reign.md` (Eingang wurde schon einmal umgebaut, „nachdem die KI nicht hineinfand“) | **In S5-20 keine Änderung** (geschützte KI, Auftrag: nur messen). **Entschieden 2026-12-03 (O-78, `11-open-issues.md` §4s.1): schmale Schnittstellenkorrektur in `ai/special.lua` (das Gate vor dem Entry-Gate gilt als bereit, wenn es am Mundloch liegt), umgesetzt in S5-24 mit Bit-Gleichheit der anderen vier Strecken als Beweis; die Streckendaten bleiben (Gate 16 kann nicht vor das Mundloch, ohne in die Hammer-Landung zu fallen).** O-78 |
| F-2 | **`high_road` (Frostfire Run) spart der KI keine Zeit** (−0,26 s Census, 458 abgeschlossene Routen; Daten: Entwurfsgewinn 0,6 s, Hinweis 1,1 s) und wird trotzdem in 83 % der Durchfahrten gewählt; die Engine misst für den Pilot +1,05 s. Keine unverhältnismäßige Belohnung, im Gegenteil: eine Route ohne Zeitvorteil im Rennen. | Census, Engine, Register | Keine Änderung (Entwurf: Risiko 0,40, Brücke ohne Sprung). Für S5-25/S5-26 und Track Engineering vermerkt. O-79 |
| F-3 | **Hellfire Leap im Schnee: 9 Stürze in 60 Einfahrten (15 %), Sektor +8,8 s gegen die Straße** (Klarwetter: 7 Stürze in 364 Einfahrten, 1,9 %, über 5 Rennen). Das ist die größte Fehlerfolge aller Elemente und die einzige wetterabhängige Kante, die der Census zeigt; die Broken Gallery stürzt im Regen 8-mal in 61 Einfahrten (13 %). | Census (Rennen Headliner/731, Wettersaat 41 bzw. 21) | Keine Änderung; Eingabe für S5-23, S5-25, S5-26 (Wetter-/Reifentest an den Risikopunkten). O-80 |
| F-4 | **Werkzeug, nicht Spiel:** der Fixture-Start von `cut_probe` 36 m vor dem Mundloch liegt beim Cloister Cut außerhalb des Decks (Rampe auf die 4,9-m-Ebene): alle vier Läufe enden im Wiedereinstieg, auch die Sicherheitsrunde. 28 m und weniger gehen. | `build/evidence/cathedral_of_ash/cut-cloister_cut-*.log` (gate_t 10,10 in allen vier), `track_elements_engine.py` (`BACK = 20`) | Start 20 m für diese Route im neuen Werkzeug; `cut_probe.py` nicht geändert (seine Route ist die Broken Gallery). |
| F-5 | **Fehlbestand** (Abschnitt 2): Razorline Riot hat keine Abkürzung B, Iron Chorus keinen Sprung B. | Register, Gate | Kein Neubau (Regel; Designfreigabe nötig); Übergabe an Track Engineering. O-81 |
| F-6 | **Frostfire Run kennt kein Wetterszenario `rain_front`** (`weather/timeline.lua:27`); die Wetterzeile der Matrix heißt dort `snow_front`. | Fehlermeldung des ersten Laufs | Dokumentiert; kein Fehler (Szenariotabelle je Strecke). |

Nicht gefunden: eine Route, die ein Rennen blockiert (alle 30 Rennen beendet, zwölf Fahrer, Rundenzahl des Profils; Platzierungen nicht gesondert ausgewertet), eine Rampe ohne Landestreifen, einen Landestreifen, dessen Anfang das Höchsttempo nicht erreicht, eine Abkürzung ohne Wiedereinstiegspunkt auf der Strecke.

## 7. Testszenarien für S5-21 bis S5-26 (nur Bauplan, nichts davon ist hier ausgeführt außer Spalte „schon da“)

Gemeinsamer Rahmen (S5-21 bis S5-25 je Strecke; Feld, Fahrer, Seeds festhalten): Werkzeuge `track_elements_engine.py <dmengine> <route>`, `cut_probe.py` (nur Sprungrouten), `track_elements_probe.lua census`, `./tools/defold smoke`. Szenarien aus dem Paket: Abkürzung A Erfolg/Fehleinfahrt/Wetter-Reifen, B Erfolg/Fehler/dichter Verkehr, Sprung A niedriger/grenzwertiger/normaler Tempo, Sprung B schräge Landung und Wiedergewinn der Kontrolle, Gate-/Rundenzählung, zwei KI-Durchfahrten mit mehreren Seeds.

| Paket | Strecke | Elemente | Schon da (Engine/Census, kein Eingriff) | Offen für das Paket |
|---|---|---|---|---|
| **S5-21** (ERLEDIGT 2026-12-03, Abschnitt 10) | `iron_chorus` | `amp_cut`, `backstage_cut`, `speaker` (Paar); **Sprung B FEHLT** | Engine: beide Korridore sauber (+1,19 / +2,24 s), schräg verfehlt/Wand; Census 70 / 74 % Nutzung, 1 Wandfall im Regen | Rampenpaar `speaker` in der Engine bei 14 / 18 / 22 / 25 m/s und 0,05–0,12 rad; Korridor im Regen mit hohem Verschleiß; dichter Verkehr am Bühnenkisten-Hindernis; 1280 × 800 / 720 |
| **S5-22** (ERLEDIGT 2026-12-03, Abschnitt 11) | `razorline_riot` | `catwalk_cut`, `kicker` (Paar), `cut_kicker`; **Abkürzung B FEHLT** | `cut_probe` 17/17, Gewinn 2,16 s, Fall 2,32–4,54 s; Census 66 % | Rampenpaar `kicker` in der Engine; Catwalk Cut bei Regen; schräge Landung; Verkehr |
| **S5-23** (ERLEDIGT 2026-12-03, Abschnitt 12) | `cathedral_of_ash` | `cloister_cut`, `broken_gallery`, `gap`, `bell`, `gallery_kicker` | `cut_probe` 17/17, Gewinn 1,78 s; Census: Gallery im Regen 8 Stürze | Rampenpaare `gap` und `bell` in der Engine; Gallery bei Regen (F-3); Cloister mit Verkehr; Namensregel O-01 |
| **S5-24** (ERLEDIGT 2026-12-04, Abschnitt 13) | `machine_reign` | `broken_bridge`, `furnace_cut`, `maintenance_cut`, `hammer`, `bridge_kicker` | `cut_probe` 17/17, Gewinn 1,77 s; Furnace: zwei Dampfdüsen (stehen auf der Straße, nicht im Korridor, S5-24); **F-1** (O-78, in S5-24 behoben) | **O-78 umsetzen** (Vertrag in `11-open-issues.md` §4s.1: eine Bedingung in `special.think`, Rennen der vier anderen Strecken Bit für Bit gleich, Tunnelquote vorher/nachher); `hammer` in der Engine; Dampfdüsen im Verkehr; Tunnel mit Pilot und mit KI |
| **S5-25** (ERLEDIGT 2026-12-04, Abschnitt 14) | `frostfire_run` | `high_road`, `hellfire_leap`, `glacier_cut`, `valhalla`, `leap_kicker` | `cut_probe` 17/17 (21 Szenarien je Route inkl. neuer Fenster 19–24 m/s), Gewinn Pad 2,60 / 4,18 / 2,05 s, Fall 7,2–11,4 s; Census Leap im Schnee 7,6 % Stürze | **keine Spieländerung** (bereits erfüllt); `valhalla` in der Engine; Leap bei Schnee; Fallen; Pin der freien Gasse; **O-103 bis O-105** |
| **S5-26** (ERLEDIGT 2026-12-04, Abschnitt 15) | alle | alle 11 Abkürzungen, 16 Rampen | Register, Census, Engine (dieses Dokument) | Vergleichstabelle, Erfolgsquote über mehrere Seeds, Sichtbarkeit der Sprünge (keine unsichtbare Korrektur, keine Partikel-Verdeckung, vgl. `tests/vfx_jumps.lua`), Diff der geschützten KI-Dateien: **erledigt**, Befunde S26-1 bis S26-8, O-107 bis O-112 |

## 8. Reproduktion

```text
python3 tools/validation/run_lua.py tests/track_elements.lua                                              # Gate: das Register ist festgeschrieben, 285 Assertions, rund 1 s
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua register [track_id]        # Register aus den echten Strecken
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua census <profil> <track> <rennsaat> <wettersaat> [szenario|-]   # Rennen, 3 bis 8 min je Rennen
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua approach legendary_set <track> <route> 731 4                 # warum fährt die KI die Route (nicht)
xvfb-run -a python3 tools/validation/track_elements_engine.py build/engines/debug/combined/x86_64-linux/dmengine [route ...]   # Engine, 1 bis 2 min je Route
./tools/defold cut-probe --track <razorline_riot|cathedral_of_ash|machine_reign|frostfire_run>                                          # vorhanden, 17 Szenarien
```

Fahrer/Kart: der Prüfstand der Läufe ist das normale Zwölferfeld des Laufzeitmoduls (`runtime.new`, Autoplay); Reifen: Standardsatz Trocken (kein Boxenstopp erzwungen, die Stopps der Profile laufen mit); Seeds: Rennen 731 und 741, Wetter 11 (konstant klar), 21 (`rain_front`), 41 (`snow_front`); Engine: Fixture `racing.cut_probe` (`game/main/cut_probe.lua`), Pilot gescriptet, Kart des Prüfstands, kein Feld.

## 9. Abgrenzung

Was dieses Paket nicht tut und nicht darf: keine neue Abkürzung, keinen neuen Sprung, keine Geometrie; keine Änderung an `ai/special.lua`, `route_cost.lua`, `navigation.lua`, `quality.lua`, `pace.lua`; kein `game.project`. Baulicher Fehlbestand (F-1, F-2, F-5) und Designfragen gehören dem Sprint Track Engineering und stehen in `11-open-issues.md` §4s (O-78 bis O-82).

## 10. S5-21: Iron Chorus, jedes Element einzeln (Engine, Gamepad-Pfad, Rennen mit der KI)

Start-Commit `77857f7a`, Branch `0.2.0-alpha.1`. Kein Spielcode geändert (`git diff 77857f7a -- game/core game/app game/ui game/worlds game.project` leer); erweitert wurde nur das Opt-in-Fixture `game/main/cut_probe.lua` (Protokollfelder der Ergebniszeile, im Spiel ohne `racing.cut_probe` wirkungslos).

### 10.1 Werkzeug und Rahmen

`tools/validation/ramp_probe.py <dmengine> <Rampe> [Fall ...]` fährt eine Rampe der Straßen-Sprungstelle, `... route <Route> [pad pad_noisy road]` eine Abkürzung. Einzige Eingabe ist ein virtuelles Xbox-Gamepad (uinput, echter Joystick-Pfad des Spiels mit Totzone und Kurve), ein Pilot mit Pure-Pursuit-Lenkung bedient Stick und Trigger (wie `cut_gamepad_probe.py`); das Fixture setzt nur das Kart (Tempo, Position) und meldet `CUT_LINE_RESULT` / `CUT_PROBE_RESULT` (Absprung, Rampe, Landezone, Güte, Flugzeit, Aufprall, Wände, Wiedereinstiege mit Grund und Ort, Absprung- und Landeort). Umgebung: Defold 1.14.1 Debug, Xvfb (CPU-Rasterizer, Fenster 640 × 360, für die Bilder 1280 × 720 und 1280 × 800), echtes Bullet, Fahrer 1 des Prüfstands (Anzeige im Bild RHYTHM KAUR) und Standardkart, **alle anderen Karts geparkt (kein Verkehr)**, Trockenreifen ohne Verschleiß, Rennprofil des Fixtures (3 Runden), Wetter klar oder `racing.weather_state=heavy_rain` (erzwungen, in `RIFF_EXTRA_CONFIG`). Fälle (Anfahrtstempo = vom Piloten gehaltenes Tempo): `s12 s15 s18 s20 s21 s22 s25` geradeaus; `a10`/`a20` schräger Anlauf (2,2 / 4,4 m Spurfehler, am Ende der letzten 20 m ausgeglichen); `late` einzelne Diagonale aus der Straßenmitte über die letzten 20 m; `road22`/`road25` Zeitreferenz auf der freien Spur 2 (`RAMP_ROAD_LANE=2`) ohne Rampe. Ergebnisse: `build/evidence/ramp-probe.json`, Rohzeilen in `baseline/S5-21-iron-chorus-*.txt`. Ein virtuelles Pad ist kein Mensch (NOT TESTED: echte Hand, Lenkrad).

### 10.2 Abkürzungen A und B (Pad, 22 m/s, Start 36 m vor dem Mundloch bis zum nächsten Race-Gate)

| Strecke | Fall | Ergebnis | Zeit bis Gate (s) | Gewinn gegen Straße (s) | Wand / Wiedereinstieg |
|---|---|---|---|---|---|
| `amp_cut` (A) | Pad sauber | complete | 9,25 (Läufe 9,10 bis 9,30) | **+1,95** (Entwurf 2,2) | 0 / 0 |
| | Pad mit Lenkwackeln (0,07) | complete | 9,23 | +1,97 | 0 / 0 |
| | Pad im Starkregen | complete | 9,20 (Straße 11,20) | +2,00 | 0 / 0 |
| | Straße (Referenz) | – | 11,20 | – | 0 / 0 |
| | KI-Pilot normal / zu langsam / schräg (S5-20) | complete / complete / `failed:deck` | 9,08 / 14,90 / 11,42 | +1,19 / −4,63 / −1,15 | 0 |
| `backstage_cut` (B) | Pad sauber | complete | 6,45 (Läufe 6,42 bis 6,48) | **+3,00** (Entwurf 2,5) | 0 / 0 |
| | Pad mit Lenkwackeln | complete | 6,48 | +2,97 | 0 / 0 |
| | Pad im Starkregen | complete | 6,48 (Straße 9,82) | +3,34 | 0 / 0 |
| | Straße (Referenz) | – | 9,45 | – | 0 / 0 |
| | KI-Pilot normal / zu langsam / schräg (S5-20) | complete / complete / `failed:wall` | 6,53 / 11,70 / 14,75 | +2,24 / −2,93 / −5,98 | 0 |

Lesart: **A und B sind getrennt gemessen und nicht gleich** (A +1,95 s, B +3,00 s; B ist 57 m kürzer, A 35 m). Gewinn und Kosten: Der Erfolg bringt 2 bis 3,3 s, die Fehleinfahrt (Tempo zu niedrig, Winkel falsch) kostet 1,15 bis 5,98 s; B bestraft härter (Wand: Tempo × 0,50, Abbruch). Der Pad-Gewinn von B liegt um 0,5 s (20 %) über dem Entwurfswert, weil der Referenzpilot auf der Straße in den Kurven Zeit verliert (alles Tempo 22): bei 25 m/s Höchsttempo ist der Gewinn kleiner (57 m / 25 = 2,3 s). Unverhältnismäßig ist das nicht: der Gewinn liegt bei 2,6 % (A) und 3,9 % (B) einer Runde (Rennzeit Headliner 534,5 s für 7 Runden, rund 76 s je Runde einschließlich Boxenstopps), die KI nutzt beide Routen in mehr als der Hälfte der Durchfahrten und gewinnt dort 1,6 bis 2,5 s (Abschnitt 10.5). Der Regen ändert den Gewinn nicht zu Ungunsten der Route (die Straße ist im Regen langsamer, die Route nicht). Die Fenstergröße (1280 × 720 / 1280 × 800) ändert die Zeit nicht (9,10 / 9,12 s und 6,42 / 6,47 s).

### 10.3 Sprung A: `speaker_normal` und `speaker_risk` (Pad, trocken)

Zeitreferenz ohne Rampe (freie Spur 2): 8,1 s bei 22 m/s, 7,3 s bei 25 m/s. Alle Läufe: ein Absprung, Race-Gates 16 und 17 in dieser Reihenfolge gutgeschrieben (kein Auslassen, keine Doppelung), Ende erreicht.

| Rampe | Fall | Landung (vorwärts / seitlich vom Knoten 329, m) | Landezone | Zeit (s) | Wand / Wiedereinstieg |
|---|---|---|---|---|---|
| normal (Offset −5,0; Streifen 26–50 m, Breite 10, sauber) | 12 m/s | 18,4 / −5,1 | keine (vor dem Streifen) | 14,6 | 0 / 0 |
| | 15 | 22,4 / −4,6 | keine | 11,8 | 0 / 0 |
| | 18 | 25,8 / −4,4 | keine (0,2 m zu kurz) | 9,8 | 0 / 0 |
| | 20 | 27,9 / −4,2 | **sauber** | 8,9 | 0 / 0 |
| | 21 | 29,2 / −4,1 | sauber | 8,5 | 0 / 0 |
| | 22 | 30,5 / −4,1 | sauber | 8,1 (±0,0 gegen Straße) | 0 / 0 |
| | 25 | 33,1 / −4,0 | sauber | 7,3 (±0,0) | 0 / 0 |
| | a10 / a20 / late (22) | 30,4 / 30,0 / 30,1; seitlich −6,0 / −6,9 / −7,1 | sauber | 8,1 | 0 / 0 |
| risk (Offset +6,5; Streifen 38–58 m, Breite 8, perfekt, Schub 9 / 1,0 s) | 12 | 24,7 / 6,4 | keine | 14,7 | 0 / 0 |
| | 15 / 18 | 29,2 / 34,1 | keine | 11,8 / 9,9 | 0 / 0 |
| | 20 | 37,0 / 5,6 | keine (1 m zu kurz) | 9,0 | 0 / 0 |
| | 21 | 38,6 / 5,5 | **perfekt** | 8,2 | 0 / 0 |
| | 22 | 40,1 / 5,5 | perfekt | 7,9 (**−0,2 s**) | 0 / 0 |
| | 25 | 44,7 / 5,4 | perfekt | 7,1 (−0,2 s) | 0 / 0 |
| | a10 (22) | 40,3 / 7,4 | perfekt | 7,9 | 0 / 0 |
| | a20 (22) | 40,1 / 7,4 | perfekt | 8,0 | **1** / 0 |
| | late (22), 4 Läufe | 38,8 / 7,3 | perfekt | 10,5 bis 11,3 | **1** / 0 |

Befunde: (1) **Fenster:** der Anfang des Landestreifens wird bei 18,5 m/s (normal) und 21,0 m/s (risk) erreicht. Darunter landet das Kart ohne Zone auf der Straße: **keine Wirkung, keine Strafe, kein Wiedereinstieg, keine Wand**, die Gates bleiben richtig; man verliert nur die Belohnung (der normale Streifen zahlt ohnehin nichts, der riskante den Schub). Flugzeit 1,17 s (normal) und 1,57 s (risk), Aufprall 10,9 / 14,6 m/s; ein Teleport findet nicht statt. (2) **Zeit:** die normale Rampe ist zeitneutral (±0,0 s gegen die Straße), die riskante bringt bei perfekter Landung **0,2 s** (Schub 9 für 1,0 s). Der Bonus ist klein und nur mit mindestens 21 m/s (84 % des Höchsttempos) und genauem Anlauf zu holen: er ist **nicht unverhältnismäßig**. (3) **Fehlanlauf:** die riskante Rampe ist 5 m breit; ein Anlauf mit 4,4 m Spurfehler (`a20`) oder die Diagonale aus der Mitte (`late`) streift die Flanke (ein Wandkontakt), landet aber perfekt. Die normale Rampe (9,5 m breit) verzeiht alle drei Anläufe ohne Kontakt. (4) **Die Spur 0 (Straßenmitte) streift die Flanke der normalen Rampe** (Kante bei −0,25 m, ein Wandkontakt im Referenzlauf); Spur 2 ist frei gemessen (0 Wände); rechnerisch ist die Gasse zwischen den Rampen (−0,25 bis +4,0 m) für ein Kart von rund 2 m Breite von Spur +0,8 bis +3,0 frei. Vom Straßenaufbau gewollt, in den Bildern an der orangen Flanke erkennbar (`08-accessibility.md` §2).

**Starkregen** (`racing.weather_state=heavy_rain`): `s22`, `s25`, `a20`, `late` auf beiden Rampen. Normal: in allen vier sauber, 0 Wände. Risk: `s22`, `s25` perfekt, `a20` perfekt mit einer Wand, **`late`: die vier Läufe enden alle mit einem Wiedereinstieg** (Grund `stationary`; im protokollierten Lauf bei x 134,8 z −17,7, 4 m vor dem Knoten, nach 6,2 s; das Kart blieb offenbar an der Flanke der schmalen Rampe hängen, Ursache nur aus Ort und Zeit geschlossen; danach fuhr der Pilot erneut an und sprang perfekt; Zeit 12,2 bis 12,4 s statt 10,5 bis 11,3 s trocken). Reproduzierbar, nicht zufällig (4 von 4). Das ist die einzige Fehlerfolge der Sprungstelle: eine absichtlich schlechte Diagonale auf die 5 m breite Risiko-Rampe im Starkregen kostet rund 1 bis 4 s und einen Wiedereinstieg nach der vorhandenen Regel mit anschließendem zweiten Anlauf (**erkennbares Risiko, fahrbare Rückkehr**). Keine Änderung: die Strafe ist die dokumentierte Wiedereinstiegsregel, und die Rampe soll schmal sein (O-84 hält fest, dass hier die Regel `stationary` greift, Bewertung für S5-26).

### 10.4 Sprung B

**Fehlt** (Abschnitt 2, O-81): Iron Chorus führt eine Sprungstelle mit zwei Rampen, keinen zweiten Sprung und keinen Routensprung. Es gibt nichts, was in der Engine als Flugbahn, Kollisionsgrenze oder Recovery eines „Sprungs B“ geprüft werden könnte; die Risiko-Rampe ist die zweite Variante derselben Stelle und wurde in 10.3 einzeln und vollständig geprüft. Kein Neubau (Regel, Designfreigabe, Sprint 6).

### 10.5 Rennen mit der echten KI (sechs weitere Rennen, Iron Chorus)

Echte Laufzeit, zwölf Fahrer, Autoplay, analytischer Boden, ohne Engine, Standardreifen mit den Boxenstopps der Profile, Lua 5.5; `track_elements_probe.lua census`. Neue Seeds (die Rennen von S5-20 liefen mit 731/741): Headliner (7 Runden) 751, 761, 771 klar (Wettersaat 11); Headliner 751 und 761 mit `rain_front` (Wettersaat 21); Encore (9 Runden) 751 klar. Rohzeilen: `baseline/S5-21-iron-chorus-census.txt`.

| Rennen | `amp_cut` Einfahrten / Fehler / Quote / Gewinn je Durchfahrt | `backstage_cut` Einfahrten / Fehler / Quote / Gewinn | `speaker_normal` sauber | `speaker_risk` perfekt / Abflüge | Ende (Zeit s, Wände, Wiedereinstiege) |
|---|---|---|---|---|---|
| Headliner 751 klar | 59 / 0 / 70 % / +1,61 s | 54 / 0 / 64 % / +2,02 s | 74 von 74 | 8 / 10 | beendet, 536,2, 2, 0 |
| Headliner 761 klar | 61 / 0 / 73 % / +1,48 s | 61 / 0 / 73 % / +2,14 s | 66 von 66 | 11 / 17 | beendet, 534,2, 4, 0 |
| Headliner 771 klar | 53 / 0 / 63 % / +1,72 s | 62 / 0 / 74 % / +2,09 s | 64 von 64 | 16 / 20 | beendet, 536,7, 4, 1 |
| Encore 751 klar (9 Runden) | 81 / 0 / 75 % / +1,62 s | 78 / 0 / 72 % / +2,13 s | 87 von 87 | 17 / 21 | beendet, 691,3, 11, 0 |
| Headliner 751 Regen | 56 / 0 / 67 % / +1,76 s | 59 / **2 Wand** / 70 % / +1,88 s | 73 von 73 | 8 / 11 | beendet, 559,8, 37, 0 |
| Headliner 761 Regen | 65 / 0 / 77 % / +1,87 s | 65 / **5 Wand** / 77 % / +2,18 s | 67 von 67 | 11 / 16 | beendet, 555,5, 33, 0 |

Zusammen mit den sechs Rennen aus S5-20 (T-213 bis T-217) sind das zwölf Rennen auf Iron Chorus, **alle beendet** (zwölf Fahrer, Profil-Rundenzahl): (1) **Nutzung:** `amp_cut` 63 bis 77 %, `backstage_cut` 64 bis 80 % der Durchfahrten, kein Rennen ohne Nutzung. (2) **Gewinn:** +1,5 bis +1,9 s (A) und +1,9 bis +2,2 s (B) je Durchfahrt gegen die Straße, auch im Regen (die Straße ist dann 0,3 bis 0,4 s langsamer). (3) **Fehler nur im Regen und nur an B:** 0 Fehler bei Klarwetter in allen Rennen (A: keine Wand in 375 Einfahrten der neuen Rennen und in allen früheren; B: 0 in 255 + 352 Einfahrten), im Regen `backstage_cut` 1 von 58 (731), 2 von 59 (751), 5 von 65 (761): **8 von 182 (4,4 %)**, alle `failed:wall`. Eine Fehldurchfahrt (Teilzeit zwischen den Gates) dauert 7,9 bis 8,3 s gegen 6,9 s bei Erfolg und 9,1 s auf der Straße: **der Fehler kostet die KI 1,0 bis 1,4 s gegen die erfolgreiche Durchfahrt und sie liegt gegen die Straße immer noch rund 1 s vorn**. Das heißt: Im Regen ist die Wandstrafe für die KI kleiner als der Gewinn (der Hauptgrund ist, dass die Straße im Regen ebenfalls langsamer ist); für den Menschen mit schrägem Anlauf misst die Engine +1 s bis −6 s (10.2). Ob das ein Balanceproblem ist, bewertet S5-26 über alle Strecken; hier keine Änderung (KI geschützt). (4) **Sprungstelle:** die normale Rampe landet in jedem Abflug sauber (100 %); die riskante perfekt bei 76 % der Abflüge der neuen trockenen Rennen (52 von 68), 70 % im Regen (19 von 27), über alle zwölf Rennen im Trockenen 74 % (T-217), ein Fehlschlag ist die saubere Landung ohne Schub, kein Sturz. Die KI wählt in jeder Durchfahrt eine der beiden Rampen (Abflüge der Rennen = Durchfahrten). (5) **Wiedereinstiege:** 0 bis 1 je Rennen (Headliner 771: 1), Rennen nie blockiert. (6) **Race-Endzustand:** `finished=true`, zwölf Fahrer, Rundenzahl des Profils. (7) **Anfahrt:** die KI legt sich 18 m (A) und 39 m (B) vor dem Mundloch fest (Fenster zwischen Gate und Mundloch, `approach`, S5-20); anders als beim Maintenance Tunnel (O-78) liegt auf Iron Chorus kein Race-Gate am Mundloch.

**Gates und Runden:** in allen Pad-Läufen der Rampen zählen die Race-Gates 16 und 17 genau einmal in Reihenfolge (`credited=16-17`, auch bei Wand und Wiedereinstieg), die Abkürzungsläufe erreichen das Gate nach der Route (`gate_t` gesetzt, Ergebnis `complete`); in den zwölf Rennen zählt jede Runde (Rundenzahl 7 / 9 / 11 / 3 des Profils erreicht). Die Route vergibt kein Race-Gate (Regel in `routes.lua`, Gate `tests/track_elements.lua`). Kein Teleport: die einzigen Ortswechsel sind die vorhandenen Wiedereinstiege (gesehen: `stationary`).

### 10.6 Befunde S5-21 und Übergaben

| ID | Befund | Beleg | Maßnahme |
|---|---|---|---|
| S21-1 | **HUD zeigt bei aktiver Route zwei Zeilen mit demselben Namen** (`<NAME> / HOLD THE LINE` und `<NAME> / FOLLOW THE ROUTE`), klein (rund 11 px bei 1280 × 800) und über dem Kart | Bilder `build/evidence/s5-21-shots/route-*-1280x*-t03.0.png`; `game/ui/hud/present.lua:125,131` | Zunächst keine Änderung (HUD, UI-Sprint); auf Auftrag des Inhabers danach behoben (eine Zeile, größer, über dem Kart; siehe `11-open-issues.md` §4t O-83). **O-83 DONE** |
| S21-2 | **Die analytischen Geschwindigkeitsfenster in 3.6 waren für `speaker` 1,4 bis 1,6 m/s zu optimistisch** (Flugzeit gemessen 1,17 / 1,57 s statt 1,25 / 1,64 s): Anfang des Landestreifens ab 18,5 (normal) und 21,0 m/s (risk). Die Reserve zum Höchsttempo ist 6,5 und 4,0 m/s | Pad-Läufe `s18 s20 s21` | Dokument korrigiert (3.6), Gate TE-T2 bleibt (Datenregel mit Entwurfsflugzeit). **O-84** |
| S21-3 | **B gewinnt mit dem Pad +3,0 s, 20 % über dem Entwurfswert (2,5 s); Regen +3,3 s** | 10.2 | Keine Änderung, nicht unverhältnismäßig (3,9 % einer Runde, KI +2,0 s); vergleichen in S5-26 |
| S21-4 | **Schmale Risiko-Rampe im Starkregen: schräge Diagonale aus der Mitte endet 4 von 4 im Wiedereinstieg `stationary`**, trocken in 4 von 4 mit einem Wandkontakt und perfekter Landung | 10.3, `baseline/S5-21-iron-chorus-risk-late.txt` | Keine Änderung (erkennbares Risiko, fahrbare Rückkehr). **O-84** |
| S21-5 | Die Straßenmitte (Spur 0) streift die Flanke der normalen Rampe; Spur +2 ist die freie Gasse | Referenzlauf, Gate (neu) in `tests/track_elements.lua` | Pin gesetzt; keine Änderung |
| S21-6 | **Im Regen verliert die KI an B in 4,4 % der Durchfahrten eine Wand** und gewinnt trotzdem gegen die Straße | 10.5 | Keine Änderung (geschützte KI); Daten für S5-26 |
| S21-7 | **Sprung B fehlt** | 10.4 | O-81 (Track Engineering) |

Nicht gefunden: ein falsches Race-Gate, ein Landeteleport, eine Rampe ohne erreichbaren Landestreifen, einen Wiedereinstieg ohne Rückkehr, eine Route, die ein Rennen blockiert, eine sichere Abkürzung mit unverhältnismäßigem Bonus.

### 10.7 Nicht geprüft (NOT TESTED)

Ein Mensch (Hand, Lenkrad, echtes Gamepad; das virtuelle Pad ist kein Mensch); ein Mensch mit der KI im Verkehr auf einer Route (die Engine-Läufe parken die anderen Karts; Verkehr nur über die zwölf-Fahrer-Rennen der KI ohne Engine); Verschleiß und Reifenwahl in der Engine (nur Rennen ohne Engine mit Verschleiß der Profile, Legendary Set 11 Runden); Starkregen in den Rennen ohne Engine (Szenario `rain_front` Wettersaat 21, nicht der erzwungene Starkregen der Engine); Schnee (Iron Chorus hat keine Schneelage); Bilder bei Regen; Spur-Fehler größer als 4,4 m auf der normalen Rampe.

## 11. S5-22: Razorline Riot, jedes Element einzeln (Engine, Gamepad-Pfad, Rennen mit der KI)

Start-Commit `230895f8`, Branch `0.2.0-alpha.1`. Kein Spielcode geändert (`git diff 230895f8 -- game/core game/app game/ui game/worlds game.project` leer). Geändert wurden nur das Opt-in-Fixture `game/main/cut_probe.lua` (Protokollfeld `rec=` der Zeilen `CUT_PAD`), die Entwicklungsprobe `tools/validation/ramp_probe.py` und ein Pin in `tests/track_elements.lua`. Werkzeug, Pilot und Messbasis wie in 10.1 (virtuelles Xbox-Gamepad, Fahrer 1, andere Karts geparkt, Trockenreifen, Rennlinie Pure-Pursuit, Start 36 m vor dem Mundloch bis zum nächsten Race-Gate). Straße als Referenz: Pilot auf der Hauptstraße mit gleichem Tempo; nach einem Sturz fährt der Pilot nach dem Wiedereinstieg auf der Straße weiter.

### 11.1 Bestand (Register, unverändert gegenüber Abschnitt 3.2)

| Element | Vorhanden | Anmerkung |
|---|---|---|
| Abkürzung A `catwalk_cut` | ja | Brücke mit Sprung, 124 m statt 154 m Straße, Gate 17 |
| Abkürzung B | **FEHLT** | Razorline Riot führt genau eine Abkürzung (O-81, Track Engineering); kein Neubau |
| Sprung A `kicker` (Paar) | ja | `kicker_normal` Offset −5,0, 6,2 m breit; `kicker_risk` Offset +4,9, 4,4 m breit; Landestreifen normal 18–38 m, Risiko 30–48 m |
| Sprung B `cut_kicker` (Routensprung) | ja | Rampe auf der Catwalk Cut, Offset 0, 5,0 m breit; das Routendeck ist die Landung |

Die freie Gasse zwischen den Rampen des Kicker-Paars läuft von −1,9 bis +2,7 m (Mitte +0,4 m, 4,6 m breit); die Straßenmitte (Spur 0) liegt also frei, anders als auf Iron Chorus (Pin in `tests/track_elements.lua`, 289 Assertions; Mutation Breite 4,5 rot).

### 11.2 Abkürzung A `catwalk_cut` (Pad, Zeit bis zum Folge-Gate)

| Fall | Ergebnis | Zeit (s) | Straße gleiches Tempo (s) | Gewinn (s) | Absprung / Landung (m/s), Flug (s), Aufprall (m/s) | Wand / Wiedereinstieg |
|---|---|---|---|---|---|---|
| Pad sauber, 22 m/s | complete | 7,18 | 8,93 | **+1,75** (Entwurf 3,3) | 22,4 / 22,1, 1,20 s, 10,4 | 0 / 0 |
| Pad mit Lenkwackeln (0,07) | complete | 7,17 | 8,93 | +1,76 | 22,2 / 22,5 | 0 / 0 |
| 25 m/s | complete | 6,48 | 8,05 | +1,57 | 25,0 / 25,0 | 0 / 0 |
| 18 m/s | complete | 8,62 | 10,67 | +2,05 | 18,6 / 19,1, 1,23 s, 11,0 | 0 / 0 |
| 17 m/s (O-89) | complete | 9,10 | – | – | 17,0 / 18,0, 1,28 s, 11,8 | 0 / 0 |
| 16 m/s (O-89) | `failed:deck` (zu kurz, Landung vor dem Deck), 1 Wiedereinstieg | 10,28 | – | – | 16,5 / 15,0, 1,45 s, 14,5 | 0 / 1 |
| 15 m/s (O-89) | `failed:recovery` (Grube) | 13,55 | – | – | 15,3 / 0,3, 1,45 s, 14,5 | 2 / 1 |
| 14 m/s, Tempo gehalten | `failed:recovery` (Sturz in die Grube, `deck_offroad` 59) | 14,30 | 13,45 | −0,85 (Straße mit 14 m/s, **nicht** die Basis von S5-20) | 14,2 / 0,0, 1,45 s, 14,5 | 1 / 1 |
| 10 m/s, Tempo gehalten | `failed:recovery` | 18,30 | 18,35 | ±0,0 (Straße mit 10 m/s, nicht die Basis von S5-20) |
| **Sturz auf der Basis von S5-20** (Start mit 14 / 10 m/s, nach dem Wiedereinstieg Straße mit 22 m/s) | `failed:recovery` | 12,55 / 14,47 | 8,85 (Straße mit 22 m/s) | **−3,70 / −5,62** | 14,4 / 10,1 | 1 / 1 | 11,6 / 10,2, 1,45 s, 14,5 | 1 / 1 |
| seitlich 1,5 / 3,0 / 4,5 / 6,0 / 9,0 m versetzt, 22 m/s | complete (5 von 5) | 7,18 bis 7,23 | – | +1,7 | 22,2 bis 22,9 | 0 / 0 |
| Schrägeinfahrt: Versatz 2 / 4 / 6 m, 14 m vor dem Mundloch (rund 8° / 16° / 23°) | complete (3 von 3) | 7,22 / 7,25 / 7,60 | – | +1,7 / +1,7 / +1,3 | 22,0 bis 22,9 | 0 / 0 |
| Schrägeinfahrt 9 m (rund 33°) | complete | 8,12 | – | +0,8 | 22,9 / 22,1 | **1** / 0 |
| Schrägeinfahrt 12 m (rund 40°) | `recovery`: Rampe nie erreicht, drei Wände | 13,98 | – | −5,0 | – | 3 / 1 |
| Starkregen 22 m/s | complete | 7,17 | 9,40 (**2 Wandkontakte der Referenz**) | +2,23 (Referenz gestört, nicht belastbar) | 22,5 / 22,5 | 0 / 0 |
| Starkregen 18 m/s | complete | 8,65 | 10,77 | +2,12 | 18,0 / 18,5 | 0 / 0 |
| Starkregen 14 m/s | `failed:recovery` | 14,15 | nicht gemessen | – | 14,4 / 0,1 | 1 / 1 |
| Starkregen, seitlich 3,0 m | complete | 7,20 | – | – | 22,3 / 22,3 | 0 / 0 |
| KI-Pilot normal / zu langsam / schräg (S5-20) | complete / `failed:recovery` / `failed:deck` | – | – | +2,16 / −3,25 / +1,00 (1 Wand) | – | – |

Lesart: **(1) Das Mindesttempo (Pad) liegt bei rund 17 m/s am Absprung** (17,0 m/s über die Lücke mit 1,28 s Flug und Landung auf dem Deck; 16,5 m/s zu kurz, Landung 15,0 m/s vor dem Deck, `failed:deck`; 15 und 14 m/s Sturz in die Grube; O-89 erledigt). Der KI-Pilot von S5-20 schaffte 18,1 m/s. Das Höchsttempo ist 25 m/s, die Reserve beträgt also 8 m/s (Gate: mindestens 5). **(2) Die Lücke bestraft einen Sturz deutlich:** auf der Basis von S5-20 (Start mit 14 oder 10 m/s, nach dem Wiedereinstieg Straße mit 22 m/s) kostet der Sturz **3,70 s (14 m/s) und 5,62 s (10 m/s)** gegen die Straße mit 22 m/s (8,85 s). S5-20 misst 2,32 s und 4,54 s (Basis: KI nach dem Wiedereinstieg, Bezug Sicherheitsrunde 9,43 s). Beide Messungen haben dieselbe Reihenfolge; die Abweichung von 1,1 bis 1,4 s liegt an Pilot gegen KI nach dem Wiedereinstieg und an der Referenz (Straße des Piloten 8,85 s, Sicherheitsrunde der KI 9,43 s); die Anteile sind nicht getrennt (O-87 abgeglichen, Rest NOT MEASURED). Hält der Pilot sein niedriges Tempo bis zum Gate (Zeilen „Tempo gehalten"), ist der Vergleich gegen die langsame Straße fast neutral (−0,85 s, ±0,0 s): das ist keine Strafe, der frühere Satz „kostet bei 10 m/s nichts“ (erste Fassung dieses Abschnitts) war ein Basisfehler und ist ersetzt. **(3) Der Eingang verzeiht Positionsfehler** (bis 9 m seitlich vor dem Mundloch sauber, Schrägeinfahrt bis rund 33° mit einer Wand) und scheitert erst bei einem Versatz von 12 m auf 14 m. **(4) Der Pad-Gewinn von 1,75 s ist niedriger als der Entwurf (3,3 s):** der Entwurf rechnet (Länge durch Zeit) die Route mit 23,0 m/s und die Straße mit 17,7 m/s; der Pilot hält auf beiden Wegen 22 m/s und fährt die Straße damit schneller, als der Entwurf annimmt. Die Rennen der KI geben +1,0 bis +1,8 s (11.5).

### 11.3 Sprung A `kicker_normal` und `kicker_risk` (Pad, trocken)

Zeitreferenz ohne Rampe auf der freien Spur +0,4 m: 7,6 s bei 22 m/s, 6,9 s bei 25 m/s. Alle Läufe: ein Absprung, Race-Gates 2 und 3 in dieser Reihenfolge gutgeschrieben, Ende erreicht, Wiedereinstieg 0.

| Rampe | Fall | Landung (vorwärts / seitlich vom Knoten 21, m) | Landezone | Zeit (s) | Wand |
|---|---|---|---|---|---|
| normal (Streifen 18–38 m, sauber) | 12 m/s | 15,9 / −4,4 | keine (vor dem Streifen) | 13,5 | 0 |
| | 15 | 18,6 / −4,2 | **sauber** | 10,8 | 0 |
| | 18 / 20 / 21 | 21,5 / 23,4 / 24,4 | sauber | 9,1 / 8,3 / 7,9 | 0 |
| | 22 | 25,6 / −3,9 | sauber | 7,6 (±0,0 gegen die Straße) | 0 |
| | 25 | 28,0 / −3,8 | sauber | 6,9 (±0,0) | 0 |
| | a10 / a20 / late (22) | 25,5 / 25,1 / 25,6; seitlich −6,0 / −7,4 / −7,6 | sauber | 7,6 | 0 |
| risk (Streifen 30–48 m, perfekt) | 12 / 15 / 18 m/s | 21,3 / 25,6 / 29,7 | keine (18 m/s: 0,3 m zu kurz) | 13,7 / 11,1 / 9,5 | 0 |
| | 20 | 32,4 / 3,8 | **perfekt** | 8,2 | 0 |
| | 21 / 22 / 25 | 33,4 / 34,7 / 38,1 | perfekt | 7,9 / 7,4 / 6,8 | 0 |
| | a10 (22) | 35,2 / 5,6 | perfekt | 7,5 | 0 |
| | a20 / late (22) | 32,2 / 32,4; seitlich 6,1 | perfekt | 8,3 / 9,2 | 1 / 1 |

Flugzeit 1,00 s (normal) und 1,37 bis 1,38 s (risk), Aufprall 8,9 bis 9,2 und 12,6 bis 12,9 m/s. **Starkregen (erzwungen):** normal `s20 s22 a20 late` 4 von 4 sauber, 0 Wände; risk `s20 s22 a20 late` 4 von 4 perfekt (`a20` und `late` je 1 Wand), `late` mit vier Wiederholungen 4 von 4 perfekt mit 1 Wand und **0 Wiedereinstiegen** (9,3 bis 9,5 s) — anders als der Iron-Chorus-Befund O-84 (b). Rohzeilen `baseline/S5-22-razorline-ramps.txt`, `-ramps-rain.txt`, `-risk-late-rain.txt`.

Lesart: **(1) Die Fenster:** der Anfang des Landestreifens wird gemessen ab 15 m/s (normal; 14 m/s zu kurz) und ab 19 m/s (risk; 18 m/s 0,3 m zu kurz); die Grenzen liegen damit zwischen 14 und 15 und zwischen 18 und 19 m/s (Feinläufe 13, 14 und 19 m/s, `baseline/S5-22-razorline-ramps-window.txt`). Die analytische Tabelle (3.6) gibt 12,9 und 17,3 m/s, ist also wie bei `speaker` 1,5 bis 2 m/s zu optimistisch (Flugzeit 1,00 / 1,38 s statt 1,08 / 1,45 s). Die Reserve zum Höchsttempo (25 m/s) ist 10 m/s (normal) und 6 m/s (risk). Die Regel „mindestens 5 m/s Reserve" (Gate TE-T2) ist erfüllt, beim Risiko knapp. **(2) Die Rampen kosten und bringen:** normal zeitneutral, risk −0,2 s bei 22 m/s und −0,1 s bei 25 m/s mit perfekter Landung (Belohnung klein und stabil); ein später oder 4,4 m versetzter Eintritt auf die schmale Rampe kostet eine Wand und 0,9 bis 1,8 s. **(3) Fehlerverhalten:** eine zu schwache Anfahrt endet auf der Straße vor dem Streifen, es gibt weder Sturz noch Wiedereinstieg (Bewertung der Rampe: Vorsprung nur mit Tempo).

### 11.4 Sprung B `cut_kicker` (Routensprung)

Er ist Teil der Catwalk Cut und wird mit ihr gefahren (11.2): in jedem Pad-Lauf, der die Route erreicht, genau ein Absprung (`jumps=1`, Flugzeit 1,20 s bei 22 und 25 m/s, 1,23 bis 1,25 s bei 18 m/s, Aufprall 10,4 m/s bei 22 und 25 m/s, 11,0 bis 11,2 m/s bei 18 m/s, trocken wie im Regen), die Landung ist das Routendeck. Bei 14 und 10 m/s fliegt er (1,45 s) und die Route endet im Sturz (`failed:recovery`, 11.2). Keine eigene Landezone, kein Race-Gate (Gate `tests/track_elements.lua`: Routenkicker haben keinen Landestreifen). In den zwölf Rennen der KI springt jede Einfahrt (371 von 371 in den sechs neuen Rennen).

### 11.5 Rennen mit der echten KI (sechs weitere Rennen, Razorline Riot)

Wie 10.5: echte Laufzeit, zwölf Fahrer, Autoplay, analytischer Boden, Profil-Reifen mit Boxenstopps, Lua 5.5. Neue Seeds (S5-20 fuhr 731/741): Headliner (7 Runden) 751, 761, 771 klar (Wettersaat 11); Headliner 751, 761 mit `rain_front` (21); Encore 751 (9 Runden) klar. Rohzeilen `baseline/S5-22-razorline-census.txt`.

| Rennen | `catwalk_cut` Einfahrten / Fehler / Quote / Gewinn je Durchfahrt | `kicker_normal` sauber | `kicker_risk` perfekt / Abflüge | Ende (Zeit s, Wände, Wiedereinstiege) |
|---|---|---|---|---|
| Headliner 751 klar | 58 / 0 / 69 % / +1,37 s | 69 von 71 | 9 / 9 | beendet, 541,2, 1, 0 |
| Headliner 761 klar | 62 / 0 / 74 % / +1,38 s | 66 von 66 | 18 / 18 | beendet, 541,2, 1, 0 |
| Headliner 771 klar | 58 / 0 / 69 % / +1,23 s | 61 von 62 | 20 / 21 | beendet, 548,2, 1, 0 |
| Encore 751 klar (9 Runden) | 74 / 0 / 69 % / +1,02 s | 86 von 88 | 16 / 19 | beendet, 716,8, 2, 0 |
| Headliner 751 Regen | 60 / 0 / 71 % / +1,83 s | 72 von 73 | 8 / 8 | beendet, 565,4, 10, 1 |
| Headliner 761 Regen | 59 / 0 / 70 % / +1,74 s | 59 von 59 | 21 / 21 | beendet, 565,3, 6, 0 |

Zusammen mit den sechs Rennen aus S5-20 sind das zwölf Rennen auf Razorline Riot, **alle beendet**: (1) **Nutzung** der Catwalk Cut 58 bis 77 % in den Rennen mit Profil-Rundenzahl (das Warm-up aus S5-20 liegt bei 19 %, Grund nicht erhoben), **0 Fehler in 371 neuen Einfahrten** und in allen Rennen aus S5-20. (2) **Gewinn** +1,0 bis +1,4 s trocken, +1,7 bis +1,8 s im Regen (die Straße ist dort 0,7 bis 0,8 s langsamer); gemessen wird Sieg der Route gegen die Straße am selben Gate. (3) **Sprünge:** normale Rampe 413 von 419 Abflügen sauber (98,6 %), Risiko-Rampe 92 von 96 perfekt (95,8 %); bei den übrigen Abflügen blieb die Wertung aus (Ursache und Ort nicht erhoben). (4) **Wände:** 1 bis 2 trocken, 6 bis 10 im Regen, aber keine an der Catwalk Cut (Fehler 0); an welcher Stelle sie liegen, ist nicht erhoben (**NOT MEASURED**). (5) Wiedereinstieg: 1 in 6 Rennen (Regen), Ort nicht erhoben.

### 11.6 Befunde S5-22 und Übergaben

| ID | Befund | Beleg | Maßnahme |
|---|---|---|---|
| S22-1 | **Die Catwalk Cut gewinnt +1,75 s (Pad) und +1,0 bis +1,8 s (KI), nicht die entworfenen 3,3 s.** Die Route wird trotzdem in 58 bis 77 % der Durchfahrten gewählt, ohne einen Fehler | 11.2, 11.5 | Keine Änderung; Vergleichswert für S5-26 |
| S22-2 | **Das Mindesttempo der Catwalk Cut liegt bei rund 17 m/s am Absprung** (16,5 m/s fällt, 17,0 m/s gelingt), die Reserve zum Höchsttempo 8 m/s. **Der Sturz kostet 3,70 s (14 m/s) und 5,62 s (10 m/s) gegen die Straße mit 22 m/s** (S5-20: 2,32 / 4,54 s, gleiche Reihenfolge, 1,1 bis 1,4 s Abweichung durch Pilot und Referenz) | 11.2, `baseline/S5-22-razorline-routes-o87-o89.txt`, `-routes-fall.txt` | Keine Änderung; **O-87 und O-89 erledigt** (Rest der Abweichung NOT MEASURED) |
| S22-3 | **Fenster des Kicker-Paars gemessen: Anfang des Streifens ab 15 m/s (normal), ab 19 m/s (risk)**, analytisch 12,9 / 17,3; Reserve zum Höchsttempo bei risk 6 m/s (knapp über dem Gate TE-T2) | 11.3 | Dokument korrigiert (3.6); Entscheidung mit O-84 in S5-26 |
| S22-4 | Die freie Spur zwischen den Rampen (−1,9 bis +2,7 m) ist die Straßenmitte; anders als auf Iron Chorus (S21-5) streift man die Rampe nicht | 11.1, Pin | Pin gesetzt, keine Änderung |
| S22-5 | Im Starkregen kein Wiedereinstieg an der schmalen Risiko-Rampe (4 von 4 Wiederholungen), anders als Iron Chorus O-84 (b); nur Wandkontakt bei spätem Eintritt | 11.3 | Keine Änderung; Daten für S5-26 |
| S22-6 | **HUD: der Hinweis `CATWALK CUT  /  HOLD THE LINE` überdeckte bei 1280 × 800 den Helm des Karts** (bei 1280 × 720 stand er darüber) | Bilder `route-catwalk_cut-pad-1280x800-t02.5.png` vor und nach der Änderung (lokal) | **Behoben auf Auftrag des Inhabers (O-86):** `HOLD_Y` 84 → 110, `BC` bis 404; hud-Prüfungen bestanden; siehe `08-accessibility.md` §3 |
| S22-7 | Messfehler der eigenen Probe gefunden und abgestellt: mehrere Bilder in einem Lauf halten den Piloten an, das Kart verlässt die Straße (erster Bildlauf: 16,3 s, drei Wände, „OFF TRACK“ im Bild). Seitdem **ein Bild je Lauf**; Hinweis im Kopf von `ramp_probe.py` | 22 Bilder neu aufgenommen | Die 28 Bilder aus S5-21 wurden danach einzeln neu aufgenommen (26 Bilder, alle Aussagen aus `08-accessibility.md` §2 bestätigt): **O-88 erledigt** |
| S22-8 | **Abkürzung B fehlt** | 11.1 | O-81 (Track Engineering) |

Nicht gefunden: ein falsches Race-Gate, ein Landeteleport, eine Rampe ohne erreichbaren Landestreifen, ein Wiedereinstieg ohne Rückkehr, eine Route, die ein Rennen blockiert, ein Fehler der KI an der Route (0 von 371), eine sichere Abkürzung mit unverhältnismäßigem Bonus.

### 11.7 Nicht geprüft (NOT TESTED)

Ein Mensch (Hand, Lenkrad, echtes Gamepad; das virtuelle Pad ist kein Mensch); ein Mensch mit der KI im Verkehr auf der Catwalk Cut oder an den Kickern (die Engine-Läufe parken die anderen Karts); Verschleiß und Reifenwahl in der Engine; Starkregen in den Rennen ohne Engine (nur Szenario `rain_front`); Schnee (Razorline Riot hat keine Schneelage); die Straße im Starkregen bei 14 m/s; die Streifenanfänge des Kicker-Paars feiner als 1 m/s; Bilder im Regen; Ort der Wände und Wiedereinstiege in den Rennen der KI; Lesbarkeit der Bilder auf einem Monitor (Xvfb, CPU-Rasterizer).

## 12. S5-23: Cathedral Circuit („Into the Cathedral“), jedes Element einzeln (Engine, Gamepad-Pfad, Rennen mit der KI)

Start-Commit `bcbd07a9`, Branch `0.2.0-alpha.1`. Kein Spielcode geändert; erweitert wurden nur die Entwicklungsprobe `tools/validation/ramp_probe.py` (Szenarien `s16 s17 s23`, `RAMP_BEFORE`) und `tests/track_elements.lua` (Rampen-Pin, 293 Assertions). Die Strecke heißt im Repository `cathedral_of_ash`, Anzeigename **Cathedral Circuit**; „Into the Cathedral“ ist nur ihr Musiktitel (O-01). Werkzeug, Pilot und Basis wie in 10.1 und 11 (virtuelles Xbox-Gamepad, Fahrer 1, andere Karts geparkt, Trockenreifen, Start 36 m vor dem Mundloch bis zum nächsten Race-Gate; Rampen 70 m vor dem Knoten). Straßenbreite 16 m.

### 12.1 Bestand (Register, unverändert gegenüber Abschnitt 3.3)

| Element des Pakets | Vorhanden | Anmerkung |
|---|---|---|
| Abkürzung A `cloister_cut` | ja | Korridor, 92 / 120 m, Gate 12 (Bestätigungs-Gate 3), Mundloch 6,0 m, Wand ab 6,5 × 0,50, Zeitlimit 9 s |
| Abkürzung B `broken_gallery` | ja | Brücke mit Sprung (`gallery_kicker`), 142 / 201 m, Gate 15, 5,8 m breit, Lücke, `ai_min_speed` 17,0, Zeitlimit 10 s |
| Sprung A `gap` (Paar) | ja | Knoten 274, normal Offset −5,0 (8,0 m breit, Streifen 22–44 m sauber), Risiko +5,5 (5,0 m breit, Streifen 36–58 m perfekt) |
| Sprung B `bell` (Paar) | ja | Knoten 305, normal +5,0 (8,0 m breit, Streifen 24–46 m), Risiko −5,5 (5,0 m breit, Streifen 38–60 m) |
| Fallen und Barrieren | ja, **nicht auf den Elementen** | `ruin_fall_1/2` (Knoten 39/48), `gargoyle_1/2` (Knoten 112/113, rund 70 bis 77 m vor dem Mundloch von `cloister_cut`), `bell_pendulum` (Knoten 293, rund 107 m vor den Bell-Rampen, Seite +, seitlich 4,2 m) |

Freie Gasse zwischen den Rampen: Gap −1,0 bis +3,0 m (Mitte +1,0), Bell −3,0 bis +1,0 m (Mitte −1,0), je 4,0 m breit; sie ist die Straßenreferenz der Zeitläufe (Pin in `tests/track_elements.lua`, Mutation Breite 8,5 rot).

### 12.2 Abkürzung A `cloister_cut` (Pad, Zeit bis zum Folge-Gate)

| Fall | Ergebnis | Zeit (s) | Straße gleiches Tempo (s) | Gewinn (s) | Wand / Wiedereinstieg |
|---|---|---|---|---|---|
| Pad sauber, 22 m/s | complete | 5,33 | 7,02 | **+1,69** (Entwurf 1,2) | 0 / 0 |
| Pad mit Lenkwackeln (0,07) | complete | 5,35 | 7,02 | +1,67 | 0 / 0 |
| 25 / 18 / 14 / 10 m/s | complete (4 von 4) | 4,82 / 6,48 / 8,25 / 11,33 | 6,40 / 8,35 / 10,53 / 14,48 | +1,58 / +1,87 / +2,28 / +3,15 | 0 / 0 |
| seitlich 1,5 bis 9 m versetzt | complete (5 von 5) | 5,33 bis 5,38 | – | +1,7 | 0 / 0 |
| Schrägeinfahrt Versatz 2 bis 12 m auf 14 m (bis rund 40°) | complete (5 von 5) | 5,35 bis 5,40 | – | +1,6 bis +1,7 | 0 / 0 |
| Sturz auf der Basis von S5-20 (`fall10`, `fall14`) | complete: einen Sturz gibt es nicht | 11,28 / 8,25 | – | – | 0 / 0 |
| Starkregen 22 / 18 / 14 m/s, seitlich 3 m | complete | 5,35 / 6,48 / 8,25 / 5,35 | 7,00 / 8,40 / – / – | +1,65 / +1,92 | 0 / 0 |
| KI-Pilot normal / langsam / schräg (S5-20, hier erneut gefahren, Zahlen identisch) | complete / complete / complete | 5,42 / 9,68 / 6,62 | Sicherheitsrunde 6,33 | +0,91 / −3,35 / **−0,29 (2 Wände)** | 0 / 0 / 2 |

Lesart: **(1) Der Kreuzgang ist die fehlerverzeihendste Route** des Spiels: das Pad kann keinen Fehler machen, den es bei der Anfahrt nicht ausgleicht (auch 12 m Versatz 14 m vor dem Mundloch klappt), es gibt keine Lücke und keinen Sturz. Der einzige Preis eines Fehlers sind die Wandberührungen (S5-20: schräg, ohne Lenkung, zwei Wände, **−0,29 s** gegen die Sicherheitsrunde, die Strafe der Wand ist ein Tempofaktor 0,5 ab Schwere 6,5). **(2) Gewinn** +1,7 s (Pad, gegen eine Straße mit gleichem Tempo) und +0,8 bis +1,2 s (KI); ein langsamer Fahrer gewinnt mehr (+3,15 s bei 10 m/s), weil die Route 28 m kürzer ist. **(3) Gewicht des Bonus:** rund 1 % einer Runde (Headliner rund 100 s je Runde). Ein „unverhältnismäßiger Zeitbonus“ liegt nicht vor; ebenso kaum ein Risiko (Befund S23-1).

### 12.3 Abkürzung B `broken_gallery` und Sprung `gallery_kicker` (Pad)

| Fall | Ergebnis | Zeit (s) | Straße gleiches Tempo (s) | Gewinn (s) | Absprung / Landung (m/s), Flug (s), Aufprall (m/s) | Wand / Wiedereinstieg |
|---|---|---|---|---|---|---|
| Pad sauber, 22 m/s | complete | 8,42 | 11,42 | **+3,00** (Entwurf 2,8) | 21,9 / 22,4, 1,23 s, 10,8 | 0 / 0 |
| Pad mit Lenkwackeln | complete | 8,42 | 11,42 | +3,00 | 22,2 / 22,6 | 0 / 0 |
| 25 / 18 m/s | complete | 7,57 / 10,18 | 10,30 / 13,78 | +2,73 / +3,60 | 25,0 / 25,0; 18,9 / 18,1 | 0 / 0 |
| 17 m/s | complete | 10,78 | – | – | 17,0 / 17,2, 1,30 s, 11,8 | 0 / 0 |
| **16 m/s** | complete (ein Bild neben dem Deck bei der Landung, `deck_offroad` 1) | 11,42 | – | – | 16,4 / 15,5, 1,37 s, 12,9 | 0 / 0 |
| **15 m/s** | `failed:deck` (Sturz auf den Hof, Flug 2,15 s, Aufprall 25,6) | 14,15 | – | – | 15,2 / 15,1 | 0 / 1 |
| 14 / 10 m/s, Tempo gehalten | `failed:deck` | 14,62 / 18,68 | 17,42 / 24,10 | +2,80 / +5,42 (schneller als die gleich langsame Straße: das ist **kein** Maß für den Sturz, nicht die Basis von S5-20) | 14,8 / 10,5 | 0 / 1 |
| **Sturz auf der Basis von S5-20** (Start mit 14 / 10 m/s, danach 22 m/s) | `failed:deck` | 13,42 / 15,87 | 11,42 | **−2,00 / −4,45** (S5-20: −3,37 / −4,84 gegen die Sicherheitsrunde der KI 10,28 s; die absoluten Zeiten 13,42 und 15,87 gegen 13,65 und 15,12 stimmen auf 0,2 bis 0,8 s) | 14,8 / 10,0 | 0 / 1 |
| seitlich 1,5 bis 9 m versetzt | complete (5 von 5) | 8,40 bis 8,48 | – | +3,0 | 22,3 bis 23,1 | 0 / 0 |
| Schrägeinfahrt Versatz 2 / 4 / 6 / 9 m | complete (4 von 4) | 8,42 / 8,47 / 8,53 / 8,90 | – | +3,0 / +2,95 / +2,89 / +2,52 | 22,1 bis 22,8 | 0 / 0 |
| Schrägeinfahrt 12 m (rund 40°) | Route **nicht gutgeschrieben** (`open`): Wand am Eingang (Tempo 22 → 8 m/s), danach trotzdem über die Brücke und den Sprung | 9,53 | – | +1,89 | 23,4 / 22,0 | 1 / 0 |
| Starkregen 22 / 18 / 17 / 16 m/s | complete (4 von 4, 16 m/s mit einem Bild neben dem Deck) | 8,42 / 10,18 / 10,75 / 11,33 | 11,40 / 13,73 | +2,98 / +3,55 | 21,9 / 19,4 / 18,4 / 16,5 | 0 / 0 |
| Starkregen 15 / 14 m/s, seitlich 3 m | `failed:deck`, `failed:deck`, complete | 14,12 / 14,60 / 8,43 | – | – | 15,2 / 14,5 / 22,1 | 0 / 1 |
| KI-Pilot normal / langsam / schräg (S5-20, erneut gefahren, Zahlen identisch) | complete / `failed:deck` / `failed:recovery` | 8,50 / 14,55 / 16,28 | Sicherheitsrunde 10,28 | +1,78 / −4,27 / −6,00 (1 Wand) | – | – |

Lesart: **(1) Das Mindesttempo am Absprung liegt bei rund 16 m/s** (16,4 m/s gelingt, 15,2 m/s fällt; Entwurf und Register 17,7, Daten-Hinweis 17,0): die Reserve zum Höchsttempo 25 m/s beträgt rund 9 m/s. **(2) Gewinn und Preis:** +3,00 s (Pad gegen eine Straße mit 22 m/s), +1,8 bis +2,4 s (KI gegen ihre eigene Straße). Der Sturz kostet 2,00 s (14 m/s) und 4,45 s (10 m/s) gegen die Straße mit 22 m/s und stimmt in den absoluten Zeiten mit S5-20 überein; die Route ist erkennbar riskant (Lücke 2,15 s Flug, Hof darunter) und fahrbar zurück (ein Wiedereinstieg, Gate 15 und 16 gutgeschrieben). **(3) Der Eingang verzeiht** (Versatz bis 9 m, Schrägeinfahrt bis rund 33° sauber). **(4) Der Starkregen ändert das Ergebnis des Pads nicht** (Gewinn +2,98 s, dieselben Grenzen); die Sturzfälle der KI im Regen stehen in 12.6. **(5) Die Schrägeinfahrt um 12 m** zeigt eine Eigenschaft der Regel in `routes.lua` (Route nur gutgeschrieben, wenn das Eingangs-Gate auf dem Deck überfahren wird): wer das Deck seitlich erreicht, springt dieselbe Brücke, bekommt aber weder Gutschrift noch Ausgangsschub; kein zusätzlicher Gewinn gegenüber der Route, daher kein Eingriff.

### 12.4 Sprung A `gap` und Sprung B `bell` (Pad, trocken)

Zeitreferenz ohne Rampe auf der freien Spur (Gap +1,0 m, Bell −1,0 m): Gap 8,0 s bei 22 m/s und 7,1 s bei 25 m/s, Bell 8,4 und 7,5 s. Alle Läufe: ein Absprung, Race-Gates 17 und 18 (Gap) beziehungsweise 20 und 21 (Bell) in dieser Reihenfolge einmal gutgeschrieben, Ende erreicht, Wiedereinstieg 0, Wand 0 außer den genannten Fällen.

| Rampe | Anfahrt (m/s) | Landung | Zeit (s) |
|---|---|---|---|
| `gap_normal` | 12 / 14 / 15 | keine Landezone (vor dem Streifen) | 14,0 / 12,0 / 11,3 |
| | **16** / 17 / 18 / 19 / 20 / 21 | **sauber** | 10,6 / 10,1 / 9,6 / 9,0 / 8,7 / 8,3 |
| | 22 / 23 / 25 | sauber | 8,0 (±0,0 gegen die Straße) / 7,6 / 7,1 (±0,0) |
| | `a10`, `a20`, `late` (22) | sauber | 8,3 / 8,0 / 7,9 |
| `gap_risk` | 12 bis 19 | keine (19 m/s: 9,6 s) | 14,2 / 12,8 / 12,0 / 11,3 / 10,7 / 10,1 / 9,6 |
| | **20** / 21 / 22 / 23 / 25 | **perfekt** | 8,7 / 8,3 / 8,0 (**±0,0 gegen die Straße**) / 7,7 / 7,1 (±0,0) |
| | `a10` / `a20` / `late` (22) | perfekt | 7,9 / 8,1 (1 Wand) / 8,4 (1 Wand) |
| `bell_normal` | 12 / 14 / 15 / 16 / 17 | keine | 15,0 / 13,0 / 12,1 / 11,4 / 10,7 |
| | **18** / 19 / 20 / 21 | **sauber** | 10,2 / 9,7 / 9,2 / 8,8 |
| | 22 / 23 / 25 | sauber | 8,4 (±0,0) / 8,1 / 7,6 (+0,1) |
| | `a10`, `a20`, `late` (22) | sauber | 8,4 / 8,4 / 8,4 |
| `bell_risk` | 12 bis 19 | keine | 15,2 / 13,0 / 12,2 / 11,4 / 10,7 / 10,2 / 9,7 |
| | **20** / 21 / 22 / 23 / 25 | **perfekt** | 8,9 / 8,4 / 8,1 (**−0,3**) / 7,7 / 7,3 (−0,2) |
| | `a10` / `a20` / `late` (22) | perfekt | 8,0 / 8,4 (1 Wand) / 10,1 (**1 Wand, +1,7 s**) |

Flugzeit: Gap 1,13 s (normal) und 1,57 s (Risiko), Bell 1,15 bis 1,17 s und 1,63 bis 1,65 s; Aufprall 10,3 bis 10,9 und 14,6 bis 15,5 m/s (analytisch 1,21 / 1,64 s und 1,24 / 1,70 s). **Starkregen (erzwungen):** beide Paare `s20 s22 a20 late`: normal 4 von 4 sauber ohne Wand, Risiko 4 von 4 perfekt (`a20` und `late` je 1 Wand, **0 Wiedereinstiege**); Zeiten wie trocken (Gap-Risiko `late` 9,0 statt 8,4 s, Bell-Risiko `late` 10,4 statt 10,1 s). Rohzeilen `baseline/S5-23-cathedral-{gap,bell}-{dry,rain}.txt`.

**Pendel vor dem Bell** (Start 125 m vor dem Knoten, Lauf durch das Pendel, `RAMP_BEFORE=125`): normal 10,7 s, Risiko 10,3 s, Straße 10,6 s — dieselben Unterschiede wie ohne Pendel (+0,1 / −0,3 s), keine Wand, kein Wiedereinstieg. Ob das Pendel in diesen Läufen die Linie des Karts kreuzte, ist nicht erhoben (**NOT MEASURED**); es liegt auf der Seite +, wo die normale Bell-Rampe liegt.

Lesart: **(1) Die Fenster** (erster gemessener Streifentreffer): Gap normal ab 16 m/s (15 nicht), Gap Risiko ab 20 m/s (19 nicht), Bell normal ab 18 m/s (17 nicht), Bell Risiko ab 20 m/s (19 nicht). Die analytische Tabelle (3.6) gibt 14,5 / 18,6 / 15,8 / 18,8 m/s, ist also 1,0 bis 2,2 m/s zu optimistisch, wie bei den Paaren von Iron Chorus und Razorline. **(2) Reserve zum Höchsttempo (25 m/s):** Gap normal 9 m/s, Bell normal 7 m/s, **beide Risiko-Rampen 5,0 bis 6,0 m/s** (genau an der Regel „mindestens 5 m/s“, Gate TE-T2, erfüllt). **(3) Zeitwirkung:** die normale Rampe ist zeitneutral (±0,0 bis +0,1 s), die Risiko-Rampe bringt am Bell −0,3 s (22 m/s) und −0,2 s (25 m/s), **am Gap ±0,0 s**: die Risiko-Rampe des Gap zahlt in der Zeit gar nichts, während ein später oder versetzter Eintritt eine Wand und bis zu 1,7 s kostet (Bell, `late`; Befund S23-4). **(4) Fehlerverhalten:** eine zu schwache Anfahrt endet auf der Straße vor dem Streifen, ohne Sturz oder Wiedereinstieg. **(5)** Das Pendel vor dem Bell: kein Einfluss in den zwei Läufen (siehe oben).

### 12.5 Rennen mit der echten KI (sechs weitere Rennen, Cathedral Circuit)

Wie 10.5 und 11.5: echte Laufzeit, zwölf Fahrer, Autoplay, analytischer Boden, Profil-Reifen mit Boxenstopps, Lua 5.5. Neue Seeds (S5-20: 731/741): Headliner (7 Runden) 751, 761, 771 klar (Wettersaat 11); Headliner 751, 761 `rain_front` (21); Encore 751 (9 Runden). Rohzeilen `baseline/S5-23-cathedral-census.txt`.

| Rennen | `cloister_cut` Einfahrten / Fehler / Quote / Gewinn | `broken_gallery` Einfahrten / Fehler / Quote / Gewinn | Gap normal sauber / Gap Risiko perfekt | Bell normal sauber / Bell Risiko perfekt | Ende (Zeit s, Wände, Wiedereinstiege) |
|---|---|---|---|---|---|
| Headliner 751 klar | 61 / 0 / 73 % / +1,23 s | 59 / 0 / 70 % / +2,17 s | 72 von 72 / 9 von 12 | 67 von 67 / 12 von 14 | beendet, 702,7, 0, 0 |
| Headliner 761 klar | 62 / 0 / 74 % / +1,12 s | 62 / 0 / 74 % / +2,18 s | 64 von 64 / 17 von 20 | 60 von 60 / 18 von 18 | beendet, 711,2, 2, 0 |
| Headliner 771 klar | 63 / 0 / 75 % / +0,98 s | 56 / 0 / 67 % / +1,95 s | 63 von 63 / 16 von 20 | 70 von 70 / 8 von 8 | beendet, 705,5, 0, 0 |
| Encore 751 klar (9 Runden) | 80 / 0 / 74 % / +1,08 s | 65 / 0 / 60 % / +2,02 s | 84 von 84 / 22 von 24 | 79 von 79 / 23 von 23 | beendet, 916,7, 4, 0 |
| Headliner 751 Regen | 63 / 0 / 75 % / +1,12 s | 58 / **8 Sturz** / 69 % / Straße 12,08 gegen Route 9,17 s (Gelungene) | 71 von 71 / 12 von 12 | 62 von 62 / 16 von 17 | beendet, 725,9, 1, 0 |
| Headliner 761 Regen | 66 / 0 / 79 % / +0,99 s | 57 / **8 Sturz** / 68 % / Straße 11,45 gegen Route 9,27 s (Gelungene) | 64 von 64 / 19 von 20 | 58 von 58 / 16 von 16 | beendet, 737,0, 5, 0 |

Zusammen mit den sechs Cathedral-Rennen aus S5-20 (`baseline/S5-20-track-elements-census.txt`) sind das zwölf Rennen auf Cathedral Circuit, **alle beendet**: (1) **Nutzung** `cloister_cut` 73 bis 83 % in den Rennen mit Profil-Rundenzahl (Warm-up 36 %), **0 Fehler in 395 neuen und allen früheren Einfahrten**, Gewinn +0,8 bis +1,2 s; `broken_gallery` 60 bis 83 % (Warm-up 31 %), Gewinn +1,8 bis +2,4 s. (2) **Sprünge:** Gap normal 418 von 418 sauber, Gap Risiko 95 von 108 perfekt (88 %), Bell normal 396 von 396, Bell Risiko 93 von 96 perfekt (97 %); die übrigen Abflüge blieben ohne Wertung, kein Sturz. (3) **Regen an der Broken Gallery:** 8 von 58 und 8 von 57 Einfahrten enden in `failed:deck` (14 %); zusammen mit S5-20 (8 von 61) **24 von 176 (13,6 %)**, alle ohne Absprung (Einfahrten 357, Absprünge 341): die KI verliert das 5,8 m breite Deck vor dem Kicker. Die gescheiterte Durchfahrt braucht 13,5 bis 13,8 s gegen 9,2 s der gelungenen und 11,5 bis 12,1 s der Straße im Regen; sie kostet also 1,4 bis 2,2 s gegen die Straße. Das Pad bleibt im Regen auf dem Deck (12.3); die Ursache liegt in der KI-Entscheidung und ist nicht untersucht (geschützt, **O-90**). (4) Wände 0 bis 5 je Rennen, keine an `cloister_cut`; Wiedereinstiege 0.

### 12.6 Befunde S5-23 und Übergaben

| ID | Befund | Beleg | Maßnahme |
|---|---|---|---|
| S23-1 | **Der Kreuzgang hat fast kein Risiko:** das Pad kann keinen Fehler machen, den es nicht ausgleicht; die Wandstrafe kostet 0,29 s; kein Sturz, keine Lücke; Gewinn +1,7 s (Pad), +0,8 bis +1,2 s (KI), rund 1 % einer Runde. Kein unverhältnismäßiger Bonus, aber auch kein erkennbares Risiko | 12.2 | Keine Änderung (Streckenentwurf, Sprint 6); **O-92** |
| S23-2 | **Die Broken Gallery gewinnt +3,0 s (Pad) und +1,8 bis +2,4 s (KI) bei erkennbarem Risiko:** Mindesttempo am Absprung rund 16 m/s (Register 17,7), Sturz −2,00 s (14 m/s) und −4,45 s (10 m/s), fahrbare Rückkehr | 12.3 | Keine Änderung; Zahl für das Register nachgetragen |
| S23-3 | **Im Regen fällt die KI an der Broken Gallery in 13,6 % der Einfahrten vom Deck** (24 von 176, vor dem Absprung), das Pad in 0 von 5 | 12.5, 12.3 | Keine Änderung (geschützte KI); Daten für S5-26; **O-90** |
| S23-4 | **Die Risiko-Rampe des Gap zahlt ±0,0 s** (Bell −0,3 s, Razorline und Iron Chorus −0,2 s); Reserve beider Risiko-Rampen 5,0 bis 6,0 m/s | 12.4 | Keine Änderung; Abstimmung der Belohnungen in S5-26 / Sprint 6; **O-91** |
| S23-5 | Fenster der Rampen gemessen (Gap 16 / 20, Bell 18 / 20 m/s), 1,0 bis 2,2 m/s über der Rechnung; Flugzeiten 1,13 / 1,57 und 1,15 / 1,63 s | 12.4 | Dokument korrigiert (3.6) |
| S23-6 | Eine Schrägeinfahrt von rund 40° auf die Broken Gallery wird nicht gutgeschrieben, die Brücke aber trotzdem befahren | 12.3 | Keine Änderung; Beobachtung |
| S23-7 | **Pendel vor dem Bell und Gargoyles vor dem Kreuzgang:** in den ersten Läufen nicht erhoben; nachgemessen am 2026-12-03 (Abschnitt 12.8): das Pendel liegt über der Spur der normalen Rampe und trifft das Pad bei gehaltener Spur in 4 von 9 Phasen (+0,1 bis +0,8 s, Sprung sauber); die Gargoyles erreichen die Anfahrt zum Kreuzgang nicht | 12.8 | gemessen; **O-93** erledigt, **O-95** neu |
| S23-8 | Pfeiltafeln und Portale sind bei 1280 × 720 und 1280 × 800 lesbar, die helle Rampe liegt auf heller Straße (nur Chevrons und orange Linien tragen), die Zeile `CLOISTER` über dem Portal (HUD-Abschnittseinblendung, kein Text am Bogen) war klein und kontrastarm (behoben, 08 §4), der Hinweis `<NAME> / HOLD THE LINE` liegt über dem Helm, ist aber dünn auf hellem Deck | 08 §4 | **O-94** (UI-Sprint) |
| S23-9 | Race-Gates: `17-18` (Gap) und `20-21` (Bell) in allen Rampenläufen einmal, Routen `complete` bis zum Folge-Gate; zwölf Rennen mit voller Rundenzahl; kein Landeteleport | 12.3, 12.4, 12.5 | bereits korrekt |

Nicht gefunden: ein falsches Race-Gate, ein Landeteleport, eine Rampe ohne erreichbaren Landestreifen, ein Wiedereinstieg ohne Rückkehr, eine Route, die ein Rennen blockiert, ein Fehler der KI am Kreuzgang (0 von 395 neuen), eine sichere Abkürzung mit unverhältnismäßigem Bonus.

### 12.7 Nicht geprüft (NOT TESTED)

Ein Mensch (Hand, Lenkrad, echtes Gamepad); ein Mensch mit der KI im Verkehr auf den Routen und an den Rampen (die Engine-Läufe parken die anderen Karts; Verkehr nur über die zwölf-Fahrer-Rennen ohne Engine; „dichter Verkehr“ für Abkürzung B ist damit nicht auf Hand-Ebene belegt); Verschleiß und Reifenwahl in der Engine; Schnee; Wirkung des Pendels und der Gargoyles auf die Anfahrt für Mensch und KI im Verkehr (für das Pad gemessen, 12.8); Zustand der Wetter-Varianten außer erzwungenem Starkregen; Regen-Bilder; Lesbarkeit auf einem Monitor (Xvfb, CPU-Rasterizer); der Streifenanfang feiner als 1 m/s.

### 12.8 Nachtrag 2026-12-03 (auf Auftrag des Inhabers): Pendel und Gargoyles (O-93)

Aufbau: `ramp_probe.py hazard <id> <Spur> <Startabstand…>` (neu) fährt das Pad (22 m/s) auf einer festen Spur durch ein Hindernis; der Startabstand (60 bis 124 m, Schritt 8 m = 0,36 s) verschiebt die Ankunft in der Periode von 3,24 s, neun Phasen decken eine Periode ab. Dazu `RAMP_HOLD_LANE=1` (die Rampenspur von Anfang an halten) mit `RAMP_BEFORE` 125 bis 189 (neun Phasen) gegen die Straße auf Spur −1,0 als Zeitreferenz, und ein neuer Zähler `hazard_hit` im Census (KI). Rohzeilen: `baseline/S5-23-cathedral-{pendulum-sweep,gargoyle-sweep,pendulum-approach,pendulum-hold,hazard-census}.txt`.

**Pendel `bell_pendulum`** (Knoten 293, 107,4 m vor der Rampe, Spur +4,2, Radius 1,7 m, Strafe ×0,7 plus Stoß):

| Messung (Pad, 22 m/s) | Ergebnis |
|---|---|
| feste Spur +4,2 m | Treffer in 5 von 9 Phasen; Tempo danach 15,3 / 2,1 / 0,9 / 0,4 / 0,3 m/s (das Pad bleibt unter der Glocke hängen) |
| feste Spur +5,0 m (Spur der normalen Rampe) | Treffer in 4 von 9 Phasen, danach 15,5 / 0,9 / 0,05 / 0,5 m/s |
| feste Spur −1,0 und 0,0 m (freie Gasse) | 0 Treffer in 18 Läufen |
| Anfahrt zur normalen Rampe, Spur +5,0 ab Start (`bell_normal`, neun Phasen) | 4 Treffer (Phasen 133, 141, 181, 189 m): Mehrzeit gegen die Straße +0,1 / +0,3 / +0,8 / +0,8 s; in allen 9 Läufen Landung `clean`, Gates 19-20-21, keine Wand, keine Rückholung |
| Anfahrt mit der Spur wie bisher (Straßenmitte bis 60 m vor der Rampe), normale und Risiko-Rampe | 0 Treffer in 11 Läufen (die Risiko-Spur −5,5 liegt ohnehin außerhalb) |
| KI, vier Rennen (Headliner 751/761/771, Encore 751) | 1 Treffer des Pendels bei 276 Absprüngen von `bell_normal` (Headliner 771); die KI weicht dem Pendel praktisch aus oder fährt in der Lücke |

Lesart: das Pendel ist ein echtes, aber mildes Risiko der **normalen** Rampe (44 % der Phasen, +0,1 bis +0,8 s, kein Verlust des Sprungs, weil das Pad nach dem Treffer in 107 m auf Tempo kommt). Es ändert nicht, dass die normale Rampe zeitneutral bleibt (12.4), macht sie aber bei früher Spur etwas teurer. Die Risiko-Rampe und die freie Gasse sind nicht betroffen.

**Gargoyles** (`gargoyle_1` Knoten 112 rechts, `gargoyle_2` Knoten 113 links; Kolben mit 7 m Reichweite, Strafe ×0,75, 77 m vor dem Kreuzgang-Eingang): sie reichen nur auf die äußeren 3 m jeder Seite (ab Spur ±4,75 m); die Spur des Kreuzgang-Eingangs (−1,0) und die Mitte (0,0) wurden in 9 + 9 Läufen **nie** getroffen. Auf Spur −6,0 trifft `gargoyle_2` in 4 von 9 Phasen (Tempo danach 0,2 bis 17 m/s), auf Spur +6,0 trifft `gargoyle_1` zweimal; die übrigen sieben Läufe auf +6,0 sind **ungültig**: das Pad bleibt bei x=60,6 z=315,2 stehen (O-96, Ursache unten); gültige Werte für die rechte Seite liefert die Spur +5,0 (Treffer von `gargoyle_1` in 3 von 9 Phasen, Tempo danach 14,7 bis 0,27 m/s, alle 9 Läufe am Ziel). KI: 1 Treffer in vier Rennen (Headliner 751). Der Eingang des Kreuzgangs ist 9,0 m breit (Spur −5,5 bis +3,5): wer ganz links einfährt, kommt in den Bereich von `gargoyle_2`; das ist für das Pad und die KI nicht gemessen.

Nicht gemessen: Spur zwischen +1,0 und +4,2 m und zwischen −4,7 und −1,0 m am Pendel und an den Gargoyles; Mensch; Regen (Pendel und Kolben laufen nach der Uhr, die Wirkung des Wetters auf das Pad bleibt beim Wert aus 12.4).

**Ursache O-96 (untersucht am 2026-12-03):** 75 m vor `gargoyle_1` (zwischen den Knoten 100 und 102, Höhe 9,2 m) liegt der Schutthaufen `debris_2` (`cath-rubble-pile-a`, Kollisionsbox 7,0 × 5,0 × 3,3 m bei x=57,5 z=311,8, Drehung 3,14). Seine Ecke ragt in der Straßenachse gemessen bis Spur +6,1 bis +6,5 m (Knoten 100/101/102) in die Fahrbahn, deren Hälfte 7,5 m beträgt: 1,1 bis 1,4 m des Asphalts am äußeren Rand sind belegt. Das Kart (Radius 0,85 m) stößt auf Spur +6,0 an die Ecke und steht bei 22 m/s auf 0,3 m/s (Stillstand, Rückholung `stationary`, danach wieder dieselbe Linie: 19 bis 20 Rückholungen). Gegenprobe: Spur +5,0 fährt frei (9 von 9 am Ziel, keine Rückholung), Spur +5,6 trifft (1 bzw. 19 Rückholungen). Die Box deckt das sichtbare Netz (Netzmaße ±3,15 × ±2,4 m), es ist also ein sichtbares Hindernis und kein Geisterkörper. Die Suche über alle Kollisionsboxen der Strecke findet drei Fälle, in denen eine Box in die Fahrbahn ragt: `debris_2` (Knoten 102, 1,4 m), `debris_3` (Knoten 179, 1,1 m, Spur +6,4) und `debris_4` (Knoten 133, 1,6 m, Spur −5,4 bei Hälfte 7,0). Der Kommentar in `tools/asset_import/tracks/cathedral_hazards.py` (`dress_debris`) sagt dagegen: „The column pokes about a metre onto the asphalt edge; everything else stays on the shoulder.“ Die Racing Line und die freie Breite von mindestens 4,4 m bleiben unberührt (`docs/cathedral-integration-pass.md`). Nach der Freigabe des Inhabers am 2026-12-03 wurden `debris_2` und `debris_4` verschoben (unten); `debris_3` ist die Säule, die der Kommentar als gewollten Meter auf dem Asphalt beschreibt, und blieb.

**Verschiebung der Schutthaufen (2026-12-03, auf Freigabe des Inhabers):** `tools/asset_import/tracks/cathedral_hazards.py` (`dress_debris`): `debris_2` (`cath-rubble-pile-a`) von Mitte `half + 3,1` auf `half + 4,8` m, `debris_4` (`cath-pew-wreck`) von `half + 3,0` auf `half + 4,9` m. Neu erzeugt mit `./tools/assets layout --track cathedral_of_ash --write` (nur zwei Landmarken-Positionen in `track.json` ändern sich: `debris_2` x 57,468 → 55,903, z 311,833 → 311,169; `debris_4` x 146,301 → 148,177, z 131,493 → 131,793), `./tools/assets data` (`track.lua`, `circuit.collection`) und `./tools/assets build --track cathedral_of_ash` (zwei Chunks neu: `c07_south_transept`, `c08_cloister`, dazu das Manifest). Der erste Neubau mit dem alten `track.json` hat dieselben Dateien byte-gleich erzeugt (Beleg der Reproduzierbarkeit; das Werkzeug meldet danach „GLB geometry stale“, bis der Neubau zur neuen `track.json` läuft). Messung der Boxen gegen die Fahrbahn (04 §12.8, T-265): `debris_2` liegt jetzt 0,6 m, `debris_4` 0,27 m, `debris_1` 0,25 m **außerhalb** des Asphalts; `debris_3` (Säule) ragt unverändert 1,13 m hinein (gewollt). Engine: Spur +6,0 an den Gargoyles, vorher 7 von 9 Läufen mit 19 bis 20 Rückholungen und ohne Ziel, jetzt 9 von 9 am Ziel mit einer Rückholung je Lauf **nach** dem Ziel-Knoten (die Messlinie endet dort, das Pad fährt geradeaus aus der Kurve; Messartefakt, kein Hindernis).

## 13. S5-24: Thunderforge (`machine_reign`), jedes Element einzeln (Engine, Gamepad-Pfad, Rennen mit der KI) und die Korrektur O-78

Start-Commit `b44cdf43`, Branch `0.2.0-alpha.1`. **Ein** Eingriff ins Spiel: die Bedingung `entry_ready` in `game/core/ai/special.lua` (O-78, 13.4; vom Inhaber in dieser Sitzung ausdrücklich freigegeben). Erweitert wurden nur Messwerkzeuge (`tools/validation/track_elements_probe.lua`: Zeile `DIGEST`; `tools/validation/ramp_probe.py` und das Opt-in-Fixture `game/main/cut_probe.lua`: `hazards=` im Routenergebnis) und Gates (`tests/thunderforge_cuts.lua`, `tests/track_elements.lua`). Die Strecke heißt im Repository `machine_reign`, Anzeigename **Thunderforge**. Werkzeug, Pilot und Basis wie in 10.1, 11 und 12 (virtuelles Xbox-Gamepad, Fahrer 1, andere Karts geparkt, Trockenreifen ohne Verschleiß, Start 36 m vor dem Mundloch bis zum nächsten Race-Gate; Rampen 70 m vor dem Knoten; Straßenbreite 16 m, am Hammer 20 m). Zuordnung zu den Plätzen des Pakets: Abkürzung A `broken_bridge`, Abkürzung B `furnace_cut`, Zusatz `maintenance_cut`, Sprung A `hammer` (Paar), Sprung B `bridge_kicker` (Routensprung der Broken Bridge).

### 13.1 Bestand (Register, unverändert gegenüber Abschnitt 3.4, eine Korrektur)

| Element des Pakets | Vorhanden | Anmerkung |
|---|---|---|
| Abkürzung A `broken_bridge` | ja | Brücke mit Sprung (`bridge_kicker`), 142 / 201 m, Gate 7 (Bestätigungs-Gate 4), 5,8 m breit, Lücke, `ai_min_speed` 17,0, Zeitlimit 10 s |
| Abkürzung B `furnace_cut` | ja | Korridor, 114 / 146 m, Gate 10 (Bestätigungs-Gate 3), Mundloch 6,2 / 9,5 m, Wand ab 6,5 × 0,50, Zeitlimit 9 s |
| Zusatz `maintenance_cut` | ja | Korridor, 79 / 102 m, Gate 17 (Bestätigungs-Gate 3), Mundloch 5,6 / 9,0 m, Wand ab 6,0 × 0,45, Zeitlimit 9 s; **Race-Gate 16 liegt am Mundloch (Knoten 195)** |
| Sprung A `hammer` (Paar) | ja | Knoten 188, normal Offset −5,5 (9,0 m breit, Streifen 22–46 m sauber), Risiko +6,0 (5,0 m breit, Streifen 40–64 m perfekt); Straße 20 m breit, freie Gasse −1,0 bis +3,5 m (Mitte +1,25), Pin in `tests/track_elements.lua` (Mutation Breite 9,5 rot) |
| Sprung B `bridge_kicker` | ja | Routensprung am Punkt 6 der Broken Bridge, das Routendeck ist die Landung |
| Fallen und Barrieren | ja, **nicht auf den Elementen** | `arc_climb` (Knoten 45, 91 m von der Brücke), `rockfall_1/2` (Knoten 97/100, Presse, 104 bis 126 m vom Korridor), **`steam_vent_1/2` (Knoten 118/124) stehen am linken Rand der Straße, 32 m neben dem Korridor der Furnace Cut** (S5-20 führte sie als Risiko der Route; **korrigiert**), `hammer_1/2` (Knoten 166/167, Pressen, 176 m vor den Hammer-Rampen, Seite +1 und −1) |

Abstände auf der Straße: Hammer-Rampen (Knoten 188) bis Mundloch des Tunnels (Knoten 195) 68 m; der perfekte Landestreifen des Risiko-Sprungs endet bei 64 m, also 4 m vor dem Mundloch. Race-Gate 15 liegt 88 m vor dem Mundloch.

### 13.2 Abkürzung A `broken_bridge` und Sprung B `bridge_kicker` (Pad)

Straßenreferenz = die Straße mit gleichem Tempo (`road*`). Zeit = bis das Folge-Gate gutgeschrieben ist (`gate_t`, wie in 12.2 und 12.3).

| Fall | Ergebnis | Zeit (s) | Straße gleiches Tempo (s) | Gewinn (s) | Absprung / Landung (m/s), Flug (s), Aufprall (m/s) | Wand / Wiedereinstieg |
|---|---|---|---|---|---|---|
| Pad sauber, 22 m/s | complete | 8,68 | 11,70 | **+3,02** (Entwurf 2,8) | 21,9 / 22,9, 1,23 s, 10,8 | 0 / 0 |
| Pad mit Lenkwackeln | complete | 8,70 | 11,70 | +3,00 | 22,5 / 22,4 | 0 / 0 |
| 25 / 18 m/s | complete | 7,80 / 10,55 | 10,58 / 14,17 | +2,78 / +3,62 | 25,0 / 24,9; 18,1 / 18,3 | 0 / 0 |
| 17 m/s | complete | 11,12 | – | – | 18,1 / 17,7, 1,28 s, 11,6 | 0 / 0 |
| **16 m/s** | complete (ein Bild neben dem Deck, `deck_offroad` 1) | 11,80 | – | – | 16,1 / 15,5, 1,38 s, 13,2 | 0 / 0 |
| **15 / 14 / 10 m/s** | `failed:deck` (Sturz in die Schlucht, Flug 2,43 s, Aufprall 30,2) | 14,38 / 15,07 / 18,87 | 17,95 (14) / 24,55 (10) | – (Tempo gehalten: kein Maß für den Sturz) | 15,7 / 14,7 / 11,2 | 0 / 1 |
| **Sturz auf der Basis von S5-20** (Start mit 14 / 10 m/s, danach 22 m/s) | `failed:deck` | 13,83 / 16,08 | 11,70 | **−2,13 / −4,38** (S5-20: −3,38 / −5,82 gegen die Sicherheitsrunde der KI 10,50 s) | 14,4 / 10,8 | 0 / 1 |
| seitlich 1,5 / 3,0 / 6,0 / 9,0 m versetzt | complete (4 von 4) | 8,68 / 8,68 / 8,73 / 8,73 | – | +3,0 | 22,1 bis 22,9 | 0 / 0 |
| Schrägeinfahrt Versatz 2 / 4 / 6 / 9 m | complete (4 von 4) | 8,70 / 8,73 / 8,78 / 9,00 | – | +3,0 / +3,0 / +2,9 / +2,7 | 22,2 bis 22,3 | 0 / 0 |
| Schrägeinfahrt 12 m (rund 40°) | Route **nicht gutgeschrieben** (`open`): Wand am Eingang, danach trotzdem über die Brücke und den Sprung | 9,70 | – | +2,00 | 23,1 / 22,3 | 1 / 0 |
| Starkregen 22 / 18 / 17 m/s, seitlich 3 m | complete (4 von 4) | 8,68 / 10,52 / 11,08 / 8,68 | 11,82 / 14,20 | +3,14 / +3,68 | 22,9 / 18,1 / 17,3 / 21,9 | 0 / 0 |
| **Starkregen 16 / 15 / 14 m/s** | `failed:deck` (3 von 3) | 13,87 / 14,42 / 15,10 | – | – | 16,8 / 15,1 / 14,5 | 0 / 1 |
| KI-Pilot normal / langsam / schräg (S5-20, Zahlen dort) | complete / `failed:deck` / `failed:deck` | – | Sicherheitsrunde 10,50 | +1,77 / −4,48 / +0,25 (1 Wand) | – | – |

Lesart: **(1) Das Mindesttempo am Absprung liegt trocken bei rund 16 m/s** (16,1 gelingt knapp, 15,7 fällt; Register 17,7, Daten-Hinweis und `ai_min_speed` 17,0) und **im Starkregen bei rund 17 m/s** (16 fällt): die Reserve zum Höchsttempo 25 m/s ist 8 bis 9 m/s. **(2) Gewinn und Preis:** +3,02 s (Pad), +1,65 bis +2,40 s (KI, 13.7); der Sturz kostet 2,13 s (14 m/s) und 4,38 s (10 m/s) gegen die Straße mit 22 m/s und stimmt in der Größe mit der Broken Gallery (−2,00 / −4,45 s) überein: erkennbar riskant (Lücke 2,43 s Flug, 22 m Fall), fahrbar zurück (ein Wiedereinstieg, Gates weiter gutgeschrieben). **(3) Der Eingang verzeiht** (Versatz bis 9 m, Schrägeinfahrt bis rund 33° sauber). **(4) Der Starkregen** ändert Gewinn und Eingang nicht, hebt aber das Mindesttempo um 1 m/s und die Sturzfälle der KI (13.7). **(5) Sprung B** `bridge_kicker` ist die Rampe vor der Lücke und wird mit der Route gefahren: in jedem `complete`-Lauf genau ein Absprung, Flug 1,23 s; in den Rennen sind Absprünge und abgeschlossene Routen gleich (13.7). Keine eigene Fahrbarkeitsfrage über Abschnitt (1) bis (4) hinaus.

### 13.3 Abkürzung B `furnace_cut` (Pad)

| Fall | Ergebnis | Zeit (s) | Straße gleiches Tempo (s) | Gewinn (s) | Wand / Wiedereinstieg / Düsen |
|---|---|---|---|---|---|
| Pad sauber, 22 m/s | complete | 7,37 | 9,13 | **+1,76** (Entwurf 1,2) | 0 / 0 / keine |
| Pad mit Lenkwackeln | complete | 7,35 | 9,13 | +1,78 | 0 / 0 / keine |
| 25 / 18 / 14 m/s | complete (3 von 3) | 6,58 / 8,93 / 11,27 | 8,27 / 10,90 / 13,70 | +1,69 / +1,97 / +2,43 | 0 / 0 / keine |
| **10 m/s gehalten** | `failed:timeout` (114 m in 9 s sind nur mit rund 12,7 m/s zu schaffen): keine Gutschrift, kein Ausfahrtsschub; die Zeit bis zum Gate liegt trotzdem 3,2 s vor der Straße | 15,60 | 18,78 | +3,18 | 0 / 0 / keine |
| seitlich 1,5 bis 9 m versetzt | complete (4 von 4) | 7,30 bis 7,45 | – | +1,7 | 0 / 0 / keine |
| Schrägeinfahrt Versatz 2 / 4 / 6 / 9 m | complete (4 von 4) | 7,33 / 7,37 / 7,47 / 7,57 | – | +1,8 bis +1,6 | 0 / 0 / keine |
| Schrägeinfahrt 12 m (rund 40°) | Route nicht gutgeschrieben (`open`): Wand am Eingang | 8,23 | – | +0,90 | 1 / 0 / keine |
| Starkregen 22 / 18 m/s, seitlich 3 m, Schräge 6 m | complete (4 von 4) | 7,35 / 8,92 / 7,37 / 7,45 | 9,20 / 11,00 | +1,85 / +2,08 | 0 / 0 / keine |
| KI-Pilot normal / langsam / schräg (S5-20, Zahlen dort) | complete / complete / complete (3 Wände) | – | Sicherheitsrunde 8,45 | +1,07 / −4,62 / −0,92 | – |

Lesart: **(1) Die Furnace Cut ist die zweitgutmütigste Abkürzung des Spiels** (nach dem Kreuzgang): keine Lücke, kein Sturz, jeder Versatz und jede Schräge bis 9 m wird ausgeglichen; der einzige Preis eines Fehlers sind Wandberührungen (S5-20: schräg, ohne Lenkung, 3 Wände, −0,92 s gegen die Sicherheitsrunde) und eine **Mindestgeschwindigkeit durch das Zeitlimit** (unter rund 12,7 m/s keine Gutschrift). **(2) Gewinn:** +1,76 s (Pad), +0,65 bis +1,04 s (KI, 13.7), rund 1 bis 2 % einer Runde (Headliner rund 100 s je Runde): kein unverhältnismäßiger Bonus, aber auch kein erkennbares Risiko (Befund S24-3). **(3) Die Dampfdüsen berühren die Route nicht:** in allen 28 Pad-Läufen (trocken und Regen) kein einziger `hazard_hit`; die Düsen stehen am linken Rand der Straße, 32 m neben dem Korridor (13.6). Das Register aus S5-20 nannte sie ein Risiko der Route; richtig ist: sie sind ein Hindernis der **Straße**, die die Route umgeht, und machen die Route nur attraktiver.

### 13.4 Zusatz `maintenance_cut` (Maintenance Tunnel) und die Korrektur O-78

**Pad** (der Mensch kreuzt Race-Gate 16 am Mundloch vor dem Routen-Gate; Zeit = bis das Folge-Gate gutgeschrieben ist):

| Fall | Ergebnis | Zeit (s) | Straße gleiches Tempo (s) | Gewinn (s) | Wand / Wiedereinstieg |
|---|---|---|---|---|---|
| Pad sauber, 22 m/s | complete | 5,62 | 7,02 | **+1,40** (Entwurf 1,6) | 0 / 0 |
| Pad mit Lenkwackeln | complete | 5,58 | 7,02 | +1,44 | 0 / 0 |
| 25 / 18 / 14 / 10 m/s | complete (4 von 4) | 5,03 / 6,78 / 8,62 / 11,82 | 6,50 / 8,30 / 10,57 / 14,47 | +1,47 / +1,52 / +1,95 / +2,65 | 0 / 0 |
| seitlich 1,5 bis 9 m versetzt | complete (4 von 4) | 5,60 bis 5,65 | – | +1,4 | 0 / 0 |
| Schrägeinfahrt Versatz 2 / 4 / 6 / 9 m | complete (4 von 4) | 5,60 / 5,63 / 5,68 / 5,83 | – | +1,4 bis +1,2 | 0 / 0 |
| **Schrägeinfahrt 12 m (rund 40°)** | **`recovery`**: Wand am Mundloch und Wiedereinstieg | 11,93 | 7,02 | **−4,91** | 1 / 1 |
| Starkregen 22 / 18 m/s, seitlich 3 m, Schräge 6 m | complete (4 von 4) | 5,60 / 6,80 / 5,60 / 5,68 | 7,75 / 8,42 | +2,15 / +1,62 | 0 / 0 |
| KI-Pilot (S5-20) | complete / complete / complete | – | Sicherheitsrunde 7,17 | +1,50 / −2,90 / +1,50 | – |

Das Mundloch (5,6 m) ist der engste Eingang der Strecke und der einzige Korridor von Thunderforge, in dem ein verfehlter Eingang (12 m seitlich, schräg) mit einem Wiedereinstieg und −4,9 s endet; die Furnace Cut und die Broken Bridge enden bei derselben Schräge nur mit einer Wand und ohne Gutschrift. Das ist ein erkennbares Risiko mit fahrbarer Rückkehr (Wiedereinstiegspunkte `respawn_195`, `respawn_197` an der Hammer-Landung, `respawn_203` `tunnel_mid`).

**Befund und Korrektur O-78.** Vor dem Eingriff (vier Rennen, Saat 731/741, Headliner und Legendary Set, klar, zwölf Fahrer, Rohzeilen `baseline/S5-24-thunderforge-census-before-o78.txt`): der Tunnel wurde in **0 / 3 / 1 / 3 von 84 / 132 / 84 / 132 Durchfahrten** (0 bis 2 %) genommen, obwohl die KI ihn plant (S5-20: 45 von 48). Ursache wie in S5-20 gelesen und jetzt am Verhalten bestätigt: `special.think` legt die KI erst fest, wenn `driver.next_gate == route.entry_gate` (17); Gate 16 liegt auf dem Knoten des Mundlochs (195), das Routen-Gate 8 m dahinter, also steht das Gate 17 erst 6 m vor dem Mundloch an.

Korrektur (`game/core/ai/special.lua`, 9 neue Zeilen): `entry_ready(driver, route, track)` ersetzt `driver.next_gate == route.entry_gate` an der einen Stelle in `think`; bereit ist die KI außerdem, wenn das Gate **vor** dem Entry-Gate liegt, **und** dieses Gate höchstens einen Knoten vom Routenknoten entfernt ist (Gate am Mundloch). Das trifft genau eine Route (`maintenance_cut`; Gate `tests/thunderforge_cuts.lua` und `tests/track_elements.lua`). Keine Änderung an Planung, Würfeln, Wahrscheinlichkeiten, Fahrlinie, Überholen, Duellen oder Rivalitäten; der Mensch ist nicht betroffen (`routes.step` unverändert).

| Beweis (Vertrag O-78) | Ergebnis |
|---|---|
| Die Rennen der **vier anderen Strecken** Bit für Bit gleich: 16 Rennen (Iron Chorus, Razorline Riot, Cathedral Circuit, Frostfire Run × Saat 731/741 × Headliner/Legendary Set), Fingerabdruck `DIGEST` = Platz, Zielzeit (17 Stellen), Wände, Wiedereinstiege, Runden, beste Runde aller zwölf Fahrer plus Tickzahl | **16 von 16 identisch** (`baseline/S5-24-thunderforge-o78-bitcompare.txt`); die vier Rennen auf Thunderforge unterscheiden sich, wie vorgesehen. Die Vorher-Zahlen von Thunderforge stimmen mit denen aus S5-20 überein (Headliner 731: 696,8 s; Headliner 741: 688,6 s; Legendary Set 1097,5 s): die Rennen sind deterministisch |
| Quote des Tunnels auf Thunderforge | Headliner 731 / 741: **77 % / 86 %** (65 / 72 Einfahrten von 84), Legendary Set 731 / 741: **84 % / 89 %** (111 / 117 von 132), vorher 0 / 1 / 2 / 2 %; alle Einfahrten `complete`, 0 Fehler. Die anderen Korridore liegen bei 56 bis 83 % (S5-20, 5.1): der Tunnel liegt am oberen Rand und leicht darüber, weil er der kürzeste und fehlerverzeihendste ist |
| Gewinn je Einfahrt (Sektor Gate 15 bis 16, Straße gegen Route) | +1,29 bis +1,58 s (vorher 0,93 bis 1,38 s bei n = 1 bis 3) |
| Wirkung auf das Rennen | Rennende Headliner 731: 696,8 → 684,6 s (−12,2 s in sieben Runden), Headliner 741: 688,6 → 678,2 s, Legendary Set 731: 1097,5 → 1090,9 s, Legendary Set 741: 1097,5 → 1093,6 s; alle vier beendet, zwölf Fahrer, volle Rundenzahl |
| Nachbar-Gates | `thunderforge_circuit` 920, `thunderforge_cuts` 83 (neu: 13 Prüfungen zu `entry_ready`, vorher 70; ohne die Korrektur rot), `thunderforge_exploit` 29, `thunderforge_pit` 77, `competitive_ai` 160, `ai_random` 24107, `rivalry` 162, `track_elements` 295: PASS |
| Manifest `protected-paths.sha256` | `special.lua` mit neuem Hash und Vermerk „freigegeben O-78, S5-24“ nachgeführt; **0 Abweichungen** |

### 13.5 Sprung A: `hammer_normal` und `hammer_risk` (Pad, trocken)

Zeitreferenz ohne Rampe auf der freien Gasse (Spur +1,2 m): 8,2 s bei 22 m/s, 7,4 s bei 25 m/s. Alle Läufe: ein Absprung, Race-Gates 15 und 16 einmal gutgeschrieben, Ende erreicht, Wiedereinstieg 0, Wand 0 außer den genannten Fällen.

| Rampe | Anfahrt (m/s) | Landung | Zeit (s) |
|---|---|---|---|
| `hammer_normal` | 12 / 14 | keine Landezone (vor dem Streifen) | 14,7 / 12,6 |
| | **15** / 16 / 17 / 18 / 19 / 20 / 21 | **sauber** | 11,8 / 11,1 / 10,5 / 9,9 / 9,4 / 9,0 / 8,5 |
| | 22 / 23 / 25 | sauber | 8,2 (**±0,0 gegen die Straße**) / 7,8 / 7,4 (±0,0) |
| | `a10`, `a20`, `late` (22) | sauber | 8,2 / 8,2 / 8,2 |
| `hammer_risk` | 12 bis 20 | keine (20 m/s: 9,2 s) | 14,9 / 12,9 / 12,1 / 11,4 / 10,8 / 10,2 / 9,7 / 9,2 |
| | **21** / 22 / 23 / 25 | **perfekt** | 8,6 / 8,2 (**±0,0**) / 7,9 / 7,4 (±0,0) |
| | `a10` / `a20` / `late` (22) | perfekt | 8,1 / 8,5 (1 Wand) / **10,2 (1 Wand, +2,0 s)** |

Flugzeit 1,18 s (normal) und 1,70 s (Risiko), Aufprall 11,0 und 15,9 m/s (analytisch 1,27 / 1,76 s). **Starkregen (erzwungen):** normal `s20 s22 a20 late` 4 von 4 sauber ohne Wand (Straße 8,3 s, Rampe 8,2 s); Risiko `s20` ohne Wertung (9,3 s), `s22` perfekt (8,4 s), `a20` perfekt (8,3 s, 1 Wand), `late` perfekt (**11,0 s, 1 Wand, +2,7 s**); 0 Wiedereinstiege.

**Pressen vor der Rampe** (`hammer_1` Knoten 166, Seite +1; `hammer_2` Knoten 167, Seite −1, Versatz 2; Periode 4 s, Reichweite 8 m; 176 m vor der Rampe; Start 60 bis 140 m vor dem Knoten in 16-m-Schritten = 6 Phasen der Periode, `ramp_probe.py hazard`):

| Spur | Treffer | Folge |
|---|---|---|
| +6,0 m (Spur der Risiko-Rampe) | `hammer_1` in **2 von 6** Phasen | das Kart steht danach (0,27 m/s) |
| −5,5 m (Spur der normalen Rampe) | `hammer_2` in **2 von 6** Phasen | das Kart steht (0,28 m/s) |
| +1,2 m (freie Gasse) | **0 von 12** (beide Pressen) | – |
| Anfahrt mit gehaltener Rampenspur bis zur Rampe (`RAMP_HOLD_LANE=1`, `RAMP_BEFORE` 185 bis 265): `hammer_normal` | 1 von 6 (Start 185 m: +1,5 s gegen den Verlauf der Läufe ohne Treffer) | Landung sauber, 0 Wiedereinstiege |
| dasselbe `hammer_risk` | 2 von 6 (217 m: +0,3 s; 233 m: +1,5 s) | Landung perfekt, 0 Wiedereinstiege |

Die Läufe auf Spur −5,5 enden in allen sechs Phasen mit einem Wiedereinstieg `offtrack` bei x −333, z −172 (hinter der Presse, unabhängig von Phase und Treffer): das ist der Messpilot (die Linie endet im Knoten 172 am Beginn der Kurve), kein Fehler der Strecke; die Trefferzahl bleibt gültig.

Lesart: **(1) Die Fenster** (erster gemessener Streifentreffer): normal ab 15 m/s (14 nicht), Risiko ab 21 m/s (20 nicht); die analytische Tabelle (3.6) gibt 13,8 / 19,4 m/s, ist also 1,2 bis 1,6 m/s zu optimistisch, wie bei den anderen Paaren. **(2) Reserve zum Höchsttempo (25 m/s):** normal 10 m/s, **Risiko 4,0 m/s**: das ist weniger als die Regel TE-T2 (mindestens 5 m/s, gerechnet mit der analytischen Tabelle) verlangt, gemessen und wie beim `speaker`-Paar von Iron Chorus (21,0 m/s, O-84 a). **(3) Zeitwirkung:** beide Rampen sind **zeitneutral** (±0,0 s bei 22 und 25 m/s); die Risiko-Rampe zahlt in der Zeit nichts, den perfekten Landeschub (Stärke 9, 1 s) nutzt der Pilot nicht in Sekunden aus, und ein später oder schräger Eintritt kostet bis zu 2,0 s (trocken) und 2,7 s (Regen) mit einer Wand (Befund S24-5). **(4) Fehlerverhalten:** eine zu schwache Anfahrt endet auf der Straße vor dem Streifen, ohne Sturz oder Wiedereinstieg. **(5) Die Pressen sind das eigentliche Risiko dieser Sprungstelle:** sie stehen genau auf den beiden Rampenspuren (je 2 von 6 Phasen, das Kart steht danach), nicht auf der freien Gasse; die KI trifft sie selten (13.7).

### 13.6 Dampfdüsen und andere Fallen im Verkehr der Elemente

`steam_vent_1` (Knoten 118, Seite −1, Versatz 0, Reichweite 7,5 m, Schub 3,0 m/s zur Seite, Periode 4 s) reicht nur von der linken Kante (Spur −8) bis rund Spur −0,5: **Spur 0: 0 Treffer in 11 Phasen**; **Spur −7: 7 von 7 Läufen mit Treffer.** Die Läufe auf Spur −7 sind als Fahrverhalten ungültig: der Messpilot hält die Spur, wird an `steam_vent_2` (Knoten 124) gegen die Wand gedrückt und nach dem Wiedereinstieg auf derselben Linie wieder gegen sie (23 Wiedereinstiege in 160 s, Lauf jeweils bis zum Zeitlimit); ein Mensch lenkt aus der Düse hinaus. Gültig ist die Aussage über die Reichweite: **die Furnace Cut und die Düsen sind getrennt**, die Düsen strafen nur, wer die Straße am linken Rand fährt. `arc_climb` (Knoten 45) liegt auf der Anfahrt der Broken Bridge, die Pad-Läufe haben ihn nicht berührt; in den zehn Rennen der KI (13.7) trafen Pressen und Düsen zusammen **4 Mal** (`rockfall_1` 1, `rockfall_2` 2, `hammer_1` 1), `steam_vent_*` und `arc_climb` 0 Mal.

### 13.7 Rennen mit der echten KI (zehn Rennen, Thunderforge, mit der Korrektur)

Wie 10.5, 11.5 und 12.5: echte Laufzeit, zwölf Fahrer, Autoplay, analytischer Boden, Profil-Reifen mit Boxenstopps, Lua 5.5. Seeds: Rennen 731/741 (die vier Rennen aus 13.4) und neu 751, 761, 771 Headliner klar (Wettersaat 11), 751, 761 `rain_front` (21), Encore 751 (9 Runden). Rohzeilen `baseline/S5-24-thunderforge-census-after-o78.txt` und `…-six-races.txt`.

| Rennen | `broken_bridge` Einfahrten / Fehler / Quote / Gewinn | `furnace_cut` | `maintenance_cut` | Hammer normal sauber / Risiko perfekt | Ende (Zeit s, Wände, Wiedereinstiege) |
|---|---|---|---|---|---|
| Headliner 731 klar | 53 / 0 / 63 % / +1,98 s | 55 / 0 / 65 % / +0,81 s | 65 / 0 / 77 % / +1,56 s | 67 von 67 / 15 von 17 | beendet, 684,6, 1, 0 |
| Headliner 741 klar | 53 / 0 / 63 % / +2,02 s | 60 / 0 / 71 % / +0,79 s | 72 / 0 / 86 % / +1,58 s | 67 von 67 / 17 von 17 | beendet, 678,2, 0, 0 |
| Legendary Set 731 klar | 93 / 0 / 70 % / +1,86 s | 105 / 0 / 80 % / +1,04 s | 111 / 0 / 84 % / +1,29 s | 91 von 91 / 37 von 41 | beendet, 1090,9, 0, 0 |
| Legendary Set 741 klar | 95 / 0 / 72 % / +1,65 s | 109 / 0 / 83 % / +0,82 s | 117 / 0 / 89 % / +1,35 s | 94 von 94 / 35 von 37 | beendet, 1093,6, 1, 0 |
| Headliner 751 klar | 57 / 0 / 68 % / +1,98 s | 66 / 0 / 79 % / +0,88 s | 69 / 0 / 82 % / +1,57 s | 70 von 70 / 13 von 14 | beendet, 677,1, 0, 0 |
| Headliner 761 klar | 50 / 0 / 60 % / +1,99 s | 67 / 0 / 80 % / +0,88 s | 71 / 0 / 85 % / +1,53 s | 64 von 64 / 18 von 20 | beendet, 683,4, 0, 0 |
| Headliner 771 klar | 58 / 0 / 69 % / +1,73 s | 66 / 0 / 79 % / +0,93 s | 71 / 0 / 85 % / +1,45 s | 64 von 64 / 19 von 20 | beendet, 679,4, 0, 0 |
| Encore 751 klar (9 Runden) | 75 / 0 / 69 % / +1,74 s | 82 / 0 / 76 % / +0,90 s | 93 / 0 / 86 % / +1,40 s | 84 von 84 / 22 von 24 | beendet, 875,8, 3, 0 |
| Headliner 751 Regen | 45 / **1 Sturz** / 54 % / +2,40 s | 64 / 0 / 76 % / +0,65 s | 70 / 0 / 83 % / +1,60 s | 70 von 70 / 11 von 12 | beendet, 702,7, 20, 0 |
| Headliner 761 Regen | 52 / 0 / 62 % / +2,19 s | 69 / 0 / 82 % / +0,83 s | 69 / 0 / 82 % / +1,57 s | 63 von 63 / 15 von 19 | beendet, 696,8, 24, 0 |

Zusammen mit den sechs Thunderforge-Rennen aus S5-20 (vor der Korrektur, `baseline/S5-20-track-elements-census.txt`) sind das sechzehn Rennen auf Thunderforge, **alle beendet**. (1) **Nutzung** (Rennen mit Profil-Rundenzahl, nach der Korrektur): Broken Bridge 54 bis 72 %, Furnace Cut 65 bis 83 %, Maintenance Tunnel 77 bis 89 %; Gewinn +1,65 bis +2,40 s, +0,65 bis +1,04 s, +1,29 bis +1,60 s. (2) **Fehler:** ein Sturz der KI von der Broken Bridge in 10 Rennen (1 von 45 im Regen, 2,2 %; vor dem Absprung nicht zu erkennen, `failed:deck`), 0 an der Furnace Cut (743 Einfahrten) und am Tunnel (808 Einfahrten). Die Regen-Quote ist weit unter der der Broken Gallery (13,6 %, O-90). (3) **Sprünge:** Hammer normal 100 % sauber (734 von 734), Risiko 202 von 221 perfekt (91 %), die übrigen Abflüge ohne Wertung, kein Sturz; Routensprung `bridge_kicker`: Absprünge = abgeschlossene Routen in allen Rennen. (4) **Wände** 0 bis 3 je klares Rennen; die **Regenrennen 20 und 24 Wände** sind kein Effekt der Korrektur (S5-20 vor der Korrektur: 32 Wände im Regenrennen 731). (5) Wiedereinstiege 0 in allen zehn Rennen. (6) Die Rundenzählung ist in allen Rennen die des Profils (7, 9, 11 Runden, zwölf Fahrer im Ziel).

### 13.8 Befunde S5-24 und Übergaben

| ID | Befund | Beleg | Maßnahme |
|---|---|---|---|
| S24-1 | **O-78 behoben:** der Maintenance Tunnel wird von der KI genommen (0 bis 2 % → 77 bis 89 %, 0 Fehler); die Rennen der vier anderen Strecken sind Bit für Bit gleich | 13.4 | **erledigt** (ein Eingriff, Rollback `git revert`) |
| S24-2 | **Die Broken Bridge gewinnt +3,02 s (Pad) und +1,65 bis +2,40 s (KI) bei erkennbarem Risiko:** Mindesttempo am Absprung trocken rund 16, im Regen rund 17 m/s (Register 17,7), Sturz −2,13 s (14 m/s) und −4,38 s (10 m/s), fahrbare Rückkehr; Regen-Sturz der KI 1 von 45 | 13.2, 13.7 | bereits erfüllt, keine Änderung |
| S24-3 | **Die Furnace Cut hat fast kein Risiko:** keine Lücke, kein Sturz, +1,76 s (Pad), +0,65 bis +1,04 s (KI), kein Fehler der KI in 743 Einfahrten (zehn Rennen); nur Wandstrafe und ein Mindesttempo durch das Zeitlimit (unter rund 12,7 m/s keine Gutschrift). Kein unverhältnismäßiger Bonus | 13.3, 13.7 | Entwurfsfrage (Sprint 6); **O-97** |
| S24-4 | **Der Tunnel ist die engste Einfahrt:** eine Schräge von 12 m (rund 40°) endet im Wiedereinstieg (−4,91 s), die Furnace Cut und die Broken Bridge nur in einer Wand; Gewinn +1,40 s (Pad) | 13.4 | bereits erfüllt (erkennbares Risiko, fahrbare Rückkehr); **O-98** als Beobachtung |
| S24-5 | **Die Risiko-Rampe des Hammer zahlt ±0,0 s** (wie `gap`, O-91) und hat eine gemessene Reserve von **4,0 m/s** (21 m/s, wie `speaker`, O-84 a); die normale Rampe ist zeitneutral | 13.5 | keine Änderung; zu O-91 und O-84 a: **O-99** (S5-26, Sprint 6) |
| S24-6 | **Die Pressen `hammer_1/2` stehen auf beiden Rampenspuren** (je 2 von 6 Phasen, danach Stillstand), nicht auf der freien Gasse; die KI trifft sie selten (`hammer_1` 1 Treffer in zehn Rennen, mit `rockfall_1/2` zusammen 4) | 13.5, 13.6 | keine Änderung; Entwurf; **O-100** |
| S24-7 | **Die Dampfdüsen stehen nicht im Korridor der Furnace Cut** (32 m daneben am linken Rand der Straße): Register aus S5-20 korrigiert (3.4) | 13.1, 13.3, 13.6 | Dokument korrigiert |
| S24-8 | Fenster des Hammer gemessen (15 / 21 m/s), 1,2 bis 1,6 m/s über der Rechnung; Flugzeiten 1,18 / 1,70 s | 13.5 | Dokument korrigiert (3.6) |
| S24-9 | Die perfekte Landung des Risiko-Sprungs (Streifen bis 64 m) endet 4 m vor dem Mundloch des Tunnels (68 m); in den Rennen läuft das reibungslos (0 Fehler am Tunnel), als Pad-Folge Hammer-Risiko nach Tunnel nicht einzeln gefahren | 13.1 | NOT TESTED (Pad-Folge); Beobachtung für Sprint 6 |
| S24-10 | **Messpilot:** auf Spur −7 in den Düsen und auf Spur −5,5 am Ende der Linie bei Knoten 172 Rückholschleifen (Pilot, nicht Spiel) | 13.5, 13.6 | dokumentiert; Pad-Läufe mit `--timeout 45` |
| S24-11 | Race-Gates: `15-16` (Hammer-Läufe, einmal je Lauf), Routen `complete` bis zum Folge-Gate (Zeit `gate_t`); zehn Rennen mit voller Rundenzahl; kein Landeteleport; keine falschen Checkpoints (`thunderforge_circuit` 920 PASS) | 13.2 bis 13.7 | bereits korrekt |
| S24-12 | Portale, Pfeiltafeln, Leitlinien und Hinweise bei 1280 × 720 und 1280 × 800 sind lesbar; **drei Befunde:** das Portal-Modell des Tunnels war ein geschlossener Block, die Kamera stand beim Einfahren rund 0,3 s darin (Bild schwarz, **O-101, behoben** am 2026-12-04: Öffnung ins Portal-Modell, ein Chunk neu gebaut), die HUD-Zeile `MAINTENANCE TUNNEL / HOLD THE...` war abgeschnitten (**O-102, behoben**: Spalte 400), die Tafel `RISK / HAMMER / SAFE` ist 35 m vor den Rampen oben abgeschnitten | 08 §5 | keine |

Nicht gefunden: ein falsches Race-Gate, ein Landeteleport, eine Rampe ohne erreichbaren Landestreifen, ein Wiedereinstieg ohne Rückkehr, eine Route, die ein Rennen blockiert, ein Fehler der KI am Tunnel, an der Furnace Cut und an den Hammer-Rampen, eine sichere Abkürzung mit unverhältnismäßigem Bonus.

### 13.9 Nicht geprüft (NOT TESTED)

Ein Mensch (Hand, Lenkrad, echtes Gamepad); ein Mensch mit der KI im Verkehr auf den Routen (die Engine-Läufe parken die anderen Karts; „dichter Verkehr“ für Abkürzung B ist nur über die zwölf-Fahrer-Rennen ohne Engine belegt: Furnace Cut 56 bis 83 % Nutzung bei 0 Fehlern, aber nicht auf Hand-Ebene); Verschleiß und Reifenwahl in der Engine; Schnee (Thunderforge kennt `rain_front`); Wetter-Varianten außer erzwungenem Starkregen; Pad-Folge Hammer-Risiko → Tunnel; die Spuren zwischen den gemessenen an den Pressen und Düsen; ein Mensch, der den Pressen ausweicht; der Streifenanfang feiner als 1 m/s; Lesbarkeit auf einem Monitor (Xvfb, CPU-Rasterizer).

## 14. S5-25: Frostfire Run (`frostfire_run`), jedes Element einzeln (Engine, Gamepad-Pfad, Rennen mit der KI)

Start-Commit `cca32796`, Branch `0.2.0-alpha.1`. **Kein Eingriff ins Spiel:** nichts in `game/` geändert, `game.project` unverändert, geschützte KI-Dateien unberührt. Erweitert wurden nur Messwerkzeuge (`tools/validation/ramp_probe.py`: Szenarien `pad19/20/21/23/24` für das Fenster der Hellfire Leap) und ein Gate (`tests/track_elements.lua`: Pin der freien Gasse der Valhalla-Rampen, 297 statt 295 Assertions). Methode wie 10 bis 13: Engine (Defold 1.14.1 Debug, Xvfb, virtuelles Xbox-Gamepad, Fixture `game/main/cut_probe.lua`) für jedes Element einzeln, danach zwölf Rennen mit zwölf Fahrern ohne Engine (`track_elements_probe.lua census`). Rohdaten: `baseline/S5-25-frostfire-*.txt`, Bilder `build/evidence/frostfire_run/s5-21-shots/` (29 Bilder, 1280 × 720 und 1280 × 800).

### 14.1 Bestand (Register, unverändert gegenüber 3.4)

| Element des Pakets | Vorhanden | Anmerkung |
|---|---|---|
| Abkürzung A `high_road` | ja | Brücke ohne Luftstück und ohne Sprung, Knoten 70 → 105, Gate 9, 8,0 / 11,5 m breit, Zeitlimit 18 s, keine Wandstrafe |
| Abkürzung B `hellfire_leap` | ja | Brücke mit Sprung über Lava (`leap_kicker`, Sprung B), Knoten 145 → 184, Gate 13, Mindesttempo 22,2 m/s im Register |
| Zusatz `glacier_cut` | ja | Korridor auf 13 m, 6,0 m breit, Mundloch 9,5 m, Knoten 220 → 251, Gate 16 (Bestätigungs-Gate 4), Wand ab 6,0 × 0,45, Zeitlimit 10 s; die Race-Gates liegen **nicht** an den Mundlöchern (kein Fall wie O-78) |
| Sprung A `valhalla` (Paar) | ja | Knoten 283, Straße 24 m; normal −5,5 (9,0 m, Höhe 1,4, Impuls 7,0), Risiko +6,0 (5,0 m, Höhe 2,6, Impuls 9,6); freie Gasse −1,0 bis +3,5 m (jetzt gepinnt) |
| Sprung B `leap_kicker` | ja | Routensprung am Punkt 4 der Hellfire Leap, das Routendeck ist die Landung |
| Fallen und Barrieren | ja | sechs Fallen (`ice_fall_1/2`, `lava_vent_1/2`, `steam_vent_1/2`), keine auf einem Mundloch, keine Barriere auf einer Route |

### 14.2 Abkürzung A `high_road` (Pad, trocken)

| Szenario | Ergebnis |
|---|---|
| `pad` 22 m/s | abgeschlossen, Gate 10,32 s gegen Straße 12,92 s (**+2,60 s**) |
| `pad25` / `pad18` / `pad14` / `pad10` | abgeschlossen, +2,34 / +3,08 / +3,96 / +5,16 s (der Gewinn wächst mit dem Weg, nicht mit dem Risiko) |
| `pad_noisy`, `lat15..90`, `dog20..120` | alle abgeschlossen (10,37–11,62 s); die Brücke verzeiht jede Schräge, selbst der Winkeleintritt von 12 m (`dog120`) endet mit 1 Wand und 11,62 s |
| Schnee (`heavy_snow`) | `pad` 10,45 s gegen Straße 13,03 s (+2,58 s), `pad18` +3,13 s: kein Unterschied zu trocken |

Die Brücke ist **ohne Risiko**: kein Sprung, keine Wandstrafe, 8 m breit, Zeitlimit 18 s weit entfernt. Der Gewinn ist ein Wegvorteil (Register 0,6 s Zeit für ein 53 m kürzeres Stück bei der Planungsgeschwindigkeit, die Engine misst für einen fehlerfreien Piloten mehr: +2,60 s bei 22 m/s). Die KI nutzt sie in 77 bis 90 % der Fälle und gewinnt **−0,05 bis −0,34 s** (trocken), im Schnee −0,42 bis +0,03 s: **kein sicherer Bonus**, die KI bremst auf der Brücke mehr als auf der Straße. Entscheidung O-79 (High Road beibehalten) bleibt gültig; **O-103** hält fest, dass der menschliche Gewinn (+2,6 s je Durchfahrt, rund 2,5 % einer Runde von rund 103 s) über dem Register (0,6 s) liegt.

### 14.3 Abkürzung B `hellfire_leap` und Sprung B `leap_kicker` (Pad)

| Szenario (trocken) | Absprung | Landung | Ergebnis | Gate-Zeit |
|---|---|---|---|---|
| `pad` / `pad_noisy` 22 m/s | 22,3 m/s | 22,4 m/s, Flug 1,47 s | abgeschlossen | 8,75 / 8,68 s (Straße 12,93 s: **+4,18 s**) |
| `pad25` / `pad24` / `pad23` | 24,9 / 24,1 / 23,7 | gleich | abgeschlossen | 7,83 / 8,07 / 8,35 s |
| **`pad21`** | 21,8 m/s | 21,0 m/s, Flug 1,53 s | abgeschlossen | 9,08 s |
| **`pad20`** | 20,5 m/s | **15,3 m/s**, Flug 1,83 s | **`failed:deck`**, 1 Wiedereinstieg | 19,80 s |
| `pad19` / `pad18` / `pad14` | 19,2 / 18,0 / 14,3 | 15,3 / 15,5 / 14,6 | `failed:deck` | 20,58 / 21,47 / 25,88 s |
| `pad10` / `fall10` | 10,0 / 10,5 | 10,4 / 10,6 | `failed:recovery` | 34,05 / 24,02 s |
| `fall14` | 14,4 | 14,1 | `failed:deck`, Rückkehr, danach Straße mit 22 m/s | 21,02 s |
| `lat15..90`, `dog20..90` | 22,5 bis 23,3 | 22,0 bis 22,9 | abgeschlossen | 8,68–8,97 s |
| `dog120` (Winkeleintritt 12 m) | – | – | verfehlt, kein Eintritt (`open`), die Strecke bleibt auf der Straße | 8,77 s |

**Mindesttempo am Absprung gemessen 20,5 bis 21,8 m/s, Fenster ab 21 m/s sauber, ab 20 m/s Fall** (Register 22,2 m/s; die Rechnung liegt 0,4 bis 1,2 m/s darüber, wie in 3.6). Schnee: dieselbe Grenze (`pad21` abgeschlossen 9,12 s, `pad20` und `pad18` `failed:deck` 20,03 / 21,65 s, `fall14` 21,32 s), Absprung bis 23,1 m/s bei 22 m/s Vorgabe. **Zeitwirkung:** +4,18 s bei sauberem Sprung gegen −5,9 s im Fall bei 18 m/s (`pad18` 21,47 s gegen Straße `road18` 15,58 s) und −7,5 bis −8,7 s im Fall der KI (Rennen, 14.7): Risiko und Gewinn stehen im Verhältnis, der Fall ist erkennbar (Lava, Flug 1,8 s) und fahrbar (Wiedereinstieg an der Strecke, `failed:deck`/`failed:recovery`, kein Landeteleport außerhalb der gesetzten Wiedereinstiegspunkte). Die Steuerbarkeit nach der Landung ist erhalten (`lat`/`dog`-Läufe laufen zum Folge-Gate weiter).

### 14.4 Zusatz `glacier_cut` (Pad)

| Szenario | Ergebnis |
|---|---|
| `pad` 22 m/s | abgeschlossen, 6,98 s gegen Straße 9,03 s (**+2,05 s**); Schnee 7,00 s gegen 9,38 s (+2,38 s) |
| `pad25` / `pad18` / `pad14` / `pad10` | abgeschlossen, +1,93 / +2,33 / +2,93 / +3,75 s |
| `lat15..90` | abgeschlossen (7,00 s): ein schräger Eintritt wird vom Korridor geführt |
| `dog20..120` | abgeschlossen mit 0 bis 2 Wänden (6,98 bis 8,02 s) |
| **`pad_noisy`** (Lenkwackeln 0,07) | **`failed:wall`** bei Gate-Zeit 7,32 s (Wandstrafe: Kontakt ab Schwere 6,0 löscht die Route, `routes.lua`): erwartetes Verhalten der Wandstrafe, steht seit S5-20 in der Tabelle (3.5, `failed:wall`, −1,46 s, 4 Wände bei 12 m/s) |

Die Eisröhre ist die **engste fehlerfrei fahrbare** Route der Strecke (6,0 m), ein Wackeln des Piloten verliert sie, ein sauberer Pilot nicht. Das ist der Preis der Abkürzung (Wandstrafe 0,45 und Abbruch ab Schwere 6,0); die Rückkehr auf die Straße ist fahrbar (`failed:wall`, die Kontrolle bleibt beim Fahrer). Anders als alle acht Korridore der Strecken S5-21 bis S5-24 verliert hier der wackelnde Pilot die Route, weil die Röhre 6,0 m breit ist bei Wänden bis 13 m Höhe: **O-104** (Beobachtung, kein Fehler).

### 14.5 Sprung A: `valhalla_normal` und `valhalla_risk` (Pad)

| Rampe | Fenster (Landestreifen) | 22 m/s Flug / Aufprall | Zeit gegen Straße (7,8 s) | Fehlversuche |
|---|---|---|---|---|
| normal (9,0 m) | sauber ab 14 m/s (bei 12 m/s `none`: kurz gelandet, kein Fehler, kein Wiedereinstieg) | 1,07 s / 10,3 | 8,4 s (**−0,6 s**, bei 25 m/s −0,5 s) | 0 von 17 |
| Risiko (5,0 m) | perfekt ab 16 m/s (12 bis 15 m/s `none`) | 1,48 s / 14,4 | 7,7 s (**+0,1 s**, bei 25 m/s +0,1 s) | 0 von 17; 1 Wand bei Versatz 4,4 m und bei spätem Eintritt |

Beide Rampen tragen **Tempo, keine Rundenzeit**: die normale Rampe kostet 0,5 bis 0,6 s gegen die freie Gasse, die Risiko-Rampe ist zeitneutral und gibt die perfekte Landung; die Reserve gegen das Fenster ist bei 22 m/s 8 m/s (normal) und 6 m/s (Risiko). Schnee: identisch (alle `clean` / `perfect`, Aufprall 10,0–10,5 / 14,4–14,7). Das passt zu `hammer`, `gap` und `speaker` (O-84 a, O-91, O-99); **O-105** ordnet es dem Rampenvergleich in S5-26 zu.

### 14.6 Fallen und Barrieren (Pad, sechs Fallen, Spur 0 und ±6)

| Falle | Mittelspur (6 Anfangswerte) | Randspur | Wirkung |
|---|---|---|---|
| `ice_fall_1` / `ice_fall_2` (Pressen) | **0 Treffer in 12 Läufen** | +6,0: 4 von 6 und 4 von 6 Läufen treffen | Geschwindigkeit fällt auf unter 0,3 m/s (niedrigster Wert in 1,5 s danach 0,06–0,28 m/s), dann frei |
| `lava_vent_1` / `lava_vent_2` | 0 Treffer in 12 Läufen | +6,0: 2 von 6 (`lava_vent_1`), −6,0: 0 von 6 | Verlangsamung 22,4 → 19,0 m/s, kein Stopp |
| `steam_vent_1` / `steam_vent_2` | 0 Treffer in 12 Läufen | +6,0: Treffer mit Wandkontakt des Piloten | Verlangsamung bis 16,7 m/s, bei Wandkontakt Wiedereinstieg des Piloten (Messpilot, wie S5-24 S24-10) |

Alle Fallen stehen am Rand oder vor Straßenabschnitten, **keine auf einem Mundloch, einem Absprung oder einer Landezone** der fünf Elemente; die freie Gasse der Straße ist sauber. Die KI trifft Fallen selten (zwölf Rennen: nur `ice_fall_2` ein- bis dreimal je Rennen, im Schnee zusätzlich einmal `lava_vent_1`). Der `lava_vent_2` bei −6,0 / 140 m endet mit 7 Wänden und 3 Wiedereinstiegen (`reached=0`): Messpilot an der Strecke vorbei, kein Fehler der Falle.

### 14.7 Rennen mit der echten KI (zwölf Rennen, zwölf Fahrer)

Headliner 731/741/751/761 und Legendary Set 731/741, trocken (Wettersaat 11) und Schnee (`snow_front`, Wettersaat 41); trockene Rennen mit Wettersaat 11 und 41 sind bitgleich (`DIGEST` `2e835ab1`). Alle zwölf Rennen enden mit voller Rundenzahl (7 bzw. 11 Runden).

| Route | Trocken (6 Rennen) Einfahrten / abgeschlossen / Sturz | Nutzung | Gewinn (KI) | Schnee (6 Rennen) | Nutzung | Gewinn (KI) |
|---|---|---|---|---|---|---|
| `high_road` | 497 / 497 / 0 | 77–90 % | −0,34 bis −0,05 s | 503 / 502 / 1 | 80–90 % | −0,42 bis +0,03 s |
| `hellfire_leap` | 465 / 455 / **10** (2,2 %), Sturz 18,7–19,1 s gegen Straße 10,3–10,8 s | 70–81 % | +3,00 bis +3,52 s | 423 / 391 / **32** (7,6 %), Sturz 19,4–20,3 s | 58–75 % | +4,74 bis +5,42 s |
| `glacier_cut` | 482 / 482 / 0 | 76–83 % | +0,35 bis +0,48 s | 493 / 493 / 0 | 76–87 % | +0,27 bis +0,78 s |

Rampen (Summe über die sechs Rennen): `valhalla_normal` sauber 66–97 von 67–97 Anläufen, `valhalla_risk` perfekt 2 bis 9 je Rennen (die KI wählt das Risiko selten, wie in S5-20), keine Fehlversuche; `leap_kicker` 59 bis 106 Absprünge je Rennen. Rennende: trocken 6 von 6 beendet (Wände 3, Wiedereinstiege 10); Schnee 6 von 6 beendet (Wände 4, Wiedereinstiege 41). Die Werte stimmen mit dem Stand aus S5-20 überein (Hellfire Leap +3,68 s, 77 % Nutzung, 16 Stürze; High Road −0,26 s; Glacier Cut +0,48 s): **kein Unterschied, weil nichts an der Strecke oder der KI geändert wurde**. Kein Landeteleport, keine falsche Gutschrift: Race-Gates 9, 13 und 16 nur nach Abschluss der Route (Stürze zählen das Folge-Gate erst nach der Rückkehr, `frostfire_cuts` 73 PASS).

### 14.8 Befunde S5-25 und Übergaben

| ID | Befund | Beleg | Maßnahme |
|---|---|---|---|
| S25-1 | **Keine sichere Abkürzung mit unverhältnismäßigem Bonus:** High Road +2,60 s (Pad, kein Risiko, KI −0,2 s), Glacier Cut +2,05 s (Wandstrafe), Hellfire Leap +4,18 s gegen −5,9 bis −8,7 s im Fall | 14.2–14.4, 14.7 | bereits erfüllt, keine Änderung |
| S25-2 | **Hellfire Leap: Mindesttempo am Absprung 20,5 bis 21,8 m/s**, Fenster ab 21 m/s sauber (Register 22,2), im Schnee gleich; die KI stürzt im Schnee 7,6 % (32 von 423), trocken 2,2 % | 14.3, 14.7 | bereits erfüllt (erkennbares Risiko, fahrbare Rückkehr); Register korrigiert (3.6); **O-106** (kein Hinweis auf das Mindesttempo) |
| S25-3 | High Road gewinnt für Menschen +2,6 s, nicht 0,6 s (Register) | 14.2 | Dokument; **O-103** |
| S25-4 | Glacier Cut: Wackelpilot verliert die Route (6,0 m Röhre, Wandstrafe), wie in S5-20 | 14.4 | Beobachtung; **O-104** |
| S25-5 | Valhalla: normal −0,6 s, Risiko +0,1 s (zeitneutral), Fenster 14 / 16 m/s, im Schnee gleich | 14.5 | keine Änderung; **O-105** |
| S25-6 | Fallen sind nicht auf den Elementen; Mittelspur 0 Treffer in 36 Läufen | 14.6 | bereits erfüllt |
| S25-7 | Race-Gates 13 und 16 liegen nicht an Mundlöchern (kein O-78); die Gutschrift gilt erst nach der Route; zwölf Rennen mit voller Rundenzahl; keine Teleports | 14.1, 14.7 | bereits korrekt |
| S25-8 | Portale (`HIGH ROAD`, `HELLFIRE LEAP`, `GLACIER CUT`), Pfeiltafeln, Leitlinien, die Valhalla-Rampen (Chevrons, `VALHALLA DESCENT`-Banner) und der Absprung der Leap bei 1280 × 720 und 1280 × 800 sind lesbar; kein Befund | 08 §6 | keine |
| S25-9 | Pin der freien Gasse (−1,0 bis +3,5 m, 9,0 / 5,0 m) für Valhalla in `tests/track_elements.lua` (297 Assertions) | 10 §8 | neu (nur Test) |

Nicht gefunden: ein falsches Race-Gate, ein Landeteleport, eine Rampe ohne erreichbaren Landestreifen, ein Wiedereinstieg ohne Rückkehr, eine Route, die ein Rennen blockiert, ein bewiesener Fehler an einem der fünf Elemente.

### 14.9 Nicht geprüft (NOT TESTED)

Ein Mensch (Hand, Lenkrad, echtes Gamepad); ein Mensch mit der KI im Verkehr auf den Routen (die Engine-Läufe parken die anderen Karts, „dichter Verkehr“ für die Hellfire Leap nur über die zwölf-Fahrer-Rennen ohne Engine belegt: Nutzung 58 bis 81 %, Stürze 2,2 % trocken, 7,6 % im Schnee); Reifenwahl und Verschleiß in der Engine (die Engine-Läufe wählen keinen Reifen); Wetter außer erzwungenem Schnee (`heavy_snow`); eine schräge Landung der Hellfire Leap von Hand (nur `lat`/`dog` vor dem Absprung); Pad-Folge Valhalla → Glacier Cut; die Spuren zwischen den gemessenen an den Fallen; der Wiedereinstieg des Menschen nach `failed:wall` an der Glacier Cut mit echtem Gamepad.

## 15. S5-26: Fairnessvergleich und KI-Routenregression (alle fünf Strecken)

Stand 2026-12-04, Start-Commit `a5b54f53`, Branch `0.2.0-alpha.1`. **Zum Zeitpunkt der Messung kein Spieleingriff** (`game/` und `game.project` unverändert, alle 52 geschützten Hashes OK); die beiden Befunde S26-1 und S26-2 wurden danach auf Auftrag des Inhabers umgesetzt, Abschnitt 16. Zahlen aus echten Rennen (zwölf Fahrer, echte KI, Headliner = 7 Runden), echten Strecken und den Engine-Läufen aus S5-21 bis S5-25; wo etwas fehlt, steht `-`, `NOT MEASURED` oder `NOT TESTED`. Rohdaten: `baseline/S5-26-*.txt`, Auswertung `baseline/S5-26-fairness-report.txt` (erzeugt von `tools/validation/fairness_compare.py`).

### 15.1 Bestand, Werkzeuge, Methode

- **Rennen (Census, analytischer Boden des Lap-Harness, ohne Engine):** 55 Hauptrennen = 20 trocken (fünf Strecken × Rennsaat 731/741/751/761, Wettersaat 11), 20 nass (Regen `rain_front`, Wettersaat 21, auf vier Strecken; Schnee `snow_front`, Wettersaat 41, auf der Frostfire Run; je vier Rennsaaten), 10 mit verschlissenen Reifen trocken (Saat 731/741), 5 verschlissen und nass (Saat 731). Dazu 8 Rennen der Verschleißstaffel (Frostfire Run, Zustand 0,50 / 0,40 / 0,30 / 0,20, Saat 731/741). **63 Rennen, alle beendet, 756 Fahrerplätze mit voller Rundenzahl.** Zusatzläufe derselben Rennen: 16 mit ENTRY-Zeilen, 22 mit Ursachenzuordnung der Flugabweichungen; **alle 38 sind bitgleich zum Hauptlauf** (`DIGEST`), die Beobachtung greift also nicht in das Rennen ein; dieselben Rennen der Frostfire Run wie in S5-25 geben dieselben Fingerabdrücke (731 trocken `2e835ab1`, 741 `eaf1fa4c`, 731 Schnee `6d7aeb21`).
- **Engine:** die Läufe aus S5-21 bis S5-25 (`baseline/S5-2[1-5]-*routes*.txt`; Defold 1.14.1 Debug, Xvfb, virtuelles Gamepad, Pilot 22 m/s). In S5-26 wurde **kein** neuer Engine-Lauf gemacht: seit S5-20 hat sich am Spiel nur geändert, was die Pakete S5-21 bis S5-25 dokumentieren (O-78 in `ai/special.lua`, Hindernis- und Portalkorrekturen); `tools/validation/ramp_probe.py` und die Strecken der Engine-Läufe sind unberührt.
- **Werkzeuge (nur Messung, kein Spielcode):** `tools/validation/track_elements_probe.lua census` um fünf Beobachtungsblöcke erweitert (`ORDER`, `ORDER_STEP`, `ORDER_PLACES`, `FLIGHT`/`FLIGHT_RAMP`, `ENTRY`) und eine Option `wear` (Testvoraussetzung: **an den Risikostellen** wird der Reifenzustand auf `min(echt, Wert)` gehalten, 150 m vor dem Mundloch bis 60 m hinter der Ausfahrt bzw. 150 m vor bis 120 m hinter der Rampenstelle, danach kommt der echte Wert zurück; Rest des Rennens mit eigenem Verschleiß und eigener Boxenlogik); neu `tools/validation/fairness_compare.py` (liest nur Rohdateien) und `tests/test_fairness_compare.py` (5 Tests).
- **Größen:** Erfolgsquote = abgeschlossen / (abgeschlossen + gescheitert) mit Wilson-Intervall 95 %; Gewinn = Sektor Straße − Sektor abgeschlossen (n-gewichtet über alle Seeds, im selben Zustand); Verlust = Sektor gescheitert − Sektor Straße; Break-even `p* = L / (G + L)`: die Route zahlt sich aus, wenn die Erfolgsquote darüber liegt. **Es gibt keine Soll-Sekunden:** verglichen wird, was die Route bringt, mit dem, was ein Fehler kostet, und mit der Quote, die die Fahrer wirklich erreichen.
- **Grenzen:** ein Rennen ist deterministisch zu Rennsaat und Wettersaat; die Streuung zwischen den Saaten (4 trocken, 4 nass) ist die belegbare Streuung, mehr nicht. Der Boden ist der analytische (Wände sind Klemmen des Lap-Harness, nicht Bullet); ein Mensch fährt nicht mit; die Fahrer sind die zwölf des Laufzeitmoduls, Reifen und Boxenstopps wählen sie selbst (S5-17 bis S5-19).

### 15.2 Soll gegen Ist: zehn Abkürzungen, zehn Sprünge, mit Status

| Strecke | Abkürzung A | Abkürzung B | Sprung A | Sprung B | Zusatz |
|---|---|---|---|---|---|
| `iron_chorus` | `amp_cut` **gemessen** (S5-21, S5-26) | `backstage_cut` **gemessen** | `speaker` (Paar) **gemessen** | **FEHLT** (O-81: nicht in Sprint 5) | – |
| `razorline_riot` | `catwalk_cut` **gemessen** (S5-22, S5-26) | **FEHLT** (O-81) | `kicker` (Paar) **gemessen** | `cut_kicker` (Routensprung) **gemessen** | – |
| `cathedral_of_ash` | `cloister_cut` **gemessen** (S5-23, S5-26) | `broken_gallery` **gemessen** | `gap` **gemessen** | `bell` **gemessen** | `gallery_kicker` (Routensprung) **gemessen** |
| `machine_reign` | `broken_bridge` **gemessen** (S5-24, S5-26) | `furnace_cut` **gemessen** | `hammer` **gemessen** | `bridge_kicker` (Routensprung) **gemessen** | `maintenance_cut` **gemessen** |
| `frostfire_run` | `high_road` **gemessen** (S5-25, S5-26) | `hellfire_leap` **gemessen** | `valhalla` **gemessen** | `leap_kicker` (Routensprung) **gemessen** | `glacier_cut` **gemessen** |

**9 von 10 Abkürzungs- und 9 von 10 Sprungplätzen belegt und gemessen, zwei fehlen** (O-81, Entscheidung: nicht bauen, Übergabe in 15.11); **11 von 11 Routen und 16 von 16 Rampen** laufen in jedem der 63 Rennen mit (Zählung der Einfahrten und Abflüge in `baseline/S5-26-fairness-report.txt`).

### 15.3 Vergleichstabelle der Abkürzungen (Rennen mit der echten KI, alle Saaten, Engine daneben)

Zelle = Gewinn in Sekunden / Erfolgsquote (Stürze von Einfahrten). *trocken* 4 Rennen, *nass* 4 Rennen (Regen, auf der Frostfire Run Schnee), *verschlissen* 2 Rennen mit Reifenzustand 0,15 an den Risikostellen. Spalten *Engine*: sauberer Pad-Lauf mit 22 m/s gegen die Straße (S5-21 bis S5-25), Verlust der gescheiterten Szenarien gegen die Straße bei 22 m/s (Sturz auf der Basis, Mindesttempo-Unterschreitung; Zeit bis zum nächsten Pflicht-Gate), Break-even daraus.

| Strecke / Route | trocken | nass | verschlissen 0,15 | Engine Gewinn | Engine Verlust (Fehler) | Break-even |
|---|---|---|---|---|---|---|
| `iron_chorus` / `amp_cut` | +1,61 s / 100,0 % (0 von 238) | +1,82 s / 100,0 % (0 von 233) | +2,47 s / 100,0 % (0 von 120) | +1,95 | keiner | – |
| `iron_chorus` / `backstage_cut` | +2,06 s / 100,0 % (0 von 241) | +2,13 s / 96,3 % (9 von 245) | +3,15 s / 100,0 % (0 von 133) | +3,00 | keiner | – |
| `razorline_riot` / `catwalk_cut` | +1,40 s / 100,0 % (0 von 233) | +1,72 s / 100,0 % (0 von 220) | +1,55 s / 100,0 % (0 von 127) | +1,75 | +5,37 .. +9,37 | 75 .. 84 % |
| `cathedral_of_ash` / `cloister_cut` | +1,02 s / 100,0 % (0 von 255) | +1,05 s / 100,0 % (0 von 259) | +1,85 s / 100,0 % (0 von 134) | +1,69 | keiner | – |
| `cathedral_of_ash` / `broken_gallery` | +2,19 s / 100,0 % (0 von 235) | +2,43 s / **87,7 %** (29 von 235) | +3,08 s / 98,4 % (2 von 127) | +3,00 | +2,00 .. +7,26 | 40 .. 71 % |
| `machine_reign` / `broken_bridge` | +2,00 s / 100,0 % (0 von 213) | +2,45 s / 99,5 % (1 von 196) | +2,76 s / 100,0 % (0 von 74) | +3,02 | +2,13 .. +7,17 | 41 .. 70 % |
| `machine_reign` / `furnace_cut` | +0,81 s / 100,0 % (0 von 248) | +0,91 s / 100,0 % (0 von 263) | +1,88 s / 100,0 % (0 von 112) | +1,76 | +6,47 | 79 % |
| `machine_reign` / `maintenance_cut` | +1,56 s / 100,0 % (0 von 277) | +1,70 s / 100,0 % (0 von 282) | +1,57 s / 100,0 % (0 von 125) | +1,40 | keiner | – |
| `frostfire_run` / `high_road` | −0,15 s / 100,0 % (0 von 279) | −0,19 s / 99,7 % (1 von 287) | +1,42 s / 100,0 % (0 von 143) | +2,60 | keiner | – |
| `frostfire_run` / `hellfire_leap` | +3,32 s / 96,5 % (9 von 257) | +5,14 s / **90,7 %** (21 von 227) | +5,96 s / **1,9 %** (51 von 52) | +4,18 | +6,87 .. +21,12 | 62 .. 83 % |
| `frostfire_run` / `glacier_cut` | +0,41 s / 100,0 % (0 von 269) | +0,63 s / 100,0 % (0 von 280) | +1,58 s / 100,0 % (0 von 127) | +2,05 | −1,71 (Wandfall schneller als die Straße) | 0 % |

Die vollständige Tabelle (je Bedingung Durchfahrten, Einfahrten, Sektorzeiten Straße / abgeschlossen / gescheitert, Wilson-Intervall, Gewinn je Saat) steht in `baseline/S5-26-fairness-report.txt`. **Unabhängig vom Einzellauf:** das Vorzeichen des Gewinns gilt in jeder der vier trockenen und jeder der vier nassen Saaten für zehn der elf Routen; die Ausnahme ist die High Road (−0,19 bis −0,05 s trocken, in 0 von 4 Saaten positiv; nass 1 von 4), wie schon in S5-20 und S5-25 (O-79, O-103: beibehalten). Spanne des Gewinns je Saat trocken: amp +1,48..+1,72, backstage +2,01..+2,14, catwalk +1,37..+1,43, cloister +0,80..+1,23, gallery +1,98..+2,43, bridge +1,98..+2,02, furnace +0,79..+0,88, maintenance +1,53..+1,58, glacier +0,38..+0,45, hellfire +3,00..+3,52 s.

### 15.4 Erfolgszeit, Fehlerzeit, Risiko ohne Soll-Sekunden

- **Größte Belohnung** ist die Hellfire Leap (+3,32 s trocken je Einfahrt, +5,14 s im Schnee gegen die langsamere Straße), danach Broken Gallery und Backstage Cut (+2,1 bis +2,4 s); die kleinsten sind Glacier Cut (+0,41 s) und Furnace Cut (+0,81 s). **Kein Gewinn über +3,5 s je Durchfahrt, in keiner Saat und keinem Zustand außer dem Schnee-Straßenvergleich der Leap (+4,74 bis +5,42 s, weil die Straße im Schnee 1,9 s langsamer ist, die Brücke nicht).** Eine Route kann je Runde einmal gefahren werden (`state.done`, `routes.lua`).
- **Fehlerzeit (Census):** Hellfire Leap Sturz 18,96 s gegen Straße 10,58 s (+8,37 s), im Schnee +7,58 s; Broken Gallery im Regen +1,95 s; Backstage Cut im Regen −1,04 s (die Wandstrafe kostet weniger als die nasse Straße), Broken Bridge im Regen +2,23 s (ein Fall), High Road im Schnee +0,70 s (ein Fall). In allen anderen Zuständen gab es keinen Fehlerfall.
- **Break-even gegen die echte Quote (Census):** Hellfire Leap trocken `p* = 71,6 %`, Quote 96,5 % (Intervall 93,5 .. 98,1 %) → zahlt sich aus; Schnee `p* = 59,6 %`, Quote 90,7 % (86,3 .. 93,9 %) → zahlt sich aus; Broken Gallery im Regen `p* = 44,5 %`, Quote 87,7 % (82,8 .. 91,3 %) → zahlt sich aus. **Verschlissen (0,15): Hellfire Leap `p* = 66,5 %`, Quote 1,9 % (0,3 .. 10,1 %) → zahlt sich nicht aus, erwarteter Wert rund −6,4 s je Einfahrt.** Die Entscheidung Risiko gegen Belohnung bleibt damit eine Entscheidung, aber nur an **zwei Stellen** (Hellfire Leap, Broken Gallery nass); an acht der elf Routen hat die KI trocken **keinen einzigen Fehlerfall** in 1 991 bis 2 700 Einfahrten (Abschnitt 15.11, S26-6: Entwurfsfrage für Sprint 6, bereits in O-92, O-97, O-103, O-104 entschieden).
- **Engine (Pilot, Pad 22 m/s):** Break-even-Bereiche 75 bis 84 % (Catwalk Cut), 40 bis 71 % (Broken Gallery), 41 bis 70 % (Broken Bridge), 79 % (Furnace Cut), 62 bis 83 % (Hellfire Leap): die Fehlerszenarien sind absichtliche Stürze (Tempo 10 bis 15 m/s, Versatz, Winkel), ihre Kosten gehen in `L` ein; Zahlen und Szenarien: `baseline/S5-26-fairness-report.txt`, Abschnitt Engine. Corridore ohne Fehlerszenario (amp, backstage, cloister, maintenance, high_road) haben **keinen** Verlust (nur Wandstrafe): `-`.

### 15.5 Rampen (16 von 16, trocken, nass, verschlissen)

Wahl und Landung der KI (Summen der trockenen Rennen; vollständig mit nass und verschlissen im Bericht): `speaker` 275 normal / 60 Risiko (18 %), Risiko perfekt 44 (73 %), ohne Streifen 16; `kicker` 275 / 57 (17 %), perfekt 56; `gap` 271 / 65 (19 %), perfekt 54, ohne Streifen 11; `bell` 259 / 57 (18 %), perfekt 54; `hammer` 268 / 68 (20 %), perfekt 63; `valhalla` 281 / 13 (4 %), perfekt 13. Die normalen Rampen landen in 99 bis 100 % sauber. **Eine Landung ohne Streifen kostet nur den Schub, keine Zeit und keinen Sturz** (`landings.lua` vergibt bei Treffer den Schub, sonst nichts): die Risikorampen zahlen weiter ±0,0 bis +0,1 s (O-84 a, O-91, O-99, O-105: beibehalten). Verschlissen (0,15) treffen die Risikorampen weniger: `hammer_risk` 0 von 34 perfekt (das Fenster verlangt 21 m/s, das Kart schafft mit dem Satz weniger), `speaker_risk` 15 von 35; die normalen Rampen bleiben sauber. Die Routensprünge (`cut_kicker`, `gallery_kicker`, `bridge_kicker`, `leap_kicker`) haben keinen eigenen Streifen; ihr Ergebnis ist das der Route (15.3).

### 15.6 Regen, Schnee und hoher Verschleiß an den Risikopunkten

1. **Nass allein ist kein Risiko, ein toter Satz Reifen ist es.** Die nassen Rennen zeigen Stürze an genau drei Stellen: Broken Gallery (29 von 235), Hellfire Leap (21 von 227, Schnee), Backstage Cut (9 von 245, Wandfall). Der Reifenzustand der Fahrer beim Einfahren (Läufe mit ENTRY-Zeilen, vier Saaten je Strecke und Wetter): **alle Gescheiterten fuhren mit fast leeren Sätzen**, die Abgeschlossenen im Mittel mit 0,56 bis 0,75.

| Strecke / Route / Wetter | Ausgang | Einfahrten | Reifenzustand (Mittel / kleinster) | Tempo beim Einfahren (Mittel / kleinstes, m/s) |
|---|---|---|---|---|
| `hellfire_leap` trocken | abgeschlossen | 248 | 0,66 / 0,23 | 24,1 / 21,0 |
| `hellfire_leap` trocken | `failed:deck` | 9 | **0,19** / 0,00 | **20,5** / 20,3 |
| `hellfire_leap` Schnee | abgeschlossen | 206 | 0,75 / 0,21 | 24,1 / 21,5 |
| `hellfire_leap` Schnee | `failed:deck` | 21 | **0,20** / 0,00 | **20,6** / 20,3 |
| `broken_gallery` Regen | abgeschlossen | 206 | 0,63 / 0,08 | 22,9 / 18,3 |
| `broken_gallery` Regen | `failed:deck` | 29 | **0,006** / 0,00 | 21,1 / 18,3 |
| `backstage_cut` Regen | `failed:wall` | 9 | **0,02** / 0,00 | 18,7 / 17,3 |

2. **Verschleißstaffel Hellfire Leap (Frostfire Run, trocken, Saat 731/741, Reifenzustand an den Risikostellen gehalten):**

| Zustand | Einfahrten | abgeschlossen / gescheitert | Erfolgsquote (95 %) |
|---|---|---|---|
| 0,50 | 124 | 124 / 0 | 100 % (97,0 .. 100) |
| 0,40 | 127 | 127 / 0 | 100 % (97,1 .. 100) |
| 0,30 | 101 | 100 / 1 | 99,0 % (94,6 .. 99,8) |
| **0,20** | 71 | **2 / 69** | **2,8 % (0,8 .. 9,7)** |
| **0,15** | 52 | **1 / 51** | **1,9 % (0,3 .. 10,1)** |

Die Brücke kippt zwischen 0,30 und 0,20: das Mindesttempo am Absprung ist 21 m/s (S5-25), der Satz bei Zustand 0,20 schafft höchstens `25 × (1 − 0,55 × 0,34) ≈ 20,3 m/s` (`pitstop.json`: `pace_speed` 0,55, `pace_loss_cap` 0,34; der Gripverlust erreicht die Kappe bei Zustand 0,15, bei 0,20 liegt er bei 0,30): die gemessenen Tempi der Gescheiterten (20,3 bis 20,6 m/s) sind genau diese Grenze. Das ist **dieselbe Schwelle, bei der der Assistent selbst `PIT RECOMMENDED` zeigt** (`assistant.recommend_condition` 0,30, `tyres_worn` 0,30).
3. **Die KI wählt die Leap trotzdem** (Nutzung bei 0,20: 39 bis 45 % statt 76 %, Quote 3 %), weil `ai/special.lua` den Reifenzustand nicht kennt (kein Zugriff auf `tyres`); das trifft nur die KI selbst (Verlust +6,6 bis +8,4 s, kein Vorteil). Zum Messzeitpunkt geschützt, nicht geändert; danach umgesetzt: **O-108**, §16.2.
4. **Wert der Abkürzung steigt mit dem Verschleiß** (verschlissen 0,15 gegen trocken): Furnace Cut +0,81 → +1,88 s, Glacier Cut +0,41 → +1,58 s, High Road −0,15 → +1,42 s, Cloister Cut +1,02 → +1,85 s, Amp Cut +1,61 → +2,47 s; die Straße kostet mit abgefahrenen Reifen in den Kurven mehr, die Route ist gerader. Für alle zwölf gleich, kein Vorteil Einzelner: **O-109**.

### 15.7 Sichtbarkeit der Sprünge: keine unsichtbare Korrektur, keine Verdeckung durch Partikel

1. **Quelle:** der Flug ist reine Ballistik. `game/core/kart/controller.lua` setzt in der Luft nur `vy -= 9,81 × gravity_multiplier × dt`, `x/z` mit der Geschwindigkeit, `y` mit der neuen Fallgeschwindigkeit; eine Bodenhaftung (`ground_snap` 0,65 m) greift erst beim Aufsetzen, Lenkung in der Luft ist mit `air_steering` gedämpft (Eingabe, sichtbar). `landings.lua` hat keine Wirkung auf die Flugbahn: ein Treffer des Streifens gibt Schub und ein Ereignis, kein Versetzen. Außerhalb des Reglers schreibt nichts `vy`/`y` eines fliegenden Karts.
2. **Messung:** in jedem Tick, in dem ein Kart zwei Ticks hintereinander fliegt, muss die Lage um genau `Geschwindigkeit × dt` weiterrücken. **631 697 Flug-Tick-Paare an 16 von 16 Rampen (8 672 Abflüge, 63 Rennen, zwölf Fahrer): keine Abweichung in der Höhe (`dy` 0,0000 m); 35 horizontale Abweichungen über 2 cm (größte 1,29 m), alle erklärt: 26 Kartkontakt (zwei fliegende Karts schieben sich auseinander, `race/contact.lua` rechnet das in der Luft wie am Boden), 9 Wandklemme des Harness; ungeklärt 0.** Die Prüfung ist nicht leer: eine Kopie der Probe, die jeden siebten Tick fliegende Karts um 0,3 m versetzt, findet 375 von 2 593 Paaren (größte Abweichung 0,3000 m; `baseline/S5-26-flight-mutation.txt`).
3. **Partikel:** `tests/vfx_jumps.lua` (276 Prüfungen, PASS): der Flug erzeugt keinen Rauch und keinen Staub, der Absprung-Stoß ist auf `takeoff.hold` ≤ 0,25 s begrenzt und schwächer als der Aufsetz-Stoß, der Aufsetz-Stoß wächst mit der Fallgeschwindigkeit bis zur Kappe `landing.peak` ≤ 1, die Hüllkurve ist nach rund einer Sekunde weg, zwölf Landungen auf einmal erzeugen höchstens `max_active` Stöße (nur die nahen), und das Rennen ist mit und ohne die Stoß-Hörer **identisch** (Flugzeit, Aufschlag, Zeitpunkt). Der Stoß kommt erst **nach** dem Kontakt und kann die Anfahrt und die Luftphase nicht verdecken.
4. **NOT TESTED:** ein Bild des Aufsetzmoments mit Stoß in der Engine bei 1280 × 720 / 1280 × 800 (S5-25 hat Absprung und Landestreifen als lesbar belegt, 08 §6, aber nicht den Stoß im Bild); wie viel der Stoß in der Kamera des Menschen verdeckt, ist damit gemessen nur als Hüllkurve, nicht als Bildanteil.

### 15.8 Zwölfer-Feld: Gate-Reihenfolge, Plätze, Ein- und Ausstiegsereignisse

Je Rennen in jedem Tick geprüft (ohne Eingriff): Gates der Fahrer **eines nach dem anderen in der Reihenfolge der Strecke** (`passed` wächst um genau 1, `last_gate` ist der Nachfolger), alle 0,5 s die Plätze (eine Permutation 1..12, Rang gegen Fortschritt, Fertige vor Unfertigen), am Ende Zielreihenfolge nach Zielzeit, volle Rundenzahl und `Runden × Gates` Überquerungen je Fahrer, die Routenereignisse (jedes `special_route_complete`/`failed` gehört zu einem `enter` derselben Route, kein zweites `enter` auf einer Route), Race-Gates auf einer Route.

| Messgröße | Wert (63 Rennen) |
|---|---|
| Gate-Überquerungen | 119 868 |
| Platz-Stichproben (je 0,5 s) | 84 824 |
| Routeneinfahrten | 8 909 |
| Verletzung der Gate-Reihenfolge / mehrere Gates in einem Tick | **0 / 0** |
| Platzvergabe (doppelt, außerhalb 1..12) / Rang gegen Fortschritt | **0 / 0** |
| Zielreihenfolge / Rundenzahl / Überquerungen je Fahrer | **0** |
| Routenereignisse ohne Gegenstück / Route am Rennende offen | **0 / 0** |
| Einfahrt bei einem anderen nächsten Gate als dem Entry-Gate | **0** |
| Race-Gates, die auf einer Route überquert wurden | 0 |

Eine Route vergibt keine Race-Gates; die Gutschrift der Gates folgt der Straße (Bestätigung zu 4. Punkt 5 in Abschnitt 4). **Keine Teleports** außer dem Wiedereinstieg (`recovery`), den jedes Kart gleich hat.

### 15.9 Befund: der Fortschrittswert der Plätze springt an Routenübergängen

Die Plätze entstehen aus `driver.progress = passed + (Entfernung − letztes Gate) / Abstand zum nächsten Gate` (`race/manager.lua` `rank`); auf einer aktiven Route ersetzt `routes.distance` die Straßenentfernung durch die **nächstliegende Stelle der Routenlinie, linear auf die Straßenstrecke Mundloch → Ausfahrt abgebildet**. Ergebnis: ein Sprung im Fortschrittswert an der Einfahrt (und bei der Leap an der Ausfahrt), gemessen in Metern pro Tick und je Route (ORDER_STEP, 63 Rennen):

| Route | Einfahrt (Mittel, min..max) | davon sofort ein Platz besser | Ausfahrt |
|---|---|---|---|
| `high_road` | +5,7 m (5,0 .. 6,2), 1 345 Fälle | 3 % | – |
| `catwalk_cut` | +13,8 m, 637 | 19 % | – |
| `amp_cut` | +14,5 m, 650 | 9 % | – |
| `broken_gallery` | +14,4 m, 659 | 7 % | −14,8 m (33) |
| `broken_bridge` | +14,3 m, 512 | 16 % | – |
| `cloister_cut` | +16,5 m, 715 | 12 % | – |
| `maintenance_cut` | +17,9 m, 748 | 11 % | – |
| `furnace_cut` | +18,5 m, 675 | 18 % | – |
| `backstage_cut` | +21,4 m, 682 | 12 % | +16,5 m (9) |
| `glacier_cut` | +32,3 m, 1 299 | 19 % | – |
| `hellfire_leap` | **+67,9 m**, 987 | **40 %** | **+38,0 m** (177), 28 % sofort besser |

Folgen: (a) **kein Zeitvorteil**: Zielzeit und Gutschrift laufen über Gate-Überquerungen, nicht über den Wert; (b) die **Platzanzeige** und alles, was `driver.position` liest, sehen den Routennehmer bei der Einfahrt um bis zu 68 m weiter vorn (die Leap gewinnt tatsächlich +3,3 s ≈ 76 m); lesende Stellen: HUD, `ai/driver.lua:105` (`lost_ground`), `ai/special.lua:163, 255` (Aufholdrang, Routenwahl), `environment/passes.lua` (Jubel der Tribüne bei einem „Überholen“, nur sichtbar); (c) auf der Route gewinnt ein Fahrer 2,2 bis 23 Plätze je 100 Fahrersekunden (Straße 2,7 bis 3,4), davon der Sprung bei der Einfahrt der sofortige Teil. **Zwei weitere Ursachen derselben Abbildung, beide ohne Routen:** feste Kurven (`cathedral_of_ash` Knoten 366: +20,4 bis +22,9 m, 73 Mal; `razorline_riot` Knoten 343 bis 346: +4,7 bis +13,6 m, 47 Mal; für alle Fahrer gleich, `baseline/S5-26-progress-step-debug.txt`) und der Rückholsprung nach einem Sturz der Leap (−173 m im Mittel, 161 von 183 Fällen; legitim, das Kart wird dorthin gesetzt). Zum Messzeitpunkt nicht geändert (der Wert speist die geschützte KI und den Rennfluss); danach vom Inhaber freigegeben und umgesetzt: **O-107**, §16.1.

### 15.10 Geschützte KI, Rivalitäten, `game.project`

`sha256sum -c protected-paths.sha256`: **52 von 52 OK** (vor und nach den Messungen, `ai/special.lua` mit dem Hash von O-78); `git diff` gegen den Start-Commit auf `game/` und `game.project` leer, `game.project`-Hash `e2e0641a…` gleich. Die Messläufe sind bitgleich zu den Läufen ohne Beobachtung (38 von 38 `DIGEST` gleich, vier Fingerabdrücke aus S5-25 reproduziert): kein Eingriff in Rennlinie, Überholen, Verteidigung, Verkehr, Persönlichkeiten, Zweikämpfe, Grudges oder Rivalitäten. `./tools/validate --quick` rc 0 (265 s, 1417 Python-Tests, davon 5 neu; alle Lua-Module einschließlich der KI-Kalibrierung `ai_calibration`, `ai_race`, `rivalry`).

### 15.11 Befunde S5-26 und Übergaben

| ID | Befund | Beleg | Maßnahme |
|---|---|---|---|
| S26-1 | **Fortschrittswert springt an Routenübergängen** (+5,7 bis +67,9 m an der Einfahrt, die Leap +38,0 m an der Ausfahrt): Platzanzeige und `driver.position` weichen kurz von der Wirklichkeit ab, bei der Leap in 40 % der Einfahrten sofort ein Platz besser; kein Zeitvorteil | 15.9 | zum Messzeitpunkt nicht geändert (geschützte Eingänge); **O-107, danach vom Inhaber freigegeben und umgesetzt (§16.1)** |
| S26-2 | **Alle Stürze der nassen Rennen und der Leap trocken sind Stürze mit abgefahrenen Reifen** (Mittel 0,19 / 0,20 / 0,006 / 0,02, Tempo der Leap 20,3 bis 20,6 gegen 21 m/s nötig); die KI kennt den Reifenzustand bei der Routenwahl nicht | 15.6 | zum Messzeitpunkt keine Änderung (geschützt); **O-108, danach vom Inhaber freigegeben und umgesetzt (§16.2)** |
| S26-3 | **Die Hellfire Leap ist unter Reifenzustand 0,30 bis 0,20 nicht fahrbar** (Quote 2 bis 3 %), gleiche Schwelle wie `PIT RECOMMENDED` | 15.6 Tabelle | bereits erfüllt (erkennbares Risiko, Assistent warnt); Hinweisschild bleibt O-106 |
| S26-4 | **Wert der Abkürzungen steigt mit dem Verschleiß** (bis +1,6 s mehr) | 15.6 Punkt 4 | beibehalten; **O-109** |
| S26-5 | **Keine unzulässigen Zeitvorteile:** kein Gewinn über +3,5 s je Durchfahrt (Leap +3,32 s trocken), alle Gewinne in jeder Saat gleichen Vorzeichens (außer High Road), kein Landeteleport, kein Rubberband, keine Zeitkorrektur; Race-Gates nur nach der Route | 15.3, 15.7, 15.8 | bereits erfüllt, keine Änderung |
| S26-6 | **Acht der elf Routen sind für die KI ohne Fehlerfall** (0 Stürze in 1 991 bis 2 700 trockenen Einfahrten, nur Wandstrafen); Risiko tragen nur Leap (96,5 %), Gallery nass (87,7 %), Backstage nass (96,3 %) | 15.3, 15.4 | Entwurfsfrage, in O-92, O-97, O-103, O-104 entschieden (beibehalten); Sprint-6-Übergabe **O-110** |
| S26-7 | **Kein unsichtbar korrigierter Sprung:** Flug exakt ballistisch (631 697 Tick-Paare, 16 Rampen), 35 horizontale Abweichungen vollständig erklärt (26 Kartkontakt, 9 Wand), Mutation gefunden; Partikel nur nach dem Kontakt und gedeckelt (`vfx_jumps` 276) | 15.7 | bereits erfüllt; Kartkontakt in der Luft **O-111** (Beobachtung) |
| S26-8 | **Rennintegrität im Zwölferfeld:** 63 Rennen, 0 Verletzungen (Gate-Reihenfolge, Plätze, Zielreihenfolge, Routenereignisse) | 15.8 | bereits erfüllt |

Nicht gefunden: ein Rennen mit falscher Gate-Reihenfolge, doppelter Platzvergabe oder offener Route am Ende, ein unerklärter Versatz in der Luft, eine Route mit einem Gewinn über +3,5 s im Trockenen, eine Rampe ohne Landung.

**Übergabe Sprint 6 (Track Engineering), baulich, nach Rang:** 1. die zwei fehlenden Plätze (Iron Chorus Sprung B, Razorline Riot Abkürzung B, O-81); 2. echtes Risiko in den acht fehlerfreien Routen (engerer Gang oder härtere Wandstrafe: Cloister O-92, Furnace O-97, Maintenance, Amp, Catwalk, High Road O-103, Glacier O-104; **O-110**); 3. Belohnung der Risikorampen (zeitneutral: O-84 a, O-91, O-99, O-105); 4. Hinweis auf das Mindesttempo der Leap (O-106) und Sichtbarkeit des Reifen-Zustands vor der Leap; 5. Hindernisse auf den Rampenspuren (Pendel O-95, Pressen O-100). Vollständig mit Begründung in `11-open-issues.md` §5a.

### 15.12 Nicht geprüft (NOT TESTED)

Ein Mensch (Hand, Lenkrad, echtes Gamepad) auf den Routen und Rampen mit abgefahrenen Reifen; Reifenwahl und Verschleiß in der Engine (der Verschleiß wurde im Rennen mit dem analytischen Boden gehalten, die Engine-Läufe der Pakete wählen keinen Reifen); Regen und Schnee in der Engine außer den Läufen der Pakete (`heavy_rain`, `heavy_snow`); ein Bild des Aufsetz-Stoßes im Spiel; die Fortschrittsabbildung (15.9) in der Engine (sie ist dieselbe Lua-Funktion); Rennen mit anderen Profilen als Headliner und Wetter außer klarem Himmel, Regenfront und Schneefront; eine Maschine mit anderer GPU (die Läufe sind CPU, keine Aussage zur Bildrate).

## 16. S5-26 Nachtrag: O-107 und O-108 umgesetzt (Freigabe des Inhabers: „mach das entscheide du“, 2026-12-04)

Der Inhaber hat die beiden Freigaben aus 15.11 erteilt und die Ausführung mir überlassen. Entscheidung: **beide Befunde werden jetzt umgesetzt, jeweils so klein wie möglich**, weil beide belegt sind (15.6, 15.9), nur die Spielerin oder den Spieler der KI-Seite berühren (kein Zeitvorteil für irgendwen) und je ein Lesezugriff beziehungsweise eine Zeile Abbildung sind. Kein Rubberband, kein Teleport, keine neue KI-Logik.

### 16.1 O-107: der Fortschrittswert springt nicht mehr (`game/core/track/routes.lua`, `M.distance`)

**Ursache (an einem echten Lauf belegt, `trial`-Spur der Hellfire Leap):** die Route wird bei Abkürzungen mit Bestätigungs-Gate erst am Bestätigungs-Gate aktiv (Leap: 52 m hinter dem Mundloch). Dort ersetzte `routes.distance` die Straßenentfernung (1230 m) durch `Straßenbeginn der Route + Straßenstrecke × Anteil` mit `Straßenbeginn = node` und `Straßenende = exit_node`: im selben Tick sprang der Wert auf 1291 m (+61 m). Dieselbe Art von Sprung gab es an jeder Route und an jedem Routenende (die Rückkehr liegt nicht bei `exit_node`).

**Änderung:** die Abbildung beginnt bei dem Straßenwert, den der Fahrer einen Tick vorher hatte (`k.track_distance`, vom letzten `rank`), und endet bei der Projektion des letzten Routenpunkts auf die Rennlinie (dort nimmt die Straße den Fahrer zurück); dazwischen wächst der Wert linear mit dem Weg entlang der Route. Eine Route, die nicht innerhalb einer halben Runde zurückkehrt, behält die alten Knoten. Eine Datei, rund 30 Zeilen; `race/manager.lua` und alle Leser (KI, Tribüne, HUD) sind unverändert und sehen jetzt einen stetigen Wert. Der Wert bleibt ein Anzeige- und Abstandswert: Gutschrift, Zielzeit und Gates laufen weiter über die Gate-Überquerungen.

**Messung vorher / nachher** (acht Rennen, dieselben Saaten, Headliner, zwölf Fahrer; Rohdaten `baseline/S5-26-census-after-o107-o108.txt`, Auswertung `S5-26-fairness-report-after.txt`):

| Rennen | Einfahrten v/n | Stürze v/n | Leap Einfahrten/Stürze v/n | Sprünge über 1 m an Routenübergängen v/n | Fortschritt über 4 m je Tick v/n | größter Sprung (m) v/n |
|---|---|---|---|---|---|---|
| Cathedral Circuit 731 klar | 128 / 124 | 0 / 0 | – | 128 / 0 | 5 / 7 | 22,88 / 22,89 |
| Cathedral Circuit 731 Regen | 125 / 128 | 8 / 4 | – | 133 / 4 | 7 / 8 | 20,39 / 22,87 |
| Frostfire Run 731 klar | 198 / 193 | 0 / 0 | 66/0 / 67/0 | 198 / 2 | 0 / 1 | 68,25 / 144,57 |
| Frostfire Run 731, Reifen 0,20 | 181 / 132 | 37 / 0 | 38/37 / 0/0 | 218 / 0 | 1 / 0 | 144,61 / 1,67 |
| Frostfire Run 731, Reifen 0,30 | 185 / 178 | 0 / 0 | 48/0 / 43/0 | 185 / 4 | 0 / 0 | 68,33 / 2,01 |
| Frostfire Run 741 klar | 209 / 206 | 6 / 0 | 64/6 / 62/0 | 215 / 1 | 0 / 0 | 68,34 / 1,81 |
| Iron Chorus 731 klar | 115 / 119 | 0 / 0 | – | 115 / 0 | 0 / 0 | 21,70 / 1,58 |
| Razorline Riot 751 Regen | 60 / 56 | 0 / 0 | – | 60 / 0 | 6 / 0 | 14,29 / 1,75 |
| **Summe** | 1 201 / 1 136 | 51 / **4** | | 1 252 / **11** | | |

Die Sprünge an den Routenübergängen sinken von 1 252 auf 11 (jeder höchstens rund 2 m; ein Tick bei 30 m/s Boosttempo sind 0,5 m); die Leap-Einfahrt von +67,9 m auf +1,1 m, die Ausfahrt von +38,0 m auf +1,1 m, die Broken Gallery von −14,8 m auf −2,4 m. Die Spalte „über 4 m je Tick“ zählt die zwei Kurven ohne Route und die Sturzrückholung der Leap (144,6 m, ein Versatz der Rückholstelle, legitim); sie bleiben **bewusst unverändert** (siehe 16.4). Rennintegrität in den acht Rennen: 0 Verletzungen (15 456 Gate-Überquerungen, 11 018 Platz-Stichproben).

### 16.2 O-108: die KI lässt eine Route aus, die ihr Reifensatz nicht trägt (`game/core/ai/special.lua`, `M.think`)

**Ursache (an der Entscheidung belegt, Debug-Ausgabe der Commit-Tempi):** die KI prüft `kart.speed >= info.min_speed` mit dem **momentanen** Tempo. Ein Fahrer mit leerem Satz trägt beim Entschluss noch einen Schub (Leap: 29,9 bis 31,9 m/s, 0,5 bis 0,8 s Schub übrig), und fällt auf dem Weg zur Brücke auf das, was der Satz hält (20,3 bis 20,6 m/s bei Zustand 0,20) — unter die 21 m/s, die der Absprung braucht.

**Änderung:** eine Bedingung im Planungsschritt: hat die Route ein Mindesttempo (`info.min_speed > 0`) und hält der Satz im Dauerbetrieb weniger als `Mindesttempo − jump_landing_speed_margin` (1,0 m/s), wird der Plan für diese Runde verworfen (`ai.reason = "tyres cannot carry the route"`). „Hält“ ist `tuning.maximum_speed × tyres.pace(...)`, dieselbe Formel, mit der die Laufzeit das Kart bremst (`main/runtime.lua`) und der Boxen-Assistent (`ai/pit.lua`) den Satz bewertet; kein neuer Wert, kein neues Datenfeld. Eine Datei, eine Bedingung, ein Lesezugriff (`kart.tyres`).

**Wirkung** (Wert der Bedingung in Zustand: 0,50 → 23,6 m/s, 0,30 → 22,0, 0,25 → 21,4, 0,22 → 21,1, **0,20 → 20,9 (Leap ausgelassen)**, 0,15 → 20,3): Reifen 0,20: Leap-Einfahrten 38 → **0**, Stürze 37 → **0** (die Fahrer bleiben auf der Straße); Reifen 0,30: 48 → 43 Einfahrten, 0 → 0 Stürze (Quote 100 %, wie vorher); Frostfire 741 klar: 6 → 0 Stürze (die Fahrer mit schwachem Satz lassen die Leap aus), 731 klar 0 → 0; Gesamtstürze in den acht Rennen 51 → 4. Routen ohne Mindesttempo (alle Korridore) und alle Routen mit Mindesttempo, die ein Satz im ungünstigsten Fall noch trägt (Satz 20,3 m/s gegen 17,0 bis 17,7 am Absprung der anderen Brücken), sind nicht betroffen.

**Was bleibt:** vier Stürze der Broken Gallery im Regen (Cathedral 731: 8 → 4). Dort ist der Absprungwert nicht das Tempo (Tempo beim Einfahren 21,1 gegen 17,0 nötig), sondern die Haftung des toten Satzes auf nassem Holz; **O-113**, nicht in dieser Änderung (kein belegter einfacher Schwellenwert, Daten in 15.6).

### 16.3 Schutz: Test, geschützte Dateien, Spielstand

- **Neu:** `tests/route_progress.lua` (72 Assertions, im Registrar `lua_modules.CORE`, 152. Modul): Fortschritt an der Aktivierung = Straßenwert vom Tick davor (alle elf Routen), Fortschritt am letzten Punkt = Straßenwert der Rückkehr (alle elf), wächst entlang der Route, kein Wert ohne aktive Route; Leap mit Satz 0,20 und 0,10 bleibt auf der Straße (Boost 31 m/s), Satz 0,30 / 0,50 / 1 und ein Kart ohne Satz entscheiden wie vorher. **Mutationen, beide rot:** `special.lua` auf den alten Stand zurück → „a driver on a set worn below the Hellfire Leap's line keeps to the road“; `routes.lua` auf den alten Stand → „cloister_cut progress at activation continues the road value (17.41)“ (Cathedral; die Leap sprang 61 m).
- **Angepasst (Freigabe liegt vor):** `tests/competitive_ai.lua` (zwei Zeilen: die Abbildungsprüfung der Fixture übergibt den Straßenwert des Ticks davor), neuer Hash in `protected-paths.sha256` mit Vermerk; `ai/special.lua` ebenso (vorheriger Hash vermerkt, wie bei O-78). `race_polish` forderte, dass kein Wort `rubber` in den Dateien der KI steht: Kommentar umformuliert. `tests/test_validate_suite.py` zählt 152 statt 151 Module.
- **Nicht angefasst:** `race/manager.lua`, `ai/driver.lua`, `ai/traffic.lua`, `ai/rivalry.lua`, `ai/pit.lua`, alle Rennlinien-, Überhol-, Verteidigungs-, Zweikampf-, Grudge- und Rivalitätsdateien; `game.project`; Strecken- und Inhaltsdaten.
- Die Rennen der Frostfire Run haben neue Fingerabdrücke (731 klar `d126e705`, 741 klar `501b9a2b`, Reifen 0,20 `e94e828b`, Reifen 0,30 `295b0289`; Cathedral 731 klar `6560ff6a`, Regen `ccdc2330`; Iron Chorus 731 `607ab6c9`; Razorline 751 Regen `1586d9a0`): erwartet, weil die KI den Fortschritt anderer Karts liest (`traffic`, `rivalry`) und die Leap anders wählt; die KI-Module selbst sind bis auf die eine Bedingung unverändert.

### 16.4 Was nicht geändert wurde, und warum

- **Zwei feste Kurven mit Fortschrittssprung ohne Route** (Cathedral Knoten 366, +20,4 bis +22,9 m; Razorline Knoten 343 bis 346, bis +13,6 m): der Wert springt für alle Fahrer an derselben Stelle; die Quelle ist nicht `routes.distance`, sondern die Zuordnung zum nächsten Straßenstück (`query.nearest_local`) an einer Falte der Strecke. **O-114**, `NOT TESTED` an der Stelle; Behebung wäre eine Änderung der Straßenzuordnung aller Karts.
- **Sturzrückholung der Leap** (−173 m im Mittel): das Kart wird dorthin gesetzt, der Wert folgt, legitim.
- **Wetter-Stürze der Broken Gallery** (O-113).

### 16.5 Prüfung nach der Änderung

`./tools/validate` (voll, mit den 17 langsamen Simulationsmodulen): rc 0 (626 s, 517 Lua-Dateien, 1 468 Python-Tests; vorher zwei Befunde behoben, beide Folgen der Änderung: `race_polish` forderte, dass das Wort `rubber` in keiner KI-Datei steht, `test_validate_suite` zählt 152 statt 151 Lua-Module). `./tools/defold build` rc 0 und `./tools/defold smoke` PASS (fünf Fahrer, Bullet-Boden und Rampenabfragen, drei gültige Runden). `tests/route_progress.lua` 72, `tests/competitive_ai.lua` 160, `ai_calibration` 391, `rivalry` 162, `race_polish` 241, `frostfire_cuts` 73: PASS. `game.project` unverändert (Hash `e2e0641a…`); `sha256sum -c protected-paths.sha256` 52 von 52 OK (mit den zwei vermerkten neuen Hashes für `ai/special.lua` und `tests/competitive_ai.lua`). Nicht gelaufen: `./tools/defold input-smoke` (keine Eingabeänderung).

**Rollback:** `git revert` des Nachtrag-Commits (nimmt `routes.lua`, `special.lua`, Test, Registrar, Hashes und Dokumente gemeinsam zurück; der Messcommit davor bleibt).
