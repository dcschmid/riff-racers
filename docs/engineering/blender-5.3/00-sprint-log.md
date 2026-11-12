# Sprint-Log — Blender 5.3 / MCP / Skills / Defold 1.14.1 (laufend)

Branch `sprint/blender-5.3-pipeline` (Worktree `../riff-racers-blender53`), Basis `main @ 34d8069`. Alle Zahlen stammen aus Läufen dieses
Sprints; Rohdaten liegen unter `build/scratch/blender53/` (nicht versioniert) bzw. in `benchmarks/blender-5.3/` (versioniert, sobald erzeugt).
Dieses Log wird am Ende in die Einzeldokumente (`blender-upgrade.md` usw.) überführt.

## Ausgangszustand (Phase A1/B1)

| Punkt | Befund |
|---|---|
| Blender | **nativer Tarball** `~/.local/opt/blender-5.2.2-linux-x64` (5.2.2 LTS, hash d13f752e3b9c), Symlink `~/.local/bin/blender`. **Kein Flatpak-Blender** (Flatpak-Liste ohne Blender), kein RPM. |
| Profil | `~/.config/blender/5.2/` (userpref.blend, bookmarks, recent-files, `scripts/addons/blender_mcp.py`, leerer `extensions/.cache`) |
| Live-Session | PID 1771272 seit 8. Nov, MCP-Add-on lauscht **127.0.0.1:9876** (nur Loopback). Szene leer + ungespeichert. Wurde **nicht** angefasst. |
| MCP | `mcp-for-blender@2.2.0` (PyPI, `uvx`, Server-Python 3.14), Add-on = gebündeltes 2.2.0 (sha256 `b4c17eb8…`), Protokoll 13, Safe Mode an, Telemetrie aus |
| Pin-Stellen | `~/.local/share/frontend-ai-stack/mcp/private-blender.json` (Claude, via `claude-private --mcp-config`), `~/.local/bin/codex-private` (`-c mcp_servers.blender=…`), `~/.omp/profiles/private/agent/mcp.json` (OMP). Quelle aller drei: Stack-Repo `dev-setup/frontend-ai-optimized-stack` (`payload/bin/codex-private`, `setup-global-mcps.sh` mit Assertion auf `2.2.0`, `scripts/migrate_global_blender.py`). |
| Doku-Drift | `docs/blender-mcp.md` beschreibt noch Flatpak + 2.1.9 + `/home/daniel/...` — stimmt nicht mehr mit der Maschine überein. |
| GPU | RTX 5070 Laptop (Treiber 615.78.08, Vulkan 1.4.351) + Radeon 890M (RADV, Mesa 26.2.5, Vulkan 1.4.354) |
| Projekt-Skills | 94 externe Blender-Skills (`arjun988/blender-skills` 1.3.0, rev 8f778d2, MIT, lock-Datei) unter `.claude/skills`, plus eigene `riff-racers-3d`, `riff-racers-blender-asset`, `riff-racers-reference-to-3d` |

## Installation (Phase A2/A3)

* Offizielle Tarballs von `download.blender.org`, SHA-256 gegen **zwei** Quellen geprüft (Origin + Mirror `mirror.clarkson.edu`; `www.blender.org` liefert nur eine HTML-Seite).
  * `blender-5.2.4-linux-x64.tar.xz` `2fd14c50987426897ba60237ee996edf2b4151f4b1a72a460ca20be58c1d2d86` (385 047 680 B) — 5.2.4 LTS, hash cd5dc428cce1
  * `blender-5.3.0-linux-x64.tar.xz` `dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05` (406 944 100 B) — 5.3.0 (veröffentlicht 2026-11-10), hash 02f0899d78e3
* Entpackt nach `~/.local/opt/blender-5.2.4-linux-x64` und `…/blender-5.3.0-linux-x64`; 5.2.2 bleibt erhalten.
* Neue Symlinks: `~/.local/bin/blender-5.2` (→5.2.4), `blender-5.3` (→5.3.0), `blender-5.2.2` (→5.2.2). **`~/.local/bin/blender` zeigt weiterhin auf 5.2.2** (Produktion nicht umgestellt).
* Backup vor jeder Änderung: `~/.cache/blender-upgrade-sprint-20261111/backup/` (5.2-Profil, Stack-Konfiguration, Wrapper, Symlink-Ziel).
* Add-on (identisch zum Live-Stand, sha `b4c17eb8…`) nach `~/.config/blender/5.3/scripts/addons/blender_mcp.py` kopiert (neues Verzeichnis; `userpref.blend` bewusst nicht angelegt, damit Blender beim ersten Start „Einstellungen von 5.2 übernehmen" anbieten kann).

## Qualifikation A4 (alles gemessen)

| Test | Ergebnis |
|---|---|
| Python | 3.13.13 in 5.2.2, 5.2.4 und 5.3.0 |
| glTF-Exporter | 5.2.2: v5.2.40 · 5.2.4: v5.2.41 · 5.3.0: v5.3.43 |
| GUI-Start 5.3 | Vulkan (Default): **NVIDIA RTX 5070** gewählt (`gpu_preferred_device=AUTO`); `--gpu-backend opengl`: **Radeon 890M** (radeonsi, Mesa 26.2.5). Beide starten ohne Fehler. |
| Projekt-.blend öffnen | **309/309** Dateien in 5.2.4 und 5.3.0 ohne Fehler/Warnung; alle Summen (Objekte, Meshes, Materialien, Actions, Armaturen, Modifier, ausgewertete Dreiecke = 1 734 441) identisch |
| Animation | Pose-Matrizen aller 165 Frames (drive_idle/left, defeat) → identische Hashes in 5.2.4, 5.3 (Vulkan) und 5.3 (OpenGL) |
| EEVEE headless (Mika+Kart, 720², 32 Samples) | 5.3 OpenGL vs 5.2.4: max. Abweichung 1/255; 5.3 Vulkan: 0,032 % der Pixel > 2/255 (Kantenglättung), Mittelwert 0,015/255. Kaltstart-Renderzeit (inkl. Shader): 5.2.4 0,6 s · 5.3 OpenGL 3,6 s · 5.3 Vulkan 8,4 s. |

## Exporter-Optionen 5.2.4 → 5.3 (programmatisch verglichen, `dump_gltf_ops.py`)

* 5.2.2 ↔ 5.2.4: **identisch** (110 Export-, 20 Import-Optionen).
* Entfernt in 5.3: `at_collection_center`, `export_image_add_webp`, `export_image_webp_fallback`. **Im Projekt unbenutzt** (grep).
* Neu in 5.3: `collection_center_mode` (WORLD_ORIGIN, CENTER_MASS, OBJECT_POSITION, INSTANCE_OFFSET), `collection_center_object`, `export_image_add_compressed_images`,
  `export_compressed_images_type` (WEBP|KTX2), `export_compressed_images_fallback`, `export_use_ktx_compression`, `export_ktx_zstd_level`, `export_pointclouds`; Import: `import_ktx_texture`.
* Keine geänderten Defaults gemeinsamer Optionen.

## Export-Matrix Variante A0 (5.2.2) / A (5.2.4) / B (5.3.0), unveränderte Optionen

Rezept = `tools/blender/mika_export.py::_export` + Playbook-Clip-Rezept (`tools/blender_upgrade/export_matrix.py`). 11 Exporte (Mika-Mesh, Hard-Rock-Kart-Body, 4 Mika-Clips, Pit-Chief Mesh + 2 Clips, Technician Mesh + Clip):

* **Alle 11: `hard differences = []`, Binärchunk bitgleich** über 5.2.2/5.2.4/5.3.0; einziger Unterschied ist der Generator-String im JSON.
* **4 von 4 Mika-Clips (`drive_idle`, `drive_left`, `drive_accel`, `defeat`) sind bitgleich zu den ausgelieferten `assets/processed/drivers/mika-blaze-animations/*.glb`.**
* Ausgelieferte Mesh-GLBs stammen aus dem Live-MCP-Rezept (Sitzpose als Bind-Pose, alle 5 Szenen exportiert → 113 statt 57 Knoten) und sind mit dem Headless-Rezept nicht bitgleich reproduzierbar; Kart-Body: Geometrie/BBox/Vertices identisch, nur Knoten/Szenen-Artefakt.

## MCP (Phase B)

* PyPI-Wheels geladen und **gegen die PyPI-Digests geprüft, ohne ausgeführt zu werden**: 2.2.0 `160eb5e0…`, 2.2.7 `2fd2ad6f9304f8217167c08dc61c18642bc08a9f43fb2c3988eee4851640472c` (hochgeladen 2026-11-04).
* 2.2.0 → 2.2.7: Server-Änderungen nur Generatoren (Tripo-Eigenschlüssel, Meshy-Pose) + Telemetrie-Metadaten; Add-on: neue **Bind-Address**-Option (Default `localhost`; Nicht-Loopback nur mit „Allow Remote Connections"), SSRF-Härtung beim Bildabruf, Tripo. `safe_mode.py` unverändert. Keine Blender-5.x-spezifischen Änderungen. **Add-on-Protokoll 13 → 15.**
* Selbsttest (`mcp_selftest.py`, 21 Prüfungen: Verbindung, Szene, Objekt, Transform, Material, Mesh-Daten, Kamera, `look` ×2, Render, bmesh, Speichern, GLB, Safe-Mode-Ablehnung, Laufzeit-/Syntaxfehler, ungültiges Argument, Gesundheit nach Fehlern, Blender-aus, **Reconnect derselben Session nach Neustart**, saubere neue Szene) gegen isolierte Instanzen auf Port 9877:

| Blender | Server | Add-on | Ergebnis |
|---|---|---|---|
| 5.3.0 | 2.2.0 | 2.2.0 (Prod.) | 21/21 |
| 5.3.0 | 2.2.7 | 2.2.7 | 21/21 |
| 5.3.0 | 2.2.7 | 2.2.0 | 21/21 (`up_to_date:false`, Warnung) |
| 5.3.0 | 2.2.0 | 2.2.7 | 21/21 (`up_to_date:true`) → Rollout „erst Add-on, dann Server-Pin" möglich |
| 5.2.4 | 2.2.0 | 2.2.0 | 21/21 |
| 5.2.4 | 2.2.7 | 2.2.7 | 21/21 |

* **Entscheidung (siehe `blender-mcp-upgrade.md`):** 2.2.7 ist technisch kompatibel, bringt dem Projekt aber keinen Funktionsgewinn; der Pin ist an vier Stellen im Stack-Repo verankert (Assertion in `setup-global-mcps.sh`). Kein Handedit der generierten Dateien — als Stack-Release zur Freigabe vorbereitet.

## Nachtrag (Zeitleiste der späteren Schritte; Details in den Berichten)

| Zeit (2026-11-11) | Ereignis |
|---|---|
| ≈ 15:46–16:15 | Installation, Qualifikation A4, Export-Matrix, MCP-Selbsttest (6 Paarungen) |
| ≈ 16:15–16:45 (ungefähr) | Draco/KTX2/WebP/PBR im Mini-Defold-Projekt; Meshopt-Download vom Auto-Modus blockiert (nicht umgangen) |
| 16:47–16:55 | Resource-Profiling aller fünf Strecken (15 Läufe), Spiel-Build mit 5.3-Exporten (29 253/29 254 Dateien identisch) |
| ≈ 16:52–17:41 | etablierter Rebuild `frostfire_run`: 5.2.2 (1232 s) und 5.2.4 (1196 s) bitgleich zum committeten Stand |
| 17:00–17:30 | Skills: Kamera-Gate, Symlink, Versionsfixes; Claude-Code- und Codex-Test; Mehrfachansichten 5.2.4/5.3 |
| 17:40:13 | Live-Blender (PID 1771272) sauber beendet — nicht durch den Sprint (Journal) |
| 17:41 | `~/.local/bin/blender` → 5.2.4 LTS (nach dem Rebuild-Gate) |
| 17:42 | **5.3-Rebuild scheitert** (`'ShaderNodeAttribute' object has no attribute 'layer_name'`, `circuit_chunks.py:58`) — Ursache: der glTF-Importer von 5.3 legt einen `Attribute`- statt `Color Attribute`-Knoten an |
| 17:50 | Fix in `tools/blender/circuit_chunks.py` (beide Knotentypen); 5.3-Chunk `c01_start` bitgleich zum committeten und zu 5.2.4 |
| 17:56 | vollständiger 5.3-Rebuild + Smoke-Test der vier anderen Strecken im Hintergrund |

## Abend: FR-1…FR-7 nach „mach das alles bitte“ (2026-11-11)

Zeiten aus Commit-Stempeln, Prozess-Startzeiten, Status-Dateien und Cache-Dateien; wo nur die Reihenfolge belegt ist, steht keine Uhrzeit.

| Zeit | Ereignis |
|---|---|
| 20:38 | Pipeline-Patch erneut angewendet (`5796a91`, 20:38:07); `gltfpack 1.3` entpackt (20:38:38, Digest vorher geprüft); **fünf parallele Strecken-Rebuilds** gestartet (je eigener Worktree, `nice 10`) |
| 20:43–20:44 | FR-2: Stack-Release v3.15.1 (Branch `blender-mcp-2.2.7`, Commit 20:43:36; am 2026-11-12 nach `origin/main` gepusht), Add-on 2.2.7 in das 5.3-Profil (20:43:54), **Blender 5.3.0 als Live-Session gestartet** (20:44:12; erste MCP-Verbindung scheiterte einmal, die Wiederholung lieferte Protokoll 15, `up_to_date: true`) |
| 20:46 | FR-5: Defold-MCP-Toolchain (`doctor.sh --setup`: dmengine 1.14.1, 20:46:41; bob.jar-SHA = Pin; API-Referenz 3428 Elemente). Ein versehentlich mit `--version` gestarteter `dmengine` lief weiter und wurde per PID beendet (ein `pkill -f` traf dabei die eigene Shell, Exit 144) |
| 20:51–21:03 | Rebuilds fertig: Razorline 20:51:36 (803 s), Iron Chorus 20:52:32 (859 s), Thunderforge 20:58:23 (1210 s), Cathedral 20:59:03 (1251 s), Frostfire 21:03:21 (1509 s); je Strecke `verify_rebuild.py`: **110/110 GLBs BIN-bitgleich** |
| 20:59–21:07 | FR-1: A/B-Builds der Cubemap-Profile (`base`, `tc_only`, `skybox`, …): das Flag allein ändert nichts; das erste Profil ließ sechs andere Texturen Mipmaps bekommen → Catch-All-Eintrag; ein `OS_ID_GENERIC`-Eintrag überstimmte den Linux-Eintrag → entfernt |
| 21:08–22:08 | FR-1: Sky-Probe in mehreren Iterationen. **Messfehler gefunden und behoben** (alle Himmels-Modelle gleichzeitig gezeichnet; Zeittakt Engine ↔ Aufnahme; veraltete Frames) → Handshake + Zähler-Marker, Rauschgrenze 0; die früheren Vergleiche wurden verworfen |
| 21:20 | Commits `4d2897f` (Prüfwerkzeug, Nachweise) und `98f5a5d` (115 neu gebaute Asset-Dateien); Rebuild-Worktrees entfernt |
| ≈ 21:22 | FR-2-Prüfung über die echten Wege: `claude-private -p` und `codex-private exec` → Blender 5.3.0, Protokoll 15, `up_to_date: true` |
| 21:40 | FR-5: Build über den MCP unter 1.14.1 (40,2 s); stock-Engine-Banner `Defold Engine 1.14.1 (ee283d4)`; Port 8001 gehört `tinycontext` |
| 21:42 | Commits `6709327` (Versionsangaben) und `7b31f81` (Berichte, Meshopt, FR-6) |
| 22:03–22:11 | FR-1: Vollspiel-A/B (3 Varianten × 5 Strecken × 3 Läufe): VRAM −21 MiB, Ladezeit +46…+211 ms |
| 22:13 | Commit `d086933` (FR-1: Bericht, Opt-in-Patch, Probe); 22:14 Gesamtvalidierung des Endstands gestartet (`./tools/validate`, QA-Venv des Hauptbaums, `nice 10`) |
