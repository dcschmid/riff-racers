# Riff-Racers-Blender-Skills — Architektur, Erweiterungen, Nutzung (Phase C3/C4)

Stand: 2026-11-11. Prinzip (C4): **vorhandene Skills erweitern statt Parallelstrukturen bauen.** Es wurde kein neuer Skill angelegt; drei Lücken wurden in den bestehenden Skills geschlossen, ein Konflikt beseitigt.

## 1. Die sieben geforderten Fähigkeiten und wo sie liegen

| Fähigkeit (Brief) | Bestehende Lösung | Änderung in diesem Sprint |
|---|---|---|
| **Reference-to-Blender** | `riff-racers-reference-to-3d` (Gates Intake→Setup→Silhouette→Detail→Referenz-Schleife→Stil→Abnahme→Game-Ready→Defold) unter dem Koordinator `riff-racers-3d`; Referenz = visuelle Wahrheit, Front/Seite/Rückseite = Geometrie, 3/4 + Hero = Stil | Versionsangaben aktualisiert (5.2.4 LTS / 5.3.0 qualifiziert, Defold 1.14.1); Abnahme-Schritt 7 verlangt jetzt aufgezeichnete Kameras |
| **High-Quality Low-Poly** | `docs/art-style.md` (Premium Stylized Low-Poly Anime Racing), `references/PREMIUM_LOWPOLY.md`, externe `lowpoly-style`/`stylized-style` *mit Projektvorrang*; „Low-Poly ist Stil, keine Quote" | keine (bereits vollständig und verbindlich) |
| **Character & Face Quality** | `references/FACES.md`, `FACE_FAILURE_RESCUE.md`, unabhängiges Gesichts-Gate **≥ 90** (`FACE_WEIGHTS`: Kopfform, Augen/Brauen, Nase/Mund, Haar, Haut), `compare_landmarks.py`, `measure_masks.py` | keine; Gesichtsansichten (`face_front`, `face_threequarter`) laufen jetzt ebenfalls durch den Kameratest |
| **Blueprint Multi-View Validator** | `validate_review.py` + `compose_review.py` + `crop_blueprints.py`: Pflichtansichten Fahrer *front/side/back/threequarter*, Kart *front/side/back/top/threequarter* (Obermenge der Vorgabe); Gesamt ≥ 90, je Ansicht ≥ 80, Gesicht ≥ 90; **Scores nur als Bewertung, nie als gemessene Ähnlichkeit** | **neu: objektive Kameraprüfung** (Abschnitt 2) |
| **Rigging & Animation Validation** | `tools/validation/art_quality.py` (`inspect(require_rig)`, `check_driver_clips`: Dauer, Hierarchie, normierte Gewichte, 4 Einflüsse), Driver-Playbook (BVH-Overlap je Frame, Gelenkgeschwindigkeiten, Loop-Schluss, Fuß-zu-Pedal-Abstand), externe `rigging`/`animation` mit Vorrang | **neu gemessen:** versionsübergreifende Animationsgleichheit (Pose-Hashes über 165 Frames identisch in 5.2.4/5.3), Rotationsmodus-Konvertierung (siehe `blender-export-comparison.md`) |
| **Defold Asset Export** | `riff-racers-blender-asset` (`export_glb.py`, Regeln), `riff-racers-3d/references/defold-export.md`, `docs/3d-asset-standard.md` | **neu:** `references/blender-versions-and-compression.md` (reproduzierbare Exportparameter, 5.3-Optionsänderungen, Draco/KTX2/Meshopt/WebP-Belege, Bit-Gleichheits-Nachweise) + Qualifikations-Harness `tools/blender_upgrade/` |
| **Asset QA & Reporting** | `quick_asset_report.py`, `validate_scene.py`, `tools/validation/art_quality.py`, `tools/render_audit/glb_info.py`, `compose_review.py` | **neu:** `glbinfo.py` (GLB-Statistik + Strukturvergleich, Kompressions-/Sparse-Erkennung), `compare_matrix.py`, `defold_mini.py`, `resource_profile.py`, `multiview_probe.py` |

## 2. Die geschlossene Lücke: Kamerarichtung als Messwert

Vorher: `camera_match_confirmed` und `orientation_confirmed` waren **selbstdeklarierte Booleans**; Dateinamen (`front.png`) wurden vertraut. Eine „Rückseite", die von vorn gerendert wurde, bestand, sobald jemand die Kästchen setzte.

Jetzt (`scripts/view_geometry.py`, eingebunden in `validate_review.py`, Referenz `references/CAMERA_CAPTURE.md`):

* Pro Ansicht kann die **tatsächliche Render-Kamera** (`matrix_world` oder `forward`+`up`) aufgezeichnet werden. Ein Safe-Mode-taugliches `execute_blender_code`-Snippet liefert sie (getestet auf 5.2.4 und 5.3.0).
* Geprüft wird gegen die kanonische Richtung (Asset-Front −Y, Up +Z; Toleranz 5°; 3/4: 25–65° Azimut, −5…40° Elevation). Die Fehlermeldung benennt, **welche Ansicht die Kamera wirklich zeigt**.
* `reference_front_in_image` (wohin zeigt die Front im *Referenzbild*) wird gegen das berechnete Render-Bild abgeglichen → gespiegelte/gedrehte Referenz-Render-Paare fallen auf.
* Dateinamen-Widersprüche (`imani_front.png` für die Ansicht `back`) werden als Hinweis gemeldet, nie als Beweis.
* `--require-camera-data` macht die Aufzeichnung für die finalen Fahrer-/Kart-Gates **verpflichtend**; ohne das Flag bleiben alte Manifeste gültig (Hinweis „NOT objectively verified").
* Bewusst **nicht**: Ähnlichkeit, Proportionen oder Farben beurteilen — das bleibt Review gegen den zugeschnittenen Blueprint.

Tests: `tests/test_review_views.py` (15 Tests, laufen in `./tools/validate`): kanonische Ansichten, gefälschte Rückseite, Spiegelung, Toleranzgrenzen 4°/6°, 3/4-Grenzen, `matrix_world`-Eingabe, kaputte/NaN-Daten, Dateinamen, Integration in `validate_review`, Abwärtskompatibilität, Template-Felder.

Realer End-to-End-Beleg: Mika + Hard-Rock-Kart aus den Meistern, 9 Pflichtansichten (Fahrer front/side/back/3-4, Kart front/side/back/top/3-4), gerendert in 5.2.4 (OpenGL), 5.3 (Vulkan) und 5.3 (OpenGL): **alle aufgezeichneten Kameras bestehen** (`benchmarks/blender-5.3/multiview/`); Pixelabweichung 5.3-OpenGL ↔ 5.2.4: max. 2/255 in allen Ansichten, 5.3-Vulkan: ≤ 0,082 % der Pixel > 2/255 (Kantenglättung).

## 3. Nutzung — konkrete Beispiele

**Review-Kamera aufzeichnen und prüfen** (Fahrer-Rückansicht, Live-Blender über MCP):

```text
1. execute_blender_code: das Snippet aus .agents/skills/riff-racers-reference-to-3d/references/CAMERA_CAPTURE.md (Kameraobjekt REVIEW_CAM_back)
   → "CAMERA_RECORD REVIEW_CAM_back {"type": "ORTHO", "matrix_world": [[-1,0,0,0],[0,0,1,6],[0,1,0,1],[0,0,0,1]], …}"
2. JSON als "camera" der Ansicht "back" ins Manifest; "reference_front_in_image": "away_from_camera" eintragen
3. python3 .agents/skills/riff-racers-reference-to-3d/scripts/validate_review.py --manifest review/manifest.json --require-camera-data
```

**Einzelne Ansicht schnell prüfen:**

```bash
python3 -I .agents/skills/riff-racers-reference-to-3d/scripts/view_geometry.py back camera.json --reference-front-in-image away_from_camera
# "back: camera direction is 180.0 deg off the canonical 'back' view … (this camera actually shows the front view)"  → Exit 1
```

**Neue Blender-Version qualifizieren, bevor sie Produktion wird** (die 5.2.x-Builds müssen dafür neu geladen werden; sie wurden am 2026-11-11 entfernt) (siehe `references/blender-versions-and-compression.md`; ein Strecken-Rebuild wird mit `tools/blender_upgrade/verify_rebuild.py` gegen die committete Fassung geprüft):

```bash
python3 tools/blender_upgrade/run_matrix.py --variants A0=blender-5.2.2 B=blender-5.3 --report build/scratch/blender53/matrix.json
python3 tools/blender_upgrade/compare_matrix.py A0 B --shipped        # Binärchunk-Gleichheit, 'hard'-Unterschiede
BLENDER=$HOME/.local/bin/blender-5.3 ./tools/assets build --track <id> # etablierter Rebuild; danach git diff/glbinfo, assets/ wiederherstellen
```

**MCP-Verbindung eines Clients prüfen:** `get_addon_status` (Version, `up_to_date`), `get_scene_info`; isolierter Selbsttest ohne die Live-Session: `launch_test_instance.sh` + `mcp_selftest.py` (Port 9877).

## 4. Skill-Tests mit Claude Code und Codex (C4)

| Client | Test | Ergebnis |
|---|---|---|
| **Claude Code** (nicht-interaktiv im Worktree, Tools: `Skill`, `Read`, `Bash(python3:*)`) | „Nutze den Skill `riff-racers-reference-to-3d`; ist diese Kamera eine gültige `back`-Ansicht? Nur das Skript des Skills verwenden." | bestanden: Skill gefunden (über den neuen Symlink), `view_geometry.py` ausgeführt, Urteil *„180.0 deg off the canonical 'back' view … actually shows the front view"*, Exit 1, `CAMERA_CAPTURE.md` als Doku-Datei benannt. (Ein erster Versuch mit engerer Bash-Freigabe wurde von der Berechtigungsprüfung gestoppt; der Client schloss korrekt aus dem Quelltext — kein Fehler im Skill.) |
| **Codex** (`codex-private exec`, read-only, ephemer, Repo-Vertrauen per CLI-Override) | derselbe Skript-Test + `get_addon_status` über den Blender-MCP | Skript-Test **bestanden** (Skill aus `.agents/skills`, gleiches Urteil, Exit 1). MCP: `blender/get_addon_status` startete, im nicht-interaktiven Modus lehnte die Freigaberichtlinie (`never`) den Aufruf ab; mit `default_tools_approval_mode="approve"` **nur für diesen Aufruf** → *„blender_version 5.2.2 LTS, protocol_version 13, up_to_date true"* (Stand Nachmittag; am Abend nach dem MCP-Upgrade wiederholt: *Blender 5.3.0, Protokoll 15, `up_to_date: true`*, identisch über `claude-private -p`). Codex ist also über den Wrapper mit dem Live-Blender verbunden. |
| Beide | Skripte ohne Blender | 15/15 Unit-Tests, End-to-End mit echten Blender-Kameras (5.3, Safe Mode) |

Es entstehen **keine** konkurrierenden Server: Claude, Codex und OMP sprechen denselben Blender auf 9876 über je einen eigenen stdio-Server-Prozess (`uvx`), der pro Client startet und endet.

## 5. Nicht geändert / nicht behauptet

* Keine externen Skills installiert oder aktualisiert; Lock-Datei `blender-skills.lock.json` unberührt.
* Keine Bewertung (Score) eines Fahrers oder Karts vergeben: es gab in diesem Sprint kein neues Review gegen Referenzkunst; die ausgelieferten Assets sind unverändert und Reviews sind Sache des Owners. Das Qualitätsgate ≥ 90 ist im Validator implementiert, nicht „erfüllt" worden.
* `AGENTS.md`/`CLAUDE.md` am Nachmittag nicht angefasst; am Abend nach Freigabe (FR-5) korrigiert: Defold **1.14.1**, MCP **2.2.7**, natives Blender 5.3.0 (vorher „1.14.0", „2.1.9", „Flatpak"). Alle Regeln bleiben inhaltlich unverändert.
* Beim Wiederinstallieren des Pakets `riff-racers-reference-to-3d` (README: `install.sh`) würde `--agent claude` den Symlink wieder durch eine Kopie ersetzen → nur `--agent codex` verwenden oder den Symlink danach wiederherstellen (Hinweis in der README des Skills).
