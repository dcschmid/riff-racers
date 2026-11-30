# ALPHA-02 — Renn-Testmatrix

Stand: 2026-11-29, Basis `18fc682a` plus die Änderungen von ALPHA-02 (uncommittet, siehe [ALPHA-02.md](ALPHA-02.md) §2). Alle Läufe: Linux, Debug-Engine (`build/engines/debug/combined/x86_64-linux/dmengine`), Defold 1.14.1, Software-Rendering unter einem privaten Xvfb (`xvfb-run`), `racing.autoplay=1`, Auflösung 320×180 (Rennfeld) bzw. 1280×720 (Proben).

**Was diese Läufe sind und was nicht:** Die KI fährt das ganze Feld (auch den Spieler-Kart, Autopilot); sie prüfen Regeln, Wertung, KI und Kollision in der echten Engine mit Bullet-Physik. Sie sind **keine** Handtests, **keine** GPU-/Grafiktests (Software-Rendering) und **keine** Tests mit echten Controllern. Handtests: NOT RUN (§6 in ALPHA-02.md).

## 1. Volle Rennen mit dem ganzen Feld (zwölf Fahrer und Karts je Rennen)

Werkzeug: `tools/validation/foundation_probe.py` (Fixture `game/main/foundation_probe.lua`). Der Lauf besteht nur, wenn **alle zwölf** Fahrer die volle Rundenzahl beenden (gültige Zielzeit und beste Runde), kein KI-Kart die Boxengasse außerhalb eines Stopps befährt, kein Hindernis denselben Fahrer in einer Runde zweimal trifft und kein Skript-/Ressourcenfehler auftritt. Jedes Rennen hat die volle Distanz der Stufe (3/5/7 Runden). Konfigurationen je Strecke: Stufe/Rundenzahl und Zufallssaat (Saat steuert Startaufstellung, KI-Entscheidungen, Wetterlos).

| Strecke | Konfiguration | Ergebnis | Erster / letzter im Ziel (s) | Kontakte | KI-Rücksetzungen | KI-Boxenbesucher | Hindernistreffer |
|---|---|---|---|---:|---:|---:|---|
| Iron Chorus | warm_up, 3 Runden, Saat 101 | PASS | 229,4 / 236,4 | 10 | 0 | 0 | 0 / 9 |
| Iron Chorus | opening_act, 5 Runden, Saat 202 | PASS | 369,3 / 384,0 | 20 | 0 | 0 | 0 / 9 |
| Iron Chorus | headliner, 7 Runden, Saat 303 | PASS | 512,4 / 541,1 | 14 | 0 | 0 | 0 / 9 |
| Razorline Riot | warm_up, 3, Saat 101 | PASS | 238,3 / 248,0 | 18 | 0 | 0 | 1 / 8 |
| Razorline Riot | opening_act, 5, Saat 202 | PASS | 384,7 / 397,3 | 16 | 0 | 0 | 2 / 8 |
| Razorline Riot | headliner, 7, Saat 303 | PASS | 529,1 / 565,0 | 18 | 0 | 0 | 9 / 8 |
| Razorline Riot | headliner, 7, Saat 404 | PASS | 527,9 / 557,0 | 12 | 0 | 0 | 5 / 8 |
| Cathedral Circuit | warm_up, 3, Saat 101 | PASS | 299,2 / 308,0 | 22 | 0 | 0 | 0 / 5 |
| Cathedral Circuit | opening_act, 5, Saat 202 | PASS | 482,2 / 509,0 | 19 | 0 | 0 | 1 / 5 |
| Cathedral Circuit | headliner, 7, Saat 303 | PASS | 686,0 / 709,9 | 41 | 0 | **4** | 2 / 5 |
| Thunderforge | warm_up, 3, Saat 101 | PASS | 297,8 / 305,5 | 23 | 0 | 0 | 1 / 7 |
| Thunderforge | opening_act, 5, Saat 202 | PASS | 484,5 / 501,5 | 21 | 0 | 0 | 2 / 7 |
| Thunderforge | headliner, 7, Saat 305 | PASS | 680,0 / 695,5 | 21 | 0 | 0 | 0 / 7 |
| Thunderforge | headliner, 7, Saat 303 | **FAIL vor dem Fix**, PASS danach | 662,7 / 699,6 | 30 | 0 | **2** | 1 / 7 |
| Thunderforge | headliner, 7, Saat 304 | **FAIL vor dem Fix**, PASS danach | 678,5 / 704,5 | 40 | 0 | **2** | 0 / 7 |
| Thunderforge | headliner, 7, Saat 306 | PASS (nur nach dem Fix gelaufen) | 674,6 / 695,7 | 19 | 0 | **1** | 0 / 7 |
| Frostfire Run | warm_up, 3, Saat 101 | PASS | 294,3 / 302,6 | 22 | 0 | 0 | 0 / 6 |
| Frostfire Run | opening_act, 5, Saat 202 | PASS | 487,0 / 501,4 | 16 | 0 | 0 | 1 / 6 |
| Frostfire Run | headliner, 7, Saat 303 | PASS | 690,1 / 727,0 | 39 | 2 | 0 | 2 / 6 |
| Frostfire Run | headliner, 7, Saat 404 | PASS | 694,4 / 721,8 | 34 | 1 | 0 | 1 / 6 |
| Frostfire Run | headliner, 7, Saat 505 | PASS | 684,7 / 724,2 | 27 | 1 | 0 | 1 / 6 |
| Iron Chorus | warm_up, 1 Runde, Saat 11 (Zeitmessung) | PASS | 79,6 / 86,2 | 8 | 0 | 0 | 0 / 9 |

Alle 22 Läufe: 12 verschiedene Fahrer im Ziel, 0 Skript-/Ressourcenfehler (`ERROR:SCRIPT`/`ERROR:RESOURCE`). Rohdaten: [artifacts/alpha02-race-summary.json](artifacts/alpha02-race-summary.json); Logs unter `build/evidence/alpha02/` (nicht im Repository). Mindestens drei volle Rennen mit unterschiedlicher Stufe und Saat je Strecke: **erfüllt** (Iron Chorus 3, Razorline 4, Cathedral 3, Thunderforge 5, Frostfire 5).

Zu den Spalten: „Hindernistreffer“ = Treffer durch zeitgesteuerte Hindernisse (Pressen, Blitze, Hämmer, Lava) gegenüber der Zahl der Hindernisse der Strecke (Razorline: 9 Treffer bei 8 Hindernissen ist erlaubt, geprüft wird, dass kein Fahrer in einer Runde zweimal getroffen wird). „KI-Rücksetzungen“ = automatische Rücksetzung eines KI-Karts (Frostfire: Hellfire-Leap in der letzten Runde verfehlt, Kart fällt unter die Straße und wird zurückgesetzt, jeweils 1–2 von 12 Karts, nie in einer Schleife).

Die Fahrer: in jedem Lauf fahren alle zwölf Fahrer mit ihrem festen Kart (`game/content/racers.json`: `mika_blaze` … `imani_reed`), der Autopilot-Spieler ist Mika Blaze. Die Meisterschaftsprobe (`championship-smoke`) fährt als Spieler Imani Reed; ein Lauf mit `RIFF_CHAMP_DRIVER=mika_blaze` und weiteren Spielern **NOT RUN**.

## 2. Gefundener und behobener Defekt (P1): endlose Rücksetzschleife der KI in der Thunderforge-Boxengasse

| | |
|---|---|
| Vorher | Thunderforge, headliner, Saat 303 und 304 (zweimal wiederholt, deterministisch): das Rennen endet nie. Zwei KI-Karts (303: Fahrer 5 und 11; 304: Fahrer 10) bleiben nach der Anforderung eines Boxenstopps mit Geschwindigkeit ≈ 1 m/s bei x ≈ −46,4…−46,5 m stehen (`FOUNDATION_STUCK … route=forge_pit`), werden nach 20 s als „AI stuck“ zurückgesetzt, fahren dieselbe Route und bleiben am selben Punkt wieder stehen (`FOUNDATION_RECOVERY` alle ≈ 20 s, 11 Wiederholungen allein in den ersten 200 s nach der ersten Blockade). Die übrigen zehn Karts sind lange im Ziel. |
| Ursache | `game/core/pit/bay_path.lua` verschiebt die Route zum Servicebereich ab 30 m vor der Box um bis zu 2,5 m aus der Gassenmitte. Die Gasse ist dort 4,0 m breit, die Boxenmauer steht in 4,45 m Entfernung der Mittellinie; ein an die Mauer gedrückter Kart ruht 2,05 m von der Mauermittellinie (gemessen: x = −46,40 gegen Mauer bei −48,45). Die Route verlangte 2,5 m: Kart und Mauer berühren sich, der Kart bleibt hängen. Gemessener Abstand der Route zur nächsten Boxenmauer vorher (Mauer-Mittellinie, ein Kart ruht ab 2,05 m an der Mauer): Thunderforge Box 1 und 2 **0,89 m**, Frostfire Run Box 1 und 2 **0,79 / 0,89 m** (die Route verläuft in der Mauer), Iron Chorus, Razorline und Cathedral Box 1 und 2 1,95–1,98 m (streifend), die jeweils letzte Box jeder Strecke 1,45 m auf dem Rückweg, alle übrigen 3,1–3,8 m. Nachher überall ≥ 2,50 m. Der Boxenstopp des Spielers ist nicht betroffen (er steuert selbst, `pit-probe` PASS). |
| Auswirkung | Jedes Rennen auf Thunderforge (und nach der Geometrie auf Frostfire Run), in dem eine KI einen Boxenstopp an Box 1 oder 2 anfordert; die KI stoppt erst in Rennen über drei Runden (`game/core/ai/pit.lua`), in den gefahrenen Rennen mit sieben Runden kam das auf Thunderforge in zwei von drei Läufen vor dem Fix vor (Saat 303, 304; Saat 305 ohne Stopp), auf Frostfire in keinem der drei Läufe. In einem Spielerrennen endet das Rennen für den Spieler trotzdem (die Ergebnisse erscheinen, sobald alle Menschen im Ziel sind, `results_flow.lua`), aber die hängenden KI-Karts bekommen keine Wertung bis zum Ziel und blockieren die Boxengasse wiederholt (Rücksetzpunkt in der Gasse). |
| Fix | `bay_path.lua`: jede Stelle der Route nimmt die seitliche Verschiebung so weit zurück, dass der Abstand zur nächsten Boxenmauer ≥ 2,5 m bleibt (`M.WALL_CLEAR`); der Rest der Verschiebung geschieht dort, wo die Mauer sich öffnet. Dasselbe fängt den Rückweg aus der letzten Box der Cathedral-Gasse ab (derselbe Fehler, in keinem Rennen aufgetreten). |
| Regression | `tests/pit_bay_route.lua` (neu, in `tools/validation/lua_modules.py` als Modul `pit_bay_route` registriert): für jede Box jeder der fünf Strecken (Iron Chorus 10, Razorline 6, Cathedral 6, Thunderforge 12, Frostfire 12) hält die Route in der schmalen Gasse ≥ 2,35 m (= 2,05 + 0,3) Abstand zu jeder Boxenmauer und endet ≤ 1,5 m neben dem Boxenmittelpunkt; kleinster Abstand nach dem Fix 2,50 m. **Rot ohne den Fix, grün mit dem Fix** (7763 Prüfungen). Engine: die zuvor hängenden Läufe bestehen (siehe Tabelle: Thunderforge 303, 304 mit je zwei Stopps, Saat 306 ein Stopp). |
| Zusatz | Das Rennfeld-Fixture zählte KI-Karts, die einen abgeschlossenen Stopp hinter sich haben und nach dem `merge`-Marker (Thunderforge/Frostfire: 93 m Ausfahrtsbogen, Marker 221,6 und 314,3) noch auf Boxengassenboden fahren, als Eindringlinge (448 Takte). Sie werden jetzt getrennt als `exit_run` gezählt (`game/main/foundation_probe.lua`); Karts ohne abgeschlossenen Stopp oder vor dem Marker zählen weiter als Eindringlinge. Das Fixture hatte diesen Pfad nie gesehen, weil vor dem Fix auf diesen Strecken nie eine KI einen Stopp beendete. |


## 1b. Längere Rennen (Encore 9 Runden, Legendary Set 11 Runden) und Wetter

Nachtrag am selben Tag (zweiter Durchgang von ALPHA-02, nach dem Fix von A2-06, siehe §2b). Gleiche Prüfung wie §1.

| Strecke | Konfiguration | Ergebnis | Erster / letzter im Ziel (s) | Kontakte | KI-Rücksetzungen | KI-Boxenbesucher |
|---|---|---|---|---:|---:|---:|
| Iron Chorus | encore, 9 Runden, Saat 606 | PASS | 683,3 / 696,0 | 29 | 0 | 1 |
| Iron Chorus | legendary_set, 11 Runden, Saat 707 | PASS | 812,4 / 848,0 | 56 | 1 | 10 |
| Razorline Riot | encore, 9, Saat 606 | PASS | 691,5 / 716,4 | 18 | 0 | 1 |
| Razorline Riot | legendary_set, 11, Saat 707 | PASS | 837,8 / 875,8 | 51 | 0 | 10 |
| Cathedral Circuit | encore, 9, Saat 606 | PASS | 863,1 / 914,2 | 37 | 0 | 11 |
| Cathedral Circuit | legendary_set, 11, Saat 707 | PASS | 1066,0 / 1133,5 | 57 | 0 | 11 |
| Thunderforge | encore, 9, Saat 606 | PASS | 848,9 / 886,9 | 47 | 0 | 11 |
| Thunderforge | legendary_set, 11, Saat 707 | PASS | 1042,2 / 1114,3 | 49 | 0 | 11 |
| Frostfire Run | encore, 9, Saat 606 | PASS | 882,5 / 926,1 | 26 | 4 | 7 |
| Frostfire Run | legendary_set, 11, Saat 707 | PASS | 1078,1 / 1183,4 | 61 | 1 | 11 |

In diesen langen Rennen stoppen 7–11 von 12 KI-Fahrern, also ist die Boxengasse mit Warteschlangen und beiden Ausfahrtsvarianten (Cathedral/Razorline ohne, Thunderforge/Frostfire mit 93-m-Ausfahrtsbogen) belastet worden: keine Blockade, keine Rücksetzschleife, `ai_ticks_on_lane_only_ground=0` in allen zehn Rennen. Frostfire: 4 bzw. 1 Rücksetzung am Hellfire Leap (siehe A2-03).

Wetter (Fixture `weather_probe.py`, volle Rennen mit erzwungenem Wetter, Stufe headliner, 3 Runden, Saat 731, ein Lauf je Strecke):

| Strecke | Wetter | Ergebnis | Spitzenwerte | Mittlere Zeit (s) | Rücksetzungen | Mauerkontakte / Kartkontakte | Fehler |
|---|---|---|---|---:|---:|---|---:|
| Iron Chorus | heavy_rain | PASS, 12 im Ziel | Regen 1,00, Nässe 1,00 | 246,2 | 0 | 16 / 28 | 0 |
| Razorline Riot | heavy_rain | PASS | 1,00 / 1,00 | 250,1 | 0 | 12 / 14 | 0 |
| Cathedral Circuit | light_rain | PASS | 0,30 / 0,55 | 297,4 | 0 | 6 / 25 | 0 |
| Thunderforge | heavy_rain | PASS | 1,00 / 1,00 | 315,3 | 0 | 10 / 23 | 0 |
| Frostfire Run | heavy_snow | PASS | Schnee 1,00 | 332,0 | 0 | 12 / 23 | 0 |

(Die eine Warnung je Lauf ist die Engine-Meldung zum unbekannten Gamepad-Layout des Laptop-Tastaturmoduls.) Cathedral lässt nur leichten Regen zu (Strecken-Profil); die gewählten Zustände entsprechen den Entwickler-Voreinstellungen der Strecken (`tools/vfx_visibility_matrix.py`). Regen- und Schneerennen über die volle Distanz (7+ Runden) und zufällig gewürfelte Wetterfolgen (`--weather-seeds`) sind nicht gefahren: **NOT RUN**.

Ein erster Durchgang der Encore-Rennen scheiterte dreimal: Cathedral und Thunderforge am Zeitbudget des Fixtures (`laps × 130 s`), obwohl alle Karts normal fuhren (Last: elf Engines plus ein 1280×720-Smoke gleichzeitig, Simulationszeit lief dem Fixture-Takt hinterher); bei fünf gleichzeitigen Läufen bestanden alle drei. Frostfire scheiterte an einem echten Befund (A2-06, §2b). Die Logs des ersten Durchgangs liegen unter `build/evidence/alpha02/load-affected/`.

## 2b. Zweiter Befund (P2): abgelaufene Boxenanforderung der KI, Kart fährt die Gasse ohne Maschine

| | |
|---|---|
| Befund | Frostfire Run, encore, Saat 606: ein KI-Kart (Fahrer 2) fuhr mit 18 m/s im Zustand `SHORTCUT` auf Boxengassenboden am Eingang (x −18,9, z −91,2), ohne dass die Boxenmaschine ihn führte (`ai_ticks_on_lane_only_ground=943`, Fixture-Abbruch „an AI kart drove onto the pit lane“). Gleichzeitig hatten mehrere KI-Fahrer ihre Anforderung doppelt gestellt (`RIFF_PIT state=PIT_REQUESTED driver=…` zweimal) |
| Ursache | Wird eine Boxenanforderung nicht innerhalb `hold_time` (6 s) von der Gasse übernommen (Verkehr), setzt die Maschine das Kart auf `RACING` zurück (`game/core/pit/manager.lua`, „the lane lost this racer“). Die KI behielt dabei die ihr schon übergebene Boxenroute (`ai.route.kind == "pit"`) und fuhr sie mit Rennspeed weiter, ohne Geschwindigkeitsbegrenzung und ohne Stopp |
| Schwere | P2: keine Wertungsfolge (Gassen-Runden zählen wie Rennlinienrunden, die Gasse ist 3–4 s langsamer), kein Hängen; ein Kart fährt aber verbotenerweise mit Rennspeed durch die Gasse, wo andere Karts bedient werden |
| Fix | `manager.lua`: beim Zurücksetzen wegen Zeitüberschreitung wird eine Boxenroute der KI entfernt (Routen anderer Art, z. B. Abkürzungen, bleiben). 3 Zeilen |
| Regression | `tests/pitstop.lua` (+4 Prüfungen: Anforderung läuft ab, Kart kehrt zu `RACING` zurück, Boxenroute entfernt, Abkürzungsroute unberührt); **rot ohne Fix**, grün mit Fix (174 Prüfungen). Engine: Frostfire encore und legendary, Cathedral, Thunderforge encore und legendary bestehen mit 0 Eindringlingstakten |

## 2c. Optik der Boxeneinfahrt (Box 1 und 2)

Ein Engine-Bild der Einfahrt in Box 1 gelang nicht: die Kamera folgt dem Spielerkart, und im Autopilot-Rennen führte der Spieler (Platz 1) weiter, ein anderes Kart nutzte die Gasse (`lanes driven=1`); `pit-shots` zeigt deshalb Thunderforge im Regen mit Rennszenen, aber keinen Kart an der Box ( Bilder `build/evidence/alpha02/pit-thunderforge/`, nicht im Repository). Ersatz: Draufsicht aus den Streckendaten, alte gegen neue Route ([artifacts/alpha02-pit-route-before-after.png](artifacts/alpha02-pit-route-before-after.png)): die alte Route schneidet die 2,05-m-Kreise des Karts mit der Mauer, die neue hält sie frei; **sichtbar ist ein scharfer Knick (etwa 60°) an der Mauerecke vor der Garagenöffnung**, an dem die Route die letzten ≈ 4 m zur Box in wenigen Metern nachholt. Die KI hat diesen Knick in allen Läufen gefahren und bedient (Thunderforge 11 von 12 Fahrern in Encore und Legendary), ob er für einen Spieler, der die Route im Bild sieht, unschön wirkt, ist nicht beurteilt (Handtest/Screenshot mit Spielerstopp: NOT RUN).

## 3. Strecken-Geometrie, Abkürzungen, Sprünge, Kollision (echte Engine, Bullet)

| Strecke | Lap-Probe (2 Runden, KI-Fahrer) | Kollisionsprobe | Abkürzungs-/Sprung-Probe | Boxen-Probe (Spieler) |
|---|---|---|---|---|
| Iron Chorus | normal 78,6 s; expert 69,0 s, Groove 100, 0 Treffer, 0 Rücksetzungen, Routen `backstage_cut` 1/1, `amp_cut` 2/0 | PASS, 391 Versuche | — (Abkürzungen über Lap-Probe `expert` und `tests/iron_chorus_exploit.lua`) | PASS, 11 Szenarien |
| Razorline Riot | normal 78,2 s; expert 72,2 s, `catwalk_cut` 2/0 | PASS, 327 | PASS, 17 Szenarien (`CUT TIMES`: sicherer Umweg 9,43 s, sauberer Sprung 7,27 s, Gewinn 2,16 s; absichtlicher Sturz kostet 2,3–4,5 s) | PASS, 11 |
| Cathedral Circuit | normal 100,6 s; expert 92,0 s, `cloister_cut` und `broken_gallery` je 2/0 | PASS, 449 | PASS, 17 (Gewinn 1,75 s) | PASS, 11 |
| Thunderforge | normal 99,2 s; expert 92,3 s, `broken_bridge`, `furnace_cut`, `maintenance_cut` je 2/0 | PASS, 365 | PASS, 17 (Gewinn 1,74 s) | PASS, 11 |
| Frostfire Run | normal 102,3 s; expert 94,4 s, `high_road`, `hellfire_leap`, `glacier_cut` je 2/0 | PASS, 402 | PASS, 17 (Gewinn 3,28 s; Sturz kostet 7,2–11,4 s) | PASS, 11 |

Erklärung der Routenzahlen „a/b“: erfolgreich/misslungen bei Eintritt der Probe-KI. Die Kollisionsprobe fährt jede Mauer, jedes Hindernis, jede Rampe und jeden Mauerdurchlass an und besteht nur, wenn nichts durchfahren werden kann. Ein erster Lauf von Cathedral und Frostfire scheiterte an der 900-s-Grenze der Probe bzw. am Ausfall des Xvfb-Servers unter Last (Umgebungsproblem, kein Spielbefund); beide Läufe wurden mit `--timeout 2700` bzw. einzeln wiederholt und bestehen.

## 4. Ablauf-, Eingabe- und Modus-Proben (echte Engine)

| Probe | Befehl | Ergebnis | Prüft |
|---|---|---|---|
| Laufzeit-Smoke | `./tools/defold smoke` | PASS (295 s) | fünf Fahrer, Bullet-Boden/-Rampen, drei gültige Runden |
| Eingabe | `./tools/defold input-smoke` | PASS (40 s) | Tastatur: Start, Beschleunigung, Drift/Boost, Pause/Fortsetzen, Rücksetzen, Neustart |
| Zielablauf | `./tools/defold menu-finish-smoke` | PASS (305 s) | echtes Zwölf-Fahrer-Ziel, Detailseiten, direkter Neustart, genau ein Commit, gespeicherte Belohnungen |
| Boxenstopp Controller | `./tools/defold pit-gamepad-probe` | PASS (58 s) | Boxenstopp mit virtuellem Gamepad |
| Co-op | `./tools/defold coop-smoke` | PASS (185 s) | Tastatur+Pad, zwei Pads, Hot-Plug, Pause-Besitz, Reconnect, Fünf-Strecken-Tour, Neustart, Ergebnisse |
| Meisterschaft | `./tools/defold championship-smoke` | PASS (489 s) | fünf volle Rennen mit zwölf echten Ergebnissen, Neustart nach Rennen zwei, Zeremonie, Karriere |
| Demo-Finale | `./tools/defold demo-finale-smoke` | PASS (128 s), Fall `series` 22 PASS, 0 FAIL | Finale, Rückblick, Neustart auf demselben Profil — **die Probe, die in Sprint 4 viermal bei den ersten Tasten abbrach (S4 O-31), lief sauber** |
| Voll-Validierung | `./tools/validate` | PASS: 142 Lua-Module (inkl. neues `pit_bay_route`), 1438 Python-Tests OK, Exit 0, 646 s | Wertung, Rundenzeiten, Checkpoints, Wrong-Way-/Exploit-Tests je Strecke, KI-Feldrennen (1 Runde je Strecke), Audio-, UI-, Speichertests |

## 5. Abdeckung der im Paket genannten Regeln

| Regel / Szenario | Beleg | Stufe |
|---|---|---|
| Start, Countdown, Ampel | `smoke`, `input-smoke`, `menu-finish-smoke`, alle 22 Feldrennen (Start aus dem Countdown) | Engine, automatisiert |
| Respawn / Rücksetzen | `input-smoke` (Spielerrücksetzen), `FOUNDATION_RECOVERY`-Zählung (§1), `tests/offtrack.lua`, `collision_probe`, `pit-probe` Szenario `recover` | Engine + Lua |
| Falsche Fahrtrichtung / Rückwärtsrunde | `tests/*_exploit.lua` (Razorline, Cathedral, Thunderforge, Frostfire, Iron Chorus) und `tests/lap_timing.lua`: Rückwärtslauf, ausgelassene oder falsch geordnete Tore und Abkürzungsmissbrauch ergeben keine Rundenwertung; Boxengassen-Runden zählen genau einmal | Lua (in `./tools/validate`), keine Engine-Wiederholung |
| Abkürzungen, Sprünge | `cut-probe` (17 Szenarien × 4 Strecken), Lap-Probe `expert`, `collision_probe` Sprünge, `tests/*_cuts.lua` | Engine + Lua |
| Fallen / Hindernisse | `FOUNDATION_HAZARD`-Zählung (≤ 1 Treffer je Fahrer und Runde in allen Rennen), `tests/hazards.lua` | Engine + Lua |
| Checkpoints, Rundenwertung | in jedem Feldrennen: volle Rundenzahl, gültige Zielzeit und beste Runde aller zwölf; `tests/lap_timing.lua`, `tests/lap_budget.lua` | Engine + Lua |
| Zieleinlauf, Ergebnisbildschirm, Rückkehr ins Menü | `menu-finish-smoke`, `championship-smoke`, `results_standings_probe` (Sprint 2, Wertung gegen unabhängiges Orakel; in ALPHA-02 nicht neu gelaufen), `demo-finale-smoke` | Engine |
| Boxengasse | `pit-probe` ×5 Strecken, `pit-gamepad-probe`, Feldrennen mit KI-Stopps (Cathedral 4, Thunderforge 2+2+1) | Engine |
| KI: Stau, Stillstand, Rücksetzschleife | `FOUNDATION_STUCK`/`FOUNDATION_RECOVERY` in allen Rennen; **eine Schleife gefunden und behoben (§2)**; sonst keine Schleife, kein Stillstand | Engine |
| KI: Kollisionen | Kontakte je Rennen 8–41 (§1), ohne Folgefehler; `reactions_isolation` | Engine + Lua |
| KI: korrektes Rennende | `FOUNDATION_PASS`: alle zwölf Fahrer mit voller Rundenzahl | Engine |
| Meisterschaft / Co-op / Pitstop | im Scope (Alpha-01-Matrix) und mit den Proben aus §4 und §3 getestet (Riff Rewind: nicht neu gelaufen, `DOC`) | Engine |
| Alle Fahrer/Karts mindestens einmal | in jedem der 22 Rennen alle zwölf (§1) | Engine |
