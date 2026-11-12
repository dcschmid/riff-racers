# Performance und Speicher (Phase G)

Stand: 2026-11-11. Regel: nichts geschätzt; `NOT MEASURED` steht, wo es gilt. Die vier geforderten Ebenen werden getrennt.
Hardware/Umgebung: Fedora 44 KDE/Wayland, Kernel 7.2.15, Mesa 26.2.5, Radeon 890M (Defold-Referenz, Vulkan/RADV), RTX 5070 nur für Blender; CPU `powersave`, `scaling_max_freq` 2,0 GHz; Spielläufe im privaten nested Xwayland.

## G1 — Vergleich in vier getrennten Ebenen

| Ebene | Was geändert wurde | Messung / Ergebnis |
|---|---|---|
| **1. Reines Defold-Engine-Update** (1.14.0 → 1.14.1) | nur die Engine | **nicht neu gemessen, nicht wiederholt.** Vorgängersprint (30 A/B-Läufe, 1280×800, 12 Fahrer, 60-s-Fenster): FPS 72,15 → 74,19 (gemittelt), Iron Chorus +7,8 % FPS / −6,2 % P99, übrige Strecken im Rauschen; Ladezeit 7,89 → 7,83 s (`docs/engineering/defold-1.14.1/06-performance-report.md`). |
| **2. Auswirkung des Blender-Exports** (5.2.2 → 5.2.4 → 5.3.0) | Exporter-Version | **keine**: BIN-Chunks bitgleich (11 Assets), Frostfire-Rebuild bitgleich, Defold-Build 29 253/29 254 Dateien identisch, Engine-Frames 0 Pixel Abweichung → eine FPS-/Speicher-Differenz ist **per Konstruktion 0**; sie wurde deshalb nicht als Spielbenchmark „gemessen". Reproduktionskontrolle der Messumgebung: Start→Rennen Iron Chorus **7,85 s** (Median, 3 Läufe) gegenüber **7,83 s** im Vorgängersprint. |
| **3. Neue Komprimierungsverfahren** (Draco, Meshopt, KTX2) | Quelldatei-Format | Quelldatei **−85 %** (Draco) bzw. **+42 %** (KTX2 neben PNG, `gltf-defold-validation.md`); **kompilierte Daten und Laufzeitspeicher unverändert** (`.meshsetc` byte-gleich groß; `.texturec` nur −25 % durch entfallenen Alphakanal, keine GPU-Kompression); RSS/PSS/GTT im Rauschen; Ladezeit KTX2-Textur +1–2 ms (Transkodierung). Meshopt (`gltfpack` 1.3, nach Freigabe FR-3 gemessen): Quelldatei **−70 %** verlustfrei, Engine-Frames pixelidentisch, `.meshsetc` ±0,5 %, Ladezeit/Speicher im Rauschen — kein Laufzeitgewinn; quantisiert −85 %, aber das Bild ändert sich (`gltf-defold-validation.md` §4). |
| **4. Tatsächlich integrierte Asset-Optimierungen** | — | **keine integriert** (kein Spielasset geändert); Optimierungskandidaten (Streckenchunks) in `resource-profiling.md` §5 |

## Build- und Exportzeiten

| Messgröße | Wert |
|---|---|
| Bob-Spielbuild, sauber, Worktree (`./tools/defold build --output …`), Bob-Cache warm | Build-Tasks **23,5 s** (Basis S) und **21,3 s** (Variante B mit 5.3-Exporten); Daten 1,2 GB, 29 254 Dateien; Extender-Engine-Build inklusive |
| Bob-Mini-Projekt (8–14 Varianten, Draco/KTX2) | 13,5–14,6 s, 0 Warnungen |
| Etablierter Asset-Rebuild `./tools/assets build --track frostfire_run` (24 GLBs) | 5.2.2: **1232 s**, 5.2.4: **1196 s**, 5.3.0 (mit Patch): **1253 s** (Wanduhrzeit; einzelne Läufe, parallel liefen andere Messungen/Tests auf der Maschine — **kein** belastbarer Geschwindigkeitsvergleich, nur Größenordnung ≈ 20 min); 5.3 ohne Patch bricht nach 87 s ab. **Alle fünf Strecken mit 5.3.0 + Patch** (FR-7, parallel mit `nice 10`, daher nur Größenordnung): Iron Chorus 859 s, Razorline Riot 803 s, Into the Cathedral 1251 s, Thunderforge 1210 s, Frostfire Run 1509 s |
| Blender-Export je Asset (headless, Mika/Kart/Crew, plain) | Median von 5 Läufen, CPU frei: Mika-Mesh **0,158 / 0,159 / 0,168 s**, Kart-Body **0,116 / 0,144 / 0,127 s**, Clip `drive_idle` (165 Kanäle, gebacken) **0,431 / 0,457 / 0,434 s** für 5.2.2 / 5.2.4 / 5.3.0 — **kein systematischer Unterschied** (`benchmarks/blender-5.3/exports/timing-idle.json`) |
| Draco-Export | 0,13–0,25 s je Asset (kein Unterschied 5.2.4 ↔ 5.3) |
| KTX2-Export (3 × 512² Texturen) | 1,2–1,3 s (5.3) gegenüber 0,10–0,16 s PNG/WebP — der Encoder läuft im Exporter |
| 309 Master öffnen (headless) | 270 s (5.2.4) / 236 s (5.3) gesamt, 0,7–1,1 s je Datei |
| EEVEE-Render Mika + Kart 720² / 32 Samples, CPU frei (Kaltstart = erster Render im Prozess bei gefülltem Shader-Cache / warm = Median Render 2–5) | 5.2.2: **0,67 s / 0,182 s**; 5.2.4: **0,60 s / 0,183 s**; 5.3 Vulkan (RTX 5070): **1,14 s / 0,149 s** (warm −18 %); 5.3 OpenGL (Radeon 890M): **0,62 s / 0,230 s**. Der allererste Render nach der Installation (leerer Shader-Cache) dauerte 3,6 s (OpenGL) bzw. 8,4 s (Vulkan) — einmaliger Effekt |

## Ladezeiten (Defold, Spiel)

Siehe `resource-profiling.md`: Start→Rennen 6,9–8,8 s je Strecke (Streuung ≤ 0,15 s), Σ Selbstzeit der Ressourcen 1,7–3,7 s, 80–84 % davon `.meshsetc` (≈ 10,3 ms/MiB). Mini-Projekt: Modell-Collections laden in 1–18 ms, Textur-Ressourcen 2–4,5 ms.

## Speicher (G2) — richtig interpretiert

| Größe | Spiel in Rennen (1,5 s nach Rennstart, 3 Läufe/Strecke) | Mini-Projekt (2,4 s) |
|---|---|---|
| **RSS** (Prozess-Seiten) | 320–512 MiB je Strecke | 128,6–129,5 MiB |
| **PSS** (anteilig, ohne doppelte Zählung geteilter Seiten) | 276–469 MiB | 91,5–92,3 MiB |
| **Treiber-„VRAM"** (DRM fdinfo) | 180,1–180,2 MiB, konstant | 15,8 MiB |
| **Treiber-GTT** (DRM fdinfo, Systemspeicher für GPU) | 134–368 MiB (folgt dem Streckeninhalt) | 5,4–7,4 MiB |
| Physisch belegter Systemspeicher gesamt | **NOT MEASURED** (nicht aus den Prozesszahlen ableitbar) | — |

Die Radeon 890M nutzt **gemeinsamen Systemspeicher**: RSS und VRAM/GTT überlappen und werden **nicht addiert**. Die Streuung zwischen Läufen beträgt ≤ 3 MiB. Vorgängersprint (60-s-Mittel, andere Messzeit): Iron Chorus 442,2 / Razorline 516,8 / Cathedral 333,1 / Thunderforge 347,0 / Frostfire 345,0 MiB RSS — im Einklang mit den Momentaufnahmen hier (431,6–432,5 / 509–512 / 319–321 / 334–335 / 332–333 MiB).
**Nicht gemessen:** GPU-Allocation-Metriken jenseits der DRM-Kategorien, Langzeitwachstum über ein ganzes Rennen/mehrere Rennen (`BENCH-11`).

## FPS und Frametimes — nur Orientierung

In den Profilläufen steckt ein 3-s-Fenster (`RENDER_BENCHMARK`, Debug-Engine, 12 Fahrer, HIGH, 1280×800, Vulkan/Radeon 890M, Streuung hoch, weil eine zweite Sitzung die Maschine teilt):

| Strecke | FPS (3 Läufe) | Median-Frametime ms | P95 ms | P99 ms |
|---|---|---|---|---|
| Iron Chorus | 94,0 / 91,2 / 85,8 | 10,94 / 11,39 / 11,94 | 14,68 / 14,63 / 15,84 | 17,69 / 17,44 / 20,02 |
| Razorline Riot | 79,9 / 90,7 / 90,2 | 12,79 / 11,45 / 11,15 | 17,44 / 15,00 / 16,23 | 19,31 / 18,78 / 21,98 |
| Into the Cathedral | 126,9 / 137,2 / 129,8 | 7,35 / 6,57 / 6,71 | 11,50 / 10,66 / 11,61 | 13,99 / 12,97 / 15,29 |
| Thunderforge | 129,5 / 135,9 / 147,5 | 7,42 / 6,95 / 6,18 | 11,93 / 10,79 / 9,60 | 14,29 / 13,27 / 12,20 |
| Frostfire Run | 115,3 / 87,9 / 120,3 | 8,73 / 11,27 / 8,10 | 11,77 / 16,02 / 11,67 | 14,12 / 19,73 / 14,65 |

Diese Fenster ersetzen **nicht** die 60-s-Benchmarks des Vorgängersprints (anderer Standpunkt, 3 s statt 60 s, kein Ruhe-Gate); sie zeigen nur, dass derselbe Build in derselben Größenordnung läuft (Iron Chorus 91 FPS gegenüber 93,3 im 60-s-Median des Vorgängersprints).

## Nachgewiesene Verbesserungen und verbleibende Engpässe

* **Nachgewiesene Verbesserung durch diesen Sprint:** keine Laufzeitverbesserung (bewusst: kein Asset geändert); **belegt** ist dagegen, dass 5.2.4/5.3 **keine** Verschlechterung verursachen und dass Draco/KTX2/WebP keinen Laufzeitgewinn bringen — damit entfallen drei Hypothesen.
* **Verbleibende Engpässe:** (1) Streckenchunks (`.meshsetc`, ≈ 10,3 ms/MiB, 80–84 % der Ladezeit), (2) Hauptthread-CPU-Bindung im Rennen (Vorgängersprint: 96 % eines Kerns, 553 Bone-Game-Objects), (3) die 2,0-GHz-Deckelung der Testmaschine. Kandidaten: `resource-profiling.md` §5.
