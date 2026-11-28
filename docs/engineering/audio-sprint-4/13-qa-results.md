# Sprint 4 (Audio) — S4-37: Ressourcen- und Szenen-Lifecycle, Leak-Regression (`13-qa-results.md`)

Stand: 2026-11-28, Basis `HEAD` `3341a34c` (S4-36). Dieses Paket **ändert eine Zeile Spielcode** (`game/core/audio/music.lua`, ein Fehler im Menü-Bett der Musik, §4) und fügt einen Entwickler-Recorder, einen Treiber der echten Spieloberfläche, ein Auswertewerkzeug, Tests, Messdaten und dieses Dokument hinzu. Kennzeichnung wie in den anderen Dokumenten: **VERIFIED** = in der echten Engine gemessen oder an Dateien belegt; `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln. **Gehört ist nichts.**

**Berichtigung zur ersten Fassung.** Die erste Messreihe dieses Pakets lief unter Xvfb **ohne** feste Wahl des Vulkan-Treibers; die Engine nahm dabei meist die **NVIDIA-Karte** (`boot.log` zeigte die Radeon, alle anderen die RTX 5070), und ich habe im Bericht „Software-Rasterung“ geschrieben, was nicht stimmte. Diese Reihe ist **verworfen**: sie ist keine Messung auf der Referenz-GPU des Spiels (Radeon 890M, `00-scope-and-safety.md`), und ihr Prozessspeicher (rund 1 GB) war der des NVIDIA-Treibers, nicht der des Spiels. **Alle Zahlen unten stammen aus der zweiten Reihe**: Radeon 890M, in einem Wayland-Kompositor ohne Bildschirm (`gamescope --backend headless`), in einem privaten Netzwerk-Namensraum.

## 1. Kurzfassung

1. **Gemessen wurde das ganze Spiel in der echten Engine** (Defold 1.14.1 Debug, Radeon 890M, OpenAL Soft mit dem `null`-Treiber: echte Mischung und echte Ende-Meldungen, nichts erreicht die Lautsprecher), mit echten Tasten in der echten Oberfläche (die Tastenfolgen der Sprint-2-Proben): **vier Läufe, 1589 Messpunkte** (dazu 94 eines Vorher-Laufs), **267 Zählungen der Engine selbst** und **419 Abfragen des Ressourcenregisters der Engine** (§2).
2. **Abnahme 1: keine wachsende Voice-/RAM-Zahl bei wiederholtem Szenenwechsel: erfüllt.** 40 Zyklen derselben Strecke (je Zyklus Rennen, Pause, Fortsetzen, Pause, Neustart, Pause, Verlassen; 80 Rennsitzungen, 26 Minuten): Voices im selben Moment **10 in 31 Zyklen** (11 in sechs, 12 in dreien), Boden der Voices im letzten Drittel = Boden im ersten (10 = 10); Tabelleneinträge der Audiomodule an den 120 Enden einer Rennsitzung **Steigung 0,13 je Messpunkt**; **die Klangressourcen, die die Engine selbst geladen hält, sind in jedem Zustand dieselben** (Rennen und Pause auf Iron Chorus: 100 Klangdateien, 4,95 MB, 153 Komponenten in allen 255 Abfragen; Hauptmenü: 13 Dateien, 1,03 MB, 14 Komponenten in allen 31, auch nach 80 Rennen); Prozessspeicher nach dem Aufwärmen **Steigung −0,55 MB je Zyklus** (Mittel 406,6 → 384,5 MB, Schwankung 375 bis 413 MB ohne Trend).
3. **Abnahme 2: alle Loops stoppen oder wechseln an den vorgesehenen Stellen: erfüllt, nach einer Korrektur.** Jede Schleife, die beginnt, endet genau einmal (`gestartet − beendet = laufend` in **allen 1683** Messpunkten); an keinem der 154 Enden einer Rennsitzung hält die Registry etwas vom Rennen (kein Effekt, keine Ambience, kein Motor, nur Musik und UI); **keine Engine doppelt** (höchstens 1 tief + 1 hoch je Spieler, Gegner höchstens 6).
4. **Ein Fehler gefunden und behoben** (§4): wer ein Rennen **direkt in die Streckenwahl verlässt**, hatte danach **die Rennmusik seiner Strecke als Menümusik**, auf allen Menüschirmen bis zum nächsten Rennen. Er stammt nicht aus Sprint 4 (der Ausgangsstand `118b04c` zeigt dasselbe). Eine Bedingung in `music.lua`; Vorher-Lauf: 4 Messpunkte mit dem Fehler (zwei Vorfälle) in 3 Zyklen, nachher 0 in 50 Zyklen.
5. **Die Engine selbst gezählt, nicht nur die Registry:** an **allen 267** Zählpunkten hielt die Engine **keine einzige Sound-Instanz, die die Registry nicht kennt** (0 „unmanaged“); höchste Belegung eines Rennens **13 von 48** Instanzen (Spitze der Registry 16 von 33).
6. **Zu den drei Hinweisen des ersten Berichts** (§5): die Umgebung ist ersetzt (Radeon, §2); die nie beantworteten Stopps kommen **nur beim Verlassen** eines Rennens (die Sammlung wird entladen), **nie beim Neustart** (0 von 50), und die Engine hält danach nichts (§5.1); die verweigerten Starts sind **1** in vier Läufen: ein zweites `confirm`, solange das erste klingt (§5.2).
7. **Offen:** Boxenstopp, Koop, Meisterschaft und der Abbruch während des Ladens sind **nicht** Teil der Läufe (`NOT TESTED`, §8); nichts gehört.

## 2. Was gemessen wurde (VERIFIED)

**Werkzeug.** `game/core/audio/life.lua` (nur mit `racing.audio_life=flood`; ohne den Schalter ein Vergleich je Bild und sonst nichts; es schreibt keinen Spielzustand, `tests/test_audio_lifecycle.py` prüft das am Code) druckt `AUDIO_LIFE`-Zeilen: bei jedem Wechsel des Bildschirms, **2,5 s danach** (der ruhige Punkt: der Schirm hatte Zeit zu starten und das zu beenden, was er beendet), beim Beginn und Ende jeder Rennsitzung des Tons und alle 10 s. Je Zeile: Voices und Loops (je Kategorie, je Bank, die Handles ohne `play_id`, die Komponenten, doppelte Komponenten/Eigner), **die Zähler der Registry** (gestartet, beendet, Stopps in Flug, nie beantwortete Stopps mit Namen, veraltete Rückrufe, fehlgeschlagene Starts/Stopps, verweigerte Starts mit Art und Klang), die angehängten Bänke (mit Pause), den Zustand des Soundtracks (Modus, aktuell, ausblendend, Menü-Stück, Stinger, Ziel, Fade, geladene und freigegebene Musikbänke), den Lua-Heap **nach einer vollen Müllsammlung**, die **Zahl der Tabelleneinträge, die die Audiomodule selbst halten** (ihre Felder und die Upvalues ihrer Funktionen, nicht die Register der Inhalte und nicht die Spielmodule), den Prozessspeicher (`/proc/self/status`).

**Die Zählung der Engine („Flood“).** Am ruhigen Punkt (nicht im laufenden Rennen) werden 60 stumme Stimmen auf einer Komponente der UI-Bank gestartet, 0,25 s später alle per ID gestoppt; die **beantworteten** Stopps (`sound_stopped`) sind die freien Instanzen der 48 der Engine (die Methode von `voice-lifecycle-test-results.md`). `unmanaged = (48 − frei) − Voices der Registry`; Stopps, die noch unterwegs sind, halten ihre Instanz bis zur Antwort und werden abgezogen (`pending_stops`). Gegenprobe des ersten Laufs: eine Taste **während** des Floods bekam einen Wisch (`screen_transition`), für den keine Instanz mehr da war: der Treiber wartet seither auf das Ende des Floods (`dwell`), bevor er eine Taste drückt.

**Das Ressourcenregister der Engine.** Die Debug-Engine liefert über ihren Dienst `/resources_data` jede geladene Ressource mit Größe und Zahl der Verweise (das Format beschreibt der Dienst selbst: `RESS`, Name, Erweiterung, Speicher, Platte, Verweise). Der Treiber liest es an jedem ruhigen Punkt und führt **Klangdateien** (`.oggc`/`.wavc`), **Klangkomponenten** (`.soundc`) und Sammlungen. Das ist die Gegenprobe zur Registry des Tons: was die Engine hält, **egal wie klein**, steht hier.

**Der Treiber.** `tools/audio_pipeline/life_journey.py`: echte Tasten über die Sprint-2-Helfer `menu_probe`, `pause_probe`, `results_shots_probe` (nichts davon ist verändert), in einem **privaten Netzwerk-Namensraum** (der Dienst der Debug-Engine lauscht auf allen Schnittstellen), **nur der Radeon-Treiber** (`VK_DRIVER_FILES`), die Bilddarstellung in `gamescope --backend headless` (ein Wayland-Kompositor ohne Bildschirm: nicht der Schreibtisch des Inhabers, nicht von der Bildschirmsperre abhängig). Ein erster Versuch auf einem verschachtelten Xwayland wurde beim Sperren des Bildschirms mitten im Lauf unbrauchbar (das Fenster läuft gesperrt mit 1 fps, die Menütasten sprangen doppelt) und ist **kein Teil der Ergebnisse**; `--display nested` bleibt als Option für entsperrte Rechner. Vier Läufe, jeweils ein eigener Engine-Start mit eigenem Profil:

| Lauf | Was | Dauer | Messpunkte | Zählungen der Engine |
|---|---|---:|---:|---:|
| `boot` | der Kaltstart: Intro, Titel, Hauptmenü, Einstellungen, Credits, Beenden | 29 s | 21 | 7 |
| `tour` | **zwei Runden über die fünf Strecken** (10 Zyklen): Streckenwahl, Rennen, Pause, Fortsetzen, Pause, **Neustart**, Pause, **Verlassen** (jeder zweite Zyklus über das Hauptmenü) | 397 s | 308 | 52 |
| `endurance` | **dieselbe Strecke 40-mal** (derselbe Zyklus): was wächst, wenn nichts Neues geladen wird | 1589 s | 1224 | 202 |
| `finish` | ein **echtes beendetes Rennen** (Autopilot, 3 Runden, 12 Fahrer, rund 250 s), das Ende, das **Riff-Rewind-Angebot, die Wiedergabe, die Frage nach dem Speichern**, die Ergebnisse, Neustart aus den Ergebnissen, Pause, Hauptmenü | 287 s | 36 | 6 |

Das sind **102 Rennsitzungen** des Tons (20 in `tour`, 80 in `endurance`, 2 in `finish`), **50 Neustarts und 50 Verlassen aus dem Pausenmenü**, die Wiedergabe der Highlights und alle Bildschirme der Aufgabe: Intro, Titel, Hauptmenü, Einstellungen, Credits, Streckenwahl, Schwierigkeit, Laden, Rennintro, Rennen, Pause, Zielrennen, Rewind-Angebot, Rewind-Wiedergabe, Rewind-Speichern, Ergebnisse (`audio-lifecycle-report.json`, `journeys.*.screens`; der Test prüft die Liste). Ein früher 20-Zyklen-Lauf endete mit einem einmaligen Sprung des Prozessspeichers im letzten Zyklus (435 → 459 MB); der 40-Zyklen-Lauf zeigt, dass es kein Trend ist (§3.1), und ersetzt ihn.

## 3. Ergebnis je Abnahme (VERIFIED, `audio-lifecycle-report.json`)

### 3.1 Keine wachsende Voice-/RAM-Zahl (Endurance: 40 Zyklen, eine Strecke, Iron Chorus)

| Messung | Ergebnis | Regel (`CRITERIA`) |
|---|---|---|
| **Voices**, erste Pause jedes Zyklus (das Rennen voll lebendig, immer derselbe Moment) | **10** in 31 Zyklen, 11 in sechs, 12 in dreien (zusätzliche Stimmen der Ambience); Boden im ersten / letzten Drittel: **10 / 10** | der Boden des letzten Drittels ist nicht höher als der des ersten (eine hängende Stimme ginge nie weg: der Boden stiege) |
| **Tabelleneinträge der Audiomodule an den 120 Enden einer Rennsitzung** (3 je Zyklus: vor dem Laden, beim Neustart, beim Verlassen) | 763 (der erste, noch ohne Strecke) und danach 959 / 1016 bis 1026 / 1048 je Art, ohne Trend, **Steigung 0,13 je Messpunkt** | unter 1 je Messpunkt (ein vergessener Bank-, Voice- oder Handle-Eintrag sind 10 und mehr) |
| **Ressourcen der Engine** (Klangdateien, Bytes, Klangkomponenten) in jedem Zustand | **gleich bei jeder Wiederkehr**: 419 Abfragen, 0 Abweichungen; das Hauptmenü nach 80 Rennen ist das Hauptmenü nach dem Kaltstart (13 Dateien, 1 032 928 B, 14 Komponenten) | `sound_resources_exact` |
| **Prozessspeicher**, erste Pause je Zyklus, nach 4 Zyklen Aufwärmen | **Steigung −0,55 MB je Zyklus**; Mittel der ersten 5 Zyklen 406,6 MB, der letzten 5 **384,5 MB**; Schwankung 374,7 bis 413,3 MB; erster Wert 389,3, Spitze 437,9 im 2. Zyklus, letzter 382,7 | Steigung unter 0,57 MB je Zyklus und das Mittel der letzten 5 nicht höher als 0,57 MB je Zyklus Abstand über dem der ersten 5 (ein Rennen bringt 2,6 MB Audiodaten, S4-36: ein Leck von einem Fünftel davon würde auffallen; Speicherverwaltung und Treiber bewegen die Zahl um ±10 MB ohne Trend) |
| **Lua-Heap** nach voller Sammlung, erste Pause je Zyklus | 10 272 → 11 391 KB, Steigung +37 KB je Zyklus | Beobachtung (der Heap hängt vom Moment im Rennen ab; die Tabellenzählung des Tons ist die genauere Messung), kein Kriterium |
| **Spitze des Prozessspeichers** (`VmHWM`) | 395 → 461 MB | Beobachtung: die Spitze liegt im Laden einer Strecke, nicht im Ton |

**Lesart.** Was dem **Ton** gehört (Voices, Handles, Bank-Einträge, die Tabellen der Module, die Klangressourcen der Engine), wächst nicht, über 40 Zyklen und 80 Rennsitzungen. Der Prozessspeicher steigt nach dem Aufwärmen **nicht**: er fällt von der Spitze im 2. Zyklus (438 MB) auf 375 bis 386 MB und schwankt. **In der `tour`** (fünf verschiedene Strecken) liegt er in der zweiten Runde bei **574 bis 592 MB** gegen 450 bis 566 MB in der ersten (Mittel der gewärmten Zyklen 577,0 → 579,7 MB): aus der Differenz zu den rund 385 MB bei nur einer Strecke behält der Prozess **etwa 40 bis 50 MB je schon besuchter Strecke** (eine Ableitung aus den Zahlen, keine Messung der Ursache: Treiber und Speicherverwaltung der Engine, **nicht** der Ton, denn pro Rennen kommen nur 2,6 MB Audiodaten dazu), und die Zahl ist durch die fünf Strecken begrenzt, sie wächst nicht mit den Besuchen.

### 3.2 Alle Loops stoppen oder wechseln an den vorgesehenen Stellen

| Prüfung | Ergebnis |
|---|---|
| gestartet − beendet = laufend (jede Schleife endet genau einmal) | **0 Verstöße in 1683 Messpunkten** (`LOOP_ACCOUNT`, auch im Vorher-Lauf); am Ende der Läufe: `endurance` 1225 gestartet / 1224 beendet, `tour` 326 / 325, `finish` 249 / 248, `boot` 1 / 0 (die eine laufende Schleife ist die Menümusik) |
| Voices ohne `play_id` (ein Anspruch ohne Beweis), zwei Voices auf einer Komponente oder einem Eigner | **0** (`HANDLES`) |
| **Ende jeder Rennsitzung (154 Messpunkte `end`)**: Effekte 0, Ambience 0, Motoren 0/0/0, die Rennbank nicht angehängt, die Stimmen der Welt-Bank 0 | **0 Verstöße** (`ENGINE_LEFT`, `RACE_BANK_LEFT`, `RACE_VOICES_LEFT`, `teardown_clean`) |
| **Motor doppelt gestartet**: tiefe/hohe Schicht des Spielers im Rennen und in der Pause | **höchstens 1/1** (Gegner höchstens 6, im Hörbereich), `ENGINE_DOUBLE` 0 |
| **Crossfade-Reste** 2,5 s nach jedem Bildschirmwechsel: ausblendende Stimme, laufender Fade, ladende oder freigegebene Musikbank, Stinger | **0** (`CROSSFADE_REST`) |
| **UI-Audio nach dem Collection-Wechsel**: UI-Stimmen an den ruhigen Punkten (2,5 s nach dem Wechsel) | **0 an allen** (der Klang des Wechsels ist vorbei); Stopps in Flug an einem ruhigen Punkt: außer nach dem Abbau eines Rennens **0** (`STOP_PENDING` ist nur für Klänge außerhalb eines Rennens ein Befund) |
| **das richtige Menü-Bett**: auf jedem Menüschirm spielt nur ein Menü-Stück (`menu_main`, Garage, Meisterschaft, Podium, Rewind) oder die Vorschau einer Strecke | **0 Verstöße in den vier Läufen nach der Korrektur; 4 im Lauf davor** (`MUSIC_WRONG_BED`, §4) |
| **Rennsitzung begonnen und beendet**, keine Überlappung zweier Rennen, kein Rennen am Leben auf einem Menüschirm | 0 Verstöße (`SESSION_OVERLAP`, `RACE_ALIVE_IN_MENU`) |
| **Neustart (50) und Verlassen (50) aus der Pause, das Ende eines Rennens mit Rewind-Wiedergabe (Angebot, Wiedergabe, Speicherfrage, Ergebnisse)** | die Registry ist danach auf Menü/UI zurück (Messpunkt `end`), die Engine hält nichts außer ihr (Zählung und Ressourcenregister) |

### 3.3 Die Engine, gezählt (Flood, 267 Punkte)

| Lauf | Zählungen | `unmanaged` | Höchste Belegung der 48 Instanzen | niedrigste freie |
|---|---:|---:|---:|---:|
| boot | 7 | **0** | 1 | 47 |
| tour | 52 | **0** | 12 | 36 |
| endurance | 202 | **0** | 13 | 35 |
| finish | 6 | **0** | 11 | 37 |

An jedem dieser Punkte ist `(48 − frei) = Voices der Registry + Stopps in Flug`: die Registry kennt jede Instanz, die die Engine hält, und die Engine hält keine, die die Registry vergessen hat. **Beide Seiten stimmen überein.**

## 4. Der Fehler: die Rennmusik als Menümusik (VERIFIED, behoben)

**Befund.** Wer aus dem Pausenmenü **„Track Select“** wählt (oder das Rennen sonst direkt in die Streckenwahl verlässt), hört danach auf **allen Menüschirmen die Musik seiner Rennstrecke** (z. B. `cathedral_of_ash_continuous`, `machine_reign_continuous`), im Hauptmenü, in den Einstellungen, überall, **bis zum nächsten Rennen**. Der Messpunkt: `MUSIC_WRONG_BED` in **vier Messpunkten** (zwei Vorfälle, je der ruhige Punkt und die Zählung im Hauptmenü) eines Laufs von drei Zyklen (`before_fix`).

**Ursache.** Die Streckenwahl lässt die Vorschau einer Strecke spielen (`play_track_preview`), die die Last des Menü-Stücks abbricht (`player.cancel`). Wenn die Vorschau beginnt, hält der Koordinator „das, was gerade spielt“ als **Menü-Bett**, zu dem er nach der Vorschau zurückkehrt (`player.suspend_menu`). Hat die Last des Menü-Stücks nie beendet (das Rennen wurde direkt verlassen), ist das, was gerade spielt, **die Rennmusik**: sie wurde zum „Menü-Bett“ und nach der Vorschau zur Menümusik. Mit einer anderen Reihenfolge der Lasten (die Menübank war schon da) tritt es nicht auf: darum zeigten ihn nur die Läufe mit direktem Verlassen.

**Herkunft.** Nicht aus Sprint 4: der Ausgangsstand von Sprint 4 (`118b04c`, aus dem Git-Archiv in ein Verzeichnis entpackt) liefert in einer Lua-Nachstellung (zwei Reihenfolgen der Lasten) **dieselbe Folge** wie `HEAD` vor der Korrektur. Es ist ein **Fehler des Spiels vor diesem Sprint**, in einem Audio-Pfad (`game/core/audio/`), den dieses Paket ändern darf.

**Korrektur** (`game/core/audio/music.lua`, eine Bedingung):

```lua
-- vorher:   if M.mode=="preview" and not M.state.menu then player.suspend_menu(M.state) end
-- nachher:  if M.mode=="preview" and not M.state.menu and M.state.current and M.state.current.id==M.menu_cue then player.suspend_menu(M.state) end
```

Nur das **echte Menü-Stück** wird als Bett gehalten; eine Rennmusik, die noch aktuell ist, blendet aus, und das Menü-Stück wird nach der Vorschau neu geladen. Das Verhalten von allem, was schon richtig lief, ist unverändert: `tests/music.lua`, `music_presentation`, `music_state`, `music_final`, `music_chase`, `rewind_music`, `mix_plan` sind grün (193 Python-Tests der Musikpfade).

**Beleg.** (1) `tests/audio_lifecycle.lua` (96 Prüfungen, beide Interpreter): beide Reihenfolgen der Lasten, drei Runden, es spielt nach der Vorschau das **Menü**-Stück, genau eine Musikstimme im Hauptmenü, jede Schleife endet genau einmal; **er schlägt auf dem Stand vor der Korrektur fehl** (`menu bank not loaded: only the menu cue may be held as the bed of the preview`) und besteht danach. (2) Engine: Lauf `before_fix` (der Stand vor der Korrektur, neu gebaut, 3 Zyklen): **4 Messpunkte `MUSIC_WRONG_BED`**; die Läufe `tour` und `endurance` (50 Zyklen) danach: **0**.

## 5. Die drei Hinweise des ersten Berichts, nachgeprüft (VERIFIED)

### 5.1 Nie beantwortete Stopps: nur beim Verlassen, nie beim Neustart

**Der erste Bericht sagte „bei jedem Neustart oder Verlassen“: das war falsch für den Neustart.** Die Auswertung ordnet jetzt jede Erhöhung des Zählers `unconfirmed` dem **letzten Ende einer Rennsitzung** davor zu (`lost_stops` im Bericht), mit dem Bildschirm, in den es führte:

| Ende einer Rennsitzung führt in | Zahl der Enden | nie beantwortete Stopps danach |
|---|---:|---:|
| `RACE_INTRO` (**Neustart** aus dem Pausenmenü: die Rennsammlung bleibt geladen) | `tour` 10 + `endurance` 40 = **50** | **0** |
| `TRACK_SELECT` (**Verlassen** aus dem Pausenmenü: die Rennsammlung wird entladen) | 10 + 40 = **50** | 101 + 373 = **474** (9,3 bis 10,1 je Verlassen) |
| `MAIN_MENU` (Verlassen aus der Pause im `finish`-Lauf) und `RESULTS` (das Ende des Rennens nach dem Rewind) | 1 + 1 | 10 und 2 |

Die Namen sind fast immer Klänge der Rennbank und der Welt-Bank **in Pause** (`ambient_*`, `crowd_*`, `engine_*`, `mw_*`, `wx_*`, `(paused)`); beim Ende nach dem Rewind sind es zwei Gegner-Motoren ohne Pause. **Ursache** (aus den Zahlen, nicht aus dem Code der Engine bewiesen): `bootstrap.script` ruft `race_audio.stop()` in `final()` der Rennsammlung, und im selben Augenblick wird sie entladen; die Antwort `sound_stopped` auf eine Nachricht an eine Komponente, die es dann nicht mehr gibt, kommt nicht. Beim Neustart (`restart()`) lebt die Sammlung weiter: **alle Stopps werden beantwortet**. **Es ist kein Leck:** die Zählung der Engine zeigt danach an allen 267 Punkten `unmanaged = 0`, und das Ressourcenregister der Engine zeigt nach dem Verlassen genau die Klangdateien des Menüs (13, 1 032 928 B, 14 Komponenten, in allen 31 Abfragen des Hauptmenüs). Das Zählwerk der Registry meldet die Stopps nach 3 s als „unbestätigt“; der Bericht führt sie als Hinweis `STOP_LOST_WITH_COLLECTION` (ein unbestätigter Stopp eines **Menü**-Klangs wäre ein Befund, getestet). **Nicht geändert:** die Unterscheidung „Komponente gibt es nicht mehr“ gegen „Komponente lebt, keine Antwort“ im Zählwerk (`go.get` auf die Komponente beim Ablauf der 3 s) wäre eine Änderung von `voices.lua`; sie macht das Zählwerk ehrlicher, ändert aber kein Verhalten: **Vorschlag, nicht umgesetzt.**

### 5.2 Verweigerte Starts

Der Recorder schreibt jetzt Art und Klang mit. **1 verweigerter Start in 1683 Messpunkten** (`finish`, am Bildschirm der Schwierigkeit): `same_sound:confirm`: die Registry erlaubt dem Klang `confirm` **eine** Stimme (`max_voices = 1`), ein zweiter Druck auf Bestätigen, solange der erste klingt, bekommt keine zweite (der Treiber drückt zweimal im Abstand von 0,25 s). In der verworfenen ersten Reihe kam einmal `same_sound:jump` dazu (zwei Sprünge innerhalb der Dauer eines Sprung-Klangs; dieselbe bekannte Ablehnung wie in `08-metal-world-soundscapes.md`). Beides ist die **Regel der Registry** (eine Stimme je Klang), keine Knappheit: `category_full`, `no_bank`, `paused`, `no_component` kamen **nie** vor; die höchste Belegung war 13 von 48.

### 5.3 Umgebung

Ersetzt (§2): Radeon 890M in einem Kompositor ohne Bildschirm statt Xvfb mit der NVIDIA-Karte; Prozessspeicher in dieser Reihe 375 bis 460 MB statt rund 1 GB. Das Plateau schließt ein Leck in der Größe eines Rennens aus (2,6 MB Audiodaten, über 100 MB in 40 Zyklen), kein kleineres; die feinere Messung sind die Tabellenzählung des Tons und das Ressourcenregister der Engine (beide exakt).

## 6. Beobachtungen ohne Befund

* **Tabelleneinträge nach Strecke:** zwischen den zwei Besuchen derselben Strecke in der `tour` liegen bis zu 35 Einträge (die Ambience hält Zonen und Akzent-Zeiten, die vom Ort des Karts nach 3 s Rennen abhängen); in der `endurance` (immer derselbe Ort) ist die Zahl flach: ein Unterschied nach Ort, kein Wachstum.
* **Lua-Heap an den Enden der Rennen:** 8330 → 10 777 KB über 120 Messpunkte (Steigung +8 KB je Messpunkt) in der `endurance`: gering, abhängig vom Moment; kein Kriterium.

## 7. Was dieses Paket ändert

| Datei | Änderung |
|---|---|
| `game/core/audio/music.lua` | **eine Bedingung** (§4) |
| `game/core/audio/life.lua` | neu: der Entwickler-Recorder (nur mit `racing.audio_life`) |
| `game/core/audio/service.lua`, `session.lua` | je ein Aufruf des Recorders (`life.update` je Bild hinter einem Vergleich; `snapshot("begin"/"end")` je Rennsitzung); `life.lua` liest den Dienst aus `package.loaded`, weil Bob einen Ring von `require`s verweigert |
| `tools/audio_pipeline/life_journey.py`, `life_report.py` | der Treiber und die Auswertung |
| `tests/audio_lifecycle.lua`, `tests/test_audio_lifecycle.py` | Lua- und Python-Test; `tests/fixtures/audio_lifecycle/*.log` und `*.res.jsonl`: die `AUDIO_LIFE`-Zeilen und das Ressourcenregister der fünf Läufe |
| `audio-lifecycle-log.csv` (1683 Zeilen: 1589 der vier Läufe, 94 des Vorher-Laufs), `audio-lifecycle-report.json` | das Protokoll je Messpunkt und der Bericht (Kriterien, Wachstum, Zählungen, Stopps, Ablehnungen, Ressourcen) |

Keine Datei von Sprint 2 oder der Oberfläche, kein `game.project`, keine Audiodatei.

## 8. Grenzen, `NOT TESTED`, Risiken

* **Nicht in den Läufen:** der **Boxenstopp** in der Oberfläche (das Aufräumen eines Stopps beim Abbruch ist von `tests/audio_pit.lua` und der Zeile `AUDIO_STOP pit_voices` aus S4-21 belegt, nicht von diesen Läufen), **Koop**, **Meisterschaft/Serie**, die **Rewind-Bibliothek**, der **Abbruch während des Ladens** einer Strecke, das **Beenden des Spiels aus dem Rennen**, **Windows und Web**: alle `NOT TESTED`.
* **Umgebung:** Debug-Engine unter Linux, Radeon 890M in einem Kompositor ohne Bildschirm (die Zeiten sind keine Leistungsmessung), OpenAL Soft `null`-Treiber (die Mischung ist echt, ein Gerät gibt es nicht), `engine.max_time_step` 0,05 in den langen Läufen. Ein Bildschirm, der sich während eines Laufs sperrt, hätte ein verschachteltes Fenster auf 1 fps gebracht: der Kompositor ohne Bildschirm ist davon unabhängig.
* **Der Flood stört den Ton** für 0,85 s an den ruhigen Punkten (nur in der Messung, nie im Spiel, nur mit `racing.audio_life=flood`); er läuft nicht im laufenden Rennen, darum ist die Engine nur an **ruhigen Punkten und in der Pause** gezählt, nicht mitten im Rennen.
* **Prozessspeicher** ist der RSS des Prozesses (die Speicherverwaltung der C-Bibliothek gibt nicht alles zurück); das Kriterium ist ein Trend, kein Absolutwert.
* **Nichts gehört.** Dass die Musik nach dem Verlassen eines Rennens die richtige ist, ist an den Zuständen des Koordinators gemessen, nicht gehört.

## 9. Befehle, Tests, Rollback

```bash
./tools/defold build                                                         # mit dem Recorder (inert ohne den Schalter)
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json; unset WAYLAND_DISPLAY
E=$PWD/build/engines/debug/combined/x86_64-linux/dmengine
run() { gamescope --backend headless -W 1280 -H 720 -w 1280 -h 720 -r 60 -- python3 tools/audio_pipeline/life_journey.py $E "$@"; }
run boot --label xr_boot
run tour --cycles 10 --label xr_tour                                         # zwei Runden über fünf Strecken
run endurance --cycles 40 --label xr_endurance40                             # dieselbe Strecke 40-mal (26 min)
run finish --label xr_finish                                                 # ein echtes beendetes Rennen mit Rewind
.cache/ui-qa/bin/python tools/audio_pipeline/life_report.py fixtures         # build/s437/xr_*.log -> tests/fixtures/audio_lifecycle
.cache/ui-qa/bin/python tools/audio_pipeline/life_report.py build            # CSV und Bericht
python3 tools/validation/run_lua.py tests/audio_lifecycle.lua
.cache/ui-qa/bin/python -m unittest tests.test_audio_lifecycle
```

* **Tests:** `tests/audio_lifecycle.lua` (96 Prüfungen, beide Interpreter); `tests/test_audio_lifecycle.py`: die Lua-Suite, die Regeln des Auswertewerkzeugs an erzeugten Defekten (Loop-Konto, Handles, doppelter Motor, Motor im Menü, Rennbank im Menü, Crossfade-Rest, Stopp in Flug, unbestätigter Stopp, Instanzen ohne Konto, falsches Menü-Bett, Steigung), das eingecheckte CSV gegen einen frischen Lauf der eingecheckten Zeilen, die Abnahmezahlen, die Verdrahtung (der Recorder ist nur für Entwickler und schreibt nichts vom Spiel), die Pfade des Pakets.
* **Rollback:** `git revert` der S4-37-Commits. Danach hat das Spiel wieder den Fehler des Menü-Betts; der Recorder ist weg. Nur die Korrektur zurücknehmen: die Bedingung in `music.lua` auf `if M.mode=="preview" and not M.state.menu then` zurücksetzen (und `tests/audio_lifecycle.lua` auslassen).
