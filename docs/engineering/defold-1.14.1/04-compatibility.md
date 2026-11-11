# Plattform-, Shader- und Toolchain-Kompatibilität (C2)

Stand: 2026-11-11. Alle Aussagen stammen aus dem echten `bob.jar` (1.14.0 und 1.14.1), der offiziellen 1.14.1-Ankündigung
(<https://defold.com/2026/11/10/Defold-1-14-1/>), den Handbüchern (Bob, Fonts) und Läufen auf dieser Maschine.

## Toolchain

| Punkt | Wert | Beleg |
|---|---|---|
| Engine | 1.14.1 stable, sha1 `ee283d4dad9fa451dd6399d83602e1dc25133681` | `tools/defold-version.json`; `https://d.defold.com/stable/info.json`; Engine meldet zur Laufzeit `1.14.1` |
| Bob | SHA-256 `f47e0d21…b710b45` (1.14.1), `90da8341…958d0f` (1.14.0) | Download per Pin geprüft, beide Hashes stimmen mit den Pins überein |
| Java | OpenJDK **25.0.4.1** (Fedora/Red Hat) vorhanden; Bob-Handbuch verlangt OpenJDK 25; Bob selbst wurde mit Adoptium 25.0.4.1 gebaut | `java -version`, `META-INF/MANIFEST.MF` im Jar |
| Build | `./tools/defold build` → Bob `--platform x86_64-linux --variant debug --archive`, Custom-Engine über den Defold-Extender (benötigt Netz) | Clean-Build beider Seiten: Exit 0, 0 Fehler, 0 Warnungen im Log |
| Native Extensions im Spiel | **keine** (`ext.manifest`: 0; `dependencies`: 0 in `game.project`) | `benchmarks/defold-1.14.1/inventory-assets.py` |
| Native Extension außerhalb des Spiels | `extension-automation-bridge` 2.6.0 (nur Debug, nur per `--bridge`/`./tools/qa`, nie im Release) – nutzt `dmWebServer::AddHandler` | `tools/automation-bridge.json`, siehe Abschnitt „Automation Bridge" |

## Breaking Changes aus der Ankündigung gegen den Bestand

| Änderung 1.14.1 | Betroffen? | Befund |
|---|---|---|
| GLES 2.0 / WebGL 1 standardmäßig ausgeschlossen (`exclude_gles_sm100` 0→1) | nein | Alle Projekt-Shader sind `#version 140` (GLSL 1.40/GLES3-Familie). Das Projekt baut kein HTML5 und kein Mobile. `game.project` unverändert. |
| `dmWebServer::AddHandler()` mit zusätzlichem OpenAPI-Argument | **ja – nur Automation Bridge** | Spiel selbst hat keine Extension. Bridge: Ergebnis des 1.14.1-Builds siehe unten. |
| Neue Font-Voreinstellung „Vector" | nein | Beide Fonts (`hud_display.font`, `hud_label.font`) sind explizit `TYPE_DISTANCE_FIELD`; sie laufen unverändert weiter. |
| `lighting.glsl` neu strukturiert (`sample_light`, `mat4 view_matrix`) | ja, behoben | Die alte 2-Argument-Überladung `diffuse_lambert(normal, view_position)` existiert nicht mehr → Build-Blocker; je 1 Zeile in `lowpoly.fp` / `riff_stylized.fp`. |
| Windows-Backend-Wahl (OpenGL/Vulkan/DX12) im App-Manifest | nein | Betrifft Windows-Paketierung; Linux-Manifest unverändert. Kein Wechsel des Linux-Renderings (Vulkan wie zuvor). |
| iOS-/Android-/HTML5-Änderungen (`home_indicator_mode`, Pixel-Ratio, Gamepad-Maps) | nein | Keine dieser Zielplattformen wird gebaut. |

## Shader: Prüfung der einzigen Code-Änderung

`builtins/materials/lighting.glsl` wurde aus beiden Jars extrahiert und verglichen. Neu in 1.14.1: `light_normalize()` (null-sicher),
`sample_light()` (Richtung + Radianz getrennt), `view_matrix` als Parameter, `range = max(range, eps)`, Spot-Innenkegel
`max(cos(inner/2), outer+eps)`. Für Richtungs- und Punktlicht ist die Mathematik identisch; Abweichungen existieren nur in Randfällen
(Nulllänge, Range 0, Spot-Kegel).

Wichtiger: Das Projekt ruft `diffuse_lambert(...)` **nur** im Zweig `native_lighting.x > 0.5` auf. Das Render-Script setzt diese Konstante
aus `racing.native_lights` (`game.project`: `native_lights = 0`). Ohne native Lichtkomponenten (das Spiel hat keine) ist
`light_count = 0`, die Summe also `0` – in beiden Engine-Versionen. Die Signaturänderung kann das Standardbild deshalb nicht verändern; der
Bildvergleich in `05-regression-tests.md` bestätigt es empirisch.

SPIR-V/GLSL-Kompilierung: der Clean-Build enthält alle Shader-Bundles (`build/default/**/*.shbundlec`), 0 Shader-Fehler.

## Vector Fonts: Voraussetzungen (D4, Handbuch + Probe)

* Vector-Modus braucht Grafik-Unterstützung für **`RGBA16F`- und `R32UI`-Texturen**; es gibt **keinen automatischen Rückfall auf SDF**
  („Use Bitmap or SDF fonts … when targeting unsupported graphics adapters"). Nicht für GLES 2 / WebGL 1.
* *Static* Glyph-Erzeugung benötigt kein App-Manifest; *Dynamic* (Laufzeit-Glyphen, volles Text-Layout/HarfBuzz) verlangt „Use full
  text layout system" im App-Manifest = Änderung am Engine-Build (`desktop.appmanifest`) und damit freigabepflichtig.
* Ergebnis der Probe (Qualität, Speicher, OpenGL-Rettungspfad): `03-feature-review.md`, Abschnitt D4.

## Vulkan / OpenGL

Kein Wechsel. `desktop.appmanifest` unverändert, Laufzeit wählt Vulkan auf der Radeon 890M (RADV STRIX1, Mesa 26.2.5); der
OpenGL-Rettungspfad (`tools/graphics-opengl.settings`) ist unverändert. Jeder Benchmark-Lauf enthält die Zeile
`Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`; die RTX 5070 steht im Leerlauf (P8, 0 %).
