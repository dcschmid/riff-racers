# 10 — Performance-Baseline (Umsetzungspaket 00; Sprint-2-Messungen als Teil B)

Stand: 2026-11-12/13. Baseline-Commit **`main @ 9c41263`**, Engine **Defold 1.14.1 DEBUG-Build** (`0.1.0-dev-9c41263`, `BUILD_CHANNEL dev`; `RIFF_BUILD … dirty=` steht je Lauf im Engine-Log; der Arbeitsbaum enthält nur Dokumentation).
Rechner: Fedora 44, AMD **Radeon 890M** (Vulkan, `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, iGPU), Framework-Laptop (RTX 5070 taucht in den Engine-Logs nirgends auf), CPU-Deckel 2,0 GHz (`powersave`, Benutzereinstellung).
Jede Messung nennt Rechner, Auflösung, Szene, Methode und ob sie **tatsächlich ausgeführt** wurde (`RAN`); was nicht gemessen werden konnte, steht als `NOT MEASURED` / `BLOCKED`.

## A1. Messmittel

| Größe | Werkzeug / Methode | Ausgeführt |
|---|---|---|
| Bildzeiten, FPS | In-Game-Sampler `RR_PERF` (`racing.devtools=1 racing.devtools_perf=1`): Wanduhr-Differenz zwischen `update()`-Aufrufen, 5-s-Fenster; Perzentile = Mediane über die Fenster (Werkzeug `tools/dev_lib/perf.py`, Skript `artifacts/measure/ui_baseline.py`) | siehe A6/A7 |
| CPU, Speicher, GPU | `/proc/<pid>/stat` (Ticks), RSS aus `/proc`, GPU-Zeit und VRAM/GTT aus amdgpu-fdinfo des Engine-Prozesses | siehe A6/A7 |
| GUI-Knoten | Probe-Marker `SHELL_NODES <Zustand> <n>` und `HUD_NODES <n>` (`racing.menu_probe=1`) | **RAN** (A4) |
| Draw Calls | **kein Repository-Werkzeug**; die engine-eigene Bildschirm-Profileranzeige (`@system:toggle_profile` über den Engine-Dienst) listet `DrawCalls`; Wert **von Hand aus Bildschirmfotos abgelesen** (`artifacts/drawcalls/`) | **RAN** (A5) |
| Menü-/Übergangszeiten | Tasten-Down (XTest) → erster Logmarker des Zielzustands (Logik-Latenz, **nicht** das Ende der Animation) | siehe A7 |
| Lade-/Startzeiten | Marker `SHELL_STATE INTRO`, `RACE_LOADING`, `RACE_INTRO`, `SHELL_RACE_PHASE racing` | siehe A7 |
| Build, Validierung | Wanduhr von `./tools/defold build` und `nice ./tools/validate` | **RAN** (A3) |

## A2. Wichtigste Einschränkung: Messungen sind nur bei eingeschaltetem, entsperrtem Bildschirm gültig

Beim Wiederholen von fehlgeschlagenen Probes fiel auf, dass die Engine **genau 1 Bild pro Sekunde** rechnet: `RR_PERF {"window":3,"frames":5,"span_s":5.00,"avg_ms":1000.84,"p50_ms":999.57,…,"fps":1.00}` in
`build/ui-baseline-pkg00/SMOKE/engine.log` (22:38). Zur selben Zeit war der einzige Bildschirm des Laptops aus (`/sys/class/drm/card1-eDP-1/dpms = Off`, `enabled = disabled`) und der
Bildschirmsperre-Prozess `kscreenlocker_greet` lief (seit 22:32:51). **Beobachtete Folge:** die verschachtelten Xwayland-Fenster, in denen alle Probes und Messläufe laufen, bekommen vom Compositor nur noch
einmal pro Sekunde einen Frame-Callback; Tastendrücke kürzer als ein Bild gehen verloren (`SMOKE`: `Escape` wurde nie quittiert), Menü-Tastenwiederholungen verdoppeln Schritte (`select-shots`:
eine Taste „Rechts" bewegte zwei Strecken weiter und der Test schlug in `locked_confirm` fehl: 3 von 3 Wiederholungen unter Sperre, dazu der erste Fehlschlag um 21:22, dessen Anzeigezustand unbekannt ist). **Ursache nicht isoliert bewiesen** (der Zustand wurde nicht gegengeprobt, weil der Rechner
nicht entsperrt wurde); der Zusammenhang ist beobachtet, nicht experimentell getrennt.

Konsequenzen für dieses Paket:

* Die Messketten wurden mit einer **Anzeigewache** neu gestartet: ein Schritt beginnt erst, wenn der Bildschirm 10 s lang an und entsperrt war, wird alle 2 s geprüft und bei jedem schlechten Zeitpunkt verworfen und wiederholt.
  Die Sperre wurde **nicht** unterdrückt (Sicherheit): die Kette wartet auf die Rückkehr des Benutzers.
* Werte, die **nicht** von der Bildrate abhängen, sind auch unter Sperre gültig und wurden so erhoben: GUI-Knotenzahlen, Draw Calls pro Bild, Build-/Validate-Wanduhr (ohne GUI), Skriptzählungen.
* Alle Bild-/FPS-/Latenz-/Ladezeitwerte stammen nur aus Läufen, die im Status der Kette als **gültig** (`display_bad=0`) geführt sind; verworfene Läufe fehlen in A6/A7 (sie wurden wiederholt).
* **Bestätigung durch die Messung selbst:** unter gültiger Anzeige laufen die Menü-Szenen mit **165 fps** (6,0 ms Median, 6,8–8,0 ms P99); der Monitor läuft laut `kscreen-doctor -o` mit 2560×1600 @ 165 Hz. Unter Sperre waren es 1 fps. Der Anzeigezustand wird in `artifacts/measure/display-guarded-chain.sh` geprüft (`dpms` On **und** kein `kscreenlocker_greet`-Prozess).
* Auch in der gültigen Messkette ging die Anzeige mehrfach aus: zwischen 02:22 und 05:09 (2,8 h), 07:46–09:00 (74 min) und mehrfach kurz; der Benutzer stellte gegen 07:30 die Bildschirmeinstellung um, trotzdem wurden danach noch drei Läufe verworfen (07:46, 09:23, 10:24); ob dabei der Bildschirm aus war oder die Sperre aktiv, ist nicht getrennt festgehalten (die Wache prüft beides). Jeder betroffene Lauf wurde automatisch wiederholt; die Sperre wurde nie unterdrückt.

## A3. Build und Validierung (RAN, gültig unabhängig vom Bildschirm)

| Schritt | Ergebnis | Wanduhr |
|---|---|---:|
| `./tools/defold build` | Exit 0 (Build `0.1.0-dev-9c41263`) | 29 s |
| `nice ./tools/validate` | **Exit 0**, `VALIDATION PASS: track, licenses, source hashes, 463 Lua files …`; Lua-Suite PASS (113 Module, 322 s); **394 Python-Tests OK** (100 s); Semgrep **NOT RUN** | 342 s |

Beide Läufe fanden ohne parallelen MCP-Build und ohne weiteren Engine-Lauf statt (Regel aus `AGENTS.md`).

## A4. GUI-Knoten (RAN, aus den Probe-Markern dieses Pakets; alle drei Größen identisch, wo mehrere Größen liefen)

Budget `shell.gui` und `hud.gui`: je `max_nodes: 1024`. `SHELL_NODES` ist `#view.nodes+1` je Neuaufbau (ohne `graphics_panel`); Werte = Maximum über alle Neuaufbauten des Zustands im Probe-Lauf.

| Zustand | Knoten | Größen | Probe |
|---|---:|---|---|
| INTRO | 102 | 1280×800, 1280×720, 1920×1080 | `title-shots` |
| TITLE | 111 | 3 | `title-shots` |
| MAIN_MENU | 95 | 3 | `menu-shots` |
| TRACK_SELECT | 153 | 3 | `select-shots` (Logs auch der fehlgeschlagenen Läufe) |
| DIFFICULTY | 109 | 3 | `setup-shots` |
| ASSISTS | 129 | 3 | `setup-shots` |
| SETTINGS | 270 | 3 | `shell-shots`/`setup-shots` |
| PAUSE | 76 | 3 | `shell-shots` |
| HELP | 148 | 1280×800 | `shell-shots` |
| CREDITS | 192 | 1280×800 | `shell-shots` |
| COOP_LOBBY | 180 | 1280×800 | `coop-shots` (Fehlschlag danach) |
| RESULTS (Probe-Fälle gold/silber/bronze/fail12) | 155–167 | 1280×800 (gold auch 1280×720, 1920×1080: 155) | `results-shots` |
| RACE_LOADING / RACE_INTRO | 18–19 / 8 | 3 | `shell-shots`, Rennläufe |
| `show-review` (1280×800): CHAMPIONSHIP_CEREMONY / RESULTS (Podium) / STANDINGS / CAREER / CHAMPIONSHIP_SETUP | 429 / 397 / 159 / 148 / 94 | 1280×800 | `show-review` |
| **Renn-HUD (`HUD_NODES`)** | **535** (534 + Wurzel; engine-seitig `GuiNodes 536` mit dem Template-Knoten) | 3 | `hud-shots` live |

Die Profileranzeige der Engine bestätigt den HUD-Wert unabhängig vom Marker: `GuiNodes 536`, `GuiActiveNodes 393–396`, `GuiVertexCount ≈ 2 040` im Rennen (A5). Das HUD belegt 52 % des Budgets von 1024; die Minimap allein sind 270 Knoten.
Nach dem Co-op-Aufbau (Solo-Szene deaktiviert + Co-op-Szene) sind es abgeleitet 580 – **nicht gemessen** (`HUD_COMBINED_NODES` kommt nur aus einem Co-op-Rennen, das in diesem Paket nicht lief).

## A5. Draw Calls (RAN, von Hand aus der Engine-Profileranzeige abgelesen)

Methode: DEBUG-Engine im verschachtelten Xwayland, `1280×800`, Engine-Dienst-Nachricht `@system:toggle_profile` schaltet die Bildschirm-Profileranzeige ein; ein Foto des X-Wurzelfensters wird auf den Streifen
mit `DrawCalls:` zugeschnitten und **per Auge abgelesen** (kein OCR). Draw Calls pro Bild hängen nicht von der Bildrate ab, deshalb sind diese Werte auch unter gesperrtem Bildschirm gültig.
Bilder: [`artifacts/drawcalls/`](artifacts/drawcalls/). Die Anzeige selbst zählt zu dem Bild (Auswirkung nicht getrennt).

| Szene (1280×800) | Stichproben | Draw Calls |
|---|---:|---|
| INTRO | 2 (Lauf 3) | 5 / 5 |
| TITLE (3D-Showcase dahinter) | 2 | 31 / 31 |
| MAIN_MENU | 2 | 50 / 50 |
| TRACK_SELECT (Stufe track) | 2 | 66 / 66 |
| DIFFICULTY | 2 | 47 / 47 |
| **RACE** (Iron Chorus, Warm-Up, 12 Fahrer, Seed 731, trocken, Autoplay; 10 Bilder im Abstand von ≈ 4 s ab dem GO!-Moment) | 10 | 331, 208, 208, 204, 202, 323, 200, 319, 195, 316 → **Bereich 195–331**, zwei Häufungen um ≈ 200 und ≈ 320 |

Weitere Engine-Zähler aus der Profileranzeige im Rennen (zwei Fotos): `DispatchCalls 0`, `Model 270`, `ParticleFx 17`, `GuiNodes 536`, `ModelVertexCount` 4,47–6,78 Mio. (je nach Kamerablick), `SoundSystem InstanceCount 11`.
**Nicht gemessen:** Draw Calls für Pause, Ergebnisse, Settings, Credits und bei 1280×720/1920×1080 (nur die oben aufgeführten Szenen und nur 1280×800). Warum das Rennen zwei Häufungen zeigt (≈ 200 / ≈ 320), wurde nicht untersucht.

## A6. Renn-Performance (RAN, gültig)

**Methode.** `artifacts/measure/ui_baseline.py race`: DEBUG-Engine in verschachteltem Xwayland, Fenstergröße per `racing.menu_window`, eigene Netzwerk-Namespace wie `./tools/dev perf`; Szene RACE auf der gewählten Strecke, Schwierigkeit WARM UP,
Wetter aus, `racing.autoplay=1` (die KI fährt den Spieler), `racing.race_seed=731`, 12 Fahrer; **60 s Messzeit, 11 Fenster à 5 s** (`RR_PERF`), Perzentile = Mediane über die Fenster, „max Bild" = größtes Einzelbild.
CPU aus `/proc/<pid>/stat` (Kerne = CPU-Zeit / Wanduhr), GPU-Zeit und VRAM/GTT aus amdgpu-fdinfo. Der Ausgabe-Monitor des Laptops läuft laut `kscreen-doctor -o` mit **2560×1600 @ 165 Hz**; die Spielfenster sind kleiner und liegen verschachtelt darin.
Jeder Lauf stand unter der Anzeigewache (A2): **alle 10 Läufe sind gültig** (`display_bad=0`, Anzeige an und entsperrt). Rohdaten: `artifacts/measure/data/R-*.json`.

| Lauf | Strecke | Größe | fps (Mittel) | Median | P95 | P99 | max Bild | CPU Kerne (Haupt) | RSS Start→Ende MiB | GPU busy % | VRAM / GTT MiB | loadavg vorher→nachher | Tctl °C vorher→nachher |
|---|---|---|---:|---:|---:|---:|---:|---|---|---:|---|---|---|
| R-cathedral_of_ash-1280x800 | cathedral_of_ash | 1280x800 | 102,91 | 9,52 ms | 13,60 ms | 16,86 ms | 29,5 ms | 1,053 (0,967) | 327.3 → 339.5 | 28,6 | 181,5 / 135,4 | 2.79 → 3.52 | 60.5 → 70.8 |
| R-frostfire_run-1280x800 | frostfire_run | 1280x800 | 89,75 | 11,15 ms | 15,13 ms | 18,80 ms | 28,6 ms | 1,045 (0,971) | 336.2 → 355.4 | 27,0 | 181,4 / 162,2 | 2.68 → 3.40 | 56.9 → 66.9 |
| R-iron-1280x720-a | iron_chorus | 1280x720 | 108,52 | 9,16 ms | 14,89 ms | 17,86 ms | 25,8 ms | 1,028 (0,968) | 434.2 → 445.5 | 33,2 | 174,5 / 253,6 | 0.93 → 1.77 | 53.4 → 64.1 |
| R-iron-1280x720-b | iron_chorus | 1280x720 | 117,07 | 8,14 ms | 13,48 ms | 16,67 ms | 152,6 ms | 1,000 (0,927) | 434.4 → 445.8 | 36,9 | 174,5 / 253,2 | 2.78 → 5.27 | 56.9 → 68.9 |
| R-iron-1280x800-a | iron_chorus | 1280x800 | 106,10 | 8,98 ms | 14,63 ms | 18,15 ms | 30,3 ms | 1,027 (0,965) | 436.5 → 445.1 | 33,6 | 181,4 / 253,6 | 0.77 → 1.21 | 53.6 → 64.8 |
| R-iron-1280x800-b | iron_chorus | 1280x800 | 105,69 | 9,91 ms | 15,14 ms | 19,52 ms | 171,7 ms | 1,034 (0,962) | 434.9 → 445.4 | 34,5 | 181,4 / 253,6 | 3.97 → 2.87 | 57.9 → 67.9 |
| R-iron-1280x800-c | iron_chorus | 1280x800 | 102,31 | 10,41 ms | 14,88 ms | 18,47 ms | 27,5 ms | 1,041 (0,969) | 436.6 → 445.9 | 33,8 | 181,4 / 253,4 | 4.29 → 3.79 | 57.4 → 67.0 |
| R-iron-1920x1080-a | iron_chorus | 1920x1080 | 114,52 | 8,47 ms | 14,20 ms | 18,08 ms | 25,5 ms | 1,019 (0,956) | 435.5 → 445.1 | 50,6 | 235,9 / 253,6 | 1.47 → 2.06 | 53.1 → 69.5 |
| R-machine_reign-1280x800 | machine_reign | 1280x800 | 121,57 | 7,73 ms | 12,40 ms | 15,18 ms | 24,2 ms | 1,031 (0,949) | 336.7 → 347.5 | 32,5 | 181,4 / 160,8 | 3.57 → 4.34 | 60.9 → 69.9 |
| R-razorline_riot-1280x800 | razorline_riot | 1280x800 | 96,69 | 9,91 ms | 14,35 ms | 16,60 ms | 28,0 ms | 1,049 (0,966) | 514.4 → 519.6 | 40,9 | 181,4 / 368,7 | 3.74 → 5.13 | 60.4 → 70.0 |

Gruppiert (gleiche Strecke und Größe; Spanne = Min–Max der Wiederholungsläufe):

| Strecke | Größe | n | fps Mittel (Min–Max) | Median-Frametime Mittel (Min–Max) | P99 Mittel (Min–Max) |
|---|---|---:|---|---|---|
| cathedral_of_ash | 1280x800 | 1 | 102,91 (102,91–102,91) | 9,52 (9,52–9,52) | 16,86 (16,86–16,86) |
| frostfire_run | 1280x800 | 1 | 89,75 (89,75–89,75) | 11,15 (11,15–11,15) | 18,80 (18,80–18,80) |
| iron_chorus | 1280x720 | 2 | 112,79 (108,52–117,07) | 8,65 (8,14–9,16) | 17,27 (16,67–17,86) |
| iron_chorus | 1280x800 | 3 | 104,70 (102,31–106,10) | 9,77 (8,98–10,41) | 18,71 (18,15–19,52) |
| iron_chorus | 1920x1080 | 1 | 114,52 (114,52–114,52) | 8,47 (8,47–8,47) | 18,08 (18,08–18,08) |
| machine_reign | 1280x800 | 1 | 121,57 (121,57–121,57) | 7,73 (7,73–7,73) | 15,18 (15,18–15,18) |
| razorline_riot | 1280x800 | 1 | 96,69 (96,69–96,69) | 9,91 (9,91–9,91) | 16,60 (16,60–16,60) |

**Bewertung (nur das, was die Zahlen tragen):**

* **Wiederholbarkeit.** Drei Läufe iron_chorus bei 1280×800: 102,31 / 105,69 / 106,10 fps (Spanne 3,8 fps = 3,6 % des Mittels 104,70). Zwei Läufe bei 1280×720: 108,52 / 117,07 fps (Spanne 8,6 fps = 7,6 % des Mittels 112,79).
  Bei so wenigen Läufen gilt wie in Sprint 6: **Unterschiede unter ≈ 10 % sind nicht belegt.** Bei 1920×1080 gibt es nur einen Lauf (114,52 fps), also keine Streuungsangabe.
* **Auflösung.** 1280×720, 1280×800 und 1920×1080 liegen alle innerhalb dieser ≈ 10 %-Grenze (Mittel 112,8 / 104,7 / 114,5 fps); eine Wirkung der Auflösung auf die Bildrate ist **nicht belegt**. Die GPU-Auslastung steigt dagegen erkennbar: 33,2–36,9 % (iron_chorus) bei 1280×720/800, **50,6 %** bei 1920×1080.
* **Strecken** (1280×800, je ein Lauf, iron_chorus Mittel aus drei): machine_reign 121,57, iron_chorus 104,70, cathedral_of_ash 102,91, razorline_riot 96,69, frostfire_run 89,75 fps. Die Spanne zwischen den Strecken (31,8 fps ≈ 30 %) ist größer als die gemessene Streuung der Wiederholungen,
  bleibt aber **mit einem Lauf je Strecke vorläufig**. Die Rangfolge ist nicht abgesichert.
* **Ressourcenbild.** Der Hauptthread der Engine läuft in allen 10 Läufen bei **0,93–0,97 Kernen** (gesamt 1,00–1,05 Kerne), die GPU ist nur zu 27–51 % beschäftigt, die Bildrate liegt deutlich unter dem 165-Hz-Takt des Menüs (A7).
  Das ist **mit einer Hauptthread-Grenze vereinbar**; bewiesen ist es nicht (die Skriptzeit wurde nicht profiliert, ein angehängter DAP-Client würde das Rennen ≈ 28-fach verlangsamen, siehe `AGENTS.md`).
* **Einzelbild-Spitzen.** In 8 von 10 Läufen ist das größte Einzelbild 24,2–30,3 ms; zwei Läufe zeigen **ein** Bild mit 152,6 ms (`R-iron-1280x720-b`) bzw. 171,7 ms (`R-iron-1280x800-b`). P99 bleibt dabei 16,7 bzw. 19,5 ms. Ursache **nicht untersucht** (ein Stoß pro 60 s; Treiber, Dateisystem oder anderer Prozess möglich).
* **Wärme und Takt.** CPU-Deckel 2,0 GHz (`powersave`, Benutzereinstellung), die Gehäusetemperatur (`Tctl`) steigt in jedem Lauf von 53–61 °C auf 64–71 °C. Die späteren Wiederholungsläufe sind nicht systematisch langsamer (a 106,1 → b 105,7 → c 102,3 fps); ein Wärmeeinfluss ist weder belegt noch ausgeschlossen. Lüfterdrehzahl wurde nur aufgenommen (`before`/`after` im JSON).
* **Speicher.** RSS wächst im 60-s-Lauf um 5–19 MiB (z. B. iron_chorus 436,5 → 445,1 MiB, frostfire_run 336,2 → 355,4 MiB). Ob das Wachstum weitergeht oder ein Plateau ist, wurde nicht gemessen.
* **Einordnung gegenüber Sprint 2 (Teil B):** andere Codebasis (`406a0d0`) und anderer Tag; Teil B nennt für identischen Code eine Streuung von 96,6–128,5 fps. Die hier gemessenen 89,8–121,6 fps liegen im selben Bereich; **ein Vergleich von Vorher/Nachher ist daraus nicht ableitbar.**
* Die Pausen-/Menü-Bildraten im Rennzustand stehen in A7.

## A7. Menü-Szenen, Übergangszeiten, Start und Laden (RAN, gültig)

**Methode.** `artifacts/measure/ui_baseline.py menu`: eine DEBUG-Engine je Lauf (verschachteltes Xwayland, `racing.menu_probe=1`, `racing.devtools_perf=1`, `engine.max_time_step=0.05`), eigener Speicherstand. Der Lauf geht durch INTRO → TITLE → MAIN_MENU → TRACK_SELECT → DIFFICULTY (jeweils **22 s Verweildauer** nach 1,5–2,5 s Einschwingen, vier volle 5-s-Fenster) →
SETTINGS → Rennstart → RACE (Fahrzeug steht auf dem Start, 12 Fahrer) → PAUSE. Latenz = Tasten-Down per XTest bis zum ersten Logmarker des Zielzustands (Logik-Latenz, **nicht** das Ende der Animation); Übergänge wurden 5-mal wiederholt (Messwert „n").
**Vier gültige Läufe** (alle `display_bad=0`): 1280×800 zweimal (`a2`, `b2`), 1280×720 einmal, 1920×1080 einmal. Die Läufe `M-1280x800-a` (Skriptfehler: Fokus nach Settings, behoben) und `M-1280x800-b` (Abbruch beim Intro-Überspringen, nicht isoliert) lieferten keine Werte und fehlen.
Rohdaten: `artifacts/measure/data/M-*.json`. Der INTRO-Abschnitt hat kein Messfenster (die Szene dauert 6 s, die Fenster sind 5 s), seine Zeile zeigt nur CPU/GPU-Stand.

### A7.1 Bildraten je Menü-Szene

| Lauf | Größe | Szene | Fenster (s) | fps | Median | P99 | max Bild | CPU Kerne (Haupt) | RSS MiB | GPU busy % |
|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| M-1280x720-a | 1280x720 | INTRO (first 6 s) | 0.0 | – | – ms | – ms | – ms | 0,000 (0,000) | 150.7 | 7,0 |
| M-1280x720-a | 1280x720 | TITLE (3D showcase behind the logo) | 22.0 | 165,05 | 6,04 ms | 7,10 ms | 10,1 ms | 0,470 (0,429) | 157.7 | 9,2 |
| M-1280x720-a | 1280x720 | MAIN_MENU | 22.0 | 164,87 | 6,04 ms | 7,02 ms | 11,1 ms | 0,378 (0,346) | 158.4 | 10,6 |
| M-1280x720-a | 1280x720 | TRACK_SELECT (stage track) | 22.0 | 164,94 | 6,03 ms | 7,09 ms | 9,5 ms | 0,372 (0,340) | 169.7 | 10,2 |
| M-1280x720-a | 1280x720 | DIFFICULTY | 22.0 | 165,02 | 6,03 ms | 7,21 ms | 10,8 ms | 0,451 (0,415) | 169.3 | 9,6 |
| M-1280x720-a | 1280x720 | SETTINGS | 22.0 | 165,07 | 6,03 ms | 7,16 ms | 9,6 ms | 0,488 (0,455) | 171.8 | 9,1 |
| M-1280x720-a | 1280x720 | RACE (HUD, player kart idle on the grid, 12 racers) | 22.1 | 81,93 | 12,18 ms | 20,19 ms | 26,7 ms | 1,025 (0,968) | 449.4 | 43,4 |
| M-1280x720-a | 1280x720 | PAUSE (over the paused race) | 22.1 | 115,79 | 8,52 ms | 10,55 ms | 18,6 ms | 0,972 (0,938) | 448.5 | 59,7 |
| M-1280x800-a2 | 1280x800 | INTRO (first 6 s) | 0.0 | – | – ms | – ms | – ms | 0,000 (0,000) | 150.2 | 0,0 |
| M-1280x800-a2 | 1280x800 | TITLE (3D showcase behind the logo) | 22.0 | 164,97 | 6,04 ms | 6,97 ms | 9,8 ms | 0,308 (0,276) | 157.5 | 10,1 |
| M-1280x800-a2 | 1280x800 | MAIN_MENU | 22.0 | 164,90 | 6,05 ms | 6,79 ms | 11,1 ms | 0,324 (0,294) | 158.4 | 10,9 |
| M-1280x800-a2 | 1280x800 | TRACK_SELECT (stage track) | 22.0 | 164,94 | 6,04 ms | 6,75 ms | 10,0 ms | 0,355 (0,326) | 170.1 | 10,0 |
| M-1280x800-a2 | 1280x800 | DIFFICULTY | 22.0 | 164,96 | 6,05 ms | 6,78 ms | 9,4 ms | 0,352 (0,320) | 169.7 | 10,2 |
| M-1280x800-a2 | 1280x800 | SETTINGS | 22.0 | 165,02 | 6,05 ms | 7,04 ms | 10,3 ms | 0,543 (0,510) | 172.6 | 9,6 |
| M-1280x800-a2 | 1280x800 | RACE (HUD, player kart idle on the grid, 12 racers) | 22.1 | 91,81 | 11,17 ms | 19,99 ms | 25,8 ms | 1,015 (0,965) | 449.3 | 45,8 |
| M-1280x800-a2 | 1280x800 | PAUSE (over the paused race) | 22.1 | 138,31 | 6,71 ms | 9,71 ms | 18,7 ms | 0,724 (0,696) | 449.4 | 69,1 |
| M-1280x800-b2 | 1280x800 | INTRO (first 6 s) | 0.0 | – | – ms | – ms | – ms | 0,000 (0,000) | 150.7 | 14,3 |
| M-1280x800-b2 | 1280x800 | TITLE (3D showcase behind the logo) | 22.0 | 164,90 | 6,02 ms | 8,02 ms | 13,6 ms | 0,407 (0,372) | 157.8 | 11,8 |
| M-1280x800-b2 | 1280x800 | MAIN_MENU | 22.0 | 165,10 | 6,05 ms | 7,25 ms | 12,5 ms | 0,410 (0,373) | 158.8 | 13,4 |
| M-1280x800-b2 | 1280x800 | TRACK_SELECT (stage track) | 22.0 | 165,05 | 6,05 ms | 7,90 ms | 11,7 ms | 0,619 (0,567) | 170.5 | 10,0 |
| M-1280x800-b2 | 1280x800 | DIFFICULTY | 22.0 | 165,09 | 6,05 ms | 7,56 ms | 10,4 ms | 0,470 (0,428) | 170.1 | 11,5 |
| M-1280x800-b2 | 1280x800 | SETTINGS | 22.0 | 164,91 | 6,04 ms | 7,62 ms | 12,9 ms | 0,622 (0,583) | 173.5 | 11,2 |
| M-1280x800-b2 | 1280x800 | RACE (HUD, player kart idle on the grid, 12 racers) | 22.0 | 96,07 | 10,67 ms | 16,23 ms | 19,6 ms | 1,018 (0,971) | 447.4 | 48,5 |
| M-1280x800-b2 | 1280x800 | PAUSE (over the paused race) | 22.0 | 127,09 | 7,51 ms | 9,82 ms | 18,9 ms | 0,922 (0,891) | 447.5 | 64,4 |
| M-1920x1080-a | 1920x1080 | INTRO (first 6 s) | 0.0 | – | – ms | – ms | – ms | 0,000 (0,000) | 150.4 | 7,6 |
| M-1920x1080-a | 1920x1080 | TITLE (3D showcase behind the logo) | 22.0 | 164,97 | 6,04 ms | 7,05 ms | 9,9 ms | 0,319 (0,288) | 157.3 | 15,7 |
| M-1920x1080-a | 1920x1080 | MAIN_MENU | 22.0 | 164,94 | 6,04 ms | 7,25 ms | 11,8 ms | 0,485 (0,445) | 158.2 | 17,1 |
| M-1920x1080-a | 1920x1080 | TRACK_SELECT (stage track) | 22.0 | 164,97 | 6,04 ms | 7,26 ms | 10,5 ms | 0,531 (0,491) | 170.2 | 17,2 |
| M-1920x1080-a | 1920x1080 | DIFFICULTY | 22.0 | 165,02 | 6,04 ms | 7,08 ms | 10,2 ms | 0,408 (0,375) | 169.8 | 16,7 |
| M-1920x1080-a | 1920x1080 | SETTINGS | 22.0 | 164,95 | 6,04 ms | 7,58 ms | 16,0 ms | 0,710 (0,668) | 172.9 | 17,3 |
| M-1920x1080-a | 1920x1080 | RACE (HUD, player kart idle on the grid, 12 racers) | 22.1 | 86,41 | 12,32 ms | 20,61 ms | 28,0 ms | 1,007 (0,953) | 446.6 | 55,2 |
| M-1920x1080-a | 1920x1080 | PAUSE (over the paused race) | 22.1 | 100,95 | 9,82 ms | 12,23 ms | 20,1 ms | 0,947 (0,907) | 447.3 | 66,3 |

**Lesart.**
* **Alle Menü-Szenen laufen bei 164,9–165,1 fps**, das ist der 165-Hz-Takt des Monitors (vsync); Median 6,02–6,05 ms, P99 6,75–8,02 ms, größtes Einzelbild 9,4–16,0 ms. Es gibt **keine messbare Reserve-Aussage** über 165 fps hinaus, weil vsync die Rate begrenzt. Die Szenen unterscheiden sich in fps nicht; unterscheidend sind nur CPU und GPU:
  Hauptthread 0,28–0,67 Kerne, GPU 9–17 % (bei 1920×1080 etwa 16–17 %, bei 1280×720/800 etwa 9–13 %). `SETTINGS` (270 Knoten) liegt im Hauptthread am oberen Ende (0,46–0,67 Kerne gegen 0,28–0,57 in den anderen Menü-Szenen); mit vier Läufen ist das ein Hinweis, kein belegter Unterschied.
* **RACE im Menüpfad** (Fahrzeug steht, 12 Fahrer sichtbar, HUD): **82–96 fps** (Median 10,7–12,3 ms, P99 16,2–20,6 ms), Hauptthread ≈ 0,95–0,97 Kerne, GPU 43–55 %. Das ist **niedriger** als die 102–117 fps im fahrenden Rennen auf derselben Strecke (iron_chorus, A6). Warum, wurde nicht untersucht (denkbar: alle zwölf Fahrzeuge dicht im Bild und ein anderer Kamerastandpunkt; nicht geprüft).
  Spanne der drei Läufe bei 1280×800: 91,8 / 96,1 fps (n = 2) bzw. 81,9 (1280×720) und 86,4 (1920×1080), die Streuung ist **nicht kleiner als der Unterschied**.
* **PAUSE über dem Rennen:** 101–138 fps (Median 6,7–9,8 ms), GPU 60–69 %. Das Rennbild läuft eingefroren weiter; die Streuung zwischen den Läufen (101–138 fps) ist groß und **nicht erklärt**.

### A7.2 Übergangszeiten (Tastendruck → Zielzustand im Log, ms)

| Lauf | Größe | Übergang | n | Median | P90 | Max |
|---|---|---|---:|---:|---:|---:|
| M-1280x720-a | 1280x720 | difficulty_to_track_select | 5 | 211,5 | 217,5 | 217,5 |
| M-1280x720-a | 1280x720 | focus_move_main_menu | 30 | 12,5 | 12,8 | 12,8 |
| M-1280x720-a | 1280x720 | intro_skip | 1 | 12,8 | 12,8 | 12,8 |
| M-1280x720-a | 1280x720 | main_menu_to_settings | 5 | 237,2 | 237,5 | 237,5 |
| M-1280x720-a | 1280x720 | main_menu_to_track_select | 5 | 242,5 | 698,2 | 698,2 |
| M-1280x720-a | 1280x720 | pause_to_race | 1 | 153,1 | 153,1 | 153,1 |
| M-1280x720-a | 1280x720 | race_to_pause | 1 | 21,2 | 21,2 | 21,2 |
| M-1280x720-a | 1280x720 | settings_to_main_menu | 5 | 204,0 | 211,3 | 211,3 |
| M-1280x720-a | 1280x720 | title_to_main_menu | 1 | 287,1 | 287,1 | 287,1 |
| M-1280x720-a | 1280x720 | track_select_to_difficulty | 5 | 206,0 | 208,9 | 208,9 |
| M-1280x720-a | 1280x720 | track_select_to_main_menu | 5 | 205,4 | 214,3 | 214,3 |
| M-1280x800-a2 | 1280x800 | difficulty_to_track_select | 5 | 216,4 | 217,9 | 217,9 |
| M-1280x800-a2 | 1280x800 | focus_move_main_menu | 30 | 9,7 | 12,7 | 12,8 |
| M-1280x800-a2 | 1280x800 | intro_skip | 1 | 8,7 | 8,7 | 8,7 |
| M-1280x800-a2 | 1280x800 | main_menu_to_settings | 5 | 238,6 | 242,9 | 242,9 |
| M-1280x800-a2 | 1280x800 | main_menu_to_track_select | 5 | 242,9 | 662,0 | 662,0 |
| M-1280x800-a2 | 1280x800 | pause_to_race | 1 | 158,9 | 158,9 | 158,9 |
| M-1280x800-a2 | 1280x800 | race_to_pause | 1 | 19,2 | 19,2 | 19,2 |
| M-1280x800-a2 | 1280x800 | settings_to_main_menu | 5 | 206,7 | 212,0 | 212,0 |
| M-1280x800-a2 | 1280x800 | title_to_main_menu | 1 | 289,0 | 289,0 | 289,0 |
| M-1280x800-a2 | 1280x800 | track_select_to_difficulty | 5 | 205,6 | 210,3 | 210,3 |
| M-1280x800-a2 | 1280x800 | track_select_to_main_menu | 5 | 211,0 | 211,4 | 211,4 |
| M-1280x800-b2 | 1280x800 | difficulty_to_track_select | 5 | 211,3 | 219,6 | 219,6 |
| M-1280x800-b2 | 1280x800 | focus_move_main_menu | 30 | 11,6 | 13,1 | 17,1 |
| M-1280x800-b2 | 1280x800 | intro_skip | 1 | 12,9 | 12,9 | 12,9 |
| M-1280x800-b2 | 1280x800 | main_menu_to_settings | 5 | 236,7 | 238,5 | 238,5 |
| M-1280x800-b2 | 1280x800 | main_menu_to_track_select | 5 | 241,7 | 774,7 | 774,7 |
| M-1280x800-b2 | 1280x800 | pause_to_race | 1 | 155,9 | 155,9 | 155,9 |
| M-1280x800-b2 | 1280x800 | race_to_pause | 1 | 10,5 | 10,5 | 10,5 |
| M-1280x800-b2 | 1280x800 | settings_to_main_menu | 5 | 205,6 | 211,4 | 211,4 |
| M-1280x800-b2 | 1280x800 | title_to_main_menu | 1 | 286,8 | 286,8 | 286,8 |
| M-1280x800-b2 | 1280x800 | track_select_to_difficulty | 5 | 204,5 | 212,0 | 212,0 |
| M-1280x800-b2 | 1280x800 | track_select_to_main_menu | 5 | 205,3 | 209,4 | 209,4 |
| M-1920x1080-a | 1920x1080 | difficulty_to_track_select | 5 | 212,6 | 217,6 | 217,6 |
| M-1920x1080-a | 1920x1080 | focus_move_main_menu | 30 | 10,5 | 12,8 | 13,0 |
| M-1920x1080-a | 1920x1080 | intro_skip | 1 | 11,5 | 11,5 | 11,5 |
| M-1920x1080-a | 1920x1080 | main_menu_to_settings | 5 | 235,7 | 237,5 | 237,5 |
| M-1920x1080-a | 1920x1080 | main_menu_to_track_select | 5 | 248,6 | 933,3 | 933,3 |
| M-1920x1080-a | 1920x1080 | pause_to_race | 1 | 165,0 | 165,0 | 165,0 |
| M-1920x1080-a | 1920x1080 | race_to_pause | 1 | 13,1 | 13,1 | 13,1 |
| M-1920x1080-a | 1920x1080 | settings_to_main_menu | 5 | 203,9 | 205,7 | 205,7 |
| M-1920x1080-a | 1920x1080 | title_to_main_menu | 1 | 290,0 | 290,0 | 290,0 |
| M-1920x1080-a | 1920x1080 | track_select_to_difficulty | 5 | 208,9 | 212,1 | 212,1 |
| M-1920x1080-a | 1920x1080 | track_select_to_main_menu | 5 | 206,2 | 211,4 | 211,4 |

**Lesart (Median über 5 Wiederholungen je Lauf, vier Läufe, Spannen über die Läufe).**
* **≈ 205–217 ms** für Zurück-Wege und Menü-Unterstufen (`track_select_to_difficulty` 205–209, `difficulty_to_track_select` 211–216, `track_select_to_main_menu` 205–211, `settings_to_main_menu` 204–207) und **≈ 236–239 ms** für `main_menu_to_settings`: die Werte sind mit gestalteten Übergangsdauern vereinbar (laut Code z. B. 230 ms Leave-Animation im Hauptmenü, siehe 01) und nicht mit Rechenzeit (die Bildzeit liegt bei 6 ms); die Dauern der übrigen Übergänge wurden nicht gegen den Code geprüft.
* `main_menu_to_track_select`: Median 242–249 ms, aber **ein Wert von fünf je Lauf ist deutlich länger: 662–933 ms** (die übrigen vier liegen bei ≈ 243 ms; im Lauf `M-1280x800-a2`: Minimum 242,6, Median 242,9, Maximum 662,0). Vermutlich ist das der erste Aufruf (Streckenauswahl wird beim ersten Betreten aufgebaut); die Reihenfolge der Werte wurde nicht ausgewertet. Bei 1920×1080 ist der Ausreißer mit 933 ms am größten (n = 1, Streuung nicht untersucht).
* `title_to_main_menu` 287–290 ms; `intro_skip` 8,7–12,9 ms; `focus_move_main_menu` (Pfeiltaste im Hauptmenü) **Median 9,7–12,5 ms**, größter Wert 17,1 ms.
* Im Rennen: `race_to_pause` 10,5–21,2 ms, `pause_to_race` 153–165 ms (n = 1 je Lauf).
* Die Streuung zwischen den vier Läufen ist klein (meist ≤ 10 ms im Median); ein Einfluss der Auflösung auf die Übergangszeiten ist **nicht erkennbar**.
* **Nicht gemessen:** Zeit bis zum letzten gezeichneten Pixel der Animationen, Zeiten der Ergebnis-, Zeremonie-, Rewind- und Co-op-Übergänge.

### A7.3 Start und Laden

| Lauf | Größe | Start bis INTRO (s) | Bestätigen → RACE_LOADING (ms) | → RACE_INTRO (s) | Intro-Skip → racing (s) | Bestätigen → racing (s) | HUD-Knoten | Log-Fehler |
|---|---|---:|---:|---:|---:|---:|---:|---|
| M-1280x720-a | 1280x720 | 0.66 | 202.6 | 2.468 | 2.995 | 6.265 | 535 | {"ERROR:RESOURCE": 0, "ERROR:SCRIPT": 0, "WARNING": 1} |
| M-1280x800-a2 | 1280x800 | 0.51 | 208.4 | 2.75 | 3.01 | 6.562 | 535 | {"ERROR:RESOURCE": 0, "ERROR:SCRIPT": 0, "WARNING": 1} |
| M-1280x800-b2 | 1280x800 | 0.64 | 203.3 | 2.743 | 3.001 | 6.545 | 535 | {"ERROR:RESOURCE": 0, "ERROR:SCRIPT": 0, "WARNING": 1} |
| M-1920x1080-a | 1920x1080 | 0.55 | 203.0 | 2.582 | 3.006 | 6.39 | 535 | {"ERROR:RESOURCE": 0, "ERROR:SCRIPT": 0, "WARNING": 1} |

* **Prozessstart bis Marker `SHELL_STATE INTRO`:** 0,51–0,66 s (Wanduhr ab Start des Engine-Prozesses; das erste gezeichnete Bild wurde nicht getrennt gemessen).
* **Rennstart:** Bestätigen auf DIFFICULTY → `RACE_LOADING` nach 0,20–0,21 s; **Laden der Rennszene** (`RACE_LOADING` → `RACE_INTRO`) bis 2,47–2,75 s nach der Bestätigung; Intro überspringen → `racing` nach 3,00–3,01 s (die Zeit nach dem Überspringen bis zur Freigabe des Rennens; vermutlich der Start-Countdown, nicht gegen den Code geprüft); **Bestätigen bis fahrbereit 6,27–6,56 s** (Iron Chorus, WARM UP).
  Ohne Überspringen kommen die 7,8 s des Renn-Intros dazu (R-08 in 01).
* **HUD** meldet beim Rennstart 535 Knoten in jedem Lauf; **keine Fehler** im Log (`ERROR:SCRIPT` und `ERROR:RESOURCE` je 0; eine Warnung je Lauf, nicht ausgewertet).
* Nicht gemessen: Ladezeiten anderer Strecken, Kaltstart ohne Shader-Cache, Laden der Präsentations-Szenen (Podium, Hub).

### A7.4 Shell-Knoten je Zustand (Marker `SHELL_NODES`, höchste Werte aus den Menü-Läufen)

- M-1280x720-a 1280x720 {"DIFFICULTY": 109, "INTRO": 102, "MAIN_MENU": 95, "PAUSE": 76, "RACE_INTRO": 8, "RACE_LOADING": 18, "SETTINGS": 270, "TITLE": 111, "TRACK_SELECT": 143}
- M-1280x800-a2 1280x800 {"DIFFICULTY": 109, "INTRO": 102, "MAIN_MENU": 95, "PAUSE": 76, "RACE_INTRO": 8, "RACE_LOADING": 18, "SETTINGS": 270, "TITLE": 111, "TRACK_SELECT": 143}
- M-1280x800-b2 1280x800 {"DIFFICULTY": 109, "INTRO": 102, "MAIN_MENU": 95, "PAUSE": 76, "RACE_INTRO": 8, "RACE_LOADING": 18, "SETTINGS": 270, "TITLE": 111, "TRACK_SELECT": 143}
- M-1920x1080-a 1920x1080 {"DIFFICULTY": 109, "INTRO": 102, "MAIN_MENU": 95, "PAUSE": 76, "RACE_INTRO": 8, "RACE_LOADING": 18, "SETTINGS": 270, "TITLE": 111, "TRACK_SELECT": 143}

Die Zahlen sind in allen Läufen und Größen **identisch**; sie stimmen mit A4 überein.

## A8. Nicht gemessen (`NOT MEASURED`)

* **Release-Engine** (Release ignoriert `racing.*`-Schalter, keine Sampler-Daten): nicht gemessen.
* **Draw Calls** außer den Szenen in A5; **Pause/Ergebnisse/Settings** unter Last; **Co-op-Rennen** (HUD 580 Knoten abgeleitet); **Wetter/Boxen-Läufe** (die Rennläufe sind trocken, Warm-Up); **OpenGL-Rückfallpfad**.
* **Ladezeiten der Präsentations-Szene** (Championship-Hub, Podium) und **Resource-Profile** (`resource.profile` nicht aktiviert).
* **Echte Hardware** (Steam Deck oder andere Handhelds): nicht verfügbar, keine Aussage.
* Die Streuung der Läufe untereinander ist in A6 ausgewiesen; Unterschiede unter ≈ 10 % gelten wie in Sprint 6 als nicht belegt.

---

# Teil B — Sprint 2 / 2b (unverändert übernommen, andere Codebasis `406a0d0`)


## B1. Renn-Performance Sprint 2 (nur Rennen, ohne Menü; Stand `406a0d0` / Sprint-2-Code)

| Lauf | Zustand | fps | Median | P95 | P99 | max Bild | CPU (Kerne, Main) | RSS Start→Ende MiB |
|---|---|---:|---:|---:|---:|---:|---|---|
| **Vorher** A #1 | Baseline `406a0d0` | 106,45 | 9,43 ms | 14,37 ms | 17,40 ms | 33,4 ms | 1,038 (0,968) | 435,0 → 445,5 |
| **Vorher** A #2 | Baseline `406a0d0` | 105,99 | 9,43 ms | 13,99 ms | 17,21 ms | 26,3 ms | 1,037 (0,966) | 436,0 → 445,4 |
| **Vorher** A0 | Baseline, ohne Entwickler-Werkzeuge | n/a (kein Sampler) | – | – | – | – | 1,019 (0,946) | 442,4 → 446,0 |
| Nachher A #1 | mit allen Änderungen, Pilot aus | 106,67 | 9,13 ms | 15,66 ms | 19,66 ms | 27,8 ms | 1,034 (0,965) | 434,9 → 438,9 |
| Nachher AV #1 | Vector-Ziffer an | 132,09 | 7,53 ms | 12,96 ms | 16,40 ms | 23,7 ms | 1,005 (0,935) | 434,9 → 399,8 |
| Nachher A #2 | Pilot aus | 125,83 | 7,99 ms | 13,53 ms | 16,09 ms | 28,7 ms | 1,014 (0,944) | 435,0 → 445,3 |
| Block A #3 | abwechselnd A/AV auf ruhigem Rechner | 98,86 | 10,65 ms | 17,08 ms | 20,24 ms | 34,2 ms | 1,032 (0,964) | 436,5 → 395,0 |
| Block AV #2 | | 130,74 | 7,07 ms | 12,61 ms | 15,72 ms | 32,8 ms | 1,003 (0,936) | 435,7 → 443,3 |
| Block A #4 | | 128,52 | 7,34 ms | 13,14 ms | 15,94 ms | 28,3 ms | 1,010 (0,942) | 434,4 → 444,5 |
| Block AV #3 | | 121,55 | 7,64 ms | 12,93 ms | 16,24 ms | 34,6 ms | 1,025 (0,959) | 433,2 → 443,3 |
| Block A #5 | | 96,60 | 9,29 ms | 16,30 ms | 20,43 ms | 73,8 ms | 1,016 (0,948) | 436,3 → 443,4 |
| Block AV #4 | | 108,30 | 8,58 ms | 15,57 ms | 18,55 ms | 29,7 ms | 1,029 (0,964) | 435,6 → 445,9 |

Zusammenfassung der Nachher-Läufe (Pilot aus = A, Pilot an = AV): **A** (n = 5) 111,3 fps, Standardabweichung 15,0, Bereich 96,6–128,5; **AV** (n = 4) 123,2 fps, Standardabweichung 11,0, Bereich 108,3–132,1.
Differenz der Mittelwerte +11,9 fps, t ≈ 1,4: **nicht unterscheidbar**. Die Vorher-Läufe (Baseline-Sitzung) lagen bei 106,45 und 105,99 fps.
Block-Bedingungen: `scaling_governor powersave`, Maximum 2,0 GHz, Load Average ≈ 1–2 zu Beginn, Tctl 63,8 °C am Ende, Lüfter ≈ 2600 U/min (`artifacts/perf-after-block-ABABAB.log.txt`).

GPU (Vorher A): amdgpu-Engine-Zeit 34,1 %, VRAM 173,2 MiB, GTT 253,7 MiB (geteilter Hauptspeicher, nie zu RSS zu addieren).

### Einordnung (wichtig)

* **Die Streuung dieser Sitzung ist groß.** Identischer Code (Pilot aus) liefert 96,6 bis 128,5 fps (±15 % um den Mittelwert). Die zwei Baseline-Läufe lagen
  dagegen bei 0,4 % Abstand; sie waren nur zwei Läufe und fielen vermutlich in einen ruhigen Zustand. Die Ursache wurde nicht bestimmt (nicht kontrolliert: CPU-Takt im Lauf, Hintergrundlast des Nutzers, Boost-Zustand; Load Average ≈ 3 und Tctl ≈ 70 °C während der Läufe, Lüfter ≈ 2600 U/min).
* **Darum gilt wie im Sprint 6: Unterschiede unter ≈ 10 % sind nicht belegt.** Weder ein Renn-Mehraufwand der Änderungen noch ein Vorteil des Vector-Fonts (AV 132 fps) sind aus diesen Läufen ableitbar:
  AV liegt im Mittel höher, aber die Bereiche überlappen (A bis 128,5, AV ab 108,3).
* **Was belegt ist:** alle 11 Läufe liefen ohne Absturz; die geprüften Engine-Logs (der jeweils letzte A- und AV-Lauf) enthalten 0 × `ERROR:SCRIPT` und 0 × `ERROR:RESOURCE`; die CPU-Auslastung ist gleich (≈ 1,0 Kerne, der Hauptthread ist der Engpass wie in Sprint 6).
  RSS wächst im Fenster um +4 bis +11 MiB wie vorher; **zwei Läufe (A #3 und AV #1) zeigen stattdessen einen Rückgang um ≈ 40 MiB** (436 → 395 bzw. 435 → 400 MiB), vermutlich Speicherfreigabe der Engine; nicht untersucht.
* Die Änderungen dieses Sprints berühren den Renn-Pfad nur an einer Stelle: die ausgeschaltete HUD-Pilotierung (ein zusätzlicher Funktionsaufruf beim Aufbau, kein Frame-Pfad) und die Extension, die im Rennen nie aufgerufen wird.

## B2. Menü-/GUI-Kosten Sprint 2 (gemessene Knotenzahlen)

Knoten pro Screen aus den Probe-Markern (`SHELL_NODES`/`... max nodes`), alle bei 1280×800, 1280×720 und 1920×1080 identisch; Budget `shell.gui` 1024, Richtwert je View ≈ 240 (Stage-Screens < 500):

| Screen | Vorher | Nachher | Bemerkung |
|---|---:|---:|---|
| Hauptmenü | 96 | **95** | −1: Footer-Warnung entfällt |
| Settings | 271 | **270** | −1: gleiche Ursache |
| Weltauswahl / Streckenwahl (Maximum der Fälle) | 153 / 159 / 169 | 153 / 159 / 169 | +1 Streifen im „Perfect World"-Zustand liegt unter dem Maximum der Streckenansicht |
| Difficulty | 129 | **128** | −1 |
| Ergebnisse (Gold) | 147 | **146** | −1 |
| Renn-HUD | 535 | 535 | Pilot aus; auch mit Vector-Ziffer unverändert (die Klone ersetzen je einen SDF-Knoten) |
| Pause | 71–77 | unverändert | nicht angefasst |

## B3. Ressourcen Sprint 2

* `game.arcd` (Debug): 179 972 544 B (Sprint 6, gleiche Codelinie) → 180 062 060 B: **+89 516 B (+0,05 %)**, im Wesentlichen die zusätzliche Vector-Schrift (`hud_display_vector.fontc`: 689 B plus Glyph-Bank);
  nicht einzeln zerlegt. Die Extension liegt in der Engine, nicht im Archiv (Debug-Engine 7 508 824 B → 7 512 832 B, +4 008 B).
* Keine neuen Texturen, keine neuen Audiodateien, keine zusätzlichen GUI-Ressourcen außer einer Schrift und einem deaktivierten Template-Knoten.
* Keine neuen dauerhaften Timer: der Fullscreen-Retry (`timer.delay`, höchstens 20 × 0,3 s) endet von selbst und wird bei jeder neuen Anforderung abgebrochen (`tests/display_mode.lua`).

## B4. Nicht gemessen in Sprint 2

* **Menüreaktionszeit** und **Szenenwechselzeiten:** keine Messinstrumente im Spiel vorhanden und keine hinzugefügt; die Navigation bleibt uhrbasiert ohne Timer (Fokus 55 ms, Wechsel 150–300 ms), die vorhandene Probe prüft Funktion, nicht Zeit.
* **Draw Calls:** nicht messbar mit den vorhandenen Werkzeugen. **Ladezeiten:** nicht neu gemessen (`resource.profile` nicht aktiviert).
* **Release-Engine im Rennen:** nicht gemessen (Release ignoriert `racing.*`-Schalter, siehe Sprint 6).
* **Renn-Performance mit eingeblendetem Pausenmenü/Ergebnissen:** nicht getrennt gemessen; das Rennen selbst ist in Abschnitt 1 isoliert.

Ungeklärter Befund für die offenen Punkte: die erhöhte Lauf-zu-Lauf-Streuung in dieser Sitzung ([11-open-issues.md](11-open-issues.md) O-12).

'---

# Teil C — Paket 09: Core-HUD (Stand 2026-11-15, mit Nachtrag)

Ausführlich: [08-hud-improvements.md](08-hud-improvements.md) B7 (Methode, vier Messreihen, Rohdaten `artifacts/hud-core/ab-run1..4.json`). **RAN**, 1280×720, Autoplay Iron Chorus Warm-Up (12 Fahrer), DEBUG-Engine, Läufe nur bei durchgehend eingeschaltetem, entsperrtem Bildschirm:

| Größe | Wert | Quelle |
|---|---|---|
| Lua-Zeit des HUD pro Bild (Modell + Widgets) | **414 µs** vorher, 410 µs erste Korrektur, **405 µs** Nachbesserung (Mediane der 5-s-Fenster, Streuung der Läufe 378–437 µs); der erste Schritt einer Sitzung 6,8–8,6 ms, später ≤ 3,5 ms (auch vorher) | Reihe 4, 12 Läufe, rotierte Reihenfolge, `racing.hud_cost=1` |
| ganzes HUD gegen „HUD aus“ | im Median 2,4 ms pro Bild (8,83 gegen 6,44 ms), davon Lua ≈ 0,4 ms, der Rest (≈ 2 ms) ist GUI-Zeichnen der 554 Knoten | Reihe 1 (3 Läufe je Variante), Reihe 4 |
| Median-Bildzeit p50 | 9,86 / 9,02 / 8,81 ms (vorher / erste Korrektur / Nachbesserung), p99 19,3 / 18,5 / 17,9 ms | Reihe 4 |
| Streuung der Bildzeit | ± 2 ms zwischen Läufen und Builds, Modi bei ≈ 7, 8,5, 9,3, 10,8 ms, unabhängig vom Code | Reihen 1–4 |
| Bildzeit-Spitzen (63–134 ms) | nicht im HUD: in Ruhe nicht reproduzierbar (12 Läufe, größtes Fenstermaximum 38,8 ms), bei allen drei Ständen inklusive „vorher“ in den Minuten nach dem Entsperren des Bildschirms | Reihen 2 und 3 |
| GUI-Knoten | 554 vorher und nachher (`HUD_NODES`), kein neuer Knoten pro Bild | Engine-Logs der Layoutläufe |

Aussage: **kein Nachteil sichtbar**, keine Verbesserung nachgewiesen (Bildzeiten sind nur auf ± 2 ms genau). Draw Calls, Release-Engine, 1280×800 und 1920×1080 für Bildzeiten: `NOT MEASURED`.

# Teil D — Paket 11: Eröffnung, Countdown und Pause (Stand 2026-11-15)

Gemessen mit `tools/validation/intro_pause_probe.py` (1280×720, nested Xwayland, **Debug-Engine**, Radeon 890M, Wegwerf-Profil); Rohdaten `artifacts/intro-pause/{intro-cost,ab-frame-times}.txt`. Das sind **keine** Release- oder Steam-Deck-Werte.

| Größe | Vorher | Nachher | Bemerkung |
|---|---|---|---|
| GUI-Knoten der Eröffnung (`SHELL_NODES RACE_INTRO`) | 8 | **12** | Platte, Fortschrittslinie, Tastenkappe, zwei Texte statt eines Textes |
| GUI-Knoten der Pause (`SHELL_NODES PAUSE`) | 70 / 76 | 70 / 76 | unverändert (Liste / Dialog) |
| Bildzeit der Eröffnung, Flug / Grid / Anlauf (Mittel der Lauf-Mittel, 6 Läufe je Variante im Wechsel `b a a b b a b a a b a b`) | 8,08 / 7,35 / 8,00 ms | 8,28 / 7,15 / 7,91 ms | Streuung der Einzelläufe 7,4–9,3 ms: **nicht unterscheidbar**. Ein Einzellauf je Variante hatte zuerst +1 ms gezeigt und war Streuung |
| Pause öffnen / fortsetzen | 0,23–0,25 s / 0,23–0,25 s | 0,23–0,25 s / 0,23–0,25 s | Zeit von der Taste bis `SHELL_STATE`, einschließlich Eingabebestätigung des Probes |
| Skip bis Countdown / bis GO | 0,24 s / 3,0 s | 0,22–0,25 s / 3,0 s | die Dauer des Countdowns ist unverändert (Manager) |
| Eröffnung + Countdown bei Skip: Engine-Fehler | 0 | 0 | `ENGINE ERRORS 0 0` in allen Läufen |

`NOT MEASURED`: Lua-Zeit der Eröffnung je Bild (der Zusatz ist eine Größenzuweisung je Bild), Steam Deck, Release-Engine, Co-op.


# Teil E — Paket 18: Vector Fonts gegen SDF (Stand 2026-11-16)

Ausführlich: [06-vector-fonts.md](06-vector-fonts.md) B4.7/B4.8; Rohdaten `artifacts/vector-fonts/`. Isoliertes Probeprojekt, Debug-Engine des Spiels, Vulkan, Radeon 890M, vsync aus, 1500 Bilder je Lauf nach 240 Aufwärmbildern, gepaart und in wechselnder Reihenfolge; Bildschirmsperre vor, während und nach jedem Lauf geprüft (alle Läufe gültig).

| Größe | SDF (ausgeliefert) | Vector ohne Effekte | Vector + Outline |
|---|---:|---:|---:|
| Glyph-Banks (Label + Display, voller Zeichensatz) | 114 217 B | 197 968 B | 446 877 B |
| Prozess-RSS (idle) | 111,7 MB | 112,1 MB | 119,5 MB |
| GPU-VRAM laut DRM (idle) | 26,7 MB | 27,5 MB | 32,6 MB |

Bildzeit der Kostenszene (160 Label- und 40 Display-Knoten, CPU-gebunden), Differenz Vector+Outline − SDF, gepaart: 1280×800 mit wechselndem Text **−0,156 ms** (95 %-Intervall −0,609 … +0,296, 10 Paare); 1280×800 statisch −0,571 ms (−1,252 … +0,109, 8 Paare); 1920×1080 wechselnd −0,598 ms (−1,554 … +0,358, 5 Paare). **Kein Unterschied nachweisbar**, weder Vorteil noch Nachteil; Streuung zwischen Läufen σ 0,3–0,6 ms. Draw Calls (von Hand aus dem Engine-Overlay gelesen, 1280×800): 5 / 5 / 5 (HUD), 5 / 5 / 5 (Zeichenketten), 4 / 5 / 4 (Kostenszene) für SDF / Vector ohne Effekte / Vector+Outline.

`NOT MEASURED`: GPU-Anteil getrennt von der CPU, Release-Engine, Draw Calls bei 1280×720 und 1920×1080, Steam Deck. Die frühere Aussage „Vector-Archiv kleiner" (Sprint 2) war falsch (vertauschte Glyph-Banks) und ist korrigiert.


# Teil F — Paket 19: Vorher / Nachher auf der Radeon 890M (Stand 2026-11-16)

**Frage:** hat die UI-Arbeit der Pakete 00–18 das Rennen oder die Menüs messbar langsamer gemacht? **Antwort in einem Satz:** im Rennen und in allen Menüszenen **nicht trennbar von der Streuung**, die Kosten liegen in den GUI-Knoten (HUD 535 → 564, Streckenwahl 143 → 167) und in einer einzigen Szene bei den Draw Calls (Streckenwahl 66 → 80); gemessen wurde mit demselben Messcode wie in Paket 00 gegen einen frisch gebauten Baseline-Stand. Alles Weitere steht unter den Tabellen, einschließlich dessen, was **nicht** belegt ist.

## F1. Methode (was verglichen wurde und warum die Zahlen vergleichbar sind)

| Punkt | Angabe |
|---|---|
| **A (vorher)** | `main @ 9c41263` (der Stand der Baseline aus Paket 00). Gebaut in einem **abgetrennten Worktree** (`build/pkg19-base-tree`, `git worktree add --detach … 9c41263`, nichts am Arbeitsbaum verändert) mit `./tools/defold build`; geprüft über die Build-Zeile im Engine-Log (`RIFF_BUILD … build=0.1.0-dev-9c41263-…`) |
| **B (nachher)** | `main @ edb189d` plus dieser Branch (Spielcode identisch; dazu nur ein Probe-Werkzeug, Abschnitt F8); Build-Zeile `build=0.1.0-dev-edb189d-…`, `dirty=false` |
| Engine | **eine** Debug-Engine-Datei für beide (`build/engines/debug/combined/x86_64-linux/dmengine`, Defold 1.14.1), nur das Spielarchiv (`game.projectc`) wechselt (`ab_wrapper.py`). Das ist zulässig, weil `git diff 9c41263 HEAD -- native/riff_window game/render` leer ist (Erweiterung und App-Manifeste unverändert) |
| Messcode | `ui_baseline.py race|menu` und `drawcalls.py` aus Paket 00, **unverändert** (Wrapper setzt nur Archiv und Engine-Datei); Umgebung, Fenstergrößen, Strecke, Schwierigkeit, Seed, Autoplay und Messdauer wie in A6 / A7 oben |
| Reihenfolge | **abwechselnd**: Runde 1 A→B, Runde 2 B→A, Runde 3 A→B, damit Erwärmung und Tageszeit nicht nur eine Variante treffen |
| Läufe | Rennen: 14 gültige (1280×800 dreimal je Variante, 1280×720 und 1920×1080 zweimal je Variante, 60 s Messzeit); Menüweg: siehe Tabelle; Draw Calls: je Variante zwei Szenen-Durchgänge |
| Gültigkeit | wie A2: ein Lauf zählt nur, wenn der Bildschirm 10 s vor und **während** des ganzen Laufs an und entsperrt war (`artifacts/final-qa/chain.py`, Probe alle 2 s). Verworfene Versuche stehen im Status (`artifacts/final-qa/data/status.jsonl`), nichts wurde nachträglich ausgewählt. **Die Sperre wurde nicht unterdrückt** |
| Urteilsregel | eine Differenz A ≠ B gilt nur bei **mindestens drei** Paaren, wenn alle Paare dasselbe Vorzeichen haben **und** der Mittelwert größer ist als die größte Spanne (max − min) zwischen Wiederholungen **derselben** Variante; bei zwei Paaren nur „Tendenz“; sonst „nicht trennbar“ |

**Wirklichkeitsnähe:** Rechner und Einschränkungen wie in den Abschnitten oben (Fedora 44, Radeon 890M über Vulkan, verschachteltes Xwayland, vsync, CPU-Deckel 2,0 GHz, **Debug-Engine**; kein Steam-Deck-Profil, keine Release-Engine). „Race-only“ = der Rennlauf `racing.boot_mode=race` mit Autoplay (HUD, aber kein Menü darüber); „Menü-Overlay“ = der Menüweg der Probe, in dem auch die Szenen RACE (Kart steht, 12 Fahrer, HUD) und PAUSE (Pausenmenü über dem eingefrorenen Rennen) gemessen werden.

## F2. Ergebnisse (erzeugt aus den Rohdaten, `artifacts/final-qa/aggregate_ab.py`)

<!-- AB:BEGIN -->

#### Race (iron_chorus, Warm-Up, 12 racers, seed 731, autoplay, 60 s per run, 11 windows of 5 s)

| Size | Variant | n | fps mean (min–max) | median frame ms | P95 ms | P99 ms | max frame ms | CPU main thread | RSS end MiB | GPU busy % | VRAM MiB | GTT MiB |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1280x800 | A | 3 | 116.88 (105.67–124.27) | 8.18 | 14.15 | 17.39 | 39.5 | 0.950 | 456.7 | 36.6 | 181.4 | 253.0 |
| 1280x800 | B | 3 | 116.83 (106.72–133.51) | 8.72 | 14.29 | 17.48 | 32.8 | 0.948 | 443.9 | 36.6 | 180.2 | 252.9 |
| 1280x720 | A | 2 | 110.84 (110.42–111.25) | 8.80 | 14.17 | 16.85 | 31.8 | 0.970 | 444.5 | 34.5 | 174.5 | 253.1 |
| 1280x720 | B | 2 | 104.91 (103.58–106.25) | 9.29 | 14.89 | 17.63 | 33.5 | 0.970 | 444.5 | 32.8 | 173.2 | 253.6 |
| 1920x1080 | A | 2 | 91.85 (84.33–99.38) | 11.12 | 16.47 | 20.13 | 31.9 | 0.967 | 443.5 | 41.2 | 235.9 | 253.5 |
| 1920x1080 | B | 2 | 96.83 (82.83–110.83) | 10.46 | 15.97 | 19.49 | 38.4 | 0.960 | 444.5 | 42.6 | 234.7 | 252.9 |

Paired verdicts (round i of A against round i of B, run order alternated AB / BA):

* 1280x800 fps: mean B-A -0.05 over 3 pairs, repeat spread 26.79, signs differ: not separable from noise
* 1280x800 p50: mean B-A +0.54 over 3 pairs, repeat spread 2.58, signs differ: not separable from noise
* 1280x800 p99: mean B-A +0.09 over 3 pairs, repeat spread 2.79, signs differ: not separable from noise
* 1280x800 rss_end: mean B-A -12.83 over 3 pairs, repeat spread 36.40, signs differ: not separable from noise
* 1280x720 fps: tendency only, B below A by -5.92 in both pairs (larger than the repeat spread 2.67), n = 2 pairs is too few for a verdict
* 1280x720 p50: mean B-A +0.49 over 2 pairs, repeat spread 1.55, signs differ: not separable from noise
* 1280x720 p99: tendency only, B above A by +0.78 in both pairs (larger than the repeat spread 0.77), n = 2 pairs is too few for a verdict
* 1280x720 rss_end: mean B-A +0.10 over 2 pairs, repeat spread 3.70, signs differ: not separable from noise
* 1920x1080 fps: mean B-A +4.98 over 2 pairs, repeat spread 28.00, signs differ: not separable from noise
* 1920x1080 p50: mean B-A -0.67 over 2 pairs, repeat spread 4.03, signs differ: not separable from noise
* 1920x1080 p99: mean B-A -0.64 over 2 pairs, repeat spread 3.20, signs agree: not separable from noise
* 1920x1080 rss_end: tendency only, B above A by +0.95 in both pairs (larger than the repeat spread 0.80), n = 2 pairs is too few for a verdict

Pooled over all 7 pairs of every size, B against A in fps: mean -0.1 %, range -11.3 % .. +11.5 %, B below A in 4 of 7 pairs.

#### Every race run (nothing dropped except runs that the display guard marked invalid)

| Run | fps | median ms | P99 ms | max frame ms | main thread | RSS start -> end MiB | GPU busy % | Tctl before -> after C | loadavg before |
|---|---:|---:|---:|---:|---:|---|---:|---|---:|
| 1280x720-A-r1 | 110.42 | 8.63 | 16.47 | 28.6 | 0.971 | 435.4 -> 443.6 | 34.4 | 56.5 -> 65.2 | 1.39 |
| 1280x720-A-r2 | 111.25 | 8.98 | 17.24 | 31.8 | 0.969 | 435.3 -> 445.3 | 34.6 | 57.4 -> 65.0 | 1.32 |
| 1280x720-B-r1 | 106.25 | 8.52 | 17.65 | 32.4 | 0.970 | 435.9 -> 442.7 | 33.2 | 56.9 -> 67.4 | 1.83 |
| 1280x720-B-r2 | 103.58 | 10.07 | 17.61 | 33.5 | 0.969 | 435.7 -> 446.4 | 32.3 | 57.1 -> 65.0 | 1.42 |
| 1280x800-A-r1 | 124.27 | 7.49 | 16.53 | 39.5 | 0.940 | 473.9 -> 480.5 | 38.8 | 58.6 -> 65.0 | 2.71 |
| 1280x800-A-r2 | 120.70 | 7.92 | 16.83 | 33.9 | 0.943 | 434.5 -> 444.1 | 37.5 | 60.6 -> 65.6 | 2.31 |
| 1280x800-A-r3 | 105.67 | 9.14 | 18.81 | 28.8 | 0.967 | 436.3 -> 445.6 | 33.5 | 58.8 -> 64.0 | 1.75 |
| 1280x800-B-r1 | 110.25 | 9.62 | 18.91 | 31.4 | 0.955 | 432.2 -> 443.1 | 34.0 | 56.4 -> 64.2 | 1.65 |
| 1280x800-B-r2 | 133.51 | 7.04 | 16.12 | 23.0 | 0.922 | 436.1 -> 445.5 | 41.9 | 61.5 -> 69.6 | 2.18 |
| 1280x800-B-r3 | 106.72 | 9.51 | 17.42 | 32.8 | 0.968 | 436.0 -> 443.1 | 34.0 | 56.1 -> 65.6 | 1.97 |
| 1920x1080-A-r1 | 84.33 | 12.25 | 21.73 | 31.9 | 0.967 | 434.6 -> 443.4 | 38.0 | 62.6 -> 70.6 | 1.72 |
| 1920x1080-A-r2 | 99.38 | 10.00 | 18.53 | 28.9 | 0.967 | 433.9 -> 443.7 | 44.4 | 59.4 -> 69.6 | 1.39 |
| 1920x1080-B-r1 | 82.83 | 12.47 | 20.66 | 38.4 | 0.971 | 433.1 -> 444.1 | 37.3 | 63.2 -> 69.8 | 2.26 |
| 1920x1080-B-r2 | 110.83 | 8.44 | 18.33 | 34.2 | 0.949 | 437.3 -> 444.9 | 47.9 | 58.4 -> 69.2 | 1.40 |

#### Menu journey (one engine per run, 22 s dwell per scene)

| Size | Scene | A fps | B fps | A P99 ms | B P99 ms | A main thread | B main thread | A GPU % | B GPU % | A RSS MiB | B RSS MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1280x800 | TITLE | 165.0 | 155.8 | 7.2 | 7.3 | 0.331 | 0.342 | 12.1 | 12.0 | 157.8 | 158.3 |
| 1280x800 | MAIN_MENU | 165.1 | 153.9 | 6.9 | 11.3 | 0.326 | 0.378 | 13.8 | 11.1 | 158.7 | 159.2 |
| 1280x800 | TRACK_SELECT | 164.9 | 165.0 | 7.0 | 7.1 | 0.352 | 0.371 | 13.8 | 15.2 | 170.7 | 171.3 |
| 1280x800 | DIFFICULTY | 165.0 | 165.0 | 6.9 | 7.2 | 0.339 | 0.332 | 13.2 | 11.2 | 170.3 | 170.9 |
| 1280x800 | SETTINGS | 165.0 | 165.0 | 7.1 | 7.7 | 0.478 | 0.545 | 11.1 | 10.8 | 173.1 | 173.6 |
| 1280x800 | RACE | 89.0 | 88.9 | 21.2 | 21.5 | 0.960 | 0.963 | 44.4 | 43.7 | 449.6 | 449.1 |
| 1280x800 | PAUSE | 127.3 | 128.9 | 10.6 | 11.3 | 0.888 | 0.792 | 64.2 | 65.5 | 449.3 | 451.8 |
| 1280x720 | TITLE | 164.8 | 165.1 | 7.0 | 7.0 | 0.345 | 0.310 | 10.7 | 12.9 | 157.7 | 158.6 |
| 1280x720 | MAIN_MENU | 165.0 | 164.9 | 7.0 | 7.1 | 0.335 | 0.323 | 11.7 | 11.6 | 158.5 | 159.4 |
| 1280x720 | TRACK_SELECT | 164.9 | 165.0 | 6.8 | 7.2 | 0.320 | 0.423 | 11.3 | 14.5 | 170.6 | 171.8 |
| 1280x720 | DIFFICULTY | 165.0 | 165.0 | 6.8 | 7.3 | 0.304 | 0.425 | 11.4 | 10.9 | 170.2 | 171.4 |
| 1280x720 | SETTINGS | 165.1 | 164.9 | 6.8 | 6.9 | 0.416 | 0.439 | 9.4 | 10.3 | 173.2 | 174.2 |
| 1280x720 | RACE | 90.8 | 87.5 | 18.1 | 20.7 | 0.970 | 0.957 | 43.9 | 43.7 | 448.9 | 451.0 |
| 1280x720 | PAUSE | 124.0 | 130.9 | 11.6 | 9.9 | 0.902 | 0.876 | 61.6 | 64.7 | 451.1 | 451.3 |
| 1920x1080 | TITLE | 164.9 | 165.0 | 7.0 | 7.3 | 0.345 | 0.376 | 17.3 | 14.9 | 158.0 | 158.7 |
| 1920x1080 | MAIN_MENU | 165.0 | 165.0 | 7.2 | 6.8 | 0.401 | 0.305 | 17.6 | 17.6 | 158.8 | 159.5 |
| 1920x1080 | TRACK_SELECT | 164.9 | 164.9 | 7.5 | 6.8 | 0.397 | 0.353 | 18.8 | 22.5 | 171.4 | 170.4 |
| 1920x1080 | DIFFICULTY | 165.0 | 165.1 | 7.2 | 7.2 | 0.404 | 0.427 | 17.3 | 17.4 | 171.0 | 170.0 |
| 1920x1080 | SETTINGS | 164.9 | 164.9 | 6.7 | 7.2 | 0.434 | 0.609 | 18.8 | 16.9 | 173.5 | 173.2 |
| 1920x1080 | RACE | 88.4 | 79.4 | 19.1 | 23.2 | 0.961 | 0.964 | 55.5 | 51.0 | 493.4 | 451.8 |
| 1920x1080 | PAUSE | 108.0 | 105.8 | 11.6 | 12.5 | 0.830 | 0.832 | 68.1 | 66.9 | 494.1 | 452.7 |

#### Reaction times (key down -> first log marker of the target state, ms; median over all repeats of all runs of that size)

| Size | Transition | A median | B median | A P90 | B P90 | n A / n B |
|---|---|---:|---:|---:|---:|---|
| 1280x800 | difficulty_to_track_select | 211.9 | 213.2 | 218.4 | 218.3 | 10 / 10 |
| 1280x800 | focus_move_main_menu | 11.6 | 10.6 | 12.8 | 12.7 | 60 / 28 |
| 1280x800 | intro_skip | 12.1 | 11.9 | 12.1 | 11.9 | 2 / 2 |
| 1280x800 | main_menu_to_settings | 234.4 | 236.9 | 239.1 | 240.1 | 10 / 10 |
| 1280x800 | main_menu_to_track_select | 242.3 | 244.5 | 900.4 | 875.7 | 10 / 10 |
| 1280x800 | pause_to_race | 161.4 | 163.4 | 161.4 | 163.4 | 2 / 2 |
| 1280x800 | race_to_pause | 13.8 | 17.9 | 13.8 | 17.9 | 2 / 2 |
| 1280x800 | settings_to_main_menu | 207.5 | 207.9 | 210.9 | 211.9 | 10 / 10 |
| 1280x800 | title_to_main_menu | 288.9 | 284.9 | 288.9 | 284.9 | 2 / 2 |
| 1280x800 | track_select_to_difficulty | 207.1 | 204.1 | 211.9 | 206.4 | 10 / 10 |
| 1280x800 | track_select_to_main_menu | 207.2 | 207.9 | 211.7 | 211.9 | 10 / 10 |
| 1280x720 | difficulty_to_track_select | 212.3 | 210.8 | 217.8 | 220.5 | 5 / 5 |
| 1280x720 | focus_move_main_menu | 10.6 | 11.6 | 12.7 | 12.7 | 30 / 14 |
| 1280x720 | intro_skip | 12.8 | 8.7 | 12.8 | 8.7 | 1 / 1 |
| 1280x720 | main_menu_to_settings | 232.8 | 235.8 | 236.2 | 240.7 | 5 / 5 |
| 1280x720 | main_menu_to_track_select | 241.9 | 242.4 | 743.4 | 929.9 | 5 / 5 |
| 1280x720 | pause_to_race | 160.3 | 165.8 | 160.3 | 165.8 | 1 / 1 |
| 1280x720 | race_to_pause | 10.6 | 8.5 | 10.6 | 8.5 | 1 / 1 |
| 1280x720 | settings_to_main_menu | 205.5 | 204.9 | 211.4 | 205.6 | 5 / 5 |
| 1280x720 | title_to_main_menu | 280.7 | 285.3 | 280.7 | 285.3 | 1 / 1 |
| 1280x720 | track_select_to_difficulty | 205.8 | 209.5 | 211.6 | 211.1 | 5 / 5 |
| 1280x720 | track_select_to_main_menu | 210.0 | 210.8 | 211.4 | 212.0 | 5 / 5 |
| 1920x1080 | difficulty_to_track_select | 210.6 | 212.0 | 216.2 | 219.5 | 5 / 5 |
| 1920x1080 | focus_move_main_menu | 9.5 | 12.6 | 12.8 | 12.9 | 30 / 14 |
| 1920x1080 | intro_skip | 11.3 | 8.6 | 11.3 | 8.6 | 1 / 1 |
| 1920x1080 | main_menu_to_settings | 236.4 | 235.7 | 238.3 | 237.1 | 5 / 5 |
| 1920x1080 | main_menu_to_track_select | 242.7 | 242.7 | 941.2 | 738.7 | 5 / 5 |
| 1920x1080 | pause_to_race | 150.2 | 152.6 | 150.2 | 152.6 | 1 / 1 |
| 1920x1080 | race_to_pause | 15.0 | 18.8 | 15.0 | 18.8 | 1 / 1 |
| 1920x1080 | settings_to_main_menu | 204.7 | 206.3 | 205.9 | 208.1 | 5 / 5 |
| 1920x1080 | title_to_main_menu | 289.1 | 287.2 | 289.1 | 287.2 | 1 / 1 |
| 1920x1080 | track_select_to_difficulty | 210.5 | 210.3 | 211.8 | 212.2 | 5 / 5 |
| 1920x1080 | track_select_to_main_menu | 206.5 | 205.5 | 207.2 | 208.4 | 5 / 5 |

#### GUI nodes (maximum over every rebuild of the state, per run; identical across sizes unless stated)

| State | A | B |
|---|---:|---:|
| DIFFICULTY | 109 | 114 |
| INTRO | 102 | 102 |
| MAIN_MENU | 95 | 95 |
| PAUSE | 76 | 76 |
| RACE HUD (HUD_NODES) | 535 | 564 |
| RACE_INTRO | 8 | 12 |
| RACE_LOADING | 18 | 18 |
| SETTINGS | 270 | 270 |
| TITLE | 111 | 111 |
| TRACK_SELECT | 143 | 167 |

#### Race start (menu journey; Quick Race confirm -> racing)

| Size | Variant | confirm -> RACE_LOADING ms | confirm -> RACE_INTRO s | intro skip -> racing s | confirm -> racing s |
|---|---|---:|---:|---:|---:|
| 1280x800 | A r1 | 200.9 | 2.692 | 3.011 | 6.504 |
| 1280x800 | A r2 | 204.3 | 2.640 | 3.007 | 6.449 |
| 1280x800 | B r1 | 203.9 | 2.581 | 13.002 | 16.385 |
| 1280x800 | B r2 | 201.4 | 2.567 | 13.001 | 16.370 |
| 1280x720 | A r1 | 202.0 | 2.600 | 3.009 | 6.411 |
| 1280x720 | B r1 | 210.9 | 2.602 | 13.009 | 16.412 |
| 1920x1080 | A r1 | 201.7 | 2.831 | 3.009 | 6.641 |
| 1920x1080 | B r1 | 208.2 | 2.792 | 13.009 | 16.602 |
<!-- AB:END -->

## F3. Lesart (nur das, was die Zahlen tragen)

* **Rennen allein.** Gepoolt über alle sieben Paare liegt B bei **−0,1 %** der Bildrate gegenüber A (Spanne der Einzelpaare −11,3 % bis +11,5 %, B unter A in 4 von 7 Paaren). Die Streuung **innerhalb einer Variante** ist größer als jeder Unterschied: A bei 1280×800 reicht von 105,7 bis 124,3 fps (15,9 % des Mittels), B von 106,7 bis 133,5 fps. **Es gibt keinen belegten Unterschied.** Bei 1280×720 liegt B in beiden Paaren etwa 5 % unter A (Tendenz mit n = 2, kein Urteil). P99 und größtes Einzelbild liegen in allen Läufen zwischen 16,1 und 21,7 ms bzw. 23,0 und 39,5 ms.
* **Hauptthread und GPU.** Der Hauptthread läuft in allen 14 Läufen bei 0,92–0,97 Kernen, die GPU zu 32–48 %: dasselbe Bild wie in A6 (Hauptthread-bestimmt). Die Skriptzeit wurde auch hier nicht profiliert (`AGENTS.md`: ein DAP-Client verlangsamt das Rennen ≈ 28-fach). Die HUD-Lua-Zeit allein ist in [08](08-hud-improvements.md) B7 gemessen (405–414 µs je Bild, Paket 09).
* **Speicher.** Prozess-RSS am Ende 442,7–446,4 MiB (beide Varianten, jede Größe), mit **einer** Ausnahme: der erste Lauf der Kette (A, 1280×800, Runde 1) steht bei 473,9 → 480,5 MiB, die Folgeläufe derselben Variante wieder bei 434 → 444 MiB (kalter erster Lauf, nicht untersucht). VRAM (DRM) 173–236 MiB, GTT 253 MiB: A und B unterscheiden sich um höchstens 1,3 MiB (VRAM, Auflösungsabhängig: 174 / 181 / 236 MiB bei 720p / 800p / 1080p). Das Wachstum **über längere Rennen** wurde nicht gemessen.
* **Menüszenen.** TITLE, MAIN_MENU, TRACK_SELECT, DIFFICULTY und SETTINGS laufen in beiden Varianten bei dem Monitortakt (165 fps, vsync) mit P99 6,7–7,5 ms; es gibt keinen messbaren Spielraum über 165 fps. Auffällig war nur **ein** B-Lauf bei 1280×800 (Runde 2: TITLE 146,7 und MAIN_MENU 142,8 fps, P99 15,4 ms im Hauptmenü); der Wiederholungslauf derselben Variante und Größe (Runde 1) zeigt wieder 165 fps, in den beiden anderen Größen fehlt es ebenfalls. Das ist ein **Einzelereignis**, kein Befund (Ursache nicht untersucht; die Mittelwerte der Tabelle 155,8 / 153,9 fps enthalten es).
* **RACE / PAUSE im Menüweg.** Die Szenen messen das stehende Kart mit zwölf Fahrern im Rennzustand. Gemessene Mittel (A / B): RACE 89,0 / 88,9 fps (1280×800, zwei Läufe je Variante), 90,8 / 87,5 fps (1280×720, je ein Lauf), 88,4 / 79,4 fps (1920×1080, je ein Lauf); PAUSE 127,3 / 128,9, 124,0 / 130,9 und 108,0 / 105,8 fps. Hinter den Größen mit einem Lauf steht keine Streuungsangabe; die Spanne desselben Standes in A6 (82–96 fps) ist größer als jeder dieser Unterschiede. **Nicht trennbar** (der eine Wert von −10 % bei 1920×1080 ist ein Einzelpaar und bei 1280×800 gleich).
* **GUI-Knoten** (Budget `max_nodes` 1024 je GUI). Mehr Knoten, wo die Pakete 06, 07 und 09/10 Elemente hinzugefügt haben: Renn-HUD 535 → **564** (+29; 55 % des Budgets), Streckenwahl-Bühne `track` 143 → **167**, Schwierigkeit 109 → **114**, Rennintro 8 → **12**. Alle anderen Zustände sind gleich (INTRO 102, TITLE 111, MAIN_MENU 95, SETTINGS 270, PAUSE 76, RACE_LOADING 18). Die Spalte ist der Menüweg der Probe (Bühne `track`); die größeren Werte aus A4 (Streckenwahl 153) stammen aus `select-shots` mit mehr Stufen und sind nicht gegen diese Spalte zu rechnen.
* **Draw Calls** (Engine-Profileranzeige, 1280×800, von Hand aus Bildschirmfotos gelesen; `artifacts/final-qa/data/drawcalls/`): INTRO 31 / 31, TITLE 31 / 31, MAIN_MENU 50 / 50, DIFFICULTY 47 / 47 (A / B, je zwei Bilder gleich). **STRECKENWAHL 66 → 80 (+14)**: die fünf Streckenkacheln mit Bild und Namen (Paket 06). Im **Rennen** (zehn Bilder im Abstand von ≈ 4 s): A 92–166 (Mittel 141), B 92–261 (Mittel 165). Die ersten vier Bilder sind fast gleich (98 / 100, 163 / 162, 163 / 162, 140 / 141); danach laufen die zwei Rennen auseinander (andere Kameraansicht und andere Fahrer im Bild), die Bilder sind **nicht zeitgleich vergleichbar**. Ein Beitrag des HUD zu den Draw Calls ist daraus weder belegt noch ausgeschlossen; die gleichen Anfangswerte sprechen gegen einen festen Zuschlag. `NOT MEASURED`: Draw Calls bei 1280×720 und 1920×1080, in Pause, Ergebnissen, Einstellungen.
* **Reaktionszeiten** (Tastendruck → erster Logmarker des Zielzustands, Logik-Latenz, nicht das Ende der Animation): Fokusbewegung im Hauptmenü 9,5–12,6 ms, Übergänge zwischen Menüs 204–243 ms (die gestaltete 230-ms-Animation bestimmt sie), Titel → Hauptmenü ≈ 285 ms, Rennen → Pause 11–19 ms, Pause → Rennen 150–165 ms. A und B liegen in jeder Zeile (Median) innerhalb von höchstens 6 ms; **kein Befund**. Der Ausreißer `main_menu_to_track_select` P90 730–940 ms (beide Varianten) ist die erste Szenenladung der Streckenwahl.
* **Wartezeit vor dem Rennstart.** `Rennstart bestätigt → fahrbereit` dauert bei A **6,4–6,6 s**, bei B **16,4–16,6 s**, und zwar um **9,9–10,0 s**: das ist das **Warten auf dem Grid** aus Paket 07 (bei einer Prognose, die eine Wetterentscheidung verlangt, höchstens 10 s; Enter / A / Start oder ein Klick auf `START RACE` beenden es sofort; Entscheidung und Begründung in [07](07-menu-improvements.md) E7, Punkt I-09). Die Probe drückt nach dem Überspringen des Intros keine Starttaste und wartet es deshalb ab (Unterschied je Lauf 9,9–10,0 s). Das ist **keine Leistungsänderung**, aber eine **Änderung der Zeit bis zum Fahren, die jeder Spieler mit Wetterprognose erlebt, der nicht Enter drückt**: sie bleibt eine Entscheidung des Projektinhabers (`choice.HOLD`, eine Zeile).

## F4. Nicht belegt / `NOT MEASURED`

Release-Engine (jede Zahl hier ist Debug); echte 2560×1600-Ausgabe; Steam Deck oder andere GPU (nur die iGPU des Entwicklungsrechners, kein Preset); Co-op-HUD (Solo-HUD hat 564 Knoten, der abgeleitete Co-op-Wert 580 aus A4 wurde **nicht** neu gemessen); Draw Calls außerhalb der sechs genannten Szenen; Speicherwachstum über mehr als 60 s; GPU-Zeit je UI-Element; ein echtes zehnminütiges Rennen; echtes Rennen mit Boxenstopp und Regen (die Läufe haben Wetter aus). Die Messläufe fanden **nicht** unter exklusiver Last statt (Last 1,3–2,7 beim Start, siehe Einzelläufe).

## F5. Reproduzieren

```
git worktree add --detach build/pkg19-base-tree 9c41263 && ln -s "$PWD/.cache" build/pkg19-base-tree/.cache
(cd build/pkg19-base-tree && ./tools/defold build)            # Baseline-Archiv; ./tools/defold build im Hauptbaum für B
python3 docs/engineering/ui-ux-sprint-2/artifacts/final-qa/chain.py P        # 26 Schritte, Anzeigewache, Status in build/evidence/pkg19/status.jsonl
python3 docs/engineering/ui-ux-sprint-2/artifacts/final-qa/aggregate_ab.py build/evidence/pkg19/perf build/evidence/pkg19/status.jsonl
```

Rohdaten: `artifacts/final-qa/data/perf/*.json` (Rennen und Menüweg je Lauf, mit Temperatur und Last), `data/status.jsonl`, `data/drawcalls/` (Blätter der abgelesenen Streifen). Der Baseline-Worktree wurde nach der Messung entfernt (`git worktree remove`, der Verweis auf den gemeinsamen Cache zuvor mit `unlink`; der Cache blieb unberührt); wiederherstellbar mit den Befehlen oben.
