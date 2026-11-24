# Sprint 4 (Audio) — S4-13: Kamerabezogenes Stereo-Raumklangmodell (`05-spatial-audio.md`)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

## 1. Kurzfassung

1. **Befund:** Alle Positionsklänge (Gegner-Motoren, Ambience-Quellen, Wetter-Splash, Reifen der Gegner) berechneten ihr Pan aus dem Kurs des **Karts**, nicht der Kamera, und mit der **falschen Seite**: `dx·cos(yaw) − dz·sin(yaw)` ist die lokale +x-Achse des Karts, und die ist bei Blick nach +z **links** auf dem Bildschirm. Auf der echten Engine-Aufnahme (60 s, 235 Proben mit klarer Seite) war das Pan **auf allen 235 Proben gespiegelt**: was links im Bild fuhr, kam aus dem rechten Lautsprecher.
2. **Neu:** ein kleines Hörer-Modell (`game/core/audio/listener.lua`): **Position = das Kart** (in der Intro-Kamerafahrt die Kamera), **Ausrichtung = die echte Kamera** (ihre Quaternion), ein Pan aus dem seitlichen Versatz, die bisherige Entfernungskurve, ein kleiner „hinten“-Hinweis und ein begrenzter Doppler-Hauch für die Gegner.
3. **Das ist kein HRTF und keine 3D-Audio-Engine.** Stereo kann vorn und hinten nicht unterscheiden; das Modell behauptet es nicht (§6).
4. **Status `PASS`:** Mathematik, Replay auf echten Daten, Skript-Szenen und Engine-Lauf bestehen, und der Inhaber hat die Hörproben (§9) am 2026-11-23 **freigegeben** („ist freigegeben die hörprobe“; welche Dateien genau, ist hier nicht festgehalten).

## 2. Ausgangslage (VERIFIED)

| Stelle | vorher |
|---|---|
| `engine.lua`, Gegner-Motoren (`engine_opponent`) | Pan `(dx·cos yaw − dz·sin yaw)/max(8, d)` mit `yaw` des **Karts**; Gain `(1 − d/42)²` |
| `ambience.lua` (feste Quellen, Gefahren-Einmalklänge) | dieselbe Formel (`ambience.spatial`) |
| `weather.lua` (Splash) | dieselbe Formel (`weather.spatial`) |
| `tyres.lua` (Reifen der Gegner: Quietschen, Chirp) | dieselbe Formel, zweimal ausgeschrieben |
| Kamera | **wird nirgends im Audio gelesen**; `game/core/camera/chase.lua` und `game/main/cameras.lua` setzen das Spielobjekt `/camera` |

**Die echte Kamera** (Engine-Aufnahme `AUDIO_LISTENER`, 5250 Bilder, 262 s, Iron Chorus, Bullet): sie sitzt **7,1 bis 17,5 m hinter dem Kart (Median 11,8 m)** und 5,1 bis 18,2 m hoch. Ihr Kurs weicht vom Kart-Kurs im Mittel um **5,7°** ab, im 95-%-Wert um **16,9°**, höchstens **27,7°** (Driften, das Nachziehen der Kamera). Die Quaternion ist normiert (Norm 1,00000).

**Die Seite:** Defold ist rechtshändig, y oben; die Kamera blickt entlang ihrer lokalen −z-Achse, **die lokale +x-Achse ist rechts im Bild**. Aufgezeichnet: die Rechtsachse der Kamera gegen die alte Pan-Achse des Karts hat im Mittel den Kosinus **−0,99** (also entgegengesetzt), gegen die neue Achse `(−cos yaw, sin yaw)` **+0,99**. Defold 1.14.1: `pan` −1 = links, +1 = rechts (`−45° … +45°`), Gesetz konstanter Leistung, Pan `p` → `θ = (p+1)/2 · 90°`, links `cos θ`, rechts `sin θ` (`engine/sound/src/sound.cpp`, Referenz `sound`).

## 3. Koordinatensystem und Hörer

* **Boden:** die Ebene x/z, y ist oben, rechtshändig. Die Fahrtrichtung des Karts ist `f = (sin yaw, cos yaw)`; **rechts im Bild** ist `r = f × oben = (−cos yaw, sin yaw)`, also **−x**, wenn das Kart nach +z blickt.
* **Hörer** (`listener.lua`): Position `(x, z)` und die waagerechte Rechtsachse `(rx, rz)`, daraus Vorwärts `(fx, fz) = (rz, −rx)`.
  * **Ausrichtung** aus der Kamera: die Rechtsachse wird **direkt aus der Quaternion gelesen** (lokal +x gedreht), es wird keine Händigkeit angenommen. Ist die Achse fast senkrecht (Kamera um 90° gerollt) oder die Quaternion kaputt/NaN, fällt der Hörer auf den Kurs des Karts zurück.
  * **Position:** im **Rennen das Kart** (die Mischung ist seit jeher vom Kart aus abgestimmt; die Kamera sitzt im Mittel 12 m dahinter, ein Hören von dort würde alle Gegner neben dem Kart um etwa 4 bis 6 dB leiser machen), in der **Intro-Kamerafahrt die Kamera** (derselbe Zustand wie in `game/main/cameras.lua`: `intro` vorhanden, nicht freigegeben, `shell_reveal`).
  * Die Geschwindigkeit für den Doppler-Hauch ist die des Karts (die Kamera folgt ihm).
* **Wer hält den Hörer:** die Audio-Sitzung aktualisiert `listener.main` **einmal je Bild** vor allen Positionsklängen; `listener.of(kart)` gibt ihn für das Menschen-Kart 1 zurück, für jedes andere Kart (Koop, Spieler 2) einen aus dessen Kurs gebildeten. Eine Szene, die `engine.step` selbst aufruft (die Riff-Rewind-Wiedergabe), bekommt einen eigenen Hörer, der **dasselbe `/camera`-Objekt** liest.
* Lesen der Kamera kostet zwei Engine-Aufrufe je Bild (`go.get_world_position/rotation`), in `pcall`; fehlt das Objekt, gilt der Kart-Kurs.

## 4. Das Modell

| Größe | Gesetz |
|---|---|
| Pan | `clamp(seitlich / max(8 m, Abstand), −1, 1)`; seitlich = Versatz entlang der Rechtsachse des Hörers. **Null Abstand → Pan 0** (kein Sprung, die Spreizung wächst erst ab 8 m) |
| Entfernungsgain | `(1 − min(1, d/Radius))²` (das Gesetz des Spiels seit jeher; Gegner-Motoren Radius 42 m) |
| „hinten“-Hinweis (nur Gegner-Motoren) | ein Ton genau hinter dem Hörer verliert `BEHIND` = 20 % (**−1,9 dB**), linear mit dem Anteil „hinten“; **vorn und seitlich unverändert**. Kein Ersatz für ein Raumbild: ein Hinweis auf die Hemisphäre |
| Doppler-Hauch (nur Gegner-Motoren) | Tonhöhe `1 − 0,001 · v_entfernend`, begrenzt auf **±2,5 %**, geglättet mit 0,12 s; verblasst unter 8 m. Echter Doppler bei 20 m/s wären etwa 6 %: **das ist ein Hinweis, kein Effekt** |
| Glättung des Pans (Gegner-Motoren) | 0,05 s: ein Kamerasprung bewegt den Gegner im ersten Bild höchstens 28 % der Strecke |
| Mono-Downmix | das Pan skaliert nur Kanäle: Summe `links + rechts` zwischen **1 und √2** des Mittenpegels, also nie leiser als die Quelle |

Die älteren Welt-Klänge (**Ambience-Quellen, Wetter-Splash, Gegner-Reifen**) behalten ihre Lautstärke (Abstand **vom Kart**, `listener.ambient`) und bekommen nur die **Richtung** aus dem Hörer; so ändert sich an ihrer Mischung nichts außer der Seite.

## 5. Randfälle (alle getestet, §7)

Kamerawechsel und -drehung, Gegner **vor / hinten / links / rechts**, ein Überholmanöver mit Seitenwechsel, **Null Abstand**, ein Gegner **durch den Hörer** (24 m/s, 2 m daneben), NaN/inf in Position, Radius und Pose, eine kaputte oder fehlende Kamera, ein 90°-gerollter Kamerakörper, Mono-Downmix.

## 6. Was nicht behauptet wird

* **Kein HRTF**, keine Laufzeit- oder Pegeldifferenzen zwischen den Ohren, keine Kopfabschattung, keine Verdeckung durch Wände, keine Räume.
* **Keine 3D-Audio-Engine:** Defold bekommt ein Pan und einen Gain je Stimme, nichts weiter.
* **Vorn und hinten sind im Stereobild nicht zu unterscheiden:** ein Gegner genau vor und genau hinter dem Hörer steht in der Mitte; nur der kleine Pegelhinweis (−1,9 dB) trennt sie.
* Der **Doppler** ist ein Hauch, kein physikalisches Modell.

## 7. Nachweise (VERIFIED)

| Nachweis | Ergebnis |
|---|---|
| `tests/audio_listener.lua` (mathematisch) | **4296 Prüfungen unter Lua 5.4, 4297 unter LuaJIT** (dort zusätzlich der Userdata-Fall der Engine): Quaternion-Drehung; **4000 zufällige Kameras und Quellen** (über 3500 mit mehr als 0,5 m Versatz) (Pan auf der Seite, auf der die Quelle im Bild erscheint, gegen eine unabhängige `look_at`-Konstruktion); links/rechts/vorn/hinten; 180°-Drehung tauscht die Seiten; Spiegelung negiert das Pan; Null Abstand; Pass-by (größter Pan-Sprung je 0,5 m: unter 0,26); ein Gegner schneidet von rechts nach links: **ein** Seitenwechsel; NaN/inf; der Entfernungskurve; Doppler begrenzt und stetig; die Pan-Kurve des Tonsystems (konstante Leistung, Mono-Summe 1 bis √2) |
| `tests/audio_listener_replay.lua` auf der **echten Aufnahme** (`tests/fixtures/audio_listener_engine_iron_chorus.csv`: 60 s, 1201 Kamera-Bilder, 536 Gegner-Proben, Defold 1.14.1, Bullet) | **3611 Prüfungen**: die Rechtsachse der Quaternion stimmt mit `Vorwärts × oben` überein (jedes der 1201 Bilder); das Pan liegt auf der Bildschirmseite des Gegners (**321 von 321 Proben** mit mehr als 2 m Versatz); das **alte Gesetz war auf allen 235 Proben mit klarer Seite gespiegelt**; kein Pan außerhalb [−1, 1]; größter Roh-Sprung **0,083 je 50 ms**; Kamerakurs bis 24,6° neben dem Kart-Kurs, ein reines Kart-Pan läge bis zu **0,27** daneben |
| `tests/audio_spatial_engine.lua` (echte Sitzung, Skript-Szenen, Dienst als Stand-in) | **21 Prüfungen**: links/rechts/vorn/hinten; **Kamera 30° gedreht**: der Gegner „geradeaus“ erscheint rechts (Pan 0,5, Kart-Pan wäre 0); **Überholmanöver** mit einem Seitenwechsel und höchstens 0,05 Pan-Bewegung je Bild; **Kamerasprung** um 90° (erste Bewegung höchstens 30 % der Strecke, nach 1 s angekommen); **volle Kameradrehung** in 4 s (höchstens 0,1 je Bild); **Null Abstand**; **Durchfahrt**; Pegel in Front gleich dem alten Gesetz; Doppler ±2,6 %; **Wiedergabe-Szene ohne geteilten Hörer** und **ohne Kamera-Objekt** |
| Gegenproben | die Kamera-Achse gespiegelt: alle drei Dateien fallen durch; die Pan-Glättung entfernt: der Kamerasprung-Test fällt durch; die alte Typprüfung (`type == "table"`) wieder eingebaut: der LuaJIT-Lauf fällt durch |
| `tests/test_spatial_audio.py` | die drei Lua-Dateien unter Lua 5.4 **und LuaJIT** (Engine-VM); **alle 87** ausgelieferten Effekt-Assets sind **mono** (ein Pan kann in der Mono-Summe nichts auslöschen); die 26 Musikdateien verlieren im Mono-Downmix **höchstens 1,8 dB** (Phase unauffällig, Grenze im Test −3 dB) |
| Engine-Lauf (`./tools/defold audio-smoke`, siehe §8) | siehe unten |
| Kamera-Aufnahme im Spiel (`racing.audio_state=1`) | 5250 `AUDIO_LISTENER`-Zeilen und 6446 `AUDIO_OPP`-Zeilen, 0 Fehlerzeilen |

## 8. Engine-Lauf

`./tools/defold audio-smoke` (3 Runden, 264,5 s, echte Wiedergabe in eine Null-Senke, Radeon 890M, Xvfb, Iron Chorus, 11 Gegner):

| Größe | S4-12 (Lauf A, ruhig) | **S4-13, Endstand** |
|---|---:|---:|
| Ergebnis | `AUDIO PLAYBACK PASS`, 0 Fehlerzeilen | **`PASS`, 0 Fehlerzeilen** |
| **Quelle des Hörers** (`listener=` in allen 52 `AUDIO_DEBUG`-Zeilen) | – | **`camera+kart` in 52 von 52** |
| Spitze / RMS der Aufnahme | −12,57 dBFS / −29,80 dB | −11,93 dBFS / −29,87 dB |
| Samples am Anschlag | 0 | **0** |
| `engine_starts` / `engine_lost` / `engine_failed` | 2 / 0 / 0 | **2 / 0 / 0** |
| Motor-Stimmen (`engine_voices`) | 2 bis 6 | **2 bis 6** (Spieler 2 + bis zu 4 Gegner) |
| Stimmen / Schleifen gleichzeitig (Höchstwert), kumulativer Höchstwert | 15 / 14, 19 | **15 / 14, 19** (gleich) |
| Audio-Schritt, Mittel (höchster Mittelwert) | 0,165 ms (–) | 0,183 ms (0,209 ms) |
| Audio-Schritt, 95-%-Wert / höchste Einzelzeit | 0,50 / 7,6 ms | 0,50 / 7,1 ms |

**Gefunden vom Engine-Lauf, nicht von den Lua-Tests:** der erste Lauf mit dem fertigen Code zeigte **`listener=kart` in allen 52 Zeilen**: die Kamera wurde nie benutzt. Ursache: Defold liefert `vmath.vector3` und `vmath.quat` als **Userdata**, `from_camera` prüfte `type(p) == "table"` und wies sie ab; die Lua-Tests gaben Tabellen zurück. Behoben (die Felder werden gelesen und nicht per Typ geprüft) und mit einem Test unter **LuaJIT** abgesichert (`newproxy`-Userdata, die Gegenprobe mit der alten Typprüfung fällt dort durch); unter Lua 5.4 gibt es kein Userdata mit Feldern, der Fall läuft nur in der Engine-VM. Die Zeile `listener=` in `AUDIO_DEBUG` bleibt, damit so etwas im Lauf sichtbar ist.

**Kosten:** zwei Engine-Aufrufe und ein `pcall` je Bild; der Audio-Schritt liegt mit 0,183 ms im Streubereich der ruhigen Läufe (0,143 bis 0,170 ms) plus knapp 0,02 ms, einzeln **nicht** herausgemessen (`NOT MEASURED`: der Anteil der Kamera-Abfrage; Streuung zwischen Läufen unbekannt, Maschinenlast während des Laufs rund 3).

## 9. Hörproben für die Abnahme (nicht eingecheckt, `build/` ist nicht im Repository)

Stereo, **Kopfhörer**, nur die Gegner-Motoren (die Gegner sind absichtlich leise, deshalb sind die Dateien um denselben Betrag **angehoben**: Überholung +24 dB, Drehung und echte Runde +30 dB; vorher und nachher haben jeweils dieselbe Anhebung). Es ist ein Modell aus dem echten `engine.lua`, **keine Spielaufnahme**: kein Defold-Mischer, nichts anderes im Mix, der eigene Motor fehlt.

```text
build/audio-evidence-s413/spatial-overtake-{before,after}.wav   10 s: ein Gegner rechts im Bild holt von hinten auf, fährt vorbei und schert nach links ein
build/audio-evidence-s413/spatial-spin-{before,after}.wav       6 s: die Kamera dreht sich einmal um die eigene Achse, ein Gegner steht 15 m voraus, 6 m rechts
build/audio-evidence-s413/spatial-real-{before,after}.wav       60 s der echten Runde: echte Kamera, echte Gegner in Hörweite
```

Worauf zu hören ist: **Überholung nachher:** der Gegner beginnt rechts (hinten, leiser), zieht beim Vorbeifahren durch die Mitte und endet links; **vorher** ist es spiegelverkehrt. **Drehung nachher:** der Gegner wandert mit der Kamera einmal um den Kopf (links → Mitte → rechts → Mitte …); **vorher** steht er die ganze Zeit an einer Stelle (das alte Pan kannte die Kamera nicht). **Echte Runde:** die Gegner rechts im Bild liegen rechts.

Neu erzeugen:

```bash
git show a94122b:game/core/audio/engine.lua > /tmp/engine_before.lua
.cache/ui-qa/bin/python tools/audio_pipeline/spatial_reference.py build/audio-evidence-s413 --scene overtake --gain-db 24 --name before --engine /tmp/engine_before.lua
.cache/ui-qa/bin/python tools/audio_pipeline/spatial_reference.py build/audio-evidence-s413 --scene overtake --gain-db 24 --name after
```

| Szene | Pan vorher | Pan nachher |
|---|---|---|
| Überholung | −0,75 bis +0,26 (spiegelverkehrt) | **−0,26 bis +0,75** |
| Drehung | **konstant −0,37** (ignoriert die Kamera) | **−1,00 bis +1,00** |
| echte Runde (60 s) | −0,92 bis +1,00 | −1,00 bis +0,92 |

## 10. Änderungen

| Datei | Änderung |
|---|---|
| `game/core/audio/listener.lua` (neu) | das Hörer-Modell |
| `game/core/audio/engine.lua` | Gegner-Motoren: Hörer, Pan, „hinten“-Hinweis, Doppler, Pan-Glättung |
| `game/core/audio/ambience.lua`, `weather.lua`, `tyres.lua` | die Richtung kommt aus dem Hörer (Lautstärke unverändert) |
| `game/core/audio/session.lua` | hält `listener.main` je Bild; `AUDIO_DEBUG` zusätzlich `listener=`; die Entwickler-Aufnahme schreibt `AUDIO_LISTENER` und `AUDIO_OPP` |
| `tests/audio.lua` | ein Vorzeichen: `ambience.spatial` für eine Quelle bei +x und Kart nach +z ist **links** (vorher fälschlich rechts) |
| `tests/audio_listener.lua`, `audio_listener_replay.lua`, `audio_spatial_engine.lua`, `test_spatial_audio.py`, Fixture `audio_listener_engine_iron_chorus.csv` | die Tests |
| `tools/audio_pipeline/spatial_reference.py` | die Stereo-Hörproben |

## 11. Risiken und offene Punkte

1. **Hörurteil:** vom Inhaber freigegeben (2026-11-23). Der „hinten“-Hinweis (−1,9 dB) und der Doppler-Hauch (bis ±2,5 %) bleiben kleine Konstanten. Beide stehen in `listener.lua` (`BEHIND`, `DOPPLER`, `DOPPLER_MAX`) und lassen sich auf 0 setzen.
2. **Die Seite hat sich für alle Positionsklänge umgedreht** (Gegner-Motoren, Ambience-Quellen, Wetter-Splash, Reifen der Gegner): richtig laut Kamera und Bild, aber hörbar anders als bisher.
3. **Koop:** der Hörer ist die Kamera von Spieler 1 (`/camera`); die zweite Kamera wird dynamisch erzeugt und ist dem Audio nicht bekannt. Für Spieler 2 gilt der Kurs seines Karts (korrekte Seite, nicht die Kamera). Die Gegner-Motoren folgen wie bisher Spieler 1, die Entfernung ist der kleinere der beiden Abstände. **Im Engine-Lauf `NOT TESTED`** (nur die Lua-Tests).
4. **Riff-Rewind-Wiedergabe:** nutzt dieselbe `engine.step`-Schnittstelle; die Kamera des Replays wird über `/camera` gelesen. **Im Engine-Lauf `NOT TESTED`**; `game/core/rewind` ist eingefroren und wurde nicht angefasst.
5. **Echte Überholungen** gibt es in der Engine-Aufnahme kaum (der AI-Fahrer fährt meist allein); die Überholungen stecken in den Skript-Szenen. **Menschenfahrten mit Gegnerkontakt:** `NOT MEASURED`.
6. **A-12** (Herkunft von `loop_0.wav`) bleibt beim Inhaber.

## 12. Befehle und Rollback

```bash
.cache/ui-qa/bin/python -m unittest tests.test_spatial_audio tests.test_audio_drive_state
./tools/defold audio-smoke
```

**Rollback:** `git revert` des S4-13-Commits stellt die alte Formel an den vier Stellen wieder her (mit ihrer gespiegelten Seite) und löscht Modul, Tests, Fixture und Werkzeug. Die Konstanten allein: `BEHIND = 0`, `DOPPLER = 0` in `listener.lua`. Kein Spielstand, keine Asset- und keine Konfigurationsdatei ist berührt; `game.project` unverändert.

## 13. S4-14: Voice-Kontrolle und Lebenszyklus der Gegner-Loops

Stand 2026-11-23. Vollständiges Messprotokoll der echten Engine: **`voice-lifecycle-test-results.md`**. Hier das, was die Gegner-Loops (und alle anderen Voices) davon haben.

* **Jede laufende Voice wird gezielt angesprochen:** Gain und Pan gehen mit der `play_id` **an die Voice** (`sound.set_gain`/`sound.set_pan`, in Defold 1.14.1 gemessen: absolut, linear, derselbe Pegel wie die Komponenten-Eigenschaft, die andere Voice bleibt unberührt); gestoppt wird **nur mit der `play_id`**, nie blind. Die Zuordnung ist Gegner-ID (Besitzer) → Komponente → `play_id` → Zustand in `voices.lua`; die Geschwindigkeit bleibt eine Komponenten-Eigenschaft (kein Pro-Voice-Aufruf), sicher, weil eine lebende Voice ihre Komponente für sich hat.
* **Nie eine blinde Annahme:** `sound.play` liefert auch dann eine Nummer, wenn die Engine den Klang nicht abspielen kann; deshalb wird nur eine Voice mit gültiger numerischer ID registriert, das Budget (verwaltet höchstens 33 von 48 Instanzen) ist im Test belegt, und die Antwort der Engine (`sound_stopped` / `sound_done` mit der eigenen ID) wird zugeordnet: erwartet, natürlich oder veraltet (gezählt, harmlos, IDs werden nie wiederverwendet).
* **Recycling:** eine Komponente kann sofort nach dem Stopp einer Voice eine neue tragen; die späte Antwort des alten Stopps trifft die neue Voice nicht (Test).
* **Reload und Wechsel:** `audio.attach("race")` (ein neu gestartetes Rennen) stoppt jede Voice der Bank **mit ihrer eigenen ID**; in der Engine gemessen: nichts hängt, nichts doppelt sich (vier Gegner-Loops: −30,9/−30,1 dBFS davor, −29,8/−30,9 danach, dazwischen Stille). **Gefunden und behoben:** eine pausierte Voice wurde beim Freigeben der Bank nicht wirklich beendet (der Stopp wartet bis zum Fortsetzen), sieben von 48 Instanzen blieben belegt; jetzt wird sie zuerst fortgesetzt (freie Instanzen 38 → 45, unbeantwortete Stopps 7 → 0).
* **Die Gegner-Schleifen der Engine** (`engine.lua`): ein Start je Rivale, ein abgelehnter Start wird alle 0,25 s wiederholt (nicht jedes Bild), ein Reload bei laufendem Motorzustand bringt genau vier Rivalen und zwei Schichten zurück, ein neuer Motorzustand ebenfalls (Test mit der echten Sitzung).
* **Sichtbar im Lauf:** `AUDIO_DEBUG` trägt `stale_callbacks`, `stop_unconfirmed`, `voice_failures` und `voice_audit` (alles 0 und `ok` im Rennlauf: 52 von 52 Zeilen).

* **In der Engine zusätzlich geprüft** (`voice-lifecycle-test-results.md` §7b): ein **Neustart aus dem Pausenmenü** (Solo und Koop, je dreimal) verliert keine Instanz mehr (ohne die Korrektur 26 von 48 nach drei Neustarts); ein **Tausch der nächsten vier Gegner** ist im selben Bild vollzogen (vorher wartete der Newcomer 0,25 s, weil seine Loop vor der des Herausgefallenen gestartet wurde); die **echten Abläufe Rennen → Ergebnisse → zweites Rennen und die Rewind-Wiedergabe bis zum Ende** laufen ohne Audio-Fehler der Engine; die Anfrage-Kosten laufender Loops sind weg (vorher eine Kopie des Registereintrags je Aufruf und Bild), und die Ambience fragt eine abgelehnte Quelle nicht mehr in jedem Bild an (2243 → 141 abgelehnte Starts je Rennen).

**Gefunden und behoben (Nachtrag):** die Gefahren-Klänge `mw_press_thud` und `mw_structure_creak` lagen in der Bank `metal_world_1`, die für Iron Chorus nicht angehängt ist: die Pressen von Iron Chorus waren stumm (77 + 73 abgelehnte Anfragen je Rennen). Jetzt trägt die Bank `iron_chorus` dieselben Dateien unter eigener ID (`press_thud`, `structure_creak`, `spark_zap`, im Muster von `crowd_*`/`mw_crowd_*`), und `ambience.cue_sound(bank, name)` wählt die ID, die in der Bank der Strecke liegt. Im vollen Rennen auf Iron Chorus in der echten Engine: abgelehnte Anfragen wegen fehlender Bank **206 → 0**, `voice_failures=0`, `voice_audit=ok`, keine Fehlerzeile; Test `tests/audio_hazard_cues.lua` (alle Strecken lösen ihre Cue-Namen in der eigenen Bank auf, eine echte Runde auf Iron Chorus spielt Pressen und Dampf über den echten Dienst). Ob die Pressen im Mix **gut klingen**, ist nicht gehört (`NOT MEASURED`, Hörprobe beim Inhaber).

**Risiken (Auszug):** der Audio-Zustand der Rewind-Wiedergabe ist nicht instrumentiert (`game/core/rewind` ist eingefroren), bewiesen ist nur „keine Fehlermeldung der Engine“; Aufrufe von `sound.play` außerhalb des Dienstes (UI-Pulse, Musikkomponente) liegen unter den Zählern des Registers, ihre Liste und das Budget sind im Test festgelegt. **Rollback:** `git revert` des S4-14-Commits (das Instanz-Leck beim Freigeben einer pausierten Bank kommt damit zurück).

## 14. S4-15: zwölf Fahrer, Relevanz und Voice-Budget der Gegner-Motoren

Ausführlich in `10-mixing.md` (Budget, Pegelhierarchie, Modell, Parameterwahl, Messungen, Überlast). Hier nur, was das Raumklangmodell berührt:

* **Wer eine Stimme hat** entscheidet jetzt `game/core/audio/field.lua`: alle elf Rivalen sind Kandidaten (näher als 34 m, mit Stimme bis 42 m), gerankt nach dem **Pegel**, den sie haben würden (`(1 − d/42)²` mal Hinten-Faktor aus S4-13), mit einem Halte-Bonus von 0,2 für den, der schon eine Stimme hat, und einer Stufe von +2 für unmittelbare Gegner (unter 12 m, stetig fallend bis 14 m). Vier Stimmen laut, zwei Reserve (`engine_opponent` `max_voices` 6) für die, die ausblenden (Einblenden 0,15 s, Ausblenden 0,25 s).
* **Pan, Doppler und Glättung** sind unverändert (S4-13); sie werden jetzt aus derselben Rechnung wie der Rang genommen (im Koop der Abstand zum näheren Menschen, wie schon bisher für den Pegel).
* **Gemessen:** im echten Rennen mit zwölf Fahrern (Iron Chorus, 265 s) war das Feld nie umkämpft (höchstens 4 Rivalen in Hörweite, 0 Tausche); im Stresstest der echten Engine mit elf skriptgesteuerten Rivalen Tausche 30 → 14, Starts 36 → 20, jeder unmittelbare Gegner hatte in 99,9 % der Bilder eine Stimme, in denen er in die vier passte (479/479, 899/900, 480/480), keine abgelehnte Stimme, 16 von 33 verwalteten Stimmen im Maximum, nach dem Entladen 0 Stimmen.
* **Kosten:** in vier abwechselnden Läufen je Stand (Engine, vsync aus, ruhiger Rechner) sind Mischthread, Hauptthread, Bildrate und Bildzeiten nicht vom Streubereich zu trennen; der Audio-Schritt je Physikschritt liegt im Median um 0,04 ms höher (`10-mixing.md` §7.6).
* **Hörproben S4-15** (`build/audio-evidence-s415-listen/`): vom Inhaber am 2026-11-24 vorläufig freigegeben („hör proben sind erstmal freigegeben“); von mir nicht gehört.
