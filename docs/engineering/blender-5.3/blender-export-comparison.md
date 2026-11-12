# Export-Vergleich Blender 5.2 LTS ↔ 5.3 (Phase D1, D4–D6, E)

Stand: 2026-11-11. Werkzeuge: `tools/blender_upgrade/` (`dump_gltf_ops.py`, `export_matrix.py`, `run_matrix.py`, `compare_matrix.py`, `glbinfo.py`, `feature_probe.py`, `render_probe.py`). Rohdaten: `benchmarks/blender-5.3/`.
Grundlage der 5.3-Änderungen: offizielle Release-Notes (`developer.blender.org/docs/release_notes/5.3/…`) **und** programmatischer Vergleich der Operator-Eigenschaften.

## 1. glTF-Exporter/Importer: Optionsvergleich (D1)

| Vergleich | Ergebnis |
|---|---|
| 5.2.2 ↔ 5.2.4 | **identisch** (110 Export-, 20 Import-Optionen, gleiche Defaults/Enums) |
| 5.2.4 ↔ 5.3.0 (Export 110 → 115, Import 20 → 21) | entfernt: `at_collection_center`, `export_image_add_webp`, `export_image_webp_fallback`; neu: `collection_center_mode` (`WORLD_ORIGIN`, `CENTER_MASS`, `OBJECT_POSITION`, `INSTANCE_OFFSET`), `collection_center_object`, `export_image_add_compressed_images`, `export_compressed_images_type` (`WEBP`/`KTX2`), `export_compressed_images_fallback`, `export_use_ktx_compression`, `export_ktx_zstd_level`, `export_pointclouds`; Import: `import_ktx_texture`. **Kein geänderter Default** gemeinsamer Optionen. |
| Wirkung auf das Projekt | die Projekt-Skripte nutzen keine der entfernten Optionen (`grep`); `mika_export._export` prüft alle Schlüssel gegen den Operator und lief in 5.3 unverändert |

Prüfpunkte aus dem Brief: **Materialexport** (`Surface`, `export_materials='EXPORT'`) · **Vertex Colors** (`COLOR_0` aus Attribut `Color`, Alpha-Codes) · **Armatures/Bones** (55/16 Joints) · **Animationen** (baked, `ACTIVE_ACTIONS`) · **Custom Properties/Extensions** (keine Extension in den Projekt-GLBs; `extensionsUsed` leer) · **Achsen** (`export_yup`) — alle in 5.3 **bitgleich** zu 5.2.x (§2). Collection-Export/instanzierte Collections: keine Projektrelevanz, nicht getestet (die Produktionspipeline exportiert Auswahlen).

## 2. Export-Matrix A0 (5.2.2) / A (5.2.4) / B (5.3.0), unveränderte Konfiguration

Rezept: Optionsbasis von `tools/blender/mika_export.py::_export` (+ Vertexfarb-Vertrag), Clip-Rezept des Driver-Playbooks. Master werden headless gelesen und **nie gespeichert**. Spalten „Bytes" = A0 / A / B.

| Asset | Bytes | Vertices / Tris | Joints | Anim (s, Kanäle) | BIN-Chunk bitgleich | harte Unterschiede |
|---|---|---|---:|---|---|---|
| `clips/chief_check.glb` | 52 132 / 52 132 / 52 132 | — | — | 2,433 / 48 | **ja** | — |
| `clips/chief_ready.glb` | 45 636 / 45 636 / 45 636 | — | — | 2,033 / 48 | **ja** | — |
| `clips/defeat.glb` | 215 408 / 215 408 / 215 408 | — | — | 2,633 / 165 | **ja** | — |
| `clips/drive_accel.glb` | 90 140 / 90 140 / 90 140 | — | — | 0,767 / 165 | **ja** | — |
| `clips/drive_idle.glb` | 174 396 / 174 396 / 174 396 | — | — | 2,000 / 165 | **ja** | — |
| `clips/drive_left.glb` | 97 396 / 97 396 / 97 396 | — | — | 0,767 / 165 | **ja** | — |
| `clips/pit_service.glb` | 82 216 / 82 216 / 82 216 | — | — | 4,033 / 48 | **ja** | — |
| `mesh/hard-rock-kart.glb` | 470 224 / 470 224 / 470 224 | 13 282 / 7 332 | — | — | **ja** | — |
| `mesh/mika-blaze.glb` | 609 648 / 609 648 / 609 648 | 10 750 / 5 493 | 55 | — | **ja** | — |
| `mesh/pit-chief.glb` | 148 432 / 148 432 / 148 432 | 2 018 / 3 607 | 16 | — | **ja** | — |
| `mesh/pit-technician.glb` | 161 296 / 161 296 / 161 296 | 2 226 / 3 687 | 16 | — | **ja** | — |

* **11/11: keine harten Unterschiede, BIN-Chunks bitgleich** in allen drei Versionen; im JSON-Chunk unterscheidet sich nur der Generator-String (`Khronos glTF Blender I/O v5.2.40` / `v5.2.41` / `v5.3.43`). Alle 33 Dateien: kein Sparse-Accessor, keine Morph-Targets, Triangles-Modus, keine glTF-Extension.
* **Die 4 Mika-Clips (`drive_idle`, `drive_left`, `drive_accel`, `defeat`) sind bitgleich zu den ausgelieferten `assets/processed/drivers/mika-blaze-animations/*.glb`** — der Playbook-Clip-Export aus dem Master reproduziert die Auslieferung in allen drei Versionen.
* Export-Dauer je Asset 0,1–0,8 s in allen Versionen (kein systematischer Unterschied; siehe `performance-comparison.md`).
* Ausgelieferte **Mesh**-GLBs entstehen im Live-Rezept (Mika: Sitzpose als Bind-Pose; Live-Export schreibt alle 5 Szenen → 113 statt 57 Knoten) und sind headless nicht bitgleich reproduzierbar — sie werden **nicht** ersetzt (siehe `asset-quality-report.md`).

## 3. Etablierte Rebuild-Pipeline `./tools/assets build --track frostfire_run` (komplexes Metal-World-1-Asset)

Im Worktree mit `BLENDER=…` je Version, danach `git checkout -- assets/`. 24 Chunk-GLBs + `build-manifest.json`.

| Lauf | Ergebnis |
|---|---|
| **5.2.2** `BLENDER=blender-5.2.2` | Exit 0, 1232 s; **24/24 GLBs bitgleich im BIN-Chunk zum committeten Stand**, keine strukturellen Unterschiede; geändert nur der Generator-String (committet `v5.2.39`, neu `v5.2.40`) und `blender_version` im `build-manifest.json` |
| **5.2.4** `BLENDER=blender-5.2` | Exit 0, 1196 s; **24/24 BIN-Chunks bitgleich** zum committeten Stand und zu 5.2.2 (Generator `v5.2.41`) |
| **5.3.0, Repo-Stand** `BLENDER=blender-5.3` | **Exit 1 nach 87 s — der etablierte Rebuild bricht unter 5.3**: `AttributeError: 'ShaderNodeAttribute' object has no attribute 'layer_name'` (`tools/blender/circuit_chunks.py:58`). Ursache: der **glTF-Importer von 5.3** legt für `COLOR_0` einen `Attribute`-Knoten (`attribute_name='Color'`, `GEOMETRY`) an, 5.2 einen `Color Attribute`-Knoten (`layer_name`); die Pipeline sucht den Knoten per Typ (`VERTEX_COLOR`/`ATTRIBUTE`) und setzt `layer_name` |
| **5.3.0 mit Patch** (`patches/0001-circuit_chunks-blender-5.3.patch`, 5 Zeilen: beide Knotentypen behandeln) | Chunk `c01_start` (102 612 Vertices, 51 125 Dreiecke) **bitgleich** zu committet und 5.2.4; **vollständiger Rebuild: Exit 0, 1253 s, 24/24 BIN-Chunks bitgleich zum committeten Stand und zu 5.2.4**, Generator `v5.3.43`; Manifest-Unterschiede nur `blender_version` und `modules_sha256/circuit_chunks` |
| 5.3.0 mit Patch: Circuit-Assemblierung der **vier anderen Strecken** (`--chunks __none__`: Assemblierung + Materialeinrichtung, kein Chunk-Export) | Iron Chorus, Razorline Riot, Cathedral of Ash, Machine Reign: **Exit 0**, 48–71 s, 0 Tracebacks (getestet **mit** angewendetem Patch; ohne Patch ist dieselbe Bruchstelle für alle Strecken zu erwarten, einzeln geprüft wurde nur `frostfire_run`) |
| **Kit-Re-Export** (`--kit`, Produktionspfad der Track-Bausteine, `export_approved()`), 5.2.4 vs 5.3 mit Patch | **234/234 re-exportierte GLBs (231 Metal-Module, 3 Fahrer) BIN-bitgleich zwischen 5.2.4 und 5.3**, keine strukturellen Unterschiede; gegen den committeten Stand je 229 identisch / 1 abweichend (in beiden Versionen derselbe) / 4 neu. Danach bricht der Lauf in **beiden** Versionen identisch im Legacy-Fahrerpfad ab (`mika_export.export_clips`: `KeyError: 'drive_left'` — vorbestehend, die Master-`.blend` enthält die Clip-Action nicht), also **kein 5.3-Effekt** |
| **5.3.0 mit Patch: vollständiger Neubau aller fünf Strecken** (FR-7, Abend; fünf parallele Läufe, `nice 10`) | **alle Exit 0, 0 Tracebacks**, Wanduhrzeit je Strecke 803–1509 s (Iron Chorus 859 s, Razorline 803 s, Cathedral 1251 s, Thunderforge 1210 s, Frostfire 1509 s — parallel, nicht mit den Einzelläufen vergleichbar). Gegen den committeten 5.2.0-LTS-Stand: **110/110 Chunk-GLBs BIN-bitgleich, gleiche Dateigröße**, JSON nur `asset.generator` (`v5.2.39` → `v5.3.43`); die fünf Manifeste unterscheiden sich in genau zwei Schlüsseln (`modules_sha256/circuit_chunks`, `blender_version` `5.2.0 LTS` → `5.3.0`). Geprüft mit `tools/blender_upgrade/verify_rebuild.py` (Rohdaten `benchmarks/blender-5.3/track-rebuild/`), je einmal im Rebuild-Worktree und erneut im Sprint-Worktree gegen `HEAD`; übernommen als Commit `98f5a5d`. **Defold-Build des Endstands gegen die Baseline vor dem Rebuild:** 29 256 Dateien, **0 Modell-, 0 Shader-, 0 Texturdateien verändert**; es unterscheiden sich nur sechs Build-Zustands-/Archivdateien gleicher Größe, dieselben sechs, in denen sich zwei identische Baseline-Builds untereinander unterscheiden (`benchmarks/blender-5.3/track-rebuild/defold-build-final-vs-baseline.json`) |

**Konsequenz (Entscheidung am Nachmittag, durch FR-7 am Abend überholt):** Der Patch war zunächst **nicht** im Branch angewendet (Commit `c55a3b5`, per Revert `7b1bbd4` zurückgenommen). **Am Abend wurde er nach der Freigabe des Owners angewendet (`5796a91`) und alle fünf Strecken wurden neu gebaut (`98f5a5d`, siehe letzte Tabellenzeile).** Der damalige Grund: `tools/validation/validate.py` vergleicht den SHA-256 von `circuit_chunks.py` mit `modules_sha256` im Build-Manifest **jeder** Strecke — nach dem Patch meldet `./tools/validate` für alle fünf Strecken „circuit_chunks changed: run ./tools/assets build", bis alle neu gebaut (je ≈ 20 min) und die Binär-Diffs (nur Generator-String im JSON-Chunk, BIN identisch) committet sind. Das wäre eine ungeprüfte Asset-Änderung großen Umfangs. Da der Standard-Blender 5.2.4 ist (der Patch läuft dort nie), bleibt der Branch validate-konsistent. (Stand Nachmittag:) 5.3 war für `./tools/assets build` erst nach FR-7 (Patch + Neubau der fünf Strecken) nutzbar — **das ist am Abend erfolgt, 5.3.0 ist jetzt der Produktions-Blender.**

## 4. Animation (D4)

**Neue 5.3-Operatoren** (Diff von `dir(bpy.ops.anim|pose|asset|action|armature)` 5.2.4 ↔ 5.3): `anim.world_space_copy`, `anim.world_space_paste` (Welt-Space-Kopieren von Objekt-/Bone-Animation; laut Release-Notes: *„Pasting onto constrained objects or bones isn't supported yet"*), `anim.rotation_mode_convert`, `anim.replace_action_duplicate`, `asset.external_asset_rename`.

| Test | Ergebnis |
|---|---|
| **Pose-Determinismus** (alle 165 Frames von `drive_idle`/`drive_left`/`defeat` am 55-Bone-Rig, Matrizen-Hash) | **identisch** in 5.2.4, 5.3 (Vulkan) und 5.3 (OpenGL) |
| **`anim.rotation_mode_convert`** auf einer Kopie von `drive_left` (alle 55 Bones, Quaternion → XYZ → Quaternion) | funktioniert (`FINISHED`), 4 ms je Konvertierung, **max. Abweichung der Pose-Matrizen 1·10⁻⁵** (Rundung des Tests) im Round-Trip; Parameter `mode` (`QUATERNION`, `XYZ`, `XZY`, `YXZ`, `YZX`, `ZXY`, `ZYX`, `AXIS_ANGLE`), `bake` |
| `anim.world_space_copy/paste` | im Operatorsatz vorhanden, **nicht** gegen Fahrer-Clips ausgewertet (siehe unten) |

**Wiederverwendung über zwölf Fahrer mit unterschiedlichen Proportionen** (Analyse, kein Eingriff; bestehende Animationen wurden **nicht** verändert):

* Die ausgelieferten Clips sind **je Fahrer gebacken** (Pose-Engine mit Zwei-Knochen-IK: Hände am Lenkrand, Füße auf Pedalen, Torso/Kopf als Weltachsen-Rotationen) — Kontakte hängen an der Kart-Geometrie und den Gliedlängen des Fahrers. Reine Rotationsübertragung (`retarget`-Verfahren: Welt-Rotationsänderung gegenüber der Ruhepose + Hüfthöhen-Skalierung) bricht diese Kontakte bei anderen Proportionen.
* Geeignet für Wiederverwendung sind **kontaktfreie Gesten** (Kopfbewegungen `react_nod/shake/gaze`, Mimik-Bones, Jubel mit freien Armen). Dafür sind die 5.3-Werkzeuge (`rotation_mode_convert`, Welt-Space-Kopie) nützliche Bausteine; Kontaktclips bleiben je Fahrer mit IK zu backen (Playbook).
* **Empfehlung** (nicht umgesetzt): eine kleine Testreihe „Mika-Geste → Fahrer mit anderem Rig" mit Pose-Hash- und Penetrationsprüfung, bevor irgendein Clip ersetzt wird.

## 5. Materialien und stilisierte Darstellung (D5)

* **EEVEE-Material-Lighting** (5.3): neue Nodes *Light Accumulation, Light Info, Light Evaluation, Shadow Raycast, Attribute (Light Mode), Vector Transform (Light Space)* — **EEVEE-only**; sie werden **nicht nach glTF exportiert** und von Defold nicht wiedergegeben. Defold rendert mit den eigenen Shadern (`lowpoly.fp`, `riff_stylized.fp`) über `COLOR_0`.
* **Sun Disc** (EEVEE-Himmel): *Breaking change* — Szenen mit aktivierter Sun Disc leuchten anders; betrifft nur Blender-Look-Dev/Renderings, nicht den Export.
* **Gemessen:** EEVEE-Render von Mika + Kart in 5.3-OpenGL ≙ 5.2.4 (max. 1/255), 5.3-Vulkan ≤ 0,08 % der Pixel > 2/255; exportierte PBR-Materialien (`Surface`, `COLOR_0`) bitgleich; Defold-Frame A = B (0 Pixel).
* **Schluss:** Die Material-Lighting-Nodes können den Look-Dev-Prozess in Blender verbessern, ändern aber **nichts** am Runtime-Look; keine neuen Runtime-Shader. Stiländerungen: keine.

## 6. Asset Libraries (D6)

Release-Notes 5.3: Asset-Library-Erweiterungen/Remote-Libraries (Extensions-Integration, Token-Authentifizierung, versionierte Ersatz-Assets `@b5_3`), im Asset-Browser *Verschieben zwischen Katalogen* und *Umbenennen* für externe `.asset.blend`-Dateien (`asset.external_asset_rename`).

**Test (isoliert, in Scratch):** ein Objekt als Asset markiert (Beschreibung + Tags `helmet`, `driver`), als `helmet.asset.blend` gespeichert, in frischer Datei per `bpy.data.libraries.load(assets_only=True)` verlinkt: in 5.2.4 **und** 5.3 funktionieren Markierung, Metadaten und Linking identisch (88 604 / 88 542 B).

**Empfehlung (keine Migration):** erst eine kleine **lokale** Test-Library mit *einer* Kategorie (z. B. Helme oder Werkzeuge der Boxencrew), Kataloge nach Bereich — `Drivers/Helmets`, `Karts/Wheels`, `Pit/Tools`, `Track/Stands`, `Track/Lights`, `Materials/Palette` — und Master bleiben in `assets/blender/`. Vorteil gegenüber dem Ist-Zustand (309 einzelne `.blend` in `assets/blender/`): Wiederverwendbarkeit ohne Dateiwahl; aber **kein klarer Vorteil**, der eine Migration rechtfertigt. Remote-Libraries/Extensions sind für dieses private Projekt irrelevant.

## 7. Stabilität (G3)

Je Version in einem Blender-Prozess am Mika-Master (headless):

| Test | 5.2.4 | 5.3.0 |
|---|---|---|
| 30 Exporte (plain/Draco im Wechsel), RSS-Verlauf | 432,3 → 436,1 MiB (**+3,8**) | 439,2 → 440,3 MiB (**+1,1**) |
| GLB-Größen über die Zyklen | stabil (94 / 622 kB) | stabil (94 / 622 kB) |
| 30 Import + Löschen + `orphans_purge` | 438,0 → 454,7 MiB (+16,7; 0,56 MiB/Import) | 439,6 → 455,3 MiB (+15,7; 0,52 MiB/Import) |
| Datenblöcke vorher → nachher | 253 Objekte / 214 Meshes / 3 Armaturen / 41 Actions / 4 Bilder / 1 Material → **unverändert** | **unverändert** |
| Abstürze, Shader-/Exportfehler | 0 | 0 |

Der Importer lässt je Aufruf rund 0,5 MiB im Prozess zurück (in beiden Versionen gleich — Allokator/Python, **kein** Datenblock-Leck). Ein erster, kombinierter Stresslauf zeigte scheinbar +230 MiB und wachsende GLB-Größen (622 → 683 kB) in **beiden** Versionen; Ursache war der Szenenzustand meines Test-Skripts (Import-Round-Trips verändern die ausgewählte Szene), nicht Blender — die getrennten Läufe oben sind die belastbaren.
Defold-Seite: 15 Profilläufe + 20 Mini-Läufe + 2 Spiel-Builds ohne Absturz, ohne `ERROR/SEVERE/FATAL`-Zeile, ohne Shader-Fehler.
