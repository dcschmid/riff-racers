# Sprint 4 (Audio) — S4-03: Spiel-Audio-Baseline und Testmatrix

Stand: 2026-11-22, Basis `HEAD` `51c134f` (Sprint 3 enthalten; S4-01 und S4-02 darüber). Paket S4-03 (Teilbereich A, Audit und Schutz). **Dieses Paket ändert keine Laufzeit-, Audio- oder Konfigurationsdatei**; es fügt Messwerkzeug, Test, Protokoll und Dokumentation hinzu.

Kennzeichnung wie in den gemeinsamen Regeln: `NOT MEASURED`, `NOT TESTED`, `BLOCKED`, `PARTIAL`. **VERIFIED** = in diesem Paket an Dateien, Läufen oder Befehlen belegt.

## 1. Kurzfassung

* **Status PARTIAL.** Das **Messwerkzeug**, das **feste Protokoll** (9 Szenarien) und die **Annahmeregeln** stehen und sind getestet. **Es gibt in diesem Paket keine Baseline-Messzahlen**: Die geforderten drei gültigen Durchläufe je Szenario wurden **nicht** gefahren. Der Inhaber hat entschieden, **später** zu messen (siehe §2).
* **Grund:** Seit mindestens zwei Stunden belegt ein fremder Prozess (`llama-server`, PID 221566) etwa 850–900 % CPU von 24 Threads, und der Bildschirm war zeitweise gesperrt (`kscreenlocker_greet`). Beides verfälscht jede Frametime; das Werkzeug lehnt solche Läufe ab (§4). Ich beende oder drossele fremde Prozesse nicht und verhindere die Sperre nicht.
* **Kein geschätzter Wert** steht als Messergebnis in diesem Bericht. Die Zahlen aus den Probeläufen des Werkzeugs (§5) sind **nicht abgenommen**, stehen unter Fremdlast und dienen allein dem Nachweis, dass jeder Messweg funktioniert.
* **Alle sechs Stufe-1-Szenarien laufen im Werkzeug Ende zu Ende** (Fixture, Menü, Final Lap, Pitstop, Einzelkart, volles Feld): Pass-Marker erreicht, Aufnahme der Endmischung nicht still, Mischthread `sound` messbar, `AUDIO_DEBUG` gelesen, Radeon 890M belegt. Abgelehnt wurden sie ausschließlich von den Umgebungsprüfungen (`quiet_start`, `other_cpu_low`, `screen_ok_during`) beziehungsweise (AB-01, AB-06) von einer Prüfung, die danach korrigiert wurde (B-05).
* **Wiederaufnahme mit einem Befehl**, sobald der Rechner ruhig und entsperrt ist (§7).

## 2. Entscheidung und Blockade

| Punkt | Befund |
|---|---|
| Vorlage „AUDIO-01 bis AUDIO-15“ | liegt weder im Repository noch im Paketordner (`BLOCKED`, wie VFX-01…11 in Sprint 3). Das Protokoll benutzt eigene IDs `AB-01…AB-10` für die im Paket genannten Fälle (Einzelkart, volles Feld, Pitstop, Final Lap, Menüs, Neustart) und behauptet **keine** Zuordnung zu AUDIO-xx |
| Fremdlast | `ps` zeigte `llama-server` mit 853–901 % CPU, `uptime` Last 8,3–11; in den Probeläufen lag die Last außerhalb des Engine-Prozesses zwischen 1,8 % (zufällig ruhiger Moment) und 48 % (`other_cpu_pct` in `tool-test/*/run.json`) |
| Bildschirmsperre | Während der Probeläufe lief `kscreenlocker_greet` (mindestens 5 Minuten, `ps`); das Werkzeug hat es in `screen_ok_during` gezählt. Nach der Entsperrung blieb nur die CPU-Last |
| Entscheidung des Inhabers | Frage nach dem Vorgehen (Last pausieren / unter Last markiert messen / später messen): **„Später messen“** |
| Folge | Keine Baseline-Zahlen in diesem Paket. Abnahmekriterium 1 („Baselinedaten lassen sich später mit identischen Szenarien vergleichen“) ist **vorbereitet, nicht erfüllt**; Kriterium 2 („Kein geschätzter Wert“) ist erfüllt |

## 3. Fixierter Test-Build (VERIFIED, `baseline/environment.json`)

| Punkt | Wert |
|---|---|
| Commit | `51c134ffb6af…` (Branch `feat/sprint4-audio-forge`), Arbeitsbaum der verfolgten Dateien sauber |
| Archiv | `build/default/game.arcd`, SHA-256 `bf145092f6b7f0aad8108529acf216cd61d29b7bb70446790c7b95e8a314d93c`, 180 190 852 Byte, frisch gebaut mit `./tools/defold build` (Exit 0, 5 min 20 s) |
| Engine | Debug-Engine Defold **1.14.1**, `build/engines/debug/combined/x86_64-linux/dmengine`, SHA-256 `3489bb0bf269dce8…`, 7 512 832 Byte, ohne Automation-Bridge/ImGui-Erweiterung |
| `game.project` | SHA-256 `ce8129984f02d4da…` (unverändert seit Sprint 3); `[sound]`: `max_component_count=192`, `max_sound_instances=48`, `stream_enabled=0`, `use_linear_gain=1` |
| Rechner | AMD Ryzen AI 9 HX 370 (24 logische CPUs), 47 939 MiB RAM, Fedora 44 (KDE Plasma, Wayland), Kernel 7.3.4-200; CPU-Regler `powersave` (`amd-pstate-epp`), `scaling_max_freq` 2,0 GHz (so auch in `sprint-6/09-performance.md` als Benutzereinstellung geführt) |
| GPUs | Radeon 880M/890M (iGPU, **Referenz**) und RTX 5070 Laptop (nur Offline-Erzeugung); die Engine sieht über `VK_DRIVER_FILES` nur den Radeon-Treiber |
| Engine-Gerät im Log | `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, Backend `ADAPTER_FAMILY_VULKAN`, amdgpu-fdinfo des Engine-Prozesses vorhanden (in allen sechs Probeläufen) |
| Audiogerät der Engine | OpenAL Soft, Gerät `default`, **48 kHz**, eigener Mischthread (`useThread: 1`, Threadname `sound`) |
| Auflösung, Grafik | 1280×720 im privaten verschachtelten Xwayland, Qualität HIGH, dynamische Auflösung aus, vsync/Frame-Limit aus (Laufzeitkonfiguration, `game.project` unverändert) |
| Aufnahmekonfiguration | Endmischung per OpenAL-`wave`-Treiber (`ALSOFT_DRIVERS=wave`, `ALSOFT_CONF`), 48 kHz Stereo; keine Aufnahme über PipeWire (B-03) |
| Rennstrecke, Szenario | je Szenario in `baseline/protocol.md` §3 |

Der Archiv-Hash vor dem Neubau war `aac99f04e2ea6836…` (Datei vom 2026-11-22 11:19). Der Neubau am HEAD lieferte `bf145092f6b7f0aa…`: **das vorhandene Archiv entsprach nicht dem Stand von HEAD**, und ein erster Probe-Build meldete „4 race inputs are newer than build/default“. Jede Messung muss deshalb mit `facts` den Archiv-Hash belegen (B-04).

## 4. Messwege und Annahmeregeln (VERIFIED, `baseline/protocol.md` §1–§4)

| Größe (Paketauftrag) | Messweg | Vorhanden? |
|---|---|---|
| FPS, Median-, P99-Frametime | `RENDER_BENCHMARK` des Spiels (alle Einzelbilder des 60-s-Fensters) | ja (AB-01, AB-02…06); in den Probes nur als `RR_PERF`-Fenstermediane |
| Prozess-RAM | `VmRSS`/`VmHWM` alle 0,5 s | ja |
| **aktive Audio-Voices** | `AUDIO_DEBUG` (`racing.audio_debug=1`): `voices`, `loops`, `tyre_loops`, kumulativer `peak`, alle 5 Rennsekunden | ja (verwaltete Stimmen des Audiodienstes, **nicht** die Defold-Sound-Instanzen) |
| Audio-Rechenzeit | `AUDIO_DEBUG` `update_ms`/`mean_ms`/`p95_ms` (Audiomodule je Bild) und CPU des Threads `sound` | ja |
| **Audiofehler** | `ERROR:`/`WARNING:`-Zeilen des Engine-Logs (audiobezogen getrennt gezählt), `ERROR:SCRIPT:`; Aufnahme auf Stille, Übersteuerung und Aussetzer (längste Stille) | ja; OpenAL-/PipeWire-**Unterläufe**: `NOT MEASURED` (kein Messweg) |
| Ladezeit | `RR_EV`-Phasen (`countdown`, `racing`) seit Prozessstart | ja (Rennszenarien) |
| Pegel der Endmischung | Aufnahme, Lautheit/True Peak im Messfenster (`ffmpeg ebur128`) | ja |
| GPU, Last Dritter | amdgpu-fdinfo; Systemlast außerhalb des Prozesses | ja |
| Release-Engine im Rennen, GPU-Takt/Temperatur, Audiolatenz | — | `NOT MEASURED` |

**Annahmeregeln** (`checks` je Lauf, alle gleichzeitig): Exit 0 oder Pass-Marker, gültiger Benchmark, Radeon-890M-Beleg, Bildschirm entsperrt und an (alle 2 s), vor dem Start drei Proben à 5 s unter 12 % Last und keine fremde Engine, im Fenster ≤ 12 % fremde Last, Aufnahme nicht still, keine `ERROR:SCRIPT:`. Das Werkzeug **wartet** auf diesen Zustand (bis 3 h je Lauf) und zählt abgelehnte Läufe nie in die Auswertung. Ein mit `--ungated` oder `--set` gestarteter Lauf kann **nie** angenommen werden.

## 5. Probeläufe des Werkzeugs (keine Messung)

Je ein Lauf pro Szenario, **ungated** (Last und Sperre ignoriert, daher `accepted=false`). Belege: [`baseline/tool-test/<Lauf>/run.json`](baseline/tool-test/) und `engine.log` (Pfade und Benutzername ersetzt). **Die Frametimes und Lautheiten dieser Läufe nicht als Baseline verwenden.**

| Lauf | Szenario | Ergebnis des Probelaufs | Abgelehnt durch |
|---|---|---|---|
| `AB-07_r1` | Fixture (36 s) | `AUDIO_FIXTURE_PASS peak=19`, Exit 0, 39,5 s; Aufnahme nicht still, 0 übersteuerte Samples; Mischthread `sound` messbar | `quiet_start`, `other_cpu_low`, `screen_ok_during` |
| `AB-08_r1` | Menü + Neustart der Musik | `MUSIC_MENU_PASS banks=3 voices=1`, Exit 0, 43,6 s; kein Rennen, daher keine Phasen und kein `AUDIO_DEBUG` (**Ladezeit und Voices `NOT MEASURED`**) | `quiet_start`, `other_cpu_low`, `screen_ok_during` |
| `AB-09_r1` | Final Lap | Final-Lap-Antwort (`mode=final`, ab Rennsekunde ~75) und Ergebnismusik gelesen, Ende 10 s danach (154 s) | `quiet_start`, `other_cpu_low` |
| `AB-10_r1` | Pitstop | `AUDIO_PIT_NATIVE_PASS services=1 duck_gain=0.5664 restored_gain=0.8000`, Exit 0, 29 s | `quiet_start`, `other_cpu_low` |
| `AB-06_r1` | Einzelkart | Benchmark gültig (ein fahrendes Kart, 5 Fahrer in der Sitzung), Exit 0, 98,5 s | `benchmark_valid`\*, `other_cpu_low`, `quiet_start` |
| `AB-01_r1` | volles Feld | Benchmark gültig (12 Fahrer), Exit 0, 97,9 s | `benchmark_valid`\*, `quiet_start`, `screen_ok_during` |

\* Die Prüfung verlangte `hardware == "hardware"` aus dem Benchmark; das Spiel meldet dort `unverified` (Lua kann die GPU nicht prüfen, B-05). Die Prüfung ist danach entfernt; der Radeon-Beleg kommt aus dem Engine-Log und dem fdinfo. Die Läufe selbst wurden vor der Korrektur gefahren und sind deshalb als abgelehnt belegt.

Frühere, verworfene Versuche (nur als Beleg der Fehlersuche, `baseline/tool-test/*-erster-versuch/`): `AB-09` mit `racing.devtools=1` lief ins Zeitlimit (420 s) ohne `MUSIC_PROBE_PASS`; `AB-10` mit Autoplay ließ den QA-Piloten ins Leere laufen (`Scenario deadline exceeded`, 16 494 Fehlerzeilen, Log gekürzt).

## 6. Befunde

| ID | Befund | Beleg | Folge |
|---|---|---|---|
| B-01 | Die Vorlage AUDIO-01…15 fehlt (`BLOCKED`) | Paketordner und Repository durchsucht | eigene IDs `AB-xx`, keine Zuordnung behauptet |
| B-02 | **Die Musik-Probe (`audio-smoke --mode music`, `racing.music_probe=1`) erreicht ihren Pass-Marker `MUSIC_PROBE_PASS` in diesem Build nicht**: Rennen, Final-Lap-Antwort und Ergebnismusik laufen, die Probe wartet aber auf den App-Zustand `RESULTS` mit `results_final` (`game/app/music_probe.lua:36`), den sie in 420 s nicht erreicht (zwei Läufe, mit und ohne `racing.devtools`). **Ursache nicht geprüft**; Vermutung (NOT VERIFIED): die Probe stammt aus der Zeit vor dem Riff-Rewind-Angebot nach dem Ziel (`rewind_flow.finish` in `game/app/results_flow.lua`) | `tool-test/AB-09_r1-erster-versuch/engine.log`; zweiter Lauf `tool-test/AB-09_r1` | AB-09 endet 10 s nach dem Start der Ergebnismusik; der Befund geht an S4-38 (sicherer Audio-Smoke) |
| B-03 | **Die Aufnahme über eine PipeWire-Null-Senke liefert auf diesem Rechner nur Stille**: ein einfaches `paplay` (Sinuston, 6 s) in eine frische `module-null-sink`, aufgenommen mit `parecord` vom `.monitor`, ergibt `peak = 0.0` (vier Aufnahmen, auf dem Host und im privaten Netz-Namensraum), obwohl `pactl` die Wiedergabe als Eingang der Senke und die Senke als `RUNNING` zeigt und `pw-top` die Knoten ohne Takt (QUANT 0) führt. Das WirePlumber-Journal enthält `failed to activate item: Object activation aborted: proxy destroyed`. Das passt zur Sprint-3-Notiz „nach Neustart stumme Null-Senke (audio-smoke)“. `tools/validation/audio_probe.py` bricht bei stiller Aufnahme ab (`recording is silent`); **`audio-smoke` wurde in diesem Paket nicht gefahren (`NOT TESTED`)** | Testfolge in dieser Sitzung (Ergebnis `peak 0.0` in vier Aufnahmen) | die Baseline nimmt die Endmischung mit OpenAL-`wave` auf (verifiziert: nicht still, 48 kHz); PipeWire-Aufnahme bleibt Option `--capture pulse`. Für S4-38 relevant |
| B-04 | Das vorhandene Archiv entsprach nicht dem Stand von HEAD (Hash vor/nach dem Neubau verschieden, `capacity`-Warnung) | §3 | jede Messreihe braucht `facts` mit Archiv-Hash; vor Messungen immer `./tools/defold build` |
| B-05 | Das Feld `hardware` des Benchmarks lautet `unverified` (die GPU lässt sich in Lua nicht prüfen) | `tool-test/AB-06_r1/run.json` | Radeon-Nachweis aus Engine-Log (`Vulkan device selected … Radeon 890M`) und amdgpu-fdinfo |
| B-06 | `RR_PERF` (Fenster-Frametimes) braucht zusätzlich `racing.devtools_perf=1`; `racing.devtools=1` allein liefert nur `RR_EV` | `RR_DEVTOOLS {"…","perf":false}` im Log | im Protokoll gesetzt |
| B-07 | Die Einzelkart-Fixture (`racing.lap_probe`) startet eine Sitzung mit **5** Fahrern (ein fahrendes Kart, Rest geparkt), nicht mit 1 | `RENDER_BENCHMARK … "racers":5` | im Protokoll so benannt |
| B-08 | Der Pitstop-Fall braucht den QA-Piloten (`racing.autoplay=0`); mit Autoplay fährt das Kart nie in die Boxengasse | `tool-test/AB-10_r1-erster-versuch` | Konfiguration korrigiert |
| B-09 | `pactl` meldet „Invalid non-ASCII character“ auf der deutschen Oberfläche und liefert lokalisierte Texte | Lauf mit `pactl info` | Aufrufe mit `LC_ALL=C` und ohne Fehlerausgabe |
| B-10 | Während der Probeläufe war die Last Dritter schwankend: `other_cpu` 1,8 % bis 48 %; **ein ruhiger Moment ist nicht ein ruhiger Lauf** | `other_cpu_pct` je `run.json` | das Gate fordert drei ruhige 5-s-Proben vor dem Start und ≤ 12 % im Fenster |

## 7. Wiederaufnahme (ein Befehl je Stufe)

```sh
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py facts --out docs/engineering/audio-sprint-4/baseline
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py run    --out build/audio-baseline --tier 1 --reps 3     # wartet auf einen ruhigen, entsperrten Rechner (Laufzeit der sechs Probeläufe zusammen 7,7 min je Wiederholung, also ≈ 25 min für drei Wiederholungen plus Start und Wartezeit)
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py run    --out build/audio-baseline --tier 2 --reps 3     # die übrigen vier Strecken (≈ 20 min)
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py report --out build/audio-baseline
```

Vorher: `llama-server` (oder andere schwere Last) pausieren, Bildschirm entsperren und die Sperrzeit verlängern (Entscheidung des Inhabers; das Werkzeug verhindert die Sperre nicht). Die Läufe sind wiederaufnehmbar (angenommene Läufe bleiben). Danach `raw/`, `runs.csv`, `summary.csv`, `summary.json` nach `docs/engineering/audio-sprint-4/baseline/` übernehmen und diesen Bericht um die Ergebnistabelle ergänzen. **S4-39 (Radeon-890M-Benchmark und Voice-Stress) wiederholt genau diese Szenarien nach den Eingriffen.**

## 8. Tests dieses Pakets

| # | Prüfung | Befehl | Ergebnis |
|---|---|---|---|
| 1 | Werkzeugtest | `.cache/ui-qa/bin/python -W error::ResourceWarning -m unittest tests.test_audio_baseline` | 14 Fälle **OK**: Log-Parser (Voices, Audio-Update-Zeit, Ladezeit, Probleme), Fensterstatistik (Kerne je Thread, Audiothread, RSS, GPU), Aufnahme (bekannter Ton, Stille, Lücke), feste Bedingungen aller Szenarien, nur angenommene Läufe in der Auswertung, Quelltextwächter |
| 2 | Probeläufe | §5 | alle sechs Stufe-1-Szenarien erreichen ihren Pass-Marker |
| 3 | Schnellvalidierung | `./tools/validate --quick` (mit allen Dateien dieses Pakets im Baum, nice 10, Rechner unter Fremdlast) | **PASS** (kein Release-Gate): 589 Python-Tests OK (575 + 14 neue), Lua-Teil Exit 0, 268 s Wandzeit; 17 langsame Module und 2 lange Testdateien laut Ausgabe übersprungen |
| 4 | Freeze-Prüfung | drei Befehle aus `00-scope-and-safety.md` §5 gegen den gestageten Stand | **0 / 0 / 0 Treffer**; `game.project` SHA-256 `ce8129984f02d4da…` unverändert |

Nicht getestet: Gültige (angenommene) Baseline-Läufe (`NOT MEASURED`), `audio-smoke` (`NOT TESTED`, B-03), Release-Engine im Rennen, Co-op, Wetter.

## 9. Risiken, Freigaben, Rollback

* **Risiken:** Die Baseline fehlt, solange der Rechner nicht ruhig ist; jeder spätere Eingriff (S4-11 ff.) hätte dann keinen Vorher-Wert. Die Messung sollte vor dem ersten Eingriff in Laufzeitdateien nachgeholt werden. Die Rennen sind seeded (Seed 731), der Verlauf weicht aber von Lauf zu Lauf ab (Taktung der Fahrhilfe), die Streuung ist erst nach den drei Läufen bekannt. vsync ist in den Zeitmessungen aus (wie Sprint 3): hohe GPU-Last und Lüfterdrehzahl während der Läufe.
* **Freigaben:** keine (kein `game.project`, kein Manifest, keine fremde Datei).
* **Rollback:** `git revert <Commit>` des Pakets; es gibt keine Laufzeitfolge. Die Probelauf-Belege liegen unter `baseline/tool-test/` und können gelöscht werden.
