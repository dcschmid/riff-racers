# Sprint 4 (Audio) — S4-10: Motor-Audio und Fahrdaten-Adapter (`04-engine-audio.md`)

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
