# Blender-Upgrade 5.2.4 LTS und 5.3.0 (Phase A)

Stand: 2026-11-11. Rohdaten: `00-sprint-log.md`, `benchmarks/blender-5.3/`. Rollback: `rollback.md`.

## 1. Ausgangszustand (A1)

| Punkt | Befund |
|---|---|
| Installationsart | **nativer Tarball** `~/.local/opt/blender-5.2.2-linux-x64` (5.2.2 LTS, Build 2026-09-15, hash `d13f752e3b9c`). **Kein Flatpak-Blender** (`flatpak list` ohne Blender), kein RPM — entgegen `docs/blender-mcp.md` (alt). |
| Aufgerufen von | Symlink `~/.local/bin/blender` → 5.2.2; Live-Session (PID seit 8. Nov), Claude Code/Codex/OMP über den MCP, `./tools/assets build` (`${BLENDER:-blender}`), `blender-run.sh` (`RIFF_BLENDER_MODE=auto`: natives `blender` zuerst) |
| Profil | `~/.config/blender/5.2/` (`userpref.blend` 181 KB, `bookmarks.txt`, `recent-files.txt`, `platform_support.txt`, `scripts/addons/blender_mcp.py`, leerer `extensions/.cache`) |
| Desktop-Verknüpfung | keine (`blender.desktop` nur im Tarball) |
| Erweiterungen | keine; MCP als Legacy-Add-on |
| Python | 3.13.13 |
| Exportskripte | `tools/blender/*.py` (Verlauf), `tools/blender/mika_export.py`, `tools/assets build` (headless, einziger erlaubter Headless-Lauf), Live-MCP-Exporte |
| Hardware | RTX 5070 Laptop (615.78.08, Vulkan 1.4.351) + Radeon 890M (RADV, Mesa 26.2.5, Vulkan 1.4.354) |
| Sicherung | `~/.cache/blender-upgrade-sprint-20261111/backup/` (5.2-Profil, Stack-MCP-Konfigurationen, Wrapper, Symlink-Ziel; SHA-256-Liste `backup.sha256`) |

## 2. Bereitstellung (A2/A3)

Offizielle Tarballs von `download.blender.org`, SHA-256 gegen **zwei** Quellen verglichen (Origin + Mirror `mirror.clarkson.edu`; `www.blender.org` liefert nur eine HTML-Seite, keine Prüfsumme). Blender signiert Tarballs nicht; die Prüfsumme belegt Unversehrtheit, nicht Urheberschaft.

| Build | Datei | SHA-256 | Größe | Version (`--version`) |
|---|---|---|---:|---|
| 5.2.4 LTS | `blender-5.2.4-linux-x64.tar.xz` | `2fd14c50987426897ba60237ee996edf2b4151f4b1a72a460ca20be58c1d2d86` | 385 047 680 B | 5.2.4 LTS, hash `cd5dc428cce1`, Build 2026-11-10 |
| 5.3.0 stable | `blender-5.3.0-linux-x64.tar.xz` | `dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05` | 406 944 100 B | 5.3.0, hash `02f0899d78e3`, Build 2026-11-10 (Release 2026-11-10) |

Keine Nightly/Alpha/Beta. Installation: `tar -xJf` in `~/.local/opt/` (parallel zu 5.2.2), **keine** systemweiten Paket-/Treiberänderungen. Versionserkennung für Skripte reproduzierbar über die Launcher `blender-5.2`, `blender-5.3`, `blender-5.2.2` (Symlinks auf die jeweilige Binary; Blender findet sein Datenverzeichnis neben der Binary).
Das 5.3-Profil `~/.config/blender/5.3/` enthält `scripts/addons/blender_mcp.py` (byte-identisch zur produktiven Datei) und den von Blender selbst erzeugten Cache `extensions/.cache/compat.dat`; `userpref.blend` wurde bewusst nicht angelegt, damit Blender beim ersten Start „5.2-Einstellungen übernehmen" anbieten kann. Keine Add-ons wurden unkontrolliert übernommen.

## 3. Test unter Fedora (A4) — gemessen

Alle Headless-Läufe mit isolierten `BLENDER_USER_CONFIG/SCRIPTS/EXTENSIONS`-Profilen (das Nutzerprofil blieb unberührt).

| Test | 5.2.2 | 5.2.4 LTS | 5.3.0 |
|---|---|---|---|
| Start (headless + GUI) | ok | ok | ok (Vulkan und OpenGL) |
| Python-Skriptausführung | 3.13.13 | 3.13.13 | 3.13.13 |
| glTF-Exporter | v5.2.40 | v5.2.41 | v5.3.43 |
| 309 Projekt-`.blend` öffnen | — | **309/309**, 0 Fehler/Warnungen, 270 s gesamt | **309/309**, 0 Fehler/Warnungen, 236 s gesamt; alle Summen identisch (1 734 441 ausgewertete Dreiecke) |
| Animation Playback (Mika `drive_idle/left`, `defeat`, 165 Frames, Pose-Matrizen-Hash) | identisch | identisch | identisch (Vulkan **und** OpenGL) |
| EEVEE headless (Mika + Kart, 720², 32 Samples) vs 5.2.4 | — | Referenz | OpenGL: max. 1/255; Vulkan: 0,032 % der Pixel > 2/255 (Kanten-AA) |
| Render-Zeit EEVEE (720², 32 Samples), Kaltstart / warm | 0,67 s / 0,182 s | 0,60 s / 0,183 s | OpenGL 0,62 s / 0,230 s · Vulkan 1,14 s / **0,149 s** (allererster Render mit leerem Shader-Cache: OpenGL 3,6 s, Vulkan 8,4 s) |
| 9 Mehrfachansichten (Fahrer/Kart) vs 5.2.4 | — | Referenz | OpenGL max. 2/255 · Vulkan ≤ 0,082 % der Pixel > 2/255 |
| GLB-Export (11 Assets) | bitgleich | bitgleich | bitgleich (siehe `blender-export-comparison.md`) |
| 30 Export-Zyklen (Draco/plain im Wechsel), RSS-Wachstum | — | +3,8 MiB | +1,1 MiB |
| 30 Import+Purge-Zyklen, RSS-Wachstum | — | +16,7 MiB (0,56/Import) | +15,7 MiB (0,52/Import) |
| MCP-Selbsttest (21 Prüfungen) | — | 21/21 | 21/21 |

**GPU-Auswahl (5.3, GUI, tatsächlich gemessen über `gpu.platform`):**

| Backend | gewähltes Gerät |
|---|---|
| Vulkan (5.3-Default, `gpu_preferred_device = AUTO`) | **NVIDIA GeForce RTX 5070 Laptop GPU** (Treiber 615.78.08) |
| OpenGL (`--gpu-backend opengl`) | **AMD Radeon 890M** (radeonsi, Mesa 26.2.5, 4.6 Core) |

5.2.2 lief laut `platform_support.txt` per OpenGL auf der Radeon 890M. Blender darf für Modellierung/Rendering die RTX 5070 nutzen (5.3-Vulkan tut das automatisch); **für die Defold-Spielbenchmarks bleibt die Radeon 890M die Referenz** (alle Defold-Läufe: `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`). Vulkan vs OpenGL ist über die dokumentierte Startoption `--gpu-backend vulkan|opengl` reproduzierbar vergleichbar; keine Treiberänderung.

## 4. Entscheidung zur Produktionsumstellung

* **Stand nach Wunsch des Owners (2026-11-11, nach dem Sprint): nur Blender 5.3.0 bleibt installiert.** `~/.local/bin/blender` und `blender-5.3` → 5.3.0; `blender-5.2`, `blender-5.2.2` und die Installationen 5.2.2/5.2.4 wurden entfernt (re-downloadbar). Zuvor war 5.2.4 kurz Standard (nach dem Rebuild-Gate: 24/24 GLBs bitgleich). **Folge (am Abend aufgelöst):** `./tools/assets build` war bis FR-7 blockiert; der Patch ist angewendet (`5796a91`) und alle fünf Strecken sind mit 5.3.0 neu gebaut (`98f5a5d`, 110/110 Chunk-GLBs BIN-bitgleich). Das Profil `~/.config/blender/5.2/` blieb erhalten (Quelle für „5.2-Einstellungen übernehmen“).
* **5.3.0 ist qualifiziert (Export, MCP, Mehrfachansichten, Strecken-Rebuild) und seit dem Abend die Produktion** (FR-4/FR-7 erledigt, `open-issues.md`): einziger installierter Build, Live-Session 5.3.0 mit MCP-Add-on 2.2.7, `./tools/assets build` mit dem 5-Zeilen-Patch gegen die Attribute-Knoten-Änderung des 5.3-glTF-Importers (`blender-export-comparison.md` §3).
* **Live-Session:** Der zu Sprintbeginn laufende Blender (PID 1771272, 5.2.2, Port 9876) wurde **um 17:40:13 sauber beendet** (Journal: `BlenderMCP addon unregistered`, `Blender quit`, kein Absturz, kein OOM) — nicht durch diesen Sprint (der Sprint hat die Session nie angefasst; die Szene war leer/ungespeichert). (Nachtrag: die Live-Session wurde am Abend als Blender 5.3.0 neu gestartet, `get_addon_status` → 5.3.0, Protokoll 15, `up_to_date: true`.)
