# ALPHA-05 — Leistungsbericht (Performance & Hardwarekompatibilität)

Stand: 2026-11-30, Baseline `3a9f4ec4` (Spielcode seit `a1e93c59` unverändert; **kein Code in ALPHA-05 geändert**). Alle Zahlen stammen aus den Rohdaten unter [artifacts/alpha05/](artifacts/alpha05/); Werkzeuge und Aufrufe stehen in §9.

**Kurzfassung:** Auf dem einzigen verfügbaren Gerät (Linux, Radeon 890M, CPU auf 2,0 GHz begrenzt) erreicht das Spiel in 1080p/HIGH im Mittel 81–93 fps, in 720p/LOW 108–133 fps; ein Bild über 33 ms ist selten (≤ 0,14 % der Bilder je Strecke), das größte Bild aller gültigen Läufe misst 58,8 ms. Der strenge Kandidat „1080p mit 60 fps als 1 %-Low“ wird **nicht** erreicht (1 %-Low 40–47 fps); die Kandidaten „im Mittel ≥ 60 fps“ und „1 %-Low ≥ 30 fps“ werden erreicht. Eine 32-Minuten-Dauerprobe (50 Zyklen, 100 Rennstarts über alle fünf Strecken) lief ohne Absturz und ohne Skriptfehler; der Speicher steigt nach der Einlaufphase um etwa 0,1 MiB je Zyklus. **Windows, Release-Engine im Rennen, andere GPUs und ein schwächerer Prozessor sind nicht gemessen (NOT RUN).** Die Schwellenwerte in §5 sind ein Vorschlag, keine Vereinbarung.

## 1. Messumgebung (Profil „Referenzgerät Linux“)

| | |
|---|---|
| Gerät | Framework Laptop 16 (laut Tastaturmodul im Engine-Log), AMD Ryzen AI 9 HX 370 (24 Threads), 46 GiB RAM |
| Betriebssystem | Fedora 44, Linux 7.3.4-200.fc44.x86_64 |
| Grafik | **AMD Radeon 890M (RADV STRIX1), integrierte GPU**, Mesa 26.2.7, Vulkan 1.4.354; Nachweis je Lauf über `amdgpu`-fdinfo und Engine-Log (`gpu_proof`). Die zweite GPU des Geräts (NVIDIA RTX 5070 Laptop, Treiber 620.70.06) wurde **nicht** benutzt: eine dGPU ist kein Nachweis für iGPU-Tauglichkeit |
| **CPU-Begrenzung** | Regler `powersave`, `scaling_max_freq` = 2,0 GHz (sysfs; `cpuinfo_max_freq` meldet ebenfalls 2,0 GHz) — Einstellung des Inhabers, von mir nicht geändert. Der Haupt-Thread (Lua, Physik, Rendervorbereitung) ist in allen Läufen mit 0,97 Kernen ausgelastet und damit der Engpass; die Zahlen sind in diesem Sinn eher **vorsichtig** für CPU-gebundene Fälle, sagen aber nichts über einen CPU-schwachen Rechner |
| Engine | Defold 1.14.1, **Debug-Engine** (`build/engines/debug/combined/x86_64-linux/dmengine`), Vulkan; Spielstand `build/default/game.projectc` der Baseline. **Keine Release-Engine** (siehe §8) |
| Anzeige | `gamescope --backend headless` mit der jeweiligen Auflösung (Radeon-Vulkan, `VK_DRIVER_FILES` nur Radeon); kein Desktop-Fenster, also ohne Compositor-Einfluss des Schreibtischs |
| Messmodus | vsync aus, Bildrate unbegrenzt (`racing.frame_limit=0`), dynamische Auflösung aus, Autoplay, Messmarken `racing.benchmark=1` |
| Szenario | Schnelles Rennen, 12 Fahrer (11 KI + Spieler-Platz im Autoplay), Schwierigkeit Headliner, Saat 731, je Strecke ein Lauf = 30 s Einlaufen **getrennt** (nicht gewertet) + 60 s Messfenster mitten im Rennen (S4-Protokoll AB-01…AB-05) |
| Ton | Engine-Gerät aufgenommen (`wave`); Ton ist Teil der Last |

### Profile

| Profil | Auflösung | Qualität | Zweck | Läufe |
|---|---|---|---|---|
| **P-A** 1080p/HIGH | 1920×1080 | HIGH (feste Stufe) | Kandidat „Referenzgerät, 1080p/60“ | 3 je Strecke |
| **P-B** 720p/LOW | 1280×720 | LOW (feste Stufe, Renderskala 0,8) | Kandidat „iGPU-Low, 720p/30“ | 3 je Strecke |
| **P-C** 1080p/AUTO | 1920×1080 | AUTO (die Automatik stellte einmal um, Ende HIGH) | Standard des Spiels | 1 je Strecke (Cathedral: 2) |

Die tatsächlichen Zielgeräte und Grenzwerte sind **nicht vereinbart** (E-6). „Referenzgerät“ und „iGPU-Low“ sind hier Arbeitsnamen für das eine verfügbare Gerät mit zwei Einstellungen; **das Gerät ist kein schwaches iGPU**: die 890M gehört zu den schnellsten integrierten GPUs. Aussagen über schwächere iGPUs (Intel UHD/Iris, ältere Vega) sind aus diesen Daten nicht ableitbar.

## 2. Methode

- **Messfenster:** 60 s Rennzeit nach 30 s Einlaufen, alle Bilder des Fensters einzeln mit Zeitstempel (`render_benchmark`, Bild-zu-Bild-Zeit der Engine).
- **fps** = Bilder ÷ Fensterlänge; **Frametime** Median/P95/P99/P99,9/Maximum aus den Einzelbildern.
- **1 %-Low** = 1000 ÷ P99-Frametime (ms) in fps. Dies ist die „Perzentil-Variante“ (obere 1 % der Frametimes), **nicht** der Mittelwert der schlechtesten 1 % der Bilder; der Mittelwert wäre niedriger. Die Methode ist hier festgelegt, damit andere Läufe vergleichbar bleiben.
- **RAM** = `rss_mib_max` des Engine-Prozesses im Fenster, **VRAM** = `gpu_vram_mib` laut amdgpu-fdinfo (Radeon-Speicher des Prozesses; der gemeinsame GTT-Anteil steht in den Rohdaten), **GPU %** = Auslastung der Grafikwarteschlange (amdgpu-fdinfo), **Haupt-Thread** = CPU-Kerne des Threads „Main“, **Laden** = Sekunden vom Start der Engine bis zur Rennphase `racing` (Debug-Engine, Dateicache warm).
- **Gültigkeit je Lauf** (Prüfliste in den Rohdaten, `checks`): ruhige Maschine zu Beginn (`quiet_start`), fremde CPU-Last im Fenster ≤ 12 % (`other_cpu_low`), Bildschirm nicht gesperrt, richtige Renderauflösung, 0 Skriptfehler, Ton nicht still, GPU-Nachweis Radeon. **Gewertet** wird ein Lauf, wenn alle Prüfungen bestehen; bei 6 Läufen fehlte nur `gpu_proof` (die GPU-Zähler lieferten nichts; Bildzeiten sind davon unberührt): sie zählen für Bildzeiten, **nicht** für die GPU-Spalte. Ein Lauf (1080p/HIGH, Frostfire, 64 % fremde Last) ist ungültig und ausgeschlossen, ersetzt durch eine Wiederholung.
- Medianwerte über die gewerteten Läufe; „fps min–max“ zeigt die Streuung zwischen den Läufen.

## 3. Ergebnisse

### P-A: 1080p / HIGH — 3 Läufe je Strecke

| Strecke | n | fps (Median) | fps min–max | Frametime P95 | P99 | P99,9 | 1 %-Low | größtes Bild | Bilder >33 ms | GPU % | VRAM MiB | RAM max MiB | Haupt-Thread (Kerne) | Laden bis Rennen s |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Iron Chorus | 3 | 81.7 | 71–82 | 19.4 | 25.2 | 34.3 | 39.6 | 42.3 | 20 / 14086 (0.14 %) | 37.8 | 234.6 | 407.4 | 0.97 | 5.5 |
| Razorline Riot | 3 | 82.7 | 81–85 | 18.5 | 22.7 | 30.4 | 44.1 | 35.6 | 4 / 14966 (0.03 %) | 46.4 | 234.7 | 480.5 | 0.97 | 6.5 |
| Cathedral Circuit | 3 | 93.0 | 91–93 | 17.4 | 21.1 | 29.4 | 47.5 | 36.8 | 2 / 16661 (0.01 %) | 30.7 | 234.7 | 296.7 | 0.97 | 4.6 |
| Thunderforge | 3 | 89.0 | 85–89 | 18.1 | 22.2 | 30.7 | 45.1 | 37.8 | 5 / 15802 (0.03 %) | 31.5 | 234.7 | 314.2 | 0.97 | 4.8 |
| Frostfire Run | 3 | 81.1 | 76–85 | 19.3 | 24.4 | 30.3 | 40.9 | 58.8 | 13 / 14527 (0.09 %) | 31.1 | 234.7 | 305.3 | 0.97 | 4.8 |

### P-B: 720p / LOW — 3 Läufe je Strecke

| Strecke | n | fps (Median) | fps min–max | Frametime P95 | P99 | P99,9 | 1 %-Low | größtes Bild | Bilder >33 ms | GPU % | VRAM MiB | RAM max MiB | Haupt-Thread (Kerne) | Laden bis Rennen s |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Iron Chorus | 3 | 117.6 | 116–126 | 15.3 | 18.8 | 24.6 | 53.1 | 34.8 | 1 / 21589 (0.00 %) | 25.9 | 125.4 | 407.0 | 0.98 | 5.5 |
| Razorline Riot | 3 | 119.4 | 119–123 | 15.2 | 18.7 | 24.0 | 53.4 | 38.5 | 3 / 21687 (0.01 %) | 36.5 | 125.4 | 481.0 | 0.97 | 6.5 |
| Cathedral Circuit | 3 | 132.8 | 131–133 | 13.6 | 17.3 | 22.4 | 57.8 | 37.4 | 1 / 23817 (0.00 %) | 18.4 | 125.4 | 297.1 | 0.97 | 4.7 |
| Thunderforge | 3 | 128.0 | 120–134 | 13.7 | 17.0 | 21.9 | 58.8 | 35.6 | 1 / 22920 (0.00 %) | 20.6 | 125.4 | 313.9 | 0.97 | 4.8 |
| Frostfire Run | 3 | 107.8 | 100–120 | 16.5 | 20.1 | 28.1 | 49.8 | 34.7 | 2 / 19695 (0.01 %) | 18.6 | 125.4 | 305.1 | 0.97 | 4.8 |

### P-C: 1080p / AUTO — je 1 Lauf (Cathedral 2)

| Strecke | n | fps (Median) | fps min–max | Frametime P95 | P99 | P99,9 | 1 %-Low | größtes Bild | Bilder >33 ms | GPU % | VRAM MiB | RAM max MiB | Haupt-Thread (Kerne) | Laden bis Rennen s |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Iron Chorus | 1 | 95.6 | 96–96 | 18.1 | 22.5 | 32.7 | 44.5 | 44.6 | 4 / 5737 (0.07 %) | 38.7 | 234.7 | 407.0 | 0.97 | 5.5 |
| Razorline Riot | 1 | 97.5 | 97–97 | 17.1 | 20.5 | 29.3 | 48.7 | 35.9 | 1 / 5849 (0.02 %) | 49.3 | 234.7 | 481.1 | 0.96 | 6.5 |
| Cathedral Circuit | 2 | 99.5 | 99–100 | 17.0 | 20.7 | 29.2 | 48.4 | 46.1 | 4 / 11939 (0.03 %) | 31.2 | 234.7 | 297.5 | 0.97 | 4.7 |
| Thunderforge | 1 | 103.2 | 103–103 | 16.2 | 19.4 | 25.1 | 51.5 | 30.9 | 0 / 6192 (0.00 %) | 33.3 | 234.7 | 313.8 | 0.97 | 4.8 |
| Frostfire Run | 1 | 93.5 | 94–94 | 17.2 | 21.0 | 26.6 | 47.6 | 33.7 | 1 / 5612 (0.02 %) | 31.8 | 234.7 | 305.8 | 0.98 | 4.8 |

Auffälligkeiten:

- **Haupt-Thread 0,97 Kerne überall, GPU 18–49 % ausgelastet:** auf diesem Gerät begrenzt der Haupt-Thread, nicht die GPU. Die Auflösung ändert deshalb die Bildrate nur mäßig (HIGH 1080p 81–93 → LOW 720p 108–133 fps), und die GPU hat Reserve.
- **Razorline Riot** braucht am meisten GPU (46 % bei P-A) und am meisten RAM (481 MiB, größte Strecke); **Cathedral Circuit** ist am schnellsten (93 fps) und am kleinsten (297 MiB).
- **VRAM** 234,7 MiB bei 1080p, 125,4 MiB bei 720p/LOW; unabhängig von der Strecke.
- **Ladezeit** bis zum Rennen 4,6–6,6 s (Debug-Engine, warmer Cache); eine Kaltstartmessung mit Release-Build ist **NOT RUN**.
- **P-C (AUTO) misst höher als P-A (HIGH)** (94–103 gegen 81–93 fps), obwohl die Automatik am Ende auf HIGH steht und die Auflösung gleich ist. Mit einem Lauf je Strecke und ohne Untersuchung der Ursache nur als Beobachtung vermerkt (A5-05).
- **Streuung zwischen Läufen:** Iron Chorus 1080p/HIGH 71–82 fps (der erste Lauf war langsamer); Frostfire 76–85 fps. Die Läufe gleicher Einstellung unterscheiden sich damit um bis zu 15 %; deshalb drei Läufe je Strecke und Median.

### Vorherige Läufe unter Fremdlast (verworfen, als Beleg der Empfindlichkeit aufbewahrt)

Die erste Serie lief, während auf demselben Rechner der lokale `llama-server` des Inhabers 500–900 % CPU nutzte. Diese Läufe sind **nicht** gewertet (zu viel fremde Last oder Gate-Wartezeit). Sie zeigen aber, wie stark das Spiel auf geteilte CPU reagiert; die Gegenüberstellung ist **kein** Vorher/Nachher einer Korrektur (es gab keine), sondern „Fremdlast gegen ruhig“:

P-B (720p/LOW), unter Fremdlast, **alle** Läufe einschließlich ungültiger:

| Strecke | n | fps (Median) | fps min–max | Frametime P95 | P99 | P99,9 | 1 %-Low | größtes Bild | Bilder >33 ms | GPU % | VRAM MiB | RAM max MiB | Haupt-Thread (Kerne) | Laden bis Rennen s |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Iron Chorus | 3 | 67.2 | 58–67 | 24.1 | 36.1 | 53.6 | 27.7 | 375.9 | 322 / 11531 (2.79 %) | 19.0 | 125.4 | 406.1 | 0.98 | 5.7 |
| Razorline Riot | 3 | 67.3 | 53–68 | 22.8 | 34.7 | 42.9 | 28.8 | 54.8 | 281 / 11302 (2.49 %) | 29.0 | 125.5 | 479.6 | 0.97 | 7.0 |
| Cathedral Circuit | 3 | 59.7 | 57–68 | 33.9 | 42.0 | 52.4 | 23.8 | 60.5 | 580 / 11054 (5.25 %) | 10.8 | 125.4 | 295.6 | 0.97 | 4.7 |
| Thunderforge | 3 | 125.0 | 92–135 | 14.0 | 17.1 | 21.8 | 58.3 | 51.5 | 79 / 21155 (0.37 %) | 20.2 | 125.4 | 313.0 | 0.97 | 4.9 |
| Frostfire Run | 3 | 122.3 | 121–123 | 14.2 | 17.6 | 21.3 | 56.9 | 30.0 | 0 / 21953 (0.00 %) | 20.2 | 125.4 | 304.6 | 0.97 | 4.8 |

P-A (1080p/HIGH), erster Durchgang (fremde Last 2–22 %, 6 Läufe Thunderforge):

| Strecke | n | fps (Median) | fps min–max | Frametime P95 | P99 | P99,9 | 1 %-Low | größtes Bild | Bilder >33 ms | GPU % | VRAM MiB | RAM max MiB | Haupt-Thread (Kerne) | Laden bis Rennen s |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Iron Chorus | 3 | 80.3 | 76–87 | 19.4 | 25.0 | 33.2 | 40.0 | 51.0 | 30 / 14556 (0.21 %) | 37.2 | 234.6 | 407.7 | 0.97 | 5.6 |
| Razorline Riot | 3 | 78.5 | 77–80 | 19.1 | 23.7 | 32.0 | 42.2 | 36.8 | 8 / 14148 (0.06 %) | 45.3 | 234.7 | 480.5 | 0.97 | 6.6 |
| Cathedral Circuit | 3 | 90.0 | 88–92 | 17.7 | 21.5 | 30.1 | 46.5 | 40.5 | 5 / 16213 (0.03 %) | 31.6 | 234.7 | 297.3 | 0.97 | 4.7 |
| Thunderforge | 6 | 81.5 | 70–88 | 19.0 | 23.6 | 35.0 | 42.5 | 97.5 | 75 / 29000 (0.26 %) | 30.0 | 234.7 | 314.0 | 0.97 | 4.9 |
| Frostfire Run | 3 | 56.4 | 55–83 | 26.1 | 32.7 | 39.4 | 30.6 | 43.8 | 62 / 11712 (0.53 %) | 27.8 | 234.7 | 305.3 | 0.97 | 4.9 |

Lesehilfe: Bei 720p/LOW fielen Iron Chorus, Razorline Riot und Cathedral von 118–133 auf 60–67 fps, 2,5–5,3 % der Bilder waren länger als 33 ms (ruhig: ≤ 0,01 %), ein Bild dauerte 376 ms. Das Spiel teilt sich also mit anderen Programmen den einen vollausgelasteten Haupt-Thread-Kern; ein Spieler mit gleichzeitig laufendem Browser, Aufnahmeprogramm oder Hintergrunddienst auf einem schwächeren Prozessor kann deutlich schlechter dastehen. Das ist ein Risiko (A5-03), kein Fehler, den ich beheben kann.

## 4. Dauerprobe (Stresstest, 32 Minuten)

`tools/audio_pipeline/life_journey.py … tour --cycles 50` (gamescope headless 1280×720, Radeon, Debug-Engine, isolierter Speicherstand, Eingaben als echte Tastendrücke über XTest):

| | |
|---|---|
| Dauer | 1934 s (32,2 min) bis zum sauberen Ende, Exitcode 0, kein Absturz, kein Hängen |
| Umfang | 50 Zyklen über alle fünf Strecken (je Strecke 10×); je Zyklus: Strecke wählen, Schwierigkeit, Rennstart, Pause, Fortsetzen, **Neustart (Retry)**, Pause, Zurück zur Streckenwahl, jeder zweite Zyklus bis ins Hauptmenü und wieder hinein. Zusammen **100 Rennstarts (50 Streckenwechsel + 50 Neustarts), 150 Pausen, 77 Streckenwahl- und 26 Hauptmenü-Besuche** |
| Fehler | **0 Skriptfehler** (`ERROR:SCRIPT`/Lua-Fehler), 0 Wiederherstellungen der Strecke; der Ton-Rekorder meldet 0 Abspielfehler, 0 Stoppfehler, 0 Doppelstimmen, Stimmen am Ende 1 (nur die Menümusik). Im Log stehen 3271 Zeilen `Out of sound data instance slots (48)` / `play_sound … error: -3` und 1355 Zeilen `all sounds instances are used (48)`: das sind die **absichtlichen** Überlastversuche des Ton-Rekorders (`racing.audio_life=flood`: 252 Messpunkte, je etwa 13 Versuche; die Vergleichsprobe aus ALPHA-04 zeigt dasselbe Verhältnis, 52 Messpunkte / 675 Zeilen), kein Spielfehler |
| Speicher (RSS, erster Pausenpunkt je Zyklus) | Einlaufphase bis etwa Zyklus 15 (jede Strecke gesehen, Allokator wächst: 454–563 MiB → 584–669 MiB), danach **flach**: vier Strecken 584–589 MiB, eine Strecke 666–669 MiB; Steigung der Plateau-Reihen 0,06–0,13 MiB je Zyklus (über 35 Zyklen etwa 2–5 MiB, unter 1 %); Höchststand (HWM) 687 MiB. Lua-Speicher 9,5 → 12,6 MiB mit Streuung, ohne klaren Trend (Steigung nach Einlaufen 0,03 MiB je Zyklus). Das Plateau liegt über dem Benchmarkwert (≈ 300–480 MiB), weil die Menüs, der Ton-Rekorder und mehrere geladene Strecken hinzukommen |
| Zeit je Zyklus | 38,4 s im Mittel (33,7–43,9 s); erste 10 Zyklen 38,4 s, letzte 10 Zyklen 38,5 s: **keine zunehmende Verlangsamung** |
| Grenzen | **Bildzeiten wurden in dieser Probe nicht aufgezeichnet** (Stottern ist hier nur über die gleichbleibende Zykluszeit und die Messfenster aus §3 belegt, nicht über eine 32-Minuten-Frametime-Reihe). Debug-Engine mit dem Ton-Rekorder (`flood`) als Zusatzlast; 1280×720; Bildrate nicht ausgewertet; kein vollständiges Rennen über Distanz im Dauerlauf (die Distanzrennen stehen in [race-matrix.md](race-matrix.md), ALPHA-02). Während der Probe lief auf dem Rechner kurzzeitig (≈ 2 min) ein `astro check` des Inhabers aus einem anderen Projekt; für Absturz- und Speicherfragen ohne Belang |

## 5. Schwellenwerte (VORSCHLAG, nicht vereinbart)

E-6 sieht Schwellenwerte erst **nach der Messung mit der Release-Engine** vor; diese Messung ist im Rennen mit dem vorhandenen Werkzeug nicht möglich (§8). Die folgende Tabelle ist deshalb ein Vorschlag, gegen den die Messung gehalten wird, **keine Abnahme**. Die Spalte „Strenger Kandidat“ ist die Formulierung aus dem Arbeitspaket.

| Profil | Vorschlag (Median über Läufe, je Strecke) | Messung | Urteil gegen Vorschlag | Strenger Kandidat | Urteil |
|---|---|---|---|---|---|
| P-A 1080p/HIGH (Referenzgerät) | Mittel ≥ 60 fps **und** P99 ≤ 33,3 ms (1 %-Low ≥ 30 fps) **und** Bilder > 33 ms ≤ 1 % **und** kein Bild > 100 ms | 81–93 fps; P99 21,1–25,2 ms; Bilder > 33 ms 0,01–0,14 %; größtes Bild 58,8 ms | **erfüllt** auf allen 5 Strecken | 60 fps auch als 1 %-Low (P99 ≤ 16,7 ms) | **nicht erfüllt** (1 %-Low 40–47 fps) |
| P-B 720p/LOW (iGPU-Low) | Mittel ≥ 30 fps **und** P99 ≤ 33,3 ms **und** Bilder > 33 ms ≤ 1 % **und** kein Bild > 100 ms | 108–133 fps; P99 17,0–20,1 ms; Bilder > 33 ms ≤ 0,01 %; größtes Bild 38,5 ms | **erfüllt** auf allen 5 Strecken, großer Abstand | 30 fps | **erfüllt** (nur auf der 890M) |
| Dauerprobe | kein Absturz, kein Speicherwachstum > 1 MiB je Zyklus nach Einlaufen, keine wachsende Zykluszeit | 0 Abstürze; ≈ 0,1 MiB je Zyklus; Zykluszeit konstant | **erfüllt** | — | — |

Gewertet gegen die Messung heißt: **Der Vorschlag ist auf diesem Gerät erfüllt; der strenge Kandidat nicht.** Ob der Inhaber „60 fps im Mittel“ oder „60 fps als 1 %-Low“ ankündigen will, ist eine Entscheidung (E-6/E-9 unten), kein Messergebnis.

## 6. Engpassanalyse und Optimierung

- **Gemessen:** der Haupt-Thread ist mit 0,97 Kernen voll ausgelastet, GPU 18–49 %, Tonthread 0,04 Kerne, übrige Threads ≈ 0. Der Ton-Rahmenanteil (`update_ms_mean`) lag im Beispiel Iron Chorus Lauf 1 bei 0,64 ms je Bild (Spitze 8 ms).
- **Folgerung:** eine weitere Beschleunigung müsste im Lua-/Physik-/Vorbereitungsanteil des Haupt-Threads ansetzen (KI mit 11 Fahrern, Fahrphysik, HUD). Dafür gibt es keine Profilzuordnung auf Funktionsebene in diesem Paket (der Profiler `./tools/dev perf` ist nur Debug und stört die Zeitmessung).
- **Entscheidung:** **keine Optimierung vorgenommen.** Gründe: Es gibt keinen vereinbarten Grenzwert, den ein gemessener Wert verfehlt (der Vorschlag ist erfüllt); die S4-39-Optimierungen sind abgeschlossen; eine Änderung am Rennkern ohne konkretes Ziel würde das in ALPHA-02 geprüfte Verhalten gefährden. Folglich gibt es **kein Vorher/Nachher einer Korrektur**; Vergleichsdaten vor der Alpha-Baseline (Sprint 4 meldet u. a. 86,1 fps Razorline und 101,2 fps Cathedral) sind nicht gleichwertig (Maschinenlage und CPU-Regler damals nicht dokumentiert) und werden nicht als Vergleich verwendet.

## 7. iGPU-Nachweis

- **Belegt:** läuft auf der **Radeon 890M, einer echten integrierten GPU** (Vulkan/RADV, `amdgpu`-fdinfo, 0 Nutzung der NVIDIA-Karte), in 1080p/HIGH, 720p/LOW und 1080p/AUTO mit den oben stehenden Werten. VRAM-Bedarf ≤ 235 MiB, RAM ≤ 481 MiB je Rennen.
- **Nachtrag 2026-11-30:** Der Inhaber hat das Windows-Bundle auf **Windows 11 mit einer AMD Radeon 780M (integrierte GPU)** getestet und abgenommen; das ist ein **Funktionstest ohne Messwerte** (keine Bildraten, keine Frametimes aufgezeichnet). Eine Leistungsaussage für die 780M oder für Windows folgt daraus nicht.
- **Nicht belegt:** schwächere iGPUs (Intel UHD/Iris Xe, Vega 3–8, Steam Deck), 4-Kern-Prozessoren, 8-GiB-Rechner, andere Treiber (NVIDIA proprietär, Intel ANV, Mesa-Versionen), Wayland-Direktbetrieb im Vollbild. Die Aussage in Store und README darf höchstens lauten: „gemessen auf einer AMD Radeon 890M (integriert) unter Linux“; **kein** „läuft auf integrierten Grafikkarten“ und **keine** Mindestanforderung, die auf diesen Daten beruht.

## 8. Nicht gemessen (NOT RUN) und warum

| Punkt | Stand | Grund / Voraussetzung |
|---|---|---|
| **Windows** (jede Messung) | **NOT RUN** | keine Windows-Hardware (E-5 offen). Nach Arbeitspaket: fehlender Test auf einer Plattform = **Blocker für diese Plattform** (B-02, B-05) |
| **Release-Engine im Rennen** | **NOT RUN** | Eine Release-Engine ignoriert die Entwicklungsschalter (`racing.*`), ein Rennen lässt sich damit nicht automatisch starten; das vorhandene Werkzeug misst nur Debug (Sprint 6, `docs/engineering/sprint-6/09-performance.md` §4). Es gibt keinen Mess-Haken im Release-Build, und ich habe keinen eingebaut (Änderung am ausgelieferten Spiel, nicht angefordert). Die Debug-Engine enthält zusätzlich Lua-/Profilerkosten, Release dürfte eher schneller sein — **nicht belegt** |
| Zweites Linux-Gerät, schwächere iGPU/CPU, andere GPU-Hersteller | **NOT RUN** | nicht verfügbar |
| CPU ohne die 2,0-GHz-Begrenzung | **NOT RUN** | Einstellung des Inhabers; ich ändere sie nicht |
| Fenster/Vollbild im echten Desktop, Compositor-Einfluss, vsync an | **NOT RUN** | Messung bewusst unter `gamescope headless` und ohne Bildratenbegrenzung (Reserve-Messung); vsync-/Frame-Pacing-Verhalten bei 60 Hz am echten Bildschirm ist **nicht** gemessen |
| Kaltstart/Ladezeit mit leerem Dateicache, Release-Archiv | **NOT RUN** | nur warme Debug-Ladezeit gemessen |
| Co-op/Splitscreen (zwei Fahrer) | **NOT RUN** | Messungen sind Einzelspieler; der Splitscreen rendert zweimal und kostet mehr |
| Wetter-Rennen als Messfenster | **NOT RUN** | die Messfenster laufen mit dem Standardwetter der Strecke (kein Regenstück eingestellt) |
| Handprüfung des Spielgefühls bei diesen Bildraten | **NOT RUN** | nur der Inhaber kann sie beurteilen |

## 9. Reproduzierbare Bedingungen

- Baseline `3a9f4ec4` (HEAD), Spielstand wie gebaut (`build/default/game.projectc`), Engine Debug 1.14.1.
- Aufruf je Profil (Auszug aus [artifacts/alpha05/tools/a05_chain.sh](artifacts/alpha05/tools/a05_chain.sh); die Pfade sind die der Sitzung):

```
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json; unset WAYLAND_DISPLAY
gamescope --backend headless -W 1920 -H 1080 -w 1920 -h 1080 -r 60 -- \
  .cache/ui-qa/bin/python artifacts/alpha05/tools/bench_profile.py 1920 1080 HIGH run \
  --display headless --out build/alpha05/r1_1080p_high --arm after=build/default/game.projectc \
  --only AB-01,AB-02,AB-03,AB-04,AB-05 --reps 3 --retries 0 --max-wait-h 1
```

  (`bench_profile.py` setzt Auflösung und `racing.graphics_quality` über die Überschreibungen von `tools/audio_pipeline/baseline.py` und ruft `bench_ab.py` auf; dadurch ist jeder Lauf per Protokoll „nie akzeptiert“ — die Rohdaten heißen `rejected-attempt1.json`, die Bildzeiten stehen trotzdem vollständig darin.)
- Dauerprobe: `gamescope --backend headless -W 1280 -H 720 … tools/audio_pipeline/life_journey.py build/engines/debug/combined/x86_64-linux/dmengine tour --cycles 50 --label a05_stress` ([a05_stress.sh](artifacts/alpha05/tools/a05_stress.sh)).
- Auswertung: [a05_agg.py](artifacts/alpha05/tools/a05_agg.py), [a05_report.py](artifacts/alpha05/tools/a05_report.py) lesen `build/alpha05/*/raw/*/` und erzeugen `runs.csv`/`summary.json`.
- Rohdaten: je Lauf `rejected-attempt1.json` (alle Kennzahlen, Prüfungen, Konfiguration, Zeitreihen-Zusammenfassung), `samples.csv.gz` (Prozess-/GPU-Zähler im Sekundentakt), `engine.log.gz`; `status.jsonl` je Profil. Ordner `loaded_*` = Läufe unter Fremdlast (verworfen), `r1b`, `r1c`, `r3b` = Wiederholungen einzelner Läufe.
- Stolperfallen: nur ein Messlauf gleichzeitig (parallele Engines und Builds verfälschen die Zeiten), ruhige Maschine (≤ 12 % fremde CPU-Last), Bildschirm entsperrt, gamescope statt Desktop-Fenster. Ein Lauf kostet etwa 115 s einschließlich Ruhegate.
