# Sprint 4 (Audio) — S4-10/S4-11/S4-12: Motor-Audio, Fahrdaten-Adapter, Spieler-Motorschleifen und Motor-Kurven (`04-engine-audio.md`)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. Der Adapter ist neu; `game/core/audio/engine.lua` ist **nur in den Eingaben geschützt** (Nachtrag, siehe §8): der Klang selbst ist **unverändert** (bit-gleich). Der Vertrag steht in `audio-state-contract.md`; dieses Dokument beschreibt, wie der Motorklang heute entsteht, was er von den Fahrdaten liest und was der Adapter für die Pakete S4-11 und S4-12 bereitstellt.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

## 1. Kurzbefund

1. **Der Motorklang bildet seine Tonhöhe aus Tempo und Gas, nicht aus einer Drehzahl.** Das Spiel kennt weder RPM noch Getriebe (`audio-state-contract.md` §1). Der Adapter **erfindet keine RPM**; er liefert `speed_norm`, `throttle`, `accel`, `forward_speed`, `grounded` und `boost` als gelesene oder abgeleitete Größen.
2. **Die vorhandenen Leser waren ungeschützt** (jetzt geschützt, §8): `engine.lua` rechnete mit `kart.speed`, `kart.boost_time`, `kart.throttle or 0`; ein fehlendes `speed` oder `boost_time` war ein Lua-Fehler im Audio-Schritt. **Real** fehlen `throttle` und `brake` vor dem ersten Controller-Schritt, **181 Bilder lang** (die 3-s-Startzählung); `throttle` fängt `engine.lua` per `or 0` ab, `brake` liest dort niemand.
3. **Der Adapter ist angebunden und unhörbar:** `audio/session.lua` hält je Menschen-Kart einen Adapter; kein Ton hängt davon ab. Die Anbindung kostet im Engine-Lauf **rund 0,02 ms je Audio-Schritt im Mittel** (§5).
4. **Gameplay-Diff:** dieselbe echte Runde mit und ohne Adapter endet **identisch** (Rennuhr, Rundenzeit, Spitze, Groove, jedes Kart-Feld).

## 2. Wie der Motorklang heute entsteht (VERIFIED, `engine.lua`, `engines.json`, `sounds.json`)

| Teil | Wert |
|---|---|
| Schleifen | `engine_low` und `engine_high` (je 1,72 s, Gain 0,6/0,55, `max_voices` 2, `priority` 100, nicht positional), je Kart-Eigner **eine** Stimme |
| Eingaben | `kart.speed / maximum` (begrenzt auf 1,2; `maximum` = `tuning.maximum_speed × handling.speed_multiplier`), `kart.throttle`, `kart.boost_time`, `kart.grounded` |
| Glättung | Tempo τ = 0,12 s; Gas τ = `throttle_response` 0,08 s (Profil `standard`) |
| Mischung | `blend = clamp((speed − .28) / .65, 0, 1)`; tiefe Schicht `(.24 + .7·gas + exhaust_gain)·√(1 − blend)`, hohe Schicht `(.30 + .20·min(1, speed) + .44·gas)·√blend`; in der Luft beide × 0,8 |
| Tonhöhe | `base_pitch 0,92 + (high_speed_pitch 1,58 − base_pitch)·min(1, speed) + 0,06·gas (+ 0,12·boost_pitch im Boost)`; die hohe Schicht läuft mit 0,96 × Tonhöhe |
| Einführung | im Intro (`session.intro.rev`) hebt der Drehzahlschub Tonhöhe und Pegel an; seit S4-11 wird er beim Ende **weich gelöst** (§9) |
| Gegner | bis zu 4 Gegner in 34 m (42 m zum Halten) mit `engine_opponent` (Gain 0,112); Pegel quadratisch nach Abstand, Tonhöhe `base_pitch + speed/45·0,5` |
| Eine einzige Motorfarbe | ein Profil `standard` für alle Fahrer und Karts |

## 3. Was der Adapter für S4-11 und S4-12 bereitstellt

| Bedarf (Matrix `GM-ENG-*`) | Adapter-Größe | Anmerkung |
|---|---|---|
| Schleifen-Schichten nach Last (S4-11) | `speed_norm`, `throttle`, `grounded`, `boost` | dieselben Werte wie heute, nur geschützt und mit Ersatzwerten |
| Lastwechsel, Gas wegnehmen (S4-12, `GM-ENG-04`) | `accel` (abgeleitet, 80-ms-Glättung), `throttle`, `forward_speed` | **ohne** Beschleunigung nicht erkennbar: das Spiel speichert sie nicht |
| Rückwärts | `reverse`, `forward_speed` | `speed` allein ist immer positiv |
| Boden/Luft | `grounded`, `airtime`, Flanken `liftoff`/`touchdown` + `touchdown_speed` | die Flanken ersetzen das Selbermessen in `feedback.lua` nicht, sie sind eine zweite, geschützte Quelle |
| Drift | `drifting`, `drift_tier`, `slip`, Flanken `drift_start`/`drift_stop` | `slip` ist die Seitengeschwindigkeit (für Reifenklang, S4-17) |
| Neustart, Boxen, Clipwechsel | `edge.discontinuity` | verhindert falsche Beschleunigungsspitzen |
| Pause | `paused` | der Schnappschuss friert ein |

**Entscheidungen, die bei S4-11/S4-12 bleiben:** ob und wie aus diesen Größen eine Drehzahl-ähnliche Kurve gebildet wird (der Adapter liefert sie nicht); die Gewichtung der Schichten; ein Kart-Timbre (`GM-ENG-05`, nur mit belegtem Mehrwert).

## 4. Nachweise (VERIFIED, mit Messbedingungen)

| Nachweis | Ergebnis |
|---|---|
| Adapter-Unit-Tests (`tests/test_audio_drive_state.py`, `tests/audio_drive_state.lua`) | **2090 Prüfungen** im Referenzlauf (Lua 5.4) und **2078** unter **LuaJIT** (Engine-VM, ohne die langsame Runde): Grenzen, fehlende Werte, Read-only, abgeleitete Größen, Flanken, Pause, Start, Wiedergabe, Sprung, schlechte Schritte |
| Echte Runde (Bot, echter Controller, headless, 60 Hz) | 4792 Bilder: **0** Werte außerhalb der Grenzen, **0** Abweichungen zwischen Schnappschuss und Kart, Flanken **gleich** den Übergängen im Kart (Drift, Abheben, Boost), Sprünge = 0 (kein Wiedereinsetzen), fehlend nur `throttle`/`brake` in der Startzählung |
| Gameplay-Diff | dieselbe Runde ohne Adapter: Rennuhr, Rundenzeit, Spitze, Groove und **jedes** Kart-Feld **identisch** |
| Aufgezeichnete Folge | 1597 Zeilen, 20 Hz, eine Runde, unverarbeitet; die Flankenzahlen der Wiedergabe (Drift 10, Abheben 1, Boost 12) entsprechen denen, die die Zeilen der Datei selbst enthalten |
| Beschädigte Aufnahme | 6 % der Felder gelöscht, 2 % NaN/inf: **kein Fehler**, **kein** Wert außerhalb der Grenzen, höchstens 16 Meldungen |
| Quick-Validierung | `./tools/validate --quick` besteht: 689 Python-Tests, Lua-Teil Exit 0 |
| Engine-Lauf (`./tools/defold audio-smoke`, 3 Runden, echte Wiedergabe) | siehe §5 |
| Echte Engine aufgezeichnet (Bullet, 262 s, 5250 Bilder, 20 Hz) | Replay durch den Adapter: 0 fehlend, 0 Sprünge, 0 außerhalb der Grenzen, normales Fahren −49 bis +39 m/s² wie in der Lua-Physik; ein Wandaufprall sättigt `accel` an ±60 (2 Bilder, gezählt); Details im Vertrag §4 |

## 5. Engine-Lauf: Wirkung der Anbindung (gemessen)

`./tools/defold audio-smoke` (Rennen, Iron Chorus, 3 Runden, echte Wiedergabe in eine Null-Senke, Radeon-890M-Rechner, Xvfb), `AUDIO_DEBUG` der Audio-Sitzung (Bildzeit des Audio-Schritts in ms, 52 Messzeilen je Lauf):

| Lauf | Mittel (letzte Zeile) | Mittel, höchster Wert | 95-%-Wert | höchste Einzelzeit | Fehlerzeilen | Aufnahme |
|---|---:|---:|---:|---:|---:|---|
| vorher (Stand nach S4-09) | 0,152 ms | 0,178 ms | 0,50 ms | 7,41 ms | 0 | 264,5 s, RMS −30,15 dB, 0 Samples am Anschlag |
| Zwischenstand des Adapters | 0,159 ms | 0,178 ms | – | – | 0 | – |
| **mit Adapter, endgültiger Code** | **0,170 ms** | 0,190 ms | **0,50 ms** | 7,59 ms | **0** | 264,2 s, RMS −30,14 dB, 0 Samples am Anschlag |

**Lesart:** der Adapter kostet **rund 0,02 ms im Mittel** je Audio-Schritt (0,152 → 0,170 ms); der 95-%-Wert bleibt bei 0,50 ms, es gibt **keine Fehlerzeile**, und der **Pegel der Aufnahme ist gleich** (RMS −30,15 gegen −30,14 dB). Die **Streuung zwischen Läufen ist nicht gemessen** (drei Läufe: 0,152, 0,159, 0,170 ms); die Spitze der Aufnahme schwankt ohnehin um 0,7 dB (−11,7 gegen −12,5 dBFS), weil der automatisch fahrende Bot nicht bitgleich fährt. **Das ist ein Vorher/Nachher an einem Rechner mit je einem Lauf, kein Dauertest** (`NOT MEASURED`: Mittelwert über viele Läufe).

## 6. Risiken und offene Punkte

1. Die Aufnahmen stammen jetzt **auch aus der echten Engine** (Bullet), mit einem AI-Fahrer und **einer** Wandberührung; mehr Wandkontakte, Wasser/Gras und Boxenhalt des Spielers sind `NOT MEASURED`. Die Sättigung bei Aufprall ist gewollt und gezählt.
2. **Koop, Wiedergabe (Riff Rewind) und Gegner** sind nicht im Engine-Lauf getestet (`NOT TESTED`); der Wiedergabe-Pfad ist nur über `ctx.replay` im Test abgedeckt.
3. `engine.lua` ist **geschützt** (§8). Die Schichtgewichte sind unverändert; S4-11 baut auf dem Schnappschuss auf.
4. Keine RPM: wer eine Drehzahl hören will, muss sie in S4-11/S4-12 ableiten und gegen das Ohr prüfen (die Messung kann „klingt wie ein Motor“ nicht beurteilen).

## 7. Befehle und Rollback

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_drive_state
./tools/defold audio-smoke        # Engine-Lauf
```

**Rollback:** `game/core/audio/drive_state.lua`, `tests/audio_drive_state.lua`, `tests/test_audio_drive_state.py`, `tests/fixtures/audio_drive_state_iron_chorus.csv` und diese zwei Dokumente löschen und die Blöcke in `game/core/audio/session.lua` entfernen (`git revert` der S4-10-Commits). Für den Nachtrag allein: `game/core/audio/engine.lua`, `game/core/audio/session.lua` (Aufnahmeschalter, Schnappschuss an `engine.step`), `tools/validation/audio_probe.py`, `tests/audio_engine_inputs.lua`, `tests/test_audio_drive_state.py` und `tests/audio_drive_state.lua` per `git revert` des Nachtrag-Commits zurücknehmen und `tests/fixtures/audio_drive_state_engine_*.csv` löschen. Kein Spielstand, keine Asset- und keine Konfigurationsdatei ist berührt.

## 8. Nachtrag: `engine.lua` geschützt, Aufnahme der echten Engine

**`engine.lua`** (`M.parameters(state, kart, maximum, dt, snap)`, `M.step(state, session, dt, snap)`):

| Fall | Verhalten |
|---|---|
| Schnappschuss gültig (`snap.valid`) | Tempo, Gas, Boost, Boden kommen aus `snap` (geschützt, nie fehlend, abgeschnitten) |
| kein/ungültiger Schnappschuss (Wiedergabe-Szene, Tests) | das Kart wird einzeln gelesen: fehlende oder nicht endliche Zahl = 0, fehlender Boost = keiner, fehlendes `grounded` = am Boden |
| `maximum` kaputt oder ≤ 0 | 25 (wie der Adapter), `dt` kaputt oder negativ = 0 |
| kein Kart, keine Profile/Tuning in der Sitzung | `step` kehrt ohne Fehler zurück, die Schleifen behalten ihre letzten Werte |
| Gegner ohne Lage oder mit NaN | wird übersprungen, die anderen behalten ihre Schleife; ein fehlendes `speed` zählt 0 |

Mit vollständigen, gültigen Daten rechnet `engine.lua` **dieselben Formeln wie vorher** (Test: bit-gleich, `audio-state-contract.md` §8). `session.lua` reicht `state.drive[id].s` an `engine.step` (Koop: je Spieler). Keine Spielregel, kein Ton und kein Asset ändert sich.

**Aufnahme der echten Engine:** `racing.audio_state=1` (nur Entwickler-Build, `build_info.dev_config`; `RIFF_AUDIO_STATE=1` für `audio_probe.py`) schreibt alle 50 ms eine Zeile `AUDIO_STATE …` mit den rohen Controller-Feldern des Spieler-Karts ins Log. Der Schalter liest nur; im Release ist er aus. Ergebnis des Laufs (`./tools/defold audio-smoke`, 262 s Aufnahme): `AUDIO PLAYBACK PASS`, **0 Fehlerzeilen**, Mittel des Audio-Schritts **0,167 ms** (95-%-Wert 0,50 ms, höchste Einzelzeit 6,6 ms), Aufnahme RMS −30,12 dB, Spitze −11,8 dBFS, 0 Samples am Anschlag. Das Mittel liegt im Bereich der drei früheren Läufe (0,152 / 0,159 / 0,170 ms, Schwankung zwischen Läufen nicht gemessen); die Aufnahme-Ausgabe (5250 `print`-Zeilen) ist darin enthalten.

## 9. S4-11: Spieler-Motorschleifen und Schichtgerüst

Stand 2026-11-23. Umfang: der vorhandene Spieler-Motor bleibt, bekommt ein **Schichtgerüst**, **Start-einmal-Schleifen**, **Lebenszyklus-Zähler** und weiche Übergänge an den drei Stellen, die vorher in einem Bild sprangen. **Kein neuer Klang, kein neues Asset, keine Änderung an `game.project`, Gameplay, Fahrphysik, Pit oder Rewind.** **Hörurteil des Inhabers (2026-11-23): angehört, „passt“** (Hörproben in §9.6). Status damit `PASS`; offen bleibt nur, was §9.7 benennt.

### 9.1 Ausgangslage (VERIFIED, mit Messbedingungen)

| Befund | Messung |
|---|---|
| Schleifen: `engine_low.ogg`, `engine_high.ogg` (je 1,72 s, mono, 44,1 kHz; das Spiel nutzt die `.ogg`) | die Naht (letzter gegen erster Abtastwert) der **dekodierten** Dateien: tief 0,0042, hoch 0,0005 gegen einen mittleren Abtastschritt von 0,0010 und 0,0020; die `.wav`-Quellen 0,0021/0,0022. **Keine hörbare Naht** zu erwarten (≈ −48 dBFS), Hörprobe steht aus |
| `engine.lua` rief `start_loop` **in jedem Bild** für beide Schichten auf | harmlos für die Stimmen (der Besitzer-Schlüssel liefert die laufende Stimme zurück, kein Doppelloop), aber jeder Aufruf kopierte den Registereintrag: **1024 Byte Müll je Schritt** (LuaJIT, Stubs für die nativen Aufrufe) |
| Drei sofortige Sprünge im Klang (ein Bild) | Luft-Faktor ×0,8: bis **0,19** Pegelsprung je Schicht; Boost: Tonhöhe **+0,12** (gemessen bis 0,128); Ende des Intro-Revs: Tonhöhe **1,34 → 0,92**, tiefe Schicht 0,56 → 0,28, hohe 0,25 → 0 (**0,42 / 0,28 / 0,25**) |
| Priorität | beide Schichten haben Priorität **100**, so hoch wie der höchste andere Eintrag (Musik 100); ein Neuling verdrängt nur eine **strikt niedrigere**: **kein Klang kann den Motor verdrängen** (Test) |
| Pegel- und Tonhöhenverlauf (Profil `standard`) | Tonhöhe 0,92 bis 1,58 (+0,06 Gas, +0,12 Boost, hohe Schicht ×0,96); Mischung `sqrt(1−blend)` / `sqrt(blend)` mit `blend = clamp((Tempo−0,28)/0,65)`: **gleichbleibende Leistung**, kein Loch |

### 9.2 Schichtentwurf (aus den vorhandenen Assets)

| Stufe | Quelle | Wirkung |
|---|---|---|
| **Leerlauf / tief** | `engine_low` | der ganze Klang im Stand (Pegel 0,28 ohne Gas, bis 0,98 mit Gas), blendet mit steigendem Tempo aus |
| **Mitte** | **kein Asset**: die Überlappung beider Schichten (Tempo 0,28 bis 0,93 des Höchsttempos) | Gleichleistungs-Überblendung (Quadratwurzel) |
| **hoch** | `engine_high` | trägt ab ca. 0,6 des Tempos und die Spitze; Tonhöhe mit der Drehzahl-ähnlichen Kurve des Profils |

**Mehr als zwei Schichten sind mit den vorhandenen Assets nicht nötig.** Eine eigene Leerlauf-Schicht oder ein Gas-weg-Klang (`GM-ENG-04`) gehört nach S4-12 und nur, wenn das Hörurteil sie braucht. `M.LAYERS` in `engine.lua` ist die **Schichtliste** (Kennung, Klang, Handle-Name, Tonhöhenfaktor): eine weitere Schicht ist ein Eintrag plus ein Pegel in `M.parameters`.
Pegelabdeckung: auf dem ganzen Raster Tempo (0 bis 1,2) × Gas (0 bis 1) fällt die **Summenleistung der beiden Schichten nirgends unter die des Leerlaufs** (0,0784, also 0 dB; Test).

### 9.3 Lebenszyklus (geändert in `engine.lua`, Zähler in `voices.lua`/`service.lua`)

| Ereignis | Verhalten |
|---|---|
| Start | je Schicht **einmal** `start_loop`, dann nur noch Pegel und Tonhöhe (`set_loop_gain`/`set_loop_pitch`) |
| Stimme verschwindet (`stop_loop`, Bank freigegeben) | beim nächsten Bild **einmal** neu gestartet, gezählt als `lost` und `starts` |
| Start verweigert (Grenzen) | Wiederholung **alle 0,25 s**, nicht je Bild; gezählt als `failed` (Test: 4 Versuche in einer Sekunde statt 60) |
| Pause | `audio.pause_bank("race", true)` hält die Stimmen an, Fortsetzung mit denselben Stimmen; wird trotz Pause weitergerechnet, startet nichts |
| Neustart | `audio.attach("race")` beendet alle Rennschleifen; der neue Motor startet **genau ein neues Paar**; jede gestartete Schleife endet genau einmal |
| Koop | je Mensch ein Paar, vier Schleifen, auf verschiedenen Komponenten |
| Riff-Rewind-Wiedergabe | `rewind/audio.lua` nutzt dieselbe `engine.step`-Schnittstelle (`low_handle`/`high_handle` unverändert); **nicht** im Engine-Lauf geprüft (`NOT TESTED`) |

**Zähler:** `voices.loop_started`/`loop_ended` (alle Schleifen), `audio.debug()` liefert sie mit; der Motorzustand führt `starts`, `lost`, `failed`; `AUDIO_DEBUG` (`racing.audio_debug=1`) hängt `engine_starts engine_lost engine_failed loop_started loop_ended` an die Zeile (die Auswertung in `tools/audio_pipeline/baseline.py` liest weiter; Test unverändert).

### 9.4 Weiche Übergänge (die einzige Klangänderung)

Die **Endwerte sind unverändert**, nur die Zeit dorthin: Luft-Faktor mit der Zeitkonstante 0,06 s, Boost-Tonhöhe 0,05 s, Intro-Rev-Lösung 0,2 s (das Anheben folgt der eigenen Kurve des Intros). Das erste Bild springt auf den echten Zustand (kein erfundener Anlauf).

| Größe (60-Hz-Schritt, echte Engine-Runde + 1,5 s Gitter-Rev) | vorher (`677b8df`) | nachher |
|---|---:|---:|
| größter Schritt tiefe Schicht | 0,280 | 0,108 |
| größter Schritt hohe Schicht | 0,250 | 0,093 |
| größter Tonhöhenschritt | **0,420** | **0,037** |
| Bilder mit Tonhöhenschritt über 0,04 | 27 | **0** |
| Bilder mit Pegelschritt über 0,06 | 102 | 99 |

Die **99** verbleibenden Pegelschritte sind zu **92** Gaswechsel (die **80-ms-Gasreaktion** des Profils, gewollt) und zu 7 die Knickstellen der Überblendung. **Median 0,0006, 95-%-Wert 0,046, 99-%-Wert 0,065, Maximum 0,108.** Ich habe die Gasreaktion bewusst **nicht** begrenzt, weil das das Fahrgefühl ändert.
**Klicks:** `NOT MEASURED` im Spiel. Belegt ist nur, dass `use_linear_gain = 1` gilt (Pegel linear) und dass der Defold-Mixer 1.14.1 die Instanz-Gains über Skalierungswerte mit `Set(wert, reset)` anwendet (`engine/sound/src/sound.cpp`, `reset` nur beim ersten Mischen; Aufrufmuster gelesen, die Klasse selbst **nicht**), was auf eine Rampe zwischen Puffern hindeutet. Ob ein Schritt von 0,1 hörbar ist, entscheidet das Ohr.

### 9.5 Nachweise (VERIFIED)

| Nachweis | Ergebnis |
|---|---|
| `tests/audio_engine_lifecycle.lua` (echter Audio-Dienst, zählende native Aufrufe; beide Läufe: Referenz Lua 5.4 und LuaJIT ohne Sitzung) | **36 Prüfungen**: Leerlauf, Beschleunigung, Bremsen, Boost, Luft, Pause, Fortsetzen, verschwundene Stimme, verweigerter Start, 40 Runden Flut von Fremdklängen, Neustart, Koop, Intro-Rev, keine Lücke; **2 native Starts** in 2100 Bildern, `start_loop` 2-mal |
| Gegenprobe (Mutation) | „Start in jedem Bild“ fällt durch (`starts` ≠ 2), „Luft-Faktor springt“ fällt durch (Schritt 0,176 > 0,06) |
| Kosten je `engine.step` (LuaJIT `-joff`, Stubs, kein Gegner, je zwei Läufe) | vorher **4,60 / 4,64 µs** und 1024 B; nachher **3,42 / 3,37 µs** und **0 B** (Lua 5.4: 8,5 → 6,1 µs); ohne die Kosten der nativen Aufrufe |
| `tests/test_engine_reference.py` | deterministisch (zweimal derselbe Hash), Spitze unter −3 dBFS, Tonhöhe 0,92 bis 1,8, Rev-Lösung ohne Sprung; die Kontrollvariante mit hartem Abfall fällt durch (0,42) |
| `./tools/defold audio-smoke` (3 Runden, 264,5 s, echte Wiedergabe, Radeon 890M) | `AUDIO PLAYBACK PASS`, **0 Fehlerzeilen**; in **allen 52** `AUDIO_DEBUG`-Zeilen `engine_starts=2`, `engine_lost=0`, `engine_failed=0` (ein Paar, nie neu gestartet); Audio-Schritt im Mittel **0,143 ms** (höchster Mittelwert 0,170 ms, 95-%-Wert 0,50 ms, höchste Einzelzeit 5,6 ms); Aufnahme RMS −30,13 dB, Spitze −12,9 dBFS, 0 Samples am Anschlag. Zum Vergleich S4-10: 0,152–0,170 ms; die Streuung zwischen Läufen ist nicht gemessen |
| Gameplay-Diff | die Änderung liest nur und schreibt nur in den Audio-Zustand; der Adapter-Test (gleiche echte Runde mit/ohne Adapter, identisch) gilt unverändert |

### 9.6 Hörproben für das Klangurteil (nicht eingecheckt, `build/` ist nicht im Repository)

Der Engine-Lauf liegt in `build/audio-evidence-s411-smoke/race-music0.wav` (alle Klänge, Musik aus). Für den **Motor allein** (vorher/nachher an derselben echten Engine-Aufnahme) gibt es ein Offline-Modell:

```bash
git show 677b8df:game/core/audio/engine.lua > /tmp/engine_before.lua
.cache/ui-qa/bin/python tools/audio_pipeline/engine_reference.py build/audio-evidence-s411 --engine /tmp/engine_before.lua --name before
.cache/ui-qa/bin/python tools/audio_pipeline/engine_reference.py build/audio-evidence-s411 --name after
```

Es spielt die beiden Schleifen mit **Pegel und Tonhöhe, die der echte `engine.lua` für die aufgezeichnete Runde (91,5 s mit 1,5 s Gitter-Rev, Höchsttempo 25 m/s angenommen) befiehlt** (Spitze −17,3 dBFS, RMS −29,6 dB). **Es ist keine Aufnahme des Spiels:** Defold-Mischer, Gruppenpegel und andere Klänge fehlen, die Pegel sind zwischen den 60-Hz-Bildern linear angenommen.

### 9.7 Risiken und offene Punkte

1. **Klangurteil:** vom Inhaber gehört und für gut befunden (2026-11-23; welche Dateien genau, ist hier nicht festgehalten). Die weichen Übergänge ändern den Klang an drei Stellen hörbar (Boost-Anstieg etwa 0,15 s statt in einem Bild, Intro-Ende fällt über rund eine Sekunde ab); wer den harten Kick will, stellt die Zeitkonstanten in `M.parameters` zurück.
2. **Klicks im Spiel:** `NOT MEASURED` (§9.4). Die Gasreaktion von 80 ms erzeugt Pegelschritte bis 0,108 je Bild; falls sie hörbar sind, ist die Abhilfe eine Begrenzung der Steigung (ändert das Fahrgefühl, deshalb nicht ungefragt).
3. **Koop, Wiedergabe (Riff Rewind) und Gegner** im Engine-Lauf: `NOT TESTED`; Koop und der Lebenszyklus sind im Lua-Test mit dem echten Dienst abgedeckt.
4. **Eine Motorfarbe** für alle Fahrer und Karts (`GM-ENG-05`) und der Gas-weg-Klang (`GM-ENG-04`) bleiben S4-12.
5. **A-12** (Herkunft von `loop_0.wav`, Restrisiko) bleibt offen und gehört dem Inhaber.

### 9.8 Befehle und Rollback

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_drive_state tests.test_engine_reference
./tools/defold audio-smoke
```

**Rollback:** `git revert` der S4-11-Commits stellt `engine.lua`, `voices.lua`, `service.lua`, `session.lua` (die `AUDIO_DEBUG`-Felder) wieder her und entfernt `tests/audio_engine_lifecycle.lua`, `tests/test_engine_reference.py` und `tools/audio_pipeline/engine_reference.py`. Kein Spielstand, keine Asset- und keine Konfigurationsdatei ist berührt.

## 10. S4-12: Motor-Kurven, Lastwechsel, Kart-Timbre

Stand 2026-11-23. Die Messungen, Entscheidungen und verworfenen Optionen stehen in **`engine-tuning-notes.md`**; hier die Kurzfassung. **Kein neues Asset, keine Änderung an `game.project`, Gameplay, Fahrphysik, Pit oder Rewind.** Das Hörurteil (Kurz-, Langfahrt und Kart-Timbre): **Hörproben vom Inhaber am 2026-11-24 freigegeben („hör proben sind erstmal freigegeben“, vorläufig: „erstmal“; keine Fassung bevorzugt genannt)** → Status `PASS` (vorläufig; war `PARTIAL` bis 2026-11-24).

### 10.1 Befund (echte Engine-Runde, 262 s, AI-Fahrer)

88 % der Rennzeit liegt der Kart über dem 0,8-fachen Höchsttempo, 41 % darüber; ab 1,0 änderte sich am Klang **nichts** mehr (`math.min(1, speed)`). 65 Gas-Aus-Phasen je Minute (Median 0,2 s) ließen den Pegel mit der symmetrischen 80-ms-Reaktion **8,2-mal je Minute um mehr als 3 dB einbrechen** (Flatter-Ereignis). Keine Beule im Pegel, kein Phasing der beiden Schichten (Korrelation 0,03), kein Aliasing (Energie über 12 kHz −55 dB und tiefer), kein Schwellenflattern bei ±6 % Tempo-Rauschen (0,89 → 0,95 dB Schwankung).

### 10.2 Änderungen

| Datei | Änderung |
|---|---|
| `game/content/audio/engines.json` → `engines.lua` | `throttle_release` 0,30 (neu), `overspeed_pitch` 0,08 (neu), `boost_pitch` 1,0 → 0,67; Profile `light` und `heavy` (§10.5) |
| `game/content/racers.json` → `racers.lua` | `audio_profile` der zwölf Karts nach dem Hinterrad-Radius (S4-E3) |
| `game/core/audio/engine.lua` | Gas wird schnell genommen, langsam losgelassen; die Tonhöhe folgt dem Tempo über dem Höchsttempo bis `M.HEADROOM` (1,2); `M.HEADROOM` statt der Zahl 1,2 |
| `tools/audio_pipeline/content.py` | prüft die neuen Profilfelder, `throttle_release` darf nicht unter `throttle_response` liegen |
| `game/core/audio/session.lua` | `AUDIO_DEBUG` zusätzlich `engine_voices` (Motor-Stimmen: Spieler + Gegner) |
| `tools/audio_pipeline/engine_tuning.py`, `engine_reference.py` | Messwerkzeug (Pegelraster, echte Runde, Schleifen-Assets, `--profile`); das Rendern läuft in Blöcken (vorher mehrere GB Zwischenspeicher, 77 s statt 1,3 s für das Raster) |
| `tests/audio_engine_curves.lua`, `tests/test_engine_tuning.py`, `tests/test_audio_pipeline.py` | Prüfungen der Kurven und der Messzahlen |

### 10.3 Vorher / Nachher (VERIFIED, Offline-Modell; kein Spiel-Mitschnitt)

| Größe | S4-11 | S4-12 |
|---|---:|---:|
| Flatter-Ereignisse je Minute (262-s-Runde) | 8,23 | **2,74** |
| Flatter-Ereignisse (90-s-Fixture) | 17 | **2** |
| Pegelschritt je 50 ms, 95-%-Wert | 1,86 dB | **1,59 dB** |
| Pegel bei Gas 1 über dem Höchsttempo (1,0 → 1,2) | −36,8 → −36,8 dBA (flach) | −36,7 → **−36,4** dBA |
| Tonhöhe bei Gas 1 (1,0 → 1,2) | 1,64 → 1,64 | 1,64 → **1,72** |
| höchste Tonhöhe der Runde | 1,701 | 1,759 |
| mittlerer A-Pegel der Runde | −42,11 dBA | −41,51 dBA (+0,6 dB) |

### 10.4 Peak- und Voice-Messung im Spiel (`./tools/defold audio-smoke`, 3 Runden, ca. 265 s, echte Wiedergabe, Radeon 890M)

Zwei Läufe: **Lauf A** mit den Kurven (vor den Kart-Profilen), **Lauf B** mit den Kart-Profilen (Endstand).

| Größe | S4-11 | S4-12 Lauf A | S4-12 Lauf B (Endstand) |
|---|---:|---:|---:|
| Ergebnis | `AUDIO PLAYBACK PASS` | `PASS` | **`PASS`**, **0 Fehlerzeilen** |
| Spitze der Aufnahme | −12,89 dBFS | −12,57 dBFS | **−12,82 dBFS** |
| RMS der Aufnahme | −30,13 dB | −29,80 dB | −29,85 dB |
| Samples am Anschlag | 0 | 0 | **0** |
| `engine_starts` / `engine_lost` / `engine_failed` | 2 / 0 / 0 (52 Zeilen) | 2 / 0 / 0 (52 Zeilen) | **2 / 0 / 0 (52 Zeilen)** |
| Motor-Stimmen (`engine_voices`) | nicht erfasst | 2 bis 6 | **2 bis 6** (Spieler 2 + bis zu 4 Gegner, nie mehr) |
| Stimmen / Schleifen gleichzeitig (Höchstwert) | 15 / 14 | 15 / 14 | **15 / 14**, kumulativer Höchstwert 19 (gleich) |
| Audio-Schritt, Mittel | 0,143 ms | 0,165 ms | 0,213 ms (**unter Fremdlast, siehe unten**) |
| Audio-Schritt, 95-%-Wert / höchste Einzelzeit | 0,50 / 5,6 ms | 0,50 / 7,6 ms | 1,00 / 18,4 ms (unter Fremdlast) |

**Lauf B lief unter Fremdlast:** während des Laufs belegte ein fremder `llama-server` rund vier Kerne (Load Average 16, vorher 6 bis 7), und der Audio-Schritt der Spielschleife steigt mit der Maschinenlast. Die Kart-Profile ändern **keinen Rechenweg** (nur Zahlen in `engines.json`), also ist die Zeit von Lauf B **nicht** mit den ruhigen Läufen vergleichbar; eine ruhige Wiederholung ist `NOT MEASURED`. Streuung zwischen ruhigen Läufen (S4-10 bis Lauf A): 0,143 bis 0,170 ms im Mittel. Spitze und RMS der Aufnahme schwanken zwischen Läufen um etwa 0,7 dB (der AI-Fahrer fährt nicht bitgleich): **kein Beleg für einen lauteren oder leiseren Motor**. Stimmen und Zähler sind lastunabhängig und gleich.

### 10.5 Kart-Timbre

**Umgesetzt, klein und ohne neue Assets**, nachdem der Inhaber die Entscheidung an Claude übergeben hat („wenn du da was selbständig entscheiden kannst dann mach das“, 2026-11-23). Die Daten verlangen keinen Unterschied (alle zwölf Karts haben identische Fahrwerte), der Nutzen ist ein anderer: die Gegner-Motoren lesen die Tonhöhe aus dem Profil des Karts, mit einem Profil klangen alle Rivalen bei gleichem Tempo gleich. Drei Profile (`light` ×1,035, `standard`, `heavy` ×0,965 auf `base_pitch` und `high_speed_pitch`), zugewiesen nach dem Hinterrad-Radius des Karts (3 / 5 / 4 Karts); **keine zwölf Motor-Sets**, kein Asset, keine zusätzliche Stimme. **Gleicher Mix:** A-bewerteter Pegel gegen `standard` höchstens 0,41 dB Unterschied, unbewerteter RMS der Hörproben gleich (−29,61 dBFS). Begründung, Tabelle der Karts, Messung und Rücknahme: `engine-tuning-notes.md` §10. Die Änderung berührt außerhalb der Audio-Pfade `racers.json` (nur `audio_profile`) und das erzeugte `racers.lua`: benannte Freeze-Ausnahme **S4-E3** (`00-scope-and-safety.md`).

### 10.6 Risiken und offene Punkte

1. **Hörurteil:** Hörproben vom Inhaber am 2026-11-24 freigegeben („hör proben sind erstmal freigegeben“, vorläufig: „erstmal“; keine Fassung bevorzugt genannt) (Kurz- und Langfahrt, Kart-Timbre; Dateien in `build/audio-evidence-s412/`, `engine-tuning-notes.md` §8). Gehört habe ich sie nicht; die Freigabe ist die des Inhabers.
2. **Menschenfahrt** (langsame Kurven, Stillstand, Randstein-Flattern) ist `NOT MEASURED`: die Daten sind vom AI-Bot.
3. Das Offline-Modell lässt Defold-Mischer und Gruppenpegel weg; Spiel-Mitschnitt: `build/audio-evidence-s412-smoke/race-music0.wav`.
4. **Koop, Rewind-Wiedergabe, Gegner-Motor**: unverändert, im Engine-Lauf wie bisher `NOT TESTED` (Rewind und Koop sind nur in den Lua-Tests abgedeckt).
5. A-12 (Herkunft von `loop_0.wav`) bleibt beim Inhaber.

### 10.7 Befehle und Rollback

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_drive_state tests.test_engine_tuning tests.test_engine_reference tests.test_audio_pipeline
./tools/defold audio-smoke
```

**Rollback:** `git revert` der S4-12-Commits (stellt die drei Profilwerte, die Zeilen in `engine.lua` und `session.lua` und die `audio_profile`-Felder der Karts zurück und löscht Werkzeug, Tests und `engine-tuning-notes.md`). Das Kart-Timbre allein: in `racers.json` alle `audio_profile` auf `standard`, `presentation_assets.build()`. Der Handgriff ohne Revert: in `engines.json` `throttle_release` auf 0,08, `overspeed_pitch` auf 0 und `boost_pitch` auf 1, dann `./tools/audio generate`. Kein Spielstand, keine Asset- und keine Konfigurationsdatei ist berührt.

## 11. S4-13: Gegner-Motoren im Raum

Die Gegner-Motoren (`engine_opponent`) werden seit S4-13 über das Hörer-Modell platziert (`game/core/audio/listener.lua`: Position = Kart, Ausrichtung = echte Kamera): richtige Seite (die alte Formel war gespiegelt), ein kleiner „hinten“-Hinweis (−1,9 dB) und ein begrenzter Doppler-Hauch (±2,5 %); das Pan folgt mit 0,05 s Glättung. Der **Motor des Spielers** ist unverändert nicht positional. Alles Weitere in **`05-spatial-audio.md`**.

