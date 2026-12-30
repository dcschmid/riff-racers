# Sprint 4 (Audio) — S4-12: Motor-Kurven, Lastwechsel, Kart-Timbre (`engine-tuning-notes.md`)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. Gehört zu `04-engine-audio.md` §10. Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

## 1. Kurzfassung

1. **Gemessen wurde an echten Engine-Fahrdaten** (Defold 1.14.1, Bullet, Iron Chorus, AI-Fahrer, 262 s, 5250 Bilder bei 20 Hz; Aufnahme aus S4-10). Der Klang wird durch ein **Offline-Modell** beurteilt: der echte `engine.lua` befiehlt Pegel und Tonhöhe je 60-Hz-Bild, die beiden Schleifen-Assets werden damit gerendert. Das ist **keine Aufnahme des Spiels** (Defold-Mixer, Gruppenpegel, andere Klänge fehlen) und sagt nichts darüber, ob es **gut klingt**: das Urteil trifft der Inhaber.
2. **Geändert (drei Zahlen in `engines.json`, eine Zeile Logik je Punkt):** die Gas wird schnell genommen und **langsam losgelassen** (Pumpen), und die **Tonhöhe steigt über dem Höchsttempo weiter** (vorher klang alles ab 1,0 gleich).
3. **Nicht geändert, mit Messung begründet:** Überblendung (kein Phasing, keine Beule, kein Flattern an den Schwellen), Pegel-Raster, Clipping-Reserve, Aliasing.
4. **Kart-Timbre: umgesetzt, klein und ohne neue Assets** (§10), nachdem der Inhaber die Entscheidung an Claude übergeben hat: drei Profile (`light`, `standard`, `heavy`) mit leicht verschobener Tonhöhe, nach der Größe des Hinterrads zugewiesen; derselbe Pegel (≤ 0,41 dB Unterschied). Es gibt keine zwölf Motor-Sets.

## 2. Befund an den realen Fahrdaten (VERIFIED)

Der AI-Fahrer ist kein Mensch: die Zahlen gelten für **diese** Runde; Fahrten mit langsamen Kurven und Stillstand sind `NOT MEASURED` (nur der Start ist enthalten).

| Befund | Wert |
|---|---|
| Zeit nach Tempo (als Vielfaches der Höchstgeschwindigkeit 25 m/s, 260 s Rennen) | bis 0,2: 9,7 % (Start) · 0,2–0,8: 1,6 % · **0,8–1,0: 47,4 %** · **1,0–1,2: 22,6 %** · **über 1,2: 18,7 %** (Boost bis 36 m/s) |
| Gas | an 35 % der Zeit; **281 Gas-Aus-Phasen**, Median **0,20 s**, 178 davon unter 0,3 s: **65 je Minute** |
| Boden | 3 Flüge (1,15–1,2 s), 1,4 Wechsel je Minute; **kein Flattern** |
| Boost | 38 Läufe, Median 1,6 s, kürzester 0,5 s; **kein Flattern** |

**Folgerungen:** (a) Das Auto lebt fast ganz in der **hohen Schicht** und über dem Höchsttempo; die Überblendzone (0,28–0,93) ist in dieser Runde fast leer. (b) Bis S4-11 änderte sich ab Tempo **1,0 nichts** mehr (`math.min(1, speed)`), obwohl `engine.lua` bis 1,2 mitrechnete. (c) 65 kurze Gas-Aus-Phasen je Minute mit einer symmetrischen 80-ms-Reaktion lassen den Pegel **pumpen**.

## 3. Messverfahren (wiederholbar)

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/engine_tuning.py steady            # Pegelraster Tempo x Gas, A-bewertet
.cache/ui-qa/bin/python tools/audio_pipeline/engine_tuning.py lap --csv <aufnahme.csv>   # eine echte Runde
.cache/ui-qa/bin/python tools/audio_pipeline/engine_tuning.py source            # Schleifen-Assets: Aliasing, Korrelation der Schichten
.cache/ui-qa/bin/python -m unittest tests.test_engine_tuning tests.test_engine_reference tests.test_audio_drive_state
```

* **`steady`:** 13 Tempostufen (0 bis 1,2) × 3 Gas-Stufen (0 / 0,5 / 1), je 2,5 s Einschwingen und 3 s Messfenster; **A-bewerteter Pegel** des Motors allein (dBA, relativ zur Vollaussteuerung) und die Schwankung der 20-ms-Hüllkurve.
* **`lap`:** der A-bewertete Pegel in 50-ms-Fenstern über die echte Runde. **Flatter-Ereignis** = der Pegel fällt um mehr als 3 dB und ist innerhalb von 0,6 s wieder da (ein Einbruch, der kein echter Zustandswechsel ist).
* **`source`:** Energie der Schleifen oberhalb 12 kHz (das, was ein Tonhöhen-Anstieg um ×1,8 bei 44,1 kHz zurückfaltet) und die Korrelation der beiden Schichten.
* Das Modell nimmt Pegel zwischen den 60-Hz-Bildern **linear** an und lässt Defold-Mischer und Gruppenpegel weg. **Identischer Mix** heißt hier: überall dieselben Registerpegel (`sounds.json`) und kein Gruppen-/Master-Eingriff.

## 4. Was geändert wurde und warum

`game/content/audio/engines.json` → `engines.lua` (erzeugt mit `./tools/audio generate`), `game/core/audio/engine.lua`, `tools/audio_pipeline/content.py` (Prüfung der Profilfelder).

| Wert | vorher | nachher | Grund |
|---|---:|---:|---|
| `throttle_response` (Gas nehmen) | 0,08 s | 0,08 s | unverändert: die Reaktion beim Gasgeben bleibt knackig |
| `throttle_release` (Gas loslassen), neu | = 0,08 s | **0,30 s** | 65 kurze Gas-Aus-Phasen je Minute pumpten den Pegel: **8,2 Flatter-Ereignisse je Minute → 2,7** (Kontrollreihe unten) |
| `overspeed_pitch`, neu | 0 | **0,08** | über dem Höchsttempo klang alles gleich; jetzt steigt die Tonhöhe bis zum Headroom (`M.HEADROOM` = 1,2) um 0,08 weiter |
| `boost_pitch` (Faktor von 0,12) | 1,0 (Kick 0,12) | **0,67 (Kick 0,08)** | der Kick wird um dasselbe kleiner, sodass die **höchste Tonhöhe nur um 0,06 steigt** (1,70 → 1,76 auf der 262-s-Runde) |

Kontrollreihe der Gas-Freigabe (echte 262-s-Runde, Modell; Flatter-Ereignisse und Pegelschritte; die Tonhöhen-Änderung ist hier noch nicht dabei):

| Freigabe | Flatter je Minute | größter Pegelschritt je 50 ms (95-%-Wert) |
|---|---:|---:|
| 0,08 s (S4-11) | 8,46 | 1,87 dB |
| 0,20 s | 5,26 | 1,67 dB |
| **0,30 s (gewählt)** | **3,20** (2,74 mit Über-Tempo-Tonhöhe) | 1,63 dB |
| 0,40 s | 2,29 | 1,56 dB |
| 0,50 s | 1,37 | 1,61 dB |

**Warum 0,30 s und nicht mehr:** ab 0,4 s verzögert sich das hörbare Gas-weg-Signal spürbar (ein Lift von 0,2 s bewegt die hohe Schicht bei 0,30 s auf 49 % des vollen Abfalls, bei 0,08 s auf 92 %); ein Lift ab etwa einer Sekunde fällt weiter **vollständig** ab (Test). Die Wahl ist ein Urteil, keine Messung der Hörbarkeit: sie steht in `engines.json` und ist ohne Code änderbar.

## 5. Vorher / Nachher (VERIFIED, Modell)

| Größe | S4-11 | S4-12 |
|---|---:|---:|
| Flatter-Ereignisse je Minute, 262-s-Runde | 8,23 | **2,74** |
| Flatter-Ereignisse, 90-s-Fixture (eingechecktes Testmaterial) | 17 | **2** |
| Pegelschritt je 50 ms, 95-%-Wert | 1,86 dB | **1,59 dB** |
| größter Pegelschritt je 50 ms | 4,64 dB | 4,64 dB (der Start, Gas 0 → 1, unverändert) |
| mittlerer A-Pegel der Runde | −42,11 dBA | −41,51 dBA (**+0,6 dB**, siehe Risiken) |
| höchste Tonhöhe der Runde | 1,701 | 1,759 |
| Tonhöhe, Mittelwert über die Runde | 1,595 | 1,618 |
| Spitze des Motors allein (Modell) | −17,22 dBFS | −16,89 dBFS |

**Pegel beim Gleichgewicht** (A-bewertet, Motor allein, Registerpegel, S4-12; „niedrig / mittel / hoch“ = Tempo 0,2 / 0,6 / 1,0):

| Gas | niedrig | mittel | hoch | über dem Höchsttempo (1,2) |
|---|---:|---:|---:|---:|
| 0 | −54,6 | −47,6 | −42,5 | −42,1 |
| 0,5 | −47,4 | −43,1 | −39,2 | −38,8 |
| 1 | −43,4 | −40,0 | −36,7 | **−36,4** (vorher −36,8, gleich wie bei 1,0) |

* **Das Pegelraster steigt mit dem Tempo ohne Beule und ohne Sprung:** der Pegel fällt nirgends mit steigendem Tempo (kleinster Schritt zwischen Nachbarn +0,13 bis +0,16 dB), und der größte Schritt zwischen zwei Stufen von 0,1 ist **2,4 dB** (Gas 0, bei 0,3 → 0,4, dort beginnt die hohe Schicht).
* **Tempo-Spreizung** bei Gas 1: niedrig → hoch 6,7 dB, bei Gas 0,5 8,2 dB. Das ist der gewollte Anstieg des Motors; ich habe ihn **nicht** eingeebnet (S4-11 hat den Charakter vom Inhaber bestätigt bekommen).
* **Gasreaktion** bei Reisetempo (1,0): Gas 0 → 1 = **5,8 dB**. Das ist die künstlich laute Tiefe, die das Pumpen erzeugt. Ich habe sie **nicht** verkleinert, weil sie die Fahrreaktion trägt; die Freigabe-Verzögerung entschärft das Pumpen, ohne das Gasgeben zu schwächen. Wer sie kleiner will: der Faktor `0,44 * throttle` in `M.parameters`.

## 6. Entscheidungen und verworfene Optionen

| Thema | Entscheidung | Beleg |
|---|---|---|
| **Layer-Phasing** | nichts ändern | die beiden Schleifen sind **unkorreliert** (Korrelation 0,03 bei Lag 0, 0,04 bester Lag): kein Schweben/Kammfilter; die Hüllkurven-Schwankung in der Überlappung (0,70–0,92 dB) ist **nicht größer** als in den Einzelzonen (0,73–1,13 dB) |
| **Schwellenflattern** (Tempo, Boden, Boost) | **keine zusätzliche Hysterese** | Tempo-Rauschen von ±6 % an den Schichtgrenzen (0,30 / 0,60 / 0,93 / 1,0) erhöht die Pegelschwankung nur von 0,89 auf 0,95 dB (0,30), sonst unverändert; Boden- und Boost-Wechsel flattern in den Daten nicht (kürzester Boost 0,5 s, Flüge 1,15–1,2 s); die Zeitkonstanten aus S4-11 (0,06 s / 0,05 s) decken sie. **NOT MEASURED:** Menschenfahrten über Randsteine (mögliches Boden-Flattern) |
| **Überblendungsform** | Gleichleistung mit Wurzel **beibehalten** | am Schichtbeginn ist die Wurzel steil (0,028 je Bild bei 0,30, 0,070 je Bild beim Auslaufen der tiefen Schicht bei 0,93), im Pegel aber nur 0,06 dB Modulation; eine Sinus-Form wäre ein neuer Klangcharakter ohne belegten Nutzen |
| **Clipping** | keine Änderung | Pegelsumme: keine Schicht über 1,0 auf dem ganzen Raster Tempo × Gas × Boost × Luft (größte 0,98), Tonhöhe höchstens 1,80 (gerechnet 1,8004, Test-Grenze 1,82); Aufnahme im Engine-Lauf: siehe §7 |
| **Aliasing / Tonhöhen-Artefakte** | keine Maßnahme | Energie oberhalb 12 kHz: **−55,4 dB** (tief) und **−62,9 dB** (hoch) gegen die Gesamtenergie; bei ×1,8 faltet nur das zurück (unter −55 dB). Die Sprünge der Tonhöhe sind aus S4-11 begrenzt (größter Schritt 0,032 je Bild) |
| **Lastwechsel über `accel`** | **nicht umgesetzt** | `accel` aus dem Adapter wäre eine zweite Last-Größe; die Daten zeigen keinen Fall, den Gas und Tempo nicht schon tragen (die großen Verzögerungen sind Bremsungen mit Gas 0 und Boost-Auslauf, beides schon abgedeckt). Mehr Größen ohne belegten Nutzen = mehr Streuung |
| **Kart-Timbre** | zuerst nicht, nach der Übergabe der Entscheidung **umgesetzt** (§10) | alle zwölf Karts haben **identische Fahrwerte** (`handling`: alle Faktoren 1), die Daten verlangen also keinen Unterschied. Der Nutzen ist ein anderer: die Gegner-Motoren (`engine_opponent`) lesen die Tonhöhe schon aus dem Profil des jeweiligen Karts, mit nur einem Profil klingen **alle Rivalen bei gleichem Tempo gleich**. Die kleinste Maßnahme dafür ist ein Profilwert, kein neues Asset |

## 7. Peak- und Voice-Messung im Spiel

Siehe `04-engine-audio.md` §10.4: Spitze der Aufnahme −12,57 dBFS, 0 Samples am Anschlag, 2 bis 6 Motor-Stimmen (`engine_voices`), höchstens 15 Stimmen gleichzeitig, 0 Fehlerzeilen.

## 8. Hörproben für die Abnahme (nicht eingecheckt, `build/` ist nicht im Repository)

Dieselbe echte Runde, Motor allein, **S4-11 gegen S4-12**:

```text
build/audio-evidence-s412/engine-reference-short-before.wav / -after.wav   28 s: Start, Anfahren, erste Kurven (1,5 s Gitter-Rev davor)
build/audio-evidence-s412/engine-reference-long-before.wav  / -after.wav   262 s: die ganze Runde mit Boost und Gas-aus-Phasen
```

Neu erzeugen:

```bash
git show d580753:game/core/audio/engine.lua > /tmp/engine_s411.lua      # S4-11 (vorher; die Profilwerte kommen aus dem Arbeitsstand)
.cache/ui-qa/bin/python tools/audio_pipeline/engine_reference.py build/audio-evidence-s412 --engine /tmp/engine_s411.lua --name short-before --seconds 28
.cache/ui-qa/bin/python tools/audio_pipeline/engine_reference.py build/audio-evidence-s412 --name short-after --seconds 28
```

Worauf zu hören ist: (1) **Pumpen** bei kurzen Gas-aus-Phasen (die Hauptänderung: vorher knapp 3-mal öfter), (2) der **Boost**-Anstieg und sein Auslaufen (Tonhöhe folgt dem Tempo über dem Höchsttempo, der Kick ist kleiner), (3) ob das Gas-weg-Signal bei einem Lift von etwa einer Sekunde **früh genug** kommt.

**Das Modell hat ein bekanntes Defizit:** der Defold-Mischer und die Gruppenpegel fehlen, und es fährt der **AI-Bot**, kein Mensch. Das Hörurteil ist der Inhaber-Teil des Pakets.

## 9. Offen

* **Hörurteil** (Kurz- und Langfahrt): Hörproben vom Inhaber am 2026-11-24 freigegeben („hör proben sind erstmal freigegeben“, vorläufig: „erstmal“; keine Fassung bevorzugt genannt).
* **Menschenfahrt** (langsame Kurven, Stillstand, Kantenflattern): `NOT MEASURED`.
* **Mittlerer Pegel +0,6 dBA** der Runde gegenüber S4-11: das ist die langsamere Gas-Freigabe (das Gas bleibt länger oben) und die höhere Tonhöhe (A-Bewertung); falls der Motor jetzt zu laut wirkt, ist die Abhilfe ein Registerpegel in `sounds.json` (`engine_low`/`engine_high`, je 0,6/0,55), nicht die Kurve.
* **Kart-Timbre:** Hörproben vom Inhaber freigegeben (2026-11-24, vorläufig, siehe oben); Rücknahme weiter in einem Handgriff (§10).

## 10. Kart-Timbre (nach Übergabe der Entscheidung durch den Inhaber)

Der Inhaber hat die Entscheidung an Claude übergeben („wenn du da was selbständig entscheiden kannst dann mach das“). Die Entscheidung, mit Gründen:

* **Ja, aber klein.** Mit einem Profil für alle zwölf Karts klingen die vier Gegner-Motoren (`engine_opponent`, Tonhöhe `base_pitch + Tempo/45·0,5`) bei gleichem Tempo **identisch**; mit drei Profilen sind sie nach Größe zu unterscheiden. Der eigene Motor bekommt dieselbe Färbung. Das kostet **keinen Speicher, keine Stimme und kein Asset**.
* **Drei Profile, nicht zwölf:** `light` (`base_pitch` ×1,035 = 0,952, `high_speed_pitch` ×1,035 = 1,635), `standard` (unverändert 0,92 / 1,58), `heavy` (×0,965 = 0,888 / 1,525). **Alles andere ist gleich** (Gas-Zeiten, Boost, Über-Tempo-Anstieg, `low_balance`, `exhaust_gain`); das Verhältnis Spitze/Basis ist erhalten (Test).
* **Abstand:** 3,5 % zum Standard (rund 60 Cent), 7,2 % zwischen `light` und `heavy` (rund 120 Cent, also etwas mehr als ein Halbton). Das ist daneben deutlich zu hören und bleibt eine Motorstimme (kein anderer Charakter). Ob es **gefällt**, entscheidet das Ohr.
* **Zuordnung nach einer Regel aus den Daten:** der Radius des **Hinterrads** des Karts (`racers.json` → `wheel_radius`) ist der einzige Größenunterschied der Modelle. Bis 0,255 = `light`, ab 0,27 = `heavy`, dazwischen `standard`. Größere Räder, tieferer Motor. **Seit dem 2026-12-30** gilt die Zuordnung fest je Platz im Fahrerfeld: die neuen Modelle haben andere Radgrößen, der freigegebene Klang je Kart blieb (The Iron Valkyrie übernahm ihn vom Pulse Kart; `docs/forma-racers.md`).

| Profil | Karts (Hinterrad-Radius) |
|---|---|
| `light` (3) | Indie Pop Kart (0,25), Pulse Kart (0,25), Drum & Bass Kart (0,255) |
| `standard` (5) | Backroad Kart (0,26), Latin Pop Kart (0,26), Italo Disco Kart (0,26), Punk Rock Kart (0,26), Percussion Kart (0,262) |
| `heavy` (4) | Dance Fusion Kart (0,27), Hard Rock Kart (0,272), Neo Soul Kart (0,2775), Lo-fi Kart (0,292) |

**Gleicher Mix (gemessen, Modell):** A-bewerteter Pegel des Motors allein auf einem Raster aus Tempo (0 bis 1,2) × Gas (0 / 0,5 / 1), Profil gegen `standard`: `light` **+0,19 bis +0,36 dB** (Mittel +0,24), `heavy` **−0,16 bis −0,32 dB** (Mittel −0,24); größter Betrag **0,41 dB**. Unbewerteter RMS der 28-s-Hörproben: −29,61 dBFS bei allen drei Profilen, Spitze −17,23 / −17,27 / −17,07 dBFS. Die kleine A-Bewertungs-Abweichung (höhere Tonhöhe etwas lauter) habe ich nicht ausgeglichen: sie liegt unter dem, was als Lautstärkeunterschied wahrgenommen wird (etwa 1 dB), und das Ausgleichen würde einen eigenen Pegelregler je Profil erfordern.
**Grenzen für jedes Profil (Test):** Tonhöhe höchstens 1,9, keine Schicht über 1,0 in der Verstärkung auf dem ganzen Raster Tempo × Gas × Boost × Luft (`light` bis 1,81 gemessen).

**Hörproben (Modell, dieselbe echte Runde, 28 s):** `build/audio-evidence-s412/engine-reference-timbre-{light,standard,heavy}.wav`, erzeugt mit

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/engine_reference.py build/audio-evidence-s412 --name timbre-light --profile light --fixture <aufnahme.csv> --seconds 28
```

**Offen:** nichts mehr vom Hörurteil (Hörproben am 2026-11-24 vorläufig freigegeben); **Rücknahme** (ein Handgriff): in `racers.json` alle `audio_profile` auf `standard` setzen und `presentation_assets.build()` laufen lassen (oder `git revert` des S4-12-Timbre-Commits). Die Profile `light`/`heavy` können dann stehen bleiben oder aus `engines.json` entfernt werden (`./tools/audio generate`).

