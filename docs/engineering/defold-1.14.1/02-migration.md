# Durchgeführte Migration 1.14.0 → 1.14.1

## Was geändert wurde (Level 1 — reine Engine-Migration)

| Änderung | Datei | Begründung |
|---|---|---|
| Engine-Pin 1.14.0→1.14.1 (version/sha1/bob_sha256) | `tools/defold-version.json` | Stable-Kanal `d.defold.com/stable/info.json` = 1.14.1, sha1 `ee283d4dad9fa451dd6399d83602e1dc25133681`; Bob-SHA-256 `f47e0d21…710b45` (Download verifiziert) |
| `diffuse_lambert(normal, view_position)` → `diffuse_lambert(normal, view_position, mtx_view)` | `game/render/lowpoly.fp`, `game/render/riff_stylized.fp` (je 1 Zeile) | `builtins/materials/lighting.glsl` erhielt in 1.14.1 eine neue API (`sample_light`/Spot-Support/`view_matrix`-Parameter); alte 2‑Argument-Überladung existiert nicht mehr → Build-Blocker, minimaler Signatur-Fix. Identische Semantik für den einzigen genutzten Fall (Punkt-/Direktlich-Licht, view-Raum). |
| Benchmark-Runner `benchmarks/defold-1.14.1/run-benchmark.py` | neu | nutzt existierenden `tools/render_audit/benchmark.py`, ergänzt VmRSS-Abtastung; keine Harness-Änderung am Projekt |

Nicht geändert: `game.project` (kein Limit, kein Rendering-Schalter), Gameplay, Assets, Shadertext außer den zwei Signaturzeilen.

## Isolierung

Baseline: `main @ afc5510`, Engine-Bestand kopiert nach `build/migration/1.14.0/`.
Kandidat: Worktree `../riff-racers-1141`, Branch `migration/defold-1.14.1`, identischer
Arbeitsbaum-Inhalt (rsync inkl. uncommitted `collection.max_instances=4096`), eigener
Bob-Cache `.cache/defold/bob.jar` (SHA verifiziert).

## Breaking-Change-Prüfung (C2) — Fakten aus bob.jar, nicht Modellwissen

- `exclude_gles_sm100.default` 0→1: GLES2/WebGL1-Shader raus. Projekt: Linux-Desktop
  Vulkan/GL, Shaders `#version 140` (GLES3-Familie) → **keine Auswirkung**. HTML5 wird
  nicht gebaut; macOS/Windows-Kontexte unverändert.
- `lighting.glsl` umgebaut (einziger Build-Blocker, behoben, siehe oben).
- `skinning.glsl` intern (`get_skin_matrix` neu), aber `get_skinned_position`/
  `get_skinned_normal` unverändert signaturgleich → `mika_skinned.vp` kompatibel.
- `font-df.*`/`label*.material` modifiziert, aber Vector-Fonts (`font-vector.*`) sind
  NEU und werden nicht genutzt; Projekt-SDF-Fonts nutzen das aktualisierte
  `font-df.material` automatisch — visuell identisch oder besser, keine Projektänderung.
- `assets/licenses/defold/sources.json`: engine_version 1.14.0→1.14.1 (+Tag-URLs) —
  `tools/validate` Credits-Fidelity verlangt Pin-Konformität; alle Lizenztexte
  1.14.0≡1.14.1 (sha256-Identität pro Datei geprüft, Patch-Release), SHAs unverändert.
  Folge-Artefakt `game/content/credits.lua` über `tools/asset_import/shell_assets.py`
  neu generiert (validate: "shell resource stale" → nach Generierung wieder konform).
- `runtime_generation` deprecated: Projekt-.font-Dateien setzen das Feld nicht → unaffected.
- `profile` (Resource-Loading-Logging) existiert jetzt als Bob-Key — D7, siehe Feature-Review.
- Engine-Binary: Bob zieht den Manifest-Build über Defolds Remote-Build-Service für den
  neuen sha1 (identischer Mechanismus wie 1.14.0; Build brauchte Netz).

## Build-/Laufzeit-Validierung

| Prüfung | Baseline 1.14.0 | Kandidat 1.14.1 |
|---|---|---|
| `tools/defold build` | Erfolg (warm 32 s) | Erfolg nach Signatur-Fix (warm 41 s, 0 ERRORs) |
| `tools/defold smoke` | RUNTIME PASS | RUNTIME PASS |
| `riff-capacity check` | UNKNOWN (keine FAIL/WARN) | UNKNOWN (keine FAIL/WARN) |
| `tools/validate` | 1 Content-FAIL (atmosphere iron_chorus, VOR der Migration vorhanden) | identischer Einzelfehler (inhalts-geteilt, nicht engine) |

Details Messtechnik: `06-performance-report.md`.
