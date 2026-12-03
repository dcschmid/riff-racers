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
| **Abkürzung B** `furnace_cut` (FURNACE CUT) | Korridor auf 30 m, Knoten 111 → 131, Gate 10 | (-541, 31, 30,0) → (-541, -82, 30,0) | 114 / 146 m (33 m) | 6,0 / 7,3 s (1,2 s) | 6,2 / 9,5 m | **Zwei Dampfdüsen** (`steam_vent_1/2`) auf der Strecke; Wand ab 6,5 × 0,50; Zeitlimit 9 s | Ausgang 131; 2 Punkte (am wenigsten aller Routen) | `drift_skill`, 0,25, 1,29 |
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
| **S5-21** | `iron_chorus` | `amp_cut`, `backstage_cut`, `speaker` (Paar); **Sprung B FEHLT** | Engine: beide Korridore sauber (+1,19 / +2,24 s), schräg verfehlt/Wand; Census 70 / 74 % Nutzung, 1 Wandfall im Regen | Rampenpaar `speaker` in der Engine bei 14 / 18 / 22 / 25 m/s und 0,05–0,12 rad; Korridor im Regen mit hohem Verschleiß; dichter Verkehr am Bühnenkisten-Hindernis; 1280 × 800 / 720 |
| **S5-22** | `razorline_riot` | `catwalk_cut`, `kicker` (Paar), `cut_kicker`; **Abkürzung B FEHLT** | `cut_probe` 17/17, Gewinn 2,16 s, Fall 2,32–4,54 s; Census 66 % | Rampenpaar `kicker` in der Engine; Catwalk Cut bei Regen; schräge Landung; Verkehr |
| **S5-23** | `cathedral_of_ash` | `cloister_cut`, `broken_gallery`, `gap`, `bell`, `gallery_kicker` | `cut_probe` 17/17, Gewinn 1,78 s; Census: Gallery im Regen 8 Stürze | Rampenpaare `gap` und `bell` in der Engine; Gallery bei Regen (F-3); Cloister mit Verkehr; Namensregel O-01 |
| **S5-24** | `machine_reign` | `broken_bridge`, `furnace_cut`, `maintenance_cut`, `hammer`, `bridge_kicker` | `cut_probe` 17/17, Gewinn 1,77 s; Furnace: zwei Dampfdüsen; **F-1** | **O-78 umsetzen** (Vertrag in `11-open-issues.md` §4s.1: eine Bedingung in `special.think`, Rennen der vier anderen Strecken Bit für Bit gleich, Tunnelquote vorher/nachher); `hammer` in der Engine; Dampfdüsen im Verkehr; Tunnel mit Pilot und mit KI |
| **S5-25** | `frostfire_run` | `high_road`, `hellfire_leap`, `glacier_cut`, `valhalla`, `leap_kicker` | `cut_probe` 17/17, Gewinn 3,29 s, Fall 7,2–11,4 s; Census Leap im Schnee 15 % Stürze (F-3) | `valhalla` in der Engine; Leap bei Schnee; High Road (F-2) |
| **S5-26** | alle | alle 11 Abkürzungen, 16 Rampen | Register, Census, Engine (dieses Dokument) | Vergleichstabelle, Erfolgsquote über mehrere Seeds, Sichtbarkeit der Sprünge (keine unsichtbare Korrektur, keine Partikel-Verdeckung, vgl. `tests/vfx_jumps.lua`), Diff der geschützten KI-Dateien |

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
