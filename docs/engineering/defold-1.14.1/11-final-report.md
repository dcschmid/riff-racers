# Abschlussbericht (11)

Stand: 2026-11-11. Zweiter, unabhängiger Durchlauf; alle Zahlen aus Läufen dieser Sitzung (Belege in `01`–`10`).

## Migration

* Ausgangsversion 1.14.0 → **1.14.1** (sha1 `ee283d4d…3133681`, Bob und Engine zur Laufzeit als 1.14.1 gemeldet).
* Branch dieser Validierung: `migration/defold-1.14.1-validation`; Baseline-Commit `afc5510` (vor der Migration), Messstand `70ed8cf`; Migrations-Commits `8b5f8d9`, `f476e51`, `b97f5db` — **bereits auf `main`/`origin/main`**.
* Änderungsmenge: Pin, 2 Shader-Zeilen, Credits-Quelle + generierte `credits.lua`. `game.project`: 0 Änderungen.
* Build: Clean Build beider Seiten Exit 0, 0 Fehler/Warnungen. Runtime: Start auf der Radeon 890M (RADV STRIX1) in jedem Lauf belegt, RTX 5070 im Leerlauf.

## Engine-Verbesserungen (D1–D9)

| Neuerung | Status | Begründung |
|---|---|---|
| Schnellere Transform-/Model-Updates | automatisch wirksam | Iron Chorus reproduzierbar besser (+7,8 % FPS, −6,2 % P99); sonst im Rauschen; Ursache nicht bewiesen |
| Partikelformat | automatisch (Wirkung auf Eigenmaterialien unbelegt) | alle 6 Effekte nutzen eigene Materialien; Herstellerangabe gilt für Standardmaterialien |
| Vektor-Fonts | nur als Test | schärfer (+30 % Kantengradient), Build-Daten 114 → 447 KB (ursprünglich vertauscht berichtet, korrigiert in Paket 18); kein SDF-Rückfall, `RGBA16F`/`R32UI` nötig → nicht übernommen |
| Gain/Pan pro Play-ID | nur als Test | A/B belegt: 1.14.1 unabhängig, 1.14.0 ignoriert `play_id`; keine Spiellogik geändert |
| Lua-Debugger (DAP) | nur als Test, Standard aus | Breakpoints in Funktion/Koroutine/GUI-Script belegt; nur 127.0.0.1; Release-Engine enthält ihn nicht |
| Ressourcen-Ladeprofil | nur als Test (Engine-Override) | Format belegt; Rennwelt-Ladephase nicht ausgewertet |
| MP4-Aufnahme | nur als Test, nur Debug-Engine | H.264 1280×800 belegt; Release-Engine enthält sie nicht |
| Draco/Meshopt/KTX2 | bewusst nicht übernommen | 1217 GLBs ohne eingebettete Bilder und ohne Kompression; Importfunktion, kein Laufzeitvorteil |
| GLES2/WebGL1-Ausschluss, Windows-Backends, Mobil/HTML5 | ohne Wirkung | keine solche Zielplattform |

## Performance (Level 1, Debug-Engine, 1280×800, Vulkan/Radeon 890M, 12 Fahrer, 60 s Rennfenster, 3 Läufe je Seite/Strecke)

* **Durchschnittliche FPS (Median) 1.14.0 → 1.14.1:** Iron Chorus 86,6 → 93,3 · Razorline 87,7 → 91,4 · Cathedral 98,8 → 98,4 · Thunderforge 105,7 → 109,6 · Frostfire 76,5 → 79,6.
* **P99-Frametime (ms):** 22,7 → 21,3 · 21,8 → 21,5 · 21,2 → 20,2 · 18,6 → 18,0 · 25,7 → 23,7. P95 und Median-Frametime im Rauschen bzw. besser (schlechtester Wert: Cathedral-Median +2,2 %, im Rauschen); **keine Warnschwelle verletzt**.
* **RAM:** RSS-Mittel −5,2 % … +2,8 % (gemischtes Vorzeichen), Treiber-„VRAM" ≈ 180 MiB, GTT 136–368 MiB, beide gleich; **kein dedizierter VRAM-Wert existiert** (APU), Kategorien nie addiert.
* **Ladezeit** (Start → Rennbeginn): 7,89 s → 7,83 s.
* **Größte messbare Verbesserung:** Iron Chorus. **Größte verbleibende Schwachstelle:** Hauptthread-CPU-Bindung (96 % eines Kerns, CPU auf 2,0 GHz gedeckelt), nicht von der Engine beeinflusst; strukturell 553 Bone-Game-Objects je Rennwelt.
* Hardware/Bedingungen: Fedora 44 KDE/Wayland, Mesa 26.2.5, Kernel 7.2.15, nested Xwayland (1:1 Pixel), Qualität HIGH, VSync/Limiter aus, ruhige Maschine (Fremdlast ≤ 8 %).

## Qualität

* **Bestanden (beide Engines, A/B):** `smoke`, `input-smoke`, `pit-probe`, `collision-probe` (391 Trials), `polish-smoke`, `menu-gamepad-smoke`; **Rundenzeiten aller drei Fahrprofile identisch auf 0,01 s**; `automation-smoke` (Bridge auf 1.14.1).
* **Fehlgeschlagen, aber auf beiden Engines identisch (vorbestehend/Umgebung):** `cut-probe` (dieselben 7 von 17 Szenarien, dieselben Zeiten), `menu-smoke` (tastengesteuerte Journey im nested X).
* **Kapazität:** Engine-Bisektion Frostfire auf 1.14.1: `model.max_count` 292 gemessen = 292 vorhergesagt; kein Limit-Diff nötig.
* **Bildvergleich:** 17 Szenen, Geometrie/Texturen/Beleuchtung/Karts pixelgleich; nur schwache HUD-Textkanten (neuer Font-Shader) und zufällige Wetterpartikel. Keine unbeabsichtigte oder kritische Abweichung.
* **Nicht ausgeführt:** `tools/validate`, `qa smoke`, Pit-Fall (310) der Frostfire-Messung, Langzeit-/Leak-Test, Release-Engine-Vergleich, BENCH-06/07/09/10/11, Audio-Smoke über das Standardgerät, UI-Pixelvergleiche außer HUD, andere Plattformen (siehe `09`).
* **Bekannte Regressionen:** keine gefunden. **Offene technische Risiken:** Vektor-Fonts hängen an `RGBA16F`/`R32UI` (nur falls später migriert); die zweite Sitzung/Xvfb-Helfer-Kollision (ENV-3).

**Die Migration ist damit nach den ausgeführten Prüfungen als funktions- und leistungsgleich belegt. Als vollständig abgeschlossen im Sinne des Auftrags gilt sie erst nach den offenen Punkten in `09`** (insbesondere `tools/validate` und der Langzeit-/Speichertest).

## Freigabe erforderlich

Keine Freigabe ist für die Migration selbst nötig. Optional (Details und Diffs in `09`): F1 `[particle_fx] max_emitter_count = 64` (`game.project`), F2 `create_go_bones: false` (Asset-Änderung), F3 HUD-Vektor-Fonts, F4 Texture Profile (`game.project`).
