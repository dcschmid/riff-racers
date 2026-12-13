# Sprint 5 – Regressionstests (Register)

Stand: 2026-12-03. Dieses Register wächst mit den Paketen: pro Paket die Gate-Module (`tools/validation/lua_modules.py`, Pins in `tests/test_validate_suite.py`), ihre Proben und die Befehle. Die Gates prüfen Regeln, nie ein Würfelergebnis. Wo ein Paket ein Verhalten nur beobachtet hat, steht die Messung im Paketdokument (`packages/S5-xx.md`) und in `baseline/`.

## 1. Gates der Pakete (Lua-Module des vollen und des schnellen Laufs)

| Paket | Modul (`tests/…lua`) | Gegenstand | Probe |
|---|---|---|---|
| S5-05 | `longitudinal_feel` | Längsgefühl | Paketdatei |
| S5-06 | `steering_feel` | Lenkgefühl | Paketdatei |
| S5-07 | `grip_surfaces` | Haftung und Untergründe | Paketdatei |
| S5-08 | `drift_feel` | Drift | Paketdatei |
| S5-09 | `impact_feel` | Kontakte | Paketdatei |
| S5-10 | `feedback_sync` | Rückmeldung und Federung | Paketdatei |
| S5-11 | `tyre_model` | Reifenmodell | `tools/validation/tyre_probe.lua` |
| S5-12 | `tyre_damage` | Reifenschäden | `tools/validation/damage_probe.lua` |
| S5-13 | `wet_line` | Wetter und abtrocknende Ideallinie | `tools/validation/wet_line_probe.lua` |
| S5-14 | `race_length` | Rennprofile und Boxenregeln | `tools/validation/race_length_probe.lua` |
| S5-15 | `pit_lane` | Boxeneinfahrt, Stellplatz, Ausfahrt, Störfälle | `tools/validation/pit_lane_probe.lua` |
| S5-16 | `pit_service` | Reifenwechsel, Servicezeit, Crew-Events | `tools/validation/pit_service_probe.lua` |
| S5-17 | `pit_advice` | Vorrenn-Reifenwahl, Pit-Empfehlungen | `tools/validation/pit_advice_probe.lua` |
| S5-18 | `pit_tactics` | Undercut, Overcut, Verkehr nach Pitout, Gassenzeit der Strategie | `tools/validation/pit_tactics_probe.lua` |
| S5-19 | `pit_individual` | Individuelle Boxenentscheidungen der zwölf Fahrer, Schutz der Persönlichkeit | `tools/validation/pit_strategy_probe.lua` |
| S5-20 | `track_elements` | Register der Abkürzungen und Sprünge der fünf Strecken, Landestreifen, Mundloch und Gate; ab S5-21 je zwei Zeilen zur Rampengeometrie der Speaker-Jump-Rampen (freie Gasse −0,25 bis +4,0 m, 9,5 / 5,0 m breit) der Kicker-Rampen (−1,9 bis +2,7 m, 6,2 / 4,4 m) und der Gap-/Bell-Rampen (4,0 m freie Gasse, 8,0 / 5,0 m) | `tools/validation/track_elements_probe.lua`, `tools/validation/track_elements_engine.py`, `tools/validation/ramp_probe.py` (S5-21, Engine, kein Teil von validate) |

## 2. S5-14: die fünf Profiltests und die Boxenregeln (`tests/race_length.lua`, 330 Assertions, 10 s)

| Test | Profil | Was er festhält |
|---|---|---|
| PT-1 | Warm-Up, 3 Runden | 12 Fahrer auf jeder Strecke; kein unbeschädigter Satz bittet in keinem Zustand um die Gasse (Raster 5 Zustände × 2 Schäden × 7 Zeitpunkte); Handstopp erlaubt und rücknehmbar |
| PT-2 | Opening Act, 5 Runden | 12 Fahrer; frischer Satz nie, Schlussrunde nie; ein Satz mit 0,3 nach einer Runde lässt den größten Teil des Feldes draußen (höchstens 6 von 12) |
| PT-3 | Headliner, 7 Runden | dasselbe; ein sehr verschlissener Satz bittet fast alle (≥ 10 von 12) |
| PT-4 | Encore, 9 Runden | frischer Satz nie; ein Satz mit 0,3 nach einer Runde bittet fast alle (≥ 10); Anzahl nie kleiner als im kürzeren Rennen |
| PT-5 | Legendary Set, 11 Runden | dasselbe; ruinierter Satz fragt für `DAMAGE`, nie in der Schlussrunde |

Dazu in jedem Profil auf allen fünf Strecken (25 echte Sitzungen): Rundenzahl `session.track.laps = session.race.track.laps`, zwölf Fahrer, leeres Stoppprotokoll, Profil-Kennung, gemeinsame Streckendaten unverändert; fünf Profile in den Daten, keine Pflichtstopp-Begriffe in Daten und Code, der Rennmanager kennt weder Reifen noch Stopps, die KI ruft den alten festen Stintplan nie auf. **Mutationen** (jeweils rot): eine Stoppflicht nach 40 % des Rennens in `strategy.lua` (`opening_act: fresh rubber after 3 laps: nobody stops (11)`), Opening Act mit 6 Runden (`opening_act: 5 laps, 12 racers in the data`). Nicht rot wird das Entfernen der Warm-Up-Sperre `laps<=3`, weil sie ein zweiter Riegel hinter den Kosten ist (§10.2 in `03-tire-and-pitstop-strategy.md`).

Ganze Rennen (Zielzeiten, Rundenzählung, Reihenfolge, Neustart, letzte Runde) laufen nicht im Gate, sondern in der Probe (rund 15 min parallel, Rohdaten `baseline/S5-14-race-length-probe.txt`): 23 Feldrennen, alle zählen genau die Runden des Profils, die Zielzeit ist die Summe der Rundenzeiten, die Reihenfolge folgt den Zeiten, ein Neustart ergibt dasselbe Rennen.

## 3. S5-15: die Zustandsmaschine der Gasse (`tests/pit_lane.lua`, 69 Assertions, rund 30 s)

Synthetische Gasse (240 m, zwei Bays) und echter Manager; ein Takt je Tick, das Kart fährt mit dem Tempo, das die Gasse schreibt, und steht, solange das Bay es hält.

| Test | Was er festhält |
|---|---|
| PL-T1 | Eine Anfrage geht die Leiter genau einmal und in Reihenfolge (`REQUESTED > ENTRY > SPEED_LIMITED > APPROACH > STOPPED > SERVICING > RELEASE > EXIT > MERGE > RACING`), ein Satz je Besuch, vollständiger Eintrag, kein offener Eintrag, kein Bay, Steuerung frei |
| PL-T2 | Zwei Fahrer gleichzeitig: zwei Bays, ein Halter je Bay, `busy` stimmt mit den Karts, nur Vorwärtszustände, jeder Zustand endet innerhalb seiner Grenze, ein Satz je Fahrer |
| PL-T3 | Drei Fahrer, zwei Bays: der Dritte wartet, alle fahren wieder, höchstens ein Satz je Fahrer, kein Bay bleibt belegt |
| PL-T4 | Verlust der Gasse in Einfahrt, Anfahrt, Service und Ausfahrt: `RACING` nach der Haltezeit, Bay und Steuerung frei, Eintrag geschlossen (`lane_lost_at`, `aborted` genau ohne Satz, nie `merged_at`), kein zweiter Satz, der nächste Besuch ist ein neuer vollständiger Eintrag mit einem Satz |
| PL-T5 | Ein Kart auf der Gasse ohne Anfrage bleibt `RACING`, schreibt keine Pace, öffnet keinen Eintrag |
| PL-T6 | 201 Tastendrücke: ungerade bleibt anhängig, gerade nimmt zurück; eine Anfrage fern der Gasse verfällt nach der Haltezeit ohne Eintrag und Bay |
| PL-T7 | Sofort wieder bitten nach dem Merge: neuer Besuch mit eigenem Eintrag und einem weiteren Satz |

Auf den fünf echten Gassen mit zwölf Fahrern läuft die Probe (Rohdaten `baseline/S5-15-pit-lane-probe.txt`, Befehle in `03-tire-and-pitstop-strategy.md` §11.8). Mutation: ohne die drei Zeilen des Fixes in `manager.lua` ist PL-T4 rot (Eintrag bleibt offen).

## 4. S5-16: der Service und die Crew (`tests/pit_service.lua`, 125 Assertions, rund 25 s)

Synthetische Gasse und echter Manager für die Zeitleiste; eine echte Sitzung von Iron Chorus für das Rennende und den Neustart.

| Test | Was er festhält |
|---|---|
| PS-T1 | Ein Stopp Tick für Tick: Dauer im Fenster 2 bis 4 s; ein `tyres_fitted` bei `0,74·D` (auf zwei Ticks); das Bild („Räder sitzen“) kippt im selben Tick; neuer Satz (`set` +1, Zustand 1, Schaden, Scheuern, Überlast, Ursache gelöscht); Steuerung in jedem Tick des Service gehalten, in der Freigabe frei; Freigabe nicht vor `D + release_check` und nicht nach der Haltegrenze; Chef-Release im Tick des Ereignisses |
| PS-T2 | Freigabe von einer vollen Gasse gehalten (Service lange über `0,74`): ein Satz, eine Freigabe; ein doppelt gesendetes `tyres_fitted` ändert keinen Reifen |
| PS-T3 | Dauer je Fahrer, Runde und Saat wiederholbar (31 Runden), im Fenster, über das Fenster verteilt |
| PS-T4 | Zwei Fahrer fast zugleich: je ein Satz, eine Freigabe, jeder nach seiner eigenen Uhr |
| PS-T5 | Die Crew-Module (`pit_service`, `service_motion`, `audio/pit`) schreiben weder Zustand, Satz, Uhr noch Ergebnis; nur der Service des Managers ruft `tyres.reset` (Damage, Strategie, Berater, Wahl, KI, Rennmanager nicht) |
| PS-T6 | Rennende (Phase nicht `racing`) mitten im Service: kein Satz, keine Freigabe, kein Ereignis (mit Gegenprobe: im laufenden Rennen derselbe Service fertig); neue Sitzung sauber |

Mutationen, alle rot: `0,80` statt `0,74` in `manager.lua`; ohne `if p.fitted then return end`; ohne `release_check`.

## 5. S5-17: Vorrenn-Wahl und Empfehlungen (`tests/pit_advice.lua`, 2755 Assertions, rund 3 s)

Echte Sitzungen der echten Laufzeit für das Gitter und für das geglaubte Wetter; der Berater auf dem Prüfstand von `tests/pitstop.lua` für die Grenzen.

| Test | Was er festhält |
|---|---|
| PA-T1 | Vorrennen (5 Strecken-/Szenario-Paare): Vorauswahl = Empfehlung und angeboten; jede Sorte wird genommen oder (nicht angeboten) abgelehnt, ohne etwas zu ändern; die gewählte Sorte steht beim Start am Kart; elf KI-Fahrer auf ihrem `grid_tyres`; ab GO gesperrt; Wiederholung (gleiche Saat) behält die Wahl, andere Saat und nicht angebotene Sorte nicht |
| PA-T2 | Jede Meldungsart (7) hat Grund, Dringlichkeit, Text in Worten; eine Stoppmeldung nennt einen gültigen Reifen, `final` keinen; Grenzen aus `pitstop.json`; Rangfolge Schaden, Straße, Verschleiß; die letzte Runde ruft nie einen Stopp; gleiche Lage, gleiche Meldung |
| PA-T3 | 960 Zustände einer echten Zeitleiste: der Standard der Gasse ist die von der Meldung genannte Sorte, sonst der Aufruf des Fahrers; jede genannte Sorte ist angeboten; Zustände, in denen Meldung und Aufruf auseinandergehen, kommen vor (80) |
| PA-T4 | Zwischenspeicher: ein Satz im selben Tick, Schadensband, Anfrage, Runde, zurückgesetzte Uhr machen die alte Meldung ungültig; innerhalb 0,4 s bei gleichem Zustand dieselbe Antwort; danach neu; die Meldung trägt `reason`, `compound`, `time` |
| PA-T5 | Der Standard der Gasse wird einmal je Besuch gerechnet, ändert sich nicht, wenn das geglaubte Wetter wechselt; aufgelegt wird der gezeigte Satz; die Wahl des Menschen schlägt ihn; eine neue Anfrage vergisst beide |
| PA-T6 | Berater, Wahl, Prognose und `road_call.lua` schreiben weder Satz, Zustand, Uhr noch Ergebnis und senden kein Ereignis; der Berater schreibt nur `kart.assist_cache` |

Mutationen, alle rot: Standard jede Sekunde neu gerechnet; der Service ignoriert den gezeigten Standard; der Standard ignoriert die Meldung; Zwischenspeicher ohne Stempel; Meldung ohne Sorte; schwerer Schaden nicht vor der Straße.

## 6. S5-18: Taktik und Verkehr (`tests/pit_tactics.lua`, 48 Assertions, rund 1 s)

Konstruierte Startlagen auf dem Zwölf-Fahrer-Prüfstand von `tests/strategy.lua` (ohne Engine, ohne Rennen); die Rechnung der Strategie gegen die Rechnung, der sie folgen muss.

| Test | Was er festhält |
|---|---|
| PT-T1 | Die Gassenzeit der fünf Strecken und der Standard liegen im gemessenen Band (12,5 bis 16,5 s, Abstand zu 14,0 / 15,0 / 15,0 / 14,0 / 14,5 höchstens 2 s); drei gemessene Stopps ziehen den Glauben auf die Gasse |
| PT-T2 | Früh stoppen und lang fahren: abgenutzter Satz früh stoppt (`TYRES`), brauchbarer Satz spät bleibt draußen; die Schwelle des Stopps liegt früh höher als spät |
| PT-T3 | Freier gegen besetzter Ausgang: die Kostendifferenz ist genau `Anzahl · traffic_cost`, Bleiben ist gleich |
| PT-T4 | Undercut: abgenutzter Rivale vorn hebt den Vorteil, außerhalb von `undercut_gap` ändert er nichts; Rivale in der Bucht senkt ihn; der Fahrer in der Gasse ist kein Nachbar auf der Straße |
| PT-T5 | Wettersprung: nasse Straße unter dem trockenen Satz macht Bleiben teurer und den Stopp wertvoller |
| PT-T6 | Zustandswechsel ohne Zeitgewinn: die Restschuld fällt entlang der Gasse von 1 auf 0, nie darunter oder darüber |
| PT-T7 | Protokoll: der Stopp der KI trägt Grund und `plan_*`, der des Menschen keinen Plan |

Mutationen, alle rot: alte Gassenwerte; Verkehr nicht gezählt; Gasse schuldet im Warten nichts; Plan nicht im Protokoll.

Angepasst wurden drei Schranken, die die alte Gassenzeit einbauten: `tests/race_length.lua` (Satz 0,3 nach einer Runde im 5-Runden-Rennen: höchstens 8 statt 6 von 12 fragen; der Satz ist ein Zustand, den kein Rennen erreicht), `tests/strategy.lua` Abschnitt 8 (Verschleiß der Streuungsprobe 0,08 statt 0,10 je Runde: dieselbe Streuung der Stopprunden in ganzen Rennen, 03 §14.3) und `tests/hud_tactics.lua` (die Rejoin-Schätzung der Vorschau P5-6 statt P6-12: die Rechnung folgt der Gassenzeit).

## 7. S5-19: individuelle Boxenentscheidungen (`tests/pit_individual.lua`, 141 Assertions, rund 1 s)

Konstruierte Zustände auf dem Zwölf-Fahrer-Prüfstand von `tests/strategy.lua`; schützt die Persönlichkeit der Fahrer (nur lesen) und die Quelle der Unterschiede.

| Test | Was er festhält |
|---|---|
| PI-T1 | Temperament ist Ursache: ein ruhiger und ein kühner Fahrer wiegen denselben Stopp mit verschiedenem Margin; die Strategie liest nur `risk`, `patience`, `stubborn`, `composure` und die Wetterfertigkeit (Wächter über die Persönlichkeit) und schreibt nichts |
| PI-T2 | Wahrnehmungsfehler begrenzt: Margin gleicher Fahrer streut höchstens `margin_noise`, der Vorteil höchstens um den Wert eines Fehlgefühls von 10 % am Satz (+ 2 s); derselbe Zustand gibt dieselbe Entscheidung |
| PI-T3 | Schaden eines Fahrers: ändert nur die Entscheidung seiner Nachbarn (mindestens 9 von 11 unverändert), er selbst stoppt mit `DAMAGE`, ohne Schaden nicht |
| PI-T4 | Ein Wagen in der Bucht verändert die Rechnung der Fahrer um ihn und liefert für alle anderen elf eine Rechnung |
| PI-T5 | Kurze Rennen: Warm-Up ohne Entscheidung (außer Schaden), frischer Satz im 5-Runden-Rennen ohne Stopp |
| PI-T6 | Wetterwette: ein kühner Fahrer findet Regenreifen im Vergleich zu Speedreifen höchstens so teuer wie ein ruhiger |
| PI-T7 | Jede Entscheidung nennt ihre Ursache und die Zahlen; `pit` ist nur der Vorteil über dem Margin ohne gehaltenen Grund |

Mutationen, alle rot: zusätzliches Merkmal (`nerve`) gelesen; Wahrnehmungsrauschen auf 40 %; Schreiben in den Fahrer; Schaden eines Fahrers wirkt auf alle.

## 8. S5-20: das Elementregister (`tests/track_elements.lua`, 297 Assertions seit S5-25, rund 1 s)

Gegen die echten, von der Laufzeit gebauten Strecken (kein Rennen, keine Engine); schreibt den Bestand fest (Zahl und Namen), damit eine Änderung das Register (`04-shortcuts-and-jumps.md`) mitzieht, und prüft jedes Element gegen die Regeln, auf die der Routencode sich schon stützt.

| Test | Was er festhält |
|---|---|
| TE-T1 | Register: je Strecke die Abkürzungen und Rampen nach Namen (11 und 16), Rampenpaar = sichere und riskante Rampe auf einem Knoten, gegenüberliegende Seiten, die riskante schmaler und stärker, Zahl der Sprungstellen (1/1/2/1/1), Routensprünge nach Namen |
| TE-T2 | Rampen: Rahmen und Größe; jede Straßenrampe hat einen Landestreifen mit Güte (sauber/perfekt, nur der riskante zahlt Schub); der Anfang des Streifens ist mit mindestens 5 m/s Reserve unter dem Höchsttempo erreichbar; ein Routensprung hat keinen eigenen Streifen und gehört zu einer Brücke mit Luftstück und Sprungtempo der KI |
| TE-T3 | Abkürzungen: Entry-Gate ist ein Race-Gate, Knoten auf der Straße, die Route kürzer als die Straße (nicht unter der Hälfte), Start und Rückkehr auf der Straße, Gates/Zeitlimit/Ausfahrtsschub, KI-Zahlen und Eigenschaft, genau die Routen mit Luftstück verlangen ein Sprungtempo, mindestens ein Wiedereinstiegspunkt auf der Strecke |
| TE-T4 | Mundloch und Gate: kein Race-Gate am Mundloch und mindestens 10 m Anlauf zwischen dem Gate davor und dem Mundloch; **einzige festgeschriebene Ausnahme** `maintenance_cut` (Gate 16 am Mundloch, 0 m; O-78): ändert sich die Lage, schlägt das Gate an und Register und O-78 sind nachzuziehen |
| TE-T5 (Sprint 6 I01-T08) | Fehlbestand: Razorline Riot B ist benannt; Iron Chorus B ist seit I01-T08 die BACKSTAGE STEP (Routensprung `backstage_step` mit `step_kicker`, Register 12 Abkürzungen / 17 Rampen), Cathedral Circuit hat keine Lücke |
| TE-T6 (S5-21, Sprint 6 I01-T07) | Iron Chorus, Speaker Jump / Iron Leap: freie Gasse zwischen den Rampen von −1,5 bis +4,0 m und Breiten 8,5 / 6,0 m (seit I01-T07; vorher −0,25 bis +4,0 m und 9,5 / 5,0 m, darauf beziehen sich die Engine-Läufe in `04-shortcuts-and-jumps.md` §10), die Grube (`deck_gaps`) beginnt an der Lippe der Risiko-Rampe und am Rand der Gasse, die KI nimmt die Risiko-Rampe erst ab einer Geschwindigkeit, die die Grube überspringt; Mutation Breite 9,0: rot |
| TE-T7 (S5-22) | Razorline Riot, Kicker: freie Gasse zwischen den Rampen von −1,9 bis +2,7 m und Breiten 6,2 / 4,4 m (die Ergebnisse in `04-shortcuts-and-jumps.md` §11 hängen daran); Mutation Breite 4,5: rot |
| TE-T8 (S5-23) | Cathedral Circuit, Gap und Bell: freie Gasse zwischen den Rampen (Gap −1,0 bis +3,0 m, Bell −3,0 bis +1,0 m) und Breiten 8,0 / 5,0 m (die Ergebnisse in `04-shortcuts-and-jumps.md` §12 hängen daran); Mutation Breite 8,5: rot |
| TE-T9 (S5-23 Nachtrag) | Pendel und Gargoyles: `RIFF_TRACK=cathedral_of_ash xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> hazard bell_pendulum 4.2 60 68 76 84 92 100 108 116 124` (und `gargoyle_1`, Spuren 0 / 6 / -6); `RAMP_HOLD_LANE=1 RAMP_BEFORE=125 … bell_normal s22`; Census zählt `hazard_hit` (`track_elements_probe.lua census`). Messwerkzeuge, keine Pass-Schwelle; Ergebnisse in `04-shortcuts-and-jumps.md` §12.8 |
| TE-T10 (S5-24) | Thunderforge, Hammer: freie Gasse zwischen den Rampen von −1,0 bis +3,5 m und Breiten 9,0 / 5,0 m (die Ergebnisse in `04-shortcuts-and-jumps.md` §13 hängen daran); Mutation Breite 9,5: rot (295 Assertions). In `tests/thunderforge_cuts.lua` (83 Prüfungen, davor 70): **O-78**, `special.think` macht die KI am Mundloch bereit (`entry_ready`): nur `maintenance_cut` ist ein Gate früher bereit, jede andere Route nur beim Entry-Gate, zwei Gates davor und danach nie; ohne die Korrektur rot. Bit-Beweis der anderen Strecken: `census` zeigt `DIGEST`, 16 von 16 Rennen identisch (`baseline/S5-24-thunderforge-o78-bitcompare.txt`) |
| TE-T11 (S5-25) | Frostfire Run, Valhalla: freie Gasse zwischen den Rampen von −1,0 bis +3,5 m und Breiten 9,0 / 5,0 m (die Ergebnisse in `04-shortcuts-and-jumps.md` §14 hängen daran; der Pin ist der des Hammer, jetzt für beide Strecken); Mutation Risiko-Breite 5,5 in `track.lua`: rot (`found -1.0 to 3.25`), danach zurückgesetzt (297 Assertions) |

Mutationen, alle rot: Mundloch-Ausnahme entfernt; eine zusätzliche Abkürzung erwartet; eine dritte Sprungstelle erwartet; Routenlänge umgekehrt; Landetempo-Grenze verschärft.

## 8a. S5-26: Fairnessvergleich und Regression (`tests/test_fairness_compare.py`, Census mit Beobachtung)

Gegen die echten Strecken und die echte KI im Zwölferfeld (kein Spielcode geändert): vergleicht alle elf Abkürzungen und 16 Rampen unter denselben Bedingungen, belegt die Rennintegrität und prüft, dass kein Sprung unsichtbar korrigiert wird. Auswertung `04-shortcuts-and-jumps.md` §15, Rohdaten `baseline/S5-26-*.txt`.

| Test | Was er festhält |
|---|---|
| FC-T1 | Gate-Reihenfolge je Fahrer (`passed` wächst um genau 1, Nachfolger des letzten Gates), höchstens ein Gate je Tick; Verletzungen müssen **0** sein |
| FC-T2 | Platzvergabe alle 0,5 s: eine Permutation 1..12, Rang gegen Fortschritt, Fertige vor Unfertigen; Zielreihenfolge nach Zielzeit, volle Rundenzahl, `Runden × Gates` Überquerungen je Fahrer |
| FC-T3 | Routenereignisse: jedes `complete`/`failed` gehört zu einem `enter` derselben Route, keine Route am Rennende offen, Einfahrt nur beim Entry-Gate |
| FC-T4 | Flugbahn: jeder fliegende Kart rückt in zwei Ticks hintereinander um `Geschwindigkeit × dt` weiter; Abweichungen über 2 cm müssen einem Kartkontakt oder einer Wand zugeordnet sein (ungeklärt = 0); Mutation (Versatz 0,3 m) muss gefunden werden |
| FC-T5 | Vergleich: Gewinn, Verlust, Erfolgsquote mit Wilson-Intervall und Break-even je Route und Bedingung (trocken, nass, verschlissen) aus den Rohdateien; `tests/test_fairness_compare.py` (5 Tests) hält Parser und Arithmetik an erfundenen Zeilen mit bekannten Antworten fest |
| FC-T6 | Geschützte KI: `sha256sum -c docs/engineering/gameplay-sprint-5/protected-paths.sha256` (52 Dateien), `game.project`-Hash `e2e0641a…`, `git diff` auf `game/` leer; die Beobachtung ändert kein Rennen (`DIGEST` der Zusatzläufe gleich dem Hauptlauf) |

Messmodi von `tools/validation/track_elements_probe.lua census <Profil> <Strecke> <Rennsaat> <Wettersaat> <Szenario|-> [Reifenzustand]`: Szenario `-` (klar), `rain_front`, `snow_front`; der letzte Parameter hält den Reifenzustand **nur an den Risikostellen** auf `min(echt, Wert)` (Testvoraussetzung für Verschleiß); Ausgabe `TE CENSUS … ROUTE | RAMP | ORDER | ORDER_STEP | ORDER_PLACES | FLIGHT | FLIGHT_RAMP | ENTRY | DIGEST`.

## 9. Befehle

```text
python3 tools/validation/run_lua.py tests/pit_lane.lua
./tools/validate --quick                      # enthält alle Gates der Tabelle in Abschnitt 1
tools/validation/race_length_probe.sh OUT 12  # die Feldrennen der Probe S5-14, parallel
python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua stress iron_chorus 731   # S5-15, Probe
python3 tools/validation/run_lua.py tests/pit_service.lua
python3 tools/validation/run_lua.py tools/validation/pit_service_probe.lua timeline iron_chorus 731   # S5-16, Probe
python3 tools/validation/run_lua.py tests/pit_advice.lua
python3 tools/validation/run_lua.py tools/validation/pit_advice_probe.lua advice iron_chorus storm 2 wet 260   # S5-17, Probe
python3 tools/validation/run_lua.py tests/pit_tactics.lua
python3 tools/validation/run_lua.py tools/validation/pit_tactics_probe.lua loss iron_chorus 731 7   # S5-18, Probe
python3 tools/validation/run_lua.py tests/pit_individual.lua
python3 tools/validation/run_lua.py tools/validation/pit_strategy_probe.lua fleet encore iron_chorus 731 11 stable_clear   # S5-19, Probe
python3 tools/validation/run_lua.py tests/track_elements.lua
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua register   # S5-20, Register; census/approach: 04-shortcuts-and-jumps.md Abschnitt 8
xvfb-run -a python3 tools/validation/track_elements_engine.py build/engines/debug/combined/x86_64-linux/dmengine   # S5-20, Engine, elf Routen
xvfb-run -a python3 tools/validation/ramp_probe.py build/engines/debug/combined/x86_64-linux/dmengine speaker_risk [s12 .. s25 a10 a20 late road22]   # S5-21, Rampe, Gamepad-Pfad; RIFF_TRACK=<strecke>, RAMP_ROAD_LANE=2 für die Referenz
xvfb-run -a python3 tools/validation/ramp_probe.py build/engines/debug/combined/x86_64-linux/dmengine route amp_cut [pad pad_noisy road]   # S5-21, Abkürzung, Gamepad-Pfad
RAMP_SIZE=1280x720 RAMP_SHOTS=1.5,2.4,3.6 xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/validation/ramp_probe.py <dmengine> speaker_risk s22   # S5-21, Bilder in build/evidence/s5-21-shots/
RIFF_TRACK=razorline_riot xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> route catwalk_cut pad pad_noisy road pad25 road25 pad18 road18 pad14 road14 pad10 road10 lat15 lat30 lat45 lat60 lat90 dog20 dog40 dog60 dog90 dog120   # S5-22, Catwalk Cut
RIFF_TRACK=razorline_riot RAMP_ROAD_LANE=0.4 xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> kicker_normal road22 road25   # S5-22, Referenz auf der freien Spur +0,4 m
RIFF_TRACK=razorline_riot xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> route catwalk_cut road fall10 fall14 pad15 pad16 pad17   # S5-22 O-87/O-89: Sturz auf der Basis von S5-20, Mindesttempo
RIFF_TRACK=cathedral_of_ash RAMP_ROAD_LANE=1.0 xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> gap_normal road22 road25   # S5-23, Referenz Gap (Bell: -1.0); Rampen s12..s25 mit s16 s17 s23
RIFF_TRACK=cathedral_of_ash RAMP_BEFORE=125 xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> bell_normal s22   # S5-23, Anfahrt durch das Pendel
RAMP_SIZE=1280x720 RAMP_SHOTS=2.5 xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/validation/ramp_probe.py <dmengine> route catwalk_cut pad   # S5-22: EIN Bild je Lauf
RIFF_EXTRA_CONFIG=racing.weather_state=heavy_rain xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> ...   # erzwungener Starkregen
RIFF_TRACK=machine_reign xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> route broken_bridge pad pad_noisy road pad25 road25 pad18 road18 pad17 pad16 pad15 pad14 road14 pad10 road10 lat15 lat30 lat60 lat90 dog20 dog40 dog60 dog90 dog120 fall10 fall14   # S5-24, Broken Bridge (Furnace Cut, Maintenance Tunnel: ohne pad17/pad16/pad15/fall*)
RIFF_TRACK=machine_reign RAMP_ROAD_LANE=1.2 xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> hammer_normal s12 s14 s15 s16 s17 s18 s19 s20 s21 s22 s23 s25 a10 a20 late road22 road25   # S5-24, Hammer (hammer_risk ebenso)
RIFF_TRACK=machine_reign xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> hazard hammer_1 6.0 60 76 92 108 124 140 --timeout 45   # S5-24, Pressen (hammer_2 -5.5, Freigasse 1.2; Spur -7 an den Düsen: Rückholschleife des Piloten, Lauf bis Zeitlimit)
RIFF_TRACK=machine_reign RAMP_HOLD_LANE=1 RAMP_BEFORE=217 xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> hammer_risk s22 --timeout 60   # S5-24, Anfahrt durch die Pressen (RAMP_BEFORE 185 bis 265)
RIFF_TRACK=frostfire_run RAMP_ROAD_LANE=1.2 xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> valhalla_normal s12 s14 s15 s16 s17 s18 s19 s20 s21 s22 s23 s25 a10 a20 late road22 road25   # S5-25, Valhalla (valhalla_risk ebenso)
RIFF_TRACK=frostfire_run xvfb-run -a python3 tools/validation/ramp_probe.py <dmengine> route hellfire_leap pad pad25 pad24 pad23 pad21 pad20 pad19 pad18 pad14 pad10 fall10 fall14 road road25 road18 lat15 lat30 lat60 lat90 dog20 dog40 dog60 dog90 dog120   # S5-25, Fenster der Hellfire Leap (21 m/s); Schnee: RIFF_EXTRA_CONFIG=racing.weather_state=heavy_snow
lua tools/validation/track_elements_probe.lua census headliner frostfire_run 731 41 snow_front   # S5-25, Schnee-Rennen (Aufruf über tools/validation/run_lua.py)
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua census headliner machine_reign 731 11   # S5-24: letzte Zeile DIGEST = Fingerabdruck des Rennens (Bit-Vergleich vor/nach einem KI-Eingriff)
```

## 8b. S5-26 Nachtrag: `tests/route_progress.lua` (72 Assertions, O-107 und O-108)

| Test | Was er festhält |
|---|---|
| RP-T1 | Fortschrittswert einer aktiven Route (alle elf Routen von Cathedral Circuit und Frostfire Run): bei der Aktivierung gleich dem Straßenwert des Ticks davor (höchstens 1 m Abweichung), am letzten Punkt gleich dem Straßenwert der Rückkehr (1,5 m), wächst entlang der Route, ohne aktive Route kein Wert; Mutation `routes.lua` alter Stand: rot |
| RP-T2 | Reifen und Route: die Hellfire Leap wird mit Satz 0,20 und 0,10 nicht gewählt, auch bei 31 m/s (Schub); mit Satz 0,30 / 0,50 / 1 und ohne Satz wie vorher; Mutation `special.lua` alter Stand: rot |

## 10. S5-26: Befehle

```text
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua census headliner iron_chorus 731 11            # klar; letzte Zeile DIGEST
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua census headliner cathedral_of_ash 731 21 rain_front   # Regen
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua census headliner frostfire_run 731 41 snow_front     # Schnee
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua census headliner frostfire_run 731 11 - 0.15        # verschlissen (Zustand 0,15 an den Risikostellen)
python3 tools/validation/fairness_compare.py census docs/engineering/gameplay-sprint-5/baseline/S5-26-census-*.txt --engine docs/engineering/gameplay-sprint-5/baseline/S5-2[1-5]-*routes*.txt docs/engineering/gameplay-sprint-5/baseline/S5-23-cathedral-*.txt
python3 -m unittest tests.test_fairness_compare
python3 tools/validation/run_lua.py tests/vfx_jumps.lua
sha256sum -c docs/engineering/gameplay-sprint-5/protected-paths.sha256
python3 tools/validation/run_lua.py tests/route_progress.lua            # S5-26 Nachtrag: Fortschrittswert und Reifen-Entscheidung (152. Modul)
python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua census headliner frostfire_run 731 11 - 0.20   # nach O-108: 0 Einfahrten der Hellfire Leap
```

Erwartet: `fairness_compare.py` meldet `Verletzungen: … 0` in jeder Kategorie und `ungeklärt 0` bei den Flugabweichungen; die Fingerabdrücke der klaren Frostfire-Rennen sind 731 `2e835ab1`, 741 `eaf1fa4c`; ein Rennen dauert 11 bis 13 Minuten (CPU, `nice -n 5`), acht bis zwölf lassen sich parallel fahren. Fallen der Werkzeuge: kein `pkill -f` und kein `pgrep -f` mit dem eigenen Muster (beendet die eigene Shell); `sleep` ist in dieser Umgebung gesperrt; `xargs -L 1` hängt bei Leerzeichen am Zeilenende die nächste Zeile an.

## 11. S5-27: die Schwierigkeitsmatrix (Messwerkzeug, kein Gate)

| Test | Was er festhält |
|---|---|
| DM-T1 | `tests/test_difficulty_matrix_report.py` (6 Fälle, Python): Zellenzahlen (Median, Abstand 1.–2., 1.–12.), nicht gelaufene Zellen sind `NOT TESTED` und nie gefüllt, Varianten (Regen/Schnee, gedrehter Slot, `pack0`) stehen nicht in der Matrix, Blöcke gleichen Namens bleiben getrennt, Integritätsmeldung bei falscher Rundenzahl und fehlendem Fahrer |
| DM-T2 | `tools/validation/difficulty_matrix_probe.lua` ist kein Gate: ein Rennen dauert 1 bis 15 Minuten (CPU); die 175 Rennen stehen in `baseline/S5-27-matrix-raw.txt`; die 25 Matrixzeilen DM-01..DM-25 stehen in `05-difficulty-balance.md` |
| DM-T3 | Abdeckung der Matrix: fünf Strecken × fünf Profile × drei Saaten (75 Rennen), alle Zellen belegt; **nicht** abgedeckt: Mensch/Gamepad, Engine, Pack0 für Warm-Up bis Encore, Wetter außer Headliner |

Befehle:

```text
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race headliner iron_chorus 731 11 -             # ein Rennen, letzte Zeile DM DIGEST
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race headliner iron_chorus 731 11 - rhythm_kaur   # gedrehter Slot
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race headliner cathedral_of_ash 731 21 rain_front  # Regen
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race legendary_set iron_chorus 731 11 - - pack0     # Messung ohne Pack-Pace (O-02)
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race legendary_set iron_chorus 731 11 - - - slotai   # Slot 1 mit KI-Entscheidungen (O-115)
python3 tools/validation/difficulty_matrix_report.py docs/engineering/gameplay-sprint-5/baseline/S5-27-matrix-raw.txt
python3 -m unittest tests.test_difficulty_matrix_report
```

Erwartet: der Bericht endet mit `Verletzungen: 0`; `DM DIGEST warm_up iron_chorus 731 11 -` ist `dcee26dd`.

## 12. S5-28: die kurzen Profile (Messwerkzeug, kein Gate)

| Test | Was er festhält |
|---|---|
| RB-T1 | `tests/test_difficulty_matrix_report.py` (10 Fälle): zusätzlich zu S5-27 die Rundenleiter ohne Stoppfahrer, der Reifenzustand am Ziel, der Stoppaufwand gegen das Bleiben (Stopprunde gegen die vorige, Strenger-Vergleich), Abstand 1.–2. und Spearman, Höchsttempo KI gegen Slot 1, der `pack0`-Vergleich (NOT TESTED für fehlende Zellen), der Aufruf `--rounds` und die Zählung der `ROUTE`-Zeilen je Runde (fehlen sie, steht dort `NOT MEASURED`) |
| RB-T2 | Wiederholung: `DIGEST` der 45 trockenen Rennen = die Fingerabdrücke aus `baseline/S5-27-matrix-raw.txt` (die Messfelder `tyre_end`, `set_end`, `vmax` und die `ROUTE`-Zeilen ändern kein Rennen); ein Abweichen heißt, das Werkzeug oder der Spielcode hat sich verändert |
| RB-T3 | Schutz: `race_length` (330), `pit_individual` (141), `tyre_model` (1473), `competitive_ai` (160), `ai_calibration` (391), `rivalry` (162) PASS; `protected-paths.sha256` ohne Abweichung; `game.project` unverändert |

Befehle:

```text
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race warm_up razorline_riot 731 11 -            # ein Rennen, `DM ROUTE` je Einfahrt, `DM D ... tyre_end= set_end= vmax=`
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race warm_up razorline_riot 731 11 - - pack0     # dasselbe ohne Pack-Pace (Messung)
python3 tools/validation/difficulty_matrix_report.py --rounds docs/engineering/gameplay-sprint-5/baseline/S5-28-rounds-raw.txt
python3 -m unittest tests.test_difficulty_matrix_report
```

Erwartet: der Bericht endet mit `Verletzungen: 0`; `DM DIGEST warm_up razorline_riot 731 11 -` ist `7cfc6fb1` (ausgeliefert) und `5eaef1ff` (`pack0`).

## 13. S5-29: die langen Profile (Messwerkzeug, kein Gate)

| Test | Was er festhält |
|---|---|
| RL-T1 | `tests/test_difficulty_matrix_report.py` (14 Fälle): zusätzlich zu S5-28 die Stoppzeitpunkte (stärkste Runde, Anteil, NOT TESTED für fehlende Profile), die Endphase (Folge der Rundenenden unter 0,15), die Stoppgründe ohne abgebrochene Besuche, die Schrittzeit, der Gegenversuch `stoplap=k` (Zeit gegen das Rennen ohne Stopp) und der Aufruf `--long` |
| RL-T2 | Wiederholung: `DIGEST` der 30 trockenen `slotai`-Rennen = die Fingerabdrücke aus `baseline/S5-27-matrix-raw.txt`; ein Abweichen heißt, das Werkzeug oder der Spielcode hat sich verändert |
| RL-T3 | Schutz: `race_length` (330), `pit_individual` (141), `tyre_model` (1473), `tyre_damage` (53), `pit_tactics` (48), `competitive_ai` (160), `ai_calibration` (391), `rivalry` (162) PASS; `protected-paths.sha256` ohne Abweichung; `game.project` unverändert |

Befehle:

```text
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race legendary_set cathedral_of_ash 731 11 - - - slotai          # ein langes Rennen (1 bis 15 Minuten)
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race legendary_set cathedral_of_ash 731 11 - - - - stoplap=5     # Slot 1 bestellt genau einen Stopp in Runde 5
python3 tools/validation/difficulty_matrix_report.py --long docs/engineering/gameplay-sprint-5/baseline/S5-29-long-raw.txt
python3 -m unittest tests.test_difficulty_matrix_report
```

Hinweis: die Auswertung liest die Rennen nach (Strecke, Profil, Saat, Wettersaat, Szenario, Mensch, Pack, Slot); die Rohdaten der S5-27 `slotai`-Rennen dürfen nicht zusammen mit `S5-29-long-raw.txt` eingelesen werden (gleiche Schlüssel, ohne `COND`/`STOP`/`TICK`; sie würden die trockenen Rennen überschreiben). Die acht Autopilot-Vergleichsrennen des Gegenversuchs sind deshalb in die Rohdatei hineinkopiert.

## 14. S5-30: der Fairnessvertrag (Gate und Messwerkzeug)

| Test | Was er festhält |
|---|---|
| RL-F1 | `tests/fairness_audit.lua` (Gate, Modul 153 der Lua-Suite, 105 s, `SLOW`, nicht in `--quick`; 203 Prüfungen): **Quelltextprüfung** (Schreiber der Kart-Skalen nur in `zones`, `puddles`, `weather/gameplay`, `main/runtime`, `weather/response`, `main/automation_inspect`; Schreiber von Rennuhr, Rundenuhr und Gate-Tabellen nur `race/manager` und `coop/results`, `rewind/` ausgenommen; Typblindheit der Module für Kart, KI, Wetterwirkung, Pfützen, Linien, Reifen, Schaden, Zonen, Streckenabschnitte, Rennmanager und Kontakt) |
| RL-F2 | dasselbe Gate: **12 Respawn-Proben** (alle Gründe, KI und Mensch): Gates, Rundenzähler und Uhr unverändert, Kart auf der Straße, Straßenmeter nie gewonnen (≤ 0,5 m), Wertungszahl höchstens +10 m (Abkürzung); **Zielintegrität** (Zielzeit = Gate-Durchgang, Platz = Reihenfolge der Zielzeiten, alle im Ziel); **Typunabhängigkeit** (Slot 1 „human“ gegen „ai“ ohne Respawns: gleiche zwölf Zustände bei Tick 2400) |
| RL-F3 | Gegenprobe (einmal von Hand): +3 % Haftung für KI-Karts in `runtime.lua` lässt RL-F2 scheitern; danach zurückgesetzt, `git status --short game` leer |
| RL-F4 | `tests/test_fairness_report.py` (10 Fälle): Zeilenformat, Sprung mit Respawn im selben Schritt ist erklärt, Zähler der Integrität, Respawn-Tabelle, Spitzenwechsel nur bei Wechsel des Führenden, Gegenprobe ohne Pack-Pace, Typtabelle, Wettertabelle |
| RL-F6 | Quelltextprüfung in `tests/fairness_audit.lua` (204 Prüfungen): kein Modul ersetzt `ai.plan` als Ganzes (die Strategie nutzt `ai.pit_plan`); `tests/race_length.lua` und `tests/pit_tactics.lua` setzen und löschen `ai.pit_plan` |
| RL-F5 | Wiederholbarkeit: ein Rennen achtmal gleicher `DIGEST` (`e56e5238`); 24 von 30 Fingerabdrücke der Warm-Up-Rennen nach der Neufahrt gleich zur ersten Fahrt, sechs nicht (erste Fahrt verfälscht, siehe 05 §13.1) |

Befehle:

```text
python3 tools/validation/run_lua.py tests/fairness_audit.lua
python3 tools/validation/run_lua.py tools/validation/fairness_probe.lua race headliner iron_chorus 731 11 - -          # ein Rennen, Slot 1 „human“
python3 tools/validation/run_lua.py tools/validation/fairness_probe.lua race headliner iron_chorus 731 11 - slotai     # Slot 1 als KI
python3 tools/validation/run_lua.py tools/validation/fairness_probe.lua race headliner iron_chorus 731 11 - pack0+fast1=1.08   # Pack-Pace aus, Slot 1 8 % schneller
python3 tools/validation/fairness_report.py docs/engineering/gameplay-sprint-5/baseline/S5-30-fairness-raw.txt
python3 -m unittest tests.test_fairness_report
```

## 15. S5-31: Variation (Gate und Messwerkzeug)

| Test | Was er festhält |
|---|---|
| RL-V1 | `tests/fairness_audit.lua` (205 Prüfungen): in `game/core/{race,ai,kart,pit,track,weather}` und `game/main/runtime.lua` kein `math.random`, `os.time`, `os.clock`, `os.date`; die Variation kommt aus den gesäten Strömen (`ai/random.lua`, `weather/rng.lua`), gleiche Saat gleiches Rennen |
| RL-V2 | `tests/test_variation_report.py` (9 Fälle): Rangkorrelation, Anteil der erklärten Varianz, Streuung über Saaten (verschiedene Sieger, gleiche Zielreihenfolge), identische Ergebnisse gefunden und verschiedene nicht, Stoppmuster, Fingerabdruck-Widerspruch zwischen Dateien, Ereigniszeilen und Ursachentabelle, Zufallsvergleich der Nähe |
| RL-V3 | Wiederholbarkeit: `DM DIGEST` gleicher Schlüssel in mehreren Rohdateien gleich (87 Rennen); ein Widerspruch heißt, Werkzeug oder Spielcode haben sich verändert |

Befehle:

```text
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race headliner iron_chorus 801 11 - - - slotai     # ein Rennen mit gleich gefahrenen Karts
python3 tools/validation/run_lua.py tools/validation/variation_events_probe.lua race headliner iron_chorus 801 21 rain_front       # Ereignisse und Überholungen
python3 tools/validation/variation_report.py docs/engineering/gameplay-sprint-5/baseline/S5-27-matrix-raw.txt docs/engineering/gameplay-sprint-5/baseline/S5-28-rounds-raw.txt docs/engineering/gameplay-sprint-5/baseline/S5-29-long-raw.txt docs/engineering/gameplay-sprint-5/baseline/S5-31-variation-raw.txt docs/engineering/gameplay-sprint-5/baseline/S5-31-variation-repeat-raw.txt docs/engineering/gameplay-sprint-5/baseline/S5-31-variation-events-raw.txt
python3 -m unittest tests.test_variation_report
```

Hinweis: Rohdateien mit `variation-events` im Namen liest der Bericht als `VE`-Zeilen, alle anderen als `DM`-Zeilen.

## 16. S5-32: Ergebnisintegrität (Foto-Finish)

| Test | Was er festhält |
|---|---|
| RL-F7 | `tests/finish_integrity.lua` (62 Prüfungen, Modul 154 in `./tools/validate`): echter Rennmanager mit exakten Sub-Tick-Zielzeiten: Reihenfolge und Zeiten, strikte Grenzen 0,05 / 0,4 s im Detektor und auf der Ergebnisseite, gleicher Tick, exakt gleiche Zeit (niedrigere ID), Mensch im Foto-Finish, zweiter Gate-Durchgang ohne Wirkung, zwölf Fahrer mit Kontakt und Neustart nahe der Linie, frische Sitzung, `restart` und `retry` im Quelltext, ein Aufruf je Paar im selben Tick (O-131), Podiums-Foto-Finish bleibt im vollen Pool (O-132) |
| RL-F8 | `tests/test_finish_integrity_report.py` (7 Fälle): die Auswertung findet fehlende, falsche und überzählige Aufrufe, falsche Plätze, eine zu zeigende Ergebnisseite ohne Aufruf, Fingerabdruck-Widersprüche und ordnet Clips (eigener, aufgegangen, nicht aufgenommen) richtig zu |
| RL-F9 | Ganze Rennen: `finish_integrity_probe.lua` + `finish_integrity_report.py` über `baseline/S5-32-finish-raw.txt`: Abschnitt „Widersprüche“ muss `keine` sagen; Fingerabdrücke zweier Läufe gleich |

Befehle:

```text
python3 tools/validation/run_lua.py tests/finish_integrity.lua
python3 -m unittest tests.test_finish_integrity_report
python3 tools/validation/run_lua.py tools/validation/finish_integrity_probe.lua race warm_up iron_chorus 901 11 - slotai     # ein ganzes Rennen
python3 tools/validation/finish_integrity_report.py docs/engineering/gameplay-sprint-5/baseline/S5-32-finish-raw.txt
```

## 17. S5-33: Highlight-Ereignisse (Quellentreue)

| Test | Was er festhält |
|---|---|
| RL-H1 | `tests/rewind_events.lua` (94 Prüfungen, Modul 155 in `./tools/validate`): Shortcut, Nahe-Verfehlung, Sprung, Luftzeit, Pit, Kontakt, `save` und `winning_pass` nur mit ihrem Ereignis oder Zustand; Position und Zeit des Clips gleich dem Ereignis (Bild des Clips enthält das Kart an der Stelle); ein Ereignis, ein Highlight (Cooldown, Fenster, 2 je Art); Ziel, Abbruch, Neustart, Phase `finished` mischen nichts; `storage.save` hat genau einen Aufrufer (`rewind_save` auf der Seite SAVE HIGHLIGHTS) und `core/rewind/*` schreibt keine Datei; jede gesendete Art hat Wert und Beschriftung (22 Arten) |
| RL-H2 | `tests/test_rewind_events_report.py` (5 Fälle): die Auswertung findet Aufrufe ohne Quelle, falschen Gegner, leichten Kontakt, nicht perfekte Landung, falschen Luftzeit-Moment, fehlendes frühes Ereignis, Runde und Fahrer außerhalb des Rennens, unsortierte oder zu wenige Bilder, Pool-Grenzen, einen nach dem Ziel nicht geschlossenen Recorder; liest `.gz` |
| RL-H3 | Ganze Rennen: `rewind_events_probe.lua` + `rewind_events_report.py` über `baseline/S5-33-rewind-raw.txt.gz`: Abschnitt „Widersprüche“ muss `keine` sagen |

Befehle:

```text
python3 tools/validation/run_lua.py tests/rewind_events.lua
python3 -m unittest tests.test_rewind_events_report
python3 tools/validation/run_lua.py tools/validation/rewind_events_probe.lua race warm_up iron_chorus 951 11 - slotai     # ein ganzes Rennen
python3 tools/validation/rewind_events_report.py docs/engineering/gameplay-sprint-5/baseline/S5-33-rewind-raw.txt.gz
```


## 18. S5-34: Controller und Barrierefreiheit im Rennen

| Test | Was er festhält |
|---|---|
| RC-P1 | `tests/pit_input.lua` (39 Prüfungen, Modul 156 in `./tools/validate`): Standardbelegung LEFT FACE gleich `pad_west`, keine doppelt belegte Taste, ein Druck gleich eine Anforderung, kein Wiederholen beim Halten, andere Tasten fordern nichts an, zwei Pads unabhängig, Pause löscht den Druck, Trennen und Verbinden neutral, Maschinenregel (fordert an, bricht ab, wählt den nächsten Satz, ignoriert in den späten Zuständen) |
| RC-P2 | `tools/validation/pit_pad_stop_probe.py` (Engine, virtuelles Pad): acht Szenarien je Strecke (`stop`, `cancel`, `pick`, `drift`, `double`, `finish`, `actions`, `nobrake`), fünf Strecken, 40 Läufe, jeder prüft Zustandsfolge, Satz, Zähler und Berührungen; `nobrake` hält das dokumentierte Verhalten fest (kein Service bei durchgehendem Gas) |
| RC-P3 | dieselbe Probe mit `PAD_SHOT=<ZUSTAND>[+Sekunden]`, `PAD_SIZE=<B>x<H>`, `PAD_HUD=1`: ein Bild des HUD je Lauf (`build/evidence/pit-pad-shots/`), Szenarien `advice_wear`, `advice_rain` ohne Stopp |
| RC-P4 | `ramp_probe.py` mit `RIFF_EXTRA_CONFIG` (Wetter, Nebel), `RAMP_SIZE`, `RAMP_SHOTS`: ein Bild je Lauf bei Starkregen, Starkschnee und dichtem Nebel |
| RC-P5 | im Lauf dieses Pakets unverändert PASS: `./tools/defold pit-shots --sizes <B>x<H>`, `pre-race-view-smoke` (`grid-rain-skip`, `grid-snow-skip`, `pad-rain`, `commit-snow`), `menu-gamepad-smoke`, `input-smoke`, `show-input --device gamepad` |
| RC-P7 | Farbsimulation: `python3 -I tools/validation/colour_sim.py <Ordner> <Bild> ...` (ein Blatt je Bild mit Deuteranopie, Protanopie, Tritanopie, Graustufen); REDUCED MOTION im Rennen: `PAD_EXTRA="racing.cap_log=1,racing.cap_plan=0:chase,racing.cap_comfort=1,racing.menu_reduced=1"` an `pit_pad_stop_probe.py` (Zeilen `CAPCOMFORT`: `share` 1 gegen 0,5) oder `RIFF_EXTRA_CONFIG="…,racing.menu_probe=1,racing.menu_reduced=3"` an `ramp_probe.py` für das Bild |
| RC-P6 | O-139: `tests/hud_tactics.lua` (167 Prüfungen, 5 für `BRAKE TO STOP`: 120 m Name, 44 m Hinweis mit unveränderter Zeile `NEXT SET`, 46 m Name, im Halt weg) und `tests/pitstop.lua` (176 Prüfungen, `bay_distance` im Readout) |

Befehle:

```text
python3 tools/validation/run_lua.py tests/pit_input.lua
RIFF_TRACK=<strecke> python3 tools/validation/pit_pad_stop_probe.py build/engines/debug/combined/x86_64-linux/dmengine [szenario ...] --timeout 300     # unter xvfb-run -a, einzeln, nie parallel zu anderen Engine-Läufen
PAD_SIZE=1280x720 PAD_SHOT=PIT_APPROACH+1.0 PAD_HUD=1 xvfb-run -a -s "-screen 0 1280x720x24" python3 tools/validation/pit_pad_stop_probe.py <engine> stop --timeout 300
```


## 19. S5-35: Leistungsszenarien auf der Radeon 890M (Belege `09-performance.md` §9)

| ID | Szenario |
|---|---|
| RC-F1 | Gleiche Szene wie S5-04: `python3 "$PWD/tools/validation/perf_baseline.py" <Ordner> --rain` (trocken und Starkregen, 1280×800 und 1280×720, Iron Chorus, 12 Fahrer, drei Läufe, Zustand vor und nach jedem Lauf); Vergleichsregel: unter etwa 10 % nicht belegbar (09 §7) |
| RC-F2 | Verschränkter A/B: `tools/vfx_baseline.py ab … --before-root <git-archive-Baum> --only BL-P01,BL-P06,BL-P10 --radeon-only`, danach `compare`, `seconds` und `pool`; Auswertung nach Median, gepaart, P99 und Flag W/C |
| RC-F3 | Engine-Profiler vorher/nachher bei festen Rennsekunden: `tools/vfx_perf_isolate.py run … --arms before,after --at 41,85,160,240` und `report` |
| RC-F4 | Langes Rennen: `benchmarks/defold-1.14.1/run-benchmark.py … --measure 840 --config racing.difficulty=legendary_set --config racing.race_seed=731`, beide Auflösungen |
| RC-F5 | Pitstop-Welle: `tools/validation/pit_wave_profile.py <Ordner> --before-root <Baum> --reps 2` |
| RC-F6 | Vor jedem Lauf und jeder Wiederholung: Bildschirm entsperrt (`kscreenlocker_greet`, `dpms`), Läufe unter `systemd-inhibit --what=idle:sleep`, nie zwei Engines gleichzeitig, Fremdlast notieren; Läufe bei gesperrtem Bildschirm sind ungültig |
| RC-F7 | Im Lauf dieses Pakets keine Spiel-, `game.project`- oder KI-Änderung: `git diff 148ca0a5 -- game game.project assets` leer (seit dem Nachtrag 2026-12-06 mit der einen Ausnahme `game/main/render_benchmark.lua`, O-146), `protected-paths.sha256` unverändert |
| RC-F8 | Telemetrie an/aus: `tools/vfx_baseline.py arms … --arms before,after,telemetry_on --reps 10` (Arm `telemetry_on` = `racing.ai_telemetry=1 racing.cap_log=1`), danach `pool --a after --b telemetry_on` |
| RC-F9 | Sekunden-Reihe eines langen Rennens: `run-benchmark.py … --measure 840`, danach `vfx_baseline.per_second_from_log(log)` muss die Sekunden ohne Lücke liefern (Teile `RENDER_BENCHMARK_SECONDS_PART`); Lua-Test `tests/perf_benchmark.lua` (Fall 3), Python-Test `tests/test_vfx_perf_compare.py` |
| RC-F10 | Boxenwelle mit Ereignissen: `pit_wave_profile.py … --config racing.devtools=1`, danach `RR_EV`-Zeilen `tyre_damage` (Ursache früher Schadensstopps) |

Lua-Test dieses Pakets: nur `tests/perf_benchmark.lua` (Fall 3, Teile der Sekunden-Zeile); es wurde keine Spiellogik verändert.


## 20. S5-36: Langzeittest und Regression der geschützten Systeme (Belege `09-performance.md` §9.12, `packages/S5-36.md`, `baseline/S5-36-*`)

Dieses Paket ändert **kein Spielverhalten**. Es fügt ein lesendes Werkzeug (`tools/validation/long_race_probe.lua`, kein Teil von `validate`) und zwei Pläne und einen Warteschritt im Soak-Werkzeug von Sprint 3 hinzu (`tools/vfx_soak_run.py`: `s536_long`, `s536_pit_restart`, `retry_in_pit`).

| ID | Szenario | Befehl | Was es festhält |
|---|---|---|---|
| RC-L1 | 11-Runden-Rennen, zwölf KI-Fahrer, Boxenstopps und Wetterwechsel auf allen fünf Strecken, analytischer Prüfstand | `python3 tools/validation/run_lua.py tools/validation/long_race_probe.lua legendary_set <strecke> <rennseed> <wetterseed> <szenario> [slotai\|damage]` | je Rennen eine Zeile `LR RACE` (`result=OK` nur ohne `VIOLATION`): alle 12 im Ziel; je Fahrer genau `Runden × Gates` Gates, jedes Gate genau einmal und in Reihenfolge (`next_gate = last_gate % n + 1` in jedem Takt), Gatezeiten streng steigend, Rundenzeiten > 0, Summe der Runden = Zielzeit, Zielzeit ≤ Rennuhr, Platz folgt der Zielzeit; kein Kart länger als 20 s im Umkreis von 2 m (ohne Service), kein Fahrer länger als 120 s ohne Gate; jede Boxeneinfahrt geschlossen (`merged_at` oder `aborted`), kein Bay am Ende belegt |
| RC-L2 | Wiederholbarkeit | dieselbe Zeile zweimal | vier Rennen (Iron Chorus 731, Razorline 732, Frostfire 735 und 738) beide Male mit gleichem `digest` (Reihenfolge und Zielzeiten auf Tausendstel) |
| RC-L3 | Abbruch und Neustart in jedem Zustand der Gasse | `… long_race_probe.lua legendary_set iron_chorus 731 11 stable_clear restart:<PIT_REQUESTED\|PIT_ENTRY\|PIT_SERVICING\|PIT_RELEASE\|PIT_MERGE>` | das erste Rennen wird in dem Takt abgebrochen, in dem ein Kart im Zustand steht (Bay belegt bei `PIT_SERVICING`, `PIT_RELEASE`); das zweite Rennen aus neuer Sitzung im selben Prozess hat den `digest` des sauberen Starts (`6c65dd87`) und besteht RC-L1 |
| RC-L4 | Langes Rennen in der Engine (echter Shell-Weg) | `python3 tools/vfx_soak_run.py run --out <ordner> --plan s536_long`, danach `python3 tools/vfx_soak_report.py report <ordner>` | Iron Chorus Legendary Set (11 Runden, zwölf Karts, Wetter an, 15 Stopps in der Gasse), Flagge, Ergebnis, RETRY aus dem Ergebnis, Pause, Wechsel auf Frostfire Run (Warm-Up bis Ziel); keine ERROR/WARNING der Arten Shader, Factory, Particle, Script, Graphics |
| RC-L5 | RETRY, solange ein Kart in der Gasse ist (Engine) | `… --plan s536_pit_restart` | drei Besuche mit vier RETRY bei belegter Gasse (Zustand `PIT_APPROACH`), danach Streckenwechsel und Rückkehr zum Hauptmenü; nach dem Neustart ist die Gasse leer (`lane_in_use_after` 0), das Szenengraph gleich |
| RC-L6 | Leaktest über Strecken | `… --plan repeat` (fünf Strecken dreimal, je Pause, RETRY, Verlassen) und `--plan same` (Cathedral zehnmal) | Regeln R1 bis R10 des Soak-Berichts (`tools/vfx_soak_report.py`); Werte in 09 §9.12 |
| RC-L7 | Abkürzungen und Sprünge umgehen kein Gate | `xvfb-run -a python3 tools/validation/track_elements_engine.py <dmengine>` und die Lua-Gates `*_exploit`, `*_cuts`, `track_elements`, `*_pit` | elf Routen × vier Versuche in der Engine, in jedem das nächste Pflichtgate gutgeschrieben (`gate_t` gesetzt); `PASS: 11 routes` |
| RC-L8 | Geschützte Systeme | `sha256sum -c docs/engineering/gameplay-sprint-5/protected-paths.sha256`; `git diff 4a6bfc69 HEAD -- <geschützte Pfade>`; `tests/ai_*.lua`, `competitive_ai`, `pace_lab`, `race_pace_report`, `rivalry`, `revenge`, `reactions*`, `weather_ai`, `weather_puddle_ai` | 0 Abweichungen der Prüfsummen, `game.project` gleich `e2e0641a…`; 13 von 13 Tests PASS (`competitive_report` ist ein Bericht ohne Gate und wurde nicht gewertet) |

Quellenlage der Prüfung „Sprung/Abkürzung umgeht kein Gate": `race/manager.lua` `progress()` prüft nur das **eine** Gate `next_gate`; jedes andere Gate kann nicht zählen, eine Abkürzung kann also kein Gate überspringen, nur auslassen und nichts gewinnen, bis das nächste Pflichtgate gekreuzt ist. `rank()` interpoliert nur innerhalb des geprüften Intervalls (`valid_progress`); die Wiedereinsetzung (`recovery_spawn`) gibt nie ein Gate.

Grenzen: der analytische Prüfstand hat ebenen Boden und eine Wand-/Korridor-Klammer; Wände und Bullet entscheiden nur die Engine-Läufe. Alle Fahrer sind KI (`slotai`); ein Mensch, ein Gamepad und Co-op sind **NOT TESTED**.
