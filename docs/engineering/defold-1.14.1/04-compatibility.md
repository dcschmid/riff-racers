# Plattform- und Shader-Kompatibilität (C2)

## Zielplattformen des Projekts

Gebaut/validiert: **Linux x86_64** (Debug/Release, Vulkan + OpenGL-Fallback-Exe),
HTML5-Release-Pfad existiert in `scripts/build-release.sh`, macOS/Windows-Kontexte
sind im Manifest vorbereitet, aber nicht QA-freigegeben.

## 1.14.1-Default-Änderungen mit Plattformbezug

| Änderung | Auswirkung auf Riff Racers |
|---|---|
| GLES2/WebGL1-Shader standardmäßig aus (`exclude_gles_sm100` 0→1) | Keine: Linux-Shaders sind `#version 140`; kein WebGL1-Ziel gebaut. HTML5-Builds würden ohne SM100-Shader gebaut — für spätere WebGL1-Support-Entscheidung ggf. `exclude_gles_sm100 = 0` setzen (Freigabe nötig, game.project). |
| `lighting.glsl` API-Umbau | Behoben: 2 Call-Sites in `lowpoly.fp`/`riff_stylized.fp` auf neue Signatur. Weitere Nutzer: keine (grep über alle `.fp/.vp/.glsl`). |
| `skinning.glsl` `get_skin_matrix()` neu | `mika_skinned.vp` nutzt nur `get_skinned_position/_normal` — unverändert. |
| `font-df.*` / `label*.material` Shader aktualisiert | Projekt-HUD nutzt `font-df.material` → neuer Shader, gleiche Semantik; visuell in F2 geprüft. |
| Windows-Backend-Auswahl (GFX settings) | Betrifft Windows-Paketierung; Linux-Manifest unverändert (Vulkan bevorzugt, OpenGL-Fallback wie bisher). |
| `home_indicator_mode`, iOS/Android-Fixes | keine Zielplattform im Release. |
| HTML5 `max/min_pixel_ratio`, Startfixes | HTML5-Buildpfad nutzt Defaults; keine Verhaltensänderung ohne Edit. |

## Shader-Kompilation

Candidate-Build: 0 Shader-Fehler, SPIR-V vollständig (`build/default/*.shbundlec`).
GLSL-Kompilierung vollständig erfolgreich — Bedingung aus C2 erfüllt.

## Vulkan vs. OpenGL

Kein Wechsel: `desktop.appmanifest` unverändert, Laufzeit wählt Vulkan auf der
Radeon 890M (RADV STRIX1), OpenGL-Rescue-Pfade (`tools/graphics-opengl.settings`)
unverändert. `game.project` Graphics-Sektionen: 0 Änderungen.
