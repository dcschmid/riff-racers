# Sprint 4 (Audio) — S4-15: Zwölf Fahrer — Relevanz, Voice-Budget und Mischung (`10-mixing.md`)

Stand: 2026-11-24, Branch `feat/sprint4-audio-forge`, Basis `HEAD` `c749ba1` (S4-14 samt Nachträgen). Paket S4-15 (Teilbereich C, Motoren und Gegner). Berührt wird nur `engine.lua` (die Auswahl der Gegner-Motoren), ein neues reines Modell
`game/core/audio/field.lua`, die Registry-Grenze von `engine_opponent` und Entwicklungswerkzeug; **keine** Fahrphysik, KI, Boxen-, Rennen-, Rewind- oder Meisterschaftsdatei, **kein** `game.project`.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln. Gehört ist nichts: jedes „klingt“ unten ist eine Rechnung oder eine Zahl, kein Hörurteil.

## 1. Kurzfassung

1. **Ausgangslage:** die vier nächsten Rivalen (nach Abstand) bekamen einen Motorklang, jeder Wechsel war ein harter Start und ein harter Stopp. Im echten Rennen mit zwölf Fahrern ist das **nie umkämpft**: auf Iron Chorus waren in 265 s höchstens vier Rivalen in Hörweite, es gab 0 Tausche (§7.4). Dicht wird es erst in einer Startaufstellung, in einer Überholgruppe, bei einem Rudel: dort wechselten die Stimmen im Stresstest **30-mal in 44 s**, an einem Pärchen, das nebeneinander fährt, **14-mal in 8 s** (§7.3).
2. **Änderung** (`game/core/audio/field.lua`, `engine.lua`): Alle elf Rivalen sind Kandidaten. Die Rangfolge ist der **Pegel**, den ein Rivale hätte (Abstandskurve mal Hinten-Faktor), mit einem **Halte-Bonus** für den, der schon eine Stimme hat, einer **Stufe für unmittelbare Gegner** (unter 12 m, stetig bis 14 m) und **weichem Ein- und Ausblenden** (0,15 s / 0,25 s). Vier Rivalen sind auf voller Stärke zu hören, zwei weitere Stimmen sind Reserve für die, die gerade ausblenden (`engine_opponent` `max_voices` 4 → 6).
3. **Gemessen** (§7): 354 Prüfungen im Referenz-Lua, 338 in der LuaJIT-Spur der Engine (ohne das aufgezeichnete Feld); auf dem aufgezeichneten echten Feld ändert sich nichts außer den Kanten (der größte Sprung einer Stimme 0,81 → 0,09); im verdichteten Feld Tausche 37 → 15, harte Kanten 74 → 9, größter Sprung 0,94 → 0,19; **in der echten Engine** (Stresstest, zwölf Fahrer, 44 s) Tausche 30 → 14, Starts 36 → 20, keine abgelehnte Stimme, 16 von 33 verwalteten Stimmen im Maximum, nach dem Entladen 0 Stimmen.
4. **Kosten** (§7.6, je vier abwechselnde Läufe alt/neu in der Engine, vsync aus, ruhiger Rechner): Mischthread `sound` 0,047 → 0,046 Kerne, Hauptthread 0,967 → 0,967 Kerne, Bildrate 97 → 100 fps, Bildzeit p95 14,8 → 14,8 ms, größte Bildzeit 26,6 → 24,7 ms: **nichts davon ist vom Streubereich der Läufe zu trennen**. Der Audio-Schritt je Physikschritt steigt von 0,442 auf 0,483 ms (+0,04 ms, die Bereiche der vier Läufe überlappen, in den drei dichten Phasen zeigt er einheitlich nach oben); die Auswahl allein kostet im Mikro-Benchmark 6,6 µs je Schritt mehr; im Mitschnitt keine Stille über 0,1 ms.
5. **Offen / nicht belegt:** Hörproben (§9) vom Inhaber am 2026-11-24 vorläufig freigegeben („hör proben sind erstmal freigegeben“); von mir nicht gehört; Bildzeiten je Phase gibt es nur für `streams` und `weave`, die Release-Engine ist nicht gemessen (§7.6); der Spielerklang selbst ist unverändert.

## 2. Ausgangslage (VERIFIED, `engine.lua` vor S4-15, `sounds.json`, Engine-Lauf)

| Teil | Wert |
|---|---|
| Kandidaten | Rivalen (Karts 2 bis 12, im Koop 3 bis 12) näher als 34 m, ein Rivale mit Stimme bleibt bis 42 m |
| Auswahl | die **vier nächsten nach Abstand**, Reihenfolge ohne Gedächtnis (zwei Rivalen mit fast gleichem Abstand tauschen die Stimme bei jedem Vorbeiziehen) |
| Stimme | eine Schleife `engine_opponent` je Rivale, `max_voices` 4, `priority` 30 (die niedrigste der Kategorie `sfx`), Kategorie-Obergrenze `sfx` 20 |
| Start / Ende | Start mit dem Pegel des Platzes im selben Bild, Stopp sofort (kein Ein- oder Ausblenden) |
| Pegel | `(1 − d/42)²` mal Hinten-Faktor (`listener.behind_factor`, 20 % weniger direkt hinter der Kamera) |
| Zwölf Fahrer im echten Rennen | Iron Chorus, 3 Runden, KI fährt auch den Spieler: **höchstens 4 Rivalen in Hörweite, 11 Starts, 8 Ausgänge, 0 Tausche in 265 s** (Zähler `AUDIO_FIELD`, §7.4) |

Alle zwölf Fahrer gehen so ins Modell: der Spieler mit zwei Schichten auf Priorität 100 (wird nie verdrängt), die elf anderen als Kandidaten mit eigener Tonhöhe aus ihrem Motorprofil (`audio_profile`, S4-12). Im Koop zählt für einen Rivalen der Abstand zum näheren der beiden Menschen.

## 3. Das Voice-Budget (aus gemessenen Grenzen)

| Grenze | Wert | Quelle |
|---|---|---|
| Sound-Instanzen der Engine | 48 (`sound.max_sound_instances`; ein 49. `play` liefert trotzdem eine ID, die Stimme klingt nicht) | in der echten Engine gemessen, `voice-lifecycle-test-results.md` §1 und §3 |
| Verwaltete Stimmen insgesamt | höchstens **33**; dazu höchstens 4 direkte Aufrufer (UI-Pulse, Musik): 37 von 48 | `voices.lua`, `tests/test_voice_call_sites.py` |
| Kategorie `sfx` / `ambience` / `ui` / `music` | 20 / 11 / 3 / 3 (Ambience 8 bis zum Nachtrag zu S4-25, `08-metal-world-soundscapes.md` §16.4; `ui` 2 bis S4-32: drei UI-Stimmen, sonst lehnt die Kategorie den Ergebnis-Chime ab, `ui-audio-handoff.md` §5; Summe fest 33) | `voices.lua` |
| Spitze im echten 12-Fahrer-Rennen (265 s) | verwaltet **20**, `sfx` **14**, `ambience` 8, `ui` 1, `music` 0 | `AUDIO_DEBUG` und `AUDIO_FIELD` des Engine-Laufs |
| Spitze im Stresstest (44 s, elf Rivalen scripted), vorher / nachher | verwaltet **16** / **16**, `sfx` **13** / **12**, `ambience` 7 / 8 | `FIELD_PROBE TOTAL` |

**Entscheidung:** vier Rivalen auf voller Stärke und **zwei Reservestimmen** für die, die gerade ausblenden, zusammen sechs von zwanzig `sfx`-Stimmen. Das echte Rennen braucht im Maximum 14 `sfx`-Stimmen bei höchstens vier Rivalen (zwei davon sind die Spielerschichten); der Stresstest mit bis zu sechs gleichzeitigen Rivalenstimmen kam im Maximum auf 13 `sfx`-Stimmen: beide liegen mindestens 6 unter der Kategorie-Grenze 20. Die Grenzen der Kategorie und der Gesamtzahl ändern sich nicht, `game.project` auch nicht. Warum nicht mehr als vier laut: in der dichtesten Lage (Startaufstellung, elf in Hörweite) tragen vier Stimmen 43 % bis 53 % des hörbaren Pegels (`level_carried`, §7.3); mehr Stimmen würden vor allem Rauschen aus entfernten Rivalen dazugeben, die schon bei 20 m mindestens 15 dB unter dem Spieler liegen (§4).

## 4. Pegelhierarchie: Spieler gegen Rivalen (gerechnet aus Registry und Assets)

Die drei Motor-Schleifen sind gleich laut ausgesteuert (RMS −20,3 / −20,9 / −20,5 dBFS für `engine_low` / `engine_high` / `engine_opponent`), also sind die Verhältnisse der Gains Verhältnisse in dB. Gain-Faktor je Schleife: `engine_low` 0,6 × (0,24 + 0,7 Gas + 0,04), `engine_high` 0,55 × (0,30 + 0,20 Tempo + 0,44 Gas), `engine_opponent` 0,112 × Pegel.

| Abstand des Rivalen | Pegel | gegen den Spieler im Leerlauf | gegen den Spieler bei Volllast im Stand | gegen den Spieler bei Höchsttempo |
|---|---|---|---|---|
| 2 m | 0,91 | −4,4 dB | −15,3 dB | −14,1 dB |
| 5 m | 0,78 | −5,7 dB | −16,6 dB | −15,5 dB |
| 8 m | 0,66 | −7,2 dB | −18,1 dB | −17,0 dB |
| 12 m | 0,51 | −9,4 dB | −20,2 dB | −19,1 dB |
| 20 m | 0,27 | −14,8 dB | −25,6 dB | −24,5 dB |
| 34 m (Eintritt) | 0,04 | −32,3 dB | −43,2 dB | −42,1 dB |

Lesart: der Spieler bleibt der lauteste Motor (Priorität 100, nie verdrängt); ein Rivale in unmittelbarer Nähe (unter 12 m) liegt je nach Abstand und Gas des Spielers 4 bis 20 dB darunter, vorbeiziehende Rivalen sind als Bewegung im Stereobild zu erkennen (Pan, Doppler, S4-13), nicht als gleichwertige Quelle. **Ob das „nachvollziehbar“ klingt, ist nicht gehört** (§9); die Pegel selbst sind seit S4-13 unverändert, S4-15 ändert nur, **welche** Rivalen eine Stimme haben und wie sie ein- und ausblenden.

## 5. Das Modell (`game/core/audio/field.lua`, benutzt von `engine.lua`)

| Regel | Wert | Wirkung |
|---|---|---|
| Kandidaten | Abstand < 34 m (mit Stimme: bis 42 m) | wie bisher |
| Relevanz | Pegel `(1 − d/42)² × Hinten-Faktor` | die Stimme geht an den, der am lautesten wäre, nicht an den Nächsten |
| Halte-Bonus | **+0,2** (in Pegel-Einheiten) für einen Rivalen mit Stimme | ein Herausforderer muss deutlich lauter sein; **addiert**, nicht multipliziert: bei leisen Rivalen (Pegel 0,2 bis 0,3) wirkt er stark, bei lauten (über 0,5) kaum |
| Unmittelbare Gegner | **+2** bis 12 m, linear fallend auf 0 bei 14 m | ein Rivale unter 12 m steht über jedem, der weiter als etwa 12,5 m ist; solange höchstens vier so nah sind, hat jeder eine Stimme |
| Stimmen | 4 laut, 2 Reserve (`engine_opponent` `max_voices` 6) | Reserve = Rivalen, die ausblenden |
| Einblenden | 0,15 s (linear in der Amplitude) | kein Klick beim Start |
| Ausblenden | 0,25 s, die Stimme bleibt bis zum Ende, danach Stopp; ein Rivale, der wieder gewählt wird, blendet aus dem aktuellen Wert wieder ein | kein Klick beim Stopp, kein Neustart bei kurzem Verlust |
| Alle Reserve belegt | der am weitesten ausgeblendete Abgänger wird sofort beendet, der Neue startet im selben Bild | nie eine abgelehnte Stimme wegen einer ausblendenden |
| Eine Stimme wird verdrängt (höhere Priorität) | der Rivale fordert nach `M.RETRY` (0,25 s) neu an, nicht in jedem Bild | Überlast, §8 |

Bleibt unverändert: der Pan aus der Kamera, Doppler, die Glättung (`PAN_SMOOTH`, `DOPPLER_SMOOTH`), die Tonhöhe je Fahrerprofil, die Spielerschichten.

## 6. Parameterwahl (verdichtetes aufgezeichnetes Feld)

Das aufgezeichnete echte Feld (75 s, 20 Hz, §7.2) hat nie mehr als vier Rivalen in Hörweite, also nichts, woran ein Halte-Bonus etwas zeigen könnte. Deshalb wird es **verdichtet**: die aufgezeichneten Bewegungen der Rivalen (echte Kinematik) werden mit Zeitversatz und Versatz kopiert, bis elf Rivalen um den Spieler fahren (bis zu elf in Hörweite, in 765 von 3459 Bildern mehr als vier näher als 12 m). Dieselben Bilder laufen durch die alte Regel und durch `engine.lua` mit verschiedenem Halte-Bonus (`FIELD_SWEEP=true`, Ausgabe des Tests, nicht Teil des Laufs):

| Regel | Tausche | Starts | harte Kanten (Stimme startet oder endet über 0,05) | Anteil des hörbaren Pegels, den die Stimmen tragen | unmittelbare Gegner mit Stimme |
|---|---|---|---|---|---|
| bis S4-15 (nächste vier, hart) | 37 | 41 | **74** (größte 0,94) | 0,701 | 100,0 % |
| Halte-Bonus 0,00 | 37 | 38 | 12 | 0,704 | 100,0 % |
| 0,04 | 28 | 33 | 10 | 0,704 | 100,0 % |
| 0,08 | 27 | 32 | 9 | 0,702 | 100,0 % |
| 0,12 | 23 | 28 | 9 | 0,700 | 100,0 % |
| 0,16 | 17 | 23 | 9 | 0,696 | 99,9 % |
| **0,20 (gewählt)** | **15** | 22 | 9 (größte 0,10) | 0,694 | **99,9 %** |
| 0,25 | 15 | 21 | 9 | 0,692 | 99,9 % |
| 0,30 | 14 | 21 | 9 | 0,685 | 99,9 % |
| 0,40 | 13 | 20 | 12 | 0,685 | 99,7 % |

Der Gewinn flacht ab 0,2 ab (15 → 13 Tausche), der getragene Pegel sinkt weiter: 0,2 ist der Beginn des flachen Teils. Die weichen Kanten kommen vom Einblenden (0,94 → 0,10), nicht vom Halte-Bonus. Ein erster Entwurf mit einer Hysterese-**Flagge** für unmittelbare Gegner (bis 14 m gehalten) ließ im echten Stresstest einen Rivalen bei 12,3 m (Halte-Bonus plus Flagge) einen Rivalen bei 4,7 m hinter der Kamera schlagen (dauerhaft, 479 von 479 Bildern): die Stufe ist deshalb **stetig** (fällt zwischen 12 und 14 m auf null).

## 7. Nachweise (VERIFIED, Messbedingungen jeweils dabei)

### 7.1 Tests

| Datei | Prüft |
|---|---|
| `tests/audio_field_relevance.lua` (beide Spuren: Referenz-Lua und LuaJIT ohne den langen Teil) | **354 Prüfungen**: Regeln und Konstanten (Pegelkurve, Rang, Halte-Bonus, Stufe, Garantie: ein Rivale unter 12 m, auch hinter der Kamera, steht über jedem Halter jenseits 12,5 m), Ein- und Ausblenden (Dauer, größter Schritt), Startaufstellung mit zwölf Karts (genau vier Stimmen, die vier lautesten, jeder Rivale unter 12 m hat eine), ein Pärchen, das pendelt (ohne Halte-Bonus 10 oder mehr Tausche in 20 s, mit ihm höchstens 1), ein Überholen (eine Stimme, kein Neustart, kein Sprung), ein Feld außer Hörweite (kein Start), Ankunft und Abgang, fünf Ankünfte nacheinander (nie mehr als sechs Stimmen), ein Rivale der auf 3 m ankommt (im selben Bild), Koop; **Überlast mit dem echten Dienst**: die Kategorie `sfx` wird mit 40 Schleifen höherer Priorität gefüllt, die Spielerschichten bleiben bei jedem Schritt, Kategorie- und Gesamtgrenze halten, abgelehnte Starts werden nicht in jedem Bild wiederholt, nach dem Ende kommen die Rivalen von selbst wieder, drei Neustarts ohne Leck (`detach` → 0 Stimmen), Koop mit vier Schichten unter derselben Überlast; **das aufgezeichnete Feld** (§7.2) |
| `tests/test_audio_field.py` | beide Spuren, die Aufzeichnung (Format, Takt, Kart-Nummern), der Extraktor `tools/audio_pipeline/field_fixture.py` (Zeilen unverändert, Reihenfolge), die Auswertung des Stresstests `tools/audio_pipeline/field_stress.py` gegen die in der echten Engine gemessenen Zahlen (`tests/fixtures/field_probe_engine_1_14_1.json`): jede Grenze hat einen Test, der sie verletzt |
| `tests/audio_voice_lifecycle.lua` (S4-14) | die Tauschprüfung folgt dem neuen Vertrag: der Neue startet im selben Bild, der Abgänger blendet auf einer Reservestimme aus (fünf Rivalenstimmen), nach der Ausblendung sind es wieder vier |
| `tests/test_audio_pipeline.py` | die Grenze „höchstens vier Stimmen je Klang“ gilt weiter, außer für `engine_opponent` (sechs); sieben und fünf bei einem anderen Klang werden abgelehnt |

**Gegenproben (jede fällt, wie sie soll):** Stufe 0, `SPARE` 0, Halte-Bonus 0 (Regelprüfungen), Einblenden oder Ausblenden fast sofort (Kanten im verdichteten Feld 22 und 23 statt 9), Engine ohne Ein- und Ausblenden (Start mit dem vollen Pegel), Rang nur nach Abstand (das Pärchen tauscht 27-mal in 20 s statt höchstens einmal).

### 7.2 Das aufgezeichnete echte Feld

`tests/fixtures/audio_field_engine_iron_chorus.csv`: 75 s ab Rennstart (1499 Takte zu 50 ms, 3189 Rivalen-Zeilen), Defold 1.14.1, Iron Chorus, zwölf Fahrer, KI fährt auch den Spieler (`RIFF_AUDIO_STATE=1 ./tools/defold audio-smoke`, Extraktor `tools/audio_pipeline/field_fixture.py`); die echte Kamera und jeder Rivale im Umkreis von 42 m. Die alte Regel und `engine.lua` laufen mit denselben Bildern (60 Hz aus den 20-Hz-Takten) und demselben Hörer:

| | Starts | Tausche | Ausgänge | harte Kanten | größter Sprung einer Stimme | Pegel getragen | unmittelbare Gegner mit Stimme | Spitze in Hörweite |
|---|---|---|---|---|---|---|---|---|
| echt, alte Regel | 6 | 0 | 6 | 4 | 0,81 | 1,000 | 2948 / 2948 | 4 |
| echt, neu | 6 | 0 | 6 | 3 | **0,09** | 1,000 | 2948 / 2948 | 4 |
| verdichtet, alte Regel | 41 | 37 | 4 | 74 | 0,94 | 0,701 | 2694 / 2694 | 11 |
| verdichtet, neu | **22** | **15** | 7 | **9** | **0,19** | 0,694 | 2691 / 2694 | 11 |

Auf dem echten Feld bleibt alles gleich, nur die Kanten werden weich (eine Stimme setzte bisher mit bis zu 0,81 ein oder aus). Im verdichteten Feld sind in 765 von 3459 Bildern mehr als vier Rivalen näher als 12 m: dort können nicht alle eine Stimme haben, die Zeilen „unmittelbare Gegner“ zählen nur die Bilder, in denen sie in die vier Stimmen passen. Die 3 Bilder ohne Stimme (0,1 %) sind der Randfall der Stufe (§5): ein Halter bei 12,08 m (Pegel 0,50 + Halte-Bonus 0,2 + Rest der Stufe 1,92) schlug einen Rivalen bei 6,8 m hinter der Kamera (Pegel 0,56 + Stufe 2,0) um 0,06; hinter der Kamera und knapp an der Kante, jenseits von 12,5 m gilt die Garantie.

### 7.3 Stresstest in der echten Engine (zwölf Fahrer, `game/main/field_probe.lua`)

Messbedingungen: Defold 1.14.1 (Debug-Engine), Vulkan auf der Radeon 890M, 1280 × 720, Bildschirm entsperrt, die Probe läuft in `fixed_update`: ihr `dt` ist der konstante Physikschritt (16,67 ms), **sie misst keine Bildzeiten** (siehe §7.6), `RIFF_FIELD_PROBE=1 ./tools/defold audio-smoke --mode fixture`, Iron Chorus, 12 Karts, die elf Rivalen werden nach dem Start geparkt und skriptgesteuert um den Spieler bewegt (nur ihre Orte; der Spieler fährt mit der KI), Rechner nicht still (ein fremder Prozess `llama-server` lief mit rund 450 % CPU): für CPU und Zeiten gilt deshalb nur die ruhige Serie von §7.6. Die Phasen: **grid** 8 s (Block aus elf Rivalen in zwei Spalten, Reihen 8 m auseinander), **streams** 15 s (drei Bahnen, die den Spieler mit −3, +4 und +8 m/s vorbeiziehen: laufend wechselnder Rang), **weave** 8 s (ein Pärchen pendelt ±1,5 m bei 0,7 Hz 21 m voraus, drei feste Rivalen bei 6, 9, 12 m), **burst** 8 s (alle elf erscheinen in einem Bild bei 6 bis 12 m, drei Sekunden lang, dann in einem Bild weg), **empty** 5 s. Spalte „vorher“ = die alte Regel mit denselben Zählern (HEAD `c749ba1` plus nur lesende Zähler), „nachher“ = der Stand von S4-15:

| Phase | Rivalen in Hörweite (Spitze) | Rivalenstimmen (Spitze) vorher → nachher | Starts vorher → nachher | **Tausche** vorher → nachher | Ausgänge | unmittelbare Gegner mit Stimme (neu) | getragener Pegel vorher → nachher | Audio-Schritt je Physikschritt (Mittel, Rechner nicht still) vorher → nachher |
|---|---|---|---|---|---|---|---|---|
| grid | 11 | 4 → 6 | 2 → 3 | 2 → 3 | 0 | 479 / 479 | 0,534 → 0,534 | 0,169 → 0,184 ms |
| streams | 11 | 4 → 5 | 14 → 10 | **14 → 10** | 0 | 899 / 900 | 0,761 → 0,755 | 0,230 → 0,263 ms |
| weave | 9 | 4 → 4 | 16 → 3 | **14 → 1** | 2 | 480 / 480 | 0,902 → 0,894 | 0,231 → 0,261 ms |
| burst | 11 | 4 → 4 | 4 → 4 | 0 → 0 | 8 | (180 Bilder mit mehr als vier unter 12 m) | 0,428 → 0,432 | 0,189 → 0,194 ms |
| empty | 0 | 0 → 0 | 0 → 0 | 0 | 0 | – | – | 0,142 → 0,146 ms |
| **gesamt (44 s)** | | | **36 → 20** | **30 → 14** | 10 → 10 | | | **0,202 → 0,222 ms** |

Außerdem (vorher / nachher): verwaltete Stimmen in der Spitze **16** von 33, `sfx` 13 (vorher) und 12 (nachher) von 20, `ambience` 7 und 8 von 8, abgelehnte Rivalenstarts 0 (`engine_failed` 0), veraltete Rückrufe 0, unbeantwortete Stopps 0, Register konsistent (`audit=ok`), nach dem Entladen **0 Stimmen** (`UNLOAD voices_left=0`), **0 Fehlerzeilen** im Engine-Log, im Mitschnitt die längste Stille 0,1 ms (kein Aussetzer). Der Audio-Schritt je Physikschritt liegt hier bei 0,2 ms (1,2 % von 16,67 ms) und war in diesen Läufen von der Streuung nicht zu trennen (die ruhige Serie von §7.6 misst genauer): drei Läufe des neuen Stands lagen bei 0,226, 0,222 und 0,203 ms, ein Lauf des alten bei 0,202 ms; im Mikro-Benchmark sind es reproduzierbar 0,007 ms mehr je Schritt (§7.6). Die drei Läufe des neuen Stands unterscheiden sich um höchstens ±1 Tausch und ±1 Start (13/14/14 und 19/20/20): die KI fährt nicht jedes Mal gleich; die Tabelle zeigt den zweiten Lauf, der dritte (Endstand, nach dem Aufräumen des Codes und dem letzten Test) hat dieselben Zähler wie er. Die Auswertung (`field_stress.py`) nimmt beide Läufe an. In der ruhigen Serie von §7.6 lief der Stresstest des neuen Stands noch viermal (Baseline-Aufbau, vsync aus): jedes Mal 13 Tausche, 19 Starts, höchstens 5 Rivalenstimmen, 17 von 33 verwalteten Stimmen, der nächste Rivale hatte in 479 / 479 (grid), 899 / 900 (streams) und 480 / 480 (weave) Bildern eine Stimme, `field_stress.py` ohne Beanstandung.

### 7.4 Das echte Rennen mit zwölf Fahrern

`./tools/defold audio-smoke` (Iron Chorus, Headliner, 3 Runden, KI fährt den Spieler, 265 s): vorher und nachher **dieselben** Zähler am Ende, `AUDIO_FIELD in_range=3/4 rival_voices_peak=4 starts=11 swaps=0 leaves=8`, jeder unmittelbare Gegner hatte in jedem der 6341 Bilder, in denen er da war, eine Stimme (`crowded=0`), verwaltete Stimmen in der Spitze 20, `sfx` 14, `voice_failures=0`, `voice_audit=ok`, `stale_callbacks=0`, `stop_unconfirmed=0`, ohne Fehlerzeile (eine Warnung der Eingabe über eine Gamepad-Belegung, schon vorher da), im Mitschnitt die längste Stille 0,1 ms über 257 s; Audio-Schritt je Bild 0,175 ms (vorher) und 0,182 ms (nachher), p95 0,5 ms in beiden, größtes einzelnes Bild 6,0 und 6,8 ms. Das Rennen ist also nicht umkämpft; das Modell ändert daran nichts, außer den Kanten. (Ein erster Lauf des neuen Stands mit einer Zwischenfassung zeigte 0,223 ms und ein Bild mit 12,4 ms, während der Rechner anderweitig belastet war; der Lauf des Endstands ist der in der Tabelle.)

### 7.5 Aussetzer und Lecks

* **Aussetzer:** in allen vier Mitschnitten (Rennen und Stresstest, vorher und nachher) ist die längste Folge von Stille unter −80 dBFS **höchstens 0,1 ms**; der Spielermotor läuft immer, eine Lücke wäre sichtbar. OpenAL-/PipeWire-Unterläufe sind nicht messbar (`NOT MEASURED`, wie in der Baseline S4-03).
* **Lecks:** `detach("race")` räumt alle Stimmen (drei Neustarts im Test mit dem echten Dienst, auch im Koop); im Stresstest 0 Stimmen nach dem Entladen (`UNLOAD voices_left=0`; läuft der Soundtrack mit, gehört seine Stimme dem Musikmodul und endet mit der Rennszene, nicht mit `session.stop()`: die Probe zählt sie getrennt als `music_voices=1`, in den ersten Läufen der Baseline-Umgebung hatte sie den Soundtrack fälschlich als Leck gewertet); in beiden Läufen `voice_audit=ok` (keine Stimme ohne `play_id`, keine doppelte Komponente, kein doppelter Eigner), 0 veraltete Rückrufe, 0 unbeantwortete Stopps.

### 7.6 CPU und Frame-Zeiten

* **Audio-Schritt je Physikschritt im Audio-Smoke** (`update_ms`, im Spiel gemessen, alle Audiomodule zusammen): im Rennen 0,175 → 0,182 ms im Mittel, p95 0,5 ms in beiden, größtes Bild 6,0 → 6,8 ms; im Stresstest 0,202 ms (alt) und 0,226 / 0,222 / 0,203 ms (drei Läufe neu, §7.3). Das sind 1,1 % bis 1,4 % eines Physikschritts (16,67 ms; der Audio-Schritt läuft in `fixed_update`, mit 60 Hz). Gemessen im Aufbau von `./tools/defold audio-smoke`; im Aufbau der Serie unten kostet er in beiden Ständen mehr (0,44 bis 0,48 ms), Ursache nicht untersucht.
* **Rechenzeit der Auswahl allein (Mikro-Benchmark, deterministisch, kein Spiel):** `engine.step` mit elf Rivalen in Hörweite (die drei Bahnen des Stresstests), LuaJIT im Interpreter-Modus (`-joff`, wie die zweite Testspur), Stub-Dienst, neunmal 20 000 Schritte abwechselnd alter und neuer Stand: alt 15,3 bis 16,1 µs (Median 15,6), neu 21,6 bis 22,9 µs (Median 22,1): **+6,6 µs je Schritt**, 0,04 % eines Bildes.
* **Korrektur einer früheren Fassung:** hier und in §7.3 stand „Bildzeit 16,67 ms in allen 2640 Bildern, vsync-begrenzt, kein Hänger“. Das war falsch: `race_audio.step` und damit die Probe laufen in `fixed_update`, ihr `dt` ist der konstante Physikschritt. Die Probe sieht keine Bildzeit; die Zahl belegte nichts. Echte Bildzeiten kommen aus `RR_PERF` (Wanduhr-Abstände der gerenderten Bilder, 5-s-Fenster), und so steht es unten.

**Die ruhige Serie** (VERIFIED, `tools/audio_pipeline/field_cost.py`, Szenario `AB-11` von `baseline.py`, Rohdaten in `tests/fixtures/field_cost_engine_1_14_1.json`):

* **Bedingungen:** Defold 1.14.1 Debug-Engine, Radeon 890M (Vulkan, per Log und `fdinfo` belegt), 1280 × 720 im eingebetteten Xwayland, **vsync aus** (im Mittel je Lauf 94,5 bis 103,9 Bilder je Sekunde, kein Bildratenlimit), Bildschirm entsperrt, vor jedem Lauf das Ruhe-Gate des Baseline-Werkzeugs (unter 12 % Last in drei Proben zu 5 s, kein anderer Engine-Prozess; gemessene Fremdlast im Lauf 3,9 bis 9,3 %), echtes Audio über OpenAL Soft mit Wave-Gerät (der Mischthread `sound` läuft), Seed 731, Iron Chorus, der Soundtrack läuft mit. **Alt** = die Audiodateien von `c749ba1` (Auswahlregel, Klangregister mit `max_voices` 4, vier Komponenten, Kollektionen), **neu** = `e14c5e8`; beide mit derselben Probe, die im alten Stand Nullen für die fehlenden Zähler liest (nur CPU und Zeiten zählen). Je vier Läufe, **abwechselnd** (alt, neu, neu, alt, alt, neu, neu, alt), acht von neun Läufen angenommen (einer wegen eines fehlenden `fdinfo`-Nachweises abgelehnt und wiederholt).
* **Messweise:** CPU je Thread aus `/proc` (0,5-s-Proben, Summe der Zuwächse), Phasen aus der Wanduhrzeit der Probe, Bildzeiten aus den `RR_PERF`-Fenstern, die **ganz** in der Phase liegen (kurze Phasen haben keins: `NOT MEASURED`, nichts wird vom Nachbarn geliehen). „Getrennt“ heißt nur: die Bereiche [min..max] der vier Läufe überlappen nicht.

| ganze Probe (44 s, vier Läufe je Stand, Median [min..max]) | alt | neu | getrennt? |
|---|---|---|---|
| Mischthread `sound` (Kerne) | 0,047 [0,044..0,049] | 0,046 [0,045..0,049] | nein |
| Hauptthread `Main` (Kerne) | 0,967 [0,931..0,968] | 0,967 [0,964..0,967] | nein |
| ganzer Prozess (Kerne) | 1,033 [0,992..1,038] | 1,031 [1,029..1,035] | nein |
| **Audio-Schritt je Physikschritt (ms)** | 0,442 [0,430..0,460] | 0,483 [0,450..0,517] | nein (knapp) |
| Bilder je Sekunde | 97,1 [94,5..103,9] | 100,4 [96,5..102,7] | nein |
| Bildzeit Median (ms) | 9,95 [9,54..11,13] | 10,31 [10,05..10,46] | nein |
| Bildzeit p95 (ms, Median der Fenster) | 14,83 [13,72..15,31] | 14,79 [14,42..14,96] | nein |
| Bildzeit p99 (ms, Median der Fenster) | 17,41 [15,84..18,33] | 17,04 [16,83..17,28] | nein |
| größte Bildzeit (ms) | 26,6 [23,6..56,2] | 24,7 [22,2..26,8] | nein |

* **Was daraus folgt:** Der Hauptthread ist in beiden Ständen mit 0,97 Kernen ausgelastet und bestimmt die Bildrate (rund 100 fps); der Mischthread braucht rund 4,7 % eines Kerns. Im Mischthread, im Hauptthread, in der Bildrate und in den Bildzeiten ist **kein Unterschied zwischen alt und neu vom Streubereich zu trennen**; der eine große Ausreißer (56 ms, ein Bild in `old_r2`, Phase weave) liegt im alten Stand.
* **Der Audio-Schritt** (`update_ms`, alle Audiomodule eines Physikschritts) ist im neuen Stand im Median um **0,04 ms höher** (+9 %); je Phase (alt → neu): grid 0,495 → 0,547, streams 0,487 → 0,580, weave 0,445 → 0,475, burst 0,431 → 0,388, empty 0,266 → 0,266 ms. In den drei dichten Phasen liegt der neue Stand einheitlich höher (0,03 bis 0,09 ms), in jeder Phase überlappen sich die Bereiche der vier Läufe. Das ist plausibel echt (mehr Kandidaten, Überblendungen, bis zu sechs statt vier Stimmen), mit vier Läufen je Stand aber nicht gesichert. Als Last: 0,04 ms × 60 Schritte je Sekunde = 2,5 ms je Sekunde, rund 0,25 % eines Kerns, bei 100 fps etwa 0,025 ms je Bild.
* **Bildzeiten je Phase:** nur in `streams` (zwei Fenster je Lauf) und `weave` (eins) vorhanden, dort ebenfalls nicht zu trennen; in `grid` und `empty` gibt es kein ganzes 5-s-Fenster (`NOT MEASURED`), in `burst` nur in zwei von vier Läufen je Stand (der dortige Unterschied in der Bildrate, 119,6 → 130,1 fps, beruht auf zwei Fenstern je Stand und wird nicht benutzt).
* **Warum 0,44 bis 0,48 ms und nicht 0,2 ms wie oben:** im Aufbau der Serie (Baseline-Schalter mit `devtools`, vsync aus, Wave-Gerät, Soundtrack an) kostet der Audio-Schritt in beiden Ständen mehr als im Aufbau von `audio-smoke`; die Ursache ist nicht untersucht (`NOT MEASURED`). Verglichen wird nur innerhalb des Aufbaus.
* **Grenzen:** Debug-Engine, keine Release-Engine (`NOT MEASURED`); eine Maschine, ein Treiberstand; vier Läufe je Stand.

## 8. Überlast (dokumentiert)

| Lage | Verhalten | Beleg |
|---|---|---|
| Mehr Rivalen in Hörweite als Stimmen (elf, Startaufstellung, Rudel) | die vier lautesten (bei Rivalen unter 12 m: die vier lautesten davon) haben eine Stimme, der Rest ist still; in der Startaufstellung tragen die vier 53 % des hörbaren Pegels, im Burst 43 % | §7.3, `level_carried` |
| Die Kategorie `sfx` ist voll (20) | verdrängt wird die Stimme mit der **niedrigsten Priorität**: ein Rivale (30), nie eine Spielerschicht (100); der verdrängte Rivale fordert nach 0,25 s neu an, nicht in jedem Bild; sobald Platz ist, kommt er von selbst zurück | Test mit dem echten Dienst, 40 Füller |
| Gesamtgrenze 33 | wie bisher: Verdrängen nach Priorität, sonst Ablehnung, gezählt in `denied` | `voices.lua`, S4-14 |
| Alle sechs Rivalenstimmen belegt, ein Neuer kommt | der am weitesten ausgeblendete Abgänger endet sofort, der Neue startet im selben Bild | Test (fünf Ankünfte nacheinander, nie mehr als sechs) |
| Koop (zwei Menschen, zehn Rivalen) | vier Schichten + vier Rivalen (+ zwei Reserve) bleiben unter derselben Überlast erhalten | Test |

**Globale Limits:** keine Änderung nötig. Verwaltet höchstens 33 plus höchstens 4 direkte Aufrufer ergibt 37 von 48 Instanzen; das 12-Fahrer-Rennen erreichte 20 verwaltete Stimmen, der Stresstest 16. Die Warnung der Kapazität `sound.max_sound_data` (112 von 128) ändert sich nicht (keine neue Klangdatei), die Zahl der Klangkomponenten wächst um zwei je Rennwelt (die zwei Reservestimmen: `a_engine_opponent_0_4/5.sound`; in `main.collection` von Iron Chorus 137 statt 135 Klangkomponenten, gezählt, von 192 erlaubten; die vier anderen Rennwelten je +2). `game.project` ist unverändert; es gibt **keine** vorzubereitende Freigabe.

## 9. Was nicht behauptet wird / Risiken

* **Nichts gehört (von mir); der Inhaber hat die Hörproben am 2026-11-24 vorläufig freigegeben („hör proben sind erstmal freigegeben“).** Ob vier laute Rivalen mit weichen Kanten „nachvollziehbar“ klingen, ob die Ausblendzeiten (0,15 s / 0,25 s) und der Halte-Bonus passen, ist Sache der Hörprobe des Inhabers; Hörproben (nicht eingecheckt, `build/` ist nicht im Repository): `build/audio-evidence-s415-listen/spatial-field-before.wav` (die Regel bis S4-15) und `spatial-field-after.wav` (der neue Stand), je 44 s, Stereo, **beide um +20 dB angehoben** (die Rivalen sind leise ausgelegt), für Kopfhörer: das Kart steht, die elf Rivalen laufen so wie im Stresstest (Block, Bahnen, Pärchen, Burst, leer). Es ist ein Modell der Rivalen allein (kein Mischer der Engine, kein Spielermotor, keine Musik), gerendert von `tools/audio_pipeline/spatial_reference.py --scene field`. Gehört wird: tauschen die Stimmen unauffälliger? klingt der Burst (elf auf einmal) in Ordnung? Der Pegel der Rivalen ist seit S4-13 unverändert.
* **Fernes Feld:** Rivalen jenseits 34 m sind still (die Abstandskurve ist bei 42 m null); ein „Rauschen des Feldes“ gibt es nicht und kommt auch nicht aus diesem Paket.
* **Viele unmittelbare Gegner:** sind mehr als vier näher als 12 m, bekommen nur die vier lautesten eine Stimme; das ist die Grenze der Stimmenzahl, kein Fehler.
* **Kosten nur im Aufbau der Serie gemessen:** Debug-Engine, vier Läufe je Stand, der Audio-Schritt (+0,04 ms) liegt im Streubereich; die Release-Engine und eine zweite Maschine sind nicht gemessen (`NOT MEASURED`).
* **Das echte Feld ist dünn:** die Parameter sind am verdichteten Feld gewählt (echte Kinematik, künstliche Dichte) und am Stresstest mit skriptgesteuerten Rivalen geprüft; wie eng Menschen im Rennen fahren, ist nicht gemessen (`NOT MEASURED`, keine Daten menschlicher Rudel).
* **Rewind-Wiedergabe:** nutzt dasselbe `engine.lua`; ihr Audio-Zustand ist nicht instrumentiert (`game/core/rewind` ist eingefroren), bewiesen ist die Funktion der Schleifen aus S4-14.
* **Die Zähler `AUDIO_FIELD`** laufen nur in der Entwicklung (`racing.audio_debug=1`), der Stresstest nur mit `racing.field_probe=stress`; im Release ändert sich nur das Verhalten der Auswahl.

## 10. Befehle und Rollback

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_field tests.test_voice_protocol tests.test_audio_pipeline   # Modell, Aufzeichnung, Auswertung, Vertrag
# die Tabelle von §6: das Lua-Global `FIELD_SWEEP=true` vor `require 'tests.audio_field_relevance'` setzen (`FIELD_TRACE=true` druckt die Bilder ohne Stimme für einen unmittelbaren Gegner)
RIFF_FIELD_PROBE=1 RIFF_AUDIO_EVIDENCE=build/audio-evidence-s415-field ./tools/defold audio-smoke --mode fixture   # der Stresstest der echten Engine
.cache/ui-qa/bin/python tools/audio_pipeline/field_stress.py build/audio-evidence-s415-field/fixture-headliner-music0.log   # Auswertung gegen die Grenzen
RIFF_AUDIO_EVIDENCE=build/audio-evidence-s415-race ./tools/defold audio-smoke   # das 12-Fahrer-Rennen mit den AUDIO_FIELD-Zählern
.cache/ui-qa/bin/python tools/audio_pipeline/field_cost.py run --old DIR_ALT/game.projectc --new DIR_NEU/game.projectc --out build/s415-cost/serie --reps 4   # die ruhige Kostenserie (§7.6); je ein Bau pro Stand, nur game.projectc/.arci/.arcd/.dmanifest kopieren
.cache/ui-qa/bin/python tools/audio_pipeline/field_cost.py report --out build/s415-cost/serie   # Tabelle alt gegen neu
.cache/ui-qa/bin/python tools/audio_pipeline/spatial_reference.py build/audio-evidence-s415-listen --scene field --name after --gain-db 20   # Hörprobe (S4-13-Werkzeug); "before": --engine <alte engine.lua>
```

**Rollback:** `git revert` der S4-15-Commits stellt die alte Auswahl (nächste vier nach Abstand, harter Start und Stopp), `max_voices` 4 und die generierten Komponenten her. Kein Spielstand, keine Asset- und keine Konfigurationsdatei und kein `game.project` sind berührt.

## 11. S4-30 — CHASE: Duell-Mix und Anti-Pumping (die Mischsicht)

Stand 2026-11-27. Die Herleitung, die Zahlen der Entprellung und die Messungen in der Engine stehen in `09-adaptive-music.md` §12; hier steht, **wie der Pegel der Musik entsteht**, wie sich der Duell-Mix zu den anderen Absenkungen verhält und was an den Motoren und Reifen unverändert bleibt. Berührt: `game/core/audio/chase_mix.lua` (neu), `music.lua`, `music_player.lua`. **Nicht berührt:** `engine.lua` und `field.lua` (S4-15, §1 bis §10 oben gelten unverändert), `tyres.lua`, `listener.lua`, jede Gameplay-Datei, `game.project`. Nichts gehört.

**Vorbedingung S4-34** (dynamische Mix-Prioritäten) ist nicht umgesetzt; dieses Paket nutzt das vorhandene Mixing, wie der Auftrag es erlaubt (die zwei Ducks der Musik), und führt **keinen Compressor und keinen Limiter** ein. Die Regel „das tiefere gewinnt“ gilt nur für die zwei Ducks der Musikstimmen; S4-34 darf sie in seine Prioritätsauflösung aufnehmen (`chase_mix.target(name, chase)` und `music_player.level(state)` sind die Nahtstellen).

### 11.1 Wie der Pegel einer Musikstimme entsteht

`handle.gain = cue.gain × weight × mix × energy × min(duck, chase) × sting_duck` (`music_player.lua`, `level(state)`): `mix` die Einstellung (0 oder 1), `energy` die dynamische Musik (+0,5/+1 dB, Zeitkonstante 0,4 s), **`duck` der Ereignis-Duck** (−3 dB, 0,12 s: Boxenstopp, Intro, Zählung, Los, letzte Runde, Ergebnis, Hinweis einer Gefahr), **`chase` der Duell-Mix** (−2,5 oder −1,5 dB, Attack 0,6 s, Release 1,5 s, Deckel 1,6 / 0,7 dB/s), `sting_duck` der Stinger (−3 dB). Vor S4-30 stand dort `duck` allein.

| Lage | Duell-Mix | Ereignis-Duck | die Musik gegen die ungesenkte (dB) | Beleg |
|---|---:|---:|---:|---|
| Rennen ohne Duell | 0 | 0 | 0 | Test, Engine |
| Duell (`CHASE`) | −2,5 | 0 | **−2,5** | Test (fünf Strecken), Engine |
| Duell und Boxenstopp (`pit_service`) | −2,5 | −3 | **−3,0** (das tiefere, nicht −5,5) | Test |
| Duell und kurzer Duck (Zählung, Hinweis) | −2,5 | −3 für die Dauer | −3,0, danach wieder −2,5 | Test |
| letzte Runde ohne Duell | 0 | 0 | 0 (+1 dB Energie mit `audio.dynamic_music`) | Test, Engine |
| letzte Runde mit Duell | −1,5 | 0 | **−1,5** (mit der Energie −0,5 gegen das Rennstück ohne Duell) | Test, Engine |
| Kreuzblende zur letzten Runde mitten im Duell | −2,5 → −1,5 mit höchstens 0,7 dB/s | 0 | beide Stimmen der Blende unter **demselben** Mix, die Quadrate der Gewichte summieren sich zu 1 | Test, Engine |
| Pause des Rennens | steht | steht | die Musik steht, danach geht der Mix von dort weiter | Test, Engine |
| Neustart in einem Duell | lässt los (höchstens 0,7 dB/s) | 0 | die ausblendende Stimme springt nicht | Test |
| Flagge, Ergebnismusik | Ziel 0 | – | gleitet nach 0 (der Modus ist `results`) | Test |
| Riff-Rewind-Wiedergabe, Menü | Ziel 0 | – | 0 | Test |

### 11.2 Motoren und Reifen

**Unverändert.** Die Stimmen der Rivalen (S4-15: eine Stimme für jeden Rivalen unter 12 m vor allen anderen, weiche Kanten 0,15 s und 0,25 s, der Spieler nie verdrängt) und die Reifenschichten des Spielers (S4-17) haben keinen neuen Gain. Gegen die Musik ist jeder Motor und jeder Reifen im Duell um die Tiefe **näher**: +2,5 dB (letzte Runde +1,5 dB). Das ist eine Rechnung über den Gain, **keine Messung des Mixes im Ohr oder am Ausgang** (die Aufnahmen sind nur die Musik, siehe §11.3).

### 11.3 Messbedingungen

Defold 1.14.1 (Debug-Engine), Vulkan auf der Radeon 890M, 1280 × 720, Bildschirm entsperrt, `racing.audio_music_only=1` (die Aufnahme **ist** der Soundtrack: OpenAL Soft `wave`, nichts erreicht die Lautsprecher), K-gewichtet nach BS.1770, ungegatet, Fenster 400 ms alle 100 ms; ein Paar = dasselbe Skript `racing.music_script` einmal mit `racing.music_chase=off` (A) und einmal ohne (B), dieselbe Musik vom selben Start; die Differenz B − A, auf die ersten 25 s ausgerichtet, ist der Gain, den die Engine angewandt hat. Die Zahlen: `09-adaptive-music.md` §12.5.

## 12. S4-33 — Gruppen, Routing und Pegelhierarchie (die Mischsicht)

Stand 2026-11-27. Die Herleitung, die Karte aller 134 Laufzeit-Klänge, der Vertrag der Gruppensteuerung und die Nachweise stehen in `audio-bus-map.md`; hier steht, **wo** der Pegel eines Klangs entsteht und wie die Ebenen zusammenhängen.

**Drei Ebenen, drei Besitzer.** (1) **Gruppen** (`master`, `music`, `sfx`, `ambience`, `ui`): die fünf Regler der Einstellungen, der Ort der Spieler-Einstellung; Standard überall 1. (2) **Stimmen**: Registry-Gain, Streuung, Aufrufpegel und die Dynamik der Module (Gas, Abstand, Rauch, Zone, Duck, Duell-Mix, Energie): der Ort, an dem das Spiel mischt; S4-15, S4-30 und S4-34 arbeiten hier. (3) **Busse** (`engines`, `tires`, `collision`, `kart`, `pit`, `cues`, `crowd`, `environment`, `ui`, `music`): **Namen** der Familien in der Registry (`bus`); der Bus bestimmt die Gruppe, er hat keinen Pegel und keinen Zustand.
Es gibt **keine neue native Gruppe** (Defold-Gruppen sind flach; kein Verbraucher braucht eine; `audio-bus-map.md` §3).

**Was sich im Mix ändert:** bei Standardwerten **nichts**. Die vier Jubel-Einzelklänge (Start, letzte Runde, Ziel, Podium) klingen in `ambience` statt `sfx`, wie der Regler AMBIENCE („crowd sounds“) es sagt; ihr Stimmenbudget bleibt `sfx`. Die Grenzen der Kategorien (20 / 11 / 3 / 3, Summe 33, §3) sind unverändert.

**Pegel je Bus im Rennen** (Iron Chorus, zwölf Fahrer, 130 s, je ein Lauf mit nur diesem Bus; Messbedingungen `audio-bus-map.md` §6.3):

| Bus | Gruppe | mittlere Lautheit (LUFS) | lauteste 3 s (LUFS) | lauteste 0,4 s (LUFS) | Spitze (dBFS) | Anteil an der Energie der Summe | gegen den Soundtrack (dB) |
|---|---|---:|---:|---:|---:|---:|---:|
| `music` | `music` | −23,2 | −21,8 | −20,4 | −8,2 | 78,8 % | 0 |
| `engines` | `sfx` | −32,5 | −30,7 | −29,1 | −21,5 | 9,3 % | −9,3 |
| `tires` | `sfx` | −34,9 | −27,5 | −26,0 | −18,0 | 5,3 % | −11,7 |
| `collision` | `sfx` | −63,4 | −47,2 | −38,6 | −21,6 | 0,0 % | −40,2 |
| `kart` | `sfx` | −35,8 | −30,0 | −26,0 | −15,7 | 4,3 % | −12,6 |
| `cues` | `sfx` | −45,7 | −36,2 | −27,6 | −18,9 | 0,4 % | −22,5 |
| `crowd` | `ambience` | −42,2 | −36,1 | −33,7 | −26,7 | 1,0 % | −19,0 |
| `environment` | `ambience` | −43,0 | −37,7 | −36,1 | −25,3 | 0,8 % | −19,8 |
| **alles zusammen** (ein Lauf) | | **−22,1** | −20,7 | −19,2 | −7,3 | | |

Gelesen (Zahlen aus **einem** Rennen, kein Hörurteil):

* Der **Soundtrack** liegt bei −23,2 LUFS und trägt 78,8 % der Energie der Summe; alle Effekt-Busse zusammen tragen 21,2 %. Der lauteste Effekt-Bus ist `engines` mit −32,5 LUFS (−9,3 dB gegen die Musik), der leiseste `collision` mit −63,4 LUFS (−40,2 dB).
* Reihenfolge nach **mittlerer** Lautheit: `music` (−23,2) > `engines` (−32,5) > `tires` (−34,9) > `kart` (−35,8) > `crowd` (−42,2) > `environment` (−43,0) > `cues` (−45,7) > `collision` (−63,4).
* Reihenfolge nach der **lautesten 0,4 s**: `music` (−20,4) > `kart` (−26,0) > `tires` (−26,0) > `cues` (−27,6) > `engines` (−29,1) > `crowd` (−33,7) > `environment` (−36,1) > `collision` (−38,6). Ereignis-Busse (`cues`, `collision`, `kart`, `tires`) sind im Mittel leise und in ihren Spitzen deutlich lauter: ihr Mittel sagt wenig über ihre Wirkung.
* **Reifen gegen Motor:** im Mittel liegen die Reifen 11,7 dB unter der Musik, der Motor 9,3 dB; in der lautesten 3 s liegen die Reifen bei −27,5 LUFS, der Motor bei −30,7 LUFS (**Reifen 3,2 dB lauter als der Motor**). Das ist der offene Punkt aus `06-tires-and-physics-sfx.md` §17.6 („das Quietschen bleibt auf seinem Sprint-3-Pegel“) in Zahlen; ob es so klingen soll, ist Hörsache.
* **Kollision:** in diesen 125 s ist der Bus im Mittel praktisch still (−63,4 LUFS), seine lauteste 0,4 s liegt bei −38,6 LUFS, **18,2 dB unter der lautesten 0,4 s der Musik** und 9,5 dB unter der des Motors; der Rennstart des KI-Feldes hat wenig Kontakt. Aussagen über die Wirkung eines Aufpralls braucht ein Lauf mit Kontakt (S4-19 hat die Pegel der Klassen gegeneinander abgestimmt, `contact`-Probe).
* Die **Summe** der Solo-Läufe (−22,2 LUFS) und der Lauf mit allem (−22,1 LUFS) liegen 0,1 dB auseinander: die Busse addieren sich als Energie (unkorreliert); ein Lauf mit nur einem Bus gibt anderen Stimmen keine Plätze, Rennverlauf und Stimmenvergabe sind nicht Bild für Bild gleich.
* **Wiederholungen:** bei `music` und `crowd` schloss der erste Versuch nach 601 s nicht ab (das Spielfenster erreichte das Ende des Benchmarks nicht; Ursache nicht untersucht; derselbe Hänger traf den ersten Versuch von AB-07, §7.3); beide wurden einmal wiederholt und liefen durch. Die Zahlen sind aus den abgeschlossenen Läufen.

Der statische Pegel der Klänge innerhalb eines Busses (Datei + Registry-Gain) steht in `audio-bus-map.csv` (Spalte `level_db`). **Dieses Paket stellt keinen Pegel um**: die Reihenfolge ist gemessen, ob sie so klingen soll, entscheidet die Hörprobe des Inhabers; **S4-34** (dynamische Prioritäten, Peak-Schutz) setzt auf diesen Zahlen auf.

**Vorbedingung für S4-34 / S4-35:** die Gruppensteuerung ist verlässlich (Stresstest: 3 117 188 Prüfungen gegen ein Modell, 39 Phasen in der echten Engine: −6,02 dB je Halbierung, Master multipliziert, Reset und Sturm ohne Rest). Ein Regler je Bus wäre eine Zeile in `tools/audio_pipeline/buses.py`; die Entscheidung liegt bei S4-35.

## 13. S4-34 — Mix-Prioritäten, Ducks und Peak-Schutz

Stand 2026-11-27, Branch `feat/sprint4-audio-forge`, Basis `HEAD` `87a8bcf9` (S4-33). Paket S4-34 (Teilbereich G, Mix und Barrierefreiheit). Berührt: `game/core/audio/mix_plan.lua` (neu, rein), `music.lua` (die Ducks), `ambience.lua` (eine Zeile: die Ursache einer Gefahren-Warnung), Entwicklungswerkzeug (`mix_check.py`, drei Aufnahmemodi in `world_mix.py`), Tests. **Nicht berührt:** `game.project`, jede Datei der Oberfläche, `engine.lua`, `tyres.lua`, `pit.lua`, `chase_mix.lua`, die Registry, jeder Pegel einer Datei, jede Gameplay-Datei. Nichts gehört: jede Zahl unten ist eine Messung, kein Hörurteil.

### 13.1 Kurzfassung

1. **Befund** (§13.3, echte Engine 1.14.1): (a) **Im Boxenstopp standen die Metallaktionen 9 bis 11 LU unter der Musik** (Median −10,1 LU), ihre Spitzen auf der Höhe der Musikspitzen (+0,4 dB), der zweite Schlag 6 dB darunter: „verständlich“ war nicht erreicht. (b) **Die Musik pumpte:** das Spiel fordert in einem Rennen von 525 s **105 Ducks** an (99 Warnungen vor Gefahren, 6 Ereignisse), im Mittel alle 1,63 s, in Salven bis zu zehn: **10,0 Absenkungen je Minute** um 3 dB, in 11,8 % der Zeit lag die Musik mehr als 1 dB unter ihrem Pegel, ihr Gain bewegte sich mit bis zu 28 dB/s. (c) Spitzen, Mono, Ermüdung, Sprünge und das Stimmenbudget waren **in Ordnung** und blieben es (§13.5).
2. **Änderung:** ein **Mix-Plan** (`mix_plan.lua`): jede Ursache, die die Musik absenkt, hat Tiefe, Priorität, Anstieg, Abfall und Haltezeit; die **tiefste** Ursache gewinnt (sie addieren sich nie), ein Gleichstand geht an die höhere Priorität, die Glättung gehört der Ursache, die jetzt tiefer ist (Weg nach unten) bzw. die den Pegel hielt (Weg nach oben). **Pit −6 dB** (war −3, Anstieg 0,25 s, Abfall 1,0 s); **Gefahren-Warnung −1,5 dB** (war −3, Anstieg 0,3 s, Abfall 1,5 s, **Haltezeit 2 s: eine Salve ist eine Absenkung**); **Ereignis −3 dB mit 0,12 s wie bisher** (Zählung, Los, letzte Runde, Ergebnis, Rennintro). Der Duell-Mix (S4-30), die Energie, der Stinger und alle Effekte sind unverändert.
3. **Gemessen** (§13.5, je ein Lauf vor und nach, derselbe Aufbau): **Pit** Median −10,1 → **−7,4 LU**, Spitzen +0,4 → **+2,8 dB** gegen die Musik; **langes Rennen** (12 Fahrer, 540 s) Absenkungen 10,0 → **2,8 je Minute** (das Modell auf dem aufgezeichneten Strom sagte 11,5 → 2,6), mittlere Absenkung −0,32 → −0,55 dB, Spitze −5,5 → −5,7 dBFS, **0 Clips**, Mono-Verlust −0,4 LU, die Steigung der Lautheit und der Lautheitsumfang unverändert.
4. **Peak-Schutz:** **kein Begrenzer, kein Kompressor, keine neue Engine-Funktion.** In vier Aufnahmen der schlimmsten Momente (langes Rennen, dichtes Feld, Ereignis-Show, Boxenstopp) ist die größte Spitze **−5,5 dBFS**, kein Clip: **mindestens 5,5 dB Luft**. Ein Regelkreis über `sound.get_peak` käme der Spitze immer hinterher und würde Pegel bewegen, wo nichts zu schützen ist (§13.6).
5. **Gefunden und behoben:** die **Befehlswarteschlange des Koordinators verlor in LuaJIT Argumente hinter einem `nil`-Loch** (`#{0.6,nil,nil,"telegraph"}` ist 1): die Ursache einer Anforderung kam in der Engine nie an, der Test in Standard-Lua lief. Seit dem Fix reist die Argumentzahl mit; die LuaJIT-Spur des Tests fängt den Fehler (Probe ohne den Fix: rot).
6. **Offen:** **die A/B-Hörprobe ist Ihre** (§13.7: vier Dateien, ein Schalter); die Tiefe des Pit-Ducks ist eine Konstante, die Sie nach dem Hören verstellen können (§13.4); Reifen gegen Motor (S4-33: die Reifen in der lautesten 3 s 3,2 dB über dem Motor) habe ich **nicht** angefasst.

### 13.2 Die Mixzustände und was sie mit dem Mix tun (VERIFIED, Code und Engine)

Der Mix hat zwei Ebenen. **Die Musik** ist die einzige Quelle, deren Gain das Spiel dynamisch bewegt, um anderes hörbar zu machen: sie trägt in einem Rennen 78,8 % der Energie, jeder Effekt-Bus liegt mindestens 9 dB darunter (`audio-bus-map.md` §6.3). **Die Effekte** (Motor, Reifen, Kollision, Pit, Publikum, Umgebung) haben ihre eigene Dynamik (Gas, Abstand, Rauch, Zone) und werden **nicht** gegeneinander abgesenkt: es gibt nichts, was ein Absenken der Effekte gegen Effekte hörbar machte.

| Mixzustand | Quelle (wer ihn erkennt) | die Musik | Glättung | Besitzer |
|---|---|---:|---|---|
| **Normal** (`PRE_RACE`, `RACE`) | der Plan der Musikzustände (S4-28) | 0 dB | – | – |
| **CHASE** (ein Duell) | `music_state.lua`, `chase_mix.lua` (S4-30) | −2,5 dB (letzte Runde −1,5) | Anstieg 0,6 s, Abfall 1,5 s, Steigung höchstens 1,6 / 0,7 dB/s | `chase_mix.lua`, unverändert |
| **FINAL_LAP** | der Plan, `feedback.lua` | 0 dB und **+1 dB Energie** (0,4 s); der Cue ist stärker (S4-29, Iron Chorus +3,7 dB gemessen); ein Duell darin −1,5 dB | Energie 0,4 s; die Überblendung gleichstark (S4-29) | `music.lua`, unverändert |
| **Ereignis** (Zählung, Los, letzte Runde, Ergebnis, Rennintro) | `feedback.lua`, `session.lua` | **−3 dB** für die Dauer der Anforderung | **0,12 s** beide Wege, **wie bisher** | `mix_plan.lua` (Ursache `event`) |
| **FINISH / RESULTS / VICTORY** | der Plan, `feedback.lua` | Ereignis-Duck 0,8 s, dann der Ergebnis-Cue (1,5 s Überblendung), Stinger mit −3 dB Duck (S4-31) | wie die Cues | `music.lua`, `moments.lua`, unverändert |
| **Pit** (der Mensch im Service) | `pit.lua` (`pit_service`) | **−6 dB** (war −3) | Anstieg **0,25 s**, Abfall **1,0 s** (war 0,12 s) | `mix_plan.lua` (Ursache `pit`) |
| **Gefahren-Warnung** | `ambience.lua` | **−1,5 dB** (war −3) | Anstieg **0,3 s**, Abfall **1,5 s**, **Haltezeit 2 s** (war 0,12 s, keine) | `mix_plan.lua` (Ursache `telegraph`) |

**Priorität bei Gleichzeitigkeit** (§13.4): die **tiefste** Ursache setzt den Pegel; Pit −6 gewinnt über Ereignis −3, Warnung −1,5, Duell −2,5; ein Ereignis (−3) gewinnt über Duell und Warnung; die Warnung (−1,5) verschwindet unter einem Duell (−2,5): in einem Duell pumpt die Musik nicht mehr durch Warnungen. Nichts addiert sich (die Ducks und der Duell-Mix gehen als **tieferer von beiden** in `music_player.lua level(state)`).

### 13.3 Befunde

| Nr. | Befund | Beleg (VERIFIED) |
|---|---|---|
| B-01 | **Pit: die Metallaktionen standen unter der Musik.** Mit dem Duck von −3 dB: Lautheit der sechs Aktionen eines Services −10,1 LU gegen die Musik im selben Fenster (Spanne −11,3 bis −9,3), Spitzen +0,4 dB gegen die Spitzen der Musik (Spanne −6,2 bis +0,9). Das Register gibt den Pit-Klängen −37 bis −28 dB (statisch, `audio-bus-map.csv`), die Musik liegt im Rennen bei −23 LUFS | Aufnahmen `pit_full`, `pit_pit`, `pit_music` (derselbe Stopp, drei Läufe: alles, nur Pit, nur Musik), `mix_check.py pit` |
| B-02 | **Gefahren-Warnungen pumpen die Musik.** `ambience.lua` fordert bei jeder Ankündigung einer Gefahr einen Duck von 0,6 s: 99 in einem Rennen von 525 s, Median der Abstände 1,63 s, 63 davon höchstens 2 s nach dem vorigen, 22 Salven (bis zu zehn). Mit −3 dB und 0,12 s ist jede ein Absenken und Zurückkommen von rund 0,9 s: 10,0 Absenkungen durch −1 dB je Minute, der Gain bis 28 dB/s steil (die Musik selbst bewegt sich im Median mit 0,74 dB/s, S4-30) | Aufnahme `long_full` (`MUSIC_DUCK` und `MUSIC_MIX` des Entwicklerschreibers), `tests/fixtures/music_duck_engine_1_14_1.csv` |
| B-03 | Der Sprung der Lautheit in der letzten Runde (+3,7 dB der Musik allein) ist **der stärkere Final-Lap-Cue von S4-29** (Iron Chorus: `iron_chorus_final_lap`, Trimm +0,8 dB, dazu +1 dB Energie), kein Fehler des Mixes | `10-mixing.md` §11, `09-adaptive-music.md`; Aufnahme `long_music` |
| B-04 | **Spitzen, Mono, Ermüdung, Sprünge: in Ordnung** (§13.5): größte Spitze −5,5 dBFS, 0 Clips, der Mono-Verlust der Faltung −0,4 LU, keine negative Korrelation, die Lautheit steigt über das Rennen um 0,38 dB je Minute (die letzte Runde, B-03), der Lautheitsumfang 4,8 LU | `mix_check.py analyze` der Aufnahmen |
| B-05 | **Das Stimmenbudget hat bei zwölf Fahrern Platz:** Spitze 22 von 33 im langen Rennen, 18 im dichten Feld (`sfx` 15 von 20, `ambience` 7 von 11), 16 in der Ereignis-Show; **0 Ablehnungen** durch volle Kategorien, zwei durch `same_sound:jump` in 525 s (der Cooldown eines Einmalklangs) | `AUDIO_DEBUG`, `FIELD_PROBE TOTAL` |
| B-06 | **Die Befehlswarteschlange verlor Argumente in LuaJIT** (siehe 13.1 Punkt 5): jede Anforderung `music_hook("duck", {seconds=.6, cause=...})` kam ohne Ursache an; mit `#` eines Arrays mit Lücke (`{0.6, nil, nil, "x"}` ist 1) wäre dasselbe jedem späteren Hook passiert, der ein Argument hinter einem `nil` trägt | `music.lua` (Warteschlange), `tests/mix_plan.lua`: die Spur `luajit -joff` |

### 13.4 Die Prioritätsauflösung (`mix_plan.lua`)

| Ursache | Priorität | Tiefe | Anstieg (τ) | Abfall (τ) | Haltezeit | Wer fordert sie an |
|---|---:|---:|---:|---:|---:|---|
| `pit` | 5 | **−6 dB** | 0,25 s | 1,0 s | 0 | `pit.lua`: Grund `pit_service`, solange der Mensch im Service ist |
| `event` | 3 | −3 dB | 0,12 s | 0,12 s | 0 | Zählung 0,3 s, Los 0,6 s, letzte Runde 0,6 s, Ergebnis 0,8 s, Rennintro (Grund `race_intro`), jeder andere Grund |
| `telegraph` | 2 | **−1,5 dB** | 0,3 s | 1,5 s | **2 s** | `ambience.lua`: Ankündigung einer Gefahr (0,6 s + 2 s Halt) |

* **Regel:** Ziel = die tiefste aktive Ursache; Gleichstand ⇒ höhere Priorität. Der Gain folgt dem Ziel in dB mit einem Pol erster Ordnung: **fällt** er, mit dem Anstieg der Ursache, die jetzt am tiefsten ist; **steigt** er, mit dem Abfall der Ursache, die den Pegel hielt (ein Pit-Stopp, der unter einer Warnung endet, geht mit dem Abfall des Pits: 1,0 s). Eine Anforderung auf Zeit lebt ihre Sekunden **plus die Haltezeit**: eine Salve von Warnungen im Abstand von weniger als 2,6 s ist **eine** Absenkung.
* **Warum diese Zahlen** (Daten, nicht Geschmack): *Pit −6 dB:* der Pegelunterschied zum Duck von −3 dB ist exakt 3 dB, gemessen 2,7 LU im Median; die Spitzen der Aktionen kommen **über** die der Musik. Tiefer hieße −4,4 LU bei −9 dB und −1,4 LU bei −12 dB (**gerechnet**, nicht gemessen: der Gain der Musik ist linear, eine Absenkung um 3 dB ist 3 dB Abstand mehr); wie tief eine Musik in einem Service fallen darf, ist Geschmack: **die Tiefe ist eine Zahl** (`mix_plan.lua`, `CAUSES.pit.depth`). *Warnung −1,5 dB:* das Modell auf dem aufgezeichneten Strom (`tests/mix_plan.lua`, `MIX_SWEEP=true`) zeigt den Tausch: Haltezeit und Tiefe bestimmen, ob die Musik oft kurz oder selten lang gesenkt wird; bei Tiefe −1,5 dB, Halt 2 s fällt die Zahl der Absenkungen von 11,5 auf 2,6 je Minute, die mittlere Absenkung wächst von −0,33 auf −0,56 dB, die Tiefe halbiert sich, die Flanken sind höchstens 5 dB/s abwärts und 1 dB/s aufwärts (die Musik bewegt sich selbst im Median mit 0,74, im 90. Perzentil mit 1,65 dB/s).
* **Entwicklerschalter** (nur Debug-Builds, inert im Release): `racing.mix_priority=off` rechnet **die Regel vor S4-34** (jeder Duck −3 dB mit 0,12 s, die Warnung ein gewöhnliches Ereignis, der Pit −3 dB): im selben Build für A/B. Das Verhalten ohne Schalter ist der Plan.

### 13.5 Nachweise (VERIFIED)

Messbedingungen: Defold 1.14.1 (Debug-Engine), Vulkan auf der Radeon 890M, 1280 × 720, Bildschirm entsperrt, Aufnahme des `wave`-Backends von OpenAL Soft (die genaue Geräte-Mischung, nichts erreicht die Lautsprecher), Iron Chorus, Seed 731, K-Gewichtung nach BS.1770 (`kweight.py`), `tools/audio_pipeline/mix_check.py`. „Vorher“ ist derselbe Aufbau mit dem Stand von S4-33 (plus den Schreibern für Entwickler), „nachher“ der Stand dieses Pakets; die Läufe sind deterministisch bis auf Ladezeiten.

**Der Boxenstopp** (qa-Fixture `pitstop`, ein Service mit Mannschaft; drei Aufnahmen je Stand: alles, nur Pit, nur Musik; Fenster je Aktion: Beginn −0,12 s bis Ende der Datei +0,05 s; LU = K-gewichtete Lautheit, SNR = Pit minus Musik im selben Fenster):

| Aktion | Pit gegen Musik vorher (LU) | nachher (LU) | Spitze gegen Musik vorher (dB) | nachher (dB) |
|---|---:|---:|---:|---:|
| `pit_wrench` (Rennzeit 11,17 s) | −9,4 | **−7,1** | 0,7 | **2,4** |
| `pit_wheel_off` (Rennzeit 11,65 s) | −9,3 | **−6,5** | 0,9 | **3,8** |
| `pit_wheel_laydown` (Rennzeit 12,38 s) | −10,7 | **−7,7** | 0,4 | **3,1** |
| `pit_wheel_fit` (Rennzeit 12,60 s) | −11,3 | **−8,4** | 0,4 | **3,1** |
| `pit_mount` (Rennzeit 13,20 s) | −9,6 | **−6,6** | −6,2 | **−3,2** |
| `pit_wrench` (Rennzeit 13,27 s) | −10,9 | **−7,9** | −6,2 | **−3,2** |
| **Median** | **−10,1** | **−7,4** | **0,4** | **2,8** |
| Schlechtester Wert | −11,3 | −8,4 | −6,2 | −3,2 |
| tiefster Duck der Musik | −3,0 dB | −6,0 dB | | |
| Gain der Musik im Service (Kontrolle des Schalters `racing.mix_priority=off` / Plan) | 0,5664 (0,8 × −3 dB) | 0,4009 (0,8 × −6 dB) | | |

**Das lange Rennen** (zwölf Fahrer, zwei Runden, der echte Soundtrack-Koordinator, 540 s; `racing.audio_probe=music`, `racing.foundation_laps=2`):

| Maß | vorher | nachher (Mix-Plan) |
|---|---:|---:|
| Anforderungen eines Ducks (Median der Abstände 1,63 s) | 105 | **105** |
| **Absenkungen der Musik je Minute** (durch −1 dB) | 10,0 | **2,8** |
| Anteil der Zeit mehr als 1 dB unter dem Pegel | 11,8 % | **33,5 %** |
| mittlere Absenkung | −0,32 dB | **−0,55 dB** |
| tiefste Absenkung | −2,98 dB | **−3,00 dB** |
| Abtastspitze | −5,5 dBFS | **−5,7 dBFS** |
| Abtastwerte ≥ 0,999 (Clips) | 0 | **0** |
| mittlere Lautheit | −21,2 LUFS | **−21,4 LUFS** |
| Crest (Spitze gegen den lauten Teil) | 15,5 dB | **15,5 dB** |
| Anstiege über 6 LU in 0,5 s / über 9 LU | 2 / 0 | **2 / 0** |
| Abfälle über 6 LU / über 9 LU | 1 / 1 | **2 / 1** |
| größter Anstieg | 7,2 LU | **7,1 LU** |
| Mono: Verlust der Faltung | −0,40 LU | **−0,40 LU** |
| Mono: mittlere Korrelation / Fenster mit negativer | 0,79 / 0,0 % | **0,79 / 0,0 %** |
| Ermüdung: Steigung der Lautheit | 0,38 dB/min | **0,40 dB/min** |
| Ermüdung: Lautheitsumfang | 4,8 LU | **5,0 LU** |
| Ermüdung: Anteil nahe dem Maximum (3 dB) | 13,6 % | **13,0 %** |

* **Modell gegen Engine:** das Modell (`tests/mix_plan.lua`) auf den aufgezeichneten 105 Anforderungen des Rennens sagte 11,5 → 2,6 Absenkungen je Minute, die mittlere Absenkung −0,33 → −0,56 dB voraus; die Engine maß 10,0 → 2,8 und −0,32 → −0,55 dB (0,5-s-Auflösung des Schreibers). Die zwei Ablesungen decken sich.
* **Die Ursache kam erst im zweiten Lauf an:** der erste „nachher“-Lauf zeigte dieselben Zahlen wie vorher (9,8 Absenkungen je Minute): alle 105 Anforderungen trugen die Ursache `event`. Grund B-06; nach dem Fix tragen 99 die Ursache `telegraph` und 6 `event`.

**Die schlimmsten Momente** (Spitze, Mono, Sprünge; das Boxen-Ereignis ist der Stopp oben):

| Aufnahme | Länge | Abtastspitze | wahre Spitze | Clips | mittlere Lautheit | Mono-Verlust | kleinste Korrelation | Anstiege über 6 LU / Abfälle über 6 LU |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| langes Rennen (vorher) | 539 s | −5,5 dBFS | −5,5 dBTP | 0 | −21,2 LUFS | −0,40 LU | 0,27 | 2 / 1 |
| langes Rennen (Plan) | 540 s | −5,7 dBFS | −5,7 dBTP | 0 | −21,4 LUFS | −0,40 LU | 0,31 | 2 / 2 |
| dichtes Feld (`stress`, AB-11) | 50 s | −8,1 dBFS | −8,1 dBTP | 0 | −23,1 LUFS | −0,50 LU | 0,53 | 1 / 1 |
| Ereignis-Show (`show`, AB-07) | 40 s | −7,8 dBFS | −7,8 dBTP | 0 | −23,0 LUFS | −0,49 LU | 0,62 | 2 / 3 |
| Boxenstopp mit Plan | 30 s | −8,3 dBFS | −8,3 dBTP | 0 | −24,2 LUFS | −0,55 LU | 0,51 | 1 / 1 |

* **Spitzen:** die größte in allen Aufnahmen **−5,5 dBFS** (Abtast- und 4-fach überabgetastete Spitze liegen 0,05 dB auseinander), **0 Abtastwerte ≥ 0,999**. Die Summe der Spitzen der Einzelbusse (`audio-bus-map.md` §6.3: Musik −8,2, Kart −15,7, Reifen −18,0, Signale −18,9, Motor −21,5, Kollision −21,6, Umgebung −25,3, Publikum −26,7 dBFS) ergäbe, wenn **alle** Spitzen auf **demselben** Abtastwert lägen, **+0,5 dBFS**: das ist die theoretische Grenze und kam in keiner Aufnahme vor.
* **Mono:** die Faltung (L+R)/2 verliert −0,4 LU gegen die Stereo-Mischung (null wäre: nichts löscht sich aus; mehr als 3 LU: Quellen gegenphasig); die mittlere Korrelation der Kanäle 0,79, **0 %** der Fenster mit negativer Korrelation, die kleinste 0,27.
* **Ermüdung:** die Lautheit je 30 s steigt von −23,2 auf −21,0 LUFS über die ersten 7 Minuten (die Musik klingt in ihrem eigenen Verlauf auf) und um 2,8 dB in der letzten Runde (B-03); Steigung 0,38 dB je Minute vorher und 0,40 nachher; Lautheitsumfang 4,8 → 5,0 LU; der Anteil der Zeit, in dem die Kurzzeit-Lautheit höchstens 3 dB unter ihrem Maximum liegt: 13,6 % → 13,0 %. **Der Plan verändert die Ermüdungswerte nicht** (bis auf die mittlere Absenkung von 0,23 dB).
* **Sprünge:** Anstiege über 6 LU in 0,5 s: 2 → 2, über 9 LU: 0 → 0; Abfälle über 9 LU: je 1 (das Ende der Aufnahme).
* **Stimmenbudget:** B-05.

### 13.6 Was nicht getan wurde, und warum

* **Kein Begrenzer, kein Kompressor.** Die `sound`-Funktionen der Engine 1.14.1 (die Zeile `AUDIO_API` listet sie) kennen weder das eine noch das andere. Ein **Regelkreis über `sound.get_peak`/`get_rms`** (die Gruppenmesser, §7.2 von `audio-bus-map.md`) wäre keiner: er läse eine Spitze **nach** dem Mischen und senkte dann den Gain der Musik, käme also einer einzelnen Spitze immer hinterher; und nirgends in den vier Aufnahmen ist eine zu schützen (kleinste Luft 5,5 dB). Eine Regelung ohne Anlass wäre ein neuer Zustand im Mix, der Pegel bewegt, wo nichts zu schützen ist.
* **Keine Absenkung der Effekte.** Jeder Effekt-Bus liegt im Rennen mindestens 9 dB unter der Musik (§13.2): einen Effekt gegen einen Effekt abzusenken macht keine Aktion verständlicher; die Musik zu senken (der Pit) tut es.
* **Kein Pegel einer Datei, kein Registry-Gain, kein Cooldown, keine Stimmengrenze geändert.** Das Stimmenbudget hat Platz (B-05), die Cooldowns stehen im Rennen nicht im Weg (zwei Ablehnungen `same_sound:jump`); „iterativ abstimmen“ hieße hier, etwas zu verstellen, das nicht klemmt.
* **Reifen gegen Motor** (S4-33: in der lautesten 3 s liegen die Reifen 3,2 dB über dem Motor): **nicht angefasst.** Ob das Quietschen im Drift zu laut ist, ist Hörsache, und der Mix hat dafür keinen Hebel, der nichts anderes bewegte (der Pegel der Reifenschleife gehört `tyres.lua` und S4-17). Die Zahl steht in `audio-bus-map.md` §6.3, die Entscheidung liegt bei Ihnen.
* **Der Duell-Mix und die Energie sind unverändert** (S4-30, S4-29); ihre Tests laufen weiter.

### 13.7 Die A/B-Hörprobe (Ihre)

Vier Dateien, je ein Paar, **derselbe Ausschnitt** (`build/s434/ab/`, 16 Bit, 48 kHz, ohne Pegelangleich):

| Paar | A (vorher) | B (Mix-Plan) | worauf zu hören ist |
|---|---|---|---|
| Boxenstopp (14 s) | `pit_stop_A_before.wav` | `pit_stop_B_plan.wav` | Schlagschrauber und Radklänge gegen die Musik; ob −6 dB zu viel oder zu wenig ist |
| Gefahren-Salve (36 s, Rennzeit 38 bis 74 s, die Salve bei 44,9 bis 56,3 s) | `hazard_burst_A_before.wav` | `hazard_burst_B_plan.wav` | ob die Musik in A pumpt und in B ruhiger steht; ob die Warnung in B noch genügend heraustritt |

Selbst erzeugen (derselbe Build, nur der Schalter): `world_mix.py capture --track iron_chorus --mode pit --set racing.mix_priority=off --out DIR` gegen ohne; ebenso `--mode musicfield` (neun Minuten). Die Stellschrauben, wenn es Ihnen nicht passt: `CAUSES.pit.depth` (−6), `CAUSES.telegraph.depth` (−1,5) und `.hold` (2,0) in `game/core/audio/mix_plan.lua`: je eine Zahl, die Tests nennen die Grenzen.

### 13.8 Risiken und Freigaben

* **Nichts gehört.** Die Tiefe des Pit-Ducks (−6 dB) und die der Warnung (−1,5 dB mit Halt) sind meine Wahl aus den Messungen. Das Pit verändert, was ein Spieler im Service hört (die Musik ist 3 dB leiser als bisher), das ist das **Ziel**; es braucht Ihr Ohr und gegebenenfalls Ihre Freigabe der Tiefe.
* Die Warnung senkt die Musik **länger** (im Mittel 0,55 statt 0,32 dB, 33,5 % der Zeit mehr als 1 dB, davon fast alles ein Plateau von −1,5 dB); sie **pumpt** nicht mehr. Wer das Pumpen vermisst, weil es die Ankündigung hervorhob: `CAUSES.telegraph` hat dafür die Zahlen.
* **Nur ein Rennen auf einer Strecke** (Iron Chorus, 12 Fahrer, 540 s) als langes Rennen, ein Stopp als Pit-Messung; die vier anderen Strecken, mehrere Stopps, Regen, Co-op und die letzte Runde mit Duell sind in der Engine nicht gemessen (`NOT MEASURED`); die Regeln der Ursachen sind für sie alle dieselben, die Tests prüfen den Koordinator mit allen fünf Strecken (S4-30 `music_chase.lua`).
* **Zwei Läufe je Zustand** (vorher/nachher), Debug-Engine, eine Maschine. Die Schwankung der Aufnahmen zwischen zwei Läufen desselben Zustands ist an den Zeilen „Spitze“ und „mittlere Lautheit“ des ersten und des zweiten „nachher“-Laufs zu sehen (−5,2 und −5,7 dBFS; −21,2 und −21,4 LUFS): einige Zehntel dB.
* **Freigaben:** `game.project` unverändert, keine Datei der Oberfläche, **kein** Pegel einer Datei, nichts in Sprint 1, 2 oder 3. Zu bestätigen ist das **Hörergebnis**; die zwei Tiefen sind Konstanten.

### 13.9 Befehle und Rollback

```bash
python3 tools/validation/run_lua.py tests/mix_plan.lua                            # Modell, Regel, Wiedergabe des aufgezeichneten Rennens, der echte Koordinator (MIX_SWEEP=true druckt die Tabellen)
.cache/ui-qa/bin/python -m unittest tests.test_mix_plan                          # beide Interpreter, Verdrahtung, Fixture der Engine, Doku
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode pit --out build/s434/pit_full            # Boxenstopp (mit `--set racing.audio_solo=pit` und `=music` die zwei Einzelspuren)
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode musicfield --tail 8 --out build/s434/long_after   # das lange Rennen
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode stress --out DIR   # und `--mode show`: die schlimmsten Momente
.cache/ui-qa/bin/python tools/audio_pipeline/mix_check.py analyze DIR/output.wav --log DIR/engine.log --out DIR/mix.json     # Spitzen, Sprünge, Mono, Ermüdung, Ducks
.cache/ui-qa/bin/python tools/audio_pipeline/mix_check.py compare VORHER.json NACHHER.json
.cache/ui-qa/bin/python tools/audio_pipeline/mix_check.py pit PIT_DIR MUSIC_DIR   # die Pit-Aktionen gegen die Musik
```

**Rollback:** `git revert` der S4-34-Commits stellt die Ducks von −3 dB mit 0,12 s her (und die Warteschlange ohne Argumentzahl). Ohne Revert und nur für den Hörvergleich: `racing.mix_priority=off`. Nur den Pit zurück: `CAUSES.pit.depth=-3` (und Anstieg/Abfall 0,12 s). Kein Spielstand, keine Asset- und keine Konfigurationsdatei, kein `game.project`.

## 14. SOUND-01 — die Musik im Vordergrund (2026-12-23)

**Auftrag des Inhabers:** „schau mal, dass im Spiel die Musik besser zu hören ist und Boost, Turbo, Drift wirklich nur leise sind und nicht alles übertönen“.

**Befund** (Iron Chorus, zwölf Fahrer, Startwert 731, 55 s, jeder Bus einzeln aufgenommen, K-gewichtet in Fenstern von 0,4 s; Bezug ist der Median der Musik): die lautesten Boost-Momente lagen 2,0 dB unter der Musik, die lautesten Reifen-Momente 3,6 dB. In der Oktave um 1 kHz standen die Reifen sogar 2 dB über ihr. Zusätzlich ging die Musik im Duell um 2,5 dB zurück.

| Größe | vorher | jetzt |
|---|---:|---:|
| Rennmusik und Stück der letzten Runde (`music.lua` `RACE_GAIN`, `FINAL_GAIN`) | 0,8 | 1,0 (+1,9 dB) |
| Musik im Duell / im Duell der letzten Runde (`chase_mix.lua`) | −2,5 / −1,5 dB | −1 / −0,5 dB |
| `boost_start`, `boost_end` / `boost_loop` | 0,595 / 0,5 | 0,24 / 0,19 (−8 dB) |
| `drift_start`, `drift_release`, `drift_charge_1` bis `_3` / `drift_loop` | 0,49 / 0,45 | 0,2 / 0,18 (−8 dB) |
| `drift_boost` | 0,49 | 0,22 (−7 dB) |
| `tyre_skid` / `tyre_lockup` | 0,32 / 0,45 | 0,15 / 0,22 (−6,5 dB) |
| `countdown`, `go`, `new_lap`, `final_lap`, `finish` | 0,63 | 0,78 (+1,9 dB, gleicher Abstand zur Musik) |

**Nachmessung** (dasselbe Rennen):

| | vorher | jetzt |
|---|---:|---:|
| Musik, Mittel | −23,8 LUFS | −21,9 LUFS |
| lautester Boost-Moment unter der Musik | 2,0 dB | 11,6 dB |
| lautester Reifen-Moment unter der Musik | 3,6 dB | 11,7 dB |
| Zeit, in der Boost oder Reifen näher als 10 dB an der Musik sind | 14 % / 18 % | 0 % / 0 % |
| ganzer Mix, Mittel und Spitze | nicht aufgenommen | −21,4 LUFS, −7,8 dBFS |

**Der Motor bleibt, wie er ist** (0,6 / 0,55): Glocke, Akzente und Jubel sind an seinem Pegel festgemacht (R6, R7, R9, R14); ein leiserer Motor hätte sie über ihn gehoben. Sein Abstand zur Musik wächst um die 1,9 dB der Musik.

Die Aufnahmen aus S4-30 (`chase_mix_engine_1_14_1.json`) und S4-33 (`audio_bus_levels_engine_1_14_1.json`) zeigen die alten Pegel und bleiben als Verlauf stehen; das Verfahren dahinter ist unverändert.
