# Asset-Qualitätsbericht (Phase E): Referenz-Assets durch die Pipeline

Stand: 2026-11-11. Werkzeuge: `tools/blender_upgrade/` (`run_matrix.py`, `compare_matrix.py`, `glbinfo.py`, `multiview_probe.py`, `defold_mini.py`). Rohdaten: `benchmarks/blender-5.3/`.
**Regel dieses Berichts:** Es werden nur gemessene Gleichheits-/Abweichungswerte berichtet. **Es wurden keine Referenztreue-Scores vergeben**: kein Asset wurde neu modelliert oder neu bewertet; ausgelieferte Assets sind unverändert, Reviews gegen die Referenzkunst sind Urteile des Owners.

## 1. Getestete Assets (E)

| # | Asset | Master | Rolle im Test |
|---|---|---|---|
| 1 | **Mika Blaze** (Fahrer, 55 Joints, 5 493 Dreiecke) | `assets/blender/drivers/mika-blaze.blend` (`MIKA_MESH` + `RIG_mika`) | Skinned-Mesh + 4 Clips |
| 2 | **Hard-Rock-Kart** (7 332 Dreiecke) | `assets/blender/karts/hard-rock-kart.blend` (`EXP_kart-body`) | Starres Kart-Mesh |
| 3 | **Metal-World-1-Streckenasset: Frostfire Run** (24 Chunk-GLBs, 78 MiB `.meshsetc`) | etablierte Headless-Pipeline `./tools/assets build --track frostfire_run` | komplexes Streckenasset |
| 4 | **Boxencrew** (Pit-Chief 3 607, Pit-Technician 3 687 Dreiecke, je 16 Joints, 3 bzw. 1+2 Clips) | `assets/blender/pit-crew-chief.blend` | animierte Crew-Figuren |
| 5 | zweites Fahrer-/Kart-Paar mit anderen Proportionen | — | **nicht getestet** (im Brief „bei Bedarf"): die Gleichheitsbeweise sind rezeptunabhängig und auf Mika/Kart/Crew/Track erbracht |

## 2. Varianten (E1)

| Variante | Blender | Export-Konfiguration |
|---|---|---|
| **A0** (Referenz-Baseline) | 5.2.2 LTS (Build der ausgelieferten Assets, Exporter v5.2.40) | bisherige Pipeline |
| **A** | **5.2.4 LTS** (Exporter v5.2.41) | bisherige Pipeline |
| **B** | **5.3.0** (Exporter v5.3.43) | **unveränderte** Exportkonfiguration |
| **C** | 5.3.0 | neue Funktionen **einzeln**: Draco (2 Stufen), KTX2 (3 Varianten), WebP, glTF-PBR-Materialpfad; Meshopt (am Abend nach Freigabe gemessen, `gltf-defold-validation.md` §4) |

## 3. Geometrie- und Referenzprüfung (E2)

| Prüfpunkt | Ergebnis (A0 / A / B) |
|---|---|
| Mesh-/Primitive-Anzahl, Vertex- und Triangle-Counts, Materialien (`Surface`), UVs/Attribute (`POSITION`, `NORMAL`, `COLOR_0`, `JOINTS_0`, `WEIGHTS_0`), Bones, Animation Actions (Dauer, Kanäle), Bounding Boxes, Objektursprung | **identisch** in allen 11 Exporten (`glbinfo.py --compare`: *hard differences = []*) |
| Binärdaten | **bitgleich** (SHA-256 des BIN-Chunks) in allen 11 Exporten; die 4 Mika-Clips sind zudem **bitgleich zu den ausgelieferten Clips** |
| JSON-Chunk | unterscheidet sich nur im **Generator-String** (`v5.2.40` / `v5.2.41` / `v5.3.43`) |
| Streckenasset Frostfire (24 GLBs), etablierte Pipeline | 5.2.2 und 5.2.4: **24/24 BIN-Chunks bitgleich** zum committeten Stand; 5.3.0: **bricht ohne Patch** (Importer-Knoten, siehe `blender-export-comparison.md` §3); mit Patch **24/24 bitgleich**. Kit-Re-Export 234/234 BIN-bitgleich 5.2.4 ↔ 5.3 |
| Ausgelieferte Mesh-GLBs | Mika-Mesh/Crew-Meshes entstehen im Live-Rezept (Sitzpose als Bind-Pose bzw. andere Szenenfassung) und sind per Headless-Rezept nicht bitgleich nachzubauen — **sie wurden deshalb nicht ersetzt**; der Kart-Body stimmt in Geometrie/BBox/Vertices überein (Unterschiede: Knotenzahl 57→1 und Szenen 5→1 durch den Live-Export aller Szenen; Material-`baseColorFactor` 0,8 vs 1) |
| **Hero-Designs und Referenzbilder** | `assets/blender/references/`: **203 Dateien, kombinierter SHA-256 in Worktree und `main` identisch** (`230881a9…`); `assets/blender`, `assets/source`, `assets/licenses`: **0 Änderungen** gegenüber `main` |

### Mehrfachansichten (Pflichtansichten, Kamerarichtung geprüft)

Fahrer: Front, Seite, Rückseite (+ 3/4); Kart: Front, Seite, Rückseite, **Oben** (+ 3/4). Gerendert aus den Meistern in 5.2.4 (OpenGL), 5.3 (Vulkan), 5.3 (OpenGL); Beleg: `benchmarks/blender-5.3/multiview/mika-kart-views-5.3.png`.

| Gate | Ergebnis |
|---|---|
| **Kamerarichtung der 9 Pflichtansichten** (aufgezeichnete `matrix_world`, `view_geometry.py`, Toleranz 5°) | **bestanden in allen 3 Builds**; Fahrer-Front zeigt `toward_camera`, Seite `left`, Rückseite `away_from_camera`, Kart-Oben `down`, 3/4 `toward_camera` |
| Pixelabweichung 5.3-OpenGL ↔ 5.2.4 | **max. 2/255** in allen 9 Ansichten (0,000 % der Pixel > 2/255; Mittel ≤ 0,0086/255) |
| Pixelabweichung 5.3-Vulkan ↔ 5.2.4 | Mittel ≤ 0,0199/255, **≤ 0,082 % der Pixel > 2/255** (Kantenglättung), Maximum 135 an wenigen Silhouettenpixeln |

## 4. Qualitätsgate (E3) — Kriterium für Kriterium

| Kriterium | Status | Beleg |
|---|---|---|
| Modell wird korrekt exportiert | **bestanden** (5.2.x vollständig; 5.3 Live-Rezept/Re-Export ja, **etablierter Headless-Rebuild mit dem Patch FR-7, alle fünf Strecken am Abend neu gebaut: 110/110 GLBs BIN-bitgleich**) | 11/11 Exporte `FINISHED`, GLB-Struktur identisch, `glbinfo` ohne Befund (kein Sparse, keine Morph-Targets, Triangles-Modus, erwartete Attribute) |
| Defold lädt das Modell korrekt | **bestanden** | Bob 0 Warnungen (Varianten A/B/C), Engine Exit 0, 29 253 von 29 254 kompilierten Dateien byte-identisch zum ausgelieferten Build |
| Materialien sichtbar korrekt | **bestanden** | Engine-Frames A vs B: **0 Pixel Abweichung** (Mika, Kart); `Surface`/`COLOR_0` unverändert, Alpha-Codes bei Draco exakt erhalten |
| Animationen funktionieren | **bestanden** | ausgelieferte Mesh+Clip-Kombination animiert im Mini-Projekt; die 4 Clips aus 5.3 sind bitgleich; Pose-Hashes über 165 Frames in 5.2.4/5.3 identisch. *Einschränkung:* Headless-Mesh-Re-Export (Stehen-Bindpose) animiert nicht mit den Sitz-Clips — Rezept-, nicht Versionseffekt |
| Kamerarichtungen geprüft | **bestanden** | siehe oben (objektive Aufzeichnung) |
| Keine sichtbare Verschlechterung | **bestanden** | s. o.; Draco/KTX2 bleiben **aus** (leichte Abweichungen, kein Laufzeitnutzen) |
| Keine zusätzlichen kritischen Shader-/Build-Fehler | **bestanden** | 0 Warnungen/Fehler in Bob-Builds, 15/15 Profilläufe ohne Fehlerressource; Engine-Log ohne Shader-Fehler |
| Speicher-/Performance-Änderungen dokumentiert | **bestanden** | `performance-comparison.md`, `resource-profiling.md`, `gltf-defold-validation.md` |
| **Keine produktiven Assets überschrieben, bevor der Vergleich bestanden ist** | **eingehalten** | alle Rebuilds/Swaps im Worktree, danach `git checkout -- assets/`; nichts committet; `main` unberührt |

Falls ein Export fehlgeschlagen wäre, galt der bekannte funktionierende Export (A0) als Fallback — nicht nötig: **kein Export ist fehlgeschlagen** (die einzigen Fehlschläge waren Harness-Fehler: ausgeblendete Collection → leere GLB, falscher Rig-Objektname; beide im Test-Skript behoben).

## 5. Gesamtbewertung

Blender 5.2.4 LTS und 5.3.0 liefern für die produktive Pipeline **dieselben Daten** wie 5.2.2; Defold 1.14.1 baut und rendert sie identisch. Neue 5.3-Exportfunktionen (Draco, KTX2, WebP, PBR-Material) sind **funktionsfähig, aber ohne Nutzen für die Laufzeit** und bleiben ausgeschaltet. Ein Qualitätsscore (≥ 90) wird hier weder behauptet noch verändert.
