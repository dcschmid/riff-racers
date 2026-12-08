# Task Report: G08 — Blender-/Forma-Skill-Discovery und Pipeline Gate

**Worktree/Branch:** `~/dev/github/riff-racers`, `0.3.0-alpha.1`  
**Start/End:** 2026-12-07  
**Status:** `PASS`  
**Baseline commit:** `b3d169c4225052003bee72296962656749757edb`  
**Final commit:** `1d557f1cef57e9726d62d1ab9a89ccce6532e955`; nach `origin` gepusht, kein Pull Request

## 1. Ist-Zustand und Beleg

**Skillbaum** `~/dev/github/skillset` (HEAD `3df1e8c`, 2026-12-06; nach `~/.claude/skills` verlinkt; ein unversionierter Ordner `brimframe-pixel-art-animation-factory`, nicht angefasst):

| Skill | Pfad unter `skillset/skills/` | SHA-256 (16) `SKILL.md` | Vertrag |
|---|---|---|---|
| `forma-character-production`, Workflow V2.0 | `forma-character-production/` | `d3136436b5ef2f3f` | nur Fahrer + Kart aus freigegebenem Referenzblatt; Forma je Bauteil optional; **schließt Einzelrequisiten, Umgebungen, Engine-Integration aus** |
| `lowpoly-reference-to-blender` | `lowpoly-reference-to-blender/` | `786aa275a425652b` | Modellieren nach Referenz, auch Requisiten/Umgebung |
| `game-asset-pipeline-shaders` | `game-asset-pipeline-shaders/` | `c0602df773f14f6e` | Material-/GLB-Audits, Export-Preflight |

- Der im Paket vorgeschlagene Name `forma-character-production` existiert also wirklich, passt aber **nicht** zu den Sprint-6-Streckenassets.
- **Im Repository:** `.claude/skills/riff-racers-3d/SKILL.md` (oberste Instanz) → `blender-director` → Spezialisten aus `arjun988/blender-skills` 1.3.0 (`blender-skills.lock.json`, Revision `8f778d24`); `.agents/skills/riff-racers-blender-asset`, `riff-racers-reference-to-3d`.
- **Blender:** 5.3.0 (`~/.local/opt/blender-5.3.0-linux-x64`), MCP for Blender 2.2.7, Protokoll 15, Port `127.0.0.1:9876`, Safe Mode. Zu Beginn lief kein Blender.
- **Forma:** `~/.local/bin/forma` 0.4.2 (Quelle `~/dev/github/forma`, HEAD `c8846a9`, GPL-3.0-or-later), Binärdatei SHA-256 `e5b171f8a94ac986`. Aufruf: `forma eval --dialect compact --json --out x.glb x.forma`. `forma-mcp` 0.4.2 (Werkzeuge `eval`, `inspect`, `tx`, `export`) ist nur für das Claude-Projekt `~/dev/github/forma-test` eingetragen, **nicht** für Riff Racers.
- **Widerspruch in den Skills:** `forma-character-production` und `lowpoly-reference-to-blender` erlauben Hintergrund-Blender-Skripte ohne MCP; die Projektregel verbietet das. Die Projektregel gilt.
- **Veraltet (nur gemeldet):** `docs/3d-asset-pipeline.md`, Abschnitt „MCP and engine boundary“, spricht noch von Flatpak-`/tmp`.

## 2. Genaue Änderungen
- `docs/3d-asset-pipeline.md`: neuer Abschnitt „Own skill collection and Forma“ (Skills, Blender-only als Normalweg, Forma optional, Import-Gate).
- Sonst nichts im Repository. Keine Spieldaten, kein `game.project`, keine Assets ins Spiel, keine Downloads, keine Skill- oder Client-Konfiguration geändert.
- Testmodell und Miniprojekt liegen in `build/scratch/g08/` (von Git ignoriert) und als Kopie in `G08_evidence/`.

## 3. Tests (nie erfinden)
| Test | Input / Expected | Actual | Beleg in `G08_evidence/` |
|---|---|---|---|
| Blender-MCP | `get_addon_status` / 5.3.0, aktuell | PASS; Bibliotheken und Generatoren aus, Telemetrie aus | – |
| Export Blender-only | 4 Quader, 48 Dreiecke / GLB mit `Surface`, `COLOR_0` | PASS: 4508 Byte, `787d5b833ad753d9` | `blender-testmodel.py`, `g08-test-module.glb`/`.blend` |
| Rückimport in Blender | gleiche Dreiecke, Maße, Farben | PASS: 48; (-0,6 −0,9 0) bis (0,8 0,6 2,15); je 12 Dreiecke pro Farbe+Code | – |
| Projektprüfer | `art_quality.py <glb>` | PASS, keine Warnungen | – |
| Achsen in der GLB | Spitze nach +Z, Fahne nach +X, Fuß bei y=0 | PASS: (-0,6 0 −0,6) bis (0,8 2,15 0,9) | – |
| Defold 1.14.1 Import + Anzeige | Miniprojekt mit `lowpoly.material` / lädt, Farben sichtbar | PASS: gleiche AABB in der Engine; Software-Vulkan (llvmpipe) | `g08-defold.png`, `engine.log`, `defold-probe/` |
| Forma-Grundform | gleiche Form per `forma` / GLB nutzbar? | Maße und Achsen gleich; **nur** `POSITION`, `NORMAL`, `TEXCOORD_0`, kein Material, keine Farben (in der Engine einfarbig) | `g08-forma.forma`, `g08-forma.glb`, Bild rechts |
| `./tools/validate`, Build | – | PASS: 1551 Python-Tests, 168 Lua-Module, Build | `validate.log` |
| Im Rennen (12 Karts, 720p/800p) | – | `NOT_RUN`: nichts im Spiel geändert | – |
| Hardware-Leistung | – | `NOT_RUN` | – |

Zwei Fehlversuche im Miniprojekt, beide ohne Folgen: fehlende Input-Binding-Datei; fehlende Vulkan-Shader (`output_spirv`). Beim zweiten hat die Engine kurz die NVIDIA-Karte gewählt; danach lief sie auf llvmpipe.

Blender lief unsichtbar auf einem eigenen virtuellen Bildschirm mit dem normalen Profil und wurde danach beendet. `userpref.blend` und `recent-files.txt` sind unverändert.

## 4. Regressions-/Release-Schutz
- Unverändert: Spiel, Strecken, KI, Physik, Audio, `game.project`. Das Projekt `forma-test`, in dem parallel gearbeitet wurde, wurde nicht angefasst.
- Rollback (nicht ausgeführt): `git revert 1d557f1c`; `build/scratch/g08/` löschen.

## 5. Offene Punkte und Entscheidung
- Akzeptanzkriterien: Skillpfad dokumentiert JA; Blender-only ohne Formazwang JA; Import/Export-Testmodell JA.
- Nicht geprüft: Forma-Ausgabe nach Nacharbeit in Blender, `forma-mcp` aus Riff Racers heraus, Kollisionskörper, LOD (das ist A08 bzw. die Asset-Pakete).
- Nutzerentscheidung offen: keine für G08. Wer `forma-mcp` auch für Riff Racers will, müsste die Client-Konfiguration ändern; nicht gemacht.
- Folgetask (nur Empfehlung): keiner automatisch.
