# Sprint 4 (Audio) — S4-27: Übergabe an Sprint 3 und von Sprint 3 (`sprint3-audio-handoff.md`)

Stand: 2026-11-26, Branch `feat/sprint4-audio-forge`. Gilt für `game/core/audio/crowd.lua` (neu), die Profilschlüssel `crowd_events` und `crowd_reaction` der fünf Weltprofile (`game/content/audio/worlds/*.json`) und die Anbindung in `game/core/audio/session.lua` und `ambience.lua`. **Kein** Sprint-3-, Sprint-1-/-2-Gameplay- oder `game.project`-Eintrag wurde geändert; der Ton **liest** den Rennzustand und schreibt nichts zurück.

Kennzeichnung: **VERIFIED** = an Dateien/Code belegt oder gemessen (Beleg genannt); `NOT TESTED` / `NOT MEASURED` / `NOT IMPLEMENTED` / `BLOCKED` nach den gemeinsamen Regeln. Die Tabellen der Läufe in der echten Engine stehen in `08-metal-world-soundscapes.md` §18.5; hier stehen die **Verträge**.

## 1. Kurzfassung

1. **Sprint 3 liefert dem Ton kein einziges Ereignis.** Was die Tribünen, die Flammen und die Banner antreibt, ist **Zustand**, den `cheer.lua` und `crowd.lua` einmal je Bild lesen (Kanten selbst gefunden, „kein Hörer, nichts wird ins Rennen geschrieben“): eine Zahl (`session.cheer`, 0 bis `cap`), drei Rennfelder (`race.go_serial`, `drivers[i].laps`, `drivers[i].finished`) und ein Entwicklungshaken (`crowd.M.log`, nur `devcap`). Ein Audio-Hörer auf dem Rennbus würde **nie** etwas hören (§2).
2. **Das dünne Mapping** (`game/core/audio/crowd.lua`, 126 Zeilen): dieselben drei Rennzustände mit denselben Bedingungen wie `cheer.lua` → je Kante **ein** Jubel-Einzelklang der Strecke (`crowd_start_swell` / `crowd_last_lap_swell` / `crowd_finish_swell`, Pegel je Strecke im Profil `crowd_events`). **Kein Emitter im Rennen, kein Eingriff in Sprint 3.** Dazu gilt seit S4-22 und jetzt in drei Welten: der Schwall hebt die **schon laufende** Mengenschleife (`crowd_reaction`), nie eine neue Stimme.
3. **Regeln** (§4): jede Kante einmal; je Art höchstens einmal in 20 s (Sprint 3 hat 20 s je Fläche und Art); Abstand zum Hörer (0 bis 60 m voller Pegel, bis 280 m auf ein Viertel, darüber stumm: die Reichweite der Tribünen von Sprint 3); Priorität Ziel (4) > Start (2) > letzte Runde (1) wie in `crowd.lua`; höchstens **2** Jubel-Stimmen zugleich; Mengen-Stimmen insgesamt höchstens eine Schleife je Zone (R8) plus die zwei Jubel.
4. **Nicht abgebildet, mit Grund** (§5, §6): **Überholen** (kein Ereignis; ein zweiter Detektor im Ton ist ausgeschlossen; Fallback: der Schwall hebt die Schleife), **Donner** zu den Blitzen (kein Ereignis, keine Markerzeit), **Flammentürme mit Klang** (der Pyro-Schlag wartet auf dein Hören), **Meisterschaft** (Sprint 3: `NOT IMPLEMENTED`, keine Tribüne im Bild), **Sprung auf Abkürzung** (kein eigener Klang; er hebt nur die Schleife).
5. **Was Sprint 3 wissen muss** (§7): ändert ihr die Bedingung einer der drei Kanten in `cheer.lua`/`crowd.lua`, **bricht der Differenztest** `tests/audio_crowd.lua` §3 (er liest dieselbe zufällige Rennfolge mit den echten Modulen und vergleicht Bild für Bild). Das ist der Vertrag; er braucht keine Absprache, nur diesen Test im Lauf.

## 2. Was Sprint 3 wirklich liefert (VERIFIED, Dateien und Code)

Die Spalte „Art“ ist das Entscheidende: nur ein **Rennbus-Ereignis** könnte der Ton abonnieren. Es gibt keines für diese Dinge (`grep events.emit` über `game/`: 34 Ereignisnamen, darunter `jump_landing`, `special_route_*`, `hazard_hit`; keiner heißt Start, Runde, Ziel oder Überholen; die `riff_racers.race.lap`/`.finish` der Automation sind der Debug-Bridge, `RR_EV` ist die Entwicklerprotokollierung `game/app/devtools_events.lua`: beide lesen **dieselben Zustände** wie `cheer.lua`).

| Signal | Quelle | Art | Nutzlast | Wann | Wer liest es |
|---|---|---|---|---|---|
| `race.go_serial` | `game/core/race/manager.lua:48` | Rennfeld, **eine** Zahl | `1` (nil davor) | gesetzt, wenn die Startzählung 0 erreicht (`phase="racing"`) | `cheer.lua:43`, `crowd.lua:168`, **`audio/crowd.lua`** |
| `race.drivers[i].laps` | Rennkern | Rennfeld | Runden (Zahl) | wächst bei jeder Runde | `cheer.lua:55`, `crowd.lua:180`, **`audio/crowd.lua`** |
| `race.drivers[i].finished` | Rennkern | Rennfeld | bool | beim Zielüberflug | `cheer.lua:52`, `crowd.lua:176`, **`audio/crowd.lua`** |
| `race.drivers[i].position` | Rennkern | Rennfeld | Rang 1…12 | laufend | `passes.lua` (nur Überholen, **nicht** vom Ton gelesen) |
| `session.cheer` | `cheer.lua:89` | **Zahl** 0 bis `cap` (1,25 bis 1,6), nil ohne Profil | ein Wert je Bild, keine Art des Anlasses | Anstieg (`attack` 6/s) bei Start, letzter Runde, Ziel, Überholen, Abkürzungslandung (nur Razorline); Abklingen mit `decay` 1,6 bis 2,0 s; in den Zugänglichkeits-Optionen × 0,4 (`calm`) | `presentation.lua` (Musikenergie), Flammen, Banner, **`audio/ambience.lua`** (seit S4-22) |
| Gruppenreaktionen der Tribünen | `crowd.lua:102` `trigger` | **Entwicklungshaken** `M.log(kind,x,z,blocks,areas)`, nur wenn `game/main/devcap.lua` ihn setzt (`CAPCROWD`-Zeile) | Art, Ort, Blöcke, Flächen | je Ereignis, das mindestens einen Block erreicht | nur Entwicklungswerkzeuge |
| Überholen (abgeleitet) | `passes.lua:19` `M.step` | **Funktion mit eigenem Zustand**, kein Ereignis | `true` genau einmal je Überholen | Rang besser **und** 0,6 s gehalten, überholter Kart ≤ 30 m, nicht in der Boxengasse, nicht in den ersten 8 s | `cheer.lua`, `crowd.lua` (je ein eigener Zustand) |
| Landung (Tribüne) | `crowd.lua:183` | Zustand `karts[i].grounded` | – | Flug ≥ 0,45 s | `crowd.lua` |
| Sprung auf Abkürzung | `cheer.lua:68` | Zustände `karts[i].grounded`, `routes[i].active` | – | Flug ≥ 0,35 s auf einer aktiven Abkürzung | `cheer.lua` (`route_landing`, **nur** Razorline) |
| Blitze, Banner, Flammen, Dampf, Asche, Staub | `life.lua`, `fx.lua`, `steam.lua` | **Darstellung** (`environment_animation`), keine Zeitmarke, kein Ereignis | – | – | niemand außer der Darstellung |
| Meisterschaft | – | – | – | – | Sprint 3: `NOT IMPLEMENTED` |

Die Zahlen, die die Strecken **voneinander unterscheiden** (aus `game/content/foundation/vfx.json`, `tracks.<id>.atmosphere.cheer`; der Schwall, den ein Ereignis anstößt, und seine Deckelung):

| Strecke | `go` | `final_lap` | `finish` | `pass` | `route_landing` | `cap` | `decay` (s) | Tribüne zur Linie (Sprint 3 §3.4) |
|---|---|---|---|---|---|---|---|---|
| Iron Chorus | 0,8 | 0,45 | **1,1** | 0,25 | – | 1,6 | 2,0 | 234 m |
| Razorline Riot | 0,5 | 0,35 | 0,8 | 0,2 | **0,9** | 1,3 | 1,6 | 173 m |
| Cathedral Circuit | 0,45 | 0,3 | 0,7 | 0,2 | – | 1,25 | 1,8 | **27 m** |
| Thunderforge | 0,5 | 0,35 | 0,8 | 0,2 | – | 1,3 | 1,6 | 50 bis 61 m |
| Frostfire Run | 0,5 | 0,35 | 0,8 | 0,2 | – | 1,3 | 1,6 | 211 bis 219 m (bei MEDIUM ausgedünnt) |

Die Gruppenreaktionen der Tribünen haben auf allen fünf Strecken dieselbe Form (`range` 280 m, Welle 120 m/s höchstens 1,2 s, Abklingzeit je Fläche und Art: Start, letzte Runde, Ziel 20 s; Überholen 5 s; Landung 4 s; Priorität Ziel 4 > Landung 3 > Start = Überholen 2 > letzte Runde 1; höchstens vier Flächen); Cathedral hat 0,7-fache Gewinne.

## 3. Das Mapping (VERIFIED, `game/core/audio/crowd.lua`, `tests/audio_crowd.lua`)

| Sprint-3-Zustand | Kante (Bedingung wie `cheer.lua`) | Audio | Priorität | Pegel |
|---|---|---|---|---|
| `race.go_serial` | `phase=="racing"` und `go_serial` ≠ gemerktem Wert (einmal je Rennen, **nicht** je Mensch) | `crowd_start_swell` | 2 | Profil `crowd_events.go.gain` × Abstand |
| `drivers[i].laps` eines Menschen | `laps > 1` und `d.laps ≥ laps − 1` und nicht fertig (einmal je Mensch) | `crowd_last_lap_swell` | 1 | Profil `.final_lap.gain` × Abstand |
| `drivers[i].finished` eines Menschen | `finished` (einmal je Mensch) | `crowd_finish_swell` | 4 | Profil `.finish.gain` × Abstand |
| `session.cheer` | (kein Ereignis) jedes Bild | **die laufende Mengenschleife** wird um `1 + gain × cheer` angehoben, höchstens `max` (nur Iron Chorus, Razorline Riot, Frostfire Run; `ambience.lua`) | – | Profil `crowd_reaction` |
| Überholen, Sprung auf Abkürzung | (nur über `session.cheer`) | nur die Anhebung der Schleife, **kein** Einzelklang | – | – |

Die Pegel je Strecke sind **Daten** (`crowd_events.<art>.gain`, die drei Jubel-Klänge haben je zwei abwechselnde Varianten) und folgen einer Rechnung, die `tools/audio_pipeline/world_mix.py crowd` ausgibt und die Regeln R14 bis R16 prüfen (`08-metal-world-soundscapes.md` §18.3). Sie sind **nicht gehört** (`NOT TESTED` durch Hören); die Rechnung hat genau eine Stellgröße, die ein Ohr braucht (`SWELL_STEP_DB`).

## 4. Regeln, die ein Duplikat und einen Stimmenanstieg ausschließen (VERIFIED, `tests/audio_crowd.lua` §1, §4, §5)

| Regel | Wert | Herkunft | Wirkung, gemessen |
|---|---|---|---|
| Eine Kante, eine Auslösung | `go` einmal je `go_serial`; `final_lap` und `finish` einmal je Menschen-Kart | Zustand, wie `cheer.lua` | ein Startzustand, der eine Minute steht = **1** Ereignis (Test 4); 22 von 22 Mutationen (Kante je Bild, Off-by-one, ohne Merkflag …) fallen auf |
| Der Zustand beim Anlegen zählt als gesehen | `new()` merkt `go_serial` und `finished` | – | eine Sitzung, die nach dem Start oder nach der Flagge entsteht (Neustart in der Pause?), antwortet auf beides nicht (Test 4) |
| Abklingzeit je Art | 20 s | Sprint 3 (`cooldown` je Fläche und Art) | der zweite Mensch im Co-op, der Sekunden nach dem ersten über die Linie fährt, ist **derselbe** Jubel (`merged`), nicht ein zweiter |
| Abstand | `NEAR` 60 m, `RANGE` 280 m, Pegel dazwischen linear von 1 auf `FLOOR` 0,25, darüber `far` (stumm) | Sprint 3 `crowd.range` 280 m | ein Ziel 160 m vom Hörer klingt mit `falloff(160)` = 0,66; 400 m = stumm; im Solo ist der Abstand 0 |
| Priorität | Ziel 4 > Start 2 > letzte Runde 1; ein spielender Jubel hält gleiche und niedrigere Ereignisse zurück (`held`), ein höheres darf darauf | `crowd.lua` | Test 4: das Ziel kommt auf eine spielende letzte Runde, die letzte Runde des zweiten Menschen nicht |
| Obergrenze Jubel-Stimmen | **`CAP` = 2** gleichzeitig (jeder Klang hat zudem `max_voices` 1) | – | Spitze gleichzeitiger Jubel: 1 in jeder Simulation, 2 nur im erzwungenen Test (letzte Runde, dann Start, dann Ziel gehalten) |
| Obergrenze Mengen-Stimmen insgesamt | eine Schleife je Zone (R8) + `CAP` Jubel; beim Zonenwechsel für die Dauer der Blende zwei Schleifen: **höchstens 4** | R8 (S4-22), `CAP` | Simulation: Spitze **2** Mengenstimmen im Solo (1 Schleife + 1 Jubel), **2** auch mit Zonenwechsel alle 20 s und im Co-op, nie mehr |
| Pause, Riff-Rewind-Wiedergabe | keine Ereignisse | wie `cheer.lua` | Test 4 |
| Strecke ohne `crowd_events` / Ereignis nicht im Profil | kein Modul / `silent` (gezählt) | – | Test 4 |

**Überholungen** (Ereignissimulation, `tests/audio_crowd.lua` §5, echtes `cheer.lua` + `passes.lua` + `ambience.lua`, 600 s, zwölf Karts, der Mensch holt alle 3 s einen Platz auf): **196 Überholungen** → der Schwall nimmt **69** an (Sprint 3 begrenzt auf einmal je 6 s), die Mengenschleife hebt sich dabei höchstens bis zur Deckelung des Profils, es entstehen **0** Einzelklänge durch Überholen (nur die drei Kanten: 3 gespielt), und die Stimmen sind **dieselben wie bei 20 Überholungen** (Spitze Mengenstimmen 2 gegen 2, alle Stimmen 3 gegen 3 in Iron Chorus und Razorline, 4 gegen 4 in Frostfire; bei Zonenwechseln alle 20 s Spitze Mengenstimmen 2, alle Stimmen 6). Co-op (zwei Menschen, 392 Überholungen): 1 Start, 2 letzte Runden, 2 Ziele = **3 gespielt, 2 zusammengelegt**, keine verloren.

**Engine** (5-Strecken-Smoke, Defold 1.14.1, ein Rennen mit zwölf Karts und drei Runden je Strecke, mit und ohne die Antwort im selben Build; `tests/fixtures/crowd_engine_1_14_1.json`, Zahlen und Tabellen in `08-metal-world-soundscapes.md` §18.5): **15 von 15 Kanten bekommen genau eine Antwort** im Bild der Kante (−9 bis −4 ms gegen die Zeile `RR_EV` des Spiels), 0 gehalten / zusammengelegt / zu weit / abgelehnt, 0 Skriptfehler, höchstens 1 Jubel zugleich, Mengenstimmen höchstens 2 (Frostfire 3 für eine Sekunde: zwei Schleifen in der Blende), alle Stimmen höchstens 23 von 33; die Rennläufe mit und ohne Antwort stimmen auf **0,000 s der Rennuhr** in allen drei Kanten überein (die KI ist deterministisch). Der aufgenommene Mix hebt sich durch die Antwort um 0,3 bis 0,9 dB (Start), 0,2 bis 0,8 dB (letzte Runde), 0,9 bis 2,1 dB (Ziel). Co-op und Riff-Rewind-Wiedergabe: nur in der Lua-Suite.

## 5. Ausfälle und Rückfälle (was passiert, wenn ein Sprint-3-Signal fehlt)

| Fehlt … | Weil … | Der Ton … | Belegt |
|---|---|---|---|
| `session.cheer` (nil) | Strecke ohne Profil in `vfx.json`, `racing.cap_fx_arena_off`, Riff-Rewind-Wiedergabe (dort stirbt der Schwall nur ab) | hebt die Schleife nicht (Ruhepegel), die Jubel-Einzelklänge laufen weiter, **weil sie den Rennzustand lesen, nicht den Schwall** | `tests/audio_arena.lua` §5; `audio_crowd.lua` §4 |
| `go_serial`, `laps`, `finished` | Sprint 3 benennt ein Feld um | spielt **nichts** (`type`-Prüfung auf `laps`, nil-Prüfung auf `go_serial`); der Differenztest §3 fällt auf, sobald `cheer.lua` und der Ton sich in einem Bild unterscheiden | `audio_crowd.lua` §3 (zwölf zufällige Rennen, 172 800 Bilder, fünf Strecken, Solo und Co-op) |
| ein Profil für die Strecke in `world.audio` (`crowd_events`) | neue Strecke | **kein Modul**: die Strecke klingt wie bisher; eine neue Strecke bekommt Jubel erst mit einem Profil und den Zahlen aus `world_mix.py crowd` | `content.py check_profile` (`invalid ambience crowd events`) |
| die Jubel-Klänge in der Registry | ein Klang wird abgemeldet | `silent` (gezählt, kein Fehler) | `audio_crowd.lua` §4 |
| **ein Überholen-Ereignis** | Sprint 3 AP-06: `BLOCKED` | **kein Einzelklang**; nur die Anhebung der Schleife über `session.cheer` | §6, Matrixzeile GM-AMB-07 |
| **ein Zeitpunkt für den Donner** | Blitze sind Darstellung ohne Marker | **kein Donner** | §6, Matrixzeile GM-AMB-05 |
| ein Rennbus-Ereignis für Start/Runde/Ziel | gibt es nicht | liest den Zustand (so wie Sprint 3 selbst) | §2 |

## 6. Anfragen an den Besitzer von Sprint 3 (nichts davon ist gebaut oder nötig, nichts blockiert S4)

| Nr. | Anfrage | Warum nicht in S4-27 | Wirkung, wenn Sprint 3 zustimmt |
|---|---|---|---|
| H-1 | **Ein lesender Haken**: `cheer.lua` schreibt zusätzlich `session.cheer_event = {kind, serial}` (Art des Anlasses und eine Zähler-Nummer) | Datei in `game/core/environment/**` (Sprint-3-Besitz, Freeze-Zeile 4); keine Notwendigkeit belegt: der Ton liest dieselben drei Felder und ein Differenztest hält sie gleich | der Ton könnte seine drei Kantenbedingungen streichen und hätte sogar das Überholen mit Art; dann würde `passes.lua` die einzige Definition und GM-AMB-07 ein Einzelklang möglich |
| H-2 | **Eine Zeitmarke je Blitz** (`life.lua`, Klasse `storm`): Phase und Beginn jedes Blitzes lesbar (`session.lightning = {next, last}` o. ä.) | gleiche Fläche; ein Donner braucht die Zeit, nicht das Bild | GM-AMB-05: ein Donner 1 bis 6 s nach dem Blitz in Abhängigkeit vom Abstand; **Kandidat dann: ein Donner-Einzelklang (CC0 zuerst)** |
| H-3 | **Zugänglichkeit**: der Schwall wird bei REDUCED STAGE FLASHES / REDUCED MOTION auf 40 % gesetzt (`comfort.calm`); der Ton folgt dem **nur bei der Schleife** (sie liest `session.cheer`), die Jubel-Einzelklänge **nicht** | ein Ton-Reiz an eine visuelle Option zu binden ist deine Entscheidung (S4-35: eigene Audio-Option) | bleibt wie es ist; bei einer Audio-Option „ruhiges Publikum“ könnte die Schleife den Schwall ungekürzt nehmen und die Jubel-Klänge um 6 dB senken |
| H-4 | der Entwicklungsschalter `racing.audio_crowd=0\\|loop\\|oneshot` (nur in Debug-Builds, wie `racing.cap_fx_arena_off`) | Audio-Pfad, nur Information | A/B-Aufnahmen im selben Build |

## 7. Vertrag, der von nun an gilt

* **Sprint 3 darf** `cheer.lua`, `crowd.lua`, `passes.lua` und `vfx.json` weiter ändern. **Sprint 4 hält** nur zwei Dinge fest: (a) die drei Kantenbedingungen (§3) sind dieselben wie in `cheer.lua`: wer sie ändert, lässt `tests/audio_crowd.lua` (Lua-Suite, Teil von `./tools/validate`) laufen und passt in `game/core/audio/crowd.lua` die gleiche Zeile an; (b) `session.cheer` bleibt eine Zahl ≥ 0 oder nil.
* **Sprint 4 liest nur.** `session.cheer`, `race.*`, `session.humans`, `session.karts[i].x/z` (Abstand) und `session.track.laps`: nichts davon wird beschrieben; keine Gameplay-Entscheidung hängt am Ton (Freeze).
* **Neue Strecke:** `crowd_events` im Weltprofil (Rechnung: `world_mix.py crowd <welt>`), optional `crowd_reaction`; `world_mix.py check` (R14 bis R16) und `content.py check_profile` prüfen sie.
* **Pegel- und Stimmenzahlen für Sprint 3** (die Übergabe aus dem Besitzplan, `00-scope-and-safety.md` §9): die Jubel-Einzelklänge liegen je Strecke und Ereignis 4,6 bis 8,6 dB unter der Motorschleife (R14: höchstens −33,6 LUFS bei −29,1 LUFS Motor; die lauteste Variante des Ziels in Iron Chorus −33,7, die leiseste Strecke die Kathedrale mit −37,7 beim Start), die Anhebung der Schleife nach R9; Stimmen: höchstens 2 Jubel + eine Schleife je Zone (§4); die Last des Moduls: ein paar Vergleiche je Bild und Mensch; `crowd.step` ohne Ereignis **0,046 µs je Aufruf unter LuaJIT** (Mikromessung, 2 Mio. Aufrufe, ein Mensch, zwölf Fahrer; Obergrenze der Rechnung, nicht die Bildzeit der Engine); die Audioschleife `update_ms` der Engine-Läufe steht in `08-metal-world-soundscapes.md` §18.5.
* **F-13** (RMS des Rennens 0,12 dB tiefer als am Sprint-3-Stand, Ursache offen): durch S4-27 weder verursacht noch behoben (der Jubel ist eine Zugabe in drei Momenten); die Ursache bleibt `NOT MEASURED`.

## 8. Offen

| Nr. | Frage | Wer | Stand |
|---|---|---|---|
| O-1 | Hören: stimmen die drei Jubel-Klänge in Stärke und Zeit (Start/letzte Runde/Ziel) je Strecke? Der Hörsatz liegt bereit (`08-metal-world-soundscapes.md` §18.6) | Inhaber | `OPEN` |
| O-2 | H-1 bis H-3 (§6) | Besitzer von Sprint 3 / Inhaber | `OPEN`, nichts nötig |
| O-3 | Soll der Jubel an die Zugänglichkeits-Optionen gebunden sein (§6 H-3)? | Inhaber (S4-35) | `OPEN` |
| O-4 | Co-op und Riff-Rewind-Wiedergabe in der Engine | – | `NOT TESTED` (Lua-Suite mit den echten Modulen: grün) |
