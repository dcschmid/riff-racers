# Sprint 5 — Reifen: Typen-/Wear-Matrix und Anschlussfelder (`03-tire-and-pitstop-strategy.md`)

Stand: 2026-12-02, Start-Commit `d9ca3ff9`, angelegt mit S5-11 (die Datei steht im Auftrag und existierte nicht). Dieses Dokument beschreibt **nur das Reifenmodell**; die Boxengasse, die Strategie der KI und die Hilfen bleiben in `docs/pit-strategy.md` und `docs/pitstop.md` und werden in Sprint 8 überarbeitet. Werkzeuge: `tools/validation/tyre_probe.lua` (Messung TY-01..TY-06, Ausgabe `baseline/S5-11-tyre-probe.txt`), `tests/tyre_model.lua` (Gate, 1473 Assertions, Lua 5.4 und LuaJIT, in `lua_modules.py` CORE als 143. Modul). Alle Läufe ohne Zufall; die Stints mit der solo fahrenden KI des Rundenprüfstands (`tests/lap_harness.lua`, der Rest des Feldes geparkt) und ausgeschalteter KI-Stoppentscheidung (`pitstop.json` `pitstop.ai_strategy_enabled`), damit niemand anhält. **Es wurde kein Spielcode und kein Reifenparameter geändert.**

## 1. Welche Reifen es gibt

Genau **drei** Mischungen, ein Modell: `game/core/pit/tyres.lua` (`COMPOUNDS` = `dry`, `wet`, `snow`), Daten `game/content/foundation/pitstop.json` `tyres`. Weitere Reifentypen (Intermediate, Hart/Weich, Reifentemperatur, Reifendruck) **gibt es nicht** und werden nicht behauptet; der Test `tests/tyre_model.lua` bricht, wenn die Daten eine vierte Mischung benennen. Die sichtbare Seite (Räder, Farbe, Qualm) liegt in `game/core/racers/tyres.lua` und ist rein kosmetisch.

| Id | Name im Spiel | Idealstraße (Nässe / Schnee) | passt am besten auf |
|---|---|---|---|
| `dry` | SPEED | 0,15 / 0,05 | trockene Straße |
| `wet` | RAIN | 0,70 / 0,15 | nasse Straße |
| `snow` | FROST | 0,35 / 0,55 | verschneite Straße |

Die Passung wird aus dem **Straßenzustand** gebildet (nicht aus dem Himmel): ideal ohne Verlust; mit `fit_slack` 0,15 und `fit_loss` 0,22 verliert eine unpassende Mischung höchstens 22 % Haftung, stetig (`tyres.fit`). Ein neuer passender Satz verliert nichts von der Straße.

## 2. Verschleißquellen (Rate je Sekunde und je Runde zu 86 s, Startkart, `TY-01`)

`wear = base_wear × (Tempo / 25 m/s) × (1 + Lenken × Tempo-Anteil + Drift + Bremse) × (Straße) × (falsche Mischung) × (1 + 1,2 × Schaden)`, nur am Boden und über 1 m/s, je Sekunde Rennzeit (unabhängig von der Bildrate); die Daten: `base_wear` 0,0008, Lenken 1,0, Drift 2,0, Bremse 0,6, nasse Straße 1,35, Schnee 1,6, falsche Mischung 1,6.

| Fahrt | Verschleiß je s | je Runde (86 s) |
|---|---|---|
| Gerade 20 m/s (Bezug) | 0,00064 | 0,055 |
| Gerade 25 m/s | 0,00080 | 0,069 |
| Kurve 20 m/s, Stick 0,6 | 0,00095 | 0,082 |
| Bremsen 20 m/s | 0,00095 | 0,082 |
| Drift 20 m/s, Stick 0,7 | 0,00228 | 0,196 |
| nasse Straße, SPEED-Satz | 0,00108 | 0,093 |
| nasse Straße, RAIN-Satz | 0,00082 | 0,071 |
| Schnee, SPEED-Satz | 0,00121 | 0,104 |
| Schnee, FROST-Satz | 0,00103 | 0,089 |
| Luft oder unter 1 m/s | 0 | 0 |
| vollständig beschädigter Satz, Gerade 20 m/s | – | 0,121 (2,2-fach) |

Reihenfolge Drift > Bremse ≥ Kurve > Gerade; eine nasse oder verschneite Straße und die falsche Mischung kosten mehr (alles im Test festgenagelt).

## 3. Verlustkurve und was ein Satz dem Kart gibt

Haftungsverlust (`tyres.lose`): **null von 1,0 bis 0,70**, danach stückweise linear durch 0,10 / 0,22 / 0,34 / 0,46 bei Zustand 0,50 / 0,30 / 0,15 / 0,00; größte Steigung 0,08 je 0,1 Zustand; größter Schritt je 0,005 Zustand 0,004 (Haftung), 0,0034 (Pace): **kein Sprung**, Vorzeichenfehler 0 (ein verschlissener Satz gibt nie mehr Haftung, Tempo oder Traktion als ein neuer). Die Haftung allein ändert eine Runde kaum; deshalb wandelt `tyres.pace` den Verlust zusätzlich in Höchsttempo (`pace_speed` 0,55), Traktion (`pace_traction` 0,85) und Bremskraft (`pace_brake` 0,5, S5-05) um, **gedeckelt bei `pace_loss_cap` 0,34** = dem Verlust bei Zustand 0,15. Der Deckel macht ein **Plateau**: unter 0,15 ändert sich die Pace nicht mehr (ein abgefahrener Satz ist so langsam wie einer bei 0,15), die Haftung (Schräglauf) sinkt weiter. Der neue Satz bremst 6 % stärker (`fresh_brake`), der Bonus ist bei 0,70 weg.

Gemessen, Startkart, Straße und passender Satz (`TY-05`, Bremsweg aus 25 m/s, Kreis bei Vollausschlag und 24 m/s, Spitzenwinkel eines Drifts bei 20 m/s und Stick 0,7), und die Rundenzeit (`TY-03`, Zustand festgehalten, Iron Chorus, frische Runde 73,53 s):

| Zustand | Bremsweg trocken | Kreis trocken (Radius / Tempo) | Drift trocken | Rundenzeit +s | Bremsweg nass 0,85 (RAIN) | Drift nass |
|---|---|---|---|---|---|---|
| 1,00 | 11,1 m | 17,1 m / 23,8 | 12,5° | 0 | 12,4 m | 15,4° |
| 0,70 | 11,8 m | 17,1 m / 23,8 | 12,5° | 0,0 | 13,1 m | 15,4° |
| 0,50 | 12,4 m | 16,5 m / 23,3 | 14,1° | +3,05 | 13,6 m | 17,4° |
| 0,30 | 13,0 m | 15,2 m / 21,8 | 16,6° | +6,67 | 14,1 m | 20,3° |
| 0,15 | 13,5 m | 13,7 m / 20,1 | 19,9° | +12,70 | 14,6 m | 24,8° |
| 0,00 | 13,5 m | 13,6 m / 20,1 | 24,4° | +12,82 | 14,6 m | 30,6° |

Razorline Riot (frische Runde 78,85 s): +1,47 / +2,73 / +3,63 / +7,13 / +13,03 / +13,35 s bei 0,60 / 0,50 / 0,45 / 0,30 / 0,15 / 0,00. Der **Kreis wird mit dem Verschleiß enger, nicht weiter**, weil der Satz vor allem das **Tempo** nimmt (20,1 statt 23,8 m/s); die Querbeschleunigungsgrenze der Straße hängt nicht vom Satz ab (siehe `02-driving-feel.md` §12.3). Wirkung des Satzes also: Tempo, Traktion, Bremsweg und **Schräglauf**, nicht der Kurvenradius.

Der **falsche** Satz: ein RAIN-Satz auf trockener Straße kostet 3,43 s je Runde (frisch), ein FROST-Satz 2,73 s, ein halber RAIN-Satz 6,30 s (Iron Chorus); ein SPEED-Satz auf nasser Straße bremst 0,6 m länger und driftet mit 17,7° statt 15,4°.

## 4. Verschleiß je Stint und Rennlänge

Die KI solo, niemand stoppt, Zustand am Ende jeder Runde (`TY-02`):

| Strecke und Wetter | Satz | Runde 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Iron Chorus trocken | SPEED | 0,852 | 0,720 | 0,572 | 0,425 | 0,279 | 0,134 | 0,000 |
| Razorline Riot trocken | SPEED | 0,885 | 0,771 | 0,656 | 0,542 | 0,428 | 0,315 | 0,202 (Runde 8: 0,088) |
| Machine Reign `wet_day` | SPEED | 0,795 | 0,486 | 0,129 | 0,000 | – | | |
| Machine Reign `wet_day` | RAIN | 0,811 | 0,594 | 0,319 | 0,075 | 0,000 | | |
| Frostfire Run `heavy_snow` | SPEED | 0,888 | 0,752 | 0,440 | 0,182 | 0,000 | | |
| Frostfire Run `heavy_snow` | FROST | 0,862 | 0,713 | 0,494 | 0,309 | 0,103 | | |

Der Verschleiß je Runde liegt trocken bei 0,115 bis 0,148; nass und auf Schnee liegt er in den späteren Runden bei 0,18 bis 0,36, in den ersten Runden auf Schnee noch bei 0,11 bis 0,15 (die Straße ist noch kaum verschneit): bis zu **2,5-fach** (nasse Straße, falsche Mischung, Rutschen, wachsender Schaden). Der passende Satz verschleißt langsamer und bleibt schneller (Machine Reign nass: RAIN gegen SPEED 1,6 / 6,1 / 7,7 / 4,8 s je Runde in den Runden 1 bis 4; Frostfire Schnee: FROST gegen SPEED 11,6 / 9,6 s in den Runden 3 und 4, in den Runden 1 und 2 noch kein Unterschied, solange die Straße kaum Schnee hat).

**Rennen zu 3 / 5 / 7 / 9 / 11 Runden ohne Stopp** (Iron Chorus trocken; Zusatzzeit gegen die frische Runde, Runden 2 bis N, aus den gemessenen Rundenzeiten; Zustand am Ende): 3 Runden 0,572 und +2,8 s; 5 Runden 0,279 und +15,9 s; 7 Runden 0,000 und +44,8 s; 9 Runden +74,0 s; 11 Runden +107,2 s. Razorline Riot trocken: 3 Runden 0,656, +0,2 s; 5 Runden 0,428, +4,7 s; 7 Runden 0,202, +18,8 s; 9 Runden 0,000, +44,4 s; 11 Runden +71,9 s. Der Verlust einer Boxengasse (24 s Iron Chorus, 29 s Razorline Riot, `pitstop.json`) lohnt damit auf Iron Chorus ab **7**, auf Razorline Riot ab **9** Runden (trocken); bei 3 und 5 Runden trocken kostet ein Satz weniger als ein Stopp. In nassen und verschneiten Rennen ist der Satz in 4 bis 5 Runden auf null (siehe Tabelle).

## 5. Vergleich mit S5-04 und mit dem Stand vor Sprint 5

Gleiche Messung auf dem Stand vor S5-05 (`12ac83b6`, `baseline/S5-11-tyre-probe-12ac83b6-ironchorus.txt`): Zustand nach den Runden 0,852 / 0,719 / 0,571 / 0,423 / 0,277 / 0,131 (heute 0,852 / 0,720 / 0,572 / 0,425 / 0,279 / 0,134), Rundenzeit +1,03 / +2,88 / +3,47 / +6,35 / +11,80 / +12,27 s bei 0,60 / 0,50 / 0,45 / 0,30 / 0,15 / 0,00 (heute +1,15 / +3,05 / +3,40 / +6,67 / +12,70 / +12,82): **Sprint 5 hat den Verschleiß nicht verändert** (Abweichung höchstens 0,9 s an den Rändern; die zusätzliche Bremswirkung `pace_brake` aus S5-05 ist der kleine Rest). Die Stoppentscheidungen der KI in S5-04 (Boxenbesuche 5 / 11 / 12 / 4 in den Strategie-Rennen) hängen an derselben Kurve und sind durch die Vielseed-Prüfung der Pakete O-26 und O-20 gedeckt.

Abweichung von der Dokumentation `docs/pit-strategy.md`: dort stehen 0,079 Verschleiß je Runde (Iron Chorus) und 0,25 / 1,4 / 3,9 / 9,0 s bei 0,60 / 0,45 / 0,30 / 0,15; die heutige Messung ist **1,9-fach beim Verschleiß je Runde** (0,148 gegen 0,079) und **1,3- bis 5-fach in der Pace** (3,5 / 6,7 / 12,7 s gegen 1,4 / 3,9 / 9,0). Das Modell der KI (`lap_time × 0,92 × L²`, `core/pit/strategy.lua`) rechnet noch mit der älteren Kurve: bei Zustand 0,30 sagt es 3,8 s, gemessen sind 6,7 s; bei 0,15 sagt es 9,1 s, gemessen 12,7 s. Beides gilt auch auf `12ac83b6`: die Abweichung ist **vor Sprint 5 entstanden** (die frische Runde ist inzwischen 73,5 statt 86,4 s lang, die KI driftet und bremst anders). Nicht geändert (Schutzbereich KI und Sprint 8); als O-45 festgehalten.

## 6. Prüfungen gegen die Abnahmekriterien

* **Unterschiede messbar und erklärbar:** erfüllt (Abschnitte 2 bis 4; jede Wirkung hat ihren Datenwert).
* **Keine sprunghaft unsichtbaren Gripstrafen:** erfüllt. Die Kurve hat keinen Sprung (0,004 je 0,005), kein falsches Vorzeichen, ihre Knicke liegen auf den Datenpunkten; die zwei Stellen, an denen sich das Gefühl ändert, sind dokumentiert: bei 0,70 beginnt der Verlust (der Bremsbonus endet dort), bei 0,15 endet die Pace-Wirkung (das Plateau). Der Zustand steht in der Reifenanzeige der HUD.
* **Parameter nicht wegen eines auffälligen Laufs verändert:** erfüllt, kein Parameter wurde geändert.
* **Wechsel setzt zurück:** erfüllt (`tyres.reset`: Zustand 1, Schaden, Ursache, Reibung und Überlast weg, Satznummer plus eins, gewählte Mischung; danach verschleißt der Satz exakt wie ein neuer; Test Abschnitt 7).
* **Alle fahren dieselben Werte:** `core/pit/tyres.lua` kennt weder Mensch noch Teilnehmer noch Sitzung noch Zufall (Test Abschnitt 8); Spieler und KI gehen durch denselben Rennschritt (`02-driving-feel.md` §12.1).

## 7. Anschlussfelder für S5-12 bis S5-19 und Sprint 8

* **Daten ändern, nicht den Code:** alle Reifenzahlen stehen in `pitstop.json` `tyres` und `damage`; `tools/validation/foundation.py` prüft ihre Bereiche, `tests/tyre_model.lua` nagelt ihre Ordnung fest (Kurve steigt, Deckel gleich Verlust bei 0,15, Reihenfolge der Quellen). Ein neuer Wert, der diese Ordnung bricht, lässt den Test rot werden und muss dort bewusst angepasst werden.
* **Strategiemodell der KI (O-45):** `pace_quadratic` 0,92 und die Pace-Kurve passen nicht mehr zu den Messwerten (Abschnitt 5). Wer die Kurve anfasst (Sprint 8), muss die KI-Stoppentscheidung gleichzeitig neu eichen (Mehr-Seed-Prüfung mit `tools/validation/strategy_ab.py`, `STRATEGY_SEED` in `tests/strategy_races.lua`).
* **Keine Stopp-Pflicht:** diese Datei und der Test erzwingen weder eine Stoppanzahl noch einen Stopp; die 3- und 5-Runden-Rennen brauchen auf diesen Strecken trocken keinen.
* **Nicht vorhanden:** Reifentemperatur, Reifendruck, weitere Mischungen, eine Verschleißanzeige in Zahlen für den Spieler außer dem Zustand.

## 8. Reifenschäden (S5-12): Auslöser, Formeln, Folgen, Repros

Modul `game/core/pit/damage.lua`, Daten `pitstop.json` `damage`; Probe `tools/validation/damage_probe.lua` (DM-01..DM-06, Ausgabe `baseline/S5-12-damage-probe.txt`, der Stand vor dem Eingriff in `baseline/S5-12-damage-probe-before.txt`), Gate `tests/tyre_damage.lua` (53 Assertions). **Würfel gibt es nicht:** jede Zahl ist eine Funktion von Ereignis oder Zustand; ein Plattfuß im Sinne eines zufälligen Reifenplatzers existiert nicht und wurde nicht eingeführt.

### 8.1 Auslöser (alle sind Ereignisse des Rennbusses oder ein Zustand)

| Ursache (Name im Spiel) | Auslöser und Quelle | Schaden | Gate |
|---|---|---|---|
| WALL HIT | `significant_collision` `kind="barrier"` (`kart/body.script`, nur bei Eindringtiefe > 0) | `collision(v)`: 0 unter 11 m/s, dann 0,5 × (0,25 + 0,75 × Anteil bis 22 m/s): 0,125 bei 11, 0,227 bei 14, 0,364 bei 18, 0,500 ab 22 | Lücke 1,5 s |
| COLLISION | `significant_collision` `kind="kart"` (`race/contact.lua`, ein Ereignis je Kart) | wie Wand, mal 0,6 (0,075 / 0,136 / 0,218 / 0,300) | Lücke 1,5 s |
| HEAVY LANDING | `land` mit `impact_speed` ≥ 17,5 m/s (`kart/controller.lua`) | 0,113 bei 17,5, 0,242 bei 20, 0,45 ab 24; die gemessenen Rampenlandungen (9,2 bis 15,9 m/s) kosten nichts | Lücke 1,5 s |
| TRACK HAZARD | `hazard_hit` (`track/gimmicks.lua`) | 0,20 | Lücke 1,5 s |
| FAILED SHORTCUT | `special_route_failed` mit Grund ≠ `recovery` (`track/routes.lua`; die Wand einer Abkürzung ab 6 bis 7 m/s) | 0,10 | Lücke 1,5 s |
| ROUGH GROUND | Zustand: abseits der Strecke, ≥ 14 m/s, am Boden, länger als 0,8 s, keine freigegebene Abkürzung | 0,03 je Sekunde, insgesamt höchstens 0,12 je Satz | keine Lücke, langsam; Meldung nur beim Überschreiten von DAMAGED/SERIOUS |
| WORN OUT | Zustand: Satz unter 0,12 Zustand, ≥ 8 m/s | 0,012 je Sekunde × Tempoanteil, insgesamt höchstens 0,30 je Satz | wie oben |

Nichts davon gilt für einen Fahrer in der Box (`pit_halt`), nach der Zielflagge oder außerhalb der Phase `racing`. Schaden, Meldung und Folgen sind für den Spieler und jede KI dieselben (der Fahrer ist nur eine Nummer). Wer sie hört: HUD (ein Callout beim Überschreiten von DAMAGED 0,18 und SERIOUS 0,40, Ursache als Titel), Assistent/Reifenzeile, KI-Strategie (Stopp ab 0,30, Grund `DAMAGE`), Rewind (Highlight `damage_loss` nur bei SERIOUS), Telemetrie.

### 8.2 Folgen für das Fahren (`TY` DM-04, Startkart, trockene Strecke; unbeschädigt = 1,000)

| Schaden | Stufe | Haftung | Rutsch | Lenkung | Höchsttempo | Traktion | Bremsweg 25 m/s | Drift 20 m/s | Gierrate Vollausschlag | Verschleiß je Runde |
|---|---|---|---|---|---|---|---|---|---|---|
| 0,00 | – | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 11,1 m | 12,5° | 1,502 rad/s | 0,055 |
| 0,18 | DAMAGED | 0,960 | 0,971 | 0,982 | 0,978 | 0,966 | 11,4 m | 13,2° | 1,475 | 0,067 |
| 0,30 | DAMAGED (KI-Stopp) | 0,934 | 0,952 | 0,970 | 0,964 | 0,944 | 11,5 m | 13,8° | 1,457 | 0,075 |
| 0,40 | SERIOUS | 0,912 | 0,936 | 0,960 | 0,952 | 0,925 | 11,7 m | 14,3° | 1,442 | 0,082 |
| 0,60 | SERIOUS | 0,868 | 0,904 | 0,940 | 0,927 | 0,888 | 11,9 m | 15,3° | 1,412 | 0,095 |
| 1,00 | SERIOUS | 0,780 | 0,840 | 0,900 | 0,879 | 0,813 | 12,4 m | 17,7° | 1,353 | 0,121 |

Die Kurven sind glatt und gedeckelt (höchstens 22 % Haftung, 16 % Rutsch, 10 % Lenkung); der Satz bleibt auch bei Schaden 1,0 steuerbar. Eine Reifenwarnung gibt es in zwei Stufen (DAMAGED, SERIOUS) mit der Ursache im Titel, sonst nichts. Die Reparatur ist **nur** der Wechsel des Satzes in der Box (`tyres.reset`): Schaden, Ursache, Lückenzeit, Vorfallsmenge, Reibung und Überlast sind weg, ein Treffer 0,1 s danach zählt wieder voll (DM-05).

### 8.3 Befunde dieses Pakets und ihre Behebung

| ID | Befund (vorher gemessen) | Behoben |
|---|---|---|
| D-1 | **Schleichschaden verschluckte echte Treffer.** ROUGH GROUND und WORN OUT setzten bei jedem Schritt die Lückenzeit der Treffer: ein Wandtreffer mit 22 m/s 0,5 s nach einem Grasschnitt oder auf einem leeren Satz kostete **0,000 statt 0,500** (DM-03 A und C); die Ursache wurde vom nächsten Schleichschritt überschrieben | Ja: nur ein einzelnes Ereignis setzt Lücke und Ursache; ein Schleichschaden benennt nur, solange noch kein Treffer da ist (`damage.lua` `hurt`) |
| D-2 | **Eine Wand auf einer Abkürzung kostete 0,1 statt der Wand.** Die Wand ruft zuerst `wall_contact` (`special_route_failed`, ab 6 m/s, 0,1), erst dann `significant_collision` (ab 11 m/s): die Lücke verschluckte die Wand (0,100 statt 0,227 bei 14 m/s und 0,100 statt 0,500 bei 22 m/s; umgekehrte Reihenfolge 0,227 / 0,500). Ein Kart-Kontakt gefolgt von einer Wand im selben Tick: 0,136 statt 0,500 | Ja: ein Vorfall, ein Schaden: innerhalb der Lücke legt eine gravierendere Ursache (FAILED SHORTCUT < Kart/Landung/Hindernis < WALL HIT) die Differenz bis zu ihrem eigenen Betrag nach und übernimmt den Namen; eine mildere oder gleiche kostet nichts. Beide Reihenfolgen: dasselbe Ergebnis (0,227 / 0,500); höchstens zwei Ereignisse, nie eine Summe |

Engine-Beleg: in 263 Wandtrials der echten Engine (`collision-probe`) kommt `wall_contact` immer vor `significant_collision`; ein Treffer mit 17,2 m/s kostet 0,335 (WALL HIT), wie in der Formel (`baseline/S5-12-engine-wall-order.txt`).

Weiter gilt (bereits korrekt, durch DM-02/03/06 und `tests/tyre_damage.lua` belegt): die Referenzrunde (Iron Chorus und Razorline Riot, 3 Runden solo, trocken) hat 0 Ereignisse und 0 Schaden; in je einem Feldrennen mit 12 Fahrern (Headliner, Seed 731, 3 Runden) hat jeder Schaden ein Ursprungsereignis im selben Tick (Iron Chorus 4 Treffer, Razorline Riot 4 Treffer und 4 Hindernisse, **0 Waisen**, 0 Wiederholungen in der Lücke); 60 Ticks derselben Berührung sind ein Ereignis; ein Kontakt zweier Karts schadet jedem einmal (2 Ereignisse, je 0,259 bei 20 m/s); ein Landen nach einem Wandtreffer innerhalb 1,5 s zählt zum selben Vorfall (0 Zusatz, gewollt).

### 8.4 Repros

```text
python3 tools/validation/run_lua.py tools/validation/damage_probe.lua          # DM-01..DM-06, voller Lauf (4 min, Feldrennen); "quick" lässt DM-02 aus (30 s)
python3 tools/validation/run_lua.py tests/tyre_damage.lua                      # das Gate (53 Assertions)
```

Test-IDs und Befunde in `07-telemetry.md` §22, offene Punkte in `11-open-issues.md` 4k.

## 9. Wetter und abtrocknende Ideallinie (S5-13): Wetter-/Reifenmatrix, Datenfluss, Befunde

Quellen: `game/core/weather/*` (Wetter 3.0, `docs/weather-3.0.md`), Daten `foundation/weather.json` und `pitstop.json` `surface`, Probe `tools/validation/wet_line_probe.lua` (WL-01..WL-06, Ausgabe `baseline/S5-13-wet-line-probe.txt`, der Stand vor dem Eingriff in `...-before.txt`), Gate `tests/wet_line.lua` (354 Assertions). Alle Läufe ohne Zufall während des Rennens: jede Auslosung geschah beim Erzeugen der Zeitleiste aus der Wettersaat; die Messung treibt den echten Manager, die echte lokale Oberfläche (`lines.lua`) und die echte Grip-Tabelle (`gameplay.lua`) einer echten Sitzung mit 60 Hz und einem Pulk aus 12 Karts auf der Ideallinie (1,5 s Abstand). Reifen: neue Sätze.

### 9.1 Zustände und Übergänge (bereits vorhanden, inventarisiert)

* **12 Zustände** auf zwei Leitern: Regen (`clear` > `partly_cloudy` > `cloudy` > `drizzle` 0,12 > `light_rain` 0,30 > `rain` 0,65 > `heavy_rain` 1,00 Niederschlag; Wassergrenze 0,28 / 0,55 / 0,85 / 1,00) und Schnee (`clear_cold` > ... > `heavy_snow`). Cathedral of Ash endet bei `rain`, Frostfire Run ist die einzige Schneestrecke.
* **14 Szenarien** (3 trocken, 6 Regen, 5 Schnee) mit Gewichten je Strecke (`weather.json` `profiles`): Regen heißt `light_shower`, `unstable`, `rain_front`, `clearing_rain`, `wet_day`, `storm`.
* **Datenfluss:** Strecke und Wettersaat > `timeline.generate` (Keyframes über den Rennfortschritt des Führenden, jeder Keyframe ein Schritt auf der Leiter) > `manager.step` (60 Hz, nur während `racing` und ohne Pause) > `ladder` (stetig, 0,115 Sprossen/s) > globale Straße `surface.lua` (`w.road_wetness`) und lokale Bänder `lines.lua` (je 45-m-Abschnitt zwei Bänder: Ideallinie und Seite; Linie sammelt 0,8 des Wassers, trocknet mit dem Verkehr schneller, Seite trocknet mit 0,8) > `gameplay.update` (Grip-Tabelle) > `kart.grip_scale` und die übrigen Faktoren, für den Spieler und jede KI gleich.
* **Ereignisse:** `weather_change {from,to}` (`runtime.lua`, ein Nutzer: das Banner für den Menschen, `devtools_events`), Zusagen `TRACK GETTING WET` und Co. aus `manager.surface_announcement` (je einmal).

### 9.2 Gemessen: Regenbeginn, Abtrocknen, Stetigkeit (WL-02, Seeds 5 und 11, 5 Runden, Pulk auf der Linie, 900 s Nachlauf)

| Strecke, Szenario, Saat | Regen (s) | Spitze Niederschlag | Linie unter 0,25 / 0,12 nach Regenende | Seite unter 0,25 / 0,12 | globale Straße unter 0,12 |
|---|---|---|---|---|---|
| Machine Reign `rain_front` 5 | 111 bis 306 | 0,72 | 48 s / 68 s | 195 s / 263 s | 207 s |
| Machine Reign `rain_front` 11 | 179 bis 452 | 1,00 | 64 s / 92 s | 289 s / 378 s | 294 s |
| Machine Reign `clearing_rain` 5 | 0 bis 248 | 0,65 | 0 s / 30 s | 144 s / 212 s | 156 s |
| Machine Reign `clearing_rain` 11 | 0 bis 168 | 0,66 | 18 s / 47 s | 154 s / 206 s | 163 s |
| Iron Chorus `light_shower` 5 | 96 bis 204 | 0,72 | 53 s / 73 s | 201 s / 269 s | 213 s |
| Iron Chorus `light_shower` 11 | 174 bis 248 | 0,12 | 0 s / 17 s | 11 s / 68 s | 56 s |

Die Ideallinie trocknet 2,5- bis 5-fach früher als die Seite (Verkehr, 0,8 Wassergewinn), und die Seite trocknet wie die globale Straße. Stetigkeit über alle 138 Rennen des Sweeps (WL-03): größter Gripschritt je Tick 0,0012 (Linie) und 0,0015 (Seite), je Sekunde 0,0057 und 0,0068; globale Nässe je Tick 0,0006; **kein Band wird je nasser, solange es nicht regnet** (0 Ticks).

### 9.3 Übergänge: kein spätes, kein doppeltes Ereignis (WL-03, 138 Rennen: 4 Regenstrecken × ihre Regenszenarien × 6 Wettersaaten, 5 Runden)

* Jeder Keyframe bewegt die Leiter um eine Sprosse: es gibt **genau (Keyframes - 1) Ereignisse** je Rennen, in allen 138 Rennen (0 doppelte, 0 überholte); 792 Ereignisse in der Summe, höchstens 16 in einem Rennen (`unstable` auf Iron Chorus, gewollt: wiederholte Schauer).
* Der Zustand eines Keyframes zeigt sich **höchstens 5 s** nach dem Keyframe (Cathedral of Ash `clearing_rain` Saat 2); der kürzeste Abstand zweier Ereignisse ist 13 s.
* `A>B` und kurz danach `B>A` (zum Beispiel `drizzle>cloudy` und nach 55 s `cloudy>drizzle` in `unstable`) sind die geplanten Keyframes der Zeitleiste, kein doppeltes Ereignis.
* Dieselben Optionen ergeben dasselbe Wetter (ein Neustart): 297 Messpunkte von Machine Reign `rain_front` Saat 5 sind gleich, ebenso die Keyframes; eine andere Saat ergibt ein anderes Wetter. Die Boxengasse berührt das Wetter nicht (`pit/*.lua` setzt `session.weather` nicht und steppt es nicht). Das Feldrennen (WL-05, Razorline Riot `rain_front`, Wettersaat 99, `legendary_set`, 11 Runden, 12 KI, Rennsaat 731, 17 Reifenwechsel) ließ `session.weather` und `session.surface` dieselben Objekte, den Fortschritt nie rückwärts und die Teilnehmerarten unverändert; 9 Wetterereignisse zwischen 290 und 859 s.
* **Das Wetter berührt die Eingabe nicht:** kein Modul von `core/weather` (ohne Kommentare) kennt `input`, `device`, `gamepad`, `keyboard`, `participant`, `player_slot` oder `controller`; 400 s Wetter mit 8 Zustandswechseln ändern die Teilnehmerarten (1 Mensch, 11 KI) nicht. Das Spiel reagiert nur mit einem Banner für die Menschen (`on_change` in `runtime.lua`); das Busereignis `weather_change` hat `app/devtools_events.lua` als einzigen Hörer.

### 9.4 Dasselbe Kart auf und neben der Linie, und welcher Reifen wo passt (WL-04, Machine Reign `clearing_rain` Saat 5, Regenende bei 248 s)

| nach Regenende | globale Straße | Nässe Linie / Seite | Grip Linie / Seite | SPEED-Satz Linie / Seite | RAIN-Satz Linie / Seite |
|---|---|---|---|---|---|
| +0 s | 0,46 | 0,25 / 0,53 | 0,975 / 0,937 | 1,000 / 0,964 | 0,920 / 0,981 |
| +30 s | 0,39 | 0,11 / 0,47 | 0,990 / 0,946 | 1,000 / 0,978 | 0,895 / 0,967 |
| +60 s | 0,33 | 0,01 / 0,41 | 0,999 / 0,953 | 1,000 / 0,990 | 0,880 / 0,955 |
| +120 s | 0,20 | 0,00 / 0,30 | 1,000 / 0,968 | 1,000 / 1,000 | 0,879 / 0,931 |
| +240 s | 0,00 | 0,00 / 0,07 | 1,000 / 0,994 | 1,000 / 1,000 | 0,879 / 0,888 |

Der **SPEED-Satz ist auf der Linie schon beim Regenende so gut wie der RAIN-Satz, neben der Linie erst nach 20 s**: auf der trocknenden Linie ist das Slick-Fenster früher offen als daneben. Über der Straßennässe (neue Sätze, kein Regen): SPEED 1,000 bis 0,3 und 0,993 / 0,970 / 0,947 / 0,923 / 0,898 bei 0,4 bis 0,8, RAIN 0,893 bei 0,1 bis 0,975 bei 0,5 und 1,000 bei 0,7 bis 0,8, FROST 0,912 überall (0,890 bei 1,0); **der RAIN-Satz schlägt den SPEED-Satz ab 0,5 Nässe**. Das ist die Strategievariable: Reifenwahl = Wettertrend (Prognose, `pit/forecast.lua`) × Ort auf der Straße; die KI nimmt dafür den **globalen** Straßenzustand und ihre fehlerbehaftete Prognose (Entscheidungen, nie Physik).

Im Feldrennen mit Stopps (WL-05) wählten die Fahrer: SPEED 3-mal vor dem Regen (Himmel `partly_cloudy`, `cloudy`, Straße 0,00), RAIN 1-mal auf Prognose bei `cloudy` (Fahrer 12, 323 s), danach RAIN 13-mal bei `drizzle` (7), `light_rain` (1) und `heavy_rain` (5); keiner wechselte nach dem Regen zurück (die letzten Wechsel liegen bei 710 und 723 s, vor dem Ende des Regens bei 772 s). Die Wahl hängt also an Himmel und Prognose, nicht an einem festen Plan.

### 9.5 Befunde und Behebung

| ID | Befund (vorher gemessen) | Behoben |
|---|---|---|
| W-1 | **Zwei Schwellen für „nass“.** Die HUD-Zeile `WET ROAD` kam ab Nässe 0,22 (`ui/hud/weather.lua`), das Wort des Bandes unter dem Kart (`lines.word`), die Reifenwahl-Anzeige (`forecast.now`) und die Ansage nach Regenende (`manager.announcement`) sagen erst ab 0,25 `DAMP`. Folge: bis zu 17 Sekunden eines Rennens (Iron Chorus `light_shower` Saat 11) las das HUD „WET ROAD“ über einer Straße, deren Bänder `DRY` hießen (3 Sekunden bei Machine Reign `rain_front`) | Ja: eine Zahl in `game/ui/hud/weather.lua` (0,22 auf 0,25), Gate `tests/wet_line.lua` Abschnitt 1; danach 0 solche Sekunden in allen Läufen |
| W-2 | Gischt (`render/weather_spray.lua`), die Trockenprüfung des Reifenqualms (`racers/tyres.dry`) und die Nässe des Straßen-Shaders (`render/weather_look.lua`) lasen die **globale** Straße, Reifenspuren (`weather_marks.lua`, `k.road_local`), Pfützen, Geräusch unter dem Kart und HUD-Worte die **lokale**: 60 s nach Regenende steht die globale Straße bei 0,33 (Gischt), die Linie bei 0,01 (Grip 0,999). Sprint 3 (AP-08) hatte beides nur im Starkregen verglichen, wo es gleich ist | Ja (auf Auftrag des Inhabers, Entscheidung beim Agenten): Gischt und Qualm-Prüfung lesen `k.road_local` (O-53). Der Straßen-Shader bleibt global: er hat einen Wert für das ganze Bild |
| W-3 | Die Reifenspuren der nassen Art begannen bei 0,22 (`weather_marks.lua`), die Worte erst bei 0,25 | Ja: beide Schwellen der Spuren auf 0,25 (O-54) |

Bereits erfüllt (belegt): Stetigkeit der Haftung, Abtrocknen mit Grund und nicht schlagartig (Seite braucht 144 bis 289 s), ein Ereignis je Keyframe, Wetter, Grip und Wort aus denselben Zahlen (mit W-1), Strategievorteile je nach Ort und Zeit (9.4), Neustart gleich, keine Eingabewirkung.

### 9.6 Schnittstellennotiz an Sprint 2 (UI) und Sprint 3 (VFX)

| Verbraucher | Quelle | Zahl | Hinweis |
|---|---|---|---|
| HUD Zeile Himmel/Straße (`ui/hud/weather.lua`, `present.lua`) | global, bei ungleichen Worten lokal | 0,25 (WET ROAD), `LINE x/SIDE y` | seit S5-13 gleiche Schwelle wie das Bandwort |
| Reifenwahl links (`forecast.now`) | global | 0,25 DAMP, 0,6 WET | gleiche Schwellen |
| Ansagen (`manager.announcement`, `surface_announcement`) | global | 0,25, 0,30 | Regenende nennt die Straße |
| Grip, Bremsen, Traktion | lokal (Band unter dem Kart) | stetig | für jeden gleich |
| Pfützenfüllung, Reifenspuren, Geräusch unter dem Kart | lokal | 0,25 für die Spur der nassen Art (vorher 0,22) | O-54 erledigt |
| Gischt, Reifenqualm und Scheibenglut (`racers/tyres.dry(session,kart)`) | lokal (`k.road_local`), ohne lokale Straße die globale | glatt | O-53 erledigt: auf der trockenen Linie keine Gischt, dafür Sperrqualm wie beim trockenen Grip |
| Nässe des Straßen-Shaders (`weather_look.lua`), Farbe der Gischtwolke (`weather_spray.lua` `cfg`) | global | glatt | ein Wert für das ganze Bild, bewusst nicht lokal |

Wer die Wetterworte, die Gischt oder die Spuren anfasst, nimmt die Zahlen der lokalen Bänder (`lines.state`, `k.road_local`), nicht eine neue Quelle; die Regel „was gezeichnet wird, ist, was greift“ steht im Kopf von `lines.lua`.

### 9.7 Repros

```text
python3 tools/validation/run_lua.py tools/validation/wet_line_probe.lua            # WL-01..WL-06 (voller Lauf rund 10 min, mit dem 11-Runden-Feldrennen), "quick" 10 s
python3 tools/validation/run_lua.py tools/validation/wet_line_probe.lua detail iron_chorus unstable 6   # Ereignisse, Keyframe-Verspätung und Anzeige-Abweichungen eines Rennens
python3 tools/validation/run_lua.py tests/wet_line.lua                              # das Gate (354 Assertions, 6 s)
```

## 10. Rennlängen und Boxenregeln (S5-14): Profilmatrix, Stopps je Länge, Sonderfälle

Quellen: `game/content/foundation/difficulties.json` (Profile), `game/core/pit/strategy.lua` (Entscheidung der KI), `game/core/ai/pit.lua`, `game/core/pit/manager.lua` (Boxengasse), `game/core/race/manager.lua` (Rennende und Zeiten). Probe `tools/validation/race_length_probe.lua` (Modi `matrix`, `code`, `race`, `special`; alle Szenen parallel mit `tools/validation/race_length_probe.sh`; Rohdaten `baseline/S5-14-race-length-probe.txt`), Gate `tests/race_length.lua` (330 Assertions, 10 s, 145. Modul). **Es wurde kein Spielcode geändert**: alle Anforderungen waren bereits erfüllt.

### 10.1 Profilmatrix (aus dem Projektzustand, nicht aus der Beschreibung)

| Profil | Runden | Fahrer | Quelle und Weg | Ohne Stopp (Iron Chorus trocken, §4) |
|---|---|---|---|---|
| Warm-Up | 3 | 12 | `difficulties.json` > `difficulties.lua` > `difficulty.track` > `session.track.laps` = `session.race.track.laps` | Satz 0,572, +2,8 s |
| Opening Act | 5 | 12 | dasselbe | 0,279, +15,9 s |
| Headliner | 7 | 12 | dasselbe | 0,000, +44,8 s |
| Encore | 9 | 12 | dasselbe | +74,0 s |
| Legendary Set | 11 | 12 | dasselbe | +107,2 s |

Geprüft an **25 echten Sitzungen** (5 Strecken × 5 Profile, `runtime.new`): Rundenzahl und Profil stimmen in allen, überall 12 Fahrer, ein Rennen verändert die gemeinsamen Streckendaten nicht (0 Abweichungen); das Wetter und die Telemetrie lesen dieselbe Zahl (`runtime.lua`: `options.weather.laps or track.laps`). Fünf Profile, nicht mehr und nicht weniger (`#difficulty.data == 5`). Zusätzlich prüft `tools/validation/track_select_probe.py` (`BRIEF_LAPS`) dieselben Werte in der Auswahlmaske.

### 10.2 Es gibt keine Stoppflicht (Beleg aus Daten und Code)

* Kein Wort `mandatory`, `compulsory`, `must_stop`, `required_stop`, `min_stops`, `forced_stop`, `obligat` in `pitstop.json`, `difficulties.json`, `pit/{manager,strategy,advisor,choice,tyres,damage}.lua`, `ai/pit.lua`, `race/{manager,difficulty}.lua` (ohne Kommentare); Gate Abschnitt 2.
* Der Rennmanager (`race/manager.lua`) zählt nur Tore und Runden: er kennt weder Reifen noch Stopps noch das Stoppprotokoll; ein Ergebnis hängt nie an einem Stopp (Gate).
* Der Mensch stoppt nur mit der Taste; eine zweite Taste nimmt die Anfrage zurück (`manager.request`, Gate Abschnitt 5). Kein Modul drückt sie für ihn; die Reifenwahl und der Rat sind Angebote (`pit/choice.lua`, `pit/advisor.lua`).
* **Die KI stoppt nach Bedarf** (`pit/strategy.lua` `evaluate`): Kosten des Bleibens gegen Kosten des Stopps über die Restrunden (Verschleiß, Schaden, Mischung zur Straße, Gasse, Verkehr), dazu Unterschneiden/Decken/Überholen und Temperament. Zwei harte Sperren: **`left < 1.25`** (die Schlussrunde und der Rest davor gehört der Strecke, auch ein ruinierter Satz stoppt dort nicht) und **`laps <= 3`** (Warm-Up fragt nichts, außer bei Schaden mit mindestens 1,5 Runden Rest). Gemessen ist die Warm-Up-Sperre ein zweiter Riegel: auch ohne sie stoppt dort kein unbeschädigter Satz, weil 24 s Gasse über höchstens drei Runden nie zahlen.
* **Der alte feste Stintplan** `game/core/ai/pit.lua` `think` (geplante Stintlänge `laps × (late_stop_bias ± window_variance)`, würde auch mit gutem Satz stoppen, wenn die Runde erreicht ist) ist nur der Rückfall für Sitzungen ohne Stoppprotokoll, also die numerischen Eichkonfigurationen und Vertragstests. **In keinem der 23 Feldrennen (18 mit, 5 ohne Strategie der KI) und im Gate wurde er je aufgerufen** (`baseline_think_calls=0`; `session.pit_log` legt `runtime.lua:88` beim Start an).
* Toter Wert: `pitstop.json` `strategy.two_stop_laps` (16) wird nirgends gelesen, nur vom Validator (`tools/validation/foundation.py`) auf den Bereich 6..20 geprüft; ein Zwei-Stopp-Zwang folgt daraus nicht (O-57).

### 10.3 Die KI an festgehaltenen Zuständen (Gate Abschnitt 3; Iron Chorus, zwölf Fahrer, trocken, ein Satz mit Zustand `c` nach `n` Runden, Schaden 0; wie viele von zwölf würden um die Gasse bitten)

| Profil | frischer Satz (jederzeit) | c 0,6 nach 1 / 2 Runden | c 0,3 nach 1 Runde | c 0,1 nach 1 Runde | Schlussrunde (jeder Zustand) |
|---|---|---|---|---|---|
| Warm-Up (3) | 0 | 0 / 0 | 0 | 0 | 0 |
| Opening Act (5) | 0 | 0 / 0 | 1 | 7 | 0 |
| Headliner (7) | 0 | 0 / 0 | 11 | 12 | 0 |
| Encore (9) | 0 | 4 / 5 | 12 | 12 | 0 |
| Legendary Set (11) | 0 | 1 / 10 | 12 | 12 | 0 |

Ein frischer Satz bittet nie um die Gasse, in keinem Profil, zu keinem Zeitpunkt (kein Pflichttrigger); je länger das Rennen, desto früher und desto mehr fragen ein verschlissener Satz (die Spalten c 0,3 und c 0,1 steigen von Warm-Up bis Legendary Set nie, ab Encore fragen bei c 0,3 fast alle; das Gate prüft diese Ordnung). Ein ruinierter Satz (Schaden 1,0) fragt ab fünf Runden nach einer Runde (≥ 10 von 12, Grund `DAMAGE`), nicht in der Schlussrunde.

### 10.4 Ganze Feldrennen (echtes Profil, zwölf Fahrer, ohne Telemetrie, Rennsaat und Wettersaat je Zeile; `STRATEGY` = Strategie der KI an)

| Profil | Strecke, Wetter, Rennsaat | Stopps (Fahrer mit 0 / 1 / 2+) | Runden der Stopps und Gründe | Satz am Ende (schlechtester / Median) |
|---|---|---|---|---|
| Warm-Up 3 | Iron Chorus `stable_clear` 731 | 0 (12/0/0) | | 0,68 / 0,72 |
| Warm-Up 3 | Razorline Riot `unstable` 732 (Regen, 8 Wetterwechsel) | 0 (12/0/0) | | 0,62 / 0,71 |
| Warm-Up 3 | Machine Reign Standard 733 | 0 (12/0/0) | | 0,49 / 0,57 |
| Opening Act 5 | Iron Chorus `stable_clear` 731 | 0 | | 0,41 / 0,48 |
| Opening Act 5 | Razorline Riot `stable_clear` 732 | 0 | | 0,42 / 0,53 |
| Opening Act 5 | Cathedral of Ash Standard 733 | 0 | | 0,12 / 0,34 |
| Opening Act 5 | Machine Reign `wet_day` 734 | 2 (10/2/0) | Runde 2, 2; `DAMAGE` 2 (21 Schadensereignisse im Feld) | 0,00 / 0,00 |
| Opening Act 5 | Iron Chorus `stable_clear` 741 (Zusatzsaat) | 0 | | 0,38 / 0,49 |
| Headliner 7 | Iron Chorus `stable_clear` 731 | 0 | | 0,15 / 0,26 |
| Headliner 7 | Razorline Riot `stable_clear` 733 | 0 | | 0,09 / 0,31 |
| Headliner 7 | Cathedral of Ash Standard 732 | 2 (10/2/0) | Runde 1, 2; `DAMAGE` 2 | 0,00 / 0,01 |
| Encore 9 | Iron Chorus `stable_clear` 731 | 2 (10/2/0) | Runde 3, 5; `TYRES` 1, `COVER` 1; Satz beim Stopp 0,39 und 0,68 | 0,00 / 0,07 |
| Encore 9 | Iron Chorus `stable_clear` 741 | 0 | | 0,00 / 0,07 |
| Encore 9 | Iron Chorus `stable_clear` 742 | 2 (10/2/0) | Runde 5, 6; `COVER` 1, `DAMAGE` 1 | 0,00 / 0,05 |
| Encore 9 | Machine Reign Standard 732 | 11 (1/11/0) | alle 11 in den Runden 3 bis 5; `UNDERCUT` 7, `DAMAGE` 4; Satz beim Stopp 0,00 bis 0,48, Median 0,21 | 0,00 / 0,00 |
| Legendary Set 11 | Iron Chorus `stable_clear` 731 | 9 (3/9/0) | Runden 5 und 6; `TYRES` 4, `UNDERCUT` 4, `COVER` 1; Satz beim Stopp 0,34 bis 0,54 | 0,00 / 0,36 |
| Legendary Set 11 | Iron Chorus `stable_clear` 741 | 11 (2/9/1) | Runden 4 bis 8; `TYRES` 5, `UNDERCUT` 3, `COVER` 2, `DAMAGE` 1 | 0,00 / 0,32 |
| Legendary Set 11 | Razorline Riot `rain_front` 732 (Wettersaat 99) | 14 (1/8/3) | Runden 4 bis 8; `WEATHER` 5, `UNDERCUT` 5, `DAMAGE` 4 | 0,00 / 0,00 |

In **allen 23 Rennen** (18 oben, 5 Gegenversuche ohne Strategie): das Rennen endet (`finished`), jeder Fahrer zählt genau die Runden des Profils, die Summe der Rundenzeiten ist die Zielzeit (größter Fehler 0,000000 s), die Reihenfolge folgt den Zielzeiten, die Phase endet im Tick des letzten Fahrers; keine unbediente Anfrage (`unserved` 0).

**Befunde zu den Längen**

* **3 / 5 / 7 Runden**: Stopps entstehen nur aus Bedarf: in den 3 Rennen zu 3 Runden und in 6 von 8 Rennen zu 5 und 7 Runden stoppt niemand; die zwei Rennen mit Stopps haben je zwei Stopps und als Grund `DAMAGE` (Opening Act Machine Reign `wet_day`, Headliner Cathedral of Ash). Das gilt auch, wenn der schlechteste Satz am Ende bei 0,09 bis 0,15 liegt (Opening Act Cathedral 0,12, Headliner Razorline 0,09): der Satz trägt, ein Stopp zahlt sich nicht aus (§4: +15,9 s / +44,8 s ohne Stopp gegen 24 bis 30 s Gasse).
* **9 / 11 Runden**: der Verschleiß zählt: bei 9 Runden stoppen auf Iron Chorus 0 bis 2 Fahrer (der Rest fährt mit dem Satz bis 0,00 durch), bei 11 Runden 9 bis 11 von 12 Fahrern (Iron Chorus; mit Regen 14 Besuche) in einem Fenster um Runde 5 und 6, einzelne bis Runde 8; bei Machine Reign mit Schnellverschleiß stoppen schon bei 9 Runden 11 von 12 (Runde 3 bis 5, davon 7 `UNDERCUT`). **Es gibt keinen Zwang**: auch bei 11 Runden fuhren 1 bis 3 Fahrer ohne Stopp ins Ziel, und im Gegenversuch ohne jede Strategie der KI beenden alle zwölf das 9- und das 11-Runden-Rennen.
* **Nutzen der Stopps** (je Saat dasselbe Rennen mit und ohne Strategie der KI; ein Rennen ist ein Zufallsstück, die Zahlen sind Größenordnungen): Encore Iron Chorus 731: Median 683,2 gegen 687,8 s (-4,6 s); 741: ohne einen einzigen Stopp ist es dasselbe Rennen (gleiche Zeiten); 742: 685,6 gegen 692,3 s (-6,7 s). Legendary Set Iron Chorus 731: 823,7 gegen 859,2 s (-35,5 s), Sieger 811,5 gegen 848,8 s; 741: 819,4 gegen 856,2 s (-36,8 s), Sieger 806,2 gegen 838,0 s. Die strategische Bedeutung wächst also mit der Länge: bei 9 Runden ein Gewinn von 0 bis 7 s, bei 11 Runden rund 35 s.

### 10.5 Sonderfälle (RL-05, Warm-Up, drei Runden; die Handanfrage als stehender Wunsch über das Anfrage-Flag der KI, das die Gasse nahe dem Eingang übernimmt)

| Fall | Ergebnis |
|---|---|
| Stopp in der Mitte (Fahrer 3, Runde 2 bei 0,30) | Gasse in Runde 2, Satz gewechselt bei 168,1 s, Ziel als 10. mit 3 Runden |
| Reifenwechsel zu Beginn der letzten Runde (Fahrer 6, Runde 3 bei 0,00) | Gasse in Runde 3, Satz bei 243,5 s, 3 Runden gezählt, Ziel als 11. (252,4 s) |
| Reifenwechsel im letzten Umlauf (Fahrer 9, Runde 3 bei 0,55) | Gasse in Runde 3, Satz bei 250,6 s, 3 Runden gezählt, Ziel als 12. (258,4 s) |
| Die übrigen neun Fahrer | 0 Besuche (Warm-Up fragt nichts) |
| Rennende | alle zwölf zählen 3 Runden, Zielzeiten gleich Summe der Rundenzeiten, Reihenfolge folgt den Zeiten, die Phase endet im Tick des letzten Fahrers (Tick 15683) |
| Neustart | dasselbe Rennen nach einem abgebrochenen: Stoppprotokoll, Plätze und Zielzeiten IDENTISCH; eine neue Sitzung beginnt frisch (kein Stopp, Phase `ready`, Runde 0, Zeit 0) |

Die drei Handstopps kosten gegen dieselben Fahrer ohne Stopp (erste Fassung der Szene, in der die Anfrage nicht bedient wurde: 236,8 / 236,3 / 233,2 s) +10,0 / +16,1 / +25,2 s; die Spanne ist die Lage im Feld und der Weg durch die Gasse, nicht weiter zerlegt (`NOT MEASURED`). Ein Stopp im letzten Umlauf ist erlaubt und zählt sauber; die KI beginnt dort keinen (`left < 1.25`). „Vorzeitiges Rennende“ gibt es im Spiel nicht als Regel: das Rennen endet erst, wenn alle zwölf das Ziel erreicht haben (`race/manager.lua`, `all_finished`); wer als Erster ins Ziel kommt, beendet es nicht für die anderen. Abbruch über das Menü ist ein neues `runtime.new` (siehe Neustart).

### 10.6 Grenzen der Aussagen

Feldrennen: 23 Läufe mit je einer Rennsaat, ein Satz von 3 Rennen je Länge (Warm-Up, Opening Act, Headliner) und 3 bis 6 (Encore, Legendary Set); keine Konfidenzaussage, Größenordnungen. Reine Lua-Simulation (analytischer Boden), kein Engine-Lauf: der echte Stopp mit Service in der Engine ist weiter `NOT TESTED` (O-12/O-15); die Handanfrage ist als Flag der KI nachgebildet, der Weg über die Taste eines Menschen (Einbiegen von Hand) ist `NOT TESTED`. Schneestrecke (Frostfire Run) nicht in der Matrix.

### 10.7 Repros

```text
python3 tools/validation/run_lua.py tests/race_length.lua                                   # das Gate, 10 s
python3 tools/validation/run_lua.py tools/validation/race_length_probe.lua matrix           # RL-01 25 Sitzungen
python3 tools/validation/run_lua.py tools/validation/race_length_probe.lua race encore iron_chorus 742 11 stable_clear [nostop]   # ein Feldrennen (rund 8 min)
tools/validation/race_length_probe.sh /tmp/rl.txt 12                                        # alle Szenen parallel (rund 15 min auf 24 Kernen)
```

## 11. Boxeneinfahrt, Stellplatz und Ausfahrt (S5-15): die Zustandsmaschine, zwölf Fahrer auf den fünf Gassen, Störfälle

Quellen: `game/core/pit/manager.lua` (die Maschine, 11 Zustände `M.STATES`), `game/core/track/pitlane.lua` (Geometrie: `locate`, `contains`, `progress`, `recovery`), `game/core/ai/pit.lua` und `strategy.lua` (die KI bittet nur über das Flag `ai.pit`), `game/main/runtime.lua` (Pace und Steuerung: `kart.pit_pace`, `kart.pit_halt`), Daten `pitstop.json` `pitstop`. Probe `tools/validation/pit_lane_probe.lua` (Modi `layout`, `stress`, `disturb`, `entry`), Gate `tests/pit_lane.lua` (69 Assertions, 146. Modul). Rohdaten `baseline/S5-15-pit-lane-probe.txt` (nach dem Fix) und `baseline/S5-15-pit-lane-probe-before.txt` (Störfälle vor dem Fix). Echte Sitzung (`runtime.new`, echte Gasse jeder Strecke, zwölf KI-Fahrer, analytischer Boden des Rundentreibers, 60 Hz, Lua 5.5), **kein Engine-Lauf**, kein menschlicher Fahrer.

### 11.1 Die Zustandsmaschine aus dem Code

Eine Maschine für Menschen und KI (`manager.step` je Kart und Tick). Der Zustand lebt in `kart.pit.state`; `RACING` ist der Ruhezustand außerhalb der Gasse.

| Zustand | Betreten durch | Verlassen durch | Grenze | Pace / Steuerung |
|---|---|---|---|---|
| `RACING` | Start; Merge; Verlust der Gasse; Abbruch der Anfrage | `M.request` (Taste oder KI) | keine | die Gasse regiert nicht (`pace` nil) |
| `PIT_REQUESTED` | `request` aus `RACING` (KI nur innerhalb `request_distance` 150 m vor der Einfahrt) | Kart steht im Polygon der Gasse (`on`) → `PIT_ENTRY`; zweiter Druck → `RACING`; sonst `RACING` nach `hold_time` | 6 s ohne Gasse | keine Pace; Eintrag im Protokoll erst beim Betreten |
| `PIT_ENTRY` | Kart im Gassenpolygon (`open_log`) | `s ≥ speed_start` | 2,2 bis 2,6 s gemessen | Pace = `cap` der Gasse (19 m/s) |
| `PIT_SPEED_LIMITED` | Zone beginnt | Buchung gelingt → `APPROACH`, sonst → `WAITING` (selber Tick) | 0 s | Pace = `cap` |
| `PIT_APPROACH` | Bucht ein freies Bay (`busy[bay]=id`) | nahe dem Bay (< `stop_radius` 2,5 m voraus, Abstand < 1,2 m, Tempo < `stop_speed` 0,8) → `STOPPED`; vorbeigefahren (`stop − s < −1`) oder `approach_timeout` → `RELEASE` | 25 s | Pace = min(cap, Abstand·2) |
| `PIT_WAITING` | kein freies Bay | Bay frei → `APPROACH`; Warteschlange rückt nicht → `RELEASE` nach `hold_time` (6 s), rückt sie → nach `queue_wait_max` (20 s) | 6 bis 20 s | Pace = min(cap, (Warteplatz − s)·2) |
| `PIT_STOPPED` | am Bay | sofort → `SERVICING` (Dauer aus `random.choice(seed,"service:"id":"lap)` im Fenster 2 bis 4 s) | 0 s | `kart.pit_halt` (Steuerung leer) |
| `PIT_SERVICING` | Dauer gesetzt | Fertigstellung bei 0,74 der Dauer (`service`: `tyres.reset` und Ereignis `tyres_fitted`, einmal je Besuch durch `p.fitted`); danach `RELEASE`, wenn `release_clear` (Platz hinter 12 m/vor 6 m) oder `release_hold_max` (3 s) | 4,1 bis 7,3 s (Höchstwert nach den Daten 4 + 0,5 + 3 = 7,5) | `kart.pit_halt` |
| `PIT_RELEASE` | Freigabe | 1,5 s Anlauf; `leave` gibt das Bay frei | 1,5 s | Pace steigt |
| `PIT_EXIT` | nach der Freigabe | `s ≥ merge − 2` | bis 19,5 s (Gassenlänge durch 19 m/s) | Pace = `cap` |
| `PIT_MERGE` | vor dem Merge-Marker | `s > merge`: Eintrag vollendet (`merged_at`, `pit_stop_done`, `rejoin.learn`), `ai.pit_lap/pit_done`; ohne Satz `aborted` und `ai.retry_at` (12 s) | 0,1 bis 0,2 s | Pace = `cap` |

Verlust der Gasse (Wiederherstellung auf die Rennlinie, Kart außerhalb des Polygons länger als `hold_time` 6 s in einem Zustand ungleich `RACING`): `leave` (Bay frei), Zustand `RACING`, Bay, Warten und Anfahrt auf 0, Dauer/Service/Satz gelöscht, `ai.route` vom Typ `pit` verworfen. Neu seit S5-15: der Protokolleintrag des Besuchs wird dabei geschlossen (§11.5).

Die Geometrie der Gassen (`PL-01`): Iron Chorus 276 m, 10 Bays (s 105 bis 195, Abstand 10 m); Razorline Riot 352 m, 6 Bays (220 bis 270); Cathedral of Ash 372 m, 6 Bays (239 bis 289); Machine Reign 314 m, 12 Bays (99 bis 209); Frostfire Run 309 m, 12 Bays (98 bis 208). Einfahrt `s = 0`, Zone ab 35 bis 41 m, Merge bei 208 bis 354 m; das Gassentempo ist überall 19,0 m/s.

### 11.2 Zwölf Fahrer wollen in Runde 1 zugleich in die Gasse (PL-02, 5 Strecken, Saat 731; Iron Chorus und Razorline auch 977)

Die Probe hält bei jedem Fahrer das Anfrage-Flag der KI, bis sein erster Besuch endet (`ai.pit`, Grund `STRESS`), so erreicht das ganze Feld die Gasse im selben Umlauf. Auf jedem Tick und bei jedem Kart werden sieben Bedingungen geprüft (V1 bis V6 im Kopf der Probe: nur Vorwärtszustände, ein Besitzer je Bay und `busy` stimmt mit den Karts, Halt am eigenen Bay (höchstens 0,38 m daneben), ein Satz je Besuch, begrenzte Zustandsdauer, Gassentempo, kein rückwärts laufender Fortschritt).

| Strecke (Bays) | Besuche | bedient | ohne Bedienung | Bays von | längste Zustände (s): REQ / APPROACH / WAITING / SERVICING / EXIT / Besuch | Verletzungen |
|---|---|---|---|---|---|---|
| Iron Chorus (10), 731 | 17 | 8 | 0 | 8 Fahrern | 6,0 / 20,1 / – / 5,4 / 7,3 / 38,6 | 0 |
| Iron Chorus (10), 977 | 16 | 7 | 1 | 7 | 6,0 / 25,0 / – / 4,9 / 8,4 / 43,7 | 0 |
| Razorline Riot (6), 731 | 14 | 7 | 4 | 7 | 6,0 / 25,0 / 6,0 / 6,9 / 18,1 / 44,7 | 0 |
| Razorline Riot (6), 977 | 13 | 7 | 4 | 7 | 6,0 / 25,0 / 6,0 / 5,7 / 18,1 / 45,6 | 0 |
| Cathedral of Ash (6), 731 | 15 | 7 | 2 | 7 | 6,0 / 25,0 / 6,0 / 5,7 / 19,5 / 48,5 | 0 |
| Machine Reign (12), 731 | 19 | 8 | 0 | 8 | 6,0 / 15,4 / – / 4,1 / 10,1 / 35,8 | 0 |
| Frostfire Run (12), 731 | 13 | 10 | 0 | 10 | 6,0 / 22,8 / – / 6,2 / 11,9 / 41,7 | 0 |

„Besuche“ zählt jede Anfrage mit Übergang aus `RACING` (auch die, die nach 6 s ohne Gasse zurückfielen und neu gestellt wurden, weil die Probe das Flag hält); „bedient“ = ein Satz aufgezogen. In allen 7 Rennen: **genau ein Satz je bedientem Besuch** (`tyres_fitted` gleich bediente Einträge), kein Bay mit zwei Haltern, kein Besitzer in `busy`, der nicht in der Gasse ist, Rundenzählung exakt (alle zwölf zählen drei Runden), Zielzeit gleich Summe der Rundenzeiten (größter Fehler 0,000000 s), Reihenfolge folgt den Zielzeiten. Auf den Strecken mit 6 Bays (Razorline, Cathedral) reicht die Warteschlange nicht für alle: 2 bis 4 Besuche je Rennen verlassen die Gasse unbedient (`WAITING→RELEASE` oder `APPROACH→RELEASE`, Eintrag `aborted`, `ai.retry_at` 12 s) und niemand bleibt hängen: der längste Zustand ist jeweils genau die Grenze der Daten (`approach_timeout` 25,0 s, `hold_time` 6,0 s). Die Besuchsdauer von Einfahrt bis Merge liegt bei 36 bis 49 s. Auffällig: die Anfahrt dauert in den Spitzen 15 bis 25 s, obwohl der Weg vom Beginn der Zone bis zum Bay bei 19 m/s 3 bis 17 s braucht; die Zeit steckt im Warten hinter den Vordermännern auf dem Bay-Pfad und ist nicht weiter zerlegt (O-65).

**Einfahrt mit Rennstempo.** Die KI erreicht die Einfahrt mit 18,5 bis 19,0 m/s (Median; Ausreißer bis 23,9) und ist 2,0 bis 2,6 s nach dem Eintritt auf dem Gassentempo. Ein Kart, das mit 33 m/s an der Mündung steht und anfragt (PL-05, Iron Chorus und Razorline): 32,5 → 23,3 m/s nach 10 m, 16,5 m/s nach 20 m und 0,9 s; danach 15 bis 16,5 m/s (0,8 des Limits) bis zum Bay; mit 22 m/s: 18,9 m/s nach 10 m. Die Gasse nimmt das Tempo also hart (im Mittel rund 18 m/s²) und etwas unter das Limit; ein Eingriff des Spielers ist dabei nicht vorgesehen (`pit_pace` über `speed_scale`).

### 11.3 Störfälle (PL-03, PL-04; Iron Chorus, Razorline, Machine Reign, Frostfire, Cathedral; Saat 731, drei Runden, Fahrer 2 bis 7 mit je einer Rolle)

| Fall | Ergebnis (alle fünf Strecken gleich) |
|---|---|
| Verlust der Gasse in `PIT_APPROACH` (Teleport auf die Gegenseite der Strecke) | Zustand `RACING` nach genau 6,0 s (`hold_time`), Bay frei, `ai.route` fällt; Eintrag **nach dem Fix geschlossen**: `aborted = true`, `lane_lost_at` gesetzt (vorher offen: weder aborted noch merged) |
| Verlust in `PIT_SERVICING` | `RACING` nach 6,0 s, Bay frei; der Service läuft auf seiner Uhr weiter, während die Gasse die Zeit abwartet: Satz aufgezogen, Eintrag `lane_lost_at`, nicht `aborted`, nie `merged_at` |
| Verlust in `PIT_EXIT` | `RACING` nach 6,0 s; Satz war gewechselt: Eintrag `lane_lost_at`, nicht `aborted` |
| 201 Tastendrücke weit von der Gasse | Zustand `PIT_REQUESTED` (ungerade Zahl), nach 6,0 s `RACING`, kein Protokoll, kein Bay |
| Kontakt ohne Anfrage (Kart mitten auf der Gasse mit 20 m/s) | bleibt 25 s `RACING`, keine Pace, kein Eintrag, kein Bay (0 Besuche) |
| Sofort wieder bitten, kaum dass der Merge geschafft ist | neuer Besuch mit eigenem Eintrag und genau einem weiteren Satz (Iron Chorus: 2 Stopps fertig, 2 Sätze; Machine Reign und Cathedral: der zweite Besuch kommt im Rennen nicht mehr an die Gasse oder endet mit dem Rennende) |
| Rennende in der Gasse (Machine Reign, Fahrer 6) | der Fahrer überquert die Linie im Zustand `PIT_EXIT` (die Gasse zählt wie die Rennlinie), Rennen beendet, Satz gewechselt, Eintrag bleibt offen: gewollt, das Rennen ist aus |

Keine der 30 Störfall-Szenen (5 Strecken × 6 Rollen) hängt, kein Bay bleibt belegt (`busy` leer am Ende), keine Verletzung der Bedingungen V1 bis V6. Die Verletzung V3 („Kart steht nicht an seinem Bay“) in den ersten Läufen war der eingebrachte Fehler selbst (das Kart stand 6 s weit weg im Zustand `SERVICING`) und wurde in der Probe für den Fehlerfahrer ausgenommen.

### 11.4 Position und Zeit durch die Gasse

* Die Rundenzählung stimmt in allen 12 Läufen (jede der drei Runden von jedem Fahrer gezählt, auch bei Besuchen); die Zielzeit ist die Summe der Rundenzeiten auf die Mikrosekunde; die Plätze im Ziel folgen den Zielzeiten.
* Fortschritt: **0** Schritte rückwärts in der Gasse außer Rundungsrauschen unter 0,001 Gate (0 bis 91 Ticks je Lauf, größter Schritt 0,001 Gate); in den 20 s nach dem Merge 0; auf der Strecke wenige Sprünge um 1,000 Gate (der Übergang der Runde an der Ziellinie, gleich ohne jeden Besuch: Referenz `PL-02c` zählt dort 6 bis 9 Sprünge).
* Platzwechsel je 1000 Ticks: in der Gasse 2,6 bis 6,3 (stoppende Fahrer fallen zurück), in den 20 s nach dem Merge 0,0 bis 0,2, auf der Strecke 1,1 bis 1,7 (Referenzrennen ohne einen Besuch: 1,2 bis 1,9).
* **Nach dem Merge**: die Steuerung ist frei (`pit_halt` bei 0 von 8 bis 11 abgetasteten Fahrern je Lauf nach 8 s), `pit_pace` nicht mehr geschrieben, Bay frei. Das Tempo kommt aber langsam zurück: gegen den Median der übrigen Fahrer 0,55 bis 0,63 beim Merge, 0,6 bis 0,9 nach 2 bis 4 s, 0,8 bis 1,0 nach 8 s und 0,8 bis 1,1 nach 12 s; die KI folgt der Route der Gasse noch 2,6 bis 9,0 s nach dem Merge (Iron Chorus 5,6 s, Razorline 3,1 s, Cathedral 4,9 s, Machine Reign 8,1 s, Frostfire 8,3 s) und löst sich dann (O-61).

### 11.5 Befund und Behebung

**S5-15-1 (behoben): der Eintrag eines Besuchs, den die Gasse verlor, blieb offen.** Wenn ein Kart die Gasse verlor (Wiederherstellung auf die Rennlinie, mehr als 6 s außerhalb des Polygons in einem Zustand ungleich `RACING`), setzte der Reset in `manager.step` Zustand, Bay und Service zurück, ließ aber `p.log` stehen: der Protokolleintrag in `session.pit_log` blieb weder `aborted` noch `merged_at`, ohne das Ereignis `pit_stop_done` und ohne Vermerk. Wirkung: der verlorene Besuch zählte in allen Auswertungen mit `not e.aborted` als bedienter Stopp (`tests/strategy_races.lua`, Probe), die Zahl der Einträge (`#session.pit_log`, Stempel in `strategy.lua`) und das Protokoll des Rennens stimmten nicht mit dem überein, was geschah. Vor dem Fix in den Störfall-Läufen: 3 von 3 verlorenen Besuchen offen (Iron Chorus und Razorline, `PL-04`: `aborted=nil fitted=false merged=false` bei einem Besuch ohne jeden Satz). Fix (`game/core/pit/manager.lua`, drei Zeilen und ein Kommentar im Reset): der Eintrag bekommt `lane_lost_at`, `aborted = true` genau dann, wenn kein Satz aufgezogen wurde, und `p.log` wird freigegeben. Nach dem Fix: 0 offene Einträge bei Verlusten, 3 von 3 geschlossen auf allen fünf Strecken; ein bedienter, aber nicht gemergter Eintrag bleibt als bedient (Satz gewechselt) sichtbar. Der Gate `tests/pit_lane.lua` Abschnitt 4 zeigt es je Zustand (Einfahrt, Anfahrt, Service, Ausfahrt): ohne den Fix rot.

**Nicht geändert** (Bewertung, kein Fehler im Sinn des Auftrags): (a) der Service läuft bei einem Verlust im `SERVICING` auf seiner Uhr weiter und wechselt den Satz auch dann, wenn das Kart nicht mehr am Bay steht (O-62); (b) bei einem bedienten, aber verlorenen Besuch zählt die KI den Stopp nicht (`ai.pit_lap/pit_done` nur beim Merge; die KI hat dann einen frischen Satz und bittet nicht, `strategy.lua` liest `pit_lap` nur für den Mindestabstand, O-63); (c) die Rückkehr der KI ins Rennen nach dem Merge geschieht über die Route der Gasse und braucht 3 bis 9 s (O-61, Sprint 6).

### 11.6 Übergabe an Sprint 6 und Sprint 8

* **Sprint 6 (Strecken- und Gasseninfrastruktur, kein Eingriff hier)**: der Abschnitt zwischen Merge-Marker und Rückkehr zur Rennlinie (die KI folgt der Gassenroute 3 bis 9 s und fährt dabei 0,55 bis 0,9 des Feldtempos); Konflikte in der Gasse zwischen zwei Karts auf gleicher Höhe (die Maschine kennt keine: jedes Kart bucht sein Bay und die Warteschlange hält 7 m Abstand; gemessen 0 Verletzungen der Bedingungen, aber die Anfahrt von 15 bis 25 s in den Spitzen zeigt Wartezeit hinter Vordermännern, O-65; ob Karts in der Engine einander im Bay-Pfad berühren, ist nicht gemessen); Frostfire Run mit Schnee in der Matrix; Engine-Befund O-41 (Sprint 5, Pfad der Gasse).
* **Sprint 8 (Boxen-Ausbau)**: Bays mit mehr als einem Wagen je Mannschaft, Doppelstopps, Strafen in der Gasse, ein Fahrer, der seinen Stopp in der Gasse selbst abbricht (die Taste wirkt nur vor der Einfahrt oder zum Wählen der nächsten Gruppe); der menschliche Stopp mit Bullet-Fahrzeug in der echten Engine (O-60/O-64).

### 11.7 Grenzen der Aussagen

Reine Lua-Simulation mit analytischem Boden: das Fahrverhalten im Pulk (Bullet, Kontakte zwischen Karts) fehlt, die Zahlen sind Größenordnungen eines Pulks, der sich der Gasse mit Rennstempo nähert. In der Engine gelaufen sind nur `./tools/defold build`, `smoke` (PASS: fünf Fahrer, drei gültige Runden) und `./tools/defold pit-probe --track iron_chorus` (PASS, 11 Szenarien: Geometrie der Gasse mit Bullet, Konvoi von vier Karts kommt ohne Kontakt an (`arrived=4/4 contacts=0`), Wiederherstellung, Rückwärts- und Abkürzungsversuche; die Gasse kostet 8,11 s gegen die Rennlinie, erwartet 3 bis 14 s). Diese Probe fährt die Gasse, nicht die Zustandsmaschine mit Service. Ein Mensch am Steuer, der Handstopp in der Engine, der Stopp mit Service in der Engine und der Gamepad-Pfad sind **nicht** gemessen (`NOT TESTED`, O-64). Ein Rennen je Strecke und Saat (731, auf Iron Chorus und Razorline auch 977): keine Konfidenzaussage; die Bedingungen V1 bis V6 gelten für diese Läufe, nicht als Beweis für jede Lage.

### 11.8 Repros

```text
python3 tools/validation/run_lua.py tests/pit_lane.lua                                              # das Gate, rund 30 s
python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua layout                      # PL-01 die fünf Gassen
python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua stress iron_chorus 731      # PL-02, rund 3 min; "calm" als Bezugslauf ohne Besuch
python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua disturb machine_reign 731   # PL-03/04, rund 5 min
python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua entry iron_chorus 731 33    # PL-05 Einfahrt mit 33 m/s
```

## 12. Reifenwechsel, Servicezeit und Crew-Events (S5-16): die Zeitleiste des Service, Messung, Fehlerfälle

Quellen: `game/core/pit/manager.lua` (`PIT_STOPPED`/`PIT_SERVICING`/`PIT_RELEASE`, `service`, `release_clear`), `game/core/pit/tyres.lua` (`reset`), `game/core/racers/service_motion.lua` (Zeitkurven von Rädern, Werkzeug, Crew, Chef-Clip), `game/core/racers/pit_service.lua` (Engine: Techniker, Ersatzräder, Chef, höchstens zwei Dienste in Sichtweite), `game/core/audio/pit.lua` (Marker des sichtbaren Service, Sprint 4), Daten `pitstop.json`. Probe `tools/validation/pit_service_probe.lua` (Modi `timeline`, `end`), Gate `tests/pit_service.lua` (125 Assertions, 147. Modul). Rohdaten `baseline/S5-16-pit-service-probe.txt`. Echte Sitzung, echte Gassen der fünf Strecken, zwölf KI-Fahrer, 60 Hz, Lua 5.5; Engine nur `./tools/defold pit-shots` (§12.6).

### 12.1 Die Zeitleiste eines Service aus dem Code

Die Wahrheit ist die Maschine; die Crew liest sie, nie umgekehrt (Gate Abschnitt 5: die drei Crew-Module schreiben weder Zustand, Satz, Uhr noch Ergebnis).

| Moment (Dauer `D`, 2,0 bis 4,0 s aus `random.choice(seed,"service:"id":"lap)`) | Maschine (`manager.lua`) | Bild und Ton (liest `p.service`) |
|---|---|---|
| `PIT_STOPPED` am Bay (Tempo < 0,8, Abstand < 1,2 m) | `p.duration` gesetzt (einmal, `if not p.duration`), Übergang → `PIT_SERVICING`, `p.due = t + D`, `p.service = 0` | Techniker, Ersatzräder und Chef stehen schon ab `PIT_APPROACH` bereit (`pit_service.lua`, nahe dem Bay), Chef `chief_ready` |
| `0,14` | – | Werkzeug an (`tool`), Marker `tool_on_1` |
| `0,28 / 0,44 / 0,50` | – | alte Räder ab / zurück / abgelegt (`old_out`, `old_back`) |
| `0,56` | – | neues Rad an der Nabe (`new_at_hub`) |
| **`0,74 · D`** | `service()`: `tyres.reset` (Zustand 1, `set` +1, Schaden, Scheuern, Überlast, Ursache, Zeit gelöscht), Mischung nach Wahl, Eintrag `compound_to/fitted_at`, Ereignis `tyres_fitted`, einmal (`p.fitted`) | Räder sitzen (`service_motion.sample(t).fitted`, Marker `new_seated`): **derselbe Tick** |
| `0,76 / 0,88` | – | Werkzeug 2; Crew tritt zurück, Chef `chief_check` (auch solange eine volle Gasse die Freigabe hält) |
| `D` (`p.due`) | Timer läuft ab; `p.service = 1` | – |
| `D + release_check (0,5 s)` bis `+ release_hold_max (3 s)` | Freigabe sobald `release_clear` (12 m hinter, 6 m vor dem Bay frei) oder Haltegrenze; Übergang → `PIT_RELEASE`, `p.due = t + 1,5`, Ereignis `pit_release` | Chef `chief_release` (einmal): **derselbe Tick** wie Zustand und Ereignis |
| `PIT_RELEASE` 1,5 s | `leave` gibt das Bay frei; Steuerung frei (`pit_halt` nur in `STOPPED`/`SERVICING`) | Ersatzräder weg, Crew räumt |
| danach `PIT_EXIT`, `PIT_MERGE` | siehe §11 | – |

Die Rennzeit kennt den Service nur als verlorene Zeit: das Kart steht, sein Fortschritt (`progress`) steht, die Uhr läuft. Der Rennmanager liest weder Reifen, Protokoll noch Service (Gate `race_length`), das Ergebnis ist die Zielzeit aus den Gates. `rejoin.learn` lernt aus der gemessenen Verlustzeit nur die Schätzung der Strategie, nie die Rennzeit.

### 12.2 Gemessen: 7 Rennen, 54 bediente Besuche (PS-01..04; Iron Chorus, Razorline, Cathedral, Machine Reign, Frostfire mit Saat 731, Iron Chorus und Razorline auch 977; zwölf Fahrer fragen in Runde 1)

| Strecke, Saat | bedient | Dauer min / Median / max (s) | Satz bei `0,74·D`: Abweichung max (s) | Freigabe nach `D` (s) min / Median / max | von voller Gasse gehalten |
|---|---|---|---|---|---|
| Iron Chorus 731 | 8 | 2,09 / 2,75 / 3,94 | 0,016 | 0,503 / 0,509 / 2,803 | 2 |
| Razorline 731 | 7 | 2,14 / 3,06 / 3,94 | 0,014 | 0,503 / 1,615 / 3,010 | 4 |
| Cathedral 731 | 7 | 2,09 / 2,73 / 3,53 | 0,014 | 0,501 / 0,509 / 3,504 | 2 |
| Machine Reign 731 | 8 | 2,23 / 2,87 / 3,60 | 0,015 | 0,502 / 0,514 / 1,029 | 3 |
| Frostfire 731 | 10 | 2,05 / 2,87 / 3,75 | 0,015 | 0,501 / 0,516 / 3,502 | 5 |
| Iron Chorus 977 | 7 | 2,16 / 2,52 / 3,61 | 0,012 | 0,503 / 0,506 / 2,648 | 2 |
| Razorline 977 | 7 | 2,14 / 2,73 / 3,45 | 0,016 | 0,501 / 0,508 / 3,103 | 2 |

In allen 54 Besuchen: genau ein `tyres_fitted` und ein `pit_release`; Satz +1, Zustand 1, Schaden 0, Mischung gleich dem Eintrag; Freigabe nie vor `D + 0,5 s` und nie nach `D + 3,5 s` (die Grenze der Daten); der Chef spielt `chief_release` im Tick des Zustands `PIT_RELEASE`; die Steuerung ist in jedem Tick des Service gehalten (54/54); das Kart steht (Tempo unter 1 m/s, höchstens 0,6 m von der Stelle des Servicebeginns, Fortschritt unverändert, 54/54); in der Freigabe ist die Steuerung frei; die Markierung „Räder sitzen“ des Bildes fällt in den Tick des Ereignisses (Abweichung 0,000 s in allen 54); die Rundenzählung ist exakt (jeder Fahrer drei Runden, Zielzeit gleich Summe der Rundenzeiten, Fehler 0,000000 s). Keine Verletzung der Bedingungen S1 bis S5. Die längste Freigabe (3,504 s) ist die Haltegrenze (0,5 + 3,0 s) einer vollen Gasse; von der Freigabe bis zum Tempo über 5 m/s vergehen 1,50 bis 1,52 s (Razorline 731 und 977 in einzelnen Fällen bis 4,07 s und 3,32 s; die Ursache ist nicht zerlegt).

### 12.3 Fehlerfälle und Verhalten (Gate und Probe)

| Fall | Verhalten |
|---|---|
| Normale Stopp-Folge | Leiter einmal, Zeitleiste wie §12.1 (Gate 1, Probe PS-01..04) |
| Zwei Fahrer fast zugleich | je ein Service, ein Satz, eine Freigabe, jeder gegen seine eigene Uhr (Gate 4; Probe: 12 Fahrer, §11.2) |
| `tyres_fitted` doppelt gesendet | die Ereignisse ändern keinen Reifen (nur Beobachter hören sie: `devtools_events.lua`, `qa_observe.lua`); der Wechsel selbst läuft einmal (`p.fitted`), auch wenn der Service nach `0,74` 3,5 s lang gehalten wird (Gate 2: Satz einmal, Freigabe einmal) |
| Doppelte Timer | `p.duration` nur bei fehlendem Wert gesetzt, `p.due` einmal beim Übergang; Dauer je Fahrer, Runde und Saat wiederholbar (Gate 3: 31 Runden zweimal gleich, 20 verschiedene Werte über das Fenster) |
| Rennende während des Service | `runtime.step` kehrt zurück, sobald die Phase nicht `racing` ist, vor der Gasse: kein Satz, keine Freigabe, kein Ereignis (Gate 6; Probe PS-05 auf Iron Chorus, Razorline, Frostfire) |
| Neustart während des Service | eine neue Sitzung ist sauber: alle `RACING`, Satz 1, kein Bay belegt, leeres Protokoll, keine gemeinsame Bay-Tabelle mit der alten (Gate 6; Probe PS-06) |
| Verlust der Gasse im Service | siehe §11.5 (Eintrag seit S5-15 geschlossen); der Service läuft auf seiner Uhr weiter (O-62) |
| Zu frühe Ausfahrt | nicht möglich: die Steuerung ist bis `PIT_RELEASE` leer, die Freigabe frühestens `D + 0,5 s` (Mutation ohne `release_check` macht das Gate rot) |
| Endlosschleife | die Haltegrenze `release_hold_max` 3 s und `hold_time`/`approach_timeout` begrenzen jeden Zustand (§11.2) |
| Anderer Moment des Satzes | die `0,74` stehen als Zahl in `manager.lua` und in `service_motion.lua` (`fitted=t>=.74`), verbunden nur durch das Gate (Mutation `0,80` macht Abschnitt 1 rot) (O-66) |

### 12.4 Befund

**Bereits erfüllt, kein Spielcode geändert.** Servicebeginn, Materialwechsel, Timerende und Freigabe sind eine einzige Kette, die Crew und der Ton lesen sie; Wear-Reset und Wechsel geschehen einmal; die Rennzeit ist nicht berührt. Zwei Beobachtungen ohne Änderung: (a) `tyres.reset` lässt den Zähler `damage_events` stehen (er zählt die Schäden des Rennens und dient nur als Stempel des Strategie-Zwischenspeichers, `strategy.lua`); (b) die Grenze `0,74` ist an zwei Stellen als Zahl geschrieben (O-66).

### 12.5 Crew-Assets

Alle Clips, die der Code abruft, sind vorhanden: `assets/processed/pit/pit-chief.glb` (`chief_ready`, `chief_check`, `chief_release`) und `pit-technician.glb` (`pit_service_low`, `pit_service_mid`, `pit_service`). Es fehlt kein Asset; es wurde keines hinzugefügt (Auftrag: keine neue Crew-Animation).

### 12.6 Engine

`./tools/defold pit-shots` (Iron Chorus, Headliner 7 Runden, `heavy_rain`, Saat 731, 1280x720; echtes Rennen mit einer Anfrage des Spielers): **PIT SHOTS ok**, Anfrage, Einfahrt und Freigabe beobachtet, 9 von 9 Zuständen, 7 Bilder. Die Bilder `05-service.png` und `06-release.png` zeigen das Kart noch mit 83 km/h in der Gasse (die Aufnahme unter Xvfb kommt mit Verzug nach dem Zustandswechsel): das Bild der Crew am Bay ist in diesem Paket **nicht belegt** (`NOT VERIFIED`, O-67). Smoke und Build siehe Paketbericht.

### 12.7 Grenzen der Aussagen

Reine Lua-Simulation für Zeitleiste und Zahlen; sieben Rennen, 54 Besuche, zwei Saaten auf zwei Strecken, eine auf den anderen drei: keine Konfidenzaussage. „Rennende“ ist die Phase `finished` von außen gesetzt (der Weg über den Rennmanager endet gleich: die Phase ist dann nicht `racing`). Der Handstopp eines Menschen, das Bild der Crew in der Engine und der Ton der Marker in der Engine sind nicht neu gemessen (Sprint 4 hat sie mit `audio_pit` und `test_audio_pit_events` gesichert).

### 12.8 Repros

```text
python3 tools/validation/run_lua.py tests/pit_service.lua                                          # das Gate, rund 25 s
python3 tools/validation/run_lua.py tools/validation/pit_service_probe.lua timeline iron_chorus 731   # PS-01..04, rund 3 min
python3 tools/validation/run_lua.py tools/validation/pit_service_probe.lua end razorline_riot 731     # PS-05/06, rund 1 min
./tools/defold pit-shots                                                                            # Engine, Bilder in build/evidence/pit/
```

## 13. Vorrenn-Reifenwahl und Pit-Empfehlungen (S5-17): Datenfluss, Kriterien, Datenvertrag, Messung

Start-Commit `b3359ccf`, Arbeitsbaum. Werkzeuge: `tests/pit_advice.lua` (Gate, 2755 Assertions, 148. Modul), `tools/validation/pit_advice_probe.lua` (PA-Zeilen, Ausgabe `baseline/S5-17-pit-advice-probe.txt`). Echte Sitzung der echten Laufzeit (zwölf Fahrer, der menschliche Teilnehmer vom Autoplay gesteuert, analytischer Boden des Rundentreibers), Lua 5.5, kein Mensch, keine Engine.

### 13.1 Vorrenn-Wahl: der Weg vom Panel zum Reifen am Kart (aus dem Code)

1. `runtime.new` ruft `tyre_choice.init` (`game/core/pit/choice.lua`). Für jeden Menschen: `forecast.panel(w, seed, "human:<i>", human_skill 0,5, 0, laps)`; `panel.pick` ist die Empfehlung und zugleich die Vorauswahl (`session.tyre_pick[i]` und `session.grid_tyres[i]`). Nichts tun ist eine gültige Wahl.
2. Die Wahl: `choice.input` (Lenkung, Kante bei ±0,6, wieder scharf unter 0,3), `choice.cycle`, `choice.select` (Klick, Wiederholung). Angeboten wird, was die Strecke kennt (`choice.options`): Regenstrecke SPEED und RAIN, Schneestrecke SPEED und FROST. Eine nicht angebotene Sorte wird abgelehnt, ändert nichts.
3. Gesperrt ab Phase `racing`: `cycle` und `select` liefern `false`.
4. Wiederholung desselben Rennens: `options.tyre_picks = {seed, picks}` wird nur bei gleicher Saat und nur für angebotene Sorten übernommen.
5. Die KI: `strategy.compound` mit der eigenen Prognose und dem eigenen Temperament, Begründung in `session.tyre_reason` (nicht verändert).
6. Beim ersten Rennschritt legt `pit/manager.lua` den Satz an: `kart.tyres = tyres.new(session.grid_tyres[id] or "dry")`. Das ist der angewandte Reifen.
7. Die Gittersperre: `choice.hold_seconds` (10 s) nur beim Solomenschen, dessen Prognose einen Wetterruf verlangt; endet von selbst.

### 13.2 Kriterien der Empfehlung (`game/core/pit/advisor.lua`, in der Reihenfolge, in der sie geprüft werden)

`left` = `laps - 1 - lap`, die noch zu fahrenden Runden nach der laufenden. Grenzen aus `pitstop.json` (`assistant`, `damage`). Eine Meldung ist ein Vorschlag, nie ein Befehl; es gibt keine Stoppflicht (§10.2).

| Rang | Grund (`reason`) | Auslöser | Dringlichkeit (`status`) | Text / `key` | Reifen (`compound`) |
|---|---|---|---|---|---|
| 1 | `damage` | Schaden ≥ `damage.serious` 0,40 und `left` > 0 | `NOW` | `TYRE DAMAGE - PIT ADVISED` / `damage` | Aufruf der Gasse (`pick_compound`) |
| 2 | `road` | Die Straße unter dem Kart (`kart.road_gameplay`, sonst Rennwetter) passt zu einer anderen Sorte um mehr als 0,03 (`tyres.fit`) und `left` ≥ 2 | `PLAN` | `<SORTE> TYRES RECOMMENDED` / `compound:<id>` | die genannte Sorte |
| 3 | `wear` | `left` = 0 und Zustand ≤ `tyres_worn` 0,30 (kein Stopp, kein Reifen) | `PLAN` | `STAY OUT - FINAL LAP` / `final` | – |
| 4 | `damage` | Schaden ≥ `damage.warn` 0,18 | `PLAN` | `TYRE DAMAGE` / `damage_minor` | Aufruf der Gasse |
| 5 | `wear` | Zustand ≤ `recommend_condition` 0,30 | `NOW` | `PIT RECOMMENDED` / `pit` | Aufruf der Gasse |
| 6 | `wear` | Zustand ≤ `plan_condition` 0,50 | `PLAN` | `TYRES WORN` / `worn` | Aufruf der Gasse |

* **Wettertrend:** Der Berater liest nur die Straße jetzt; eine Prognose steht in keiner Meldung. Der Trend geht allein in den Aufruf der Gasse (`pick_compound`: Straße und geglaubtes Wetter des Fahrers) und damit in den Standardsatz.
* **Letzte Runde:** ein Stopp wird nie empfohlen (auch nicht bei schwerem Schaden); nur Rang 3 spricht, und nur bei Reifen am Limit.
* **Der Berater schreibt nichts:** außer `kart.assist_cache` kein Zustand, kein Satz, keine Uhr, kein Ereignis (Gate, Abschnitt 6).

### 13.3 Datenvertrag und Sprint-2-Schnittstellenliste

`advisor.advise` liefert `{status, text, key, pit, reason, compound}`; `advisor.assist` (was das HUD fragt, höchstens alle 0,4 s neu) liefert `{status, text, sub, key, compound, reason, time}`.

| Feld | Inhalt | Neu mit S5-17 | Liest das HUD? |
|---|---|---|---|
| `status` | `PLAN` (gelb), `NOW` (eindringlich), `INFO` (nur die Zeile unter der Meldung) | nein | ja (`present.lua`: `warn`, `hot`) |
| `text` | die Meldung in Worten | nein | ja (Zeile) |
| `sub` | Eintrittsentfernung und `EST. REJOIN` | nein | ja |
| `key` | Kennung für Halte- und Auffrischlogik; `present.ADVICE_ONLY` ordnet `final` und `info` als „kein Stopp“ ein | nein | ja |
| `reason` | `road`, `wear`, `damage`: die Ursache | **ja** | nein (frei für Sprint 2) |
| `compound` | der Reifen, den ein Stopp auflegen würde; bei Rang 2 der genannte; bei `final` und `info` keiner | **ja** | nein (frei für Sprint 2) |
| `time` | Rennuhr (`session.clock.time`), zu der die Meldung gemacht wurde (Aktualität) | **ja** | nein |

Das HUD (Sprint 2, `game/ui/hud/present.lua`) wurde nicht geändert: es liest dieselben vier Felder wie vorher. Lesbar für die Gasse: `manager.readout(...).pick` (NEXT SET), gespeist von `manager.next_set`. Ereignisse: der Berater sendet keine; `tyres_fitted` trägt den montierten Reifen (`compound`, `from`, `damage`) und ist die einzige Wahrheit über den angewandten Reifen.

### 13.4 Gemessen (PA-Zeilen, echte Sitzung, zwölf Fahrer)

* **Vorrennen** (`grid`): 9 Läufe (Iron Chorus, Razorline, Machine Reign je `rain_front` und `storm`, Cathedral `rain_front`, Frostfire `snow_front` und `light_snow`; Cathedral kennt `storm` nicht) × 12 Saaten = 108 Rennen. In allen 108: Vorauswahl gleich Empfehlung (82 × SPEED, 26 × RAIN, nie FROST), die gewählte (andere) Sorte steht beim Start am Kart, alle elf KI-Fahrer starten auf ihrem `grid_tyres`, 0 Verletzungen.
* **Während des Rennens** (`advice`): 36 Rennen, 9360 s (Iron Chorus `storm`, `rain_front`, `wet_day`, Saaten 1 bis 4; Frostfire `snow_front`, `heavy_snow`, `clearing_snow`, Saaten 1 und 2; der Mensch je einmal auf SPEED und einmal auf der Regen-/Frostsorte, ohne Stopp).

| Größe | vorher (`b3359ccf`) | nachher |
|---|---|---|
| PA1: Sekunden, in denen die Meldung über die Straße eine Sorte nennt, die der Aufruf der Gasse (geglaubtes Wetter) nicht auflegen würde | 1555 von 9360 s (16,6 %), in 13 von 36 Rennen, bis 196 s je Rennen | der Standardsatz folgt der Meldung: Meldung und Gasse widersprechen sich nicht mehr (PA2 = 0 von allen Straßenmeldungen) |
| Wechsel des Standardsatzes der Gasse (PA3 / PA3b) | 212 Wechsel des Aufrufs in 36 Rennen (25 Rennen mit Wechsel, bis 17 je Rennen), jede Sekunde neu berechnet | 127 Wechsel (solange eine Straßenmeldung steht, folgt der Standard ihr, sonst dem Aufruf); während eines Besuchs in der Gasse genau einmal berechnet |
| PA4: Wechsel der Meldungskennung | 85 in 36 Rennen | 85 (unverändert; die Regel der Meldung ist dieselbe) |
| Satz, der montiert wird, gegenüber dem, der in der Gasse gezeigt wurde | konnte abweichen (Standard wurde zum Servicezeitpunkt neu berechnet) | gleich (Gate Abschnitt 5) |

### 13.5 Befunde und Behebung

* **S5-17-1 (Standard der Gasse flackert, gezeigt ≠ montiert).** `manager.next_set` rechnete den Standard höchstens jede Sekunde neu; `service()` rechnete ihn zum Servicezeitpunkt noch einmal. Der Aufruf springt mit dem geglaubten Wetter (bis 17 Wechsel in 260 s), also konnte NEXT SET zwischen SPEED und RAIN wechseln und ein anderer Satz aufgelegt werden als gezeigt. *Behebung:* `next_set` rechnet einmal je Besuch (`p.pick_cache`, vom nächsten `request` verworfen); `service()` nimmt Wahl des Menschen, sonst diesen Standard, sonst (KI, kein HUD) den eigenen Aufruf wie bisher.
* **S5-17-2 (Meldung und Gasse widersprechen sich).** Der Berater sagt „SPEED TYRES RECOMMENDED“ (Straße trocken, Regenreifen drauf), die Gasse bietet als NEXT SET RAIN an (der Aufruf glaubt an Regen): 16,6 % der gemessenen Sekunden. *Behebung:* `manager.default_pick` – eine Straßenmeldung des Beraters ist der Standard; sonst der Aufruf. Der Berater selbst bleibt unverändert (siehe 13.6).
* **S5-17-3 (veraltete Empfehlung nach Zustandswechsel).** Der Zwischenspeicher von `assist` galt 0,4 s, gleich was geschah: ein soeben aufgelegter Satz, ein Schaden über die Schwelle, eine gestellte oder zurückgenommene Anfrage, eine neue Runde, eine zurückgesetzte Uhr gaben bis zu 0,4 s die alte Meldung. *Behebung:* der Speicher gilt nur bei gleichem Stempel (Sorte, Satznummer, Gassenzustand, Runde, Schadens- und Verschleißband) und nie mit einer Uhr, die zurückging.
* **S5-17-4 (Daten unvollständig).** Grund, Kandidatreifen und Aktualität fehlten an der Meldung (nur Text). *Behebung:* `reason`, `compound`, `time` (13.3).

### 13.6 Was nicht geändert wurde, verworfene Alternative, Grenzen

* **Verworfen:** den Berater dem Aufruf der Gasse folgen zu lassen (kein Widerspruch von der anderen Seite). Gemessen in 10 Rennen: die Meldung wechselte dann bis 18 Mal in 260 s (vorher 1 bis 6), weil der Aufruf mit dem geglaubten Wetter springt. Eine Meldung, die alle 15 s kippt, ist schlechter als der Widerspruch; deshalb folgt der Standard der stabilen Meldung.
* **Nicht berührt:** `strategy.compound` und `forecast` (KI-Entscheidung, Grudges, Rivalitäten), die Stoppregeln (keine Pflicht), Zeiten, Pace, `game.project`. Die Abweichung des Aufrufs von Sekunde zu Sekunde bleibt (O-68).
* **Grenzen:** Die Messung steuert den Menschen mit der Autoplay-KI, ohne Stopp; wie die Meldung auf dem Bildschirm aussieht, prüft `tests/hud_tactics.lua` im Modell, nicht in der Engine (O-70). Wettersaat = Rennsaat; die Wetterläufe sind die der Szenarien im Namen. Die Vorrennwahl wurde nur mit dem Autoplay, nicht mit einem Gamepad in der Engine geprüft (die Kantenlogik prüft `tests/grid_tyre_input.lua`).

### 13.7 Repros

```text
python3 tools/validation/run_lua.py tests/pit_advice.lua                                                     # das Gate, rund 2 s
python3 tools/validation/run_lua.py tools/validation/pit_advice_probe.lua grid iron_chorus rain_front          # PA GRID, rund 1 min
python3 tools/validation/run_lua.py tools/validation/pit_advice_probe.lua advice iron_chorus storm 2 wet 260   # PA ADVICE, rund 5 min
```

## 14. Undercut, Overcut und Verkehr nach Pitout (S5-18): Inventar, Messung, Befunde, Behebung

Start `c326d496`, Ziel: ob beide taktischen Wege (früh stoppen, lang fahren) in der richtigen Lage sinnvoll sind, ob die Entscheidung aus echten Werten kommt und ob veraltete oder doppelt gezählte Zeitgrößen in der Strategie stecken. Nur `game/core/pit/strategy.lua`, `rejoin.lua`, die Daten `pitstop.json` und das Stopp-Protokoll (`manager.open_log`) durften sich ändern; die allgemeine KI (Verkehr, Duelle, Grudges, Rivalitäten) nicht.

### 14.1 Inventar (aus dem Code)

* **Zeitverlust eines Stopps.** `rejoin.loss(session)`: der gelernte Wert dieses Rennens (`session.pit_stats.loss`), sonst der Wert der Strecke aus `tactics.pit_loss` (Standard `pit_loss_default`). Gelernt wird nach jedem Stopp (`manager.lua`, Merge): Gassenzeit minus dieselbe Strecke mit Rennpace, Gewicht `pit_loss_learn` 0,5, nur 3 bis 90 s.
* **Reifenpace.** `stint_cost`: je Runde `lap_time · 0,92 · L²` (`pace_quadratic`, L = Gripverlust durch Verschleiß, Schaden und unpassende Sorte), die Straße der Runde k aus der geglaubten Prognose (`forecast.perceive`, nach Temperament gewichtet).
* **Entscheidungspunkte.** `strategy.evaluate`: `advantage = stay − pit_cost`, dazu Undercut (`UNDERCUT`), Overcut (`OVERCUT`), Cover (`COVER`), Strafe für die Streckenposition (`TRACK POSITION`), Schaden (`DAMAGE`), Warten (`NOT YET`, der gleiche Stopp wäre später billiger). Sie fragt nur ein langsamer Takt (`think`, Stempel aus Runde, Wetterschlüssel, Schadenszahl, Länge von `pit_log`, 10-s-Scheibe).
* **Wetterprognose.** `make_road`: Runde 1 ist die Straße unter dem Kart (`kart.road_gameplay`), spätere Runden die geglaubte Prognose. `M.compound` wählt die Sorte für den Rest des Rennens.
* **Verkehr nach dem Pitout.** `rejoin.estimate` zählt die Fahrer, deren Abstand zum Wiedereinfädelpunkt kleiner als `traffic_window` (2,5 s) ist; sie kosten `traffic_cost` (0,9 s) je Fahrer. Die Gasse selbst (Warteschlange) kostet `queue_cost` je Bucht zu wenig. Die beiden sind getrennte Posten in `overhead`.
* **Enge Zielabstände.** `left<1,25` oder Warm-Up: keine Entscheidung (die letzte Runde gehört der Strecke); sonst gilt der Margin `decision_margin + margin_patience·Geduld − …` (Schaden: 0).

### 14.2 Gemessen: was ein Stopp wirklich kostet

`tools/validation/pit_tactics_probe.lua loss` (echte Sitzung, zwölf Fahrer, Autoplay, KI-Strategie aus, drei gestaffelte Einzelstopps in den Runden 2 bis 4; 21 Stopps auf 5 Strecken, Rennsaat 731 und 977; Rohzeilen: `baseline/S5-18-pit-tactics-probe.txt`):

| Strecke | Stopps | Verlust der Gasse (gemessen, s) | Wert vorher (s) | Wert nachher (s) |
|---|---|---|---|---|
| Iron Chorus | 4 | 12,8 bis 14,1 (Mittel 13,7) | 24,0 | 14,0 |
| Razorline Riot | 6 | 14,0 bis 16,0 (15,0) | 29,0 | 15,0 |
| Cathedral of Ash | 2 | 15,1 bis 15,3 (15,2) | 30,0 | 15,0 |
| Machine Reign | 6 | 13,2 bis 14,3 (13,9) | 28,0 | 14,0 |
| Frostfire Run | 3 | 14,4 bis 14,6 (14,5) | 28,0 | 14,5 |

* Alle 21: Mittel **14,4 s**, Spanne 12,8 bis 16,0 s; Wartezeit auf eine Bucht und Haltezeit der Crew in diesen Einzelstopps 0 s (die Gasse war frei, das ist der Fall dieser Messung, nicht der der ganzen Läufe).
* Der Verlust, der in den Rundenzeiten wirklich ankommt (Boxenrunde gegen den Median der Nicht-Stopper, abzüglich der eigenen Vorrunde): Mittel 14,8 s (9,0 bis 21,3, die Streuung ist die der Rennen); mit der Folgerunde zusammen 12,6 s im Mittel (frische Reifen holen auf). Gassenmessung und Rundenzeiten stimmen also im Mittel überein.
* **Der Glaube der Strategie war zu hoch**, bis der Fahrer gestoppt hatte: erster Stopp +12,8 s (+9,9 bis +14,7) über dem gemessenen Wert, zweiter +7,5 s, dritter +5,1 s (das Lernen mit Gewicht 0,5 holt es nach, aber nicht vor dem ersten Stopp, der am häufigsten entscheidet).

### 14.3 Gemessen: ganze Rennen vorher/nachher (Wertetausch allein)

Dasselbe Rennen (Saat, Wetter `stable_clear`) mit den alten Werten (24 bis 30 s, per Ersatz im Probe) und mit den neuen. Gemessen wird: wie viele Plätze der Fahrer nach dem Merge hielt (20 s danach) gegen die Plätze, die die Strategie beim Stopp (`expected_loss` aus `rejoin.estimate`) vorhergesagt hatte.

| Rennen (5 Strecken × 2 Saaten × 9 und 11 Runden = 20) | vorher (24–30 s) | nachher (14–15 s) |
|---|---|---|
| Stopps | 162 | 178 |
| mittlerer Fehler (vorhergesagt minus beobachtet, Plätze) | +0,18 | +0,07 |
| mittlerer Betrag des Fehlers | 0,49 | **0,34** |
| Stopps mit Fehler ≥ 3 Plätze | 25 | **19** |
| Median der Zielzeit je Rennen (nachher minus vorher) | | **−0,8 s** im Mittel (9 schneller, 5 langsamer, 6 gleich) |
| Stoppgründe bei 9 / 11 Runden | TYRES 26 / 48, UNDERCUT 25 / 28, COVER 6 / 12, DAMAGE 5 / 12 | TYRES 38 / 49, UNDERCUT 24 / 26, COVER 8 / 17, DAMAGE 6 / 10 |
| Streuung der Stopprunden (Standardabweichung, Rennen mit ≥ 3 Stopps) | 0,78 / 0,89 | 0,79 / 0,99 |
| verschiedene Stopprunden je Rennen | 3,5 / 3,3 | 3,4 / 3,1 |

Kurze Rennen (5 und 7 Runden, 10 + 10 Rennen mit alten und neuen Werten): 5 Runden 0 → 4 Stopps (in 3 von 10 Rennen; 2 `DAMAGE`, 2 `TYRES`); 7 Runden 20 → 28 Stopps (`TYRES` 8 → 18, `UNDERCUT` 7 → 6, `DAMAGE` 4 → 4, `COVER` 1 → 0). Zielzeit im Mittel −0,8 s (5 schneller, 2 langsamer, 13 gleich). Das ist die gewollte Folge eines billigeren, richtig gerechneten Stopps; er ist aber **eine Änderung der Stopphäufigkeit in 7-Runden-Rennen** und steht deshalb als Entscheidung in O-73 (Rücknahme: die sechs Zahlen in `pitstop.json`).

### 14.4 Konstruierte Startlagen (Gate `tests/pit_tactics.lua`, 48 Assertions)

* **Früh stoppen lohnt** (abgenutzter Satz 0,20, Runde 3 von 9): Stopp, Grund `TYRES`, Vorteil über dem Margin. **Lang fahren lohnt** (brauchbarer Satz 0,45, Runde 7 von 9): bleibt draußen. Die Schwelle, ab der ein Stopp sich lohnt, liegt bei 11 Runden früh (Runde 2) höher als spät (Runde 8): ein Satz, der früh noch gewechselt würde, trägt spät bis zur Flagge.
* **Freier gegen besetzter Ausgang** als eigener Faktor: derselbe Stopp des Führenden mit dichtem Feld (Fahrer um den Wiedereinfädelpunkt) gegen gestrecktes Feld: der gesamte Kostenunterschied ist genau `Anzahl · traffic_cost`, das Bleiben draußen ist in beiden gleich (der Verkehr wird einmal gezählt, am Stopp).
* **Undercut:** ein abgenutzter Rivale direkt vor dem Fahrer (< `undercut_gap`) erhöht den Vorteil des Stopps gegenüber einem frischen Rivalen; ein gleich abgenutzter Rivale außerhalb von `undercut_gap` ändert nichts (Differenz 0).
* **Overcut:** steht der Rivale davor schon in der Bucht, sinkt der Vorteil des Stopps (der Fahrer behält die Position, wenn er draußen bleibt). Das wirkt über die Lückentabelle (`rejoin.gaps`: ein Fahrer in der Gasse schuldet noch seinen Anteil des Stopps), nicht über den Overcut-Zweig (O-72).
* **Wettersprung während des Stints:** die Straße unter dem trockenen Satz wird nass: Bleiben wird teurer, der Stopp wertvoller.
* **Kein Zeitgewinn durch den Zustandswechsel:** die Restschuld des Fahrers in der Gasse (`owed`) fällt von allem (Anfahrt/Warten) über den Service zu Release, Exit, Merge bis 0 und liegt immer zwischen 0 und 1; ein Stopp kostet immer Zeit.
* **Protokoll:** der Datensatz eines Stopps der KI enthält Grund, Vorteil, Margin, Kosten des Bleibens und des Stopps sowie den geglaubten Verlust (`plan_*`); der Datensatz eines Menschen enthält keinen Plan.

### 14.5 Befunde und Behebung

* **S5-18-1 (veraltete Zeitgröße).** Der Strecken-Verlust in `tactics.pit_loss` (24 bis 30 s) war aus der Zeit vor der Gasse von S5-15/S5-16 geschätzt; gemessen sind 12,8 bis 16,0 s. Bis zum zweiten Stopp lag der Glaube 10 bis 15 s zu hoch; Stopps wurden zu spät oder gar nicht erwogen, und die vorhergesagte Platzfolge war schlechter (14.3). *Behebung:* `tactics.pit_loss` und `pit_loss_default` auf die gemessenen Werte (14.2), in `pitstop.json` und der erzeugten `pitstop.lua`. Die Lernregel bleibt unverändert.
* **S5-18-2 (nicht begründbare Entscheidung).** Das Stopp-Protokoll (`session.pit_log`) hatte nur den Grund (`reason`), nicht die Zahlen der Entscheidung (sie standen nur in `ai.plan`, überschrieben beim nächsten Takt). *Behebung:* `manager.open_log` übernimmt die Skalare des letzten Plans der KI (`plan_advantage`, `plan_margin`, `plan_stay`, `plan_cost`, `plan_loss`); kein zweites Protokoll.
* **Geprüft und nicht geändert:**
  * **Overcut-Zweig tot (O-72).** `rejoin.neighbours` liefert nur Fahrer auf der Straße; der Zweig prüft, ob dieser Nachbar in der Gasse ist, und kann nie zutreffen. Die Wirkung, die er beschreibt, ist in der Lückentabelle schon enthalten (14.4); ihn zu beleben würde dieselbe Zeit zweimal zählen. Nicht angefasst, zur Entscheidung gemeldet.
  * **Straße für die Sortenwahl.** `strategy.compound` liest die Straße des Rennens, die Kosten die Straße unter dem Kart. Gemessen (`pit_tactics_probe.lua road`, 10 Rennläufe: Regenfront, Sturm, wechselhaft auf drei Strecken, Schneefront auf Frostfire; alle zwei Sekunden jede KI): die Wahl unterscheidet sich in 44 von 34 018 Proben (0,13 %; je Lauf 0 bis 0,5 %, nur in den drei Regenfronten), größter Nässeunterschied zwischen Rennstraße und Kartstraße 0,18. Kein Befund; der Lauf Frostfire wechselhaft ergab keine Zeile (Szenario dort nicht lauffähig), also 10 statt 11 Läufe.
  * **Nicht belebte Daten.** `overcut_out_lap`, `undercut_window`, `undercut_min_gain`, `rejoin_min_gain` stehen in `pitstop.json` und werden vom Code nicht gelesen (O-72).

### 14.6 Was nicht geändert wurde, Grenzen

* **Nicht berührt:** die allgemeine KI (Verkehr, Duelle, Grudges, Rivalitäten), `forecast`, die Stoppregeln, Zeiten, Pace, Tempo-Boni, `game.project`. Kein neues Verkehrsprogramm, keine Zeitgutschrift, kein Tempo für Gegner.
* **Messgrenzen:** Pit-Läufe ohne Engine (analytischer Boden); die Einzelstopps der Verlustmessung sind ohne Warteschlange (Wartezeit 0 s), der Wert für die Gasse bei Andrang bleibt der von S5-15/S5-16 (Warteschlange `queue_cost`, nicht neu vermessen). Die Streckenwerte sind Mittelwerte aus zwei Saaten auf vier Strecken und einer auf Cathedral/Frostfire; Wetterläufe der A/B-Matrix sind alle `stable_clear` (die Wetterwirkung auf die Entscheidung prüft das Gate konstruiert, nicht in ganzen Rennen: NOT MEASURED in ganzen Regenrennen mit dem neuen Wert).
* **Folge in 7-Runden-Rennen:** mehr verschleißbedingte Stopps (14.3), Entscheidung O-73; nicht Gemessenes O-74.

### 14.7 Repros

```text
python3 tools/validation/run_lua.py tests/pit_tactics.lua                                                    # das Gate, rund 1 s
python3 tools/validation/run_lua.py tools/validation/pit_tactics_probe.lua loss iron_chorus 731 7             # PT LOSS, rund 2 min
python3 tools/validation/run_lua.py tools/validation/pit_tactics_probe.lua race iron_chorus 731 11 stable_clear [Verlust]   # PT STOP / RACE SUMMARY, rund 10 min
python3 tools/validation/run_lua.py tools/validation/pit_tactics_probe.lua road machine_reign 731 7 rain_front   # PT ROAD, rund 5 min
```

## 15. Situative KI-Boxenstrategien (S5-19): Matrix, Bündel von Stopps, Wahrnehmungsfehler, Reifenwahl

Start `5f45ca41`. Ergebnis: **bereits erfüllt**, keine Änderung am Spiel (`git diff 5f45ca41 -- game` leer). Hinzu kommen eine Probe (`tools/validation/pit_strategy_probe.lua`) und ein Gate (`tests/pit_individual.lua`), die die Aussagen festhalten. Rohzeilen: `baseline/S5-19-pit-strategy-probe.txt`.

### 15.1 Inventar (aus dem Code)

* **Entscheidungsstelle.** `game/core/pit/strategy.lua` `evaluate` (Vorteil = Kosten des Bleibens minus Kosten des Stopps, plus Undercut/Cover/Schaden, minus Strafe der Streckenposition; Stopp, wenn der Vorteil den Margin übersteigt) und `think` (langsamer Takt). `game/core/ai/pit.lua` `decide` setzt nur die Anfrage; `manager.step` übergibt sie erst nahe der Einfahrt (`request_distance`), vorher bleibt der Plan gespeichert.
* **Was ein Fahrer von sich liefert.** `risk`, `patience`, `stubborn` (und `composure`) der aufgelösten Persönlichkeit, dazu die Wetterfertigkeit `weather.rain_skill` / `snow_skill`. Das Gate liest das mit einem Wächter nach: nichts anderes wird gelesen, nichts geschrieben.
* **Zufall im Pit-System.** Ein gesäter, je Fahrer und Runde fester Wahrnehmungsfehler (`wear_noise` 10 % auf den Gefühlsstand des Satzes, `gap_noise` auf die Lücken, `margin_noise` 2,2 s auf den Margin); keine Zufallszahl pro Tick, dieselbe Saat gibt dieselbe Entscheidung (Gate Abschnitt 2).
* **Protokoll der Gründe.** `session.pit_log` mit Grund und (seit S5-18) `plan_*`; `reason` ∈ {TYRES, UNDERCUT, COVER, WEATHER, DAMAGE}, gehaltene Gründe `NOT YET`, `STAY OUT`, `TRACK POSITION` stehen nur im Plan.

### 15.2 Die Matrix (72 Rennen, echte Sitzung, zwölf Fahrer, ohne Engine; 72 von 72 beendet)

Profile Encore (9 Runden) und Legendary Set (11), Saaten 731 und 741, Wettersaat im Namen der Zeile; Fahrer 1 bis 12 der Strecke; Reifen = Startsatz je `grid_tyres`; Schwierigkeit = das Profil; Rennlänge nach dem Profil.

| Teil | Rennen | Inhalt |
|---|---|---|
| konstantes Wetter | 20 | 5 Strecken × 2 Profile × 2 Saaten, `stable_clear` |
| Wetterwechsel | 36 | `rain_front` (4 Strecken), `unstable` (3), `snow_front` und `clearing_snow` (Frostfire) je 2 Profile × 2 Saaten |
| Schaden eines Fahrers | 10 | Encore, 5 Strecken × 2 Saaten, Satz von Fahrer 4 in Runde 2 auf Schaden 0,8 (im Probe, nicht im Spiel) |
| Warm-Up | 6 | 3 Runden, 5 Strecken `stable_clear` und Iron Chorus `rain_front` |

Stopps nach Grund (56 Rennen ohne Schadenseinspritzung und Warm-Up, 625 Stopps):

| | Rennen | Stopps | Fahrer mit Stopp (Mittel) | TYRES | UNDERCUT | COVER | WEATHER | DAMAGE |
|---|---|---|---|---|---|---|---|---|
| Encore, konstantes Wetter | 10 | 74 | 7,2 | 37 | 23 | 3 | 1 | 10 |
| Encore, Wetterwechsel | 18 | 181 | 9,3 | 57 | 43 | 14 | 48 | 19 |
| Legendary, konstantes Wetter | 10 | 108 | 10,3 | 60 | 25 | 15 | 0 | 8 |
| Legendary, Wetterwechsel | 18 | 262 | 10,9 | 82 | 44 | 24 | 72 | 40 |

* **Warm-Up (3 Runden): 0 Stopps in 6 von 6 Rennen** (kein Pflichtstopp; auch mit Regenwechsel).
* `WEATHER` erscheint fast nur bei Wetterwechsel (120 von 121), bei konstantem Wetter einmal (eine einzelne Schwelle der geglaubten Prognose).

### 15.3 Massenstopps: gemeinsame Ursache oder dieselbe Logik?

Ein Bündel = mindestens vier Stopps mit höchstens 5 s Abstand von Eintritt zu Eintritt.

* **45 Bündel in 56 Rennen**, darin 283 von 625 Stopps (45 %), größtes Bündel 11 Fahrer, Dauer vom ersten bis zum letzten Eintritt im Mittel 9,3 s (größte 22,9 s). **Alle 45 liegen in einer Runde** (die Einfahrt liegt an der Start-/Ziellinie, der Pulk erreicht sie zusammen; die Anfrage wird erst nahe der Einfahrt gestellt).
* **Es ist nicht dieselbe Logik:** in einem Bündel liegt der Vorteil der Fahrer im Mittel **12,3 s** auseinander, der Margin 3,5 s, der Stand des Satzes 0,12, und 83 % der Fahrer im Bündel haben verschiedene Temperamente. Die Gründe sind gemischt (TYRES 107, UNDERCUT 71, WEATHER 69, COVER 30, DAMAGE 6): `WEATHER` und `DAMAGE` sind gemeinsame Ursachen (ein Wetterschlüssel, ein Schaden), `TYRES` gemeinsamer Verschleiß im Pulk, `UNDERCUT`/`COVER` die Antwort auf den Stopp des Nachbarn (der Stempel von `think` enthält die Länge von `pit_log`).
* **Ohne Wahrnehmungsfehler** (`wear_noise`, `gap_noise`, `margin_noise` auf 0, 13 Rennen gepaart): die Bündel bleiben (größtes 5,2 statt 4,7), die Stopprunden streuen ähnlich (Standardabweichung 0,87 statt 0,83), verschiedene Stopprunden 3,0 statt 3,4. In 128 von 156 Fahrer-Rennen sind die Stopprunden identisch; wo der erste Stopp abweicht, um 0,73 Runden. **Die Streuung kommt zum größten Teil aus Verschleiß, Lage und Temperament, der gesäte Fehler fügt etwa 0,4 Rundenklassen hinzu.**
* **Kosten des Bündels:** Aufenthalt in der Gasse (Eintritt bis Merge) bei Einzelstopps 26,6 s, in Bündeln von 2 bis 3 Fahrern 28,1 s, von 4 bis 6 28,8 s, von 7 und mehr 27,0 s (Mittel; größter Wert 38,5 s). Die Gasse verarbeitet ein Bündel mit rund 1 bis 2 s Mehraufenthalt; die Kosten der Warteschlange in der Entscheidung (`queue_cost`) sind eher zu hoch als zu niedrig angesetzt (kein Befund).

### 15.4 Reifenschaden eines Fahrers gegen unbeschädigte Konkurrenten

* **10 von 10:** der Fahrer mit eingespritztem Schaden (Satz 0,8 in Runde 2) fährt in Runde 3 mit Grund `DAMAGE` in die Gasse; ohne Einspritzung stoppt derselbe Fahrer in denselben Rennen in 5 von 10 Fällen später aus `TYRES`/`UNDERCUT` (Runde 3 bis 5), in einem aus natürlichem Schaden (Runde 2) und in 4 gar nicht.
* **Die anderen elf:** in der Gesamtrennung sind ihre Stopps in 5 von 10 Rennen bis zum Schadensstopp gleich, sonst verschieden (z. B. Iron Chorus 731: 0 gegen 1 Stopp vor dem Schadensstopp). Das ist die Physik des Rennens (ein langsamer Kart im Pulk ändert Lücken und Abstände), nicht das Ergebnis eines Eingriffs in die Strategie der anderen. Die Entscheidungsebene ist deshalb konstruiert geprüft (Gate Abschnitt 3): der Schaden von Fahrer 4 ändert die Entscheidung keines Fahrers außer seiner Nachbarn 3 und 5 (mindestens 9 von 11 unverändert, genau dieselben Zahlen).

### 15.5 Reifenwahl und Wetterprognose

36 Wetterrennen, 443 Stopps; die Sorte gegen die Straße der 130 s nach dem Merge (Gripzahl `tyres.fit` über die Straße der Rennstrecke, alle 2 s). Bedauern = bestmögliche Sorte im Nachhinein minus die montierte; zum Vergleich die Sorte, die die Straße im Moment des Stopps verlangt hätte („Straße jetzt“, das ist die Meldung des Beraters aus S5-17).

| Szenario | Stopps | Bedauern montiert | Bedauern Straße jetzt | montierte Sorte ≠ Straße jetzt |
|---|---|---|---|---|
| `rain_front` | 199 | 0,025 | 0,017 | 136 |
| `unstable` | 125 | 0,001 | 0,011 | 21 |
| `snow_front` | 61 | 0,005 | 0,025 | 41 |
| `clearing_snow` | 58 | 0,029 | 0,027 | 14 |
| alle | 443 | 0,016 | 0,018 | 212 |

* Gesamt ist die Wahl nach der geglaubten Prognose **nicht schlechter** als die nach der Straße jetzt (0,016 gegen 0,018); sie ist deutlich besser bei Schnee und im wechselhaften Wetter, im Regenfront-Szenario etwas schlechter. Bei Stopps mit Grund `WEATHER` 0,017 gegen 0,027.
* **14 von 443 Stopps (3,2 %)** haben ein Bedauern ≥ 0,1: alle in `rain_front`, Regenreifen bei trockener Straße; der Regen kam in den 130 s noch nicht (in einem Stint von mehreren Runden kann er danach trotzdem passen). Davon fünf mit Grund `DAMAGE` (der Stopp ist aus Schaden, die Sorte aus der Prognose). Das ist die dokumentierte Wette („falsche Überzeugungen sind möglich“, `docs/pit-strategy.md`), nicht ein Fehler der Rechnung.

### 15.6 Befund und Einordnung der Abnahmekriterien

* **Erklärbare Stopps und Reifenwahl:** jeder Stopp trägt Grund und Zahlen (`plan_*`, S5-18); Gate Abschnitt 7: Grund ∈ benannte Ursachen, `pit` = Vorteil über Margin und kein gehaltener Grund.
* **Unterschiede nur aus tatsächlichen Ursachen:** Temperament (drei Zahlen, gelesen), Satz, Lücken, Wetterglaube, ein gesäter Wahrnehmungsfehler, dessen Band das Gate begrenzt (höchstens der Wert eines Fehlgefühls von 10 % am Satz, Margin höchstens `margin_noise`); kein Tick-Zufall; keine erzwungene Varianz.
* **Allgemeine KI unberührt:** `git diff 5f45ca41 -- game` leer; das Gate liest nur `risk`, `patience`, `stubborn`, `composure` und die Wetterfertigkeit und schreibt nichts (Wächter, Mutationen rot).
* **Befund: keiner.** Die Matrix zeigt keine fehlerhafte identische Logik, keine Entscheidung ohne Ursache, keine Stopps in Warm-Up. Aufgefallen und nicht geändert: die Bündel an der Einfahrt (15.3, Gasse verkraftet sie), die Wette auf die Prognose (15.5).

### 15.7 Grenzen

Analytischer Boden, keine Engine; Saaten 731/741 und je eine Wettersaat je Szenario; das Fenster des Bedauerns ist 130 s (ein Stint, der Regen erst später erreicht, wird als falsch gezählt); die Bündel werden nach Eintrittszeit gezählt (nicht nach Anfragezeit; `asked_before_entry` ist leer, weil der Plan beim Anfragen verbraucht wird); ein Mensch im Feld, ein Gamepad und die Engine nicht geprüft (NOT TESTED); der Schaden ist eine Einspritzung im Probe, die echten Schadensstopps (collision, rough ground, track hazard) sind in den 56 Rennen enthalten.

### 15.8 Repros

```text
python3 tools/validation/run_lua.py tests/pit_individual.lua                                                              # das Gate, rund 1 s
python3 tools/validation/run_lua.py tools/validation/pit_strategy_probe.lua fleet encore machine_reign 731 11 stable_clear   # PS STOP / DRIVER / RACE, rund 8 min
python3 tools/validation/run_lua.py tools/validation/pit_strategy_probe.lua fleet encore iron_chorus 731 21 rain_front nonoise  # ohne Wahrnehmungsfehler
python3 tools/validation/run_lua.py tools/validation/pit_strategy_probe.lua fleet encore razorline_riot 731 11 stable_clear damage  # Schaden an Fahrer 4
```

## 16. S5-28: Strategiefolgen für 3 / 5 / 7 Runden (Messung, keine Änderung)

Start `4791f92a`. Ergebnis: **bereits erfüllt**, kein Reifen-, Strategie- oder Boxenwert geändert (`git diff 4791f92a -- game` leer). Rohdaten `baseline/S5-28-rounds-raw.txt` (95 Rennen), Auswertung `baseline/S5-28-rounds-report.txt`, Beschreibung in `05-difficulty-balance.md` §11. Rennen wie in `05`: echte Laufzeit und KI, zwölf Fahrer, Slot 1 Autopilot (stoppt nie), Reifen: Wahl der Fahrer.

| Profil | Fahrer-Rennen mit Stopp | Satz am Ziel ohne Stopp (Median / schlechtester) | Verlust ohne Stopp (Summe Runden 2..N, Median je Strecke) | Stopprunde gegen vorige (Median, nur Strecken mit mehreren Stopps) |
|---|---|---|---|---|
| Warm-Up (3) | 0 von 180 | 0,685 / 0,444 | 1,5 bis 5,2 s | kein Stopp |
| Opening Act (5) | 3 von 180 (Cathedral Circuit 2, Frostfire Run 1) | 0,437 / 0,156 | 7,0 bis 16,0 s | Cathedral Circuit +13,6 s (zwei Stopps) |
| Headliner (7) | 37 von 180 (1 / 1 / 15 / 9 / 11 je Strecke) | 0,218 / 0,000 | 21,2 bis 41,5 s | +14,8 / +16,2 / +10,1 s (Cathedral Circuit, Thunderforge, Frostfire Run) |

Was das für die Strategie heißt:

* **Warm-Up und Opening Act brauchen keinen Stopp** (kein Pflichttrigger, `§10.2`; der Satz verliert in drei Runden höchstens etwa 0,13 Haftung, in fünf Runden bei 16 von 177 unter 0,30). Das ist die zugängliche Einstiegsstufe; der Spieler muss den Boxenknopf nie benutzen.
* **Headliner ist die erste Stufe, in der der Stopp eine Taktikfrage ist:** Bleiben kostet 21 bis 42 s, ein Stopp +10 bis +16 s in der Stopprunde. Die KI wählt das nach `strategy.lua` (`§10.2`); auf Iron Chorus und Razorline Riot stoppt sie fast nie (je 1 von 36), obwohl der Verlust ohne Stopp dort 28,7 und 21,2 s ist. Ursache ist die ältere Reifenkurve im Strategiemodell (O-45, §5, §7), die der Inhaber am 2026-12-02 bis Sprint 8 belassen hat. Dieses Paket ändert sie nicht; die Zahlen oben sind die Eichgrundlage für Sprint 8.
* **Wetter in den kurzen Profilen:** Regen/Schnee kostet das Feld im Warm-Up +5,3 bis +12,2 s, im Opening Act +14,5 bis +26,9 s, im Headliner +18,0 bis +31,0 s (jeweils gegen trocken, gleiche Rennsaat). Gestoppt wird im Warm-Up und Opening Act im Wetter nicht (0 von 120 Fahrer-Rennen), im Headliner in 2 bis 16 von 24 je Strecke. Ob ein Mensch mit der Reifenwahl und den Hinweisen der HUD diese Entscheidung nachvollziehen kann, ist **NOT TESTED** (kein Mensch, keine Engine).

## 17. S5-29: Strategiefolgen für 9 / 11 Runden (Messung, keine Änderung)

Start `7d3fffc0`. Ergebnis: **bereits erfüllt**, kein Reifen-, Strategie- oder Boxenwert geändert (`git diff 7d3fffc0 -- game` leer). Rohdaten `baseline/S5-29-long-raw.txt` (130 Rennen), Auswertung `baseline/S5-29-long-report.txt`, Beschreibung in `05-difficulty-balance.md` §12.

| Profil | Fahrer-Rennen ohne / ein / zwei+ Stopps | stärkste Stopprunde (Anteil) | Satz am Ziel (Median, unter 0,30) | Stopp gegen Bleiben (Gegenversuch, beste Runde) | Termin ± 1 Runde |
|---|---|---|---|---|---|
| Encore (9) | 49 / 123 / 8 | 4 (45 %) | 0,254, 114 von 180 | −15,6 s (Iron Chorus), −41,2 s (Cathedral Circuit) | 0,4 bis 6,7 s |
| Legendary Set (11) | 7 / 159 / 14 | 5 (59 %) | 0,242, 111 von 180 | −36,8 s (Iron Chorus), −63,2 s (Cathedral Circuit) | 0,3 bis 11,4 s |

Was das für die Strategie heißt:

* **Es gibt keinen Pflichtstopp und keinen festen Stopptermin** (`§10.2`; Gate `tests/race_length.lua` 330 Assertions PASS). Die Bündelung der KI-Stopps um Runde 4 (Encore) und 5 (Legendary Set) folgt dem Verschleißoptimum (Satz 0,2 bis 0,5 beim Stopp), nicht einer Regel; ein Spieler, der eine Runde früher oder später stoppt, verliert nur Sekunden, zwei Runden daneben bis 21,5 s.
* **Die Boxengasse kostet je Strecke 23 bis 33 s (Anfrage bis Rückkehr, Median), gleich für Spieler und KI** (Iron Chorus 24, Razorline Riot 29/30, Cathedral Circuit 32/33); sie ist kein versteckter Reifenbonus.
* **Der Satz bricht nicht ab:** Zeitverlust je Runde gegen die eigene beste 2,3 s (Satz ab 0,5), 5,4 s (0,3 bis 0,5), 9,5 s (0,15 bis 0,3), 13 bis 16 s unter 0,15; WORN OUT wird in diesen Rennen nie zur Schadensursache.
* **Nicht verändert, offen ausgewiesen:** Encore auf Iron Chorus und Razorline Riot stoppt die KI nur in 13 von 36 Fahrer-Rennen, obwohl ein Stopp 13 bis 15 s gewinnt (O-122, Fortsetzung von O-117); im Encore-Schnee (Frostfire Run `heavy_snow`) erreichen 23 von 24 das Ziel auf einem verbrauchten Satz, ein zweiter Stopp kommt einmal vor (O-123). Beides hängt an der Strategiekurve `pace_quadratic` 0,92 (O-45, Inhaber: unverändert bis Sprint 8).
