# Sprint 4 — Szenarienprotokoll der Audio-Baseline (S4-03)

Gehört zu [`../12-performance.md`](../12-performance.md). Werkzeug: `tools/audio_pipeline/baseline.py`. Dieses Protokoll ist festgelegt; die Messergebnisse stehen in `serie-1/`, `serie-2/` und `baseline-summary.csv` (Bericht: `12-performance.md`).

## 1. Gemeinsame, feste Bedingungen

| Punkt | Wert |
|---|---|
| Build | Debug-Engine Defold **1.14.1** (`build/engines/debug/combined/x86_64-linux/dmengine`), Archiv `build/default/game.arcd`; SHA-256 beider Dateien, `game.project`-Hash und Commit stehen in [`environment.json`](environment.json) und werden je Lauf nicht neu behauptet, sondern vor jeder Serie mit `facts` neu erzeugt |
| Grafik | Vulkan, **Radeon 890M** (`VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json`: der NVIDIA-Treiber wird von der Engine nie geöffnet); Nachweis je Lauf: Engine-Log `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, Backend `ADAPTER_FAMILY_VULKAN`, amdgpu-fdinfo-Engine-Zeit des Engine-Prozesses |
| Fenster | privates verschachteltes Xwayland (kein Desktop-Skalieren), **1280×720** (`display.width/height`), nicht Vollbild, `display.high_dpi=0` |
| Qualität | `racing.graphics_quality=HIGH`, `racing.dynamic_resolution=OFF`; `racing.vsync=0`, `racing.frame_limit=0`, `display.vsync=0`, `display.swap_interval=0` in den Zeitmessungen (Laufzeitkonfiguration der Debug-Engine; **`game.project` behält `vsync = 1`**) — wie die Sprint-3-Messungen (`vfx-sprint-3/baseline/scenario-protocol.md`) |
| Rennen | 12 Fahrer, Schwierigkeit `headliner`, `racing.race_seed=731`, trocken (kein Wetterpreset) |
| Spielprofil | `racing.preferences=audio-baseline` (Zeitmessung) bzw. `audio_probe` (Probes): schreibt keinen Spielstand; Lautstärken = Voreinstellung (Master/Musik/SFX/Ambience/UI = 1,0, Menümusik an, dynamische Musik an) |
| Audio | **echte** Audioausgabe der Engine (OpenAL Soft, Mischthread `sound` läuft, Gerät `default`, 48 kHz); aufgezeichnet wird die Endmischung mit dem `wave`-Treiber von OpenAL Soft (`ALSOFT_DRIVERS=wave`, `ALSOFT_CONF`): nichts erreicht die Lautsprecher, kein PipeWire nötig. Die Stummschaltung (`ALSOFT_DRIVERS=null`) der übrigen QA-Läufe wird für die Baseline **nicht** benutzt |
| Netz, Sperre | jeder Lauf in `unshare -rn` (nur Loopback), eine Engine zugleich (`build/dev/.engine.lock`) |
| Messfenster | Rennen: 30 s Aufwärmen, danach 60 s (`racing.benchmark_warmup=30`, `racing.benchmark_seconds=90`); Probes: vom Rennbeginn bis zum Ende des Probes |
| Läufe | **mindestens 3 gültige** je Szenario; Wiederholungen eines abgelehnten Laufs bis zu 2. **Serie 1** (alle 10 Szenarien) und **Serie 2** (AB-01, AB-06, AB-07, AB-08; der Rest scheiterte an Fremdlast) liegen vor; Serie 2 dient als unabhängige Kontrolle der Wiederholbarkeit. Die CPU-Spalten der Serie 1 sind wegen eines Methodenfehlers unbrauchbar (`12-performance.md` B-11) |

## 2. Wann ein Lauf zählt

Ein Lauf wird nur angenommen, wenn **alle** Prüfungen zugleich erfüllt sind (`checks` in jeder `run.json`); sonst steht er als `rejected-attempt<N>.json` neben den Daten und fließt in keine Auswertung:

| Prüfung | Bedingung |
|---|---|
| `exit_zero`, `marker` | Engine endet mit Code 0 vor dem Zeitlimit; bei Probes steht der Pass-Marker im Log |
| `benchmark_valid`, `render_size` | `RENDER_BENCHMARK` mit `racing_valid=true`, `sample_scope=racing`, Fenstergröße = 1280×720 |
| `gpu_proof` | Vulkan, „Radeon 890M“ im Engine-Log, amdgpu-fdinfo des Prozesses vorhanden |
| `screen_ok_during` | Bildschirm vor und während des Laufs **nicht gesperrt/aus** (kein `kscreenlocker_greet`, DPMS an), geprüft alle 2 s; ein gesperrter Bildschirm drosselt das Xwayland auf 1 fps |
| `quiet_start`, `other_cpu_low` | vor dem Start 3 aufeinanderfolgende Proben à 5 s unter **12 %** Gesamtlast, keine fremde Engine; im Fenster ≤ 12 % Last außerhalb des Engine-Prozesses |
| `audio_not_silent` | die aufgezeichnete Endmischung ist nicht still (RMS ≥ 10⁻⁵) |
| `no_script_errors` | keine `ERROR:SCRIPT:`-Zeile |
| `window_measured` | mindestens 3 Prozess-Proben im Fenster |

Das Werkzeug **wartet** auf einen entsperrten, ruhigen Rechner (`wait_ready`, bis 3 h je Lauf), beendet nichts Fremdes und verhindert die Sperre nicht.

## 3. Szenarien

„Fall“ = die im Paketauftrag genannten Fälle (Einzelkart, volles Feld, Pitstop, Final Lap, Menüs, Neustart). **Die Vorlage „AUDIO-01 bis AUDIO-15“ liegt weder im Repository noch im Paketordner (`BLOCKED`, wie VFX-01…11 in Sprint 3)**; die IDs `AB-xx` sind deshalb eigene und tragen keine Zuordnung zu AUDIO-xx.

| ID | Stufe | Fall | Strecke | Messweg | Pass-Marker / Ende | Läufe |
|---|---:|---|---|---|---|---:|
| AB-01 | 1 | volles Feld | Iron Chorus | `RENDER_BENCHMARK` + Prozessproben + `AUDIO_DEBUG` + Aufnahme | Ende des Benchmarks (90 s) | 3 |
| AB-06 | 1 | Einzelkart | Iron Chorus | wie AB-01; Rundenfixture `racing.lap_probe=normal` fährt **ein** Kart, der Rest bleibt geparkt (die Sitzung zählt 5 Fahrer) | Ende des Benchmarks | 3 |
| AB-07 | 1 | deterministische Ereignisse, Pause/Fortsetzen | Iron Chorus | hörbares Fixture `game/main/audio_probe.lua` (36 s Spielzeit: Drift, Landungen, Kollisionen, Remix, Route, 7 UI-Klänge, Pause/Resume) | `AUDIO_FIXTURE_PASS` | 3 |
| AB-08 | 1 | Menüs, Neustart der Musik, Rennübergang | — (Streckenwahl) | Menü-Probe `game/app/music_menu_probe.lua` (Vorschau, Rennstart, `restart_music`, Pause/Resume) | `MUSIC_MENU_PASS` | 3 |
| AB-09 | 1 | Final Lap | Iron Chorus | Musik-Probe `game/app/music_probe.lua`, 2 Runden durch das Rundenfixture (ein fahrendes Kart), Final-Lap-Hook, Ziel, Ergebnismusik | `MUSIC_RESPONSE mode=final` und `mode=results` im Log; Ende 10 s nach dem Start der Ergebnismusik. Der eigene Pass-Marker der Probe (`MUSIC_PROBE_PASS`) wird in diesem Build **nicht** erreicht (`12-performance.md` B-02) | 3 |
| AB-10 | 1 | Pitstop | Iron Chorus | QA-Fixture `racing.qa_scenario=pitstop`, Boxenstopp des Menschen mit Crew, Musik-Duck | `AUDIO_PIT_NATIVE_PASS` | 3 |
| AB-02…05 | 2 | volles Feld | Razorline Riot, Into the Cathedral, Thunderforge, Frostfire Run | wie AB-01 | Ende des Benchmarks | je 3 |

Nicht als eigener Fall messbar (kein vorhandener, skriptbarer Weg): ein **Neustart des ganzen Rennens** über das Pausenmenü (nur der Neustart der Musik in AB-08), ein **Boxenstopp als Teil des vollen Feldes** (der Boxenstopp-Fall ist eine eigene Fixture), Wetter (alle Szenarien trocken, `racing.weather=off` ist Standard der automatisierten Läufe), Co-op.

## 4. Gemessene Größen und Messweg

| Größe | Weg | Hinweis |
|---|---|---|
| FPS, Median-, P95-, P99-, Max-Frametime | `RENDER_BENCHMARK` des Spiels (`game/main/render_benchmark.lua`): alle Einzelbilder des 60-s-Fensters, Perzentile über Einzelbilder | nur AB-01, AB-02…06; die Probes (AB-07…10) liefern Bildzeiten nur als `RR_PERF`-Fenstermediane (5 s) und sind dort **nicht** mit den Benchmarks vergleichbar |
| Prozess-RAM | `VmRSS`/`VmHWM` des Engine-Prozesses alle 0,5 s (`/proc/<pid>/status`) | Anfang/Ende/Maximum des Fensters |
| CPU | Summe der Zuwächse von utime+stime je Thread zwischen **aufeinanderfolgenden** Proben (`/proc/<pid>/task/*/stat`) / Fensterdauer, auch **je Threadname** (`Main`, `sound`, …); ein im Fenster ersetzter Thread wird nicht negativ gezählt (`thread_churn`); die Rohproben liegen je Lauf als `samples.csv.gz` | Audio-Mischthread = Thread `sound` |
| GPU | amdgpu-fdinfo des Engine-Prozesses (`drm-engine-gfx`, VRAM/GTT) | VRAM/GTT sind geteilter Hauptspeicher, nie zum RSS addieren |
| aktive Audio-Voices, Audio-Update-Zeit | `AUDIO_DEBUG` (`racing.audio_debug=1`): `voices`, `loops`, `tyre_loops`, kumulativer `peak`, `update_ms` (Spitze), `mean_ms`, `p95_ms`, alle 5 Rennsekunden | verwaltete Stimmen des Audiodienstes (`voices.lua`), **nicht** die Defold-Sound-Instanzen der Engine |
| Ladezeit | `RR_EV`-Phasen `countdown`/`racing` relativ zum Prozessstart | nur Rennszenarien mit Rennstart |
| Audiofehler | `ERROR:`/`WARNING:`-Zeilen des Engine-Logs (ohne die bekannte Netz-Namensraum-Meldung), darunter die audiobezogenen; `ERROR:SCRIPT:` | OpenAL-Unterläufe (Underruns) liefert kein Messweg: `NOT MEASURED` |
| Pegel, Übersteuerung, Stille | Aufnahme der Endmischung: Spitze, RMS, übersteuerte Samples, integrierte Lautheit und True Peak **im Messfenster** (`ffmpeg ebur128`), längste Stille | |
| Bildschirmsperre/Last | Probe alle 2 s (`kscreenlocker_greet`, DPMS), System-CPU im Fenster | |

**NOT MEASURED (kein Weg vorhanden):** OpenAL-/PipeWire-Unterläufe, Audiolatenz, GPU-Takt/Temperatur/Leistung, Anzahl der Defold-Sound-Instanzen der Engine, Release-Engine im Rennen (Release lässt sich ohne Menüeingabe nicht in ein Rennen starten, siehe `sprint-6/09-performance.md` §4).

## 5. Befehle (reproduzierbar)

```sh
./tools/defold build                                                                    # Archiv + Debug-Engine, sauberer Baum
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py facts   --out docs/engineering/audio-sprint-4/baseline
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py run     --out build/audio-baseline --tier 1 --reps 3    # wartet auf einen ruhigen, entsperrten Rechner
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py run     --out build/audio-baseline --tier 2 --reps 3    # die übrigen vier Strecken
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py report  --out build/audio-baseline                      # runs.csv, summary.csv, summary.json
.cache/ui-qa/bin/python tools/audio_pipeline/baseline.py combine --out docs/engineering/audio-sprint-4/baseline --series serie-1=<Verzeichnis> --series serie-2=build/audio-baseline [--cpu-invalid serie-1]
```

Die Ergebnisse (`runs.csv`, `summary.*`, `status.jsonl`, `raw/<lauf>/{run.json,engine.log,samples.csv.gz}`) liegen je Serie unter `docs/engineering/audio-sprint-4/baseline/serie-N/`. `tests/test_audio_baseline.py` prüft Auswertung, Annahmeregeln, Serienvergleich und feste Bedingungen mit Daten bekannter Antwort (17 Fälle).
