# Sprint 4 (Audio) — S4-10: Motor-Audio und Fahrdaten-Adapter (`04-engine-audio.md`)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. **Nur der Adapter ist neu**; der Motorklang selbst (`game/core/audio/engine.lua`) ist **unverändert**. Der Vertrag steht in `audio-state-contract.md`; dieses Dokument beschreibt, wie der Motorklang heute entsteht, was er von den Fahrdaten liest und was der Adapter für die Pakete S4-11 und S4-12 bereitstellt.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

## 1. Kurzbefund

1. **Der Motorklang bildet seine Tonhöhe aus Tempo und Gas, nicht aus einer Drehzahl.** Das Spiel kennt weder RPM noch Getriebe (`audio-state-contract.md` §1). Der Adapter **erfindet keine RPM**; er liefert `speed_norm`, `throttle`, `accel`, `forward_speed`, `grounded` und `boost` als gelesene oder abgeleitete Größen.
2. **Die vorhandenen Leser sind ungeschützt:** `engine.lua` rechnet mit `kart.speed`, `kart.boost_time`, `kart.throttle or 0`; ein fehlendes `speed` oder `boost_time` ist ein Lua-Fehler im Audio-Schritt. **Real** fehlen `throttle` und `brake` vor dem ersten Controller-Schritt, **181 Bilder lang** (die 3-s-Startzählung); `throttle` fängt `engine.lua` per `or 0` ab, `brake` liest dort niemand.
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
| Einführung | im Intro (`session.intro.rev`) überschreibt der Drehzahlschub Tonhöhe und Pegel |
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

## 5. Engine-Lauf: Wirkung der Anbindung (gemessen)

`./tools/defold audio-smoke` (Rennen, Iron Chorus, 3 Runden, echte Wiedergabe in eine Null-Senke, Radeon-890M-Rechner, Xvfb), `AUDIO_DEBUG` der Audio-Sitzung (Bildzeit des Audio-Schritts in ms, 52 Messzeilen je Lauf):

| Lauf | Mittel (letzte Zeile) | Mittel, höchster Wert | 95-%-Wert | höchste Einzelzeit | Fehlerzeilen | Aufnahme |
|---|---:|---:|---:|---:|---:|---|
| vorher (Stand nach S4-09) | 0,152 ms | 0,178 ms | 0,50 ms | 7,41 ms | 0 | 264,5 s, RMS −30,15 dB, 0 Samples am Anschlag |
| Zwischenstand des Adapters | 0,159 ms | 0,178 ms | – | – | 0 | – |
| **mit Adapter, endgültiger Code** | **0,170 ms** | 0,190 ms | **0,50 ms** | 7,59 ms | **0** | 264,2 s, RMS −30,14 dB, 0 Samples am Anschlag |

**Lesart:** der Adapter kostet **rund 0,02 ms im Mittel** je Audio-Schritt (0,152 → 0,170 ms); der 95-%-Wert bleibt bei 0,50 ms, es gibt **keine Fehlerzeile**, und der **Pegel der Aufnahme ist gleich** (RMS −30,15 gegen −30,14 dB). Die **Streuung zwischen Läufen ist nicht gemessen** (drei Läufe: 0,152, 0,159, 0,170 ms); die Spitze der Aufnahme schwankt ohnehin um 0,7 dB (−11,7 gegen −12,5 dBFS), weil der automatisch fahrende Bot nicht bitgleich fährt. **Das ist ein Vorher/Nachher an einem Rechner mit je einem Lauf, kein Dauertest** (`NOT MEASURED`: Mittelwert über viele Läufe).

## 6. Risiken und offene Punkte

1. Die Aufnahme stammt aus der **Lua-Physik des Lauf-Harness** (ohne Bullet); die Engine kann bei Wandkontakten andere Spitzen liefern. Die Grenzen haben Luft (Beschleunigung ±60 gegen −49 bis +39 gemessen).
2. **Koop, Wiedergabe (Riff Rewind) und Gegner** sind nicht im Engine-Lauf getestet (`NOT TESTED`); der Wiedergabe-Pfad ist nur über `ctx.replay` im Test abgedeckt.
3. `engine.lua` ist weiter **ungeschützt**; es wurde bewusst nicht umgebaut (S4-11 ersetzt die Schichten ohnehin und soll auf dem Adapter aufbauen).
4. Keine RPM: wer eine Drehzahl hören will, muss sie in S4-11/S4-12 ableiten und gegen das Ohr prüfen (die Messung kann „klingt wie ein Motor“ nicht beurteilen).

## 7. Befehle und Rollback

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_drive_state
./tools/defold audio-smoke        # Engine-Lauf
```

**Rollback:** `game/core/audio/drive_state.lua`, `tests/audio_drive_state.lua`, `tests/test_audio_drive_state.py`, `tests/fixtures/audio_drive_state_iron_chorus.csv` und diese zwei Dokumente löschen und die drei Blöcke in `game/core/audio/session.lua` entfernen (`git revert` der S4-10-Commits). Kein Spielstand, keine Asset- und keine Konfigurationsdatei ist berührt.
