# Sprint 4 (Audio) — S4-14: Voice-Kontrolle und Lebenszyklus, Messprotokoll (`voice-lifecycle-test-results.md`)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. Gehört zu `05-spatial-audio.md` §13. Kennzeichnung: **VERIFIED** = in der echten Engine gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

## 1. Kurzfassung

1. **Gemessen wurde in der echten Defold-1.14.1-Engine** (Linux, Radeon 890M, PipeWire-Null-Senke, Xvfb), nicht an Annahmen: ein Protokoll (`game/main/voice_probe.lua`) ruft die Voice-API auf, zwei Test-Voices stehen hart links und hart rechts, und die **Stereo-Aufnahme** zeigt an den Pegeln beider Kanäle, was ein Aufruf bewirkt hat (`tools/audio_pipeline/voice_protocol.py`).
2. **Die API gibt es, und sie ist pro Voice benutzbar:** `sound.play` (liefert eine `play_id`), `sound.stop`, `sound.set_gain`, `sound.set_pan` mit `{play_id}`, Rückmeldungen `sound_done`/`sound_stopped`. Ein Fallback ist nicht nötig (er bleibt für Testdoubles und ältere Engines im Code).
3. **Drei Fallen, die das Protokoll gezeigt hat und die jetzt abgesichert sind:**
   * `sound.play` gibt **auch dann eine Nummer zurück, wenn die Engine den Klang gar nicht abspielen kann** (alle 48 Instanzen belegt; sie schreibt `ERROR:GAMESYS` ins Log). Eine `play_id` ist ein Anspruch, kein Beweis.
   * **Ein Stopp auf einer pausierten Komponente wartet bis zum Fortsetzen** (die Voice behält ihre Instanz, keine Rückmeldung). Das Freigeben einer pausierten Bank (Rennen neu starten oder verlassen aus dem Pausenmenü) ließ so **7 von 48 Instanzen** hängen. Behoben: erst fortsetzen, dann stoppen.
   * `go.set` auf eine Komponente trifft **alle** Voices darauf (auch eine stumme zweite), und die Komponente behält ihre letzten Werte für die nächste Voice.
4. **Der Fehler war im echten Spielablauf spürbar:** wer ein Rennen **aus dem Pausenmenü neu startet**, verlor ohne die Korrektur bei jedem Neustart **8 bis 10 von 48 Sound-Instanzen** (nach drei Neustarts 26, freie Instanzen 38 → 14). Nach vier bis fünf Neustarts wäre der Ton weg gewesen. Mit der Korrektur: 0 (Solo und Koop, dreimal je Lauf, §10).
5. **Status `PASS`:** alle 20 Messprüfungen der echten Engine, 148 Lua-Prüfungen des Registers, die Neustart-Läufe in der Engine (Solo, Koop), Gegenproben (acht absichtlich eingebaute Fehler fallen durch).

## 2. Verfahren (wiederholbar)

```bash
RIFF_VOICE_PROBE=1 RIFF_AUDIO_EVIDENCE=$PWD/build/audio-evidence-s414-api ./tools/defold audio-smoke --mode fixture
.cache/ui-qa/bin/python tools/audio_pipeline/voice_protocol.py build/audio-evidence-s414-api/fixture-headliner-music0.log build/audio-evidence-s414-api/fixture-headliner-music0.wav --json out.json
```

* `racing.voice_probe=1` (nur Entwickler, `RIFF_VOICE_PROBE=1` für `tools/validation/audio_probe.py`) lässt `game/main/audio_probe.lua` **statt der Fixture-Show** das Protokoll fahren; alle Bänke sind pausiert, Musik aus. Der Rahmen ist die bestehende Betriebsart `fixture`: kein Eingriff in `tools/defold`, `game.project` oder `bootstrap.script`.
* Der Wrapper bricht bei `ERROR:GAMESYS` ab; das Protokoll löst absichtlich zwei Engine-Fehlermeldungen aus (die Überflutung der Instanzen und eine Komponente, die es nicht gibt), diese zwei Meldungen sind dort nur für `RIFF_VOICE_PROBE=1` ausgenommen.
* **Zeitplan** (Sekunden des Protokolls; jede hörbare Phase dauert ≥ 1 s): 1,0 zwei Voices starten (A hart links, B hart rechts, dazu eine stumme zweite Instanz A2 auf A's Komponente) · 3,0 `set_gain` pro Voice auf A · 5,0 `set_pan` pro Voice auf B · 7,0 `go.set` von Gain und Pan auf A's Komponente · 9,5 Stopp von A per ID · 11,5 Stopp von B und A2 · 12,5 veraltete und falsche IDs · 14,0 bis 25,5 **Pegelleiter** (pro Voice gegen Komponente) · 26,5 Gain und Pan im selben Bild wie der Start · 29,0 Einmalklang bis zu seinem natürlichen Ende · 31,0 **Überflutung** (60 Plays gegen 48 Instanzen) · 34,0 bis 42,0 **Dienst**: vier Gegner-Loops, Reload, dieselben vier Loops, Reload · 44,0 zweite Überflutung (gibt der Reload alle Instanzen zurück?) · 47,0 bis 55,5 **Leck-Experimente** (Stopp auf pausierter Komponente, Fortsetzen, Fortsetzen vor dem Stopp).

## 3. API-Protokoll (VERIFIED, `sys.get_engine_info().version = 1.14.1`)

| Aufruf | gemessenes Verhalten |
|---|---|
| Vorhanden | `sound.play`, `stop`, `pause`, `set_gain`, `set_pan`, `set_group_gain`, `get_group_gain`, `get_rms`, `is_music_playing` sind Funktionen; `get_group_rms` ist `nil` |
| `sound.play(url, {gain, pan, speed}, callback)` | gibt eine **Zahl** zurück (z. B. 12, 13, 14), **verschieden auch für zwei Voices auf einer Komponente**; ändert die Komponenten-Eigenschaften nicht. Der Optionswert `gain` wird **mit dem derzeitigen Gain der Komponente multipliziert** (Reste einer früheren Nutzung: Gain 0,0807 ergab −46 statt −26 dBFS); deshalb setzt der Dienst jede gesteuerte Voice explizit |
| `callback(self, message_id, message, sender)` | `message_id` = `hash("sound_done")` (natürliches Ende, hier nach 0,4 s) oder `hash("sound_stopped")`; `message.play_id` ist die ID der Voice; `sender` ist die URL **der Komponente**. Nach einem `sound.stop` kommt die Antwort **80 bis 100 ms später**, genau einmal |
| `sound.stop(url, {play_id=id})` | beendet **genau diese Voice** (A gestoppt, A2 auf derselben Komponente spielt weiter); veraltete oder unbekannte ID: stiller No-Op, kein Fehler; `play_id='x'`: Lua-Fehler (`bad argument #4 … number expected`); **fehlende Komponente: kein Lua-Fehler**, die Engine schreibt `ERROR:GAMEOBJECT … could not be found when dispatching message 'stop_sound'` (die Aufrufe sind Nachrichten). Ohne `play_id` würde **jede** Voice der Komponente enden: das wird nie gesendet |
| `sound.set_gain(url, gain, {play_id=id})`, `sound.set_pan(…)` | gelten **für diese Voice**, die Komponente bleibt unverändert (`go.get` vorher = nachher); der Wert ist **absolut und linear** (Verdopplung = +6 dB, Gain 1 = 8 dB über 0,4) und gibt **denselben Pegel wie derselbe Wert als Komponenten-Eigenschaft** (±0,3 dB); auf einer Voice im selben Bild wie ihr Start gesetzt gilt er **von Anfang an**; veraltete oder unbekannte ID: stiller No-Op; falscher Typ: Lua-Fehler |
| `go.set(url, "gain" / "pan", v)` | wirkt auf **laufende** Voices der Komponente, **auf alle** (A und die stumme A2 gemeinsam); fehlende Komponente: Lua-Fehler |
| `sound.set_gain` ohne `play_id` | setzt Komponente und alle ihre Voices (Doku), wird nicht benutzt |
| Kosten eines Aufrufs (24000 Aufrufe, abwechselnd in Blöcken, damit Maschinenlast sich herauskürzt) | pro Voice `sound.set_gain` **2,72 µs**, Komponenten-Eigenschaft `go.set` **1,86 µs** (+0,86 µs, 1,5-fach), pro Voice `sound.set_pan` 2,13 µs. Bei etwa 20 Steueraufrufen je Bild sind das **rund 0,02 ms** mehr; die Nachrichten-Verarbeitung der Engine selbst ist darin nicht erfasst (`NOT MEASURED`) |
| Geschwindigkeit | **kein** Pro-Voice-Aufruf: `go.set(url, "speed")` bleibt eine Komponenten-Eigenschaft (sicher, weil eine lebende Voice ihre Komponente für sich hat) |
| Instanz-Limit (`sound.max_sound_instances = 48`) | `sound.play` gibt auch für die **Voices, die nicht mehr passen, eine Nummer** zurück; die Engine schreibt je Voice `ERROR:GAMESYS: A sound could not be played since all sounds instances are used (48)`; **für diese Voices kommt nie eine Rückmeldung**. Von 60 Plays kamen 38 an (10 Instanzen waren durch pausierte Voices belegt) |
| Stopp auf **pausierter** Komponente | wird erst beim Fortsetzen ausgeführt: freie Instanzen **45 → 39** (6 Voices), beim Fortsetzen **39 → 45**, die sechs Antworten kommen erst dann. **Fortsetzen vor dem Stopp: 45 → 45**, sechs Antworten sofort |

## 4. Gemessene Pegel (VERIFIED, dBFS des linken / rechten Kanals)

| Phase | links | rechts | Aussage |
|---|---:|---:|---|
| 1 A (links) und B (rechts) je Gain 0,5 | −26,4 | −26,4 | gleiche Ausgangslage (die Komponenten sind vorher auf Gain 1, Pan 0 gesetzt) |
| 2 `set_gain(A, 0,1, {play_id})` | **−40,4** | −26,5 | nur A ändert sich, B bleibt auf 0,1 dB |
| 3 `set_pan(B, −1, {play_id})` | −24,9 | **−120** | B wechselt zum linken Lautsprecher, der rechte Kanal ist still |
| 4 `go.set(A, gain .5 / pan 1)` | −26,5 | −20,4 | die Komponenten-Eigenschaft bewegt die laufende Voice A (und A2) nach rechts |
| 5 Stopp von A per ID | −26,5 | −26,5 | A2 auf derselben Komponente spielt weiter: der Stopp trifft nur A |
| 6 Rest per ID gestoppt | −120 | −120 | Stille |
| Pegelleiter pro Voice (0,05 / 0,1 / 0,2 / 0,4) | −46,7 / −40,6 / −34,3 / −28,6 | | +6,1 / +6,3 / +5,7 dB je Verdopplung, Gain 1: −20,4 |
| Pegelleiter Komponente (gleiche Werte) | −46,6 / −40,4 / −34,6 / −28,6 | | **gleich wie pro Voice** (≤ 0,3 dB): die Umstellung ist **pegelneutral** |
| Gain 0,2 und Pan 1 im Startbild | −120 | −34,3 | gilt von Anfang an (Leiter-Wert −34,3) |
| Dienst: vier Gegner-Loops (zwei links, zwei rechts) | −30,9 | −30,1 | hörbar, jeder Kanal trägt zwei Loops |
| Reload (`audio.attach`) | −120 | −120 | **nichts hängt**: alle vier Loops gestoppt |
| Dieselben vier Loops nach dem Reload | −29,8 | −30,9 | **nichts doppelt** (±1,1 dB; eine Verdopplung wäre +3 dB oder mehr) |
| letzter Reload | −120 | −120 | Stille |

## 5. Instanzen und die Lücke beim Freigeben einer pausierten Bank (VERIFIED)

| | ohne Fix | mit Fix |
|---|---:|---:|
| freie Instanzen vor der Freigabe von 7 pausierten Race-Voices / danach | 38 / **38** (7 hängen) | 38 / **45** |
| nicht beantwortete Stopps (`stop_unconfirmed`) am Ende des Dienst-Teils | **7** | **0** |

Der Fix steht in `voices.lua` (`M.stop`: eine pausierte Voice wird zuerst fortgesetzt, dann gestoppt; beides sind Nachrichten an dieselbe Komponente und behalten ihre Reihenfolge, gemessen: sechs Antworten sofort, 45 freie Instanzen). Betroffen war das **Verlassen oder Neustarten aus dem Pausenmenü**: ohne den Fix bleiben dabei bis zu 7 Instanzen der Race-Bank belegt, bis ihre Komponenten fortgesetzt werden.

## 6. Was geändert wurde

| Datei | Änderung |
|---|---|
| `game/core/audio/voices.lua` | Register-Kommentar mit den gemessenen API-Tatsachen; `M.stop` bereinigt zuerst, sendet **nur mit numerischer `play_id`** und per `pcall`, setzt eine pausierte Voice zuerst fort; `M.stopping` (erwartete Antworten), `M.confirm`, Zähler `stale_callbacks`, `stop_unconfirmed` (3 s ohne Antwort), `play_failures`, `stop_failures`; `M.audit()` (Voices ohne ID, doppelte Komponenten oder Besitzer, wartende Stopps) |
| `game/core/audio/service.lua` | `play`: nur eine Voice mit gültiger numerischer `play_id` wird registriert (sonst nichts, gezählt); `finished()`: erwartete Antwort / natürliches Ende / veraltet; **Gain und Pan gehen pro Voice** (`sound.set_gain`/`set_pan` mit `play_id`), Geschwindigkeit bleibt Komponenten-Eigenschaft; Rückfall auf die Komponenten-Eigenschaften, wenn die Funktionen fehlen; NaN wird nicht gesendet |
| `game/core/audio/engine.lua` | der Neustart einer abgelehnten Gegner-Schleife wird gedrosselt (alle 0,25 s statt jedes Bild); ein Rivale, der aus den nächsten vier fällt, gibt seine Stimme **zuerst** frei |
| `game/core/audio/session.lua` | `AUDIO_DEBUG`: `stale_callbacks`, `stop_unconfirmed`, `voice_failures`, `voice_audit`, `denied` (Gründe der abgelehnten Starts) und `denied_top` (die drei häufigsten) |
| `game/main/voice_probe.lua` (neu), `game/main/audio_probe.lua` | das Protokoll in der Engine (nur mit `racing.voice_probe=1`), der Neustart-Ablauf (`restart`, `restart_coop`) und der Versuch zu Stopp und Start im selben Bild (`samecomponent`) |
| `tools/audio_pipeline/voice_protocol.py` (neu), `tools/validation/audio_probe.py` | Auswertung von Log und Aufnahme; `RIFF_VOICE_PROBE` |
| `game/core/audio/ambience.lua` | `ambience.start_loop`: abgelehnte Quellen-Starts alle 0,25 s |
| `tests/audio_voice_lifecycle.lua`, `tests/test_voice_protocol.py`, `tests/test_voice_call_sites.py`, Fixtures `tests/fixtures/voice_protocol_engine_1_14_1.json`, `voice_restart_engine_1_14_1.json` | die Tests |

## 7. Tests (VERIFIED)

| Nachweis | Ergebnis |
|---|---|
| `tests/audio_voice_lifecycle.lua` (echter Dienst, Natives als Stand-in, die so antworten, wie die Engine gemessen wurde; beide Interpreter) | **148 Prüfungen**: Steuerung pro Voice mit ihrer `play_id` (und der Rückfall), Stopp genau einmal und nie ohne ID, die erwartete Antwort / eine zweite / eine unbekannte, ein Stopp der wirft, ein Stopp ohne Antwort nach 3 s, ein `play` ohne Nummer (Fehler / `false` / Text: keine Phantom-Voice, kein Besitzer zurückgelassen), natürliches Ende, **Recycling einer Komponente** mit später Antwort, **Reload** (6 Loops, jede ID genau einmal gestoppt, nichts blind), pausierte Voice zuerst fortsetzen, das Budget (Kategorie-Grenzen 33 < 48 Instanzen; jeder Klang hat ≥ `max_voices` Komponenten), **4000 zufällige Operationen** mit Reload/Pause (Register stets konsistent, jede gestartete Schleife endet genau einmal), **die Gegner-Loops der echten Sitzung über einen Reload** (vier Gegner und zwei Schichten, 300 Bilder ohne Neustart, derselbe Motorzustand bringt nach dem Reload genau sechs Loops zurück, ein neuer ebenfalls, eine abgelehnte Schleife wird ≤ 24-mal je Sekunde versucht) |
| Gegenproben | Stopp ohne `play_id`, Rückmeldung ohne ID-Prüfung, eine Voice ohne Nummer trotzdem registrieren, Fortsetzen vor dem Stopp entfernt, die alte Start-Reihenfolge der gewechselten Gegner, die ungedrosselte Ambience-Quelle: **jeweils fällt der Test durch** |
| `tests/test_voice_protocol.py`, `tests/test_voice_call_sites.py` | die **gemessenen Zahlen der echten Engine** erfüllen alle 20 Erwartungen; die **Neustart-Läufe** (Solo, Koop, und der Zustand ohne den Fix: 26 verloren) werden beurteilt; die Liste der direkten `sound.*`-Aufrufe und das Instanz-Budget sind festgelegt; sieben Regressionen (Pro-Voice-Gain wirkt nicht, wirkt auch auf B, Pro-Voice-Pan bewegt nicht, ein Stopp tötet den Nachbarn, Pro-Voice ≠ Komponente, ein Reload lässt Loops hängen, ein Reload verdoppelt) und das Instanz-Leck werden erkannt; die API-Tatsachen stehen im Fixture; Log- und Aufnahme-Leser auf einer synthetischen Datei |
| Engine-Lauf mit dem Protokoll | `VOICE_API_PASS`, 0 Fehler im Lua-Teil, alle 20 Messprüfungen der Aufnahme bestanden |
| Vollständiger Rennlauf (`./tools/defold audio-smoke`, 3 Runden, ca. 265 s, echte Wiedergabe, mit dem Endstand des Codes) | `AUDIO PLAYBACK PASS`, **0 Fehlerzeilen** (kein `all sounds instances are used`, kein `could not be found`); in allen 52 `AUDIO_DEBUG`-Zeilen `voice_audit=ok`, `stale_callbacks=0`, `stop_unconfirmed=0`, `voice_failures=0`, `listener=camera+kart`, `engine_starts=2`, `engine_failed=0`; höchstens 15 Stimmen gleichzeitig (kumulativ 19, wie vorher), Motor-Stimmen 2 bis 6; Spitze −11,86 dBFS, RMS −29,87 dB, 0 Samples am Anschlag; abgelehnte Starts am Ende 141 (vorher 2243, §7b). Audio-Schritt im Mittel 0,210 ms **unter fremder Last** (Load 5): nicht mit den ruhigen Läufen (0,143 bis 0,213 ms) vergleichbar, `NOT MEASURED` unter ruhiger Maschine; der Mehraufwand der Pro-Voice-Aufrufe allein ist 0,02 ms (§3), die Einsparung durch die zuweisungsfreie Anfrage nicht einzeln gemessen |

## 7b. Zusätzlich in der Engine geprüft (die offenen Punkte des ersten Berichts)

| Frage | Prüfung | Ergebnis |
|---|---|---|
| **Neustart aus dem Pausenmenü** (Solo) | die Rennszene wird pausiert und über den echten `retry`-Weg dreimal neu gestartet; nach jedem Neustart werden die freien Instanzen gezählt und gegen das Register gehalten (`RIFF_VOICE_PROBE=restart`) | **0 verlorene Instanzen** (belegt über das Register hinaus: 0, 0, 0, 0), freie Instanzen 38 → 39, 39, 39; **0** unbeantwortete Stopps, **0** veraltete Antworten, `engine_failed=0`. **Ohne die Korrektur** derselbe Ablauf: 10, 18, **26** verlorene Instanzen (frei 38 → 30 → 22 → **14**) |
| **Koop** | derselbe Ablauf, das nächste Rennen ist ein Koop-Rennen (`RIFF_VOICE_PROBE=restart_coop`) | `session.mode=coop` in allen vier Messungen, **0** verloren (frei 37 in jeder Messung), 11 Register-Stimmen (zwei Menschen-Motoren), `engine_starts=4`, 8 Motor-Stimmen, `listener=camera` (die Intro-Kamerafahrt führt) |
| **Verlassen der Rennszene** (Collection entladen) | die bestehenden Abläufe `rewind-access-smoke` (`natural`, `followup`): Rennen → Ergebnisse (Entladen) → Angebot → Ergebnisse → **zweites Rennen laden** → Ergebnisse | **0** Zeilen `could not be found when dispatching`, **0** Zeilen `all sounds instances are used`, 0 Fehler außer dem bekannten `Unable to create engine web-server (-1)` (Port); beide Abläufe bestanden (17 Prüfungen) |
| **Rewind-Wiedergabe** | derselbe Ablauf `natural`: die Wiedergabe läuft bis zu ihrem natürlichen Ende, dann die Speicherfrage | ohne Audio-Fehler im Engine-Log. Der Audio-Zustand der Wiedergabe ist **nicht** instrumentiert (`game/core/rewind` ist eingefroren): bewiesen ist „keine Fehlermeldung der Engine“, nicht „sie klingt richtig“ |
| **Direkte Aufrufe von `sound.*` außerhalb des Dienstes** (UI-Pulse, Musikkomponente) | `tests/test_voice_call_sites.py` legt die Liste fest (5 Dateien, nur `#pulse`, `#cue`, `#music`) und prüft das Budget | die verwalteten Stimmen (Obergrenze 33) plus höchstens 4 direkte bleiben unter den 48 Instanzen; eine neue direkte Stelle lässt den Test fallen; im Dienst gibt es keinen Stopp ohne `play_id` |
| **Ein Tausch der nächsten vier Gegner** | der Zähler der abgelehnten Starts (`denied`) zeigte im Neustart-Lauf Ablehnungen von `engine_opponent`: ein Newcomer wurde gestartet, bevor der herausgefallene Rivale seine Stimme freigegeben hatte (4 Stimmen) und wartete dann 0,25 s | `engine.lua` gibt die Stimmen der herausgefallenen zuerst frei; in der Engine danach `engine_failed=0` und `denied=0` in allen Neustart-Läufen. **Stopp und Start auf derselben Komponente im selben Bild** sind in der Engine unkritisch (11 von 11 Stopps beantwortet, freie Instanzen 38 → 38, auch Start und Stopp im selben Bild: 10 von 10) |
| **Ein Stopp unterwegs, wenn die Komponente pausiert** | ein Lauf in vier zeigte eine Rivalen-Stimme, deren Antwort erst beim nächsten Fortsetzen kam | gemessene Eigenschaft der Engine: ein Stopp **unterwegs** (80 bis 100 ms) wartet, wenn die Komponente in dieser Zeit pausiert wird (die neue Stimme auf derselben Komponente pausiert sie mit). Folge: höchstens **eine** Instanz bis zum nächsten Fortsetzen oder Freigeben, das Register meldet sie nach 3 s als unbeantwortet und zählt die späte Antwort als veraltet. Im Spiel nur, wenn der Spieler in diesen 100 ms pausiert; die Messung wartet vor dem Pausieren, bis kein Stopp unterwegs ist (danach 0 in allen Läufen) |

### Gefunden und behoben: eine Anfrage in jedem Bild

Der Zähler `denied` (neu, mit den zwei häufigsten Gründen im Debug-Satz `denied_top`) zeigte im vollen Rennen **2243 abgelehnte Starts von `crowd_stage`**, 300 je 5 s, also **eine in jedem Bild**: zwei Ambience-Quellen desselben Klangs mit einer einzigen Stimme (`max_voices=1`), die zweite fragte immer wieder neu und baute dabei jedes Mal eine Kopie des Register-Eintrags. Behoben an zwei Stellen: (1) `service.play` gibt eine laufende Loop ihres Besitzers **ohne jede Zuweisung** zurück (vorher je Aufruf eine Kopie der Beschreibung, ein Schlüssel-String, eine Optionstabelle und eine Assert-Meldung; sechs Module fragen ihre Loops in jedem Bild: 3000 Aufrufe kosten jetzt weniger als 16 KB statt etwa 1 MB), der Allokator kopiert den Eintrag nicht mehr; (2) abgelehnte Quellen-Starts der Ambience (`ambience.start_loop`) werden alle 0,25 s wiederholt. Ergebnis im vollen Rennen: **2243 → 141 Ablehnungen**, `crowd_stage` 8,5 → 0,5 je Sekunde.

### Gefunden und behoben (Nachtrag): die Pressen von Iron Chorus waren stumm

`ambience.lua` forderte für die zeitgesteuerten Gefahren (Pressen, Kolben, Dampf) die Klänge `mw_press_thud`, `mw_structure_creak` usw. an. Diese liegen in der Bank **`metal_world_1`**, die für **Iron Chorus nicht angehängt** ist (Iron Chorus trägt die Bank `iron_chorus`). Im vollen Rennen vor der Korrektur: **77 + 73 abgelehnte Anfragen** in 265 s (`no_bank`, insgesamt 206 mit den Dampf- und Funkenklängen); die Pressen von Iron Chorus blieben stumm.

**Lösung (Inhalt, nicht Voice-Verwaltung):** dieselben Dateien unter eigener ID in der Bank `iron_chorus` (`press_thud`, `structure_creak`, `spark_zap`; `steam_vent` gab es dort schon; `bell_toll` braucht nur die Pendel-Gefahr, und die hat keine Strecke außerhalb der `metal_world_1`-Welten, der Test belegt das für alle Strecken), wie es die Bank für `crowd_*` schon tut; keine zusätzliche angehängte Bank. `ambience.cue_sound(bank, name)` nimmt den Namen der Bank der Strecke zuerst und fällt auf `mw_<name>` zurück, ein Klang, den die Bank der Strecke nicht hat, wird still übersprungen statt Tag für Tag abgelehnt.

* **Kapazität:** keine neue Klangdatei (die drei IDs zeigen auf vorhandene Dateien), `sound.max_sound_data` unverändert 112 von 128 (88 %, bereits vorher Warnung), Klangkomponenten Iron Chorus 136 von 192; `game.project` unverändert.
* **Test:** `tests/audio_hazard_cues.lua` (141 Prüfungen, beide Spuren, über `tests/test_voice_protocol.py`): jeder Cue-Name jeder Gefahr jeder Strecke löst in der Bank der Strecke auf; eine echte Runde auf Iron Chorus spielt Pressen und Dampf über den echten Dienst ohne Ablehnung wegen fehlender Bank; Gegenprobe: mit dem alten Verhalten („immer `mw_`“) fällt der Test.
* **Engine:** voller Rennlauf auf Iron Chorus (265 s): `denied=0/0/141/0/0` (die 141 sind die bekannten, gedrosselten `same_sound:crowd_stage`), `voice_failures=0`, `voice_audit=ok`, 0 Fehlerzeilen. Wie die Pressen im Mix **klingen**, ist nicht gehört (`NOT MEASURED`).

## 8. Risiken und offene Punkte

1. **Die Entladung der Rennszene** ist in den bestehenden Abläufen der Engine ohne Audio-Fehler gelaufen (§7b); das **Freigeben der Instanzen** beim Entladen selbst lässt sich nicht zählen (die Komponenten sind danach weg): `race_audio.stop()` räumt das Register vor dem Entladen, native Voices enden mit ihrer Komponente. Der Neustart innerhalb einer geladenen Szene (der `attach`-Weg) ist gezählt (§7b).
2. **Sound-API außerhalb des Dienstes:** `#pulse`, `#cue` (Pausenmenü), `#music` (Bootstrap) und der Startklang nutzen `sound.play` direkt; sie liegen unter den Zählern des Registers. Das Budget (verwaltet höchstens 33 plus eine Handvoll) bleibt unter den 48 Instanzen; es gibt keinen Beleg für einen Überlauf im Spiel (0 Zeilen `all sounds instances are used` und 0 Zeilen `could not be found` in allen zehn aufgezeichneten Rennläufen von S4-10 bis S4-14).
3. **Ein abgelehntes `play` ist nicht erkennbar** (die ID kommt trotzdem). Das Register verlässt sich auf das Budget; ein „Phantom“ (eine registrierte Voice ohne Instanz) würde als gewöhnliche Voice zählen, bis sie gestoppt oder neu geladen wird, ihr `stop` ohne Antwort würde nach 3 s als `stop_unconfirmed` sichtbar.
4. **Pausierte Voices, die über einen anderen Weg gestoppt werden** (nicht über `M.stop`), gibt es im Spiel nicht (alle Stopps laufen über `voices.stop`); `sound.pause` des Musikbusses in `bootstrap.script` ist davon getrennt.
5. **Rewind-Wiedergabe:** keine Fehlermeldung der Engine, der Audio-Zustand der Wiedergabe selbst ist nicht instrumentiert (`NOT MEASURED`). **Koop** ist in der Engine geprüft (§7b).
6. A-12 (Herkunft von `loop_0.wav`) bleibt beim Inhaber; die Gefahren-Klänge von Iron Chorus sind behoben (§7b Nachtrag), die Hörprobe der Pressen steht aus.

## 9. Rollback

`git revert` des S4-14-Commits stellt die alte Voice-Verwaltung her (Steuerung über Komponenten-Eigenschaften, Stopp ohne Pause-Fortsetzung) und löscht Protokoll, Werkzeug und Tests. **Achtung:** damit kommt das Instanz-Leck beim Freigeben einer pausierten Bank zurück. Kein Spielstand, keine Asset- und keine Konfigurationsdatei ist berührt; `game.project` unverändert.
