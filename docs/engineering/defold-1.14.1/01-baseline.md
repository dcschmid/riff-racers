# Defold 1.14.1 Migration — Baseline (Phase A2)

Stand: 2026-11-10. Zustand VOR dem Engine-Wechsel. Alle Werte aus dem echten
Repository/Werkzeuglauf, nicht aus Modellwissen.

## 1. Git und Projektzustand

| Punkt | Wert |
|---|---|
| Branch (Baseline) | `main` |
| Commit | `afc55105b5aae2cebf7e8759b7924341e6a9416f` |
| Arbeitsbaum | ~362 Pfade geändert (aktive Demo-Arbeit), u. a. `game.project` uncommitted: `collection.max_instances` 2048 → 4096 |
| Migrationszweig | `migration/defold-1.14.1` als Worktree `../riff-racers-1141` (identischer Inhalt, isolierter Build) |

Die uncommittete Änderung an `game.project` (4096) ist im Kandidaten identisch
vorhanden — Level-1-Vergleich (nur Engine-Version unterschiedlich) bleibt erhalten.

## 2. Engine und Toolchain (vorher)

| Punkt | Wert |
|---|---|
| Engine-Pin | Defold **1.14.0**, sha1 `a81dbb0478e8b73931dc2d671563204f6ac0ef82` (`tools/defold-version.json`) |
| Bob | `bob.jar` SHA-256 `90da834167c21be956af2be5a2a64b2ee1e16ad980dfa99f35a6b26516958d0f`, Download `https://d.defold.com/archive/<sha1>/bob/bob.jar`, Cache `.cache/defold/bob.jar` |
| Engine-Binary | `build/engines/debug/combined/x86_64-linux/dmengine` (Manifest-Build über Defolds Remote-Build-Service, Pin wie oben) |
| Java | OpenJDK 25.0.4.1 (Red_Hat) — erfüllt Bob/Engine-Anforderung Java 25+ |
| Buildweg | `./tools/defold build` → `tools/defold_build.py` (Bob `--platform x86_64-linux --variant debug --archive --binary-output`), Lock `build/.defold.lock` |
| Native Extensions | keine im Projekt selbst; Automation-Bridge ist ein externer Extension-Zip (`extension-automation-bridge` 2.6.0, debug-only, opt-in via `--bridge`) und nutzt `dmWebServer::AddHandler` in ihrem eigenen Quellcode |

## 3. Build-/Test-Ergebnisse (Baseline)

| Prüfung | Ergebnis |
|---|---|
| `./tools/defold build` (1.14.0) | **Erfolg** (Exit 0, warm 32 s; Engine-Artefakt aus lokalem Bestand) |
| `./tools/validate` | **FEHLERHAFT VOR DER MIGRATION**: `FAIL: atmosphere: iron_chorus: bank overlaps a jump, hazard, route or grid grid safety area at node 143` (Content-Fehler, unabhängig von der Engine; Exit 1 nach ~200 s) |
| `./tools/riff-capacity check` | VERDICT UNKNOWN — kein FAIL/WARN; UNKNOWN nur für `particle_fx.max_particle_count`, `resource.max_resources`, `rig.max_instance_count`, `sound.max_sound_instances`; Hinweis auf uncommitted `collection.max_instances` |
| `./tools/defold smoke` | RUNTIME PASS (Xvfb-diagnostisch, dokumentiert als CPU-Rasterisierungs-Lauf; 5 Fahrer, Bullet-Queries, 3 Runden) |
| `tools/render_audit/benchmark.py` GPU-Benchmarks | **BLOCKED** — Harness braucht `wmctrl` (Fenstergrößen-Fixierung), fehlt auf Fedora 44 → `FileNotFoundError` nach Fenstersuche; keine RENDER_BENCHMARK-Werte. Nicht als BaselineMesswert erfunden. |

## 4. Kapazität / Limits (Stand des echten Baums)

Aus `docs/DEFOLD_CAPACITY_MANAGEMENT.md` + `riff-capacity check` (12 Fahrer):

- `model.max_count = 400` (Genugtuung: Frostfire Run 310 mit Pit-Crews)
- `collection.max_instances = 4096` (uncommitted; Bedarf max 2235 Iron Chorus)
- `factory.max_count = 256` (Bedarf max 140 Thunderforge)
- `physics.max_collision_object_count = 1600` (Bedarf 1256 Iron Chorus)
- `collection_proxy.max_count = 12` (App-Welt 7)

Das gemeldete „306 gegen 304 bei Frostfire Run mit Imani" war die alte
Handformel; der Analysator maß 292 (Start) / 310 (mit 2 Pit-Services) gegen
aktuell 400. Das Factory-Limit-Problem (134–146 gegen Default 128) ist durch
256 gelöst. **Kein Limit wurde für diese Migration geändert.**

## 5. Hardware / Messtechnik (Benchmark-Ebene)

| Punkt | Wert |
|---|---|
| CPU | AMD Ryzen AI 9 HX 370 (22 Threads sichtbar, governor `powersave`) |
| iGPU | Radeon 890M (RADV STRIX1), Mesa 26.2.5, Kernel 7.2.15-200.fc44 |
| dGPU | RTX 5070 Laptop (NHWS, nicht vom Spiel genutzt) |
| Spiel-Gerät (gemessen) | `ADAPTER_FAMILY_VULKAN`, Vulkan device **AMD Radeon 890M Graphics (RADV STRIX1)** — iGPU, nicht RTX 5070 |
| Session | GNOME/Wayland (`wayland-1`), Monitor 2560×1600@165 Hz |
| RAM | 46 GiB total (MemAvailable ~16 GiB vor Runs); iGPU nutzt geteilten Systemspeicher — getrennte VRAM-Größen sind nicht sinnvoll messbar |
| Tools da | `glxinfo`, `vulkaninfo`, `mangohud`, `import`/zenity |
| Tools fehlen | `amdgpu_top`, `wmctrl`, `xprop`-Familie teils (xprop da), `xvfb-run`/`Xvfb` (QA-Runs nutzten mitgebrachten Display-Weg) |

Thermik vor Runs: GPU 52 °C, CPU 55.5 °C, NVMe 46 °C — kein Throttling.

## 6. Funktionierende Systeme (Baseline)

Fünf Strecken, zwölf Fahrer/Karts, Render 2.0 (Vulkan auf der iGPU),
Bullet 3D, GUI/HUD (SDF-Fonts Lato), Audio-System, Automation-Bridge (debug),
`validate`-Unit-Lauf ansonsten grün außer dem Atmosphäre-Fund in Abschnitt 3.

## 7. Noch nicht reproduzierbar / nicht gemessen

- FPS/Frametime/RAM-Peaks auf echter iGPU: BLOCKED (wmctrl fehlt im Benchmark-Harness; Installation wäre systemweite Änderung → Freigabe).
- BENCH-01…11 als Ganzes: Szenarien 06–11 (Boxencrew-Animation, Riff-Rewind-Dauerlast, 12 sichtbar gleichzeitig) sind nicht als autonome Harness-Szenarien implementiert; sie werden als NOT MEASURED geführt, nicht simuliert.
- Pit-Crew-Last, `sound.max_sound_instances`, `particle_fx.max_particle_count`: weiterhin nur obere Schranken (Doku Abschnitt 12, DEFOLD_CAPACITY_MANAGEMENT.md).

## 8. Referenz-Artefakte

- `build/migration/1.14.0/engines-debug/` — kopierter 1.14.0-Engine-Bestand (Rollback)
- `build/migration/1.14.0/default/` — kompilierter 1.14.0-Datenbestand
- `build/migration/1.14.0/evidence/` — Smoke/GLXINFO-Spuren
- `tools/defold-version.json` — Pin; Rollback = die drei Zeilen zurücksetzen

## 9. 1.14.1-Faktenlage (für C2, kein Baseline-Bestandteil)

Stable-Kanal bestätigt: `{"version":"1.14.1","sha1":"ee283d4dad9fa451dd6399d83602e1dc25133681"}`
(`https://d.defold.com/stable/info.json`, Stable seit 2026-11-10). Bob-SHA-256:
`f47e0d21fee84c3c1f56adfe5feb1c328f83df9e4fe26f2616a5392b9b710b45`.

`meta.properties`-Diff 1.14.0→1.14.1 (aus bob.jar, 27 Zeilen): einzige
verhaltensrelevante Änderung für dieses Projekt: `exclude_gles_sm100.default`
0→1 (GLES2/WebGL1-Shader standardmäßig aus). Projekt nutzt GLES3/GLSL 140
(`#version 140`, `textureSize`) und Linux-Vulkan/GL — keine SM100-Pfade.
Neu/sonst: `profile` (Resource-Loading-Logging), `home_indicator_mode` (iOS),
`min/max_pixel_ratio` (HTML5), `runtime_generation` deprecated (Projekt-SDF-Fonts
setzen `runtime: true` nicht; sie nutzen `output_format: TYPE_DISTANCE_FIELD`
ohne dieses Feld → keine Auswirkung).
