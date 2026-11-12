# Agent-Skills-Audit (Phase C1/C2)

Stand: 2026-11-11. Quellen: Verzeichnisse, `blender-skills.lock.json`, GitHub-API (nur lesend: Metadaten, Dateibäume, einzelne Rohdateien — **kein Klonen, nichts ausgeführt**).

## 1. Inventar

| Gruppe | Ort | Umfang | Herkunft |
|---|---|---|---|
| **Eigene Riff-Racers-Skills** | `.claude/skills/riff-racers-3d/` (Koordinator, 117 Zeilen + `references/`), `.agents/skills/riff-racers-reference-to-3d/` (v2.0.0: SKILL, README, 10 Referenzen, 5 Skripte, Beispiele), `.agents/skills/riff-racers-blender-asset/` (Lieferhelfer: 4 Skripte, 6 Referenzen, Vorlagen) | 3 Skills | eigene Entwicklung; `reference-to-3d` nennt cc-blender-skill, EL4CTEO und majidmanzarpour als *methodische* Quellen (MIT, kein vendored Code) |
| **Externe Blender-Skills** | `.claude/skills/<name>/` | **94** Skills (+ `references/`), Lock: `arjun988/blender-skills` v1.3.0, Revision `8f778d2`, MIT, installiert 2026-10-17, lokaler Patch: Projekt-Vorrangs-Hinweis nach dem Frontmatter jedes `SKILL.md` | Sammlung, davon 22 Fach-Spezialisten (modeler, character-artist, hard-surface, vehicle-artist, rigging, animation, materials, uv/texture, …), 8 Pipeline/Export/QA (`export-pipeline`, `asset-optimization`, `lod-pipeline`, `qa-review`, `collision-proxy`, `godot-export`/`unity-export`/`unreal-export`), 9 Look/Render, 27 `*-style`, 13 `genre-*`, 5 `*-worlds`, 4 `*-mood`, 4 Horror-Pakete, Rest |
| Nicht-Blender-Skills (Claude/Codex global) | `~/.claude`, `~/.codex/skills` (a11y, mm-*, game-audio-forge, local-image-ai, playwright, …) | — | Stack-Repo; **nicht Gegenstand** dieses Sprints |
| Blender-MCP-Skills im Codex-Profil | `~/.codex/skills` enthält **keine** Blender-Skills (nur Nicht-Blender-Skills); Codex findet die Riff-Racers-Skills über `.agents/skills/` des (vertrauten) Repos | — | |

Autorität (`riff-racers-3d/SKILL.md`): Projektregeln > Riff-Racers-3D-Pipeline > konkrete Referenzkunst > projektspezifische technische Anforderungen > **externe Skills** > allgemeine Blender-Konventionen. Externe Skills sind ausdrücklich nachrangig.

## 2. Gefundene Konflikte und Doppelungen

| # | Befund | Maßnahme |
|---|---|---|
| K1 | **`riff-racers-reference-to-3d` lag als zwei unabhängige Kopien** (`.claude/skills/` und `.agents/skills/`, je 22 Dateien, an `HEAD` identisch). Jede Änderung hätte nur eine Kopie getroffen → widersprüchliche Skill-Definitionen. `riff-racers-blender-asset` war bereits per Symlink gelöst. | `.claude/skills/riff-racers-reference-to-3d` ist jetzt ein **Symlink** auf `../../.agents/skills/riff-racers-reference-to-3d` (eine Quelle; Claude und Codex lesen dasselbe). |
| K2 | **Veraltete Versionsangaben** in den eigenen Skills/Docs: „Blender 5.2.2 LTS", „Defold 1.14.0" (19 Zeilen in 12 Dateien); `blender-flatpak.md` und `docs/blender-mcp.md` beschrieben eine Flatpak-/2.1.9-Welt, die es nicht mehr gibt. | aktualisiert auf 5.2.4 LTS (5.3.0 qualifiziert) und 1.14.1; `blender-mcp.md` neu geschrieben, `blender-flatpak.md` als *LEGACY* markiert. **Nicht** geändert: die Defold-**MCP**-Aussagen (`version "1.14.0"`) — das MCP ist laut `docs/defold-mcp.md` noch auf 1.14.0 eingerichtet; ein „1.14.1" wäre unbelegt. |
| K3 | **Namenskollision**: `calebrisc/blender-modeler` heißt wie der bereits installierte externe Skill `blender-modeler` (arjun988). | nicht installiert (siehe 3). |
| K4 | 8 externe `*.md` nennen MCP-Werkzeuge, die es in MCP for Blender 2.x nicht gibt (`get_viewport_screenshot`, `get_object_info`, `get_polyhaven_*`, `set_texture`). | durch den Vorrangs-Hinweis im Frontmatter abgedeckt („`get_viewport_screenshot` ⇒ `look`", Objekt/Material/Export ⇒ `execute_blender_code`); keine Änderung an den Fremddateien (Lock bleibt gültig). |
| K5 | Externe Export-/Optimierungs-Skills (Zielwerte für Polygone, 512-px-Texturen, Decimate-Verhältnisse, UCX-Namen, LOD-Zahlen) widersprechen der Projektregel „Low-Poly ist Stil, keine Quote". | ebenfalls durch den Vorrang geregelt (`riff-racers-3d`: „External rules that do not apply"). Bestätigt, nichts geändert. |
| K6 | `validate_review.py` verließ sich auf **selbstdeklarierte** `camera_match_confirmed`/`orientation_confirmed`; Dateinamen wurden nicht hinterfragt. | **Lücke geschlossen** (siehe `riff-racers-blender-skills.md`): objektive Kameraaufzeichnung + Prüfung. |

## 3. Bewertung der drei genannten Quellen

| | `calebrisc/blender-modeler` | `EL4CTEO/blender-skills` | `zq940222/blender-mcp-skill` |
|---|---|---|---|
| Lizenz | MIT | MIT | Apache-2.0 (adaptiert von `jithinolickal/blender`) |
| Alter / Pflege | angelegt 2026-10-21, **0 Sterne**, 1 Autor, Release 0.3.0 | angelegt 2026-10-14, **977 Sterne, 97 Forks**, aktiv (letzter Commit 2026-11-07, v1.2.0), Tests + Validierungstools | angelegt 2026-07-22, 1 Stern, 1 Skill, 1 Skript |
| Umfang | 1 Skill, 27 Dateien, 16 Skripte (`check_geometry`, `render_views`, `hostkit`, `routekit`, …) | 28 Skills, 190 Dateien, 105 Skripte (`qa_check`, `review_shots`, `retarget`, `export_asset`, …) | 12 Dateien |
| Ziel-MCP | beliebig, bringt eigenes `setup_blender_mcp.py` mit | MCP-Aufrufe über `import <modul>` im Blender | **offizieller Blender Lab MCP** (andere Tool-Namen) |
| Sicherheits-Scan der relevanten Skripte | `setup_blender_mcp.py`: `subprocess`, `socket`, `os.remove`, ändert MCP-Konfigurationen → **ausgeschlossen**; `check_geometry`/`render_views`: sauber | `qa_check`, `review_shots`, `retarget`, `export_asset`: **kein** Netzwerk, `subprocess`, `eval`/`exec` | n/a |
| Safe-Mode-Kompatibilität | `numpy`-Import, eigene Module → im Safe Mode **blockiert** | `numpy` + `import _bpyx` → **blockiert** | n/a |
| Blender-5.x | nicht ausgewiesen | „Blender 5.2" ausgewiesen | n/a |
| Entscheidung | **nicht installiert**; Methoden übernommen (siehe unten) | **nicht installiert**; Methoden/Prüfliste übernommen | **verworfen** (falscher MCP, kein Mehrwert über vorhandene Skills) |

### Übernommene Verfahren (als eigene, Safe-Mode-taugliche Prüfungen bzw. dokumentierte Praxis, nicht als Fremdcode)

1. *„Die Zahlen schlagen die Augen"* (calebrisc): Geometrie **messen** statt nach Renderbildern zu urteilen — schwebende Teile, Spalte, Kontakttiefe. Bei uns bereits Praxis (BVH-Overlap-Checks, Gelenkgeschwindigkeit, Fuß-zu-Pedal-Abstand im Driver-Playbook); als Pflichtprinzip in `riff-racers-blender-skills.md` festgehalten.
2. **Feste Ansichtsrichtungen als Tabelle** (EL4CTEO `review_shots`: front `(0,-1,.15)`, back `(0,1,.15)`, … — Blicksetzung aus der Position, *ohne Prüfung*). Unsere Variante prüft die **aufgezeichnete** Kamera gegen die kanonische Richtung und die Referenz-Ausrichtung (`view_geometry.py`).
3. **QA-Kategorien** (EL4CTEO `qa_check`: z-fighting, schwebende Inseln, invertierte Inseln, inkonsistente Normalen, Skalierung, Gewichte, Materialslots): deckt sich weitgehend mit `tools/validation/art_quality.py`; die Kategorien z-fighting/schwebende/invertierte Inseln sind als Lücke notiert (nur über `bmesh` im Safe Mode umsetzbar, kein numpy).
4. **Retargeting ohne Constraints** (EL4CTEO `retarget.py`: Welt-Rotationsänderung gegenüber der Ruhepose + Hüfthöhen-Skalierung): relevant für die Wiederverwendung über zwölf Fahrer, aber **nur für kontaktfreie Gesten** geeignet — Lenkrad-/Pedalkontakt braucht IK je Fahrer. Siehe `blender-export-comparison.md`, Abschnitt Animation; keine bestehende Animation wurde verändert.

### Bewusst nicht übernommen

Komplette Sammlungen, deren Skript-Aufrufe (`numpy`, Modul-Imports, Datei-/Prozessschreibzugriffe) unsere Sicherheitsvorgabe verletzen würden; alle Export-Skills für andere Engines; MCP-Setup-/Update-Skripte.

## 4. Test der Skill-Integration

Siehe `riff-racers-blender-skills.md` (Claude Code und Codex).
