# Defold 1.14.1 Migration — Ausgangszustand (Phase A2)

Stand: 2026-11-11 (zweiter, unabhängiger Durchlauf). Alle Werte stammen aus Werkzeugläufen dieser Sitzung; Korrekturen am ersten Durchlauf sind
ausdrücklich als solche markiert. Fehler, die schon vor der Migration bestanden, sind mit **[vorbestehend]** gekennzeichnet.

## 1. Git und Projektzustand

| Punkt | Wert |
|---|---|
| Stand vor der Migration | `main @ afc5510` (Pin 1.14.0) |
| Migrationscommits | `8b5f8d9` (Pin + 2 Shader-Zeilen), `f476e51` (Credits-Pin), `b97f5db` (credits.lua) – **bereits auf `main` und `origin/main`** (die Aussage „Merge steht aus" im ersten Bericht war überholt) |
| Ausgangspunkt dieser Validierung | `main @ 70ed8cf` (enthält zusätzlich `collection.max_instances` 2048 → 4096, „Owner-approved") |
| Messstände | zwei **saubere Worktrees** von `70ed8cf`: Kandidat `../riff-racers-141` (Branch `migration/defold-1.14.1-validation`), Baseline `../riff-racers-140` (detached, `70ed8cf` + `git checkout afc5510 -- <5 Migrationsdateien>`, Pin 1.14.0). Gleicher Inhalt, nur die Migrationsdiff unterscheidet sich → reproduzierbar aus einem Commit. |
| Geteilter Arbeitsbaum `riff-racers/` | 221 geänderte/ungetrackte Pfade zu Sitzungsbeginn (Charakter-Reaktionen u. a.), eine zweite Sitzung arbeitet dort. **Wurde nicht verändert, nicht zum Messen benutzt.** |
| Gemessene Unterschiede zwischen den Worktrees | 5 Dateien: `tools/defold-version.json`, `game/render/lowpoly.fp`, `game/render/riff_stylized.fp`, `assets/licenses/defold/sources.json`, `game/content/credits.lua` |

Korrektur zum ersten Durchlauf: Dessen „Baseline" war `afc5510` + ein schmutziger Arbeitsbaum (≈ 362 Pfade) und ist nicht aus einem Commit
reproduzierbar. Die Level-1-Zahlen daraus sind durch die Serie in `06-performance-report.md` ersetzt.

## 2. Engine und Toolchain

| Punkt | vorher | nachher |
|---|---|---|
| Defold | 1.14.0, sha1 `a81dbb0478e8b73931dc2d671563204f6ac0ef82` | **1.14.1**, sha1 `ee283d4dad9fa451dd6399d83602e1dc25133681` |
| Bob SHA-256 | `90da8341…958d0f` | `f47e0d21…b710b45` (beide aus dem Pin heruntergeladen und geprüft) |
| Java | OpenJDK 25.0.4.1 (erfüllt „OpenJDK 25" des Bob-Handbuchs) | dasselbe |
| Build | `./tools/defold build` → Bob, Custom-Engine über den Extender (Netz) | dasselbe |
| Native Extensions im Spiel | keine | keine |
| Automation Bridge (Debug-Extension, extern) | 2.6.0 | 2.6.0 – baut und besteht den Contract-Smoke mit 1.14.1 (`04-compatibility.md`) |

## 3. Build-Ergebnisse (saubere Worktrees, Clean Build)

| Seite | Ergebnis | Dauer | Warnungen/Fehler im Log | Engine-Build (Extender) |
|---|---|---|---|---|
| Baseline 1.14.0 | Exit 0 | 40 s | 0 / 0 | 28,7 s |
| Kandidat 1.14.1 | Exit 0 | 44 s | 0 / 0 | 33,1 s |

(Warmer Bob-Ressourcencache; 1,2 GB Daten je Seite; Engine meldet zur Laufzeit `1.14.0` bzw. `1.14.1`.)

## 4. Bekannte Probleme vor der Migration

| ID | Problem | Status |
|---|---|---|
| PRE-1 **[vorbestehend]** | `tools/validate`: `FAIL: atmosphere: iron_chorus: bank overlaps a jump, hazard, route or grid safety area at node 143` (Inhalt, nicht Engine) | im ersten Durchlauf auf beiden Engines identisch festgestellt; Neuprüfung: `05-regression-tests.md` |
| PRE-2 | Komponentenlimits: gemeldete „306 gegen 304" Model-Komponenten bei Frostfire/Imani | war eine Handformel, keine Engine-Messung; siehe `08-limits-report.md` |
| PRE-3 | `particle_fx.max_emitter_count` hängt am Default 64 (Budget 52 + 12 = 100 %) | offen, freigabepflichtig (siehe `09`) |
| PRE-4 | `limits.json`/Docstrings von `tools/riff_capacity` tragen noch „1.14.0" | veraltetes Label; `verify-keys` bestätigt die Schlüssel gegen das 1.14.1-Bob |

## 5. Relevante Konfiguration (`game.project`, unverändert durch diese Arbeit)

| Schlüssel | Wert | Bedarf (12 Fahrer, Analysator) |
|---|---:|---:|
| `[collection] max_instances` | 4096 | 2131 Frostfire / 2235 Iron Chorus (mit Pit) |
| `[model] max_count` | 400 | 310 Frostfire (mit zwei Pit-Services) |
| `[factory] max_count` | 256 | 140 Thunderforge |
| `[physics] max_collision_object_count` | 1600 | 1256 Iron Chorus |
| `[collection_proxy] max_count` | 12 | 7 |
| `[particle_fx] max_count` / `max_particle_count` | 256 / 4096 | 104 / unbekannt |
| `[particle_fx] max_emitter_count` | nicht gesetzt (Default 64) | 64 (Budget) |
| `[sound] max_component_count` / `max_sound_instances` | 192 / 48 | 128 / unbekannt |
| `[resource] max_resources` | 8192 | Archiv enthält 12092 (obere Schranke, nicht gleichzeitig geladen) |
| `[light] max_count`, `native_lights` | 8, 0 | 2 |

Historie von `game.project` seit `afc5510`: **eine** Änderung (`70ed8cf`, Instanzen 2048 → 4096). Die Migrationscommits berühren `game.project` nicht.
Frühere Limit-Anhebungen (`afc5510`, `5463bba`) sind als owner-approved dokumentiert.

## 6. Hardware und Messumgebung

Vollständig in `benchmarks/defold-1.14.1/environment.json` (vom Skript `collect-environment.py` aus dem System gelesen). Korrekturen zum ersten Durchlauf:

| Punkt | Wert (gemessen) | Erster Durchlauf behauptete |
|---|---|---|
| Sitzung | **KDE Plasma / KWin, Wayland** (Fedora 44 KDE) | „GNOME/Wayland" |
| Anzeige | eDP 2560×1600@165 Hz, **Skalierung 1,5** → ein 1280×720-Fenster rendert 1920×1080 | „GNOME-Skalierung" |
| CPU | AMD Ryzen AI 9 HX 370, 24 logische CPUs, `amd_pstate` active, Governor `powersave`, EPP `power`, **`scaling_max_freq` = 2,0 GHz** (Benutzereinstellung, nicht verändert), Boost-Flag 1 | 22 Threads |
| iGPU | Radeon 890M (RADV STRIX1), Mesa 26.2.5, Vulkan 1.4.354, DPM `auto` (600/2164*/2900 MHz); Treiber-„VRAM" 16 GiB = BIOS-Carve-out von System-DRAM, GTT 23,4 GiB | — |
| dGPU | RTX 5070 Laptop: im Leerlauf (P8, 0 %, 178 MiB); nie vom Spiel benutzt (Engine-Log: `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`) | — |
| RAM | 46,8 GiB gesamt, ≈ 28 GiB verfügbar, 8 GiB Swap belegt (systemweit) | 64 GB |
| Kernel | 7.2.15-200.fc44 | — |
| Werkzeuge | vorhanden: `vulkaninfo`, `glxinfo`, `mangohud`, `Xwayland`, `ffmpeg/ffprobe`, `import`; **fehlend:** `amdgpu_top`, `wmctrl`, `xvfb-run` | — |
| Prozess-/GPU-Messung | per `/proc` (VmRSS, `smaps_rollup`-PSS, Thread-CPU) und amdgpu-**fdinfo** (`drm-engine-gfx`, `drm-memory-vram/gtt`) – `amdgpu_top` wird nicht benötigt | „NOT MEASURED" |

Hinweis „64 GB RAM": `/proc/meminfo` meldet 46,8 GiB für das Betriebssystem. Die Differenz ist plausibel der BIOS-Carve-out, den der amdgpu-Treiber als
16 GiB „VRAM" meldet (46,8 + 16 ≈ 62,8 GiB plus Firmware-Reserve). Das ist eine Schlussfolgerung, keine Messung; wichtig ist: dieser „VRAM" ist System-DRAM
und wird nie zu RSS addiert.

## 7. Funktionierende Systeme und nicht reproduzierbare Testfälle

Funktionierend (Baseline, gemessen in dieser Sitzung): fünf Strecken laden und starten mit je 12 Fahrern/Karts im Rennmodus (A/B-Serie, `racers: 12`),
Vulkan auf der Radeon 890M, Render-Benchmark, Automation-Bridge-Smoke, Probe-Features. Nicht bzw. nicht vollständig reproduzierbar: siehe `09-open-issues.md`.
