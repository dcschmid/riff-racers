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
| Lange Rennphase (mehr als 2 Minuten Messfenster, 11 Runden) | `MEASURED` (S5-35 Bildrate, §9.6; S5-36 Speicher und Zähler, §9.12) | das Werkzeug begrenzte das Einschwingen auf 60 s; der Dauerlauf S5-36 hat ein Rennen über 957 Rennsekunden und zehn Besuche derselben Strecke gefahren |
| Last eines Boxenstopps mit zwölf Fahrern in der Engine | `NOT MEASURED` | keine Engine-Szene mit Boxenstopp unter Messung (S5-14 bis S5-19); analytisch siehe `01-baseline.md` §9 |
| Update-Kosten je Lua-System | `NOT MEASURED` | vorhandene Wege: `racing.profile_dump=1` (Defold-Scopes), `tests/ai_perf.lua` (nur analytisch, Lua 5.4), nicht ausgeführt |
| Release-Engine im Rennen | `NOT MEASURED` | nicht startbar (Sprint 6) |
| 1920×1080 und höher | `NOT MEASURED` | nicht verlangt; 1280×800 und 1280×720 sind die Zielauflösungen |
| Frame-Pacing (Einzelbilder) | `NOT MEASURED` | die Bildzeiten sind Perzentile des Spieles, nicht der Anzeige |
| Wiederholungen über mehrere Tage | `NOT MEASURED` | eine Sitzung |

**Stand S5-35 (2026-12-05):** das lange Rennen und die Boxenwelle sind in §9.6 und §9.7 gemessen (Legendary Set, 11 Runden; Profilerbilder in der Welle); die Update-Kosten je System sind für Vorher/Nachher in §9.5 und für die Welle in §9.7 als Profilerzeiten gemessen. Die übrigen Zeilen dieser Tabelle gelten unverändert.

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
* **Für die Engine:** Bildrate, Bildzeit-Spitzen, GPU und Speicher in langen Rennen sind **NOT MEASURED**; sie gehören an die Radeon-Läufe (S5-35) und den Langzeittest (S5-36). **Seit S5-35:** gemessen für 800 und 720 mit zwei ruhigen Läufen (§9.6); der Dauertest bleibt S5-36. Die Zielzeit des Siegers eines langen Rennens liegt im Harness zwischen 689 s (Encore Iron Chorus) und 1 192 s (Legendary Set Frostfire Run `heavy_snow`), Median 871 s (Encore) und 1 079 s (Legendary Set), also 11 bis 20 Minuten; die Messreihen in der Engine müssen so lang laufen.


## 9. S5-35: Nachher gegen Vorher auf der Radeon 890M (Rohdaten `baseline/perf-s535/`, Umgebung `baseline/perf-s535/environment.json`)

Stand: 2026-12-05, Nachtrag 2026-12-06 (Abschnitt 9.11: O-143, O-146, O-147, Telemetrie an/aus). Paket **S5-35**. „Nachher“ ist Commit `148ca0a5` (Spieldateien sauber), „Vorher“ ist die S5-04-Baseline `cccd5911`. Debug-Engine Defold 1.14.1, Vulkan auf der **AMD Radeon 890M (RADV STRIX1)**, HIGH, dynamische Auflösung aus, vsync aus. Keine Spieldatei, kein `game.project`, keine KI, keine Grafikeinstellung und keine Fahrerzahl wurde geändert; neu sind nur Messwerkzeuge (`tools/validation/pit_wave_profile.py`, kleine Ergänzungen in `tools/vfx_baseline.py` und `tools/validation/perf_baseline.py`).

### 9.1 Ergebnis in Kürze

- **Gleiche Szenen wie S5-04, gleiche Einstellungen (Abschnitt 9.3):** Iron Chorus, 12 Fahrer, trocken: 1280×800 **76,7 fps** (74,2 bis 78,1) gegen 73,0 (S5-04, Swap voll) und 72,7 (Swap aus); 1280×720 **73,0 fps** (69,2 bis 75,9) gegen 72,7 und 77,4. Regen (`heavy_rain`, Wetter-Seed 483927): 800 **57,9 fps** (vier Läufe, 54,5 bis 60,8), 720 **59,9 fps** (58,6 bis 61,6) gegen 59,4 und 61,9 in der ruhigen S5-04-Reihe 5. **Alle Unterschiede liegen unter 10 %, also nicht belegbar** (Regel aus Abschnitt 7).
- **Verschränkter Vorher/Nachher-Vergleich (Abschnitt 9.4):** derselbe Rechner, dieselbe Engine, derselbe Seed 731, abwechselnd Vorher-Baum und Nachher-Baum. Iron Chorus 800 trocken: gepoolt über 7 Paare Bildzeit-Median **+9,7 %** (95-%-Intervall −7,7 bis +13,6 %), langsamer in 4 von 7 Paaren; Iron Chorus 720 trocken **+0,1 %**; Iron Chorus 800 Starkregen **−3,2 %**. **Eine Regression ist nicht belegt, und bis etwa +13 % war sie nicht ausgeschlossen** (O-143). **Nachtrag 9.11:** zehn weitere Paare auf ruhigerem Rechner +1,8 % (−4,3 bis +6,1 %), gepoolt über 17 Paare +2,9 % (−4,3 bis +9,7 %); zwei volle Rennen je Arm (Seed 731, 800) auf ruhigem Rechner 85,6 / 86,5 fps (Vorher) gegen 85,9 fps (Nachher). Keine Regression gefunden.
- **Updateprofil der Engine (Abschnitt 9.5):** bei denselben Rennsekunden (41, 85, 160) ist die Hauptschleife im Nachher-Stand **nicht teurer**, sondern im Median **1,2 ms kleiner** (Step 10,8 ms gegen 12,0 ms; Skript 4,6 gegen 5,8 ms). Kein Skript, das gewachsen wäre, außer `bootstrap.script update` (+0,06 ms).
- **Langes Rennen (Abschnitt 9.6):** Legendary Set, 11 Runden, 12 Fahrer, Iron Chorus, Seed 731, **das ganze Rennen im Messfenster** (Rennsekunde 32 bis 853): 800 **76,5 fps**, P95 21,6 ms, P99 28,7 ms; 720 **74,6 fps**, P95 22,1 ms, P99 29,3 ms. Das ist so schnell wie das 60-s-Fenster; das lange Rennen bremst nicht erkennbar. Speicher (RSS) wächst über 14 Minuten von 452 auf 471 MiB (+19 MiB, am meisten in den ersten zwei Minuten), VRAM und GTT bleiben flach.
- **Pitstop-Welle (Abschnitt 9.7):** zehn Profilerbilder je Lauf über Runde 2 bis 5 (Rennsekunde 60 bis 340), zwei Läufe je Arm: **Bilder mit Boxenaktivität sind nicht teurer als solche ohne** (Nachher: Step 11,4 gegen 13,7 ms Median; Vorher: 13,5 gegen 14,4 ms). Das sind Einzelbilder mit großer Streuung (6 bis 25 ms); es ist **keine Dauerlast der Welle gemessen**.
- **Weder Fahrerzahl noch Grafikqualität wurden reduziert.** Es gab keinen Eingriff am Spiel, deshalb keine Optimierung (Befund „bereits erfüllt“, soweit gemessen).
- **Status PARTIAL.** Gründe: ein ruhiger Rechner im strengen Sinn, 64 GB RAM und Akkubetrieb bleiben `NOT MEASURED`; ein Teil der Läufe war durch Fremdlast gestört (siehe unten); der GPU-Anteil des 800-Befunds ist nicht gemessen. Der Fall Iron Chorus 800 trocken ist nach dem Nachtrag 9.11 **keine belegte Regression** (Obergrenze der gepaarten Messung etwa +6 %, gepoolt +10 %); die Debug-Telemetrie an/aus ist gemessen (kein belegbarer Einfluss, 9.11).

### 9.2 Umgebung und was sich seit S5-04 geändert hat

| Punkt | Wert |
|---|---|
| Rechner, GPU, Energie | wie Abschnitt 2: Ryzen AI 9 HX 370, Radeon 890M (Vulkan 1.4.354), 46 GiB sichtbar, Profil `low-power`, Governor `powersave`, 2,0-GHz-Deckel, Netzteil |
| **Geändert seit S5-04** | **Fedora 44 → 45, Kernel 7.3.4 → 7.3.6, Mesa-Vulkan 26.2.8-1.fc45; die Mesa-Version von S5-04 ist nicht festgehalten.** Ein Vergleich gegen die Zahlen von vor einer Woche (9.3) enthält diesen Unterschied; der verschränkte Vergleich (9.4) nicht, weil beide Arme im selben Zustand laufen |
| Swap | 8 191 MiB gesamt, in jeder Serie leer (S5-04 Reihe 1 bis 4: fast voll) |
| Fremdlast | `blender -b`-Aufträge eines anderen Projekts (bis zu sechs Kerne) liefen zeitweise; jeder Lauf trägt `other_cpu_pct`. Gestört markiert (Schwelle 8 %): 8 von 14 Läufen der Serien 9.3 und 1 von 3 Läufen des langen Rennens (9.6); im A/B-Vergleich 3 von 26 Läufen über 20 % (26 bis 31 %) |
| Bildschirm | in jedem gewerteten Lauf entsperrt; die A/B-, Profil- und Boxenwellen-Läufe liefen unter `systemd-inhibit --what=idle:sleep`. Zwei Regenläufe bei gesperrtem Bildschirm (63,2 und 70,4 fps) wurden verworfen |
| Engine | dieselbe Debug-Engine in beiden Armen; `render_benchmark.lua` ist in beiden Bäumen byte-gleich (`git diff cccd5911 HEAD -- game/main/render_benchmark.lua` ist leer) |
| Vorher-Baum | `git archive cccd5911` nach `build/s535/before`, dort `./tools/defold build`; kein Worktree, kein Branch |
| Spielstand dazwischen | `git diff cccd5911 HEAD --stat -- game game.project assets`: 43 Dateien (Boxen- und Reifenlogik, KI-Spezialfälle, Fahrregler, HUD, Wetter-Marken, drei Strecken-GLB und die Kathedrale); **Iron Chorus selbst ist unverändert** |

### 9.3 Gleiche Szenen wie S5-04 (`baseline/perf-s535/dry-rain/`)

Werkzeug und Befehl wie in Abschnitt 4 (`tools/validation/perf_baseline.py … --rain`), dazu drei Regen-Wiederholungen (`--reps 0 --rain`, Ordner `rain-a`, `rain-b`, `rain-c`). Ein Lauf stürzte beim Start ab, weil das verschachtelte Xwayland noch nicht annahm (Fehler der Testumgebung, nicht des Spiels; der Fehlstart steht im Roh-Ordner, die Wiederholung lief sauber).

| Szene | Auflösung | Läufe (fps) | Mittel | Median-Bildzeit | P95 | P99 | `other_cpu` je Lauf (%) | S5-04, Swap voll / Swap aus |
|---|---|---|---:|---:|---:|---:|---|---|
| trocken | 1280×800 | 78,1 / 74,2 / 77,7 | **76,7** | 13,0 ms | 20,8 | 26,3 | 3,3 / 4,2 / **8,6** | 73,0 / 72,7 |
| trocken | 1280×720 | 73,8 / 75,9 / 69,2 | **73,0** | 13,6 ms | 22,0 | 28,6 | 4,7 / **24,7** / **14,2** | 72,7 / 77,4 |
| Regen | 1280×800 | 54,5 / 57,7 / 58,5 / 60,8 | **57,9** | 16,4 ms | 28,0 | 35,1 | **38,4** / **26,9** / **12,6** / 3,3 | 66,7 / 59,4 |
| Regen | 1280×720 | 58,6 / 58,6 / 61,6 / 60,9 | **59,9** | 16,0 ms | 28,0 | 35,7 | **18,8** / **20,2** / 6,1 / 4,8 | 66,1 / 61,9 |

(fett = über der Störschwelle von 8 %; Median, P95, P99 der Spalten sind Mediane der Läufe). Ungestört liegen die Regenläufe bei **60,8 fps (800)** und **60,9 / 61,6 fps (720)**, also bei 59,4 und 61,9 der ruhigen Reihe 5. RSS 452 bis 465 MiB, ein Kern (`proc_cpu` 1,02), GPU 35 bis 42 % wie in S5-04. **Kein belegter Unterschied.**

### 9.4 Verschränkter A/B-Vergleich (`baseline/perf-s535/ab/`, `ab2/`)

`tools/vfx_baseline.py ab` (Sprint 3): Vorher-Baum und Nachher-Baum laufen abwechselnd (Vorher, Nachher, Nachher, Vorher …) in frischen Engines, derselbe Seed 731, Schwierigkeit `headliner` (12 Fahrer), 30 s Einschwingen und 60 s Fenster, nur die Radeon sichtbar (`--radeon-only`). Serie 1: drei Szenen mal drei Paare; Serie 2: vier weitere Paare der Referenzszene.

| Szene | Paare | Median Vorher / Nachher (ms) | Δ Median | gepaart | P99 Vorher / Nachher | Δ P99 | langsamer | Flag |
|---|---:|---|---:|---:|---|---:|---|---|
| VFX-01 Iron Chorus 800 trocken (Serie 1) | 3 | 12,82 / 14,00 | +9,3 % | +11,6 % | 25,7 / 27,3 | +5,9 % | 2 von 3 | W |
| VFX-01 (Serie 2, `max-other-cpu 30`) | 4 | 12,62 / 13,00 | +3,0 % | +1,0 % | 26,1 / 27,2 | +4,3 % | 2 von 4 | keins |
| **VFX-01 gepoolt (`pool`)** | **7** | | **+9,7 %** (95 %: −7,7 bis +13,6) | | | **+5,9 %** (−4,8 bis +13,9) | **4 von 7** | |
| VFX-06 Iron Chorus 720 trocken | 3 | 10,00 / 10,01 | +0,1 % | −1,5 % | 20,5 / 20,4 | −0,9 % | 1 von 3 | keins |
| VFX-10 Iron Chorus 800 Starkregen | 3 | 15,20 / 14,71 | −3,2 % | −0,7 % | 31,8 / 32,3 | +1,6 % | 1 von 3 | keins |

Rohläufe (fps, Vorher → Nachher je Wiederholung): VFX-01 Serie 1 69,7→70,9 · 81,8→73,9 · 79,1→72,2 (die erste Wiederholung lief bei 29 bis 31 % Fremdlast, die beiden anderen bei unter 2 %); Serie 2 73,1→78,7 · 82,8→72,1 · 82,8→75,4 · 77,1→88,3; VFX-06 101,0→97,2 · 100,2→101,3 · 103,0→104,5; VFX-10 66,2→66,6 · 54,4→65,2 · 65,0→63,3.

- **Das Flag W (Warnung über der Grenze) von Serie 1 bestätigt sich in Serie 2 nicht** (+3,0 %, kein Flag; `C` verlangt 80 % der Paare). Gepoolt ist der Median +9,7 %, aber das Intervall enthält 0 und das Nachher ist nur in 4 von 7 Paaren langsamer. **Nicht belegt, nicht ausgeschlossen.**
- **Pro Rennsekunde (`vfx_baseline.py seconds`, Serie 1):** der Median der Sekunden-Mediane ist 14,43 ms (Vorher) gegen 14,58 ms (Nachher), also **+1 %**. Die Unterschiede sitzen in zwei Abschnitten: Rennsekunde 39 bis 42 (Vorher fällt auf 8 ms, Nachher bleibt bei 12 bis 13 ms) und 80 bis 90 (Vorher 10 bis 13 ms, Nachher 14 bis 15 ms). Dort fahren die beiden Bäume nicht mehr dasselbe Rennen (das Fahrverhalten wurde in Sprint 5 geändert), die Kamera sieht also andere Bilder; ein Kostenunterschied des Codes ist daraus nicht ableitbar.
- **720 und 800 widersprechen sich:** ein Mehraufwand im Code müsste bei 720 auch zu sehen sein (Hauptthread begrenzt), ist es aber nicht (+0,1 %).
- **Die 720-Werte des A/B-Werkzeugs (≈ 100 fps) sind nicht die von `perf_baseline.py` (≈ 73 fps).** Das A/B-Werkzeug startet ein 1280×800-Xwayland mit einem 1280×720-Fenster darin und die Schwierigkeit `headliner`; `perf_baseline.py` ein 1280×720-Xwayland und die Standardschwierigkeit. Die Ursache ist nicht getrennt (O-145); der Vergleich Vorher/Nachher innerhalb eines Werkzeugs bleibt gültig.

### 9.5 Updateprofil der Engine, Vorher gegen Nachher (`baseline/perf-s535/profile/`)

`tools/vfx_perf_isolate.py run --track iron_chorus --arms before,after --reps 4 --at 41,85,160,240` (Profiler an, ein Bild bei jeder dieser Rennsekunden; das Bild bei 240 s wurde im Zeitrahmen nicht erreicht, also drei Bilder je Lauf, 12 je Arm). Absolute Zeiten gelten nur zum Vergleich innerhalb der Serie.

| Zeit je Bild (ms, Median) | Vorher | Nachher | Δ |
|---|---:|---:|---:|
| Step (Hauptschleife) | 12,01 | 10,83 | −1,18 |
| Sim | 11,73 | 10,57 | −1,16 |
| Skripte gesamt | 5,85 | 4,62 | −1,23 |
| davon `fixed_update` `bootstrap.script` | 4,42 | 3,51 | −0,91 |
| davon `update` `bootstrap.script` | 1,63 | 1,69 | **+0,06** |
| `update` `hud.gui_script` | 0,473 | 0,468 | −0,005 |
| `update` `racing.render_script` | 0,534 | 0,478 | −0,056 |
| Modelle / Rigs / Partikel / Zeichnen | 0,54 / 0,14 / 0,23 / 2,11 | 0,43 / 0,12 / 0,21 / 2,03 | −0,11 / −0,02 / −0,02 / −0,08 |

Je Rennmoment (Step, Median über vier Läufe): Sekunde 41 Vorher 13,3 → Nachher 9,5 ms; 85: 15,5 → 13,4 ms; 160: 10,9 → 8,7 ms. **Der Nachher-Stand ist in allen drei Momenten billiger.** Das gilt für die CPU-Seite; ein GPU- oder Compositing-Unterschied bei 800 ist damit nicht ausgeschlossen (GPU-Belegung in Serie 1, drei Läufe je Arm: Vorher 29 bis 32 %, Nachher 26 bis 36 %).

### 9.6 Das lange Rennen, 11 Runden (`baseline/perf-s535/long/`)

`benchmarks/defold-1.14.1/run-benchmark.py … --warmup 30 --measure 840 --config racing.difficulty=legendary_set --config racing.weather=off --config racing.race_seed=731` (Lauf 1 ohne Seed). Das Messfenster beginnt bei Rennsekunde 32 und endet mit dem Rennende (Sieger über die Linie bei etwa 850 s); die harness-eigene Gültigkeit ist deshalb `racing_valid=false` (die letzten Bilder liegen nach der Zielflagge), die Bildzeiten der Rennphase sind gültig. Bildschirm in allen drei Läufen aktiv (kein Einbruch auf 1 fps).

| Lauf | fps | Median | P95 | P99 | P99,9 | größtes Bild | Bilder > 33 ms | `other_cpu` | RSS Mittel / max (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 800, zufälliger Seed | 67,6 | 14,69 ms | 24,5 | 31,7 | 40,4 | 105 ms | 373 | **14,4 %** (blender) | 464 / 474 |
| 800, Seed 731 | **76,5** | 13,07 ms | 21,6 | 28,7 | 36,5 | 93 ms | 150 | 4,0 % | 464 / 476 |
| 720, Seed 731 | **74,6** | 13,27 ms | 22,1 | 29,3 | 38,1 | 82 ms | 220 | 2,5 % | 464 / 476 |

- **Der gestörte Lauf (67,6 fps) zeigt, wie stark Fremdlast wirkt (−12 %), die beiden ruhigen Läufe liegen auf dem Niveau des 60-s-Fensters** (76,7 fps bei 800).
- **Verlauf:** Mittel der Sekunden-Mediane je Minute im Lauf 1 (Rennsekunde 32 bis 691, 659 Werte): 15,1 · 14,1 · 14,9 · 14,1 · 14,6 · 16,3 · 14,7 · 15,8 · 17,0 · 15,3 · 16,3 ms, also ein Anstieg von 15,1 auf 16,3 ms (etwa 8 %) bei Schwankungen von ±1 ms zwischen den Minuten. Lauf 1 hatte 14,4 % Fremdlast im Mittel; ob sie sich im Lauf änderte, ist nicht ausgewertet. **Ein Anstieg durch das Spiel ist weder belegt noch ausgeschlossen.** Für Lauf 2 und 3 liegen die Sekunden-Mediane nicht vor: die Zeile `RENDER_BENCHMARK_SECONDS` wird von der Engine nach etwa 3,9 kB abgeschnitten, und je nach Schlüsselreihenfolge steht dann nur das Maximum darin (O-146).
- **Die langsamsten Bilder wiederholen sich nicht:** Lauf 2 bei Rennsekunde 853 (Zielflagge), 683, 297, 123, 578; Lauf 3 bei 385, 654, 54, 222. Gleicher Seed, andere Stellen: das spricht für Rauschen des Betriebssystems und des Speichers, nicht für eine Rennstelle. Zwei der Spitzen (297 s in Lauf 2, 385 s in Lauf 3) fallen in die Zeit der Boxenwellen (9.7); die anderen sechs nicht.
- **Speicher (Mittel über fünf gleich lange Abschnitte, MiB):** RSS 452,5 · 462,6 · 464,6 · 465,6 · 469,0 (Lauf 1), 452,3 · 462,2 · 463,8 · 465,3 · 471,1 (Lauf 2), 452,7 · 462,4 · 464,1 · 465,7 · 471,0 (Lauf 3); PSS 389 bis 408; Höchstwert (HWM) 474 bis 476. Das ist **ein Anstieg von etwa 19 MiB in 14 Minuten (1,3 MiB je Minute), davon die Hälfte in den ersten zwei Minuten**, in allen drei Läufen gleich. GPU: VRAM 179 / 173 MiB (800 / 720), GTT 251 bis 254 MiB, flach. RSS, PSS, VRAM und GTT sind Sichten auf denselben Speicher und werden nicht addiert. Ein Leck ist daraus nicht ablesbar, ein Lauf über 14 Minuten schließt aber auch ein langsames nicht aus (der Dauertest gehört zu S5-36).
- Temperatur und Takt: CPU 55 bis 64 °C, mittlerer Takt 1,2 bis 1,7 GHz (Deckel 2,0 GHz), GPU-Leistung 23 bis 34 W, kein Abregeln außerhalb des Profils.

### 9.7 Die Pitstop-Welle in der Engine (`baseline/perf-s535/pitwave/`)

`tools/validation/pit_wave_profile.py build/s535/pitwave --before-root build/s535/before --reps 2`: Legendary Set, 12 Fahrer, Iron Chorus, Seed 731, Profiler an, ein Bild bei den Rennsekunden 60, 120, 170, 190, 210, 230, 250, 270, 300, 340, vier Läufe (zwei je Arm, abwechselnd). Je Bild: Zeit der Engine-Bereiche und die Zahl der Boxenanfragen minus Freigaben (`RIFF_PIT`-Zeilen im Log vor dem Bild).

- **Im Nachher-Stand beginnt die Welle später als im Vorher-Stand:** erste KI-Anfragen Vorher vor Sekunde 170 (drei Fahrer in der Boxenphase), Nachher erst um Sekunde 300 (elf Fahrer, 0 Reifenwechsel fertig), bei 340 s fünf Fahrer in der Boxenphase und sechs fertige Wechsel. Das ist eine Folge der Sprint-5-Daten (Reifen, Strategie), **kein Leistungsbefund**; die Ursache ist im Nachtrag 9.11 eingegrenzt (frühe Zusammenstöße in Runde 1, kein Strategie- oder Datenwechsel).
- **Zeit je Bild (Median über alle zehn Bilder mal zwei Läufe):** Step Vorher 13,5 ms, Nachher 12,7 ms; Skripte 7,6 gegen 6,2 ms; GUI 1,10 gegen 1,12 ms; Rigs 0,13 gegen 0,14 ms; Zeichnen 2,3 gegen 2,5 ms.
- **Bilder mit Boxenaktivität gegen Bilder ohne:** Nachher 11,4 ms (vier Bilder) gegen 13,7 ms (sechzehn); Vorher 13,5 ms (sechzehn) gegen 14,4 ms (vier). **Die Boxenaktivität macht ein Bild nicht erkennbar teurer.**
- **Streuung:** Einzelbilder reichen von 6 bis 25 ms Step (Kameraansicht und Feldlage wechseln); das größte Nachher-Bild (25,3 ms, Skripte 17,3 ms) liegt bei Rennsekunde 170, **vor** der ersten Boxenanfrage. Eine Ursache ist nicht getrennt; die Harness-Messung aus S5-29 (§8) kennt dieselben Einzelspitzen (0,1 % der Schritte bis zum Fünffachen des Medians).
- **Höchstwert je Rennsekunde im langen Rennen (Zeile `RENDER_BENCHMARK_SECONDS`, nur die ersten etwa 660 Sekunden; Lauf 2 / Lauf 3, Mittel der Sekunden-Höchstwerte in ms):** ruhige Abschnitte 60 bis 200 s 28,0 / 27,5 und 420 bis 600 s 28,2 / 29,0; erste Welle 280 bis 340 s **31,0 / 29,3**; zweite Welle (Reifenwechsel mit `lap=4`, aus der Rundenzeit auf etwa 360 bis 420 s geschätzt, nicht gemessen) 29,3 / 30,3 (Lauf 3 dort mit dem 82-ms-Bild bei 385 s). Das ist in der ersten Welle ein Anstieg von 5 bis 10 %, aber 340 bis 360 s (nach der Welle) liegt in Lauf 2 mit 31,5 ms genauso hoch; **kein Unterschied, den zwei Läufe belegen**.
- **Grenze:** zwei Läufe je Arm und ein Bild je Messpunkt sind keine Dauermessung der Welle; eine Aussage über die **durchgehende** Last der Welle (Zeit je Bild über die ganze Welle) ist `NOT MEASURED`. Die Bildzeiten des langen Rennens aus 9.6 (P99 29 ms) zeigen im Aggregat keinen Einbruch (0,2 bis 0,4 % der Bilder über 33 ms).

### 9.8 Szenen und Messpunkte dieses Pakets (Test-IDs in `07-telemetry.md` §46)

| ID | Szene | Messung | Ergebnis |
|---|---|---|---|
| T-407 | Iron Chorus 12 Fahrer trocken, 800 und 720, drei Läufe, wie S5-04 | fps, Median, P95, P99, RSS | 76,7 / 73,0 fps, innerhalb 10 % der Baseline |
| T-408 | Iron Chorus Starkregen, 800 und 720, vier Läufe | dieselben | 57,9 / 59,9 fps; ungestört 60,8 bis 61,6 |
| T-409 | A/B `cccd5911` gegen `148ca0a5`, VFX-01/06/10 und 4 weitere Paare | Median, P99, gepaart | VFX-01 +9,7 % (−7,7 bis +13,6), VFX-06 +0,1 %, VFX-10 −3,2 % |
| T-410 | Profilerbilder Vorher/Nachher bei 41, 85, 160 s | Step, Skripte, Skopen | Nachher −1,2 ms |
| T-411 | Langes Rennen 11 Runden, 800 und 720 | fps, Perzentile, RSS-Verlauf | 76,5 / 74,6 fps; RSS +19 MiB in 14 min |
| T-412 | Pitstop-Welle, zehn Profilerbilder je Lauf | Step, Skripte nach Boxenaktivität | kein erkennbarer Mehraufwand |
| T-413 | Debug-Telemetrie an/aus (`racing.weather_log`, `racing.cap_log`) | Bildzeit | `NOT TESTED` (siehe 9.9) |

### 9.9 NOT MEASURED, NOT TESTED und Grenzen

| Punkt | Status | Grund / Weg |
|---|---|---|
| Optionale Debug-Telemetrie an/aus | `MEASURED` (Nachtrag 9.11) | `racing.ai_telemetry=1` und `racing.cap_log=1`, zehn Paare: +3,4 % Median (−1,5 bis +8,1 %), P99 −1,5 %; kein belegbarer Einfluss. Nicht gemessen: `racing.devtools`, `racing.weather_log` allein |
| Ruhiger Rechner | `NOT MEASURED` | Fremdlast aus einem anderen Projekt trat in beiden Reihen auf (siehe 9.2); die gewerteten A/B-Läufe liegen bei 1 bis 6 % bis auf drei (26 bis 31 %) und zwei weitere bei 9 bis 11 % |
| Ursache der Abweichung 720 zwischen `perf_baseline.py` und dem A/B-Werkzeug | `NOT MEASURED` | O-145 |
| GPU- oder Compositing-Anteil des 800-Befunds | `NOT MEASURED` | der Profiler misst die CPU-Skopen; ein Lauf mit GPU-Zeitstempeln wurde nicht gemacht |
| Mesa, Kernel von S5-04 | `NOT MEASURED` | nicht festgehalten; ab jetzt schreibt `perf_baseline.py` beides in `conditions.power` |
| Durchgehende Zeit je Bild über die Boxenwelle | `MEASURED` (Nachtrag 9.11) | zwei volle Rennen je Arm, Sekunden-Mediane Rennsekunde 32 bis 852; die Welle als eigene Last ist nicht abgrenzbar |
| Sekunden-Mediane der Läufe 2 und 3 des langen Rennens (Abschnitt 9.6) | `NOT MEASURED` | Logzeile abgeschnitten; die Zeile wird seit Nachtrag 9.11 in Teilen gedruckt (O-146), die vier neuen Rennen haben vollständige Reihen |
| 64 GB RAM, Akkubetrieb, Gehäuse, Lüfter, 1920×1080, Release-Engine, Frame-Pacing der Anzeige | `NOT MEASURED` | wie Abschnitt 6 |
| Andere GPU | nicht gemessen | die RTX 5070 ist eingebaut und wurde nicht benutzt (die A/B-, Profil- und Boxenwellen-Läufe sperren den NVIDIA-Treiber aus); kein Wert dieses Abschnitts gilt für eine andere GPU |

### 9.11 Nachtrag 2026-12-06: O-143, Telemetrie an/aus, O-146, O-147 (Rohdaten `baseline/perf-s535/ab3/`, `pitwave-o147/`, `long-{after,before,before2,after2}-per-second.json`)

Gleiche Bäume wie oben (Vorher `cccd5911` als `git archive`, Nachher `148ca0a5`), dieselbe Engine, nur die Radeon sichtbar, Läufe einzeln unter `systemd-inhibit --what=idle:sleep`. Seit dem Hauptteil ist **eine Spieldatei** hinzugekommen: `game/main/render_benchmark.lua` (nur Entwicklungswerkzeug, O-146); `game.project`, KI und Spielregeln sind unverändert.

**O-143: zehn weitere Paare, Iron Chorus 1280×800 trocken, Seed 731, `headliner`** (`vfx_baseline.py arms … --arms before,after,telemetry_on --reps 10`; Fremdlast je Lauf 1,1 bis 10,4 %, alle 30 Läufe angenommen, kein Lauf wiederholt).

| Vergleich | Paare | Median der Bildzeit | 95-%-Intervall | langsamer | P99 |
|---|---:|---:|---|---:|---|
| Vorher → Nachher (diese Serie) | 10 | **+1,8 %** (12,42 gegen 12,38 ms im Arm-Median) | −4,3 bis +6,1 % | 6 von 10 | +1,5 % (−4,2 bis +5,7) |
| Vorher → Nachher, **gepoolt mit Serie 1 und 2** | 17 | **+2,9 %** | −4,3 bis +9,7 % | 10 von 17 | +2,0 % (−4,2 bis +7,4) |

- Die große Abweichung der ersten Serien (+9,7 % über 7 Paare, Intervall bis +13,6 %) bestätigt sich nicht: die zehn neuen Paare liegen im Rauschen (Einzelpaare −7,0 bis +11,8 %). **Keine Regression belegt; die Obergrenze liegt jetzt bei etwa +6 % (diese Serie) und etwa +10 % (alle 17 Paare).** Unter der Regel aus Abschnitt 7 (unter 10 % nicht belegbar) bleibt es ein Befund ohne Beleg; es wurde nichts optimiert.
- **Volle Rennen auf ruhigem Rechner** (Legendary Set, 11 Runden, Iron Chorus, Seed 731, 1280×800, Fenster Rennsekunde 32 bis 852; Reihenfolge Nachher, Vorher, Vorher, Nachher):

| Lauf | fps | Median | P95 | P99 | `other_cpu` | RSS Mittel / max (MiB) |
|---|---:|---:|---:|---:|---:|---|
| Nachher 1 | 80,9 | 12,34 ms | 20,3 | 26,5 | 5,2 % | 464 / 476 |
| Vorher 1 | 85,6 | 11,54 ms | 19,4 | 25,0 | 1,2 % | 464 / 475 |
| Vorher 2 | 86,5 | 11,40 ms | 19,2 | 24,7 | 1,2 % | 465 / 480 |
| Nachher 2 | 85,9 | 11,47 ms | 19,3 | 24,7 | 1,1 % | 464 / 478 |

  Bei gleicher Fremdlast (1,1 bis 1,2 %) sind Vorher (85,6 und 86,5 fps) und Nachher (85,9 fps) **gleich**; der einzige langsamere Lauf (Nachher 1, 80,9 fps) hatte 5,2 % Fremdlast. `racing_valid=false` ist wie in 9.6 die Folge der letzten Bilder nach der Zielflagge. Alle vier Rennen haben 18 Boxenanfragen (Vorher 11, Nachher 10 fertige Reifenwechsel).

**Durchgehende Zeit je Bild über die Boxenwelle** (Sekunden-Mediane, Mittel je Fenster in ms; erste Zahl Median, zweite Höchstwert):

| Fenster (Rennsekunde) | Nachher 1 | Vorher 1 | Vorher 2 | Nachher 2 |
|---|---|---|---|---|
| 60 bis 160 | 12,6 / 25,9 | 12,4 / 25,0 | 11,6 / 24,6 | 11,5 / 23,6 |
| 160 bis 280 (Vorher: Welle ab ≈ 170) | 13,0 / 26,6 | 12,6 / 26,0 | 11,7 / 24,4 | 12,1 / 24,7 |
| 280 bis 340 (Nachher: Welle ab ≈ 300) | 14,5 / 28,0 | 12,2 / 25,5 | 11,5 / 25,6 | 12,6 / 26,0 |
| 340 bis 420 | 14,3 / 29,0 | 12,4 / 25,6 | 11,8 / 25,1 | 12,5 / 24,9 |
| 420 bis 600 | 13,4 / 25,3 | 12,3 / 24,7 | 12,5 / 25,2 | 13,5 / 26,1 |
| 600 bis 852 | 11,8 / 24,5 | 12,0 / 24,8 | 12,5 / 25,3 | 11,5 / 24,5 |

  Im ersten Nachher-Lauf (mit 5,2 % Fremdlast) liegt das Fenster der Welle 1,5 bis 2 ms über den ruhigen Abschnitten; im zweiten Nachher-Lauf nur etwa 1 ms und **gleich hoch wie 420 bis 600 s**, in den Vorher-Läufen gibt es kein Fenster. Eine Last, die an der Boxenwelle hängt, ist damit **nicht belegt**: die Zeit je Bild folgt im Wesentlichen der Lage des Feldes (Pulk, Kameraansicht) und schwankt um ±1 ms je Minute. Größte Sekunden-Höchstwerte: 92 bis 97 ms in der Sekunde der Zielflagge (850 bis 852 s), sonst 40 bis 50 ms. Im Lauf Nachher 1 liegen vier der fünf größten (337, 362, 370, 373 s; 44 bis 50 ms) in der Welle; in Nachher 2 (698, 527, 226, 265, 453 s) und in beiden Vorher-Läufen (z. B. 397, 221, 527 s und 199, 294, 356 s) liegen sie verstreut. Grenze: ein Lauf je Anordnung der Reihenfolge, vier Läufe, kein Test auf Gleichheit.

**Debug-Telemetrie an/aus (T-414):** dritter Arm der Serie, der Nachher-Baum mit `racing.ai_telemetry=1 racing.cap_log=1` (Zähler je Fahrer und die Zeitreihe `CAP`, eine Zeile je Kart etwa alle 0,1 s Rennzeit, in den Engine-Log). Gegen den Nachher-Arm: Median der Bildzeit **+3,4 %** (−1,5 bis +8,1 %, langsamer in 7 von 10 Paaren; Arm-Median 13,01 gegen 12,38 ms), P99 **−1,5 %** (−3,7 bis +3,9 %, 4 von 10). Gegen den Vorher-Arm +3,9 % (+0,7 bis +10,2 %, 9 von 10). **Kein belegbarer Einfluss auf den P99; im Median kleiner als die 10-%-Schwelle, aber ein kleiner Mehraufwand (etwa 0,6 ms) ist nicht ausgeschlossen.** Die Telemetrie ist ein Entwicklungsschalter (`dev_config`, in Release-Engines aus) und gehört nicht zur Spielerfahrung. Nicht gemessen: `racing.devtools=1`, `racing.weather_log=1` allein.

**O-146: abgeschnittene Zeile.** `game/main/render_benchmark.lua` druckt jetzt zusätzlich zur unveränderten Zeile `RENDER_BENCHMARK_SECONDS` (sie bleibt für kurze Fenster die Quelle) bei mehr als 100 Sekunden Fenster `RENDER_BENCHMARK_SECONDS_PART` in Teilen zu 60 Sekunden; `tools/vfx_baseline.py` liest die Teile (`per_second_from_log`), sonst die Einzelzeile. **Gemessen im Engine-Lauf:** ein volles Rennen (Fenster 32 bis 852) hat eine Einzelzeile, die bei 3892 Zeichen endet und nicht mehr als JSON lesbar ist, und 14 Teile, die zusammen **821 Sekunden ohne Lücke** ergeben (vier Läufe, 820 bis 821 Werte). Geprüft in `tests/perf_benchmark.lua` (32 Prüfungen, Fall 3: 130 Sekunden in Teilen zu 60, 60 und 10; kurzes Fenster ohne Teile) und `tests/test_vfx_perf_compare.py` (23 Tests). Der Befehl `vfx_baseline.py perf` schreibt die Sekunden-Reihe auch jetzt nicht in seine JSON (anderer, älterer Pfad; `ab`, `arms` und `measure` tun es). Die Reihen der vier Rennen liegen als `baseline/perf-s535/long-{after,before,before2,after2}-per-second.json`.

**O-147: warum die Welle später beginnt (Legendary Set, Seed 731, Iron Chorus).**

- Die frühen Boxenanfragen des Vorher-Stands (vier Anfragen bis Rennsekunde 170, zwei fertige Wechsel in Runde 1 mit Schaden 0,41 und 0,30) sind **keine Verschleißstopps, sondern Schadensstopps nach einem Zusammenstoß in Runde 1**; `pit_threshold` ist 0,30. Die Verschleißwelle (Runde 3 und 4) ist in beiden Ständen vorhanden und beginnt um Rennsekunde 300: Vorher stehen dort 8 Anfragen insgesamt (4 davon schon vor 170 s), Nachher 11 (0 vor 270 s). Über das ganze Rennen gibt es in allen vier langen Läufen 18 Anfragen.
- Mit Ereignissen (`racing.devtools=1`, RR_EV `tyre_damage`, `baseline/perf-s535/pitwave-o147/tyre_damage_*.txt`): **Vorher** Zusammenstoß zweier Karts bei 130,9 s mit je **0,300** Schaden (Fahrer 9 und 11, Fahrer 11 hatte schon 0,114 vom Start, Summe 0,414); **Nachher** ein Zusammenstoß bei 135,1 s mit je **0,298** (Fahrer 3 und 9) und kein Startschaden. 0,298 liegt knapp unter der Schwelle 0,30, 0,300 knapp darüber.
- **Ausgeschlossen durch Gegenproben** (Nachher-Baum mit je einem Stück des Vorher-Stands, Seed 731, ein Lauf; in allen drei Fällen kam die frühe Welle **nicht** zurück, 0 Anfragen bis 190 s): `game/core/pit/damage.lua` (S5-12), `game/core/kart/controller.lua` und `tuning.lua` (S5-05, Bremsgefühl), `game/core/ai/special.lua` und `game/core/track/routes.lua` (S5-24 bis S5-26, Abkürzungen). Die beiden Rennen laufen schon in Runde 0 nicht mehr gleich (anderer Startzusammenstoß im Vorher-Stand): der Seed legt das Feld fest, nicht den Verlauf zwischen Bäumen mit geändertem Fahrverhalten.
- **Folgerung:** Der Unterschied ist **kein Strategie- und kein Datenwechsel**, sondern ein Rennverlauf (ein Zusammenstoß mit 0,300 gegen 0,298 an der Schwelle). Das Verhalten der Strategie ist in beiden Ständen gleich (Verschleißwelle in Runde 3 und 4). Eine Bestätigung durch den Inhaber der Strategiepakete ist nicht mehr nötig; eine Folge für die Leistung gibt es nicht (oben). Das ist eine Aussage für diesen Seed; andere Seeds wurden nicht geprüft.

### 9.10 Wiederholung

```sh
./tools/defold build                                                                                   # Nachher-Baum
mkdir -p build/s535/before && git archive cccd5911 | tar -x -C build/s535/before && (cd build/s535/before && python3 tools/defold build)
python3 "$PWD/tools/validation/perf_baseline.py" build/evidence/perf-s535 --rain                      # 9.3 (zusätzlich --reps 0 --rain für weitere Regenläufe)
systemd-inhibit --what=idle:sleep python3 tools/vfx_baseline.py ab --out build/s535/ab --before-root build/s535/before --only BL-P01,BL-P06,BL-P10 --reps 3 --radeon-only --max-other-cpu 50 --quiet-threshold 50
python3 tools/vfx_baseline.py compare --out build/s535/ab --csv ab-summary.csv --json ab-summary.json --runs-csv ab-runs.csv   # schreibt die CSV in das aktuelle Verzeichnis
python3 tools/vfx_baseline.py pool --scenario VFX-01 --series build/s535/ab,build/s535/ab2 --a before --b after
systemd-inhibit --what=idle:sleep python3 tools/vfx_perf_isolate.py run --out build/s535/iso --before-root build/s535/before --track iron_chorus --arms before,after --reps 4 --at 41,85,160,240
systemd-inhibit --what=idle:sleep python3 benchmarks/defold-1.14.1/run-benchmark.py --project-root "$PWD" --engine "$PWD/build/engines/debug/combined/x86_64-linux/dmengine" --label long --out build/evidence/perf-s535-long --track iron_chorus --resolution 1280x800 --warmup 30 --measure 840 --display :95 --tool-root "$PWD" --config racing.difficulty=legendary_set --config racing.weather=off --config racing.race_seed=731
systemd-inhibit --what=idle:sleep python3 tools/validation/pit_wave_profile.py build/s535/pitwave --before-root build/s535/before --reps 2
```

Nachtrag 9.11:

```sh
systemd-inhibit --what=idle:sleep python3 tools/vfx_baseline.py arms --out build/s535/ab3 --scenario VFX-01 --before-root build/s535/before --arms before,after,telemetry_on --reps 10 --radeon-only --max-other-cpu 20 --quiet-threshold 30
python3 tools/vfx_baseline.py pool --scenario VFX-01 --series build/s535/ab,build/s535/ab2,build/s535/ab3 --a before --b after        # und --a after --b telemetry_on mit --series build/s535/ab3
python3 tools/validation/pit_wave_profile.py build/s535/pitwave-ev --before-root build/s535/before --reps 1 --at 170 --config racing.devtools=1   # RR_EV-Zeilen mit den Reifenschäden
# vier lange Rennen: run-benchmark.py wie oben, --project-root einmal build/s535/before (mit dem Benchmark-Modul des Nachher-Baums, neu gebaut), einmal der Arbeitsbaum; die Sekunden-Reihe:  vb.per_second_from_log(log_text)
```

Alle Läufe einzeln nacheinander, nie zwei Engines gleichzeitig; vor und nach jedem Lauf Bildschirm (`kscreenlocker_greet`, `dpms`) und Fremdlast (`ps -eo pcpu,comm --sort=-pcpu`) prüfen; ein verschachteltes Xwayland braucht nach dem Start zwei Sekunden, bevor die Engine sich verbinden kann (`nested_display` wartet seit diesem Paket).

### 9.12 Dauerlauf S5-36: Speicher und Zähler über lange Rennen und viele Starts (Rohdaten `baseline/S5-36-soak/`, `baseline/S5-36-long-race-probe.txt`)

Gemessen mit dem Soak-Werkzeug von Sprint 3 (`tools/vfx_soak_run.py`, Bericht `tools/vfx_soak_report.py`; **eine** Engine, der echte Shell-Weg mit Tastendrücken im privaten Xwayland), Engine Defold 1.14.1 (Debug), Radeon 890M (RADV, Mesa 26.2.8, NVIDIA-Treiber ausgesperrt), Fedora 45, Kernel 7.3.6, Bildschirm entsperrt, `systemd-inhibit`, 1280×720, `sound.device=null`, zwölf Karts, Autoplay, `racing.race_seed=731`. **Keine Bildzeit gemessen** (die Läufe sind kein Leistungstest; Zahlen dazu stehen in §9.6, §9.11). Gebaut war `build/default` vom 2026-12-06 06:59, also **vor** dem Nachtrag-Commit `ae6799cf` (08:14), der nur `game/main/render_benchmark.lua` (Entwicklungswerkzeug, in diesen Läufen nicht geladen) ergänzt hat; nach den Läufen wurde mit `./tools/defold build` neu gebaut (PASS). Im Lauf dieses Pakets wurde keine Spieldatei geändert (`git diff ae6799cf -- game game.project assets` leer). Alle zehn Läufe: Engine lebt am Ende, 0 Fehler des Treibers, **0 ERROR/WARNING-Zeilen** der Arten Shader, Factory, Particle, Script, Graphics.

**Das lange Rennen in der Engine** (`--plan s536_long`, 1 469 s Wand): Iron Chorus, Legendary Set, 11 Runden, Wetter an (`heavy_rain`), zwölf Karts, **15 Boxenstopps** im Rennen, Flagge bei Rennsekunde 957, Ergebnis, RETRY aus dem Ergebnis, Pause, Fortsetzen, Verlassen, danach Frostfire Run (Warm-Up, drei Runden, bis zur Flagge und zurück zur Streckenwahl). PSS des Engine-Prozesses (MiB), Rennsekunden 7, 57, 167, 282, 392, 502, 612, 722, 837, 947: **363, 380, 389, 390, 391, 391, 391, 392, 394, 397**; die ersten 280 s laden den Rest der Effekte (+27 MiB), danach **+7 MiB in 665 s**. GPU-Speicher (VRAM + GTT) 419 bis 423 MiB, flach. Zähler: Spielobjekte 2 025 (2 026 an einem Messpunkt), Modelle 270, Hörer am Ereignisbus 108 in jedem Messpunkt, Effekte 0 bis 20 (nie über 64). Die Lua-Halde schwankt 27 bis 53 MB (Müllsammlung). Der Ablauf danach (RETRY, Pause, Fortsetzen, Streckenwechsel) hat dieselben Zähler wie der erste Start. Regeln R1 bis R4, R8, R8b, R9: **PASS**.

**Neustart bei belegter Gasse** (`--plan s536_pit_restart`, drei Besuche, vier RETRY, 1 451 s): bei jedem RETRY stand ein Kart in der Gasse im Zustand `PIT_APPROACH`; nach dem Neustart ist die Gasse leer (`lane_in_use_after` 0), die Szene gleich (2 025 / 2 092 Spielobjekte), 108 Hörer. Regeln R1 bis R5, R9 **PASS**, **R7 FAIL in einem von vier Neustarts** (O-151: Messmoment Rennsekunde 4,4 statt 7,1, Effektzahl beim Anlauf des Feldes 23 gegen 14; dieselbe Zahl fällt danach auf 9 bis 12).

**Wiederholung über alle Strecken** (`--plan repeat`, 15 Besuche, fünf Strecken dreimal, jeder Besuch mit Pause, Fortsetzen, RETRY, Verlassen; 1 651 s): R1 bis R3, R5, R8, R8b, R9 **PASS**; **R4 FAIL** (Menü hat 13 oder 14 Spielobjekte, schwankt ohne Trend: Besuche 1, 3, 6, 10 bis 13 haben 13, die übrigen 14; derselbe Befund steht in den Vorher-Läufen unten, er ist **vorhanden vor Sprint 5**), **R6 WARN** an einer Stelle (Razorline Riot, Besuch 2 → 3, PSS am Rennstart +7,4 %, im Menü −3,5 %), alle anderen R6 der Besuche 2 → 3: PASS (−3,5 bis +4,8 %), GPU-Speicher −3,3 bis +0,6 %; **R7 FAIL** in einem von 15 Neustarts (O-151).

**Dieselbe Strecke zehnmal** (`--plan same`, Cathedral Circuit, je 499 s): zur Entscheidung, ob das Wachstum des Prozessspeichers neu ist, vier Läufe des Stands `ae6799cf` (HEAD) und drei Läufe des Standes `cccd5911` (`build/s535/before`, derselbe Engine-Binär, `--project`), abwechselnd gefahren (vorher, nachher, vorher, nachher, vorher; die beiden ersten HEAD-Läufe liefen davor). Trend der kleinsten Quadrate von PSS am Rennstart ab dem zweiten Besuch (R10):

| Lauf | Stand | Trend MiB je Besuch | Anteil am Mittel | R10 PSS | Lua-Halde (R10) | R4 |
|---|---|---|---|---|---|---|
| `same` | HEAD | +1,17 | +3,1 % | PASS | **FAIL** (+29,9 %, ein Ausreißer von 24 MiB im zehnten Besuch, Werte 15, 15, 15, 18, 14, 15, 15, 16, 17, 24) | PASS |
| `same2` | HEAD | +3,16 | +8,0 % | **WARN** | PASS (−2,6 %) | PASS |
| `same-head3` | HEAD | +0,97 | +2,5 % | PASS | PASS (+7,8 %) | FAIL (13/14) |
| `same-head4` | HEAD | +2,67 | +6,9 % | **WARN** | PASS (−2,7 %) | FAIL (13/14) |
| `same-before1` | `cccd5911` | +0,81 | +2,1 % | PASS | PASS (+4,1 %) | FAIL (13/14) |
| `same-before2` | `cccd5911` | +0,79 | +2,0 % | PASS | PASS (+2,8 %) | FAIL (13/14) |
| `same-before3` | `cccd5911` | +1,31 | +3,4 % | PASS | PASS (−18,5 %) | PASS |

Der Sprint-3-Wert (AP-23, `vfx-sprint-3/10-regression-tests.md` RT-13): Basis +0,3 / +2,5 / +3,4 %, HEAD damals +2,7 / +1,8 / +1,8 % (Lua-Halde WARN +18 % in einem von drei Läufen). **Lesart:** Der Prozessspeicher wächst bei jedem Neustart derselben Strecke um **etwa 1 MiB (Vorher: 0,8 bis 1,3) bis 3 MiB (Nachher: 1,0 bis 3,2)**, also nach zehn Besuchen **+6 bis +25 MiB** auf rund 300 MiB; GPU-Speicher und Lua-Halde wachsen nicht, Objekte, Modelle, Hörer und Szene sind in jedem Besuch gleich. Im Mittel liegt Nachher (vier Läufe: +2,0 MiB je Besuch) über Vorher (drei Läufe: +1,0), **zwei von vier** Nachher-Läufen liegen im WARN-Band (6,9 und 8,0 %), kein Vorher-Lauf; bei vier und drei Läufen ist der Unterschied **nicht belegbar** (Streuung innerhalb der Nachher-Läufe 0,97 bis 3,16) und er ist für ein Spiel mit einem Besuch je Rennen ohne Folgen. **Kein Leck belegt, ein kleines Mehr an Wachstum seit `cccd5911` nicht auszuschließen** (O-152). R4 FAIL steht in vier der sieben Läufe, in beiden Ständen, und ist vorhanden vor Sprint 5.

**Analytische Langrennen** (`tools/validation/long_race_probe.lua`, Legendary Set, 11 Runden, zwölf KI-Fahrer, Wetter wechselt, `baseline/S5-36-long-race-probe.txt`): acht verschiedene Rennen auf fünf Strecken, **96 von 96 Fahrern im Ziel**, **137 Boxenstopps** in 8 Rennen, 2 aufgegebene Warteschlangen, 0 offene Einfahrten, 0 Verstöße gegen eine Regel der Probe. Größen: Rennzeit des Letzten 831 bis 1 213 s; **längstes Stehen im Umkreis von 2 m** (ohne Service) höchstens **5,3 s** (Grenze der Probe 20 s); **längste Zeit ohne Gate** (je Rennen der größte Wert) 19,3 bis 27,7 s (Grenze 120 s); Aufenthalt in der Gasse höchstens 38,3 s (Normalfall 21 bis 27 s); gleichzeitig in der Gasse höchstens 11 von 12 Karts. Rücksetzungen: 0 in sechs Rennen, 1 und 4 in den beiden Frostfire-Rennen (O-149). Vier Rennen wurden wiederholt (beide Male gleicher `digest`), fünf zweite Rennen nach einem Abbruch in `PIT_REQUESTED`, `PIT_ENTRY`, `PIT_SERVICING`, `PIT_RELEASE`, `PIT_MERGE` haben alle den `digest` des sauberen Starts (`6c65dd87`).

| Rennen (Legendary Set) | Wetter (Seed) | Rennzeit | Stopps | aufgegeben | Gasse max. | Stehen max. | ohne Gate max. | Rücksetzungen |
|---|---|---|---|---|---|---|---|---|
| Iron Chorus 731 | stable_clear (11) | 830,7 s | 14 | 0 | 5 | 3,9 s | 22,5 s | 0 |
| Razorline Riot 732 | rain_front (99) | 889,5 s | 15 | 2 | 9 | 4,7 s | 19,3 s | 0 |
| Cathedral Circuit 733 | wet_day (5) | 1 140,1 s | 19 | 0 | 7 | 3,6 s | 24,5 s | 0 |
| Thunderforge 734 | storm (8) | 1 109,9 s | 21 | 0 | 11 | 3,6 s | 26,5 s | 0 |
| Frostfire Run 735 | snow_front (42) | 1 176,9 s | 22 | 0 | 6 | 4,4 s | 24,3 s | 1 |
| Iron Chorus 736 | clearing_rain (3) | 862,5 s | 12 | 0 | 8 | 4,2 s | 27,7 s | 0 |
| Iron Chorus 737, Schadensprobe | unstable (21) | 845,2 s | 15 | 0 | 10 | 5,3 s | 26,0 s | 0 |
| Frostfire Run 738, Schadensprobe | heavy_snow (7) | 1 212,9 s | 19 | 0 | 9 | 4,8 s | 26,1 s | 4 |

Nicht gemessen und nicht getestet: Bildzeit, Bildrate und Spitzen der langen Rennen mit dieser Messung (siehe §9.6 und §9.11), ein Mensch im Rennen, Co-op, 64 GB, Akku, 1920×1080, Release-Engine (O-148, O-153).
