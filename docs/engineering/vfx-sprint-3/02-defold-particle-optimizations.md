# Sprint 3 (Partikel-FX und lebende Strecken) — AP-04: Defold-1.14.1-Partikelmaterialien prüfen

Stand: 2026-11-19. Paket AP-04 (Phase B, Größe S). Dateiname nach Paketvorgabe: `02-defold-particle-optimizations.md`. Alle Zahlen stammen aus Läufen dieses Pakets (Rohdaten: [`materials/`](materials/)) oder tragen ihre Herkunft. Nicht Gemessenes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 0. Kurzfassung

* **Ein Befund wurde korrigiert:** Die beiden ausgelieferten Partikelmaterialien `game/render/fx.material` und `game/render/fx_smoke.material` hatten das **kompakte Vertex-Format nicht**, das Defold 1.14.1 in seinen eigenen Partikel-Built-ins neu eingeführt hat (`color` als normalisiertes `TYPE_UNSIGNED_BYTE`). Ich habe den identischen `attributes`-Block ergänzt (je 13 Zeilen). Gemessen: **−30 % Partikel-Vertex-Puffer** (CPU 245 760 → 172 032 B; je Frame hochgeladene Bytes z. B. Frostfire Run 229 440 → 160 104 B), **Pixel gleich** (≤ 1,1 von 255 in 16 Kacheln, Vulkan und OpenGL). Ein **FPS-Gewinn ist nicht gemessen und nicht behauptet** (Abschnitt 6).
* **Vier weitere Befunde, nicht geändert:** der Emitter-Blendmodus entscheidet die Blend-Funktion (die `set_blend_func`-Aufrufe des Render-Scripts wirken auf Partikel nicht), `fx_smoke` ist praktisch **additiv**, der `tint`-Schalter **blendet nicht aus** (Fix vorbereitet und geprüft, nicht angewendet), und der Katalog der Herstellerangaben ist nicht übertragbar.
* **AP-02 V-01 ist geklärt:** `snow.particlefx` (Blend ALPHA, Material `fx.material`) wird **als Alpha-Blend** gezeichnet, die Prädikat-Markierung `fx_add` ist nur eine Zeichengruppe. Das ist **kein Defekt**.
* **Warnungen:** 0 Shader- oder Materialwarnungen in drei Bob-Builds (Spiel vor und nach der Änderung, Testprojekt) und in allen ausgewerteten Engine-Logs.

## 1. Methode

* **Testprojekt:** `tools/vfx_material_probe/project/` (eigene `game.project`, die des Spiels wird weder geschrieben noch überschrieben). `tools/vfx_material_probe.py` kopiert die **tatsächlich ausgelieferten** Dateien dazu (`game/render/fx*.material`, `fx.vp`, `fx.fp`, `atmosphere.glsl`, `desktop.appmanifest`, `fx.atlas` und die acht Sprites), erzeugt 16 Ein-Partikel-Emitter (feste Farbe 0,6/0,3/0,9, Alpha 0,5, Größe 1,2, Lebensdauer 600 s, keine Bewegung, Einheitskurven wie in den Spiel-Emittern), baut mit der gepinnten `bob.jar` (1.14.1) und startet die **Debug-Engine des Spiels** auf **Vulkan** (Radeon 890M) und **OpenGL** in einem privaten Xwayland (1280×720).
* **Render-Script:** wiederholt den Partikelteil von `game/render/world_pass.lua` (Tiefentest an, keine Tiefenschreibung, Culling aus, Prädikate `fx_add` mit `ONE,ONE`, `fx_alpha` mit `ONE,ONE_MINUS_SRC_ALPHA`, `fx_gain` wie im Spiel). `probe.swap=1` vertauscht die beiden Blend-Funktionen.
* **Messung:** Bildschirmfoto, Mittel über 9×9 Pixel je Kachel; dazu die Engine-Profilzähler `rmtp_ParticleVertexSize`, `…SizeGPU`, `…VertexCount`. Hintergründe 0, 0,5 und 0,9; je Hintergrund einmal normal und einmal mit vertauschtem Script-Blend (6 Läufe), dazu drei Größenläufe (plain, compact, ausgeliefert). OpenGL: sieben der Läufe.
* **Grenzen (ehrlich):** Das Testprojekt hat einen 8-Bit-Bildspeicher ohne HDR, Bloom, Nebel und Tonemapping; es prüft **Material- und Blendverhalten**, nicht das Aussehen in der echten Pipeline. Die echte Pipeline wurde durch Fahrbilder und den Smoke-Test geprüft (Abschnitt 4).

## 2. Materialmatrix

| Datei | Erwarteter Modus | Test | Befund |
|---|---|---|---|
| `game/render/fx.material` (+ `fx.vp`, `fx.fp`; Tag `fx_add`; Glut, Funken, Regen, Schnee) | ADD-Emitter additiv, Schnee (ALPHA) alpha-geblendet | Kacheln t01/t02 bei drei Hintergründen | ADD: Ergebnis = Hintergrund + Quelle (127 + 64 = 191 ✓). ALPHA: Quelle + Hintergrund·(1 − a) mit a = 0,9·c.a (143 ✓): **korrekt** |
| `game/render/fx_smoke.material` (Tag `fx_alpha`; Rauch, Staub, Startrauch) | Alpha-Blend (Emitter ALPHA) | t03/t04 | **additiv**: 192,160,224 = Hintergrund + Quelle, auf Weiß 255. Ursache: `fx_gain.y = 0` setzt Alpha 0 (Befund P-03) |
| Built-in `particlefx.material` (1.14.1, Referenz) | Alpha-Blend mit vormultiplizierter Farbe | t05/t06 | ALPHA 138,106,171 (a = 0,425), ADD 192,160,224; `color` kompakt |
| `fx.material` + `color` kompakt (Fassung dieses Pakets) | wie `fx.material` | t07/t08, t13/t14 gegen t01/t02 | **gleich** (≤ 1,1/255), Vertex-Puffer −30 % (Abschnitt 3) |
| `tint`-Schalter (`fx.fp`, nie gesetzt) | Ausblenden bei `tint.a < 1` | t09 gegen t10 | `fx.fp` blendet **nicht** aus (P-04) |
| Tiefenverhalten (alle Partikelmaterialien) | hinter Geometrie verdeckt, davor sichtbar | t11/t12 mit Okkluder | **verdeckt / sichtbar** (128 gegen 141) |
| Paged Atlas (`fx.atlas`) | Einzelseite, Material ohne `page_index` | Dateigröße, Quelltext | **nicht anwendbar**, siehe P-08 |
| Wetter-Felder `wx_*` (Modelle, nicht ParticleFX) | — | — | **nicht Teil dieses Tests** (`NOT TESTED`, AP-02 G-01…G-06) |

### Kachelwerte des Testprojekts (RGB 0–255, Vulkan; Vorlage: Partikelfarbe 0,6/0,3/0,9 mit Alpha 0,5)

| Kachel | Material | Emitter-Blend | bg 0 | bg 0,5 (127) | bg 0,9 (229) | bg 0,5 mit vertauschtem Script-Blend | OpenGL bg 0,5 |
|---|---|---|---|---|---|---|---|
| t01 | fx.material ohne Attribut (plain) | ADD | 64,32,97 | 191,159,223 | 255,255,255 | 191,159,223 | 191,159,223 |
| t02 | fx.material ohne Attribut (plain) | ALPHA | 64,32,96 | 143,111,176 | 207,174,239 | 143,111,175 | 143,111,175 |
| t03 | fx_smoke.material | ALPHA | 65,32,97 | 192,160,224 | 255,255,255 | 192,160,224 | 191,160,224 |
| t04 | fx_smoke.material | ADD | 64,32,97 | 191,159,224 | 255,255,255 | 192,160,224 | 191,159,224 |
| t05 | Built-in particlefx.material (1.14.1) | ALPHA | 65,33,97 | 138,106,171 | 197,165,229 | 138,106,171 | 138,106,171 |
| t06 | Built-in particlefx.material (1.14.1) | ADD | 65,32,97 | 192,160,224 | 255,255,255 | 192,160,224 | 192,160,224 |
| t07 | fx.material + kompaktes color (compact) | ADD | 65,33,97 | 192,160,224 | 255,255,255 | 192,159,224 | 192,160,224 |
| t08 | fx.material + kompaktes color (compact) | ALPHA | 65,32,97 | 143,111,176 | 207,174,239 | 143,111,176 | 143,111,176 |
| t09 | fx.material (plain), `tint` = (1,1,1,0.5) | ALPHA | 64,32,97 | 167,135,200 | 250,218,255 | 167,135,200 | 167,135,199 |
| t10 | Built-in, `tint` = (1,1,1,0.5) | ALPHA | 32,16,48 | 132,116,149 | 213,197,229 | 132,116,149 | 132,116,149 |
| t11 | fx.material (plain), Partikel HINTER dem Okkluder | ADD | 128,128,128 | 128,128,128 | 128,128,128 | 128,128,128 | 128,128,128 |
| t12 | fx.material (plain), Partikel VOR dem Okkluder | ADD | 140,134,147 | 141,134,147 | 141,134,147 | 141,134,147 | 141,134,147 |
| t13 | fx.material wie ausgeliefert (jetzt kompakt) | ADD | 65,32,97 | 192,160,224 | 255,255,255 | 192,160,224 | 192,160,224 |
| t14 | fx.material wie ausgeliefert (jetzt kompakt) | ALPHA | 65,33,97 | 143,111,176 | 207,174,239 | 143,111,176 | 143,111,176 |
| t15 | vorbereiteter Fix: `tint` premultipliziert | ALPHA | 64,32,96 | 143,111,176 | 207,174,239 | 143,111,176 | 143,111,176 |
| t16 | vorbereiteter Fix: `tint` premultipliziert, `tint` = (1,1,1,0.5) | ALPHA | 32,16,48 | 135,119,151 | 218,202,234 | 135,119,151 | 135,119,151 |

Höchster Unterschied zwischen normalem und vertauschtem Script-Blend über alle 16 Kacheln und drei Hintergründe: **0,5 von 255**.

## 3. Befunde

| ID | Befund | Beleg |
|---|---|---|
| **P-01** | **Kompaktes Vertex-Format:** In Defold 1.14.1 deklarieren die Built-ins `particlefx.material` und `particlefx_paged_atlas.material` das Attribut `color` als `TYPE_UNSIGNED_BYTE`, normalisiert; in 1.14.0 hatten sie **keinen** `attributes`-Block. Die Shader sind unverändert. Von den Built-in-Materialien haben sich zwischen den Versionen sonst nur neue `gltf*`-Materialien sowie `lighting.glsl`, `model_lit.fp` und `skinning.glsl` geändert (nichts davon betrifft Partikel). Ein eigenes Material **erbt** das nicht: `fx.material` und `fx_smoke.material` hatten keinen `attributes`-Block, das Format war nicht aktiv. **Korrigiert** (Abschnitt 4) | `unzip -p` der beiden `bob.jar` (1.14.0 und 1.14.1, SHA-256 `f47e0d21…` für die gepinnte); Zähler im Spiel und im Testprojekt |
| **P-02** | **Der Emitter-Blendmodus bestimmt die Blend-Funktion.** Vertauscht man im Render-Script die Blend-Funktionen der beiden Prädikate, ändert sich kein Pixel (≤ 0,5/255). Die `render.set_blend_func`-Aufrufe in `world_pass.lua` vor `fx_add` und `fx_alpha` haben auf Partikel **keine Wirkung**; sie sind irreführend. `snow.particlefx` (ALPHA + `fx.material`) wird deshalb korrekt als Alpha-Blend gezeichnet: **AP-02 V-01 ist kein Defekt**. Die Tags `fx_add`/`fx_alpha` sind nur **Zeichengruppen** (Reihenfolge und `fx_gain`-Konstanten) | Kacheln, Spalte „vertauschter Script-Blend“ (Vulkan und OpenGL) |
| **P-03** | **`fx_smoke` ist praktisch additiv:** `fx_smoke_constants.fx_gain` ist `(1,0,0,0)`, `fx.fp` schreibt `alpha = c.a·fx_gain.y = 0`, und die Alpha-Blend-Funktion der ALPHA-Emitter `Rauch`, `Staub` und `Startrauch` wird damit zu `Quelle + Hintergrund`. Rauch **hellt auf, verdeckt nie**. Das ist ein Zielkonflikt der HDR-Pipeline: das Alpha der Szene trägt die Bloom-Maske, ein echter Alpha-Blend würde sie verfälschen (Kommentar in `fx.fp`). **Nicht geändert** (würde das Aussehen aller Rauch- und Staubeffekte ändern: Entscheidung für den Inhaber) | Kacheln t03/t04 |
| **P-04** | **`tint` blendet nicht aus.** `fx.fp` multipliziert `tint` ungewichtet, das Built-in vormultipliziert (`tint.rgb·tint.a`). Bei `tint = (1,1,1,0,5)` bleibt die Farbe bei `fx.material` stehen und wird **heller** (167,135,200 gegen 143,111,176 ohne Tint), beim Built-in fällt sie auf die Hälfte (32,16,48 auf Schwarz). Heute ohne Wirkung (`tint` wird nirgends gesetzt, AP-02 V-02). **Fix vorbereitet und geprüft** (Abschnitt 4), **nicht angewendet** | Kacheln t09, t10, t15, t16 |
| **P-05** | **Tiefenverhalten:** Mit Tiefentest an und ohne Tiefenschreibung ist ein Partikel hinter einer Fläche vollständig verdeckt (t11: 128 = nur Fläche) und davor sichtbar (t12: 141). Entspricht dem Zustand in `world_pass.lua` | t11/t12 |
| **P-06** | **Vertexfarben:** Die Emitterfarbe wird wie beim Built-in vormultipliziert (`rgb·a`); das Verhältnis R:G:B = 64:32:97 entspricht 0,6:0,3:0,9. Die Quantisierung auf 8 Bit (kompakt) ändert höchstens 1/255 | t01 gegen t05–t08, t13–t15 |
| **P-07** | **Farbraum:** Das Testprojekt zeigt keine Umrechnung in den Shadern (Hintergrund 0,5 ergibt 127). Die HDR-Verstärkung und Tonemapping der Spiel-Pipeline sind **nicht Teil** dieses Tests (`NOT TESTED`) | Hintergrundwerte |
| **P-08** | **Paged Atlas:** `fx.atlas` ist **eine** Seite (256 × 256; kompilierte Textur 262 190 B = 256·256·4 + 46 Kopfbytes, unkomprimiert). Die Seitenvariante des Built-in (`particlefx_paged_atlas`, `max_page_count: 4`) ist nur für Atlanten über einer Seite nötig; `fx.vp` hat kein `page_index` | `build/default/game/content/fx/fx.texturec` |
| **P-09** | **Warnungen:** 0 `WARN`/`SEVERE` in den Bob-Builds (Spiel vor der Änderung, Spiel nach der Änderung, Testprojekt). Engine-Logs (91 aus AP-03, dazu die Läufe dieses Pakets): einzige Zeilen `ERROR:DLIB … SOCKET: Unknown result code 19` (privates Netz) und `WARNING:INPUT … gamepad` (Tastaturmodul des Laptops). **Kein** Shader-, Material- oder Vertexformat-Hinweis | Logs |

## 4. Korrekturen

### Angewendet: kompaktes `color` in `fx.material` und `fx_smoke.material` (P-01)

```diff
+attributes {
+  name: "color"
+  semantic_type: SEMANTIC_TYPE_COLOR
+  data_type: TYPE_UNSIGNED_BYTE
+  vector_type: VECTOR_TYPE_VEC4
+  normalize: true
+  double_values {
+    v: 1.0
+    v: 1.0
+    v: 1.0
+    v: 1.0
+  }
+}
```

(identisch in beiden Dateien, Block wörtlich aus `builtins/materials/particlefx.material` der gepinnten `bob.jar`, am Dateiende.)

**Vorher/Nachher, Testprojekt** (Vulkan; OpenGL gleich): Partikel-Vertex-Puffer **245 760 → 172 032 B**, je 12 Vertices **960 → 672 B** (80 → 56 B je Vertex); Kachelpixel plain gegen ausgeliefert bei Hintergrund 0 / 0,5 / 0,9: Unterschied ≤ 1,0 / 1,0 / 0,3 von 255; OpenGL ≤ 0,7 / 1,1 / 0,2.

**Vorher/Nachher, echtes Spiel** (Engine-Profilbilder, `racing.profile_dump=1`, gleicher Seed): `rmtp_ParticleVertexSize` 245 760 → **172 032** B; `rmtp_ParticleVertexSizeGPU` Frostfire Run (CPU-Schnee, 5 220 Vertices) 229 440 → **160 104** B (−30,2 %), Thunderforge (CPU-Regen) 83 280 → **58 464** B (−29,8 %).

**Bild im Spiel:** Fahr- und Startbilder (Seed 731, Razorline Riot, Frostfire Run, Thunderforge) vor und nach der Änderung zeigen dieselbe Optik (Rauchdunst am Start, Schnee, Regen, Funken, Feuerglut). Ein Pixelvergleich der Gesamtbilder ist **nicht aussagekräftig** (mittlere Abweichung 5 bis 21 von 255, weil Rennzeitpunkt und Partikel je Lauf verschieden sind); der verbindliche Bildvergleich ist der des Testprojekts.

**Spiel-Prüfungen:** `./tools/defold build` exit 0, 0 Warnungen; `./tools/defold smoke`: **PASS** (`RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`; das Skript prüft fünf Fahrer, nicht zwölf); `./tools/validate`: **PASS** (344 s: Lua-Suite 124 Module, `VALIDATION PASS`, 409 Python-Tests `OK`, exit 0).

### Vorbereitet, nicht angewendet: `tint` vormultiplizieren (P-04)

```diff
-    vec4 c = texture(texture_sampler, var_texcoord0.xy) * var_color * tint;
+    vec4 c = texture(texture_sampler, var_texcoord0.xy) * var_color * vec4(tint.rgb * tint.a, tint.a);
```

in `game/render/fx.fp`. **Beispiel** (Testprojekt `probe_fx_pm.fp`, Hintergrund 0,5): ohne `tint` identisch zu `fx.material` (143,111,176 gegen 143,111,176, t15 gegen t02); mit `tint = (1,1,1,0,5)` blendet es wie das Built-in aus (135,119,151 gegen 132,116,149 beim Built-in; `fx.material` heute 167,135,200). Der Fix ist bei `tint = (1,1,1,1)` (Standard) wirkungslos. **Warum nicht angewendet:** heute ruft nichts `particlefx.set_constant` auf; ändern lohnt erst, wenn ein Paket (z. B. Reduktion heller Effekte, AP-20) `tint` benutzt; dann gleichzeitig mit einem Test.

### Nicht geändert, Entscheidung für den Inhaber: `fx_smoke` (P-03)

Ein echter Alpha-Blend für Rauch und Staub hellt nicht mehr auf, würde aber die Bloom-Maske im Alpha der HDR-Szene verfälschen und das Bild aller Rauch- und Staubeffekte ändern. Das ist eine **gestalterische und eine Pipeline-Entscheidung**, kein lokaler Materialfehler; `BLOCKED` bis zur Freigabe.

### Globale Eingriffe

Keine. Kein Shader-Programm, kein Render-Script und kein `game.project` wurde geändert. Die wirkungslosen `set_blend_func`-Aufrufe (P-02) bleiben stehen; sie zu entfernen wäre ein Eingriff in `world_pass.lua` (gemeinsame Pipeline-Fläche) und wird hier nur gemeldet.

## 5. Nicht übertragbare Herstellerangaben

* **Quelle nicht verfügbar:** Das „Ausgangsdokument“ (die Sprint-3-Vorlage) mit den Herstellerzahlen wurde nicht übergeben (siehe `09-performance-baseline.md` §11); die Angaben darin können nicht einzeln geprüft werden.
* **Offizielle Release-Notes nicht abrufbar:** Die GitHub-Veröffentlichung [defold/defold 1.14.1](https://github.com/defold/defold/releases/tag/1.14.1) enthält nur Metadaten (`Defold version 1.14.1`, `sha1: ee283d4…`, Datum 2026-11-10), keinen Notizentext; ein Blogbeitrag oder Forenbeitrag zu 1.14.1 wurde nicht gefunden. Es gibt hier also **keine** zitierbaren Herstellerzahlen für Partikel, Sprites, Vertexformate oder Shaderübersetzung.
* **Was belegt ist:** das kompakte Format selbst (P-01) und seine Wirkung auf **Puffergröße** (−30 %), jeweils an der gepinnten Engine gemessen.
* **Nicht übertragbar (grundsätzlich):** Herstellerangaben zu Bildraten- oder Speichergewinnen stammen von anderen Szenen, GPUs und Treibern. Für Riff Racers gilt: Der Partikelanteil der Last ist klein (Profilbilder: 0 bis ≈ 900 Partikel im Rennanfang, AP-03 §5), das Spiel ist hauptthread-gebunden (AP-03 §3). Ein **FPS-Gewinn durch die Materialänderung ist nicht gemessen** (`NOT MEASURED`) und wird nicht behauptet; ein belastbarer Vergleich bräuchte mindestens fünf gepaarte Läufe je Seite (AP-03: Median-Frametime streut um 11,6 %).

## 6. Tests dieses Pakets

| Test | Ergebnis |
|---|---|
| Testprojekt bauen (Bob 1.14.1) | **PASS**, 0 Warnungen |
| 8 Läufe Vulkan (16 Kacheln), 7 Läufe OpenGL | **PASS** (Kachelwerte oben, Engine-Logs ohne Fehler außer dem Gamepad-Hinweis) |
| A/B plain gegen compact gegen ausgeliefert | **PASS** (≤ 1,1/255; Puffer −30 %) |
| Blend-Vertauschung | **PASS** (≤ 0,5/255): Emitter-Blend entscheidet |
| Okkluder (Tiefenverhalten) | **PASS** |
| Spiel: `./tools/defold build` | **PASS** (exit 0, 0 Warnungen) |
| Spiel: Engine-Zähler Vorher/Nachher | **PASS** (−30 %) |
| Spiel: Fahrbilder Vorher/Nachher | Sichtprüfung gleiche Optik; kein Pixelvergleich möglich |
| `./tools/defold smoke` | **PASS** (Autoplay-Rennen, drei gültige Runden, fünf Fahrer) |
| `./tools/validate` | **PASS** (344 s, Lua 124 Module, Python 409 Tests) |
| FPS-Auswirkung, HDR-/Bloom-Aussehen der Partikel, Wetter-Felder `wx_*` | `NOT MEASURED` / `NOT TESTED` |

## 7. Reproduktion und Rollback

```sh
python3 tools/vfx_material_probe.py build --work build/vfx-material-probe
python3 tools/vfx_material_probe.py run   --work build/vfx-material-probe                    # Vulkan, 8 Läufe
python3 tools/vfx_material_probe.py run   --work build/vfx-material-probe --backend opengl   # OpenGL
```

Das Testprojekt erzeugt die Varianten „plain“, „compact“ und „pm“ selbst aus den ausgelieferten Dateien (es entfernt bzw. ergänzt den `attributes`-Block), daher bleibt der A/B auch nach der Änderung am Spiel reproduzierbar.

**Rollback:** `git revert` des Commits mit den beiden Materialdateien stellt den Zustand vor der Änderung her (je 13 Zeilen); danach `./tools/defold build`. Das Testwerkzeug und die Dokumente sind davon unabhängig (eigener Commit).
