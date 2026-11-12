# Blender 5.3 / MCP / Skills / Defold 1.14.1 — Pipeline-Upgrade (Sprint 1, 2026-11-11)

Branch `sprint/blender-5.3-pipeline` (am 2026-11-12 in `main` gemergt und gepusht; der Worktree `../riff-racers-blender53` ist entfernt). Der Defold-Engine-Wechsel (1.14.0 → 1.14.1) wurde **nicht wiederholt** (`../defold-1.14.1/`).

**Gesamtstatus: abgeschlossen, mit offenen Owner-Entscheidungen** (`open-issues.md`). Nachmittag: Qualifikation von Blender 5.3.0 / 5.2.4, MCP, Skills, Defold-Messungen. Abend (nach „mach das alles bitte“): nur Blender 5.3.0 installiert, die sieben Folgepunkte FR-1…FR-7 abgearbeitet:

| ID | Auftrag | Ergebnis (Details im jeweiligen Bericht) |
|---|---|---|
| **FR-1** | Texture Profile für die Skybox-Cubemaps | **gemessen, nicht aktiviert**: −21 MiB VRAM je Rennen, aber +46…+211 ms Ladearbeit und messbare Kantenabweichung (vorab festgelegte Grenze bei Iron Day/Razorline Dusk verfehlt). Geprüfter Opt-in-Patch `patches/0002-…`. → [texture-profile.md](texture-profile.md) |
| **FR-2** | MCP-Pin 2.2.0 → 2.2.7 | **durchgeführt**: Stack-Release v3.15.1 (Repo `dev-setup`, am 2026-11-12 nach `origin/main` gepusht), drei Laufzeitdateien + Add-on 2.2.7, Live-Session neu gestartet, mit Claude Code **und** Codex über die echten Wrapper geprüft (Protokoll 15, `up_to_date: true`). → [blender-mcp-upgrade.md](blender-mcp-upgrade.md) |
| **FR-3** | Meshopt/`gltfpack` | **gemessen** (gltfpack 1.3): verlustfrei −70 % Quelldatei, Defold-Frames pixelidentisch, kein Laufzeitgewinn; quantisiert −85 %, verändert aber das Bild. Nicht in die Pipeline übernommen. → [gltf-defold-validation.md](gltf-defold-validation.md) §4 |
| **FR-4** | Produktion und Live-Session auf 5.3 | **erledigt**: 5.3.0 ist der einzige installierte Build und der Produktions-Blender (Live-Session, Export, headless `./tools/assets build`). |
| **FR-5** | Versionsangaben in AGENTS.md/CLAUDE.md | **erledigt**: Defold **1.14.1**, MCP **2.2.7**, natives Blender 5.3.0 (auch README und normative Docs); Defold-MCP-Toolchain auf 1.14.1 eingerichtet, Falle „Port 8001 gehört `tinycontext`“ dokumentiert. → [../../defold-mcp.md](../../defold-mcp.md) |
| **FR-6** | Chunks verkleinern / Laden entkoppeln | **gemessen, nicht umgesetzt**: verlustfrei entfernbar sind nur 0,26 % der Vertices (≈ 25 ms über alle Strecken); die Rennszene lädt bereits per `async_load`. → [resource-profiling.md](resource-profiling.md) §5a |
| **FR-7** | Pipeline-Patch + Neubau der fünf Strecken | **erledigt**: Patch angewendet (`5796a91`), alle fünf Strecken mit 5.3.0 neu gebaut (`98f5a5d`): **110/110 Chunk-GLBs BIN-bitgleich** zum bisherigen Stand, Manifeste in zwei Schlüsseln geändert; der Defold-Build des Endstands hat 0 geänderte Modell-/Shader-/Texturdateien gegenüber der Baseline. → [blender-export-comparison.md](blender-export-comparison.md) §3 |

Validierung des Endstands: `./tools/validate` auf dem Endstand (gestartet auf `d086933`; danach nur Berichte, die Korrektur an `verify_rebuild.py` und Nachweisdateien): **Exit 0**, **114 PASS-Blöcke** (dieselbe Menge wie im ersten Lauf auf dem Branch), **348 Unittests OK (2 übersprungen)**, keine „stale“-/„changed: run ./tools/assets build“-Meldung (die fünf Manifeste sind frisch). Die Zeilen `FAILED:`/`BLOCKED:` im Log sind Beispiel-Reports der QA-Workflow-Unittests in einem Temp-Verzeichnis. Wanduhrzeit nicht aussagekräftig (der Rechner war zwischendurch im Standby, gut 70 CPU-Minuten). `./tools/defold build`-Code (`defold_build.build`) für den Endstand: Exit 0, 0 Warnungen, 43 s. `smoke`/`input-smoke` wurden **nicht** ausgeführt: weder Render-, Physik-, Gameplay- noch Input-Code wurde geändert, und die kompilierten Modell-/Shader-/Texturdaten sind byte-identisch zur Baseline (`benchmarks/blender-5.3/track-rebuild/defold-build-final-vs-baseline.json`). Log: `benchmarks/blender-5.3/validate-final-sprint-branch.log`.

| Dokument | Inhalt (Phase) |
|---|---|
| [blender-upgrade.md](blender-upgrade.md) | Ausgangszustand, Installation 5.2.4 LTS + 5.3.0, Fedora-/GPU-Tests (A) |
| [blender-mcp-audit.md](blender-mcp-audit.md) | wer startet welchen MCP, wo der Pin liegt (B1) |
| [blender-mcp-upgrade.md](blender-mcp-upgrade.md) | 2.2.0 → 2.2.7 geprüft, 6 Paarungen × 21 Tests, Rollout und Client-Prüfung (B2–B5, FR-2) |
| [agent-skills-audit.md](agent-skills-audit.md) | Skill-Inventar, Konflikte, Bewertung der drei externen Quellen (C1/C2) |
| [riff-racers-blender-skills.md](riff-racers-blender-skills.md) | Architektur, Kamerarichtung als Messwert, Nutzung, Claude-/Codex-Tests (C3/C4) |
| [blender-export-comparison.md](blender-export-comparison.md) | Exporter-Optionen 5.2→5.3, Export-Matrix, Rebuild aller fünf Strecken, Animation, Material, Asset-Library, Stabilität (D1, D4–D6, E, FR-7) |
| [gltf-defold-validation.md](gltf-defold-validation.md) | Draco, Meshopt, KTX2, WebP, PBR-Material in Defold 1.14.1, Spiel-Build-Gleichheit (D2/D3, F1, FR-3) |
| [texture-profile.md](texture-profile.md) | Skybox-Cubemaps: Texture Profile gemessen, Methode, Entscheidung (FR-1) |
| [resource-profiling.md](resource-profiling.md) | Defold-Resource-Profiling aller fünf Strecken, Optimierungsliste, Chunk-Verschnitt und Ladeentkopplung (F2–F4, FR-6) |
| [asset-quality-report.md](asset-quality-report.md) | Referenz-Assets, Mehrfachansichten, Qualitätsgate (E) |
| [performance-comparison.md](performance-comparison.md) | Build-/Lade-/Export-Zeiten, Speicher, FPS-Orientierung (G) |
| [open-issues.md](open-issues.md) | Entscheidungen beim Owner, offene Prüfungen, `NOT MEASURED` (H) |
| [rollback.md](rollback.md) | vollständiger, einzeln umkehrbarer Rückbau (I) |
| [00-sprint-log.md](00-sprint-log.md) | Arbeitsprotokoll mit den Rohbefunden |

Messdaten (versioniert): `benchmarks/blender-5.3/` (`track-rebuild/`, `meshopt/`, `texture-profile/`, …). Werkzeuge: `tools/blender_upgrade/` (Qualifikations-Harness; **keine** Modellierungsskripte, speichert nie Master, schreibt nur nach `build/scratch/`), darunter `verify_rebuild.py` (BIN-Identität eines Strecken-Rebuilds), `chunk_waste.py`, `sky_probe.py`. Skill-Erweiterung: `.agents/skills/riff-racers-reference-to-3d/` (`view_geometry.py`, `references/CAMERA_CAPTURE.md`), Tests `tests/test_review_views.py`.

## Kernaussagen (alle gemessen)

1. **5.2.2 = 5.2.4 = 5.3.0 für die produktive Pipeline:** 11 Re-Exporte mit bitgleichem Binärchunk, 4 Mika-Clips bitgleich zu den ausgelieferten, 309/309 Master öffnen identisch, der Kit-Re-Export (234 GLBs) ist 5.2.4 ↔ 5.3 bitgleich, Defold-Build 29 253/29 254 Dateien byte-identisch — und der etablierte `tools/assets build` reproduziert **alle fünf Strecken (110 Chunk-GLBs)** mit 5.3.0 bitgleich im Binärchunk (nach einem 5-Zeilen-Patch).
2. **MCP:** 2.2.0 und 2.2.7 laufen auf 5.2.4 **und** 5.3.0 (6 Paarungen × 21/21); 2.2.7 ist jetzt der Pin (Stack-Release v3.15.1, lokal), Protokoll 15, über Claude Code und Codex bestätigt.
3. **5.3-Neuerungen bringen der Laufzeit nichts:** Draco −85 % und Meshopt −70 % Quelldatei, aber `.meshsetc` byte-gleich groß; KTX2 transkodiert zu RGB8/RGBA8; WebP wird ignoriert; ein GPU-Texture-Profile spart 21 MiB VRAM, kostet aber Ladezeit und Bildtreue.
4. **Resource-Profiling:** `.meshsetc` der Streckenchunks = 80–84 % der Ladezeit (≈ 10,3 ms/MiB, r = 0,987); keine Wiederholungsladungen; an den Chunks ist verlustfrei kaum etwas einzusparen (0,26 % der Vertices), die Rennszene lädt schon asynchron.
5. **Pipeline-Befund (behoben):** Blender 5.3 brach `./tools/assets build` (glTF-Importer legt einen `Attribute`- statt `Color Attribute`-Knoten an); der Patch ist angewendet, die Manifeste sind frisch.
6. **Skills:** Kamerarichtung ist jetzt ein aufgezeichneter, geprüfter Fakt statt einer Checkbox; eine doppelte Skill-Kopie wurde durch einen Symlink ersetzt.
