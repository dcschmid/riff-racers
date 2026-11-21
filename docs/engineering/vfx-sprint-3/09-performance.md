# Sprint 3 (Partikel-FX und lebende Strecken) — AP-22: Radeon-890M-Vorher-Nachher-Benchmarks

Stand: 2026-11-21. Alle Zahlen stammen aus Läufen dieses Pakets (Rohdaten, Tabellen und Auswertungen in [`performance/`](performance/), Befehle in Abschnitt 14) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT INVESTIGATED`, `NOT IMPLEMENTED`, `NOT TESTED` oder `BLOCKED`. **Am Spiel wurde nur ein Entwicklungsmodul geändert** (`game/main/render_benchmark.lua`: zusätzliche Ergebnisfelder, Abschnitt 2); kein Spielverhalten, kein Asset, kein `game.project`.

## 1. Kurzfassung

* **Status PARTIAL.** Die elf Szenarien sind gemessen, die Vergleichbarkeit ist belegt und die Regression ist nachgewiesen. Offen bleibt die **Ursache auf Ebene einer Effektgruppe** (`BLOCKED` mit Begründung, Abschnitt 8), die Zuordnung der Szenarien zu VFX-01 bis VFX-11 stützt sich weiter auf die Vorlage von AP-03 (Quelle nicht im Repository), und acht der elf Szenarien haben nur je drei Läufe je Seite.
* **Eine Regression ist nachgewiesen: Iron Chorus (VFX-01).** Nachher gegen Vorher, **31 gepaarte Läufe aus 7 Messserien**: Median-Frametime **+7,4 %** (95-%-Intervall +6,2 bis +11,6 %, in 28 von 31 Paaren langsamer), P99 **+9,4 %** (+5,6 bis +16,7 %, in 29 von 31 langsamer). Der Median liegt über der Warnschwelle von 5 %, die P99 knapp darunter (Schwelle 10 %). Hauptthread-CPU (102 %), GPU-Zeit (35 → 32 %) und Speicher (+4 MiB) ändern sich nicht: das Spiel bleibt hauptthread-gebunden.
* **Alle anderen zehn Szenarien: keine bestätigte Regression.** Drei Warnungen über 5 % im gepaarten Median (VFX-06, -09, -10) sind unbestätigt (nur 2 von 3 Paaren zeigen in dieselbe Richtung, Abschnitt 5); VFX-03 (Cathedral, 8 Paare) liegt bei +4,5 % (+0,7 bis +15,4 %), also unter der Schwelle, aber nicht darunter gesichert.
* **Die Ursache ist verteilt, nicht eine Gruppe.** Eine Bisektion über zehn Zwischenstände plus Vorher und Nachher (Abschnitt 8.2) zeigt eine Treppe, die über AP-06 bis AP-18 wächst, mit der größten Stufe zwischen AP-10 und AP-12 (+0,8 ms); jede Stufe einzeln liegt im Rauschen. Die A/B-Effektvarianten schließen Arena-Atmosphäre, Bühnenlicht/Fahnen, die harte LOD-Kante und das Publikum als Hauptursache aus (jeweils unter dem Rauschen); mit Rauch, Funken und Partikeln aus erholt sich das Nachher-Bild im Mittel um 5,9 % (Intervall −10,8 bis +1,1 %, nicht gesichert) — **aber das Kontrollexperiment** (der Vorher-Stand mit denselben drei Gruppen aus) zeigt, dass das Nachher-Bild mit den Gruppen aus noch immer langsamer ist (+12,9 %, ein einziger Satz von 5 Paaren). Die Lua-Mikro-Messungen aller neuen Pro-Bild-Kosten ergeben zusammen etwa 0,07 ms (Lua 5.4, Obergrenze) gegen eine Median-Verschiebung von rund 1 ms: **der Lua-Code erklärt weniger als ein Zehntel**; die Engine-Zähler (Draw Calls 272 → 273, Spielobjekte gleich, Modell-Vertices +0,7 %) zeigen keine neue Last, der Profiler sieht `DrawRenderList` +0,5 ms und das Spielskript `update` +0,36 ms (je 12 Bilder, nur Richtung).
* **Die Messgenauigkeit begrenzt, was man beweisen kann.** Dieselbe Konfiguration zweimal gemessen (A/A-Kontrolle `before_b`) weicht im Median um 2,0 % ab, die Läufe eines Arms streuen um 18 bis 30 %. Die Schwellen von 5 % (Median) und 10 % (P99) sind mit drei Läufen je Seite nicht auflösbar; sie werden erst über gepaarte Wiederholungen und Bündelung mehrerer Serien tragfähig (Abschnitt 6). Einzelstufen unter etwa 3 % lassen sich mit der Frame-Zeit **nicht** zuordnen.
* **Radeon 890M, nicht die RTX 5070:** in allen **239** angenommenen Läufen wählte die Engine „AMD Radeon 890M Graphics (RADV STRIX1)“ über Vulkan mit Hardware-Renderer und amdgpu-Engine-Zeit des eigenen Prozesses (24,6 bis 66,2 %). Die RTX 5070 stand in keinem Lauf in den Prozesslisten der Karte (232 Lesungen mit `nvidia-smi` in 116 Läufen) und der Motor hielt in der abgesicherten Fassung (Radeon-only-Lader, 246 Lesungen in 123 Läufen) **keine** `/dev/nvidia*`-Datei.
* **Ein Vorfall am Rande:** Der NVIDIA-Kernel-Treiber hing am 2026-11-21 um 14:12 (Kernel-Meldungen `NVRM … gpu_vaspace.c`), `nvidia-smi`, die Engine und zwei fremde Programme (`ninfer-serve`, `blender`) steckten im Zustand `D`; der Rechner wurde danach neu gestartet (Abschnitt 4.3). Die Messung läuft seitdem ohne `nvidia-smi`.
* **Keine Steam-Deck- und keine VRAM-Zahlen ohne Beleg:** keine Vorhersage für andere Hardware. VRAM/GTT sind Kategorien des gemeinsamen Hauptspeichers der APU (Abschnitt 9).

## 2. Vorher-Stand, Nachher-Stand, Vergleichbarkeit

| Punkt | Vorher | Nachher |
|---|---|---|
| Spielcode | Commit **`f4e953f`** (Sprint-2-Squash, die Baseline von AP-03; `git archive` in ein eigenes Verzeichnis) | Commit `0f7c292` (Ende AP-21) plus die Änderung des Benchmark-Moduls |
| Archiv (`game.arcd` SHA-256) | `0d21ee98eabe6ece…` (frisch gebaut mit `./tools/defold build`) | `bb982a40c0a19c08…` |
| `game.project` | SHA-256 `ce8129984f02d4da…`, **identisch** mit `f4e953f` | **identisch** (derselbe Hash, `git diff f4e953f HEAD -- game.project` leer) |
| Engine | **eine** Debug-Engine, Defold **1.14.1** (`ee283d4`), `dmengine` SHA-256 `62e0d24d3c687679…`, für beide Seiten (`--engine`) | dieselbe Datei |
| Benchmark-Modul | `game/main/render_benchmark.lua` **des Nachher-Stands** in den Vorher-Baum kopiert (SHA-256 gleich: `identical_to_after` in `environment-ab.json`) | dasselbe |
| Geänderte Dateien dazwischen | `git diff --name-only f4e953f HEAD -- game assets game.project`: 39 Dateien (Effekte, Rückmeldung, Render-Shader, Geländematerial, ein Modell), kein `game.project` | |
| Rendering-Pfad | Vulkan (`--graphics-adapter=vulkan`), Radeon 890M, Mesa 26.2.7, Hardware-Renderer | derselbe |
| Zusatz | die Reihenfolge der beiden Seiten wechselt in jeder Wiederholung (V N, N V, V N, …): eine Drift des Rechners trifft beide Seiten gleich und hebt sich im Paar auf | |

**Was am Benchmark-Modul geändert wurde:** `RENDER_BENCHMARK` behält jedes Feld von AP-03 und rechnet es aus denselben sortierten Bildzeiten (Test `tests/perf_benchmark.lua`: 26 Prüfungen, 11 von 11 absichtlichen Fehlern gefangen; Quelltext-Wächter in `tests/test_vfx_perf_compare.py` prüfen die unveränderten Zeilen gegen `f4e953f`). **Neu** sind `p999_ms`, `over_20_ms`, `over_25_ms`, `over_33_ms` (Bilder über 20, 25 und 33,4 ms), `worst` (die acht langsamsten Bilder mit ihrer Rennsekunde) und eine zweite Zeile `RENDER_BENCHMARK_SECONDS` (Median und Maximum je ganzer Rennsekunde des Fensters). Nur Entwicklung (`racing.benchmark=1`), im Spiel ohne Wirkung.

## 3. Messbedingungen (je Lauf, aus den Rohdaten)

| Punkt | Wert |
|---|---|
| Szenarien | **VFX-01 bis VFX-11 = BL-P01 bis BL-P11 von AP-03** (Strecken, Auflösungen, Wetter, statisch), gleiche Konfiguration (`tools/vfx_baseline.py` `PERF`); die Quellvorlage VFX-01..11 liegt weiter nicht im Repository, die Zuordnung ist die von AP-03 (`BLOCKED`, Abschnitt 13) |
| Fahrer, Seed | zwölf Fahrer, Schwierigkeit Headliner, `racing.race_seed=731`, Autoplay-Fahrhilfe steuert den Menschen (das Feld startet identisch, **der Rennverlauf weicht von Lauf zu Lauf ab**: Taktung, Fahrhilfe) |
| Phasen | **30 s Aufwärmen, 60 s Messfenster** ab Rennbeginn (VFX-11: 3 s und 30 s, statisch) — getrennt, nur das Fenster zählt |
| Läufe | je Szenario und Seite mindestens 3, VFX-01 und VFX-03 deutlich mehr (Abschnitt 5) |
| VSync, Limit | aus / 0 in den Zeitmessungen (`display.vsync=0`, `racing.vsync=0`, `racing.frame_limit=0`, Laufzeitkonfiguration der Debug-Engine, **kein** Eingriff in `game.project`, das `vsync = 1` behält) |
| Qualität | Stufe HIGH, dynamische Auflösung aus, Render-Scale 1 |
| Anzeige | privates verschachteltes Xwayland (kein Desktop-Scaling), tatsächliche Renderauflösung = angeforderte (je Lauf geprüft) |
| Rechner | Fedora 44, Kernel 7.3.4, CPU `powersave`, EPP `power`, `scaling_max_freq` 2,0 GHz (Benutzereinstellung, unverändert; Takt je Lauf 1,16 bis 1,81 GHz, Mittel je Szenario 1,17 bis 1,45 GHz), Wayland-Sitzung |
| Ruhe | Ein Lauf zählt nur, wenn keine fremde Engine läuft, der Bildschirm nicht gesperrt ist (vor und nach dem Lauf) und die **fremde CPU-Last im Lauf ≤ 20 %** (in AP-03: ≤ 8 %). Die Grenze wurde angehoben, weil auf dem Rechner ein fremder Dienst (`llama-server`, mehrere Kerne) und ein Python-Dienst ständig 5 bis 15 % belegten; höchste Last in den angenommenen Läufen 19,8 % (Serie 3), Median je Serie 3,1 bis 15,1 %, **in beiden Armen gleich** (Tabelle in Abschnitt 5) |
| Abgelehnte Läufe | 14 von 253 Versuchen (alle wegen fremder Last > 20 %), nie ein Lauf wegen seines Ergebnisses |

## 4. Nachweis: Radeon 890M, nicht die RTX 5070

### 4.1 Radeon (je Lauf, Bedingung der Annahme)

Engine-Log `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, Backend `vulkan`, `hardware = hardware`, amdgpu-fdinfo `drm-engine-gfx` des **Engine-Prozesses** (PCI `c2:00.0`) im Fenster, Renderauflösung = angefordert. **239 von 239 angenommenen Läufen erfüllen alles** (`performance/gpu-proof-summary.json`). GPU-Engine-Zeit der Radeon: 24,6 bis 66,2 % (VFX-11 statisch ≈ 62 %), Median je Serie 30 %.

### 4.2 RTX 5070

| Serie | Verfahren | Lesungen | Ergebnis |
|---|---|---|---|
| 1 bis 3 (116 angenommene Läufe) | `nvidia-smi` zweimal im Fenster: Auslastung, Prozessliste (`--query-compute-apps`, `pmon`), Datei-Handles des Motors | 232 | Auslastung der Karte 0 % in 225 Lesungen, 20 bis 100 % in sieben (andere Programme des Desktops); **die Engine stand in keiner Prozessliste der Karte (0 von 232)**; Zustand P8 in 213, P0 bis P5 in 19 (Desktop-Programme); der Motor hielt `/dev/nvidia0`, `/dev/nvidiactl`, `/dev/nvidia-modeset` offen (der Vulkan-Lader zählt die Karte auf; die Engine wählt die Radeon) |
| ab Serie 4 (123 angenommene Läufe) | **Radeon-only-Lader** (`VK_DRIVER_FILES`/`VK_ICD_FILENAMES` = nur der Treiber der Radeon) und **nur sysfs und `/proc`** (kein `nvidia-smi`): PCI-Laufzeitzustand der Karte und die offenen Dateien des Motors | 246 | Karte `active`, **0 offene `/dev/nvidia*`-Dateien des Motors**; die Engine konnte die RTX 5070 nicht einmal aufzählen; dasselbe Radeon-Gerät im Log |

**Grenze:** Die NVIDIA-Karte wurde nicht mit eigenen Zählern über die Zeit abgetastet (keine Leistungs- oder Taktreihe), nur zweimal je Lauf. Der Beweis, dass die Radeon gerechnet hat, ist der Engine-Log plus die amdgpu-Zeit des Engine-Prozesses; die NVIDIA-Lesungen belegen, dass die Engine nicht auf der Karte war.

### 4.3 Vorfall: der NVIDIA-Kernel-Treiber hing (2026-11-21, 14:12)

* **Beobachtung:** Der Kernel meldete ab 14:12:44 (14 s nach dem Start einer Engine) `NVRM: intermapRegisterDmaMapping … Failed to insert new mapping node` und `nvAssertFailedNoLog … gpu_vaspace.c`; danach standen elf Prozesse im Zustand `D` in `os_acquire_rwlock_write`: meine Engine (sie hatte ihr Ergebnis geschrieben und blieb beim Beenden hängen), mehrere `nvidia-smi` (eigene und die eines fremden Dienstes), `ninfer-serve` und `blender`. Beenden war nicht möglich; der Rechner wurde neu gestartet.
* **Ursache:** **nicht geklärt.** Die ersten Meldungen liegen vor meinem ersten `nvidia-smi` des Laufs; den Auslöser kann ich nicht belegen. In den 116 Läufen davor mit derselben Technik und in den vielen Engine-Läufen der früheren Pakete trat es nicht auf. Möglich sind ein Fehler des NVIDIA-Treibers beim Abbau eines Vulkan-Kontexts, der die Karte nur aufzählt, oder ein Zusammenspiel mit dem gleichzeitig laufenden CUDA-Dienst; beides ist nicht untersucht (`NOT INVESTIGATED`).
* **Gegenmaßnahme in der Messung (alle weiteren Läufe, 123 angenommene):** kein `nvidia-smi`, kein `vulkaninfo`, kein `glxinfo` mehr (sie initialisieren den Treiber); der Vulkan-Lader sieht nur den Treiber der Radeon (`--radeon-only`). Dadurch hält die Engine **keine** NVIDIA-Datei mehr. Ob der Radeon-only-Lader die Frame-Zeit verändert, lässt sich nicht von der Drift zwischen den Serien trennen (Vorher-Median: 12,8 und 13,2 ms mit dem Standard-Lader, 10,8 bis 12,5 ms mit dem Radeon-only-Lader, andere Tageszeiten, andere Takte); deshalb steht in jedem Vergleich Vorher gegen Nachher **innerhalb einer Serie**. Der Rauch-Test (`./tools/defold smoke`) läuft unter Xvfb ohne DRI3 und braucht den Standard-Lader (mit dem Radeon-only-Lader scheitert die Präsentation: „Could not get a valid queue family“); er wurde mit dem Standard-Lader gefahren, wie vom Projekt festgelegt.
* **Empfehlung (nicht umgesetzt, außerhalb dieses Pakets):** Für Messungen und QA-Läufe der Engine den Lader auf die Radeon einschränken; den Treiberfehler dem Hersteller melden, falls er sich wiederholt.

## 5. Ergebnisse der elf Szenarien

V = Vorher (`f4e953f`), N = Nachher. „Δ“ = Differenz der Mediane der Läufe, „gepaart“ = Median über die Wiederholungen von (N − V)/V desselben Durchgangs. „Langsamere Paare“ = in wie vielen Paaren die Nachher-Läufe langsamer waren. **Warnung** = Δ oder gepaart über der Schwelle (Median > 5 %, P99 > 10 %); **bestätigt** nur, wenn zusätzlich mindestens 80 % der Paare in dieselbe Richtung zeigen (eine Drift des Rechners lässt nicht jedes Paar gleich ausschlagen). Läufe: VFX-01 = 10 (je Seite) aus den Serien 1 und 2, VFX-03 = 8, alle anderen 3.


### Ergebnistabelle (Serien 1 und 2, `performance/ab-summary.csv`, Einzelläufe in `ab-runs.csv`)

| ID | Szene | Läufe V/N | Median-Frametime ms V → N | Δ | gepaart | P99 ms V → N | Δ | gepaart | FPS V → N | langsamere Paare Median / P99 | Warnung |
|---|---|---|---|---:|---:|---|---:|---:|---|---|---|
| VFX-01 | Iron Chorus trocken, 1280×800 (Referenz) | 10/10 | 12.78 → 13.38 | +4.8 % | +7.0 % | 26.3 → 28.1 | +7.1 % | +9.8 % | 78.7 → 74.2 | 8/10 · 10/10 | Median bestätigt |
| VFX-02 | Razorline Riot trocken, 1280×800 | 3/3 | 12.68 → 13.17 | +3.9 % | +3.9 % | 26.0 → 27.3 | +4.9 % | +6.4 % | 79.5 → 76.1 | 2/3 · 3/3 | – |
| VFX-03 | Into the Cathedral trocken, 1280×800 | 8/8 | 9.04 → 9.42 | +4.2 % | +4.5 % | 19.7 → 20.4 | +3.3 % | +3.7 % | 106.3 → 102.7 | 7/8 · 6/8 | – |
| VFX-04 | Thunderforge trocken, 1280×800 | 3/3 | 10.14 → 10.30 | +1.5 % | +1.5 % | 21.6 → 20.9 | -3.2 % | -4.2 % | 94.5 → 94.3 | 2/3 · 1/3 | – |
| VFX-05 | Frostfire Run trocken, 1280×800, zwölf Fahrer mit Imani | 3/3 | 10.69 → 10.82 | +1.2 % | -1.5 % | 20.3 → 22.0 | +8.1 % | +6.8 % | 92.5 → 90.5 | 1/3 · 2/3 | – |
| VFX-06 | Iron Chorus trocken, 1280×720 | 3/3 | 9.51 → 9.52 | +0.1 % | +10.9 % | 21.2 → 21.8 | +2.9 % | +9.7 % | 103.5 → 102.8 | 2/3 · 2/3 | Median unbestätigt |
| VFX-07 | Frostfire Run trocken, 1280×720 | 3/3 | 10.72 → 10.53 | -1.8 % | -1.8 % | 20.6 → 21.2 | +2.8 % | +2.8 % | 91.9 → 94.0 | 1/3 · 2/3 | – |
| VFX-08 | Frostfire Run `heavy_snow`, 1280×800 | 3/3 | 12.62 → 12.65 | +0.2 % | +4.8 % | 26.1 → 26.7 | +2.1 % | +1.8 % | 78.2 → 79.9 | 3/3 · 2/3 | – |
| VFX-09 | Thunderforge `heavy_rain`, 1280×800 | 3/3 | 12.51 → 11.96 | -4.4 % | +5.4 % | 24.3 → 23.5 | -2.9 % | -1.7 % | 80.2 → 83.5 | 2/3 · 1/3 | Median unbestätigt |
| VFX-10 | Iron Chorus `heavy_rain`, 1280×800 | 3/3 | 16.09 → 16.52 | +2.6 % | +5.6 % | 33.6 → 35.6 | +6.0 % | +6.0 % | 60.4 → 57.7 | 2/3 · 2/3 | Median unbestätigt |
| VFX-11 | Iron Chorus Startaufstellung, statisch (kein Rennen), 1280×800 | 3/3 | 10.53 → 10.60 | +0.7 % | -0.3 % | 17.5 → 17.7 | +0.8 % | +0.2 % | 94.0 → 93.4 | 1/3 · 2/3 | – |



Fremdlast in den angenommenen Läufen (Median, Maximum, % aller Threads): Serie 1: 7,3 / 15,3 · Serie 2: 8,4 / 12,3 · Serie 3: 15,1 / 19,8 · Serie 4: 8,7 / 17,5 · Serie 6: 3,1 / 11,9 · Serie 7: 7,3 / 13,9 · Serie 8: 3,4 / 11,2. Je Szenario liegt die Fremdlast beider Seiten innerhalb von ±1,0 Prozentpunkten (Tabelle „Last“ unten).

## 6. Streuung und was sie für die Warnschwellen bedeutet

* **Die Läufe eines Arms streuen stark:** Iron Chorus, Vorher-Stand, Median der Läufe je Serie: 11,1 bis 14,2 ms in Serie 1 und 2 (10 Läufe, Spanne 23,9 %), 12,8 bis 13,6 in Serie 3 (6,3 %), 11,3 bis 15,0 in Serie 4 (29,2 %), 10,2 bis 12,1 in Serie 6 (17,9 %).
* **A/A-Kontrolle** (derselbe Vorher-Baum zweimal, abwechselnd, Serie 4, 5 Paare): Median **+2,0 %** (95-%-Intervall −9,1 bis +3,1 %), P99 −0,1 % (−14,4 bis +2,8 %). Ein Unterschied von 2 bis 3 % ist also **kein Befund**.
* **Folge für die Schwellen:** Mit drei Läufen je Seite kann der Median-Vergleich eine Verschiebung von 5 % nicht sicher von der Drift unterscheiden. Verwendet werden deshalb (1) **Paare** aus unmittelbar aufeinanderfolgenden Läufen (Reihenfolge wechselnd), (2) die **Anzahl der Paare**, die in dieselbe Richtung zeigen, und (3) für das Referenzszenario die **Bündelung aller Serien mit einem Bootstrap-Intervall** (`tools/vfx_baseline.py pool`, 10 000 Ziehungen, fester Startwert). Die Warnschwellen werden nach dem Paket angewandt: Warnung = über der Schwelle, **bestätigt** = zusätzlich ≥ 80 % der Paare in dieselbe Richtung.
* Der Vergleich der Vorher-Mediane **zwischen** den Serien (10,8 bis 13,2 ms) zeigt, dass sich der absolute Pegel von Tag zu Tag um bis zu 20 % verschiebt (Takt 1,16 bis 1,81 GHz je Lauf, Fremdlast, Wärme). **Vorher und Nachher wurden deshalb nie über Serien hinweg verglichen**, nur innerhalb einer Serie und gepaart.

## 7. Spitzen und Last

**Spitzen:** Bilder über 33,4 ms (die 30-fps-Grenze) je 60-s-Fenster, das größte Bild, und die Rennsekunden, in denen die acht langsamsten Bilder eines Laufs in mindestens zwei Dritteln der Läufe eines Arms liegen („reproduzierbare Spitzen-Sekunden“). Der Rennverlauf ist je Lauf leicht verschieden; eine Sekunde, die in beiden Armen vorkommt, gehört zur **Szene**, nicht zur Änderung.

| ID | Bilder > 33,4 ms je 60 s V → N | größtes Bild ms V → N | P99,9 / reproduzierbare Spitzen-Sekunden V | N |
|---|---|---|---|---|
| VFX-01 | 5.0 → 10.5 | 40.6 → 40.9 | – | – |
| VFX-02 | 6.0 → 6.0 | 39.0 → 47.8 | [47, 50, 51, 68] | [49, 52, 57] |
| VFX-03 | 1.0 → 0.5 | 34.3 → 33.1 | – | – |
| VFX-04 | 0.0 → 2.0 | 33.3 → 37.5 | – | [34, 57] |
| VFX-05 | 0.0 → 1.0 | 31.9 → 36.8 | [53] | [37, 42, 69] |
| VFX-06 | 1.0 → 3.0 | 33.5 → 36.9 | [85, 89, 91] | [46, 53] |
| VFX-07 | 1.0 → 0.0 | 35.1 → 33.2 | [78] | [39, 49] |
| VFX-08 | 6.0 → 5.0 | 40.1 → 40.2 | [60, 88] | [72] |
| VFX-09 | 5.0 → 3.0 | 45.0 → 36.8 | [42, 44, 88] | [49, 81] |
| VFX-10 | 39.0 → 60.0 | 47.4 → 52.2 | [51, 52, 68, 79] | [55, 57, 64, 91] |
| VFX-11 | 0.0 → 0.0 | 20.0 → 20.9 | [0] | [0] |

* **Kein reproduzierbarer Spitzenort, der nur Nachher hat:** Die Spitzen-Sekunden liegen in beiden Armen verstreut (VFX-04 nur Nachher bei 34 und 57 s, aber in 2 von 3 Läufen, mit 0 gegen 2 Bildern über 33 ms im Mittel: unter dem Rauschen). VFX-02 (Sekunden 47 bis 57) und VFX-10 (51 bis 57) haben sie **in beiden Armen** nahe beieinander: Szene.
* **Iron Chorus:** Bilder über 33,4 ms 5,0 → 10,5 je Fenster (Mittel der Läufe), das größte Bild unverändert (40,6 → 40,9 ms): mehr mittelschwere Ausreißer, keine neue Spitze. Die Auswertung je Rennsekunde (Serie 2, `seconds-VFX-01.json`) zeigt den Unterschied über das ganze Fenster verteilt (mittlere Differenz +0,92 ms, in keiner Sekunde ist das Nachher-Bild um 1 ms schneller, in 18 Sekunden um 1,5 ms oder mehr langsamer; nur 5 Sekunden mit ≥ 4 von 5 Nachher-Läufen langsamer als jeder Vorher-Lauf).
* **Cathedral (VFX-03):** in den Sekunden 34 bis 53 langsamer (bis +34 % im Sekundenmedian, aber nur 3 bis 4 von 5 Läufen), in den Sekunden 60 bis 72 schneller (−10 bis −20 %): das Muster wechselt mit dem Rennverlauf; über das Fenster +4,5 %.

**Last** (Mittel der angenommenen Läufe):

| ID | Hauptthread-CPU % V → N | GPU-Engine-Zeit % V → N | Fremdlast % V → N | CPU-Takt MHz V → N | GPU °C V → N | GPU-Leistung W V → N |
|---|---|---|---|---|---|---|
| VFX-01 | 102.3 → 102.1 | 34.7 → 31.6 | 9.7 → 10.2 | 1444 → 1427 | 59 → 59 | 29.6 → 28.6 |
| VFX-02 | 101.9 → 101.9 | 44.9 → 44.2 | 9.3 → 10.0 | 1350 → 1375 | 61 → 61 | 31.9 → 31.7 |
| VFX-03 | 102.0 → 102.3 | 29.4 → 28.8 | 6.1 → 6.2 | 1249 → 1300 | 57 → 58 | 24.9 → 25.3 |
| VFX-04 | 102.5 → 102.9 | 30.3 → 30.4 | 9.2 → 5.5 | 1454 → 1391 | 57 → 57 | 27.2 → 26.1 |
| VFX-05 | 101.6 → 101.9 | 27.9 → 29.0 | 2.8 → 4.2 | 1171 → 1231 | 56 → 57 | 22.4 → 24.0 |
| VFX-06 | 101.0 → 101.4 | 38.6 → 38.1 | 2.7 → 2.6 | 1192 → 1202 | 58 → 58 | 25.5 → 25.2 |
| VFX-07 | 102.0 → 102.2 | 26.9 → 27.5 | 2.8 → 2.6 | 1221 → 1202 | 55 → 56 | 22.4 → 21.9 |
| VFX-08 | 102.2 → 102.5 | 30.6 → 29.9 | 7.2 → 7.0 | 1250 → 1241 | 57 → 57 | 25.8 → 25.6 |
| VFX-09 | 103.3 → 103.5 | 27.4 → 28.2 | 11.4 → 7.2 | 1331 → 1299 | 58 → 58 | 27.8 → 26.4 |
| VFX-10 | 103.0 → 103.0 | 30.6 → 29.6 | 11.4 → 11.6 | 1356 → 1319 | 59 → 58 | 28.5 → 27.6 |
| VFX-11 | 95.5 → 97.0 | 62.6 → 62.5 | 11.8 → 12.1 | 1379 → 1392 | 61 → 62 | 35.4 → 35.1 |

Der Motor belegt in allen Rennszenen **einen Kern** (95 bis 103 %): das Spiel ist hauptthread-gebunden. Die GPU-Engine-Zeit der Radeon ist in keinem Szenario höher als vorher (der Unterschied liegt bei höchstens 3,1 Prozentpunkten, überwiegend niedriger). Takt und Temperatur sind in beiden Armen gleich (CPU-Takt ±65 MHz, GPU ±1 °C, Leistung ±2 W). Eine Drosselung ist nicht belegt (`NOT MEASURED`: kein Verlauf je Sekunde des Takts im Fenster).

## 8. Die Regression von Iron Chorus (VFX-01)

### 8.1 Gebündelt über alle Serien

`tools/vfx_baseline.py pool`: alle Paare (Vorher und Nachher derselben Wiederholung derselben Serie) der Serien 1, 2, 3, 4, 6, 7 und 8, `performance/pool-VFX-01-before-after.json`.

| Maß | Paare | Median der Differenz | 95-%-Intervall | Nachher langsamer |
|---|---|---|---|---|
| Median-Frametime | 31 (7 Serien) | **+7,4 %** | +6,2 bis +11,6 % | 28 von 31 |
| P99 | 31 (7 Serien) | **+9,4 %** | +5,6 bis +16,7 % | 29 von 31 |

Die Warnschwelle des Pakets für den Median (5 %) ist **überschritten, auch an der unteren Intervallgrenze**; für die P99 (10 %) liegt der Median knapp darunter, die Obergrenze des Intervalls darüber. In jeder der sieben Serien ist das Nachher-Bild im Mittel langsamer (Differenz der Mediane der Arme: +6,2; +8,4; +10,5; +8,1; +19,2; +14,7; +6,1 %).

### 8.2 Bisektion über die Commits (Iron Chorus, 1280×800, 4 Läufe je Stand, gepaart zum Vorher-Stand derselben Serie)

Die Zwischenstände sind `git archive` des jeweiligen Commits, mit demselben Benchmark-Modul und derselben Engine gebaut (`tools/vfx_baseline.py arms --arms before,at_<sha>,…`).

| Stand | Paket (Commit) | Median ms | gepaart gegen Vorher | Serie |
|---|---|---|---|---|
| Vorher | `f4e953f` (Baseline) | 11,94 | 0 | 7 |
| AP-06 | `b8f7dbf` (Ereignisprofile, Cue-Gate) | 11,85 | −0,3 % | 7 |
| AP-07 | `09c8f1f` (Reifenrauch folgt dem Rutschen) | 11,93 | +0,7 % | 7 |
| AP-08 | `575dea3` (Untergrund, Staub, Schulterdeck) | 12,35 | **+7,1 %** | 7 (Serie 6: +8,7 %) |
| AP-09 | `e7a1e0b` (Kontaktfunken) | 11,13 | +4,3 % | 6 |
| AP-10 | `fdb30f4` (Absprung-Tritt, Landepuff) | 12,22 | +0,8 % | 7 |
| AP-12 | `744438c` (Iron-Chorus-Arena) | 13,02 | **+10,4 %** | 7 |
| AP-14 | `65c423f` (Cathedral, Tiefe) | 11,88 | +10,9 % | 6 |
| AP-17 | `6f3faf4` (Publikum nach Gruppen) | 13,18 | +12,2 % | 7 (Serie 6: +9,3 %) |
| AP-18 | `aff9723` (Bühnenlicht, Fahnen) | 13,53 | +15,2 % | 7 |
| AP-19 | `d6607c4` (Sichtbarkeits-LOD) | 13,08 | +13,8 % | 7 |
| Nachher | `0f7c292` + Benchmark-Modul | 13,69 | **+14,7 %** | 7 (Serie 6: +16,2 %) |

**Lesen:** Bis AP-07 steigt nichts (−0,3 / +0,7 %); die **erste reproduzierbare Stufe liegt bei AP-08** (+7,1 und +8,7 % in zwei Serien), die nächste zwischen AP-10 und AP-12 (+0,8 → +10,4 %), danach bleibt der Stand bei +10 bis +15 %. Die Treppe ist nicht monoton (AP-08 +7,1, AP-10 +0,8, AP-12 +10,4): jeder Stand hat nur vier Läufe mit einer Spanne von 10 bis 15 %, **eine Einzelstufe unter etwa 5 Prozentpunkten ist nicht belegt**. AP-19 (LOD) liegt 1,4 Punkte unter AP-18, innerhalb des Rauschens; ein Gewinn durch AP-19 ist **nicht** nachgewiesen. AP-20 und AP-21 (Adapter, Werkzeuge) liegen zusammen +0,9 Punkte über AP-19, ebenfalls im Rauschen; der Adapter kostet in der Lua-Messung 0,4 bis 5 % von `life.step` (≈ 1 bis 6 µs).

### 8.3 A/B-Effektvarianten (gleicher Nachher-Baum, eine Gruppe aus; Differenz gepaart zum Nachher-Lauf derselben Wiederholung)

Über die Entwicklungsschalter des Spiels (in einer Release-Fassung ohne Wirkung): `racing.cap_fx_arena_off=1` (Atmosphäre AP-12 bis AP-17: Arena-Schwall, Publikumsgruppen, Dampf- und Ascheschwaden, Schwebeglut, Lichtinseln), `racing.cap_stage_off=1` (AP-18: Durchfahrts-Schwall und Fahnenflattern), `racing.cap_lod_hard=1` (die harte Kante der Requisiten statt des weichen Bandes von AP-19), `racing.quality_override=<Gruppe>=0`.

| Variante | Serie 3 (Fremdlast hoch) | Serie 4 | Serie 8 | Lesen |
|---|---|---|---|---|
| `no_arena` | −0,1 % (4) | | | kein Einfluss |
| `no_stage` | +4,7 % (3) | | | kein Einfluss (langsamer, nicht schneller) |
| `lod_hard` | +3,2 % (4) | | | kein Einfluss (die weiche Kante kostet nicht mehr) |
| `no_crowd` | −0,4 % (4) | | | kein Einfluss |
| `no_particles` (Startrauch, Konfetti, Dichte von Reifenrauch und Gischt) | | −3,0 % (5) | | im Rauschen |
| `no_sparks` | | −8,5 % (5) | | im Rauschen (A/A-Spanne bis ±9 %) |
| `no_smoke` (Rauchquellen von `fx.lua`) | | −14,3 % (5) | | größter Einzelwert, **entfernt auch Rauch, den es schon vorher gab** |
| **`no_fx`** (Rauch, Funken, Partikel zusammen) | −8,9 % (4) | −14,8 % (5) | **+0,4 %** (5) | gepoolt **−5,9 %** (−10,8 bis +1,1 %), in 5 von 14 Paaren langsamer |

### 8.4 Das Kontrollexperiment (Serie 8)

`no_fx` des Nachher-Baums nimmt auch weg, was der Vorher-Stand schon hatte; ein „erholt sich“ beweist deshalb nicht, dass die **Regression** in den drei Gruppen liegt. Die Kontrolle ist der Vorher-Baum mit denselben drei Gruppen aus (`before_no_fx`):

| Vergleich (5 gepaarte Läufe, eine Serie) | Median | 95-%-Intervall | langsamer |
|---|---|---|---|
| `before_no_fx` → `no_fx` (beide ohne die drei Gruppen) | **+12,9 %** | −0,5 bis +14,8 % | 4 von 5 |
| P99 derselben Paare | +14,7 % | +0,4 bis +23,8 % | 5 von 5 |
| Nachher → `no_fx` in derselben Serie | +0,4 % | | |

Mit den drei Gruppen aus ist der Nachher-Baum **weiterhin langsamer** als der Vorher-Baum mit den Gruppen aus. In dieser einen Serie liegt die Regression also **nicht (nur) in Rauch, Funken und Partikeln**; in den Serien 3 und 4 erholte sich `no_fx` dagegen. Beides zusammen: die Gruppen-Zuordnung ist **nicht belegt**.

### 8.5 Der Profiler der Engine (Serie „iso“: 3 Läufe je Seite, vier Bilder je Lauf bei den Rennsekunden 10, 14, 18, 22; 12 Bilder je Seite)

| Zähler der Engine (Maximum) | Vorher | Nachher |
|---|---|---|
| Draw Calls | 272 | 273 |
| Modell-Vertices | 4 909 479 | 4 942 827 (+0,7 %) |
| Spielobjekte | 2 025 | 2 025 |
| Model-Komponenten, Factory-Komponenten | 270, 127 | 270, 127 |
| laufende ParticleFX | 19 | 18 |
| Lua-Speicher (`rmtp_LuaMem`, KiB) | 27 141 | 31 067 (+3,9 MiB) |

| Skope (Median der 12 Bilder, ms) | Vorher | Nachher | Differenz |
|---|---|---|---|
| `update` des Spielskripts (`bootstrap.script`) | 1,144 | 1,506 | **+0,362** |
| `update` des Render-Skripts | 0,462 | 0,528 | +0,066 |
| `update` des HUD (Sprint 2) | 0,337 | 0,410 | +0,073 |
| `DrawRenderList` | 2,201 | 2,705 | **+0,504** |
| `modelc` | 0,385 | 0,447 | +0,062 |
| `particlefxc` | 0,158 | 0,132 | −0,026 |
| `fixed_update` (nur Bilder mit einem Festschritt) | 6,206 (6 von 12 Bildern) | 4,492 (9 von 12) | −1,714 |

**Messartefakt:** `Step` und die Summe der Skripte stiegen um 2,5 ms; das kommt vom Festschritt (`fixed_update`, 60 Hz): in 6 der 12 Vorher-Bilder lief keiner, in nur 3 der 12 Nachher-Bilder lief keiner. Ohne die Bilder ohne Festschritt ist das Nachher-Bild bei `fixed_update` **schneller**. Die Zahlen sind mit 12 Bildern je Seite nur eine **Richtung** (Streuung je Lauf ±0,5 ms), kein Beleg: **`DrawRenderList` (+0,5 ms) und das Spielskript (+0,36 ms)** sind die zwei Skope, die wachsen; die HUD-Skripte (+0,07 ms) sind Sprint 2.

### 8.6 Lua-Mikro-Messungen (ohne Engine, Lua 5.4 des Testläufers = **Obergrenze**, LuaJIT ist schneller; Median von 5 Läufen, 3 Wiederholungen der ganzen Messung, zwölf Karts, µs je Bild)

| Messung (`tools/vfx_surface_bench.lua f4e953f`, `vfx_lod_bench.lua`) | Vorher | Nachher | Faktor |
|---|---|---|---|
| `tyres.step`, rollend auf der Strecke | 11,9 bis 13,1 | 39,6 bis 40,5 | 3,1 bis 3,4× |
| `tyres.step`, neben der Strecke (Staub) | 12,0 bis 12,2 | 59,4 bis 62,0 | 5,0× |
| `tyres.step`, sechs rutschend | 13,1 bis 13,6 | 50,6 bis 52,3 | 3,8× |
| `spray.sample`, trockene Strecke | 0,9 | 7,7 bis 8,1 | 8,3 bis 8,9× |
| `spray.sample`, nasse Strecke, zwölf spritzend | 12,8 bis 13,6 | 34,9 bis 35,5 | 2,6 bis 2,8× |
| `spray.sample`, Schnee | 17,2 bis 17,4 | 38,8 bis 40,0 | 2,2 bis 2,3× |
| `life.step` Iron Chorus (113 Einträge) | 182,4 bis 186,3 | 209,8 bis 212,7 | +15 % (+28 µs) |
| `life.step` Razorline / Cathedral / Thunderforge / Frostfire | 155 / 169 / 97 / 121 | 178 / 197 / 118 / 141 | +15 / +16 / +22 / +16 % |
| neu, je Bild (Größenordnung): `cheer.step` 0,8; `fx.step` 0,8 (je Auswertung 17 bis 22 alle 0,35 s); `crowd.step` 1,2; `hits.relevance` 4,1; `strikes.step` 0,15; Funken-Pool voll (nur bei Funken) 48 | – | – | – |

**Zusammen** sind die Lua-Mehrkosten je Bild auf Iron Chorus (trocken, rollend) etwa **70 µs** (Reifen +28, Gischt +7, `life.step` +28, Rest +7), auf nasser Strecke etwa 85 µs. Das sind **weniger als ein Zehntel** der gemessenen Median-Verschiebung (≈ 0,9 ms): **der zusätzliche Lua-Code erklärt die Regression nicht.** (Die Messung nimmt die Zahlen von `tools/vfx_surface_bench.lua`, die die Kosten je Schritt gegen `f4e953f` stellt; Lua-Speicher +3,9 MiB.)

### 8.7 Fazit und Blocker

* **Nachgewiesen:** Iron Chorus ist im Referenzszenario um etwa 7 % im Median (Intervall 6 bis 12 %) langsamer als `f4e953f`; die Kosten entstehen beim Zeichnen/der Engine-Seite des Hauptthreads (`DrawRenderList`, Skript-`update`), nicht in der GPU, nicht im Speicher, nicht in der Zahl der Draw Calls, Spielobjekte oder Komponenten.
* **Ausgeschlossen als Hauptursache (jeweils unter dem Rauschen):** Arena-Atmosphäre, Bühnenlicht/Fahnen, die harte gegen die weiche LOD-Kante, das Publikum, der zusätzliche Lua-Code.
* **`BLOCKED`:** Welche Änderung die Stufen bei AP-08 und AP-12 bis AP-18 verursacht, ist mit der Frame-Zeit **nicht** aufzulösen. Gründe: (1) die A/A-Streuung liegt bei bis zu ±9 %, eine Stufe von 2 bis 3 % bräuchte etwa 40 Paare je Arm (rund 2,5 Stunden je Armpaar); (2) der Profiler lieferte mit vier Bildern je Lauf nur 12 Bilder je Seite; (3) der Rechner hat weder `perf` noch ein anderes Werkzeug für gelesene Taktzyklen je Bild, mit dem sich das Takt-Rauschen herausrechnen ließe (`which perf` leer). **Nächster Schritt (nicht Teil dieses Pakets):** ein Profiler-Lauf mit mindestens 50 Bildern je Arm für `before`, `after`, `at_575dea3` und `at_744438c`, oder `perf stat -e cycles` auf dem Engine-Prozess; die Werkzeuge dafür sind da (`tools/vfx_perf_isolate.py`, `vfx_baseline.py arms --arms at_<sha>`).

## 9. Speicher

RSS und PSS sind Sichten desselben Prozess-Speichers; **RSS zählt jede Seite voll, die der Prozess abbildet** (auch Bibliotheken, die Treiber- und GPU-Abbildungen des gemeinsamen Hauptspeichers der APU), **PSS teilt geteilte Seiten durch die Zahl der abbildenden Prozesse**; RSS − PSS ist der Teil, den der Motor nicht allein besitzt. **VRAM/GTT** sind Kategorien des Treibers für **denselben** Hauptspeicher dieser APU und werden **nie zu RSS addiert**; als „GPU-Speicher“ ist hier nur die Zahl des Treibers (`drm-memory-vram/gtt` des Prozesses) gemeint, keine Messung eines getrennten Video-Speichers.

| ID | RSS MiB V → N | Δ RSS | PSS MiB V → N | Δ PSS | geteilt (RSS − PSS) V → N | GTT MiB V → N | VRAM MiB V → N | Wachstum MiB/min V → N |
|---|---|---|---|---|---|---|---|---|
| VFX-01 | 452 → 456 | +4.4 (+1.0 %) | 409 → 410 | +0.8 | 46.7 → 46.5 | 255 → 254 | 180 → 180 | 11.0 → 11.1 |
| VFX-02 | 526 → 526 | +0.0 (+0.0 %) | 512 → 514 | +2.3 | 12.1 → 12.1 | 369 → 368 | 180 → 180 | 6.9 → 8.2 |
| VFX-03 | 340 → 342 | +2.2 (+0.7 %) | 302 → 304 | +2.5 | 37.9 → 38.5 | 137 → 136 | 180 → 180 | 11.8 → 11.8 |
| VFX-04 | 357 → 358 | +0.5 (+0.1 %) | 321 → 321 | +0.3 | 36.3 → 36.2 | 162 → 160 | 180 → 180 | 14.7 → 14.6 |
| VFX-05 | 352 → 353 | +1.0 (+0.3 %) | 340 → 341 | +1.1 | 12.7 → 12.6 | 164 → 159 | 180 → 180 | 10.7 → 9.3 |
| VFX-06 | 452 → 474 | +22.3 (+4.9 %) | 439 → 461 | +22.2 | 12.8 → 12.7 | 255 → 254 | 173 → 173 | 9.7 → 11.1 |
| VFX-07 | 352 → 353 | +0.7 (+0.2 %) | 340 → 340 | +0.8 | 12.7 → 12.6 | 163 → 159 | 173 → 173 | 9.6 → 9.9 |
| VFX-08 | 357 → 359 | +1.5 (+0.4 %) | 344 → 346 | +1.6 | 12.6 → 12.8 | 155 → 155 | 184 → 184 | 20.7 → 20.4 |
| VFX-09 | 359 → 360 | +1.1 (+0.3 %) | 346 → 348 | +1.1 | 12.7 → 12.8 | 161 → 161 | 184 → 184 | 11.4 → 11.3 |
| VFX-10 | 460 → 464 | +4.1 (+0.9 %) | 447 → 451 | +4.1 | 12.9 → 12.8 | 259 → 258 | 184 → 184 | 13.9 → 14.9 |
| VFX-11 | 433 → 435 | +1.5 (+0.3 %) | 420 → 422 | +1.7 | 12.8 → 12.6 | 254 → 253 | 180 → 180 | -5.6 → -4.5 |

* **Kein Speicherzuwachs über 5 % oder über 5 MiB/min gegenüber Vorher** in zehn Szenarien. Ausnahme **VFX-06** (Iron Chorus 720p): +22,3 MiB (+4,9 %): kein Zuwachs, sondern **zwei Zustände**: Läufe mit rund 450 und Läufe mit 474 bis 500 MiB; die zweite Gruppe kommt in **beiden** Armen vor (unter den je 13 Läufen von VFX-01 und -06 pro Seite: Vorher 494 und 500, Nachher 474 und 496); die Zahl hängt davon ab, welche Läufe in der kleinen Stichprobe von drei liegen.
* **Der Zuwachs von Nachher gegen Vorher liegt bei 0 bis 4,4 MiB** (0 bis 1 %), PSS gleich; der Lua-Speicher wächst um 3,9 MiB (Abschnitt 8.5). **Die Wachstumsrate im Fenster** (7 bis 21 MiB/min, VFX-11 −6 bis −5) ist in beiden Armen gleich und enthält den Ladeanteil: **ein Dauerzuwachs ist damit weder belegt noch ausgeschlossen** (Langzeittest ist AP-23).
* Szenen mit vielen Quellen (Razorline, 526 MiB RSS) und mit zwölf Rigs (Frostfire) bleiben unter 530 MiB; kein Limit der Engine (`game.project`) wird verletzt (die Kapazitätsprüfung `riff-capacity` im Build lief ohne Warnung).

## 10. Nachgewiesene Verbesserungen, Regressionen, Gegenmaßnahmen

**Verbesserungen in der Frame-Zeit: keine nachgewiesen.** VFX-04 (Thunderforge), -07 (Frostfire 720p) und -09 (Thunderforge `heavy_rain`) zeigen Differenzen der Mediane von −1,8 bis −4,4 %, die gepaarten Differenzen drehen jedoch das Vorzeichen (+1,5, −1,8, +5,4 %) und liegen alle im Rauschen. Der Sichtbarkeits-LOD von AP-19 senkt Iron Chorus gegenüber AP-18 um 1,4 Punkte (Rauschen). **Verbesserungen auf anderen Wegen sind in den Paketen belegt, nicht in diesem:** das Aufpoppen der Requisiten (49 bis 98 von 125 s → 0, AP-19, Bild/Größe), keine neue Last in Draw Calls, Spielobjekten und Komponenten.

| Befund | Beleg | Ausmaß |
|---|---|---|
| **R-1 Iron Chorus (VFX-01)** langsamer als `f4e953f` | 31 Paare, 7 Serien | Median **+7,4 %** (6,2 bis 11,6), P99 +9,4 % (5,6 bis 16,7), Hauptthread; GPU, Speicher, Zähler unverändert |
| R-2 Cathedral (VFX-03) | 8 Paare, 2 Serien | Median +4,5 % (0,7 bis 15,4), P99 +3,7 % (−1,5 bis 12,1): unter der Schwelle, nicht gesichert |
| R-3 Razorline (VFX-02) | 3 Paare | Median +3,9 % (2 von 3 Paaren langsamer), P99 +6,4 % (3 von 3): unter der Schwelle (**n = 3**) |
| R-4 VFX-06, -09, -10 | je 3 Paare | gepaarter Median +10,9 / +5,4 / +5,6 %: Warnung **unbestätigt** (2 von 3 Paaren) |
| alle übrigen (VFX-04, -05, -07, -08, -11) | je 3 Paare | keine Warnung |

**Gegenmaßnahmen (Vorschläge, nicht umgesetzt; Wirkung `NOT MEASURED`):**

1. **Zuerst messen, dann ändern:** Die Ursache der Stufen bei AP-08 und AP-12 bis AP-18 mit dem Profiler (≥ 50 Bilder je Arm) oder `perf stat` auf Zyklen eingrenzen (Abschnitt 8.7); eine Änderung ohne Zuordnung wäre eine pauschale Qualitätssenkung.
2. **Die Lua-Kosten senken, die messbar sind**, auch wenn sie die Regression nicht erklären: `tyres.step` (12 → 40 µs, mit Staub 60 µs) und `spray.sample` auf trockener Strecke (0,9 → 7,7 µs, obwohl nichts zu tun ist): ein früher Ausstieg ohne Gischt und ohne Schlupf würde die trockene Fahrt auf den Stand von vorher bringen. Erwartung: einige zehn µs je Bild (< 0,05 ms), also **keine** sichtbare Änderung der Frame-Zeit.
3. **Zeichnen:** `DrawRenderList` +0,5 ms und die Render-Skripte +0,07 ms deuten auf die Pässe der Rauch- und Gischtfelder (größere Vertex-Programme, mehr Konstanten, `wx_smoke.vp` +37 Zeilen, `wx_spray.vp` +26): ob ein früher Ausstieg der Pässe ohne rutschende oder spritzende Karts etwas bringt, ist **nicht gemessen** (Schalter `quality_override particles=0` setzt die Dichte nur auf den Mindestwert 0,45, schaltet den Pass nicht ab).
4. **Messverfahren:** künftige Vorher/Nachher-Messungen mit dem Radeon-only-Lader, dem gepaarten Verfahren und dem gebündelten Intervall; die Schwelle von 5 % ist nur mit ≥ 10 Paaren je Szenario tragfähig.

## 11. Tests

| Prüfung | Ergebnis |
|---|---|
| `tests/perf_benchmark.lua` (26 Prüfungen) gegen das **echte** `game/main/render_benchmark.lua` mit einer geschriebenen Bildfolge: die Felder von AP-03 bleiben und werden aus denselben Zahlen gerechnet; Zählung der Bilder über 20 / 25 / 33,4 ms, die acht langsamsten mit Rennsekunde, Median und Maximum je Sekunde, keine erfundene Rennsekunde im Menü-Fenster | **PASS** (132. Lua-Modul); Mutationsprüfung **11 von 11** gefangen (zwei Überlebende nach dem ersten Lauf wurden durch zusätzliche Prüfungen gefangen) |
| `tests/test_vfx_perf_compare.py` (22 Tests): Schwellen (5 % / 10 %, genau an der Grenze nicht, ein Rückgang nie), Median statt Mittel, „reproduzierbar“ = Bereiche überlappen nicht, nicht angenommene Läufe zählen nie, eine Seite allein wird nicht verglichen; Speicher (+5 % oder +5 MiB/min, RSS − PSS, GTT nie addiert), Spitzen-Sekunden (zwei Drittel der Läufe), je Rennsekunde, Effektvarianten gegen Nachher und Vorher, Beweis der Radeon (jede Teilbedingung), die Sonde der NVIDIA-Karte (liest nur Dateien, erkennt offene `/dev/nvidia*`), gebündelte Paare und das Bootstrap-Intervall (fester Startwert, in sich stimmig); Quelltext-Wächter (kein Schreiben von `game.project`, das Benchmark-Modul wuchs nur um Felder, die unveränderten Zeilen stehen noch) | **PASS**; Mutationsprüfung **26 von 26** gefangen (20 am Vergleich und an der Sonde, 6 an der Bündelung; vier Überlebende nach dem ersten Lauf wurden durch zusätzliche Prüfungen gefangen) |
| `./tools/validate` | **PASS**: 554 s, 140 Lua-Module (`perf_benchmark PASS: 26 checks`), 494 Lua-Dateien, 534 Python-Tests |
| `./tools/defold build` | **PASS** (0 Fehler, keine Warnung der Kapazitätsprüfung) |
| `./tools/defold smoke` | **PASS**: `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps` (Xvfb, CPU-Rasteriser, Standard-Lader; ein erster Versuch mit dem Radeon-only-Lader scheiterte an der Präsentation unter Xvfb, siehe 4.3) |

## 12. Grenzen (`NOT MEASURED` / `NOT TESTED` / `BLOCKED`)

* **Debug-Engine:** alle Zeiten sind die der Debug-Engine (Entwicklungsprofil, Remotery bereit, kein Release); Release-Zahlen `NOT MEASURED`. Vorher und Nachher teilen dieselbe Engine, der Vergleich ist davon unberührt.
* **VSync aus:** die Frame-Zeit ohne Begrenzung, nicht das Erlebnis mit VSync (das Spiel hat `vsync = 1`).
* **Auflösung:** 1280×800 und 1280×720 (VFX-06, -07); 1920×1080 und höher und das Steam-Deck-Profil sind nicht Teil des Pakets (kein Vorgriff, **keine Vorhersage** für andere Hardware).
* **Läufe je Szenario:** acht Szenarien haben je Seite nur drei Läufe; ihre Aussage ist grob (Abschnitt 6).
* **Rennverlauf:** der Seed legt das Feld fest, nicht den Verlauf; je Lauf andere Überholungen, andere Spitzenorte.
* **NVIDIA:** nicht über die Zeit abgetastet (Abschnitt 4.2); die Ursache des Treiberhängers ist ungeklärt.
* **GPU-Speicher:** keine belastbare Messung eines getrennten Video-Speichers (APU: ein gemeinsamer Hauptspeicher; nur die Treiber-Kategorien des Prozesses stehen in der Tabelle).
* **GPU-Zeit je Pass:** `NOT MEASURED` (die Engine liefert hier keinen Pass-Zähler; nur die Engine-Zeit des Prozesses aus amdgpu-fdinfo).
* **Zuordnung VFX-01 bis VFX-11:** die Quellvorlage fehlt im Repository (`BLOCKED`, wie in AP-03); die elf Szenen sind BL-P01 bis BL-P11 von AP-03 (Strecken, Auflösungen, Wetter, statisch) und decken **nicht** Rennende, Boxenstopp mit Crew, Koop oder Riff Rewind ab (`NOT CAPTURED`/`NOT TESTED` seit AP-03).
* **Ursache der Stufen:** Abschnitt 8.7 (`BLOCKED`).
* **Dauerzuwachs des Speichers** über das 60-s-Fenster: AP-23.
* **Serie 5** (Kontrolle mit dem Wirkungslosen-Schalter `noop_override`) wurde abgebrochen (6 von 10 Läufen wegen Fremdlast abgelehnt) und fließt in keine Zahl ein.

## 13. Offene Punkte und Freigaben

* **Keine Freigabe nötig:** nichts am Spiel, nichts in `game.project`; das Benchmark-Modul ist ein Entwicklungsmodul.
* **Entscheidungen für den Auftraggeber:** (a) ob die gefundene Regression von Iron Chorus (+7 %) hinzunehmen ist, bis die Ursache eingegrenzt ist (Abschnitt 8.7, etwa 1,5 bis 3 Stunden Messung); (b) ob der Treiberhänger gemeldet werden soll und ob für alle Engine-Läufe der Radeon-only-Lader gelten soll.
* **Wenn die VFX-Vorlage geliefert wird:** die Zuordnung BL-P01..11 → VFX-01..11 prüfen; die Messung ist wiederholbar (Abschnitt 14).

## 14. Dateien, Befehle, Rollback

| Datei | Art |
|---|---|
| `game/main/render_benchmark.lua` | geändert (nur Entwicklung): zusätzliche Ergebnisfelder und die Zeile `RENDER_BENCHMARK_SECONDS` |
| `tools/vfx_baseline.py` | erweitert: `ab`, `abfacts`, `arms`, `armsreport`, `compare`, `seconds`, `pool`; sichere NVIDIA-Sonde; Radeon-only-Lader |
| `tools/vfx_perf_isolate.py` | neu: Profiler-Skope und Zähler je Arm |
| `tests/perf_benchmark.lua`, `tests/test_vfx_perf_compare.py` | neu (132. Lua-Modul); `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` angepasst |
| `docs/engineering/vfx-sprint-3/09-performance.md`, `performance/` | neu: dieses Dokument, Tabellen, Rohläufe je Szenario (`ab-runs.csv`), Zusammenfassungen, Bündelungen, Bisektion, Profiler, Mikro-Messungen, `environment-ab.json` |

```sh
git archive f4e953f | tar -x -C build/ap22/before                       # der Vorher-Baum
cp game/main/render_benchmark.lua build/ap22/before/game/main/         # dasselbe Benchmark-Modul
(cd build/ap22/before && python3 tools/defold build)                   # sein Archiv (dieselbe Engine)
./tools/defold build                                                   # das Archiv des Nachher-Baums
python3 tools/vfx_baseline.py abfacts --out build/ap22/facts --before-root build/ap22/before --series build/ap22/run
systemd-inhibit --what=idle:sleep python3 tools/vfx_baseline.py ab --out build/ap22/run --before-root build/ap22/before --radeon-only --max-other-cpu 20 --quiet-threshold 30
python3 tools/vfx_baseline.py compare --out build/ap22/run --csv ab-summary.csv --json ab-summary.json --runs-csv ab-runs.csv
python3 tools/vfx_baseline.py seconds --out build/ap22/run --scenario VFX-01
python3 tools/vfx_baseline.py arms --out build/ap22/run3 --scenario VFX-01 --before-root build/ap22/before --arms before,after,no_fx,before_no_fx --reps 5 --radeon-only
python3 tools/vfx_baseline.py arms … --arms before,at_b8f7dbf,at_09c8f1f,…,after                  # Bisektion (Bäume build/ap22/tree_<sha>)
python3 tools/vfx_baseline.py pool --scenario VFX-01 --series DIR,DIR,… --a before --b after
python3 tools/vfx_perf_isolate.py run --out build/ap22/iso --before-root build/ap22/before --track iron_chorus --arms before,after --reps 3
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua f4e953f 6000     # Lua-Mikro-Messung
python3 tools/validation/run_lua.py tests/perf_benchmark.lua
```

Vor einem Messlauf: den Bildschirm nicht sperren (ein gesperrter Bildschirm drosselt das verschachtelte Fenster auf 1 Bild/s; die Läufe wurden vor und nach dem Lauf geprüft), keine fremde Last starten, keine NVIDIA-Werkzeuge (`nvidia-smi`, `vulkaninfo`) neben der Engine laufen lassen.

**Rollback.** `git revert` der Commits dieses Pakets (Werkzeuge und Tests, Benchmark-Modul, Dokumentation getrennt). Das Benchmark-Modul liefert ohne die neuen Felder dieselben Felder wie vorher; die erzeugten Rohdaten unter `build/ap22/` (ignoriert, einige GiB an Bäumen) können gelöscht werden.
