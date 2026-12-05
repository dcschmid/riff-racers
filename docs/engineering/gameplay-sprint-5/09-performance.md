# Sprint 5 — Leistungs-Baseline auf der Radeon 890M (`09-performance.md`)

Stand: 2026-12-01. Paket **S5-04** (Fundament). Gemessener Commit `cccd5911` (Spieldateien sauber, `RIFF_BUILD … dirty=false`), Debug-Engine Defold 1.14.1. **Dieses Paket ändert keine Spieldatei, kein `game.project`, keine KI und keine Grafikeinstellung.** Neu sind zwei Messwerkzeuge (`tools/validation/perf_baseline.py`, `tools/validation/gameplay_baseline.lua`) und die Rohdaten unter [`baseline/`](baseline/). Statuswörter: `MEASURED`, `NOT MEASURED`, `NOT TESTED`, `PARTIAL`.

## 1. Ergebnis in Kürze

- **Gemessen:** Iron Chorus, 12 Fahrer, Vulkan auf der **AMD Radeon 890M (RADV STRIX1)**, HIGH, dynamische Auflösung aus: **72,9 fps im Mittel über sechs Läufe** (Streuung 3,8 fps), bei **1280×800 73,0 fps** (68,1 bis 79,2) und bei **1280×720 72,7 fps** (71,4 bis 75,4). Mittlere Bildzeit 13,9 ms, P95 22 ms, P99 28 ms.
- **Beide Auflösungen sind gleich schnell**, weil der Hauptthread (96 % eines Kerns) die Grenze ist und die CPU im Energieprofil `low-power` auf 2,0 GHz begrenzt läuft. Die GPU war im Mittel 40 bis 50 % ausgelastet.
- **Regen** (`heavy_rain`, ein Lauf je Auflösung): **66,4 fps**, ungefähr 9 % weniger als trocken; ein Lauf je Punkt, daher nur ein Hinweis.
- **Alle acht Läufe sind `disturbed` markiert:** Der Swap des Rechners war in jedem Lauf voll (0 bis 2 von 8191 MiB frei) und ein fremder `llama-server` belastete den Rechner. Sie sind **echte Messungen unter diesen Bedingungen, keine Messungen auf einem ruhigen Rechner**. Die Fremdlast außerhalb der Engine lag bei 4 bis 8 % der CPU (Schwelle des Werkzeugs: 8 %), der Speicherdruck (PSI, avg10) nach den Läufen höchstens 0,1 % (vor dem ersten Lauf 2,2 %).
- **Zweite Reihe (ohne `llama-server`-Worker, Abschnitt 5.2):** 1280×800 **65,4 fps** (63,2 bis 69,0), 1280×720 **72,5 fps** (67,7 bis 78,4), Regen **51,1 / 58,2 fps**. Der Rechner war **nicht** vollständig ruhig (Swap weiter voll, Firefox, KWin und Teams liefen), aber der CPU-fressende Fremdprozess war weg. Die Bildrate stieg dadurch **nicht**; bei 1280×800 und im Regen lag sie niedriger. **Beide Reihen gelten nebeneinander als Baseline dieses Rechners**; die Streuung zwischen den Reihen (bis 23 % im Regen) ist größer als die innerhalb einer Reihe.
- **Dritte Reihe, Energieprofil `performance` (eigener Messpunkt, Abschnitt 5.3):** 1280×800 **135,3 fps** (133,1 bis 137,7), 1280×720 **140,6 fps** (129,8 bis 146,7), Regen 1280×800 **132,9 fps**; der Regenlauf bei 1280×720 ist wegen gesperrten Bildschirms **nicht verwertbar**. Das ist rund **das 1,9-Fache** von `low-power`: Der 2,0-GHz-Deckel der CPU bestimmt die Bildrate der ersten beiden Reihen. Nach der Reihe wurde `power-saver` (`low-power`) wiederhergestellt.
- **Fünfte Reihe, Swap aus (Abschnitt 5.5, ungestört):** `low-power` 1280×800 **72,7 fps**, 1280×720 **77,4 fps**, Regen 59,4 / 61,9; `performance` 135,5 / 122,3, Regen 103,7 / 120,7. Alle acht `low-power`-Läufe sind ohne Störungsmarkierung. Ein Einfluss des vollen Swaps auf die Bildrate ist **nicht belegt** (Unterschied 5 bis 7 %, innerhalb der Streuung).
- **Vierte Reihe, Energieprofil `balanced` (Abschnitt 5.4):** 1280×800 **110,2 fps**, 1280×720 **111,7 fps**, Regen 103,2 / 105,4 fps bei CPU 58 bis 62 °C, also fast so kühl wie `low-power` und rund 1,6-fach schneller. Der Regenlauf 1280×720 unter `performance` ist nachgeholt (118,6 fps).
- **Die historische „≈ 74 FPS“ ist keine Baseline** (Abschnitt 3). Sie ähnelt dem neuen Wert, wurde aber unter anderen Bedingungen gewonnen und ist hier nur Vergleichsangabe.
- **Unsicherheit:** Drei Läufe schwanken um bis zu 15 % (1280×800). **Unterschiede unter etwa 10 % sind mit dieser Baseline nicht belegbar**; zwischen den beiden Reihen betrug die Abweichung im Rennen bis 10 %, im Regen 12 bis 23 %, also gilt für Regen eine noch größere Toleranz.

## 2. Gerät und Zustand (`baseline/environment.json`)

| Punkt | Wert |
|---|---|
| Rechner | AMD Ryzen AI 9 HX 370, 24 Threads, **46 GiB RAM sichtbar** (das Paket nennt 64 GB: **abweichend**), Fedora 44 KDE, Kernel 7.3.4 |
| Gemessene GPU | **AMD Radeon 890M (RADV STRIX1)**, Vulkan 1.4.354, integriert (UMA), `hardware` vom Werkzeug bestätigt. Die NVIDIA RTX 5070 ist eingebaut und wurde nicht benutzt; es steht kein Wert einer anderen GPU in diesem Dokument |
| Energiezustand | Netzteil angeschlossen; **Plattformprofil `low-power`, Governor `powersave`, EPP `power`, CPU-Obergrenze 2,0 GHz**, `amd_pstate` aktiv, Boost an. Die CPU lief im Mittel mit 1,36 bis 1,43 GHz (Maximum 1,57 bis 1,60 GHz). Dieser Zustand besteht nach dem Sprint-6-Dokument schon seit 2026-11-12 („Benutzereinstellung“); er wurde nicht verändert |
| Temperatur und Leistung | CPU 57 bis 60 °C, GPU 53 bis 58 °C, GPU-Leistung 23 bis 30 W (aus sysfs im Lauf); kein Abregeln außerhalb des Profils beobachtet; NOT MEASURED: Gehäuse, Akku, Lüfterdrehzahl |
| Fremdlast | `llama-server` (339 bis 357 % CPU, 9 bis 12 GiB resident), Firefox, KWin, Teams, Claude; **Swap voll** in allen acht Läufen; frei verfügbarer RAM 11,6 bis 12,1 GiB |
| Anzeige | privates verschachteltes Xwayland je Auflösung (exakte Renderauflösung vom Werkzeug geprüft), kein Desktop-Skalieren, vsync aus, Bildratenbegrenzung 0 |
| Engine | Debug-Engine Defold 1.14.1 (die Release-Engine kann nicht in ein Rennen starten, `docs/engineering/sprint-6/09-performance.md` §4) |
| Build | `RIFF_BUILD … build=0.1.0-alpha.1-dev-cccd591-470134d6723a dirty=false commit=cccd5911299b` |
| Spielstand seit Sprint-5-Start | `git diff 4a6bfc69 HEAD -- game game.project assets` ist leer: die Spielinhalte sind dieselben wie bei S5-01 |

## 3. Alte Angaben (nicht als aktuelle Messung übernommen)

| Angabe | Quelle | Bedingungen | Warum keine Baseline |
|---|---|---|---|
| **≈ 74 fps** (72,15 → 74,19 gemittelt) | `docs/engineering/defold-1.14.1/06-performance-report.md`, zitiert in `docs/engineering/blender-5.3/performance-comparison.md:10` | Defold-1.14.0/1.14.1-A/B, 30 Läufe, 1280×800, 12 Fahrer, 60-s-Fenster, Commit vom November | anderer Stand des Spiels (vor Sprint 3 bis 4A), andere Last; ein Mittel über Strecken |
| 74 bis 122 fps (Szenariomedian) | `docs/engineering/audio-sprint-4/12-performance.md` §1 | Sprint-4-Audiobaseline, 10 Szenarien | Audio-Szenarien, andere Strecken, Fremdlast dort dokumentiert |
| 89 bis 122 fps je Strecke | `docs/engineering/ui-ux-sprint-2/10-performance.md:126` | UI/UX Sprint 2, 1280×800, ein Lauf je Strecke | Stand vor FX und Audio |
| 100,8 fps | `docs/engineering/sprint-6/09-performance.md` | 1280×720, Warm-Up, Seed 731, CPU-Deckel 2,0 GHz | Tools-Gruppe, anderer Stand, kein vsync-Vergleich |
| 74,7 und 79,8 fps | `docs/nia-solara-production.md:132` | Desktop-Skalierung 2560×1490 | andere Auflösung |

Der neue Wert (Iron Chorus 1280×800: 73,0 fps) liegt nahe am Mittel der Defold-Phase (74,19). **Gleichgesetzt wird er damit nicht**: Stand des Spiels, Last und Anzahl der Läufe sind verschieden. Ab jetzt gilt für Sprint 5 nur diese Baseline (Commit `cccd5911`).

## 4. Methode

Das Projekt hat das Werkzeug schon: `benchmarks/defold-1.14.1/run-benchmark.py` ruft `tools/render_audit/benchmark.py` (12-Fahrer-Rennen im Autoplay, `racing.benchmark_racing=1`, physische GPU Pflicht, exakte Renderauflösung Pflicht) und tastet den Engine-Prozess von außen alle 0,5 s ab (CPU je Thread, RSS/PSS/HWM, AMD-fdinfo, sysfs-Zähler, Takt, Temperatur, GPU-Leistung). `tools/validation/perf_baseline.py` startet es je Auflösung in einem eigenen Xwayland und ergänzt Energiezustand, Speicher, Swap, PSI, Last und die größten Fremdprozesse **vor und nach** jedem Lauf. 30 s Einschwingen, danach ein **60-s-Fenster** (Rennzeit ungefähr 30 bis 90 s).

```sh
./tools/defold build                                                   # Arbeitsbaum sauber, damit RIFF_BUILD dirty=false meldet
python3 "$PWD/tools/validation/perf_baseline.py" build/evidence/perf-s504 --rain          # absoluter Pfad: sonst zählt sich das Werkzeug selbst als Fremdlauf
```

Dauer ungefähr 17 Minuten für acht Läufe. Ein Lauf ohne Fehler, aber auf einer belasteten Maschine bleibt erhalten und trägt `conditions.disturbed` mit den Gründen; ein ungültiger Lauf oder einer bei ausgeschaltetem oder gesperrtem Bildschirm wird bis zu zweimal wiederholt (`kscreenlocker_greet` und `dpms` werden vor und nach jedem Lauf geprüft; es traten keine auf).

**Reihenfolge:** 1280×800 und 1280×720 abwechselnd (r1 bis r3), danach die Regenläufe. Der erste Lauf war der erste nach dem Build und nach dem Start des Xwayland (**Kaltlauf**): er war mit 79,2 fps der schnellste; ein Kaltlaufnachteil ist nicht erkennbar (Einschwingzeit 30 s). **Warmläufe** sind r2 und r3. Die Reihenfolge ist keine Zufallsfolge; ein schleichender Rückgang von r1 zu r3 (79,2 → 71,8 → 68,1 bei 1280×800) ist möglich (Wärme oder Fremdlast), mit drei Läufen nicht zu trennen.

## 5. Ergebnisse (Rohdaten `baseline/perf/`, Zusammenfassung `baseline/perf/summary.md`)

| Szene | Auflösung | Läufe | fps (Mittel / min / max) | Bildzeit Median | P95 | P99 | max. Bild | CPU (Kerne) | RSS (MiB) | GPU belegt |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| Rennen (Iron Chorus, 12 Fahrer) | 1280×800 | 3 | **73,0** / 68,1 / 79,2 | 12,6 / 13,9 / 14,3 ms | 20,0 / 22,1 / 24,4 | 26,2 / 28,4 / 31,2 | 36 bis 51 ms | 1,02 | 436 bis 456 | 40 / 42 / 64 % |
| Rennen | 1280×720 | 3 | **72,7** / 71,4 / 75,4 | 13,3 / 14,0 / 13,9 ms | 21,2 / 22,7 / 22,8 | 26,9 / 28,0 / 29,5 | 39 bis 48 ms | 1,02 | 452 bis 455 | 42 / 39 / 51 % |
| Regen (`heavy_rain`, Wetter-Seed 483927) | 1280×800 | 1 | 66,7 | 14,6 ms | 24,7 | 31,7 | 42,5 ms | 1,03 | 462 | 35 % |
| Regen | 1280×720 | 1 | 66,1 | 14,6 ms | 24,9 | 32,5 | 46,8 ms | 1,03 | 461 | 36 % |

- **Standardabweichung:** 1280×800 5,6 fps (7,7 %), 1280×720 2,3 fps (3,1 %), alle sechs Läufe 3,8 fps (5,2 %).
- **Hauptthread:** `Main` 96 % eines Kerns, `sound` 6 %, `Remotery` 1 %. Die Spielschleife ist **einkernbegrenzt**; die Renderauflösung ändert deshalb die Bildrate nicht messbar.
- **Speicher:** RSS ungefähr 450 MiB, Spitzenwert (HWM) bis 470 MiB; der RSS wächst im 60-s-Fenster um 3 bis 13 MiB je Minute (Rennen) und um rund 17 MiB je Minute im Regenlauf. GPU-Speicher: VRAM 173 bis 180 MiB, GTT 253 bis 259 MiB. Auf diesem UMA-System sind RSS, PSS, VRAM und GTT verschiedene Sichten auf denselben Hauptspeicher und werden **nie addiert**.
- **Auffälligkeit:** Im dritten 1280×800-Lauf zeigte der systemweite GPU-Zähler 64 % (sonst 35 bis 51 %); die Ursache (Desktop oder Fremdprozess) ist nicht bestimmt.
- **Regen:** −8,6 % und −9,0 % gegen trocken; mit einem Lauf je Punkt im Bereich der Streuung, deshalb **kein belegter Unterschied**.

### 5.1 Verworfener erster Versuch (Hinweis, nicht Teil der Baseline)

Ein erster Messversuch lief mit `nice -n 5` und lieferte **49,2 fps** (`baseline/perf/ABORTED-nice5-race_1280x800_r1.json`). Die Engine erbte meine niedrigere Priorität und verlor gegen die Fremdprozesse. Der Versuch wurde abgebrochen und ohne `nice` wiederholt (Ergebnis oben). Wer diese Messung wiederholt, darf sie **nicht** mit `nice` starten. Die Zahl zeigt, wie stark die Lastsituation dieses Rechners die Bildrate ändern kann.

### 5.2 Zweite Reihe nach Beenden des `llama-server`-Workers (Rohdaten `baseline/perf-r2/`, Zusammenfassung `baseline/perf-r2/summary.md`)

Auf Wunsch des Inhabers wiederholt (gleicher Befehl: `perf_baseline.py … --rain --reps 3`, absoluter Pfad, ohne `nice`, gleicher Commit `cccd5911`, gleiches Energieprofil `low-power` mit 2,0 GHz). **Zustand:** der `llama-server`-Worker (zuvor 200 bis 340 % CPU, 9 bis 12 GiB) war beendet; der Router `llama-cpp.service` lief im Leerlauf weiter; Firefox, KWin, Teams liefen weiter (je 6 bis 8 % CPU); frei verfügbarer RAM 13,0 bis 13,4 GiB (vorher 11,6 bis 12,1); **Swap weiterhin voll** (0 MiB frei, ohne Root nicht zu leeren), Speicherdruck 0,0 bis 0,01 %. Alle acht Läufe sind deshalb wegen des Swaps wieder `disturbed` markiert. Fremd-CPU 4,6 bis 7,9 % (unter der Schwelle von 8 %). Temperatur nach der Reihe in Ruhe: Tctl 47,8 °C (während der Läufe nicht aufgenommen).

| Szene | Auflösung | Läufe (fps) | Mittel | Reihe 1 (Abschnitt 5) | Abweichung |
|---|---|---|---:|---:|---:|
| Rennen | 1280×800 | 64,0 / 63,2 / 69,0 | **65,4** | 73,0 | −10,4 % |
| Rennen | 1280×720 | 67,7 / 71,5 / 78,4 | **72,5** | 72,7 | −0,3 % |
| Regen | 1280×800 | 51,1 | **51,1** | 66,7 | −23,4 % |
| Regen | 1280×720 | 58,2 | **58,2** | 66,1 | −12,0 % |

- Bildzeit Median 14,0 ms (720) und 15,1 ms (800), P95 22,6 / 26,0 ms, P99 29,0 / 32,4 ms; CPU 1,02 Kerne, RSS 450 bis 455 MiB, GPU belegt 43 / 48 % (Regen 51 / 54 %), also etwas mehr GPU-Last als in Reihe 1 bei 1280×800.
- **Befund:** Der Wegfall des Fremdprozesses verbesserte die Bildrate **nicht**. Der Einfluss von `llama-server` auf diese Messung ist damit **nicht belegt**; ob die niedrigeren Werte bei 1280×800 und im Regen Streuung, Wärme, Swap-Verhalten oder Desktop-Last sind, ist **nicht bestimmt** (NOT MEASURED: Temperaturverlauf während der Läufe, Swap-Aktivität pro Lauf).
- Die in Reihe 1 beobachtete Gleichheit beider Auflösungen gilt in Reihe 2 nicht (65,4 gegen 72,5 fps bei größerer GPU-Last). Die Aussage „der Hauptthread ist die Grenze“ stützt sich damit nur auf den CPU-Wert (1,02 Kerne) und ist für 1280×800 **nicht allein erklärend**.
- **Verwendung als Baseline:** Ein späterer Vergleich nimmt **beide Reihen** (sechs Läufe je Auflösung im Rennen). Bereich 1280×800: 63,2 bis 79,2 fps (Mittel aller sechs 69,2); 1280×720: 67,7 bis 78,4 fps (Mittel 72,6); Regen 51,1 bis 66,7 fps. Ein Kandidat ist nur dann belegt langsamer, wenn er **unter dem Bereich beider Reihen** liegt und mit gleicher Fremdlast gemessen wurde.

### 5.3 Dritte Reihe: Energieprofil `performance` (Rohdaten `baseline/perf-r3-performance/`, Zusammenfassung `baseline/perf-r3-performance/summary.md`)

Eigener Messpunkt auf Wunsch des Inhabers, **kein Ersatz** der Reihen 1 und 2. Gleicher Befehl, gleicher Commit `cccd5911`, einzige absichtliche Änderung: Plattformprofil `performance` über `net.hadess.PowerProfiles` (`tuned-ppd`, ohne Root) statt `low-power`. Das Profil wurde für die Dauer der Reihe gesetzt und danach auf den vorherigen Wert (`power-saver`, Plattformprofil `low-power`, 2,0 GHz, Governor `powersave`) **zurückgestellt und geprüft**. Der Zustand während der Reihe: Plattformprofil `performance`, Governor `performance`, CPU-Obergrenze 5,16 GHz.

| Szene | Auflösung | Läufe (fps) | Mittel | Vergleich `low-power` (Reihen 1 und 2) |
|---|---|---|---:|---:|
| Rennen | 1280×800 | 135,1 / 137,7 / 133,1 | **135,3** | 69,2 (×1,95) |
| Rennen | 1280×720 | 146,7 / 129,8 / 145,3 | **140,6** | 72,6 (×1,94) |
| Regen | 1280×800 | 132,9 | **132,9** | 58,9 (×2,26) |
| Regen | 1280×720 | 118,6 (Wiederholung, Abschnitt 5.4; die drei Versuche der Reihe waren wegen Bildschirmsperre nicht verwertbar) | **118,6** | 58,2 und 66,1 (×1,9) |

- Bildzeit Median 5,8 ms (720) und 6,3 ms (800), P95 12,0 / 12,6 ms, P99 15,0 / 15,7 ms; CPU weiterhin 0,97 bis 0,98 Kerne (Hauptthread), RSS 464 bis 469 MiB, GPU belegt 67 bis 68 %.
- **Wärme und Leistung (aus sysfs im Lauf, MEASURED):** CPU 76,4 bis 82,0 °C im Mittel (Spitze 85,1 °C), GPU 71,2 bis 75,5 °C (Spitze 80 °C), GPU-Leistung 49,8 bis 54,8 W im Mittel (Reihe 1: 23 bis 30 W). Das ist rund 20 °C wärmer als unter `low-power` (57 bis 60 °C); Lüfterdrehzahl NOT MEASURED.
- **Deutung:** Die Engine läuft im Hauptthread auf einem Kern. Mit 2,0 GHz Deckel war das die Grenze (Abschnitt 5); ohne Deckel verdoppelt sich die Bildrate, und die GPU wird mit 67 bis 68 % mehr gefordert. Auch hier gilt: Streuung zwischen Läufen bis 13 % (1280×720 129,8 bis 146,7).
- **Regenlauf 1280×720:** Der Bildschirmsperrer startete während dieses Laufs (`kscreenlocker_greet`); alle drei Versuche (128,2 / 134,6 / 117,5 fps) sind `disturbed` und **nicht** als Messwert geführt. Er wurde bei entsperrtem Bildschirm in Abschnitt 5.4 wiederholt: 118,6 fps.
- **Swap:** weiter nahezu voll (95 von 8191 MiB frei). Der Swap ist ein 8-GiB-zram-Gerät; Leeren verlangt Root (`swapoff`), das habe ich nicht, und ich habe es nicht umgangen. Die Frage „leerer Swap“ bleibt damit **NOT MEASURED**.
- **Verwendung:** Ein Kandidat wird **immer unter demselben Energieprofil** verglichen: `low-power` gegen Reihen 1 und 2, `performance` gegen Reihe 3. Die beiden Profile dürfen nicht gemischt werden.

### 5.4 Vierte Reihe: Energieprofil `balanced` und Wiederholung Regen 1280×720 unter `performance` (Rohdaten `baseline/perf-r4-balanced/`, `baseline/perf-r3b-rain720-performance/`)

Gleicher Befehl und Commit wie zuvor, Profil über `tuned-ppd` gesetzt und danach auf `power-saver` (`low-power`, 2,0 GHz, `powersave`) **zurückgestellt und geprüft**. `balanced` bedeutet hier: Plattformprofil `balanced`, Governor `powersave`, EPP `balance_performance`, **CPU-Obergrenze 5,16 GHz** (also ohne den 2,0-GHz-Deckel).

| Szene | Auflösung | Läufe (fps) | Mittel | `low-power` (R1 und R2) | `performance` (R3) |
|---|---|---|---:|---:|---:|
| Rennen | 1280×800 | 115,0 / 112,1 / 103,4 | **110,2** | 69,2 | 135,3 |
| Rennen | 1280×720 | 111,0 / 114,4 / 109,7 | **111,7** | 72,6 | 140,6 |
| Regen | 1280×800 | 103,2 | **103,2** | 58,9 (mit R1: 66,7; R2: 51,1) | 132,9 |
| Regen | 1280×720 | 105,4 | **105,4** | 58,2 und 66,1 | 118,6 |

- Bildzeit Median 8,4 / 8,5 ms, P95 15,1 / 15,4 ms, P99 18,6 / 19,0 ms (800 / 720); CPU 1,00 Kerne, RSS 465 bis 467 MiB, GPU belegt 53 / 55 %.
- **Wärme und Leistung (MEASURED):** CPU 58,5 bis 62,6 °C im Mittel (Spitze 76,1 °C), GPU 56 bis 59 °C, GPU-Leistung 28 bis 33 W; also **ähnlich kühl wie `low-power`** (57 bis 60 °C, 23 bis 30 W) bei rund 1,6-facher Bildrate, gegenüber `performance` (76 bis 82 °C, 50 bis 55 W) etwa 20 % weniger Bildrate bei deutlich geringerer Wärme.
- **Störung:** Im Lauf 1280×720 r1 war zweimal der Bildschirm kurz aus oder gesperrt; der Treiber wiederholte, Versuch 3 (111,0 fps) ist sauber und zählt, die beiden anderen (115,0 / 116,8 fps) liegen als Rohdaten, nicht in der Statistik. Der Swap war weiter nahezu voll (97 bis 354 MiB frei).
- **Regen 1280×720 unter `performance`:** 118,6 fps, P99 17,2 ms, CPU 77 °C, GPU 51 W; ein Lauf, also nur ein Hinweis. Er liegt im Bereich der Reihe-3-Werte der anderen Szenen (117 bis 135 fps).
- **Verwendung:** Drei Energieprofile sind damit als getrennte Vergleichsstände gemessen (`low-power`, `balanced`, `performance`); gemischt wird nie.

### 5.5 Fünfte Reihe: Swap ausgeschaltet, `low-power` und `performance` (Rohdaten `baseline/perf-r5-noswap-lowpower/`, `baseline/perf-r5-noswap-performance/`)

Der Inhaber hat den zram-Swap mit Root-Rechten **ausgeschaltet** (`SwapTotal` 0 kB, nicht nur geleert) und damit die letzte offene Bedingung der Reihen 1 bis 4 beseitigt. Gleicher Befehl und Commit; frei verfügbarer RAM 13,0 bis 14,5 GiB; Energieprofile über `tuned-ppd` gesetzt und danach auf `power-saver` (`low-power`) **zurückgestellt**. Dies ist die **erste Reihe ohne Störungsmarkierung** unter `low-power` (alle acht Läufe `disturbed=no`: Fremd-CPU 2,8 bis 5,8 %, Speicherdruck 0,0 %, kein Swap, kein `llama-server`). Nach der Reihe war der Swap wieder eingeschaltet (8 GiB, vom Inhaber, nicht von mir).

| Szene | Auflösung | `low-power`, kein Swap (Läufe) | Mittel | `low-power`, Swap voll (R1 und R2) | `performance`, kein Swap | `performance` (R3) |
|---|---|---|---:|---:|---:|---:|
| Rennen | 1280×800 | 72,4 / 74,2 / 71,5 | **72,7** | 69,2 | 147,1 / 126,6 / 132,8 = **135,5** | 135,3 |
| Rennen | 1280×720 | 77,0 / 83,1 / 72,0 | **77,4** | 72,6 | 124,8 / 114,6 / 127,5 = **122,3** | 140,6 |
| Regen | 1280×800 | 59,4 | **59,4** | 58,9 | 103,7 | 132,9 |
| Regen | 1280×720 | 61,9 | **61,9** | 58,2 / 66,1 | 120,7 | 118,6 |

- **`low-power`, kein Swap:** Bildzeit Median 12,8 / 13,7 ms (720 / 800), P95 20,7 / 21,9 ms, P99 26,8 / 28,8 ms, CPU 1,02 Kerne, CPU 56 bis 59 °C, GPU 21 bis 27 W.
- **`performance`, kein Swap:** Median 7,1 / 6,4 ms, P95 13,6 / 12,9 ms, P99 16,8 / 16,9 ms, CPU 0,99 Kerne, CPU 76 bis 83 °C, GPU 47 bis 57 W. Ein Lauf (1280×720 r2, 114,6 fps) trägt „Speicherdruck 1,3 %“ (ein `kioworker`-Prozess lief nebenher) und ist als gestört markiert; er liegt in der Statistik und im Streubereich.
- **Wirkung des Swaps:** Ohne Swap liegen die `low-power`-Mittel 5 bis 7 % über denen mit vollem Swap (72,7 gegen 69,2 und 77,4 gegen 72,6), im Regen gleich (59,4 gegen 58,9). Das liegt **innerhalb der Streuung** (bis 15 % im Lauf-Bereich); ein Einfluss des vollen Swaps auf die Bildrate ist **nicht belegt**. Die Reihen 1 und 2 bleiben als Vergleichswerte gültig.
- **`performance`:** 1280×800 stimmt mit Reihe 3 überein (135,5 gegen 135,3), 1280×720 liegt niedriger (122,3 gegen 140,6, Streuung zwischen 114,6 und 146,7), der Regen bei 1280×800 ebenfalls (103,7 gegen 132,9). Gemeinsamer Bereich der beiden `performance`-Reihen: 1280×800 126,6 bis 147,1 fps, 1280×720 114,6 bis 146,7 fps, Regen 103,7 bis 132,9 fps.
- **Verwendung:** Als **Hauptvergleichsstand unter `low-power`** gilt Reihe 5 (ungestört), die Reihen 1, 2 gelten als Streuungsbereich; unter `performance` gelten Reihe 3 und 5 gemeinsam. Ein Kandidat gilt erst als verändert, wenn er außerhalb der Bereiche liegt.

## 6. NOT MEASURED und Grenzen

| Punkt | Status | Grund / Weg |
|---|---|---|
| Vollständig ruhiger Rechner (Swap frei, keine Desktop-Anwendungen) | `NOT MEASURED` | Reihe 2 lief ohne `llama-server`-Worker, aber mit vollem Swap und laufendem Desktop (Abschnitt 5.2); Swap lässt sich ohne Root nicht leeren (O-13) |
| 64 GB RAM der Referenz | `NOT MEASURED` | Gerät hat 46 GiB sichtbar |
| Akkubetrieb, Gehäusetemperatur, Lüfter, Paketleistung der CPU | `NOT MEASURED` | nicht lesbar oder nicht aufgenommen |
| Lange Rennphase (mehr als 2 Minuten Messfenster, 11 Runden) | `NOT MEASURED` | das Werkzeug begrenzt das Einschwingen auf 60 s; Dauerlauf gehört zu S5-36 |
| Last eines Boxenstopps mit zwölf Fahrern in der Engine | `NOT MEASURED` | keine Engine-Szene mit Boxenstopp unter Messung (S5-14 bis S5-19); analytisch siehe `01-baseline.md` §9 |
| Update-Kosten je Lua-System | `NOT MEASURED` | vorhandene Wege: `racing.profile_dump=1` (Defold-Scopes), `tests/ai_perf.lua` (nur analytisch, Lua 5.4), nicht ausgeführt |
| Release-Engine im Rennen | `NOT MEASURED` | nicht startbar (Sprint 6) |
| 1920×1080 und höher | `NOT MEASURED` | nicht verlangt; 1280×800 und 1280×720 sind die Zielauflösungen |
| Frame-Pacing (Einzelbilder) | `NOT MEASURED` | die Bildzeiten sind Perzentile des Spieles, nicht der Anzeige |
| Wiederholungen über mehrere Tage | `NOT MEASURED` | eine Sitzung |

## 7. Wiederholung und Vergleich

Der Vergleich einer späteren Änderungsphase gegen diese Baseline geht so: Build des Kandidaten, dann **derselbe Befehl** (Abschnitt 4), derselbe Rechner, **Energieprofil und Fremdlast notieren** (Datei `conditions` je Lauf), mindestens drei Läufe je Auflösung. Ein Unterschied unter ungefähr 10 % in fps ist nicht belegbar; bei P99 ebenso. Der Kandidat gilt nur dann als verglichen, wenn die Felder `power`, `top_foreign` und `swap_free_mib` mit der Baseline vergleichbar sind (sonst ein Hinweis im Bericht).

Metadaten-Vergleich vor der nächsten Änderungsphase: `commit`, `build_id`, `dirty`, `engine_path`, `power`, `quality`, `tier`, `racers`, `render_width`/`render_height`, `selected_device_log` stehen in jedem Lauf-JSON; die Baseline hat `racers=12`, `tier=HIGH`, `auto_changes=0`, `hardware=hardware`, `backend=vulkan`.

## 8. S5-29: Hinweise zu Update-Spitzen in langen Rennen (Harness, keine Engine)

Aus den 130 Rennen von S5-29 (`baseline/S5-29-long-raw.txt`, Zeile `DM TICK`). Gemessen ist die **Wandzeit eines Harness-Schritts** (`runtime.step` für zwölf Fahrer plus der analytische Boden und die Wandklemme von `tests/lap_harness.lua`, reines Lua 5.5, 14 Rennen gleichzeitig auf einer Maschine), **nicht** eine Engine-Zeit und nicht die Bildzeit.

| Profil | Rennen mit `TICK` | Schritt Median | p99 | p99,9 | größter Schritt |
|---|---|---|---|---|---|
| Encore (9) | 39 | 10,82 ms | 15,79 ms | 16,32 ms | 53,7 ms (5,0-faches des Medians) |
| Legendary Set (11) | 39 | 11,24 ms | 16,94 ms | 17,84 ms | 56,8 ms (5,0-faches) |

* Hinweis: Median und Verteilung liegen in beiden langen Profilen eng beieinander (Legendary Set +4 % im Median), kein Hinweis auf eine Rennlängen-Abhängigkeit des Schritts. **Ob der Schritt innerhalb eines Rennens wächst, ist NOT MEASURED** (der Probe protokolliert Perzentile je Rennen, nicht den Verlauf).
* Spitzen bis zum Fünffachen des Medians gibt es; sie liegen bei 0,1 % der Schritte (p99,9 nur 1,5 bis 1,6 ms über p99). Ursache nicht getrennt: bei 14 parallelen Läufen sind Betriebssystem- und Speicherbereinigung nicht ausgeschlossen. Keine Zuordnung zu Boxengasse, Wetterwechsel oder Zielflagge.
* **Für die Engine:** Bildrate, Bildzeit-Spitzen, GPU und Speicher in langen Rennen sind **NOT MEASURED**; sie gehören an die Radeon-Läufe (S5-35) und den Langzeittest (S5-36). Die Zielzeit des Siegers eines langen Rennens liegt im Harness zwischen 689 s (Encore Iron Chorus) und 1 192 s (Legendary Set Frostfire Run `heavy_snow`), Median 871 s (Encore) und 1 079 s (Legendary Set), also 11 bis 20 Minuten; die Messreihen in der Engine müssen so lang laufen.
