# Sprint 3 (Partikel-FX und lebende Strecken) — AP-02: VFX- und Render-Inventar

Stand: 2026-11-19, Arbeitsbasis `sprint3-particle-fx-living-tracks` (Commit `9a365d7`, Code identisch mit `f4e953f`). Der Dateiname folgt der Paketvorgabe (`01-vfx-audit.md`); AP-01 liegt als `01-repository-guardrails.md` daneben.
**Dieses Paket ändert keine Laufzeitdatei, kein Asset und kein `game.project`.** Es ist ein reines Leseinventar. Nichts wurde gelöscht.
Jede Zahl stammt aus einem Befehl dieses Pakets (Abschnitt 11) oder trägt ihre Herkunft. Was nicht gemessen wurde, heißt `NOT MEASURED`, `NOT TESTED`, `NOT VERIFIED`, `NOT IMPLEMENTED` oder `NOT INVENTORIED`. Es wurde **kein Engine-Lauf** gemacht: Laufzeitwerte (tatsächliche Partikelzahl, Draw Calls, Bildzeit, GPU-Auslastung) sind durchgehend `NOT MEASURED`.

## 0. Kurzfassung

* **Bestand:** 6 `.particlefx` mit 8 Emittern, 1 Atlas (8 Sprites), 6 GPU-Effekte (`wx_*`), 1 Funkenpool aus 18 Modellen, 18 Materialien, 13 Vertex- und 14 Fragmentprogramme, 6 Cubemaps, 5 UI-Effektmodule (Sprint-2-Fläche, nur gelistet).
* **Ein einziger Renderweg für Partikel:** `game/render/world_pass.lua` (Prädikate `fx_add`, `fx_alpha`, dann die GPU-Felder). Es gibt keinen zweiten Render Script.
* **Neun Befunde** (Abschnitt 8), davon belegt als Inkonsistenz oder toter Pfad: `snow.particlefx` (Blend ≠ Material), der nie gesetzte `tint`-Schalter, `lod_bias` ohne Leser, keine Barrierefreiheitsanbindung in den Effekt-Shadern.
* **Kapazitätsabgleich:** Die Zahl der ParticleFX-Komponenten, die `riff-capacity` meldet (87 / 104 / 81 / 28 / 91), ist aus den Dateien **exakt nachgerechnet** (Abschnitt 7).
* **Kandidatenliste** (Abschnitt 9): behalten / verbessern / doppelt? / möglicherweise ungenutzt, jeweils mit Prüfbefehl. Gelöscht oder geändert wird nichts.

## 1. Methode und Grenzen

* Gesucht wurde in den **getrackten** Dateien (`git ls-files`, `git grep`); `.delta/` (Fremdklon, siehe AP-01) ist ausgeschlossen.
* ParticleFX-Werte stammen aus einem Parser der `.particlefx`-Textdateien (Werte der Kurven bei t = 0 mit Streuung `spread`); Streckenzahlen aus `life.json`/`life.lua` und den fünf Rennkollektionen.
* „Im Archiv“ bedeutet: Name steht in `build/default/game.dmanifest` (**lokaler Bob-Build vom 2026-11-18 12:52**, 12 097 Ressourcen). Der Build ist älter als der `HEAD`-Commit (14:20). Ein frischer `./tools/defold build` wurde nicht ausgeführt (`NOT TESTED`); Aussagen zum Archiv gelten für diesen Stand.
* Gelaufene Engine-Logs früherer Läufe sind nur Hinweise (Abschnitt 6, Render-API), kein neuer Beleg.

## 2. ParticleFX (CPU-Emitter): Inventar A

Alle sechs liegen in `game/content/fx/`, jeder Effekt hat `.particlefx` + `.go` (eine Komponente `fx`) + `.factory`. Sprite-Quelle aller: Atlas `fx.atlas`. Raumsystem `WORLD`, Partikelausrichtung `DEFAULT` bzw. `MOVEMENT_DIRECTION` (Regen, Funken), **keine Collision-Objekte**.

| ID | Datei | Emitter (Typ) | Modus | Sprite | Material (Prädikat) | Blend laut Datei | Max. Partikel je Emitter | Lebensdauer (s) | Rate (1/s) | Modifier |
|---|---|---|---|---|---|---|---:|---|---:|---|
| P-01 | `dust.particlefx` | `dust_0` (Kugel) | ONCE, 0,35 s | `smoke_a` | `fx_smoke.material` (`fx_alpha`) | ALPHA | 14 | 1,1 ± 0,3 | 36 | Drag 1,6 |
| P-02 | `embers.particlefx` | `embers_0`, `embers_1` (Kegel) | LOOP | `ember` | `fx.material` (`fx_add`) | ADD | 10 + 10 | 2,6 ± 0,65 | 3,2 je Emitter | Beschleunigung 2,2, Drag 0,5 |
| P-03 | `rain.particlefx` | `rain_0` (Box 56 × 2 × 56) | LOOP, Start 0,1 s | `rain` | `fx.material` (`fx_add`) | ADD | 170 | 1,05 ± 0,15 | 160 | — |
| P-04 | `smoke.particlefx` | `smoke_0`, `smoke_1` (Kegel) | LOOP | `smoke_a` | `fx_smoke.material` (`fx_alpha`) | ALPHA | 8 + 8 | 4,5 ± 1,125 | 0,9 je Emitter | Beschleunigung 1,0, Drag 0,3 |
| P-05 | `snow.particlefx` | `snow_0` (Box) | LOOP, Start 0,1 s | `snow` | `fx.material` (`fx_add`) | **ALPHA** | 440 | 7,6 ± 0,15 | 58 | — |
| P-06 | `sparks.particlefx` | `sparks_0`, `sparks_1` (Kegel) | LOOP | `spark` | `fx.material` (`fx_add`) | ADD | 14 + 14 | 0,9 ± 0,225 | 6 je Emitter | Beschleunigung −9 (Schwerkraft) |

Maximalpartikel je Instanz (Summe der Emitter): Staub 14, Glut 20, Regen 170, Rauch 16, Schnee 440, Funken 28.

### Einsatzort, Auslöser, Instanzierung, Status

| ID | Auslöser (Code) | Einsatzort je Strecke (Quellen, aus `life.json` ausgezählt, `timed`-Einträge ausgenommen) | Instanzierung | Status |
|---|---|---|---|---|
| P-02 Glut | `RULES` in `game/core/environment/fx.lua`: `flame-big`, `flame-riot`, `flame-nave` (Höhe 0,8 m), `ember-riot` (0,4 m) | Iron Chorus 39 · Razorline Riot 54 · Cathedral Circuit 34 · Thunderforge 7 · Frostfire Run 22 | `fx.new` legt **für jede Quelle sofort** ein Spielobjekt mit Komponente an (alle gestoppt); `fx.step` spielt höchstens die nächsten, die in `RANGE` (110 m × `prop_distance`) liegen und deren stabiler Rang ≤ `quality.fire` ist; Neubewertung alle 0,35 s | im Einsatz |
| P-04 Rauch | `flame-*` (Höhe 2,2 m) und `smoke-plume`; zusätzlich Startrauch `game/core/racers/start_fx.lua` (Maßstab 0,18, an die Karts der Intro-Ansicht gehängt, nur bei `session.intro.rev > 0,1`, nicht pausiert) | Iron 41 · Razorline 47 · Cathedral 40 · Thunderforge 13 · Frostfire 42 (plus 3 Startrauch-Instanzen je Rennen) | wie P-02; Startrauch: 3 Instanzen (`start_fx.new`), außerhalb des Intros gestoppt (`start_fx.step`) | im Einsatz |
| P-06 Funken | `ambient-sparks` | Iron 4 · Razorline 0 · Cathedral 0 · Thunderforge 1 · Frostfire 20 | wie P-02, Dichte `quality.sparks` | im Einsatz (in zwei Strecken fast nicht) |
| P-01 Staub | `game/core/environment/life.lua`: fallender Block (`environment_animation.fall`), zwei Einmal-Emitter (oben bei Zitterbeginn, unten beim Aufprall, Maßstab 0,7 und 1,5) | Cathedral 2 Blöcke · Thunderforge 2 · Frostfire 2 (Iron, Razorline 0) | bei `life.new` angelegt und gestoppt; gespielt in der Stufe `telegraph` (oben) bzw. `extended` (unten), `life.lua:144`; bei `reset` geleert | im Einsatz (3 Strecken) |
| P-03 Regen | `fx.lua` `precipitation("rain")`: 4 Kopien (`RAIN_COPIES + 1`) einer Box, folgen dem Fokus-Kart in 24 m Höhe; Kopienzahl nach `quality.rain` | Thunderforge: `overlay.lua` `weather={rain=1.0}` | nur wenn **kein** Wettersystem (`bootstrap.script:122`: `not race_options.weather and world.environment.weather`) | **Rückfall**; mit Wettersystem übernimmt die GPU (G-01) |
| P-05 Schnee | wie P-03, 18 m Höhe | Frostfire Run: `overlay.lua` `weather={snow=1.0}` | wie P-03 | **Rückfall**; GPU: G-02 |

Rechnerische Obergrenze gleichzeitiger ParticleFX-Partikel, nur aus Dateiwerten (**keine Messung**): je Emitter höchstens sein `max_particle_count`; spielen dürfen höchstens `52` Emitter minus `4` je Niederschlagsart. Ohne Niederschlag 26 Effekte × 28 = 728 (+ Staub ≤ 4 × 14 = 56); Frostfire im Rückfall 4 × 440 + 24 × 28 + 56 = 2 488; Thunderforge im Rückfall 4 × 170 + 24 × 28 + 56 = 1 408. `game.project`: `particle_fx.max_particle_count = 4096` (global). Reale Spitzenwerte: `NOT MEASURED`.

## 3. Sprites, Atlas, Cubemaps: Inventar B

| Ressource | Pfad | Größe | Verwendet von | Status |
|---|---|---|---|---|
| Atlas | `game/content/fx/fx.atlas` (kompiliert `fx.texturec` 262 190 B, `fx.a.texturesetc` 2 769 B) | 8 Sprites, `extrude_borders: 2` | alle sechs ParticleFX | im Archiv |
| `ember.png` | `assets/processed/fx/` | 64 × 64 | P-02 | genutzt |
| `smoke_a.png` | dito | 64 × 64 | P-04, P-01 | genutzt |
| `spark.png` | dito | 16 × 64 | P-06 | genutzt |
| `rain.png` | dito | 8 × 64 | P-03 | genutzt (Rückfall) |
| `snow.png` | dito | 32 × 32 | P-05 | genutzt (Rückfall) |
| `glow.png` | dito | 64 × 64 | **kein** ParticleFX (`animation: "glow"` kommt in keiner `.particlefx` vor) | möglicherweise ungenutzt (V-07) |
| `flame.png` | dito | 64 × 96 | **kein** ParticleFX | möglicherweise ungenutzt (V-07) |
| `smoke_b.png` | dito | 64 × 64 | **kein** ParticleFX | möglicherweise ungenutzt (V-07) |

Herkunft der Sprites: `tools/render_audit/fx_sprites.py` (deterministisch, prozedural), eingetragen in `assets/licenses/registry.json` (Zeilen 837, 861, 869 nennen `assets/processed/fx/…`). Der Name `glow` kommt zusätzlich als **GUI-Knoten** der UI vor (`game/ui/common/**`, `glow.node(...)`); das ist ein anderes Asset (Sprint-2-Fläche), nicht zu verwechseln.

**Cubemaps (Himmel):** sechs Dateien `game/render/*.cubemap`, kompiliert je `18 874 442 B` (`build/default/game/render/*.texturec`), alle sechs im Archiv. Zuordnung (Verweis in den Himmelsmodellen): `iron-day` → `sky-iron-chorus.model`; `iron-night` → `night-sky.model` (**nur** vom UI-Showcase `game/ui/showcase/metal.collection` gespawnt, von keiner `life.json`); `razorline-dusk`, `cathedral-vault`, `frostfire-dual`, `thunder-storm` → `night-sky-razorline/-cathedral/-frostfire/-thunder.model`. Gleichzeitig geladene Mengen: `NOT MEASURED`.

## 4. GPU-Effekte ohne CPU-Emitter: Inventar C

Alle laufen im Renderpfad (Abschnitt 6), lesen Zustand und schreiben nichts in die Simulation. Instanzierung: statische Modelle in jeder Rennkollektion (`wx_rain`, `wx_snow`, `wx_spray`, `wx_burst`, `wx_smoke`, `wx_marks`), die Positionierung geschieht im Vertex-Shader.

| ID | Effekt | Modell / Mesh | Material (Prädikat) | Treiber (Lua) | Auslöser / Quelle | Vierecke | Status |
|---|---|---|---|---|---|---:|---|
| G-01 | Regenvolumen | `wx_rain.model` → `assets/processed/weather/wx_rain.glb` (959 560 B) | `wx_rain` | `game/render/weather_fx.lua` (`RAIN`: Höhe 22 m) | Wettermanager (`session.weather`), Qualität `rain` | 6 144 | im Einsatz |
| G-02 | Schneevolumen | `wx_snow.glb` (799 816 B) | `wx_snow` | `weather_fx.lua` (`SNOW`: 20 m) | wie G-01 | 5 120 | im Einsatz |
| G-03 | Radgischt / Schneepulver | `wx_spray.glb` (300 612 B) | `wx_spray` | `game/render/weather_spray.lua` (12 Karts, 8 Ereignisse, Dichte voll bis 34 m, null ab 78 m) | Nässe/Schnee unter dem Kart, Drift, Tempo | 1 920 | im Einsatz |
| G-04 | Spritzer / Aquaplaning | `wx_burst.glb` (70 972 B) | `wx_burst` | `weather_fx.lua` `splash` / `hydroplane` | **Ereignisse** `puddle_splash`, `hydroplane` (`bootstrap.script:77-78`) | 448 | im Einsatz |
| G-05 | Reifenqualm | `wx_smoke.model` verwendet **dasselbe Mesh wie G-03** (`wx_spray.glb`) | `wx_smoke` | `game/render/tyre_smoke.lua`, Zustand `session.tyres[i]` (aus `game/core/racers/{tyres,view}.lua`) | blockierende Räder, trocken | 1 920 (geteilt) | im Einsatz |
| G-06 | Reifenspuren | `wx_marks.mesh/.buffer` (1 Platzhalterdreieck, zur Laufzeit ersetzt) | `wx_marks` | `game/render/weather_marks.lua` (Ring 6 144 Segmente à 6 Eckpunkte), `marks_pass.lua` (Zielgröße 512/1024/2048 je Stufe, 36 m Halbkante) | Drift, nasse/schneebedeckte Straße, Blockieren | Ring | im Einsatz |

Vierecke = Dreiecke ÷ 2, aus den GLB-Kopfdaten gelesen (12 288 / 10 240 / 3 840 / 896 Dreiecke).

## 5. Modell-, Lua- und Beleuchtungseffekte: Inventar D

| ID | Effekt | Dateien | Auslöser / Steuerung | Zahlen (Bestand) | Status |
|---|---|---|---|---|---|
| M-01 | Rückmeldungsfunken | `game/core/feedback/effects.lua`, `spark.{factory,go,model}` → `assets/processed/spark.glb`, Material `lowpoly.material` | Ereignisse `land`, `drift_boost`, `remix_activated`, `special_route_complete` plus Dauerbetrieb bei Drift am Boden oder Boost; Intervall 0,055 s ÷ `quality.sparks`; Farbe nach Driftstufe | **fester Pool aus 18 undurchsichtigen Modellobjekten**, kein Physikobjekt | im Einsatz (kein ParticleFX, unabhängig von P-06) |
| M-02 | Gefahren-Effekte als **Modelle** (nicht Partikel) | `flame-jet`, `ff-flame-jet(-core)`, `tf-steam-jet`, `ff-steam-jet`, `tf-vent-grate`, `tf-arc-bolt`, `ff-ice-fall` (Einträge `timed` bzw. `fall`) | Zeitlinie der Gefahr in `life.lua`; `RULES` in `fx.lua` schließt `timed`-Flammen **bewusst** aus | Cathedral 2 Flammenstrahlen · Thunderforge 4 Dampfstrahlen, 1 Lichtbogen · Frostfire 2 Flammenstrahlen, 2 Dampfstrahlen, 2 Eisfälle | im Einsatz; **ParticleFX-Gegenstück: `NOT IMPLEMENTED`** |
| M-03 | Blitze | `tf-bolt-a/b/c` (24 Einträge, Thunderforge), Klasse `storm` | Anteil `quality.storm`, bei laufendem Wettersystem nur bei starkem Regen (`life.lua`, `storm_from`/`storm_span` aus `foundation/weather.json`) | 24 | im Einsatz |
| M-04 | Zuschauer | Einträge `crowd-*`, Klasse `crowd` | Anteil `quality.crowd`, Aktualisierung mit `crowd_rate` (8 bis 60 Hz) | Iron 11 · Razorline 4 · Cathedral 19 · Thunderforge 10 · Frostfire 14 | im Einsatz |
| M-05 | Dekorative Maschinen | Klasse `deco` (Zahnräder, Lüfter, Roboterarme, Kräne, Fledermausschwarm, Pit-Crews, Seilbahn …) | Anteil `quality.deco`; je Eintrag fester `deco_rank` | pro Strecke in `life.json`, hier nicht einzeln ausgezählt (`NOT INVENTORIED`) | im Einsatz |
| M-06 | Bewegungstypen | `game/core/environment/{motion,native_animation}.lua` | `rotate`, `sweep`, `pulse`, `blink` (nativ, `go.animate`); `oscillate`, `scroll`, `flicker`, `timed` (aus `life.lua` gesteuert) | Einträge je Strecke Iron/Razorline/Cathedral/Thunderforge/Frostfire: `flicker` 39/44/34/7/10 · `rotate` 30/32/2/10/0 · `sweep` 4/12/53/35/31 · `oscillate` 13/4/15/14/14 · `scroll` 6/13/0/6/22 · `blink` 0/10/0/24/0 · `pulse` 0/0/4/0/14 · `timed` 20/18/7/20/16 | im Einsatz |
| M-07 | Lichtpools und Kontaktschatten | `game/render/lighting.lua` | 6 nächste Lichtpools, 12 Kart-Kontaktschatten; Flackern entfällt bei `accessibility.reduced_flashing` | je Frame Shader-Konstanten | im Einsatz |

## 6. Renderpfad und Materialien

**Reihenfolge je Frame** (`game/render/racing.render_script`, `update`, und `game/render/world_pass.lua`):
`diagnostics` → AUTO-Qualität → `look.resolve` → Schattenkarte (`shadow.draw`) → Straßenmarkierungs-Karte (`marks_pass.draw`) → CPU-Seite der GPU-Effekte (`weather_fx.sample`, `tyre_smoke.sample`, `weather_look.sample`, `atmosphere.sample`) → Szenen-Zielpuffer, je Ansicht (`world_pass.draw`): Himmel (`sky`) → undurchsichtige Modelle (`model`, mit `shadow_map`, `marks_map`) → **ParticleFX additiv** (`fx_add`, Blend `ONE, ONE`, Konstanten `fx_gain`) → **ParticleFX alpha** (`fx_alpha`, `ONE, ONE_MINUS_SRC_ALPHA`) → GPU-Felder nach der Reihe Gischt (`wx_spray`), Spritzer (`wx_burst`), Reifenqualm (`wx_smoke`), Regen (`wx_rain`), Schnee (`wx_snow`), mit **Farbmaske RGB ohne Alpha** (Bloom-Maske unberührt) → `draw_debug3d` → Bloom-Kette und Endkomposit (`pipeline.finish`) → GUI im Fensterformat.

* ParticleFX schreiben **keine** Tiefe, testen aber Tiefe; Rückseiten-Culling ist aus. Zwei Ansichten im Koop-Splitscreen zeichnen alles doppelt (`world_pass.draw` je Ansicht).
* Alle Effekt-Shader lesen die Atmosphäre (`atmosphere.glsl`, Konstanten `atm_*`), die der Render Script pro Ansicht setzt; ParticleFX-Helligkeit über `fx_gain` (HDR-Verstärkung, Bloom-Maske 0,9).
* **Render-API:** `desktop.appmanifest` baut auf Linux Vulkan **und** OpenGL (Vulkan bevorzugt). Im frischen Lauf **nicht verifiziert** (`NOT TESTED`). Hinweis aus einem früheren Engine-Log: `build/evidence/shell/pit-shots.log` (2026-11-18 13:37) enthält `INFO:GRAPHICS: Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)` und `Vulkan 1.4.354`. Das belegt die API für **diesen** früheren Lauf; die benutzte GPU im Messlauf muss das erste Messpaket erneut belegen.

**Materialien** (`game/render/*.material`, 18) und Archivstand:

| Material | Prädikat-Tag | Zweck | im Archiv |
|---|---|---|---|
| `fx`, `fx_smoke` | `fx_add`, `fx_alpha` | ParticleFX; **bis auf Name und Tag byte-identisch** (`diff` belegt) | ja, ja |
| `wx_rain`, `wx_snow`, `wx_spray`, `wx_burst`, `wx_smoke`, `wx_marks` | gleichnamig | GPU-Effekte G-01…G-06 | ja (alle) |
| `lowpoly` | `model`, `shadow` | Welt, Karts, Funkenpool (M-01); trägt Bremsscheibenglühen und `comfort` | ja |
| `mika_skinned` | `model` | Fahrermodelle (u. a. `imani-reed.model`, `jax-monroe.model`) | ja |
| `sky` | `sky` | Himmelsmodelle (6 Cubemaps) | ja |
| `post`, `post_bright`, `post_blur` | `post` | Bloom und Komposit | ja |
| `shadow_caster` | `shadow_pass` | Schattenkarte | ja |
| `hero`, `mika`, `riff_stylized` | `model` | nur von Werkzeugen bzw. vom ungenutzten `equipment-case-stack.model` referenziert | **nein** (V-08) |

Shader: 13 `.vp`, 14 `.fp` und 2 `.glsl` (`atmosphere.glsl`, `stylized_r2.glsl`) unter `game/render/`, dazu 2 `.glsl` in `game/ui/showcase/` (`menu_sky.glsl`, `title_stage.glsl`, Sprint-2-Fläche). Jede Material-, Shader- und Cubemap-Datei in `game/render/` wird von mindestens einer weiteren Datei referenziert (`git grep`-Zählung ≥ 1); „referenziert“ heißt nicht „zur Laufzeit gebraucht“ (siehe V-08).

**Qualitätsstufen** (`quality_presets.lua`): `PERFORMANCE`, `LOW`, `MEDIUM`, `HIGH`, `ULTRA`; Schlüssel mit Leser im Spielcode: `particles` (Startrauch, Reifenqualm, Gischt; dort auf 0,45 bis 1,25 geklemmt), `smoke`/`fire`/`sparks`/`rain`/`prop_distance` (`fx.lua`, `life.lua`), `deco`/`storm`/`crowd`/`crowd_rate` (`life.lua`), `marks_size`, `bloom` u. a. **Ohne Leser:** `lod_bias` (V-03).

## 7. Querverweis: Komponenten- und Factory-Kapazitäten

Alle Grenzwerte aus AP-01, Abschnitt 4 (`./tools/riff-capacity check --all`, unverändert). Nachrechnung der ParticleFX-Komponenten (Quellen aus Abschnitt 2):

| Strecke | Effekte (Glut + Rauch + Funken) | + Startrauch 3 | + Staub (2 je Block) | Summe | Wert von `riff-capacity` |
|---|---:|---:|---:|---:|---:|
| Iron Chorus | 39 + 41 + 4 = 84 | 3 | 0 | **87** | 87 |
| Razorline Riot | 54 + 47 + 0 = 101 | 3 | 0 | **104** | 104 |
| Cathedral Circuit | 34 + 40 + 0 = 74 | 3 | 4 | **81** | 81 |
| Thunderforge | 7 + 13 + 1 = 21 | 3 | 4 | **28** | 28 |
| Frostfire Run | 22 + 42 + 20 = 84 | 3 | 4 | **91** | 91 |

Die Rechnung stimmt in allen fünf Fällen. Sie zeigt zugleich: Das Capacity-Modell zählt die **vier Niederschlagskopien des Rückfalls** (Thunderforge Regen, Frostfire Schnee) nicht (`tools/riff_capacity/spawn.py` enthält keinen Niederschlagsterm); der Fehlbetrag wäre 4 Komponenten (Rückfall-Fall, 4 von 256), V-06.

* **Emitter:** `particle_fx.max_emitter_count` nicht gesetzt (Engine-Standard 64). `fx.lua` darf 52 belegen (minus 4 je Niederschlagsart), `start_fx.lua` reserviert 12 (belegt höchstens 6), Staub kommt mit bis zu 4 hinzu (V-05).
* **Fabriken:** Jede Rennkollektion trägt dieselben sechs `fx_*`-Fabriken (`fx_dust`, `fx_embers`, `fx_rain`, `fx_smoke`, `fx_snow`, `fx_sparks`); sie werden von `tools/asset_import/presentation_assets.py` geschrieben.
* **Modelle:** GPU-Effekte (6 Komponenten) und Funkenpool (18) zählen gegen `model.max_count` (engste Stelle: Frostfire Run 310 von 400).

## 8. Befunde

Klassen: **F** = Inkonsistenz oder toter Pfad, **L** = Lücke (Vertrag oder Modell), **R** = Risiko/Messlücke. „Prüfen“ nennt einen lesenden Befehl, der den Befund reproduziert.

| ID | Klasse | Befund | Belegpfade | Prüfen |
|---|---|---|---|---|
| V-01 | F | `snow.particlefx` hat `blend_mode: BLEND_MODE_ALPHA`, nutzt aber `fx.material` (Prädikat `fx_add`, vom Render Script mit `ONE, ONE` gezeichnet). Alle anderen fünf Effekte stimmen überein (ALPHA ↔ `fx_smoke`, ADD ↔ `fx`). Welche Einstellung in der Engine gewinnt, war `NOT VERIFIED`; sichtbar nur im Rückfall (Frostfire ohne Wettersystem). **Geklärt in AP-04 (`02-defold-particle-optimizations.md`, P-02): der Emitter-Blendmodus gewinnt, der Schnee wird als Alpha-Blend gezeichnet, kein Defekt** | `game/content/fx/snow.particlefx`, `game/render/fx.material`, `game/render/world_pass.lua` | `grep -n "blend_mode\|material:" game/content/fx/snow.particlefx` |
| V-02 | F | Der Fragment-Schalter `tint` (je Emitter über `particlefx.set_constant`, laut Kommentar „weather fades rain, snow and spray with it“) wird **von keiner Stelle gesetzt**; es gibt keinen Aufruf von `particlefx.set_constant` oder `reset_constant` im Repository, `tint` bleibt der Materialstandard (1,1,1,1). Der Kommentar beschreibt eine Funktion, die nicht existiert | `game/render/fx.fp:9`, `game/core/environment/fx.lua` (Feld `strength` wird gesetzt, aber nirgends gelesen) | `git grep -n "particlefx\.\(set\|reset\)_constant" -- game` (nur Kommentar-Treffer) |
| V-03 | F | Qualitätsschlüssel `lod_bias` ist dokumentiert („LOD distance multiplier“), in allen fünf Stufen gesetzt und von AUTO-Druckstufe 5 skaliert, wird aber **von keinem Code gelesen** | `game/render/quality_presets.lua` (einzige Treffer) | `git grep -n lod_bias -- . ':!docs' ':!.delta'` |
| V-04 | L | **Barrierefreiheit:** Die Konstante `comfort` (aus `reduced_flashing`/`reduced_brightness`) lesen nur `lowpoly.fp`/`lowpoly.material`; der Bloom wird bei `reduced_brightness` auf 0,3 gesenkt (`pipeline.lua`). Die Shader der ParticleFX und aller `wx_*`-Effekte lesen `comfort` nicht. Bestehende Effekte sind weder Blitz noch Pulsieren; für **neue** helle oder blinkende Effekte besteht kein vorhandener Anschluss außer dem Bloom. **Stand AP-20:** der Anschluss der **Effekte** besteht (`game/core/environment/comfort.lua`, `07-accessibility.md`: Blitze, Pulsieren, Quellen, Konfetti, Schwell, Fahnen, Gruppenreaktionen folgen den drei Einstellungen); die **Partikel-Shader** lesen `comfort` weiterhin nicht (Renderpfad, offen) | `game/render/{fx.fp,wx_*.fp,wx_*.vp}`, `game/render/preferences.lua`, `game/core/preferences/schema.lua` (Einträge `reduced_flashing`, `reduced_brightness`, `reduced_motion`) | `git grep -l comfort -- game/render` |
| V-05 | R | **Emitter außerhalb des Budgets:** Staub (P-01) belegt bis zu 4 Emitter zusätzlich zu 52 + 12. Im Rennen bleibt die Rechnung unter 64 (52 + 4, Startrauch nur im Intro); als Rechnung, nicht gemessen. Der Test `tests/fx_budget.lua` deckt nur `fx.lua` ab | `game/core/environment/life.lua` (`dust_high`, `dust_low`), `tests/fx_budget.lua` | Abschnitt 2 und Abschnitt 7 |
| V-06 | L | Das Capacity-Modell kennt den Niederschlags-Rückfall nicht (4 Komponenten, 4 Objekte in Thunderforge und Frostfire). Belanglos für die Grenzen heute (≤ 4 von 256) | `tools/riff_capacity/spawn.py` | `grep -n -i "precip\|rain\|snow" tools/riff_capacity/spawn.py` (kein Treffer) |
| V-07 | R | Drei von acht Atlas-Sprites (`glow`, `flame`, `smoke_b`) werden von keinem ParticleFX benutzt. Sie liegen im Atlas (der Atlas ist **eine** Textur, 262 190 B kompiliert); das Entfernen spart nur, wenn die Packung kleiner wird (`NOT MEASURED`) | `game/content/fx/fx.atlas`, alle `*.particlefx` | `grep -c 'animation: "glow"' game/content/fx/*.particlefx` (je 0) |
| V-08 | R | Nicht ausgelieferte Render- und Content-Dateien: `hero.material`, `mika.material`, `riff_stylized.material` und das Modell `equipment-case-stack` stehen **nicht** im Archiv (Stand 12:52). Referenziert nur von Werkzeugen (`hero` von `tools/validation/mika_preservation.py`, `mika` von `tools/blender/review_mika.py`) und von dem selbst nicht ausgelieferten `equipment-case-stack.model` (`riff_stylized`); `riff_stylized.fp` bleibt nötig, weil das ausgelieferte `mika_skinned.material` es nutzt | siehe Abschnitt 6, `build/default/game.dmanifest` | `grep -a -c "riff_stylized.materialc" build/default/game.dmanifest` (0) |
| V-09 | R | **Geladen, aber nie gespawnt:** In jeder Rennkollektion liegen Umwelt-Fabriken (`env_*`), die keine `life.lua` der Strecke je erzeugt: Iron Chorus 13 von 32, Razorline 24 von 40, Cathedral 24 von 42, Thunderforge 20 von 45, Frostfire 22 von 42. Elf davon sind in **allen fünf** Strecken identisch (`env_ambient_worker`, `env_crowd_row_a`, `env_crowd_row_b`, `env_doom_gate_leaf`, `env_fan_rotor`, `env_gate_leaf`, `env_lane_lamp`, `env_light_sweep`, `env_piston_head`, `env_press_head`, `env_stage_panel`); Anhang A listet die Rest-Mengen. Ihre Prototypen sind im Archiv (z. B. `crowd-row-a` 5 Einträge, `fan-rotor` 10, `press-head` 15). Kosten in RAM und Ladezeit: `NOT MEASURED`. Die Liste entsteht im Generator (`presentation_assets.py`, Sprint-1-Fläche) und darf nicht blind gelöscht werden | `game/main/main.collection`, `game/main/race_*.collection`, `game/worlds/**/life.lua` | Skript in Abschnitt 11 |

## 9. Kandidatenliste (nichts wird in AP-02 gelöscht oder geändert)

| Kategorie | Kandidat | Beleg / Begründung | Offene Frage |
|---|---|---|---|
| **behalten** | P-01 Staub, P-02 Glut, P-04 Rauch, P-06 Funken | in Einsatz auf mindestens 3 Strecken; Quellen aus `life.json` | — |
| **behalten** | G-01…G-06 GPU-Felder, M-01 Funkenpool, M-07 Lichtpools | tragen Wetter, Gischt, Reifenqualm, Spuren, Rückmeldung; Mesh von G-05 ist mit G-03 geteilt (sparsam) | — |
| **behalten** | P-03 Regen, P-05 Schnee (CPU) | Rückfall für Rennen ohne Wettersystem und Proben (`bootstrap.script:117-122`); Thunderforge und Frostfire tragen `weather=` im Overlay | wird im normalen Rennen nicht erreicht, solange das Wettersystem an ist (nicht gemessen) |
| **verbessern** | `snow.particlefx` Blend (V-01), `tint`-Pfad (V-02), `lod_bias` (V-03) | toter oder widersprüchlicher Pfad belegt | Wirkung im Bild ungeprüft |
| **verbessern** | Barrierefreiheitsanschluss der Effekt-Shader (V-04) | gilt für jeden neuen hellen Effekt | Vorgabe der Sprint-2-Verträge |
| **verbessern** | Capacity-Modell um Niederschlag und Staubbudget ergänzen (V-05, V-06) | rein rechnerisch, kleiner Betrag | Werkzeugfläche, abstimmen |
| **doppelt?** | P-03/P-05 (CPU-Niederschlag) neben G-01/G-02 (GPU-Niederschlag) | zwei Implementierungen derselben Wirkung; **bewusst** als Rückfall (Kommentar in `fx.lua` und `bootstrap.script`) | ob der Rückfall noch gebraucht wird: Proben, Menüs, Entwicklung |
| **doppelt?** | zweiter Emitter (`*_1`) von Glut, Rauch und Funken | bis auf `rotation` (um 90° um die Hochachse gedreht) zeilengleich zum ersten; verdoppelt die Emitterkosten (`EMITTERS_PER_EFFECT = 2`) | optische Wirkung der zweiten Richtung ungeprüft |
| **doppelt?** | `fx.material` / `fx_smoke.material` | bis auf Name und Tag identisch; nötig, weil das Render Script die zwei Zeichenaufrufe nach Prädikat trennt | bleibt, solange zwei Blendzustände gebraucht werden |
| **doppelt?** | P-06 Funken (ParticleFX) neben M-01 (Funkenpool) | verschiedene Aufgaben (Umgebung ↔ Spielerrückmeldung), verschiedene Technik | keine Zusammenlegung ohne Bildvergleich |
| **möglicherweise ungenutzt** | Atlas-Sprites `glow`, `flame`, `smoke_b` (V-07) | kein ParticleFX nutzt sie | freie Sprites für künftige Effekte; kein Löschen |
| **möglicherweise ungenutzt** | 11 gemeinsame und weitere streckenspezifische „nie gespawnte“ Umwelt-Fabriken (V-09, Anhang A) | im Archiv, von keiner `life.lua` erzeugt | **Sprint-1-Fläche**, nur als Übergabe |
| **möglicherweise ungenutzt** | `hero.material`, `mika.material`, `riff_stylized.material`, `equipment-case-stack` (V-08) | nicht im Archiv | von Werkzeugen referenziert; Besitzer Sprint 1 |
| **nicht ungenutzt (geprüft)** | `iron-night.cubemap` und `night-sky.model` | werden vom UI-Showcase (`game/ui/showcase/metal.collection`) gespawnt, obwohl keine `life.json` sie nutzt | Sprint-2-Fläche, nicht anfassen |

## 10. Nicht erfasst, nicht gemessen

* **Laufzeit:** tatsächliche Partikel-, Emitter- und Drawcall-Zahlen, Bildzeit, GPU-Last, RAM/VRAM der Effekte, Auswirkung der Qualitätsstufen und von AUTO: alles `NOT MEASURED` (kein Engine-Lauf in AP-02).
* **Bildwirkung:** keine Screenshots, kein Vergleich; V-01 (Blend) und die Wirkung der zweiten Emitterrichtung sind ungeprüft.
* **Ereignisse:** die Gesamtliste der Ereignisse des Rennbusses ist `NOT INVENTORIED`; nur die von den vorhandenen Effekten benutzten sind genannt (`puddle_splash`, `hydroplane`, `land`, `drift_boost`, `remix_activated`, `special_route_complete`).
* **UI-Effekte (Sprint 2, nur gelistet):** `game/ui/stage/{confetti,fireworks,beams,crowd,shade}.lua` (je 30 Zeilen bei Konfetti und Feuerwerk), benutzt von `game/ui/championship/{ceremony,finish}.lua`; Konfetti 90 bzw. 54 Knoten, Feuerwerk mit je 12 Funkenknoten pro Burst (Anzahl der Bursts aus dem Serienmodell), bei reduzierter Bewegung 0 Konfetti und kein Feuerwerk; zahlreiche `glow.node`-GUI-Hintergründe und `ambience.lua` in `title/` und `main_menu/` sind `NOT INVENTORIED`. Diese Dateien werden nicht angefasst.
* **Archivstand:** Manifest vom 2026-11-18 12:52 (ältere Auslieferung als `HEAD`).
* `./tools/defold build`, `./tools/validate`, `./tools/defold smoke` und alle Tests: **NOT RUN** (nur ein Dokument wurde hinzugefügt).

## 11. Nachprüfung (alle Befehle lesen nur)

```sh
# ParticleFX: Emitter, Blend, Material, Maximalpartikel
grep -n "id:\|mode:\|blend_mode:\|material:\|max_particle_count:\|animation:" game/content/fx/*.particlefx
# Atlas-Sprite nicht benutzt
for a in glow ember flame smoke_a smoke_b spark rain snow; do echo "$a: $(grep -l "animation: \"$a\"" game/content/fx/*.particlefx | wc -l)"; done
# toter Pfad tint / lod_bias
git grep -n "particlefx\.\(set\|reset\)_constant" -- game ; git grep -n lod_bias -- . ':!docs' ':!.delta'
# Quellen je Strecke aus life.json (ohne timed-Einträge): Glut / Rauch / Funken, Staubblöcke, ParticleFX-Komponenten
python3 -I - <<'PY'
import json,collections
R={"flame-big":("embers","smoke"),"flame-riot":("embers","smoke"),"flame-nave":("embers","smoke"),"ember-riot":("embers",),"smoke-plume":("smoke",),"ambient-sparks":("sparks",)}
for t,p in {"iron":"game/worlds/metal/life.json","razorline":"game/worlds/metal/razorline_riot/life.json","cathedral":"game/worlds/metal/cathedral_of_ash/life.json","thunderforge":"game/worlds/metal/machine_reign/life.json","frostfire":"game/worlds/metal/frostfire_run/life.json"}.items():
    c=collections.Counter();fall=0
    for x in json.load(open(p)):
        a=x.get("environment_animation") or {}
        fall+=bool(a.get("fall"))
        if x["asset"] in R and a.get("type")!="timed":
            for k in R[x["asset"]]: c[k]+=1
    print(t,dict(c),"fall-blocks",fall,"particlefx-components",sum(c.values())+3+2*fall)
PY
# Archivpräsenz
grep -a -c "riff_stylized.materialc" build/default/game.dmanifest
```

Die Zählskripte dieses Pakets lagen im Scratchpad der Sitzung (nicht im Repository); die Befehle oben reproduzieren die Aussagen. Die Auswertung der „nie gespawnten“ Fabriken vergleicht je Strecke die `id: "env_…"`-Komponenten der Rennkollektion mit den `["factory"]="#env_…"`-Feldern der generierten `life.lua` (Mengendifferenz).

## Anhang A: „Geladen, aber nie gespawnt“ je Strecke

Elf Fabriken sind in **allen fünf** Strecken geladen und nirgends gespawnt: `env_ambient_worker`, `env_crowd_row_a`, `env_crowd_row_b`, `env_doom_gate_leaf`, `env_fan_rotor`, `env_gate_leaf`, `env_lane_lamp`, `env_light_sweep`, `env_piston_head`, `env_press_head`, `env_stage_panel`. Zusätzlich je Strecke:

| Strecke | Gesamt | Zusätzlich zu den elf |
|---|---:|---|
| Iron Chorus | 13 | `env_gear_wheel`, `env_robot_arm` |
| Razorline Riot | 24 | `env_ambient_sparks`, `env_blimp`, `env_crowd_block_a`, `env_crowd_block_b`, `env_ferris_wheel`, `env_flame_big`, `env_flame_core`, `env_forge_gear`, `env_forge_press_head`, `env_gear_wheel`, `env_riot_pit_crew_b`, `env_robot_arm`, `env_vent_rotor` |
| Cathedral Circuit | 24 | `env_ambient_sparks`, `env_blimp`, `env_crowd_block_a`, `env_crowd_block_b`, `env_ferris_wheel`, `env_flame_big`, `env_flame_core`, `env_forge_gear`, `env_forge_press_head`, `env_gate_lamp`, `env_gear_wheel`, `env_robot_arm`, `env_vent_rotor` |
| Thunderforge | 20 | `env_blimp`, `env_crowd_block_a`, `env_crowd_block_b`, `env_ferris_wheel`, `env_flame_core`, `env_forge_gear`, `env_forge_press_head`, `env_gate_lamp`, `env_tf_pit_crew_b` |
| Frostfire Run | 22 | `env_blimp`, `env_crowd_block_a`, `env_crowd_block_b`, `env_ferris_wheel`, `env_flame_core`, `env_forge_gear`, `env_forge_press_head`, `env_gate_lamp`, `env_gear_wheel`, `env_robot_arm`, `env_vent_rotor` |

Grenzfall: `env_riot_pit_crew_b` und `env_tf_pit_crew_b` könnten über eine Pit-Crew-Logik außerhalb von `life.lua` benutzt werden; eine Namenssuche (`git grep -F env_riot_pit_crew_b`) findet sie nur in `assets/presentation.json` und in der Rennkollektion der jeweiligen Strecke. Ein dynamischer Aufbau des Namens zur Laufzeit ist damit nicht ausgeschlossen (`NOT VERIFIED`).

## Rollback

Dieses Paket hat nur die Datei `docs/engineering/vfx-sprint-3/01-vfx-audit.md` hinzugefügt. Zurücknehmen: `git revert <Commit>` auf dem Sprint-Branch. Keine Laufzeit-, Daten-, Asset- oder Konfigurationsdatei wurde geändert; `game.project` ist byteidentisch zu `f4e953f`.
