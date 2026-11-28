# Sprint 4 (Audio) — S4-37: Ressourcen- und Szenen-Lifecycle, Leak-Regression (`13-qa-results.md`)

Stand: 2026-11-28, Basis `HEAD` `3341a34c` (S4-36). Dieses Paket **ändert eine Zeile Spielcode** (`game/core/audio/music.lua`, ein Fehler im Menü-Bett der Musik, §4) und fügt einen Entwickler-Recorder, einen Treiber der echten Spieloberfläche, ein Auswertewerkzeug, Tests, Messdaten und dieses Dokument hinzu. Kennzeichnung wie in den anderen Dokumenten: **VERIFIED** = in der echten Engine gemessen oder an Dateien belegt; `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln. **Gehört ist nichts.**

## 1. Kurzfassung

1. **Gemessen wurde das ganze Spiel in der echten Engine** (Defold 1.14.1 Debug, OpenAL Soft mit dem `null`-Treiber: echte Mischung und echte Ende-Meldungen, nichts erreicht die Lautsprecher), mit echten Tasten in der echten Oberfläche (die Tastenfolgen der Sprint-2-Proben): **vier Läufe, 984 Messpunkte (dazu 94 eines Vorher-Laufs), 167 Zählungen der Engine selbst** (§2).
2. **Abnahme 1: keine wachsende Voice-/RAM-Zahl bei wiederholtem Szenenwechsel: erfüllt.** 20 Zyklen derselben Strecke (je Zyklus: Rennen, Pause, Fortsetzen, Pause, Neustart, Pause, Verlassen), 40 Rennsitzungen: Voices im selben Moment **10 in 17 von 20 Zyklen** (12 in zweien, 11 in einem: zusätzliche Stimmen der Ambience), Boden der Voices im letzten Drittel = Boden im ersten (10 = 10), Tabelleneinträge der Audiomodule an den 60 Enden einer Rennsitzung **Steigung 0,33 je Messpunkt** (drei Arten je Zyklus, je Art flach: 959, 1016–1026, 1048), Prozessspeicher **Steigung 1,36 MB je Zyklus über alle 20, Plateau 1084 → 1077 MB** (mittleres gegen letztes Drittel).
3. **Abnahme 2: alle Loops stoppen oder wechseln an den vorgesehenen Stellen: erfüllt, nach einer Korrektur.** Gezählt: jede Schleife, die beginnt, endet genau einmal (`gestartet − beendet = laufend` in **allen 1078** Messpunkten, auch im Vorher-Lauf); an jedem der 94 Enden einer Rennsitzung hält die Registry nichts vom Rennen (kein Effekt, keine Ambience, kein Motor, nur Musik und UI); **keine Engine doppelt** (höchstens 1 tief + 1 hoch je Spieler, Gegner höchstens 6).
4. **Ein Fehler gefunden und behoben** (§4): wer ein Rennen **direkt in die Streckenwahl verlässt**, hatte danach **die Rennmusik seiner Strecke als Menümusik**, im Hauptmenü und auf allen Menüschirmen bis zum nächsten Rennen. Er stammt nicht aus Sprint 4 (die Wiedergabe des Ausgangsstands `118b04c` zeigt dasselbe). Eine Bedingung in `music.lua`; Vorher-Lauf der Engine: 4 Messpunkte mit dem Fehler (zwei Vorfälle) in 3 Zyklen, nachher 0 in 30 Zyklen.
5. **Die Engine selbst gezählt, nicht nur die Registry:** an **allen 167** Zählpunkten hielt die Engine **keine einzige Sound-Instanz, die die Registry nicht kennt** (0 „unmanaged“); die höchste Belegung eines Rennens: **12 von 48** Instanzen (Spitze der Registry 18 von 33).
6. **Offen:** Boxenstopp, Koop, Meisterschaft und der Abbruch während des Ladens sind **nicht** Teil der Läufe (`NOT TESTED`, §7); nichts gehört.

## 2. Was gemessen wurde (VERIFIED)

**Werkzeug.** `game/core/audio/life.lua` (nur mit `racing.audio_life=flood`; ohne den Schalter ein Vergleich je Bild und sonst nichts; es schreibt keinen Spielzustand, `tests/test_audio_lifecycle.py` prüft das am Code) druckt `AUDIO_LIFE`-Zeilen: bei jedem Wechsel des Bildschirms, **2,5 s danach** (der ruhige Punkt: der Schirm hatte Zeit zu starten und das zu beenden, was er beendet), beim Beginn und Ende jeder Rennsitzung des Tons und alle 10 s. Je Zeile: Voices und Loops (je Kategorie, je Bank, die Handles ohne `play_id`, die Komponenten, doppelte Komponenten/Eigner), **die Zähler der Registry** (gestartet, beendet, Stopps in Flug, nie beantwortete Stopps, veraltete Rückrufe, fehlgeschlagene Starts/Stopps, verweigerte Starts), die angehängten Bänke (mit Pause), den Zustand des Soundtracks (Modus, aktuell, ausblendend, Menü-Stück, Stinger, Ziel, Fade, geladene und freigegebene Musikbänke), den Lua-Heap **nach einer vollen Müllsammlung**, die **Zahl der Tabelleneinträge, die die Audiomodule selbst halten** (ihre Felder und die Upvalues ihrer Funktionen, nicht die Register der Inhalte und nicht die Spielmodule), den Prozessspeicher (`/proc/self/status`).

**Die Zählung der Engine („Flood“).** Am ruhigen Punkt (nicht im laufenden Rennen) werden 60 stumme Stimmen auf einer Komponente der UI-Bank gestartet, 0,25 s später alle per ID gestoppt; die **beantworteten** Stopps (`sound_stopped`) sind die freien Instanzen der 48 der Engine (die Methode von `voice-lifecycle-test-results.md`). `unmanaged = (48 − frei) − Voices der Registry`. Gegenprobe, die der erste Lauf geliefert hat: eine Taste **während** des Floods bekam einen Wisch (`screen_transition`), für den keine Instanz mehr da war: ein „nie beantworteter Stopp“, den die Probe selbst verursacht hatte. Der Treiber wartet seither auf das Ende des Floods (`dwell`), bevor er eine Taste drückt.

**Der Treiber.** `tools/audio_pipeline/life_journey.py` (unter Xvfb, echte Tasten über die Sprint-2-Helfer `menu_probe`, `pause_probe`, `results_shots_probe`; nichts davon ist verändert). Vier Läufe, jeweils ein eigener Engine-Start mit eigenem Profil:

| Lauf | Was | Dauer | Messpunkte | Zählungen der Engine |
|---|---|---:|---:|---:|
| `boot` | der Kaltstart: Intro, Titel, Hauptmenü, Einstellungen, Credits, Beenden | 29 s | 21 | 7 |
| `tour` | **zwei Runden über die fünf Strecken** (10 Zyklen): Streckenwahl, Rennen, Pause, Fortsetzen, Pause, **Neustart**, Pause, **Verlassen** (jeder zweite Zyklus über das Hauptmenü) | 405 s | 308 | 52 |
| `endurance` | **dieselbe Strecke 20-mal** (derselbe Zyklus): was wächst, wenn nichts Neues geladen wird | 810 s | 616 | 102 |
| `finish` | ein **echtes beendetes Rennen** (Autopilot, 3 Runden, 12 Fahrer, rund 250 s), das Ende, das **Riff-Rewind-Angebot, die Wiedergabe, die Frage nach dem Speichern**, die Ergebnisse, Neustart aus den Ergebnissen, Pause, Hauptmenü | 287 s | 39 | 6 |

Das sind **62 Rennsitzungen** des Tons (20 in `tour`, 40 in `endurance`, 2 in `finish`; je ein Beginn und ein Ende), **30 Neustarts und 30 Verlassen aus dem Pausenmenü**, die Wiedergabe der Highlights und alle Bildschirme der Aufgabe: Intro, Titel, Hauptmenü, Einstellungen, Credits, Streckenwahl, Schwierigkeit, Laden, Rennintro, Rennen, Pause, Zielrennen, Rewind-Angebot, Rewind-Wiedergabe, Rewind-Speichern, Ergebnisse (`audio-lifecycle-report.json`, `journeys.*.screens`; der Test prüft die Liste).

## 3. Ergebnis je Abnahme (VERIFIED, `audio-lifecycle-report.json`)

### 3.1 Keine wachsende Voice-/RAM-Zahl (Endurance: 20 Zyklen, eine Strecke, Iron Chorus)

| Messung | Ergebnis | Regel (`CRITERIA`) |
|---|---|---|
| **Voices**, erste Pause jedes Zyklus (das Rennen voll lebendig, immer derselbe Moment) | **10 in 17 Zyklen**, 12 in zweien, 11 in einem (zusätzliche Stimmen der Ambience); Boden im ersten / letzten Drittel: **10 / 10** | der Boden des letzten Drittels ist nicht höher als der des ersten (eine hängende Stimme ginge nie weg: der Boden stiege) |
| **Loops** im selben Moment | 9 (11 in zwei) | wie oben |
| **Tabelleneinträge der Audiomodule an den 60 Enden einer Rennsitzung** (3 je Zyklus: vor dem Laden, beim Neustart, beim Verlassen) | 763 (der erste, noch ohne Strecke) und danach 959 / 1016–1026 / 1048 je Art, ohne Trend, **Steigung 0,33 je Messpunkt** | unter 1 je Messpunkt (ein vergessener Bank-, Voice- oder Handle-Eintrag sind 10 und mehr) |
| **Prozessspeicher** erste Pause je Zyklus | 1002 → 1057 → … → 1075 MB; nach 3 Zyklen Aufwärmen **Steigung 1,36 MB je Zyklus**; **mittleres Drittel 1083,9 MB, letztes 1077,4 MB** | Steigung unter 1,5 MB je Zyklus und das letzte Drittel höchstens 3 MB über dem mittleren (die Speicherverwaltung der C-Bibliothek braucht einige Ladungen; ein Rennen bringt 2,6 MB Audiodaten, S4-36) |
| **Lua-Heap** nach voller Sammlung, erste Pause je Zyklus | 10 872 → 10 059 KB, Steigung −6,1 KB je Zyklus | Beobachtung (der Heap hängt vom Moment im Rennen ab), kein Kriterium |
| **Spitze des Prozessspeichers** (`VmHWM`) | 1008 → 1176 MB | Beobachtung: die Spitze liegt im Laden einer Strecke (Meshes: 60 % des Archivs, S4-36), nicht im Ton |

**Lesart.** Der Speicher des *Spiels* (Strecken, Fahrer, Texturen) schwankt je Strecke um mehrere hundert MB (Tour: 725 bis 1307 MB bei der ersten Pause je Strecke); das ist das Laden der Szene, nicht des Tons. Was dem **Ton** gehört (Voices, Handles, Bank-Einträge, die Tabellen der Module), wächst nicht. Das Plateau des Prozessspeichers beweist keine absolute Null; es schließt ein Leck in der Größe eines Rennens (2,6 MB Audiodaten, Tausende Tabelleneinträge) aus, über 20 Zyklen.

### 3.2 Alle Loops stoppen oder wechseln an den vorgesehenen Stellen

| Prüfung | Ergebnis |
|---|---|
| gestartet − beendet = laufend (jede Schleife endet genau einmal) | **0 Verstöße in 1078 Messpunkten** (`LOOP_ACCOUNT`); am Ende der Läufe: `endurance` 619 gestartet / 618 beendet, `tour` 331 / 330 (die eine laufende Schleife ist die Menümusik), `boot` 1 / 0 |
| Voices ohne `play_id` (ein Anspruch ohne Beweis), zwei Voices auf einer Komponente oder einem Eigner | **0** (`HANDLES`) |
| **Ende jeder Rennsitzung (94 Messpunkte `end`)**: Effekte 0, Ambience 0, Motoren 0/0/0, die Rennbank nicht angehängt, die Stimmen der Welt-Bank 0 | **0 Verstöße** (`ENGINE_LEFT`, `RACE_BANK_LEFT`, `RACE_VOICES_LEFT`, `teardown_clean`) |
| **Motor doppelt gestartet**: tiefe/hohe Schicht des Spielers im Rennen und in der Pause | **höchstens 1/1** (Gegner höchstens 6, im Hörbereich), `ENGINE_DOUBLE` 0 |
| **Crossfade-Reste** 2,5 s nach jedem Bildschirmwechsel: ausblendende Stimme, laufender Fade, ladende oder freigegebene Musikbank, Stinger | **0** (`CROSSFADE_REST`) |
| **UI-Audio nach dem Collection-Wechsel**: UI-Stimmen an den ruhigen Punkten (2,5 s nach dem Wechsel) | **0 an allen** (der Klang des Wechsels ist vorbei); Stopps in Flug an einem ruhigen Punkt: außer nach dem Abbau eines Rennens (9 bis 11 Stopps der Rennklänge, §5) **0** (`STOP_PENDING` ist nur für Klänge außerhalb eines Rennens ein Befund) |
| **das richtige Menü-Bett**: auf jedem Menüschirm spielt nur ein Menü-Stück (`menu_main`, Garage, Meisterschaft, Podium, Rewind) oder die Vorschau einer Strecke | **0 Verstöße in den vier Läufen nach der Korrektur; 4 im Lauf davor** (`MUSIC_WRONG_BED`, §4) |
| **Rennsitzung begonnen und beendet**, keine Überlappung zweier Rennen, kein Rennen am Leben auf einem Menüschirm | 0 Verstöße (`SESSION_OVERLAP`, `RACE_ALIVE_IN_MENU`) |
| **Neustart (30) und Verlassen (30) aus der Pause, das Ende eines Rennens mit Rewind-Wiedergabe (Angebot, Wiedergabe, Speicherfrage, Ergebnisse)** | die Registry ist danach auf Menü/UI zurück (Messpunkt `end`), die Engine hält nichts außer ihr (Zählung) |

### 3.3 Die Engine, gezählt (Flood, 167 Punkte)

| Lauf | Zählungen | `unmanaged` | Höchste Belegung der 48 Instanzen | niedrigste freie |
|---|---:|---:|---:|---:|
| boot | 7 | **0** | 1 | 47 |
| tour | 52 | **0** | 12 | 36 |
| endurance | 102 | **0** | 12 | 36 |
| finish | 6 | **0** | 11 | 37 |

An jedem dieser Punkte ist `(48 − frei) = Voices der Registry + Stopps in Flug`: die Registry kennt jede Instanz, die die Engine hält, und die Engine hält keine, die die Registry vergessen hat. **Beide Seiten stimmen überein.**

## 4. Der Fehler: die Rennmusik als Menümusik (VERIFIED, behoben)

**Befund.** Wer aus dem Pausenmenü **„Track Select“** wählt (oder das Rennen sonst direkt in die Streckenwahl verlässt), hört danach auf **allen Menüschirmen die Musik seiner Rennstrecke** (z. B. `cathedral_of_ash_continuous`, `machine_reign_continuous`), im Hauptmenü, in den Einstellungen, überall, **bis zum nächsten Rennen**. Der Messpunkt: `MUSIC_WRONG_BED` in **vier Messpunkten** (zwei Vorfälle, je der ruhige Punkt und die Zählung im Hauptmenü, bei 83 s und 127 s) eines Laufs von drei Zyklen (`before_fix`).

**Ursache.** Die Streckenwahl lässt die Vorschau einer Strecke spielen (`play_track_preview`), die die Last des Menü-Stücks abbricht (`player.cancel`). Wenn die Vorschau beginnt, hält der Koordinator „das, was gerade spielt“ als **Menü-Bett**, zu dem er nach der Vorschau zurückkehrt (`player.suspend_menu`). Hat die Last des Menü-Stücks nie beendet (das Rennen wurde direkt verlassen), ist das, was gerade spielt, **die Rennmusik**: sie wurde zum „Menü-Bett“ und nach der Vorschau zur Menümusik. Mit einer anderen Reihenfolge der Lasten (die Menübank war schon da) tritt es nicht auf: darum zeigten ihn nur die Läufe mit direktem Verlassen.

**Herkunft.** Nicht aus Sprint 4: der Ausgangsstand von Sprint 4 (`118b04c`, aus dem Git-Archiv in ein Verzeichnis entpackt) liefert in einer Lua-Nachstellung (zwei Reihenfolgen der Lasten) **dieselbe Folge** wie `HEAD` vor der Korrektur. Es ist ein **Fehler des Spiels vor diesem Sprint**, in einem Audio-Pfad (`game/core/audio/`), den dieses Paket ändern darf.

**Korrektur** (`game/core/audio/music.lua`, eine Bedingung):

```lua
-- vorher:   if M.mode=="preview" and not M.state.menu then player.suspend_menu(M.state) end
-- nachher:  if M.mode=="preview" and not M.state.menu and M.state.current and M.state.current.id==M.menu_cue then player.suspend_menu(M.state) end
```

Nur das **echte Menü-Stück** wird als Bett gehalten; eine Rennmusik, die noch aktuell ist, blendet aus, und das Menü-Stück wird nach der Vorschau neu geladen. Das Verhalten von allem, was schon richtig lief, ist unverändert: `tests/music.lua`, `music_presentation`, `music_state`, `music_final`, `music_chase`, `rewind_music`, `mix_plan` sind grün (193 Python-Tests der Musikpfade).

**Beleg.** (1) `tests/audio_lifecycle.lua` (94 Prüfungen, beide Interpreter): beide Reihenfolgen der Lasten, drei Runden, es spielt nach der Vorschau das **Menü**-Stück, genau eine Musikstimme im Hauptmenü, jede Schleife endet genau einmal; **er schlägt auf dem Stand vor der Korrektur fehl** (`menu bank not loaded: only the menu cue may be held as the bed of the preview`) und besteht danach. (2) Engine: Lauf `before_fix` (der Stand vor der Korrektur, neu gebaut, 3 Zyklen): **4 Messpunkte `MUSIC_WRONG_BED`**; die Läufe `tour` und `endurance` (30 Zyklen) danach: **0**.

## 5. Beobachtungen ohne Befund (VERIFIED, aber bewusst kein Fehler)

* **Stopps, die nie beantwortet werden** (`unconfirmed`: 100 in `tour`, 187 in `endurance`): jedes Mal, wenn ein **pausiertes** Rennen aus dem Pausenmenü beendet wird (Neustart, Verlassen), schickt die Registry den Stopp (nach dem Fortsetzen der Komponente, wie `voices.lua` es seit S4-14 tut), und die Rennsammlung wird im selben Augenblick **entladen**; die Antwort kommt nie (`ambient_*`, `crowd_*`, `engine_*`, `mw_*`, `wx_*`, `(paused)`), das Zählwerk zählt sie nach 3 s als „unbestätigt“. **Es ist kein Leck:** die Instanzen gehen mit der Sammlung, und die Zählung der Engine danach zeigt `unmanaged = 0` an allen Punkten. Der Bericht führt sie als `STOP_LOST_WITH_COLLECTION` (Hinweis, kein Befund); ein unbestätigter Stopp eines **Menü**-Klangs wäre ein Befund (`STOP_UNCONFIRMED`, getestet).
* **Verweigerte Starts** (`denied`): 0 in `boot`, `tour`, `endurance`; **3 in `finish`** (am Ende der Schwierigkeitswahl, im Rennen, im Zielrennen), nach Ursache nicht aufgeschlüsselt (`NOT MEASURED`): die Zahl der Instanzen war nie das Problem (höchste Belegung 11 von 48).
* **Tabelleneinträge nach Strecke:** zwischen den zwei Besuchen derselben Strecke in der `tour` liegen bis zu 37 Einträge (die Ambience hält Zonen und Akzent-Zeiten, die vom Ort des Karts nach 3 s Rennen abhängen); in der `endurance` (immer derselbe Ort) ist die Zahl flach (Steigung 0,33): ein Unterschied nach Ort, kein Wachstum.
* **Lua-Heap am Ende der Rennen:** 8346 → 9952 KB über 60 Messpunkte (Steigung +10 KB je Messpunkt) in der `endurance`: gering, abhängig vom Moment; kein Kriterium, weil die Tabellenzählung des Tons (flach) die genauere Messung ist.

## 6. Was dieses Paket ändert

| Datei | Änderung |
|---|---|
| `game/core/audio/music.lua` | **eine Bedingung** (§4) |
| `game/core/audio/life.lua` | neu: der Entwickler-Recorder (nur mit `racing.audio_life`) |
| `game/core/audio/service.lua`, `session.lua` | je ein Aufruf des Recorders (`life.update` je Bild hinter einem Vergleich; `snapshot("begin"/"end")` je Rennsitzung); `life.lua` liest den Dienst aus `package.loaded`, weil Bob einen Ring von `require`s verweigert |
| `tools/audio_pipeline/life_journey.py`, `life_report.py` | der Treiber und die Auswertung |
| `tests/audio_lifecycle.lua`, `tests/test_audio_lifecycle.py` | Lua- und Python-Test; `tests/fixtures/audio_lifecycle/*.log`: die `AUDIO_LIFE`-Zeilen der fünf Läufe |
| `audio-lifecycle-log.csv` (1078 Zeilen: 984 der vier Läufe, 94 des Vorher-Laufs), `audio-lifecycle-report.json` | das Protokoll je Messpunkt und der Bericht (Kriterien, Wachstum, Zählungen) |

Keine Datei von Sprint 2 oder der Oberfläche, kein `game.project`, keine Audiodatei.

## 7. Grenzen, `NOT TESTED`, Risiken

* **Nicht in den Läufen:** der **Boxenstopp** in der Oberfläche (das Aufräumen eines Stopps beim Abbruch ist von `tests/audio_pit.lua` und der Zeile `AUDIO_STOP pit_voices` aus S4-21 belegt, nicht von diesen Läufen), **Koop**, **Meisterschaft/Serie**, die **Rewind-Bibliothek**, der **Abbruch während des Ladens** einer Strecke, das **Beenden des Spiels aus dem Rennen**, **Windows und Web**: alle `NOT TESTED`.
* **Umgebung:** Debug-Engine unter Linux, **Xvfb mit Software-Rasterung** (der Ton hängt nicht an der Grafik, die Zeiten aber schon: nichts hier ist eine Leistungsmessung), OpenAL Soft `null`-Treiber (die Mischung ist echt, ein Gerät gibt es nicht), `engine.max_time_step` 0,05 in den langen Läufen.
* **Der Flood stört den Ton** für 0,85 s an den ruhigen Punkten (nur in der Messung, nie im Spiel, nur mit `racing.audio_life=flood`); er läuft nicht im laufenden Rennen, darum ist die Engine nur an **ruhigen Punkten und in der Pause** gezählt, nicht mitten im Rennen.
* **Prozessspeicher** ist der RSS des Prozesses (die Speicherverwaltung der C-Bibliothek gibt nicht alles zurück); das Plateau schließt ein Leck in der Größe eines Rennens aus, kein kleineres (die Tabellenzählung des Tons ist dafür die feinere Messung).
* **Nichts gehört.** Dass die Musik nach dem Verlassen eines Rennens die richtige ist, ist an den Zuständen des Koordinators gemessen, nicht gehört.

## 8. Befehle, Tests, Rollback

```bash
./tools/defold build                                                         # mit dem Recorder (inert ohne den Schalter)
xvfb-run -a -s "-screen 0 1280x720x24" python3 tools/audio_pipeline/life_journey.py $PWD/build/engines/debug/combined/x86_64-linux/dmengine boot
xvfb-run ... life_journey.py <engine> tour --cycles 10                      # zwei Runden über fünf Strecken (405 s)
xvfb-run ... life_journey.py <engine> endurance --cycles 20                 # dieselbe Strecke 20-mal (810 s)
xvfb-run ... life_journey.py <engine> finish                                # ein echtes beendetes Rennen mit Rewind (287 s)
.cache/ui-qa/bin/python tools/audio_pipeline/life_report.py fixtures         # die AUDIO_LIFE-Zeilen nach tests/fixtures/audio_lifecycle
.cache/ui-qa/bin/python tools/audio_pipeline/life_report.py build            # CSV und Bericht
python3 tools/validation/run_lua.py tests/audio_lifecycle.lua
.cache/ui-qa/bin/python -m unittest tests.test_audio_lifecycle
```

* **Tests:** `tests/audio_lifecycle.lua` (94 Prüfungen, beide Interpreter); `tests/test_audio_lifecycle.py`: die Lua-Suite, die Regeln des Auswertewerkzeugs an erzeugten Defekten (Loop-Konto, Handles, doppelter Motor, Motor im Menü, Rennbank im Menü, Crossfade-Rest, Stopp in Flug, unbestätigter Stopp, Instanzen ohne Konto, falsches Menü-Bett, Steigung), das eingecheckte CSV gegen einen frischen Lauf der eingecheckten Zeilen, die Abnahmezahlen, die Verdrahtung (der Recorder ist nur für Entwickler und schreibt nichts vom Spiel), die Pfade des Pakets.
* **Rollback:** `git revert` der S4-37-Commits. Danach hat das Spiel wieder den Fehler des Menü-Betts; der Recorder ist weg. Nur die Korrektur zurücknehmen: die Bedingung in `music.lua` auf `if M.mode=="preview" and not M.state.menu then` zurücksetzen (und `tests/audio_lifecycle.lua` auslassen).
