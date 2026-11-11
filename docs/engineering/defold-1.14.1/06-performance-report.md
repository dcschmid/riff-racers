# Performance-Vergleich 1.14.0 ↔ 1.14.1 (Phase B/G) — Level 1 (reine Engine)

Stand: 2026-11-11. Ersetzt die Zahlen des ersten Durchlaufs (siehe `benchmarks/defold-1.14.1/results/first-pass-superseded/README.md`: 12 s
Startphase statt Rennlast, falsche Auflösung, kein RAM). Rohdaten, Zeitreihen und Aggregation: `benchmarks/defold-1.14.1/results/level1-1280x800/`
(`comparison.csv`, `summary.md`, `*_rN.json`, `*_rN.samples.csv`). Regeln: nichts geschätzt; `NOT MEASURED`/`BLOCKED`/`NOT COMPARABLE` stehen, wo sie gelten.
Ebene 1 und Ebene 2 werden nicht vermischt; **Ebene 2 (optionale Optimierungen) wurde nicht durchgeführt**, weil keine integriert wurde.

## Messbedingungen (für beide Seiten identisch)

| Punkt | Wert |
|---|---|
| Stände | zwei saubere Worktrees desselben Commits `70ed8cf`; Baseline = Rückbau der 5 Migrationsdateien (Pin 1.14.0) — `01-baseline.md` |
| Engine-Variante | **Debug** (die Messkonfiguration `racing.benchmark*` wird nur in Debug-Engines gelesen). Debug- und Release-Zahlen sind verschieden; hier gilt nur der relative Vergleich. Kein Release-/Profiler-Build gemessen |
| Anzeige | privater nested Xwayland, **exakt 1280×800 Render-Pixel** (jeder Lauf prüft `width×height` aus der Engine), kein Desktop-Scaling (KDE-Skala 1,5 verfälschte die erste Runde) |
| Grafik | Vulkan, **Radeon 890M (RADV STRIX1)**, Qualität HIGH, dynamische Auflösung AUS, VSync/Frame-Limit AUS, Render-Scale 1 |
| Szenario | `racing.benchmark_racing=1`: 12 Fahrer im Rennen (Autoplay, Seed 731), 30 s Warm-up + **60 s Messfenster** (≈ 5250–5360 Frames je Lauf), `sample_scope: racing`, `racing_valid: true` |
| Wiederholungen | **3 je Seite und Strecke** (30 gültige Läufe), abwechselnde Reihenfolge, Median der Wiederholungen |
| Ruhe | Ruhe-Schleuse vor jedem Lauf; ein Lauf zählt nur bei `other_cpu_pct` ≤ 8 % und ohne fremde Engine im Messfenster. Alle Läufe der Tabelle erfüllen das (Median Fremdlast 2,7–3,0 %). Verworfene Versuche liegen als `*.contaminated-attempt*.json` |
| Host | Fedora 44 KDE/Wayland, Kernel 7.2.15, Mesa 26.2.5; CPU `powersave`, EPP `power`, **`scaling_max_freq` 2,0 GHz** (Benutzereinstellung, nicht verändert; gemessener Mittelwert 1,35–1,70 GHz); Temperatur CPU 64–66 °C, GPU max 65–67 °C, kein Hinweis auf Drosselung; RTX 5070 im Leerlauf |

## Ergebnis je Strecke (Median über 3 Läufe; Δ = 1.14.1 gegenüber 1.14.0)

| Szenario | FPS 1.14.0 → 1.14.1 | Median-Frametime ms | P99 ms | RSS-Mittel MiB | Urteil |
|---|---|---|---|---|---|
| BENCH-01 Iron Chorus | 86,58 → 93,32 (**+7,8 %**) | 11,72 → 10,85 (−7,4 %) | 22,66 → 21,25 (**−6,2 %**) | 430,3 → 442,2 (+2,8 %) | FPS, P95, P99 reproduzierbar besser; Median-Frametime im Rauschen |
| BENCH-02 Razorline Riot | 87,74 → 91,38 (+4,2 %) | 11,75 → 11,13 (−5,3 %) | 21,82 → 21,52 (−1,4 %) | 545,1 → 516,8 (**−5,2 %**) | Frametimes im Rauschen; RSS reproduzierbar niedriger |
| BENCH-03 Into the Cathedral | 98,76 → 98,37 (−0,4 %) | 9,62 → 9,84 (+2,2 %) | 21,20 → 20,21 (−4,7 %) | 327,0 → 333,1 (+1,9 %) | im Rauschen (RSS +1,9 % reproduzierbar, unter jeder Warnschwelle) |
| BENCH-04 Thunderforge | 105,73 → 109,62 (+3,7 %) | 9,24 → 8,76 (−5,2 %) | 18,56 → 18,03 (−2,9 %) | 359,0 → 347,0 (**−3,4 %**) | Frametimes im Rauschen; RSS reproduzierbar niedriger |
| BENCH-05 Frostfire Run (alle 12 Fahrer inkl. Imani) | 76,54 → 79,59 (+4,0 %) | 12,66 → 12,30 (−2,9 %) | 25,74 → 23,65 (−8,1 %) | 341,0 → 345,0 (+1,2 %) | im Rauschen, kein Komponenten-/Limitfehler |

* **Kein Warnschwellenwert wird verletzt:** Median-Frametime nirgends > +5 % schlechter (schlechtester Wert +2,2 %), P99 nirgends > +10 % (schlechtester Wert −1,4 % bis −8,1 %, d. h. besser),
  kein RAM-Anstieg > 10 % (größter +2,8 %, größte Senkung −5,2 %).
* **Maximale Frametime** (Einzelspitze je 60 s): +0,2 % … +15,8 %, in allen fünf Szenarien im Rauschen (Spitzen sind Einzelereignisse; P99 unbetroffen).
* **„REPRODUCIBLE WORSE/BETTER" in `comparison.csv` bedeutet nur: die Min-Max-Bereiche beider Seiten überlappen nicht.** Bei nahezu konstanten Zählern (Treiber-VRAM ≈ 180 MiB:
  +0,04 %) ist das statistisch, nicht material. Material sind Abweichungen oberhalb der Warnschwellen — es gibt keine.
* **Zu beobachten (kein Befund):** Thread-GPU-Anteil (`drm-engine-gfx`) bei Cathedral 27,8 → 31,7 % (+3,8 Prozentpunkte) bei gleicher FPS; bei Iron Chorus 37,5 → 39,8 %. Absolut klein, die Läufe sind CPU-gebunden.
* Der FPS-Gewinn bei Iron Chorus ist reproduzierbar, die übrigen +3,7…+4,2 % liegen innerhalb der Run-Streuung (Läufe derselben Seite streuen um bis ±8 %). Keine Aussage „X % schneller" außer dort, wo der Aggregator sie trägt.

## CPU-/GPU-Limitierung und Frametime-Entwicklung

* Engine-Prozess: **103 % einer CPU** (beide Seiten, alle Strecken), davon der Hauptthread `Main` 95–97 %, `sound` 4,7 %, `Remotery` 1,1 %. Das Spiel ist bei 1280×800 und 2,0-GHz-Deckel **Hauptthread-/CPU-gebunden**
  (Debug-Engine); die GPU (`drm-engine-gfx` des Prozesses) liegt je Strecke bei 26–46 %, systemweit 43–47 % (inkl. Compositor).
* Die Engine-Version ändert diese Verteilung nicht (Hauptthread 95,8 % gegen 96,5 %, `proc_cpu_pct` 102,86 gegen 102,97). Der Gewinn bei Iron Chorus stammt aus kürzeren Frames des Hauptthreads (P95/P99), konsistent mit den
  Hersteller-Angaben zu schnelleren Transform-/Modell-Updates — als Ursache aber **nicht bewiesen** (kein Profiler-Vergleich).
* Kein Frametime-Anstieg über die 60 s: RSS-Steigung im Fenster ist Lade-/Aufwärm-Rest und liegt im Rauschen (`07-memory-analysis.md`).

## Ladezeit (`results/load-time/`, 3 Läufe je Seite, Iron Chorus)

| Messgröße | 1.14.0 | 1.14.1 |
|---|---:|---:|
| Prozessstart → Spiel-Skripte laufen (`RIFF_BUILD`) | 0,38 s (0,35–0,39) | 0,38 s (0,32–0,39) |
| Prozessstart → Rennbeginn (Race-Welt gebaut, inkl. Countdown) | **7,89 s** (7,89–7,91) | **7,83 s** (7,72–7,84) |

Gleichwertig. Gemessen als Zeitstempel auf dem Live-Log. **Ressourcen-Profil (D7)** auf dem echten Spiel (`--config=resource.profile=1` nur als Start-Override, Frostfire): pro Ressource `took … (pre/read/create/post/queue/wait)`.
Es wurden nur die ersten 400 Zeilen (Boot der App-Welt, 398 auswertbar) gesichert; die längsten Einträge (≈ 120–147 ms) sind `app.collectionc`, `shell.guic`, `controller.scriptc`, `concept.texturec`
und Lua-Module — es sind **verschachtelte Wartezeiten** (die Collection wartet auf ihre Kinder), nicht addierbar. Die Lade-Phasen der Rennwelt selbst sind in dieser Aufnahme **nicht ausgewertet** (NOT MEASURED).

## Nicht gemessen / blockiert

| Punkt | Status |
|---|---|
| Release-/Profiler-Engine-Vergleich | **NOT MEASURED** (Debug-Engine; Release-Engines lesen `racing.*` nicht) |
| Ebene 2 (optionale Optimierungen) | nicht durchgeführt – keine Optimierung integriert |
| BENCH-06 (12 sichtbar, statisch), BENCH-07 (Boxenstopp-Animation), BENCH-08 (Countdown separat), BENCH-09 (Menü/HUD), BENCH-10 (Riff Rewind), BENCH-11 (langes Rennen) | **NOT MEASURED** als Leistungsszenarien (funktionale Probes: `05-regression-tests.md`) |
| Höhere Auflösung (optional) | NOT MEASURED |
| Per-Prozess-„dedizierter VRAM" | existiert auf dieser APU nicht; gemeldet werden Treiberkategorien (`07`) |
| Draw Calls / Komponenten-Laufzeitbelegung | NOT MEASURED (nur statisch, `08`) |
| Vergleich mit niedrigerer Frequenzdeckelung / Energieprofil | nicht untersucht (Systemeinstellung des Nutzers, nicht verändert) |

## Fazit

Auf der Zielhardware (Radeon 890M) ist 1.14.1 mit identischem Inhalt **mindestens gleichwertig**: keine Warnschwelle verletzt, Frametimes im Rauschen bzw. bei Iron Chorus reproduzierbar besser, RAM
±5 % mit gemischtem Vorzeichen, Ladezeit gleich. „Größte messbare Verbesserung": Iron Chorus (+7,8 % FPS, −6,2 % P99). „Größte verbleibende Schwachstelle": die Hauptthread-CPU-Bindung (96 % eines Kerns bei 2,0-GHz-Deckel), die
von der Engine-Version nicht berührt wird und im Bone-Game-Object-Aufbau (553 Objekte, `08`) einen belegten Hebel hätte.
