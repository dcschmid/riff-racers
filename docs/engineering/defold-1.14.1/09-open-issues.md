# Verbleibende Probleme und Freigaben (09)

Stand: 2026-11-11. Bereits vorhandene Fehler sind **[vorbestehend]**, Messgrenzen **[Umgebung]**, nicht ausgeführte Tests **[offen]**.

## Entscheidungen, die Ihre Freigabe brauchen (nichts davon ist umgesetzt)

| # | Punkt | Konkreter Diff / Begründung |
|---|---|---|
| F1 | `[particle_fx] max_emitter_count = 64` explizit setzen (`game.project`) | `[particle_fx]` um die Zeile `max_emitter_count = 64` ergänzen. Das Emitter-Budget des Spiels (52 + 12 = 64) hängt heute am Engine-Default und ist zu 100 % ausgelastet; Verhalten unverändert, die Kopplung wird sichtbar (`08`) |
| F2 | `create_go_bones: false` für die Renn-Fahrer-Modelle | spart 553 Bone-Game-Objects je Rennwelt (≈ 25–27 %) und deren Transform-Arbeit; ändert generierte Model-Dateien, braucht Skin-/Optik-Sichtvergleich — **kein** `game.project`-Eingriff, aber eine Asset-Änderung |
| F3 | HUD auf Vektor-Fonts umstellen | optional; schärfer, Build-Daten 114 → 447 KB (Vector mit Outline-Daten; ursprünglich vertauscht berichtet, korrigiert in Paket 18), aber kein Auto-Rückfall auf SDF, `RGBA16F`/`R32UI` nötig, Knoten-„Font Size" je Szene (`03`, D4). Nicht empfohlen ohne eigenen Auftrag |
| F4 | Texture Profile für die 170 MiB `.texturec` (Himmels-Cubemaps, UI-Atlanten) | würde über `[graphics] texture_profiles` in `game.project` laufen; Sichtprüfung nötig (`03`, D2). Nicht Teil der Migration |

Keine Freigabe nötig für: Limits (kein Diff, `08`), Shader-/Plattformkonfiguration (unverändert), App-Manifest (unverändert).

## Vorbestehend

| ID | Problem | Status |
|---|---|---|
| PRE-1 | `tools/validate`: `FAIL: atmosphere: iron_chorus: bank overlaps a jump, hazard, route or grid safety area at node 143` (Inhalt, nicht Engine) | im ersten Durchlauf auf beiden Engines identisch festgestellt; **in diesem Durchlauf nicht erneut ausgeführt** [offen] |
| PRE-2 | `limits.json`/Docstrings von `riff_capacity` tragen „1.14.0" | kosmetisch, `verify-keys` grün |
| PRE-3 | `desktop.appmanifest` trägt den Kommentar „Generated from … Defold 1.13.2's app_manifest.clj" | Kommentar veraltet; Linux-Einträge funktionieren (Engine-Link zeigt Vulkan + OpenGL) |

## Umgebung / Messgrenzen

| ID | Grenze | Folge |
|---|---|---|
| ENV-1 | CPU ist auf 2,0 GHz gedeckelt (Benutzereinstellung, nicht verändert) | alle Zahlen gelten für diese Deckelung; Hauptthread-gebunden |
| ENV-2 | Zweite Sitzung nutzt dieselbe Maschine (validate, Engines) | Ruhe-Schleuse + Verwerfen belasteter Läufe; verbliebene Läufe haben Fremdlast ≤ 8 % |
| ENV-3 | Der Xvfb-Ersatz des Projekts (`build/scratch/bin/xvfb-run`, nested Xwayland) wählt Display-Nummern über die Socket-Datei; **zwei Sitzungen kollidieren** (ein Probe brach mit „X connection … broken" ab) | in dieser Arbeit durch zufällige hohe Display-Nummer in einer Kopie umgangen; der Helfer im Repo-Scratch ist unverändert und sollte dieselbe Korrektur bekommen |
| ENV-4 | `amdgpu_top`, `wmctrl`, `xvfb-run` fehlen | ersetzt durch amdgpu-fdinfo/sysfs bzw. nested Xwayland; keine systemweite Installation |
| ENV-5 | Debug-Engine statt Release in allen Messungen | Release-Vergleich **NOT MEASURED** |

## Nicht ausgeführt [offen]

| ID | Testfall | Grund / Hinweis |
|---|---|---|
| OPEN-1 | `./tools/validate` auf dem Kandidaten (und PRE-1-Neuprüfung) | Zeitbudget; Aufruf: `RIFF_QA_PYTHON=python3 nice ./tools/validate` im Worktree |
| OPEN-2 | ~~Engine-Bisektion Frostfire auf 1.14.1~~ **erledigt**: 292 gemessen = 292 vorhergesagt (Rennstart); nur der 310-Pit-Fall ist nicht neu gemessen | siehe `08` |
| OPEN-3 | Langzeit-/Leak-Test über Streckenwechsel (`rss-watch.py` + `championship-smoke`), BENCH-11 | vorbereitet, nicht ausgeführt |
| OPEN-4 | BENCH-06 (statisches Grid), 07 (Boxenstopp), 09 (Menü/HUD), 10 (Riff Rewind) als Leistungsszenarien | nur funktional geprüft (`05`) |
| OPEN-5 | `./tools/qa smoke` (Bridge-E2E mit echtem Input) | Bridge baut und besteht `automation-smoke`; der E2E-Lauf wurde nicht ausgeführt |
| OPEN-6 | Komprimiertes Probe-GLB (Meshopt/Draco) | kein Werkzeug; Schlussfolgerung aus Herstellerangabe + Inventur (`03`, D2) |
| OPEN-7 | Ressourcen-Profil der Rennwelt-Ladephase | nur die ersten 400 Zeilen (Boot) gesichert |
| OPEN-8 | Controller-/UI-Screens bei 1280×720 und 1280×800 per Pixelvergleich (`menu-shots`, `hud-shots`, …) | nicht ausgeführt; HUD in den Bildvergleichs-Szenen (1280×720) ohne Auffälligkeit |
| OPEN-9 | macOS/Windows/iOS/HTML5-Builds | Plattformen nicht QA-freigegeben, nicht gebaut |
| OPEN-10 | Audioausgabe der Spielmusik/SFX (ACE-Step-Crossfades) | `audio-smoke` wurde ausgelassen (würde das Standard-Audiogerät nutzen); Per-Voice-Probe (D5) separat belegt |
