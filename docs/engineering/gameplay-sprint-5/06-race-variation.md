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

## 15. S5-32: Foto-Finish und Ergebnisintegrität (Finish-Testfälle)

Stand: 2026-12-05, Paket **S5-32**, Start-Commit `bac7c332`. **Ergebnis: Klassifikation, Zeiten und Plätze bereits korrekt; zwei kleine Korrekturen am Riff-Rewind-Detektor (O-131, O-132, §15.3) in `game/core/rewind/detect.lua`, `game.project` unverändert.** Paketstatus: [`packages/S5-32.md`](packages/S5-32.md); Rohdaten `baseline/S5-32-finish-raw.txt`, Auswertung `baseline/S5-32-finish-report.txt`.

### 15.1 Ist-Zustand (belegt am Code)

| Stufe | Datei | Verhalten |
|---|---|---|
| Ziellinien-Erkennung | `game/core/race/manager.lua` `progress` (Zeilen 51 bis 84) | Der Gate-Durchgang wird als Bruchteil des Schritts aus der Strecke zwischen zwei Tick-Positionen bestimmt (`query.crossed`). Zielzeit = `race.elapsed - step_dt * (1 - fraction)`: **zwischen den Ticks interpoliert**, nicht auf 1/60 s gerastert (0 von 1 020 Zeiten fielen auf das Raster). Der Zieleinlauf zählt beim Durchgang der letzten Runde; ein Fahrer, der schon `finished` ist, wird nicht noch einmal gewertet (`if ... d.finished then return`). |
| Sortierregel | `manager.lua` Zeilen 73 bis 77 | `finish_order` wird nach `finish_time` sortiert, bei exakt gleicher Zeit gewinnt die **niedrigere Fahrer-ID** (`ta==tb and a<b`); danach `position = Index`. Mehrere Karts im selben Tick werden erst nach ihren Bruchteilen sortiert. |
| Ergebniszeilen | `game/core/results/standings.lua` `snapshot` | `total_time = finish_time`, `position = d.position`, Status `finished` nur bei `d.finished`. |
| Knappe-Läufe-Grenze | `game/core/rewind/config.lua` | `photo_seconds = .05`, `close_finish_seconds = .4`, beide **strikt** (`gap<limit`); eine Konfiguration, keine zweite. |
| Detektor | `game/core/rewind/detect.lua` `step` (Zeilen 58 bis 70) | Beim Einlauf eines Fahrers (`d.finished and not r.finish[i]`) wird jeder andere Fahrer mit gesetzter Zielzeit verglichen; Abstand unter `photo_seconds` gibt `photo`, unter `close_finish_seconds` gibt `finish`. Der Fokus ist der Mensch, sonst der gerade einlaufende Fahrer. |
| Aufnahme | `game/core/rewind/recorder.lua` `event` | Mindestwert 55, höchstens 6 Clips, 2 je Art, ein Clip je überlappendem Zeitfenster (der stärkere gewinnt), `finish` schließt den Schnitt. |
| Ergebnisseite | `game/ui/championship/close_finish.lua` | Liest nur die klassifizierten Zeilen und dieselben zwei Grenzen und Beschriftungen, nur die zwei Podiumskämpfe (1. gegen 2., 2. gegen 3.); ein Foto-Finish geht vor einem knappen. |
| Neustart | `game/main/bootstrap.script` `restart` | verwirft den Recorder der alten Sitzung (`recorder.discard`) und baut `runtime.new(...)`: neues Rennen, neuer Recorder, leeres `r.finish`/`r.cooldown`. `retry` in `game/main/shell.lua` ruft sie vor dem Start. |
| Abbruch | `game/app/rewind_flow.lua` `leaving` | Wer die Rewind-Seiten verlässt, verwirft den Recorder (`discard`); `close_finish.of` nimmt nur `finished`-Zeilen, ein Abbruch ohne Einläufe nennt keinen Foto-Finish. |

### 15.2 Testfälle und Ergebnis

**A. Deterministischer Test `tests/finish_integrity.lua` (62 Prüfungen, `./tools/validate`)**, echter `race/manager.lua`, `rewind/detect.lua`, `rewind/recorder.lua`, `results/standings.lua`, `close_finish.lua`; Zielzeiten durch exakte Gate-Durchgänge im Tick gesetzt (1/60 s, Zeit auf Bruchteile des Ticks genau):

| Fall | Erwartung | Ergebnis |
|---|---|---|
| 1 Zwei Fahrer 0,031 s auseinander | ein `photo`-Clip, Reihenfolge nach Zeit, Ergebnisseite nennt dasselbe Paar und die echte Lücke | PASS |
| 2 Grenzen ±2 ms um 0,05 und ±10 ms um 0,4 s; 2,5 s | Detektor und Ergebnisseite stimmen in der Art überein; über 0,4 s keine Aufrufe | PASS |
| 3 gleicher Tick (5 ms) und exakt gleiche Zeit | der frühere Bruchteil gewinnt; bei Gleichheit die niedrigere ID; „SAME FINISHING TIME“ ohne erfundene Lücke; ein Clip | PASS |
| 4 Mensch im Foto-Finish | Fokus ist der Mensch, ein Clip | PASS |
| 5 doppelter Einlauf | zweiter Gate-Durchgang eines Fertigen ändert weder Zeit, Runden, Gates noch `finish_order`; der Detektor legt nach dem Ziel keinen weiteren Eintrag an | PASS |
| 6 zwölf Fahrer 0,18 s auseinander, Kontakt und Neustart nahe der Linie | Plätze und Zeiten unverändert, mindestens ein Finish-Highlight, höchstens 6 Clips | PASS |
| 7 neue Sitzung; Abbruch ohne Einläufe | leeres Finish-Gedächtnis, kein Aufruf | PASS |
| 8 `restart` in `bootstrap.script` und `retry` in `shell.lua` | Recorder verworfen, neue Sitzung | PASS (Quelltext-Prüfung) |
| 9 zwei Karts mit exakt gleicher Zeit (derselbe Tick) | genau ein Aufruf für das Paar (O-131); vor der Korrektur 2 Aufrufe | PASS |
| 10 Pool mit sechs Clips der Werte 80 bis 90 voll; Foto-Finish Platz 1 gegen 2 (KI gegen KI); Foto-Finish Platz 7 gegen 8 | der Podiums-Foto-Finish bleibt mit Wert 100 erhalten (O-132); der außerhalb des Podiums weicht wie bisher besseren Momenten | PASS |

**B. Ganze Rennen** (`tools/validation/finish_integrity_probe.lua`, `finish_integrity_report.py`): 85 Rennen mit zwölf Fahrern, echte Laufzeit und KI, Fingerabdruck der Rennen in zwei unabhängigen Läufen **85 von 85 gleich**: Warm-Up 60 (Saaten 901 bis 912, fünf Strecken), Headliner trocken 20 (Saaten 921 bis 924), Headliner mit Regenfront 4 (Wettersaat 21, Saat 931), Headliner mit Schneefront 1 (Wettersaat 41), Slot 1 in 40 Rennen als KI, in 45 als Mensch-Autopilot:

* **Platz und Zeit:** in 85 von 85 Rennen Platz gleich der Reihenfolge der Zielzeiten, `finish_order` gleich Platz, Ergebniszeilen gleich Zielzeiten auf 9 Stellen, kein Gleichstand, 0 Widersprüche.
* **Einordnung:** Aus den Zielzeiten selbst neu berechnet (alle 66 Paare je Rennen, strikte Grenzen) gegen den Detektor: **jedes Paar unter 0,4 s hat mindestens einen Aufruf der richtigen Art, kein Aufruf gilt einem Paar über 0,4 s** (313 Aufrufe: 16 `photo`, 297 `finish`; 311 verschiedene Paare). Gegen die Ergebnisseite: in 36 von 36 Rennen mit Podiumskampf unter 0,4 s nennt sie die richtige Art, den richtigen Platz und die Lücke auf 1 µs genau; in 49 Rennen ohne Podiumskampf nennt sie nichts.
* **Natürliche Häufigkeit:** 13 von 85 Rennen haben irgendwo im Feld einen Einlauf unter 0,05 s, 80 einen unter 0,4 s; 2 haben ihn im Podiumskampf unter 0,05 s, 34 unter 0,4 s. Kleinster Abstand zweier Nachbarn 0,0012 s. Zur Einordnung: in den 486 Rennen von S5-27 bis S5-31 (Zeit auf 1 ms) 61 mit Foto-Finish irgendwo, 358 mit knappem, 94 mit Podiumskampf unter 0,4 s, 0 Reihenfolgen gegen die Zeit.
* **Kontakt, Neustart, Zwischenfall:** in 11 Rennen gab es zwischen 8 s vor dem ersten Einlauf und dem letzten Einlauf einen `significant_collision` oder `recovery`; in allen 11 stimmen Platz, Zeit, Detektor und Ergebnisseite überein.
* **Wiederholung:** dieselben 85 Rennen noch einmal gefahren, 85 von 85 gleiche Fingerabdrücke.

### 15.3 Befunde und die zwei kleinen Korrekturen

1. **Doppelter Aufruf im selben Tick (harmlos).** Laufen zwei Karts im selben Tick über die Linie, ruft `detect.step` `emit` zweimal für dasselbe Paar (je Fahrer einmal, `r.finish[i]` ist erst nach der Schleife gesetzt, und die Cooldown-Schlüssel `photo:<id>` unterscheiden sich). 2 von 311 Paaren (beide Foto-Finish, Abstand 0,0038 und 0,0012 s). Der Recorder fasst beide zu **einem** Clip zusammen (überlappendes Fenster, gleicher Wert; der erste Fokus bleibt), kein sichtbarer Defekt; getestet (Fall 3). **Korrigiert** (entschieden mit Freigabe des Projektleiters „entscheide du“): `detect.lua` nennt ein Paar nur noch vom später verarbeiteten Fahrer aus (`r.finish[j]`, der andere ist schon gesehen). Wirkung in den 85 Rennen: 0 Paare mit mehr als einem Aufruf (vorher 2 von 311), Aufrufe 311 statt 313. O-131 behoben.
2. **Das Rewind-Fenster kann einen Foto-Finish nicht aufnehmen (Redaktion, Sprint 9).** Klassifikation und Aufruf stimmen immer; ob ein Clip bleibt, entscheidet die Redaktion des Recorders (6 Clips, 2 je Art, ein Clip je Zeitfenster). Verbleib der engen Einläufe in den 85 Rennen: Foto-Finish im Podiumskampf 2: 1 in einem überlappenden anderen Clip aufgegangen, **1 nicht aufgenommen** (Headliner Cathedral Circuit, Regenfront, Saat 931: Sieg mit 0,046 s Vorsprung, alle vier Aufrufe vom Recorder abgewiesen, der Pool war mit höher bewerteten Clips gefüllt); Foto-Finish im übrigen Feld 12: 9 eigener Clip, 2 aufgegangen, 1 nicht aufgenommen; knapp im Podiumskampf 41: 22 eigener Clip, 16 aufgegangen, 3 nicht aufgenommen; knapp im übrigen Feld 256: 36, 175, 45. Die Ergebnisseite nennt den Foto-Finish also immer (aus den Zeiten), Riff Rewind bietet ihn nicht immer als Clip an. Das ist Redaktion, kein Zeit- oder Eventdefekt; `recorder.finish` kommentiert „a verified finish always closes the edit“, die Aufnahme (`recorder.event`) hielt dieses Versprechen nur, wenn im Pool Platz war.
   **Korrigiert, soweit es das Ergebnis des Rennens betrifft:** ein Foto-Finish **im Podiumskampf** (beide Plätze 1 bis 3) bekommt in `detect.lua` den KI-Abzug (`ai_penalty` 20) nicht mehr: Wert 100 statt 80, über den Parameter `bonus` des bestehenden `emit`, ohne Änderung von Recorder, Konfiguration oder Wertetabelle. Er nimmt damit im vollen Pool den Platz des schwächsten Clips ein und steht bei der Auswahl am Ende vorn. Foto-Finishes außerhalb des Podiums (Wert 80) und alle knappen Einläufe (`finish`) bleiben unverändert. Wirkung in denselben 85 Rennen: Podiums-Foto-Finish 2 von 2 mit eigenem Clip (vorher 0 von 2: einer aufgegangen, einer verworfen); `photo`-Clips in 11 von 13 Rennen mit Foto-Paar (vorher 9); **Zielzeiten und Plätze in allen 85 Rennen bitgleich** (`FIN`- und `ROW`-Zeilen gleich), nur die Fingerabdrücke von 3 Rennen ändern sich, in denen sich Clips ändern (Warm-Up Frostfire Run 901 und Machine Reign 905, Headliner Cathedral Circuit 931). O-132 für Podiums-Foto-Finishes behoben; für knappe Einläufe (`finish`) und Foto-Finishes im übrigen Feld bleibt es Redaktion von Sprint 9 (siehe 16).

### 15.4 Nicht getestet

Mensch am Pad oder mit Tastatur (kein Mensch in diesen Läufen, Slot 1 ist Autopilot oder KI), Engine (die Bahn der Karts über die Linie, die Bullet-Physik, der echte Zeitschritt; ob die Engine dieselben Zielzeiten liefert, ist hier NOT MEASURED), Co-op, die Rewind-Wiedergabe und das HUD (Eventfolge dort: NOT TESTED), die Abnahme der 3D-Siegerehrung (UI-Paket 13), Klassifikation nach Ablauf der 20 s `classification_timeout` mit unfertigen Fahrern im Podiumskampf (unveränderter Pfad in `app/results_flow.lua`).

## 16. Eventvertrag für Sprint 9 (Riff Rewind): Zieleinläufe

Diese Notiz hält fest, worauf sich Sprint 9 für Zieleinläufe verlassen kann und was dort noch zu entscheiden ist. Geändert in S5-32 sind nur die zwei kleinen Korrekturen in §15.3.

* **Quelle der Wahrheit** sind `race.drivers[i].finish_time` (zwischen den Ticks interpolierte Gate-Zeit, Sekunden seit dem Start), `position` und `race.finish_order`. Dieselben Werte stehen in den Ergebniszeilen (`standings.snapshot`, `total_time`, `position`). Wer eine Wiederholung, ein Event oder eine Anzeige erzeugt, darf diese Zahlen nur lesen.
* **Sortierregel:** Zeit aufsteigend, bei exakt gleicher Zeit die niedrigere Fahrer-ID. Eine Anzeige „gleiche Zeit“ (`SAME FINISHING TIME`) ist nur bei Lücke 0 erlaubt.
* **Grenzen:** `photo_seconds .05` und `close_finish_seconds .4` aus `core/rewind/config.lua`, strikt; Ergebnisseite und Detektor lesen sie beide dort. Eine neue Grenze gehört nur dorthin.
* **Event:** Es gibt kein eigenes Bus-Event für den Zieleinlauf; der Detektor vergleicht im `step` und ruft `detect.emit(s,"photo"|"finish",fokus,anderer)`. Pro Fahrerpaar genau ein Aufruf (seit S5-32, O-131 behoben); der Fokus ist der Mensch, sonst der später verarbeitete Fahrer. Ein Foto-Finish im Podiumskampf (beide Plätze 1 bis 3) wird ohne KI-Abzug bewertet (Wert 100).
* **Offen für Sprint 9 (Rest von O-132):** Der Clip-Pool kann weiterhin knappe Einläufe (`finish`) und Foto-Finishes außerhalb des Podiums verwerfen, wenn er voll ist und die Clips darin höher bewertet sind (knapp im Podiumskampf 3 von 41, im übrigen Feld 42 von 256, Foto-Finish im übrigen Feld 1 von 12 nicht aufgenommen). Mögliche Wege, beide Redaktion: ein Platz im Pool für einen geprüften Zieleinlauf freihalten (passt zu dem Kommentar in `recorder.finish`) oder die Wertung der knappen Podiumskämpfe anheben. Vor jeder Änderung `tools/validation/finish_integrity_report.py` gegen `baseline/S5-32-finish-raw.txt` laufen lassen: die Tabelle „Verbleib der engen Einläufe“ zeigt den Effekt.
* **Neustart und Abbruch:** `restart` baut eine neue Sitzung samt neuem Recorder; ein Replay aus einem früheren Rennen kann nicht in das neue Rennen laufen (Test Fall 8).

## 17. S5-33: Riff-Rewind-Highlight-Matrix

Stand: 2026-12-05, Paket **S5-33**, Start-Commit `eaecf627`. **Ergebnis: bereits erfüllt, keine Spieländerung** (`git diff eaecf627 -- game game.project` leer). Paketstatus: [`packages/S5-33.md`](packages/S5-33.md); Rohdaten `baseline/S5-33-rewind-raw.txt.gz` (50 Rennen), Auswertung `baseline/S5-33-rewind-report.txt`; Event-Payloads in `07-telemetry.md` §44; Übergabe an Sprint 9 in `11-open-issues.md` §4af.

### 17.1 Lebenszyklus (belegt am Code)

| Stufe | Datei | Verhalten |
|---|---|---|
| Anlegen | `game/main/runtime.lua` Zeilen 139 bis 140 | Jede Sitzung bekommt einen neuen Recorder (`recorder.new()`) und bindet den Detektor (`detect.bind`): Cooldowns, Paare, Pit-Marken leer. |
| Aufnahme | `core/rewind/recorder.lua` `step` / `event` | Ring von Schnappschüssen mit 20 Hz (`snapshot.capture`: Karts, Wetter, Pfützen, Abschnitt), nur Zahlen. Ein Highlight wird nur aus einem Ereignis (`emit`) geboren und hält die 3 s davor und 4 s danach. Pool: höchstens 6 Clips, 2 je Art, ein Clip je überlappendem Zeitfenster (der stärkere gewinnt), Mindestwert 55, Speicherbudget 16 MiB. |
| Erzeuger | `core/rewind/detect.lua` (`bind`, `step`), `tactics.lua`, `strategy.lua` | siehe 17.2. Alle gehen durch `detect.emit(s,kind,id,other,bonus,moment)`: Wert = Tabellenwert + Bonus − 20 (KI) und Cooldown 8 s je Art und Fahrer. |
| Abschluss | `recorder.finish` (aufgerufen von `app/rewind_flow.lua` `finish`) | schließt den Recorder (`closed`), leert den Ring, wählt aus (Wert, Art-Grenze, 36 s, nur geprüfte Boxenstopps), stuft ein `winning_pass` eines Nicht-Siegers zu `pass` herab, schreibt Reaktions-Metadaten. |
| Angebot | `app/rewind_flow.lua` | Ohne Clips kein Angebot. Sonst `REWIND_OFFER` (ansehen oder überspringen) → `REWIND_PLAY` → `REWIND_SAVE` (speichern oder verwerfen) → Ergebnisse. Überspringen oder Verwerfen ruft `recorder.discard`. |
| Speichern | `core/rewind/storage.lua` `save` | Einziger Aufrufer `rewind_flow.lua`, Befehl `rewind_save`, nur auf der Seite `REWIND_SAVE` (SAVE HIGHLIGHTS); acht Plätze, 6 MiB je Datei. |
| Verlassen, Abbruch, Neustart | `rewind_flow.leaving`, `bootstrap.script` `restart` | Wer die Rewind-Seiten verlässt, verwirft den Recorder; ein Neustart verwirft ihn und baut eine neue Sitzung. |

### 17.2 Matrix: Erzeuger, Quelle, Verbraucher (50 ganze Rennen)

Quelle = das Bus-Ereignis oder der Zustand, der laut Code die Art auslösen muss. „Aufrufe“ = Aufrufe von `detect.emit`; „angenommen“ = vom Recorder aufgenommen; „behalten“ = Clips am Ende. 0 Falschpositive heißt: jeder Aufruf hat seine Quelle im selben Schritt (Ereignisarten) bzw. den geforderten Zustand.

| Art | Quelle (Datei) | Aufrufe | angenommen | behalten | Falschpositive |
|---|---|---|---|---|---|
| `collision`, `pileup` | `significant_collision`, Aufprallgeschwindigkeit ≥ 7 (`detect.lua`, Ereignis aus `race/contact.lua`) | 363 / 47 | 236 / 37 | 1 / 3 | 0 |
| `airtime` | `land` mit Rampe, Luftzeit > 1,2 s, Aufprall < 7 (`detect.lua`, Ereignis `kart/controller.lua`) | 0 | 0 | 0 | NOT OBSERVED in den Rennen, Test Fall 2 |
| `jump` | `jump_landing` perfect (`detect.lua`, `track/landings.lua`) | 552 | 9 | 1 | 0 |
| `shortcut` | `special_route_complete` (`detect.lua`, `track/routes.lua`) | 4 944 | 938 | 55 | 0 |
| `close` | `special_route_failed` (nicht `recovery`) oder Beinahe-Überholung (Zustand) | 1 345 | 26 | 1 | 0 |
| `rivalry` | `rivalry_resolved` oder Überholung / langer Zweikampf mit Groll (Zustand) | 4 624 | 42 | 28 | 0 |
| `pass`, `multi_pass`, `winning_pass` | Zustand: stabiler Seitenwechsel zweier Karts unter 15 m (`detect.lua` `step`) | 4 056 / 1 109 / 54 | 104 / 472 / 51 | 13 / 32 / 15 | 0 |
| `drift` | Zustand: Drift über 2,5 s | 5 874 | 0 | 0 | 0 |
| `save` | Zustand: Kontrolle verloren und zurückgewonnen | 0 | 0 | 0 | NOT OBSERVED in den Rennen, Test Fall 4b |
| `pit` | `pit_release` (`strategy.lua`, `pit/manager.lua`) | 138 | 0 | 0 | 0 |
| `undercut`, `overcut`, `bad_stop` | `pit_stop_done` (`tactics.lua`) | 115 / 0 / 16 | 62 / 0 / 0 | 23 / 0 / 0 | 0 |
| `gamble`, `rival_split`, `damage_loss` | `pit_stop_done` bzw. `tyre_damage` serious, Ergebnis später beurteilt (`tactics.lua`) | 0 / 0 / 4 | 0 / 0 / 0 | 0 | 0 (nur 5 Wetterrennen: NOT OBSERVED) |
| `tyre_pass` | Überholung in der letzten Runde mit frischeren Reifen | 136 | 60 | 39 | 0 |
| `photo`, `finish` | Zielzeiten, siehe 15 (S5-32) | 6 / 134 | 6 / 96 | 4 / 32 | 0 |

Verbraucher der Clips (nur Lesen, in S5-33 nicht geändert): `ui/rewind/model.lua` (Beschriftung aus `config.labels`, `SLOW` für `photo`, `jump`, `airtime`, `collision`, `pileup`, `winning_pass`), `core/rewind/director.lua` (Kamera-Stil; `undercut`, `overcut`, `gamble`, `bad_stop`, `damage_loss`, `tyre_pass`, `rival_split` haben keinen eigenen Stil und bekommen `chase`), `core/rewind/audio.lua` (ein Ton nur für `collision`, `pileup`, `shortcut`), `core/rewind/playback.lua` (Zeitlupe), `core/rewind/storage.lua` (Datei), `app/devtools_events.lua` (Zähler `rewind_highlight`).

### 17.3 Ergebnisse der 50 Rennen

Warm-Up 25 (Saaten 951 bis 955, fünf Strecken, Slot 1 in 15 Rennen Mensch-Autopilot, in 10 KI), Headliner trocken 10 (961, 962), Regenfront 4 (963, Wettersaat 21), Schneefront 1 (Wettersaat 41), Encore 10 (971, 972); alle mit zwölf Fahrern, echte Laufzeit und KI, kein Engine-Lauf:

* **Quellentreue:** 0 Widersprüche in 50 Rennen. Kein Aufruf ohne Quelle. Umgekehrt hat **jedes Quell-Ereignis seinen Aufruf**: 4 944 `special_route_complete` gleich 4 944 `shortcut`-Aufrufe, 552 perfekte Landungen gleich 552 `jump`, 410 harte Kontakte gleich 363 `collision` plus 47 `pileup`, 138 `pit_release` gleich 138 `pit`; 0 Quell-Ereignisse ohne Aufruf.
* **Clips:** 247 Clips am Ende (5 in 47 Rennen, 4 in 3): Fahrer-ID, Gegner-ID und Runde innerhalb des Rennens, Bilder sortiert und zahlreich, Zeit im eigenen Fenster, nächstes Bild höchstens 0,06 s vom Moment entfernt, **das Kart im Bild liegt dort, wo es beim Ereignis war** (Abstand höchstens 3 m plus Fahrstrecke eines Bildes) für alle Clips; 0 Abweichungen.
* **Doppelte und unterdrückte Ereignisse:** der Cooldown (8 s je Art und Fahrer) und das überlappende Fenster verhindern doppelte Highlights: 2 139 angenommene Aufrufe wurden zu 247 Clips (überlappend zusammengelegt, durch die Pool-Grenzen verdrängt oder am Ende entfernt). Keine Art überschreitet 2 Clips, kein Rennen mehr als 35,0 s oder 5,8 MB.
* **Nach dem Ziel:** in 50 von 50 Rennen ist der Recorder geschlossen, der Ring leer und ein späterer Aufruf wird abgewiesen.
* **Wiederholung:** 4 Rennen noch einmal gefahren, 4 von 4 gleiche Fingerabdrücke.

### 17.4 Befunde (keine Änderung)

1. **Nur Mensch-Momente, starke KI-Momente.** Der KI-Abzug (20) setzt die Werte von `close`, `pass`, `drift`, `pit` (50), `bad_stop` (52) und einem schwachen `jump` unter den Mindestwert 55: in den 35 Rennen ohne Menschen werden sie nie aufgenommen (`drift` 5 874 Aufrufe, 0 angenommen; `pit` 138, 0; `jump` nur beim Mensch-Autopilot: 9). Das ist die Absicht der Tabelle (Riff Rewind erzählt das Rennen des Spielers); Sprint 9 sollte sie bewusst übernehmen. **Der Pit-Highlight des Menschen ist hier NOT MEASURED** (der Autopilot des Menschen fährt keinen Boxenstopp); Test Fall 2 zeigt den Weg mit Ereignis.
2. **Wiederholte Aufrufe als Dauerzustand.** `detect.step` ruft `emit` für `drift` und `rivalry` (Zweikampf mit Groll) in jedem Schritt erneut, solange die Bedingung gilt und der Recorder den letzten Aufruf abgewiesen hat (`drift_claimed`/`duel_claimed` sind dann leer): 5 874 und 4 624 Aufrufe in 50 Rennen, 99 % abgewiesen (Cooldown oder Wert). Ohne Folge für das Ergebnis; gemessen 0,19 bis 0,69 µs je abgewiesenem Aufruf, rund 7 ms für alle Aufrufe von 50 Rennen: nicht geändert (Entscheidung 2026-12-05), der erneute Aufruf nimmt den Moment auf, in dem der Cooldown endet. O-134 geschlossen.
3. **Der Pool hat effektiv 5 Clips.** `max_clips = 6`, aber 6 Clips à 7 s sind 42 s und `max_seconds = 36`: das Endergebnis hat höchstens 5 Clips (47 von 50 Rennen genau 5). Die Zahl 6 wirkt nur während des Rennens und ist ein Puffer für vorläufige Boxenstopps, die am Ende entfallen. Nicht geändert (Entscheidung 2026-12-05): 5 Clips mit rund 35 s sind die gewollte Länge des Angebots. O-135 geschlossen.
4. **Strategie-Arten ohne eigene Darstellung.** `undercut`, `overcut`, `gamble`, `bad_stop`, `damage_loss`, `tyre_pass`, `rival_split` haben keinen Kamera-Stil im Director und keinen Ton. O-136 (Sprint 9).
5. **Nicht beobachtet:** `airtime` (Rampen mit Luftzeit > 1,2 s kamen in 50 KI-Rennen nicht vor), `save`, `gamble`, `overcut`, `rival_split`: der Weg ist im Test belegt (94 Prüfungen, Fälle 2 und 4b), nicht in ganzen Rennen.

### 17.5 Was es nicht gibt (Anforderung an Sprint 9)

Vorhandenes (nicht verändert): Ring von 7 s Vorlauf, höchstens 5 Clips am Ende, ein Angebot nach dem Rennen, einmaliges Ansehen, Speichern nur auf Wunsch (8 Plätze). **Nicht vorhanden und hier nicht gebaut:** eine Aufzeichnung des ganzen Rennens oder von drei Minuten, eine Auswahl des Spielers einzelner Clips, ein Clip-Bezeichner oder eine Quellenangabe im Clip (der Clip trägt Art, Fahrer, Gegner, Zeit, Runde, Wert, Fenster, aber nicht, welches Ereignis ihn ausgelöst hat), eine Wiedergabe außerhalb des Ergebnisablaufs, ein Event „Highlight angenommen/verworfen“ für HUD oder Audio (nur `app/devtools_events.lua` zählt). Die Schnittstellenanforderungen stehen in `11-open-issues.md` §4af.

