# Sprint 4 (Audio) — Performance (`12-performance.md`): Teil I S4-03 Baseline und Testmatrix, Teil II S4-39 Benchmark vorher/nachher (ab Abschnitt 12)

Stand: 2026-11-22, Basis `HEAD` `b22a90a` (Sprint 3 enthalten; S4-01, S4-02 und der Werkzeugstand von S4-03 darüber). Paket S4-03 (Teilbereich A, Audit und Schutz). **Dieses Paket ändert keine Laufzeit-, Audio- oder Konfigurationsdatei**; es fügt Messwerkzeug, Test, Protokoll, Messdaten und Dokumentation hinzu.

Kennzeichnung wie in den gemeinsamen Regeln: `NOT MEASURED`, `NOT TESTED`, `BLOCKED`, `PARTIAL`. Jede Zahl unten steht in `baseline/` (CSV/JSON mit Rohlogs) und stammt aus einem **angenommenen** Lauf (§4); abgelehnte Läufe sind nirgends eingerechnet.

## 1. Kurzfassung

* **Status PARTIAL.** Die Abnahmekriterien sind erfüllt (§9), offen sind: die Vorlage „AUDIO-01…15“ (fehlt, `BLOCKED`), die zweite Messserie für sechs von zehn Szenarien (Fremdlast) und die CPU-Spalten der ersten Serie (Methodenfehler, behoben).
* **Baseline steht:** 10 Szenarien (volles Feld auf allen fünf Strecken, Einzelkart, Ereignis-Fixture, Menüs mit Musik-Neustart, Final Lap, Pitstop), **je drei gültige Läufe** (Serie 1, 30 Läufe, alle beim ersten Versuch angenommen). Eine zweite, unabhängige Serie mit korrigierter CPU-Rechnung liegt für vier Szenarien vor (12 Läufe).
* **Belegt (gemessen):** Das Spiel läuft auf der Radeon 890M im Rennen bei **74–122 fps** (Szenariomediane; Median-Frametime 7,9–13,3 ms, P99 14,3–24,9 ms), im Menü bei 456 fps. Der Audiodienst verwaltet im Median **7–14 Stimmen gleichzeitig** (Maximum 8–21, Spitze seit Rennbeginn 9–23, fester Deckel 33); seine Module kosten im Mittel **0,3–0,5 ms je Bild**, der Mischthread `sound` etwa **0,035–0,05 Kerne**. Prozess-RAM 293–479 MiB im Rennen (Menü 144 MiB). In allen 30 Läufen: **0 übersteuerte Samples, 0 audiobezogene Fehlerzeilen**, in den Rennen keine Stille über 1,0 s.
* **Wiederholbarkeit (§6):** RAM, Voices und Lautheit sind über beide Serien praktisch identisch (±0,7 %, 0 %, 0,0 LU). **Frametime und fps unterscheiden sich zwischen den Serien um 5–20 %** bei gleichem Build und gleichen Bedingungen. Für den Vorher/Nachher-Vergleich in S4-39 heißt das: mit drei Läufen je Seite sind nur Änderungen **deutlich über ≈ 20 %** in fps oder Median-Frametime nachweisbar; kleinere Unterschiede sind Rauschen.
* **Kein geschätzter Wert** steht als Messergebnis im Bericht. Nicht messbar (kein Messweg): OpenAL-/PipeWire-Unterläufe, Audiolatenz, Defold-Sound-Instanzen der Engine, GPU-Takt/Temperatur; Voices und Ladezeit im Menü-Szenario.

## 2. Verlauf und Entscheidungen

| Schritt | Ergebnis |
|---|---|
| Vorlage AUDIO-01…15 | liegt weder im Repository noch im Paketordner (`BLOCKED`, wie VFX-01…11 in Sprint 3). Eigene IDs `AB-01…AB-10` für die im Paket genannten Fälle; **keine** Zuordnung zu AUDIO-xx behauptet |
| Erster Anlauf | Fremdlast (`llama-server` ≈ 850–900 % CPU) und zeitweise gesperrter Bildschirm. Auf meine Rückfrage entschied der Inhaber **„später messen“**; ich lieferte Werkzeug, Protokoll und Probeläufe (Commits `1ce92f4`, `b22a90a`) |
| Zweiter Anlauf (Inhaber: „Rechner ist ruhig, leg los“) | **Serie 1**: 30 Läufe, alle beim ersten Versuch angenommen (3080 s Gesamtzeit inklusive Warten, Fremdlast 4,4–8,5 %) |
| Auswertung Serie 1 | Beim Mischthread `sound` standen **negative CPU-Werte** (AB-04, AB-05, AB-08): der Thread wird in einigen Läufen im Messfenster ersetzt, meine Differenzrechnung zog dabei seine Ticks ab. Die **CPU-Spalten der Serie 1 sind deshalb unbrauchbar** (`NOT MEASURED`); alle anderen Spalten sind davon nicht berührt. Korrektur: Summe der Zuwächse zwischen aufeinanderfolgenden Proben je Thread; die Rohproben werden jetzt je Lauf gespeichert (`samples.csv.gz`); neue Tests |
| **Serie 2** | alle zehn Szenarien neu mit der korrigierten Rechnung. Angenommen: AB-01, AB-06, AB-07, AB-08 (je 3 Läufe). Abgelehnt: AB-08 2×, AB-09 9×, AB-10 2×, jeweils `other_cpu_low`: ein neu gestarteter `sd-server` (≈ 100 % CPU, 8 GB) hielt die Last außerhalb der Engine bei 13–16 % (Schwelle 12 %). Ich habe die Kette angehalten (kein weiterer Verbrauch) |
| Entscheidung des Inhabers | auf Rückfrage **„Fehlende Läufe weglassen“**: AB-02…05, AB-09 und AB-10 liegen nur aus Serie 1 vor |

## 3. Fixierter Test-Build (VERIFIED, `baseline/environment.json`)

| Punkt | Wert |
|---|---|
| Commit der Serie 1 | `b22a90a3e0c04bad…` (Branch `feat/sprint4-audio-forge`), Arbeitsbaum der verfolgten Dateien sauber. Serie 2 lief mit dem korrigierten Werkzeug (nur `tools/audio_pipeline/baseline.py` und `tests/test_audio_baseline.py` geändert; Spiel unverändert) |
| Archiv | `build/default/game.arcd`, SHA-256 `bf145092f6b7f0aad8108529acf216cd61d29b7bb70446790c7b95e8a314d93c`, 180 190 852 Byte, frisch gebaut mit `./tools/defold build` (Exit 0, 5 min 20 s) |
| Engine | Debug-Engine Defold **1.14.1**, `build/engines/debug/combined/x86_64-linux/dmengine`, SHA-256 `3489bb0bf269dce8…`, 7 512 832 Byte, ohne Automation-Bridge/ImGui-Erweiterung |
| `game.project` | SHA-256 `ce8129984f02d4da…` (unverändert seit Sprint 3); `[sound]`: `max_component_count=192`, `max_sound_instances=48`, `stream_enabled=0`, `use_linear_gain=1` |
| Rechner | AMD Ryzen AI 9 HX 370 (24 logische CPUs), 47 939 MiB RAM, Fedora 44 (KDE Plasma, Wayland), Kernel 7.3.4-200; CPU-Regler `powersave` (`amd-pstate-epp`), `scaling_max_freq` 2,0 GHz (so auch in `sprint-6/09-performance.md` als Benutzereinstellung geführt) |
| GPUs | Radeon 880M/890M (iGPU, **Referenz**) und RTX 5070 Laptop (nur Offline-Erzeugung); die Engine sieht über `VK_DRIVER_FILES` nur den Radeon-Treiber |
| Engine-Gerät im Log (alle 42 angenommenen Läufe) | `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, Backend `ADAPTER_FAMILY_VULKAN`, amdgpu-fdinfo des Engine-Prozesses (`gpu_gfx_busy_pct` je Lauf in `runs.csv`) |
| Audiogerät der Engine | OpenAL Soft, Gerät `default`, **48 kHz**, eigener Mischthread (`useThread: 1`, Threadname `sound`) |
| Auflösung, Grafik | 1280×720 im privaten verschachtelten Xwayland, Qualität HIGH, dynamische Auflösung aus, vsync/Frame-Limit aus (Laufzeitkonfiguration, `game.project` unverändert) |
| Aufnahmekonfiguration | Endmischung per OpenAL-`wave`-Treiber (`ALSOFT_DRIVERS=wave`, `ALSOFT_CONF`), 48 kHz; keine Aufnahme über PipeWire (B-03) |
| Rennstrecke, Szenario | je Szenario in `baseline/protocol.md` §3 |

Hinweis: nach der Credits-Änderung von S4-04 (A-11) ändert sich der Archiv-Hash (neuer Build); **S4-39 muss `facts` mit dem dann gültigen Hash neu erzeugen**, die Baseline-Zahlen oben gelten für `bf145092…`; die Änderung betrifft nur Anzeigedaten der Credits-Seite. Der Archiv-Hash vor dem Neubau war `aac99f04e2ea6836…` (Datei vom 2026-11-22 11:19); der Neubau am HEAD lieferte `bf145092f6b7f0aa…`. **Das vorhandene Archiv entsprach nicht dem Stand von HEAD** (B-04); jede Messung braucht den Archiv-Hash aus `facts`.

## 4. Messwege und Annahmeregeln (VERIFIED, `baseline/protocol.md` §1–§4)

| Größe (Paketauftrag) | Messweg | Vorhanden? |
|---|---|---|
| FPS, Median-, P99-Frametime | AB-01…06: `RENDER_BENCHMARK` des Spiels (alle Einzelbilder des 60-s-Fensters, Perzentile über Einzelbilder); AB-07…10: `RR_PERF`-Fenstermediane (5 s). Die Quelle steht je Lauf in `runs.csv` (`frame_source`) | ja |
| Prozess-RAM | `VmRSS`/`VmHWM` alle 0,5 s | ja |
| **aktive Audio-Voices** | `AUDIO_DEBUG` (`racing.audio_debug=1`): `voices`, `loops`, `tyre_loops`, kumulativer `peak`, alle 5 Rennsekunden | ja (verwaltete Stimmen des Audiodienstes, **nicht** die Defold-Sound-Instanzen) |
| Audio-Rechenzeit | `AUDIO_DEBUG` `update_ms`/`mean_ms` (Audiomodule je Bild) und CPU des Threads `sound` | ja |
| **Audiofehler** | `ERROR:`/`WARNING:`-Zeilen des Engine-Logs (audiobezogen getrennt gezählt), `ERROR:SCRIPT:`; Aufnahme auf Stille, Übersteuerung und Aussetzer (längste Stille) | ja; OpenAL-/PipeWire-**Unterläufe**: `NOT MEASURED` |
| Ladezeit | `RR_EV`-Phasen (`countdown`, `racing`) seit Prozessstart | ja (Rennszenarien; AB-10 nur bis Rennstart) |
| Pegel der Endmischung | Aufnahme, Lautheit/True Peak im Messfenster (`ffmpeg ebur128`) | ja |

**Annahmeregeln** (`checks` je Lauf, alle gleichzeitig): Exit 0 oder Pass-Marker, gültiger Benchmark, Radeon-890M-Beleg, Bildschirm entsperrt und an (alle 2 s), vor dem Start drei Proben à 5 s unter 12 % Last und keine fremde Engine, im Fenster ≤ 12 % Last außerhalb des Engine-Prozesses (Serie 1: 4,4–8,5 %, Serie 2: 4,7–11,4 %), Aufnahme nicht still, keine `ERROR:SCRIPT:`. Das Werkzeug wartet auf diesen Zustand und beendet nichts Fremdes.

## 5. Ergebnisse (Serie 1, alle Szenarien; Median [kleinster–größter Wert] aus je 3 Läufen)

### 5.1 Bildzeiten, RAM, GPU

| ID | Fall | fps | Median ms | P95 ms | P99 ms | größtes Bild ms | RSS Ende MiB | GPU gfx % |
|---|---|---|---|---|---|---|---|---|
| AB-01 | volles Feld, Iron Chorus | 81,0 [74,5–85,1] | 12,44 [11,88–13,65] | 19,68 [18,67–21,28] | 24,89 [23,44–27,65] | 37,5 [34,6–43,7] | 403,1 [402,4–404,0] | 30,2 [29,0–32,6] |
| AB-02 | volles Feld, Razorline Riot | 78,1 [77,0–78,5] | 13,26 [13,00–13,28] | 19,28 [19,20–19,37] | 24,50 [24,26–24,52] | 38,7 [32,5–38,9] | 477,5 [477,1–479,2] | 41,0 [40,5–41,4] |
| AB-03 | volles Feld, Into the Cathedral | 85,2 [79,1–87,0] | 11,71 [11,44–12,91] | 18,31 [17,80–18,49] | 23,10 [22,66–23,23] | 40,0 [35,9–63,1] | 292,7 [292,6–294,0] | 23,1 [22,5–23,3] |
| AB-04 | volles Feld, Thunderforge | 82,5 [81,9–89,2] | 12,22 [11,10–12,29] | 18,04 [17,47–18,65] | 22,30 [20,80–23,34] | 33,6 [29,9–41,0] | 310,1 [309,4–310,7] | 24,6 [24,6–25,2] |
| AB-05 | volles Feld, Frostfire Run | 76,7 [76,7–77,3] | 12,90 [12,89–12,93] | 19,78 [19,36–19,88] | 24,64 [24,52–25,12] | 34,6 [33,9–37,1] | 301,9 [301,2–302,2] | 24,7 [24,6–25,3] |
| AB-06 | Einzelkart, Iron Chorus (5 Fahrer in der Sitzung) | 121,6 [119,1–126,6] | 7,91 [7,62–8,23] | 12,35 [12,31–12,72] | 14,36 [14,07–14,80] | 23,4 [22,0–25,4] | 381,4 [380,4–381,6] | 45,7 [44,0–45,7] |
| AB-07 | Fixture (Ereignisse, Pause), `RR_PERF` | 96,7 [89,3–98,5] | 11,29 [9,79–11,32] | 16,87 [15,65–17,74] | 20,52 [19,57–22,44] | 31,4 [23,1–33,9] | 394,4 [392,5–394,4] | 33,3 [33,0–35,3] |
| AB-08 | Menüs, Musik-Neustart (`RR_PERF`) | 456,2 [452,7–464,4] | 2,00 [1,98–2,00] | 3,12 [3,03–3,16] | 4,03 [3,95–4,12] | 7,8 [7,6–10,0] | 143,8 [143,7–144,0] | 48,3 [41,5–49,4] |
| AB-09 | Final Lap, Iron Chorus (ein Kart, `RR_PERF`) | 111,3 [110,1–114,3] | 8,81 [8,56–8,96] | 12,18 [11,76–12,30] | 14,34 [13,79–14,35] | 25,9 [23,3–46,5] | 388,9 [387,1–407,2] | 47,7 [44,0–47,9] |
| AB-10 | Pitstop, Iron Chorus (`RR_PERF`) | 73,7 [71,6–74,4] | 13,11 [13,09–14,03] | 19,05 [18,98–20,13] | 23,62 [23,55–25,70] | 37,4 [31,6–44,8] | 389,1 [388,2–390,2] | 43,3 [42,1–44,0] |

**Lesart:** Die Werte von AB-01…06 stammen aus dem Benchmark (Perzentile über alle Einzelbilder), die von AB-07…10 aus den `RR_PERF`-Fenstern (Mediane über 5-s-Fenster): diese beiden Arten sind **nicht untereinander vergleichbar**, nur innerhalb ihres Szenarios. GPU- und RAM-Werte gelten für das ganze Fenster. Die GPU-Auslastung ist bei abgeschaltetem vsync keine Aussage über Spielbarkeit (die Engine läuft so schnell sie kann).

### 5.2 Audio

| ID | Voices Median | Voices max | Loops max | verwaltete Spitze | Audio-Update mean ms | Audio-Update Spitze ms | Ladezeit bis Countdown s | bis Rennstart s | Lautheit LUFS | True Peak dBTP | übersteuert | Audio-Problemzeilen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AB-01 | 12 | 14 | 14 | 20 | 0,457 [0,437–0,466] | 7,2 [6,4–9,5] | 2,70 [2,69–2,71] | 5,67 [5,67–5,69] | −22,1 | −6,9 [−7,3…−6,8] | 0 | 0 |
| AB-02 | 12 | 17 | 16 | 23 | 0,475 [0,462–0,513] | 7,2 [2,3–10,6] | 3,70 [3,70–3,71] | 6,67 [6,66–6,68] | −22,4 [−22,5…−22,4] | −7,9 [−8,1…−7,6] | 0 | 0 |
| AB-03 | 14 | 16 | 15 | 21 | 0,468 [0,463–0,486] | 9,0 [2,3–10,5] | 1,83 [1,82–1,89] | 4,80 [4,79–4,87] | −22,2 | −8,1 [−9,3…−7,5] | 0 | 0 |
| AB-04 | 12 | 17 | 16 | 23 | 0,488 [0,476–0,505] | 8,4 [7,7–8,6] | 1,95 [1,95–1,99] | 4,92 [4,91–4,96] | −22,3 [−22,4…−22,3] | −8,3 [−9,6…−7,9] | 0 | 0 |
| AB-05 | 12 [12–12,5] | 21 | 20 | 23 | 0,449 [0,420–0,464] | 9,0 [8,8–9,3] | 1,93 [1,92–1,93] | 4,90 [4,89–4,91] | −22,9 | −8,5 [−8,8…−8,0] | 0 | 0 |
| AB-06 | 8 | 10 | 9 | 11 | 0,325 [0,293–0,336] | 2,1 [2,0–10,2] | 2,66 [2,64–2,69] | 5,63 [5,61–5,66] | −22,2 | −8,1 [−8,3…−7,7] | 0 | 0 |
| AB-07 | 12 | 14 [13–14] | 13 | 18 [18–19] | 0,423 [0,423–0,473] | 1,8 [1,7–7,8] | 2,70 [2,69–2,73] | 5,65 [5,63–5,66] | −22,2 [−22,2…−22,1] | −6,9 [−7,0…−6,9] | 0 | 0 |
| AB-08 | NOT MEASURED | NOT MEASURED | NOT MEASURED | NOT MEASURED | NOT MEASURED | NOT MEASURED | NOT MEASURED | NOT MEASURED | −26,6 | −9,3 | 0 | 0 |
| AB-09 | 9,5 | 16 | 12 | 16 | 0,355 [0,346–0,361] | 8,8 [8,5–11,1] | 2,70 [2,64–2,72] | 5,65 [5,59–5,66] | −21,4 | −6,7 [−6,9…−6,3] | 0 | 0 |
| AB-10 | 7 | 8 [7–8] | 7 | 9 | 0,341 [0,336–0,366] | 7,5 [6,5–8,8] | NOT MEASURED | 2,68 [2,68–2,70] | −23,2 | −8,4 [−8,7…−8,3] | 0 | 0 |

Voices = vom Audiodienst verwaltete Stimmen (`voices.lua`), Spitze = größte gleichzeitige Zahl seit Rennbeginn (Deckel 33, Kategorien sfx 20 / ambience 11 (8 bis zum Nachtrag zu S4-25) / ui 2 / music 3). Die **Audio-Update-Spitze** ist die längste Bildzeit der Audiomodule im Lauf, **nicht** der Mittelwert. Ladezeit: Prozessstart bis Phase `countdown`/`racing`; bei AB-10 beginnt das Fixture direkt im Rennen (kein Countdown); bei AB-08 gibt es kein Rennen und keine Voices-Ausgabe (`NOT MEASURED`). Lautheit/True Peak: Endmischung im Messfenster (Musik + SFX + Ambience, Voreinstellungen); die Lautheit ist die **Mischung des Spiels**, nicht die der Einzeldateien (`audio-inventory.csv`). Die längste Stille lag in allen Rennläufen unter 1,1 s (AB-07 Pausenteil 1,0 s, AB-10 0,4 s), im Menü 1,99 s (Übergang zwischen den Stücken).

### 5.3 CPU (nur Serie 2, korrigierte Rechnung)

| ID | Fall | Prozess-CPU in Kernen | davon Mischthread `sound` |
|---|---|---|---|
| AB-01 | volles Feld, Iron Chorus | 1,034 [1,033–1,035] | 0,042 [0,042–0,044] |
| AB-06 | Einzelkart, Iron Chorus | 1,022 [1,017–1,022] | 0,035 [0,033–0,037] |
| AB-07 | Fixture (Ereignisse, Pause) | 1,041 [1,032–1,043] | 0,051 [0,049–0,052] |
| AB-08 | Menüs, Musik-Neustart | 1,001 [1,000–1,005] | 0,010 [0,009–0,011] |

Der **Hauptthread** (`Main`) trägt 0,95–0,98 Kerne und ist der Engpass (wie in `sprint-6/09-performance.md`); der Mischthread kostet etwa 4–5 % eines Kerns im Rennen, 1 % im Menü. Für AB-02…05, AB-09 und AB-10 gibt es **keine gültige CPU-Zahl** (`NOT MEASURED`).

## 6. Wiederholbarkeit (Serie 1 gegen Serie 2, `baseline/repeatability.csv`)

Gleicher Build, gleiche Bedingungen, drei Läufe je Serie; Unterschied = Serie 2 gegen Serie 1, Streuung = (größter − kleinster Lauf) / Median innerhalb einer Serie (Serie 1 / Serie 2).

| Szenario | fps | Median-Frametime | P99 | RSS | Voices (Median) | Audio-Update mean | Lautheit |
|---|---|---|---|---|---|---|---|
| AB-01 | −10,5 % (13 / 10 %) | +12,7 % | +4,9 % | −0,2 % | 0 | +6,8 % | 0,0 LU |
| AB-06 | −9,8 % (6 / 5 %) | +12,5 % | +5,2 % | −0,2 % | 0 | −6,5 % | 0,0 LU |
| AB-07 | −20,2 % (10 / 16 %) | +14,4 % | +27,1 % | −0,7 % | 0 | +21,8 % | 0,0 LU |
| AB-08 | −4,6 % (3 / 5 %) | +3,5 % | +7,0 % | +0,2 % | — | — | 0,0 LU |

**Lesart:**
1. **RAM, Voices, Lautheit sind reproduzierbar** (RAM ±0,7 %, Voices und Lautheit gleich): Änderungen an Stimmenzahl, Speicher und Pegel durch Sprint-4-Eingriffe lassen sich mit drei Läufen sicher erkennen.
2. **Frametime/fps verschieben sich zwischen den Serien um 5–20 %**, obwohl jede Serie in sich eng liegt (Streuung 3–16 %). Ursache nicht untersucht; die Fremdlast war in Serie 2 höher (AB-07/08: 9–11 % statt 5–7 %), erklärt AB-01 (4,7–7,4 %, −10,5 %) aber nicht. Maschinenzustand (Takt, Temperatur) wurde nicht gemessen (`NOT MEASURED`).
3. **Folge für S4-39:** Vorher und Nachher in **gepaarten, abwechselnden Läufen** messen (wie Sprint 3, `vfx-sprint-3/09-performance.md`) und erst Unterschiede **über ≈ 20 %** in fps/Median-Frametime ohne Wiederholung als belegt ansehen; die Audio-Update-Zeit (Mittel 0,3–0,5 ms) streut ähnlich stark (±20 %) und ist gegen die Frametime (8–13 ms) klein.
4. Die Audio-Aufwände selbst sind klein: Audiomodule im Mittel 0,3–0,5 ms je Bild (**3–6 % einer Bildzeit**), Mischthread 4–5 % eines Kerns.

## 7. Befunde

| ID | Befund | Beleg | Folge |
|---|---|---|---|
| B-01 | Die Vorlage AUDIO-01…15 fehlt (`BLOCKED`) | Paketordner und Repository durchsucht | eigene IDs `AB-xx`, keine Zuordnung behauptet |
| B-02 | **Die Musik-Probe (`audio-smoke --mode music`, `racing.music_probe=1`) erreicht ihren Pass-Marker `MUSIC_PROBE_PASS` in diesem Build nicht**: Rennen, Final-Lap-Antwort und Ergebnismusik laufen, die Probe wartet aber auf den App-Zustand `RESULTS` mit `results_final` (`game/app/music_probe.lua:36`), den sie in 420 s nicht erreicht (zwei Läufe, mit und ohne `racing.devtools`). **Ursache nicht geprüft**; Vermutung (NOT VERIFIED): die Probe stammt aus der Zeit vor dem Riff-Rewind-Angebot nach dem Ziel (`rewind_flow.finish` in `game/app/results_flow.lua`) | `baseline/tool-test/AB-09_r1-erster-versuch/engine.log` | AB-09 endet 10 s nach dem Start der Ergebnismusik; Befund an S4-38 (sicherer Audio-Smoke) |
| B-03 | **Die Aufnahme über eine PipeWire-Null-Senke liefert auf diesem Rechner nur Stille**: ein einfaches `paplay` (Sinuston, 6 s) in eine frische `module-null-sink`, aufgenommen mit `parecord` vom `.monitor`, ergibt `peak = 0.0` (vier Aufnahmen, Host und privater Netz-Namensraum), obwohl `pactl` die Wiedergabe als Eingang der Senke und die Senke als `RUNNING` zeigt und `pw-top` die Knoten ohne Takt (QUANT 0) führt; das WirePlumber-Journal enthält `failed to activate item: Object activation aborted: proxy destroyed`. Passt zur Sprint-3-Notiz „nach Neustart stumme Null-Senke (audio-smoke)“. **`audio-smoke` wurde nicht gefahren (`NOT TESTED`)** | Testfolge in dieser Sitzung | Aufnahme der Endmischung per OpenAL-`wave` (in allen 42 Läufen nicht still, 48 kHz); PipeWire-Aufnahme bleibt Option `--capture pulse`. Für S4-38 relevant. **Nachtrag S4-38 (2026-11-28):** nicht mehr reproduziert, eine frische Null-Senke (`s438_test`, gleiche Befehle) nimmt den Sinus mit −20,0 dBFS auf, das Spiel über `pulse` ebenso; die gespeicherten Einträge `riff_s4_baseline` und `riff_s4_test` in WirePlumbers `stream-properties` tragen `"mute":true` und erklären die Stille von damals am wahrscheinlichsten (nicht bewiesen); für den OpenAL-Treiber `pipewire` gilt derselbe Mechanismus beim Strom `Playback Stream` (`audio-captures/README.md` F-01). Die Aufnahme über den Wave-Treiber bleibt der Bezugsweg. |
| B-04 | Das vorhandene Archiv entsprach nicht dem Stand von HEAD (Hash vor/nach dem Neubau verschieden, `capacity`-Warnung) | §3 | `facts` mit Archiv-Hash vor jeder Serie; vorher immer `./tools/defold build` |
| B-05 | Das Feld `hardware` des Benchmarks lautet `unverified` (die GPU lässt sich in Lua nicht prüfen) | Benchmark-Ausgabe in `serie-*/raw/*/run.json` | Radeon-Nachweis aus Engine-Log und amdgpu-fdinfo |
| B-06 | `RR_PERF` braucht zusätzlich `racing.devtools_perf=1` | `RR_DEVTOOLS {"…","perf":false}` im Log | im Protokoll gesetzt |
| B-07 | Die Einzelkart-Fixture (`racing.lap_probe`) startet eine Sitzung mit **5** Fahrern (ein fahrendes Kart, Rest geparkt) | `"racers":5` in `RENDER_BENCHMARK` | im Protokoll so benannt |
| B-08 | Der Pitstop-Fall braucht den QA-Piloten (`racing.autoplay=0`); mit Autoplay fährt das Kart nie in die Boxengasse | `baseline/tool-test/AB-10_r1-erster-versuch` | Konfiguration korrigiert |
| B-09 | `pactl` meldet auf der deutschen Oberfläche lokalisierte Texte und „Invalid non-ASCII character“ | Lauf mit `pactl info` | Aufrufe mit `LC_ALL=C`, ohne Fehlerausgabe |
| B-10 | Die Fremdlast schwankt stark und kommt von wechselnden Programmen (`llama-server`, später `sd-server`, `baloorunner`): ein ruhiger Moment ist kein ruhiger Lauf | `other_cpu_pct` je `run.json` (Serie 1: 4,4–8,5 %; Serie 2: 4,7–11,4 %; abgelehnt: 12,9–16 %) | Gate: drei ruhige 5-s-Proben vor dem Start und ≤ 12 % im Fenster |
| B-11 | **Methodenfehler der Serie 1:** die CPU-Rechnung (Differenz zweier Proben je Thread) wird falsch, wenn ein Thread im Fenster ersetzt wird (negativer Wert für `sound` in AB-04/05/08) | `baseline/serie-1/raw/AB-04_r1/run.json` | behoben (Zuwächse je aufeinanderfolgender Probe; Test `test_a_replaced_thread_is_neither_negative_nor_lost`); CPU-Spalten der Serie 1 gelten als `NOT MEASURED` |
| B-12 | Frametime/fps weichen zwischen zwei Serien bei gleichem Build um 5–20 % ab (§6) | `baseline/repeatability.csv` | Grenze für S4-39 |
| B-13 | Menü-Szenario: kein `AUDIO_DEBUG` und keine Phasen (kein Rennen), also keine Voices/Ladezeit | `runs.csv` AB-08 | `NOT MEASURED`; Voices im Menü nur über `music.debug()` (nicht erfasst) |

## 8. Reproduktion

```sh
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py facts   --out docs/engineering/audio-sprint-4/baseline
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py run     --out build/audio-baseline --tier 1 --reps 3       # wartet auf einen ruhigen, entsperrten Rechner
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py run     --out build/audio-baseline --tier 2 --reps 3
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py report  --out build/audio-baseline
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py combine --out docs/engineering/audio-sprint-4/baseline --series serie-1=<Verzeichnis> --series serie-2=build/audio-baseline [--cpu-invalid serie-1]
```

Dauer: eine Serie mit zehn Szenarien × 3 Läufen brauchte 51 Minuten (Serie 1, inklusive Warten). **Die fehlenden Läufe der Serie 2** (AB-02…05, AB-09, AB-10) nach: `run --only AB-02,AB-03,AB-04,AB-05,AB-09,AB-10 --out build/audio-baseline`; angenommene Läufe bleiben erhalten. S4-39 wiederholt genau diese Szenarien nach den Eingriffen.

## 9. Abnahmekriterien

* [x] **Baselinedaten lassen sich später mit identischen Szenarien vergleichen:** feste Bedingungen (`baseline/protocol.md`), Build-Hashes (`environment.json`), 30 gültige Läufe mit Rohlogs, 12 weitere mit Rohproben, ein Befehl zum Wiederholen, Wiederholbarkeit gemessen (§6).
* [x] **Kein geschätzter Wert wird als Messergebnis präsentiert:** alles Nichtmessbare steht als `NOT MEASURED`; die CPU-Spalten der Serie 1 sind als fehlerhaft ausgewiesen und nicht verwendet.
* [x] ≥ 3 gültige Durchläufe je Benchmark (Serie 1: 10 × 3); 890M-Kennung und Buildtyp belegt (§3).
* [ ] Offen: Zuordnung zu AUDIO-01…15 (`BLOCKED`), zweite Serie für AB-02…05, AB-09, AB-10.

## 10. Tests

| # | Prüfung | Ergebnis |
|---|---|---|
| 1 | `.cache/ui-qa/bin/python -W error::ResourceWarning -m unittest tests.test_audio_baseline` | 17 Fälle **OK** (Parser, Fensterstatistik inkl. ersetzter Thread, Rohproben, Aufnahme, feste Bedingungen, Annahmeregeln, Serienvergleich, Quelltextwächter) |
| 2 | `./tools/validate --quick` (alle Dateien dieses Pakets im Baum) | **PASS** (kein Release-Gate): 592 Python-Tests OK (575 + 17 neue), Lua-Teil Exit 0, 228 s Wandzeit; 17 langsame Module und 2 lange Testdateien laut Ausgabe übersprungen |
| 3 | Freeze-Prüfung (drei Befehle aus `00-scope-and-safety.md` §5, gegen den gestageten Stand) | **0 / 0 / 0 Treffer**; `game.project` SHA-256 `ce8129984f02d4da…` unverändert |

Nicht getestet: `audio-smoke` (`NOT TESTED`, B-03), Release-Engine im Rennen, Co-op, Wetter, ein Rennneustart über das Pausenmenü (nur der Musik-Neustart ist Teil von AB-08).

## 11. Risiken, Freigaben, Rollback

* **Risiken:** Die Serie 2 ist unvollständig; die Wiederholbarkeit (§6) stützt sich auf vier Szenarien. vsync ist in den Zeitmessungen aus (wie Sprint 3): hohe GPU-Last und Lüfter während der Läufe. Das Messfenster ist 60 s (Final Lap 2 Runden, Pitstop 29 s Fixture): Eingriffe, die erst spät im Rennen wirken (Rundenwechsel, Boxenstopp), brauchen die Probe-Szenarien.
* **Freigaben:** keine (kein `game.project`, kein Manifest, keine fremde Datei).
* **Rollback:** `git revert` der S4-03-Commits; es gibt keine Laufzeitfolge. `baseline/` enthält nur Messdaten und kann gelöscht werden.

---

# Teil II — S4-39: Radeon-890M-Benchmark und Voice-Stress, vorher gegen nachher

Stand: 2026-11-28, Basis `HEAD` `ec2c473c` (Spielcode seit `a8438f09` unverändert). **Dieses Paket misst und optimiert danach, mit Freigabe des Inhabers (A-22, §19): drei Dateien des Audiodienstes (`game/core/audio/{service,pit,ambience}.lua`) sind geändert; kein `game.project`, kein Soundlimit, keine Audiodatei. Die Rohdaten (100 gültige Läufe) liegen unter `benchmark/`, die Tabelle in `benchmark-before-after.csv`.

## 12. Kurzfassung

1. **Gemessen wurde, was der Sprint 4 gekostet hat:** der Stand der Baseline S4-03 (`b22a90a`, frisch gebaut) gegen den heutigen HEAD, **auf derselben Engine**, **abwechselnd** (vorher, nachher, nachher, vorher, …) in einer Sitzung, auf der Radeon 890M (Beleg in jedem Lauf), mit den Annahmeregeln von S4-03. **12 Szenarien, je mindestens drei gültige Läufe je Seite** (AB-01 und AB-07 sieben, AB-01 zusätzlich eine A/A-Kontrolle), **100 gültige Läufe, 8 verworfene Versuche** (6 × `gpu_proof`, 2 × `other_cpu_low`: wiederholt, nie eingerechnet).
2. **Die Rechenzeit der Audio-Module je Bild ist nachweislich gestiegen, in allen 11 Rennszenarien außerhalb der Streuung:** im vollen Feld von **0,42 auf 0,64 ms** (+53 %, A/A-Kontrolle der identischen Baseline: +2,4 %), in den fünf Strecken +36 … +64 %. Zerlegt (Profilbau, §16): **vorher 0,41 ms, nachher 0,72 ms je Bild, +0,32 ms** (davon 0,07 ms außerhalb dessen, was `update_ms` des Spiels misst: Fahrdaten der zwölf Fahrer und Musikplan). Das sind **≈ 2,8 % eines 11-ms-Bildes**.
3. **Die Bildzeit ist im Mittel etwas schlechter, aber je Szenario meist nicht von der Streuung zu trennen:** im vollen Feld Median-Frametime **+5,0 %** (11,08 → 11,63 ms, sieben Läufe je Seite, Bereiche überlappen), P99 **+10,9 %**; in 7 von 11 Rennszenarien ist „nachher" langsamer, in einem gleich, in dreien schneller (Mittel der Mediane +2,8 %); fünf Einzelwerte in drei Szenarien liegen **außerhalb der Streuung** (AB-02: fps, Median, P99; AB-04: P99; AB-05: Median, §14). Einzelkart (AB-06), Cathedral (AB-03), Final Lap (AB-09) und Boxenstopp (AB-10) zeigen **keinen Nachteil**. **Ein belegter Rückgang, der über die Rechenzeit der Audio-Module (≈ 2,8 %) hinausgeht, ist nicht bewiesen.**
4. **Voices, RAM, Fehler:** höchstens 21 verwaltete Voices (Deckel 48), **0 audiobezogene Fehlerzeilen, 0 Skriptfehler, 0 übersteuerte Samples** in allen 100 Läufen; RAM +0,2 … +1,1 % (+1 … +4 MiB); im 700-s-Fenster des **11-Runden-Rennens** wächst der Speicher in beiden Ständen gleich langsam (vorher +10,8 … +15,2, nachher +8,5 … +13,9 MiB in 12 Minuten), kein Leck des neuen Stands.
5. **Optimiert (Freigabe A-22 vom Inhaber, 2026-11-28, §19):** die Audio-Rechenzeit sinkt im vollen Feld von 0,61 auf **0,54 ms je Bild (−11 %, außerhalb der Streuung)**, im Boxenstopp von 0,45 auf 0,38 ms (−15 %), in den Ereignissen von 0,63 auf 0,56 ms (−11 %), im dichten Feld −5 %; im Profil von 0,69 auf 0,60 ms (−0,085 ms, −12 %). Drei Änderungen, **verhaltensgleich** (Lautheit der Aufnahme in allen vier Szenarien unverändert, neue Prüfungen, alle 1,4 Tausend Tests grün); die Bildzeit ändert sich nicht messbar.
6. **Abnahme:** reproduzierbare Messdaten und offen gelegte Unterschiede: erfüllt (§17). **Kein Soundlimit und kein `game.project` geändert; keine Freigabe nötig, kein Limit erreicht** (Voices ≤ 21 von 48, Sound-Daten, Komponenten unberührt). **Status PARTIAL:** nur noch die Vorlage „AUDIO-01…15" fehlt weiterhin (§13); der Mehraufwand von Sprint 4 ist zu einem Viertel bis einem Drittel zurückgenommen, der Rest (Motor, Rückmeldungen, Reifen, Fahrdaten, Umgebung) ist die Arbeit der Module selbst und kein Verschwenden (§19).

## 13. Bedingungen, Abweichungen vom S4-03-Protokoll (VERIFIED, `benchmark/facts.json`)

| Punkt | Wert |
|---|---|
| Vorher | Commit `b22a90a` (S4-03), `git archive` in ein eigenes Verzeichnis, mit `./tools/defold build` gebaut; Archiv-SHA-256 `b82d5dbd78fdfc95…`, `game.project` `ce8129984f02d4da…` (**gleich** dem der S4-03-Baseline). Der Archiv-Hash der S4-03-Baseline war `bf145092…`: derselbe Commit, aber anderes Archiv (nicht bit-gleich reproduzierbar; Ursache nicht untersucht, die Zahlen von S4-03 sind deshalb **nur Gegenprobe**, nicht Bezug) |
| Nachher | HEAD `ec2c473c` (Spielcode seit `a8438f09`), `build/default`, Archiv-SHA-256 `5cf6d09c1f4dd5e2…`, `game.project` `e2e0641a6fb054cf…`. **Einziger Unterschied der `game.project` zum Vorher: `max_sound_data = 160` (Freigabe A-13).** |
| AB-11 (dichtes Feld) | das Feldprobe-Skript gibt es erst seit S4-15: **Vorher ist hier der Stand `old` von S4-15** (`build/s415-cost/old`, Archiv `43afb3fcd7729a27…`), nicht `b22a90a` |
| Engine | dieselbe Debug-Engine für alle Arme (SHA-256 `3489bb0bf269dce8…`, gleich der S4-03-Baseline) |
| Fenster | **`gamescope --backend headless` (1280×720) statt des verschachtelten Xwayland von S4-03.** Grund: der Bildschirm sperrt sich, wenn der Inhaber weg ist; das Protokoll von S4-03 hätte jeden Lauf verworfen oder die Serie stehen lassen (ein erster Versuch im verschachtelten Xwayland wurde deshalb abgebrochen, `screen_ok_during`). Gleich für **alle** Arme. Die Bildrate wird dadurch **nicht gedeckelt** (Pilot AB-01: 93 und 101 fps; verschachtelt 94 fps); die **absoluten** Zahlen sind mit S4-03 nicht gleichzusetzen, die Unterschiede zwischen den Armen schon |
| Sonst wie S4-03 | Vulkan Radeon 890M (Beleg je Lauf), vsync/Bildbegrenzung aus, Qualität HIGH, seed 731, zwölf Fahrer, Headliner (AB-12: `legendary_set`), trocken, `audio-baseline`-Profil, Aufnahme der Endmischung mit dem `wave`-Treiber, privater Netz-Namensraum, eine Engine zugleich, Annahme nur bei ruhigem Rechner (≤ 12 % fremde Last) |
| Abwechseln | in jeder Wiederholung kehrt sich die Reihenfolge der Arme um (vorher/nachher, nachher/vorher, …), damit Drift beide gleich trifft |
| Wann „echt" | ein Unterschied gilt nur als **echt (`beyond spread`)**, wenn die Bereiche (kleinster … größter gültiger Lauf) beider Seiten **nicht überlappen**, der Median um **mehr als 3 %** abweicht und beide Seiten **mindestens drei** Läufe haben; sonst `within spread`, nie als Gewinn oder Verlust gewertet. Grund: S4-03 maß 5–20 % Streuung von Serie zu Serie |
| Szenarien | Die Vorlage **AUDIO-01…15 liegt weiterhin weder im Repository noch im Paketordner (BLOCKED, wie in S4-03)**; es gelten die eigenen Kennungen AB-xx, nach den „größten Lastfällen" des Paketauftrags geordnet (`bench_ab.PRIORITY`): zwölf Fahrer (AB-01, AB-11), viele Drifts (AB-07: Drift/Landungen/Kollisionen; AB-11: Bursts und Slaloms), Boxenstopp (AB-10), 11 Runden (AB-12), Track-Wechsel (AB-08: Streckenwahl, Vorschau, Rennstart, Musikneustart), Final Lap (AB-09), dazu Einzelkart (AB-06) und die vier übrigen Strecken (AB-02…05) |
| AB-12 | neu: das längste Rennen des Spiels (Schwierigkeit `legendary_set`, 11 Runden, zwölf Karts, die KI fährt den Spieler); der Rennsmoke des Spiels ist **nicht** benutzbar (er baut ein eigenes Rennen aus fünf Fahrern und drei Runden: ein erster Versuch war deshalb ungültig und wurde verworfen). Gemessen wird ein **700-s-Fenster** (30 s Aufwärmen), das sind **etwa acht der elf Runden**; ein Zielschluss würde die Phase beenden und das Fenster ungültig machen. Die elfte Runde (Final Lap) ist nicht Teil des Fensters; die Final Lap misst AB-09 |
| Track-Wechsel | der volle Wechsel über fünf Strecken mit Speicher und Voices je Besuch ist in S4-37 gemessen (nur nachher, der Recorder fehlt im Vorher-Stand): **Vorher NOT MEASURED** |

## 14. Ergebnis (Median der gültigen Läufe, vorher → nachher; ▲ = nachher schlechter und außerhalb der Streuung)

| Szenario | Fall | n | fps | Median-Frametime ms | P99 ms | RAM max MiB | Audio-Update ms/Bild | Voices max |
|---|---|---|---|---|---|---|---|---|
| AB-01 | zwölf Fahrer, volles Feld | 7/7 | 90,0 → 85,8 (−4,6 %) | 11,08 → 11,63 (+5,0 %) | 22,46 → 24,90 (+10,9 %) | 402,9 → 407,1 | 0,420 → 0,641 (+52,6 %) ▲ | 14 → 15 |
| AB-11 | zwölf Fahrer, dichtes Feld (Stress); Vorher = S4-15 `old` | 3/3 | 108,9 → 105,9 (−2,7 %) | 8,96 → 9,15 (+2,1 %) | 15,74 → 16,34 (+3,8 %) | 386,5 → 387,1 | 0,425 → 0,529 (+24,5 %) ▲ | 13 → 14 |
| AB-07 | Drifts, Landungen, Kollisionen, Pause | 7/7 | 100,8 → 95,5 (−5,3 %) | 9,81 → 10,52 (+7,2 %) | 20,33 → 21,66 (+6,5 %) | 393,1 → 397,3 | 0,444 → 0,656 (+47,7 %) ▲ | 14 → 14 |
| AB-10 | Boxenstopp mit Mannschaft | 3/3 | 76,3 → 79,4 (+4,0 %) | 13,14 → 13,14 (0,0 %) | 24,34 → 25,70 (+5,6 %) | 390,5 → 393,7 | 0,313 → 0,467 (+49,2 %) ▲ | 7 → 6 |
| AB-09 | Final Lap | 3/3 | 125,8 → 122,2 (−2,8 %) | 7,94 → 7,87 (−0,9 %) | 13,73 → 13,78 (+0,4 %) | 388,5 → 391,9 | 0,335 → 0,410 (+22,4 %) ▲ | 16 → 18 |
| AB-12 | 11 Runden (≈ 8 gemessen) | 3/3 | 91,5 → 85,9 (−6,1 %) | 11,02 → 11,63 (+5,5 %) | 22,28 → 25,66 (+15,2 %) | 413,6 → 415,0 | 0,395 → 0,607 (+53,7 %) ▲ | 16 → 16 |
| AB-08 | Menüs, Streckenwahl, Rennstart, Musikneustart | 3/3 | 419,8 → 412,2 (−1,8 %) | 2,14 → 2,18 (+1,9 %) | 4,09 → 4,21 (+2,9 %) | 145,5 → 146,2 | NOT MEASURED (kein Rennen) | – |
| AB-06 | Einzelkart | 3/3 | 128,5 → 135,3 (+5,3 %) | 7,54 → 7,11 (−5,7 %) | 13,88 → 14,03 (+1,1 %) | 382,8 → 386,1 | 0,261 → 0,315 (+20,7 %) ▲ | 10 → 12 |
| AB-02 | Razorline Riot | 3/3 | 89,8 → 85,2 (−5,1 %) ▲ | 11,29 → 12,07 (+6,9 %) ▲ | 21,68 → 23,62 (+8,9 %) ▲ | 478,5 → 480,0 | 0,428 → 0,693 (+61,9 %) ▲ | 17 → 16 |
| AB-03 | Into the Cathedral | 3/3 | 89,0 → 94,4 (+6,0 %) | 10,90 → 10,31 (−5,4 %) | 22,51 → 21,51 (−4,4 %) | 293,9 → 296,6 | 0,453 → 0,614 (+35,5 %) ▲ | 16 → 15 |
| AB-04 | Thunderforge | 3/3 | 98,4 → 89,7 (−8,8 %) | 9,82 → 10,94 (+11,4 %) | 19,93 → 22,39 (+12,3 %) ▲ | 310,8 → 314,1 | 0,440 → 0,701 (+59,3 %) ▲ | 17 → 17 |
| AB-05 | Frostfire Run | 3/3 | 95,2 → 92,3 (−3,1 %) | 10,14 → 10,66 (+5,1 %) ▲ | 20,90 → 21,08 (+0,9 %) | 302,2 → 304,5 | 0,382 → 0,625 (+63,6 %) ▲ | 21 → 19 |

* **Streuung gegen Unterschied:** die **A/A-Kontrolle** (dieselbe Baseline zweimal im selben Block, je 3 Läufe von AB-01) unterscheidet sich um 1,0 % (fps), 0,2 % (Median-Frametime), −0,9 % (P99) und 2,4 % (Audio-Update); **die Maschine driftet aber über eine Stunde um bis zu etwa 8 %** (die späteren Läufe 4–7 der Baseline sind langsamer als 1–3: 87–90 gegen 91–98 fps). Deshalb die paarweise Abwechslung und die Regel „echt".
* **Audio-Update ist die einzige Größe, die in allen Szenarien klar und gleichgerichtet steigt** (+21 … +64 %, A/A +2,4 %). Die Bildzeit ist in 7 von 11 Szenarien schlechter (in einem gleich, in dreien besser), im Einzelnen aber meist innerhalb der Streuung (nur AB-02, AB-04 P99 und AB-05 außerhalb).
* **RAM** +0,2 … +1,1 % (1 … 4 MiB); einzelne Läufe beider Seiten haben +25 … +50 MiB Spitzen (Zuordnung des Treibers, in beiden Ständen, z. B. `AB-06 before` 425 MiB, `AB-01 after` 452 MiB): zweigipfelig, kein Fehler des Audios.
* **11 Runden:** Speicherzunahme zwischen Minute 1–2 und der letzten Minute: vorher +15,2 / +10,8 / +13,0 MiB, nachher +8,5 / +11,1 / +13,9 MiB; die gleichen 16 verwalteten Voices; **0 Fehlerzeilen**; die Lautheit der Aufnahme im Fenster ist im Nachher-Stand in allen Läufen um **0,2 LU niedriger** (AB-12 −20,9 → −21,1 LUFS, AB-01 −22,1 → −22,3): eine gleichbleibende, kleine Pegeländerung der Mischung, kein Messfehler (Ursache nicht untersucht).

## 15. Zerlegung nach Funktionen (AB-01, je 3 Läufe, `racing.audio_crowd=0`, `racing.music_final=old`, `racing.music_chase=off` im selben Nachher-Archiv)

Keiner der drei Schalter senkt die Rechenzeit der Audio-Module: **0,647 / 0,664 / 0,666 ms** gegen **0,641 ms** mit allem. Die Bildzeit dieser Arme (80 … 85 fps, 73 fps ohne Chase) liegt in derselben Streuung bzw. am Ende der Stunde im Drift; sie ist **nicht** als Kosten der Funktionen zu lesen. **Das Publikum, der Final-Lap-Übergang und der Chase-Mix sind nicht die Ursache des Anstiegs.**

## 16. Wo die Zeit hingeht (Profil, `benchmark/profile/`, Scratch-Bauten mit Zeitnehmern, am Spiel ändert sich nichts)

Wanduhrzeit je Modul des Audioschritts, Mittel je Bild über das Rennen (AB-01, zwei Läufe je Stand, im Nachher vier):

| Modul | vorher ms | nachher ms | Differenz | Paket, das das Modul einführte oder erweiterte (aus den Paketnamen, nicht gemessen) |
|---|---:|---:|---:|---|
| Fahrdaten des menschlichen Karts (`drive_state`: ein Adapter, im Co-op zwei; außerhalb von `update_ms`) | – | 0,049 | +0,049 | S4-10 |
| Musikplan lesen (`music_state`, außerhalb) | – | 0,019 | +0,019 | S4-28 |
| Hörer (`listener.sync`) | – | 0,026 | +0,026 | S4-13 |
| Motor (`engine.step`) | 0,122 | 0,185 | +0,062 | S4-11/12 |
| Rückmeldungen (`feedback.step`) | 0,054 | 0,094 | +0,040 | S4-17…19 |
| Umgebung (`ambience.step`) | 0,141 | 0,210 | +0,069 | S4-22…26 |
| Boxenstopp (`pit.step`) | 0,007 | 0,034 | +0,027 | S4-20/21 |
| Reifen | 0,070 | 0,077 | +0,007 | S4-17 |
| Wetter, Publikum, Crash | 0,011 | 0,027 | +0,016 | S4-26/27 |
| **Summe** | **0,406** | **0,721** | **+0,316** | |

Die Summe des Blocks, den das Spiel als `update_ms` misst, ist 0,41 → 0,65 (das Spiel selbst: 0,42 → 0,64: die Zeitnehmer verfälschen kaum); **0,07 ms Fahrdaten (ein Adapter für das menschliche Kart) und Musikplan stehen außerhalb dieser Messung** (die Zahl `update_ms` unterschätzt die Kosten des Audios seit S4-10). Die drei größten Posten sind Umgebung, Motor und Rückmeldungen (zusammen 0,49 ms von 0,72).

**Berichtigung:** in der ersten Fassung dieses Teils stand, `drive_state.update` prüfe die zwölf Fahrer je Bild. Das ist falsch: `state.drive` hat nur Adapter für die **menschlichen** Karts (`session.lua`: `drive={[1]=…}`, im Co-op `[2]`); die 0,049 ms sind **ein** Adapter. Der Kandidat „Fahrdaten seltener für nicht hörbare Fahrer" gibt es deshalb nicht. Die Optimierung steht in §19. **`game.project`: kein Änderungsvorschlag nötig** (Voices ≤ 21 von 48, `max_sound_data = 160` unverändert).

## 17. Abnahme

* **Reproduzierbare Messdaten und transparente Unterschiede:** erfüllt. `benchmark-before-after.csv` (375 Zeilen: Szenario × Gegenarm × Größe, Median [kleinster … größter], n, Unterschied in %, gepaarter Unterschied, Urteil, Archiv-Hashes), `benchmark/runs.csv` (100 Läufe), `benchmark/raw/<Lauf>/{run.json, engine.log.gz, samples.csv.gz}`, `benchmark/facts.json` (Hashes), `benchmark/profile/`, für die Optimierung `benchmark-optimization.csv` und `benchmark/optimization/`.
* **Keine Änderung ohne Freigabe an globalen Soundlimits:** erfüllt (nichts berührt; Test `test_audio_bench` prüft `game.project`, `game/render`, `native`). Die drei Dateien des Audiodienstes (§19) sind mit ausdrücklicher Freigabe (A-22) geändert.
* **3+ Wiederholungen je Szenario:** erfüllt (3, 7 bei AB-01/AB-07), CSV, Logs, Build-Hashes vorhanden.

## 18. Grenzen, `NOT MEASURED`, Risiken, Reproduktion, Rollback

* `NOT MEASURED`: OpenAL-/PipeWire-Unterläufe, Audiolatenz, GPU-Takt/Temperatur, die Defold-Sound-Instanzen der Engine (kein Messweg, wie in S4-03); Track-Wechsel vorher (§13); die elfte Runde von AB-12; ein Release-Build im Rennen.
* Die Zahlen gelten für **diese Maschine** (Ryzen AI 9 HX 370, CPU-Regler `powersave`, `scaling_max_freq` 2,0 GHz) und das **Headless-Fenster**; sie sind keine Aussage über andere Hardware oder ein 144-Hz-Fenster. Die Bildrate liegt mit 76 … 135 fps durchweg über 60; **auf einem 60-Hz-Bildschirm mit vsync (der Voreinstellung des Spiels) bleibt die Rechenzeit des Audios (≈ 0,3 ms) unter den 5 ms Reserve eines 11-ms-Bildes.**
* Der Vorher-Stand ist nicht bit-gleich dem der S4-03-Messung (§13); die Zwillinge dieses Pakets (Vorher und Nachher in einer Sitzung) sind der Bezug.
* Reproduktion: `.cache/ui-qa/bin/python tools/audio_pipeline/bench_ab.py facts|run|report` (Aufruf unter `gamescope --backend headless -W 1280 -H 720 -w 1280 -h 720 -r 60 -- …`, `--display headless`); der Vorher-Stand mit `git archive b22a90a | tar -x -C build/s439/tree_b22a90a` und `DEFOLD_CACHE=<repo>/.cache/defold ./tools/defold build` in diesem Verzeichnis, danach nur `game.projectc/.arcd/.arci/.dmanifest` kopieren (`benchmark/facts.json` hält die Hashes); je Stufe `build/s439/stage.sh` (nicht eingecheckt).
* Rollback: `git revert` der S4-39-Commits; zur Laufzeit gibt es nichts zurückzunehmen.

## 19. Optimierung (Freigabe A-22 des Inhabers, 2026-11-28: „alles freigabe und wenn du was hast bitte optimieren und fixen")

**Was geändert ist (drei Dateien, verhaltensgleich):**

1. **`game/core/audio/service.lua`: eine Stimme bekommt Lautstärke, Stereoposition und Tonhöhe nur noch, wenn sie sich ändert.** Sechs Module setzen die Werte ihrer laufenden Schleifen jedes Bild; die meisten sind die, die die Stimme schon hat. Der native Aufruf mit demselben Wert ändert nichts; der zuletzt gesendete Wert steht auf dem Handle der Stimme (`applied_gain`, `applied_pan`, `applied_pitch`; ein Handle wird nie wiederverwendet, `voices.allocate` legt für jede Stimme eine neue Tabelle an, eine neue Stimme bekommt also immer ihren ersten Wert), und die `{play_id}`-Tabelle des Aufrufs wird einmal je Stimme gemacht. Nur der Weg je Stimme (`sound.set_gain`/`sound.set_pan` mit `play_id`) überspringt; der Rückfall auf Komponenteneigenschaften (älterer Engine-Stand, Test-Double) ruft wie bisher.
2. **`game/core/audio/pit.lua`: die Boxenstopp-Schicht arbeitet nur in Bildern, in denen eine Crew arbeitet.** Die Sichtbarkeit (`M.visible`) wird erst bei einem Kart in `PIT_SERVICING` berechnet (nur dort wird sie gelesen), die Liste der Momente erst beim ersten Moment, die Sortierfunktion ist eine eigene Funktion, und der leere Satz der gespielten Marker wird nicht in jedem Bild neu angelegt.
3. **`game/core/audio/ambience.lua`: ein Landmal jenseits seines Radius wird nicht gerechnet.** Ab dem Radius ist die Lautstärke genau 0 (`listener.ambient`: `(1-min(1,d/radius))^2`) und die Stereoposition liest niemand; `M.emitter_spatial` gibt dafür `0,0` zurück und lässt die Trigonometrie aus; alles andere und jede Eingabe, die keine einfache endliche Zahl ist, geht wie vorher durch `M.spatial`. Die Sortierfunktion der Landmarken ist eine eigene Funktion.

**Nicht umgesetzt, mit Begründung:** die Landmarken-Sortierung mit 10 Hz (würde die Reihenfolge bei Gleichstand ändern, Gewinn gering), die Fahrdaten seltener (gibt es nicht: ein Adapter, §16), eine Auslagerung von Motor, Rückmeldungen und Reifen (das ist die Arbeit der Module, ohne Verhaltensänderung nicht zu kürzen).

**Prüfung der Verhaltensgleichheit:** neue Lua-Suite `tests/audio_redundant_calls.lua` (beide Interpreter) mit `tests/test_audio_redundant_calls.py`: derselbe Wert dreimal sendet einmal, ein neuer Wert sofort, ein Zurückgehen auf einen früheren Wert ist eine Änderung, NaN wird wie vorher nie gesendet, eine neue Stimme bekommt ihre ersten Werte auch bei gleichem Wert wie die vorige, ein anderer Zugangsfaktor erreicht die Stimme, der Rückfallweg ruft jedes Mal, die Pan-/Gain-/Speed-Aufrufe stehen nur im Dienst, und 2000 Zufallsfälle belegen, dass `M.emitter_spatial` dieselbe Lautstärke wie `M.spatial` gibt (und dieselbe Stereoposition innerhalb des Radius); die Suite scheitert am alten Code. Alle bestehenden Audio-Suiten (Stimmenlebenszyklus, Boxenstopp, Landmarken, Zugang, Gruppen) laufen unverändert grün. **Aufnahme:** die Lautheit der Endmischung ist in allen vier Szenarien vor und nach der Optimierung gleich (AB-01 −22,3 / −22,3, AB-07 −22,5 / −22,5, AB-10 −23,5 / −23,5, AB-11 −22,9 / −22,9 LUFS).

**Messung (`benchmark-optimization.csv`, `benchmark/optimization/`):** derselbe A/B-Läufer, abwechselnd, `after` (HEAD vor der Optimierung) gegen `opt` (mit den drei Dateien), Engine dieser Stufe `a4a9d86d…` (die Engine wurde beim Bauen neu erzeugt; beide Arme laufen auf derselben); AB-01 mit dem Stand von S4-03 als Bezug.

| Szenario | n | Audio-Update ms/Bild nachher → optimiert | Median-Frametime ms | P99 ms | Urteil Audio-Update |
|---|---|---|---|---|---|
| AB-01 volles Feld | 3/3 | 0,606 → 0,538 (−11,2 %); Baseline S4-03 0,404 | 10,61 → 10,85 (+2,3 %) | 22,59 → 22,16 (−1,9 %) | außerhalb der Streuung |
| AB-07 Ereignisse, Pause | 7/7 | 0,628 → 0,559 (−11,0 %) | 9,76 → 9,61 (−1,5 %) | 20,56 → 20,33 (−1,1 %) | −11 % gepaart −11,8 %, Bereiche überlappen |
| AB-10 Boxenstopp | 7/7 | 0,446 → 0,379 (−15,0 %) | 11,09 → 11,40 (+2,8 %) | 20,59 → 22,23 (+8,0 %) | −15 % gepaart −11,5 %, Bereiche überlappen |
| AB-11 dichtes Feld | 3/3 | 0,540 → 0,513 (−5,0 %) | 8,77 → 8,49 (−3,2 %) | 16,15 → 15,98 (−1,1 %) | innerhalb der Streuung |

Das Ergebnis im Profil (AB-01, zwei Läufe je Seite, `benchmark/optimization/profile/`): Summe 0,689 → 0,604 ms je Bild (**−0,085 ms**), davon Umgebung −0,060, Boxenstopp −0,017, Motor −0,006. **Die Optimierung nimmt ein Viertel (Profil: 0,085 von 0,316 ms) bis ein Drittel (AB-01: 0,068 von 0,202 ms) des Mehraufwands von Sprint 4 zurück** (AB-01: 0,404 Baseline, 0,606 nachher, 0,538 optimiert). **Die Bildzeit ändert sich nicht messbar** (alle sechs Frame-Größen in allen vier Szenarien innerhalb der Streuung; ein erster Lauf mit drei Wiederholungen zeigte in AB-10 einen P99 „+13 %" außerhalb der Streuung, der bei sieben Wiederholungen auf +8 % innerhalb der Streuung zurückging: Rauschen, nicht Folge der Änderung). Ein erster Zwischenstand (nur Änderung 1 und 2, drei Wiederholungen, auf einer anderen Engine-Erzeugung, nicht aufbewahrt) hatte AB-01 −7 %, AB-10 −14 %, AB-11 −15 % ergeben.

**Gefundene Mängel der Messung selbst (behoben im Bericht):** `update_ms` des Spiels misst nur den Block von `listener.sync` bis zum Boxenstopp und lässt `drive_state` und den Musikplan (0,07 ms) aus; ich habe die Zahl **nicht** umdefiniert (S4-03 und alle Vergleiche rechnen mit ihr), sondern die Lücke hier und in §16 ausgewiesen. **Nicht angefasst:** die Pegeländerung von 0,2 LU nachher gegen S4-03 (Ursache unbekannt, kein Mangel), die offenen Entscheidungen früherer Pakete (Loop-Naht der Cathedral, `machine_reign` v1, q5-Musik, Aufteilung der unbestätigten Stopps in `voices.lua`): sie betreffen Audiodateien und Gehör, nicht die Rechenzeit.

