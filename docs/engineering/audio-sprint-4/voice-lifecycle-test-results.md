# Sprint 4 (Audio) — S4-14: Voice-Kontrolle und Lebenszyklus, Messprotokoll (`voice-lifecycle-test-results.md`)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. Gehört zu `05-spatial-audio.md` §13. Kennzeichnung: **VERIFIED** = in der echten Engine gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

## 1. Kurzfassung

1. **Gemessen wurde in der echten Defold-1.14.1-Engine** (Linux, Radeon 890M, PipeWire-Null-Senke, Xvfb), nicht an Annahmen: ein Protokoll (`game/main/voice_probe.lua`) ruft die Voice-API auf, zwei Test-Voices stehen hart links und hart rechts, und die **Stereo-Aufnahme** zeigt an den Pegeln beider Kanäle, was ein Aufruf bewirkt hat (`tools/audio_pipeline/voice_protocol.py`).
2. **Die API gibt es, und sie ist pro Voice benutzbar:** `sound.play` (liefert eine `play_id`), `sound.stop`, `sound.set_gain`, `sound.set_pan` mit `{play_id}`, Rückmeldungen `sound_done`/`sound_stopped`. Ein Fallback ist nicht nötig (er bleibt für Testdoubles und ältere Engines im Code).
3. **Drei Fallen, die das Protokoll gezeigt hat und die jetzt abgesichert sind:**
   * `sound.play` gibt **auch dann eine Nummer zurück, wenn die Engine den Klang gar nicht abspielen kann** (alle 48 Instanzen belegt; sie schreibt `ERROR:GAMESYS` ins Log). Eine `play_id` ist ein Anspruch, kein Beweis.
   * **Ein Stopp auf einer pausierten Komponente wartet bis zum Fortsetzen** (die Voice behält ihre Instanz, keine Rückmeldung). Das Freigeben einer pausierten Bank (Rennen neu starten oder verlassen aus dem Pausenmenü) ließ so **7 von 48 Instanzen** hängen. Behoben: erst fortsetzen, dann stoppen.
   * `go.set` auf eine Komponente trifft **alle** Voices darauf (auch eine stumme zweite), und die Komponente behält ihre letzten Werte für die nächste Voice.
4. **Status `PASS`:** alle 20 Messprüfungen der echten Engine, 140 Lua-Prüfungen des Registers, Gegenproben (drei absichtlich eingebaute Fehler fallen durch).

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
| `game/core/audio/engine.lua` | der Neustart einer abgelehnten Gegner-Schleife wird gedrosselt (alle 0,25 s statt jedes Bild) |
| `game/core/audio/session.lua` | `AUDIO_DEBUG`: `stale_callbacks`, `stop_unconfirmed`, `voice_failures`, `voice_audit` |
| `game/main/voice_probe.lua` (neu), `game/main/audio_probe.lua` | das Protokoll in der Engine (nur mit `racing.voice_probe=1`) |
| `tools/audio_pipeline/voice_protocol.py` (neu), `tools/validation/audio_probe.py` | Auswertung von Log und Aufnahme; `RIFF_VOICE_PROBE` |
| `tests/audio_voice_lifecycle.lua`, `tests/test_voice_protocol.py`, Fixture `tests/fixtures/voice_protocol_engine_1_14_1.json` | die Tests |

## 7. Tests (VERIFIED)

| Nachweis | Ergebnis |
|---|---|
| `tests/audio_voice_lifecycle.lua` (echter Dienst, Natives als Stand-in, die so antworten, wie die Engine gemessen wurde; beide Interpreter) | **140 Prüfungen**: Steuerung pro Voice mit ihrer `play_id` (und der Rückfall), Stopp genau einmal und nie ohne ID, die erwartete Antwort / eine zweite / eine unbekannte, ein Stopp der wirft, ein Stopp ohne Antwort nach 3 s, ein `play` ohne Nummer (Fehler / `false` / Text: keine Phantom-Voice, kein Besitzer zurückgelassen), natürliches Ende, **Recycling einer Komponente** mit später Antwort, **Reload** (6 Loops, jede ID genau einmal gestoppt, nichts blind), pausierte Voice zuerst fortsetzen, das Budget (Kategorie-Grenzen 33 < 48 Instanzen; jeder Klang hat ≥ `max_voices` Komponenten), **4000 zufällige Operationen** mit Reload/Pause (Register stets konsistent, jede gestartete Schleife endet genau einmal), **die Gegner-Loops der echten Sitzung über einen Reload** (vier Gegner und zwei Schichten, 300 Bilder ohne Neustart, derselbe Motorzustand bringt nach dem Reload genau sechs Loops zurück, ein neuer ebenfalls, eine abgelehnte Schleife wird ≤ 24-mal je Sekunde versucht) |
| Gegenproben | Stopp ohne `play_id`, Rückmeldung ohne ID-Prüfung, eine Voice ohne Nummer trotzdem registrieren, Fortsetzen vor dem Stopp entfernt: **jeweils fällt der Test durch** |
| `tests/test_voice_protocol.py` | die **gemessenen Zahlen der echten Engine** erfüllen alle 20 Erwartungen; sieben Regressionen (Pro-Voice-Gain wirkt nicht, wirkt auch auf B, Pro-Voice-Pan bewegt nicht, ein Stopp tötet den Nachbarn, Pro-Voice ≠ Komponente, ein Reload lässt Loops hängen, ein Reload verdoppelt) und das Instanz-Leck werden erkannt; die API-Tatsachen stehen im Fixture; Log- und Aufnahme-Leser auf einer synthetischen Datei |
| Engine-Lauf mit dem Protokoll | `VOICE_API_PASS`, 0 Fehler im Lua-Teil, alle 20 Messprüfungen der Aufnahme bestanden |
| Vollständiger Rennlauf (`./tools/defold audio-smoke`, 3 Runden, 264,9 s, echte Wiedergabe) | `AUDIO PLAYBACK PASS`, **0 Fehlerzeilen** (kein `all sounds instances are used`, kein `could not be found`); in allen 52 `AUDIO_DEBUG`-Zeilen `voice_audit=ok`, `stale_callbacks=0`, `stop_unconfirmed=0`, `voice_failures=0`, `listener=camera+kart`, `engine_starts=2`; höchstens 15 Stimmen gleichzeitig (kumulativ 19, wie vorher), Motor-Stimmen 2 bis 6; Spitze −12,21 dBFS, RMS −29,87 dB, 0 Samples am Anschlag. Audio-Schritt im Mittel 0,260 ms **unter fremder Last** (ein `llama-server` mit etwa 500 % CPU, Load 6 bis 7): nicht mit den ruhigen Läufen (0,143 bis 0,213 ms) vergleichbar, `NOT MEASURED` unter ruhiger Maschine; der Mehraufwand der Pro-Voice-Aufrufe allein ist 0,02 ms (§3) |

## 8. Risiken und offene Punkte

1. **Die Entladung der Rennszene** (zurück ins Menü, die Collection wird entladen) wurde **nicht** in der Engine geprüft (`NOT TESTED`): `race_audio.stop()` räumt das Register vor dem Entladen, native Voices enden mit ihrer Komponente. Der Neustart innerhalb einer geladenen Szene (der `attach`-Weg) ist in der Engine gemessen.
2. **Sound-API außerhalb des Dienstes:** `#pulse`, `#cue` (Pausenmenü), `#music` (Bootstrap) und der Startklang nutzen `sound.play` direkt; sie liegen unter den Zählern des Registers. Das Budget (verwaltet höchstens 33 plus eine Handvoll) bleibt unter den 48 Instanzen; es gibt keinen Beleg für einen Überlauf im Spiel (0 Zeilen `all sounds instances are used` und 0 Zeilen `could not be found` in allen zehn aufgezeichneten Rennläufen von S4-10 bis S4-14).
3. **Ein abgelehntes `play` ist nicht erkennbar** (die ID kommt trotzdem). Das Register verlässt sich auf das Budget; ein „Phantom“ (eine registrierte Voice ohne Instanz) würde als gewöhnliche Voice zählen, bis sie gestoppt oder neu geladen wird, ihr `stop` ohne Antwort würde nach 3 s als `stop_unconfirmed` sichtbar.
4. **Pausierte Voices, die über einen anderen Weg gestoppt werden** (nicht über `M.stop`), gibt es im Spiel nicht (alle Stopps laufen über `voices.stop`); `sound.pause` des Musikbusses in `bootstrap.script` ist davon getrennt.
5. **Koop, Rewind-Wiedergabe:** die Gegner-Loops laufen dort durch dieselbe Schnittstelle, im Engine-Lauf `NOT TESTED`.
6. A-12 (Herkunft von `loop_0.wav`) bleibt beim Inhaber.

## 9. Rollback

`git revert` des S4-14-Commits stellt die alte Voice-Verwaltung her (Steuerung über Komponenten-Eigenschaften, Stopp ohne Pause-Fortsetzung) und löscht Protokoll, Werkzeug und Tests. **Achtung:** damit kommt das Instanz-Leck beim Freigeben einer pausierten Bank zurück. Kein Spielstand, keine Asset- und keine Konfigurationsdatei ist berührt; `game.project` unverändert.
