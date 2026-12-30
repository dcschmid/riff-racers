# Task Report: G02 — Baseline-Performance 12 Karts / 720p / 800p

**Worktree/Branch:** `~/dev/github/riff-racers`, Branch `0.3.0-alpha.1`
**Start/End:** 2026-12-07 / 2026-12-07
**Status:** `PASS` (Baseline für diesen Rechner gemessen; keine Aussage über andere Hardware)
**Baseline commit:** `27c529178d15d42acfc793a5ede95b80c4251e5c` (Spielinhalt gleich `main` `7c4adb63`; Build `0.2.0-alpha.1-dev-27c5291-5be6ccafcaae`, `dirty=false`)
**Final commit:** `fb504393067d00a826a4395f3abad58473209b1f` (auf `0.3.0-alpha.1`, nach `origin` gepusht, kein Pull Request)
**Lauf-ID:** `perf-g02-27c52917`
**Belege:** `REPORTS/G02_evidence/` (Zusammenfassungen, 40 Lauf-JSON, Profilerdaten, Wetterzeilen); Roh-Logs unter `build/evidence/perf-g02/` (nicht im Git, flüchtig)

## 1. Ist-Zustand und Beleg

### Vorhandene Werkzeuge (genutzt, nicht neu gebaut)
| Datei | Aufgabe |
|---|---|
| `benchmarks/defold-1.14.1/run-benchmark.py` → `tools/render_audit/benchmark.py` | 12-Fahrer-Rennen im Autoplay, echte GPU Pflicht, exakte Renderauflösung Pflicht |
| `tools/validation/perf_baseline.py` | Serie dazu, je Auflösung ein eigenes Xwayland, Energie-/Lastzustand je Lauf |
| `tools/vfx_baseline.py profile` | Engine-Profilerzähler (Draw Calls, Vertices) |
| `game/main/render_benchmark.lua` | Messfenster und Profil-Dump im Spiel (nur Entwicklungsbuild) |

### Messszene und Bedingungen
| Punkt | Festlegung |
|---|---|
| Feld | 12 Karts (`racing.difficulty=headliner`), Autoplay, `racing.race_seed=731` |
| Strecken | alle fünf aus World 1 (`machine_reign` = Thunderforge) |
| Fahrabschnitt | 30 s Einschwingen, 60 s Messfenster (Rennsekunde 32–92) |
| Kamera | Verfolgerkamera auf Kart 1 (`game/core/camera/chase`); eine andere Rennkamera habe ich nicht gefunden |
| Auflösung | 1280×720 und 1280×800, exakt, aus dem Spiel bestätigt |
| Grafik | HIGH, dynamische Auflösung aus, vsync aus, kein Frame-Limit, Vulkan |
| Trocken | ohne Wetter; 3 Läufe je Strecke und Auflösung |
| Wetter | `racing.weather_seed=483927`, ab Rennbeginn erzwungen: Iron, Razorline, Thunderforge `heavy_rain`; Cathedral `rain`; Frostfire `heavy_snow`; je 1 Lauf |
| Tag/Nacht | kein umschaltbares System gefunden; jede Strecke hat einen festen Himmel |
| Engine | Defold 1.14.1, **Debug**-Engine |
| Rechner | AMD Radeon 890M (RADV STRIX1), Netzbetrieb, Profil `low-power`, Governor `powersave`, max. 2,0 GHz, Kernel 7.3.6-300.fc45, Mesa 26.2.8-1.fc45 |

Das Energieprofil ist die vorhandene Einstellung des Rechners; ich habe es nicht geändert.

### Nicht belegt
- Release-Engine, anderer Rechner, Steam Deck, Windows, macOS: `NOT_RUN`.
- Speicherlecks, Ladezeiten, Splitscreen, gezielte Boxenszene: `NOT_RUN`.

## 2. Genaue Änderungen

### Abgegrenzter Änderungsvorschlag (umgesetzt, nur Messwerkzeuge)
| Datei | Änderung |
|---|---|
| `tools/validation/perf_baseline.py` | mehrere Strecken in einer Serie, Wetter je Strecke, `--config`, Wiederaufnahme gültiger Läufe, Lauf-ID; läuft jetzt in `unshare -rn` |
| `tools/vfx_baseline.py` | `profile`: `--size`, `--at` (Rennsekunden), `--like-perf` (Szenen und Grafik wie die Frametime-Läufe), Indexzähler |

SHA-256: `perf_baseline.py` `8cd07be0a1770f0b…`, `vfx_baseline.py` `c14ee89204b2308b…`, `game.project` `552d076b9780cff2…` (unverändert gegen HEAD).

- Geometrie-/Collider-/Nav-Quellen, Spielcode, Assets, `game.project`: unverändert.
- Importierte Assets: keine. Blender-Skill: nicht verwendet.

### Reproduktion (aus dem Repo-Wurzelverzeichnis, Bildschirmsperre aus)
```
python3 -B tools/validation/perf_baseline.py <AUS> --track all --reps 3 --rain \
    --config racing.race_seed=731 --config racing.difficulty=headliner
python3 -B tools/vfx_baseline.py profile --out <AUS>/high-1280x720 --reps 1 --size 1280x720 --like-perf --at 10,20,30,40
python3 -B tools/vfx_baseline.py profile --out <AUS>/high-1280x800 --reps 1 --size 1280x800 --like-perf --at 10,20,30,40
```

## 3. Messergebnisse (gemessen, ohne Bewertung)

### Frametime (40 von 40 Läufen gültig, 0 als gestört markiert)
`race` = trocken. CPU/RSS/GPU betreffen den Engine-Prozess bzw. die GPU während des Laufs.

| Strecke | Szene | Auflösung | Läufe | fps Mittel / min / max | Median ms | p95 ms | p99 ms | CPU-Kerne | RSS MiB | GPU % |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| cathedral_of_ash | race | 1280×720 | 3 | 91,4 / 89,2 / 95,2 | 11,0 | 17,9 | 21,9 | 1,02 | 345 | 33 |
| cathedral_of_ash | race | 1280×800 | 3 | 89,7 / 86,6 / 91,8 | 10,9 | 18,1 | 22,7 | 1,02 | 345 | 30 |
| cathedral_of_ash | rain | 1280×720 | 1 | 78,1 | 12,6 | 20,4 | 27,6 | 1,03 | 354 | 29 |
| cathedral_of_ash | rain | 1280×800 | 1 | 67,9 | 14,3 | 24,3 | 31,5 | 1,03 | 353 | 26 |
| frostfire_run | race | 1280×720 | 3 | 80,0 / 78,7 / 81,0 | 12,3 | 19,4 | 24,2 | 1,02 | 357 | 32 |
| frostfire_run | race | 1280×800 | 3 | 76,7 / 74,9 / 78,8 | 13,0 | 20,4 | 25,9 | 1,03 | 357 | 33 |
| frostfire_run | snow | 1280×720 | 1 | 71,9 | 14,0 | 22,6 | 28,9 | 1,02 | 356 | 27 |
| frostfire_run | snow | 1280×800 | 1 | 85,3 | 11,8 | 19,3 | 23,6 | 1,03 | 362 | 32 |
| iron_chorus | race | 1280×720 | 3 | 82,4 / 81,1 / 84,9 | 12,3 | 20,0 | 25,4 | 1,02 | 452 | 39 |
| iron_chorus | race | 1280×800 | 3 | 83,2 / 80,4 / 86,4 | 12,0 | 19,7 | 24,8 | 1,02 | 452 | 37 |
| iron_chorus | rain | 1280×720 | 1 | 70,8 | 13,7 | 24,4 | 31,5 | 1,02 | 466 | 32 |
| iron_chorus | rain | 1280×800 | 1 | 74,8 | 13,2 | 22,0 | 29,6 | 1,02 | 466 | 35 |
| machine_reign | race | 1280×720 | 3 | 88,4 / 79,4 / 96,4 | 11,0 | 18,0 | 21,8 | 1,03 | 360 | 34 |
| machine_reign | race | 1280×800 | 3 | 89,7 / 83,7 / 94,6 | 10,8 | 18,0 | 22,0 | 1,02 | 360 | 32 |
| machine_reign | rain | 1280×720 | 1 | 96,1 | 10,3 | 18,0 | 22,2 | 1,03 | 366 | 32 |
| machine_reign | rain | 1280×800 | 1 | 84,8 | 11,8 | 19,4 | 24,0 | 1,02 | 366 | 29 |
| razorline_riot | race | 1280×720 | 3 | 77,5 / 76,6 / 78,9 | 13,0 | 20,2 | 25,6 | 1,02 | 528 | 46 |
| razorline_riot | race | 1280×800 | 3 | 77,1 / 74,3 / 80,0 | 13,2 | 20,5 | 26,6 | 1,02 | 527 | 42 |
| razorline_riot | rain | 1280×720 | 1 | 60,2 | 16,0 | 28,1 | 34,2 | 1,02 | 538 | 35 |
| razorline_riot | rain | 1280×800 | 1 | 68,5 | 14,3 | 25,2 | 31,9 | 1,02 | 577 | 39 |

Über alle Läufe: 280 von 196 072 Frames über 33 ms (0,14 %), längster einzelner Frame 96,6 ms (Iron Chorus, 720p, Lauf 1). Fremde CPU-Last höchstens 5 %, keine fremde Engine während der Läufe, CPU 54–58 °C.

### Draw Calls und Modell-Dreiecke (je 4 Stichproben bei Rennsekunde 10/20/30/40)
Dreiecke sind **abgeleitet**: `ModelVertexCount / 3`, weil `ModelIndexCount` 0 ist (nicht indiziert) und die Materialien nicht instanzieren. Der Zähler kann mehrere Renderpässe enthalten (nicht aufgeschlüsselt); GUI und Schrift fehlen.

| Strecke | Szene | Auflösung | Draw Calls Median (min–max) | Dreiecke Mio. Median (min–max) |
|---|---|---|---|---|
| cathedral_of_ash | dry | 1280×720 | 220 (100–280) | 0,65 (0,15–0,71) |
| cathedral_of_ash | dry | 1280×800 | 204 (92–304) | 0,49 (0,13–0,96) |
| cathedral_of_ash | rain | 1280×720 | 278 (137–335) | 0,58 (0,33–1,03) |
| cathedral_of_ash | rain | 1280×800 | 256 (159–331) | 0,57 (0,36–1,02) |
| frostfire_run | dry | 1280×720 | 192 (120–246) | 0,45 (0,17–0,49) |
| frostfire_run | dry | 1280×800 | 142 (92–232) | 0,33 (0,13–0,49) |
| frostfire_run | heavy_snow | 1280×720 | 308 (124–360) | 0,79 (0,19–1,09) |
| frostfire_run | heavy_snow | 1280×800 | 252 (235–347) | 0,65 (0,52–1,02) |
| iron_chorus | dry | 1280×720 | 208 (128–277) | 0,95 (0,61–1,73) |
| iron_chorus | dry | 1280×800 | 186 (94–270) | 1,08 (0,24–1,63) |
| iron_chorus | heavy_rain | 1280×720 | 182 (137–243) | 0,61 (0,58–1,37) |
| iron_chorus | heavy_rain | 1280×800 | 129 (93–153) | 0,61 (0,15–0,73) |
| machine_reign | dry | 1280×720 | 208 (163–305) | 0,53 (0,50–0,98) |
| machine_reign | dry | 1280×800 | 240 (103–301) | 0,65 (0,23–0,95) |
| machine_reign | heavy_rain | 1280×720 | 205 (135–283) | 0,56 (0,32–0,82) |
| machine_reign | heavy_rain | 1280×800 | 169 (105–268) | 0,53 (0,25–0,65) |
| razorline_riot | dry | 1280×720 | 230 (134–271) | 1,14 (0,71–1,79) |
| razorline_riot | dry | 1280×800 | 262 (103–266) | 1,45 (0,34–1,50) |
| razorline_riot | heavy_rain | 1280×720 | 246 (176–264) | 1,29 (0,99–1,64) |
| razorline_riot | heavy_rain | 1280×800 | 243 (175–264) | 1,29 (0,92–1,57) |

## 4. Erwartung gegen Messung
| Erwartung | Herkunft | Messung |
|---|---|---|
| 60 fps (16,67 ms) | `docs/RENDERING_2_0.md:78`, Zielwert der AUTO-Qualität | Mittel aller 40 Läufe ≥ 60,2 fps; Median höchstens 16,0 ms; **p95 aller 40 Läufe über 16,67 ms** (17,2–28,1 ms) |
| Grenzwert für Draw Calls / Dreiecke | im Paket und in den geprüften Dokumenten nicht gefunden | `UNKNOWN` |

Das ist kein Bestehen oder Durchfallen: Gemessen wurde mit festem HIGH, Debug-Engine und Profil `low-power`.

### Was die Daten tragen und was nicht
- **Frametime, trocken:** Streuung zwischen drei Läufen 3–7 %, bei Thunderforge 12–19 %. Kleinere Unterschiede sind damit nicht belegbar.
- **720p gegen 800p:** trocken im Mittel 83,9 gegen 83,3 fps; kein belegbarer Unterschied.
- **Wetter:** nur je ein Lauf. Zweimal war der Wetterlauf schneller als trocken (Frostfire 800p, Thunderforge 720p). Eine Wetterkostenzahl lässt sich daraus **nicht** ableiten.
- **Draw Calls/Dreiecke:** schlecht wiederholbar. Wiederholung 720p: 15 von 40 Stichproben identisch, 21 innerhalb 5 %, größte Abweichung 112 % (Draw Calls) bzw. 169 % (Dreiecke). Ursache nicht untersucht. Einzelwerte taugen nicht als Regressionsvergleich.
- **Engpass:** Der Engine-Prozess liegt bei etwa einem Kern, die GPU bei 26–49 %. Das spricht für eine CPU-Grenze, ist aber nicht belegt.
- **S5-Werte** (`gameplay-sprint-5/09-performance.md`, Iron ≈73 fps) sind wegen anderer Bedingungen nicht vergleichbar und nicht übernommen.

## 5. Tests (nie erfinden)

### Mini-Checks (Input → Expected → Actual)
| Input | Expected | Actual |
|---|---|---|
| 40 Lauf-JSON | 12 Fahrer, exakte Größe, Radeon, HIGH, Commit 27c52917 | 40/40 |
| Wetterläufe mit `racing.weather_log=1` (Kurzprobe, 5 Strecken) | erzwungenes Wetter ab Rennsekunde 0 | 5/5 (`weather-check/weather-lines.txt`); fps der Kurzprobe nicht verwendet |
| 30 Profil-Läufe | je 4 Stichproben, 12 Fahrer, angeforderte Fenstergröße im Log | 30/30 |
| `perf_baseline.py`, laufende Engine | eigener Netzwerk-Namensraum, kein Port auf dem Rechner offen | 4 Ports in der Engine, 0 auf dem Rechner |
| `perf_baseline.py`, relativer Aufruf | Ruhe-Gate meldet ruhig | 6 s, `quiet=true`, 0 fremde Engines |
| Serie mit vorhandenen Ergebnissen erneut gestartet (Vorlauf) | gültige Läufe bleiben | behalten |

### Läufe
| Test | Laufbefehl | Ergebnis | Beleg |
|---|---|---|---|
| Baseline-Serie | siehe Abschnitt 2 | gemessen, 40/40 gültig | `G02_evidence/summary.md`, `runs/` |
| Draw Calls | siehe Abschnitt 2 | gemessen | `G02_evidence/draw-summary.md`, `draw/` |
| Volle Validierung (Endstand) | `./tools/validate` | PASS: 1537 Python-Tests, 517 Lua-Dateien, 580 s | `build/evidence/perf-g02/validate.log` |
| Build + Kapazitäts-Gate | `./tools/defold build` | PASS | `build/evidence/perf-g02/build.log` |
| Smoke, Input-Smoke, Screenshots | — | `NOT_RUN` | keine Änderung an Spiel, Eingabe oder Bild |

### Fehler in meinem Vorgehen (behoben bzw. eingeordnet)
1. **Netzwerk:** Die 40 Frametime-Läufe liefen ohne `unshare -rn`. Der Dienst der Debug-Engine war dabei aus dem lokalen Netz erreichbar. Nach Zugriffen habe ich nicht gesucht. Das Werkzeug isoliert sich jetzt selbst. Die Frametime-Werte stammen vom Stand **vor** dieser Zeile.
2. **Ruhe-Gate:** In der Serie wartete es vor jedem Lauf die vollen 120 s, weil es meine eigene Start-Shell als „fremde Engine“ zählte (unaufgelöstes `$PWD/tools/validation/` im Befehlstext; nachgestellt). Die Ruhe belegt stattdessen die Abtastung während der Läufe.
3. **Draw Calls:** Die erste Messung lief mit der Voreinstellung AUTO statt HIGH. Sie ist verworfen; die Tabelle oben ist neu gemessen. Die Fenstergröße ist aus dem Log bestätigt, die Qualitätsstufe dort nur angefordert, nicht protokolliert.

## 6. Regessions-/Release-Schutz
- Unveränderte Systeme: allgemeine KI, Rivalitäten, Physik, Audio, Wetter, `game.project`, Streckendaten, Assets.
- 12-Kart-Fälle: alle Läufe. Gezielte Pit-Fälle: `NOT_RUN`.
- Rollback (nicht ausgeführt): `git revert fb504393`.

## 7. Offene Punkte und Entscheidung
### Risiken
- Ein Rechner, Profil `low-power`, Debug-Engine: Die Zahlen sind eine Vergleichsbasis für diesen Rechner, keine Aussage über Spieler-Hardware.
- Spätere Vergleiche brauchen denselben Rechner, dasselbe Profil und möglichst abwechselnd gemessene Vorher/Nachher-Läufe.
- Für belastbare Draw-Call-Vergleiche fehlt eine wiederholbare Ansicht (nicht gebaut, nicht Teil von G02).

### Entscheidung
- BLOCKER: keine. UNKNOWN: Grenzwerte für Draw Calls/Dreiecke; Zielhardware.
- Akzeptanzkriterien: Baseline-Tabelle mit Lauf-ID **JA** · Daten und Erwartungen getrennt **JA** · kein erfundener Benchmark **JA**.
- Folgetask: nicht gestartet.
