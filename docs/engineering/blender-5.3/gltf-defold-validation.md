# glTF/GLB → Defold 1.14.1: Validierung (Phase D2, D3, E3, F1)

Stand: 2026-11-11. Engine: Defold 1.14.1 (sha1 `ee283d4`), Bob-Pin `f47e0d21…`, Vulkan auf der Radeon 890M (RADV). Werkzeuge: `tools/blender_upgrade/defold_mini.py`, `glbinfo.py`, `geom_dev.py`.
Rohdaten: `benchmarks/blender-5.3/defold-mini/` (Berichte, Specs, Frames). **Kein Projektasset hat Texturen** (Inventur des Vorgängersprints: 1217 GLBs, 0 eingebettete Bilder) — die Texturtests laufen daher mit einem synthetischen Fixture.

## 1. Testaufbau

Ein Mini-Defold-Projekt (nur Scratch) mit privatem nested Xwayland, Extender-Engine mit dem Vulkan-Manifest des Spiels, `resource.profile=1`, MP4-Recorder → Frame. Je Variante ein eigener Engine-Prozess, Daten und Engine stammen aus demselben Bob-Lauf.
Hinweis: `vsync = 1` blockiert im nested Xwayland zeitweise den Swap (Engine hing bei 3 von ~20 Läufen) → Probe-Projekt nutzt `vsync = 0` (wie schon der Vorgängersprint).

## 2. Variante A (5.2.4) = Variante B (5.3) in der echten Engine

| Test | Ergebnis |
|---|---|
| Mika-Mesh (Skin, 55 Joints) + Hard-Rock-Kart-Body: Export aus 5.2.4 vs 5.3.0 → Bob → Engine-Frame | **0 Pixel Abweichung** (Mittel 0,0000/255, Max 0) |
| PNG-Textur-Fixture aus 5.2.4 vs 5.3.0 | Bild **identisch** (0 Abweichung) |
| Vollspiel-Build mit eingetauschten 5.3-Exporten (4 Mika-Clips + Kart-Body) vs. ausgelieferter Stand | **29 253 von 29 254** kompilierten Dateien byte-identisch (`game.arcd` 179 959 320 vs …308 B, ein einziges `hard-rock-kart.meshsetc` weicht in **9 Bytes** ab: Material-`baseColorFactor` 0,8 vs 1,0 — Master-Re-Export vs. Live-Session-Export, in 5.2.2/5.2.4/5.3 gleich, also kein Versionseffekt) |
| Ausgelieferte Mesh+Clip-Kombination im Mini-Projekt | animiert korrekt (Mika sitzt) → Harness und Engine in Ordnung |
| Headless-Re-Export des Mika-Meshes mit den Sitz-Clips | animiert **nicht** (Re-Export hat Stehen-Bindpose; Live-Rezept nutzt Sitzpose als Bind-Pose) — Eigenheit des vereinfachten Rezepts, versionsunabhängig; das ausgelieferte Mesh darf nie durch einen Headless-Re-Export ersetzt werden |

Bob-Build der Varianten: 0 Warnungen, 13,7–14,6 s (inkl. Extender-Engine).

## 3. Draco (D3, eingebaut in Blender; Defold importiert es)

Exportiert mit Standard-Quantisierung (Position 14, Normale 10, UV 12, Farbe 10, generisch 12) und erhöhter (18/12/14/10/14):

| Asset | unkomprimiert | Draco Standard | Draco hoch | Export 5.2.4 = 5.3 |
|---|---:|---:|---:|---|
| Mika (Skin) | 609 648 B | 81 912 B (−86,6 %) | 103 748 B | Dateigröße identisch |
| Hard-Rock-Kart | 470 224 B | 49 224 B (−89,5 %) | 68 648 B | identisch |
| Pit-Chief | 148 432 B | 16 804 B | 20 016 B | identisch |
| Pit-Technician | 161 296 B | 17 928 B | 21 840 B | identisch |

Genauigkeit (nach Rück-Import in 5.3, jeder Eckpunkt gegen den unkomprimierten Export): **Position ≤ 0,10–0,15 mm** (hoch: ≤ 0,01 mm), **Normalen ≤ 0,22°** (hoch 0,07°), **Skin-Gewichte ≤ 6·10⁻⁵**, Vertexfarben **und alle Alpha-Codes** (0 / .25 / .5 / .625 / .75 / 1) unverändert.

In Defold: Bob importiert die Draco-GLBs fehlerfrei (`KHR_draco_mesh_compression` required), **die kompilierten `.meshsetc` sind byte-gleich groß wie aus unkomprimierten Quellen** (Mika 980 064 B, Kart 841 435 B) — die Engine dekomprimiert zur Laufzeit nichts, Bob entpackt beim Import. Engine-Frames: Mittel 0,05–0,09/255 gegenüber unkomprimiert, 0,05–0,14 % der Pixel (Silhouettenkanten) abweichend (Quantisierung).
**Schluss:** Draco senkt Quelldatei-/Repository-Größe, **nicht** Laufzeitspeicher, Archivgröße oder Ladezeit, und verändert die Geometrie minimal. Bleibt aus (`3d-asset-standard.md`: „No Draco/quantization").

## 4. Meshopt — gemessen (nach Owner-Freigabe FR-3)

Blender bietet Meshopt nur über das externe Werkzeug `gltfpack`. Download und Ausführung des unsignierten Vendor-Binaries wurden zunächst vom Auto-Modus-Klassifikator blockiert (nicht umgangen) und erst nach der ausdrücklichen Freigabe des Owners („mach das alles bitte“) ausgeführt: `zeux/meshoptimizer` **gltfpack 1.3**, `gltfpack-ubuntu.zip`, sha256 `0666d9dc40d60fe5b9a45f3fc24f8e6ca87112974bd5de9ca57152aa13d06017` (Digest vor dem Entpacken geprüft; entpackt und ausgeführt in einem eigenen Cache-Verzeichnis außerhalb des Repos). Eingang: die vier Referenz-Exporte aus 5.3 (Mika-Mesh, Hard-Rock-Kart, zwei Boxencrew-Meshes). Rohdaten: `benchmarks/blender-5.3/meshopt/`.

| Variante (Name in den Rohdaten) | Mika (Quelle 609 648 B) | Kart (470 224 B) | Crew (148 432 / 161 296 B) | Erweiterungen |
|---|---:|---:|---:|---|
| **Meshopt verlustfrei** (`Mo_noq`, ohne Quantisierung) | 180 640 B (**−70 %**) | 173 908 B (−63 %) | 41 456 / 43 996 B (−72 %) | `EXT_meshopt_compression` |
| Modus „cc“ ohne Quantisierung (`Mo_cc_noq`) | 180 612 B | 173 960 B | 40 404 / 42 588 B | `EXT_meshopt_compression` |
| Meshopt **quantisiert** (`Mo_q`) | 92 028 B (−85 %) | 76 940 B (−84 %) | 23 940 / 24 404 B | `KHR_mesh_quantization`, `EXT_meshopt_compression` |

In Defold 1.14.1 (Mini-Projekt, Vulkan/Radeon 890M, Bob 0 Warnungen, Engine-Exit 0; Mika und Kart je als unkomprimiert / `Mo_noq` / `Mo_q`):

* Bob importiert `EXT_meshopt_compression` fehlerfrei und **dekomprimiert beim Build**: kompilierte `.meshsetc` Mika 980 064 B (unkomprimiert) / 977 968 B (verlustfrei) / 975 417 B (quantisiert), Kart 841 435 / 841 362 / 839 923 B — Abweichung ≤ 0,5 %, also **keine Laufzeit-Einsparung** (wie bei Draco).
* Ladezeit des Modells 10–15 ms in allen Varianten, Speicher (RSS 128,3–128,7 MiB, PSS 91,0–91,4 MiB, GTT 6,3–8,5 MiB) im Rauschen.
* **Bild:** verlustfreies Meshopt → Engine-Frame **pixelidentisch** (maximale Differenz 0, 0 % der Pixel abweichend) für Mika und Kart. Quantisiertes Meshopt **verändert** das Bild (max. Differenz 78 bzw. 206 von 255, 1,28 % bzw. 1,55 % der Pixel > 2) — die Quantisierung gibt Genauigkeit ab, das widerspricht „keine Qualitätsabsenkung“.

**Schluss:** Verlustfreies Meshopt senkt wie Draco nur die Quelldateigröße im Repository (≈ −70 %), nicht Laufzeitspeicher, Archivgröße oder Ladezeit, und das Bild bleibt identisch. Es wäre ein zusätzlicher Nicht-Blender-Schritt mit einem unsignierten externen Binary und liefert zur Laufzeit nichts: **nicht in die Pipeline übernommen** (Owner-Entscheidung, falls die Repository-Größe wichtiger wird; dann nur die verlustfreie Variante, ohne `KHR_mesh_quantization`). Nicht gemessen: Meshopt an Streckenchunks (nur die vier Referenz-Assets).

## 5. KTX2 (D2): Blender-Encoder und Defold-Import

Fixture: texturierter Low-Poly-Würfel mit Base Color (sRGB), Normal und ORM (Non-Color), je 512², mit Rauschen (realistischer als glatte Verläufe). Export aus 5.3 (`export_image_add_compressed_images`).

| Variante | GLB-Größe | `.texturec` (Base Color) | Bild vs PNG | Hinweis |
|---|---:|---:|---|---|
| PNG (5.2.4 / 5.3) | 1 379 432 / 1 379 792 B | 1 048 622 B (RGBA8) | — / identisch | Baseline |
| WebP (5.3) | 1 449 952 B | wie PNG | identisch | Bob: *„unsupported image MIME type 'image/webp'"* → WebP wird ignoriert, PNG-Fallback genutzt |
| KTX2 (ETC1S Farbe, UASTC Daten) | 1 961 400 B (**größer**: PNG bleibt daneben) | **786 478 B (RGB8)** | Mittel 0,43/255, max 31, 0,5 % der Pixel > 8 | `export_compressed_images_fallback` True/False ergab **byte-identische** Dateien |
| KTX2 + Zstd (UASTC-Daten) | 1 862 420 B | 786 478 B | wie KTX2 | von Bob akzeptiert (Zstd-UASTC im Bob-Test dokumentiert) |

* **Defold liest KTX2 in glTF** (`image/ktx2`, `KHR_texture_basisu`) und kompiliert zu `.texturec`; **ohne Texture Profile transkodiert Bob zu unkomprimierten RGB8/RGBA8**. Der „kleinere" `.texturec` entsteht nur durch den entfallenen Alphakanal (RGB statt RGBA) — **keine** GPU-Kompression, also **keine** Speicherersparnis pro Pixel.
* Laufzeitmessung (Mini-Projekt, 3 Wiederholungen je Variante, 2,4 s nach dem Start): **RSS 128,6–129,5 MiB, PSS 91,5–92,3 MiB, GTT 5,4–7,4 MiB — innerhalb der Streuung**, VRAM 15,8 MiB konstant; Textur-Ressourcenladen (jeweils letzter von 3 Läufen) 2,0–3,4 ms (PNG-Varianten) gegenüber 3,5–4,5 ms (KTX2-Transkodierung). Ladezeit des Collection-Proxys 2,2–4,9 ms.
* **Die virtuellen Bildpfade** folgen `<datei>.glb/images/<Bildname>_<Vorkommen>.<Endung>`; Blender 5.3 benennt Bilder nach dem **Dateinamen** des Quellbildes (`src_crate_basecolor`), bei doppelten Namen zählt das Vorkommen hoch (`…_0.ktx2`, `…_1.png`).
* Alle drei PBR-Maps (Base Color sRGB, Normal und ORM Non-Color als UASTC) kompilieren aus KTX2 und PNG und laden fehlerfrei.

**Schluss:** KTX2 ist technisch importierbar, bringt aber ohne Texture-Profil (`game.project`, freigabepflichtig) keine Laufzeitersparnis und vergrößert die Quell-GLB. Keine automatische Umstellung; kein Asset betroffen.

## 6. Automatische Materialzuordnung / PBR (F1)

* Bob mountet pro GLB virtuelle Ressourcen: `<datei>.glb/materials/<Name>_<n>.material`, `…/images/…`, `…/meshes/…`. Ein `.model` darf auf das virtuelle glTF-Material zeigen; es kompiliert (`CrateMat_0.materialc`, 301 B) und lädt.
* Ohne explizite Sampler-Bindungen **und** ohne Szenenbeleuchtung im Render-Script erscheint das PBR-Material schwarz (Mini-Projekt mit dem eingebauten Render-Script). Mit expliziten Bindungen (das, was der Editor bei *Auto Fill* schreibt) kompilieren alle drei Maps. Das Spiel bindet seine **eigenen** Materialien (`lowpoly.material`, `mika_skinned.material`) explizit im `.model`; **es wird nichts automatisch ersetzt** — alle 29 254 kompilierten Dateien des Spiel-Builds bleiben bis auf die genannten 9 Bytes gleich.
* Bestehende Render-Scripts/Materialien: unverändert, Build mit 0 Warnungen/Fehlern, keine neuen Shader.

## 7. Partikeleffekte (F3)

Nicht neu gemessen (Eigenmaterialien `fx*.material`, `wx_*`; Herstellerangabe 94–95 % schnellere Vertexerzeugung bezieht sich auf Standardmaterialien). Die Effekte wurden nicht angefasst; sichtbar wären Unterschiede nur in effektreichen Strecken als Frametime-Differenz (Thunderforge/Frostfire) — dafür gilt der A/B des Vorgängersprints (`06-performance-report.md`: keine Verschlechterung). **Keine Abschwächung der Effekte.**
