# Verbleibende Probleme (09) — offene Punkte nach der Migration

## Vorbestehend (NICHT durch 1.14.1 verursacht)

| ID | Problem | Status |
|---|---|---|
| PRE-1 | `tools/validate`: 1 Content-FAIL `atmosphere iron_chorus` (baseline main, VOR Migration; Kandidat identisch) | offen, inhalts-seitig |
| PRE-2 | `collection.max_instances=4096` uncommitted im Arbeitsbaum (baseline-Bestand) — Kandidat übernimmt es; Commit steht aus | Freigabe für Commit offen (kein game.project-Eingriff nötig, Wert schon gesetzt) |
| PRE-3 | `particle_fx.max_emitter_count` hängt am Default 64 (Budget 52+12) | pinsen = game.project-Änderung, Freigabe erforderlich |

## Umgebungs-Grenzen (Messtechnik)

| ID | Grenze | Folge |
|---|---|---|
| ENV-1 | `amdgpu_top` nicht installiert | GPU-Speicher: nur VmRSS + Treiber-Kategorien getrennt; kein dedizierter VRAM-Wert (iGPU, shared) — NICHT MEASURED statt erfunden |
| ENV-2 | `wmctrl` nicht installiert | Session-Shim `/tmp/benchbin/wmctrl`; Fenstergröße aus RENDER_BENCHMARK-Payload asserted statt gesetzt |
| ENV-3 | Xvfb/GLX-Desktop-Metriken unter Wayland teils CPU-Raster | QA-DIAGNOSTIC-Hinweis im Smoke; GPU-Pfad über Vulkan-Device-Log belegt (RADV STRIX1) |

## Offene Testfälle (nicht reproduzierbar / nicht ausgeführt in diesem Durchlauf)

| ID | Testfall | Grund |
|---|---|---|
| OPEN-1 | Vector-Font-Isolationstest (1280×800→720p, Glyphenabdeckung) | needs positive Test; nicht angeordnet; SDF-Fonts bleiben |
| OPEN-2 | BENCH-07 Boxenstopp Crew-Animation als dediziertes 60-s-Fenster | Pit-Crew läuft nur innerhalb der 90-s-Rennfenster; Separat-Szenario braucht Editor-Freigabe |
| OPEN-3 | BENCH-10 Riff-Rewind-Highlight-Dauerlast | Highlight-Speicherung ist optional; ohne implementierten Dauerbetrieb NICHT MEASURED |
| OPEN-4 | BENCH-11 Langzeit-Rennverlauf > 30 min | 3×90 s statt Dauerlauf; RAM-Drift-Trend offen |
| OPEN-5 | macOS/Windows/iOS/HTML5-Builds | Plattformen nicht QA-freigegeben; Manifest nicht gebaut |
| OPEN-6 | `create_go_bones:false`-Messung (553 Bone-GOs) | Vorschlag; bräuchte Skin-Sichtprüfung — nicht angewendet |

## Nachzuvollziehen bei nächstem Editor-Schritt

- Frostfire/Imani Nachmessung (292/310) ist 1.14.0-Beweis; 1.14.1 ändert Pool-Schlüssel
  nicht (meta.properties-Diff) — Übertrag gilt, neue Messung bei jeder künftigen
  Roster-/Pit-Änderung Pflicht.
