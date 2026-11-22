# Sprint 3 — Szenarienprotokoll der Baseline (AP-03)

Gehört zu [`../09-performance-baseline.md`](../09-performance-baseline.md). Alle Szenarien sind mit `tools/vfx_baseline.py` (Commit `230e8d5` und die in diesem Paket nachgetragenen Korrekturen (Rennzeit-Parsen, Wiederholung/Wiederaufnahme, GPU-Last aus dem Messfenster, Zuschauer-/Boxenkamera, `assemble`); die Fassung des Abschlusscommits ist die gültige) reproduzierbar. Die Messbefehle am Ende dieses Dokuments sind die tatsächlich benutzten.

## 1. Gemeinsame Bedingungen

| Punkt | Wert |
|---|---|
| Engine | Debug-Engine Defold **1.14.1** (`build/engines/debug/combined/x86_64-linux/dmengine`), Grafik-Adapter `--graphics-adapter=vulkan` bzw. `--backend=vulkan` |
| Feld | 12 Fahrer (alle zwölf Fahrer/Kart-Paare), ein menschlicher Platz, gesteuert von der Autoplay-Fahrhilfe des Spiels (`racing.autoplay=1`) |
| Schwierigkeit, Seed | `racing.difficulty=headliner`, **`racing.race_seed=731`** für jeden Lauf (der Standard-Seed ist zeitbasiert; die älteren BENCH-Läufe von 2026-11-11 setzten keinen Seed) |
| Wetter | trocken (automatisierte Läufe sind ohne Preset trocken); Wetterszenarien über `racing.weather_preset=heavy_rain` bzw. `heavy_snow` (nur sichtbares Wetter, Entwickler-Preset) |
| Qualität | Stufe **HIGH**, dynamische Auflösung **AUS** (Voreinstellungen von `tools/render_audit/benchmark.py`) |
| VSync / Frame-Limit | **aus / 0** in den Zeitmessungen (`display.vsync=0`, `racing.vsync=0`, `racing.frame_limit=0`); Stills und Profilläufe ohne eigene Vorgabe (Spielstandard `game.project`: `vsync=1`) |
| Anzeige | privates verschachteltes Xwayland (kein Desktop-Scaling); Zeitmessungen: Wurzelfenster 1280×800, Fenstergröße 1280×800 bzw. 1280×720, die tatsächliche Renderauflösung steht in jedem Ergebnis (`width`/`height`) |
| Spielprofil | `racing.preferences=graphics_benchmark` (Zeitmessung), `dev-baseline*` (Stills, Profil, Ladezeit); es wird kein Spielstand geschrieben |
| Netz | jede Engine läuft in `unshare -rn` (nur Loopback) |
| GPU-Nachweis je Lauf | Engine-Log `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, `hardware=hardware`, amdgpu-fdinfo-Engine-Zeit des Engine-Prozesses (die RTX 5070 hat keinen amdgpu-Client) |

## 2. Zeitmessszenarien (`perf`)

Warm-up und Messfenster sind getrennt: **30 s Aufwärmen, danach 60 s Messfenster** ab Rennbeginn (`racing.benchmark_warmup=30`, `racing.benchmark_seconds=90`); das statische Szenario BL-P11 nutzt 3 s und 30 s. Pro Lauf eine frische Engine.

| ID | Strecke | Auflösung | Zusatz | Läufe | Zweck |
|---|---|---|---|---:|---|
| BL-P01 | Iron Chorus | 1280×800 | trocken | 5 | Referenzszene (repräsentativ) |
| BL-P02 | Razorline Riot | 1280×800 | trocken | 3 | meiste Flammen/Rauch (59 Quellen) |
| BL-P03 | Into the Cathedral | 1280×800 | trocken | 3 | Banner, Fackeln, Zuschauer |
| BL-P04 | Thunderforge | 1280×800 | trocken | 3 | Blitze, Dampf, Funken |
| BL-P05 | Frostfire Run | 1280×800 | trocken | 3 | 12 Fahrer inklusive Imani; engste Kapazitäten |
| BL-P06 | Iron Chorus | 1280×720 | trocken | 3 | zweite Zielauflösung |
| BL-P07 | Frostfire Run | 1280×720 | trocken | 3 | zweite Zielauflösung |
| BL-P08 | Frostfire Run | 1280×800 | `heavy_snow` | 3 | GPU-Schnee, Pulverschnee, Spuren |
| BL-P09 | Thunderforge | 1280×800 | `heavy_rain` | 3 | GPU-Regen, Gischt, Blitze |
| BL-P10 | Iron Chorus | 1280×800 | `heavy_rain` | 3 | GPU-Regen, Gischt auf der Referenzstrecke |
| BL-P11 | Iron Chorus | 1280×800 | Startaufstellung, statisch | 3 | 12 sichtbare Fahrer ohne Rennen |

Ein Lauf zählt nur, wenn: RENDER_BENCHMARK im Renn-Fenster (`sample_scope=racing`, `racing_valid`), GPU-Nachweis vollständig, Renderauflösung = angefordert, keine fremde Engine, **fremde CPU-Last ≤ 8 %**, Bildschirm vor und nach dem Lauf nicht gesperrt. Verworfene Läufe bleiben als `*.rejected-attemptN.json` im Rohdatenordner.

## 3. Standbild-Sitzungen (`stills`)

Pro Strecke fünf Sitzungen (60 Bilder), je eine frische Engine mit eigenem Kamera-/Startplan (Kamera: die Spielkamera, `racing.cap_plan` nur für Wetter, Zuschauer und Boxengasse).

| Sitzung | Auslöser (aus dem Engine-Log) | Szenen |
|---|---|---|
| `dry` | Phase `countdown` + 2,2 s · Phase `racing` + 1,4 s · Rennzeit 20 s · erstes `drift_start` des Menschen + 0,7 s · erstes `jump` + 0,35 s · erstes `jump_landing` + 0,1 s | `grid`, `launch`, `drive`, `drift`, `jump`, `landing` |
| `weather` | Rennzeit 18 s und 32 s, Kamera `chase` → `low` ab 24 s; stärkster erlaubter Niederschlag der Strecke: `heavy_rain` (Iron Chorus, Razorline Riot, Thunderforge), `heavy_snow` (Frostfire Run), `racing.weather_state=rain` auf Into the Cathedral (dort ist `heavy_rain` nicht erlaubt) | `weather_chase`, `weather_low` |
| `finish` | Review-Start 7 Knoten vor der Ziellinie (`racing.review_node`), Rennzeit 1,5 s | `finish_line` |
| `crowd` | Review-Start 8 Knoten vor dem Knoten, der der Zuschauer-Gruppe mit dem kleinsten Abstand zur Ideallinie am nächsten liegt, Kamera `high`, Rennzeit 2,5 s | `crowd` |
| `pit` | Review-Start in der Boxengasse (`racing.review_pit=40`, `racing.review_speed=5`), **ohne Autoplay** (`racing.autoplay=0`) und mit `racing.weather=off`, Kamera `pit` → `pit_high` ab 3 s, Rennzeit 1,5 s und 4,5 s | `pit_lane`, `pit_lane_high` |

**Grenzen (ehrlich):** `finish`, `crowd` und `pit` sind Art-Review-Starts (Feld geparkt, nur der Mensch fährt): sie zeigen die Orte, nicht ein fahrendes Feld. Das **Ziel des Rennens** (Zielflagge, Ergebnisse) und der **Boxenstopp mit Crew** (Service) sind nicht erfasst: die Fixtures `ai_pitstop`/`pitstop` rücken laut Sprint 6 nicht über den Anfangszustand vor (`docs/engineering/sprint-6/03-debug-scenarios.md`), ein Stopp tritt im trockenen Headliner-Feld nicht auf. Sprung und Landung kommen nur auf Strecken vor, auf denen der Autoplay-Mensch in der Sitzungszeit eine Rampe nimmt; fehlende Szenen stehen im Manifest mit Grund.

## 4. Engine-Profilbilder (`profile`)

`racing.profile_dump=1` (Entwicklerschalter des Spiels): vier Profilbilder bei Rennzeit 10 bis 14,5 s, danach beendet sich die Engine. Aus jedem Bild werden `rmtp_DrawCalls`, `rmtp_ParticlesAlive`, `rmtp_ParticleVertexCount`, `rmtp_ModelVertexCount`, Komponentenzähler, Prozessspeicher und Lua-Speicher gelesen. 2 Läufe je Szene (fünf Strecken trocken, drei Wetterszenen). Das Profil verlangsamt die Engine; **diese Läufe liefern keine Frame-Zeiten**.

## 5. Ladezeit (`loadtime`)

3 Starts je Strecke: Zeit von der Prozess-Erzeugung bis zum Ereignis `phase=countdown` (Rennwelt gebaut) und bis `phase=racing`.

## 6. Quelle VFX-01 bis VFX-11

Die Paketvorgabe verweist auf „Quellvorgabe VFX-01 bis VFX-11“. Diese Vorlage liegt weder im Repository noch im Paketordner (`SPRINT_3_MASTERPLAN.md` nennt sie nur als „Quellvorlage“). **Die Zuordnung der IDs `BL-P01…BL-P11` zu `VFX-01…VFX-11` ist damit BLOCKED.** Die Szenarien oben sind aus den Szenenarten der Paketvorgabe abgeleitet (normale Fahrt, Drift, Sprung, Start, Ziel, Wetter, Publikum, Boxen). AP-22 muss entweder diese IDs wiederverwenden oder die Vorlage liefern lassen.

## 7. Befehle (reproduzierbar)

```sh
./tools/defold build                                               # Archiv + Debug-Engine, sauberer Baum
python3 tools/vfx_baseline.py facts    --out build/vfx-baseline/ap03
python3 tools/vfx_baseline.py stills   --out build/vfx-baseline/ap03
python3 tools/vfx_baseline.py profile  --out build/vfx-baseline/ap03
python3 tools/vfx_baseline.py loadtime --out build/vfx-baseline/ap03
python3 tools/vfx_baseline.py perf     --out build/vfx-baseline/ap03     # wartet auf einen ruhigen Rechner
python3 tools/vfx_baseline.py report   --out build/vfx-baseline/ap03 --csv docs/engineering/vfx-sprint-3/baseline/baseline-perf.csv
python3 tools/vfx_baseline.py assemble --out build/vfx-baseline/ap03 --images docs/engineering/vfx-sprint-3/baseline/images
```
