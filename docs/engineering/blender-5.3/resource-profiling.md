# Defold-1.14.1-Resource-Profiling der fünf Strecken (Phase F2–F4)

Stand: 2026-11-11. Werkzeug: `tools/blender_upgrade/resource_profile.py`. Rohdaten: `benchmarks/blender-5.3/resource-profile/` (Summary + je Strecke), Rohlogs unter `build/blender53/resprof/` (15 Läufe, nicht versioniert).

## 1. Aktivierung — und warum `game.project` unberührt bleibt

Der Profiler ist ein **Engine-Start-Override**: `--config=resource.profile=1` (Bob-Schlüssel `profile` im Abschnitt `[resource]`, Default 0). Pro geladener Ressource schreibt die Engine auf INFO-Ebene:

```
INFO:RESOURCE: <pfad> took X ms (pre: …, read: …, create: …, post: … [n calls], queue: …, wait: …, result: OK)
```

`game.project` wurde **nicht** geändert (kein Freigabe-Bedarf); die Einstellung wirkt nur auf den gestarteten Prozess. Verschachtelte Ladevorgänge (Collection → Komponenten) meldet die Engine verschachtelt: `took` einer Collection enthält ihre Kinder und wird deshalb **nie addiert**. Rangfolge hier nach der **Selbstzeit** = pre + read + create + post (je Ressource exklusiv) und nach `took`.

## 2. Messaufbau

Gepinnter Spiel-Build (`build/blender53/S`, Daten + Extender-Engine aus demselben Bob-Lauf, Exit 0, 23,5 s Build-Tasks), privates nested Xwayland, Startkonfiguration des früheren `load-time.py` (`racing.boot_mode=race`, Autoplay, `racing.benchmark=1`, HIGH, 1280×800, Vulkan/Radeon 890M, Ton aus), **3 Läufe je Strecke** (15 Läufe, alle Exit 0), Speicher 1,5 s nach Rennstart aus `/proc/<pid>/smaps_rollup` und `fdinfo` (DRM). CPU-Obergrenze `scaling_max_freq` = 2,0 GHz, Governor `powersave` (Benutzereinstellung, nicht verändert), eine zweite Sitzung teilt die Maschine (Läufe niedrig priorisiert; Streuung dennoch ≤ 0,15 s).

## 3. Ergebnis je Strecke

| Strecke | Ressourcen | Selbstzeit Σ (ms) | Start→Rennen (s) min / med / max | RSS (MiB) | PSS (MiB) | VRAM / GTT (MiB) |
|---|---:|---:|---|---:|---:|---|
| Iron Chorus | 3425 | 2619 | 7,81 / 7,85 / 7,87 | 431,6–432,5 | 388,9–389,7 | 180,1 / 252,6–254,1 |
| Razorline Riot | 3601 | 3659 | 8,75 / 8,77 / 8,79 | 509,1–511,8 | 466,3–468,9 | 180,2 / 366,8–368,3 |
| Into the Cathedral (`cathedral_of_ash`) | 3713 | 1661 | 6,87 / 6,90 / 6,92 | 319,0–320,5 | 276,1–277,8 | 180,2 / 134,0–134,5 |
| Thunderforge (`machine_reign`) | 3224 | 1826 | 7,00 / 7,03 / 7,04 | 333,9–335,2 | 291,0–292,4 | 180,2 / 158,7–160,1 |
| Frostfire Run | 3651 | 1700 | 6,95 / 6,96 / 6,97 | 331,8–333,1 | 289,0–290,4 | 180,2 / 157,9–158,8 |

* „Start→Rennen" = vom ersten Engine-Logzeilenzeitpunkt bis `RENDER_BENCHMARK_WARMUP` (Rennen fährt); enthält die 2-s-Startphase des Rennens, nicht nur Ladezeit.
* **Speicher (G2):** RSS und PSS sind Prozess-Seiten; „VRAM/GTT" stammen aus der DRM-fdinfo des Treibers. Die Radeon 890M ist eine APU mit **geteiltem Systemspeicher** → **RSS und VRAM/GTT werden nie addiert**. Die 180,2 MiB „VRAM" sind in allen Strecken konstant (feste Allokation), GTT folgt dem Streckeninhalt. Streuung zwischen den Läufen ≤ 3 MiB.
* **Nicht gemessen:** PSS/GTT über längere Rennen (Leck-Langzeittest), GPU-Auslastung je Ressource, Menü↔Rennen-Collection-Wechsel (die Benchmark-Konfiguration bootet direkt ins Rennen; die Collection `race_<track>.collectionc` hat 1,4–2,7 s verschachtelte `took`).

## 4. Wohin die Ladezeit geht

Über alle Strecken: **Preload-Stufe (`pre`) 75–81 %** der Selbstzeit, `read` 12–15 %, `create` 7–10 %, `post` < 0,5 %.

| Kategorie (Selbstzeit ms, Anzahl) | Iron Chorus | Razorline Riot | Cathedral | Thunderforge | Frostfire |
|---|---:|---:|---:|---:|---:|
| **model data** (`.meshsetc`, `.skeletonc`) | **2136 (158)** | **3090 (165)** | **1205 (172)** | **1376 (174)** | **1248 (172)** |
| animation (`.animationsetc`) | 133 (14) | 132 (14) | 134 (14) | 135 (14) | 132 (14) |
| model (`.modelc`) | 104 (145) | 168 (152) | 57 (159) | 67 (161) | 66 (159) |
| script | 84 (416) | 96 (416) | 90 (416) | 84 (416) | 90 (416) |
| texture | 69 (15) | 78 (15) | 76 (15) | 77 (15) | 76 (15) |
| collection / goc / factory / proxy | 31 (1255) | 30 (1325) | 32 (1375) | 28 (1130) | 27 (1344) |
| physics | 19 (968) | 19 (1023) | 20 (1064) | 15 (814) | 17 (1033) |
| audio | 11 (245) | 13 (275) | 14 (275) | 12 (275) | 11 (275) |

**`.meshsetc` macht 80–84 % der gesamten Selbstzeit aus** (Iron Chorus 2111 von 2605 ms). Die Kosten sind **proportional zur Dateigröße**: über 110 Chunk-Dateien Korrelation **r = 0,987, Median 10,3 ms je MiB** (Preload = Entpacken + Parsen der Vertexdaten).

### Teuerste Ressourcen (Selbstzeit ms / `took` ms / Größe)

* **Iron Chorus:** `metal-circuit-c01_arena.meshsetc` 422 / 444 / 31,6 MiB · `c15_finale` 271 / 1809 / 27,8 MiB · `c04_canyon` 172 / 870 / 16,5 MiB · `c03_canyon` 140 / 676 / 14,0 MiB · `c14_jump` 110 / 1537 / 11,1 MiB
* **Razorline Riot:** `c01_arena` 458 / 478 / 35,8 MiB · `c14_finale` 388 / 2549 / 39,7 MiB · `c13_finale` 312 / 2157 / 31,0 MiB · `c02_alley` 270 / 732 / 26,0 MiB · `c11_ring` 167 / 1681 / 16,3 MiB
* **Into the Cathedral:** `c08_cloister` 70 / 409 / 4,8 MiB · `c01_nave` 59 / 79 / 3,8 MiB · `c03_north_transept` 58 / 179 / 4,1 MiB
* **Thunderforge:** `c01_start` 126 / 145 / 8,7 MiB · `c08_forge` 100 / 551 / 8,8 MiB · `c03_climb` 65 / 258 / 4,5 MiB
* **Frostfire Run:** `c05_split` 72 / 288 / 5,1 MiB · `c01_start` 66 / 83 / 6,5 MiB · `c14_collapse` 59 / 647 / 5,1 MiB

**Wiederholte Ressourceninitialisierung:** keine — in **keinem** der 15 Läufe wird eine Ressource mehrfach geladen (`loads_per_run > 1`: 0 je Strecke). Fehlgeschlagene Ressourcen: 0.

## 5. Priorisierte Optimierungsliste (nichts davon umgesetzt)

Alle Punkte berühren Spiel-/Streckendaten oder Ladelogik und sind deshalb **Entscheidungen für den Owner**; keine Qualitätsabsenkung wird vorgeschlagen.

| Prio | Maßnahme | Erwartete Wirkung (aus dem Kostenmodell 10,3 ms/MiB) | Risiko / Bedarf |
|---|---|---|---|
| **P1** | Größte Streckenchunks prüfen: Iron Chorus `c01_arena` (31,6), `c15_finale` (27,8); Razorline `c14_finale` (39,7), `c01_arena` (35,8), `c13_finale` (31,0), `c02_alley` (26,0). Prüfen, ob Module statt per Instanz in die Chunk-Geometrie gebacken wurden (Duplikate), ob unsichtbare Flächen (Rückseiten, verdeckte Bereiche) enthalten sind, oder ob sich Chunks in kleinere, später ladbare Einheiten teilen lassen. | Halbieren der fünf größten Iron-Chorus-Chunks (101 MiB) ≈ −0,5 s von 2,6 s Selbstzeit; Razorline (149 MiB) ≈ −0,8 s von 3,7 s | berührt Streckengeometrie/Layouts (Regel: keine Layout-Änderung) → eigener, freigegebener Auftrag mit Sichtvergleich |
| P2 | Ladevorgang vom Rennstart entkoppeln (Chunks während Countdown/Menü vorladen, `collectionproxy`-Async) — betrifft nur Reihenfolge, nicht Inhalt | senkt die wahrgenommene Wartezeit, nicht die Gesamtarbeit | Gameplay-/Lade-Code, Tests nötig |
| P3 | `.animationsetc` (14 Sets, ≈ 133 ms je Strecke, konstant) erst bei Bedarf laden (z. B. nur Fahrer der Startaufstellung) | ≈ −0,13 s | Fahrer-Presentation-Code; gering |
| P4 | Skybox-Cubemaps (6 × 18 MiB `.texturec`, ≈ 70–100 ms Σ Texturen): Texture Profile (z. B. GPU-Kompression) | Texturzeit/-speicher | **`game.project`/Profil → Freigabe**, Sichtprüfung |
| — | Draco/KTX2/Meshopt: **kein** Nutzen für Laufzeit (`gltf-defold-validation.md`) | keiner | nicht verfolgen |
| — | `create_go_bones: false` (553 Bone-Game-Objects) | Frame-CPU, nicht Ladezeit | Vorgängersprint: Skin-Sichtprüfung nötig |

### 5a. Nach der Owner-Freigabe untersucht (Abend, 2026-11-11): P1 und P2 = FR-6

**P1 — Chunks verkleinern: gemessen, nichts Beweisbares zu entfernen, nicht umgesetzt.** `tools/blender_upgrade/chunk_waste.py` (Rohdaten `benchmarks/blender-5.3/track-rebuild/chunk-waste.json`) zählt über alle **110 Chunk-GLBs** (4 863 182 Dreiecke, 10 539 111 Vertices) nur das, was sich ohne Bildänderung entfernen ließe:

| Messgröße | Wert |
|---|---|
| ungenutzte Vertices (von keinem Index referenziert) | **0** |
| entartete Dreiecke (Fläche 0) | 8 790 (0,18 % der Dreiecke) |
| exakt doppelte Dreiecke (gleiche drei Positionen, 1·10⁻⁵ m) | 2 939 (0,06 %) |
| dadurch frei werdende Vertices | 27 075 (**0,26 %**) |
| Vertex-Streams | nur `POSITION`, `NORMAL`, `COLOR_0` + Indizes (keine UVs/Tangenten, die man streichen könnte); 2,17 Vertices je Dreieck — der Exporter verschmilzt identische Vertices bereits |

Das entspräche bei 10,3 ms/MiB rund 25 ms über alle fünf Strecken zusammen (0,26 % der 9,1 s Modelldaten-Selbstzeit) und würde eine Änderung des Streckengenerators plus fünf weitere Rebuilds verlangen — **nicht verhältnismäßig, nicht umgesetzt**. Die kompilierte `.meshsetc`-Größe hängt an der Vertexzahl (Bob schreibt Float-Streams; Draco/Meshopt ändern sie nicht, siehe `gltf-defold-validation.md`), also hilft auch ein anderes GLB-Format nicht. Jede weitere Verkleinerung (verdeckte Flächen entfernen, Chunks teilen, vereinfachen) ändert Geometrie bzw. Generator, ist **nicht beweisbar verlustfrei** und bräuchte Sichtvergleich je Strecke — das verbietet die Regel „keine Streckenlayout-/Qualitätsänderung ohne Beleg“; es bleibt ein eigener Auftrag.

**P2 — Laden entkoppeln: ist bereits entkoppelt, nicht geändert.** `game/app/loader.lua` lädt die Rennszene schon per `async_load` des Collection-Proxys; im Profil entfallen 75–81 % der Selbstzeit auf die Preload-Stufe (`pre`) und nur 7–10 % auf `create`. **NOT MEASURED:** wie stark die Preload-Stufe einzelne Hauptthread-Frames tatsächlich verzögert (Frametime-Messung während des Ladens). Ein Vorladen *vor* der Streckenwahl bräuchte ein zweites gleichzeitig geladenes Proxy-Paket (der Loader hält absichtlich genau eines; ≈ 320–510 MiB RSS je Strecke) und ist ein Eingriff in Gameplay-/Lade-Code — ohne belegten Nutzen nicht umgesetzt.

## 6. Weitere 1.14.1-Funktionen (F4) — Kompatibilitäts-/Prioritätsbewertung

Die Details und die Probe-Ergebnisse stehen in `docs/engineering/defold-1.14.1/03-feature-review.md` (Vorgängersprint, mit eigenen Tests). Bewertung für dieses Projekt, **ohne Umgestaltung**:

| Funktion | Befund (Vorgängersprint + hier) | Priorität |
|---|---|---|
| Runtime-Vektor-Fonts | schärfer (+30 % Kantengradient), Glyph-Banks 114→447 KB (Vector mit Outline-Daten, 198 KB ohne; ursprünglich vertauscht berichtet, korrigiert in Paket 18), **aber** kein SDF-Rückfall, Outline/Schatten bleiben SDF; jede HUD-Szene müsste angepasst werden | niedrig — Owner-Auftrag, wenn gewünscht |
| Gain/Pan pro Play-ID | funktioniert unabhängig (A/B belegt); nützlich für räumliche Motorgeräusche | mittel — Feature für später, nicht in diesem Sprint |
| Lua-DAP-Debugging | Breakpoints in Funktion/Koroutine/GUI belegt, nur loopback, nur Debug-Engine | Entwicklerwerkzeug — nutzbar sofort |
| Desktop-MP4-Aufnahme | H.264, hier als Frame-Quelle für die Mini-Tests verwendet (zuverlässig, nur Debug-Engine) | Entwicklerwerkzeug — nutzbar |
| schnellere Transforms / statisches Modellrendering | automatisch wirksam; Vorgängersprint: Iron Chorus +7,8 % FPS, Frametimes im Rauschen | läuft bereits |
| Resource-Profiling | dieses Dokument | genutzt |
