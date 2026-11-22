# Sprint 3 (Partikel-FX und lebende Strecken) — AP-03: Bildreferenzen und Sprint-3-Baseline

Stand: 2026-11-19. Paket AP-03 (Phase A, Größe M). Alle Zahlen stammen aus Läufen dieses Pakets (Rohdaten unter [`baseline/`](baseline/), Befehle am Ende) oder tragen ihre Herkunft. Was nicht gemessen oder nicht erfasst wurde, steht als `NOT MEASURED`, `NOT CAPTURED`, `NOT INVESTIGATED`, `NOT IMPLEMENTED` oder `BLOCKED`. Es wurde **kein Spielcode, kein Asset und kein `game.project` geändert**; neu sind nur das Messwerkzeug `tools/vfx_baseline.py` und Dokumente, Rohdaten und Bilder unter `docs/engineering/vfx-sprint-3/`.

## 0. Kurzfassung

* **Status PARTIAL.** Die Abnahmekriterien sind erfüllt (feste Quelle, gleiche Bedingungen, Radeon-890M-Nachweis, keine erfundenen Werte). Zwei Szenengruppen fehlen und sind benannt: die Zuordnung zu **VFX-01 bis VFX-11** (Quelle nicht übergeben, `BLOCKED`) und **Rennende sowie Boxenstopp mit Crew** (`NOT CAPTURED`, Abschnitt 8).
* **35 gültige Frame-Zeit-Läufe in 11 Szenen**, alle beim ersten Versuch akzeptiert, keiner verworfen (Abschnitt 3). Die Referenzszene (Iron Chorus, 1280×800) hat 5 Läufe, alle anderen 3.
* **60 Bildreferenzen** (5 Strecken × 12 Szenen, JPEG 1280×720) mit Manifest und SHA-256 der PNG-Originale (Abschnitt 8).
* **Streuung ist größer als die Warnschwellen.** In der Referenzszene streut die Median-Frametime um 11.6 % (Spanne durch Median), die FPS um 8.2 %, die P99 nur um 3.2 %. Die vorläufigen Schwellen (Median > +5 %, P99 > +10 %) sind für den Median nur mit mindestens 5 Läufen und Vergleich der Mediane belastbar (Abschnitt 4).
* **Wetter kostet:** Iron Chorus bei `heavy_rain` 19 % weniger FPS und 37 % höhere P99 als trocken. Frostfire Run bei `heavy_snow` 4 % weniger FPS (Abschnitt 4).
* **Kein Kapazitätsproblem im Ausgangsstand:** Frostfire Run mit Imani braucht 292 Model-Komponenten (310 mit zwei Boxendiensten) von 400 und 137 Factory-Komponenten von 256; die Engine-Zähler im Lauf stimmen mit dem Modell von `riff-capacity` überein ([`baseline/capacity-overview.md`](baseline/capacity-overview.md)).

## 1. Quellstand und Messbedingungen

| Punkt | Wert |
|---|---|
| Quellcommit | Spielcode und `game.project` = **`f4e953f`** (unverändert seit dem Sprint-2-Squash; `git diff f4e953f HEAD -- game game.project assets tests` ist leer). Messwerkzeug: Commit `230e8d5` plus die in diesem Paket nachgetragenen Korrekturen (Abschnitt 9); die endgültige Fassung steht im Abschlusscommit dieses Pakets |
| Archiv, Engine | frisch gebaut am 2026-11-19 06:05 aus sauberem Baum (`./tools/defold build`, exit 0, 68 s). `game.arcd` SHA-256 `2dbc5e449c8567a3…`, `dmengine` (debug) `8860ed5b44795e03…`, `game.project` SHA-256 `ce8129984f02d4da…` (identisch mit `HEAD`) |
| Defold | **1.14.1** (`ee283d4`), `bob.jar` geprüft (AP-01) |
| Render-API, GPU | **Vulkan**, **AMD Radeon 890M Graphics (RADV STRIX1)**, Mesa 26.2.7, Vulkan 1.4.354 (Engine-Log jeder der 35 Läufe). Die RTX 5070 Laptop (Vulkan 1.4.357) ist zusätzlich vorhanden und rechnete nicht (Abschnitt 2) |
| System | Fedora 44, Kernel 7.3.4, Wayland-Sitzung; CPU `powersave`, EPP `power`, `scaling_max_freq` 2,0 GHz (Benutzereinstellung, nicht verändert; gemessener Mittelwert 1,2 bis 1,3 GHz, Abschnitt 4) |
| Anzeige | privates verschachteltes Xwayland (kein Desktop-Scaling), Wurzelfenster 1280×800; Fenster 1280×800 bzw. 1280×720, die tatsächliche Renderauflösung steht in jedem Lauf (`width`/`height`) und stimmt mit der angeforderten überein |
| VSync, Frame-Limit | in den Zeitmessungen **aus / 0** (`display.vsync=0`, `racing.vsync=0`, `racing.frame_limit=0` aus `tools/render_audit/benchmark.py`). `game.project` selbst hat `vsync = 1`, `swap_interval = 1` und wurde nicht verändert; die Werte sind Laufzeit-Konfiguration einer Debug-Engine, **kein** `game.project`-Override |
| Qualität | Stufe HIGH, dynamische Auflösung AUS, Render-Scale 1 |
| Feld, Fahrer, Seed | 12 Fahrer (alle zwölf Fahrer/Kart-Paare, darunter Imani Reed), Schwierigkeit Headliner, **`racing.race_seed=731`** in jedem Lauf (Autoplay-Fahrhilfe steuert den Menschen) |
| Wetter | „trocken“ = Wettersystem aus (siehe Abschnitt 4: auf Thunderforge und Frostfire Run läuft dann der CPU-Niederschlag des Streckenprofils); Wetterszenen mit `racing.weather_preset=heavy_rain` bzw. `heavy_snow` |
| Phasen | **30 s Aufwärmen, danach 60 s Messfenster** ab Rennbeginn; das statische Szenario 3 s und 30 s. Eine frische Engine je Lauf, immer nur eine Engine, jede im privaten Netzwerk-Namensraum |
| Ruhegate | vor jedem Lauf: keine fremde Engine, Bob oder `tools/validate`; Rechnerlast < 15 %; ein Lauf zählt nur bei fremder CPU-Last ≤ 8 %, ohne fremde Engine und mit nicht gesperrtem Bildschirm vor und nach dem Lauf. Höchste gemessene fremde CPU-Last: 4,3 % |
| Sperrschutz | `systemd-inhibit --what=idle:sleep` um die ganze Messung; zusätzlich Prüfung auf Sperre (`LockedHint`, Sperr-Greeter) vor und nach jedem Lauf |

## 2. Nachweis der Radeon 890M

Je Lauf geprüft und im Rohdatensatz gespeichert (`gpu_proof` in jeder Datei unter `baseline/raw/`); ein Lauf ohne vollständigen Nachweis wird verworfen:

1. Engine-Log: `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, Gerätetyp `integrated_gpu`.
2. `hardware = hardware` (kein Software-Renderer), Backend `vulkan`.
3. **amdgpu-fdinfo des Engine-Prozesses:** `drm-engine-gfx` der Radeon (PCI `c2:00.0`) steigt im Messfenster; daraus „GPU-Engine-Zeit“ der Tabelle (24 bis 61 %). Die Engine hält mehrere DRM-Dateien offen; Engine-Zeit trägt nur der amdgpu-Client auf PCI `c2:00.0` (Radeon).
4. Vor der Serie: `nvidia-smi` zeigte 0 %, P8, 41 MiB, 5,6 W. **Während** der Läufe wurde die NVIDIA-Karte nicht gemessen (`NOT MEASURED`); der Nachweis stützt sich auf Punkt 1 bis 3.

**Hinweis zum Werkzeug (Befund):** `run-benchmark.py` bildet die GPU-Last aus der ersten und der **letzten** Sample-Zeile. Die letzte Zeile entsteht beim Abbau der Engine ohne DRM-Dateien (190 von 193 Zeilen hatten den Wert); der erste Lauf wurde deshalb zu Unrecht verworfen. `tools/vfx_baseline.py` rechnet die Last aus den Zeilen des Messfensters, die den Wert tragen (`recompute_gpu_busy`, Quelle im Rohdatensatz vermerkt).

## 3. Frame-Zeit-Baseline (Debug-Engine, Radeon 890M, Vulkan)

Median und (Min–Max) über die gültigen Läufe; Perzentile je Lauf aus allen Einzelbildern des 60-s-Fensters (RENDER_BENCHMARK), nicht aus Fenster-Medianen. CSV: [`baseline/baseline-perf.csv`](baseline/baseline-perf.csv) (eine Zeile je Lauf), Rohdaten je Lauf: [`baseline/raw/`](baseline/raw/).

| ID | Szene | n | FPS Median (Min–Max) | Median-Frametime ms | P95 ms | P99 ms | größtes Bild ms | CPU Engine (Kerne) | GPU-Engine-Zeit % | RSS MiB | PSS MiB | VRAM / GTT MiB | GPU °C max | Leistung W |
|---|---|---:|---|---|---|---|---|---:|---|---|---|---|---:|---:|
| BL-P01 | Iron Chorus dry (reference scene) | 5 | 89.74 (88.14–95.5) | 11.13 (10.3–11.59) | 17.9 (17.26–18.11) | 22.36 (22.21–22.93) | 34.2 (33.4–37.5) | 1.01 | 33.9 (32.1–35.1) | 451.5 (450.4–462.0) | 388.8 (387.8–399.3) | 180 / 255 | 59 | 25.0 |
| BL-P02 | Razorline Riot dry | 3 | 92.62 (91.65–95.0) | 10.71 (10.4–10.84) | 17.23 (17.09–17.64) | 21.53 (21.16–22.18) | 34.3 (30.8–36.0) | 1.00 | 44.5 (43.6–45.5) | 524.4 (523.2–527.3) | 461.8 (460.8–464.6) | 180 / 369 | 60 | 27.1 |
| BL-P03 | Into the Cathedral dry | 3 | 95.0 (94.39–98.66) | 10.45 (9.76–10.74) | 16.57 (16.44–16.63) | 20.11 (19.87–20.97) | 39.5 (34.6–41.2) | 1.02 | 25.0 (25.0–25.9) | 340.6 (339.5–341.3) | 277.8 (276.9–278.6) | 180 / 137 | 58 | 23.3 |
| BL-P04 | Thunderforge dry | 3 | 90.56 (86.11–98.29) | 10.92 (9.64–11.91) | 17.29 (16.52–17.93) | 21.2 (19.76–21.47) | 29.4 (28.9–35.8) | 1.02 | 25.1 (23.9–26.8) | 356.7 (356.5–356.7) | 293.9 (293.7–294.0) | 180 / 162 | 57 | 23.1 |
| BL-P05 | Frostfire Run dry, 12 drivers incl. Imani | 3 | 85.75 (85.23–92.46) | 11.26 (10.39–11.42) | 17.81 (17.23–18.59) | 21.88 (20.64–23.12) | 37.2 (33.7–39.1) | 1.02 | 25.5 (25.5–25.7) | 351.4 (351.3–351.8) | 288.8 (288.7–289.1) | 180 / 163 | 57 | 23.5 |
| BL-P06 | Iron Chorus dry 1280x720 | 3 | 110.14 (106.26–114.53) | 8.66 (8.06–9.15) | 15.48 (14.95–16.24) | 19.92 (19.61–20.95) | 33.4 (31.2–39.5) | 1.01 | 42.2 (40.7–44.0) | 451.5 (451.2–494.2) | 388.8 (388.5–431.6) | 173 / 255 | 62 | 29.0 |
| BL-P07 | Frostfire Run dry 1280x720 | 3 | 100.15 (99.79–102.21) | 9.78 (9.45–9.92) | 15.19 (15.11–15.31) | 18.69 (18.62–18.97) | 32.7 (32.0–34.4) | 1.03 | 29.7 (29.7–30.4) | 351.5 (351.3–351.8) | 288.7 (288.6–289.0) | 173 / 164 | 58 | 25.8 |
| BL-P08 | Frostfire Run heavy snow | 3 | 81.95 (79.96–83.43) | 12.05 (11.81–12.49) | 19.65 (19.43–19.89) | 24.89 (24.33–25.17) | 39.5 (33.4–40.7) | 1.03 | 29.9 (29.1–30.1) | 356.9 (356.9–363.8) | 294.3 (294.1–300.9) | 184 / 155 | 59 | 24.4 |
| BL-P09 | Thunderforge heavy rain | 3 | 98.73 (89.87–99.87) | 9.54 (9.27–11.18) | 17.72 (17.69–18.35) | 22.55 (22.24–22.61) | 37.7 (32.7–37.9) | 1.03 | 28.1 (27.6–29.6) | 359.7 (358.6–365.8) | 297.0 (295.9–302.9) | 184 / 161 | 58 | 22.6 |
| BL-P10 | Iron Chorus heavy rain | 3 | 72.59 (64.84–73.42) | 13.87 (13.48–15.4) | 23.58 (21.94–24.95) | 30.61 (29.74–31.16) | 44.5 (44.4–47.0) | 1.02 | 29.1 (27.9–32.6) | 459.1 (459.1–459.8) | 396.5 (396.3–397.0) | 184 / 259 | 58 | 21.4 |
| BL-P11 | Iron Chorus grid of 12, static (no racing) | 3 | 108.12 (104.91–111.07) | 9.21 (9.02–9.56) | 11.7 (11.53–12.11) | 14.59 (14.15–14.76) | 19.1 (17.9–19.8) | 0.93 | 60.3 (59.1–61.3) | 433.7 (433.6–434.6) | 371.1 (371.0–371.9) | 180 / 254 | 61 | 32.0 |

CPU Engine = Summe aller Threads des Engine-Prozesses (1,0 = ein Kern): **das Spiel ist hauptthread-gebunden** (≈ 1,0 Kerne in allen Rennszenen), die GPU der Radeon liegt bei 24 bis 45 % (statisch 60 %). RSS/PSS aus `/proc` des Engine-Prozesses; VRAM/GTT sind Treiberkategorien des APU-Hauptspeichers und werden **nie zu RSS addiert**. Debug-Engine: Release-Zahlen sind verschieden (`NOT MEASURED`).

Die Werte dieser Tabelle sind der **Vorher-Stand** für AP-22. Szenen und Befehle: [`baseline/scenario-protocol.md`](baseline/scenario-protocol.md).

## 4. Auswertung

**Streuung der Referenzszene (BL-P01, 5 Läufe):** fps 88.14 / 95.50 / 89.45 / 91.71 / 89.74; Median-Frametime 11.59 / 10.30 / 11.44 / 10.81 / 11.13; P95 18.00 / 17.26 / 17.90 / 17.82 / 18.11; P99 22.93 / 22.21 / 22.36 / 22.70 / 22.23; größtes Bild 33.5 / 33.4 / 34.2 / 37.5 / 37.0. Spanne durch Median: FPS 8.2 %, Median-Frametime 11.6 %, P99 3.2 %. Folgen für die Warnschwellen (Median > +5 %, P99 > +10 %): Die **P99 ist stabil** (3 % Spanne) und trägt eine 10-%-Schwelle; der **Median streut stärker als die 5-%-Schwelle** und ist nur aus Medianen mehrerer Läufe zu beurteilen (≥ 5 gepaarte Läufe, nicht Einzelläufe). Der Sprint-2-Befund „Unterschiede unter ≈ 10 % sind nicht belegt“ (`docs/engineering/ui-ux-sprint-2/10-performance.md`) gilt auch hier für die FPS.

**Wirkungen (Mediane der Läufe, jeweils B gegen A):**

* BL-P10 gegen BL-P01: FPS -19.1 % · Median-Frametime +24.6 % · P99 +36.9 %
* BL-P08 gegen BL-P05: FPS -4.4 % · Median-Frametime +7.0 % · P99 +13.8 %
* BL-P09 gegen BL-P04: FPS +9.0 % · Median-Frametime -12.6 % · P99 +6.4 %
* BL-P06 gegen BL-P01: FPS +22.7 % · Median-Frametime -22.2 % · P99 -10.9 %
* BL-P07 gegen BL-P05: FPS +16.8 % · Median-Frametime -13.1 % · P99 -14.6 %
* BL-P11 gegen BL-P01: FPS +20.5 % · Median-Frametime -17.3 % · P99 -34.7 %

* **Wetter:** `heavy_rain` auf Iron Chorus (BL-P10 gegen BL-P01) ist die teuerste gemessene Szene: −19 % FPS, P99 +37 %. Die GPU-Auslastung der Radeon sinkt dabei (29 % gegen 34 %), das Spiel bleibt hauptthread-gebunden; die Kosten entstehen also nicht in der GPU. **Die Ursache wurde nicht untersucht** (`NOT INVESTIGATED`): in Frage kommen das Wettersystem, Gischt/Spuren aller zwölf Karts und die Wetter-Shaderkonstanten.
* **„Trocken“ ist nicht „ohne Niederschlag“:** Auf **Thunderforge** und **Frostfire Run** läuft mit ausgeschaltetem Wettersystem der CPU-Niederschlag aus dem Streckenprofil (`overlay.lua`: `weather={rain=1.0}` bzw. `{snow=1.0}`). Die Profilbilder zeigen das: Frostfire trocken 5 232 und Thunderforge trocken 1 974 Partikel-Vertices (≈ 872 bzw. 329 Partikel unter der Annahme von 6 Vertices je Partikel, nicht aus der Engine belegt), Iron Chorus 0. Deshalb sind BL-P04/P05/P07 gegen BL-P08/P09 (GPU-Wetter an, CPU-Niederschlag aus) **kein** Vergleich „mit gegen ohne Wetter“, sondern „CPU-Niederschlag gegen GPU-Niederschlag“: Thunderforge +9 % FPS mit GPU-Regen, Frostfire −4 % mit GPU-Schnee. Beide Unterschiede liegen im Streubereich der Läufe (Thunderforge 13 %).
* **Auflösung:** 1280×720 gegen 1280×800 bringt auf Iron Chorus +23 % und auf Frostfire Run +17 % FPS bei höherer GPU-Auslastung (42 % gegen 34 %, 30 % gegen 26 %): Die Auflösung wirkt hier trotz Hauptthread-Bindung. (Sprint 2 hatte bei 1280×800 gegen 1280×720 mit 2 bis 3 Läufen je Größe keinen Unterschied belegt.)
* **Statische Startaufstellung (BL-P11):** 108 FPS bei **60 % GPU-Zeit** und nur 0,93 gegen 1,01 Kernen CPU: Mit zwölf sichtbaren Karts ohne Rennlogik ist die GPU der engere Teil, im Rennen der Hauptthread.
* **Speicher:** RSS-Mittel 341 bis 524 MiB (Razorline Riot am höchsten), PSS 278 bis 462 MiB. Im 60-s-Fenster steigt RSS im Median um 3 bis 21 MiB/min (statisch 0; Lade-/Aufwärmrest; BL-P08 am stärksten, 20,6 MiB/min); ein Dauerzuwachs ist damit **nicht** ausgeschlossen und gehört in AP-23 (Langzeittest). Ausreißer: BL-P06 hat einen Lauf mit 494 MiB gegen 451 MiB.
* **Takt, Wärme:** CPU-Takt im Mittel 1,21 bis 1,33 GHz (Deckel 2,0 GHz), CPU max 61 °C, GPU max 62 °C, GPU-Leistung (Median je Szene) 21 bis 32 W. Kein Hinweis auf Drosselung innerhalb der Läufe; die Reihenfolge der Läufe ist nicht umgekehrt (`NOT MEASURED`, ob frühere Läufe wärmer starteten).

## 5. Engine-Zähler (Profilbilder)

`racing.profile_dump=1`: je Lauf vier Profilbilder bei Rennzeit 10 bis 14,5 s (Rennanfang, Feld noch gebündelt), 2 Läufe je Szene, 16 Läufe, keiner mit Fehler. Median (Min–Max) über 8 Bilder. **Diese Läufe liefern keine Frame-Zeiten** (Profiler an). Rohdaten: [`baseline/profile-results.json`](baseline/profile-results.json).

| Strecke · Szene | Bilder | Draw Calls | Modell-Vertices (M) | Partikel-Vertices | ParticleFX aktiv | Model-Komp. | Factory-Komp. | Spielobjekte | Prozessspeicher MiB (Engine) |
|---|---:|---|---|---|---|---|---|---|---|
| iron_chorus · dry | 8 | 126 (123–265) | 1.81 (0.96–5.2) | 0 (0–0) | 16 (9–19) | 270 (270–270) | 127 (127–127) | 2025 (2025–2025) | 438.6 (436.5–439.9) |
| razorline_riot · dry | 8 | 152 (91–230) | 3.02 (1.34–4.69) | 0 (0–0) | 13 (9–18) | 290 (290–290) | 135 (135–135) | 2092 (2092–2092) | 518.7 (516.6–519.6) |
| cathedral_of_ash · dry | 8 | 127 (114–250) | 0.72 (0.53–1.96) | 228 (0–276) | 12 (7–12) | 283 (283–283) | 137 (137–137) | 2107 (2107–2107) | 328.9 (327.6–329.6) |
| machine_reign · dry | 8 | 180 (100–246) | 1.41 (0.66–2.07) | 1974 (1932–1998) | 3 (3–3) | 278 (278–278) | 140 (140–140) | 1821 (1821–1821) | 343.2 (341.2–344.1) |
| frostfire_run · dry | 8 | 131 (117–240) | 0.8 (0.51–1.64) | 5232 (5220–5262) | 2 (2–3) | 292 (292–292) | 137 (137–137) | 2119 (2119–2119) | 339.1 (338.2–340.4) |
| frostfire_run · heavy_snow | 8 | 132 (120–243) | 0.86 (0.57–1.7) | n/a | 0 (0–0) | 292 (292–292) | 137 (137–137) | 2115 (2115–2115) | 340.0 (338.7–341.2) |
| machine_reign · heavy_rain | 8 | 166 (102–243) | 1.21 (0.63–1.97) | 0 (0–0) | 1 (1–1) | 278 (278–278) | 140 (140–140) | 1817 (1817–1817) | 344.6 (340.9–346.1) |
| iron_chorus · heavy_rain | 8 | 136 (118–251) | 2.59 (1.34–4.87) | 0 (0–60) | 15 (13–21) | 270 (270–270) | 127 (127–127) | 2025 (2025–2025) | 442.0 (439.7–443.7) |

* **Komponentenzähler = Capacity-Modell:** Model-Komponenten (270 / 290 / 283 / 278 / 292) und Factory-Komponenten (127 / 135 / 137 / 140 / 137) stimmen in allen fünf Strecken **exakt** mit `riff-capacity` überein (Rennstart, ohne Boxendienste). Spielobjekte liegen 2 bis 6 über dem Modell (2 025 gegen 2 023 usw.; Ursache nicht aufgeklärt).
* **Partikel:** `rmtp_ParticlesAlive` blieb in **allen 64 Bildern 0**, obwohl `rmtp_ParticleVertexCount` ungleich 0 war: **der Zähler ist hier nicht verwendbar** (`NOT MEASURED`). Als Näherung dient `ParticleVertexCount / 6`. `rmtp_ParticleFx` ist die Zahl der gerade spielenden ParticleFX-Komponenten (Iron Chorus 9 bis 19), nicht die der angelegten (Capacity-Modell: 87).
* **Draw Calls:** 91 bis 265 je Bild (Medianen 126 bis 180); in den vier Bildern eines Laufs streuen sie stark mit der Kameraposition. Modell-Vertices 0,5 bis 5,2 Mio. je Bild.
* **Emitterzahl:** die Engine bietet **keinen** Emitterzähler; `NOT MEASURED` (nur die Rechnung 52 + 12 aus AP-01/02 und die Zähler oben).
* **Einschränkung:** Es sind Momentaufnahmen am Rennanfang. Spitzenwerte der Partikel auf dem Streckenverlauf sind **nicht** erfasst.

## 6. Ladezeit

Zeit von der Prozess-Erzeugung (inklusive privatem Xwayland, ≈ 0,2 s) bis zu den Ereignissen `phase=countdown` (Rennwelt gebaut) und `phase=racing` (Countdown ≈ 3 s). 3 Starts je Strecke, `racing.devtools=1`. Rohdaten: [`baseline/loadtime-results.json`](baseline/loadtime-results.json).

| Strecke | Starts | bis Rennwelt gebaut (`phase=countdown`) s | bis `phase=racing` s |
|---|---:|---|---|
| iron_chorus | 3 | 3.00 (2.97–3.02) | 5.97 (5.95–5.98) |
| razorline_riot | 3 | 4.03 (3.99–4.09) | 7.01 (6.97–7.07) |
| cathedral_of_ash | 3 | 2.09 (2.05–2.09) | 5.05 (5.01–5.06) |
| machine_reign | 3 | 2.27 (2.15–2.27) | 5.24 (5.12–5.24) |
| frostfire_run | 3 | 2.23 (2.20–2.23) | 5.20 (5.17–5.21) |

Die Werte sind auf 0,1 s reproduzierbar. Sie gelten für die Debug-Engine im Rennstart (`racing.boot_mode=race`), **nicht** für den Weg durch Menüs oder für ein Release.

## 7. Kapazitäten (nur gelesen)

Vollständig in [`baseline/capacity-overview.md`](baseline/capacity-overview.md): tatsächliche Werte aus `game.project`, Modell von `riff-capacity` (unverändert gelesen, kein `measure`, kein Override), Engine-Zähler aus Abschnitt 5, Anteil von Imani Reed. Kurz: Der engste Wert ist `model.max_count` mit **310 von 400 (77,5 %) auf Frostfire Run** bei zwei Boxendiensten; die Warnschwelle (80 %) liegt bei 320. Alle Limits sind unverändert.

## 8. Bildreferenzen

60 JPEG (1280×720, Qualität 90, 16 MB gesamt) unter [`baseline/images/`](baseline/images/), Manifest mit Konfiguration, Rennzeit je Bild und SHA-256 der **PNG-Originale** (unter `build/vfx-baseline/ap03/stills/`, ignoriert): [`baseline/images/manifest.json`](baseline/images/manifest.json). Alle Bilder zeigen die normale Spiel-HUD (Seed 731, Headliner, Mensch = Mika Blaze auf dem Hard Rock Kart, Autoplay).

| Szene | Iron Chorus | Razorline Riot | Into the Cathedral | Thunderforge | Frostfire Run |
|---|---|---|---|---|---|
| Startaufstellung (Countdown) | [Bild](baseline/images/iron_chorus/iron_chorus_grid.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_grid.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_grid.jpg) | [Bild](baseline/images/machine_reign/machine_reign_grid.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_grid.jpg) |
| Start (Rennbeginn) | [Bild](baseline/images/iron_chorus/iron_chorus_launch.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_launch.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_launch.jpg) | [Bild](baseline/images/machine_reign/machine_reign_launch.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_launch.jpg) |
| normale Fahrt (20 s) | [Bild](baseline/images/iron_chorus/iron_chorus_drive.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_drive.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_drive.jpg) | [Bild](baseline/images/machine_reign/machine_reign_drive.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_drive.jpg) |
| Drift | [Bild](baseline/images/iron_chorus/iron_chorus_drift.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_drift.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_drift.jpg) | [Bild](baseline/images/machine_reign/machine_reign_drift.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_drift.jpg) |
| Sprung | [Bild](baseline/images/iron_chorus/iron_chorus_jump.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_jump.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_jump.jpg) | [Bild](baseline/images/machine_reign/machine_reign_jump.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_jump.jpg) |
| Landung | [Bild](baseline/images/iron_chorus/iron_chorus_landing.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_landing.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_landing.jpg) | [Bild](baseline/images/machine_reign/machine_reign_landing.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_landing.jpg) |
| Wetter, Verfolger | [Bild](baseline/images/iron_chorus/iron_chorus_weather_chase.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_weather_chase.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_weather_chase.jpg) | [Bild](baseline/images/machine_reign/machine_reign_weather_chase.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_weather_chase.jpg) |
| Wetter, flache Kamera | [Bild](baseline/images/iron_chorus/iron_chorus_weather_low.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_weather_low.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_weather_low.jpg) | [Bild](baseline/images/machine_reign/machine_reign_weather_low.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_weather_low.jpg) |
| Ziellinie | [Bild](baseline/images/iron_chorus/iron_chorus_finish_line.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_finish_line.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_finish_line.jpg) | [Bild](baseline/images/machine_reign/machine_reign_finish_line.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_finish_line.jpg) |
| Zuschauer | [Bild](baseline/images/iron_chorus/iron_chorus_crowd.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_crowd.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_crowd.jpg) | [Bild](baseline/images/machine_reign/machine_reign_crowd.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_crowd.jpg) |
| Boxengasse | [Bild](baseline/images/iron_chorus/iron_chorus_pit_lane.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_pit_lane.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_pit_lane.jpg) | [Bild](baseline/images/machine_reign/machine_reign_pit_lane.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_pit_lane.jpg) |
| Boxengasse, hohe Kamera | [Bild](baseline/images/iron_chorus/iron_chorus_pit_lane_high.jpg) | [Bild](baseline/images/razorline_riot/razorline_riot_pit_lane_high.jpg) | [Bild](baseline/images/cathedral_of_ash/cathedral_of_ash_pit_lane_high.jpg) | [Bild](baseline/images/machine_reign/machine_reign_pit_lane_high.jpg) | [Bild](baseline/images/frostfire_run/frostfire_run_pit_lane_high.jpg) |

**Aufnahme und Grenzen (ehrlich):**

* **Start, Fahrt, Drift, Sprung, Landung** (Sitzung `dry`): ein fahrendes Feld; die Auslöser sind Ereignisse aus dem Engine-Log (`drift_start`, `jump`, `jump_landing` des Menschen) plus feste Verzögerung. Sprung und Landung kamen auf **allen fünf** Strecken innerhalb von 130 s vor.
* **Wetter** (Sitzung `weather`): stärkster erlaubter Niederschlag je Strecke: `heavy_rain` (Iron Chorus, Razorline Riot, Thunderforge), `heavy_snow` (Frostfire Run), auf **Into the Cathedral** der Zustand `rain` (das Streckenprofil erlaubt kein `heavy_rain`; ein erster Versuch mit `heavy_rain` fiel dort auf `cloudy` zurück und wurde ersetzt). Der effektive Zustand je Strecke steht im Manifest.
* **Ziellinie, Zuschauer, Boxengasse** sind **Art-Review-Starts** (`racing.review_node`, `racing.review_pit`): das Feld ist geparkt, nur der Mensch fährt. Sie zeigen den Ort, kein Rennen.
* **Zuschauer (eingeschränkt):** Der Kart startet 8 Knoten vor der Zuschauergruppe, die der Ideallinie am nächsten liegt (Kamera `high`). Deutlich zu sehen sind Zuschauer nur teilweise; auf Thunderforge und Frostfire Run füllen sie das Bild nicht. Für Vergleiche in AP-17 sind diese Bilder **Ortsreferenzen**; die Startaufstellungen (`grid`) zeigen auf Iron Chorus große Tribünen.
* **Boxengasse:** Der Kart rollt in der Gasse (Wetter aus); es ist **keine Crew und kein Service** im Bild. **Der Boxenstopp mit Crew ist `NOT CAPTURED`** (siehe unten).
* **Nicht erfasst:** das **Rennende** (Zielflagge, Ergebnisse, Podium), der **Boxenstopp mit Service**, das Streckenintro, Riff Rewind, Koop. Gründe: Boxen-Fixtures rücken laut Sprint 6 nicht über den Anfangszustand hinaus (`docs/engineering/sprint-6/03-debug-scenarios.md`), ein Stopp tritt im trockenen Headliner-Feld nicht auf; ein volles Rennen dauert mehrere Minuten je Strecke und war nicht Teil der Zeitbudgets dieses Pakets. **Kurze Aufnahmen (Video) wurden nicht erstellt** (Bilder reichen für den Vorher-Vergleich; Videos würden nicht eingecheckt).

## 9. Befunde dieses Pakets

| ID | Klasse | Befund | Beleg |
|---|---|---|---|
| B-01 | R | **Der Debug-Engine-Start bricht gelegentlich ab:** `dmengine: profiler_basic.cpp:718: ScopeEnd: Assertion 'td->m_CurrentSample != 0' failed`, Exit −6, noch vor dem ersten Spielbild. Einmal beobachtet (Start von `iron_chorus/pit`), beim Wiederholen nicht mehr. Die Rate ist nicht bestimmt (die Starts wurden nicht durchgezählt, `NOT MEASURED`). Die 35 Läufe mit `benchmark.py` (das `profiler.port=0` setzt) hatten keinen Absturz; ob das ursächlich ist, ist **nicht geprüft**. Der Runner startet Sitzungen bis zu dreimal | [`baseline/engine-start-crash-1.log`](baseline/engine-start-crash-1.log) |
| B-02 | F | Der Standard-Seed ist **zeitbasiert** (`race_options.lua:16`): Läufe ohne `racing.race_seed` haben jedes Mal ein anderes Feld und Wetter. Die BENCH-Läufe vom 2026-11-11 setzten keinen Seed; diese Baseline setzt 731 | `game/app/race_options.lua` |
| B-03 | F | `rmtp_ParticlesAlive` ist in allen Profilbildern 0 (Abschnitt 5) | `baseline/profile-results.json` |
| B-04 | F | `run-benchmark.py` verwirft zu Unrecht GPU-Last (Abschnitt 2); im Runner umgangen, die Datei selbst ist **nicht** geändert | Abschnitt 2 |
| B-05 | R | **Ein `racing.review_pit`-Start mit Autoplay fährt in die Wand** („WALL HIT“, „STUCK“, Reifenschaden); ohne Autoplay (`racing.autoplay=0`) rollt der Kart gerade. Mit `autoplay=0` läuft das **Wettersystem** (die Automatik-Sperre für Wetter greift nur bei aktivem Autoplay); deshalb setzt die Sitzung `racing.weather=off` | Sichtprüfung; `race_options.lua` `AUTOMATED` |
| B-06 | R | Wetter-Presets sind strecken-abhängig: `heavy_rain` fällt auf Into the Cathedral stillschweigend auf `cloudy` zurück | `weather.json` Profil `cathedral_of_ash` |
| B-07 | R | „Trocken“ enthält auf Thunderforge/Frostfire den CPU-Niederschlag (Abschnitt 4); das Capacity-Modell zählt dessen vier Komponenten nicht (AP-02, V-06) | Profilbilder |

Klasse F = Inkonsistenz, R = Risiko oder Messlücke.

## 10. Historische Vergleichswerte (nicht vergleichbar)

Aus `docs/engineering/defold-1.14.1/06-performance-report.md` (2026-11-11, Commit `70ed8cf`, Defold 1.14.1, Median von 3 Läufen, 1280×800, **kein Seed gesetzt** (der Standard ist zeitbasiert)). Nur als Kontext, **kein** A/B: anderer Code (seitdem Sprint 6 und UI-Sprint 2), anderer Seed, anderer Tag.

| Strecke | FPS 2026-11-11 → jetzt | Median ms | P99 ms | RSS MiB |
|---|---|---|---|---|
| Iron Chorus | 93,32 → 89,74 (−3,8 %) | 10,85 → 11,13 (+2,6 %) | 21,25 → 22,36 (+5,2 %) | 442,2 → 451,5 (+2,1 %) |
| Razorline Riot | 91,38 → 92,62 (+1,4 %) | 11,13 → 10,71 (−3,8 %) | 21,52 → 21,53 (0,0 %) | 516,8 → 524,4 (+1,5 %) |
| Into the Cathedral | 98,37 → 95,00 (−3,4 %) | 9,84 → 10,45 (+6,2 %) | 20,21 → 20,11 (−0,5 %) | 333,1 → 340,6 (+2,3 %) |
| Thunderforge | 109,62 → 90,56 (**−17,4 %**) | 8,76 → 10,92 (**+24,7 %**) | 18,03 → 21,20 (**+17,6 %**) | 347,0 → 356,7 (+2,8 %) |
| Frostfire Run | 79,59 → 85,75 (+7,7 %) | 12,30 → 11,26 (−8,5 %) | 23,65 → 21,88 (−7,5 %) | 345,0 → 351,4 (+1,9 %) |

Vier Strecken liegen im Rahmen der Streuung beider Messreihen. **Thunderforge ist 17 % langsamer** (die jetzige Streuung der drei Läufe beträgt 13 %). Die Ursache ist **nicht untersucht** (`NOT INVESTIGATED`): möglich sind Seed (731 gegen zufällig), Codeänderungen seit dem 2026-11-11 oder Messunterschiede; AP-22 sollte Thunderforge zuerst gegen den Stand `f4e953f` aus dieser Baseline vergleichen.

## 11. Offene Punkte und `NOT MEASURED`

| Punkt | Status |
|---|---|
| Zuordnung der Szenen zu **VFX-01 bis VFX-11** | **BLOCKED**: die Quellvorlage liegt weder im Repository noch im Paketordner; `BL-P01…P11` sind aus den Szenenarten der Paketvorgabe abgeleitet. AP-22 verwendet dieselben IDs oder bekommt die Vorlage |
| Rennende, Podium, Boxenstopp mit Crew, Streckenintro, Riff Rewind, Koop | `NOT CAPTURED` (Abschnitt 8) |
| Spitzen der Partikel- und Emitterzahlen auf dem Streckenverlauf | `NOT MEASURED` (Engine-Zähler nur am Rennanfang; `ParticlesAlive` unbrauchbar) |
| GPU-Takt, GPU-Last der RTX 5070 während der Läufe, Einzelbild-Pacing, Release-Engine im Rennen | `NOT MEASURED` |
| Ursache der Kosten von `heavy_rain` auf Iron Chorus und des Thunderforge-Rückgangs | `NOT INVESTIGATED` |
| Dauerzuwachs des Speichers über das 60-s-Fenster hinaus | `NOT MEASURED` (AP-23) |
| 1920×1080 und höher, Steam-Deck-Profil | nicht Teil des Pakets (kein Vorgriff) |
| `./tools/validate`, `./tools/defold smoke` | `NOT RUN` (kein Spielcode geändert) |

## 12. Reproduktion und Rollback

```sh
git checkout <Abschlusscommit dieses Pakets>   # Spielcode = f4e953f
./tools/defold build
python3 tools/vfx_baseline.py facts    --out build/vfx-baseline/ap03
python3 tools/vfx_baseline.py stills   --out build/vfx-baseline/ap03          # ≈ 25 Min
python3 tools/vfx_baseline.py profile  --out build/vfx-baseline/ap03          # ≈ 12 Min
python3 tools/vfx_baseline.py loadtime --out build/vfx-baseline/ap03          # ≈ 3 Min
systemd-inhibit --what=idle:sleep --why=baseline python3 tools/vfx_baseline.py perf --out build/vfx-baseline/ap03   # ≈ 80 Min
python3 tools/vfx_baseline.py report   --out build/vfx-baseline/ap03 --csv docs/engineering/vfx-sprint-3/baseline/baseline-perf.csv
```

Vor einem Messlauf: keinen anderen Prozess mit hoher Last starten, die Bildschirmsperre nicht auslösen, Rechnerlast prüfen (der Runner wartet auf Ruhe).

**Rollback:** Dieses Paket hat nur `tools/vfx_baseline.py`, die Dokumente und `baseline/` (Bilder, CSV, Rohdaten) hinzugefügt. Zurücknehmen: `git revert` der beiden Commits dieses Pakets. Kein Spielcode, kein Asset, kein `game.project`. Die erzeugten Rohdaten unter `build/` (ignoriert) können bleiben oder gelöscht werden.
