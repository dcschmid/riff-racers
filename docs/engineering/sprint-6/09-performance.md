# Performance-Validierung (Phase J)

Stand: 2026-11-12. Referenz-GPU: **AMD Radeon 890M** (Engine-Log: `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`; GPU-Zahlen aus den amdgpu-fdinfo-Einträgen des Engine-Prozesses selbst,
die RTX 5070 taucht nirgends auf). Debug-Engine 1.14.1, Vulkan, privates nested Xwayland 1280×720, CPU-Deckel 2,0 GHz/`powersave` (Benutzereinstellung), Fedora 44 KDE. Werkzeug: `./tools/dev perf`
(`tools/dev_lib/perf.py`, `perf_groups.py`); Rohdaten `build/dev/perf/*/perf-results.json`.

## 1. Methode und Grenzen (zuerst lesen)

* Ein Lauf = eine frische Engine, Iron Chorus, Warm-Up (12 Fahrer, 3 Runden), Seed 731, trocken, Autoplay; 15 s nach dem Rennstart einschwingen, dann ein **60-s-Fenster**.
* **Jede Gruppe wurde einmal gemessen.** Die Lauf-zu-Lauf-Streuung ist nicht bestimmt; die Gruppen A (100,8 fps) und C0 (110,1 fps) unterscheiden sich ohne plausiblen Grund um 9 % — **Unterschiede unter
  ≈ 10 % sind daher nicht belegt.** Die Aussagen unten stützen sich nur auf deutlich größere Effekte.
* Das nested Xwayland erzwingt kein vsync: das Spiel läuft hier mit ≈ 100 fps statt gedeckelt auf 60. Die absoluten fps sind nicht die Spieler-fps auf dem Desktop.
* Bildzeiten stammen aus dem Sampler im Spiel (`RR_PERF`, Wanduhr-Differenz zwischen `update()`-Aufrufen); Perzentile sind **Mediane über 5-s-Fenster**, nicht über Einzelbilder. Median-Frametime = Median der Fenster-Mediane.
* CPU = Σ(utime+stime) aller Threads des Engine-Prozesses / Fensterdauer (1,0 = ein Kern). RSS = `VmRSS`. GPU-Zeit = `drm-engine-gfx` des Prozesses; GPU-Speicher (`drm-memory-vram/gtt`) ist beim APU geteilter
  Hauptspeicher und **nie zu RSS zu addieren**.
* **NOT MEASURED:** GPU-Takt/Temperatur, Energie, Frame-Pacing-Einzelbilddaten, Mehrfachläufe/Konfidenzintervalle, Release im Rennen (siehe D).

## 2. Ergebnisse Iron Chorus (Warm-Up, 12 Fahrer)

| Gruppe | Zustand | fps | Median-Frametime | P95 | P99 | max Bild | CPU (Kerne, Main) | RSS Start→Ende MiB | GPU-gfx |
|---|---|---:|---:|---:|---:|---:|---|---|---:|
| **A0** | Debug-Engine, **keine** Tools | NOT MEASURED (kein Sampler) | – | – | – | – | 1,03 (0,96) | 443 → 445 | 32 % |
| **A** | Tools + Sampler, keine Aufnahme, kein Debugger | **100,8** | 10,4 ms | 16,7 ms | 19,7 ms | 36 ms | 1,03 (0,97) | 435 → 445 | 31,5 % |
| **B30** | native MP4-Aufnahme 30 fps angefragt (HTTP) | **68,6** | 10,0 ms | 34,3 ms | 38,6 ms | 50 ms | 0,99 (0,93) | 435 → 468 | 19,8 % |
| **B60** | native MP4-Aufnahme 60 fps angefragt | **67,4** | 10,0 ms | 36,0 ms | 40,6 ms | 55 ms | 0,99 (0,93) | 435 → 469 | 19,2 % |
| **C0** | DAP-Listener an, **kein** Client | 110,1 | 9,2 ms | 14,7 ms | 17,6 ms | 37 ms | 1,03 (0,96) | 434 → 444 | 34,4 % |
| **C1** | DAP-Client angehängt, **ohne** Breakpoint | **3,6** | **279 ms** | 291 ms | 291 ms | 335 ms | 1,03 (0,99) | 427 → 430 | 1,9 % |
| **C2** | Client + ein nie getroffener Breakpoint | Rennstart in 240 s **nicht erreicht** (`TimeoutError`) | – | – | – | – | – | – | – |

GPU-Speicher (fdinfo, Iron Chorus): VRAM 154–173 MiB, GTT 253 MiB. Prozess-CPU ist in A, A0 und C0 praktisch identisch (1,03 Kerne; der Hauptthread ist der Engpass).

**Was daraus belegt ist:**
1. **Aufnahme (B):** Die Spielschleife läuft mit aktiver Aufnahme im Schnitt ≈ 32 % langsamer (68 statt 101 fps); der Median bleibt bei ≈ 10 ms, aber P95/P99 steigen von ≈ 17/20 ms auf ≈ 34–36/39–41 ms: der
   Recorder erzeugt periodische Hänger von ≈ 25 ms im Hauptthread (kein anderer Thread nennenswert ausgelastet). Resident-Speicher wächst im 60-s-Fenster um +33 MiB (A: +10 MiB). Erzeugt werden dabei nur 9,5–9,8 effektive Bilder/s (`04-mp4-recorder.md`).
2. **Debugger (C):** Ein *vorhandener* Listener (C0) kostet nichts Messbares. Ein *angehängter* Client senkt die Rennszene auf 3,6 fps (≈ 28× langsamer, Hook auf jeder Lua-Zeile; GPU idle 1,9 %). Nach `disconnect` ist
   das Spiel binnen ≈ 10 s wieder bei 100–160 fps (Zusatzmessung `dapperf`, 22-s-Fenster: angehängt 3,5 fps → getrennt 101–130 → erneut angehängt 3,4–3,6; mit explizit leeren Breakpoint-Listen identisch).
3. **Tools allein (A vs. A0):** CPU 1,030 vs. 1,028 Kerne, RSS gleich: Dev-Tools + Sampler sind im Rahmen der Messgenauigkeit unmerklich. Das Logvolumen der Tools: A schrieb in einem ≈ 95-s-Lauf 135 `RR_*`-Zeilen / 18,3 KB
   (≈ 190 Byte/s, überwiegend `RR_PERF`/`boost_pad`); A0 keine.

## 3. Zweite Strecke: Frostfire Run (Schnee, Partikel)

| Gruppe | fps | Median | P95 | P99 | max | CPU | RSS MiB | effektive Aufnahme-fps |
|---|---:|---:|---:|---:|---:|---|---|---:|
| A | 88,3 | 10,6 ms | 15,8 ms | 20,3 ms | 32 ms | 1,04 | 341 → 359 | – |
| B30 | 69,3 | 10,6 ms | 34,0 ms | 37,2 ms | 44 ms | 1,00 | 337 → 386 | 14,6 |

Gleiches Muster (−22 % fps, P95/P99 verdoppelt, RSS-Zuwachs im Fenster +49 MiB gegen +18 MiB in A). Wetter war für diese Messung aus (`racing.weather=off`); „intensive Partikeleffekte“ (Anforderung J4-3) sind damit **nur im
Sinn der Strecken-eigenen Effekte** abgedeckt, nicht mit einem Wetterpreset.

## 4. Release (D) — nur im Menü vergleichbar

Eine Release-Engine ignoriert alle `racing.*`-Schalter und kann ohne Menüeingabe nicht in ein Rennen gestartet werden; ein Debug-Rennen und ein Release-Menü sind nicht vergleichbar. Gemessen wurde daher der
**Titel-/Intro-Bildschirm** beider Engines mit identischem Archiv (`game.arcd` 179 972 544 vs. 179 972 516 Byte):

| | CPU (Kerne) | RSS MiB | GPU-gfx | VRAM / GTT MiB |
|---|---:|---:|---:|---|
| S0 Debug-Engine | 0,021 | 150 → 153 | 0,1 % | 121,5 / 9,1 |
| D Release-Engine | 0,011 | 163 → 165 | 0,1 % | 121,5 / 10,4 |

Beide sind im Leerlauf; die Zahlen belegen nur, dass die Release-Engine keinen auffälligen Mehrverbrauch hat. **Release im Rennen: NOT MEASURED.** Die Debug-Engine ist nicht „gleich“ der Release-Engine
(7,5 MB vs. 6,0 MB Binary, Dienst und Recorder fehlen im Release).

## 5. Aufnahme-Kennzahlen (J3)

| Kennzahl | B30 Iron Chorus | B60 Iron Chorus | B30 Frostfire |
|---|---:|---:|---:|
| Aufnahmezeit | 60 s | 60 s | 60 s |
| Capture-fps (effektiv, aus der Datei) | 9,46 | 9,79 | 14,57 |
| angefragte fps | 30 | 60 | 30 |
| Dateigröße | 18,2 MB | 18,7 MB | 15,9 MB |
| Zeit bis MP4 final (nach `stop`) | 0,11 s | 0,22 s | 0,22 s |
| verlorene Bilder (Rate-Defizit gegen die Anfrage) | 68 % | 84 % | 51 % |

Die „verlorenen Bilder“ sind das Defizit gegen die angefragte Rate, kein Zähler der Engine (die Engine meldet keinen). Ob die Simulation unter Aufnahme Logikschritte verliert, wurde **nicht gemessen** (bei ≥ 45 fps reichen rechnerisch
2 feste Schritte je Bild); die Rennlogik selbst wird vom Recorder nicht verändert.
