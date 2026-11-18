# Sprint 3 (Partikel-FX und lebende Strecken) — AP-01: Repository-Check und Schutzgrenzen

Stand: 2026-11-18. Paket AP-01 (Phase A, Größe S). **Dieses Paket ändert keine Laufzeitdatei und kein `game.project`**; es besteht nur aus diesem Dokument.
Alle Zahlen stammen aus Befehlen, die in diesem Paket gelaufen sind (Abschnitt 10), oder tragen eine Herkunft (Dokument mit Datum). Was nicht gemessen wurde, steht als `NOT MEASURED`, `NOT TESTED`, `NOT VERIFIED` oder `NOT INVENTORIED`.

## 1. Git- und Arbeitsbaumstand

| Punkt | Befund |
|---|---|
| Branch | `sprint3-particle-fx-living-tracks`, am 2026-11-18 von `demo` abgezweigt, **nur lokal** (nicht gepusht) |
| `HEAD` | `f4e953fc525daf2410093f08c57115753ccc1128` („UI sprint 2: audit, design system, …“), 2026-11-18 14:20 +01:00 |
| `demo`, `main`, `origin/demo`, `origin/main` | alle vier auf `f4e953f` (`git ls-remote --heads origin`: nur `demo` und `main`, beide `f4e953f`) |
| Arbeitsbaum | `git status --short`: leer (nur ignorierte Dateien). Keine fremden uncommitteten Änderungen |
| Stashes, Tags | keine Stashes; ein Tag: `checkpoint/pre-mika-hardrock` |
| Worktrees | genau einer (`git worktree list`): das Hauptverzeichnis |
| `game.project` | identisch mit `HEAD` (`git diff --quiet HEAD -- game.project` = 0), SHA-256 `ce8129984f02d4da6fa7926b4be492596cfdf477d59c45fa14be8f373bcf56ce` |

**Abweichung vom Paketauftrag, auf Anweisung des Projektinhabers:** Das Paket nennt „isolierter Branch/Worktree“. Der Inhaber hat am 2026-11-18 festgelegt: direkt auf `sprint3-particle-fx-living-tracks` arbeiten, **keine weiteren Branches, keine Worktrees**. Die Isolation gegen parallele Sprints entsteht deshalb nur über die Pfadregeln in Abschnitt 5, nicht über ein Verzeichnis. Die Integration in `demo`/`main` erfolgt erst nach ausdrücklicher Freigabe des Inhabers.

**Parallele Sprints sind im Repository nicht sichtbar.** Es gibt keinen Branch, Worktree oder Stash eines Sprint 1 (Blender/Assets) oder Sprint 2 (UI/HUD). Der Repo-Sprint „UI/UX Sprint 2“ ist bereits in `f4e953f` enthalten (`docs/engineering/ui-ux-sprint-2/README.md`), der Blender-5.3-Sprint ebenfalls (`3117360`). Ob außerhalb dieses Klons (andere Rechner, andere Chats) gleichzeitig an Blender-/UI-Dateien gearbeitet wird, ist `NOT VERIFIED`; die Konfliktmatrix (Abschnitt 5) schützt deshalb vorsorglich.

### Vorhandene, nicht zu berührende Fremdbestände (unklare Besitzverhältnisse)

| Pfad | Befund | Regel für Sprint 3 |
|---|---|---|
| `.delta/` (774 MB) | Ignoriert über `.git/info/exclude`. Enthält einen eigenen Git-Klon (`.delta/clones/…/riff-racers.git`) und ein Arbeitsverzeichnis darauf (`.delta/worktrees/…/riff-racers`, `HEAD 021da78`, Verzeichnisdatum 2026-10-30). **Kein** registrierter Worktree dieses Repositorys. Werkzeugbestand (`.delta/settings.json`: „threads private“), Besitzer: unklar | nicht ändern, nicht löschen. **Suchen und `grep` ausschließen** (`--exclude-dir=.delta`): er enthält alte Kopien aller VFX-Dateien und verfälscht Trefferlisten (im Check aufgetreten) |
| ` audio-handoff/` (**Verzeichnisname beginnt mit einem Leerzeichen**) | getrackt (7 Dateien, u. a. `MASTERPROMPT.md`), Audio-Übergabe | nicht anfassen; in Skripten Pfade quoten, sonst brechen Globs |
| `build/`, `.cache/`, `dist/`, `bugreports/`, `.internal/` | ignoriert, lokal erzeugt; `build/` enthält Arbeitsdateien, die nicht gelöscht werden dürfen (siehe Projektnotiz „Validation speed + build/ cleanup“) | nicht aufräumen; Probe-Ausgaben nur unter `build/` |

## 2. Engine- und Rechnerstand

| Punkt | Befund | Herkunft |
|---|---|---|
| Defold-Pin | **1.14.1**, SHA `ee283d4dad9fa451dd6399d83602e1dc25133681` | `tools/defold-version.json` |
| `bob.jar` | SHA-256 `f47e0d21fe…10b45` **stimmt mit dem Pin überein** | `sha256sum .cache/defold/bob.jar` in diesem Paket |
| Engine-Binary | `build/engines/debug/combined/x86_64-linux/dmengine`, gebaut 2026-11-18 13:35; enthält die Zeichenkette `1.14.1` | `strings` in diesem Paket; **nicht gestartet** |
| Render-Adapter im Build | `game/render/desktop.appmanifest`: Linux **Vulkan + OpenGL** (Vulkan bevorzugt); `opengl.appmanifest` baut die separate OpenGL-Engine ohne Vulkan-Loader | Dateien gelesen |
| Aktive Render-API im Lauf | **NOT TESTED in AP-01** (kein Engine-Start). Frühere Läufe belegen Vulkan auf der Radeon 890M: Engine-Log `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)` (`docs/engineering/defold-1.14.1/01-baseline.md`, `…/ui-ux-sprint-2/10-performance.md`). Muss im ersten Messpaket der Phase A mit einem frischen Engine-Log bestätigt werden | Dokumente, nicht neu gemessen |
| GPUs | **Zwei**: `AMD Radeon 880M/890M` (Strix, iGPU, Mesa 26.2.7, RADV, Vulkan 1.4.354) und `NVIDIA GeForce RTX 5070 Laptop` (Treiber 620.70.06, Vulkan 1.4.357). `glxinfo`: Standard-GL-Renderer = Radeon 890M, direct rendering ja | `lspci`, `vulkaninfo --summary`, `glxinfo -B` in diesem Paket |
| Sitzung | Fedora 44, Kernel 7.3.4-200, **Wayland** (`DISPLAY=:0` über Xwayland) | Umgebung |
| Leistungsreferenz | Radeon 890M iGPU. Da beide GPUs sichtbar sind, muss **jede** Messung die benutzte GPU belegen (Engine-Log-Zeile plus `/sys/class/drm/card*/device/gpu_busy_percent` oder `nvidia-smi`); sonst gilt sie nicht | Regel aus dem Paketauftrag; Vorgehen aus der Projektnotiz „QA runs on this machine“ |
| Zielauflösungen | 1280×800 und 1280×720; `game.project`: `display.width/height = 1280/720`, `fullscreen = 1`, `vsync = 1`, `samples = 0` | `game.project` |

Hinweis zu den Werkzeugen: `tools/riff_capacity/limits.json` und die Ausgabe von `riff-capacity check` tragen noch das Etikett „Defold 1.14.0“, obwohl der Pin 1.14.1 ist. Reines Etikett, die Schlüsselprüfung (`verify-keys`) ist nicht Teil dieses Pakets (`NOT TESTED`).

## 3. Vorhandene VFX-Systeme (Bestand, nichts davon wurde geändert)

Das Projekt hat **fünf** getrennte Effektwege. Sprint 3 erweitert sie (Regel 4/5 der `docs/qwen-rules.md`: erweitern, nicht duplizieren).

| # | System | Dateien | Mechanismus | Budget / Grenze | Steuersignale (nur gelesen) |
|---|---|---|---|---|---|
| 1 | **Szenerie-ParticleFX** (Fackeln, Rauch, Funken, Staub) | `game/content/fx/{embers,smoke,sparks,dust,rain,snow}.{particlefx,go,factory}`, `fx.atlas`; `game/core/environment/fx.lua` (Quellen aus den Life-Einträgen), `game/render/fx.{fp,material}`, `fx_smoke.material` | CPU-ParticleFX per `factory.create("#fx_*")`, nur Quellen im Radius (`RANGE` 110 m × `prop_distance`) laufen, Neubewertung alle 0,35 s | **64 Emitter** (Engine-Standard, nicht in `game.project` gesetzt): `fx.lua` 52 + `start_fx.lua` 12 reserviert (Test `tests/fx_budget.lua` erzwingt ≤ 52) | `session.karts[1].{x,y,z}`, `quality.current()` (`fire`, `smoke`, `sparks`, `rain`, `prop_distance`) |
| 2 | **Startrauch am Auspuff** | `game/core/racers/start_fx.lua` | dieselbe `#fx_smoke`-Fabrik, 3 Quellen × 2 Emitter an den Karts der Intro-Ansicht | in den 12 reservierten Emittern (belegt höchstens 6) | `session.intro.rev/finished`, `session.race.paused`, `quality.current().particles` |
| 3 | **GPU-Wetter und Gischt** | `game/render/weather_fx.lua`, `weather_spray.lua`, `weather_look.lua`, `weather_marks.lua`, `marks_pass.lua`, `world_pass.lua`, `wx_{rain,snow,spray,burst,marks}.{vp,fp,material}`, `game/content/fx/weather/*.{model,mesh,buffer}` | statische Quad-Wolken, im Vertex-Shader animiert; **keine CPU-Emitter**; Reifenspuren in einer Ring-Textur | eigene Modelle/Materialien; Reifenspur-Ring 6144 Segmente; Texturgröße je Qualitätsstufe (`marks_size`) | Wettermanager (`game/core/weather`), Sitzungsdaten; `docs/weather.md`, `docs/weather-3.0.md` |
| 4 | **Reifenqualm und Bremsscheibenglühen** | `game/render/tyre_smoke.lua`, `wx_smoke.{vp,fp,material}`, `game/core/racers/tyres.lua`, `view.lua`, `lowpoly.fp` (Oberflächencode .375) | ein GPU-Feld für 12 Karts × 4 Räder auf dem Mesh der Gischt; **bewusst kein ParticleFX** (64-Emitter-Grenze) | siehe `docs/tyre-smoke-and-brakes.md`; „reine Sichtschicht, nichts wird in die Simulation zurückgelesen“ | `session.tyres[i]` (von `view.lua` veröffentlicht) |
| 5 | **Rückmeldungsfunken** | `game/core/feedback/effects.lua`, `spark.{factory,go,model}` | fester Pool aus 18 undurchsichtigen Modellobjekten, kein Physikobjekt, keine Transparenz | 18 Modellkomponenten, 18 Objekte | Rennereignisse über `game.core.audio.events` (**Ereignisliste nicht inventarisiert: `NOT INVENTORIED`**) |

Weitere Staubquelle außerhalb der Tabelle: `game/core/environment/life.lua` erzeugt für jeden **fallenden Block** (`environment_animation.fall`) zwei Einmal-Emitter aus `#fx_dust`. Das betrifft drei Strecken mit je 2 Blöcken (Cathedral Circuit, Frostfire Run, Thunderforge; `life.json` ausgezählt), also **bis zu 4 Emitter außerhalb der Reserve 52 + 12**. Rechnerisch bleibt das im Rennen innerhalb von 64 (52 + 4 = 56, da der Startrauch nur im Intro läuft); **das ist eine Rechnung, keine Engine-Messung** (`NOT MEASURED`).

**Lebende Strecken heute:** Datengetrieben aus `game/worlds/metal/**/life.json` (Iron Chorus liegt in `game/worlds/metal/` selbst, die vier anderen in je einem Unterordner). Einträge mit FX-Quelle (Fackeln, Rauchsäulen, Funken, Glutreste) je Strecke, ausgezählt: Iron Chorus 47 von 113, Razorline Riot 59 von 134, Cathedral Circuit 40 von 122, Thunderforge 14 von 118, Frostfire Run 62 von 131. Dekorative Maschinen, Menge und Qualitätsanteil: `life.lua` (`FIRE`/`DECO`, `deco`, `crowd`, `storm` aus `quality_presets.lua`).

**Qualitätsstufen:** `game/render/quality_presets.lua` kennt `PERFORMANCE · LOW · MEDIUM · HIGH · ULTRA` (+ AUTO mit 5 Druckstufen). Partikelanteile `particles/smoke/fire/sparks/rain` je Stufe sind dort die **einzige** Stelle für Effektkosten. Es gibt **kein Steam-Deck-Profil**, und dieses Paket legt keines an.

## 4. Capacity-Ausgangslage (Defold-Grenzen)

`./tools/riff-capacity check --all` (nur Lesen, 3,5 s, `game.project unmodified`, Ausgabe: `HEAD f4e953f`; Rohausgabe im Scratchpad dieser Sitzung, nicht im Repository). Alle Zahlen sind **modelliert** (Ressourcengraph und Spawn-Code), nicht in diesem Paket per Engine bewiesen.

| Strecke | Objekte / 4096 | Model / 400 | Factory / 256 | ParticleFX-Komponenten / 256 |
|---|---:|---:|---:|---:|
| Iron Chorus | 2041 (49,8 %) | 288 (72,0 %) | 127 (49,6 %) | 87 (34,0 %) |
| Razorline Riot | 2108 (51,5 %) | 308 (77,0 %) | 135 (52,7 %) | 104 (40,6 %) |
| Cathedral Circuit | 2123 (51,8 %) | 301 (75,2 %) | 137 (53,5 %) | 81 (31,6 %) |
| Thunderforge | 1833 (44,8 %) | 296 (74,0 %) | 140 (54,7 %) | 28 (10,9 %) |
| Frostfire Run | 2131 (52,0 %) | 310 (77,5 %) | 137 (53,5 %) | 91 (35,5 %) |

Gesamturteil des Werkzeugs: **UNKNOWN** (kein FAIL). UNBEKANNT bleiben `particle_fx.max_particle_count` (4096), `resource.max_resources`, `rig.max_instance_count`, `sound.max_sound_instances`: sie hängen von der Gleichzeitigkeit zur Laufzeit ab.

Folgerungen für Sprint 3 (aus den Zahlen, nicht aus Annahmen):

* **Emitter sind erschöpft** (64 von 64 per Entwurf). Jeder neue CPU-Emitter braucht entweder einen GPU-Weg wie Wetter und Reifenqualm (Muster vorhanden), eine Verteilung innerhalb der bestehenden Reserve, oder eine **freigegebene** `game.project`-Änderung (Abschnitt 6, F-01).
* **Model-Komponenten sind die engste Stelle:** Frostfire Run 310 von 400; die WARN-Schwelle (80 %) liegt bei 320, also **10 Komponenten Spielraum**; bis zum Limit 90. Jeder modellbasierte Effekt (spawnende Objekte statt Partikel) kostet hier.
* **Fabrik-Komponenten:** 116 bis zum Limit (Thunderforge 140 von 256). Eine neue Fabrik zählt in **allen fünf** Rennkollektionen (Abschnitt 5, Zeile 9).
* Das Capacity-Gate läuft in `./tools/validate` und `./tools/defold build` und bricht bei einem bewiesenen Überlauf ab. `spawn.drift()` lässt einen Test scheitern, sobald ein **neues `factory.create`** in einer dem Modell unbekannten Lua-Datei steht (`tools/riff_capacity/spawn.py`).

## 5. Konfliktmatrix (wer besitzt welche Dateien)

„S3“ = Sprint 3 (dieses Vorhaben). „S1“ = Blender/Assets/Modelle/Concept-Art. „S2“ = UI/HUD/Menüs/Controller/Barrierefreiheit-Menü. Zuordnung nach Pfad und nach Besitz in den Projektunterlagen, **nicht** nach sichtbaren parallelen Branches (es gibt keine).

| # | Pfad / Bereich | Besitzer | Konfliktrisiko | Regel für Sprint 3 |
|---|---|---|---|---|
| 1 | `game/content/fx/**` (`.particlefx`, `.factory`, `.go`, `fx.atlas`, `weather/*`) | **S3** | niedrig | frei erweiterbar; `fx.atlas` und neue Texturen nur mit registrierter Lizenz und Hash (Regel 2); keine Quelle unter `assets/source` ändern |
| 2 | `game/core/environment/{fx,life}.lua` | **S3** (Living Tracks) | mittel: Capacity-Modell spiegelt beide Dateien (`tools/riff_capacity/spawn.py`), Tests `tests/fx_budget.lua`, `tests/world_life.lua` | erweitern ja; Budgetzahlen (52/12) nur gemeinsam mit Test und Capacity-Modell ändern |
| 3 | `game/render/{fx.*, fx_smoke.material, wx_*.*, weather_*.lua, tyre_smoke.lua, marks_pass.lua, world_pass.lua}` | **S3** | mittel: gemeinsame Render-Pipeline | nur additiv; Wetter- und Reifenqualm-Tests (`tests/weather_fx.lua`, `tests/racers_tyres.lua`) bleiben grün |
| 4 | `game/render/{pipeline,racing.render_script,quality*.lua,look,lighting,post*,preferences}.lua` und Material-/Shader-Dateien | **gemeinsam** | **hoch**: berührt jede Szene, jeden Screenshot | nur nötigste additive Hooks; Stufenwerte ausschließlich in `quality_presets.lua`; keine Änderung an Bloom/Tonemapping-Voreinstellungen ohne Vorher/Nachher |
| 5 | `game/core/racers/{start_fx,tyres,view}.lua`, `game/core/feedback/effects.lua` | S3 (Effektteile), `view.lua` **gemeinsam mit S1** (lädt Kart-/Rad-Fabriken) | mittel–hoch | `view.lua` nur über kleine Veröffentlichungshaken; Kart-/Rad-Verträge (GLB `Surface`/`color`, Code .375 der Bremsscheiben) bleiben |
| 6 | `game/main/bootstrap.script`, `game/main/rewind.lua` (Einhängepunkte) | **gemeinsam** | **hoch**: Renn-Hauptschleife und Riff-Rewind-Wiedergabe steppen Life/Effects/Marks | Effekte müssen rewind-sicher sein (`reset`/`bind`/`step`, wie `weather_marks`); keine Änderung des Ablaufs, nur zusätzliche `step`-Aufrufe |
| 7 | `game/worlds/**/life.json` (Quellen für Fackeln, Rauch, Funken, Blöcke) | **S1/S3 gemeinsam** | **hoch**: Streckendaten, `track.json` wird laut Regel 18 von Hand editiert und die Kollektionen werden generiert | Einträge nur ergänzen oder anpassen, wenn es reine FX-Quellen sind; **keine Umdeutung freigegebener Strecken**; danach `./tools/assets data` und Capacity-Gate; Layoutänderungen als Übergabe |
| 8 | `game/worlds/**/*.model`, `*.collection`, `game/content/{drivers,karts,wheels,environment,pit}/**`, `assets/**` (alles außer neuen S3-Texturen), `tools/blender*/`, `docs/3d-*.md`, `docs/blender-mcp.md`, `.claude/skills/riff-racers-3d` | **S1** | — | **keine Änderung durch S3**. Neue Meshes (z. B. Fahnen, Fledermäuse) nur als Übergabespezifikation |
| 9 | `game/main/main.collection`, `game/main/race_*.collection` (alle fünf tragen die sechs `fx_*`-Fabriken), `tools/asset_import/presentation_assets.py` (schreibt diese Kollektionen) | **S1** (Generator) | **hoch** | **keine neue Fabrik-Komponente** ohne abgestimmte, additive Änderung im Generator und Neuerzeugung aller fünf Kollektionen. Erst Alternativen prüfen (Abschnitt 6, F-05) |
| 10 | `game/ui/**`, `game/app/**`, `native/riff_window/**`, `game/main/{controls.input_binding,gamepads.gamepads}` | **S2** | — | **nicht ändern.** Keine HUD-, Menü- oder Controller-Datei anfassen |
| 11 | `game/core/preferences/{schema,runtime}.lua` (Optionen, Menü entsteht aus dem Schema) | **S2** | mittel | nur **lesen**: `accessibility.reduced_flashing`, `accessibility.reduced_brightness`, `accessibility.reduced_motion` (`game/render/preferences.lua` reicht sie an die Pipeline). Eine neue Option wäre eine S2-Übergabe |
| 12 | `game.project`, `game/render/*.appmanifest`, `native/**`, `tools/defold*`, `tools/defold-version.json`, `tools/riff_capacity/limits.json` | **Inhaber** | — | **schreibgeschützt.** Nur Freigabeanfrage (Abschnitt 6) |
| 13 | `game/core/{ai,kart,pit,weather,championship,rewind,audio,race,scoring,progression,groove,remix,track,camera,input,coop,results,reactions}/**`, `game/main/runtime.lua`, `game/content/audio/**`, `assets/audio/**` | **Gameplay-Freeze** | — | **nicht funktional ändern.** VFX lesen vorhandene Signale und schreiben nichts zurück (`docs/tyre-smoke-and-brakes.md` als Vorbild: „nothing here is read back by the simulation“) |
| 14 | `tools/riff_capacity/**`, `tests/test_riff_capacity.py` | gemeinsam | mittel | Spawn-Modell nur nachführen, wenn ein neues `factory.create` entsteht; mit Test |
| 15 | `docs/engineering/vfx-sprint-3/**` | **S3** | niedrig | eigener Ordner (kompatibel zu `blender-5.3/`, `defold-1.14.1/`, `sprint-6/`, `ui-ux-sprint-2/`) |
| 16 | `docs/{weather,weather-3.0,tyre-smoke-and-brakes,RENDERING_2_0,DEFOLD_CAPACITY_MANAGEMENT}.md` | S3 darf nachführen | niedrig | nur Fortschreibung passender Abschnitte |

## 6. Genehmigungspflichtige Änderungen (Freigabeliste)

Keine dieser Änderungen wird in AP-01 beantragt, angewendet oder vorbereitet. Es ist eine Vorab-Liste, damit spätere Pakete früh fragen.

| ID | Änderung | Ist-Wert | Belegter Bedarf heute | Strukturelle Alternative (zuerst prüfen) | Folge |
|---|---|---|---|---|---|
| F-01 | `[particle_fx] max_emitter_count` ausdrücklich setzen oder anheben | nicht gesetzt (Engine-Standard 64, `limits.json`) | **keiner** (Bedarf entsteht erst, wenn ein späteres Paket CPU-Emitter über die Reserve hinaus braucht) | GPU-Feld nach dem Muster Wetter/Reifenqualm; Emitter je Quelle zusammenlegen; Reserve von `start_fx` (12, belegt ≤ 6) im Rennen mitbenutzen | RAM/Zeit je Emitter `NOT MEASURED`; die 64 sind eine Entwurfsgrenze, kein Defekt |
| F-02 | `[particle_fx] max_particle_count` (4096) | 4096, Auslastung **UNBEKANNT** | keiner | Partikelzahl je Emitter und Qualitätsstufe senken (`quality_presets.lua`) | erst nach einer Laufzeitmessung beurteilbar (`NOT MEASURED`) |
| F-03 | `[model] max_count` (400) | 400; Frostfire Run 310 (77,5 %), WARN ab 320 | keiner | GPU-/Partikelwege statt Modellobjekte; vorhandenen Funkenpool wiederverwenden | RAM-Folge `NOT MEASURED` |
| F-04 | `[factory] max_count` (256), `[collection] max_instances` (4096) | 140 bzw. 2131 genutzt | keiner | vorhandene Fabriken mit Parametern wiederverwenden | Spielraum groß |
| F-05 | **Neue Fabrik-Komponente** in den Rennkollektionen | sechs `fx_*`-Fabriken in allen fünf Kollektionen | keiner | bestehende `fx_*`-Fabriken erweitern (neue `.particlefx` hinter derselben Fabrik, neue Emitter im selben Prototyp), GPU-Felder | berührt Generator und alle fünf Kollektionen (S1-Fläche) und das Capacity-Modell |
| F-06 | Neue Einstellung (z. B. Effektdichte im Menü) | keine | keiner | `quality_presets.lua` ohne neue Option | berührt S2 (Menü entsteht aus `schema.lua`) → Übergabespezifikation |
| F-07 | Neue Meshes/Texturen für Effekte (Fahnen, Fledermäuse, Nebelkarten) | — | keiner | Atlas-Sprites und GPU-Quads | S1-Pipeline, Lizenz- und Hashregister (Regel 2) |
| F-08 | Änderung an `game.project`-Schlüsseln `[racing]` (`post_processing`, `toon`, `surface_detail` …) | gesetzt | keiner | — | beeinflusst jede Szene; ausdrücklich nicht im Umfang |

Vorlage für eine spätere Anfrage (Pflichtinhalt laut Paketauftrag): Ist-Wert, belegter Bedarf (Messung oder Capacity-Ausgabe), strukturelle Alternativen, kleinster Vorschlag, RAM-/Leistungsfolge, **exakter, nicht angewendeter Diff**. Das Werkzeug `./tools/riff-capacity propose` schreibt einen Diff nach `build/capacity/game.project.diff`, **ohne** `game.project` zu ändern; `apply` benötigt `--approve … --approved-by …`.

## 7. Verwendbare bestehende Einstiegspunkte

| Zweck | Einstieg | Anmerkung |
|---|---|---|
| Quelle an einem Streckenobjekt | `RULES` in `game/core/environment/fx.lua` (Life-Asset → Effekt + Höhe) | neue Zuordnung ohne neue Fabrik, solange der Effekt aus `embers`/`smoke`/`sparks` besteht |
| Effektdichte je Qualität | `particles/smoke/fire/sparks/rain` in `game/render/quality_presets.lua`, gelesen über `game.render.quality.current()` | AUTO-Druckstufe 1 senkt Partikel, Rauch, Funken und Regen auf 60 % |
| GPU-Effekt ohne Emitter | `wx_*.vp/.fp/.material`, `game/content/fx/weather/*.model`, `weather_fx.lua`/`tyre_smoke.lua` | Muster für ein Feld aus Quads, im Vertex-Shader animiert |
| Rewind-sicheres Zurücksetzen | `reset()`/`bind()`/`step()` in `weather_marks.lua`, `effects.lua`, `fx.lua`, Aufrufe in `game/main/rewind.lua` | jeder neue Effekt braucht dieselben drei Funktionen |
| Barrierefreiheit | `accessibility.reduced_flashing`, `reduced_brightness`, `reduced_motion` über `game.core.preferences.runtime`; `game/render/preferences.lua` setzt die Konstante `comfort` (Blitze 0/1, Helligkeit 0,35/1) und dämpft Bloom auf 0,3; `lighting.lua` unterdrückt Flackern | Blitze, Pulse und Glühen neuer Effekte müssen diese Schalter achten (Sprint-2-Vertrag, Paket 17) |
| Rennsignale (nur lesen) | `session.karts[i]`, `session.tyres[i]`, `session.intro`, `session.race.paused` | weitere Ereignisse: `NOT INVENTORIED`; Regel 20: Ereignisse mit expliziter Nutzlast, je Sitzung gescopte Listener |
| Entwicklungsschalter | `racing.review_input`, `racing.review_node` (`game/main/review.lua`), `racing.weather*`, `racing.devtools=1` (nur als `--config`, `game.project` bleibt unberührt) | aus `docs/tyre-smoke-and-brakes.md` und `AGENTS.md`; Wirkung hier nicht erneut geprüft |
| Tests | `tests/fx_budget.lua`, `tests/weather_fx.lua`, `tests/racers_tyres.lua`, `tests/world_life.lua`, `tests/audio_tyres.lua`, `tests/graphics_quality.lua`, `tests/test_riff_capacity.py` | in diesem Paket **nicht ausgeführt** (Abschnitt 10) |

## 8. Reihenfolge-Regeln für die Folgepakete

Die vollständige Paketliste des Sprints liegt diesem Paket nicht vor (`NOT VERIFIED`); die folgenden Regeln leiten sich nur aus den Abhängigkeiten ab, die der Check belegt:

1. **Messen vor Bauen:** erst eine Baseline mit Engine-Log (Render-API, GPU), Bildzeit und Emitter-/Partikelzahl auf der Radeon 890M, dann Effekte. Ohne sie bleibt jede Leistungsaussage `NOT MEASURED`.
2. **Budgetentscheidung vor CPU-Emittern:** F-01 bis F-05 klären, bevor ein Paket Emitter, Fabriken oder Modelle hinzufügt.
3. **Streckendaten (`life.json`) und Generator (`presentation_assets.py`) zuletzt und gebündelt**, weil sie S1-Flächen berühren und alle fünf Strecken neu erzeugen.
4. **Barrierefreiheits-Schalter und Qualitätsstufen gehören in jedes Effektpaket**, nicht in ein Nachschlagepaket.
5. **Rewind-Sicherheit und Pause** je Effekt in derselben Lieferung prüfen.

## 9. Offene Punkte und Risiken

| ID | Punkt | Stand |
|---|---|---|
| R-01 | Parallele Sprints 1 und 2 außerhalb dieses Klons | `NOT VERIFIED`; Matrix schützt vorsorglich |
| R-02 | Besitzer von `.delta/` (774 MB Fremdklon, Stand 2026-10-30) | unklar, nicht anfassen; `grep` ohne Ausschluss liefert Fehltreffer |
| R-03 | Verzeichnis ` audio-handoff` mit führendem Leerzeichen | tracked, Besitzer Audio; Pfade quoten |
| R-04 | Aktive Render-API und benutzte GPU im Lauf | `NOT TESTED` in AP-01 (Abschnitt 2); erstes Messpaket muss sie belegen |
| R-05 | Staub-Emitter der fallenden Blöcke außerhalb der 52 + 12 | rechnerisch ≤ 4, `NOT MEASURED` |
| R-06 | Capacity-Etikett „1.14.0“ statt 1.14.1 in `limits.json` und Ausgabe | nur Etikett; `verify-keys` `NOT TESTED` |
| R-07 | Die Doku `DEFOLD_CAPACITY_MANAGEMENT.md` nennt für Iron Chorus 2235 Objekte (Stand 2026-11-10, mit nicht committeten V7-Kollisionen), das Werkzeug meldet heute 2041 | Ursache der Abweichung nicht untersucht; die heutige Werkzeugausgabe ist die aktuelle Zahl |
| R-08 | Ereignisliste für ereignisgetriebene Effekte | `NOT INVENTORIED`; Aufgabe eines späteren Pakets |
| R-09 | Beteiligte Konfigurationsschalter (`racing.*`) wirken nur über `--config`/`game.project`-Werte; nichts davon wurde hier geändert | — |

## 10. Was in diesem Paket tatsächlich gelaufen ist

| Prüfung | Ergebnis |
|---|---|
| `git status`, `git branch -a -vv`, `git worktree list`, `git stash list`, `git tag`, `git ls-remote --heads origin` | **PASS** (Befunde in Abschnitt 1) |
| `git diff --quiet HEAD -- game.project`, `sha256sum game.project` | **PASS** (unverändert) |
| `sha256sum .cache/defold/bob.jar` gegen `tools/defold-version.json` | **PASS** (stimmt überein) |
| `strings dmengine` (Version), `lspci`, `vulkaninfo --summary`, `glxinfo -B` | **PASS** (nur gelesen) |
| `./tools/riff-capacity check --all` | **ausgeführt**, Urteil UNKNOWN, kein FAIL (Abschnitt 4) |
| Engine-Start, Rennlauf, Messung von Bildzeit/Emittern/GPU | **NOT TESTED / NOT MEASURED** |
| `./tools/validate`, `./tools/defold build`, `./tools/defold smoke`, Lua-/Python-Tests | **NOT RUN**: nur ein Dokument wurde hinzugefügt, keine Laufzeitdatei |

**Zwischenfall, ehrlich vermerkt:** Beim Nachsehen der Optionen von `./tools/validate` wurde mit `--help` versehentlich die komplette Validierung gestartet (das Skript kennt kein `--help`, es reicht alle Argumente weiter). Sie lief einige Minuten (Dauer nicht gemessen) und wurde mit `TaskStop` abgebrochen; danach waren keine passenden Prozesse mehr aktiv (`ps`-Filter auf `dmengine`, `validate`, `bob.jar`, `lua`, `python3 … tools`) und `git status --short` blieb leer. Der Lauf hat **ignorierte** Dateien unter `build/` neu geschrieben (u. a. `build/evidence/art-quality.json`, `build/evidence/art-migration/…`, `build/scratch/art-candidates/…`; `find build -mmin -12` zählte 18 Dateien, vollständig ausgewertet wurde die Liste nicht). Sie sind erzeugte Validierungsausgaben; das Ergebnis des abgebrochenen Laufs wird **nicht** als Beleg verwendet. Es wurde keine getrackte Datei verändert.

## 11. Rollback

Dieses Paket hat nur die Datei `docs/engineering/vfx-sprint-3/01-repository-guardrails.md` hinzugefügt (ein Commit auf `sprint3-particle-fx-living-tracks`).

* Zurücknehmen: `git revert <Commit>` auf dem Sprint-Branch (oder, solange nichts darauf aufbaut, `git rm docs/engineering/vfx-sprint-3/01-repository-guardrails.md` mit neuem Commit).
* Keine Laufzeit-, Daten-, Asset- oder Konfigurationsdatei wurde geändert; `game.project` ist byteidentisch zu `f4e953f`. Ein Neubau ist für den Rollback nicht nötig.
* Die abgebrochene Validierung hat nur ignorierte `build/`-Ausgaben berührt; sie werden bei der nächsten Validierung neu erzeugt.
