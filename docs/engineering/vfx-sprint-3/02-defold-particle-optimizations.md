# Sprint 3 (Partikel-FX und lebende Strecken) — AP-04 / AP-05: Partikelmaterialien und Lebenszyklus (Defold 1.14.1)

Stand: 2026-11-19. Paket AP-04 (Phase B, Größe S), Teil A. **Teil B (AP-05, Partikel-Lifecycle und Cleanup) steht am Ende dieser Datei.** Dateiname nach Paketvorgabe: `02-defold-particle-optimizations.md`. Alle Zahlen stammen aus Läufen dieses Pakets (Rohdaten: [`materials/`](materials/)) oder tragen ihre Herkunft. Nicht Gemessenes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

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


---

# Teil B — AP-05: Partikel-Lifecycle und Cleanup

Stand: 2026-11-19. Paket AP-05 (Phase B, Größe S). Rohdaten: [`lifecycle/`](lifecycle/). Nicht Gemessenes heißt `NOT MEASURED`, `NOT TESTED` oder `NOT IMPLEMENTED`.

## B0. Kurzfassung

* **Der Neustart-Pfad war schon sauber.** Drei Neustarts auf jeder der fünf Strecken (echte Spiel-Tastenfolge, Engine-Zähler): Spielobjekte und Komponenten bleiben konstant, die Zahl laufender Effekte am Startgitter ist nach jedem Neustart gleich (Mediane). Auf dem alten Stand ist es dasselbe. Es gab **kein** Neustart-Leck zu beheben.
* **Zwei echte Fehler im Lebenszyklus der Welt-Effekte (`game/core/environment/fx.lua`), beide korrigiert:** (L-01) `play()` auf eine Quelle, deren Partikel noch ausklingen, startet in der Engine eine **zweite Instanz daneben** (der Code ging vom Gegenteil aus und zählte sie nicht); (L-02) bei einem **Sprung des Fokus** (Riff-Rewind-Schnitt) blieben die Effekte des verlassenen Ortes bis zu sieben Sekunden im Budget, der neue Ort bekam in dieser Zeit weniger oder keine.
* **Neue Engine-Regeln gemessen** (Abschnitt B1), darunter eine, die kommende Pakete treffen kann: **`factory.create` + `particlefx.play` (+ `stop`) im selben Frame hinterlässt einen Geister-Emitter, der nie endet.** Das Spiel macht das heute nirgends; ein Quelltext-Test hält es so.
* **Nicht geändert, als Entscheidung dokumentiert:** der Startrauch wird bei jedem Stopp hart geleert (Abschnitt B3, L-05).
* Tests: neuer Lua-Test (scheitert auf dem alten Code), drei Python-Tests, Engine-Läufe vor und nach der Änderung, `./tools/defold smoke` und `./tools/validate` (Abschnitt B5).

## B1. Gemessene Engine-Semantik (Defold 1.14.1, Vulkan, Radeon 890M)

`tools/vfx_lifecycle_probe.py` baut ein eigenes Testprojekt (eigene `game.project`, Material und Atlas des Spiels), ruft die API-Funktionen einzeln auf und liest nach jedem Schritt aus dem Engine-Profiler `rmtp_ParticleVertexCount` (6 Vertices je Partikel) und `rmtp_ParticleFx` (laufende Effekt-Instanzen). Emitter: Rate 10/s, Partikelleben 2 s, also im Beharrungszustand 20 Partikel. Rohdaten: `lifecycle/probe-vulkan*.json`.

| Aufruf (Schritt) | Gemessen | Regel |
|---|---|---|
| `factory.create` + `stop(url)` im selben Frame (D1, F2) | 0 Partikel, 0 Instanzen | **sicher**; so legen `fx.new`, `life.new` und die Niederschlagskopien an |
| `factory.create` + `stop(url,{clear=true})` im selben Frame (F1) | 0 / 0 | **sicher**; so legt `start_fx.new` an |
| `play(url)` auf spielenden Emitter (D3) | 24 Partikel, **2 Instanzen** | `play` startet **immer eine neue Instanz** |
| `stop(url)` ohne `clear` (D4, D5) | 23 Partikel direkt danach, 0 nach der Partikellebensdauer | Emission endet, die Partikel klingen aus; die Instanz zählt bis dahin |
| `play(url)` 0,5 s nach `stop`, während die Partikel ausklingen (D11 bis D13) | Instanzen **1, dann 2, dann 3** auf demselben Objekt | die sterbende Instanz wird **nicht** wiederverwendet, eine neue läuft daneben |
| `stop(url,{clear=true})` (D7, E10) | sofort 0 | harter Schnitt |
| `go.delete` des Objekts, Emitter spielt (E2 bis E5) | 20 → 16 (+1,2 s) → 0 (+3,2 s) | die Emission endet, die Partikel klingen aus, **kein Waisen-Emitter** |
| `go.delete` nach `stop` / nach `stop{clear}` (E7, E8, E10) | 17 → 0 / 0 | wie erwartet |
| `factory.create` + `play` + `stop` im selben Frame (F3, F4) | **20 bzw. 40 Partikel, 4 s später unverändert** (F5) | **Geister-Emitter**, der nie endet |
| `play` + `stop` im selben Frame auf einem **bestehenden** Objekt (F6, F7) | unverändert | sicher: die Falle hängt am Frame von `factory.create` |
| `play`, dann `stop` in einem späteren Frame (F8) | unverändert | sicher |
| Rückruf von `play(url, callback)` | Konstanten `sleeping=0, prespawn=1, spawning=2, postspawn=3`; je `play` eine Folge 1, 2; je `stop` die 3; die **0 genau, wenn das letzte Partikel gestorben ist** (Leben 2 s: `stop` bei 15,7 s → 0 bei 17,6 s; 16,6 → 18,5; 17,4 → 19,3) | der Rückruf ist ein exaktes „Instanz zu Ende“-Signal; das Spiel nutzt ihn nicht (B3, L-07) |

**Hinweis zur ersten Messreihe:** Sie enthielt einen Schritt `create + play + stop{clear}` im selben Frame (alt: D10). Der hinterließ einen Geister-Emitter (dann als eigene Regel entdeckt, F-Reihe) und verfälschte alle späteren Zeilen (Instanzen 2, 3, 4 statt 1, 2, 3; am Ende noch 19 Partikel statt 0). Der Schritt wurde aus der Folge **entfernt** und die Reihe neu gemessen; die hier genannten Zahlen und `lifecycle/probe-vulkan*.json` sind die der sauberen Fassung. Das `go.delete`-Verhalten wurde zusätzlich in einer eigenen leeren Szene gemessen (E-Reihe).

## B2. Lifecycle-Tabelle

„Erwartet“ ist die Reaktion, die der Code laut Kommentaren und Budget-Rechnung verspricht; „Belegt“ nennt, womit sie geprüft ist.

| # | Übergang | Code | Erwartete Reaktion (Emitter/Partikel) | Belegt |
|---|---|---|---|---|
| 1 | **Rennstart, Neustart** (`R`, Pause → RETRY) | `bootstrap.script restart` → `life.reset` → `fx.reset` (alle Quellen und Niederschlagskopien `stop{clear=true}`), `start_fx.reset` (`stop{clear=true}`) | alles weg, keine neue Instanz, Quellen fangen bei der nächsten Auswertung (≤ 0,35 s) wieder an | Engine: 3 Neustarts × 5 Strecken, Zähler konstant (B4); Lua-Test Runde 1 |
| 2 | **Pause** | `life.step` läuft auch bei Pause; `start_fx.step`: `stop{clear=true}` | Weltfeuer laufen weiter, Startrauch wird hart geleert | Code; Engine-Lauf: während der Pause laufen auf Cathedral und Thunderforge 5 bis 8 Effekte, an den Pausenstellen von Iron Chorus und Razorline Riot 0 bis 1 (kein Feuer in Reichweite) |
| 3 | **Fahrt**: Quelle verlässt die Reichweite (110 m) | `fx.set(false)` = `stop{clear=false}`, `tail = time + 7` | Partikel klingen natürlich aus, Emitter bleiben bis zum Ende im Budget | Lua-Test Runde 3 und 4; Engine-Semantik B1 |
| 4 | **Fahrt**: Quelle kommt innerhalb von 7 s zurück | **vorher** `play` über der sterbenden Instanz (zweite Instanz, nicht im Budget); **jetzt** wartet die Quelle, bis `tail` vorbei ist | genau eine Instanz je Quelle | Engine B1 (D12/D13); Simulation: 22 / 17 Aufrufe → 0 (B5) |
| 5 | **Fokus-Sprung** (Riff-Rewind-Schnitt, Start/Ende der Wiedergabe, langer Respawn > 60 m) | **vorher** nichts; **jetzt** `flush` wie beim Neustart | der verlassene Ort wird sofort frei, der neue spielt innerhalb einer Auswertung | Lua-Test Runde 2; Simulation (B5); Engine: `NOT TESTED` |
| 6 | **Streckenwechsel**, Rückkehr ins Menü | die Welt-Collection wird vom Loader entladen, die Engine gibt ihre Komponenten frei | nichts bleibt stehen, die nächste Welt zählt nur sich selbst | Engine: 5 Streckenwechsel, Komponenten je Strecke wie im Capacity-Modell (B4) |
| 7 | **Rennende** → Ergebnisse | die Welt bleibt geladen, die Effekte laufen weiter, beim Verlassen wie 6 | kein Eingriff | Code; Engine-Lauf nicht bis zum Rennende gefahren (`NOT TESTED`) |
| 8 | **Fahrerwechsel** (Fahrerwahl, Vorschau) | `game/ui/presentation` und `game/app` benutzen **kein** ParticleFX (`git grep particlefx`: 0 Treffer) | nicht betroffen | Quelltext |
| 9 | **Staub fallender Blöcke** | zwei Einmal-Emitter je Block, `play` in den Stufen `telegraph`/`extended`, `life.reset`: `stop{clear=true}` | Emitter endet selbst (`PLAY_MODE_ONCE`), Partikel klingen aus | Code; Engine-Verhalten von ONCE: `NOT MEASURED` |
| 10 | **Niederschlags-Rückfall** (Thunderforge Regen, Frostfire Schnee, nur ohne Wettersystem) | `fx.weather`: Kopien `stop{clear=false}` / `play` je nach Qualitätsanteil | bei Stufenwechsel dasselbe Muster wie 4 (Schnee: 7,6 s Partikelleben) | Code; **nicht geändert** (L-06) |
| 11 | **Funkenpool** (`effects.lua`) | 18 Modellobjekte, kein ParticleFX; `bind` parkt sie bei Neustart und Wiedergabe | keine Partikel, nichts zu räumen | Code |

## B3. Befunde

| ID | Klasse | Befund | Beleg | Maßnahme |
|---|---|---|---|---|
| **L-01** | F | `fx.step` startete eine Quelle, deren Instanz noch ausklingt (`source.tail > time`), mit `play` neu und nahm an, das koste nichts (Kommentar „starting it again costs nothing more“). Die Engine legt aber eine **zweite Instanz** neben der sterbenden an (B1: Instanzen 1, 2, 3 auf demselben Objekt). Das verdoppelt die Emitter der Quelle und steht nicht im Budget | B1; Simulation von drei Runden: **22 (Iron Chorus) und 17 (Cathedral)** `play`-Aufrufe über einer sterbenden Instanz, 0 auf den anderen drei Strecken | **behoben**: die Quelle wartet, bis ihr `tail` vorbei ist (höchstens 7 s, die alte Instanz klingt natürlich aus). Der Spitzenwert der Emitter ändert sich nicht (52 / 52 / 50 / 30 / 52 vorher wie nachher): eine Budgetüberschreitung wurde **nicht** beobachtet |
| **L-02** | F | Beim **Sprung des Fokus** (Riff Rewind: Wiedergabe-Start, jeder Schnitt zwischen den Clips, Ende) laufen die Effekte des verlassenen Ortes als „sterbend“ (7 s) weiter im Budget; der neue Ort bekommt, was übrig ist. Riff-Rewind-Clips sind kurz | Simulation, Schnitt zwischen den zwei dichtesten Orten: Razorline Riot **0 Effekte am neuen Ort bei +0,4 s und +3 s**, erst bei +8 s 7; Cathedral 5 statt 9; Frostfire 7 statt 10 | **behoben**: ein Fokus-Sprung über 60 m zwischen zwei Auswertungen leert alle Quellen wie ein Neustart (`flush`), der neue Ort beginnt sofort |
| **L-03** | — | **Neustart:** kein Leck | Engine, B4 | keine |
| **L-04** | — | **Streckenwechsel:** kein Leck; Spielobjekte und Komponenten je Strecke wie im Capacity-Modell | Engine, B4 | keine |
| **L-05** | E | Der **Startrauch** wird bei jedem Stopp (Pause, Ende des Aufheulens) mit `stop{clear=true}` **hart** geleert: die Puffe verschwinden schlagartig. Da nie eine Instanz ausklingt, kann nie eine zweite daneben entstehen (kein Fehler). Ein sanftes Ausklingen wäre eine Bildentscheidung (die Puffe blieben bis zu 5,6 s am Gitter stehen, während der Countdown läuft) | Code, B1 | **nicht geändert** (ein erster Umbau wurde zurückgenommen, weil er nur das Bild verändert hätte und keinen Fehler behebt); Entscheidung des Inhabers |
| **L-06** | R | Der Niederschlags-Rückfall (`fx.weather`) toggelt vier Kopien je Qualitätsanteil mit `stop{clear=false}`/`play`: bei einem Qualitätswechsel im Rennen entsteht dasselbe Muster wie L-01 (Schnee lebt 7,6 s). Erreichbar nur ohne Wettersystem (Proben, Menüs) und bei Wechsel der Qualitätsstufe | Code | **nicht geändert** (Entwicklungspfad) |
| **L-07** | E | `TAIL = 7 s` ist eine feste Schätzung. Das Ende einer Instanz meldet der Rückruf (Zustand `0`) **exakt**; die tatsächlichen Partikelleben sind Glut 3,25 s, Rauch 5,65 s, Funken 1,13 s (aus den Dateien, Spreizung eingerechnet). Mit dem Rückruf bekämen Glut und Funken ihr Budget nach der Hälfte der Zeit zurück | B1 | **nicht geändert** (Verhaltensänderung des Budgets, Kandidat für AP-19) |
| **L-08** | R | Neue Engine-Regel: `factory.create` + `play` (+ `stop`) im selben Frame → Geister-Emitter (F3/F4). Heute nutzt das Spiel nur `create + stop` | B1 | **abgesichert** durch `tests/test_fx_lifecycle.py` (prüft jedes `factory.create` in Dateien mit ParticleFX auf ein `particlefx.play` in den nächsten drei Zeilen; sieht 6 Stellen) |

Klasse F = Fehler, E = Entscheidung/Kandidat, R = Risiko.

## B4. Engine-Lauf mit der echten Spielfolge (alt gegen neu)

`tools/vfx_lifecycle_run.py`: **eine** Engine, die echte Folge **Streckenwahl → Race Setup → Laden → Intro (übersprungen) → Rennen → Drift → Pause → Weiter → Pause → RETRY (dreimal) → Pause → TRACK SELECT → nächste Strecke**, für alle fünf Strecken nacheinander. Tasten gehen nur an das private Display; das Rennen fährt die Autoplay-Fahrhilfe (Seed 731, Headliner, trocken). Gezählt wird mit dem Engine-Profiler alle 2 s (`racing.profile_census`, neu, nur Entwicklung, s. u.) und mit `/scene_graph` des Engine-Dienstes. Je Lauf 234 Zählerzeilen, **0 Skript-/Ressourcenfehler, 0 Log-Probleme**. „Alt“ = derselbe Lauf mit dem `fx.lua` aus `HEAD`.

Laufende Effekt-Instanzen (`rmtp_ParticleFx`) am **Startgitter**, Median (Maximum), alt / neu:

| Strecke | Start | Neustart 1 | Neustart 2 | Neustart 3 | Spielobjekte | Komponenten (particlefxc / model / factory) |
|---|---|---|---|---|---|---|
| Iron Chorus | 17 (17) / 17 (17) | 17 (24) / 17 (24) | 17 (21) / 17 (21) | 17 (18) / 17 (18) | 2025 | 87 / 270 / 127 |
| Razorline Riot | 11 (11) / 11 (11) | 12 (19) / 12 (19) | 11 (16) / 11 (16) | 11 (14) / 11 (14) | 2092 | 104 / 290 / 135 |
| Into the Cathedral | 3 (3) / 3 (3) | 3 (3) / 3 (3) | 3 (5) / 3 (5) | 3 (5) / 3 (3) | 2107 | 81 / 283 / 137 |
| Thunderforge | 2 (2) / 2 (2) | 2 (2) / 2 (2) | 2 (2) / 2 (2) | 2 (2) / 2 (2) | 1821 | 32 / 278 / 140 |
| Frostfire Run | 7 (7) / 7 (7) | 7 (7) / 7 (7) | 7 (7) / 7 (7) | 7 (7) / 7 (7) | 2119 | 95 / 292 / 137 |

* **Die Mediane sind in allen 20 Fenstern gleich** (alt = neu), die Maxima fast alle; der Lauf ist durch den Seed weitgehend deterministisch, aber nicht bitgleich (ein Maximum weicht ab, Cathedral Neustart 3: 5 gegen 3).
* **Kein Anstieg nach Neustarts:** Start 17, Neustarts 17 / 17 / 17 (Iron Chorus) und analog auf allen Strecken. **Spielobjekte und Komponenten sind je Strecke konstant** (Spalte 6 und 7, in jedem Neustart und in jedem Fenster derselbe Wert). Gegen das Capacity-Modell: Model- und Factory-Komponenten **exakt** gleich, Spielobjekte 2 bis 6 darüber (wie in AP-03), ParticleFX-Komponenten auf Thunderforge und Frostfire Run **4 darüber** (32 gegen 28, 95 gegen 91): das sind die vier Kopien des Niederschlags-Rückfalls, die das Modell nicht zählt (AP-02 V-06, hier an der Engine bestätigt).
* **Streckenwechsel:** der Wert am ersten Gitter der nächsten Strecke gehört nur dieser Strecke (Iron 17 → Razorline 11 → Cathedral 3 → Thunderforge 2 → Frostfire 7), nichts bleibt von der vorigen stehen.
* Bildbeleg: [`lifecycle/shots/`](lifecycle/shots/) (nach dem dritten Neustart auf Razorline Riot: normale Flammen, kein stehender Rauch).

**Nicht geprüft (ehrlich):** das Verhalten bei einem Fokus-Sprung **in der Engine** (Riff-Rewind-Wiedergabe braucht den Ergebnis-Flow nach einem fertigen Rennen, `NOT TESTED`); die Spitzenwerte der Effekte auf dem Streckenverlauf in der Engine (der Lauf deckt Rennanfang, Pause, Neustart und Wechsel ab, nicht drei volle Runden); das Rennende und die Rückkehr ins Menü nach dem Zieleinlauf.

**Zähler-Hilfe:** `game/main/render_benchmark.lua` hat einen zusätzlichen Entwicklungsschalter `racing.profile_census=<Sekunden>`: alle `<Sekunden>` ein `FX_CENSUS`-Zeile und ein Profiler-Dump, unabhängig vom Renngeschehen. Ohne den Schalter gibt es keinen Mehraufwand; er liest nur und ändert keinen Zustand.

## B5. Korrekturen und Tests

**Angewendet** (`game/core/environment/fx.lua`, +16 −5 Zeilen; `render_benchmark.lua` +15): ein Funktionsblock `flush` (aus `reset` herausgelöst, Verhalten dort unverändert), die Erkennung des Fokus-Sprungs (`JUMP = 60` m zwischen zwei Auswertungen, mit Speicher von `focus_x/focus_z`, in `reset` zurückgesetzt) und die Wartebedingung für Quellen, die noch ausklingen. `start_fx.lua` und alle Gameplay-Dateien sind unverändert.

**Vorher/Nachher, Simulation** (`tools/vfx_lifecycle_sim.lua`: echte Lebensdaten und Ideallinien der fünf Strecken, drei Runden bei Knotentempo bis 45 m/s, Defold-API mit den gemessenen Regeln aus B1 nachgebildet; `lifecycle/sim-old.txt`, `lifecycle/sim-new.txt`):

| Strecke | `play` über sterbender Instanz, alt → neu | Effekte am neuen Ort nach Fokus-Sprung (+0,4 s / +3 s / +8 s), alt | neu |
|---|---|---|---|
| Iron Chorus | 22 → 0 | — (kein zweiter dichter Ort in 500 m Abstand) | — |
| Razorline Riot | 0 → 0 | 0 / 0 / 7 | 7 / 7 / 7 |
| Into the Cathedral | 17 → 0 | 5 / 5 / 9 | 9 / 9 / 9 |
| Thunderforge | 0 → 0 | 1 / 1 / 1 | 1 / 1 / 1 |
| Frostfire Run | 0 → 0 | 7 / 7 / 10 | 10 / 10 / 10 |

Spitzenwert der Emitter über drei Runden alt wie neu: 52 / 52 / 50 / 30 / 52 (Budget 52 von 64).

**Tests:** `tests/fx_lifecycle.lua` (20 Neustarts erzeugen nichts und lassen nichts stehen; Fokus-Sprung leert den alten Ort und füllt den neuen innerhalb einer Auswertung; Fahrt mit 40 m je Auswertung leert nichts; keine zweite Instanz über einer sterbenden; drei Runden auf den echten Strecken; Startrauch wird bei jedem Stopp geleert) — **scheitert auf dem alten `fx.lua`** (Zeile 70: „the effects of the place left behind are cleared“), besteht mit der Korrektur; `tests/test_fx_lifecycle.py` (Lua-Test, Quelltext-Wächter gegen `create + play`, Prüfung, dass der Wächter die echten Stellen sieht). Bestehende Tests `fx_budget`, `world_life`, `weather_fx`, `racers_view`, `graphics_quality`: **PASS**.

## B6. Offene Punkte

| Punkt | Status |
|---|---|
| Fokus-Sprung in der Engine (Riff-Rewind-Wiedergabe) | `NOT TESTED` (Mock-Test und Simulation mit gemessener Semantik) |
| Startrauch sanft ausklingen lassen statt hart leeren (L-05) | Entscheidung des Inhabers |
| `TAIL` durch den Engine-Rückruf ersetzen (L-07) | Kandidat für AP-19 (Budgets) |
| Niederschlags-Rückfall bei Qualitätswechsel (L-06) | nicht geändert, nur Entwicklungspfad |
| Spitzen der laufenden Effekte über volle Runden in der Engine | `NOT MEASURED` (Simulation: Spitze 52 von 64 Emittern) |

## B7. Reproduktion und Rollback

```sh
python3 tools/vfx_lifecycle_probe.py run --work build/vfx-lifecycle-probe                 # Engine-Semantik B1 (auch --mode delete, --mode create)
python3 tools/validation/run_lua.py tools/vfx_lifecycle_sim.lua                          # Simulation B5 (mit git stash von fx.lua für „alt“)
./tools/defold build
python3 tools/vfx_lifecycle_run.py run --out build/vfx-lifecycle-run/new --retries 3     # Engine-Lauf B4 (≈ 8 Min, braucht ein entsperrtes Display)
python3 tools/vfx_lifecycle_report.py build/vfx-lifecycle-run/new/lifecycle-run.json     # ParticleFx je Schritt
```

**Rollback:** `git revert` des Commits mit `fx.lua` und `render_benchmark.lua` stellt das Verhalten vor AP-05 her (`./tools/defold build` danach). Tests, Werkzeuge und Doku sind davon unabhängig.
