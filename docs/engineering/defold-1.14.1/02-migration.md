# Durchgeführte Migration 1.14.0 → 1.14.1

Stand: 2026-11-11. Die Migration selbst (Level 1, reine Engine) ist seit `8b5f8d9`/`f476e51`/`b97f5db` auf `main`. Diese Datei beschreibt, was
geändert wurde, wie es isoliert und rückbaubar ist und womit es in der zweiten Validierung belegt wurde.

## Änderungen (vollständig)

| Änderung | Datei | Begründung / Beleg |
|---|---|---|
| Engine-Pin 1.14.0 → 1.14.1 (`version`, `sha1`, `bob_sha256`) | `tools/defold-version.json` | Stable-Kanal `d.defold.com/stable/info.json` = 1.14.1; sha1 `ee283d4d…3133681`; Bob-SHA-256 `f47e0d21…b710b45` – Download gegen den Pin geprüft |
| `diffuse_lambert(normal, view_position)` → `diffuse_lambert(normal, view_position, mtx_view)` | `game/render/lowpoly.fp` (Z. 296), `game/render/riff_stylized.fp` (Z. 115) | `builtins/materials/lighting.glsl` hat in 1.14.1 `view_matrix` als Parameter; die 2-Argument-Überladung existiert nicht mehr → Build-Blocker. Der Aufruf liegt im Zweig `native_lighting.x > 0.5`, den das Spiel nicht aktiviert (`racing.native_lights = 0`), und ohne Lichtquellen ist die Summe `0` in beiden Versionen (Analyse: `04-compatibility.md`) |
| Engine-Version in der Credits-Quelle | `assets/licenses/defold/sources.json` | Credits-Fidelity-Prüfung der Validierung verlangt Pin-Konformität; Lizenztexte 1.14.0 ≡ 1.14.1 (SHA je Datei) |
| `game/content/credits.lua` | regeneriert aus `sources.json` | Folgeartefakt (`tools/asset_import/shell_assets.py`) |

Nicht geändert: `game.project` (0 Änderungen durch die Migration; die separate Instanz-Anhebung in `70ed8cf` ist owner-approved und engine-unabhängig),
Gameplay, Physik, KI, Audio, Assets, Render Scripts, andere Shader, App-Manifest, Abhängigkeiten.

## Isolierung und Reproduzierbarkeit

* Beide Messstände sind Worktrees desselben Commits `70ed8cf` (siehe `01-baseline.md`); die Baseline ist exakt die Rückbau-Diff dieser fünf Dateien (`10-rollback.md`).
* Der geteilte Arbeitsbaum wurde weder gebaut noch verändert; alle Builds, Probes und Benchmarks liefen in den Worktrees bzw. in einem Scratch-Probe-Projekt.
* Commits dieser Validierung liegen auf dem Branch `migration/defold-1.14.1-validation` (nicht auf `main`), getrennt nach Werkzeugen, Probes und Dokumentation.

## Validierung (Verweise)

| Prüfung | Ergebnis | Wo |
|---|---|---|
| Clean Build beider Seiten, Shader-Kompilierung | Exit 0, 0 Fehler/Warnungen, alle `.shbundlec` erzeugt | `01`, `04` |
| Start auf der Radeon 890M | `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, RTX 5070 im Leerlauf | `environment.json`, jeder Lauf |
| Automation Bridge (externe Native Extension, `AddHandler`-Änderung) | baut mit 1.14.1 (Extender 18 s) und besteht `automation-smoke` (Bridge 2.6.0, API v2, 34 Capabilities) | `04`, `05` |
| Bildvergleich 1.14.0 ↔ 1.14.1 | 17 Szenen, keine Geometrie-/Material-/Beleuchtungsabweichung; nur schwache HUD-Textkanten | `05` |
| Funktions-Regression A/B | `05` |
| Leistung/Speicher | `06`, `07` |
| Feature-Proben D4–D8 | `03` |
| Kapazität | `08` |
