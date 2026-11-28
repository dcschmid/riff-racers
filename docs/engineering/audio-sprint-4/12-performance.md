# Sprint 4 (Audio) — S4-03: Spiel-Audio-Baseline und Testmatrix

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
