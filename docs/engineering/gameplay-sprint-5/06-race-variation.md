# Sprint 5 — Natürliche Rennvariation (`06-race-variation.md`)

Stand: 2026-12-05, Paket **S5-31**, Start-Commit `ce33d12a`, Branch `0.2.0-alpha.1`. Paketstatus und Pflichtbericht: [`packages/S5-31.md`](packages/S5-31.md). **Ergebnis: bereits erfüllt, keine Spieländerung** (`git diff ce33d12a -- game game.project` leer). Die Rohdaten stehen in `baseline/S5-31-variation-*.txt`, die Auswertung in `baseline/S5-31-variation-report.txt`.

## 1. Ergebnis in Kürze

* **Gleiche Saat gleiches Rennen, verschiedene Saat verschiedenes Rennen.** 87 Rennen stehen in mehr als einer Rohdatei (S5-27, S5-28, S5-29, S5-31, in vier Paketen mit verschiedenem Stand des Messwerkzeugs gefahren): 0 abweichende Fingerabdrücke. In 295 Paaren verschiedener Saaten auf derselben Strecke: 0 gleiche Zielreihenfolgen, 0 gleiche Siegerzeiten (Grenze 1 ms), 0 gleiche Fingerabdrücke.
* **Die Streuung ist breit und ohne Dominanz.** Warm-Up: 4 bis 6 verschiedene Sieger in 6 Saaten je Strecke; Headliner trocken: 6 bis 7 in 8; Legendary Set: 3 in 3 auf allen fünf Strecken. Kein Fahrer gewinnt in den trockenen Profilen mehr als 27 % der Rennen (Legendary Set, 15 Rennen); in Wetterzellen mit 4 bis 8 Rennen werden einzelne Anteile größer (bis 38 %, 3 von 8), das ist bei dieser Zahl nicht von Zufall zu unterscheiden. Die Rangkorrelation der Zielreihenfolgen zweier Saaten liegt im Median zwischen −0,15 und +0,41, also bei Null: die Reihenfolge einer Saat sagt die einer anderen nicht voraus.
* **Die Variation kommt aus den vorhandenen Systemen.** Sie entsteht aus gesäten Strömen je Fahrer (Rennsaat plus Name des Fahrers), der Wettersaat, Startaufstellung, Verkehr, Abkürzungen und Sprüngen, Verschleiß, Schäden, Boxenentscheidungen und der Pack-Pace. Keine Mechanik würfelt Dramatik: das Gate `fairness_audit` prüft jetzt, dass kein Rennmodul `math.random` oder die Uhrzeit liest.
* **Ereignisse erklären wenig, die Pace viel.** Von 5 380 Überholungen in 35 Rennen liegt bei 41 % kein Ereignis in der Nähe (Tempo- und Linienunterschiede), 29 % bei Abkürzungen und Sprüngen, 14 % im Start, 9 % bei Kontakten, 5 % in der Boxengasse, 2 % bei Hindernissen oder Reifenschäden. Kontakt, Hindernis und Abkürzung kommen **nicht häufiger als bei zufälliger Lage** in die Nähe einer Überholung (Kontakt 11 % gegen 15 % Zufall); Zeitnähe belegt hier keine Ursache.
* **Boxenentscheidungen haben immer einen Grund.** 1 243 Stopps mit Protokoll (Headliner 188, Encore 447, Legendary Set 608): 0 ohne Grund, bei allen übertrifft der Plan-Vorteil den Spielraum (`plan_advantage` > `plan_margin`); die Gründe sind TYRES, DAMAGE, UNDERCUT, COVER, WEATHER. Warm-Up hat in 360 Fahrer-Rennen keinen Stopp, das ist durch das 3-Runden-Rennen gewollt (S5-28).
* **Alle zwölf Fahrer und die Rivalitäten arbeiten:** in allen 396 gelesenen Rennen kommen alle zwölf ins Ziel, und jeder der zwölf Fahrer erreicht in jedem trockenen Profil Podien (mindestens 4 in Warm-Up, 5 in Headliner, 2 in Encore, 1 in Legendary Set; zwei Fahrer ohne Sieg in 40 Headliner-Rennen, O-129). 31 von 35 Ereignisläufen haben Rivalitätsereignisse (Median 2 Stufenwechsel, 1 gelöst, 2 Paare).
* Eingeführt wurde **nichts**: nur Messwerkzeug (`variation_events_probe.lua`, `variation_report.py`), ein zusätzlicher Quelltext-Test im Gate und Dokumente.

## 2. Ist-Zustand: wo die Variation herkommt (reale Dateien)

| Quelle | Datei | Was sie variiert |
|---|---|---|
| gesäte Ströme je Fahrer | `game/core/ai/random.lua` (SplitMix64 in `core/weather/rng.lua`): Strom aus Rennsaat und **Name** des Fahrers, nie aus dem Startplatz; `M.choice(seed,key,lap,index)` ist eine reine Funktion der Koordinaten | Routenwahl je Runde, Fehler, Reaktionszeit, Boost-Zeitpunkt |
| Startaufstellung | `game/core/ai/random.lua` Schlüssel 0 (Mischen der Startplätze), `roster.entries` | Startplatz, erste Kurve |
| Wettersaat | `game/core/weather/rng.lua`, `weather/model.lua` | Wechselzeitpunkt und Stärke des Wetters |
| Persönlichkeiten und Fahrstufen | `game/content/foundation/ai.lua`, `difficulties.json` | Linie, Mut, Fehlerrate je Fahrer (nicht verändert) |
| Verschleiß, Schäden, Boxenstrategie | `game/core/pit/{tyres,damage,strategy,manager}.lua` | Stoppzeitpunkt, Satzwahl |
| Abkürzungen, Sprünge, Hindernisse | `game/core/track/{routes,gimmicks}.lua`, `ai/special.lua` | Zeitgewinn, Risiko, Ausfall |
| Verkehr und Kontakt | `game/core/race/contact.lua`, `ai/traffic.lua` | Überholungen, Verlust |
| Pack-Pace | `game/core/ai/pace.lua` (bewusst, O-02, O-119) | Abstand im Feld |

Es gibt keinen weiteren Würfel: `grep` über `game/core/{race,ai,kart,pit,track,weather}` und `game/main/runtime.lua` findet kein `math.random`, kein `os.time`, kein `os.clock` (Quelltext-Test im Gate, 7.).

## 3. Datenbasis und Methode

Werkzeuge: `tools/validation/difficulty_matrix_probe.lua` (`DM`-Zeilen: Platz, Zeit, Startplatz, Stopps, Fehler, Kontakte; Rennen mit `slotai`, alle zwölf Karts gleich gefahren), neu `tools/validation/variation_events_probe.lua` (`VE`-Zeilen: jede Überholung mit Zeit und der Nähe von Ereignissen, Ereigniszähler, Rivalitätsereignisse, Rang am Rundenende), neu `tools/validation/variation_report.py` (alle Tabellen), `tests/test_variation_report.py` (9 Fälle). Echte Laufzeit, echte KI, zwölf Fahrer, analytischer Boden des Lap-Harness, **keine Engine, kein Mensch, kein Pad**.

| Block | Rennen | Inhalt |
|---|---|---|
| alle gelesenen Rennen | 396 verschiedene Rennen aus den Rohdaten von S5-27 bis S5-29 und den neuen Läufen dieses Pakets (Mehrfachvorkommen zusammengefasst) | 172 davon mit allen zwölf Karts gleich gefahren (`slot=ai`), nur diese zählen für Streuung und Dominanz |
| neue Saaten trocken | 55 | Warm-Up 6 Saaten (801 bis 806), Headliner 5 Saaten (801 bis 805), je fünf Strecken |
| neu mit Wetterwechsel | 24 | Headliner `rain_front` (Wettersaat 21; Cathedral Circuit, Iron Chorus, Machine Reign, Razorline Riot) und `snow_front` (Wettersaat 41; Frostfire Run), je 4 Saaten, dazu Wettersaaten 22 und 23 mit Rennsaat 801 auf Iron Chorus und Cathedral Circuit |
| Wiederholung | 4 | dieselben Rennen noch einmal (3 Warm-Up, 1 Headliner mit Regenfront) |
| Ereignisläufe | 35 | Headliner trocken 15, `rain_front`/`snow_front` 10, Warm-Up 10 (Saaten 801 bis 803 bzw. 801/802) |

Die Rennen der Pakete S5-27 bis S5-29 sind vor der Korrektur O-125 gefahren (S5-30); die Korrektur änderte 28 von 30 vergleichbaren Rennen nicht (05 §13.9), die neuen Rennen laufen mit ihr.

## 4. Gleiche Saat

* 87 Rennen kommen in mehreren Rohdateien vor, 0 mit abweichendem Fingerabdruck.
* 4 von 4 in diesem Paket wiederholten Rennen haben den Fingerabdruck des ersten Laufs (`1f3daea5`, `ea5a76d1`, `fa0cdc62`, `b151ed23`); in S5-30 achtmal dasselbe Rennen (`e56e5238`), in S5-29 30 von 30 gegen S5-27.
* Die Wettersaat allein ändert das Rennen: Rennsaat 801 mit den Wettersaaten 21, 22, 23 gibt auf Cathedral Circuit drei Sieger (rhythm_kaur, mika_blaze, kira_pulse, Zeiten 697,9 / 695,1 / 705,5 s, Rangkorrelation −0,20) und auf Iron Chorus einen Sieger (kira_pulse in allen drei, Zeiten 538,1 / 538,4 / 559,1 s, Rangkorrelation 0,47).

## 5. Verschiedene Saaten (Streuung, Auszug von `S5-31-variation-report.txt`)

| Profil | Wetter | Saaten je Strecke | verschiedene Sieger je Strecke | häufigster Sieger (größter Anteil) | verschiedene Podien | Streuung der Siegerzeit | Abstand 1.–2. (Median) | Rangkorrelation (Median) |
|---|---|---|---|---|---|---|---|---|
| Warm-Up | trocken | 6 | 4 bis 6 | 2 von 6 | 6 von 6 | 0,3 bis 1,6 % | 0,3 bis 0,7 s | −0,15 bis +0,18 |
| Headliner | trocken | 8 | 6 bis 7 | 2 von 8 | 8 von 8 | 0,5 bis 0,6 % | 0,9 bis 2,4 s | −0,14 bis +0,01 |
| Headliner | `rain_front` | 4 | 3 bis 4 | 2 von 4 | 4 von 4 | 0,2 bis 1,6 % | 0,2 bis 5,7 s | −0,14 bis +0,27 |
| Headliner | `snow_front` (Frostfire Run) | 4 | 2 | 3 von 4 (jax_monroe) | 4 von 4 | 1,6 % | 1,6 s | +0,21 |
| Encore | trocken | 3 | 2 bis 3 | 2 von 3 | 3 von 3 | 0,3 bis 0,6 % | 0,6 bis 5,8 s | −0,37 bis +0,41 |
| Legendary Set | trocken | 3 | 3 | 1 von 3 | 3 von 3 | 0,0 bis 0,7 % | 1,3 bis 5,3 s | −0,13 bis +0,15 |

Grenzen: drei bis acht Saaten je Zelle sind für Aussagen über Verteilungen klein; die Anteile sind Zählungen, keine Schätzer mit Fehlerband. Der kleinste Zählfehler: bei 8 Saaten ist ein Sieganteil von 25 % (2 von 8) von 8,3 % (Erwartung) nicht zu unterscheiden.

## 6. Dominanz, identische Ergebnisse, Fahrer

* **Keine identischen Ergebnisse.** 295 Paare verschiedener Saaten auf derselben Strecke: gleiche Zielreihenfolge 0, gleiche Siegerzeit (innerhalb 1 ms) 0, gleicher Fingerabdruck 0. Die erste Fassung der Auswertung markierte ein Paar (Cathedral Circuit 731 / 751, Siegerzeiten 683,052 und 683,049 s): verschiedene Sieger (mika_blaze, zoe_volt), ein Zufallstreffer bei einem Schritt von 16,7 ms; die Grenze wurde auf 1 ms gesetzt und das Paar so eingeordnet (kein Bug).
* **Keine Fahrerdominanz.** Mittlere Plätze: Warm-Up 5,50 bis 7,47, Headliner 6,05 bis 7,08 (Standardfehler eines Mittels bei 40 Rennen und Streuung 3,4: 0,54; die Spanne 1,03 liegt im Rauschen). Erklärte Platzvarianz durch den Fahrer: Warm-Up 3,1 % (Zufallsniveau 3,1 %), Headliner 0,6 % (2,3 %), `rain_front` 5,7 % (4,6 %), Encore 8,4 % (6,1 %), **Legendary Set 12,1 % (6,1 %)**, auf `wet_day` 23,6 % (11,6 %, nur 8 Rennen): nur auf den langen Rennen hebt sich ein Fahrereinfluss über das Rauschen (luca_moretti im Mittel auf 4,07, 9 Podien in 15 Rennen, kein Sieg), im Rahmen der Persönlichkeiten.
* **Siegeranteile:** größter Anteil eines Fahrers je trockenem Profil 15 % (Headliner, n = 40), 17 % (Warm-Up, n = 30), 20 % (Encore, n = 15), 27 % (Legendary Set, n = 15); die Erwartung ist 8,3 %, die Binomialstreuung bei n = 15 beträgt ±7 Prozentpunkte (eine Standardabweichung), 27 % liegt etwa 2,6 Standardabweichungen darüber für den besten von zwölf, das ist bei zwölf Fahrern nicht ungewöhnlich. **Zwei Fahrer (valen_koa, leo_cruz) gewinnen in 40 Headliner-Rennen nie** (je 3 % Zufallswahrscheinlichkeit, für zwei oder mehr von zwölf etwa 5,5 %); beide stehen auf dem Podium (8 und 5 Mal). Als O-129 vermerkt, keine Maßnahme.
* **Startplatz:** erklärt 3 bis 11 % der Platzvarianz (Zufallsniveau 2 bis 6 %); auf `wet_day` in Legendary Set 24 % (Zufall 11,6 %, nur 8 Rennen). Eine echte, wenn auch kleine Startplatz-Wirkung auf den langen Rennen (O-129).
* **Zwischenfälle** (Kontakte, Drehungen, Neustarts, Wände je Fahrer) erklären 0,0 bis 2,0 % des Platzes; Boxenstopps 0,0 bis 3,0 %.

## 7. Zuordnung der Änderungen im Rennverlauf zu Ereignissen

Die Probe erkennt eine Überholung, wenn zwei Nachbarn im Takt von 1 s den Platz tauschen und die nächsten zwei Takte getauscht bleiben (Gleichstände der Wertungszahl, die nur flackern, zählen nicht). Sie sucht davor das erste passende Ereignis: Start (erste 15 s), Boxengasse (Kart nicht im Zustand RACING), Neustart (8 s), Kontakt (5 s), Hindernis oder Reifenschaden (8 s), Abkürzung oder Sprung (8 s), sonst kein Ereignis in der Nähe.

| Profil | Wetter | Rennen | Überholungen je Rennen (Median) | Start | Box | Kontakt | Hindernis/Schaden | Abkürzung/Sprung | kein Ereignis |
|---|---|---|---|---|---|---|---|---|---|
| Warm-Up | trocken | 10 | 104 | 21 % | 0 % | 9 % | 2 % | 33 % | 35 % |
| Headliner | trocken | 15 | 175 | 13 % | 4 % | 9 % | 1 % | 30 % | 43 % |
| Headliner | `rain_front` | 8 | 172 | 13 % | 8 % | 9 % | 2 % | 22 % | 46 % |
| Headliner | `snow_front` | 2 | 220 | 9 % | 9 % | 7 % | 1 % | 42 % | 32 % |

**Zufallsvergleich** (Anteil der Überholungen mit einem Ereignis im Fenster gegen den Anteil, der zu erwarten wäre, lägen die Ereignisse beliebig im Rennen): Kontakt 12 % / 10 % (Warm-Up), 11 % / 15 % (Headliner trocken), 11 % / 15 % (`rain_front`); Hindernis oder Reifenschaden 5 % / 2 bis 3 %; Abkürzung oder Sprung 49 % / 36 % (Warm-Up), 42 % / 44 % (Headliner trocken), 32 % / 40 % (`rain_front`); Neustart 0 % / 0 % (2 Neustarts je 35 Rennen in der Probe, nie in der Nähe). **Nur Hindernis und Reifenschaden sowie die Abkürzungen im Warm-Up liegen über dem Zufall**, und dort wenig. Folge: einzelne Ereignisse (Kontakt, Ausfall, Sprung) sind selten der Grund für einen Platzwechsel; die Reihenfolge ändert sich vor allem durch dauernde Unterschiede im Tempo und in der Linie (Pack-Pace, Reifenzustand, Verkehr). Die Probe belegt Zeitnähe, nicht Ursache: der Anteil „Abkürzung oder Sprung“ ist eine Obergrenze dessen, was Abkürzungen verursachen, weil jedes Kart alle 45 s eine Route fährt und ein Fenster von 8 s allein deshalb in etwa 35 bis 45 % der Fälle eine trifft.

Grenzen: Neustarts (Respawns) sind in den Läufen selten (2 in 35 Rennen); Überholungen bei Gleichstand der Wertung (O-127) können als Überholung zählen, wenn der Tausch zwei Takte hält; 35 Rennen, nur Headliner und Warm-Up (Encore und Legendary Set: NOT TESTED mit der Ereignisprobe, die Auswertung der langen Rennen steht in 05 §12).

## 8. Strategie und Pit (monoton?)

| Profil | Wetter | Fahrer-Rennen | ohne Stopp | ein Stopp | zwei und mehr | Stopprunden (Median, kleinste bis größte) |
|---|---|---|---|---|---|---|
| Warm-Up | trocken | 360 | 360 | 0 | 0 | kein Stopp |
| Headliner | trocken | 480 | 381 | 99 | 0 | 2 (1 bis 5) |
| Headliner | `rain_front` | 240 | 139 | 101 | 0 | 3 (1 bis 5) |
| Headliner | `snow_front` | 48 | 23 | 25 | 0 | 3 (1 bis 4) |
| Encore | trocken | 180 | 49 | 123 | 8 | 4 (1 bis 7) |
| Legendary Set | trocken | 180 | 7 | 159 | 14 | 5 (1 bis 8) |

* **Warm-Up ist monoton, und das ist richtig:** 3 Runden, der Satz hält, kein Stopp lohnt sich (S5-28, 05 §11); 25 von 30 Rennen teilen ihr (leeres) Stoppmuster mit einem anderen Rennen derselben Strecke. Keine Ursache aus Pit- oder Verschleißdaten zu beheben.
* **Headliner trocken:** 21 % der Fahrer-Rennen mit Stopp, die Stopprunde streut 1 bis 5, 7 von 40 Rennen wiederholen das Stoppmuster eines anderen. Die Wahl hängt am Zustand des Satzes und an Schäden (Schaden > 0 beim Stopp in 54 von 62 Stopps).
* **Gründe** (alle Stopps mit Protokoll, `reason` aus dem Plan der KI): Headliner trocken TYRES 42, DAMAGE 13, UNDERCUT 6, COVER 1; `rain_front` WEATHER 51, UNDERCUT 20, TYRES 19, DAMAGE 7, COVER 4; `snow_front` WEATHER 10, TYRES 10, UNDERCUT 4, COVER 1; bei Encore und Legendary Set stehen alle Zeilen im Bericht. **0 Stopps ohne Grund.** Wechsel auf Nass oder Schnee kommt nur bei Wetterwechsel vor (64 in `rain_front`, 11 in `snow_front`, 0 trocken).
* Die in S5-28/29 gefundenen Strategiegrenzen (Encore auf Iron Chorus und Razorline Riot stoppt selten, O-117/O-122; Encore `heavy_snow`, O-123) bleiben als Strategiekurven-Thema für Sprint 8 offen und sind **nicht** neu bewertet.

## 9. Wetterwechsel gegen trocken

Siegerzeit gegen trocken (Median, Headliner): Iron Chorus +20,9 s, Razorline Riot +23,5 s, Cathedral Circuit +15,1 s, Machine Reign +17,4 s, Frostfire Run (Schneefront) +30,0 s. Verschiedene Sieger in 4 Saaten: 3 bis 4 (Frostfire 2); Fahrer mit Stopp 7 bis 41 von 48 bis 72 (Machine Reign 39 von 48). Die Regenfront löst Stopps aus WEATHER aus und mischt die Reihenfolge (Abstand 1.–2. 0,2 bis 5,7 s) ohne einen Sieger zu bevorzugen.

## 10. Rivalitäten und die zwölf Fahrer

* 31 von 35 Ereignisläufen haben Rivalitätsereignisse (`rivalry_change`, `rivalry_resolved`), im Median 2 Stufenwechsel (88 aufwärts, 0 abwärts in den 35 Rennen), 1 gelöst, 2 beteiligte Paare. Alle zwölf Fahrer erscheinen mit Zielzeit (12 von 12 in 396 von 396 gelesenen Rennen).
* Die Rivalitäts- und Gegner-Module sind nicht verändert; ihre Gates (`rivalry`, `competitive_ai`, `ai_calibration`, `ai_random`, `revenge`) laufen im Gate (PASS).

## 11. Negativfälle

| Fall | Prüfung | Ergebnis |
|---|---|---|
| keine eingeführte Zufallsmechanik | Quelltext-Test in `tests/fairness_audit.lua` (205 Prüfungen): kein `math.random`, `os.time`, `os.clock`, `os.date` in `game/core/{race,ai,kart,pit,track,weather}` und `runtime.lua` | PASS |
| gleiche Saat = gleiches Rennen | 87 Wiederholungen, 4 neue Wiederholungen, S5-30 8× | 0 Abweichungen |
| kein erzwungener Crash, keine künstliche Überholung, kein Foto-Finish | Quelltext-Tests aus S5-30 (kein Schreiber der Zielzeit außer `race/manager.lua`, kein Kartskalen-Schreiber außer der Liste) | PASS |
| Rennende ohne Positionsmanipulation | S5-30: Platz = Reihenfolge der Zielzeiten in 996 von 996 Fahrer-Rennen | PASS |
| alle 12 Fahrer, Rivalitäten | siehe 10. | PASS (Proben), Mensch NOT TESTED |

## 12. Vergleich mit der Abnahme

| Abnahmekriterium | Befund | Beleg |
|---|---|---|
| Variation statistisch bzw. durch Ereignislog begründbar | **erfüllt**: 172 Rennen mit 12 gleich gefahrenen Karts, 295 Saatenpaare ohne Gleichheit, 35 Ereignisläufe mit 5 380 zugeordneten Überholungen; die Variation ist überwiegend Tempo und Linie, nicht einzelne Ereignisse | 5 bis 7 |
| keine eingeführte Random-Drama-Mechanik | **erfüllt** (nichts eingeführt; Test im Gate) | 2, 11 |
| vorhandenes Racing bleibt konsistent | **erfüllt** (kein Spielcode, Integrität aus S5-30) | Paket |

**Änderung:** keine. Es gibt keinen belegten Gameplay-Fehler, den dieses Paket zu beheben hätte (Schritt 5): keine identischen Ergebnisse, keine Dominanz, kein Stopp ohne Grund.

## 13. O-129 nachgemessen (90 zusätzliche Rennen, Saaten 811 bis 818 und 821 bis 825)

Zusätzlich gefahren: Headliner 8 Saaten, Encore 5, Legendary Set 5, je fünf Strecken, trocken, alle zwölf gleich gefahren; damit 262 gleich gefahrene Rennen (Headliner trocken 80, Encore trocken 40, Legendary Set trocken 40, Warm-Up 30). Rohdaten `baseline/S5-31-o129-raw.txt`, neue Tabellen „Fahrer gegen Zufall“ und „Startplatz gegen Platz“ in `baseline/S5-31-variation-report.txt`.

* **Fahrer:** Test je Fahrer (Siege gegen 1 in 12, exakte Binomialschwänze, mittlerer Platz gegen 6,5, Schwelle 0,05 / 12 nach Bonferroni): **0 von 48 Fahrer-Profil-Paaren auffällig.** valen_koa gewinnt in 80 Headliner-Rennen 3 Mal (erwartet 6,7; P(höchstens 3) = 0,09), leo_cruz 5 Mal; beide mit 15 und 18 Podien. Die Beobachtung aus dem kleinen Lauf („zwei Fahrer gewinnen nie“) war Rauschen. Der größte Abstand im mittleren Platz: kira_pulse in Legendary Set +2,3 Standardfehler (7,78), mika_blaze −2,2 (5,33), beide unter der Schwelle.
* **Startplatz:** schwache, aber echte Wirkung. Rangkorrelation Startplatz zu Platz: Warm-Up +0,15, Headliner trocken +0,08, Headliner Regenfront +0,18, Encore trocken +0,05, Legendary Set trocken +0,16 (Zufallsstreuung ±0,03 bis ±0,05; in den Wetterzellen mit 8 Rennen alles im Rauschen). Mittlerer Platz der Startplätze 1 bis 4 gegen 9 bis 12: Legendary Set 5,5 gegen 7,1; Headliner 6,1 gegen 6,9; Encore 6,2 gegen 6,6. Ein Platz auf dem Raster ist also etwa 0,05 bis 0,16 Plätze im Ziel wert.
* **Entscheidung: keine Änderung.** Ein Vorteil für die vordere Startreihe ist bei einem Rennspiel mit Verkehr und kostspieligen Überholungen natürlich und gewollt; er ist klein (höchstens 1,6 Plätze im Mittel zwischen vorderen und hinteren vier Startplätzen, gegen eine Streuung der Plätze von rund 3,4), und die Startaufstellung wird je Saat zufällig gemischt, nicht nach Leistung vergeben. Jeder Eingriff (Pack-Pace, Startfenster, Verkehr) würde geschützte KI- und Pace-Systeme berühren und die kalibrierten Profile (S5-27 bis S5-29) verschieben, ohne einen Fehler zu beheben. Persönlichkeiten bleiben unverändert.
* **Grenzen:** Wetterzellen haben weiter nur 8 Rennen (Encore, Legendary Set `rain_front`, `wet_day`) bzw. 2 bis 4 (Schnee, aufklarender Regen); Aussagen dort sind **NOT MEASURED** über das Rauschen hinaus. Kein Mensch, keine Engine.

## 14. Offen

* **O-129 geprüft und geschlossen, keine Spieländerung** (siehe 13).
* **O-130 NOT TESTED:** Variation mit **Mensch** und **Gamepad**, **Engine** (Wiederholbarkeit in der Engine ist in S5-03 für Zielzeiten gezeigt, Bahn auf Zentimeter nicht), Ereignisläufe für Encore und Legendary Set, Co-op.
